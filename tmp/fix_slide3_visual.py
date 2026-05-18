from __future__ import annotations

import shutil
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation


ROOT = Path(__file__).resolve().parents[1]
WORK_PPTX = ROOT / "tmp" / "ppt_check" / "target.pptx"
OUT_PPTX = ROOT / "tmp" / "ppt_check" / "target_fixed_slide3.pptx"
ASSET_DIR = ROOT / "output" / "pptx_assets" / "style2_ai_travel"
NEW_VISUAL = ASSET_DIR / "slide_03_positioning_visual.png"
PREVIEW = ASSET_DIR / "previews" / "slide_03_fixed_preview.png"

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

INK = "#11304A"
MUTED = "#617489"
TEAL = "#31A7A0"
TEAL_DARK = "#157B78"
BLUE = "#1E78B7"
CORAL = "#E87653"
AMBER = "#E7AD44"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def rounded_panel(draw: ImageDraw.ImageDraw, box, radius=28, fill=(255, 255, 255, 235), outline="#DDEAE7"):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)


def arrow(draw: ImageDraw.ImageDraw, a, b, color=TEAL_DARK):
    import math

    draw.line((a[0], a[1], b[0], b[1]), fill=color, width=4)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    size = 13
    p1 = (b[0] - size * math.cos(ang - 0.55), b[1] - size * math.sin(ang - 0.55))
    p2 = (b[0] - size * math.cos(ang + 0.55), b[1] - size * math.sin(ang + 0.55))
    draw.polygon([b, p1, p2], fill=color)


def draw_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, kind: str, color: str) -> None:
    if kind == "user":
        draw.ellipse((cx - 18, cy - 30, cx + 18, cy + 6), fill=color)
        draw.rounded_rectangle((cx - 34, cy + 11, cx + 34, cy + 48), radius=18, fill=color)
    elif kind == "agent":
        draw.rounded_rectangle((cx - 34, cy - 24, cx + 34, cy + 28), radius=14, fill=color)
        draw.ellipse((cx - 18, cy - 6, cx - 8, cy + 4), fill="white")
        draw.ellipse((cx + 8, cy - 6, cx + 18, cy + 4), fill="white")
        draw.line((cx - 10, cy + 15, cx + 10, cy + 15), fill="white", width=4)
        draw.line((cx, cy - 24, cx, cy - 43), fill=color, width=4)
        draw.ellipse((cx - 6, cy - 50, cx + 6, cy - 38), fill=color)
    elif kind == "data":
        draw.ellipse((cx - 36, cy - 22, cx + 36, cy + 5), fill=color)
        draw.rectangle((cx - 36, cy - 9, cx + 36, cy + 35), fill=color)
        draw.ellipse((cx - 36, cy + 21, cx + 36, cy + 49), fill=color)
        draw.arc((cx - 36, cy - 22, cx + 36, cy + 5), 0, 180, fill="white", width=3)
        draw.arc((cx - 36, cy + 21, cx + 36, cy + 49), 0, 180, fill="white", width=3)
    elif kind == "route":
        draw.rounded_rectangle((cx - 38, cy - 28, cx + 38, cy + 28), radius=10, outline=color, width=4)
        draw.line((cx - 16, cy - 28, cx - 24, cy + 28), fill=color, width=3)
        draw.line((cx + 17, cy - 28, cx + 8, cy + 28), fill=color, width=3)
        draw.ellipse((cx - 7, cy - 9, cx + 7, cy + 9), fill=CORAL)


def make_visual() -> Path:
    img = Image.new("RGBA", (980, 610), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    rounded_panel(d, (18, 22, 962, 588), radius=38, fill=(255, 255, 255, 225))
    d.text((58, 58), "系统定位闭环", font=font(32, True), fill=INK)
    d.text((58, 104), "从用户需求出发，经由 AI Agent 编排工具与数据，输出可执行旅行方案", font=font(20), fill=MUTED)

    nodes = [
        (120, 262, "用户需求", "目的地 / 天数\n预算 / 偏好", "user", TEAL),
        (356, 262, "AI Agent", "意图理解\n工具选择", "agent", BLUE),
        (604, 262, "数据支撑", "MySQL 景点\nChromaDB 攻略\n实时天气", "data", TEAL_DARK),
        (842, 262, "旅行方案", "按天路线\n景点与提醒", "route", CORAL),
    ]

    for i, (x, y, title, desc, icon, color) in enumerate(nodes):
        if i:
            arrow(d, (nodes[i - 1][0] + 92, y), (x - 92, y), color=TEAL_DARK)
        rounded_panel(d, (x - 92, y - 100, x + 92, y + 118), radius=28, fill=(250, 255, 254, 245), outline="#CFE7E3")
        d.ellipse((x - 38, y - 78, x + 38, y - 2), fill="#E3F6F3")
        draw_icon(d, x, y - 36, icon, color)
        d.text((x, y + 22), title, font=font(24, True), fill=INK, anchor="mm")
        yy = y + 58
        for line in desc.splitlines():
            d.text((x, yy), line, font=font(17), fill=MUTED, anchor="mm")
            yy += 24

    # Bottom feedback loop
    d.rounded_rectangle((92, 455, 888, 535), radius=30, fill="#EAF8F6", outline="#BFE5DE", width=2)
    d.text((134, 493), "持续优化", font=font(24, True), fill=TEAL_DARK, anchor="lm")
    d.text((276, 493), "用户追问、VIP文档上传和攻略复用，让知识库不断补充旅行上下文", font=font(21), fill=INK, anchor="lm")
    arrow(d, (842, 380), (842, 455), color=CORAL)
    arrow(d, (190, 455), (120, 380), color=CORAL)

    NEW_VISUAL.parent.mkdir(parents=True, exist_ok=True)
    img.save(NEW_VISUAL)
    return NEW_VISUAL


def replace_slide3_visual(new_visual: Path) -> None:
    prs = Presentation(str(WORK_PPTX))
    slide = prs.slides[2]

    # The repeated architecture visual is the largest non-background picture on slide 3.
    pictures = [shape for shape in slide.shapes if shape.shape_type == 13]
    target = max(
        [p for p in pictures if p.left > 3_000_000 and p.top > 1_000_000],
        key=lambda p: p.width * p.height,
    )
    pos = (target.left, target.top, target.width, target.height)
    old_hash = sha256(target.image.blob).hexdigest()[:16]

    target._element.getparent().remove(target._element)
    slide.shapes.add_picture(str(new_visual), pos[0], pos[1], width=pos[2], height=pos[3])
    prs.save(str(OUT_PPTX))
    print(f"old_hash={old_hash}")
    print(f"new_visual={new_visual}")
    print(f"out_pptx={OUT_PPTX}")


def make_preview() -> None:
    bg = Image.open(ASSET_DIR / "slide_03_background.png").convert("RGBA")
    layers = [
        ("slide_03_title.png", (105, 74, 1500, 150)),
        ("slide_03_card_1.png", (110, 300, 555, 250)),
        ("slide_03_card_2.png", (110, 610, 555, 250)),
        ("slide_03_positioning_visual.png", (820, 310, 980, 610)),
        ("slide_03_pill_1.png", (115, 945, 0, 0)),
        ("slide_03_pill_2.png", (0, 945, 0, 0)),
        ("slide_03_pill_3.png", (0, 945, 0, 0)),
        ("slide_03_pill_4.png", (0, 945, 0, 0)),
    ]
    x = 115
    for i, (name, pos) in enumerate(layers):
        im = Image.open(ASSET_DIR / name).convert("RGBA")
        if name.startswith("slide_03_pill"):
            bg.alpha_composite(im, (x, 945))
            x += im.width + 22
            continue
        bg.alpha_composite(im.resize((pos[2], pos[3])), (pos[0], pos[1]))
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    bg.convert("RGB").save(PREVIEW)


def main() -> None:
    visual = make_visual()
    replace_slide3_visual(visual)
    make_preview()


if __name__ == "__main__":
    main()
