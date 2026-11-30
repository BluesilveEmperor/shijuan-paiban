#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_docx.py — Word 模板结构断言（无 LibreOffice 时的兜底验证）。

检查：docx 可打开、页面 A4、边距符合 spec、样式存在且中西文字体正确、
页脚含 PAGE/NUMPAGES 域、dotx content-type 正确、内容非空。

用法::

    python scripts/word/verify_docx.py --all
    python scripts/word/verify_docx.py --subject english --only paper_student
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

sys.dont_write_bytecode = True

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.word import spec as wspec  # noqa: E402
else:
    from . import spec as wspec

ROOT = Path(__file__).resolve().parents[2]
WORD_DIR = ROOT / "templates" / "word"
A4_CM = (21.0, 29.7)
TOL_CM = 0.05
DOTX_CT = "wordprocessingml.template.main+xml"


class Checker:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.notes: list[str] = []

    def check(self, cond: bool, label: str, detail: str = "") -> None:
        if not cond:
            self.failures.append(f"{label}{('：' + detail) if detail else ''}")


def _cm(value) -> float:
    return value.cm


def verify_one(docx_path: Path, spec_obj, profile) -> Checker:
    c = Checker()
    c.check(docx_path.exists(), "文件存在", str(docx_path))
    if not docx_path.exists():
        return c

    doc = Document(str(docx_path))
    section = doc.sections[0]
    page = spec_obj.effective_page(profile)
    c.check(abs(_cm(section.page_width) - page.width_cm) < TOL_CM,
            "页宽", f"{_cm(section.page_width):.2f} != {page.width_cm}")
    c.check(abs(_cm(section.page_height) - page.height_cm) < TOL_CM,
            "页高", f"{_cm(section.page_height):.2f} != {page.height_cm}")
    for name, got, want in (
            ("上边距", section.top_margin, page.top_cm),
            ("下边距", section.bottom_margin, page.bottom_cm),
            ("左边距", section.left_margin, page.left_cm),
            ("右边距", section.right_margin, page.right_cm)):
        c.check(abs(_cm(got) - want) < TOL_CM, name, f"{_cm(got):.2f} != {want}")

    existing = {s.name: s for s in doc.styles}
    for name in profile.styles:
        c.check(name in existing, f"样式存在 {name}")

    normal = existing.get("Normal")
    if normal is not None:
        rfonts = normal.element.find(qn("w:rPr")).find(qn("w:rFonts")) \
            if normal.element.find(qn("w:rPr")) is not None else None
        if rfonts is not None:
            c.check(rfonts.get(qn("w:eastAsia")) == profile.fonts.cjk,
                    "Normal 中文字体",
                    f"{rfonts.get(qn('w:eastAsia'))} != {profile.fonts.cjk}")

    footer_xml = section.footer._element.xml
    c.check("PAGE" in footer_xml, "页脚 PAGE 域")
    c.check("NUMPAGES" in footer_xml, "页脚 NUMPAGES 域")

    body_paras = [p for p in doc.paragraphs if p.text.strip()]
    c.check(len(body_paras) >= 3, "正文非空", f"{len(body_paras)} 段")
    if not spec_obj.answer_mode:
        c.check(len(doc.tables) >= 1, "包含表格", f"{len(doc.tables)} 个")

    if spec_obj.uses_primary_color and profile.primary_color:
        xml = doc.element.xml
        hex_color = "{:02X}{:02X}{:02X}".format(*profile.primary_color)
        c.check(hex_color in xml, "答题卡主色", hex_color)
        c.check(len(doc.tables) >= 5, "答题卡表格数", str(len(doc.tables)))

    dotx = docx_path.with_suffix(".dotx")
    c.check(dotx.exists(), ".dotx 存在")
    if dotx.exists():
        try:
            with zipfile.ZipFile(dotx) as z:
                ct = z.read("[Content_Types].xml").decode("utf-8")
                c.check(DOTX_CT in ct, ".dotx content-type")
                c.check(z.testzip() is None, ".dotx zip 完整")
        except Exception as exc:  # noqa: BLE001
            c.check(False, ".dotx 可读", str(exc))
    try:
        with zipfile.ZipFile(docx_path) as z:
            c.check(z.testzip() is None, ".docx zip 完整")
    except Exception as exc:  # noqa: BLE001
        c.check(False, ".docx 可读", str(exc))
    return c


def verify_reference(path: Path, profile) -> Checker:
    c = Checker()
    c.check(path.exists(), "reference.docx 存在")
    if not path.exists():
        return c
    doc = Document(str(path))
    existing = {s.name: s for s in doc.styles}
    for name in ("Body Text", "First Paragraph", "Compact", "Heading 1",
                 "Image Caption", "Caption", "Table"):
        c.check(name in existing, f"pandoc 样式 {name}")
    section = doc.sections[0]
    c.check(abs(_cm(section.page_width) - profile.page.width_cm) < TOL_CM,
            "reference 页宽")
    return c


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Word 模板结构断言")
    parser.add_argument("--subject", default=wspec.default_subject())
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--only", default=None)
    args = parser.parse_args(argv)

    profile = wspec.load_profile(args.subject)
    templates = wspec.load_templates(args.subject)
    if args.only:
        templates = [t for t in templates if t.key == args.only]
        if not templates:
            print(f"[ERROR] 未找到模板 key: {args.only}")
            return 1

    failed = 0
    total = 0
    for t in templates:
        total += 1
        path = WORD_DIR / t.file
        c = verify_one(path, t, profile)
        if c.failures:
            failed += 1
            print(f"[FAIL] {t.key}")
            for f in c.failures:
                print(f"       - {f}")
        else:
            print(f"[PASS] {t.key}")

    total += 1
    c = verify_reference(WORD_DIR / args.subject / "reference.docx", profile)
    if c.failures:
        failed += 1
        print("[FAIL] reference")
        for f in c.failures:
            print(f"       - {f}")
    else:
        print("[PASS] reference")

    print(f"\n{total - failed}/{total} 通过")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
