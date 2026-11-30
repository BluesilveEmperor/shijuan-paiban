"""style.py — 由 SubjectProfile 生成 Word 样式集。

包含：
  1. Normal（正文）字体、字号、行距、首行缩进；
  2. 学科自定义段落/字符样式（spec.styles）；
  3. pandoc 转换必需样式（reference.docx 用），缺失时补建，存在时只覆写字体。
"""

from __future__ import annotations

from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH

from . import docxutil

_ALIGN = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}

# pandoc docx writer 会引用的段落样式；reference.docx 中必须存在且字体正确
PANDOC_PARAGRAPH_STYLES = (
    "Body Text", "First Paragraph", "Compact", "Block Text", "Table",
    "Caption", "Image Caption", "Figure", "Footnote Text", "TOC Heading",
    "Heading 1", "Heading 2", "Heading 3", "Heading 4", "Heading 5",
    "Heading 6", "Source Code",
)
PANDOC_CHARACTER_STYLES = ("Hyperlink", "Verbatim Char", "Footnote Reference")


def _fonts_for(profile, font_key: str) -> tuple[str, str]:
    fonts = profile.fonts
    latin = fonts.latin
    if font_key == "latin":
        return latin, fonts.cjk
    if font_key == "sans":
        return latin, fonts.sans
    if font_key == "kai":
        return latin, fonts.kai
    if font_key == "mono":
        return fonts.mono, fonts.cjk
    return latin, fonts.cjk


def build_styles(doc, profile, *, with_pandoc_styles: bool = False) -> None:
    fonts = profile.fonts

    normal = doc.styles["Normal"]
    normal.font.name = fonts.latin
    docxutil.set_rpr_fonts(normal.element.get_or_add_rPr(), fonts.latin, fonts.cjk)
    normal.font.size = _pt(fonts.size_pt)
    if fonts.line_pt is not None:
        normal.paragraph_format.line_spacing = _pt(fonts.line_pt)
    elif fonts.line_multiple is not None:
        normal.paragraph_format.line_spacing = fonts.line_multiple
    normal.paragraph_format.space_before = _pt(0)
    normal.paragraph_format.space_after = _pt(0)

    # 文档默认字体（docDefaults），保证空段落也用对字体
    _set_doc_defaults(doc, fonts)

    for name, sdef in profile.styles.items():
        latin, cjk = _fonts_for(profile, sdef.font)
        if sdef.kind == "char":
            style = docxutil.ensure_style(doc, name, WD_STYLE_TYPE.CHARACTER)
            docxutil.configure_character_style(
                style, latin=latin, cjk=cjk, size_pt=sdef.size_pt,
                bold=sdef.bold, color=sdef.color,
                underline=sdef.underline, emphasis_dot=sdef.emphasis_dot)
        else:
            style = docxutil.ensure_style(doc, name, WD_STYLE_TYPE.PARAGRAPH)
            docxutil.configure_paragraph_style(
                style, latin=latin, cjk=cjk, size_pt=sdef.size_pt,
                bold=sdef.bold, align=_ALIGN.get(sdef.align or ""),
                space_before_pt=sdef.space_before_pt,
                space_after_pt=sdef.space_after_pt,
                line_pt=sdef.line_pt, line_multiple=sdef.line_multiple,
                first_indent_chars=sdef.first_indent_chars,
                left_indent_cm=sdef.left_indent_cm,
                keep_with_next=sdef.keep_with_next)
            if sdef.char_spacing_pt is not None:
                docxutil.set_character_style_spacing(style, sdef.char_spacing_pt)

    if with_pandoc_styles:
        _ensure_pandoc_styles(doc, profile)


def _ensure_pandoc_styles(doc, profile) -> None:
    fonts = profile.fonts
    existing = {s.name: s for s in doc.styles}
    for name in PANDOC_PARAGRAPH_STYLES:
        style = existing.get(name)
        if style is None:
            style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            existing[name] = style
        docxutil.set_rpr_fonts(style.element.get_or_add_rPr(), fonts.latin, fonts.cjk)
        style.font.name = fonts.latin
        # 只在未显式设字号时补默认字号，避免破坏 Heading 层级
        if style.font.size is None:
            style.font.size = _pt(fonts.size_pt)
        if name in ("Body Text", "First Paragraph", "Compact"):
            style.paragraph_format.line_spacing = (
                _pt(fonts.line_pt) if fonts.line_pt is not None
                else fonts.line_multiple)
            style.paragraph_format.space_before = _pt(0)
            style.paragraph_format.space_after = _pt(0)
            docxutil.set_style_first_line_chars(
                style, fonts.first_indent_chars, fonts.size_pt)
            # 固定行距会裁剪内联图片；段落行距改为「最小值」
            if fonts.line_pt is not None:
                docxutil.set_style_line_at_least(style, fonts.line_pt)

    for name in PANDOC_CHARACTER_STYLES:
        style = existing.get(name)
        if style is None:
            style = doc.styles.add_style(name, WD_STYLE_TYPE.CHARACTER)
            existing[name] = style
        docxutil.set_rpr_fonts(style.element.get_or_add_rPr(), fonts.latin, fonts.cjk)


def _set_doc_defaults(doc, fonts) -> None:
    """写 styles.xml 的 w:docDefaults，覆盖 Word 默认 Calibri/等线。"""
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    styles_el = doc.styles.element
    rpr_default = styles_el.find(qn("w:docDefaults"))
    if rpr_default is None:
        rpr_default = OxmlElement("w:docDefaults")
        styles_el.insert(0, rpr_default)
    rpr = rpr_default.find(qn("w:rPrDefault"))
    if rpr is None:
        rpr = OxmlElement("w:rPrDefault")
        rpr_default.append(rpr)
    inner = rpr.find(qn("w:rPr"))
    if inner is None:
        inner = OxmlElement("w:rPr")
        rpr.append(inner)
    docxutil.set_rpr_fonts(inner, fonts.latin, fonts.cjk)
    sz = inner.find(qn("w:sz"))
    if sz is None:
        sz = OxmlElement("w:sz")
        inner.append(sz)
    sz.set(qn("w:val"), str(int(round(fonts.size_pt * 2))))
    szcs = inner.find(qn("w:szCs"))
    if szcs is None:
        szcs = OxmlElement("w:szCs")
        inner.append(szcs)
    szcs.set(qn("w:val"), str(int(round(fonts.size_pt * 2))))


def _pt(value: float):
    from docx.shared import Pt
    return Pt(value)
