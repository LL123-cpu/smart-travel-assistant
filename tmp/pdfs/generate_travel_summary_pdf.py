from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, HRFlowable, PageTemplate, Paragraph, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "output" / "pdf" / "travel_assistant_project_summary.md"
OUTPUT = ROOT / "output" / "pdf" / "智能旅行助手项目总结.pdf"

FONT_BODY = "DengXian"
FONT_BOLD = "DengXianBold"
FONT_HEADING = "SimHei"


def register_fonts() -> None:
    fonts_dir = Path("C:/Windows/Fonts")
    pdfmetrics.registerFont(TTFont(FONT_BODY, str(fonts_dir / "Deng.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, str(fonts_dir / "Dengb.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_HEADING, str(fonts_dir / "simhei.ttf")))


def inline_markup(text: str) -> str:
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', text)
    return text


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="SectionCN",
            fontName=FONT_HEADING,
            fontSize=16,
            leading=22,
            textColor=colors.HexColor("#17324D"),
            spaceBefore=12,
            spaceAfter=8,
            keepWithNext=True,
            wordWrap="CJK",
        )
    )
    styles.add(
        ParagraphStyle(
            name="SubsectionCN",
            fontName=FONT_BOLD,
            fontSize=12.5,
            leading=18,
            textColor=colors.HexColor("#245078"),
            spaceBefore=10,
            spaceAfter=5,
            keepWithNext=True,
            wordWrap="CJK",
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyCN",
            fontName=FONT_BODY,
            fontSize=10.5,
            leading=17,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#1F2933"),
            spaceAfter=6,
            wordWrap="CJK",
        )
    )
    styles.add(
        ParagraphStyle(
            name="BulletCN",
            fontName=FONT_BODY,
            fontSize=10.3,
            leading=16,
            leftIndent=11,
            firstLineIndent=-7,
            textColor=colors.HexColor("#1F2933"),
            spaceAfter=4,
            wordWrap="CJK",
        )
    )
    styles.add(
        ParagraphStyle(
            name="CodeCN",
            fontName=FONT_BODY,
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor("#24313F"),
            wordWrap="CJK",
        )
    )
    return styles


def paragraph(text: str, style) -> Paragraph:
    return Paragraph(inline_markup(text), style)


def code_block(lines: list[str], styles) -> Table:
    safe = "<br/>".join(escape(line).replace(" ", "&nbsp;") for line in lines)
    table = Table([[Paragraph(safe, styles["CodeCN"])]], colWidths=[160 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F5F7FA")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#D8DEE6")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def parse_markdown(markdown: str, styles) -> list:
    story = []
    in_code = False
    code_lines: list[str] = []
    body_started = False

    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        if line.startswith("```"):
            if in_code:
                story.append(Spacer(1, 3))
                story.append(code_block(code_lines, styles))
                story.append(Spacer(1, 8))
                in_code = False
                code_lines = []
            else:
                in_code = True
                code_lines = []
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not line.strip() or line.startswith("# ") or line.startswith("生成日期"):
            continue
        if line.startswith("## "):
            if body_started:
                story.append(Spacer(1, 4))
            body_started = True
            story.append(paragraph(line[3:].strip(), styles["SectionCN"]))
            story.append(HRFlowable(width="100%", thickness=0.7, color=colors.HexColor("#D8DEE6"), spaceAfter=7))
            continue
        if line.startswith("### "):
            story.append(paragraph(line[4:].strip(), styles["SubsectionCN"]))
            continue
        if line.startswith("- "):
            story.append(paragraph("- " + line[2:].strip(), styles["BulletCN"]))
            continue
        story.append(paragraph(line.strip(), styles["BodyCN"]))

    return story


def add_header_footer(canvas, doc) -> None:
    canvas.saveState()
    width, height = A4
    canvas.setFont(FONT_BODY, 8)
    canvas.setFillColor(colors.HexColor("#7A8793"))
    canvas.drawString(22 * mm, height - 14 * mm, "AI 智能旅行助手项目总结")
    canvas.drawRightString(width - 22 * mm, height - 14 * mm, f"第 {doc.page} 页")
    canvas.setStrokeColor(colors.HexColor("#D8DEE6"))
    canvas.setLineWidth(0.4)
    canvas.line(22 * mm, height - 17 * mm, width - 22 * mm, height - 17 * mm)
    canvas.restoreState()


def build_pdf() -> None:
    register_fonts()
    styles = build_styles()
    markdown = SOURCE.read_text(encoding="utf-8")

    doc = BaseDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=22 * mm,
        rightMargin=22 * mm,
        topMargin=24 * mm,
        bottomMargin=20 * mm,
        title="AI 智能旅行助手项目总结",
        author="Codex",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="summary", frames=[frame], onPage=add_header_footer)])
    doc.build(parse_markdown(markdown, styles))
    print(OUTPUT)


if __name__ == "__main__":
    build_pdf()
