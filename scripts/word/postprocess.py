#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""postprocess.py — 把 texprep 占位符替换成 Word 表格 / 写作横线。

占位符段落形如 ``@@GRID0001@@``（独占一段），替换后删除该段。
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from . import docxutil, omml


_ESCAPE_RE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!$%&~^|<>])")


def _unescape_md(text: str) -> str:
    """单元格直接写 Word，不经 pandoc，需还原 markdown 转义。"""
    return _ESCAPE_RE.sub(r"\1", text)


def _write_rich(cell, text: str, *, profile, omml_map: dict,
                align=WD_ALIGN_PARAGRAPH.LEFT, size_pt: float | None = None,
                line_pt: float | None = None, bold: bool = False,
                style: str | None = None) -> None:
    """写单元格：文本 + $...$ 转成 OMML（失败则保留原文）。"""
    docxutil.clear_cell(cell)
    p = cell.paragraphs[0]
    if style:
        try:
            p.style = style
        except KeyError:
            pass
    p.alignment = align
    if line_pt is not None:
        p.paragraph_format.line_spacing = Pt(line_pt)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    size = size_pt if size_pt is not None else profile.fonts.size_pt
    pos = 0
    for match in omml.MATH_RE.finditer(text):
        if match.start() > pos:
            docxutil.add_run(p, _unescape_md(text[pos:match.start()]),
                             latin=profile.fonts.latin, cjk=profile.fonts.cjk,
                             size_pt=size, bold=bold)
        latex = match.group(1).strip()
        xml = omml_map.get(latex)
        if xml:
            p._p.append(parse_xml(xml))
        else:
            docxutil.add_run(p, _unescape_md(match.group(0)),
                             latin=profile.fonts.latin,
                             cjk=profile.fonts.cjk, size_pt=size, bold=bold)
        pos = match.end()
    if pos < len(text):
        docxutil.add_run(p, _unescape_md(text[pos:]),
                         latin=profile.fonts.latin,
                         cjk=profile.fonts.cjk, size_pt=size, bold=bold)


def _insert_table_after(paragraph, doc, rows: int, cols: int,
                        widths_cm: list[float], borders: bool = False):
    table = doc.add_table(rows=rows, cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    docxutil.set_table_layout_fixed(table)
    docxutil.set_table_width(table, sum(widths_cm))
    docxutil.set_col_widths(table, widths_cm)
    docxutil.set_cell_margins(table)
    docxutil.disable_table_look(table)
    if not borders:
        docxutil.set_table_borders(table, "none")
    paragraph._p.addnext(table._tbl)
    return table


def _replace_grid(doc, paragraph, block: dict, profile, omml_map: dict) -> int:
    items = block.get("items") or []
    cols = max(1, int(block.get("cols") or 1))
    rows = math.ceil(len(items) / cols) if items else 1
    text_w = profile.page.text_width_cm
    widths = [text_w / cols] * cols
    table = _insert_table_after(paragraph, doc, rows, cols, widths)
    if block.get("indent_cm"):
        docxutil.set_table_indent(table, float(block["indent_cm"]))
    labels = block.get("labels") or "A"
    base = ord(labels[0]) if labels else ord("A")
    idx = 0
    for r in range(rows):
        for c in range(cols):
            cell = table.cell(r, c)
            if idx >= len(items):
                continue
            label = chr(base + idx)
            text = f"{label}. {items[idx]}".strip()
            _write_rich(cell, text, profile=profile, omml_map=omml_map,
                        size_pt=profile.fonts.size_pt,
                        line_pt=profile.fonts.line_pt,
                        style=block.get("cell_style"))
            idx += 1
    return 1


def _replace_cloze(doc, paragraph, block: dict, profile, omml_map: dict) -> int:
    items = block.get("items") or ["", "", "", ""]
    text_w = profile.page.text_width_cm
    widths = [1.1] + [(text_w - 1.1) / 4] * 4
    table = _insert_table_after(paragraph, doc, 1, 5, widths)
    if block.get("indent_cm"):
        docxutil.set_table_indent(table, float(block["indent_cm"]))
    no = block.get("no", "")
    _write_rich(table.cell(0, 0), f"{no}." if no else "",
                profile=profile, omml_map=omml_map,
                size_pt=profile.fonts.size_pt, line_pt=profile.fonts.line_pt,
                style=block.get("cell_style"))
    for i, item in enumerate(items[:4]):
        _write_rich(table.cell(0, i + 1), f"{'ABCD'[i]}. {item}",
                    profile=profile, omml_map=omml_map,
                    size_pt=profile.fonts.size_pt,
                    line_pt=profile.fonts.line_pt,
                    style=block.get("cell_style"))
    return 1


def _replace_code(doc, paragraph, block: dict, profile) -> int:
    """代码块：逐行写成指定样式的段落，保留缩进与原始引号。"""
    lines = block.get("lines") or []
    style = block.get("style")
    if not lines:
        return 0
    size_pt = None
    sdef = profile.styles.get(style) if style else None
    if sdef is not None and sdef.size_pt:
        size_pt = sdef.size_pt
    anchor = paragraph._p
    for line in lines:
        new_p = doc.add_paragraph(style=style)
        if line:
            docxutil.add_run(new_p, line, latin=profile.fonts.mono,
                             cjk=profile.fonts.cjk, size_pt=size_pt)
        anchor.addnext(new_p._p)
        anchor = new_p._p
    return 1


def _replace_table(doc, paragraph, block: dict, profile, omml_map: dict) -> int:
    rows = block.get("rows") or []
    if not rows:
        return 0
    cols = max(len(r) for r in rows)
    text_w = profile.page.text_width_cm
    widths = [text_w / cols] * cols
    table = _insert_table_after(paragraph, doc, len(rows), cols, widths)
    for r, row in enumerate(rows):
        for c in range(cols):
            text = row[c] if c < len(row) else ""
            _write_rich(table.cell(r, c), text, profile=profile,
                        omml_map=omml_map, size_pt=profile.fonts.size_pt,
                        line_pt=profile.fonts.line_pt,
                        style=block.get("cell_style"))
    return 1


def _replace_rule(doc, paragraph, block: dict, profile) -> int:
    p = doc.add_paragraph()
    docxutil.set_paragraph_border_bottom(p, sz_eighth_pt=8, color="000000")
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    paragraph._p.addnext(p._p)
    return 1


def _replace_writing(doc, paragraph, block: dict, profile) -> int:
    lines = max(1, int(block.get("lines") or 8))
    text_w = profile.page.text_width_cm
    table = _insert_table_after(paragraph, doc, lines, 1, [text_w])
    for row in table.rows:
        row.height = Cm(0.83)
        row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        cell = row.cells[0]
        docxutil.set_cell_borders(cell, bottom=("single", 4, "808080"))
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(10)
    return 1


def apply(docx_path: Path, blocks: list[dict], profile,
          out_path: Path | None = None) -> dict:
    doc = Document(str(docx_path))
    # 含图片的段落改成「最小行距」，避免 Word 按固定行距把图裁成一条
    for paragraph in doc.paragraphs:
        if paragraph._p.findall(".//" + qn("w:drawing")):
            docxutil.set_paragraph_line_at_least(
                paragraph, max(profile.fonts.size_pt, 14) * 1.4)
    by_id = {b["id"]: b for b in blocks}

    texts: list[str] = []
    for block in blocks:
        if block.get("type") in ("grid", "cloze"):
            texts.extend(block.get("items") or [])
        elif block.get("type") == "table":
            for row in block.get("rows") or []:
                texts.extend(row)
    omml_map = omml.convert_many(omml.collect(texts))

    replaced = {"grid": 0, "cloze": 0, "writing": 0, "unmatched": 0}
    for paragraph in list(doc.paragraphs):
        key = paragraph.text.strip()
        if not key.startswith("@@") or key not in by_id:
            continue
        block = by_id[key]
        if block["type"] == "grid":
            replaced["grid"] += _replace_grid(doc, paragraph, block, profile,
                                              omml_map)
        elif block["type"] == "cloze":
            replaced["cloze"] += _replace_cloze(doc, paragraph, block, profile,
                                                omml_map)
        elif block["type"] == "writing":
            replaced["writing"] += _replace_writing(doc, paragraph, block, profile)
        elif block["type"] == "table":
            replaced["table"] = replaced.get("table", 0) + _replace_table(
                doc, paragraph, block, profile, omml_map)
        elif block["type"] == "rule":
            replaced["rule"] = replaced.get("rule", 0) + _replace_rule(
                doc, paragraph, block, profile)
        elif block["type"] == "code":
            replaced["code"] = replaced.get("code", 0) + _replace_code(
                doc, paragraph, block, profile)
        parent = paragraph._p.getparent()
        parent.remove(paragraph._p)
    leftover = [p.text for p in doc.paragraphs if "@@" in p.text]
    replaced["unmatched"] = len(leftover)
    replaced["leftover"] = leftover[:5]
    target = Path(out_path) if out_path else Path(docx_path)
    doc.save(str(target))
    return replaced
