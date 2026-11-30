#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tex2docx.py — 试卷 .tex → Word (.docx)。

流程：
  1. 展开 \\input；把 TikZ / PDF 图转成 600 DPI PNG；
  2. texprep 转 Pandoc Markdown（custom-style + 占位符）；
  3. pandoc → docx（公式自动转 OMML），reference.docx 提供版式；
  4. postprocess 把占位符换成表格 / 写作横线。

用法::

    python scripts/word/tex2docx.py 英语卷-某考试.tex -o out/
    python scripts/word/tex2docx.py 试卷.tex -o out --mode answers --dpi 600
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

sys.dont_write_bytecode = True

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.word import postprocess, texprep, tikz, toolchain  # noqa: E402
    from scripts.word import spec as wspec  # noqa: E402
else:
    from . import postprocess, texprep, tikz, toolchain
    from . import spec as wspec

ROOT = Path(__file__).resolve().parents[2]


def detect_mode(tex_text: str, filename: str, override: str | None) -> str:
    if override:
        return override
    if "answers" in tex_text.split(r"\begin{document}")[0]:
        return "answers"
    if any(key in filename for key in ("答案", "answer", "_ans", "daan")):
        return "answers"
    return "student"


def _conversion_table(subject: str) -> dict:
    module = __import__(f"scripts.word.specs.{subject}", fromlist=["CONVERSION"])
    return module.CONVERSION


def convert(tex_path: Path, outdir: Path, *, subject: str = "english",
            mode: str | None = None, dpi: int = 600,
            keep_md: bool = False, reference: Path | None = None) -> dict:
    tex_path = Path(tex_path).resolve()
    outdir = Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    profile = wspec.load_profile(subject)
    conv = _conversion_table(subject)

    raw = tex_path.read_text(encoding="utf-8")
    flat = texprep.inline_inputs(raw, tex_path.parent)
    chosen_mode = detect_mode(flat, tex_path.name, mode)

    fig_dir = outdir / "figures"
    flat, figures = tikz.process_tex(flat, tex_path.parent, fig_dir, dpi)
    fig_dict = {name: asdict(fig) for name, fig in figures.items()}

    converted = texprep.convert(flat, conv=conv, mode=chosen_mode,
                                figures=fig_dict)
    md_path = outdir / (tex_path.stem + ".md")
    md_path.write_text(converted.markdown, encoding="utf-8")

    # 图片路径改成相对 outdir（pandoc 以 outdir 为工作目录）
    md_text = converted.markdown
    if fig_dir.exists():
        md_text = md_text.replace(str(fig_dir).replace("\\", "/"),
                                  "figures")
    md_path.write_text(md_text, encoding="utf-8")

    ref = reference or (ROOT / "templates" / "word" / subject / "reference.docx")
    if not ref.exists():
        raise RuntimeError(
            f"缺少 {ref}，请先运行：python scripts/word/build_templates.py "
            f"--subject {subject}")

    pandoc = toolchain.ensure_pandoc()
    tmp_docx = outdir / (tex_path.stem + ".raw.docx")
    cmd = [pandoc, md_path.name,
           "-f", "markdown+bracketed_spans+fenced_divs+tex_math_dollars",
           "-t", "docx", "-o", tmp_docx.name,
           "--reference-doc", str(ref)]
    if tex_path.parent != outdir:
        cmd += ["--resource-path", str(tex_path.parent)]
    proc = toolchain.run(cmd, cwd=outdir, timeout=600)
    if not tmp_docx.exists():
        raise RuntimeError("pandoc 转换失败：\n"
                           + (proc.stderr or proc.stdout or "")[-2000:])

    replaced = postprocess.apply(tmp_docx, converted.blocks, profile)
    final = outdir / (tex_path.stem + ".docx")
    if final.exists():
        final.unlink()
    tmp_docx.replace(final)
    if not keep_md:
        md_path.unlink(missing_ok=True)
        (outdir / (tex_path.stem + ".raw.docx")).unlink(missing_ok=True)

    report = {
        "input": str(tex_path),
        "output": str(final),
        "subject": subject,
        "mode": chosen_mode,
        "figures": len(figures),
        "blocks": replaced,
        "pandoc_warnings": (proc.stderr or "").strip().splitlines()[-5:],
    }
    (outdir / (tex_path.stem + ".report.json")).write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LaTeX 试卷 → Word")
    parser.add_argument("tex")
    parser.add_argument("-o", "--outdir", default=".")
    parser.add_argument("--subject", default=wspec.default_subject())
    parser.add_argument("--mode", choices=["student", "answers"], default=None)
    parser.add_argument("--dpi", type=int, default=600)
    parser.add_argument("--keep-md", action="store_true")
    parser.add_argument("--reference", default=None)
    args = parser.parse_args(argv)

    try:
        report = convert(
            Path(args.tex), Path(args.outdir), subject=args.subject,
            mode=args.mode, dpi=args.dpi, keep_md=args.keep_md,
            reference=Path(args.reference) if args.reference else None)
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {exc}")
        return 1

    blocks = report["blocks"]
    print(f"[OK] {report['output']}")
    print(f"     mode={report['mode']}  figures={report['figures']}  "
          f"grid={blocks.get('grid', 0)} cloze={blocks.get('cloze', 0)} "
          f"writing={blocks.get('writing', 0)}")
    if blocks.get("unmatched"):
        print(f"     [WARN] 未替换占位符 {blocks['unmatched']} 个："
              f"{blocks.get('leftover')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
