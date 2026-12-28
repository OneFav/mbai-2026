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


def render_front(data: dict, payload: dict, base_dir: Path, cjk_path, mono_path, art_path: str = "", art_nearest: bool = False) -> Image.Image:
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
    label(450, 456, f"“{sp['quote']}”", 35, 790, paper, "center", True)
    for y in (489,753,1106):
        rect(49,y,802,2,hex_to_rgba(border,120))

    stats = dict(sp["defaultStats"])
    if isinstance(payload.get("stats"), dict):
        stats.update(payload["stats"])
    rows = [("moon","Scaling 躺平度","scaling"), ("chip","碳基显存健康","memory"),
            ("alien","甲方抽象指数","abstract"), ("heart","碳硅亲密浓度","intimacy"),
            ("bolt","奇点存活概率","survival")]
    for i,(symbol, name, key) in enumerate(rows):
        y = 514+i*37
        tone = accent if i%2 else border
        val = min(100,max(0,int(float(stats[key])+0.5)))
        icon(symbol, 53, y-16, 3, tone)
        label(104, y, name, 32, 212, heavy=True)
        for b in range(10):
            on = b < (val+5)//10
            x = 323+b*43
            rect(x,y-12,36,24,tone if on else theme["bgAlt"])
            rect(x,y-12,36,4 if on else 24,(255,255,255,72 if on else 16))
            if on:
                rect(x,y+8,36,4,(24,9,31,56))
        label(848,y,f"{val}%",31,90,pale,"right",True)
    label(54,699,"※ 奇点注记  "+(payload.get("survivalNote") or sp["defaultSurvivalNote"]),21,790,pale)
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
    i = 0
    while i < 51:
        width = min(51-i,[1,1,2,1,3,1,2][i%7])
        rect(697+3*i,1124,3*width,26,border)
        i += width+1
    return img



REPORT_TITLES = ("年度主旋律", "出没时刻", "对话回放", "高光与翻车", "碳硅年度账单")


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
img{{display:block;width:100%;max-width:520px;height:auto;margin:20px auto}}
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
    parser.add_argument("--art", default="", help="用户 Agent 创作的场景横幅（18:7，角色在右侧）或方形像素立绘")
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
                "硅基搭档已从对话里认出你的画风",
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
