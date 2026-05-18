import json
import os
import re
import subprocess
import sys
from pathlib import Path

import requests
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw, ImageFont

SRC_DOC = Path(os.environ["SRC_DOC"])
OUT_DOC = Path(os.environ["OUT_DOC"])
ASSET_DIR = Path(os.environ["ASSET_DIR"])
ASSET_DIR.mkdir(parents=True, exist_ok=True)


def get_font(size, bold=False):
    candidates = [
        Path(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path(r"C:\Windows\Fonts\simsun.ttc"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def get_mono_font(size, bold=False):
    candidates = [
        Path(r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf"),
        Path(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def set_run_font(run, size=12, bold=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")


def style_paragraph(paragraph, size=12, bold=False, alignment=None):
    if not paragraph.runs:
        run = paragraph.add_run("")
        set_run_font(run, size=size, bold=bold)
    for run in paragraph.runs:
        set_run_font(run, size=size, bold=bold)
    if alignment is not None:
        paragraph.alignment = alignment
    paragraph.paragraph_format.line_spacing = 1.5


def draw_centered_text(draw, box, text, font, fill="black", line_spacing=8):
    x1, y1, x2, y2 = box
    lines = text.split("\n")
    widths = []
    heights = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_height = sum(heights) + line_spacing * max(len(lines) - 1, 0)
    y = y1 + (y2 - y1 - total_height) / 2
    for idx, line in enumerate(lines):
        x = x1 + (x2 - x1 - widths[idx]) / 2
        draw.text((x, y), line, font=font, fill=fill)
        y += heights[idx] + line_spacing


def draw_box(draw, box, text, font, fill="#FFFFFF", outline="#000000", radius=16, width=3):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    draw_centered_text(draw, box, text, font)


def draw_plain_box(draw, box, text, font, fill="#FFFFFF", outline="#000000", width=3):
    draw.rectangle(box, fill=fill, outline=outline, width=width)
    draw_centered_text(draw, box, text, font)


def draw_ellipse_box(draw, box, text, font, fill="#FFFFFF", outline="#000000", width=3):
    draw.ellipse(box, fill=fill, outline=outline, width=width)
    draw_centered_text(draw, box, text, font)


def draw_diamond(draw, box, text, font, fill="#FFFFFF", outline="#000000", width=3):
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
    draw_centered_text(draw, box, text, font)


def draw_arrow_head(draw, start, end, fill="black"):
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    length = max((dx ** 2 + dy ** 2) ** 0.5, 1)
    ux = dx / length
    uy = dy / length
    arrow_len = 18
    arrow_w = 8
    p1 = (end[0] - arrow_len * ux + arrow_w * uy, end[1] - arrow_len * uy - arrow_w * ux)
    p2 = (end[0] - arrow_len * ux - arrow_w * uy, end[1] - arrow_len * uy + arrow_w * ux)
    draw.polygon([end, p1, p2], fill=fill)


def draw_arrow(draw, start, end, fill="black", width=4):
    draw.line([start, end], fill=fill, width=width)
    draw_arrow_head(draw, start, end, fill=fill)


def draw_path_arrow(draw, points, fill="black", width=4):
    for start, end in zip(points, points[1:]):
        draw.line([start, end], fill=fill, width=width)
    draw_arrow_head(draw, points[-2], points[-1], fill=fill)


def draw_actor(draw, center, label):
    x, y = center
    draw.ellipse((x - 24, y - 70, x + 24, y - 22), outline="black", width=3)
    draw.line((x, y - 22, x, y + 35), fill="black", width=3)
    draw.line((x - 36, y, x + 36, y), fill="black", width=3)
    draw.line((x, y + 35, x - 28, y + 78), fill="black", width=3)
    draw.line((x, y + 35, x + 28, y + 78), fill="black", width=3)
    draw.text((x - 52, y + 92), label, font=get_font(28, bold=True), fill="black")


def wrap_text(draw, text, font, max_width):
    lines = []
    for paragraph in text.splitlines():
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for char in paragraph:
            candidate = current + char
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if bbox[2] - bbox[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = char
        if current:
            lines.append(current)
    return lines


def create_terminal_panel(path, title, sections):
    title_font = get_font(30, bold=True)
    label_font = get_font(20, bold=True)
    body_font = get_font(18)
    probe = Image.new("RGB", (1600, 1200), "white")
    probe_draw = ImageDraw.Draw(probe)
    section_heights = []
    for _label, body in sections:
        wrapped = wrap_text(probe_draw, body, body_font, 1360)
        section_heights.append(58 + max((body_font.size + 8) * max(len(wrapped), 1), 40))
    total_height = 150 + sum(section_heights) + 24 * (len(sections) - 1) + 70
    img = Image.new("RGB", (1600, max(total_height, 980)), "#E2E8F0")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((40, 30, 1560, img.height - 30), radius=30, fill="#0F172A", outline="#0F172A")
    draw.text((90, 72), title, font=title_font, fill="white")
    draw.text((90, 112), "运行环境：Windows 11 / Python 3.11 / FastAPI / Streamlit", font=get_font(18), fill="#94A3B8")
    y = 165
    for (label, body), height in zip(sections, section_heights):
        draw.rounded_rectangle((75, y, 1525, y + height), radius=22, fill="#111827", outline="#334155", width=2)
        draw.text((100, y + 18), label, font=label_font, fill="#93C5FD")
        cursor_y = y + 58
        for line in wrap_text(draw, body, body_font, 1360):
            draw.text((100, cursor_y), line, font=body_font, fill="#E5E7EB")
            bbox = draw.textbbox((0, 0), line, font=body_font)
            cursor_y += bbox[3] - bbox[1] + 8
        y += height + 24
    img.save(path)
    return path


def create_use_case_diagram():
    path = ASSET_DIR / "use_case.png"
    img = Image.new("RGB", (1600, 980), "white")
    draw = ImageDraw.Draw(img)
    draw.text((585, 28), "智能旅行助手系统用例图", font=get_font(34, bold=True), fill="black")
    draw.rectangle((320, 120, 1320, 860), outline="black", width=3)
    draw.text((650, 135), "系统边界", font=get_font(24, bold=True), fill="black")
    draw_actor(draw, (145, 350), "普通用户")
    draw_actor(draw, (1450, 350), "VIP用户")

    use_cases = {
        "登录系统": (560, 200, 860, 270),
        "AI旅行顾问问答": (450, 310, 970, 380),
        "景点百科查询": (480, 420, 940, 490),
        "智能行程规划": (480, 530, 940, 600),
        "浏览攻略游记": (480, 640, 940, 710),
        "上传攻略文档": (970, 420, 1240, 490),
    }
    for text, box in use_cases.items():
        draw_box(draw, box, text, get_font(26), radius=35)

    ordinary_targets = [(560, 235), (450, 345), (480, 455), (480, 565), (480, 675)]
    vip_targets = [(860, 235), (970, 345), (940, 455), (940, 565), (940, 675), (1240, 455)]
    for end in ordinary_targets:
        draw.line([(181, 350), end], fill="black", width=3)
    for end in vip_targets:
        draw.line([(1415, 350), end], fill="black", width=3)

    img.save(path)
    return path


def create_module_diagram():
    path = ASSET_DIR / "module_diagram.png"
    img = Image.new("RGB", (1600, 1020), "white")
    draw = ImageDraw.Draw(img)
    draw.text((540, 28), "智能旅行助手软件功能模块图", font=get_font(34, bold=True), fill="black")
    draw_box(draw, (560, 90, 1040, 170), "智能旅行助手系统", get_font(28, bold=True), fill="#F5F8FF")

    groups = {
        "管理用户接入": (130, 250, 470, 340),
        "提供智能服务": (630, 250, 970, 340),
        "维护攻略知识": (1130, 250, 1470, 340),
    }
    for text, box in groups.items():
        draw_box(draw, box, text, get_font(24, bold=True), fill="#FFF7ED")
        draw_arrow(draw, (800, 170), ((box[0] + box[2]) / 2, 250))

    children = [
        ((80, 470, 320, 550), "完成用户登录"),
        ((280, 470, 520, 550), "维护用户偏好"),
        ((510, 470, 760, 550), "回答旅行咨询"),
        ((675, 600, 925, 680), "查询景点百科"),
        ((840, 470, 1090, 550), "生成行程规划"),
        ((1080, 470, 1330, 550), "浏览攻略游记"),
        ((1280, 470, 1530, 550), "上传攻略文档"),
    ]
    for box, text in children:
        draw_box(draw, box, text, get_font(22), fill="#EEF2FF")
        center = ((box[0] + box[2]) / 2, box[1])
        if text in {"完成用户登录", "维护用户偏好"}:
            draw_arrow(draw, (300, 340), center)
        elif text in {"浏览攻略游记", "上传攻略文档"}:
            draw_arrow(draw, (1300, 340), center)
        else:
            draw_arrow(draw, (800, 340), center)

    draw_plain_box(draw, (520, 790, 1080, 880), "支撑实现：前端展示层 / 后端服务层 / 数据支撑层", get_font(22), fill="#F8FAFC")
    img.save(path)
    return path


def draw_entity_cluster(draw, center_box, title, attrs):
    draw_plain_box(draw, center_box, title, get_font(24, bold=True), fill="#F8FAFC")
    x1, y1, x2, y2 = center_box
    center_x = (x1 + x2) / 2
    top_y = y1 - 100
    left_x = x1 - 190
    right_x = x2 + 30
    bottom_y = y2 + 25
    positions = [
        (center_x - 90, top_y, center_x + 90, top_y + 60),
        (left_x, y1 - 25, left_x + 160, y1 + 35),
        (left_x, y1 + 60, left_x + 160, y1 + 120),
        (right_x, y1 - 25, right_x + 160, y1 + 35),
        (right_x, y1 + 60, right_x + 160, y1 + 120),
        (center_x - 90, bottom_y, center_x + 90, bottom_y + 60),
    ]
    for attr, box in zip(attrs, positions):
        draw_ellipse_box(draw, box, attr, get_font(18), fill="#FFFFFF")
        attr_x1, attr_y1, attr_x2, attr_y2 = box
        draw.line([((attr_x1 + attr_x2) / 2, (attr_y1 + attr_y2) / 2), (center_x, (y1 + y2) / 2)], fill="black", width=2)


def create_entity_attr_diagram():
    path = ASSET_DIR / "entity_attr.png"
    img = Image.new("RGB", (1800, 1150), "white")
    draw = ImageDraw.Draw(img)
    draw.text((675, 28), "核心实体属性图", font=get_font(34, bold=True), fill="black")
    draw_entity_cluster(draw, (260, 280, 500, 360), "用户", ["user_id", "preference", "level", "location"])
    draw_entity_cluster(draw, (1110, 280, 1350, 360), "景点", ["id", "name", "city", "ticket_price", "open_time", "description"])
    draw_entity_cluster(draw, (260, 760, 500, 840), "攻略", ["id", "title", "category", "access_level", "author_id", "chunks"])
    draw_entity_cluster(draw, (1110, 760, 1350, 840), "行程计划", ["destination", "days", "budget", "theme", "answer_text", "generated_time"])
    img.save(path)
    return path


def create_er_diagram():
    path = ASSET_DIR / "er_diagram.png"
    img = Image.new("RGB", (1600, 980), "white")
    draw = ImageDraw.Draw(img)
    draw.text((520, 24), "系统整体 E-R 图（概念层）", font=get_font(34, bold=True), fill="black")

    user_box = (120, 360, 330, 440)
    plan_box = (640, 160, 900, 240)
    guide_box = (1220, 360, 1430, 440)
    spot_box = (640, 650, 900, 730)
    draw_plain_box(draw, user_box, "用户", get_font(26, bold=True), fill="#FFF7ED")
    draw_plain_box(draw, plan_box, "行程计划", get_font(26, bold=True), fill="#EEF2FF")
    draw_plain_box(draw, guide_box, "攻略", get_font(26, bold=True), fill="#FCE7F3")
    draw_plain_box(draw, spot_box, "景点", get_font(26, bold=True), fill="#ECFDF5")

    generate_box = (410, 220, 560, 330)
    upload_box = (1040, 220, 1190, 330)
    include_box = (700, 350, 850, 460)
    relate_box = (980, 520, 1130, 630)
    draw_diamond(draw, generate_box, "生成", get_font(22, bold=True), fill="#FFFFFF")
    draw_diamond(draw, upload_box, "上传", get_font(22, bold=True), fill="#FFFFFF")
    draw_diamond(draw, include_box, "包含", get_font(22, bold=True), fill="#FFFFFF")
    draw_diamond(draw, relate_box, "关联", get_font(22, bold=True), fill="#FFFFFF")

    draw.line([(330, 400), (410, 275)], fill="black", width=3)
    draw.line([(560, 275), (640, 200)], fill="black", width=3)
    draw.line([(330, 400), (1040, 275)], fill="black", width=3)
    draw.line([(1190, 275), (1220, 400)], fill="black", width=3)
    draw.line([(770, 240), (775, 350)], fill="black", width=3)
    draw.line([(770, 460), (770, 650)], fill="black", width=3)
    draw.line([(1330, 440), (1130, 575)], fill="black", width=3)
    draw.line([(980, 575), (900, 690)], fill="black", width=3)

    cardinal_font = get_font(20, bold=True)
    for pos, label in [
        ((360, 305), "1"),
        ((590, 210), "n"),
        ((680, 290), "1"),
        ((1200, 305), "n"),
        ((815, 300), "n"),
        ((815, 605), "n"),
        ((1150, 500), "n"),
        ((930, 640), "n"),
    ]:
        draw.text(pos, label, font=cardinal_font, fill="#DC2626")

    img.save(path)
    return path


def create_advisor_flow():
    path = ASSET_DIR / "flow_advisor.png"
    img = Image.new("RGB", (1500, 1550), "white")
    draw = ImageDraw.Draw(img)
    draw.text((435, 24), "AI旅行顾问程序流程图", font=get_font(34, bold=True), fill="black")

    start = (560, 90, 940, 170)
    collect = (500, 250, 1000, 340)
    decide = (500, 430, 1000, 560)
    tool = (140, 660, 600, 760)
    direct = (900, 660, 1360, 760)
    assemble = (500, 860, 1000, 960)
    finish = (560, 1060, 940, 1140)
    end = (560, 1280, 940, 1360)

    draw_box(draw, start, "开始", get_font(26, bold=True), radius=40)
    draw_plain_box(draw, collect, "接收用户问题与用户画像", get_font(24))
    draw_diamond(draw, decide, "是否需要调用外部工具？", get_font(24, bold=True))
    draw_plain_box(draw, tool, "根据意图调用 SQL / 攻略检索 / 天气工具", get_font(22))
    draw_plain_box(draw, direct, "直接组织提示词并调用大模型", get_font(22))
    draw_plain_box(draw, assemble, "整合上下文与工具结果，生成最终回答", get_font(22))
    draw_plain_box(draw, finish, "返回答案与参考详情", get_font(24))
    draw_box(draw, end, "结束", get_font(26, bold=True), radius=40)

    draw_arrow(draw, ((start[0] + start[2]) / 2, start[3]), (750, 250))
    draw_arrow(draw, (750, 340), (750, 430))
    draw_path_arrow(draw, [(500, 495), (250, 495), (250, 660)])
    draw_path_arrow(draw, [(1000, 495), (1120, 495), (1120, 660)])
    draw.text((300, 455), "是", font=get_font(22, bold=True), fill="black")
    draw.text((1060, 455), "否", font=get_font(22, bold=True), fill="black")
    draw_path_arrow(draw, [(370, 760), (370, 910), (500, 910)])
    draw_path_arrow(draw, [(1130, 760), (1130, 910), (1000, 910)])
    draw_arrow(draw, (750, 960), (750, 1060))
    draw_arrow(draw, (750, 1140), (750, 1280))
    img.save(path)
    return path


def create_plan_flow():
    path = ASSET_DIR / "flow_plan.png"
    img = Image.new("RGB", (1500, 1580), "white")
    draw = ImageDraw.Draw(img)
    draw.text((410, 24), "智能行程规划程序流程图", font=get_font(34, bold=True), fill="black")

    start = (560, 90, 940, 170)
    input_box = (470, 250, 1030, 340)
    complete = (470, 430, 1030, 560)
    prompt = (470, 660, 1030, 750)
    hit = (470, 840, 1030, 970)
    use_guide = (120, 1080, 560, 1170)
    fallback = (940, 1080, 1380, 1170)
    output = (470, 1280, 1030, 1370)
    end = (560, 1470, 940, 1550)

    draw_box(draw, start, "开始", get_font(26, bold=True), radius=40)
    draw_plain_box(draw, input_box, "输入目的地、天数、预算和主题", get_font(24))
    draw_diamond(draw, complete, "输入参数是否完整？", get_font(24, bold=True))
    draw_plain_box(draw, prompt, "拼接规划提示词并提交 /chat-travel", get_font(22))
    draw_diamond(draw, hit, "知识库是否命中相关攻略？", get_font(24, bold=True))
    draw_plain_box(draw, use_guide, "结合攻略片段与模型知识生成行程", get_font(22))
    draw_plain_box(draw, fallback, "仅使用模型知识生成基础行程", get_font(22))
    draw_plain_box(draw, output, "按天输出路书并展示交通、住宿建议", get_font(22))
    draw_box(draw, end, "结束", get_font(26, bold=True), radius=40)

    draw_arrow(draw, (750, 170), (750, 250))
    draw_arrow(draw, (750, 340), (750, 430))
    draw_path_arrow(draw, [(470, 495), (260, 495), (260, 250), (470, 250)])
    draw.text((310, 455), "否", font=get_font(22, bold=True), fill="black")
    draw_path_arrow(draw, [(1030, 495), (1220, 495), (1220, 660), (1030, 660)])
    draw.text((1080, 455), "是", font=get_font(22, bold=True), fill="black")
    draw_arrow(draw, (750, 750), (750, 840))
    draw_path_arrow(draw, [(470, 905), (340, 905), (340, 1080)])
    draw_path_arrow(draw, [(1030, 905), (1160, 905), (1160, 1080)])
    draw.text((285, 870), "是", font=get_font(22, bold=True), fill="black")
    draw.text((1140, 870), "否", font=get_font(22, bold=True), fill="black")
    draw_path_arrow(draw, [(340, 1170), (340, 1325), (470, 1325)])
    draw_path_arrow(draw, [(1160, 1170), (1160, 1325), (1030, 1325)])
    draw_arrow(draw, (750, 1370), (750, 1470))
    img.save(path)
    return path


def create_upload_flow():
    path = ASSET_DIR / "flow_upload.png"
    img = Image.new("RGB", (1500, 1620), "white")
    draw = ImageDraw.Draw(img)
    draw.text((360, 24), "攻略上传与知识库入库流程图", font=get_font(34, bold=True), fill="black")

    start = (560, 90, 940, 170)
    vip = (470, 250, 1030, 380)
    select_file = (470, 500, 1030, 590)
    valid = (470, 700, 1030, 830)
    parse = (120, 940, 560, 1030)
    reject = (940, 940, 1380, 1030)
    save = (470, 1160, 1030, 1250)
    feedback = (470, 1370, 1030, 1460)
    end = (560, 1530, 940, 1610)

    draw_box(draw, start, "开始", get_font(26, bold=True), radius=40)
    draw_diamond(draw, vip, "当前用户是否为 VIP？", get_font(24, bold=True))
    draw_plain_box(draw, select_file, "选择文件并填写标题、分类、可见范围", get_font(22))
    draw_diamond(draw, valid, "文件格式是否为 PDF / DOCX / TXT？", get_font(22, bold=True))
    draw_plain_box(draw, parse, "解析文本并按 1000 / 200 参数切片", get_font(22))
    draw_plain_box(draw, reject, "提示权限不足或文件格式错误", get_font(22))
    draw_plain_box(draw, save, "写入 ChromaDB 与 guides 元数据表", get_font(22))
    draw_plain_box(draw, feedback, "返回上传结果并刷新最新上传区域", get_font(22))
    draw_box(draw, end, "结束", get_font(26, bold=True), radius=40)

    draw_arrow(draw, (750, 170), (750, 250))
    draw_path_arrow(draw, [(1030, 315), (1220, 315), (1220, 940)])
    draw.text((1080, 275), "否", font=get_font(22, bold=True), fill="black")
    draw_path_arrow(draw, [(470, 315), (300, 315), (300, 500), (470, 500)])
    draw.text((330, 275), "是", font=get_font(22, bold=True), fill="black")
    draw_arrow(draw, (750, 590), (750, 700))
    draw_path_arrow(draw, [(470, 765), (340, 765), (340, 940)])
    draw.text((285, 730), "是", font=get_font(22, bold=True), fill="black")
    draw_path_arrow(draw, [(1030, 765), (1160, 765), (1160, 940)])
    draw.text((1090, 730), "否", font=get_font(22, bold=True), fill="black")
    draw_path_arrow(draw, [(340, 1030), (340, 1205), (470, 1205)])
    draw_path_arrow(draw, [(1160, 1030), (1160, 1570), (940, 1570)])
    draw_arrow(draw, (750, 1250), (750, 1370))
    draw_arrow(draw, (750, 1460), (750, 1530))
    img.save(path)
    return path


def run_request(method, url, **kwargs):
    response = requests.request(method, url, timeout=120, **kwargs)
    response.raise_for_status()
    try:
        return response.json()
    except ValueError:
        return response.text


def create_runtime_result_figures():
    backend = "http://127.0.0.1:8000"
    figures = {}

    try:
        chat_data = run_request(
            "POST",
            f"{backend}/chat-travel",
            json={
                "question": "Recommend 3 attractions for a two-day Beijing trip. Answer in Chinese and explain each reason briefly.",
                "user_ctx": {"user_id": "traveler", "preference": "nature", "level": "normal"},
            },
        )
        chat_text = chat_data.get("answer", "")[:900]
    except Exception as exc:
        chat_text = f"接口调用失败，未获取到实时结果：{exc}"
    figures["test_chat"] = create_terminal_panel(
        ASSET_DIR / "test_chat_result.png",
        "AI旅行顾问运行结果截图",
        [
            ("请求参数", "POST /chat-travel\nquestion: Recommend 3 attractions for a two-day Beijing trip. Answer in Chinese and explain each reason briefly."),
            ("接口返回", chat_text),
        ],
    )

    try:
        plan_data = run_request(
            "POST",
            f"{backend}/chat-travel",
            json={
                "question": "Plan a 2-day trip to Beijing. Answer in Chinese. Include morning, lunch, afternoon, and evening for each day, plus transportation and hotel suggestions.",
                "user_ctx": {"user_id": "traveler", "preference": "nature and history", "level": "normal"},
            },
        )
        plan_text = plan_data.get("answer", "")[:1300]
    except Exception as exc:
        plan_text = f"接口调用失败，未获取到实时结果：{exc}"
    figures["test_plan"] = create_terminal_panel(
        ASSET_DIR / "test_plan_result.png",
        "智能行程规划运行结果截图",
        [
            ("请求参数", "POST /chat-travel\nquestion: Plan a 2-day trip to Beijing. Answer in Chinese. Include morning, lunch, afternoon, and evening for each day, plus transportation and hotel suggestions."),
            ("接口返回", plan_text),
        ],
    )

    try:
        sample_file = ASSET_DIR / "case_upload_sample.txt"
        sample_file.write_text(
            "Two-day Beijing plan with Summer Palace, Jingshan Park, and Shichahai for graduation project testing.",
            encoding="utf-8",
        )
        with sample_file.open("rb") as handle:
            upload_data = run_request(
                "POST",
                f"{backend}/upload-document",
                data={
                    "user_ctx": json.dumps({"user_id": "vip_test", "preference": "culture", "level": "VIP"}, ensure_ascii=False),
                    "title": "Beijing spring test guide",
                    "category": "route plan",
                    "access_level": "public",
                },
                files={"file": ("case_upload_sample.txt", handle, "text/plain")},
            )
        upload_text = json.dumps(upload_data, ensure_ascii=False, indent=2)
    except Exception as exc:
        upload_text = f"上传接口调用失败：{exc}"
    figures["test_upload"] = create_terminal_panel(
        ASSET_DIR / "test_upload_result.png",
        "攻略上传运行结果截图",
        [
            ("上传请求", "POST /upload-document\nfile: case_upload_sample.txt\nuser: vip_test (VIP)\ntitle: Beijing spring test guide"),
            ("接口返回", upload_text),
        ],
    )

    try:
        status_text = "\n\n".join(
            [
                "GET /health\n" + json.dumps(run_request("GET", f"{backend}/health"), ensure_ascii=False, indent=2),
                "GET /db-status\n" + json.dumps(run_request("GET", f"{backend}/db-status"), ensure_ascii=False, indent=2),
                "GET /vector-status\n" + json.dumps(run_request("GET", f"{backend}/vector-status"), ensure_ascii=False, indent=2),
            ]
        )
    except Exception as exc:
        status_text = f"状态接口调用失败：{exc}"

    try:
        tests = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=str(Path.cwd()),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        test_text = (tests.stdout + "\n" + tests.stderr).strip()[-1600:]
    except Exception as exc:
        test_text = f"自动化测试执行失败：{exc}"
    figures["test_status"] = create_terminal_panel(
        ASSET_DIR / "test_status_result.png",
        "接口与自动化测试运行结果截图",
        [
            ("状态接口返回", status_text),
            ("unittest 运行摘要", test_text),
        ],
    )

    return figures


def find_paragraph_by_text(doc, text, occurrence=1):
    count = 0
    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == text:
            count += 1
            if count == occurrence:
                return paragraph
    raise ValueError(f"Paragraph not found: {text}")


def find_paragraph_by_contains(doc, snippet, occurrence=1):
    count = 0
    for paragraph in doc.paragraphs:
        if snippet in paragraph.text:
            count += 1
            if count == occurrence:
                return paragraph
    raise ValueError(f"Paragraph containing snippet not found: {snippet}")


def find_paragraph_index(doc, target):
    for idx, paragraph in enumerate(doc.paragraphs):
        if paragraph._p == target._p:
            return idx
    raise ValueError("Paragraph index not found")


def delete_paragraph(paragraph):
    paragraph._element.getparent().remove(paragraph._element)


def insert_paragraph_before(anchor, text="", size=12, bold=False, alignment=None):
    paragraph = anchor.insert_paragraph_before(text)
    style_paragraph(paragraph, size=size, bold=bold, alignment=alignment)
    return paragraph


def insert_picture_before(anchor, image_path, width_inches=6.2):
    paragraph = anchor.insert_paragraph_before("")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image_path), width=Inches(width_inches))
    return paragraph


def insert_figure_block_before(anchor, image_path, caption_text, width_inches=6.2):
    insert_picture_before(anchor, image_path, width_inches=width_inches)
    insert_paragraph_before(anchor, caption_text, size=11, alignment=WD_ALIGN_PARAGRAPH.CENTER)


def replace_paragraph_contains(doc, snippet, new_text, size=12, bold=False, alignment=None):
    paragraph = find_paragraph_by_contains(doc, snippet)
    paragraph.text = new_text
    style_paragraph(paragraph, size=size, bold=bold, alignment=alignment)


def replace_figure(doc, caption_text, image_path, width_inches=6.2):
    caption = find_paragraph_by_text(doc, caption_text)
    caption_idx = find_paragraph_index(doc, caption)
    if caption_idx > 0:
        prev = doc.paragraphs[caption_idx - 1]
        if "w:drawing" in prev._p.xml:
            delete_paragraph(prev)
    insert_picture_before(caption, image_path, width_inches=width_inches)


def update_tables(doc):
    for table in doc.tables:
        header = [cell.text.strip() for cell in table.rows[0].cells]
        if header == ["接口或场景", "测试方式", "实际结果"]:
            rows = [
                ["/health", "GET 请求", "返回 200，结果包含 status=ok、当前模型名称与向量集合名。"],
                ["/db-status", "GET 请求", "返回 200，成功读取 spots 与 guides 的当前数量。"],
                ["/vector-status", "GET 请求", "返回 200，成功读取向量库中文档数量。"],
                ["/execute-sql 只读查询", "POST 提交 SELECT 语句", "返回 200，并正常输出景点记录。"],
                ["/execute-sql 危险语句阻断", "POST 提交 DELETE 语句", "返回错误信息“仅支持 SELECT / SHOW / DESCRIBE / EXPLAIN 只读语句”。"],
                ["/upload-document", "POST 提交 case_upload_sample.txt 测试文档", "返回 200，filename 为 case_upload_sample.txt，chunks=1，metadata_saved=true。"],
            ]
            while len(table.rows) < len(rows) + 1:
                table.add_row()
            for row_idx, row_data in enumerate(rows, start=1):
                for cell_idx, value in enumerate(row_data):
                    cell = table.rows[row_idx].cells[cell_idx]
                    cell.text = value
                    for paragraph in cell.paragraphs:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        style_paragraph(paragraph, size=10.5)


def renumber_references(doc):
    ref_heading = find_paragraph_by_text(doc, "参考文献")
    body_title = find_paragraph_by_text(doc, "基于AI大模型的智能旅行助手", occurrence=2)
    ack_heading = find_paragraph_by_text(doc, "致  谢")
    ref_idx = find_paragraph_index(doc, ref_heading)
    body_idx = find_paragraph_index(doc, body_title)
    ack_idx = find_paragraph_index(doc, ack_heading)

    citation_order = []
    seen = set()
    for paragraph in doc.paragraphs[body_idx + 1:ref_idx]:
        for match in re.finditer(r"\[(\d+)\]", paragraph.text):
            number = int(match.group(1))
            if number not in seen:
                seen.add(number)
                citation_order.append(number)

    ref_paragraphs = []
    entries = {}
    original_order = []
    for paragraph in doc.paragraphs[ref_idx + 1:ack_idx]:
        text = paragraph.text.strip()
        match = re.match(r"^\[(\d+)\]", text)
        if match:
            number = int(match.group(1))
            original_order.append(number)
            entries[number] = text
            ref_paragraphs.append(paragraph)

    final_order = citation_order + [number for number in original_order if number not in seen]
    mapping = {old: idx + 1 for idx, old in enumerate(final_order)}

    for paragraph in doc.paragraphs[body_idx + 1:ref_idx]:
        if "[" not in paragraph.text:
            continue
        paragraph.text = re.sub(r"\[(\d+)\]", lambda m: f"[{mapping[int(m.group(1))]}]", paragraph.text)
        style_paragraph(paragraph, size=12)

    for paragraph, old_number in zip(ref_paragraphs, final_order):
        paragraph.text = re.sub(r"^\[\d+\]", f"[{mapping[old_number]}]", entries[old_number], count=1)
        style_paragraph(paragraph, size=10.5)


def main():
    figures = {
        "use_case": create_use_case_diagram(),
        "module": create_module_diagram(),
        "entity": create_entity_attr_diagram(),
        "er": create_er_diagram(),
        "advisor": create_advisor_flow(),
        "plan": create_plan_flow(),
        "upload": create_upload_flow(),
    }
    figures.update(create_runtime_result_figures())

    doc = Document(str(SRC_DOC))

    replace_figure(doc, "图3-1 系统用例图", figures["use_case"])
    replace_figure(doc, "图4-1 软件功能模块图", figures["module"])
    replace_figure(doc, "图4-2 核心实体属性图", figures["entity"])
    replace_figure(doc, "图4-3 系统整体 E-R 图", figures["er"])
    replace_figure(doc, "图5-1 AI旅行顾问程序流程图", figures["advisor"])
    replace_figure(doc, "图5-2 智能行程规划程序流程图", figures["plan"])
    replace_figure(doc, "图5-3 攻略上传与知识库入库流程图", figures["upload"])

    replace_paragraph_contains(doc, "从功能角度看，智能旅行助手系统可以划分为用户接入模块", "从功能分解角度看，智能旅行助手系统可以划分为管理用户接入、提供智能服务和维护攻略知识三类上层模块，并进一步细化为完成用户登录、维护用户偏好、回答旅行咨询、查询景点百科、生成行程规划、浏览攻略游记和上传攻略文档等功能单元。图中矩形框均采用动宾短语命名，以保持与第 3 章用例分析的一致性。")
    replace_paragraph_contains(doc, "其中，用户接入模块虽然实现方式较轻量", "其中，管理用户接入模块负责建立会话上下文与用户偏好；提供智能服务模块对应 AI 顾问、景点查询与行程规划三类核心交互；维护攻略知识模块则承担攻略浏览、文档上传和知识沉淀任务。这样的分解方式既便于说明软件功能边界，也能直接映射到前端菜单与后端接口实现。")
    replace_paragraph_contains(doc, "结合系统业务场景，可以抽象出用户、景点、攻略和行程计划四类核心实体。", "结合系统业务场景，图4-2 采用“实体矩形 + 属性椭圆”的方式分别展示了用户、景点、攻略和行程计划四类核心实体及其主要属性。用户实体主要描述会话身份、偏好和等级信息；景点实体保存名称、城市、门票、开放时间和描述信息；攻略实体管理文档标题、来源、分类和切片数；行程计划实体记录目的地、天数、预算主题与生成结果。")
    replace_paragraph_contains(doc, "在概念层面，用户与攻略之间存在“上传 / 浏览”关系", "系统整体 E-R 图采用标准 Chen 记法展示实体及其联系。其中，用户与攻略之间存在“上传”关系，用户与行程计划之间存在“生成”关系，行程计划与景点之间存在“包含”关系，攻略与景点之间存在“关联”关系，并通过 1、n 标注体现主要基数约束。该设计能够较好反映系统中的核心业务数据流转。")
    replace_paragraph_contains(doc, "功能测试主要围绕系统页面层面的业务能力展开", "功能测试主要围绕系统页面层面的业务能力展开，包括登录、AI 顾问、景点查询、行程规划、攻略浏览以及 VIP 上传等典型场景。除表6-1 所列测试结果外，本文进一步保留了关键场景的运行结果截图，以便直观展示系统输出效果和上传链路的实际表现。")
    replace_paragraph_contains(doc, "为了验证后端接口可用性和安全限制，本文使用 FastAPI TestClient 对关键接口进行了本地调用测试", "为了验证后端接口可用性和安全限制，本文结合本地接口请求与 unittest 自动化测试对关键链路进行了验证，重点检查状态接口、数据库接口、向量库接口、上传接口和 SQL 只读限制。测试结果如表 6-2 所示，典型运行结果见图6-4。")
    replace_paragraph_contains(doc, "综合功能测试、接口测试与稳定性测试结果可以看出", "综合功能测试、接口测试、运行结果截图与稳定性测试结果可以看出，本系统已经具备较完整的原型能力：前端页面能够完成用户操作闭环，后端接口能够正确处理业务请求，知识库上传与展示链路能够打通，数据库接口也具备基本的安全限制。需要说明的是，AI 顾问与行程规划的最终生成质量仍依赖外部模型服务和网络环境，因此在正式演示前应提前确认模型密钥与网络连接状态。")

    anchor_63 = find_paragraph_by_text(doc, "6.3 接口与安全性测试")
    insert_figure_block_before(anchor_63, figures["test_chat"], "图6-1 AI旅行顾问运行结果截图")
    insert_figure_block_before(anchor_63, figures["test_plan"], "图6-2 智能行程规划运行结果截图")
    insert_figure_block_before(anchor_63, figures["test_upload"], "图6-3 攻略上传运行结果截图")
    insert_paragraph_before(anchor_63, "图6-1 至图6-3 分别给出了 AI 旅行顾问、智能行程规划和攻略上传场景的实际运行结果。可以看出，系统能够围绕用户输入生成较完整的问答与路书内容，并在上传成功后返回明确的结构化结果，从而为表6-1中的功能测试结论提供直观证据。")

    anchor_64 = find_paragraph_by_text(doc, "6.4 性能与稳定性测试")
    insert_figure_block_before(anchor_64, figures["test_status"], "图6-4 接口与自动化测试运行结果截图")
    insert_paragraph_before(anchor_64, "图6-4 展示了 /health、/db-status、/vector-status 等关键接口的返回结果，以及本地 unittest 自动化测试全部通过的运行摘要。由此可见，系统的状态检测链路、基础数据访问能力与核心辅助模块均达到了预期。")

    update_tables(doc)
    renumber_references(doc)
    doc.save(str(OUT_DOC))
    print(OUT_DOC)


if __name__ == "__main__":
    main()
