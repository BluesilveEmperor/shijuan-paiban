"""docxutil.py — 低层 OOXML helper（python-docx 未覆盖的页面/样式/域/边框）。

所有长度参数单位为 cm、字号为 pt。函数尽量幂等，便于 reference.docx 反复重写。
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from . import units

_CONTENT_TYPE_DOCX = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
)
_CONTENT_TYPE_DOTX = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml"
)


# --------------------------------------------------------------------------
# 页面
# --------------------------------------------------------------------------
def set_section_page(section, page) -> None:
    """按 PageSpec 设置纸张、边距、页眉页脚距离。"""
    section.page_width = Cm(page.width_cm)
    section.page_height = Cm(page.height_cm)
    section.top_margin = Cm(page.top_cm)
    section.bottom_margin = Cm(page.bottom_cm)
    section.left_margin = Cm(page.left_cm)
    section.right_margin = Cm(page.right_cm)
    section.header_distance = Cm(page.header_cm)
    section.footer_distance = Cm(page.footer_cm)
    section.gutter = Cm(0)


def text_width_cm(page) -> float:
    return page.width_cm - page.left_cm - page.right_cm


# --------------------------------------------------------------------------
# 字体 / 段落属性
# --------------------------------------------------------------------------
def set_rpr_fonts(rpr, latin: str, cjk: str) -> None:
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), cjk)
    rfonts.set(qn("w:cs"), latin)


def apply_run_fonts(run, latin: str, cjk: str) -> None:
    rpr = run._element.get_or_add_rPr()
    set_rpr_fonts(rpr, latin, cjk)


def add_run(paragraph, text: str, *, latin: str = "Times New Roman",
            cjk: str = "宋体", size_pt: float | None = None,
            bold: bool | None = None, italic: bool | None = None,
            color: tuple[int, int, int] | None = None):
    run = paragraph.add_run(text)
    apply_run_fonts(run, latin, cjk)
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    return run


def set_underline(run, val: str = "single") -> None:
    """val ∈ single | double | dotted | wave | wavyHeavy | wavyDbl。"""
    rpr = run._element.get_or_add_rPr()
    u = rpr.find(qn("w:u"))
    if u is None:
        u = OxmlElement("w:u")
        rpr.append(u)
    u.set(qn("w:val"), val)


def set_emphasis_dots(run) -> None:
    """着重号：<w:em w:val="dot"/>。"""
    rpr = run._element.get_or_add_rPr()
    em = rpr.find(qn("w:em"))
    if em is None:
        em = OxmlElement("w:em")
        rpr.append(em)
    em.set(qn("w:val"), "dot")


def set_paragraph_indent_chars(paragraph, chars: int, font_size_pt: float,
                               first_line: bool = True) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    attr = "w:firstLineChars" if first_line else "w:leftChars"
    ind.set(qn(attr), str(int(chars * 100)))
    ind.set(qn("w:firstLine" if first_line else "w:left"),
            str(units.pt_to_twips(chars * font_size_pt)))


def set_paragraph_border_bottom(paragraph, sz_eighth_pt: float = 6,
                                color: str = "000000", space_pt: float = 1.0,
                                val: str = "single") -> None:
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    bottom = pbdr.find(qn("w:bottom"))
    if bottom is None:
        bottom = OxmlElement("w:bottom")
        pbdr.append(bottom)
    bottom.set(qn("w:val"), val)
    bottom.set(qn("w:sz"), str(int(round(sz_eighth_pt))))
    bottom.set(qn("w:space"), str(int(round(space_pt))))
    bottom.set(qn("w:color"), color)


def set_paragraph_shading(paragraph, fill: str = "F2F2F2") -> None:
    ppr = paragraph._p.get_or_add_pPr()
    shd = ppr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        ppr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_paragraph_keep_together(paragraph) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    for tag in ("w:keepNext", "w:keepLines"):
        if ppr.find(qn(tag)) is None:
            ppr.append(OxmlElement(tag))


def set_tab_stops(paragraph, stops_cm: list[tuple[float, WD_TAB_ALIGNMENT]]) -> None:
    for pos, align in stops_cm:
        paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(pos), align)


# --------------------------------------------------------------------------
# 样式
# --------------------------------------------------------------------------
def ensure_style(doc, name: str, kind: WD_STYLE_TYPE = WD_STYLE_TYPE.PARAGRAPH):
    """存在则返回（并清理旧属性由调用方覆盖），不存在则创建。"""
    try:
        return doc.styles[name]
    except KeyError:
        return doc.styles.add_style(name, kind)


def set_style_first_line_chars(style, chars: int, font_size_pt: float) -> None:
    ppr = style.element.get_or_add_pPr()
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    ind.set(qn("w:firstLineChars"), str(int(chars * 100)))
    ind.set(qn("w:firstLine"), str(units.pt_to_twips(chars * font_size_pt)))


def set_style_line_at_least(style, line_pt: float) -> None:
    """把样式的固定行距改成「最小值」，否则 Word 会把内联图片裁成一行高。"""
    ppr = style.element.get_or_add_pPr()
    spacing = ppr.find(qn("w:spacing"))
    if spacing is None:
        spacing = OxmlElement("w:spacing")
        ppr.append(spacing)
    spacing.set(qn("w:line"), str(units.pt_to_twips(line_pt)))
    spacing.set(qn("w:lineRule"), "atLeast")


def set_paragraph_line_at_least(paragraph, line_pt: float) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    spacing = ppr.find(qn("w:spacing"))
    if spacing is None:
        spacing = OxmlElement("w:spacing")
        ppr.append(spacing)
    spacing.set(qn("w:line"), str(units.pt_to_twips(line_pt)))
    spacing.set(qn("w:lineRule"), "atLeast")


def set_character_style_spacing(style, spacing_pt: float) -> None:
    rpr = style.element.get_or_add_rPr()
    sp = rpr.find(qn("w:spacing"))
    if sp is None:
        sp = OxmlElement("w:spacing")
        rpr.append(sp)
    sp.set(qn("w:val"), str(int(round(spacing_pt * 20))))


def configure_paragraph_style(style, *, latin: str, cjk: str,
                              size_pt: float | None = None,
                              bold: bool | None = None,
                              align: WD_ALIGN_PARAGRAPH | None = None,
                              space_before_pt: float = 0,
                              space_after_pt: float = 0,
                              line_pt: float | None = None,
                              line_multiple: float | None = None,
                              first_indent_chars: int = 0,
                              left_indent_cm: float = 0,
                              keep_with_next: bool = False) -> None:
    style.font.name = latin
    set_rpr_fonts(style.element.get_or_add_rPr(), latin, cjk)
    if size_pt is not None:
        style.font.size = Pt(size_pt)
    if bold is not None:
        style.font.bold = bold
    pf = style.paragraph_format
    if align is not None:
        pf.alignment = align
    pf.space_before = Pt(space_before_pt)
    pf.space_after = Pt(space_after_pt)
    if line_pt is not None:
        pf.line_spacing = Pt(line_pt)
    if line_multiple is not None:
        pf.line_spacing = line_multiple
    pf.left_indent = Cm(left_indent_cm)
    pf.keep_with_next = keep_with_next
    # 首行缩进按字符（Word 中文排版语义）
    ppr = style.element.get_or_add_pPr()
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    if first_indent_chars:
        ind.set(qn("w:firstLineChars"), str(first_indent_chars * 100))
        ind.set(qn("w:firstLine"),
                str(units.pt_to_twips(first_indent_chars * (size_pt or 10.5))))
    else:
        for attr in ("w:firstLineChars", "w:firstLine"):
            if ind.get(qn(attr)) is not None:
                del ind.attrib[qn(attr)]


def configure_character_style(style, *, latin: str, cjk: str,
                              size_pt: float | None = None,
                              bold: bool | None = None,
                              color: tuple[int, int, int] | None = None,
                              underline: str | None = None,
                              emphasis_dot: bool = False) -> None:
    style.font.name = latin
    set_rpr_fonts(style.element.get_or_add_rPr(), latin, cjk)
    if size_pt is not None:
        style.font.size = Pt(size_pt)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = RGBColor(*color)
    rpr = style.element.get_or_add_rPr()
    if underline:
        u = rpr.find(qn("w:u"))
        if u is None:
            u = OxmlElement("w:u")
            rpr.append(u)
        u.set(qn("w:val"), underline)
    if emphasis_dot:
        em = rpr.find(qn("w:em"))
        if em is None:
            em = OxmlElement("w:em")
            rpr.append(em)
        em.set(qn("w:val"), "dot")


# --------------------------------------------------------------------------
# 表格
# --------------------------------------------------------------------------
# OOXML 要求 tblPr 子元素按 schema 顺序排列，否则 Word 可能忽略边框
_TBLPR_ORDER = (
    "tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
    "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd",
    "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook",
    "tblCaption", "tblDescription", "tblPrChange",
)


def _local(tag: str) -> str:
    return tag.split("}")[-1]


def _insert_tblpr(tbl_pr, element) -> None:
    name = _local(element.tag)
    rank = _TBLPR_ORDER.index(name) if name in _TBLPR_ORDER else len(_TBLPR_ORDER)
    position = 0
    for i, child in enumerate(list(tbl_pr)):
        child_name = _local(child.tag)
        child_rank = (_TBLPR_ORDER.index(child_name)
                      if child_name in _TBLPR_ORDER else len(_TBLPR_ORDER))
        if child_rank <= rank:
            position = i + 1
    tbl_pr.insert(position, element)


def set_table_borders(table, val: str = "none", sz: float = 4,
                      color: str = "000000") -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        _insert_tblpr(tbl_pr, borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), str(int(round(sz))))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)


def set_table_indent(table, indent_cm: float) -> None:
    tbl_pr = table._tbl.tblPr
    ind = tbl_pr.find(qn("w:tblInd"))
    if ind is None:
        ind = OxmlElement("w:tblInd")
        _insert_tblpr(tbl_pr, ind)
    ind.set(qn("w:w"), str(units.cm_to_twips(indent_cm)))
    ind.set(qn("w:type"), "dxa")


def disable_table_look(table) -> None:
    """关闭首行/首列条件格式（pandoc 默认表样式会给首行加下边框）。"""
    tbl_pr = table._tbl.tblPr
    look = tbl_pr.find(qn("w:tblLook"))
    if look is not None:
        tbl_pr.remove(look)
    look = OxmlElement("w:tblLook")
    look.set(qn("w:val"), "0000")
    look.set(qn("w:firstRow"), "0")
    look.set(qn("w:lastRow"), "0")
    look.set(qn("w:firstColumn"), "0")
    look.set(qn("w:lastColumn"), "0")
    look.set(qn("w:noHBand"), "1")
    look.set(qn("w:noVBand"), "1")
    _insert_tblpr(tbl_pr, look)


def set_table_layout_fixed(table) -> None:
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    if tbl_pr.find(qn("w:tblLayout")) is not None:
        return
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    _insert_tblpr(tbl_pr, layout)


def set_table_width(table, width_cm: float) -> None:
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        _insert_tblpr(tbl_pr, tbl_w)
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(units.cm_to_twips(width_cm)))


def set_col_widths(table, widths_cm: list[float]) -> None:
    for row in table.rows:
        for cell, width in zip(row.cells, widths_cm):
            cell.width = Cm(width)


def set_cell_margins(table, top_cm: float = 0, start_cm: float = 0,
                     bottom_cm: float = 0, end_cm: float = 0) -> None:
    tbl_pr = table._tbl.tblPr
    mar = tbl_pr.find(qn("w:tblCellMar"))
    if mar is not None:
        tbl_pr.remove(mar)
    mar = OxmlElement("w:tblCellMar")
    for tag, value in (("top", top_cm), ("start", start_cm),
                       ("bottom", bottom_cm), ("end", end_cm)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(units.cm_to_twips(value)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    _insert_tblpr(tbl_pr, mar)


def set_cell_vertical_alignment(cell, align=WD_CELL_VERTICAL_ALIGNMENT.CENTER) -> None:
    cell.vertical_alignment = align


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_cell_borders(cell, **edges) -> None:
    """edges: top=('single', 8, '000000', 'dashed') 形式。"""
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge, spec in edges.items():
        val, sz, color = spec[0], spec[1], spec[2]
        dash = spec[3] if len(spec) > 3 else None
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), str(int(round(sz))))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        if dash:
            el.set(qn("w:dashStyle"), dash)


def add_table(doc, rows: int, cols: int, widths_cm: list[float],
              borders: bool = False, align=WD_TABLE_ALIGNMENT.CENTER):
    table = doc.add_table(rows=rows, cols=cols)
    table.alignment = align
    set_table_layout_fixed(table)
    set_table_width(table, sum(widths_cm))
    set_col_widths(table, widths_cm)
    set_cell_margins(table)
    disable_table_look(table)
    if not borders:
        set_table_borders(table, "none")
    return table


def clear_cell(cell) -> None:
    for p in list(cell.paragraphs)[1:]:
        p._element.getparent().remove(p._element)
    for r in list(cell.paragraphs[0].runs):
        r._element.getparent().remove(r._element)


def write_cell(cell, text: str, *, latin: str, cjk: str,
               size_pt: float | None = None, bold: bool = False,
               align=WD_ALIGN_PARAGRAPH.LEFT,
               color: tuple[int, int, int] | None = None,
               line_pt: float | None = None) -> None:
    clear_cell(cell)
    p = cell.paragraphs[0]
    p.alignment = align
    if line_pt is not None:
        p.paragraph_format.line_spacing = Pt(line_pt)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_run(p, text, latin=latin, cjk=cjk, size_pt=size_pt,
            bold=bold, color=color)


# --------------------------------------------------------------------------
# 页眉 / 页脚 / 域
# --------------------------------------------------------------------------
def add_field(paragraph, instr: str, display: str = "1",
              *, latin: str = "Times New Roman", cjk: str = "宋体",
              size_pt: float | None = None, bold: bool = False) -> None:
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), f" {instr} ")
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    set_rpr_fonts(rpr, latin, cjk)
    if bold:
        rpr.append(OxmlElement("w:b"))
    if size_pt is not None:
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(units.pt_to_half_pt(size_pt)))
        rpr.append(sz)
        szcs = OxmlElement("w:szCs")
        szcs.set(qn("w:val"), str(units.pt_to_half_pt(size_pt)))
        rpr.append(szcs)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = display
    r.append(t)
    fld.append(r)
    paragraph._p.append(fld)


def add_footer_text(paragraph, template: str, *, latin: str, cjk: str,
                    size_pt: float, bold: bool = False,
                    color: tuple[int, int, int] | None = None) -> None:
    """把 '第 {PAGE} 页（共 {NUMPAGES} 页）' 渲染为静态文字 + 域。"""
    for token in re.split(r"(\{PAGE\}|\{NUMPAGES\})", template):
        if not token:
            continue
        if token == "{PAGE}":
            add_field(paragraph, "PAGE", "1", latin=latin, cjk=cjk,
                      size_pt=size_pt, bold=bold)
        elif token == "{NUMPAGES}":
            add_field(paragraph, "NUMPAGES", "1", latin=latin, cjk=cjk,
                      size_pt=size_pt, bold=bold)
        else:
            add_run(paragraph, token, latin=latin, cjk=cjk,
                    size_pt=size_pt, bold=bold, color=color)


def add_three_part_header(header, left: str, center: str, right: str,
                          *, text_width_cm: float, latin: str, cjk: str,
                          size_pt: float, bold: bool = False,
                          rule_pt: float = 0.0,
                          color: tuple[int, int, int] | None = None) -> None:
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    set_tab_stops(p, [(text_width_cm / 2, WD_TAB_ALIGNMENT.CENTER),
                      (text_width_cm, WD_TAB_ALIGNMENT.RIGHT)])
    add_run(p, left, latin=latin, cjk=cjk, size_pt=size_pt,
            bold=bold, color=color)
    add_run(p, "\t", latin=latin, cjk=cjk, size_pt=size_pt)
    add_run(p, center, latin=latin, cjk=cjk, size_pt=size_pt,
            bold=bold, color=color)
    add_run(p, "\t", latin=latin, cjk=cjk, size_pt=size_pt)
    add_run(p, right, latin=latin, cjk=cjk, size_pt=size_pt,
            bold=bold, color=color)
    if rule_pt > 0:
        set_paragraph_border_bottom(p, sz_eighth_pt=rule_pt * 8, space_pt=1)


# --------------------------------------------------------------------------
# 图片 / 分页 / 文件
# --------------------------------------------------------------------------
def add_picture(container, path, width_cm: float | None = None,
                height_cm: float | None = None):
    run = container.add_run()
    kwargs = {}
    if width_cm is not None:
        kwargs["width"] = Cm(width_cm)
    if height_cm is not None:
        kwargs["height"] = Cm(height_cm)
    return run.add_picture(str(path), **kwargs)


def add_page_break(doc) -> None:
    from docx.enum.text import WD_BREAK
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def to_dotx(docx_path: Path, dotx_path: Path | None = None) -> Path:
    """复制 docx 并把主文档 content-type 改为 template，得到 .dotx。"""
    docx_path = Path(docx_path)
    dotx_path = Path(dotx_path) if dotx_path else docx_path.with_suffix(".dotx")
    with zipfile.ZipFile(docx_path) as zin, \
            zipfile.ZipFile(dotx_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                text = data.decode("utf-8")
                if _CONTENT_TYPE_DOCX not in text:
                    raise ValueError(f"{docx_path} 缺少 docx 主文档 content-type")
                data = text.replace(_CONTENT_TYPE_DOCX, _CONTENT_TYPE_DOTX).encode("utf-8")
            zout.writestr(item, data)
    return dotx_path


def new_document():
    return Document()
