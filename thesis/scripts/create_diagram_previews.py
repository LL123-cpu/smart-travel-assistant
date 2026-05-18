# -*- coding: utf-8 -*-
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "assets" / "diagram_preview"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def get_font(size, bold=False):
    candidates = [
        Path(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path(r"C:\Windows\Fonts\simsun.ttc"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def text_size(draw, text, font):
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0], box[3] - box[1]


def centered_text(draw, box, text, font, fill="black", line_spacing=6):
    x1, y1, x2, y2 = box
    lines = text.split("\n")
    sizes = [text_size(draw, line, font) for line in lines]
    total_h = sum(h for _, h in sizes) + line_spacing * (len(lines) - 1)
    y = y1 + (y2 - y1 - total_h) / 2
    for line, (w, h) in zip(lines, sizes):
        draw.text((x1 + (x2 - x1 - w) / 2, y), line, font=font, fill=fill)
        y += h + line_spacing


def plain_box(draw, box, text, font, fill="#FFFFFF", outline="#000000", width=3):
    draw.rectangle(box, fill=fill, outline=outline, width=width)
    centered_text(draw, box, text, font)


def ellipse_box(draw, box, text, font, fill="#FFFFFF", outline="#000000", width=3):
    draw.ellipse(box, fill=fill, outline=outline, width=width)
    centered_text(draw, box, text, font)


def diamond(draw, box, text, font, fill="#FFFFFF", outline="#000000", width=3):
    x1, y1, x2, y2 = box
    points = [
        ((x1 + x2) / 2, y1),
        (x2, (y1 + y2) / 2),
        ((x1 + x2) / 2, y2),
        (x1, (y1 + y2) / 2),
    ]
    draw.polygon(points, fill=fill)
    for start, end in zip(points, points[1:] + points[:1]):
        draw.line([start, end], fill=outline, width=width)
    centered_text(draw, box, text, font)


def title(draw, canvas_width, text):
    font = get_font(34, bold=True)
    w, _ = text_size(draw, text, font)
    draw.text(((canvas_width - w) / 2, 28), text, font=font, fill="black")


def attr_box(draw, center, text, font):
    cx, cy = center
    w = max(150, text_size(draw, text, font)[0] + 58)
    h = 58
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def draw_entity_cluster(draw, box, entity, attrs):
    entity_font = get_font(24, bold=True)
    attr_font = get_font(18)
    plain_box(draw, box, entity, entity_font, fill="#F8FAFC")

    x1, y1, x2, y2 = box
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2
    slots = [
        ("top", (cx, y1 - 64)),
        ("left", (x1 - 88, y1 + 18)),
        ("left", (x1 - 88, y2 - 18)),
        ("right", (x2 + 88, y1 + 18)),
        ("right", (x2 + 88, y2 - 18)),
        ("bottom", (cx, y2 + 64)),
    ]

    selected = slots[: len(attrs)]
    if len(attrs) == 4:
        selected = [slots[0], slots[1], slots[3], slots[5]]

    for attr, (slot, center) in zip(attrs, selected):
        abox = attr_box(draw, center, attr, attr_font)
        ellipse_box(draw, abox, attr, attr_font)
        ax1, ay1, ax2, ay2 = abox
        acx = (ax1 + ax2) / 2
        acy = (ay1 + ay2) / 2
        if slot == "top":
            start, end = (acx, ay2), (cx, y1)
        elif slot == "bottom":
            start, end = (acx, ay1), (cx, y2)
        elif slot == "left":
            start, end = (ax2, acy), (x1, acy)
        else:
            start, end = (ax1, acy), (x2, acy)
        draw.line([start, end], fill="black", width=2)


def create_entity_attr_preview():
    path = OUT_DIR / "entity_attr_preview.png"
    img = Image.new("RGB", (1800, 1150), "white")
    draw = ImageDraw.Draw(img)
    title(draw, 1800, "核心实体属性图")

    draw_entity_cluster(
        draw,
        (390, 255, 630, 375),
        "用户",
        ["user_id", "preference", "level", "location"],
    )
    draw_entity_cluster(
        draw,
        (1170, 255, 1410, 375),
        "景点",
        ["id", "name", "city", "ticket_price", "open_time", "description"],
    )
    draw_entity_cluster(
        draw,
        (390, 725, 630, 845),
        "攻略",
        ["id", "title", "category", "access_level", "author_id", "chunks"],
    )
    draw_entity_cluster(
        draw,
        (1170, 725, 1410, 845),
        "行程计划",
        ["destination", "days", "budget", "theme", "answer_text", "generated_time"],
    )
    img.save(path)
    return path


def create_er_preview():
    path = OUT_DIR / "er_diagram_preview.png"
    img = Image.new("RGB", (1600, 980), "white")
    draw = ImageDraw.Draw(img)
    title(draw, 1600, "系统整体 E-R 图（概念层）")

    entity_font = get_font(26, bold=True)
    rel_font = get_font(22, bold=True)
    card_font = get_font(20, bold=True)

    user = (140, 220, 360, 300)
    plan = (1240, 220, 1460, 300)
    guide = (140, 700, 360, 780)
    spot = (1240, 700, 1460, 780)
    gen = (680, 195, 820, 325)
    upload = (180, 430, 320, 560)
    include = (1280, 430, 1420, 560)
    relate = (680, 675, 820, 805)

    plain_box(draw, user, "用户", entity_font, fill="#FFF7ED")
    plain_box(draw, plan, "行程计划", entity_font, fill="#EEF2FF")
    plain_box(draw, guide, "攻略", entity_font, fill="#FCE7F3")
    plain_box(draw, spot, "景点", entity_font, fill="#ECFDF5")

    diamond(draw, gen, "生成", rel_font)
    diamond(draw, upload, "上传", rel_font)
    diamond(draw, include, "包含", rel_font)
    diamond(draw, relate, "关联", rel_font)

    # 关系线沿四边布置，避免在画布中心交叉。
    draw.line([(360, 260), (680, 260)], fill="black", width=3)
    draw.line([(820, 260), (1240, 260)], fill="black", width=3)
    draw.line([(250, 300), (250, 430)], fill="black", width=3)
    draw.line([(250, 560), (250, 700)], fill="black", width=3)
    draw.line([(1350, 300), (1350, 430)], fill="black", width=3)
    draw.line([(1350, 560), (1350, 700)], fill="black", width=3)
    draw.line([(360, 740), (680, 740)], fill="black", width=3)
    draw.line([(820, 740), (1240, 740)], fill="black", width=3)

    for pos, label in [
        ((390, 230), "1"),
        ((1210, 230), "n"),
        ((220, 330), "1"),
        ((220, 650), "n"),
        ((1370, 330), "1"),
        ((1370, 650), "n"),
        ((390, 710), "n"),
        ((1210, 710), "n"),
    ]:
        draw.text(pos, label, font=card_font, fill="#DC2626")

    img.save(path)
    return path


def create_er_line_preview():
    path = OUT_DIR / "er_diagram_line_preview.png"
    img = Image.new("RGB", (1600, 980), "white")
    draw = ImageDraw.Draw(img)
    title(draw, 1600, "系统整体 E-R 图（概念层）")

    entity_font = get_font(26, bold=True)
    rel_font = get_font(22, bold=True)
    card_font = get_font(20, bold=True)

    user_box = (120, 360, 330, 440)
    plan_box = (640, 160, 900, 240)
    guide_box = (1220, 360, 1430, 440)
    spot_box = (640, 650, 900, 730)
    generate_box = (410, 220, 560, 330)
    upload_box = (1040, 220, 1190, 330)
    include_box = (700, 350, 850, 460)
    relate_box = (980, 520, 1130, 630)

    plain_box(draw, user_box, "用户", entity_font, fill="#FFF7ED")
    plain_box(draw, plan_box, "行程计划", entity_font, fill="#EEF2FF")
    plain_box(draw, guide_box, "攻略", entity_font, fill="#FCE7F3")
    plain_box(draw, spot_box, "景点", entity_font, fill="#ECFDF5")

    diamond(draw, generate_box, "生成", rel_font)
    diamond(draw, upload_box, "上传", rel_font)
    diamond(draw, include_box, "包含", rel_font)
    diamond(draw, relate_box, "关联", rel_font)

    # 保留原图布局，仅将用户到“上传”的长斜线改为上方折线，避免穿过“包含”关系线。
    draw.line([(330, 400), (410, 275)], fill="black", width=3)
    draw.line([(560, 275), (640, 200)], fill="black", width=3)
    draw.line([(225, 360), (225, 125), (1040, 125), (1040, 275)], fill="black", width=3, joint="curve")
    draw.line([(1190, 275), (1220, 400)], fill="black", width=3)
    draw.line([(770, 240), (775, 350)], fill="black", width=3)
    draw.line([(770, 460), (770, 650)], fill="black", width=3)
    draw.line([(1330, 440), (1130, 575)], fill="black", width=3)
    draw.line([(980, 575), (900, 690)], fill="black", width=3)

    for pos, label in [
        ((360, 305), "1"),
        ((590, 210), "n"),
        ((245, 315), "1"),
        ((1010, 145), "n"),
        ((815, 300), "1"),
        ((815, 605), "n"),
        ((1150, 500), "n"),
        ((930, 640), "n"),
    ]:
        draw.text(pos, label, font=card_font, fill="#DC2626")

    img.save(path)
    return path


if __name__ == "__main__":
    print(create_entity_attr_preview())
    print(create_er_preview())
    print(create_er_line_preview())
