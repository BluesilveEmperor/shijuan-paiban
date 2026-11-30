"""omml.py — 把 LaTeX 公式批量转成 Word 原生 OMML（借助 pandoc）。

pandoc 只对正文流里的 ``$...$`` 生成 OMML；选项表/表格是后处理生成的，
这里一次性把所有公式转好，再按公式文本插入对应单元格。
"""

from __future__ import annotations

import re
import tempfile
import zipfile
from pathlib import Path

from lxml import etree

from . import toolchain

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
MATH_RE = re.compile(r"\$([^$]+)\$")


def collect(texts: list[str]) -> list[str]:
    found: list[str] = []
    for text in texts:
        for match in MATH_RE.finditer(text or ""):
            found.append(match.group(1).strip())
    return list(dict.fromkeys(f for f in found if f))


def convert_many(formulas: list[str]) -> dict[str, str]:
    """返回 {latex: oMath_xml}；失败返回空 dict（调用方退回纯文本）。"""
    unique = list(dict.fromkeys(f.strip() for f in formulas if f.strip()))
    if not unique:
        return {}
    try:
        pandoc = toolchain.require("pandoc")
    except Exception:  # noqa: BLE001
        return {}
    with tempfile.TemporaryDirectory(prefix="omml-") as tmp:
        src = Path(tmp) / "math.md"
        src.write_text("\n\n".join(f"${f}$" for f in unique), encoding="utf-8")
        out = Path(tmp) / "math.docx"
        toolchain.run([pandoc, str(src), "-f", "markdown+tex_math_dollars",
                       "-t", "docx", "-o", str(out)], timeout=180)
        if not out.exists():
            return {}
        xml = zipfile.ZipFile(out).read("word/document.xml")
    root = etree.fromstring(xml)
    elements = list(root.iter(f"{{{M_NS}}}oMath"))
    if len(elements) != len(unique):
        return {}
    return {formula: etree.tostring(el, encoding="unicode")
            for formula, el in zip(unique, elements)}
