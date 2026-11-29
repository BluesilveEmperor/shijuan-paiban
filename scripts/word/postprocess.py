#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""postprocess.py — 把 texprep 占位符替换成 Word 表格 / 写作横线。

占位符段落形如 ``@@GRID0001@@``（独占一段），替换后删除该段。
"""

from __future__ import annotations

import math
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from . import docxutil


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


def _replace_grid(doc, paragraph, block: dict, profile) -> int:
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
            docxutil.write_cell(cell, text,
                                latin=profile.fonts.latin, cjk=profile.fonts.cjk,
                                size_pt=profile.fonts.size_pt,
                                line_pt=profile.fonts.line_pt,
                                align=WD_ALIGN_PARAGRAPH.LEFT)
            idx += 1
    return 1


def _replace_cloze(doc, paragraph, block: dict, profile) -> int:
    items = block.get("items") or ["", "", "", ""]
    text_w = profile.page.text_width_cm
    widths = [1.1] + [(text_w - 1.1) / 4] * 4
    table = _insert_table_after(paragraph, doc, 1, 5, widths)
    if block.get("indent_cm"):
        docxutil.set_table_indent(table, float(block["indent_cm"]))
    no = block.get("no", "")
    docxutil.write_cell(table.cell(0, 0), f"{no}." if no else "",
                        latin=profile.fonts.latin, cjk=profile.fonts.cjk,
                        size_pt=profile.fonts.size_pt,
                        line_pt=profile.fonts.line_pt)
    for i, item in enumerate(items[:4]):
        docxutil.write_cell(table.cell(0, i + 1),
                            f"{'ABCD'[i]}. {item}",
                            latin=profile.fonts.latin, cjk=profile.fonts.cjk,
                            size_pt=profile.fonts.size_pt,
                            line_pt=profile.fonts.line_pt)
    return 1


def _replace_table(doc, paragraph, block: dict, profile) -> int:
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
            docxutil.write_cell(table.cell(r, c), text,
                                latin=profile.fonts.latin, cjk=profile.fonts.cjk,
                                size_pt=profile.fonts.size_pt,
                                line_pt=profile.fonts.line_pt)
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
    replaced = {"grid": 0, "cloze": 0, "writing": 0, "unmatched": 0}
    for paragraph in list(doc.paragraphs):
        key = paragraph.text.strip()
        if not key.startswith("@@") or key not in by_id:
            continue
        block = by_id[key]
        if block["type"] == "grid":
            replaced["grid"] += _replace_grid(doc, paragraph, block, profile)
        elif block["type"] == "cloze":
            replaced["cloze"] += _replace_cloze(doc, paragraph, block, profile)
        elif block["type"] == "writing":
            replaced["writing"] += _replace_writing(doc, paragraph, block, profile)
        elif block["type"] == "table":
            replaced["table"] = replaced.get("table", 0) + _replace_table(
                doc, paragraph, block, profile)
        elif block["type"] == "rule":
            replaced["rule"] = replaced.get("rule", 0) + _replace_rule(
                doc, paragraph, block, profile)
        parent = paragraph._p.getparent()
        parent.remove(paragraph._p)
    leftover = [p.text for p in doc.paragraphs if "@@" in p.text]
    replaced["unmatched"] = len(leftover)
    replaced["leftover"] = leftover[:5]
    target = Path(out_path) if out_path else Path(docx_path)
    doc.save(str(target))
    return replaced
