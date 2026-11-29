#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tikz.py — TikZ 图 / PDF 图片 → Word 可用的 600 DPI PNG。

流程：
  1. 抽取 ``\\begin{tikzpicture}…\\end{tikzpicture}`` → standalone 编译成裁剪 PDF；
  2. PDF / EPS 版 ``\\includegraphics`` → 光栅化；
  3. 用 PyMuPDF 按 dpi 渲染 PNG，并按 PDF 物理尺寸返回 cm（Word 插图用）。

用法::

    python scripts/word/tikz.py content.tex --outdir figures --dpi 600
    python scripts/word/tikz.py tex_dir --outdir figures
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from dataclasses import asdict, dataclass
from itertools import count
from pathlib import Path

sys.dont_write_bytecode = True

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.word import toolchain  # noqa: E402
else:
    from . import toolchain

TIKZ_RE = re.compile(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", re.S)
GRAPHIC_RE = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")

STANDALONE = r"""\documentclass[border=2pt,UTF8]{standalone}
\usepackage{amsmath,amssymb}
\usepackage{tikz}
\usetikzlibrary{calc,arrows.meta,decorations.pathmorphing,patterns,angles,quotes}
\usepackage{ctex}
\graphicspath{%(graphicspath)s}
\begin{document}
%(code)s
\end{document}
"""


@dataclass
class Figure:
    png: str
    width_cm: float
    height_cm: float
    source: str = ""


def _cm(pt_value: float) -> float:
    return pt_value / 72.0 * 2.54


def _dpi_for(height_cm: float, dpi: int) -> int:
    return 400 if height_cm > 12 and dpi > 400 else dpi


def compile_tikz(code: str, workdir: Path, name: str,
                 graphics_dirs: list[Path] | None = None) -> Path:
    graphics = graphics_dirs or [workdir]
    gpath = "".join("{%s/}" % str(d).replace("\\", "/") for d in graphics)
    tex = STANDALONE % {"graphicspath": gpath, "code": code}
    src = workdir / f"{name}.tex"
    src.write_text(tex, encoding="utf-8")
    xelatex = toolchain.require("xelatex")
    for _ in range(2):
        proc = toolchain.run(
            [xelatex, "-interaction=nonstopmode", "-halt-on-error",
             "-output-directory", str(workdir), str(src)],
            cwd=workdir, timeout=300)
    pdf = workdir / f"{name}.pdf"
    if not pdf.exists():
        log = workdir / f"{name}.log"
        tail = ""
        if log.exists():
            tail = "\n".join(log.read_text(encoding="utf-8", errors="replace")
                             .splitlines()[-25:])
        raise RuntimeError(
            f"TikZ 编译失败：{name}\n{(proc.stdout or '')[-1500:]}\n{tail}")
    return pdf


def rasterize(pdf: Path, png: Path, dpi: int = 600) -> Figure:
    import pymupdf

    doc = pymupdf.open(str(pdf))
    page = doc.load_page(0)
    width_cm = _cm(page.rect.width)
    height_cm = _cm(page.rect.height)
    effective = _dpi_for(height_cm, dpi)
    pix = page.get_pixmap(dpi=effective, alpha=False)
    png.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(png))
    doc.close()
    return Figure(png=str(png), width_cm=round(width_cm, 2),
                  height_cm=round(height_cm, 2), source=str(pdf))


def process_tex(text: str, base_dir: Path, fig_dir: Path,
                dpi: int = 600) -> tuple[str, dict[str, Figure]]:
    """把 tikz / PDF 图片替换为 PNG 版 \\includegraphics，返回新文本与图元信息。"""
    base_dir = Path(base_dir)
    fig_dir = Path(fig_dir)
    src_dir = fig_dir / "_src"
    src_dir.mkdir(parents=True, exist_ok=True)
    figures: dict[str, Figure] = {}
    counter = count(1)

    def repl_tikz(match: re.Match) -> str:
        code = match.group(0)
        name = f"tikz_{next(counter):03d}"
        pdf = compile_tikz(code, src_dir, name, [base_dir, src_dir])
        png = fig_dir / f"{name}.png"
        fig = rasterize(pdf, png, dpi)
        figures[png.name] = fig
        return "\\includegraphics{%s}" % str(png).replace("\\", "/")

    text = TIKZ_RE.sub(repl_tikz, text)

    def repl_graphic(match: re.Match) -> str:
        raw = match.group(1).strip()
        path = Path(raw)
        candidates = [path] if path.is_absolute() else [
            base_dir / path, fig_dir / path, src_dir / path]
        target = next((p for p in candidates if p.exists()), None)
        if target is None:
            return match.group(0)
        # 已经由本函数生成的 PNG，不要二次处理（否则按像素反推尺寸会放大）
        try:
            target.resolve().relative_to(fig_dir.resolve())
            return "\\includegraphics{%s}" % str(target).replace("\\", "/")
        except ValueError:
            pass
        if target.suffix.lower() not in (".pdf", ".eps"):
            if target.suffix.lower() in (".png", ".jpg", ".jpeg"):
                fig = _raster_size(target)
                figures[target.name] = fig
            return "\\includegraphics{%s}" % str(target).replace("\\", "/")
        name = f"img_{next(counter):03d}"
        if target.suffix.lower() == ".eps":
            pdf = compile_tikz("\\includegraphics{%s}" % str(target).replace("\\", "/"),
                               src_dir, name, [target.parent, src_dir])
        else:
            pdf = target
        png = fig_dir / f"{name}.png"
        fig = rasterize(pdf, png, dpi)
        figures[png.name] = fig
        return "\\includegraphics{%s}" % str(png).replace("\\", "/")

    text = GRAPHIC_RE.sub(repl_graphic, text)
    return text, figures


def _raster_size(path: Path) -> Figure:
    import pymupdf

    pix = pymupdf.Pixmap(str(path))
    dpi = 96.0
    if pix.xres:
        dpi = float(pix.xres)
    return Figure(png=str(path), width_cm=round(pix.width / dpi * 2.54, 2),
                  height_cm=round(pix.height / dpi * 2.54, 2),
                  source=str(path))


def process_file(tex_path: Path, outdir: Path, dpi: int = 600) -> dict[str, Figure]:
    tex_path = Path(tex_path)
    text = tex_path.read_text(encoding="utf-8")
    new_text, figures = process_tex(text, tex_path.parent, outdir, dpi)
    out_tex = outdir / (tex_path.stem + ".prepared.tex")
    out_tex.parent.mkdir(parents=True, exist_ok=True)
    out_tex.write_text(new_text, encoding="utf-8")
    meta = outdir / (tex_path.stem + ".figures.json")
    meta.write_text(json.dumps({k: asdict(v) for k, v in figures.items()},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    return figures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TikZ / PDF 图 → 600DPI PNG")
    parser.add_argument("path", help=".tex 文件或目录")
    parser.add_argument("--outdir", default="figures")
    parser.add_argument("--dpi", type=int, default=600)
    args = parser.parse_args(argv)

    target = Path(args.path)
    files = sorted(target.glob("*.tex")) if target.is_dir() else [target]
    outdir = Path(args.outdir)
    total = 0
    for f in files:
        try:
            figures = process_file(f, outdir, args.dpi)
        except Exception as exc:  # noqa: BLE001
            print(f"[FAIL] {f.name}: {exc}")
            continue
        total += len(figures)
        for name, fig in figures.items():
            print(f"  [OK] {name:<18} {fig.width_cm:>6.2f} × {fig.height_cm:>5.2f} cm")
        print(f"[OK] {f.name}: {len(figures)} 张图 -> {outdir}")
    print(f"共处理 {total} 张图")
    return 0


if __name__ == "__main__":
    sys.exit(main())
