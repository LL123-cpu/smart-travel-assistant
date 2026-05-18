from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches


ROOT = Path(__file__).resolve().parents[1]
GEN_DIR = Path(r"C:\Users\User\.codex\generated_images\019e1577-0c32-7371-ab21-b4e19998186c")
ASSET_DIR = ROOT / "output" / "defense_speech_assets"
BG_DIR = ASSET_DIR / "imagegen_backgrounds"
PAGE_DIR = ASSET_DIR / "final_pages"
DESKTOP = Path(r"C:\Users\User\Desktop")
OUT_PPTX = DESKTOP / "答辩演讲.pptx"
CONTACT = ASSET_DIR / "答辩演讲_总览.png"

W, H = 1920, 1080
SLIDE_W_IN, SLIDE_H_IN = 13.333333, 7.5

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_LIGHT = r"C:\Windows\Fonts\msyhl.ttc"

INK = "#11304A"
MUTED = "#5F7186"
TEAL = "#2FAAA3"
TEAL_DARK = "#147D78"
BLUE = "#1E78B7"
CORAL = "#E87653"
AMBER = "#E7AD44"
GREEN = "#6ABF87"
IVORY = "#F8F4EA"


BACKGROUND_FILES = [
    "ig_03260d44e5524200016a01944924ac819199339d4a3cd0800b.png",
    "ig_03260d44e5524200016a0194c14ad4819185938a78656dfbf2.png",
    "ig_03260d44e5524200016a0195491a2c8191970e1677dcfaef2d.png",
    "ig_03260d44e5524200016a0195ba1e6c8191911f294ea775c952.png",
    "ig_03260d44e5524200016a019628e6488191a74ae90d9e0a730b.png",
    "ig_03260d44e5524200016a019687d30881919b47980f1522888a.png",
    "ig_03260d44e5524200016a0196f59ca88191bb849b73a8a9bb46.png",
    "ig_03260d44e5524200016a0197ccc954819187e1193820bf8943.png",
    "ig_03260d44e5524200016a01983e69c88191b8322b156647eaf2.png",
    "ig_03260d44e5524200016a0198a1ab6c81918c0b2731fd2c7b37.png",
]


@dataclass
class SlideSpec:
    title: str
    subtitle: str
    bullets: list[tuple[str, list[str]]]
    note: str


def font(size: int, bold: bool = False, light: bool = False) -> ImageFont.FreeTypeFont:
    if bold:
        fp = FONT_BOLD
    elif light:
        fp = FONT_LIGHT
    else:
        fp = FONT_REG
    return ImageFont.truetype(fp, size)


def text_box(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        buf = ""
        for ch in paragraph:
            if text_box(draw, buf + ch, fnt)[0] <= max_w:
                buf += ch
            else:
                if buf:
                    lines.append(buf)
                buf = ch
        if buf:
            lines.append(buf)
    return lines


def draw_panel(draw: ImageDraw.ImageDraw, box, radius=30, fill=(255, 255, 255, 232), outline=(214, 232, 228, 230)):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)


def draw_title(draw: ImageDraw.ImageDraw, idx: int, title: str, subtitle: str) -> None:
    draw.rounded_rectangle((122, 72, 1688, 204), radius=30, fill=(255, 255, 255, 180), outline=(218, 236, 232, 160), width=2)
    draw.rounded_rectangle((86, 86, 176, 176), radius=24, fill=TEAL)
    draw.text((131, 129), f"{idx:02d}", font=font(42, True), fill="white", anchor="mm")
    draw.text((206, 92), title, font=font(48, True), fill=INK)
    draw.text((210, 158), subtitle, font=font(25), fill=MUTED)


def draw_tag_row(draw: ImageDraw.ImageDraw, y: int = 990) -> None:
    tags = [("AI大模型", TEAL), ("Agent", BLUE), ("RAG", CORAL), ("智能旅行", GREEN)]
    x = 112
    for text, color in tags:
        tw, _ = text_box(draw, text, font(24, True))
        w = tw + 54
        draw.rounded_rectangle((x, y, x + w, y + 50), radius=25, fill=color)
        draw.text((x + w / 2, y + 25), text, font=font(24, True), fill="white", anchor="mm")
        x += w + 20


def draw_bullet_card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    heading: str,
    bullets: Sequence[str],
    accent: str = TEAL,
    heading_size: int = 32,
    body_size: int = 25,
) -> None:
    x1, y1, x2, y2 = box
    draw_panel(draw, box)
    draw.rounded_rectangle((x1, y1, x1 + 12, y2), radius=6, fill=accent)
    draw.text((x1 + 42, y1 + 42), heading, font=font(heading_size, True), fill=INK)
    y = y1 + 112
    body = font(body_size)
    for b in bullets:
        draw.ellipse((x1 + 48, y + 8, x1 + 63, y + 23), fill=accent)
        for line in wrap_text(draw, b, body, x2 - x1 - 120):
            draw.text((x1 + 82, y), line, font=body, fill="#253E52")
            y += body_size + 13
        y += 14


def draw_icon_circle(draw: ImageDraw.ImageDraw, cx: int, cy: int, label: str, color: str) -> None:
    draw.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=color)
    draw.text((cx, cy), label, font=font(35, True), fill="white", anchor="mm")


def draw_flow(draw: ImageDraw.ImageDraw, boxes: Sequence[tuple[int, int, str, str, str]]) -> None:
    for i, (x, y, title, desc, color) in enumerate(boxes):
        draw_panel(draw, (x, y, x + 245, y + 170), radius=26, fill=(250, 255, 254, 238))
        draw_icon_circle(draw, x + 54, y + 60, str(i + 1), color)
        draw.text((x + 124, y + 38), title, font=font(26, True), fill=INK, anchor="lm")
        yy = y + 84
        for line in desc.split("\n"):
            draw.text((x + 124, yy), line, font=font(19), fill=MUTED, anchor="lm")
            yy += 26
        if i < len(boxes) - 1:
            draw.line((x + 250, y + 85, boxes[i + 1][0] - 15, y + 85), fill=TEAL_DARK, width=5)
            draw.polygon(
                [(boxes[i + 1][0] - 15, y + 85), (boxes[i + 1][0] - 33, y + 73), (boxes[i + 1][0] - 33, y + 97)],
                fill=TEAL_DARK,
            )


def draw_dashboard_card(draw: ImageDraw.ImageDraw, box, title: str, items: Sequence[tuple[str, str, str]]) -> None:
    draw_panel(draw, box)
    x1, y1, x2, _ = box
    draw.text((x1 + 40, y1 + 38), title, font=font(31, True), fill=INK)
    y = y1 + 102
    for label, value, color in items:
        draw.text((x1 + 44, y), label, font=font(22), fill=MUTED)
        draw.rounded_rectangle((x1 + 220, y + 8, x2 - 48, y + 27), radius=10, fill="#EAF2F0")
        try:
            ratio = min(float(value.strip("%")) / 100, 1)
        except Exception:
            ratio = 0.7
        draw.rounded_rectangle((x1 + 220, y + 8, x1 + 220 + int((x2 - x1 - 268) * ratio), y + 27), radius=10, fill=color)
        draw.text((x2 - 50, y - 1), value, font=font(19, True), fill=INK, anchor="ra")
        y += 48


def brighten_background(img: Image.Image) -> Image.Image:
    # Light translucent layer improves Chinese text readability while preserving Image Gen style.
    overlay = Image.new("RGBA", (W, H), (255, 255, 255, 42))
    img = img.convert("RGBA")
    img.alpha_composite(overlay)
    return img


def slide_specs() -> list[SlideSpec]:
    return [
        SlideSpec(
            "基于AI大模型的智能旅行助手",
            "本科毕业设计答辩 | 刘鹏远 | 计算机科学与技术",
            [("答辩内容", ["研究背景与目标", "系统架构与核心实现", "系统测试、总结与展望"])],
            "各位老师好，我是计算机科学与技术专业的刘鹏远。我的毕业设计题目是《基于AI大模型的智能旅行助手》。本次答辩将从研究背景、系统设计、核心实现、测试结果和总结展望五个方面进行汇报。",
        ),
        SlideSpec(
            "研究背景与问题",
            "旅行规划的核心难点是把分散信息组织成可执行方案",
            [
                ("信息分散", ["景点、天气、预算、路线和偏好分布在不同入口", "用户需要反复搜索与比较"]),
                ("决策成本高", ["多约束组合后，传统搜索难以直接生成完整计划", "路线节奏、老人儿童需求和预算容易被忽略"]),
                ("个性化不足", ["平台常给出通用推荐，缺少上下文记忆和资料复用", "需要更自然的对话式旅行助手"]),
            ],
            "实际旅行规划的难点往往不是没有信息，而是信息分散、决策成本高。用户需要同时考虑景点、天气、预算、路线和个人偏好，传统工具很难直接形成一份可执行方案。因此，本课题希望用大模型和工具调用能力，把旅行咨询从简单查资料提升到理解需求并组织方案。",
        ),
        SlideSpec(
            "研究目标与系统定位",
            "不是普通聊天机器人，而是面向旅行场景的垂直领域 AI 应用",
            [
                ("建设目标", ["完成可运行、可演示的智能旅行助手原型", "打通问答、查询、规划、攻略上传与知识复用"]),
                ("系统定位", ["大模型负责理解需求与组织语言", "Agent负责选择工具，RAG负责补充本地攻略上下文"]),
            ],
            "本系统的目标不是做一个普通聊天机器人，而是构建面向旅行场景的垂直领域AI应用。模型负责理解用户需求和组织语言，Agent负责选择数据库、攻略库或天气工具，RAG负责把用户上传攻略补充到回答上下文中。",
        ),
        SlideSpec(
            "技术路线",
            "Streamlit + FastAPI + 通义千问 + LangChain Agent + 双数据源",
            [
                ("技术选型", ["前端采用 Streamlit 快速构建原型页面", "后端使用 FastAPI 封装模型调用和文件处理", "MySQL 与 ChromaDB 分别承担精确查询和语义检索"]),
            ],
            "系统前端采用Streamlit实现登录、聊天、查询、规划和上传等交互；后端采用FastAPI提供接口；大模型使用通义千问兼容接口；通过LangChain构建Travel Agent；数据层使用MySQL保存结构化景点数据，使用ChromaDB保存攻略向量切片。",
        ),
        SlideSpec(
            "系统总体架构设计",
            "一次请求从页面输入到工具调用，再回到前端展示",
            [
                ("请求链路", ["前端提交聊天、查询、规划或上传请求", "后端根据场景调用模型、数据库、向量库或天气工具", "结果以正文和参考详情形式返回页面"]),
            ],
            "从整体架构看，用户在前端输入问题或上传文档，FastAPI后端接收请求并组织上下文。Travel Agent根据问题判断是否需要调用MySQL、ChromaDB或天气工具，工具结果和模型生成内容再返回前端展示。这样形成了从页面输入到数据检索再到结果呈现的完整链路。",
        ),
        SlideSpec(
            "功能模块设计",
            "围绕用户接入、智能服务和攻略知识维护展开",
            [
                ("核心功能", ["AI旅行顾问、景点百科、智能行程规划", "攻略游记浏览与 VIP 文档上传", "普通用户与 VIP 用户形成差异化权限"]),
            ],
            "系统功能包括用户登录、AI旅行顾问、景点百科、智能行程规划、攻略游记浏览和VIP文档上传。普通用户可以完成主要旅行咨询和规划操作，VIP用户可以额外上传攻略文档，用于验证文档解析、向量化和知识库复用链路。",
        ),
        SlideSpec(
            "核心实现：Agent 与 RAG",
            "让模型具备工具调用能力，并通过本地知识库增强回答依据",
            [
                ("实现重点", ["Travel Agent 调度 SQL、攻略检索和实时天气工具", "RAG 将上传攻略切片检索后送入模型上下文", "SQL 工具只允许只读查询，降低误操作风险"]),
            ],
            "核心实现主要有两点。第一，通过LangChain Agent让大模型具备选择工具的能力，包括SQL查询、攻略检索和实时天气。第二，通过RAG把用户上传文档切片后写入向量库，后续问答可以检索相关攻略片段。为了保证安全，SQL工具只允许只读查询。",
        ),
        SlideSpec(
            "攻略上传与知识库入库流程",
            "把用户文档沉淀为后续问答和行程规划可复用的知识",
            [
                ("业务闭环", ["VIP 上传 PDF、DOCX、TXT 文档", "解析文本后按 1000/200 参数分块并向量化", "同时写入 ChromaDB 和 MySQL guides 元数据表"]),
            ],
            "攻略上传模块是本系统区别于普通问答页面的重要部分。VIP用户上传PDF、DOCX或TXT后，后端完成临时保存、文本解析、分块、向量化和元数据入库。向量库用于后续语义检索，MySQL用于攻略列表展示，从而实现知识沉淀和复用。",
        ),
        SlideSpec(
            "系统测试与结果",
            "功能、接口、安全性与本地性能均完成验证",
            [
                ("测试结论", ["7项前端功能测试全部通过", "状态接口、数据库接口、向量库接口正常返回", "危险 SQL 语句能够被阻断"]),
            ],
            "测试部分覆盖功能测试、接口测试、安全性测试和性能测试。结果显示登录、AI顾问、景点查询、行程规划、攻略浏览、VIP上传和权限限制均通过；health、db-status、vector-status等接口正常返回；危险SQL能够被阻断，本地响应时间满足原型演示需求。",
        ),
        SlideSpec(
            "总结与展望",
            "完成可运行原型，并明确后续扩展方向",
            [
                ("项目总结", ["实现前端交互、后端接口、Agent工具调用和知识库入库", "完成从用户上传攻略到后续 AI 咨询复用的闭环"]),
            ],
            "综上，本课题完成了一套本地可运行的智能旅行助手原型，打通了前端交互、后端接口、Agent工具调用、MySQL查询和ChromaDB检索。当前系统仍存在权限体系较轻量、数据规模有限和路径优化不足等问题。后续可以继续接入实时旅游数据、优化检索排序，并记录长期用户偏好。我的汇报结束，请各位老师批评指正。",
        ),
    ]


def prepare_backgrounds() -> list[Path]:
    BG_DIR.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for idx, name in enumerate(BACKGROUND_FILES, 1):
        src = GEN_DIR / name
        if not src.exists():
            raise FileNotFoundError(src)
        dst = BG_DIR / f"bg_{idx:02d}.png"
        shutil.copy2(src, dst)
        paths.append(dst)
    return paths


def draw_slide(idx: int, bg_path: Path, spec: SlideSpec) -> Path:
    img = Image.open(bg_path).convert("RGBA").resize((W, H), Image.LANCZOS)
    img = brighten_background(img)
    draw = ImageDraw.Draw(img, "RGBA")

    if idx == 1:
        draw.rounded_rectangle((130, 258, 1260, 462), radius=36, fill=(255, 255, 255, 182), outline=(219, 235, 232, 130), width=2)
        draw.text((168, 286), spec.title, font=font(72, True), fill=INK)
        draw.text((176, 394), "Smart Travel, Powered by AI", font=font(42, light=True), fill=TEAL_DARK)
        draw.rounded_rectangle((170, 490, 845, 556), radius=33, fill=(255, 255, 255, 220), outline=(214, 232, 228, 170), width=2)
        draw.text((508, 523), spec.subtitle, font=font(27, True), fill="#2A4658", anchor="mm")
        draw_bullet_card(draw, (145, 700, 760, 930), "答辩内容", spec.bullets[0][1], TEAL, 31, 25)
        draw.rounded_rectangle((980, 710, 1690, 925), radius=36, fill=(255, 255, 255, 214), outline=(214, 232, 228, 150), width=2)
        draw.text((1030, 758), "关键词", font=font(31, True), fill=INK)
        for i, tag in enumerate(["大语言模型", "Agent", "RAG", "行程规划"]):
            x = 1030 + (i % 2) * 300
            y = 820 + (i // 2) * 58
            draw.rounded_rectangle((x, y, x + 240, y + 42), radius=21, fill=[TEAL, BLUE, CORAL, GREEN][i])
            draw.text((x + 120, y + 21), tag, font=font(21, True), fill="white", anchor="mm")
    else:
        draw_title(draw, idx, spec.title, spec.subtitle)

        if idx == 2:
            boxes = [(112, 755, 610, 1015), (710, 755, 1210, 1015), (1310, 755, 1810, 1015)]
            for (heading, bullets), box, color in zip(spec.bullets, boxes, [TEAL, CORAL, BLUE]):
                draw_bullet_card(draw, box, heading, bullets, color, 28, 21)
        elif idx == 3:
            draw_bullet_card(draw, (110, 310, 665, 548), spec.bullets[0][0], spec.bullets[0][1], TEAL, 31, 24)
            draw_bullet_card(draw, (110, 612, 665, 860), spec.bullets[1][0], spec.bullets[1][1], BLUE, 31, 24)
            draw_panel(draw, (842, 340, 1778, 890), radius=38, fill=(255, 255, 255, 220))
            draw.text((888, 384), "系统定位闭环", font=font(34, True), fill=INK)
            draw.text((888, 438), "用户需求、AI 编排、数据支撑与旅行方案形成闭环", font=font(22), fill=MUTED)
            flow = [
                (882, 535, "用户需求", "目的地/天数\n预算/偏好", TEAL),
                (1115, 535, "AI Agent", "意图理解\n工具选择", BLUE),
                (1348, 535, "数据支撑", "MySQL\nChromaDB", TEAL_DARK),
                (1581, 535, "旅行方案", "按天路线\n景点提醒", CORAL),
            ]
            draw_flow(draw, flow)
            draw.rounded_rectangle((944, 790, 1698, 850), radius=30, fill="#EAF8F6", outline="#BFE5DE", width=2)
            draw.text((980, 820), "持续优化：用户追问、VIP文档上传和攻略复用补充旅行上下文", font=font(22, True), fill=TEAL_DARK, anchor="lm")
        elif idx == 4:
            draw_bullet_card(draw, (110, 330, 725, 680), spec.bullets[0][0], spec.bullets[0][1], TEAL, 31, 23)
            layers = [
                ("用户交互层", "Streamlit：登录、聊天、查询、规划、上传"),
                ("服务接口层", "FastAPI：模型调用、文件处理、状态检查"),
                ("智能编排层", "LangChain Agent：SQL、攻略检索、天气工具"),
                ("模型能力层", "通义千问 + DashScope Embedding"),
                ("数据支撑层", "MySQL 结构化数据 + ChromaDB 向量库"),
            ]
            y = 310
            for i, (name, desc) in enumerate(layers):
                draw_panel(draw, (900 + i * 18, y, 1740 - i * 18, y + 82), radius=24, fill=(250, 255, 254, 230))
                draw.text((944 + i * 18, y + 16), name, font=font(25, True), fill=INK)
                draw.text((944 + i * 18, y + 52), desc, font=font(19), fill=MUTED)
                y += 96
        elif idx == 5:
            draw_bullet_card(draw, (110, 330, 725, 650), spec.bullets[0][0], spec.bullets[0][1], TEAL, 31, 23)
            draw_panel(draw, (820, 300, 1765, 900), radius=38, fill=(255, 255, 255, 210))
            draw.text((864, 348), "系统请求链路", font=font(34, True), fill=INK)
            flow = [
                (860, 500, "用户输入", "聊天/查询\n规划/上传", TEAL),
                (1088, 500, "FastAPI", "服务接口\n上下文组织", BLUE),
                (1316, 500, "Agent", "判断场景\n调用工具", TEAL_DARK),
                (1544, 500, "数据工具", "MySQL/向量库\n天气服务", CORAL),
            ]
            draw_flow(draw, flow)
            draw.rounded_rectangle((945, 780, 1640, 845), radius=30, fill="#EAF8F6", outline="#BFE5DE", width=2)
            draw.text((1292, 812), "结果返回：回答正文 + 参考详情 + 上传状态", font=font(24, True), fill=TEAL_DARK, anchor="mm")
        elif idx == 6:
            draw_bullet_card(draw, (110, 330, 725, 650), spec.bullets[0][0], spec.bullets[0][1], TEAL, 31, 23)
            cards = [
                ("登录与上下文", "偏好/等级"),
                ("AI旅行顾问", "自然语言问答"),
                ("景点百科", "票价/看点"),
                ("行程规划", "按天路线"),
                ("攻略游记库", "浏览/检索"),
                ("VIP文档上传", "知识入库"),
            ]
            for i, (t, s) in enumerate(cards):
                x = 842 + (i % 3) * 300
                y = 330 + (i // 3) * 210
                draw_panel(draw, (x, y, x + 250, y + 160), radius=28, fill=(255, 255, 255, 220))
                draw_icon_circle(draw, x + 52, y + 55, str(i + 1), [TEAL, BLUE, CORAL, GREEN, TEAL_DARK, AMBER][i])
                draw.text((x + 125, y + 105), t, font=font(23, True), fill=INK, anchor="mm")
                draw.text((x + 125, y + 136), s, font=font(18), fill=MUTED, anchor="mm")
        elif idx == 7:
            draw_bullet_card(draw, (110, 330, 725, 650), spec.bullets[0][0], spec.bullets[0][1], CORAL, 31, 23)
            draw_panel(draw, (845, 320, 1770, 890), radius=38, fill=(255, 255, 255, 218))
            draw.ellipse((1190, 485, 1350, 645), fill=TEAL_DARK)
            draw.text((1270, 565), "Agent", font=font(32, True), fill="white", anchor="mm")
            nodes = [("SQL查询", 930, 405, TEAL), ("攻略检索", 1548, 405, BLUE), ("天气工具", 930, 728, AMBER), ("安全约束", 1548, 728, CORAL)]
            for name, x, y, color in nodes:
                draw_panel(draw, (x - 95, y - 55, x + 95, y + 55), radius=24, fill=(250, 255, 254, 230))
                draw.text((x, y), name, font=font(22, True), fill=INK, anchor="mm")
                draw.line((x + (95 if x < 1270 else -95), y, 1270, 565), fill=color, width=4)
            draw.rounded_rectangle((1010, 800, 1530, 855), radius=26, fill="#EAF8F6", outline="#BFE5DE", width=2)
            draw.text((1270, 828), "文档解析 → 分块 → 向量化 → 检索增强", font=font(22, True), fill=TEAL_DARK, anchor="mm")
        elif idx == 8:
            draw_bullet_card(draw, (110, 330, 725, 650), spec.bullets[0][0], spec.bullets[0][1], TEAL, 31, 23)
            draw_panel(draw, (800, 340, 1780, 780), radius=38, fill=(255, 255, 255, 215))
            stages = [("上传", TEAL), ("解析", BLUE), ("分块", CORAL), ("向量化", AMBER), ("双写", TEAL_DARK), ("复用", GREEN)]
            x = 850
            for i, (label, color) in enumerate(stages):
                draw_panel(draw, (x, 480, x + 125, 620), radius=26, fill=(250, 255, 254, 235))
                draw_icon_circle(draw, x + 62, 526, str(i + 1), color)
                draw.text((x + 62, 590), label, font=font(20, True), fill=INK, anchor="mm")
                if i < len(stages) - 1:
                    draw.line((x + 130, 550, x + 165, 550), fill=CORAL, width=5)
                    draw.polygon([(x + 165, 550), (x + 150, 540), (x + 150, 560)], fill=CORAL)
                x += 155
            draw.text((1290, 700), "上传攻略不只是保存文件，而是让资料进入后续 AI 咨询链路", font=font(23, True), fill=TEAL_DARK, anchor="mm")
        elif idx == 9:
            draw_bullet_card(draw, (110, 330, 725, 650), spec.bullets[0][0], spec.bullets[0][1], TEAL, 31, 23)
            draw_dashboard_card(draw, (810, 330, 1255, 835), "功能测试", [("登录", "100%", TEAL), ("AI顾问", "100%", TEAL), ("景点查询", "100%", TEAL), ("行程规划", "100%", TEAL), ("VIP上传", "100%", TEAL)])
            draw_dashboard_card(draw, (1300, 330, 1780, 560), "接口响应时间", [("health", "3%", TEAL), ("db-status", "21%", BLUE), ("vector", "14%", CORAL), ("upload", "100%", AMBER)])
            draw_panel(draw, (1300, 610, 1780, 835), radius=30, fill=(255, 255, 255, 225))
            draw.text((1340, 648), "接口与安全", font=font(30, True), fill=INK)
            yy = 710
            for text in ["/health 正常", "/db-status 正常", "/vector-status 正常", "危险 SQL 被阻断"]:
                draw.ellipse((1344, yy + 8, 1362, yy + 26), fill=TEAL)
                draw.text((1380, yy), text, font=font(22), fill="#253E52")
                yy += 39
        elif idx == 10:
            draw_bullet_card(draw, (110, 330, 725, 650), spec.bullets[0][0], spec.bullets[0][1], TEAL, 31, 23)
            cards = [
                ("已完成", "本地原型 / 核心接口\nAgent工具 / 知识库闭环", TEAL),
                ("当前不足", "权限较轻量 / 数据有限\n路径优化仍待加强", CORAL),
                ("后续优化", "实时数据 / 检索重排序\n长期偏好记录", BLUE),
            ]
            for i, (t, s, color) in enumerate(cards):
                x = 870 + i * 290
                draw_panel(draw, (x, 410, x + 245, 740), radius=34, fill=(255, 255, 255, 220))
                draw_icon_circle(draw, x + 122, 410, str(i + 1), color)
                draw.text((x + 122, 505), t, font=font(29, True), fill=INK, anchor="mm")
                yy = 570
                for line in s.splitlines():
                    draw.text((x + 122, yy), line, font=font(21), fill=MUTED, anchor="mm")
                    yy += 34
            draw.text((1288, 838), "谢谢各位老师，请批评指正", font=font(32, True), fill=TEAL_DARK, anchor="mm")

        draw_tag_row(draw)

    PAGE_DIR.mkdir(parents=True, exist_ok=True)
    out = PAGE_DIR / f"slide_{idx:02d}.png"
    img.convert("RGB").save(out, quality=95)
    return out


def add_notes(slide, text: str) -> None:
    notes = slide.notes_slide
    tf = notes.notes_text_frame
    tf.clear()
    tf.text = text


def build_pptx(page_paths: Sequence[Path], specs: Sequence[SlideSpec]) -> None:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)
    blank = prs.slide_layouts[6]
    for path, spec in zip(page_paths, specs):
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(str(path), 0, 0, width=prs.slide_width, height=prs.slide_height)
        add_notes(slide, spec.note)
    prs.save(OUT_PPTX)


def contact_sheet(page_paths: Sequence[Path]) -> None:
    thumbs = []
    for path in page_paths:
        im = Image.open(path).convert("RGB").resize((384, 216), Image.LANCZOS)
        thumbs.append(im)
    out = Image.new("RGB", (384 * 2 + 30, 216 * 5 + 60), "#F3EFE7")
    d = ImageDraw.Draw(out)
    for i, im in enumerate(thumbs):
        x = 10 + (i % 2) * (384 + 10)
        y = 10 + (i // 2) * (216 + 10)
        out.paste(im, (x, y))
        d.rectangle((x, y, x + 383, y + 215), outline="#D7E3E1")
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    out.save(CONTACT)


def verify_pptx() -> None:
    prs = Presentation(str(OUT_PPTX))
    print(f"PPTX={OUT_PPTX}")
    print(f"slides={len(prs.slides)}")
    for i, slide in enumerate(prs.slides, 1):
        pics = [s for s in slide.shapes if s.shape_type == 13]
        non_pics = [s for s in slide.shapes if s.shape_type != 13]
        note = slide.notes_slide.notes_text_frame.text.strip()
        print(f"slide {i}: pictures={len(pics)} visible_non_pictures={len(non_pics)} notes_chars={len(note)}")


def main() -> None:
    specs = slide_specs()
    bg_paths = prepare_backgrounds()
    page_paths = [draw_slide(i, bg, spec) for i, (bg, spec) in enumerate(zip(bg_paths, specs), 1)]
    contact_sheet(page_paths)
    build_pptx(page_paths, specs)
    verify_pptx()
    print(f"CONTACT={CONTACT}")
    print(f"PAGES={PAGE_DIR}")


if __name__ == "__main__":
    main()
