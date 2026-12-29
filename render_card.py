#!/usr/bin/env python3
"""
MBAI 2026 · 导出 900×1200 物种卡 PNG 和可离线阅读的单文件 HTML 年终报告。

用法示例:
  python3 render_card.py --json mbai_payload.json --report-out MBAI_2026_report.html
  python3 render_card.py --json mbai_payload.json --out card.png
"""

import argparse
import base64
import io
import json
import os
import sys
from datetime import date
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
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
            # Keep a closing mark with the previous glyph.
            if ch in "。，、？！：；…》）”’」】" and len(cur) > 1:
                lines.append(cur[:-1])
                cur = cur[-1] + ch
            else:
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


def draw_stamp_overlay(img: Image.Image, stamp_obj: dict, cx: int, cy: int, angle: float, is_golden: bool, cjk_path, mono_path):
    sw, sh = 214, 76
    layer = Image.new("RGBA", (sw + 12, sh + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ink = hex_to_rgba("#FDE047") if is_golden else hex_to_rgba("#FF3B5C")
    bg = (20, 14, 4, 224) if is_golden else (28, 6, 14, 224)

    d.rectangle([6, 6, 6 + sw - 1, 6 + sh - 1], fill=bg, outline=ink, width=5)
    d.rectangle([13, 13, 6 + sw - 8, 6 + sh - 8], outline=ink, width=2)

    f_sub = load_font(cjk_path, 15)
    t1 = f"★ {stamp_obj['label']} ★"
    t2 = stamp_obj["sub"]
    for size in range(21, 12, -1):
        f_top = load_font(cjk_path, size)
        w1 = text_width(d, t1, f_top)
        if w1 <= sw - 30:
            break
    w2 = text_width(d, t2, f_sub)
    d.text((6 + (sw - w1) / 2, 19), t1, font=f_top, fill=ink)
    d.text((6 + (sw - w2) / 2, 48), t2, font=f_sub, fill=ink)

    if abs(angle) < 6:
        layer = layer.resize((203, 79), Image.LANCZOS)
    rotated = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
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
        print(f"[MBAI] 场景加载失败，已使用标准立绘: {exc}", file=sys.stderr)
    else:
        print("[MBAI] 未找到场景文件，已使用标准立绘", file=sys.stderr)
    return None


STAT_KEYS = ("scaling", "memory", "abstract", "intimacy", "survival")


def energy_color(rules, key, value):
    # Match Math.round(value / 25) for all integer scores.
    band = (value + 12) // 25
    health = 4 - band if key in rules["reverse"] else band
    return rules["palette"][health]


def draw_energy(rect, y, value, color):
    """Pixel geometry shared with drawMBAIEnergy in card-renderer.js."""
    start, width = 326, 423
    filled = (width * value + 50) // 100
    rect(start-4, y-14, width+8, 28, "#455587")
    rect(start-3, y-13, width+6, 26, "#060b21")
    for i in range(25):
        x = start + i*17
        w = min(15, filled - i*17)
        rect(x, y-10, 15, 20, "#242d50")
        rect(x, y-10, 15, 3, "#384365")
        if w <= 0:
            continue
        rect(x, y-10, w, 20, color)
        rect(x, y-10, w, 2, (255, 255, 255, 153))
        rect(x, y-1, w, 8, (18, 11, 44, 28))
        rect(x, y+7, w, 3, (5, 5, 33, 66))
    tip = start + filled
    rect(tip-6, y-16, 12, 32, "#09112b")
    rect(tip-5, y-15, 10, 30, color)
    rect(tip-3, y-13, 6, 24, "#ffffff")
    rect(tip-1, y-6, 2, 11, "#182246")


def require_stats(payload):
    """Accept complete, independently supplied scores only. Never repair a missing score."""
    stats = payload.get("stats") if isinstance(payload, dict) else None
    if not isinstance(stats, dict):
        raise ValueError("缺少 stats，请让 Agent 按人格问卷逐项评分。")
    for key in STAT_KEYS:
        value = stats.get(key)
        if type(value) not in (int, float) or not 0 <= value <= 100 or int(value) != value:
            raise ValueError(f"stats.{key} 必须是 0～100 的整数，请让 Agent 按人格问卷补全。")
    return {key: int(stats[key]) for key in STAT_KEYS}


def render_front(data: dict, payload: dict, base_dir: Path, cjk_path, mono_path, art_path: str = "", art_nearest: bool = False) -> Image.Image:
    stats = require_stats(payload)
    sp = find_species(data, payload.get("speciesId"))
    theme = data["themes"].get(sp["theme"], data["themes"]["camp1"])
    is_ssr = sp["theme"] == "ssr"
    is_ur = sp["theme"] == "ur"

    # Draw translucent highlights onto an opaque base.
    img = Image.new("RGB", (W, H), theme["bg"])
    draw = ImageDraw.Draw(img, "RGBA")

    draw.rectangle([10, 10, W - 11, H - 11], fill="#03050c")
    draw.rectangle([22, 22, W - 23, H - 23], fill=theme["bg"])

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
    if data["meta"].get("useCustomFrames") and frame_rel:
        frame_path = base_dir / frame_rel
        if frame_path.exists():
            frame_img = Image.open(frame_path).convert("RGBA").resize((W, H), Image.NEAREST)
            img.paste(frame_img, (0, 0), frame_img)
            draw = ImageDraw.Draw(img, "RGBA")

    # Match the browser's 900 x 1200 card. All graphics are in species.json.
    art = data["layout"]
    accent, border, paper = theme["accent"], theme["border"], theme["text"]
    pale = theme["borderLight"]
    index = data["species"].index(sp)

    def rect(x, y, w, h, color):
        draw.rectangle((x, y, x+w-1, y+h-1), fill=color)

    def label(x, y, value, size, width, color=paper, align="left", heavy=False):
        value = str(value)
        font = load_font(cjk_path, size)
        while size > 19 and text_width(draw, value, font) > width:
            size -= 1
            font = load_font(cjk_path, size)
        value = ellipsis_line(draw, value, font, width)
        left, top, right, bottom = draw.textbbox((0, 0), value, font=font)
        offset = {"left": 0, "center": (right-left)//2, "right": right-left}[align]
        pos = (x-left-offset, y-(top+bottom)//2)
        draw.text(pos, value, font=font, fill=color)
        if heavy:
            draw.text((pos[0]+1, pos[1]), value, font=font, fill=color)

    def grid(rows, palette, x, y, scale):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in palette:
                    rect(x+i*scale, y+j*scale, scale, scale, palette[ch])

    def icon(name, x, y, scale, color):
        grid(art["icons"][name], {"#": color, "w": "#fffde8"}, x, y, scale)

    def word(string, x, y, scale, color, bold=0):
        for ch in string.upper():
            for j, bits in enumerate(art["type"][ch]):
                for i in range(5):
                    if bits & (16 >> i):
                        rect(x+i*scale, y+j*scale, scale+bold, scale, color)
            x += 6*scale + bold

    def section(y, symbol, title):
        icon(symbol, 52, y-18, 3, border)
        label(103, y, title, 35, 285, border, heavy=True)
        for pos in range(122+35*len(title), 846, 15):
            rect(pos, y, 7, 4, hex_to_rgba(border, 146))

    icon("alien", 50, 49, 4, border)
    word("MBAI", 114, 51, 5, paper, 1)
    word("·2026", 237, 51, 5, border, 1)
    label(420, 69, f"#{index+1:03d} / 020", 29, 195, heavy=True)
    draw_pixel_box(draw, 646, 44, 206, 48, border, notch=6)
    badge = sp["rarity"]
    step = 4 if len(badge)>3 else 5
    medal = 38 if badge == "COMMON" else 0
    x = 749 - ((len(badge)*6-1)*step + medal)//2
    if medal:
        icon("medal", x, 54, 4, theme["panel"])
    word(badge, x+medal, 68-7*step//2, step, theme["panel"])

    # Wide scenes have a clear left half for the name. Keep portrait uploads uncropped.
    grid(art["sky"], theme["sky"], 45, 105, 5)
    scene = load_custom_art(art_path or payload.get("customArt") or "", base_dir)
    if scene is None:
        sprite = sp["sprite"]
        scale = 288 // len(sprite["grid"])
        rect(541, 378, 218, 14, (16, 9, 28, 153))
        grid(sprite["grid"], sprite["palette"], 506, 113, scale)
    else:
        wide = scene.width/scene.height >= 1.9
        factor = min((810 if wide else 395)/scene.width, 315/scene.height)
        w, h = max(1,round(scene.width*factor)), max(1,round(scene.height*factor))
        scene = scene.resize((w, h), Image.NEAREST if art_nearest or factor>=1 else Image.LANCZOS)
        img.paste(scene, ((450 if wide else 646)-w//2, 105+(315-h)//2), scene)
        if wide:
            for i in range(445):
                rect(45+i, 105, 1, 315, (16,13,35,round(201*(1-i/445))))

    code = sp["id"]
    step = min(17, 365//(6*len(code)-1))
    bold = 3 if step >= 11 else 1
    x = 252-((6*len(code)-1)*step+len(code)*bold)//2
    y = 215-7*step//2
    word(code, x+5, y+9, step, "#130d1b", bold)
    word(code, x, y+4, step, border, bold)
    word(code, x, y, step, "#fff1c4", bold)
    draw_pixel_box(draw, 75, 294, 354, 61, (21,15,33,235), notch=6)
    for x in (92,396):
        icon("star", x, 317, 3, border)
    label(252, 325, sp["name"], 45, 272, accent, "center", True)
    if payload.get("nickname"):
        draw_pixel_box(draw, 75, 361, 354, 41, (21,15,33,219), notch=4)
        label(252, 381, "@"+str(payload["nickname"]), 23, 338, paper, "center")
    draw.rectangle((45,105,854,419), outline=border, width=3)
    label(450, 456, f"“{payload.get('cardQuote') or sp['quote']}”", 35, 790, paper, "center", True)
    for y in (489,753,1106):
        rect(49,y,802,2,hex_to_rgba(border,120))

    rows = [("moon","Scaling 躺平度","scaling"), ("chip","碳基显存健康","memory"),
            ("alien","甲方抽象指数","abstract"), ("heart","碳硅亲密浓度","intimacy"),
            ("bolt","奇点存活概率","survival")]
    for i,(symbol, name, key) in enumerate(rows):
        y = 514+i*37
        val = stats[key]
        tone = energy_color(art["energy"], key, val)
        icon(symbol, 53, y-16, 3, tone)
        label(104, y, name, 32, 212, heavy=True)
        draw_energy(rect, y, val, tone)
        label(848,y,f"{val}%",31,91,tone,"right",True)
    if payload.get("survivalNote"):
        label(54,699,"※ 奇点注记  "+payload["survivalNote"],21,790,pale)
    late = str(payload.get("lateNight") or "").strip()
    recorded = late and late.lower() not in {"未记录","不详","未知","n/a","none","无"}
    keyword = "年度最晚时刻  "+late if recorded else "年度主旋律  "+(payload.get("yearKeyword") or sp["name"]+"担当")
    phrase = f"“{payload['catchphrase']}”" if payload.get("catchphrase") else "还没听到单曲循环"
    label(54,732,keyword,21,370,accent)
    label(846,732,"口头禅  "+phrase,21,409,paper,"right")

    section(786,"skull","硅基观测判词")
    verdict = " ".join((payload.get("verdict") or sp["verdict"]).splitlines())
    for size in range(34,21,-1):
        lines = wrap_lines(draw, verdict, load_font(cjk_path,size), 792, 3)
        if "".join(lines) == verdict:
            break
    for i,value in enumerate(lines):
        label(54,831+37*i,value,size,792)
    section(956,"chat","呈堂证供")
    stamps = []
    for sid in (payload.get("stamps") or [])[:2]:
        stamp = next((s for s in data["stamps"] if s["id"]==sid or s["label"].lower()==str(sid).lower()),None)
        if stamp:
            stamps.append(stamp)
    evidence = payload.get("evidence") or ["暂无可引用的对话片段，本次为趣味判定"]
    for i,value in enumerate(evidence[:3]):
        icon("flag",61,991+39*i,3,border)
        label(94,1001+39*i,value,31,500 if stamps else 745)
    for i,stamp in enumerate(stamps):
        y,angle = (1032,10) if len(stamps)==1 else (980+i*83,3 if i==0 else -3)
        draw_stamp_overlay(img,stamp,727,y,angle,sp["hidden"],cjk_path,mono_path)

    draw_pixel_box(draw,52,1120,54,35,border,notch=3)
    group = sp["theme"].upper() if sp["hidden"] else f"{index//4+1:02d}"
    label(79,1138,group,23,50,theme["panel"],"center",True)
    label(121,1138,sp["camp"],26,555,pale)
    mark = art["zbar"]
    with Image.open(io.BytesIO(base64.b64decode(mark["png"]))) as logo:
        img.paste(logo, (mark["x"], mark["y"]), logo)
    return img



LETTER_TAG = '<script type="application/json" id="mbai-letter">'


def prepare_letter(payload, data):
    """Keep the letter free-form. Only the number of pages and the field types matter."""
    chapters = payload.get("report")
    if not isinstance(chapters, list) or not 3 <= len(chapters) <= 5:
        raise ValueError("report 需要 3～5 个章节，先写完整封信，再分章。")
    if not any(sp["id"] == payload.get("speciesId") for sp in data["species"]):
        raise ValueError("speciesId 必须与 data/species.json 中的物种代号一致。")
    pages = []
    for i, chapter in enumerate(chapters, 1):
        # Accept old arrays of plain text without reintroducing prescribed section titles.
        if isinstance(chapter, str):
            chapter = {"title": f"第 {i} 页", "body": chapter}
        if not isinstance(chapter, dict) or not all(
            isinstance(chapter.get(key), str) and chapter[key].strip()
            for key in ("title", "body")
        ):
            raise ValueError(f"第 {i} 章需要非空的 title 与 body 字符串。")
        page = {key: chapter[key].strip() for key in ("title", "body")}
        if isinstance(chapter.get("highlight"), str):
            page["highlight"] = chapter["highlight"].strip()
        pages.append(page)

    # No source transcripts, local paths, inline demo fields or unrelated keys in the HTML.
    result = {"report": pages, "speciesId": payload["speciesId"], "stats": require_stats(payload)}
    for key in ("nickname", "sender", "date", "giftNote", "inscription", "background"):
        value = payload.get(key)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{key} 应为字符串。")
        if value and value.strip():
            result[key] = value.strip()
    if result.get("date"):
        try:
            result["date"] = date.fromisoformat(result["date"]).isoformat()
        except ValueError as error:
            raise ValueError("date 应为有效的 YYYY-MM-DD 日期，可省略。") from error
    if "snow" in payload:
        if not isinstance(payload["snow"], bool):
            raise ValueError("snow 应为 true 或 false。")
        result["snow"] = payload["snow"]
    result.setdefault("nickname", "碳基旅人")
    result.setdefault("sender", "你的 AI 搭档")
    result.setdefault("date", date.today().isoformat())
    return result


def background_image(source):
    """Accept only offline raster artwork, and strip metadata before sharing."""
    if isinstance(source, str) and source.startswith("data:image/"):
        header, _, content = source.partition(",")
        if header not in ("data:image/png;base64", "data:image/webp;base64", "data:image/jpeg;base64"):
            raise ValueError("background 请使用 PNG、WebP 或 JPEG 的 Base64 图片数据。")
        source = io.BytesIO(base64.b64decode(content, validate=True))
    with Image.open(source) as image:
        picture = ImageOps.exif_transpose(image).convert("RGB")
        picture.thumbnail((2400, 2400), Image.LANCZOS)
        output = io.BytesIO()
        picture.save(output, "JPEG", quality=92, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode("ascii")


def render_report(letter, template, front_png):
    """Insert data once. All displayed strings use textContent, never raw HTML."""
    require_stats(letter)
    before, tag, rest = template.partition(LETTER_TAG)
    _, end, after = rest.partition("</script>")
    if not tag or not end or LETTER_TAG in after:
        raise ValueError("模板缺少唯一的 mbai-letter 数据块，请检查 letter.html。")
    front = "data:image/png;base64," + base64.b64encode(front_png).decode("ascii")
    text = json.dumps({**letter, "frontPng": front}, ensure_ascii=False, allow_nan=False)
    text = text.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    return before + tag + "\n" + text + "\n" + end + after


def main():
    parser = argparse.ArgumentParser(description="MBAI 2026 像素物种卡 PNG 与 HTML 年终报告")
    parser.add_argument("--json", help="AI 生成的 payload JSON 文件路径")
    parser.add_argument("--data", default="data/species.json", help="species.json 路径（默认 data/species.json）")
    parser.add_argument("--stats", type=int, nargs=5, metavar=STAT_KEYS, help="快捷制卡时依次提供问卷的五个整数分数")
    parser.add_argument("--species", help="快捷演示模式：直接指定物种 ID（如 KING / 404 / ZZZZ）")
    parser.add_argument("--stamp", action="append", default=[], help="演示模式下附加印章（如 --stamp ATM-er）")
    parser.add_argument("--nickname", default="碳基观测样本", help="演示模式下用户昵称")
    parser.add_argument("--art", default="", help="用户 Agent 创作的场景横幅（18:7，角色在右侧）或方形像素立绘")
    parser.add_argument("--art-nearest", action="store_true", help="对专属像素立绘强制使用最近邻像素缩放")
    parser.add_argument("--font", default="", help="手动指定中文字体路径")
    parser.add_argument("--out", default="", help="输出 PNG 路径")
    parser.add_argument("--report-out", help="同时输出单文件 HTML，要求 report 含 3～5 个自拟标题的章节")
    parser.add_argument("--template", type=Path, default=Path(__file__).with_name("letter.html"),
                        help="年末来信 HTML 模板，默认使用脚本同目录下的 letter.html")
    parser.add_argument("--background", help="可选的整封信背景图，区别于卡面横幅 --art")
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
        if args.stats is not None:
            parser.error("使用 --json 时请将五项评分写在文件的 stats 中。")
        with open(args.json, "r", encoding="utf-8") as f:
            payload = json.load(f)
    else:
        if args.stats is None:
            parser.error("请提供含五项评分的 --json，或用 --stats 按人格问卷的顺序提供五个整数。")
        sp = find_species(data, args.species or "KING")
        payload = {
            "nickname": args.nickname,
            "speciesId": sp["id"],
            "stats": dict(zip(STAT_KEYS, args.stats)),
            "verdict": sp["verdict"],
            "evidence": [
                f"2026 高频表现完全命中「{sp['name']}」图鉴特征",
                "硅基搭档已从对话里认出你的画风",
                "已生成高清 PNG 准备上传企业钉钉问卷",
            ],
            "stamps": args.stamp,
            "lateNight": "未记录",
            "catchphrase": "帮我改一下",
            "yearKeyword": f"{sp['name']}担当",
        }

    if not isinstance(payload, dict):
        parser.error("制卡数据应为 JSON 对象。")
    try:
        require_stats(payload)
    except ValueError as error:
        parser.error(str(error))
    sp = find_species(data, payload.get("speciesId"))
    safe_id = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in sp["id"])
    default_name = "MBAI_2026_card.png" if args.report_out else f"MBAI_2026_{safe_id}.png"
    out_path = Path(args.out or default_name)
    if args.background and not args.report_out:
        parser.error("--background 用于信件，请同时指定 --report-out。")
    if args.report_out:
        destination = Path(args.report_out)
        if destination.resolve() == out_path.resolve():
            parser.error("HTML 和 PNG 需要不同的文件名。")
        if args.template.resolve() in (destination.resolve(), out_path.resolve()):
            parser.error("请保留原始模板，为输出文件选择其他名称。")
        try:
            letter = prepare_letter(payload, data)
            payload["nickname"] = letter["nickname"]
            if args.background:
                letter["background"] = background_image(args.background)
            elif letter.get("background"):
                if not letter["background"].startswith("data:image/"):
                    raise ValueError("background 需用图片 Data URL，指定本地文件请用 --background。")
                letter["background"] = background_image(letter["background"])
            template = args.template.read_text(encoding="utf-8")
        except (OSError, ValueError) as error:
            parser.error(str(error))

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
    buf = io.BytesIO()
    img.save(buf, "PNG")
    png = buf.getvalue()
    if args.report_out:
        try:
            html = render_report(letter, template, png)
        except ValueError as error:
            parser.error(str(error))
    out_path.write_bytes(png)
    print(f"[MBAI] 成功导出像素风卡面: {os.path.abspath(out_path)} ({W}x{H})")
    if args.report_out:
        destination.write_text(html, encoding="utf-8")
        print(f"[MBAI] 成功导出年终报告: {os.path.abspath(args.report_out)}")


if __name__ == "__main__":
    main()
