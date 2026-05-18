import os
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt


IN_DOC = Path(os.environ["IN_DOC"])
OUT_DOC = Path(os.environ["OUT_DOC"])


def set_run_font(run, size=12, bold=False, east_asia="宋体", latin="Times New Roman"):
    run.font.name = latin
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run.font.size = Pt(size)
    run.font.bold = bold


def format_paragraph_runs(paragraph, size=12, bold=False, east_asia="宋体", latin="Times New Roman"):
    if not paragraph.runs:
        run = paragraph.add_run("")
        set_run_font(run, size=size, bold=bold, east_asia=east_asia, latin=latin)
        return
    for run in paragraph.runs:
        set_run_font(run, size=size, bold=bold, east_asia=east_asia, latin=latin)


def set_para_layout(paragraph, align=None, first_line=None, line_spacing=1.5):
    if align is not None:
        paragraph.alignment = align
    paragraph.paragraph_format.first_line_indent = Pt(first_line) if first_line is not None else None
    paragraph.paragraph_format.line_spacing = line_spacing
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)


def find_paragraph_by_text(doc, text, occurrence=1):
    count = 0
    for p in doc.paragraphs:
        if p.text.strip() == text:
            count += 1
            if count == occurrence:
                return p
    raise ValueError(f"Paragraph not found: {text} (occurrence={occurrence})")


def paragraph_index(doc, target):
    for i, p in enumerate(doc.paragraphs):
        if p._p == target._p:
            return i
    raise ValueError("Paragraph index not found")


def find_next_nonempty(doc, start_index):
    for i in range(start_index + 1, len(doc.paragraphs)):
        if doc.paragraphs[i].text.strip():
            return i
    return -1


def find_next_match(doc, start_index, matcher):
    for i in range(start_index + 1, len(doc.paragraphs)):
        text = doc.paragraphs[i].text.strip()
        if text and matcher(text):
            return i
    return -1


def replace_keyword_line(paragraph, label, content, east_asia="宋体", latin="Times New Roman"):
    paragraph.text = ""
    run1 = paragraph.add_run(label)
    set_run_font(run1, size=12, bold=True, east_asia=east_asia, latin=latin)
    run2 = paragraph.add_run(content)
    set_run_font(run2, size=12, bold=False, east_asia=east_asia, latin=latin)


def format_abstracts(doc):
    cn_title = find_paragraph_by_text(doc, "摘  要")
    en_title = find_paragraph_by_text(doc, "Abstract")

    cn_title_idx = paragraph_index(doc, cn_title)
    en_title_idx = paragraph_index(doc, en_title)

    set_para_layout(cn_title, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=None, line_spacing=1.5)
    format_paragraph_runs(cn_title, size=15, bold=False, east_asia="黑体", latin="Times New Roman")

    cn_abs_idx = find_next_nonempty(doc, cn_title_idx)
    if cn_abs_idx != -1:
        cn_abs = doc.paragraphs[cn_abs_idx]
        set_para_layout(cn_abs, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line=24, line_spacing=1.5)
        format_paragraph_runs(cn_abs, size=12, bold=False, east_asia="宋体", latin="Times New Roman")

    cn_kw_idx = find_next_match(
        doc,
        cn_abs_idx if cn_abs_idx != -1 else cn_title_idx,
        lambda t: "关键字" in t or "关键词" in t,
    )
    if cn_kw_idx != -1 and cn_kw_idx < en_title_idx:
        cn_kw = doc.paragraphs[cn_kw_idx]
        set_para_layout(cn_kw, align=WD_ALIGN_PARAGRAPH.LEFT, first_line=None, line_spacing=1.5)
        text = cn_kw.text.strip()
        content = text.split("：", 1)[1] if "：" in text else text
        replace_keyword_line(cn_kw, "关键词：", content, east_asia="宋体", latin="Times New Roman")

    set_para_layout(en_title, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=None, line_spacing=1.5)
    format_paragraph_runs(en_title, size=15, bold=True, east_asia="黑体", latin="Times New Roman")

    en_title_idx = paragraph_index(doc, en_title)
    en_abs_idx = find_next_nonempty(doc, en_title_idx)
    if en_abs_idx != -1:
        en_abs = doc.paragraphs[en_abs_idx]
        set_para_layout(en_abs, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line=24, line_spacing=1.5)
        format_paragraph_runs(en_abs, size=12, bold=False, east_asia="宋体", latin="Times New Roman")

    en_kw_idx = find_next_match(
        doc,
        en_abs_idx if en_abs_idx != -1 else en_title_idx,
        lambda t: "keywords" in t.lower() or "key  words" in t.lower() or "key words" in t.lower(),
    )
    if en_kw_idx != -1:
        en_kw = doc.paragraphs[en_kw_idx]
        set_para_layout(en_kw, align=WD_ALIGN_PARAGRAPH.LEFT, first_line=None, line_spacing=1.5)
        text = en_kw.text.strip()
        content = text.split(":", 1)[1].lstrip() if ":" in text else text
        replace_keyword_line(en_kw, "Keywords: ", content, east_asia="宋体", latin="Times New Roman")


def format_body(doc):
    body_title = find_paragraph_by_text(doc, "基于AI大模型的智能旅行助手", occurrence=2)
    ref_heading = find_paragraph_by_text(doc, "参考文献")

    start_idx = paragraph_index(doc, body_title)
    ref_idx = paragraph_index(doc, ref_heading)

    # Main title above chapter 1
    set_para_layout(body_title, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=None, line_spacing=1.5)
    format_paragraph_runs(body_title, size=16, bold=False, east_asia="黑体", latin="Times New Roman")

    chapter_re = re.compile(r"^第\d+章\s")
    h2_re = re.compile(r"^\d+\.\d+\s")
    h3_re = re.compile(r"^\d+\.\d+\.\d+\s")
    caption_re = re.compile(r"^[图表]\d+-\d+")

    for i in range(start_idx + 1, ref_idx):
        p = doc.paragraphs[i]
        text = p.text.strip()
        if not text:
            continue
        if chapter_re.match(text):
            set_para_layout(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=None, line_spacing=1.5)
            format_paragraph_runs(p, size=15, bold=False, east_asia="黑体", latin="Times New Roman")
        elif h3_re.match(text):
            set_para_layout(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line=24, line_spacing=1.5)
            format_paragraph_runs(p, size=12, bold=False, east_asia="黑体", latin="Times New Roman")
        elif h2_re.match(text):
            set_para_layout(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line=None, line_spacing=1.5)
            format_paragraph_runs(p, size=14, bold=False, east_asia="黑体", latin="Times New Roman")
        elif caption_re.match(text):
            set_para_layout(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=None, line_spacing=1.5)
            format_paragraph_runs(p, size=10.5, bold=False, east_asia="宋体", latin="Times New Roman")
        else:
            set_para_layout(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line=24, line_spacing=1.5)
            format_paragraph_runs(p, size=12, bold=False, east_asia="宋体", latin="Times New Roman")


def format_reference_and_ack(doc):
    ref_heading = find_paragraph_by_text(doc, "参考文献")
    ack_heading = find_paragraph_by_text(doc, "致  谢")

    ref_idx = paragraph_index(doc, ref_heading)
    ack_idx = paragraph_index(doc, ack_heading)

    set_para_layout(ref_heading, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=None, line_spacing=1.5)
    format_paragraph_runs(ref_heading, size=15, bold=False, east_asia="黑体", latin="Times New Roman")

    ref_item_re = re.compile(r"^\[\d+\]")
    for i in range(ref_idx + 1, ack_idx):
        p = doc.paragraphs[i]
        text = p.text.strip()
        if not text:
            continue
        if ref_item_re.match(text):
            set_para_layout(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line=None, line_spacing=1.5)
            format_paragraph_runs(p, size=10.5, bold=False, east_asia="宋体", latin="Times New Roman")

    set_para_layout(ack_heading, align=WD_ALIGN_PARAGRAPH.CENTER, first_line=None, line_spacing=1.5)
    format_paragraph_runs(ack_heading, size=15, bold=False, east_asia="黑体", latin="Times New Roman")

    for i in range(ack_idx + 1, len(doc.paragraphs)):
        p = doc.paragraphs[i]
        text = p.text.strip()
        if not text:
            continue
        set_para_layout(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line=24, line_spacing=1.5)
        format_paragraph_runs(p, size=12, bold=False, east_asia="宋体", latin="Times New Roman")


def format_header(doc):
    # Keep the existing section/page-number structure, only align body-page header text with template.
    if len(doc.sections) >= 4:
        header = doc.sections[3].header
        if not header.paragraphs:
            p = header.add_paragraph()
        else:
            p = header.paragraphs[0]
        p.text = "河北师范大学汇华学院本科毕业论文（设计）"
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        format_paragraph_runs(p, size=9, bold=False, east_asia="楷体", latin="Times New Roman")


def main():
    doc = Document(str(IN_DOC))
    format_abstracts(doc)
    format_body(doc)
    format_reference_and_ack(doc)
    format_header(doc)
    doc.save(str(OUT_DOC))
    print(OUT_DOC)


if __name__ == "__main__":
    main()

