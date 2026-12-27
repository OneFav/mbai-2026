#!/usr/bin/env python3
"""
MBAI 2026 · 导出 900×1200 物种卡 PNG 和可离线阅读的单文件 HTML 年终报告。

用法示例:
  python3 render_card.py --json mbai_payload.json --report-out MBAI_2026_report.html
  python3 render_card.py --species KING --stamp ATM-er --out demo_king.png
"""

import argparse
import base64
import io
import json
import os
import sys
from html import escape
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print(
        "[MBAI] 未检测到 Pillow 库。请先运行 `pip install pillow`，"
        "或直接使用同仓库的 card.html 在浏览器中一键导出 PNG。",
        file=sys.stderr,
    )
    sys.exit(2)


W, H = 900, 1200


def hex_to_rgba(h: str, alpha: int = 255):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def find_cjk_font(custom_path: str = ""):
    candidates = []
    if custom_path:
        candidates.append(custom_path)
    candidates.extend([
        # macOS
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        # Linux / ChatGPT Code Interpreter
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        # Windows
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ])
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return None


def find_mono_font():
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Black.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Monaco.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "C:/Windows/Fonts/consolab.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def load_font(path, size):
    if path:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()


def text_width(draw: ImageDraw.ImageDraw, text: str, font) -> float:
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def wrap_lines(draw, text: str, font, max_w: int, max_lines: int = 4):
    lines = []
    cur = ""
    for ch in str(text or ""):
        if ch == "\n":
            lines.append(cur)
            cur = ""
            if len(lines) >= max_lines:
                break
            continue
        test = cur + ch
        if text_width(draw, test, font) > max_w and cur:
            lines.append(cur)
            cur = ch
            if len(lines) >= max_lines:
                break
        else:
            cur = test
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and len("".join(lines)) < len(str(text or "")):
        last = lines[-1]
        while len(last) > 1 and text_width(draw, last + "…", font) > max_w:
            last = last[:-1]
        lines[-1] = last + "…"
    return lines


def ellipsis_line(draw, text: str, font, max_w: int) -> str:
    s = str(text or "")
    if text_width(draw, s, font) <= max_w:
        return s
    while len(s) > 1 and text_width(draw, s + "…", font) > max_w:
        s = s[:-1]
    return s + "…"


def draw_pixel_box(draw, x, y, w, h, fill, border=None, highlight=None, notch=6, bw=4):
    if fill:
        c = hex_to_rgba(fill) if isinstance(fill, str) else fill
        draw.rectangle([x + notch, y, x + w - notch - 1, y + h - 1], fill=c)
        draw.rectangle([x, y + notch, x + w - 1, y + h - notch - 1], fill=c)
    if border:
        b = hex_to_rgba(border) if isinstance(border, str) else border
        draw.rectangle([x + notch, y, x + w - notch - 1, y + bw - 1], fill=b)
        draw.rectangle([x + notch, y + h - bw, x + w - notch - 1, y + h - 1], fill=b)
        draw.rectangle([x, y + notch, x + bw - 1, y + h - notch - 1], fill=b)
        draw.rectangle([x + w - bw, y + notch, x + w - 1, y + h - notch - 1], fill=b)
        if notch > 0:
            draw.rectangle([x + bw, y + bw, x + notch + 1, y + bw * 2 - 1], fill=b)
            draw.rectangle([x + w - notch - 2, y + bw, x + w - bw - 1, y + bw * 2 - 1], fill=b)
            draw.rectangle([x + bw, y + h - bw * 2, x + notch + 1, y + h - bw - 1], fill=b)
            draw.rectangle([x + w - notch - 2, y + h - bw * 2, x + w - bw - 1, y + h - bw - 1], fill=b)
    if highlight:
        hl = hex_to_rgba(highlight) if isinstance(highlight, str) else highlight
        draw.rectangle([x + notch + bw, y + bw, x + w - notch - bw - 1, y + bw + 2], fill=hl)


def draw_rainbow_border(draw, x, y, w, h, bw=8):
    colors = ["#38BDF8", "#A855F7", "#F472B6", "#FACC15", "#34D399"]
    seg = 36
    idx = 0
    px = x + 12
    while px < x + w - 12:
        c = hex_to_rgba(colors[idx % len(colors)])
        idx += 1
        end = min(px + seg, x + w - 12)
        draw.rectangle([px, y, end - 1, y + bw - 1], fill=c)
        draw.rectangle([px, y + h - bw, end - 1, y + h - 1], fill=c)
        px += seg
    py = y + 12
    while py < y + h - 12:
        c = hex_to_rgba(colors[idx % len(colors)])
        idx += 1
        end = min(py + seg, y + h - 12)
        draw.rectangle([x, py, x + bw - 1, end - 1], fill=c)
        draw.rectangle([x + w - bw, py, x + w - 1, end - 1], fill=c)
        py += seg
    gold = hex_to_rgba("#FEF08A")
    for cx, cy in [(x + 6, y + 6), (x + w - 16, y + 6), (x + 6, y + h - 16), (x + w - 16, y + h - 16)]:
        draw.rectangle([cx, cy, cx + 9, cy + 9], fill=gold)


def draw_sprite(draw, sprite, x, y, scale=12):
    palette = sprite.get("palette", {})
    grid = sprite.get("grid", [])
    shadow = (0, 0, 0, 145)
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch != "." and ch in palette:
                draw.rectangle(
                    [x + c * scale + 4, y + r * scale + 4, x + (c + 1) * scale + 3, y + (r + 1) * scale + 3],
                    fill=shadow,
                )
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch in palette:
                draw.rectangle(
                    [x + c * scale, y + r * scale, x + (c + 1) * scale - 1, y + (r + 1) * scale - 1],
                    fill=hex_to_rgba(palette[ch]),
                )


def draw_stamp_overlay(img: Image.Image, stamp_obj: dict, cx: int, cy: int, angle: float, is_golden: bool, cjk_path, mono_path):
    sw, sh = 224, 80
    layer = Image.new("RGBA", (sw + 12, sh + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ink = hex_to_rgba("#FDE047") if is_golden else hex_to_rgba("#FF3B5C")
    bg = (20, 14, 4, 224) if is_golden else (28, 6, 14, 224)

    d.rectangle([6, 6, 6 + sw - 1, 6 + sh - 1], fill=bg, outline=ink, width=5)
    d.rectangle([13, 13, 6 + sw - 8, 6 + sh - 8], outline=ink, width=2)

    f_top = load_font(cjk_path, 21)
    f_sub = load_font(cjk_path, 15)
    t1 = f"★ {stamp_obj['label']} ★"
    t2 = stamp_obj["sub"]
    w1 = text_width(d, t1, f_top)
    w2 = text_width(d, t2, f_sub)
    d.text((6 + (sw - w1) / 2, 19), t1, font=f_top, fill=ink)
    d.text((6 + (sw - w2) / 2, 48), t2, font=f_sub, fill=ink)

    rotated = layer.rotate(angle, resample=Image.NEAREST, expand=True)
    rw, rh = rotated.size
    img.paste(rotated, (int(cx - rw / 2), int(cy - rh / 2)), rotated)


def find_species(data, sid):
    norm = str(sid or "").strip().lower()
    for sp in data["species"]:
        if sp["id"].lower() == norm or sp["name"] == sid:
            return sp
    for sp in data["species"]:
        if norm and norm in sp["id"].lower():
            return sp
    return data["species"][0]


def load_custom_art(art_spec: str, base_dir: Path):
    if not art_spec:
        return None
    s = str(art_spec).strip()
    try:
        if s.startswith("data:image/"):
            _, b64 = s.split(",", 1)
            return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
        p = Path(s)
        if not p.exists():
            p = base_dir / s
        if p.exists():
            return Image.open(p).convert("RGBA")
    except Exception as exc:
        print(f"[MBAI] 自定义像素立绘加载失败，已回退内置精灵: {exc}", file=sys.stderr)
    return None


def paste_cover_art(canvas: Image.Image, art_img: Image.Image, x: int, y: int, w: int, h: int, nearest: bool = False):
    iw, ih = art_img.size
    if not iw or not ih:
        return
    scale = max(w / iw, h / ih)
    nw, nh = max(1, int(round(iw * scale))), max(1, int(round(ih * scale)))
    resample = Image.NEAREST if (nearest or iw <= w) else Image.LANCZOS
    resized = art_img.resize((nw, nh), resample)
    left = max(0, (nw - w) // 2)
    top = max(0, (nh - h) // 2)
    cropped = resized.crop((left, top, left + w, top + h))
    # Subtle 8-bit scanline polish
    scanlines = Image.new("RGBA", cropped.size)
    d = ImageDraw.Draw(scanlines)
    for py in range(0, h, 4):
        d.rectangle([0, py, w - 1, py], fill=(0, 0, 0, 26))
    cropped.alpha_composite(scanlines)
    canvas.paste(cropped, (x, y), cropped)


def render_front(data: dict, payload: dict, base_dir: Path, cjk_path, mono_path, art_path: str = "", art_nearest: bool = False) -> Image.Image:
    sp = find_species(data, payload.get("speciesId"))
    theme = data["themes"].get(sp["theme"], data["themes"]["camp1"])
    is_ssr = sp["theme"] == "ssr"
    is_ur = sp["theme"] == "ur"

    # Draw translucent highlights and scanlines onto an opaque base.
    img = Image.new("RGB", (W, H), theme["bg"])
    draw = ImageDraw.Draw(img, "RGBA")

    # Outer black frame & checkered pixel background
    draw.rectangle([10, 10, W - 11, H - 11], fill=(3, 5, 12, 255))
    draw.rectangle([22, 22, W - 23, H - 23], fill=hex_to_rgba(theme["bg"]))
    alt = hex_to_rgba(theme["bgAlt"])
    for y in range(26, H - 26, 32):
        for x in range(26, W - 26, 32):
            draw.rectangle([x, y, x + 15, y + 15], fill=alt)
    # CRT scanlines
    for y in range(24, H - 24, 4):
        draw.rectangle([24, y, W - 25, y + 1], fill=(0, 0, 0, 38))

    # SSR / UR holographic diagonal pixel sheen
    if is_ssr or is_ur:
        sheen1 = (56, 189, 248, 20) if is_ur else (250, 204, 21, 18)
        sheen2 = (244, 114, 182, 18) if is_ur else (254, 240, 138, 13)
        for i in range(-H, W + H, 96):
            sc = sheen1 if (i // 96) % 2 == 0 else sheen2
            for py in range(24, H - 24, 8):
                px = int((i + py * 0.55) // 8) * 8
                if 24 < px < W - 56:
                    draw.rectangle([px, py, px + 31, py + 7], fill=sc)

    if is_ur:
        draw_rainbow_border(draw, 18, 18, W - 36, H - 36, 8)
        draw_pixel_box(draw, 30, 30, W - 60, H - 60, None, "#FEF08A", None, 6, 3)
    else:
        draw_pixel_box(draw, 18, 18, W - 36, H - 36, None, theme["border"], theme["borderLight"], 10, 8)
        draw_pixel_box(draw, 30, 30, W - 60, H - 60, None, "#FEF08A" if is_ssr else theme["border"], None, 6, 3)

    # Corner rivets
    rivet = hex_to_rgba("#FEF08A" if (is_ssr or is_ur) else theme["accent"])
    for rx, ry in [(36, 36), (W - 46, 36), (36, H - 46), (W - 46, H - 46)]:
        draw.rectangle([rx, ry, rx + 9, ry + 9], fill=rivet)
        draw.rectangle([rx + 3, ry + 3, rx + 6, ry + 6], fill=(0, 0, 0, 255))

    # Optional custom PNG frame overlay
    frame_rel = theme.get("frameFile")
    if frame_rel:
        frame_path = base_dir / frame_rel
        if frame_path.exists():
            frame_img = Image.open(frame_path).convert("RGBA").resize((W, H), Image.NEAREST)
            img.paste(frame_img, (0, 0), frame_img)
            draw = ImageDraw.Draw(img, "RGBA")

    # Fonts
    f_brand = load_font(mono_path or cjk_path, 23)
    f_badge = load_font(cjk_path, 17)
    f_camp = load_font(cjk_path, 16)
    code_size = 44 if len(sp["id"]) > 9 else (52 if len(sp["id"]) > 6 else 62)
    f_code = load_font(mono_path or cjk_path, code_size)
    f_name = load_font(cjk_path, 32)
    f_nick = load_font(cjk_path, 17)
    f_quote = load_font(cjk_path, 18)
    f_small = load_font(cjk_path, 14)
    f_pill_val = load_font(cjk_path, 20)
    f_sec = load_font(cjk_path, 16)
    f_stat = load_font(cjk_path, 17)
    f_pct = load_font(mono_path or cjk_path, 19)
    f_verdict = load_font(cjk_path, 20)
    f_ev = load_font(cjk_path, 18)
    f_ev_num = load_font(mono_path or cjk_path, 14)
    f_pair = load_font(cjk_path, 19)

    # Header bar
    draw.text((52, 58), f"{data['meta']['brand']}  //  {sp['no']}", font=f_brand, fill=hex_to_rgba(theme["accent"]))
    rarity_txt = "★ UR 0.1% ★" if is_ur else ("★ SSR HIDDEN ★" if is_ssr else f"[ {theme['shortLabel']} ]")
    rb_w = int(max(150, text_width(draw, rarity_txt, f_badge) + 32))
    draw_pixel_box(draw, W - 52 - rb_w, 52, rb_w, 38, theme["badgeBg"], theme["borderLight"], None, 4, 3)
    rw = text_width(draw, rarity_txt, f_badge)
    draw.text((W - 52 - rb_w + (rb_w - rw) / 2, 61), rarity_txt, font=f_badge, fill=hex_to_rgba(theme["badgeText"]))

    for px in range(48, W - 48, 14):
        draw.rectangle([px, 102, px + 7, 104], fill=hex_to_rgba(theme["border"]))

    # Hero sprite / bespoke multimodal art showcase box
    draw_pixel_box(draw, 48, 120, 236, 236, theme["panel"], theme["border"], theme["borderLight"], 8, 4)
    art_img = load_custom_art(art_path or payload.get("customArt") or "", base_dir)
    if art_img is not None:
        paste_cover_art(img, art_img, 56, 128, 220, 220, nearest=art_nearest)
        draw = ImageDraw.Draw(img, "RGBA")
        glint = hex_to_rgba("#FEF08A" if (is_ssr or is_ur) else theme["borderLight"])
        draw.rectangle([56, 128, 275, 347], outline=glint, width=2)
    else:
        for gx in range(60, 276, 16):
            draw.rectangle([gx, 128, gx, 348], fill=(255, 255, 255, 12))
        for gy in range(132, 348, 16):
            draw.rectangle([56, gy, 276, gy], fill=(255, 255, 255, 12))
        draw_sprite(draw, sp["sprite"], 70, 142, 12)

    # Hero right column
    cp_w = int(min(540, text_width(draw, sp["camp"], f_camp) + 26))
    draw_pixel_box(draw, 304, 120, cp_w, 34, theme["panel"], theme["border"], None, 4, 3)
    draw.text((317, 128), ellipsis_line(draw, sp["camp"], f_camp, cp_w - 22), font=f_camp, fill=hex_to_rgba(theme["accent2"]))

    draw.text((309, 169), sp["id"], font=f_code, fill=(0, 0, 0, 255))
    draw.text((304, 164), sp["id"], font=f_code, fill=hex_to_rgba("#FEF08A" if (is_ssr or is_ur) else theme["text"]))

    draw.text((304, 236), sp["name"], font=f_name, fill=hex_to_rgba(theme["accent"]))
    name_w = text_width(draw, sp["name"], f_name)
    nick = str(payload.get("nickname") or "").strip()
    if nick:
        n_max = max(80, int(846 - (322 + name_w)))
        draw.text((322 + name_w, 248), ellipsis_line(draw, f"@{nick}", f_nick, n_max), font=f_nick, fill=hex_to_rgba(theme["muted"]))

    draw_pixel_box(draw, 304, 286, 548, 70, theme["panel"], theme["accent"], None, 4, 3)
    q_lines = wrap_lines(draw, f"“{sp['quote']}”", f_quote, 516, 2)
    if len(q_lines) == 1:
        draw.text((320, 311), q_lines[0], font=f_quote, fill=hex_to_rgba(theme["text"]))
    else:
        draw.text((320, 297), q_lines[0], font=f_quote, fill=hex_to_rgba(theme["text"]))
        draw.text((320, 323), q_lines[1], font=f_quote, fill=hex_to_rgba(theme["text"]))

    # Year-End Wrapped strip
    raw_late = str(payload.get("lateNight") or "").strip()
    has_late = bool(raw_late) and raw_late.lower() not in {"未记录", "不详", "未知", "n/a", "none", "无"}
    p1_label = "年度最晚时刻" if has_late else "2026 年度主旋律"
    p1_val = raw_late if has_late else (payload.get("yearKeyword") or f"{sp['name']}担当")
    p2_label = "年度高频口头禅"
    p2_val = f"“{payload['catchphrase']}”" if payload.get("catchphrase") else f"“{sp['quote'][:10]}…”"

    draw_pixel_box(draw, 48, 374, 394, 68, theme["panel"], theme["border"], None, 4, 3)
    draw_pixel_box(draw, 458, 374, 394, 68, theme["panel"], theme["border"], None, 4, 3)
    draw.text((66, 385), p1_label, font=f_small, fill=hex_to_rgba(theme["muted"]))
    draw.text((476, 385), p2_label, font=f_small, fill=hex_to_rgba(theme["muted"]))
    draw.text((66, 409), ellipsis_line(draw, p1_val, f_pill_val, 358), font=f_pill_val, fill=hex_to_rgba(theme["accent"]))
    draw.text((476, 409), ellipsis_line(draw, p2_val, f_pill_val, 358), font=f_pill_val, fill=hex_to_rgba(theme["text"]))

    # 5-dim RPG stats
    draw_pixel_box(draw, 48, 458, 804, 236, theme["panel"], theme["border"], theme["borderLight"], 6, 4)
    draw.text((68, 474), "SILICON DIAGNOSIS // 硅基五维体检", font=f_sec, fill=hex_to_rgba(theme["accent2"]))

    st = dict(sp["defaultStats"])
    if isinstance(payload.get("stats"), dict):
        st.update(payload["stats"])
    stat_rows = [
        ("Scaling 躺平度", st.get("scaling", 50), theme["accent2"]),
        ("碳基显存健康", st.get("memory", 50), "#4ADE80"),
        ("甲方抽象指数", st.get("abstract", 50), "#C084FC"),
        ("碳硅亲密浓度", st.get("intimacy", 50), "#F472B6"),
        ("奇点存活概率", st.get("survival", 50), "#EF4444" if int(st.get("survival", 50)) <= 25 else "#FACC15"),
    ]
    for idx, (label, val, col) in enumerate(stat_rows):
        ry = 512 + idx * 32
        clamped = max(0, min(100, int(round(float(val)))))
        filled = int(round(clamped / 10))
        draw.text((68, ry - 4), label, font=f_stat, fill=hex_to_rgba(theme["text"]))
        for b in range(10):
            bx = 232 + b * 52
            by = ry - 6
            if b < filled:
                draw.rectangle([bx, by, bx + 43, by + 19], fill=hex_to_rgba(col), outline=(0, 0, 0, 255), width=2)
                draw.rectangle([bx + 2, by + 2, bx + 41, by + 5], fill=(255, 255, 255, 90))
            else:
                draw.rectangle([bx, by, bx + 43, by + 19], fill=(255, 255, 255, 22), outline=(0, 0, 0, 255), width=2)
        pct_txt = f"{clamped}%"
        pw = text_width(draw, pct_txt, f_pct)
        draw.text((832 - pw, ry - 5), pct_txt, font=f_pct, fill=hex_to_rgba(col))

    surv_note = payload.get("survivalNote") or sp.get("defaultSurvivalNote") or ""
    if surv_note:
        draw.text((68, 667), ellipsis_line(draw, f"※ 奇点注记：{surv_note}", f_small, 764), font=f_small, fill=hex_to_rgba(theme["muted"]))

    # Verdict
    draw_pixel_box(draw, 48, 710, 804, 174, theme["panel"], theme["border"], None, 6, 4)
    draw.text((68, 726), "AGENT VERDICT // 硅基观测判词", font=f_sec, fill=hex_to_rgba(theme["accent"]))
    v_lines = wrap_lines(draw, payload.get("verdict") or sp["verdict"], f_verdict, 760, 4)
    for i, line in enumerate(v_lines):
        draw.text((68, 756 + i * 30), line, font=f_verdict, fill=hex_to_rgba(theme["text"]))

    # Evidence
    draw_pixel_box(draw, 48, 900, 804, 164, theme["panel"], theme["border"], None, 6, 4)
    draw.text((68, 916), "EVIDENCE LOG // 呈堂证供", font=f_sec, fill=hex_to_rgba(theme["accent2"]))
    ev_list = payload.get("evidence") or [
        "已通过 2026 MBAI 硅基匿名观测",
        "历史对话特征高度吻合该物种",
        "待上传企业钉钉问卷存档",
    ]
    for i, ev in enumerate(ev_list[:3]):
        ey = 950 + i * 34
        draw.rectangle([68, ey, 102, ey + 22], fill=hex_to_rgba(theme["accent"]))
        draw.text((75, ey + 3), f"0{i + 1}", font=f_ev_num, fill=(9, 13, 26, 255))
        draw.text((114, ey + 1), ellipsis_line(draw, ev, f_ev, 718), font=f_ev, fill=hex_to_rgba(theme["text"]))

    # Footer
    draw_pixel_box(draw, 48, 1080, 804, 72, theme["badgeBg"], theme["accent"], None, 6, 3)
    pair = sp["pair"]
    draw.text(
        (66, 1091),
        ellipsis_line(draw, f"相爱相杀认亲 · 【{pair['type']}】 {pair['targetId']}（{pair['targetName']}）", f_pair, 610),
        font=f_pair,
        fill=hex_to_rgba("#FEF08A"),
    )
    draw.text((66, 1122), ellipsis_line(draw, pair["desc"], f_small, 610), font=f_small, fill=hex_to_rgba(theme["badgeText"]))
    bw1 = text_width(draw, "MBAI 2026", f_sec)
    bw2 = text_width(draw, "碳基物种认证", f_small)
    draw.text((834 - bw1, 1095), "MBAI 2026", font=f_sec, fill=hex_to_rgba(theme["accent"]))
    draw.text((834 - bw2, 1121), "碳基物种认证", font=f_small, fill=hex_to_rgba(theme["badgeText"]))

    # Floating stamps
    stamp_ids = (payload.get("stamps") or [])[:2]
    for idx, sid in enumerate(stamp_ids):
        st_obj = next(
            (s for s in data["stamps"] if s["id"] == sid or s["label"].lower() == str(sid).lower()),
            None,
        )
        if not st_obj:
            continue
        if idx == 0:
            draw_stamp_overlay(img, st_obj, 738, 892, 11, is_ssr or is_ur, cjk_path, mono_path)
        else:
            draw_stamp_overlay(img, st_obj, 486, 892, -8, is_ssr or is_ur, cjk_path, mono_path)

    return img


REPORT_TITLES = ("年度主旋律", "出没时刻", "循环播放的三句话", "高光与翻车", "碳硅年度账单")


def render_report(payload, sp, theme, png_path):
    """Build an offline report. All personal text stays in escaped HTML text nodes."""
    nickname = escape(str(payload.get("nickname") or "碳基打工人"))
    title = escape(str(payload.get("yearKeyword") or REPORT_TITLES[0]))
    tracks = "".join(
        f'<section><span>{i:02}</span><div><h2>{heading}</h2><p>{escape(body.strip())}</p></div></section>'
        for i, (heading, body) in enumerate(zip(REPORT_TITLES[1:], payload["report"][1:]), 2)
    )
    card = "data:image/png;base64," + base64.b64encode(png_path.read_bytes()).decode("ascii")
    species = escape(f"{sp['id']} · {sp['name']}")
    return f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{nickname}的 2026 人机年终报告</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:{theme['panel']};color:{theme['text']};--ink:{theme['accent']};--tone:{theme['accent2']};
 font:17px/1.85 system-ui,"PingFang SC","Microsoft YaHei",sans-serif;overflow-wrap:anywhere}}
main{{max-width:940px;margin:auto;padding:0 clamp(20px,5vw,54px) 60px}}
header,footer{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;
 padding:24px 0;font:bold 13px/1.5 monospace;letter-spacing:.08em}}
a{{color:var(--ink);text-underline-offset:5px}}
article{{position:relative;isolation:isolate;overflow:hidden;background:var(--ink);color:#090b16;
 padding:clamp(22px,5vw,48px);box-shadow:6px 6px var(--tone);margin-bottom:28px}}
article div{{width:62%}}
article:after{{content:"";position:absolute;z-index:-1;top:50%;right:-16%;transform:translateY(-50%);
 width:50%;aspect-ratio:1;border-radius:50%;box-shadow:-7px 9px #0003;
 background:radial-gradient(circle,#0b0b13 2%,var(--tone) 2% 18%,#080812 18% 20%,transparent 20%),
 conic-gradient(transparent,#ffffff36 16%,transparent 24% 50%,#ffffff30 64%,transparent 74%),
 repeating-radial-gradient(#101019 0 3px,#30303a 3px 4px)}}
h1{{font-size:clamp(38px,7vw,76px);line-height:1.1;letter-spacing:-.04em;margin:22px 0}}
small,span{{font:bold 14px/1.5 monospace;letter-spacing:.06em}}
section{{display:grid;grid-template-columns:auto minmax(0,1fr);gap:clamp(16px,4vw,42px);
 padding:32px 0;border-bottom:1px dashed #ffffff45;break-inside:avoid}}
span{{color:var(--tone);font-size:22px}}
h2{{font-size:clamp(22px,3.5vw,30px);line-height:1.35;margin:0;color:var(--ink)}}
p{{white-space:pre-line;margin:12px 0 0}}
figure{{margin:38px auto 0;text-align:center}}
img{{display:block;width:100%;max-width:460px;height:auto;margin:20px auto}}
.save{{display:inline-block;text-decoration:none;background:var(--ink);color:#090b16;
 padding:10px 24px;box-shadow:4px 4px var(--tone);font-weight:bold}}
@media(max-width:620px){{body{{font-size:16px}}article div{{width:auto}}article:after{{width:110px;top:0;right:-34px}}
article small{{display:block;max-width:80%}}section{{padding:24px 0}}}}
</style>
<main id="top">
<header><b>MBAI / 2026 人机年终报告</b><a href="#card">查看物种卡 ↓</a></header>
<article><div><small>01 / 05　{nickname}的年度主旋律</small>
<h1>{title}</h1><p>{escape(payload['report'][0].strip())}</p></div></article>
{tracks}
<figure id="card"><small>2026 / 年度物种</small><h2>{species}</h2>
<img width="900" height="1200" src="{card}" alt="{nickname}的 {species} 像素卡">
<a class="save" download="{escape(png_path.name)}" href="{card}">保存卡面 PNG ↓</a></figure>
<footer><b>MBAI · 2026</b><a href="#top">回到开头 ↑</a></footer>
</main>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="MBAI 2026 像素物种卡 PNG 与 HTML 年终报告")
    parser.add_argument("--json", help="AI 生成的 payload JSON 文件路径")
    parser.add_argument("--data", default="data/species.json", help="species.json 路径（默认 data/species.json）")
    parser.add_argument("--species", help="快捷演示模式：直接指定物种 ID（如 KING / 404 / ZZZZ）")
    parser.add_argument("--stamp", action="append", default=[], help="演示模式下附加印章（如 --stamp ATM-er）")
    parser.add_argument("--nickname", default="碳基观测样本", help="演示模式下用户昵称")
    parser.add_argument("--art", default="", help="多模态生成的专属像素立绘图片路径（叠加进立绘橱窗，替换默认 16x16 精灵）")
    parser.add_argument("--art-nearest", action="store_true", help="对专属像素立绘强制使用最近邻像素缩放")
    parser.add_argument("--font", default="", help="手动指定中文字体路径")
    parser.add_argument("--out", default="", help="输出 PNG 路径")
    parser.add_argument("--report-out", help="同时输出单文件 HTML，要求 JSON 的 report 含五段正文")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    data_path = Path(args.data)
    if not data_path.exists():
        alt = script_dir / "data" / "species.json"
        if alt.exists():
            data_path = alt
    if not data_path.exists():
        print(f"[MBAI] 找不到物种配置 {args.data}", file=sys.stderr)
        sys.exit(1)

    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if args.json:
        with open(args.json, "r", encoding="utf-8") as f:
            payload = json.load(f)
    else:
        sp = find_species(data, args.species or "KING")
        payload = {
            "nickname": args.nickname,
            "speciesId": sp["id"],
            "stats": sp["defaultStats"],
            "survivalNote": sp["defaultSurvivalNote"],
            "verdict": sp["verdict"],
            "evidence": [
                f"2026 高频表现完全命中「{sp['name']}」图鉴特征",
                "面对 AI 追问时的自首供词与日志严丝合缝",
                "已生成高清 PNG 准备上传企业钉钉问卷",
            ],
            "stamps": args.stamp,
            "lateNight": "未记录",
            "catchphrase": "帮我改一下",
            "yearKeyword": f"{sp['name']}担当",
        }

    sp = find_species(data, payload.get("speciesId"))
    safe_id = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in sp["id"])
    out_path = args.out or f"MBAI_2026_{safe_id}.png"
    if args.report_out:
        parts = payload.get("report")
        if not (isinstance(parts, list) and len(parts) == len(REPORT_TITLES)
                and all(isinstance(part, str) and part.strip() for part in parts)):
            parser.error("report 需要五段非空文字，依次为" + "、".join(REPORT_TITLES))
        if Path(args.report_out).resolve() == Path(out_path).resolve():
            parser.error("HTML 和 PNG 需要不同的文件名")

    cjk_path = find_cjk_font(args.font)
    if not cjk_path:
        parser.error("未找到中文字体。请用 --font 指定中文字体路径，或改用网页制卡。")
    mono_path = find_mono_font()
    img = render_front(
        data,
        payload,
        data_path.parent.parent,
        cjk_path,
        mono_path,
        art_path=args.art,
        art_nearest=args.art_nearest,
    )
    img.save(out_path, "PNG")
    print(f"[MBAI] 成功导出像素风卡面: {os.path.abspath(out_path)} ({W}x{H})")
    if args.report_out:
        html = render_report(payload, sp, data["themes"][sp["theme"]], Path(out_path))
        Path(args.report_out).write_text(html, encoding="utf-8")
        print(f"[MBAI] 成功导出年终报告: {os.path.abspath(args.report_out)}")


if __name__ == "__main__":
    main()
