#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""texprep.py — 试题卷 .tex → Pandoc Markdown（带占位符与 custom-style）。

只覆盖模板命令表（templates/manifest.json 已枚举），不做通用 LaTeX 解释器：

  \\examtitle / \\parttitle / \\sectitle / \\question / choices / cloze / \\cz
  \\blanknum / \\writingpara / \\writinglines / notice / \\answerline …
  enumerate / examenum / itemize / tasks / solution / tabular / center

占位符（由 postprocess 变成表格/横线）：
  @@GRID0001@@ / @@CLOZE0002@@ / @@WRITE0003@@ / @@TABLE0004@@ / @@RULE0005@@
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

INPUT_RE = re.compile(r"\\input\s*\{([^}]+)\}")
SPECIAL_RE = re.compile(r"(\\[A-Za-z]+\*?|\\.|\$[^$]*\$)")
MD_SPECIALS = set("*_[]#<>|`")

LIST_BEGINS = ("enumerate", "examenum", "itemize")
SKIP_NOARG = {  # 声明式命令：不接参数，仅删除命令本身
    "\\large", "\\Large", "\\LARGE", "\\huge", "\\Huge", "\\small",
    "\\footnotesize", "\\scriptsize", "\\tiny", "\\normalsize",
    "\\centering", "\\raggedright", "\\raggedleft", "\\noindent", "\\par",
    "\\newline", "\\linebreak", "\\pagebreak", "\\clearpage", "\\newpage",
    "\\vfill", "\\hfill", "\\medskip", "\\bigskip", "\\smallskip",
    "\\bfseries", "\\kaishu", "\\heiti", "\\songti", "\\rmfamily",
    "\\sffamily", "\\ttfamily", "\\selectfont", "\\allowdisplaybreaks",
    "\\displaystyle", "\\limits", "\\nolimits", "\\protect", "\\relax",
    "\\ignorespaces", "\\unskip", "\\hrule", "\\raggedbottom",
    "\\tierA", "\\tierB", "\\tierC", "\\tierD", "\\mcqCount", "\\msqCount",
    "\\blankCount", "\\saqCount", "\\weekNumber", "\\weekFocus",
}

SKIP_WITH_ARG = {  # 接一个参数的命令：连同参数一起删除
    "\\vspace", "\\hspace", "\\label", "\\zihao", "\\setlength",
    "\\addtolength", "\\arraystretch", "\\pagenumbering", "\\pagestyle",
    "\\thispagestyle", "\\graphicspath", "\\hypersetup", "\\setlist",
    "\\settasks",
}

SKIP_COMMANDS = SKIP_NOARG | SKIP_WITH_ARG


@dataclass
class Converted:
    markdown: str
    blocks: list[dict] = field(default_factory=list)
    labels: dict[str, str] = field(default_factory=dict)


# --------------------------------------------------------------------------
# 工具
# --------------------------------------------------------------------------
def inline_inputs(text: str, base_dir: Path, depth: int = 0) -> str:
    if depth > 8:
        return text

    def repl(match: re.Match) -> str:
        name = match.group(1).strip()
        path = Path(name)
        candidates = [path] if path.is_absolute() else [base_dir / path]
        if not path.suffix:
            candidates = [c.with_suffix(".tex") for c in candidates] + candidates
        for candidate in candidates:
            if candidate.exists():
                inner = candidate.read_text(encoding="utf-8")
                return inline_inputs(inner, candidate.parent, depth + 1)
        return match.group(0)

    return INPUT_RE.sub(repl, text)


def strip_preamble(text: str) -> str:
    start = text.find(r"\begin{document}")
    if start >= 0:
        text = text[start + len(r"\begin{document}"):]
    cut = text.rfind(r"\end{document}")
    if cut >= 0:
        text = text[:cut]
    return "\n".join(line for line in text.splitlines()
                     if not line.lstrip().startswith("%"))


def _read_group(text: str, i: int) -> tuple[str, int]:
    while i < len(text) and text[i].isspace():
        i += 1
    if i >= len(text) or text[i] != "{":
        return "", i
    depth = 0
    start = i + 1
    while i < len(text):
        ch = text[i]
        if ch == "{" and (i == 0 or text[i - 1] != "\\"):
            depth += 1
        elif ch == "}" and text[i - 1] != "\\":
            depth -= 1
            if depth == 0:
                return text[start:i], i + 1
        i += 1
    return text[start:], len(text)


def _read_optional(text: str, i: int) -> tuple[str, int]:
    while i < len(text) and text[i].isspace():
        i += 1
    if i < len(text) and text[i] == "[":
        end = text.find("]", i)
        if end > 0:
            return text[i + 1:end], end + 1
    return "", i


def escape_md(text: str) -> str:
    out = []
    for ch in text:
        if ch in MD_SPECIALS:
            out.append("\\" + ch)
        elif ch == "$":
            out.append("\\$")
        elif ch == "\u00a0":
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def _protect_block_start(text: str) -> str:
    text = re.sub(r"^(\s*)(\d+)([.)])\s", r"\1\2\\\3 ", text)
    text = re.sub(r"^(\s*)([-+*])\s", r"\1\\\2 ", text)
    text = re.sub(r"^(\s*)(#+)\s", r"\1\\\2 ", text)
    return text


def _strip_par(line: str) -> str:
    text = line.strip()
    if text.startswith("\\par"):
        text = text[4:].strip()
    if text.endswith("\\par"):
        text = text[:-4].strip()
    return text


_DEFINE_RE = re.compile(
    r"\\(?:providecommand|newcommand|renewcommand)\s*\{\\(\w+)\}"
    r"\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}")
_NUMEXPR_RE = re.compile(r"\\numexpr([0-9+\-*/() ]+)\\relax")
_PLACEHOLDER_VALUES = {"日期", "班级", "姓名", "年级", "专题名", "错题来源"}


def _eval_numexpr(match: re.Match) -> str:
    expr = match.group(1)
    try:
        return str(int(eval(expr, {"__builtins__": {}}, {})))  # noqa: S307
    except Exception:  # noqa: BLE001
        return "0"


def expand_macros(text: str) -> str:
    """展开 \\providecommand 的简单赋值，并求值 \\numexpr 计数。"""
    defs: dict[str, str] = {}
    for name, value in _DEFINE_RE.findall(text):
        defs.setdefault(name, value)
    text = _DEFINE_RE.sub("", text)
    for name, value in defs.items():
        if value.strip() in _PLACEHOLDER_VALUES:
            value = "＿＿＿＿"
        text = re.sub(r"\\" + re.escape(name) + r"(?![A-Za-z])",
                      lambda m, v=value: v, text)
    text = _NUMEXPR_RE.sub(_eval_numexpr, text)
    return text


_CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def circled(n: str) -> str:
    try:
        idx = int(n) - 1
    except ValueError:
        return n
    return _CIRCLED[idx] if 0 <= idx < len(_CIRCLED) else n


def _roman(number: int) -> str:
    values = ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"))
    out = []
    for value, symbol in values:
        while number >= value:
            out.append(symbol)
            number -= value
    return "".join(out) or "i"


# --------------------------------------------------------------------------
# 行内转换
# --------------------------------------------------------------------------
class Inliner:
    def __init__(self, conv: dict, mode: str, figures: dict | None = None):
        self.conv = conv
        self.mode = mode
        self.figures = figures or {}
        self.rubric = 0

    def spans(self) -> dict:
        return self.conv.get("spans", {})

    def answers(self) -> dict:
        return self.conv.get("answers", {})

    def inline(self, text: str) -> str:
        out: list[str] = []
        pos = 0
        for match in SPECIAL_RE.finditer(text):
            if match.start() < pos:
                continue
            if match.start() > pos:
                out.append(escape_md(text[pos:match.start()]))
            token = match.group(0)
            i = match.end()
            if token.startswith("$"):
                out.append(self._math(token))
            elif token.startswith("\\"):
                rendered, i = self._command(token, text, i)
                if rendered is not None:
                    out.append(rendered)
            pos = i
        if pos < len(text):
            out.append(escape_md(text[pos:]))
        return "".join(out)

    _MATH_ALIASES = {
        r"\Parallel": r"\parallel",
        r"\mi": r"\mathrm{i}",
        r"\me": r"\mathrm{e}",
    }

    def _math(self, token: str) -> str:
        """$...$ 透传前把模板自定义符号换成 pandoc 认识的标准 LaTeX。"""
        if not (token.startswith("$") and token.endswith("$") and len(token) > 2):
            return token
        inner = token[1:-1]
        for src, dst in self._MATH_ALIASES.items():
            inner = re.sub(re.escape(src) + r"(?![A-Za-z])",
                           lambda m, v=dst: v, inner)
        return "$" + inner + "$"

    def _command(self, token: str, text: str, i: int):
        name = token
        base = name.rstrip("*")

        if len(name) == 2:
            literal = {"\\$": "$", "\\%": "%", "\\&": "&", "\\#": "#",
                       "\\_": "_", "\\{": "{", "\\}": "}"}.get(name)
            if literal is not None:
                return escape_md(literal), i
            symbol = self.conv.get("symbols", {}).get(name)
            if symbol is not None:
                return symbol, i
            if name in ("\\,", "\\;", "\\:", "\\ ", "\\!", "\\-"):
                return (" " if name != "\\!" else ""), i

        symbols = self.conv.get("symbols", {})
        if base in symbols:
            return symbols[base], i

        # 图片
        if base in ("\\includegraphics", "\\eqimg"):
            opt, i = _read_optional(text, i)
            path, i = _read_group(text, i)
            return self._image(path, opt, base), i

        if base in set(self.conv.get("drop_in_student", [])) and self.mode == "student":
            if base in self.spans() or base in self.answers():
                _, i = _read_group(text, i)
            return "", i

        span = self.spans().get(base)
        if span:
            kind = span.get("kind")
            if kind == "blank":
                _, i = _read_optional(text, i)
                arg, j = _read_group(text, i)
                if j > i:
                    i = j
                return (f'[{"　" * 3}]'
                        f'{{custom-style="{span["style"]}"}}'), i
            arg, i = _read_group(text, i)
            if kind == "blanknum":
                return (f'[{escape_md("　" + arg + "　")}]'
                        f'{{custom-style="{span["style"]}"}}'), i
            if kind == "circled":
                return circled(arg), i
            if kind == "stars":
                try:
                    count = max(0, min(5, int(arg.strip() or 0)))
                except ValueError:
                    count = 0
                return "★" * count, i
            return (f'[{self.inline(arg)}]'
                    f'{{custom-style="{span["style"]}"}}'), i

        answer = self.answers().get(base)
        if answer:
            style = answer.get("style")
            kind = answer.get("kind")
            if answer.get("label_only"):
                style = answer["style"]
                label = answer.get("text", "")
                return f'[{escape_md(label)}]{{custom-style="{style}"}}', i
            if kind == "blankanswer":
                no, i = _read_group(text, i)
                val, i = _read_group(text, i)
                content = escape_md(f"{no}. {val}")
                if style:
                    return f'[{content}]{{custom-style="{style}"}}', i
                return content, i
            if kind == "subans":
                label, i = _read_group(text, i)
                val, i = _read_group(text, i)
                content = f"{escape_md(label)}{self.inline(val)}"
                if style:
                    return f'[{content}]{{custom-style="{style}"}}', i
                return content, i
            if kind == "rubricitem":
                arg, i = _read_group(text, i)
                self.rubric += 1
                return escape_md(f"（{self.rubric}）{arg}"), i
            if style:
                arg, j = _read_group(text, i)
                label = answer.get("text") or ""
                if j > i:
                    body = self.inline(arg)
                    if label:
                        return (f'[{escape_md(label)}]'
                                f'{{custom-style="{style}"}}{body}'), j
                    return f'[{body}]{{custom-style="{style}"}}', j
                if label:
                    return f'[{escape_md(label)}]{{custom-style="{style}"}}', i
                return "", i

        if base in ("\\textbf", "\\bfseries"):
            arg, i = _read_group(text, i)
            return f"**{self.inline(arg)}**", i
        if base in ("\\emph", "\\textit"):
            arg, i = _read_group(text, i)
            return f"*{self.inline(arg)}*", i
        if base in ("\\textsuperscript", "\\textsubscript", "\\text"):
            arg, i = _read_group(text, i)
            return self.inline(arg), i
        if base in SKIP_WITH_ARG:
            _, j = _read_group(text, i)
            return "", (j if j > i else i)
        if base in SKIP_NOARG:
            return "", i

        # 未知命令：保留其后花括号内容
        arg, j = _read_group(text, i)
        if j > i:
            return self.inline(arg), j
        return "", i

    def _image(self, path: str, opt: str, base: str) -> str:
        target = Path(path)
        info = self.figures.get(target.name)
        if base == "\\eqimg":
            try:
                fraction = float(opt or "0.5")
            except ValueError:
                fraction = 0.5
            base_cm = float(self.conv.get("image_base_width_cm", 17.0))
            width = max(1.0, fraction * base_cm)
            if info is not None:
                return (f'![]({target.as_posix()})'
                        f'{{width={width}cm}}')
            return f'![]({target.as_posix()}){{width={width}cm}}'
        if info is not None:
            return (f'![]({target.as_posix()})'
                    f'{{width={info["width_cm"]}cm height={info["height_cm"]}cm}}')
        return f'![]({target.as_posix()}){{width=6cm}}'


# --------------------------------------------------------------------------
# 主转换
# --------------------------------------------------------------------------
def convert(tex_text: str, *, conv: dict, mode: str = "student",
            figures: dict | None = None) -> Converted:
    text = strip_preamble(tex_text)
    text = expand_macros(text)
    inliner = Inliner(conv, mode, figures)
    conv_titles = conv.get("titles", {})
    conv_headings = conv.get("headings", {})
    grid_envs = conv.get("grid_envs", {})
    question = conv.get("question", {})
    writing = conv.get("writing", {})
    cz = conv.get("cz", {})
    notice_style = conv.get("notice_style")
    center_style = conv.get("center_style")
    solution_cfg = conv.get("solution") or {}
    list_kinds = conv.get("lists", {"enumerate": "ol", "enumerate*": "ol",
                                    "examenum": "ol", "itemize": "ul"})
    rule_style = conv.get("rule_style")

    lines = text.splitlines()
    result: list[str] = []
    blocks: list[dict] = []
    labels: dict[str, str] = {}
    counter = 0
    list_state: list[dict] = []

    def next_token(kind: str) -> str:
        nonlocal counter
        counter += 1
        return f"@@{kind}{counter:04d}@@"

    def emit_line(content: str, *, blank: bool = True) -> None:
        result.append(content)
        if blank:
            result.append("")

    def emit_token(token: str) -> None:
        result.append(token)
        result.append("")

    def emit_div(style: str, content: str) -> None:
        result.append(f'::: {{custom-style="{style}"}}')
        result.append(_protect_block_start(content))
        result.append(":::")
        result.append("")

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        i += 1
        if not line:
            continue
        if line.startswith("%"):
            continue

        # ---- solution 环境 ----
        if solution_cfg and line.startswith("\\begin{solution}"):
            body: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("\\end{solution}"):
                body.append(lines[i].strip())
                i += 1
            if i < len(lines):
                i += 1
            if mode == "student":
                style = solution_cfg.get("student_style")
                if style:
                    emit_div(style, "\u00a0")
            else:
                answer_style = solution_cfg.get("answer_style")
                parts: list[str] = []
                for part in body:
                    part = _strip_par(part)
                    if part:
                        parts.append(_protect_block_start(inliner.inline(part)))
                if parts:
                    if answer_style:
                        emit_div(answer_style, "\n\n".join(parts))
                    else:
                        for part in parts:
                            emit_line(part)
            continue

        # ---- notice ----
        if line.startswith("\\begin{notice}"):
            content: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("\\end{notice}"):
                inner = lines[i].strip()
                i += 1
                if inner:
                    content.append(_protect_block_start(
                        inliner.inline(_strip_par(inner))))
            if i < len(lines):
                i += 1
            label = conv.get("notice_label")
            if label:
                content.insert(0, f"**{label}**")
            if content:
                if notice_style:
                    result.append(f'::: {{custom-style="{notice_style}"}}')
                    result.append("\n\n".join(content))
                    result.append(":::")
                else:
                    for item in content:
                        result.append(item)
                        result.append("")
                result.append("")
            continue

        # ---- center（卷头/居中标题）----
        if line.startswith("\\begin{center}"):
            content = []
            while i < len(lines) and not lines[i].strip().startswith("\\end{center}"):
                inner = lines[i].strip()
                i += 1
                if inner and inner not in ("\\vspace",):
                    content.append(inliner.inline(_strip_par(inner)))
            if i < len(lines):
                i += 1
            if content and center_style:
                emit_div(center_style, "\n\n".join(c for c in content if c))
            continue

        # ---- tabular ----
        if "\\begin{tabular}" in line:
            body = []
            if line.split("\\begin{tabular}", 1)[1].strip():
                body.append(line.split("\\begin{tabular}", 1)[1].strip())
            while i < len(lines) and "\\end{tabular}" not in lines[i]:
                body.append(lines[i].strip())
                i += 1
            if i < len(lines):
                i += 1
            rows = _parse_tabular("\n".join(body), inliner)
            if rows:
                token = next_token("TABLE")
                blocks.append({"id": token, "type": "table", "rows": rows,
                               "cell_style": conv.get("table_cell_style")})
                emit_token(token)
            continue

        # ---- 列表（渲染成显式编号段落，避免 Markdown 列表打断表格定位）----
        m_list = re.match(r"\\begin\{(\w+\*?)\}(?:\[([^\]]*)\])?", line)
        if m_list and m_list.group(1) in list_kinds:
            listed = list_kinds[m_list.group(1)]
            if isinstance(listed, dict):
                kind = listed.get("kind", "ol")
                item_style = listed.get("style")
            else:
                kind = listed
                item_style = None
            start = 1
            args = m_list.group(2) or ""
            start_match = re.search(r"start\s*=\s*(\d+)", args)
            if start_match:
                start = int(start_match.group(1))
            list_state.append({"kind": kind, "n": start - 1,
                               "style": item_style})
            continue
        m_end = re.match(r"\\end\{(\w+\*?)\}", line)
        if m_end and m_end.group(1) in list_kinds:
            if list_state:
                list_state.pop()
            result.append("")
            continue
        if line.startswith("\\item"):
            content = line[5:].strip()
            level = len(list_state)
            kind = list_state[-1]["kind"] if list_state else "ol"
            if kind == "ul":
                label = "· "
            elif kind == "alpha":
                list_state[-1]["n"] += 1
                index = list_state[-1]["n"] - 1
                label = f"{chr(ord('A') + index % 26)}. "
            else:
                list_state[-1]["n"] += 1
                number = list_state[-1]["n"]
                if level <= 1:
                    label = f"{number}. "
                elif level == 2:
                    label = f"（{number}）"
                else:
                    label = f"（{_roman(number)}）"
            style = (list_state[-1].get("style") if list_state else None) \
                or conv.get("list_item_style", "题目")
            emit_div(style, _protect_block_start(
                label + inliner.inline(content)))
            continue

        # ---- 环境：choices / cloze / tasks ----
        env_match = re.match(r"\\begin\{(\w+)\}(?:\((\d+)\)|\[(\d+)\])?", line)
        if env_match and env_match.group(1) in grid_envs:
            env_name = env_match.group(1)
            cfg = grid_envs[env_name]
            cols = int(env_match.group(2) or env_match.group(3)
                       or cfg.get("default_cols", 1))
            items: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith(
                    f"\\end{{{env_name}}}"):
                item_line = lines[i].strip()
                i += 1
                item_match = re.match(r"\\task\s*(.*)|\\item\s*(.*)", item_line)
                if item_match:
                    items.append(item_match.group(1) or item_match.group(2) or "")
            if i < len(lines):
                i += 1
            token = next_token("GRID" if cfg.get("layout") != "cloze" else "CLOZE")
            blocks.append({
                "id": token,
                "type": "cloze" if cfg.get("layout") == "cloze" else "grid",
                "cols": cols, "items": items,
                "labels": cfg.get("label", "A"),
                "cell_style": cfg.get("cell_style", "选项"),
                "indent_cm": cfg.get("indent_cm", 0),
            })
            emit_token(token)
            continue

        # ---- 完形单行 \cz ----
        if cz and line.startswith(cz.get("cmd", "\\cz")):
            args: list[str] = []
            pos = len(cz.get("cmd", "\\cz"))
            while True:
                arg, pos = _read_group(line, pos)
                if not arg and pos >= len(line):
                    break
                args.append(arg)
                if pos >= len(line):
                    break
            if args:
                token = next_token("CLOZE")
                blocks.append({"id": token, "type": "cloze", "no": args[0],
                               "items": args[1:5], "cell_style":
                               cz.get("cell_style", "选项"),
                               "indent_cm": cz.get("indent_cm", 0)})
                emit_token(token)
            continue

        # ---- 环境 → 段落样式（阅读材料 / 诗歌 / 译文 / 代码块等）----
        env_styles = conv.get("env_styles") or {}
        m_styled = re.match(r"\\begin\{(\w+)\}", line)
        if m_styled and m_styled.group(1) in env_styles:
            env_name = m_styled.group(1)
            cfg = env_styles[env_name]
            if isinstance(cfg, dict):
                env_style = cfg.get("style")
                is_code = bool(cfg.get("code"))
            else:
                env_style = cfg
                is_code = False
            if is_code:
                code_lines: list[str] = []
                while i < len(lines) and not lines[i].strip().startswith(
                        f"\\end{{{env_name}}}"):
                    code_lines.append(lines[i].rstrip("\r\n").expandtabs(4))
                    i += 1
                if i < len(lines):
                    i += 1
                if code_lines and env_style:
                    token = next_token("CODE")
                    blocks.append({"id": token, "type": "code",
                                   "lines": code_lines, "style": env_style})
                    emit_token(token)
                continue
            body_parts: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith(
                    f"\\end{{{env_name}}}"):
                inner = lines[i].strip()
                i += 1
                if not inner:
                    continue
                for piece in inner.split("\\\\"):
                    piece = _strip_par(piece)
                    if piece:
                        body_parts.append(_protect_block_start(
                            inliner.inline(piece)))
            if i < len(lines):
                i += 1
            if body_parts and env_style:
                emit_div(env_style, "\n\n".join(body_parts))
            continue

        # ---- 未处理的环境标记 ----
        if line.startswith("\\begin{") or line.startswith("\\end{"):
            continue

        # ---- 分隔线 ----
        if line in ("\\hrule", "\\hrulefill", "\\rule"):
            token = next_token("RULE")
            blocks.append({"id": token, "type": "rule",
                           "style": rule_style})
            emit_token(token)
            continue

        # ---- \noindent\textbf{一、选择题…} 形式的题型标题 ----
        bold_prefix = conv.get("bold_heading_prefix")
        if bold_prefix and line.startswith(bold_prefix):
            arg, _ = _read_group(line, len(bold_prefix))
            style = conv.get("bold_heading_style", "题型标题")
            marker = conv.get("notice_heading")
            if notice_style and marker and marker in arg:
                style = notice_style
            emit_div(style, inliner.inline(arg))
            continue

        # ---- 卷头 ----
        cmd_match = re.match(r"(\\[A-Za-z]+)", line)
        cmd = cmd_match.group(1) if cmd_match else ""
        if cmd in conv_titles:
            styles = conv_titles[cmd]
            if cmd == "\\answertitle" and conv.get("answer_title_style"):
                styles = (styles[0], conv["answer_title_style"])
            pos = len(cmd)
            arg1, pos = _read_group(line, pos)
            arg2, pos = _read_group(line, pos)
            emit_div(styles[0], inliner.inline(arg1))
            if arg2:
                emit_div(styles[1], inliner.inline(arg2))
            continue

        # ---- 分节标题 ----
        if cmd in conv_headings:
            arg, _ = _read_group(line, len(cmd))
            emit_div(conv_headings[cmd], inliner.inline(arg))
            continue

        if cmd == "\\section*" or line.startswith("\\section*"):
            arg, _ = _read_group(line, line.find("*") + 1)
            style = conv.get("section_style") or conv_headings.get("\\section*")
            if style:
                emit_div(style, inliner.inline(arg))
            continue

        # ---- 题目 ----
        if question and cmd == question.get("cmd"):
            if question.get("numbered"):
                no, pos = _read_group(line, len(cmd))
                body, _ = _read_group(line, pos)
                emit_div(question["style"],
                         f"{escape_md(no)}. {inliner.inline(body)}")
            else:
                arg, _ = _read_group(line, len(cmd))
                emit_div(question["style"], inliner.inline(arg))
            continue

        # ---- 块级答案命令（\ans{题号}{内容} / \scorenote{…} 等）----
        block_answers = conv.get("block_answers") or {}
        if block_answers and cmd in block_answers:
            cfg = block_answers[cmd]
            pos = len(cmd)
            kind = cfg.get("kind")
            if kind == "blankanswer":
                no, pos = _read_group(line, pos)
                body, pos = _read_group(line, pos)
                text = f"{escape_md(no)}. {inliner.inline(body)}"
            elif kind == "subans":
                label, pos = _read_group(line, pos)
                body, pos = _read_group(line, pos)
                text = f"{escape_md(label)}{inliner.inline(body)}"
            else:
                body, pos = _read_group(line, pos)
                text = inliner.inline(body)
            if text.strip():
                emit_div(cfg["style"], text)
            continue

        # ---- 写作 ----
        if cmd in writing:
            style = writing[cmd]
            if cmd == "\\writinglines":
                arg, _ = _read_group(line, len(cmd))
                try:
                    n = int(arg.strip() or 8)
                except ValueError:
                    n = 8
                token = next_token("WRITE")
                blocks.append({"id": token, "type": "writing", "lines": n,
                               "style": style})
                emit_token(token)
            else:
                arg, _ = _read_group(line, len(cmd))
                emit_div(style, inliner.inline(arg))
            continue

        # ---- 普通段落 ----
        stripped = _strip_par(line)
        if stripped:
            emit_line(_protect_block_start(inliner.inline(stripped)))

    markdown = "\n".join(result)
    markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip() + "\n"
    return Converted(markdown=markdown, blocks=blocks, labels=labels)


def _parse_tabular(body: str, inliner: Inliner) -> list[list[str]]:
    rows: list[list[str]] = []
    for raw_row in re.split(r"\\\\", body):
        raw_row = raw_row.strip()
        if not raw_row:
            continue
        raw_row = re.sub(r"^\s*\\hline\s*", "", raw_row)
        if not raw_row:
            continue
        cells = [cell.strip() for cell in raw_row.split("&")]
        cleaned = []
        for cell in cells:
            text = inliner.inline(cell)
            text = text.replace("**", "").replace("\\\\", "").strip()
            cleaned.append(text)
        if any(cleaned):
            rows.append(cleaned)
    return rows


def write_markdown(converted: Converted, path: Path) -> None:
    path.write_text(converted.markdown, encoding="utf-8")
