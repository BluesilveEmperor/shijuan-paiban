#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_word_templates.py — Word 模板存在性与结构回归（不需 Word/LibreOffice）。

缺 python-docx 或模板尚未生成时跳过（SKIP），保证纯 LaTeX 环境也能跑通。
"""

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FAILS = []


def check(cond, label, detail=""):
    if not cond:
        FAILS.append(f"FAIL {label}{('：' + detail) if detail else ''}")


def main():
    try:
        from scripts.word import spec as wspec
    except Exception as exc:  # noqa: BLE001
        print(f"SKIP: 无法导入 scripts.word（{exc}）")
        return 0

    subject = "english"
    profile = wspec.load_profile(subject)
    templates = wspec.load_templates(subject)
    word_dir = ROOT / "templates" / "word"
    check(bool(templates), "模板清单非空")
    check(len({t.key for t in templates}) == len(templates), "模板 key 唯一")

    missing = []
    for t in templates:
        docx = word_dir / t.file
        if not docx.exists():
            missing.append(str(docx.relative_to(ROOT)))
            continue
        dotx = docx.with_suffix(".dotx")
        check(dotx.exists(), f"{t.key} 有 .dotx")
        if dotx.exists():
            with zipfile.ZipFile(dotx) as z:
                ct = z.read("[Content_Types].xml").decode("utf-8")
                check("wordprocessingml.template.main+xml" in ct,
                      f"{t.key} dotx content-type")
        with zipfile.ZipFile(docx) as z:
            check(z.testzip() is None, f"{t.key} zip 完整")

    if missing:
        print("SKIP: 模板尚未生成，先运行 build_templates.py：")
        for m in missing:
            print("      " + m)
        return 0

    try:
        from docx import Document
    except Exception as exc:  # noqa: BLE001
        print(f"SKIP: 缺 python-docx（{exc}）")
        return 0

    for t in templates:
        doc = Document(str(word_dir / t.file))
        names = {s.name for s in doc.styles}
        for style in profile.styles:
            check(style in names, f"{t.key} 样式 {style}")
        footer = doc.sections[0].footer._element.xml
        check("PAGE" in footer and "NUMPAGES" in footer, f"{t.key} 页脚域")

    ref = word_dir / subject / "reference.docx"
    check(ref.exists(), "reference.docx 存在")
    if ref.exists():
        doc = Document(str(ref))
        names = {s.name for s in doc.styles}
        for style in ("Body Text", "First Paragraph", "Compact", "Heading 1"):
            check(style in names, f"reference 样式 {style}")

    if FAILS:
        for f in FAILS:
            print(f)
        return 1
    print("test_word_templates: all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
