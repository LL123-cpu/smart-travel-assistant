# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
from zipfile import ZipFile

from lxml import etree


NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W_P = f"{{{NS['w']}}}p"


def paragraph_text(element):
    return "".join(t.text or "" for t in element.xpath(".//w:t", namespaces=NS)).strip()


def has_picture(element):
    return bool(element.xpath(".//w:drawing | .//w:pict", namespaces=NS))


def find_paragraph(body, predicate):
    for element in body:
        if element.tag == W_P and predicate(paragraph_text(element), element):
            return element
    return None


def find_figure_block(body, caption_text):
    children = list(body)
    for index, element in enumerate(children):
        if element.tag != W_P:
            continue
        if caption_text in paragraph_text(element):
            caption = element
            image = None
            for prev in reversed(children[:index]):
                if prev.tag == W_P and has_picture(prev):
                    image = prev
                    break
                if prev.tag == W_P and paragraph_text(prev):
                    break
            if image is None:
                raise RuntimeError(f"未找到题注“{caption_text}”前的图片段落")
            return image, caption
    raise RuntimeError(f"未找到题注：{caption_text}")


def move_block_after(body, anchor, elements):
    for element in elements:
        body.remove(element)
    insert_at = list(body).index(anchor) + 1
    for offset, element in enumerate(elements):
        body.insert(insert_at + offset, element)


def adjust_document_xml(xml_bytes):
    root = etree.fromstring(xml_bytes)
    body = root.find("w:body", namespaces=NS)

    moves = [
        (
            "图5 AI旅行顾问程序流程图",
            lambda text, _element: text.startswith("为了避免模型生成危险 SQL"),
        ),
        (
            "图6 智能行程规划程序流程图",
            lambda text, _element: text.startswith("后端返回结果后，前端以 Markdown 形式展示定制路书"),
        ),
        (
            "图7 攻略上传与知识库入库流程图",
            lambda text, _element: text.startswith("完成切片后，系统调用 ChromaDB 的 add_texts 写入向量库"),
        ),
    ]

    for caption_text, anchor_predicate in moves:
        image, caption = find_figure_block(body, caption_text)
        anchor = find_paragraph(body, anchor_predicate)
        if anchor is None:
            raise RuntimeError(f"未找到“{caption_text}”对应的目标说明段落")
        move_block_after(body, anchor, [image, caption])

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def choose_source(desktop):
    explicit = os.environ.get("SOURCE_DOC") or (sys.argv[1] if len(sys.argv) > 1 else "")
    if explicit:
        source = Path(explicit)
        if source.exists():
            return source
        raise RuntimeError(f"指定的源文档不存在：{source}")

    candidates = [
        path
        for path in desktop.glob("*.docx")
        if "流程图位置调整版" not in path.name and "个人简历" not in path.name
    ]
    if not candidates:
        raise RuntimeError("桌面未找到可处理的论文 docx")
    return max(candidates, key=lambda path: path.stat().st_mtime)


def main():
    desktop = Path.home() / "Desktop"
    source = choose_source(desktop)
    explicit_output = os.environ.get("OUTPUT_DOC") or (sys.argv[2] if len(sys.argv) > 2 else "")
    output = Path(explicit_output) if explicit_output else desktop / f"{source.stem}_流程图位置调整版.docx"
    temp_output = desktop / f"~codex_{source.stem}_流程图位置调整版.tmp"

    with ZipFile(source, "r") as zin, ZipFile(temp_output, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                data = adjust_document_xml(data)
            zout.writestr(item, data)

    temp_output.replace(output)
    print(source)
    print(output)


if __name__ == "__main__":
    main()
