import base64
import io
import json
import unittest
from pathlib import Path

from PIL import Image

import render_card as renderer


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "letter.html").read_text(encoding="utf-8")
DATA = json.loads((ROOT / "data/species.json").read_text(encoding="utf-8"))


def extract(html, name="mbai-letter"):
    tag = f'<script type="application/json" id="{name}">'
    return json.loads(html.split(tag, 1)[1].split("</script>", 1)[0])


def payload(count=3):
    return {
        "nickname": "旅行者",
        "sender": "邮差",
        "speciesId": "Bird",
        "stats": {"scaling": 0, "memory": 100, "abstract": 25, "survival": 60, "independence": 88},
        "report": [{"title": str(i), "body": f"信纸 {i}\n\n第二段"} for i in range(count)],
    }


class LetterTest(unittest.TestCase):
    def test_template_is_portable_and_current(self):
        self.assertEqual(extract(TEMPLATE, "mbai-species"), DATA)
        self.assertIn((ROOT / "card-renderer.js").read_text(encoding="utf-8").strip(), TEMPLATE)
        self.assertNotRegex(TEMPLATE, r'<script[^>]+src=|(?:src|href)="(?:https?:|file:)')
        sample = extract(TEMPLATE)
        self.assertTrue(sample["demo"])
        renderer.prepare_letter(sample, DATA)

    def test_all_lengths_and_original_image(self):
        picture = (ROOT / "assets/characters/03-bird.png").read_bytes()
        for n in (3, 4, 5):
            with self.subTest(chapters=n):
                p = payload(n)
                p.update(giftNote="题外话", inscription="平安", demo=True, rawConversation="PRIVATE_TEST")
                letter = renderer.prepare_letter(p, DATA)
                html = renderer.render_report(letter, TEMPLATE, picture)
                result = extract(html)
                self.assertEqual(result["report"], p["report"])
                self.assertEqual(result["stats"], p["stats"])
                self.assertEqual(result["inscription"], p["inscription"])
                self.assertEqual(result["giftNote"], p["giftNote"])
                self.assertEqual(base64.b64decode(result["frontPng"].split(",")[1]), picture)
                self.assertNotIn("demo", result)
                self.assertNotIn("PRIVATE_TEST", html)
                self.assertNotIn(extract(TEMPLATE)["report"][0]["body"], html)

    def test_data_cannot_end_the_json_script(self):
        value = '</script><script>alert("x")</script> & "礼物"'
        p = payload()
        p["report"][0].update(title=value, body=value)
        p["nickname"] = value
        html = renderer.render_report(renderer.prepare_letter(p, DATA), TEMPLATE, b"png")
        self.assertNotIn(value, html)
        self.assertEqual(extract(html)["report"][0]["body"], value)
        self.assertEqual(extract(html)["nickname"], value)

    def test_invalid_letter(self):
        for p in (payload(2), payload(6), dict(payload(), date="2026-02-31"),
                  dict(payload(), speciesId="?"), dict(payload(), sender=13)):
            with self.assertRaises(ValueError):
                renderer.prepare_letter(p, DATA)
        for key in ("title", "body"):
            p = payload()
            p["report"][1][key] = "  "
            with self.assertRaises(ValueError):
                renderer.prepare_letter(p, DATA)

    def test_required_scores(self):
        invalid = [None, [], {}, "0"]
        for key in renderer.STAT_KEYS:
            short = payload()["stats"]
            del short[key]
            invalid.append(short)
            for v in (None, -1, 101, True, False, 0.1, "24", "50%", float("nan"), float("inf")):
                invalid.append(dict(short, **{key: v}))
        for stats in invalid:
            with self.subTest(stats=stats):
                p = dict(payload(), stats=stats, demo=True)
                with self.assertRaisesRegex(ValueError, "stats"):
                    renderer.prepare_letter(p, DATA)
                with self.assertRaisesRegex(ValueError, "stats"):
                    renderer.render_front(DATA, p, ROOT, None, None)
                with self.assertRaisesRegex(ValueError, "stats"):
                    renderer.render_report(p, TEMPLATE, b"png")
        p = payload()
        del p["stats"]
        with self.assertRaisesRegex(ValueError, "stats"):
            renderer.require_stats(p)

    def test_roles_have_no_scores(self):
        for species in DATA["species"]:
            self.assertNotIn("defaultStats", species)
            self.assertNotIn("defaultSurvivalNote", species)
            self.assertNotIn("stats", species)
        self.assertEqual(renderer.require_stats(payload()), payload()["stats"])
        for value in [0, 50, 100]:
            stats = dict.fromkeys(renderer.STAT_KEYS, value)
            self.assertEqual(renderer.require_stats({"stats": stats}), stats)

    def test_independent_rows(self):
        cjk = renderer.find_cjk_font()
        if not cjk:
            self.skipTest("The PNG exporter needs a CJK font")
        def rows(p):
            image = renderer.render_front(DATA, p, ROOT, cjk, renderer.find_mono_font())
            return [image.crop((280, 450+64*i, 852, 502+64*i)).tobytes() for i in range(5)]
        baseline = rows(payload())
        for index, key in enumerate(renderer.STAT_KEYS):
            p = payload()
            p["stats"][key] = 100 - p["stats"][key]
            changed = [i for i, pair in enumerate(zip(baseline, rows(p))) if pair[0] != pair[1]]
            self.assertEqual(changed, [index], key)

    def test_energy_colors_and_png(self):
        rules = DATA["layout"]["energy"]
        palette = ["#ff5264", "#ff754a", "#ffac3f", "#adf461", "#41f49a"]
        for key in renderer.STAT_KEYS:
            colors = palette[::-1] if key in ("scaling", "abstract") else palette
            for score in range(101):
                self.assertEqual(renderer.energy_color(rules, key, score), colors[round(score/25)])
        cjk = renderer.find_cjk_font()
        if not cjk:
            self.skipTest("The PNG exporter needs a CJK font")
        # Each band, including a high score on an inverse scale. No rounding to whole cells.
        p = payload()
        p["stats"] = dict(zip(renderer.STAT_KEYS, (93, 28, 47, 74, 89)))
        card = renderer.render_front(DATA, p, ROOT, cjk, renderer.find_mono_font())
        raw = io.BytesIO()
        card.save(raw, "PNG")
        html = renderer.render_report(renderer.prepare_letter(p, DATA), TEMPLATE, raw.getvalue())
        png = base64.b64decode(extract(html)["frontPng"].split(",")[1])
        self.assertEqual(png, raw.getvalue())
        with Image.open(io.BytesIO(png)) as front:
            self.assertEqual(front.size, (900, 1200))
            for i, score in enumerate(p["stats"].values()):
                y = 476 + 64*i
                tip = 290 + (447*score + 50)//100
                color = renderer.hex_to_rgba(palette[i])[:3]
                self.assertEqual(front.getpixel((295, y-5)), color)
                self.assertEqual(front.getpixel((tip, y-10)), (255,255,255))
                self.assertEqual(front.getpixel((tip, y+20)), color)
                self.assertEqual(front.getpixel((733, y-4)), (36,45,80))

    def test_new_metrics_and_back_stamps(self):
        self.assertEqual(renderer.STAT_KEYS, ("scaling","memory","abstract","survival","independence"))
        self.assertEqual([label for _,label,_ in renderer.METRICS], ["躺平度","显存健康","抽象指数","存活概率","独立水平"])
        p = payload()
        p["stats"]["intimacy"] = p["stats"].pop("independence")
        with self.assertRaisesRegex(ValueError, "旧版"):
            renderer.require_stats(p)
        p = dict(payload(), inscription="给你的题字", stamps=["ATM-er","隐私","ATM-er","Prompt炼丹师","新开窗口洁癖"])
        letter = renderer.prepare_letter(p, DATA)
        self.assertEqual(letter["stamps"], ["ATM-er","Prompt炼丹师"])
        self.assertEqual(letter["inscription"], p["inscription"])
        self.assertNotIn("附加诊断印章档案", TEMPLATE)

    def test_front_ignores_extra_fields(self):
        cjk = renderer.find_cjk_font()
        if not cjk:
            self.skipTest("The PNG exporter needs a CJK font")
        p = payload()
        base = renderer.render_front(DATA,p,ROOT,cjk,None)
        p.update(nickname="昵称", stamps=["ATM-er"], yearKeyword="关键词", cardQuote="金句",
                 evidence=["观察"], lateNight="22:01", catchphrase="口头禅", survivalNote="注记")
        changed = renderer.render_front(DATA,p,ROOT,cjk,None)
        self.assertEqual(base.tobytes(),changed.tobytes())

    def test_zbar_footer(self):
        mark = DATA["layout"]["zbar"]
        png = (ROOT / "assets/zbar-white.png").read_bytes()
        self.assertEqual(base64.b64decode(mark["png"]), png)
        with Image.open(io.BytesIO(png)) as logo:
            self.assertEqual(logo.size, (108, 44))
            self.assertEqual(logo.mode, "RGBA")
            self.assertEqual(logo.getchannel("A").getextrema(), (0, 255))
            self.assertEqual(mark["x"] + logo.width, 848)
            self.assertGreater(mark["y"], 1108)
            self.assertLess(mark["y"] + logo.height, 1167)

    def test_export_includes_zbar(self):
        cjk = renderer.find_cjk_font()
        if not cjk:
            self.skipTest("The PNG exporter needs a CJK font")
        p = payload()
        card = renderer.render_front(DATA, p, ROOT, cjk, renderer.find_mono_font())
        sp = renderer.find_species(DATA, p["speciesId"])
        bg = DATA["themes"][sp["theme"]]["bg"]
        # Cover the whole former barcode area, including the empty space left of the logo.
        expected = Image.new("RGB", (151, 44), bg)
        with Image.open(ROOT / "assets/zbar-white.png") as logo:
            expected.paste(logo, (43, 0), logo)
        actual = card.crop((697, 1115, 848, 1159))
        self.assertTrue(actual.tobytes() == expected.tobytes(), "Incorrect card footer")

    def test_custom_background(self):
        file = ROOT / "assets/characters/03-bird.png"
        data_uri = renderer.background_image(file)
        self.assertTrue(data_uri.startswith("data:image/jpeg;base64,"))
        with Image.open(io.BytesIO(base64.b64decode(data_uri.split(",")[1]))) as bg:
            self.assertEqual(bg.size, (768, 768))
        self.assertNotIn(str(file), data_uri)


if __name__ == "__main__":
    unittest.main()
