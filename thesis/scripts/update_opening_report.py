import os
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt


IN_DOC = Path(os.environ["IN_DOC"])
OUT_DOC = Path(os.environ["OUT_DOC"])


TOPIC_ARGUMENT = [
    (
        "课题名称：",
        "本课题名称为《基于AI大模型的智能旅行助手》，研究目标是面向旅游信息分散、检索效率低和个性化服务不足等问题，设计一个能够理解自然语言需求并提供智能辅助决策的旅行服务系统。课题的研究既有助于探索大语言模型在智慧旅游场景中的落地方式，也具有较强的工程实践价值。"
    ),
    (
        "当前研究现状：",
        "国内外已经出现旅游推荐系统、旅游问答机器人以及基于大模型的出行助手，但多数系统仍以规则推荐、关键词检索或单一问答为主。现有研究在多源数据融合、复杂约束下的行程规划以及知识库持续更新方面仍存在不足。"
    ),
    (
        "存在的问题：",
        "一是结构化旅游数据与非结构化攻略内容协同利用不足，导致回答不够完整；二是系统对复杂用户意图、个性化偏好和动态知识更新的支持还不够稳定。"
    ),
    (
        "拟解决的问题：",
        "本课题围绕“智能旅行助手”这一题目，重点解决自然语言旅行咨询、景点信息查询、智能行程规划、攻略文档入库与检索等问题，使系统能够在旅游场景中提供更实用、更连贯的服务。"
    ),
    (
        "课题创新点：",
        "一是将大语言模型、Agent工具调用与RAG检索增强机制结合到旅游场景中，实现结构化数据与非结构化攻略的协同问答；二是设计攻略文档上传入库机制，使知识库能够持续扩充；三是基于Streamlit、FastAPI、MySQL和ChromaDB构建完整原型，兼顾功能实现与工程实践。"
    ),
]

SCHEME_DESIGN = [
    (
        "功能模块：",
        "本系统主要包括用户接入模块、AI旅行顾问模块、景点百科查询模块、智能行程规划模块、攻略游记库模块和文档上传管理模块。"
    ),
    (
        "",
        "用户接入模块负责登录与会话信息维护；AI旅行顾问模块负责自然语言问答、多轮交互和工具调用；景点百科查询模块负责输出景点简介、开放时间、门票等信息；智能行程规划模块根据目的地、天数、预算和旅行主题生成按天行程；攻略游记库模块负责展示内置攻略和最新上传内容；文档上传管理模块负责解析PDF、DOCX、TXT等文件并写入知识库，供后续检索增强回答使用。"
    ),
    (
        "拟采用的技术：",
        "前端采用Streamlit构建交互界面，后端采用FastAPI提供接口服务；大模型层采用通义千问兼容接口，并结合LangChain构建具备工具调用能力的Travel Agent；结构化数据使用MySQL存储景点与攻略元数据，非结构化文本使用ChromaDB进行向量检索；文档解析采用PyPDF、docx2txt等工具，整体以Python为主要开发语言。"
    ),
]

SCHEDULE = [
    "2025.11-2025.12：完成选题、资料查阅和国内外研究现状调研，明确课题研究目标与总体思路。",
    "2025.12-2026.01：完成系统需求分析和总体方案设计，确定功能模块、系统架构以及数据库与知识库设计方案。",
    "2026.01-2026.02：完成系统详细设计与核心环境搭建，建立后端服务、关系数据库和向量知识库。",
    "2026.02-2026.03：完成前后端主要功能实现与联调，重点实现AI旅行顾问、景点查询、行程规划和攻略上传等模块。",
    "2026.03-2026.04：完成系统测试、功能优化和论文初稿撰写，整理系统设计文档与相关图表。",
    "2026.04-2026.05：根据导师意见修改论文和系统，完成答辩准备、材料整理与最终归档。",
]


def set_run_font(run, size=10.5, bold=False):
    run.font.name = "宋体"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    run.font.bold = bold


def format_paragraph(paragraph):
    paragraph.style = "Normal"
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.25


def reset_cell(cell):
    cell.text = ""
    first = cell.paragraphs[0]
    first.text = ""
    return first


def fill_labeled_content(cell, items):
    reset_cell(cell)
    first_para = True
    for label, text in items:
        paragraph = cell.paragraphs[0] if first_para else cell.add_paragraph()
        first_para = False
        format_paragraph(paragraph)
        if label:
            run = paragraph.add_run(label)
            set_run_font(run, bold=True)
        run = paragraph.add_run(text)
        set_run_font(run, bold=False)


def fill_schedule(cell, items):
    reset_cell(cell)
    first_para = True
    for text in items:
        paragraph = cell.paragraphs[0] if first_para else cell.add_paragraph()
        first_para = False
        format_paragraph(paragraph)
        run = paragraph.add_run(text)
        set_run_font(run, bold=False)


def main():
    doc = Document(str(IN_DOC))
    table = doc.tables[0]

    fill_labeled_content(table.rows[2].cells[1], TOPIC_ARGUMENT)
    fill_labeled_content(table.rows[3].cells[1], SCHEME_DESIGN)
    fill_schedule(table.rows[4].cells[1], SCHEDULE)

    doc.save(str(OUT_DOC))
    print(OUT_DOC)


if __name__ == "__main__":
    main()
