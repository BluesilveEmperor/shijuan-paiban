#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_templates.py — 生成 templates/word/<subject>/ 下的 Word 模板。

产物：每套模板的 .docx + .dotx，外加 pandoc 用的 reference.docx。

用法::

    python scripts/word/build_templates.py --subject english
    python scripts/word/build_templates.py --all --force
    python scripts/word/build_templates.py --subject english --reference-only
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

sys.dont_write_bytecode = True

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.word import docxutil, style, toolchain  # noqa: E402
    from scripts.word import spec as wspec  # noqa: E402
else:
    from . import docxutil, style, toolchain
    from . import spec as wspec

ROOT = Path(__file__).resolve().parents[2]
WORD_DIR = ROOT / "templates" / "word"


class _ReferenceShell:
    """给 reference.docx 复用页眉页脚设置的最小壳对象。"""

    answer_mode = False
    header_left = None
    header_center = None
    header_right = None
    header_color = None
    head_rule_pt = None
    footer_bold = None
    footer_color = None

    def effective_page(self, profile):
        return profile.page

    def effective_footer(self, profile):
        return profile.header.footer


def _set_header_footer(doc, spec_obj, profile) -> None:
    section = doc.sections[0]
    page = spec_obj.effective_page(profile)
    fonts = profile.fonts

    header = section.header
    header.is_linked_to_previous = False
    left = (spec_obj.header_left if spec_obj.header_left is not None
            else profile.header.left)
    center = (spec_obj.header_center if spec_obj.header_center is not None
              else profile.header.center)
    right = (spec_obj.header_right if spec_obj.header_right is not None
             else profile.header.right)
    color = (spec_obj.header_color if spec_obj.header_color is not None
             else profile.header.text_color)
    rule = (spec_obj.head_rule_pt if spec_obj.head_rule_pt is not None
            else profile.header.head_rule_pt)
    if left or center or right:
        docxutil.add_three_part_header(
            header, left, center, right,
            text_width_cm=page.text_width_cm,
            latin=fonts.latin, cjk=fonts.cjk,
            size_pt=fonts.size_pt + 0.5, bold=False,
            rule_pt=rule, color=color)

    footer = section.footer
    footer.is_linked_to_previous = False
    para = footer.paragraphs[0]
    for run in list(para.runs):
        run._element.getparent().remove(run._element)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = 0
    para.paragraph_format.space_after = 0
    cjk = fonts.kai if profile.header.footer_font == "kai" else fonts.cjk
    docxutil.add_footer_text(
        para, spec_obj.effective_footer(profile),
        latin=fonts.latin, cjk=cjk,
        size_pt=(profile.header.footer_size_pt or fonts.size_pt),
        bold=(spec_obj.footer_bold if spec_obj.footer_bold is not None
              else profile.header.footer_bold),
        color=(spec_obj.footer_color or profile.header.text_color))


def build_one(spec_obj, profile, *, force: bool = True) -> tuple[Path, Path]:
    doc = docxutil.new_document()
    page = spec_obj.effective_page(profile)
    docxutil.set_section_page(doc.sections[0], page)
    style.build_styles(doc, profile)
    _set_header_footer(doc, spec_obj, profile)
    wspec.build_sample(doc, spec_obj, profile)

    out = WORD_DIR / spec_obj.file
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and not force:
        return out, out.with_suffix(".dotx")
    doc.save(str(out))
    dotx = docxutil.to_dotx(out)
    return out, dotx


def build_reference(profile, out_path: Path) -> Path:
    """以 pandoc 默认 reference.docx 为底，套用本学科页面/样式/页眉页脚。"""
    pandoc = toolchain.require("pandoc")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="word-ref-") as tmp:
        base = Path(tmp) / "reference.docx"
        proc = toolchain.run(
            [pandoc, "-o", str(base), "--print-default-data-file",
             "reference.docx"])
        if not base.exists():
            raise RuntimeError(
                "无法导出 pandoc 默认 reference.docx：\n"
                + (proc.stderr or proc.stdout or ""))
        doc = Document(str(base))
        docxutil.set_section_page(doc.sections[0], profile.page)
        style.build_styles(doc, profile, with_pandoc_styles=True)
        _set_header_footer(doc, _ReferenceShell(), profile)
        doc.save(str(out_path))
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 Word 模板")
    parser.add_argument("--subject", default=wspec.default_subject())
    parser.add_argument("--all", action="store_true", help="生成该学科全部模板")
    parser.add_argument("--only", default=None, help="只生成指定 key")
    parser.add_argument("--reference-only", action="store_true")
    parser.add_argument("--no-force", action="store_true", help="已存在则跳过")
    args = parser.parse_args(argv)

    profile = wspec.load_profile(args.subject)
    templates = wspec.load_templates(args.subject)
    if args.only:
        templates = [t for t in templates if t.key == args.only]
        if not templates:
            print(f"[ERROR] 未找到模板 key: {args.only}")
            return 1

    force = not args.no_force
    ok = 0
    if not args.reference_only:
        for t in templates:
            try:
                docx_path, _dotx_path = build_one(t, profile, force=force)
                print(f"  [OK] {t.key:<22} -> {docx_path.relative_to(ROOT)}"
                      f" (+ .dotx)")
                ok += 1
            except Exception as exc:  # noqa: BLE001
                print(f"  [FAIL] {t.key}: {exc}")

    ref = WORD_DIR / args.subject / "reference.docx"
    try:
        build_reference(profile, ref)
        print(f"  [OK] reference           -> {ref.relative_to(ROOT)}")
    except Exception as exc:  # noqa: BLE001
        print(f"  [FAIL] reference: {exc}")

    print(f"完成：{ok}/{len(templates)} 模板")
    return 0 if ok == len(templates) else 1


if __name__ == "__main__":
    sys.exit(main())
