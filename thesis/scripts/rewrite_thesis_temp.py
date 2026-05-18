import os
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw, ImageFont

SRC_DOC = Path(os.environ['SRC_DOC'])
OUT_DOC = Path(os.environ['OUT_DOC'])
ASSET_DIR = Path(os.environ['ASSET_DIR'])
ASSET_DIR.mkdir(exist_ok=True)

def get_font(size, bold=False):
    candidates = [
        Path(r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc'),
        Path(r'C:\Windows\Fonts\simhei.ttf'),
        Path(r'C:\Windows\Fonts\simsun.ttc'),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def draw_centered_text(draw, box, text, font, fill='black', line_spacing=8):
    x1, y1, x2, y2 = box
    lines = text.split('\n')
    heights = []
    widths = []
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


def draw_box(draw, box, text, font, fill='#FFFFFF', outline='#000000', radius=16, width=3):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    draw_centered_text(draw, box, text, font)


def draw_arrow(draw, start, end, fill='black', width=4):
    draw.line([start, end], fill=fill, width=width)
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


def draw_actor(draw, center, label):
    x, y = center
    draw.ellipse((x - 24, y - 70, x + 24, y - 22), outline='black', width=3)
    draw.line((x, y - 22, x, y + 35), fill='black', width=3)
    draw.line((x - 36, y, x + 36, y), fill='black', width=3)
    draw.line((x, y + 35, x - 28, y + 78), fill='black', width=3)
    draw.line((x, y + 35, x + 28, y + 78), fill='black', width=3)
    draw.text((x - 52, y + 92), label, font=get_font(28, bold=True), fill='black')


def create_use_case_diagram():
    path = ASSET_DIR / 'use_case.png'
    img = Image.new('RGB', (1600, 980), 'white')
    draw = ImageDraw.Draw(img)
    draw.text((585, 28), '智能旅行助手系统用例图', font=get_font(34, bold=True), fill='black')
    draw.rectangle((320, 120, 1320, 860), outline='black', width=3)
    draw.text((655, 135), '系统边界', font=get_font(24, bold=True), fill='black')
    draw_actor(draw, (140, 340), '普通用户')
    draw_actor(draw, (1450, 340), 'VIP用户')
    boxes = {
        '登录系统': (560, 220, 860, 290),
        'AI旅行顾问问答': (480, 330, 940, 400),
        '景点百科查询': (500, 440, 920, 510),
        '智能行程规划': (500, 550, 920, 620),
        '浏览攻略游记': (500, 660, 920, 730),
        '上传攻略文档': (960, 440, 1240, 510),
    }
    for text, box in boxes.items():
        draw_box(draw, box, text, get_font(26), radius=35)
    for end in [(560, 255), (480, 365), (500, 475), (500, 585), (500, 695)]:
        draw.line([(176, 340), end], fill='black', width=3)
    for end in [(1240, 475), (940, 365), (920, 585)]:
        draw.line([(1412, 340), end], fill='black', width=3)
    draw.line((1412, 390, 1412, 560), fill='black', width=3)
    draw.text((1278, 590), 'VIP拥有普通用户全部能力', font=get_font(22), fill='black')
    img.save(path)
    return path


def create_module_diagram():
    path = ASSET_DIR / 'module_diagram.png'
    img = Image.new('RGB', (1600, 1000), 'white')
    draw = ImageDraw.Draw(img)
    draw.text((540, 28), '智能旅行助手软件功能模块图', font=get_font(34, bold=True), fill='black')
    draw_box(draw, (560, 90, 1040, 170), '智能旅行助手系统', get_font(28, bold=True), fill='#F5F8FF')
    draw_box(draw, (120, 250, 460, 340), '用户接入模块\n登录 / 会话状态 / 偏好维护', get_font(24), fill='#FFF9E8')
    draw_box(draw, (530, 250, 1070, 340), '智能服务模块\nAI旅行顾问 / 景点百科 / 行程规划', get_font(24), fill='#EEF8F0')
    draw_box(draw, (1140, 250, 1480, 340), '攻略管理模块\n攻略浏览 / VIP上传 / 最新上传展示', get_font(24), fill='#FFF0F0')
    draw_arrow(draw, (800, 170), (290, 250))
    draw_arrow(draw, (800, 170), (800, 250))
    draw_arrow(draw, (800, 170), (1310, 250))
    draw_box(draw, (150, 460, 430, 540), '前端展示层\nStreamlit', get_font(24), fill='#F5F5F5')
    draw_box(draw, (520, 460, 1080, 540), '后端服务层\nFastAPI + LangChain Agent + REST API', get_font(24), fill='#F5F5F5')
    draw_box(draw, (1170, 430, 1450, 510), '结构化数据\nMySQL', get_font(24), fill='#F5F5F5')
    draw_box(draw, (1170, 560, 1450, 640), '向量知识库\nChromaDB', get_font(24), fill='#F5F5F5')
    draw_box(draw, (1170, 690, 1450, 770), '外部能力\n天气接口 / 模型服务', get_font(24), fill='#F5F5F5')
    draw_arrow(draw, (290, 340), (290, 460))
    draw_arrow(draw, (800, 340), (800, 460))
    draw_arrow(draw, (1310, 340), (1310, 430))
    draw_arrow(draw, (1080, 500), (1170, 470))
    draw_arrow(draw, (1080, 500), (1170, 600))
    draw_arrow(draw, (1080, 500), (1170, 730))
    img.save(path)
    return path


def create_entity_attr_diagram():
    path = ASSET_DIR / 'entity_attr.png'
    img = Image.new('RGB', (1600, 960), 'white')
    draw = ImageDraw.Draw(img)
    draw.text((610, 24), '核心实体属性图', font=get_font(34, bold=True), fill='black')
    entities = [
        ((100, 160, 680, 360), '用户(User)\nuser_id\npreference\nlevel\nlocation'),
        ((900, 160, 1500, 420), '景点(Spot)\nid\nname\ncity\nticket_price\nopen_time\ndescription\nscore'),
        ((100, 500, 680, 800), '攻略(Guide)\nid\ntitle\ncategory\naccess_level\nauthor_id\nsource\nchunks\ncreated_at'),
        ((900, 540, 1500, 820), '行程计划(Plan)\ndestination\ndays\nbudget\ntheme\nanswer_text\ngenerated_time'),
    ]
    for box, text in entities:
        draw_box(draw, box, text, get_font(26), fill='#FAFAFA')
    img.save(path)
    return path


def create_er_diagram():
    path = ASSET_DIR / 'er_diagram.png'
    img = Image.new('RGB', (1600, 960), 'white')
    draw = ImageDraw.Draw(img)
    draw.text((520, 24), '系统整体 E-R 图（概念层）', font=get_font(34, bold=True), fill='black')
    user_box = (120, 300, 380, 390)
    guide_box = (1220, 220, 1480, 310)
    plan_box = (650, 180, 930, 270)
    spot_box = (650, 580, 930, 670)
    agent_box = (650, 380, 930, 470)
    draw_box(draw, user_box, '用户', get_font(28, bold=True), fill='#FFF9E8')
    draw_box(draw, guide_box, '攻略文档', get_font(28, bold=True), fill='#FFF0F0')
    draw_box(draw, plan_box, '行程计划', get_font(28, bold=True), fill='#EEF8F0')
    draw_box(draw, spot_box, '景点信息', get_font(28, bold=True), fill='#EEF8F0')
    draw_box(draw, agent_box, '旅行顾问Agent', get_font(28, bold=True), fill='#F3F6FF')
    draw_arrow(draw, (380, 345), (650, 225))
    draw.text((470, 235), '生成', font=get_font(22), fill='black')
    draw_arrow(draw, (380, 345), (650, 425))
    draw.text((470, 390), '咨询', font=get_font(22), fill='black')
    draw_arrow(draw, (380, 345), (1220, 265))
    draw.text((760, 250), '上传 / 浏览', font=get_font(22), fill='black')
    draw_arrow(draw, (930, 425), (1220, 265))
    draw.text((1000, 320), '检索增强', font=get_font(22), fill='black')
    draw_arrow(draw, (790, 270), (790, 580))
    draw.text((820, 430), '包含', font=get_font(22), fill='black')
    draw_arrow(draw, (790, 580), (790, 470))
    draw.text((840, 520), '查询', font=get_font(22), fill='black')
    img.save(path)
    return path


def create_vertical_flow(title, boxes, filename):
    path = ASSET_DIR / filename
    img = Image.new('RGB', (1400, 1600), 'white')
    draw = ImageDraw.Draw(img)
    draw.text((430 if len(title) < 14 else 360, 24), title, font=get_font(34, bold=True), fill='black')
    for box in boxes:
        draw_box(draw, box[:4], box[4], get_font(24), fill='#FAFAFA')
    for i in range(len(boxes) - 1):
        draw_arrow(draw, (700, boxes[i][3]), (700, boxes[i + 1][1]))
    img.save(path)
    return path


def create_advisor_flow():
    return create_vertical_flow('AI旅行顾问程序流程图', [
        (420, 110, 980, 190, '开始'),
        (420, 260, 980, 360, '前端采集用户问题与用户画像'),
        (420, 430, 980, 530, '后端接收 /chat-travel 请求'),
        (420, 600, 980, 700, 'Travel Agent 解析意图'),
        (420, 770, 980, 890, '根据问题类型调用工具\nSQL查询 / 攻略检索 / 天气接口'),
        (420, 960, 980, 1080, '整合工具结果与Prompt上下文'),
        (420, 1150, 980, 1250, '大模型生成最终答案与来源信息'),
        (420, 1320, 980, 1400, '返回前端并展示'),
    ], 'flow_advisor.png')


def create_plan_flow():
    return create_vertical_flow('智能行程规划程序流程图', [
        (420, 110, 980, 190, '开始'),
        (420, 260, 980, 360, '输入目的地、天数、预算和主题'),
        (420, 430, 980, 530, '前端拼接规划提示词'),
        (420, 600, 980, 700, '调用 /chat-travel'),
        (420, 770, 980, 890, 'Agent结合攻略库与模型知识生成路书'),
        (420, 960, 980, 1080, '按天输出上午 / 午餐 / 下午 / 晚间安排'),
        (420, 1150, 980, 1250, '展示结果并附带参考来源'),
        (420, 1320, 980, 1400, '结束'),
    ], 'flow_plan.png')


def create_upload_flow():
    return create_vertical_flow('攻略上传与知识库入库流程图', [
        (390, 110, 1010, 190, '开始'),
        (390, 250, 1010, 340, '判断当前用户是否为 VIP'),
        (390, 400, 1010, 500, '选择 PDF / DOCX / TXT 文件并填写标题分类'),
        (390, 560, 1010, 660, '后端保存临时文件并按格式选择解析器'),
        (390, 720, 1010, 830, '文本分块：chunk_size=1000, overlap=200'),
        (390, 890, 1010, 1000, '写入 ChromaDB 向量库'),
        (390, 1060, 1010, 1170, '写入 guides 元数据表'),
        (390, 1230, 1010, 1340, '前端最新上传区域刷新显示'),
        (390, 1400, 1010, 1480, '结束'),
    ], 'flow_upload.png')


def set_run_font(run, size=12, bold=False):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.font.bold = bold
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), '宋体')


def style_paragraph(paragraph, size=12, bold=False, alignment=None):
    if not paragraph.runs:
        run = paragraph.add_run('')
        set_run_font(run, size=size, bold=bold)
    for run in paragraph.runs:
        set_run_font(run, size=size, bold=bold)
    if alignment is not None:
        paragraph.alignment = alignment
    paragraph.paragraph_format.line_spacing = 1.5


def delete_paragraph(paragraph):
    elem = paragraph._element
    elem.getparent().remove(elem)


def find_paragraph_by_text(doc, text, occurrence=1):
    count = 0
    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == text:
            count += 1
            if count == occurrence:
                return paragraph
    raise ValueError(f'Paragraph not found: {text} (occurrence={occurrence})')


def find_paragraph_index(doc, target):
    for i, paragraph in enumerate(doc.paragraphs):
        if paragraph._p == target._p:
            return i
    raise ValueError('Paragraph index not found')


def find_next_nonempty_paragraph(doc, start_paragraph):
    start_idx = find_paragraph_index(doc, start_paragraph)
    for paragraph in doc.paragraphs[start_idx + 1:]:
        if paragraph.text.strip():
            return paragraph
    raise ValueError('Next non-empty paragraph not found')


def find_next_matching_paragraph(doc, start_paragraph, predicate):
    start_idx = find_paragraph_index(doc, start_paragraph)
    for paragraph in doc.paragraphs[start_idx + 1:]:
        text = paragraph.text.strip()
        if text and predicate(text):
            return paragraph
    raise ValueError('Next matching paragraph not found')


def set_cell_border(cell, **kwargs):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_borders = tc_pr.first_child_found_in('w:tcBorders')
    if tc_borders is None:
        tc_borders = OxmlElement('w:tcBorders')
        tc_pr.append(tc_borders)
    for edge in ('left', 'top', 'right', 'bottom'):
        edge_data = kwargs.get(edge)
        if edge_data:
            tag = f'w:{edge}'
            element = tc_borders.find(qn(tag))
            if element is None:
                element = OxmlElement(tag)
                tc_borders.append(element)
            for key in ('val', 'sz', 'color', 'space'):
                if key in edge_data:
                    element.set(qn(f'w:{key}'), str(edge_data[key]))


def apply_three_line_table(table):
    nil = {'val': 'nil'}
    line = {'val': 'single', 'sz': '12', 'color': '000000', 'space': '0'}
    for row in table.rows:
        for cell in row.cells:
            set_cell_border(cell, top=nil, bottom=nil, left=nil, right=nil)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                style_paragraph(p, size=10.5)
    for cell in table.rows[0].cells:
        set_cell_border(cell, top=line, bottom=line, left=nil, right=nil)
        for p in cell.paragraphs:
            for run in p.runs:
                set_run_font(run, size=10.5, bold=True)
    for cell in table.rows[-1].cells:
        set_cell_border(cell, bottom=line, left=nil, right=nil)


def add_table_before_anchor(doc, anchor, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    for i, text in enumerate(headers):
        table.rows[0].cells[i].text = str(text)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
    apply_three_line_table(table)
    tbl = table._tbl
    tbl.getparent().remove(tbl)
    anchor._p.addprevious(tbl)


def ensure_update_fields(doc):
    settings = doc.settings.element
    update = settings.find(qn('w:updateFields'))
    if update is None:
        update = OxmlElement('w:updateFields')
        update.set(qn('w:val'), 'true')
        settings.append(update)


def insert_paragraph_before(anchor, text='', style='Normal', size=12, bold=False, alignment=None, page_break=False):
    p = anchor.insert_paragraph_before(text, style=style)
    style_paragraph(p, size=size, bold=bold, alignment=alignment)
    if page_break:
        p.paragraph_format.page_break_before = True
    return p


def insert_picture_before(anchor, image_path, width_inches=6.2):
    p = anchor.insert_paragraph_before('')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(image_path), width=Inches(width_inches))


# Body content is appended below in a compact structured list.
body = []

def h1(text): body.append(('h1', text))
def h2(text): body.append(('h2', text))
def h3(text): body.append(('h3', text))
def p(text): body.append(('p', text))
def caption(text): body.append(('caption', text))
def figure(key, title): body.append(('figure', key, title))
def table(headers, rows): body.append(('table', headers, rows))

h1('第1章 绪论')
h2('1.1 研究背景')
p('随着智慧旅游建设不断推进，用户对旅行服务的要求已经从“能查到信息”逐步转向“能获得面向个人情境的决策建议”。传统旅游平台通常依赖固定栏目、关键词检索和静态攻略页面，虽然能够提供景点、门票和交通等基础内容，但在面对“预算有限、带家人出行、希望兼顾自然景观与休闲节奏”这类复合问题时，往往仍需要用户自行筛选和组合信息[1][3]。')
p('近年来，大语言模型、Agent 编排和检索增强生成技术的发展，为旅游辅助系统的升级提供了新的工程路径。大模型擅长理解自然语言和组织回复，Agent 机制可以根据问题类型自主调用外部工具，而 RAG 机制能够将本地知识库与模型回答结合起来，从而降低模型生成过程中的幻觉现象[11][12][27]。基于上述技术构建智能旅行助手，既符合智慧文旅的发展趋势，也具备较强的实践价值。')
h2('1.2 研究意义')
p('从理论层面看，将大语言模型、工具调用和检索增强机制引入旅游服务场景，有助于探索大模型在垂直领域中的落地方式。与通用问答相比，旅游助手需要同时处理用户偏好、目的地知识、实时天气、非结构化攻略文档等多源信息，因此更能体现“模型理解能力 + 外部知识支撑 + 业务规则约束”的综合设计思想[18][22]。')
p('从工程层面看，本课题围绕真实原型系统完成前端、后端、数据库与向量知识库的协同设计，实现了 AI 旅行顾问、景点百科查询、智能行程规划、攻略游记浏览以及 VIP 文档上传入库等功能。系统在毕业设计阶段完成了本地可运行、可测试、可扩展的实现方案，为后续接入更丰富的旅游数据和在线服务打下了基础。')
h2('1.3 国内外研究现状')
p('国外在智能旅游助手方面起步较早，研究重点主要集中在自然语言交互、个性化推荐和旅游知识组织等方向。一些大型平台尝试把大模型用于目的地推荐和旅行问答，但很多系统仍然主要依赖通用语料，缺乏与本地业务数据、实时数据和用户私域数据的有效融合，导致在复杂场景下容易出现建议笼统、约束处理不足和内容时效性不强等问题[7][30][41]。')
p('国内相关研究更多面向智慧文旅、景区导览、旅游问答机器人等应用场景。近年来，随着大语言模型和 AIGC 技术的发展，文旅问答系统、旅游数字人导览和行业知识库建设逐渐受到关注[8][23][27][31]。不过，从现有公开成果来看，许多系统仍停留在单一问答或内容展示阶段，较少形成覆盖“对话理解、行程规划、知识入库、结果追溯”的完整产品链路。')
p('综合来看，现阶段智能旅行助手研究仍面临三个共性问题：一是缺少兼顾结构化数据与非结构化攻略的混合检索方案；二是复杂用户意图解析与模块协同还不够稳定；三是很多原型系统重展示、轻工程，难以形成可复现实验环境。因此，围绕具体旅游业务场景完成一套可运行的原型系统设计与实现，具有明显的研究意义和应用价值。')
h2('1.4 研究内容与论文结构')
p('本文以“智能旅行助手”项目为研究对象，围绕大模型在旅游咨询与行程规划中的应用展开。系统采用 Streamlit 构建前端交互界面，使用 FastAPI 提供后端接口，以阿里云通义千问模型为语言理解核心，借助 LangChain 构建具备工具调用能力的 Travel Agent，并使用 MySQL 与 ChromaDB 完成结构化数据与非结构化文档的协同管理。')
p('全文结构安排如下：第 1 章为绪论，介绍研究背景、研究意义与国内外研究现状；第 2 章介绍系统采用的相关技术与开发环境；第 3 章从角色、用例、功能与技术要求几个方面展开需求分析；第 4 章给出系统概要设计，包括软件功能模块图和数据库设计；第 5 章结合项目代码对核心功能实现进行详细说明；第 6 章给出测试环境、测试用例与测试结果；第 7 章对全文进行总结并给出不足与展望。')

h1('第2章 相关技术与开发环境')
h2('2.1 大语言模型与 Agent 技术')
p('大语言模型具备较强的语义理解、内容生成和多轮对话组织能力，是本系统实现自然语言交互的基础。本文项目选用阿里云通义千问兼容接口作为模型服务，通过统一的 Prompt 模板向模型传入用户问题、用户偏好和当前时间等上下文信息，使模型能够围绕旅行场景生成更具针对性的回答。')
p('仅依赖单一模型往往难以满足复杂业务场景，因此本系统引入 Agent 技术实现工具调用。后端基于 LangChain 提供的 create_tool_calling_agent 机制构建 Travel Agent，并为其配置结构化数据查询工具、攻略检索工具和天气查询工具。这样，当用户提出“查询景点信息”“生成攻略”“查看天气”等不同需求时，系统可以根据问题类型选择合适的执行路径，而不是把全部任务都交由模型单独完成。')
h2('2.2 RAG 与向量检索技术')
p('RAG（Retrieval-Augmented Generation）是一种先检索、后生成的增强式问答方案。与直接让大模型回答相比，RAG 的优势在于可以把本地知识库中的相关内容作为上下文提供给模型，从而提高结果的可解释性和可信度。本系统中，攻略文档、游记文本等非结构化数据会在解析后进行分块，并存入 ChromaDB 向量库，供后续问答和规划调用。')
p('在实现过程中，系统通过嵌入模型将文档切片转化为向量表示，并在用户提问时执行相似度检索。若命中本地攻略内容，则将检索结果拼接到 Prompt 中提供给模型；若未命中，则退化为模型自身知识回答。这一机制兼顾了本地知识利用和系统可用性，也避免了知识库尚未覆盖全部目的地时系统完全失效。')
h2('2.3 Web 框架与服务接口')
p('前端采用 Streamlit 框架实现。该框架以 Python 为主要开发语言，适合快速构建原型系统和交互式数据页面。本系统利用 Streamlit 提供的表单、会话状态、聊天输入框和侧边栏组件，实现了登录、AI 顾问对话、景点查询、行程规划、攻略浏览和上传攻略等页面。')
p('后端采用 FastAPI 实现 REST 接口。FastAPI 支持数据模型校验、接口文档生成和异步请求处理，适合承担系统中的 API 服务层。项目中 /chat-travel 用于统一承接智能问答与行程规划请求，/upload-document 负责文档上传入库，/guides 用于获取最新攻略元数据，而 /health、/db-status、/vector-status 则承担运行状态检测任务。')
h2('2.4 数据存储与文档解析')
p('在数据组织方面，系统采用“关系数据库 + 向量数据库”的双存储方案。MySQL 用于保存结构化业务数据，例如景点基本信息和攻略元数据；ChromaDB 用于保存解析后的文档切片，以支持语义检索。该设计既保留了 SQL 查询在精确条件过滤方面的优势，又发挥了向量检索在处理非结构化文本上的能力。')
p('为了支持攻略文档持续进入知识库，系统对 PDF、DOCX 和 TXT 文件分别配置了解析器，并采用“临时保存 - 文本抽取 - 文本分块 - 元数据封装 - 向量写入”的处理流程。其中，文档分块参数设置为 chunk_size=1000、chunk_overlap=200，既能保持上下文连续性，也有利于提升检索命中质量。开发环境采用 Python 3.11，核心依赖包括 Streamlit、FastAPI、LangChain、PyMySQL、langchain-chroma、docx2txt 和 DashScope SDK。')

h1('第3章 需求分析')
h2('3.1 角色与业务场景分析')
p('本系统面向旅游场景中的普通用户和 VIP 用户两类角色。普通用户可以完成登录、AI 问答、景点百科查询、行程规划和攻略浏览等核心操作；VIP 用户在此基础上额外拥有上传攻略文档的权限。由于当前系统定位为毕业设计原型，因此登录流程以会话态用户信息维护为主，重点验证交互链路和功能完整性。')
p('从业务场景看，用户通常会经历“进入系统 - 输入旅行需求 - 获取结果 - 浏览或补充攻略 - 继续追问”的连续过程。例如，用户可以先询问某地是否适合出行，再根据系统返回的景点和天气结果生成多日行程，之后浏览攻略游记获取补充建议，甚至由 VIP 用户上传自己的游记文档扩充知识库。系统的需求分析应围绕这一完整链路展开。')
h2('3.2 用例分析')
figure('use_case', '图3-1 系统用例图')
p('根据项目实际功能，可以将系统核心用例概括为登录系统、AI 旅行顾问问答、景点百科查询、智能行程规划、攻略游记浏览和攻略上传六类。其中，上传攻略为 VIP 用户专属能力，其他能力面向普通用户开放。')
caption('表3-1 主要用例说明')
table(['用例编号', '用例名称', '参与者', '简要说明'], [
    ['UC-01', '登录系统', '普通用户 / VIP用户', '填写用户 ID、密码、偏好和等级，建立会话上下文。'],
    ['UC-02', 'AI旅行顾问问答', '普通用户 / VIP用户', '以自然语言提问，系统综合工具结果生成旅行建议。'],
    ['UC-03', '景点百科查询', '普通用户 / VIP用户', '针对单个景点输出简介、开放时间、门票参考和核心看点。'],
    ['UC-04', '智能行程规划', '普通用户 / VIP用户', '根据目的地、天数、预算和主题生成按天划分的行程。'],
    ['UC-05', '浏览攻略游记', '普通用户 / VIP用户', '查看内置攻略内容和最新上传记录，辅助后续问答。'],
    ['UC-06', '上传攻略文档', 'VIP用户', '上传 PDF、DOCX、TXT 文档并写入知识库与攻略元数据表。'],
])
h2('3.3 功能需求分析')
h3('3.3.1 AI旅行顾问需求')
p('AI 旅行顾问模块需要支持自然语言提问、多轮交互和结果来源展示。系统应能结合用户偏好、当前时间和问题类型进行回答，当用户问题涉及结构化数据、攻略文本或实时天气时，后端应自动选择合适的工具调用路径，并在最终结果中保留来源信息，便于用户理解答案依据。')
h3('3.3.2 景点百科与行程规划需求')
p('景点百科模块需要针对单一景点输出较为固定的结构化内容，包括景点简介、地理位置、开放时间、建议游玩时长和门票参考等信息，以保证页面展示整齐统一。行程规划模块则需要综合目的地、预算、天数与主题输入，输出按天组织的出行建议，并在每日行程中体现上午、午餐、下午和晚间安排。')
h3('3.3.3 攻略游记与知识库需求')
p('攻略游记模块需要同时支持“静态浏览”和“动态扩充”两种能力。一方面，系统应提供内置攻略内容展示功能；另一方面，系统应允许 VIP 用户上传攻略文档，并将其转化为可检索的知识切片，以便后续问答与行程规划复用。这一需求决定了系统必须同时具备文档解析、文本分块、向量化和元数据管理能力。')
h3('3.3.4 权限与反馈需求')
p('系统需要对不同等级用户进行权限控制。普通用户应被限制使用上传攻略功能，VIP 用户则可以执行文档上传。与此同时，系统需要在页面中提供清晰的状态反馈，例如调用成功、服务失败、上传进度和错误原因，以降低用户在原型系统使用过程中的不确定性。')
h2('3.4 技术需求')
p('除业务功能外，系统还需要满足一定的技术要求。由于系统采用前后端分离架构，因此接口应统一采用 JSON 数据交换；由于旅游业务包含结构化和非结构化两类数据，因此需要设计双数据源协同机制；同时，为保证演示环境可控，数据库查询接口必须具备只读限制，避免误删数据。')
caption('表3-2 系统技术需求')
table(['需求类别', '具体要求'], [
    ['响应性', '本地接口调用应保持较快响应，状态检测和数据查询接口应在可接受时间内返回。'],
    ['准确性', '景点、攻略等业务数据应能正确查询，上传文档应能完成解析、分块和入库。'],
    ['安全性', '公共 SQL 接口仅允许执行只读语句，危险关键字应被阻断。'],
    ['可扩展性', '系统应便于后续接入更多旅游数据源和外部服务接口。'],
    ['可维护性', '前后端、数据库和向量库配置应统一管理，便于部署与调试。'],
    ['兼容性', '攻略上传应兼容 PDF、DOCX、TXT 等常见文本载体。'],
])

h1('第4章 概要设计')
h2('4.1 系统总体架构设计')
p('结合需求分析结果，系统总体上采用“前端展示层 + 后端服务层 + 数据支撑层”的三层架构。前端展示层负责完成页面导航、表单输入、聊天展示和上传反馈；后端服务层承担请求解析、模型调用、工具编排和接口返回；数据支撑层则分别使用 MySQL 和 ChromaDB 存放结构化与非结构化数据。这种架构使页面逻辑、业务逻辑与数据逻辑相互解耦，便于功能扩展和问题定位。')
h2('4.2 软件功能模块设计')
figure('module', '图4-1 软件功能模块图')
p('从功能角度看，智能旅行助手系统可以划分为用户接入模块、智能服务模块和攻略管理模块三大部分。用户接入模块负责建立会话信息并维护用户偏好；智能服务模块负责完成 AI 顾问问答、景点百科查询和智能行程规划；攻略管理模块负责展示内置攻略、显示最新上传记录以及处理 VIP 文档上传。')
p('其中，用户接入模块虽然实现方式较轻量，但它承担了整个系统的上下文入口作用；智能服务模块是系统的业务核心，直接体现大模型与工具调用的协同效果；攻略管理模块则体现了系统“可持续增长”的知识库特征，使原型系统不只是一次性问答工具，而是具备知识沉淀能力的应用。')
h2('4.3 数据库设计')
h3('4.3.1 实体属性分析')
figure('entity', '图4-2 核心实体属性图')
p('结合系统业务场景，可以抽象出用户、景点、攻略和行程计划四类核心实体。用户实体主要描述会话身份、偏好和等级信息；景点实体用于保存名称、城市、门票、开放时间和描述信息；攻略实体用于管理上传文档的标题、来源、分类和切片数；行程计划实体用于描述生成结果及其约束条件。')
h3('4.3.2 系统整体 E-R 设计')
figure('er', '图4-3 系统整体 E-R 图')
p('在概念层面，用户与攻略之间存在“上传 / 浏览”关系，用户与行程计划之间存在“生成”关系，行程计划与景点之间存在“包含”关系，而旅行顾问 Agent 通过检索攻略和查询景点支撑用户问答。这一设计能够较好反映系统中的业务流转关系。')
h3('4.3.3 表结构设计')
p('考虑到当前系统是毕业设计原型，关系数据库重点落地了 spots 和 guides 两张核心业务表。用户信息和行程结果在当前版本中主要保存在前端会话状态或模型响应中，因此未强制持久化到数据库。下面给出核心业务表设计。')
caption('表4-1 景点信息表 spots')
table(['字段名', '类型', '键', '说明'], [
    ['id', 'INT', 'PK', '景点主键'],
    ['name', 'VARCHAR(100)', '', '景点名称'],
    ['city', 'VARCHAR(50)', '', '所属城市'],
    ['ticket_price', 'DECIMAL(10,2)', '', '门票参考价格'],
    ['open_time', 'VARCHAR(100)', '', '开放时间'],
    ['description', 'TEXT', '', '景点描述'],
    ['score', 'FLOAT', '', '推荐评分'],
])
caption('表4-2 攻略元数据表 guides')
table(['字段名', '类型', '键', '说明'], [
    ['id', 'INT', 'PK', '攻略主键'],
    ['title', 'VARCHAR(200)', '', '攻略标题'],
    ['category', 'VARCHAR(50)', '', '攻略分类'],
    ['access_level', 'VARCHAR(20)', '', '访问级别'],
    ['author_id', 'VARCHAR(50)', '', '上传者标识'],
    ['source', 'VARCHAR(255)', '', '原始文件名或来源'],
    ['chunks', 'INT', '', '知识切片数量'],
    ['created_at', 'TIMESTAMP', '', '创建时间'],
])
caption('表4-3 用户会话上下文字段设计（逻辑层）')
table(['字段名', '类型', '说明'], [
    ['user_id', 'STRING', '用户标识，用于构建对话上下文'],
    ['preference', 'STRING', '旅行偏好，如自然风光、人文历史等'],
    ['level', 'STRING', '用户等级，用于权限判断'],
    ['location', 'STRING', '当前位置或默认位置，支持扩展天气与推荐场景'],
])
h2('4.4 接口概要设计')
p('为支撑前后端协同，本系统设计了若干核心接口。/chat-travel 负责承接 AI 顾问与行程规划请求；/upload-document 负责解析文档并写入知识库；/guides 负责返回最新攻略列表；/db-status 与 /vector-status 用于验证数据库和向量库是否可用；/execute-sql 在开发调试阶段提供只读 SQL 查询能力。')

h1('第5章 详细设计与实现')
h2('5.1 系统实现总体说明')
p('系统实现阶段重点围绕四项特色机制展开：其一，采用 Streamlit 与 FastAPI 组成前后端分离原型架构，使界面开发与后端逻辑解耦；其二，采用 LangChain 构建 Travel Agent，让模型按需调用 SQL 查询、攻略检索和天气接口；其三，采用 MySQL 与 ChromaDB 的双数据源协同方式，实现结构化查询与向量检索结合；其四，设计文档上传入库链路，使系统可以通过用户上传内容持续扩充知识库。')
p('与很多仅停留在演示回答层面的原型不同，本系统在实现时强调“可运行、可测试、可扩展”。为此，项目新增了统一配置模块，用于集中管理数据库地址、模型参数和向量库目录；同时增加了健康检查、数据库状态和向量库状态接口，以便在开发和测试阶段快速定位问题。')
h2('5.2 AI 旅行顾问模块实现')
figure('advisor', '图5-1 AI旅行顾问程序流程图')
p('AI 旅行顾问模块的核心在于 Travel Agent 的构建。后端首先通过 ChatOpenAI 适配通义千问兼容接口，然后定义三个工具：一是 sql_db_query，用于查询结构化数据；二是 web_search，用于从 ChromaDB 中检索攻略切片；三是 get_realtime_weather，用于访问天气服务。随后，系统通过 ChatPromptTemplate 将用户标识、偏好、等级和当前日期写入系统提示词，再利用 create_tool_calling_agent 组装出可执行的 Agent。')
p('当用户在前端输入旅行问题后，系统会把问题和用户上下文一起提交给 /chat-travel。如果问题涉及景点门票、数据列表等结构化内容，Agent 会优先尝试调用 SQL 工具；如果问题涉及攻略建议、避坑经验或旅行经验，则优先调用向量检索工具；如果用户直接询问天气，则触发天气查询工具。工具结果会作为 intermediate_steps 返回，前端再将其作为“参考详情”展示给用户。')
p('为了提升系统稳定性，当前后端对 SQL 查询做了只读限制。系统只允许执行 SELECT、SHOW、DESCRIBE 和 EXPLAIN 四类语句，并显式阻断 DELETE、DROP、UPDATE 等危险关键字，从而避免开发阶段对数据库造成误操作。')
h2('5.3 景点百科查询模块实现')
p('景点百科查询模块在前端通过独立表单接收景点名称，并采用 Prompt Engineering 的方式引导模型按固定模板返回结果。与通用问答不同，该模块在提示词中显式要求模型输出“景点简介、实用信息、核心看点”等结构化内容，并规定 Markdown 标题和列表格式，从而提高页面展示的稳定性和可读性。')
p('在实现上，景点百科模块并未单独走复杂工具链，而是复用 /chat-travel 接口，将“不要调用工具、直接介绍景点”的指令嵌入问题文本中。这种方式能够降低结构化工具查询对单景点介绍任务的干扰，同时保持与 AI 顾问模块一致的服务入口，简化后端维护成本。')
h2('5.4 智能行程规划模块实现')
figure('plan', '图5-2 智能行程规划程序流程图')
p('智能行程规划模块通过表单收集目的地、游玩天数、预算范围和旅行主题四类输入。其中，天数被限制在 1~15 天之间，预算被划分为“经济穷游、舒适标准、豪华奢享”三个等级，旅行主题可多选，以增强用户输入的规范性。')
p('前端在收集参数后，会将它们拼接为一段面向模型的规划提示词，并明确要求结果按天输出，每天包含上午、午餐、下午和晚餐 / 晚间四个部分，同时要求模型给出交通与住宿建议。这种做法的优点是无需在后端额外编写复杂的规划算法，也能让模型在现有知识与检索结果支持下输出较完整的行程文本。')
p('当后端返回规划结果后，前端会在页面中使用大标题和 Markdown 直接展示按天路书，并在存在来源信息时提供“参考攻略来源”展开区。这样既保留了生成式结果的自然表达优势，又让用户能查看系统是否调用了攻略知识库。')
h2('5.5 攻略游记库与文档上传模块实现')
figure('upload', '图5-3 攻略上传与知识库入库流程图')
p('攻略游记库模块由“静态攻略展示”和“动态上传入库”两部分组成。静态展示部分直接在前端维护若干内置攻略内容，用于演示攻略浏览体验；动态上传部分则在“个人中心”中开放给 VIP 用户。当用户等级不是 VIP 时，上传入口会显示权限提醒，从前端交互层面实现第一层访问控制。')
p('在后端实现中，上传接口会根据文件扩展名选择解析器：PDF 优先使用 PyPDFLoader，必要时回退到 UnstructuredPDFLoader；TXT 使用 TextLoader；DOCX 使用 Docx2txtLoader。解析完成后，系统利用 RecursiveCharacterTextSplitter 按 1000/200 的参数完成文本切片，并为每个切片绑定 user_id、title、category、access_level、source 和 upload_time 等元数据。')
p('完成分块后，系统调用 ChromaDB 的 add_texts 方法写入向量库，同时将标题、分类、权限、上传者、来源文件名和切片数量写入 guides 表。前端“攻略游记”页面通过 /guides 接口拉取最新记录，因此一条上传成功的攻略不仅能够参与后续检索，也能立即在界面中显示为“最新上传”内容。')
h2('5.6 运行状态与辅助机制')
p('为提升系统可维护性，项目在实现阶段增加了若干辅助能力。首先，后端启动时会自动检测数据库连接，并在需要时补齐 guides 表缺失字段；其次，系统提供 /health、/db-status 和 /vector-status 三个状态接口，便于在部署或演示前快速确认模型配置、数据库和向量库是否可用；最后，配置项统一抽取到 travel_config.py 中，避免前端、后端和初始化脚本之间出现参数漂移。')

h1('第6章 系统测试')
h2('6.1 测试环境与测试方法')
p('测试环境采用 Windows 11、本地 Python 3.11 运行环境，前端框架为 Streamlit 1.46.1，后端框架为 FastAPI 0.115.14，关系数据库使用本地 MySQL 服务，向量知识库采用 ChromaDB 持久化目录。测试方法结合了前端功能验证、后端接口调用验证和本地稳定性统计三种方式，既关注页面交互是否符合需求，也关注接口返回是否正确。')
h2('6.2 功能测试')
p('功能测试主要围绕系统页面层面的业务能力展开，包括登录、AI 顾问、景点查询、行程规划、攻略浏览以及 VIP 上传等典型场景。测试过程中分别验证了正常流程、权限限制和结果展示是否符合预期。')
caption('表6-1 功能测试结果')
table(['测试编号', '测试内容', '输入或操作', '预期结果', '测试结果'], [
    ['FT-01', '登录功能', '输入用户ID、密码、偏好和等级后提交', '进入主页面并建立会话状态', '通过'],
    ['FT-02', 'AI旅行顾问', '输入旅行咨询问题', '返回自然语言回答并可查看参考详情', '通过'],
    ['FT-03', '景点百科查询', '输入景点名称，如“泰山”', '返回简介、实用信息与核心看点', '通过'],
    ['FT-04', '智能行程规划', '输入目的地、天数、预算和主题', '返回按天划分的行程文本', '通过'],
    ['FT-05', '攻略浏览', '进入攻略游记页面并展开内置攻略', '可正常阅读攻略内容', '通过'],
    ['FT-06', 'VIP上传攻略', 'VIP 用户上传 TXT/PDF/DOCX 文档', '文档入库成功并显示在最新上传区域', '通过'],
    ['FT-07', '非VIP权限限制', '普通用户尝试进入上传流程', '页面提示权限不足，无法上传', '通过'],
])
h2('6.3 接口与安全性测试')
p('为了验证后端接口可用性和安全限制，本文使用 FastAPI TestClient 对关键接口进行了本地调用测试，重点检查状态接口、数据库接口、向量库接口和 SQL 只读限制。测试结果如表 6-2 所示。')
caption('表6-2 接口与安全性测试结果')
table(['接口或场景', '测试方式', '实际结果'], [
    ['/health', 'GET 请求', '返回 200，结果包含 status=ok、当前模型名称与向量集合名。'],
    ['/db-status', 'GET 请求', '返回 200，成功读取 spots 与 guides 的当前数量。'],
    ['/vector-status', 'GET 请求', '返回 200，成功读取向量库中文档数量。'],
    ['/execute-sql 只读查询', 'POST 提交 SELECT 语句', '返回 200，并正常输出景点记录。'],
    ['/execute-sql 危险语句阻断', 'POST 提交 DELETE 语句', '返回错误信息“仅支持 SELECT / SHOW / DESCRIBE / EXPLAIN 只读语句”。'],
    ['/upload-document', 'POST 提交 case.txt 测试文档', '返回 200，filename 为 case.txt，chunks=1，metadata_saved=true。'],
])
h2('6.4 性能与稳定性测试')
p('在本地环境下，对若干核心接口进行了 5 次重复调用，并统计平均响应时间、最小响应时间和最大响应时间。测试结果表明，系统中不依赖外部大模型推理的本地接口整体响应较快，能够满足原型系统演示需求。')
caption('表6-3 接口响应时间统计')
table(['测试项', '状态码', '平均响应时间/ms', '最小值/ms', '最大值/ms'], [
    ['health', '200', '3.23', '1.96', '7.17'],
    ['db-status', '200', '21.39', '14.14', '33.21'],
    ['vector-status', '200', '143.55', '2.68', '705.65'],
    ['execute-sql-read', '200', '12.26', '3.89', '26.45'],
    ['upload-document(单个TXT)', '200', '1232.00', '-', '-'],
])
p('其中，vector-status 的最大值偏高，主要原因在于向量库首次访问时需要完成懒加载和集合状态检查；上传接口的耗时则包含文本解析、分块、向量化和元数据写入多个阶段，因此比普通状态检测接口更高。总体来看，系统在本地演示环境中运行稳定，没有出现数据库断连、向量库写入失败或接口格式错误等严重问题。')
h2('6.5 测试结果分析')
p('综合功能测试、接口测试与稳定性测试结果可以看出，本系统已经具备较完整的原型能力：前端页面能够完成用户操作闭环，后端接口能够正确处理业务请求，知识库上传与展示链路能够打通，数据库接口也具备基本的安全限制。需要说明的是，AI 顾问与行程规划的最终生成质量仍依赖外部模型服务和网络环境，因此在正式演示前应提前确认模型密钥与网络连接状态。')

h1('第7章 结论')
p('本文围绕“基于 AI 大模型的智能旅行助手”完成了系统设计与原型实现。系统采用 Streamlit 与 FastAPI 构建前后端分离架构，以通义千问模型为语言理解核心，借助 LangChain Agent 实现工具调用，并通过 MySQL 与 ChromaDB 形成结构化查询和非结构化知识检索协同机制。最终实现了 AI 旅行顾问、景点百科查询、智能行程规划、攻略游记浏览以及 VIP 用户攻略上传入库等功能，体现了大模型、Agent 与 RAG 在智慧旅游场景中的结合特色。')
p('受时间和数据条件限制，当前系统仍以毕业设计原型为主，登录权限较轻量，实时业务数据接入能力有限，复杂路线优化仍主要依赖模型生成结果。后续可进一步引入地图服务、酒店与交通实时数据、多语言支持以及更细粒度的知识库重排序机制，逐步将系统从可演示原型提升为更贴近真实业务的智慧旅游应用。')

figures = {
    'use_case': create_use_case_diagram(),
    'module': create_module_diagram(),
    'entity': create_entity_attr_diagram(),
    'er': create_er_diagram(),
    'advisor': create_advisor_flow(),
    'plan': create_plan_flow(),
    'upload': create_upload_flow(),
}

doc = Document(str(SRC_DOC))
ensure_update_fields(doc)

cn_heading = find_paragraph_by_text(doc, '摘  要')
cn_abstract = find_next_nonempty_paragraph(doc, cn_heading)
cn_abstract.text = '本文以智能旅行助手原型系统为研究对象，围绕大模型驱动的旅游咨询、行程规划与攻略知识管理展开设计与实现。系统采用 Streamlit 与 FastAPI 构建前后端分离架构，以阿里云通义千问模型为智能核心，基于 LangChain 搭建具有工具调用能力的 Travel Agent，并结合 MySQL 与 ChromaDB 实现结构化数据查询和非结构化攻略检索。系统实现了 AI 旅行顾问、景点百科查询、智能行程规划、攻略游记库和 VIP 用户文档上传等功能，其中上传文档经过解析、分块和向量化后进入知识库，用于增强后续问答质量。测试结果表明，系统的健康检查、数据库访问、只读 SQL 校验、向量库检索和文档上传链路均能稳定运行，能够满足毕业设计原型系统的主要功能要求。研究结果说明，大模型、Agent 编排和 RAG 机制结合后能够有效提升旅游服务的交互性、个性化和可扩展性。'
style_paragraph(cn_abstract, size=12)
cn_keyword = find_next_matching_paragraph(doc, cn_abstract, lambda text: '关键字' in text or '关键词' in text)
cn_keyword.text = '关键词：智能旅行助手；大语言模型；Agent；RAG；行程规划'
style_paragraph(cn_keyword, size=12)
try:
    cn_keyword_duplicate = find_next_matching_paragraph(doc, cn_keyword, lambda text: '关键字' in text or '关键词' in text)
    if find_paragraph_index(doc, cn_keyword_duplicate) - find_paragraph_index(doc, cn_keyword) <= 3:
        delete_paragraph(cn_keyword_duplicate)
except ValueError:
    pass

en_heading = find_paragraph_by_text(doc, 'Abstract')
en_abstract = find_next_nonempty_paragraph(doc, en_heading)
en_abstract.text = 'This paper designs and implements an intelligent travel assistant prototype driven by large language models. The system adopts a front-end and back-end separation architecture based on Streamlit and FastAPI, uses the Tongyi model as the language core, builds a Travel Agent with tool-calling capability through LangChain, and combines MySQL with ChromaDB to support both structured query and unstructured guide retrieval. The prototype implements AI travel consultation, scenic spot encyclopedia query, itinerary planning, guide management, and VIP document upload. Uploaded documents are parsed, chunked, vectorized, and stored in the knowledge base for subsequent retrieval-augmented answering. Test results show that the key links of system health checking, database access, read-only SQL validation, vector retrieval, and document upload all work correctly. The research verifies the feasibility of combining large language models, Agent orchestration, and RAG mechanisms in smart tourism scenarios.'
style_paragraph(en_abstract, size=12)
en_keyword = find_next_matching_paragraph(doc, en_abstract, lambda text: 'Key' in text or 'keyword' in text.lower())
en_keyword.text = 'Keywords: intelligent travel assistant; large language model; Agent; RAG; itinerary planning'
style_paragraph(en_keyword, size=12)

ref_anchor = find_paragraph_by_text(doc, '参考文献')
body_title = find_paragraph_by_text(doc, '基于AI大模型的智能旅行助手', occurrence=2)
body_title.style = doc.styles['Normal']
body_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
style_paragraph(body_title, size=16, bold=True)
start_idx = find_paragraph_index(doc, body_title)
end_idx = find_paragraph_index(doc, ref_anchor)
for idx in range(end_idx - 1, start_idx, -1):
    delete_paragraph(doc.paragraphs[idx])

for item in body:
    kind = item[0]
    if kind == 'h1':
        insert_paragraph_before(ref_anchor, item[1], style='Heading 1', size=16, bold=True, page_break=True)
    elif kind == 'h2':
        insert_paragraph_before(ref_anchor, item[1], style='Heading 2', size=14, bold=True)
    elif kind == 'h3':
        insert_paragraph_before(ref_anchor, item[1], style='Heading 3', size=12, bold=True)
    elif kind == 'p':
        insert_paragraph_before(ref_anchor, item[1], style='Normal', size=12)
    elif kind == 'caption':
        insert_paragraph_before(ref_anchor, item[1], style='Caption', size=11, alignment=WD_ALIGN_PARAGRAPH.CENTER)
    elif kind == 'figure':
        insert_picture_before(ref_anchor, figures[item[1]], width_inches=6.2)
        insert_paragraph_before(ref_anchor, item[2], style='Caption', size=11, alignment=WD_ALIGN_PARAGRAPH.CENTER)
    elif kind == 'table':
        add_table_before_anchor(doc, ref_anchor, item[1], item[2])

doc.save(str(OUT_DOC))
print(str(OUT_DOC))
