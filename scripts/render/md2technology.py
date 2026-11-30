#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""md2technology.py —— MinerU OCR 的 Markdown → 技术卷 LaTeX（technology.cls）。

用法：
    python scripts/render/md2technology.py <ocr.md> --out <目标.tex> [--answer]

映射：
    # 考试名 / # 技术试题          → \\examtitle / \\answertitle
    ## 第一部分 信息技术(共 50 分)  → \\parthead
    ## 一、选择题（…）              → \\sectionhead
    ## 第 13 题图 a                → \\fig 说明行
    12. 题干                      → \\question{12}{题干}
    A. 选项（连续多行或一行四列）   → tasks(1) / tasks(4)
    ```…```                       → code 环境
    <table>…</table>              → tabular
    ![](images/x.jpg)             → \\fig
    （1）…                        → \\subq
    答案：C / 解析：…             → \\ans / \\analysis（--answer）
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

MATH_RE = re.compile(r"\$[^$]+\$")
SPECIALS = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
PART_RE = re.compile(r"^#{1,4}\s*(第[一二三四]部分)\s*([^（(]+?)\s*[（(](?:共\s*)?(\d+)\s*分[）)]")
SECTION_RE = re.compile(r"^#{1,4}\s*([一二三四五六七八九十]+、[^#]*)$")
QUESTION_RE = re.compile(r"^(\d{1,2})(?:\s*[.．]\s*|\s+)(.+)$")
OPTION_RE = re.compile(r"^([A-D])\s*[.．]\s*(.*)$")
SUBQ_RE = re.compile(r"^[（(]\s*\d+\s*[）)]")
CAPTION_RE = re.compile(r"^#{1,6}\s*(第\s*\d+\s*[-—]?\s*\d*\s*题图.*)$")
ANS_RE = re.compile(r"^答案\s*[:：]\s*(.+)$")
EXP_RE = re.compile(r"^解析\s*[:：]\s*(.+)$")
IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
TABLE_RE = re.compile(r"<table>(.*?)</table>", re.S)

# 文字水印 / 页脚噪声（只删明确的水印字样与页脚；正文里的 URL 保留）
WATERMARK_RE = re.compile(
    r"微信公众号|公众号\s*[:：]|微信搜索|加微信|老师微信|微信号|扫码|二维码"
    r"|QQ\s*群|加群|抖音|小红书|bilibili"
    r"|浙江选考技术|技术选考资讯|选考技术")
PAGE_FOOT_RE = re.compile(
    r"^(?:技术（信息）)?(?:试题|答案)?第\s*\d+\s*页(?:\s*（?共\s*\d+\s*页）?)?$"
    r"|^共\s*\d+\s*页$|^[-—–]\s*\d{1,2}\s*[-—–]$")


def is_noise(line: str) -> bool:
    """水印 / 页脚噪声行。"""
    s = line.strip()
    if not s:
        return False
    return bool(WATERMARK_RE.search(s) or PAGE_FOOT_RE.match(s))


def tex_escape(text: str) -> str:
    """保留 $…$ 数学段，其余转义 LaTeX 特殊字符。"""
    out = []
    pos = 0
    for m in MATH_RE.finditer(text):
        out.append(_escape_plain(text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(_escape_plain(text[pos:]))
    return "".join(out)


CIRCLED_RE = re.compile(r"[\u2460-\u2473]")          # ①…⑳
BLANK_BACKSLASH_RE = re.compile(r"(?:\\[ \t]*){2,}")   # OCR: \ \ \ \
BLANK_UNDERSCORE_RE = re.compile(r"(?:\\?_|_){2,}")   # OCR: ____ 或 \_\_\_\_


def _escape_plain(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", text)
    # 填空：OCR 的 \ \ \ \ 或 ____ 统一成下划线空
    text = BLANK_BACKSLASH_RE.sub("\x01", text)
    text = BLANK_UNDERSCORE_RE.sub("\x01", text)
    # 圈号统一用 tikz 绘制（宋体等字体缺字形会显示成方框）
    text = CIRCLED_RE.sub(lambda m: "\x02%d\x03" % (ord(m.group()) - 0x245F), text)
    escaped = "".join(SPECIALS.get(ch, ch) for ch in text)
    escaped = escaped.replace("\x01", r"\blank[2.4em]")
    escaped = re.sub("\x02(\\d+)\x03", r"\\mycircled{\1}", escaped)
    return escaped


def find_option_markers(text: str) -> list[re.Match]:
    """按 A→B→C→D 顺序找出紧排的选项标记。"""
    markers: list[re.Match] = []
    expected = "A"
    for m in re.finditer(r"([A-D])\s*[.．]\s*", text):
        if m.group(1) != expected:
            continue
        markers.append(m)
        expected = chr(ord(expected) + 1)
        if len(markers) == 4:
            break
    return markers


def split_options(line: str) -> list[str] | None:
    """一行内 4 个选项（A. x B. y C. z D. w，可单空格分隔）。"""
    stripped = line.strip()
    markers = find_option_markers(stripped)
    if len(markers) < 3 or markers[0].start() != 0:
        return None
    opts = []
    for idx, m in enumerate(markers):
        end = markers[idx + 1].start() if idx + 1 < len(markers) else len(stripped)
        opts.append(stripped[m.end():end].strip())
    return opts


def parse_table(body: str) -> list[list[str]] | None:
    rows = re.findall(r"<tr>(.*?)</tr>", body, re.S)
    data = []
    for row in rows:
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)
        data.append([re.sub(r"<[^>]+>", "", c).strip() for c in cells])
    if len(data) >= 2 and all(data):
        return data
    return None


def convert(md: str, *, answer: bool) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    title_lines: list[str] = []
    current_no = ""
    pending_img: list[str] = []
    option_buf: list[str] = []
    image_option_idx = -1
    pending_exp = False

    def flush_options() -> None:
        nonlocal option_buf, image_option_idx
        if not option_buf:
            return
        has_img = any("includegraphics" in o for o in option_buf)
        cols = 4 if has_img or max(len(x) for x in option_buf) <= 14 else 1
        out.append(r"\begin{tasks}(%d)" % cols)
        out.extend(r"\task " + o for o in option_buf)
        out.append(r"\end{tasks}")
        option_buf = []
        image_option_idx = -1

    def flush_imgs(caption: str = "") -> None:
        nonlocal pending_img
        for idx, path in enumerate(pending_img):
            cap = caption if idx == len(pending_img) - 1 else ""
            out.append(r"\begin{center}")
            out.append(r"\includegraphics[width=%.2f\textwidth,height=6.5cm,keepaspectratio]{%s}"
                       % (0.22 if len(pending_img) > 1 else 0.26, path))
            if cap:
                out.append(r"\par\vspace{1pt}{\zihao{5} %s}" % tex_escape(cap))
            out.append(r"\end{center}")
        pending_img = []

    def add_caption(caption: str) -> None:
        if pending_img:
            flush_imgs(caption)

    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        i += 1
        if not line:
            continue
        if is_noise(line):
            continue

        # 上一行是空「解析：」→ 本行作为解析正文
        if pending_exp and not re.match(r"^(\d{1,2}(?:\s*[.．]|\s)|[A-D]\s*[.．]|#|[（(]\d)", line):
            out.append(r"\analysis{%s}" % tex_escape(line))
            pending_exp = False
            continue

        # 代码块
        if line.startswith("```"):
            flush_options()
            flush_imgs()
            code: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            if i < len(lines):
                i += 1
            out.append(r"\begin{code}")
            out.extend(code)
            out.append(r"\end{code}")
            continue

        # 表格
        if line.startswith("<table>"):
            flush_options()
            flush_imgs()
            body = line
            while "</table>" not in body and i < len(lines):
                body += "\n" + lines[i]
                i += 1
            data = parse_table(body)
            if data:
                cols = max(len(r) for r in data)
                rows = [r + [""] * (cols - len(r)) for r in data]
                # 去掉整列为空的列（OCR 常多出空尾列 → 双竖线）
                keep = [c for c in range(cols) if any(row[c].strip() for row in rows)]
                rows = [[row[c] for c in keep] for row in rows]
                cols = len(keep) or 1
                longest = max((len(c) for row in rows for c in row), default=0)
                out.append(r"\begin{center}")
                if longest > 12:
                    # 长单元格：定宽列可折行，避免 overfull
                    total_cm = 16.2
                    spec = "|" + "|".join(
                        r">{\raggedright\arraybackslash}p{%.2fcm}"
                        % (total_cm / cols) for _ in range(cols)) + "|"
                    out.append(r"{\zihao{5}\begin{tabular}{%s}" % spec)
                else:
                    out.append(r"{\zihao{5}\begin{tabular}{|%s|}" % ("c|" * cols))
                out.append(r"\hline")
                for row in rows:
                    out.append(" & ".join(tex_escape(c) for c in row)
                               + r" \\ \hline")
                out.append(r"\end{tabular}}")
                out.append(r"\end{center}")
            continue

        # 图片：上一个选项留空 → 作为该选项的图；紧跟选项之后 → 与选项并排
        m_img = IMG_RE.search(line)
        if m_img:
            path = m_img.group(1).replace("\\", "/")
            if image_option_idx >= 0 and not option_buf[image_option_idx]:
                option_buf[image_option_idx] = (
                    r"\includegraphics[width=0.11\textwidth,height=2.4cm,keepaspectratio]{%s}" % path)
                image_option_idx = -1
            elif option_buf:
                caption = ""
                j = i
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines):
                    nxt = lines[j].strip()
                    if re.match(r"^第\s*\d+\s*[-—]?\s*\d*\s*题图", nxt) and len(nxt) < 20:
                        caption = nxt
                        i = j + 1
                has_img = any("includegraphics" in o for o in option_buf)
                cols = 4 if has_img else 1
                out.append(r"\par\noindent\begin{minipage}[t]{0.60\textwidth}"
                           r"\vspace{0pt}")
                out.append(r"\begin{tasks}(%d)" % cols)
                out.extend(r"\task " + o for o in option_buf)
                out.append(r"\end{tasks}")
                out.append(r"\end{minipage}\hfill"
                           r"\begin{minipage}[t]{0.32\textwidth}\vspace{0pt}"
                           r"\centering")
                out.append(r"\includegraphics[width=\linewidth,height=6cm,keepaspectratio]{%s}" % path)
                if caption:
                    out.append(r"\par\vspace{1pt}{\zihao{5} %s}"
                               % tex_escape(caption))
                out.append(r"\end{minipage}\par")
                option_buf = []
                image_option_idx = -1
            else:
                flush_options()
                pending_img.append(path)
            continue

        # 图题（## 第 13 题图 a）
        m_cap = CAPTION_RE.match(line)
        if m_cap:
            add_caption(m_cap.group(1))
            continue

        # 部分标题
        m_part = PART_RE.match(line)
        if m_part:
            flush_options()
            flush_imgs()
            part_name = m_part.group(2).strip()
            footer = "技术（通用）试题" if "通用" in part_name else "技术（信息）试题"
            out.append(r"\techfooter{%s}" % footer)
            out.append(r"\parthead{%s}{%s}{（%s 分）}"
                       % (m_part.group(1), tex_escape(part_name), m_part.group(3)))
            continue

        # 题型标题
        m_sec = SECTION_RE.match(line)
        if m_sec:
            flush_options()
            flush_imgs()
            text = re.sub(r"^[^、]+、", "", m_sec.group(1)).strip()
            lead = m_sec.group(1).strip().split("、")[0] + "、"
            out.append(r"\sectionhead{%s%s}" % (lead, tex_escape(text)))
            continue

        # 一级标题：卷头
        if line.startswith("# "):
            text = line[2:].strip()
            if len(title_lines) < 2 and "解析" not in text and "试题" in text or \
                    len(title_lines) == 0:
                title_lines.append(text)
                continue
            flush_options()
            out.append(tex_escape(text) + r"\par")
            continue
        if line.startswith("## ") and not m_part and not m_sec:
            text = line[3:].strip()
            if len(title_lines) < 2:
                title_lines.append(text)
                continue
            flush_options()
            out.append(r"\material{%s}" % tex_escape(text))
            continue

        # 答案 / 解析
        if answer:
            m_ans = ANS_RE.match(line)
            if m_ans:
                flush_options()
                out.append(r"\ans{%s}{%s}" % (current_no, tex_escape(m_ans.group(1))))
                continue
            m_exp = EXP_RE.match(line)
            if m_exp:
                flush_options()
                content = m_exp.group(1).strip()
                if content:
                    out.append(r"\analysis{%s}" % tex_escape(content))
                else:
                    pending_exp = True
                continue

        # 选项（单个）
        m_opt = OPTION_RE.match(line)
        if m_opt:
            flush_imgs()
            opts = split_options(line)
            if opts:
                flush_options()
                option_buf.extend(opts)
                flush_options()
            else:
                text = tex_escape(m_opt.group(2).strip())
                if not text:
                    j = i
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    m_next = IMG_RE.search(lines[j]) if j < len(lines) else None
                    if m_next:
                        text = (r"\includegraphics[width=0.11\textwidth,height=2.4cm,keepaspectratio]{%s}"
                                % m_next.group(1).replace("\\", "/"))
                        i = j + 1
                option_buf.append(text)
                image_option_idx = -1
            continue

        # 一列四选项写在一行（A. x B. y C. z D. w 单空格分隔）
        opts = split_options(line)
        if opts:
            flush_options()
            option_buf.extend(opts)
            flush_options()
            continue

        # 题干
        m_q = QUESTION_RE.match(line)
        if m_q:
            flush_options()
            flush_imgs()
            current_no = m_q.group(1)
            body = m_q.group(2).strip()
            # 解析版行内格式：1. 答案：D  /  1. 答案：D 解析：…
            if answer and re.match(r"^答案\s*[:：]", body):
                flush_options()
                rest = re.sub(r"^答案\s*[:：]\s*", "", body)
                parts = re.split(r"\s*解析\s*[:：]\s*", rest, maxsplit=1)
                out.append(r"\ans{%s}{%s}"
                           % (current_no, tex_escape(parts[0].strip())))
                if len(parts) > 1 and parts[1].strip():
                    out.append(r"\analysis{%s}" % tex_escape(parts[1].strip()))
                continue
            # OCR 常把紧排的选项粘在题干后：…（ ）A. …B. …C. …D. …
            glued = find_option_markers(body)
            if len(glued) >= 3 and glued[0].start() > 0:
                stem = body[:glued[0].start()].strip()
                opts = []
                for idx, mm in enumerate(glued):
                    end = glued[idx + 1].start() if idx + 1 < len(glued) else len(body)
                    opts.append(body[mm.end():end].strip())
                out.append(r"\question{%s}{%s}" % (current_no, tex_escape(stem)))
                option_buf.extend(tex_escape(o) for o in opts)
                continue
            out.append(r"\question{%s}{%s}"
                       % (current_no, tex_escape(body)))
            continue

        # 小题
        if SUBQ_RE.match(line):
            flush_options()
            flush_imgs()
            out.append(r"\subq{%s}" % tex_escape(line))
            continue

        # 独立图注（第 N 题图）居中
        if re.match(r"^第\s*\d+\s*[-—]?\s*\d*\s*题图\s*[a-zA-Z]?$", line):
            flush_options()
            flush_imgs()
            out.append(r"\begin{center}{\zihao{5} %s}\end{center}"
                       % tex_escape(line))
            continue

        # 普通段落
        flush_options()
        flush_imgs()
        text = re.sub(r"^[-*•●]\s*", "", line)
        text = re.sub(r"<[^>]+>", "", text)
        out.append(r"\material{%s}" % tex_escape(text))

    flush_options()
    flush_imgs()

    head = [r"\documentclass%s{technology}" % ("[answers]" if answer else ""),
            r"\graphicspath{{images/}}", r"\begin{document}", ""]
    if len(title_lines) >= 2:
        head.insert(1, r"\newcommand{\techtitle}{%s}" % tex_escape(title_lines[0]))
        head.insert(2, r"\newcommand{\techsubtitle}{%s}" % tex_escape(title_lines[1]))
    elif title_lines:
        head.insert(1, r"\newcommand{\techtitle}{%s}" % tex_escape(title_lines[0]))
        head.insert(2, r"\newcommand{\techsubtitle}{}")
    else:
        head.insert(1, r"\newcommand{\techtitle}{技术试题}")
        head.insert(2, r"\newcommand{\techsubtitle}{}")

    title_cmd = (r"\answertitle{\techtitle}{\techsubtitle}"
                 if answer else r"\examtitle{\techtitle}{\techsubtitle}")
    body = [r"\begin{center}", r"\end{center}", title_cmd] + out
    return "\n".join(head + body) + "\n\\end{document}\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--out", required=True)
    ap.add_argument("--answer", action="store_true")
    a = ap.parse_args()
    md = Path(a.md).read_text(encoding="utf-8")
    tex = convert(md, answer=a.answer)
    Path(a.out).write_text(tex, encoding="utf-8")
    print("[OK]", a.out, len(tex), "chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
