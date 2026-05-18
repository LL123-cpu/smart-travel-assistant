import os
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.table import CT_Tbl


IN_DOC = Path(os.environ["IN_DOC"])
OUT_DOC = Path(os.environ["OUT_DOC"])


def find_paragraph_by_text(doc, text, occurrence=1):
    count = 0
    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == text:
            count += 1
            if count == occurrence:
                return paragraph
    raise ValueError(f"Paragraph not found: {text} (occurrence={occurrence})")


def paragraph_index(doc, target):
    for i, paragraph in enumerate(doc.paragraphs):
        if paragraph._p == target._p:
            return i
    raise ValueError("Paragraph index not found")


def set_keep_with_next(paragraph, value=True):
    paragraph.paragraph_format.keep_with_next = value
    paragraph.paragraph_format.keep_together = value


def set_page_break_before(paragraph, value=True):
    paragraph.paragraph_format.page_break_before = value


def get_next_table(doc, after_paragraph):
    found_after = False
    for child in doc.element.body.iterchildren():
        if child == after_paragraph._p:
            found_after = True
            continue
        if found_after and isinstance(child, CT_Tbl):
            return Table(child, doc)
    raise ValueError("Next table not found")


def prevent_row_split(table):
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = tr_pr.find(qn("w:cantSplit"))
        if cant_split is None:
            cant_split = OxmlElement("w:cantSplit")
            tr_pr.append(cant_split)


def main():
    doc = Document(str(IN_DOC))

    body_title = find_paragraph_by_text(doc, "基于AI大模型的智能旅行助手", occurrence=2)
    chapter_one = find_paragraph_by_text(doc, "第1章 绪论")
    first_section_heading = find_paragraph_by_text(doc, "1.1 研究背景")

    set_keep_with_next(body_title, True)
    set_keep_with_next(chapter_one, True)
    set_page_break_before(body_title, False)
    set_page_break_before(chapter_one, False)
    first_section_heading.paragraph_format.keep_together = True

    tech_table_caption = find_paragraph_by_text(doc, "表3-2 系统技术需求")
    tech_table = get_next_table(doc, tech_table_caption)
    set_page_break_before(tech_table_caption, True)
    set_keep_with_next(tech_table_caption, True)
    prevent_row_split(tech_table)

    doc.save(str(OUT_DOC))
    print(OUT_DOC)


if __name__ == "__main__":
    main()
