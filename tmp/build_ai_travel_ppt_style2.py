from __future__ import annotations

import math
import os
import random
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pptx import Presentation
from pptx.util import Inches


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "pptx"
HTML_DIR = ROOT / "output" / "reveal_presentation"
ASSET_DIR = ROOT / "output" / "pptx_assets" / "style2_ai_travel"
PREVIEW_DIR = ASSET_DIR / "previews"
STYLE_REF = Path(
    r"C:\Users\User\.codex\generated_images\019e1577-0c32-7371-ab21-b4e19998186c"
) / "ig_03260d44e5524200016a016bd6dbc481918431ed77fece2fdf.png"

W, H = 1920, 1080
SLIDE_W_IN, SLIDE_H_IN = 13.333333, 7.5

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_LIGHT = r"C:\Windows\Fonts\msyhl.ttc"

IVORY = "#F8F4EA"
INK = "#11304A"
MUTED = "#617489"
TEAL = "#31A7A0"
TEAL_DARK = "#157B78"
LAKE = "#E5F5F7"
BLUE = "#1E78B7"
CORAL = "#E87653"
AMBER = "#E7AD44"
CARD = "#FFFFFF"
CARD_SOFT = "#F7FBFA"
LINE = "#D7E3E1"


@dataclass
class Layer:
    path: Path
    x: int
    y: int
    w: int
    h: int


def ensure_dirs() -> None:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    if STYLE_REF.exists():
        shutil.copy2(STYLE_REF, ASSET_DIR / "style_reference_02.png")


def font(size: int, bold: bool = False, light: bool = False) -> ImageFont.FreeTypeFont:
    fp = FONT_BOLD if bold else FONT_LIGHT if light else FONT_REG
    return ImageFont.truetype(fp, size)


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        if not raw:
            lines.append("")
            continue
        buf = ""
        for ch in raw:
            if text_size(draw, buf + ch, fnt)[0] <= max_w:
                buf += ch
            else:
                if buf:
                    lines.append(buf)
                buf = ch
        if buf:
            lines.append(buf)
    return lines


def rounded_shadow(size: tuple[int, int], radius: int = 28, shadow: int = 18) -> Image.Image:
    w, h = size
    base = Image.new("RGBA", (w + shadow * 2, h + shadow * 2), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, w, h), radius=radius, fill=255)
    sh = Image.new("RGBA", (w, h), (20, 61, 80, 50))
    base.paste(sh, (shadow, shadow), mask)
    base = base.filter(ImageFilter.GaussianBlur(shadow * 0.55))
    card = Image.new("RGBA", (w, h), CARD)
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, outline="#E6EDEB", width=2)
    base.alpha_composite(card, (shadow, shadow))
    return base.crop((shadow, shadow, shadow + w, shadow + h))


def gradient_background(seed: int, title_band: bool = True) -> Image.Image:
    random.seed(seed)
    img = Image.new("RGBA", (W, H), IVORY)
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        t = y / H
        r = int(248 * (1 - t) + 230 * t)
        g = int(244 * (1 - t) + 248 * t)
        b = int(234 * (1 - t) + 248 * t)
        d.line((0, y, W, y), fill=(r, g, b, 255))

    band_h = 255 if title_band else 160
    d.rectangle((0, 0, W, band_h), fill=(226, 244, 247, 220))
    draw_landscape(d, band_h, seed)

    # subtle map texture
    for _ in range(18):
        x = random.randint(-120, W + 120)
        y = random.randint(285, H - 180)
        pts = []
        for i in range(5):
            pts.append((x + i * random.randint(50, 95), y + random.randint(-35, 35)))
        d.line(pts, fill=(35, 120, 150, 12), width=1)

    draw_route(d, seed)
    d.rectangle((0, H - 135, W, H), fill=(230, 247, 249, 95))
    return img


def draw_landscape(d: ImageDraw.ImageDraw, band_h: int, seed: int) -> None:
    random.seed(seed + 100)
    # sky glow
    d.ellipse((W - 540, -220, W + 160, 430), fill=(255, 245, 208, 120))
    # mountains
    for i, col in enumerate([(143, 190, 202, 120), (103, 165, 186, 105), (76, 139, 166, 88)]):
        base = band_h - 32 + i * 10
        pts = [(-100, base)]
        step = 180
        for x in range(-100, W + 200, step):
            pts.append((x + step // 2, random.randint(52, band_h - 72)))
            pts.append((x + step, base))
        pts.append((W + 100, base))
        d.polygon(pts, fill=col)
    # sea/lake
    d.rectangle((0, band_h - 54, W, band_h + 10), fill=(52, 164, 189, 80))
    for y in range(band_h - 44, band_h + 8, 14):
        d.line((0, y, W, y + random.randint(-5, 5)), fill=(255, 255, 255, 70), width=2)

    # white island buildings on right, evoking travel imagery
    x0 = W - 420
    for i in range(8):
        w = random.randint(48, 90)
        h = random.randint(54, 130)
        x = x0 + i * 54
        y = band_h - h - random.randint(18, 54)
        d.rounded_rectangle((x, y, x + w, band_h - 18), radius=10, fill=(255, 255, 255, 205))
        if i in (2, 5):
            d.pieslice((x + 12, y - 28, x + 58, y + 18), 180, 360, fill=(38, 134, 185, 185))
        d.rectangle((x + 14, y + 20, x + 28, y + 42), fill=(39, 130, 170, 95))


def draw_route(d: ImageDraw.ImageDraw, seed: int) -> None:
    random.seed(seed + 300)
    pts = [
        (110, H - 90),
        (285, H - 132),
        (470, H - 92),
        (650, H - 130),
        (840, H - 96),
        (1040, H - 130),
        (1250, H - 92),
        (1450, H - 122),
        (1670, H - 84),
        (1840, H - 108),
    ]
    for a, b in zip(pts, pts[1:]):
        dashed_line(d, a, b, fill=(22, 117, 155, 105), width=3, dash=13, gap=11)
    for idx in (0, 3, 6, 8):
        x, y = pts[idx]
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(232, 118, 83, 200))


def dashed_line(
    d: ImageDraw.ImageDraw,
    p1: tuple[int, int],
    p2: tuple[int, int],
    fill: tuple[int, int, int, int],
    width: int,
    dash: int,
    gap: int,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    length = math.hypot(x2 - x1, y2 - y1)
    if length == 0:
        return
    dx, dy = (x2 - x1) / length, (y2 - y1) / length
    dist = 0
    while dist < length:
        end = min(dist + dash, length)
        d.line(
            (
                x1 + dx * dist,
                y1 + dy * dist,
                x1 + dx * end,
                y1 + dy * end,
            ),
            fill=fill,
            width=width,
        )
        dist += dash + gap


def save_img(img: Image.Image, name: str) -> Path:
    path = ASSET_DIR / name
    img.save(path)
    return path


def title_layer(num: str, title: str, subtitle: str | None = None, accent: str = TEAL) -> Image.Image:
    img = Image.new("RGBA", (1500, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((84, 8, 1455, 124), radius=28, fill=(255, 255, 255, 188), outline=(225, 237, 234, 150), width=2)
    d.rounded_rectangle((0, 24, 72, 96), radius=18, fill=accent)
    d.text((36, 59), num, font=font(42, bold=True), fill="white", anchor="mm")
    d.text((98, 30), title, font=font(46, bold=True), fill=INK)
    if subtitle:
        d.text((100, 92), subtitle, font=font(24), fill=MUTED)
    return img


def text_card(
    w: int,
    h: int,
    heading: str,
    bullets: Sequence[str],
    accent: str = TEAL,
    small: bool = False,
) -> Image.Image:
    img = rounded_shadow((w, h), radius=30, shadow=18)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 12, h), radius=6, fill=accent)
    d.text((42, 34), heading, font=font(30 if not small else 25, bold=True), fill=INK)
    y = 98 if not small else 88
    body_font = font(24 if not small else 20)
    for b in bullets:
        d.ellipse((46, y + 7, 59, y + 20), fill=accent)
        lines = wrap_text(d, b, body_font, w - 112)
        for line in lines:
            d.text((74, y), line, font=body_font, fill="#253E52")
            y += 32 if not small else 27
        y += 12 if not small else 9
    return img


def pill(text: str, fill: str, text_fill: str = "white", pad_x: int = 24) -> Image.Image:
    tmp = Image.new("RGBA", (1, 1))
    d = ImageDraw.Draw(tmp)
    f = font(22, bold=True)
    tw, th = text_size(d, text, f)
    img = Image.new("RGBA", (tw + pad_x * 2, 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=24, fill=fill)
    d.text((img.width // 2, 24), text, font=f, fill=text_fill, anchor="mm")
    return img


def draw_icon(d: ImageDraw.ImageDraw, cx: int, cy: int, kind: str, color: str = TEAL) -> None:
    if kind == "map":
        d.rounded_rectangle((cx - 30, cy - 24, cx + 30, cy + 24), radius=8, outline=color, width=4)
        d.line((cx - 10, cy - 24, cx - 18, cy + 24), fill=color, width=3)
        d.line((cx + 14, cy - 24, cx + 8, cy + 24), fill=color, width=3)
        d.ellipse((cx - 7, cy - 8, cx + 7, cy + 8), fill=CORAL)
    elif kind == "agent":
        d.rounded_rectangle((cx - 28, cy - 21, cx + 28, cy + 23), radius=12, fill=color)
        d.ellipse((cx - 16, cy - 5, cx - 7, cy + 4), fill="white")
        d.ellipse((cx + 7, cy - 5, cx + 16, cy + 4), fill="white")
        d.line((cx - 9, cy + 13, cx + 9, cy + 13), fill="white", width=3)
        d.line((cx, cy - 21, cx, cy - 38), fill=color, width=4)
        d.ellipse((cx - 5, cy - 45, cx + 5, cy - 35), fill=color)
    elif kind == "db":
        d.ellipse((cx - 33, cy - 23, cx + 33, cy + 3), fill=color)
        d.rectangle((cx - 33, cy - 10, cx + 33, cy + 28), fill=color)
        d.ellipse((cx - 33, cy + 15, cx + 33, cy + 41), fill=color)
        d.arc((cx - 33, cy - 23, cx + 33, cy + 3), 0, 180, fill="white", width=3)
        d.arc((cx - 33, cy + 15, cx + 33, cy + 41), 0, 180, fill="white", width=3)
    elif kind == "doc":
        d.rounded_rectangle((cx - 25, cy - 34, cx + 25, cy + 34), radius=8, fill=color)
        d.polygon((cx + 6, cy - 34, cx + 25, cy - 15, cx + 6, cy - 15), fill="#D8F2F0")
        for yy in (-7, 8, 23):
            d.line((cx - 14, cy + yy, cx + 15, cy + yy), fill="white", width=3)
    elif kind == "test":
        d.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=color)
        d.line((cx - 16, cy + 2, cx - 2, cy + 17), fill="white", width=6)
        d.line((cx - 2, cy + 17, cx + 21, cy - 15), fill="white", width=6)


def mini_photo(w: int, h: int, seed: int, mode: str = "lake") -> Image.Image:
    random.seed(seed)
    img = Image.new("RGBA", (w, h), "#DFF1F5")
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=(int(220 - 20 * t), int(244 - 35 * t), int(248 - 30 * t), 255))
    if mode == "city":
        d.rectangle((0, h * 0.58, w, h), fill=(67, 164, 190, 210))
        for x in range(30, w, 58):
            bh = random.randint(68, 170)
            d.rounded_rectangle((x, h * 0.58 - bh, x + random.randint(28, 48), h * 0.58), radius=6, fill=(255, 255, 255, 220))
            d.rectangle((x + 7, h * 0.58 - bh + 16, x + 17, h * 0.58 - bh + 30), fill=(38, 130, 170, 90))
    elif mode == "food":
        d.rectangle((0, 0, w, h), fill=(254, 235, 206, 255))
        for _ in range(10):
            x, y = random.randint(35, w - 35), random.randint(30, h - 30)
            d.ellipse((x - 28, y - 22, x + 28, y + 22), fill=(226, 139, 70, 230), outline=(166, 90, 53, 120), width=3)
            d.arc((x - 16, y - 8, x + 16, y + 12), 20, 170, fill=(255, 244, 190, 160), width=3)
    else:
        base = h - 45
        d.rectangle((0, base, w, h), fill=(46, 161, 184, 170))
        for layer, col in enumerate([(92, 153, 175, 150), (55, 123, 154, 130), (25, 92, 129, 110)]):
            pts = [(0, base - 10 + layer * 12)]
            for x in range(0, w + 80, 90):
                pts.append((x + 45, random.randint(22, base - 40)))
                pts.append((x + 90, base - 10 + layer * 12))
            pts.append((w, base + 20))
            d.polygon(pts, fill=col)
        for y in range(base + 8, h - 8, 14):
            d.line((12, y, w - 12, y + random.randint(-2, 2)), fill=(255, 255, 255, 80), width=2)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, w - 1, h - 1), radius=26, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(img)
    out.putalpha(mask)
    return out


def cover_visual() -> Image.Image:
    img = Image.new("RGBA", (880, 490), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((0, 0, 880, 490), radius=42, fill=(255, 255, 255, 230), outline="#E2EDEA", width=2)
    img.alpha_composite(mini_photo(820, 290, 1, "lake"), (30, 30))
    d.rounded_rectangle((52, 348, 292, 424), radius=24, fill=(248, 254, 253, 245), outline="#D7E8E5")
    d.rounded_rectangle((322, 348, 592, 424), radius=24, fill=(248, 254, 253, 245), outline="#D7E8E5")
    d.rounded_rectangle((622, 348, 830, 424), radius=24, fill=(248, 254, 253, 245), outline="#D7E8E5")
    for x, label, kind in [(82, "信息整合", "doc"), (352, "路线生成", "map"), (652, "AI推荐", "agent")]:
        draw_icon(d, x + 22, 386, kind)
        d.text((x + 64, 371), label, font=font(25, bold=True), fill=INK)
    return img


def architecture_visual() -> Image.Image:
    img = Image.new("RGBA", (980, 610), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    boxes = [
        (35, 68, 210, 178, "用户输入", "偏好/预算/天数"),
        (285, 68, 470, 178, "Streamlit", "交互页面"),
        (545, 68, 730, 178, "FastAPI", "服务接口"),
        (385, 292, 595, 430, "Travel Agent", "工具调度中心"),
        (60, 500, 250, 590, "MySQL", "景点/攻略元数据"),
        (395, 500, 585, 590, "ChromaDB", "攻略向量库"),
        (730, 500, 920, 590, "天气工具", "实时天气"),
    ]
    for x1, y1, x2, y2, t, s in boxes:
        fill = "#EAF8F6" if "Agent" not in t else "#1E9D9B"
        outline = "#BDE0DC" if "Agent" not in t else "#147C79"
        d.rounded_rectangle((x1, y1, x2, y2), radius=24, fill=fill, outline=outline, width=2)
        d.text(((x1 + x2) // 2, y1 + 38), t, font=font(27, bold=True), fill=("white" if "Agent" in t else INK), anchor="mm")
        d.text(((x1 + x2) // 2, y1 + 78), s, font=font(19), fill=("#E9FFFF" if "Agent" in t else MUTED), anchor="mm")
    arrows = [((210, 123), (285, 123)), ((470, 123), (545, 123)), ((640, 178), (545, 292))]
    arrows += [((385, 430), (155, 500)), ((490, 430), (490, 500)), ((595, 430), (825, 500))]
    for a, b in arrows:
        arrow(d, a, b, TEAL_DARK)
    return img


def arrow(d: ImageDraw.ImageDraw, a: tuple[int, int], b: tuple[int, int], color: str) -> None:
    d.line((a[0], a[1], b[0], b[1]), fill=color, width=4)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    size = 12
    p1 = (b[0] - size * math.cos(ang - 0.55), b[1] - size * math.sin(ang - 0.55))
    p2 = (b[0] - size * math.cos(ang + 0.55), b[1] - size * math.sin(ang + 0.55))
    d.polygon([b, p1, p2], fill=color)


def tech_stack_visual() -> Image.Image:
    img = Image.new("RGBA", (820, 620), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    layers = [
        ("用户交互层", "Streamlit：登录、聊天、查询、规划、上传", "#EAF6FA"),
        ("服务接口层", "FastAPI：/chat-travel、/upload-document、/health", "#EAF8F6"),
        ("智能编排层", "LangChain Agent：SQL、攻略检索、天气工具", "#FFF3E8"),
        ("模型能力层", "通义千问 + DashScope Embedding", "#F2F7FF"),
        ("数据支撑层", "MySQL 结构化数据 + ChromaDB 向量库", "#EEF9F4"),
    ]
    y = 34
    for i, (name, desc, fill) in enumerate(layers):
        d.rounded_rectangle((40 + i * 18, y, 780 - i * 18, y + 92), radius=24, fill=fill, outline="#D7E6E3", width=2)
        d.text((82 + i * 18, y + 20), name, font=font(28, bold=True), fill=INK)
        d.text((82 + i * 18, y + 58), desc, font=font(21), fill=MUTED)
        y += 106
    return img


def module_grid_visual() -> Image.Image:
    img = Image.new("RGBA", (980, 550), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    items = [
        ("登录与上下文", "user_id / 偏好 / 等级", "doc"),
        ("AI旅行顾问", "自然语言问答", "agent"),
        ("景点百科", "简介 / 票价 / 看点", "map"),
        ("智能行程规划", "按天生成路线", "map"),
        ("攻略游记库", "浏览与检索", "db"),
        ("VIP文档上传", "PDF / DOCX / TXT", "doc"),
    ]
    for i, (t, s, icon) in enumerate(items):
        col = i % 3
        row = i // 3
        x, y = 28 + col * 318, 34 + row * 238
        d.rounded_rectangle((x, y, x + 288, y + 198), radius=28, fill=(255, 255, 255, 238), outline="#DDE9E6", width=2)
        d.ellipse((x + 28, y + 28, x + 96, y + 96), fill="#DDF4F0")
        draw_icon(d, x + 62, y + 62, icon, TEAL)
        d.text((x + 30, y + 116), t, font=font(28, bold=True), fill=INK)
        d.text((x + 30, y + 156), s, font=font(20), fill=MUTED)
    return img


def agent_rag_visual() -> Image.Image:
    img = Image.new("RGBA", (930, 575), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    center = (465, 275)
    d.ellipse((center[0] - 90, center[1] - 90, center[0] + 90, center[1] + 90), fill="#168F8D")
    draw_icon(d, center[0], center[1] - 6, "agent", "white")
    d.text((center[0], center[1] + 58), "Agent", font=font(25, bold=True), fill="white", anchor="mm")
    nodes = [
        (155, 105, "SQL查询", "票价 / 开放时间", "db"),
        (770, 105, "攻略检索", "RAG知识片段", "doc"),
        (155, 445, "天气工具", "实时天气", "map"),
        (770, 445, "安全约束", "只读SQL校验", "test"),
    ]
    for x, y, t, s, icon in nodes:
        d.rounded_rectangle((x - 116, y - 62, x + 116, y + 62), radius=25, fill=(255, 255, 255, 235), outline="#DDEAE7", width=2)
        draw_icon(d, x - 70, y - 5, icon, TEAL)
        d.text((x - 22, y - 25), t, font=font(24, bold=True), fill=INK)
        d.text((x - 22, y + 10), s, font=font(18), fill=MUTED)
        arrow(d, (x + (-116 if x > center[0] else 116), y), center, TEAL_DARK)
    # RAG pipeline
    d.rounded_rectangle((285, 476, 645, 545), radius=22, fill="#ECF9F6", outline="#C8E7E1")
    d.text((465, 510), "文档解析 → 分块 → 向量化 → 检索增强", font=font(21, bold=True), fill=TEAL_DARK, anchor="mm")
    return img


def upload_flow_visual() -> Image.Image:
    img = Image.new("RGBA", (1040, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    steps = [
        ("上传文档", "PDF / DOCX / TXT", "doc"),
        ("文本解析", "提取攻略内容", "doc"),
        ("文本分块", "1000 / 200", "map"),
        ("向量化", "Embedding", "agent"),
        ("双写存储", "ChromaDB + MySQL", "db"),
        ("后续问答", "作为上下文复用", "test"),
    ]
    y = 198
    for i, (t, s, icon) in enumerate(steps):
        x = 30 + i * 168
        d.rounded_rectangle((x, y, x + 138, y + 138), radius=26, fill=(255, 255, 255, 236), outline="#D7E8E4", width=2)
        draw_icon(d, x + 69, y + 45, icon, TEAL)
        d.text((x + 69, y + 90), t, font=font(21, bold=True), fill=INK, anchor="mm")
        d.text((x + 69, y + 119), s, font=font(16), fill=MUTED, anchor="mm")
        if i < len(steps) - 1:
            arrow(d, (x + 142, y + 69), (x + 164, y + 69), CORAL)
    d.rounded_rectangle((250, 54, 790, 130), radius=28, fill="#EAF8F6", outline="#BFE5DE")
    d.text((520, 92), "上传攻略不只是保存文件，而是让资料进入后续 AI 咨询链路", font=font(25, bold=True), fill=TEAL_DARK, anchor="mm")
    return img


def test_dashboard_visual() -> Image.Image:
    img = Image.new("RGBA", (1010, 590), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((20, 24, 420, 566), radius=34, fill=(255, 255, 255, 238), outline="#DDEAE7", width=2)
    d.text((58, 62), "功能测试", font=font(30, bold=True), fill=INK)
    checks = ["登录", "AI顾问", "景点查询", "行程规划", "攻略浏览", "VIP上传", "权限限制"]
    y = 118
    for c in checks:
        draw_icon(d, 74, y + 16, "test", TEAL)
        d.text((116, y), c, font=font(23), fill="#253E52")
        d.text((340, y), "通过", font=font(22, bold=True), fill=TEAL_DARK)
        y += 58
    d.rounded_rectangle((460, 24, 990, 270), radius=34, fill=(255, 255, 255, 238), outline="#DDEAE7", width=2)
    d.text((500, 62), "接口响应时间", font=font(30, bold=True), fill=INK)
    vals = [("health", 3.23, TEAL), ("db-status", 21.39, BLUE), ("vector", 143.55, CORAL), ("upload", 1232, AMBER)]
    maxv = 1232
    for i, (name, val, col) in enumerate(vals):
        yy = 118 + i * 35
        d.text((500, yy), name, font=font(19), fill=MUTED)
        d.rounded_rectangle((650, yy + 4, 950, yy + 22), radius=9, fill="#EEF4F2")
        d.rounded_rectangle((650, yy + 4, 650 + int(300 * val / maxv), yy + 22), radius=9, fill=col)
        d.text((875, yy - 2), f"{val:g} ms", font=font(17, bold=True), fill=INK)
    d.rounded_rectangle((460, 306, 990, 566), radius=34, fill=(255, 255, 255, 238), outline="#DDEAE7", width=2)
    d.text((500, 346), "接口与安全", font=font(30, bold=True), fill=INK)
    security = ["/health 正常", "/db-status 正常", "/vector-status 正常", "危险 SQL 被阻断"]
    y = 405
    for s in security:
        d.ellipse((504, y + 8, 522, y + 26), fill=TEAL)
        d.text((536, y), s, font=font(23), fill="#253E52")
        y += 42
    return img


def roadmap_visual() -> Image.Image:
    img = Image.new("RGBA", (930, 500), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    milestones = [
        ("已完成", "本地原型 / 核心接口\nAgent工具 / 知识库闭环", TEAL),
        ("当前不足", "权限较轻量 / 数据有限\n路径优化仍待加强", CORAL),
        ("后续优化", "实时数据 / 检索重排序\n长期偏好记录", BLUE),
    ]
    for i, (t, s, col) in enumerate(milestones):
        x = 45 + i * 295
        d.rounded_rectangle((x, 72, x + 250, 380), radius=34, fill=(255, 255, 255, 238), outline="#DDEAE7", width=2)
        d.ellipse((x + 86, 32, x + 164, 110), fill=col)
        d.text((x + 125, 71), str(i + 1), font=font(34, bold=True), fill="white", anchor="mm")
        d.text((x + 125, 155), t, font=font(30, bold=True), fill=INK, anchor="mm")
        lines = wrap_text(d, s, font(22), 198)
        yy = 212
        for line in lines:
            d.text((x + 125, yy), line, font=font(22), fill=MUTED, anchor="mm")
            yy += 34
    d.text((465, 455), "谢谢各位老师，请批评指正", font=font(31, bold=True), fill=TEAL_DARK, anchor="mm")
    return img


def place_photo_strip() -> Image.Image:
    img = Image.new("RGBA", (980, 360), (0, 0, 0, 0))
    img.alpha_composite(mini_photo(300, 250, 33, "lake"), (25, 52))
    img.alpha_composite(mini_photo(300, 250, 41, "food"), (340, 52))
    img.alpha_composite(mini_photo(300, 250, 52, "city"), (655, 52))
    d = ImageDraw.Draw(img, "RGBA")
    labels = [("景点推荐", 175), ("美食建议", 490), ("交通住宿", 805)]
    for text, cx in labels:
        d.rounded_rectangle((cx - 85, 286, cx + 85, 334), radius=24, fill=(255, 255, 255, 230), outline="#D8E8E4")
        d.text((cx, 309), text, font=font(20, bold=True), fill=INK, anchor="mm")
    return img


def render_all() -> tuple[list[list[Layer]], list[Path]]:
    ensure_dirs()
    all_layers: list[list[Layer]] = []
    previews: list[Path] = []

    slides = [
        {
            "num": "01",
            "title": "基于AI大模型的智能旅行助手",
            "sub": "本科毕业设计答辩 | 刘鹏远 | 计算机科学与技术",
            "kind": "cover",
        },
        {
            "num": "02",
            "title": "研究背景与问题",
            "sub": "旅行规划的核心难点是把分散信息组织成可执行方案",
            "cards": [
                ("信息分散", ["景点、天气、预算、路线和偏好分布在不同入口", "用户需要反复搜索与比较"], TEAL),
                ("决策成本高", ["多约束组合后，传统搜索难以直接生成完整计划", "路线节奏、老人儿童需求和预算容易被忽略"], CORAL),
                ("个性化不足", ["平台常给出通用推荐，缺少上下文记忆和资料复用", "需要更自然的对话式旅行助手"], BLUE),
            ],
            "visual": place_photo_strip,
        },
        {
            "num": "03",
            "title": "研究目标与系统定位",
            "sub": "不是普通聊天机器人，而是面向旅行场景的垂直领域 AI 应用",
            "cards": [
                ("建设目标", ["完成可运行、可演示的智能旅行助手原型", "打通问答、查询、规划、攻略上传与知识复用"], TEAL),
                ("系统定位", ["大模型负责理解需求与组织语言", "Agent负责选择工具，RAG负责补充本地攻略上下文"], BLUE),
            ],
            "visual": architecture_visual,
        },
        {
            "num": "04",
            "title": "技术路线",
            "sub": "Streamlit + FastAPI + 通义千问 + LangChain Agent + 双数据源",
            "cards": [
                ("技术选型", ["前端采用 Streamlit 快速构建原型页面", "后端使用 FastAPI 封装模型调用和文件处理", "MySQL 与 ChromaDB 分别承担精确查询和语义检索"], TEAL),
            ],
            "visual": tech_stack_visual,
        },
        {
            "num": "05",
            "title": "系统总体架构设计",
            "sub": "一次请求从页面输入到工具调用，再回到前端展示",
            "cards": [
                ("请求链路", ["前端提交聊天、查询、规划或上传请求", "后端根据场景调用模型、数据库、向量库或天气工具", "结果以正文和参考详情形式返回页面"], TEAL),
            ],
            "visual": architecture_visual,
        },
        {
            "num": "06",
            "title": "功能模块设计",
            "sub": "围绕用户接入、智能服务和攻略知识维护展开",
            "cards": [
                ("核心功能", ["AI旅行顾问、景点百科、智能行程规划", "攻略游记浏览与 VIP 文档上传", "普通用户与 VIP 用户形成差异化权限"], TEAL),
            ],
            "visual": module_grid_visual,
        },
        {
            "num": "07",
            "title": "核心实现：Agent 与 RAG",
            "sub": "让模型具备工具调用能力，并通过本地知识库增强回答依据",
            "cards": [
                ("实现重点", ["Travel Agent 调度 SQL、攻略检索和实时天气工具", "RAG 将上传攻略切片检索后送入模型上下文", "SQL 工具只允许只读查询，降低误操作风险"], CORAL),
            ],
            "visual": agent_rag_visual,
        },
        {
            "num": "08",
            "title": "攻略上传与知识库入库流程",
            "sub": "把用户文档沉淀为后续问答和行程规划可复用的知识",
            "cards": [
                ("业务闭环", ["VIP 上传 PDF、DOCX、TXT 文档", "解析文本后按 1000/200 参数分块并向量化", "同时写入 ChromaDB 和 MySQL guides 元数据表"], TEAL),
            ],
            "visual": upload_flow_visual,
        },
        {
            "num": "09",
            "title": "系统测试与结果",
            "sub": "功能、接口、安全性与本地性能均完成验证",
            "cards": [
                ("测试结论", ["7项前端功能测试全部通过", "状态接口、数据库接口、向量库接口正常返回", "危险 SQL 语句能够被阻断"], TEAL),
            ],
            "visual": test_dashboard_visual,
        },
        {
            "num": "10",
            "title": "总结与展望",
            "sub": "完成可运行原型，并明确后续扩展方向",
            "cards": [
                ("项目总结", ["实现前端交互、后端接口、Agent工具调用和知识库入库", "完成从用户上传攻略到后续 AI 咨询复用的闭环"], TEAL),
            ],
            "visual": roadmap_visual,
        },
    ]

    for idx, spec in enumerate(slides, start=1):
        layers: list[Layer] = []
        bg = gradient_background(idx, title_band=True)
        bg_path = save_img(bg, f"slide_{idx:02d}_background.png")
        layers.append(Layer(bg_path, 0, 0, W, H))

        if spec.get("kind") == "cover":
            title_img = Image.new("RGBA", (1040, 300), (0, 0, 0, 0))
            d = ImageDraw.Draw(title_img)
            d.text((0, 12), spec["title"], font=font(72, bold=True), fill=INK)
            d.text((8, 118), "Smart Travel, Powered by AI", font=font(42, light=True), fill=TEAL_DARK)
            d.rounded_rectangle((8, 192, 654, 254), radius=31, fill=(255, 255, 255, 210), outline="#D7E8E4")
            d.text((44, 223), spec["sub"], font=font(26, bold=True), fill="#2A4658", anchor="lm")
            title_path = save_img(title_img, "slide_01_title.png")
            layers.append(Layer(title_path, 142, 250, 1040, 300))
            visual = cover_visual()
            vpath = save_img(visual, "slide_01_cover_visual.png")
            layers.append(Layer(vpath, 900, 390, 880, 490))
            info = text_card(
                610,
                270,
                "答辩内容",
                ["研究背景与目标", "系统架构与核心实现", "系统测试、总结与展望"],
                accent=TEAL,
            )
            ipath = save_img(info, "slide_01_info_card.png")
            layers.append(Layer(ipath, 150, 660, 610, 270))
        else:
            t = title_layer(spec["num"], spec["title"], spec["sub"], accent=TEAL if idx != 7 else CORAL)
            tpath = save_img(t, f"slide_{idx:02d}_title.png")
            layers.append(Layer(tpath, 105, 74, 1500, 150))

            # Content cards
            cards = spec.get("cards", [])
            if idx == 2:
                for ci, (heading, bullets, accent) in enumerate(cards):
                    c = text_card(500, 265, heading, bullets, accent=accent, small=True)
                    cpath = save_img(c, f"slide_{idx:02d}_card_{ci+1}.png")
                    layers.append(Layer(cpath, 115 + ci * 585, 740, 500, 265))
                visual = spec["visual"]()
                vpath = save_img(visual, f"slide_{idx:02d}_visual.png")
                layers.append(Layer(vpath, 470, 310, 980, 360))
            elif idx in (3,):
                c1 = text_card(555, 250, cards[0][0], cards[0][1], accent=cards[0][2])
                c2 = text_card(555, 250, cards[1][0], cards[1][1], accent=cards[1][2])
                layers.append(Layer(save_img(c1, f"slide_{idx:02d}_card_1.png"), 110, 300, 555, 250))
                layers.append(Layer(save_img(c2, f"slide_{idx:02d}_card_2.png"), 110, 610, 555, 250))
                visual = spec["visual"]()
                layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 820, 310, 980, 610))
            elif idx in (4, 5, 6, 7, 8, 9, 10):
                c = text_card(610, 335 if idx not in (10,) else 300, cards[0][0], cards[0][1], accent=cards[0][2])
                layers.append(Layer(save_img(c, f"slide_{idx:02d}_card_1.png"), 110, 305, 610, c.height))
                visual = spec["visual"]()
                if idx == 4:
                    layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 895, 278, 820, 620))
                elif idx == 5:
                    layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 790, 296, 980, 610))
                elif idx == 6:
                    layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 790, 340, 980, 550))
                elif idx == 7:
                    layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 820, 322, 930, 575))
                elif idx == 8:
                    layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 770, 335, 1040, 560))
                elif idx == 9:
                    layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 780, 300, 1010, 590))
                elif idx == 10:
                    layers.append(Layer(save_img(visual, f"slide_{idx:02d}_visual.png"), 825, 360, 930, 500))

            # Context pills
            pills = ["AI大模型", "Agent", "RAG", "智能旅行"]
            px = 115
            py = 1012 if idx == 2 else 945
            for pi, label in enumerate(pills):
                p = pill(label, [TEAL, BLUE, CORAL, "#6ABF87"][pi])
                ppath = save_img(p, f"slide_{idx:02d}_pill_{pi+1}.png")
                layers.append(Layer(ppath, px, py, p.width, p.height))
                px += p.width + 22

        # Build preview
        preview = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for layer in layers:
            li = Image.open(layer.path).convert("RGBA").resize((layer.w, layer.h), Image.LANCZOS)
            preview.alpha_composite(li, (layer.x, layer.y))
        preview_path = PREVIEW_DIR / f"slide_{idx:02d}.png"
        preview.convert("RGB").save(preview_path)
        previews.append(preview_path)
        all_layers.append(layers)

    return all_layers, previews


def build_pptx(all_layers: list[list[Layer]]) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)
    blank = prs.slide_layouts[6]

    for layers in all_layers:
        slide = prs.slides.add_slide(blank)
        for layer in layers:
            x = Inches(layer.x / W * SLIDE_W_IN)
            y = Inches(layer.y / H * SLIDE_H_IN)
            w = Inches(layer.w / W * SLIDE_W_IN)
            h = Inches(layer.h / H * SLIDE_H_IN)
            slide.shapes.add_picture(str(layer.path), x, y, width=w, height=h)

    pptx_path = OUT_DIR / "AI_Travel_Assistant_Defense_Style2_Reveal_PNG_Layers.pptx"
    prs.save(pptx_path)
    return pptx_path


def relpath(path: Path, base: Path) -> str:
    return Path(os.path.relpath(path.resolve(), base.resolve())).as_posix()


def build_reveal_html(all_layers: list[list[Layer]]) -> Path:
    """Create a reveal.js-compatible HTML deck using the same PNG layers.

    The deck is intentionally self-contained except for image files so that
    PPTX and HTML share the exact same editable visual assets.
    """

    slides_html: list[str] = []
    for idx, layers in enumerate(all_layers, 1):
        imgs = []
        for layer in layers:
            src = relpath(layer.path, HTML_DIR)
            left = layer.x / W * 100
            top = layer.y / H * 100
            width = layer.w / W * 100
            height = layer.h / H * 100
            imgs.append(
                f'<img class="layer" src="{src}" alt="slide {idx} layer" '
                f'style="left:{left:.4f}%;top:{top:.4f}%;'
                f'width:{width:.4f}%;height:{height:.4f}%;">'
            )
        slides_html.append(
            f'<section class="slide" data-index="{idx}" aria-label="第{idx}页">\n'
            f'  <div class="slide-stage">\n    ' + "\n    ".join(imgs) + "\n  </div>\n</section>"
        )

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>基于AI大模型的智能旅行助手 - reveal.js 风格演示</title>
  <style>
    /* ===========================================
       VIEWPORT FITTING: MANDATORY BASE STYLES
       =========================================== */
    html, body {{
      height: 100%;
      overflow-x: hidden;
      margin: 0;
      background: #f8f4ea;
    }}
    html {{
      scroll-snap-type: y mandatory;
      scroll-behavior: smooth;
    }}
    body {{
      font-family: "Microsoft YaHei", "DengXian", sans-serif;
    }}
    .reveal {{
      width: 100vw;
      min-height: 100vh;
    }}
    .slides {{
      width: 100%;
    }}
    .slide {{
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      overflow: hidden;
      scroll-snap-align: start;
      display: flex;
      flex-direction: column;
      position: relative;
      background: #f8f4ea;
    }}
    .slide-stage {{
      position: relative;
      width: 100vw;
      height: min(100vh, 56.25vw);
      max-height: 100vh;
      max-width: calc(100vh * 16 / 9);
      aspect-ratio: 16 / 9;
      margin: auto;
      overflow: hidden;
      background: #f8f4ea;
      box-shadow: 0 18px 48px rgba(17, 48, 74, 0.18);
    }}
    .layer {{
      position: absolute;
      object-fit: fill;
      user-select: none;
      -webkit-user-drag: none;
    }}
    .progress {{
      position: fixed;
      left: 0;
      bottom: 0;
      width: 100%;
      height: 5px;
      z-index: 20;
      background: rgba(255,255,255,.45);
    }}
    .progress span {{
      display: block;
      height: 100%;
      width: 10%;
      background: linear-gradient(90deg, #31a7a0, #1e78b7);
      transition: width 260ms ease;
    }}
    .nav {{
      position: fixed;
      right: 22px;
      bottom: 18px;
      z-index: 21;
      display: flex;
      gap: 8px;
      align-items: center;
      padding: 8px 12px;
      border-radius: 999px;
      background: rgba(255,255,255,.72);
      backdrop-filter: blur(12px);
      color: #11304a;
      font-size: 13px;
      box-shadow: 0 8px 24px rgba(17,48,74,.12);
    }}
    .nav button {{
      border: 0;
      width: 30px;
      height: 30px;
      border-radius: 999px;
      background: #eaf8f6;
      color: #157b78;
      font-size: 16px;
      cursor: pointer;
    }}
    .slide .layer {{
      opacity: 0;
      transform: translateY(16px);
      transition: opacity 420ms ease, transform 420ms ease;
    }}
    .slide.active .layer {{
      opacity: 1;
      transform: translateY(0);
    }}
    @media (max-width: 600px) {{
      .nav {{
        right: 10px;
        bottom: 10px;
      }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{
        animation-duration: 0.01ms !important;
        transition-duration: 0.2s !important;
      }}
      html {{
        scroll-behavior: auto;
      }}
    }}
    @media print {{
      html, body {{
        background: #fff;
      }}
      .slide {{
        page-break-after: always;
      }}
      .nav, .progress {{
        display: none;
      }}
      .slide-stage {{
        width: 100vw;
        height: 56.25vw;
        box-shadow: none;
      }}
      .slide .layer {{
        opacity: 1;
        transform: none;
      }}
    }}
  </style>
</head>
<body>
  <main class="reveal" aria-label="基于AI大模型的智能旅行助手答辩演示">
    <div class="slides">
      {"".join(slides_html)}
    </div>
  </main>
  <div class="progress" aria-hidden="true"><span id="progress-bar"></span></div>
  <nav class="nav" aria-label="slide navigation">
    <button id="prev" type="button" aria-label="上一页">‹</button>
    <span id="counter">1 / {len(all_layers)}</span>
    <button id="next" type="button" aria-label="下一页">›</button>
  </nav>
  <script>
    class Presentation {{
      constructor() {{
        this.slides = Array.from(document.querySelectorAll('.slide'));
        this.index = 0;
        this.progress = document.getElementById('progress-bar');
        this.counter = document.getElementById('counter');
        this.bind();
        this.activate(0, false);
      }}
      bind() {{
        document.getElementById('prev').addEventListener('click', () => this.go(-1));
        document.getElementById('next').addEventListener('click', () => this.go(1));
        window.addEventListener('keydown', (event) => {{
          if (['ArrowRight', 'PageDown', ' '].includes(event.key)) this.go(1);
          if (['ArrowLeft', 'PageUp'].includes(event.key)) this.go(-1);
          if (event.key === 'Home') this.activate(0);
          if (event.key === 'End') this.activate(this.slides.length - 1);
        }});
        let wheelLock = false;
        window.addEventListener('wheel', (event) => {{
          if (wheelLock || Math.abs(event.deltaY) < 12) return;
          wheelLock = true;
          this.go(event.deltaY > 0 ? 1 : -1);
          setTimeout(() => wheelLock = false, 420);
        }}, {{ passive: true }});
        let startX = 0;
        window.addEventListener('touchstart', (event) => startX = event.touches[0].clientX, {{ passive: true }});
        window.addEventListener('touchend', (event) => {{
          const dx = event.changedTouches[0].clientX - startX;
          if (Math.abs(dx) > 45) this.go(dx < 0 ? 1 : -1);
        }}, {{ passive: true }});
      }}
      activate(next, scroll = true) {{
        this.index = Math.max(0, Math.min(next, this.slides.length - 1));
        this.slides.forEach((slide, i) => slide.classList.toggle('active', i === this.index));
        this.progress.style.width = `${{((this.index + 1) / this.slides.length) * 100}}%`;
        this.counter.textContent = `${{this.index + 1}} / ${{this.slides.length}}`;
        if (scroll) this.slides[this.index].scrollIntoView({{ behavior: 'smooth', block: 'start' }});
      }}
      go(delta) {{
        this.activate(this.index + delta);
      }}
    }}
    new Presentation();
  </script>
</body>
</html>
"""
    path = HTML_DIR / "ai_travel_assistant_reveal_style2.html"
    path.write_text(html, encoding="utf-8")
    return path


def main() -> None:
    all_layers, previews = render_all()
    html_path = build_reveal_html(all_layers)
    pptx_path = build_pptx(all_layers)
    print(f"HTML={html_path}")
    print(f"PPTX={pptx_path}")
    print(f"ASSETS={ASSET_DIR}")
    print(f"PREVIEWS={PREVIEW_DIR}")
    print(f"SLIDES={len(previews)}")
    print(f"LAYERS={sum(len(s) for s in all_layers)}")


if __name__ == "__main__":
    main()
