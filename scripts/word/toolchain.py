"""toolchain.py — 外部工具探测（xelatex / pandoc）。"""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_xelatex() -> str | None:
    exe = shutil.which("xelatex")
    if exe:
        return exe
    patterns = [
        r"C:\texlive\*\bin\windows\xelatex.exe",
        r"D:\texlive\*\bin\windows\xelatex.exe",
        r"E:\texlive\*\bin\windows\xelatex.exe",
        r"C:\Program Files\MiKTeX\miktex\bin\x64\xelatex.exe",
        r"C:\Program Files\MiKTeX\miktex\bin\xelatex.exe",
    ]
    for pattern in patterns:
        hits = sorted(glob.glob(pattern), reverse=True)
        if hits:
            return hits[0]
    return None


def find_pandoc() -> str | None:
    exe = shutil.which("pandoc")
    if exe:
        return exe
    candidates = [
        Path.home() / "bin" / "pandoc.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Pandoc" / "pandoc.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Pandoc" / "pandoc.exe",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Pandoc" / "pandoc.exe",
        Path(os.environ.get("USERPROFILE", "")) / "scoop" / "apps" / "pandoc"
        / "current" / "pandoc.exe",
    ]
    for path in candidates:
        if str(path) and path.exists():
            return str(path)
    return None


def require(tool: str) -> str:
    finder = {"xelatex": find_xelatex, "pandoc": find_pandoc}[tool]
    path = finder()
    if not path:
        raise RuntimeError(
            f"未找到 {tool}。请安装并加入 PATH"
            + ("（https://pandoc.org/installing.html）" if tool == "pandoc" else "（TeX Live / MiKTeX）"))
    return path


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 600,
        check: bool = False) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, timeout=timeout,
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        tail = "\n".join((proc.stdout or "").splitlines()[-25:])
        err = "\n".join((proc.stderr or "").splitlines()[-15:])
        raise RuntimeError(f"命令失败 ({proc.returncode}): {' '.join(cmd)}\n{tail}\n{err}")
    return proc


def pandoc_version(pandoc: str) -> tuple[int, ...]:
    proc = run([pandoc, "--version"])
    first = (proc.stdout or "").splitlines()[0] if proc.stdout else ""
    parts = [p for p in first.replace("pandoc", "").strip().split(".") if p.isdigit()]
    return tuple(int(p) for p in parts[:3])


def ensure_pandoc(min_version: tuple[int, ...] = (2, 11)) -> str:
    pandoc = require("pandoc")
    version = pandoc_version(pandoc)
    if version and version < min_version:
        raise RuntimeError(
            f"pandoc 版本过低：{'.'.join(map(str, version))}，需要 ≥ "
            f"{'.'.join(map(str, min_version))}")
    return pandoc


def is_windows() -> bool:
    return sys.platform.startswith("win")
