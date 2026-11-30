"""specs/english.py — 英语学科版式规格、Word 模板与 LaTeX 命令映射。

数据来源：templates/english/英语试卷.cls / .sty、英语答题卡.sty、
templates/manifest.json 的 english 条目、evals/fixtures_english/tex 的 52 套成品。
"""

from __future__ import annotations

from docx.enum.table import (WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT)
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from .. import docxutil
from ..spec import (FontSpec, HeaderSpec, PageSpec, StyleDef, SubjectProfile,
                    TemplateSpec)

PRIMARY = (255, 50, 165)
DARK = (0x33, 0x33, 0x33)
GRAY = (0x59, 0x59, 0x59)

STYLES = {
    # ---- 段落 ----
    "卷头标题": StyleDef(size_pt=16, bold=True, align="center", line_pt=23.8,
                    keep_with_next=True),
    "卷头科目": StyleDef(font="sans", size_pt=18, bold=True, align="center",
                    line_pt=26.7, keep_with_next=True, char_spacing_pt=25.2),
    "注意事项": StyleDef(size_pt=10, line_pt=16, space_before_pt=2,
                    space_after_pt=2),
    "题型标题": StyleDef(font="sans", size_pt=12, bold=True, line_pt=17.8,
                    space_before_pt=10.5, keep_with_next=True),
    "小标题": StyleDef(size_pt=10.5, bold=True, line_pt=15.6,
                   space_before_pt=6.2, keep_with_next=True),
    "文章标签": StyleDef(size_pt=10.5, bold=True, align="center",
                    space_before_pt=3, keep_with_next=True),
    "题目": StyleDef(size_pt=10.5, line_pt=15.6, space_before_pt=2,
                  keep_with_next=True),
    "选项": StyleDef(size_pt=10.5, line_pt=15.6),
    "完形行": StyleDef(size_pt=10.5, line_pt=15.6),
    "写作开篇": StyleDef(size_pt=14, line_pt=28, keep_with_next=True),
    "写作行": StyleDef(size_pt=14, line_pt=28),
    "答案行": StyleDef(size_pt=10.5, line_pt=23.7),
    "答题卡抬头": StyleDef(font="sans", size_pt=16, bold=True, align="center",
                     line_pt=18, color=PRIMARY),
    "答题卡名称": StyleDef(font="sans", size_pt=22, bold=True, align="center",
                     line_pt=24, color=PRIMARY),
    "答题卡区名": StyleDef(font="sans", size_pt=10, bold=True, line_pt=12),
    "答题卡说明": StyleDef(size_pt=8, line_pt=9.6),
    "说明": StyleDef(size_pt=9, color=GRAY, line_pt=12),
    # ---- 字符 ----
    "填空线": StyleDef(kind="char", underline="single"),
    "着重号": StyleDef(kind="char", emphasis_dot=True),
    "波浪线": StyleDef(kind="char", underline="wave"),
    "下划线": StyleDef(kind="char", underline="single"),
    "答案标签": StyleDef(kind="char", bold=True),
}


PROFILE = SubjectProfile(
    key="english",
    page=PageSpec(top_cm=2.54, bottom_cm=2.54, left_cm=1.905, right_cm=1.905,
                  header_cm=1.4, footer_cm=0.92),
    fonts=FontSpec(latin="Times New Roman", cjk="宋体", sans="黑体",
                   kai="楷体", size_pt=10.5, line_pt=15.6,
                   first_indent_chars=2),
    header=HeaderSpec(footer="英语试题　第 {PAGE} 页（共 {NUMPAGES} 页）",
                      footer_font="kai", footer_size_pt=10.5),
    styles=STYLES,
    primary_color=PRIMARY,
)

TEMPLATES = [
    TemplateSpec(key="paper_student", file="english/paper_student.docx",
                 title="英语试卷（学生版）"),
    TemplateSpec(key="paper_answers", file="english/paper_answers.docx",
                 title="英语试卷（参考答案）", answer_mode=True,
                 footer="英语参考答案　第 {PAGE} 页（共 {NUMPAGES} 页）"),
    TemplateSpec(key="answer_sheet_barcode", file="english/answer_sheet_barcode.docx",
                 title="英语答题卡（条形码版）",
                 page=PageSpec(top_cm=0.6, bottom_cm=0.6, left_cm=0.6,
                               right_cm=0.6, header_cm=0.3, footer_cm=0.4),
                 footer="英语答题卡　第 {PAGE} 页（共 {NUMPAGES} 页）",
                 footer_color=PRIMARY, footer_bold=True,
                 uses_primary_color=True),
    TemplateSpec(key="answer_sheet_id", file="english/answer_sheet_id.docx",
                 title="英语答题卡（考生号版）",
                 page=PageSpec(top_cm=0.6, bottom_cm=0.6, left_cm=0.6,
                               right_cm=0.6, header_cm=0.3, footer_cm=0.4),
                 footer="英语答题卡　第 {PAGE} 页（共 {NUMPAGES} 页）",
                 footer_color=PRIMARY, footer_bold=True,
                 uses_primary_color=True),
]


# --------------------------------------------------------------------------
# 示例正文
# --------------------------------------------------------------------------
def build_sample(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    if spec.key.startswith("answer_sheet"):
        _build_answer_sheet(doc, spec, profile)
    elif spec.answer_mode:
        _build_answers(doc, spec, profile)
    else:
        _build_paper(doc, spec, profile)


def _p(doc, style: str, text: str = "", *, latin=None, cjk=None):
    p = doc.add_paragraph(style=style)
    if text:
        docxutil.add_run(p, text,
                         latin=latin or profile_fonts()[0],
                         cjk=cjk or profile_fonts()[1])
    return p


def profile_fonts():
    return PROFILE.fonts.latin, PROFILE.fonts.cjk


def _title_block(doc, exam: str, subject: str, extra: str | None = None,
                 answers: bool = False) -> None:
    latin, cjk = profile_fonts()
    p = doc.add_paragraph(style="卷头标题")
    docxutil.add_run(p, exam, latin=latin, cjk=cjk)
    if answers:
        for line in (subject, extra):
            if not line:
                continue
            p = doc.add_paragraph(style="卷头标题")
            docxutil.add_run(p, line, latin=latin, cjk=cjk)
        return
    p = doc.add_paragraph(style="卷头科目")
    docxutil.add_run(p, subject, latin=latin, cjk="黑体")
    if extra:
        p = doc.add_paragraph(style="卷头科目")
        docxutil.add_run(p, extra, latin=latin, cjk="黑体")


def set_char_spacing(run, spacing_pt: float) -> None:
    rpr = run._element.get_or_add_rPr()
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:val"), str(int(round(spacing_pt * 20))))
    rpr.append(sp)


def _notice_box(doc, lines: list[str]) -> None:
    latin, cjk = profile_fonts()
    widths = [PROFILE.page.text_width_cm]
    table = docxutil.add_table(doc, 1, 1, widths, borders=True)
    docxutil.set_table_borders(table, "single", sz=4, color="808080")
    cell = table.cell(0, 0)
    docxutil.clear_cell(cell)
    first = True
    for line in lines:
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        p.style = doc.styles["注意事项"]
        docxutil.add_run(p, line, latin=latin, cjk=cjk, size_pt=10)
        first = False
    doc.add_paragraph()


def _options_grid(doc, cols: int, items: list[str], *, label_start: int = 0,
                  cell_style: str = "选项", number: str | None = None) -> None:
    latin, cjk = profile_fonts()
    total = PROFILE.page.text_width_cm
    rows = (len(items) + cols - 1) // cols
    widths = [total / cols] * cols
    table = docxutil.add_table(doc, rows, cols, widths, borders=False,
                               align=WD_TABLE_ALIGNMENT.LEFT)
    labels = "ABCDEFGH"
    idx = 0
    for r in range(rows):
        for c in range(cols):
            cell = table.cell(r, c)
            if idx >= len(items):
                continue
            text = f"{labels[label_start + idx]}. {items[idx]}"
            docxutil.write_cell(cell, text, latin=latin, cjk=cjk, size_pt=10.5,
                                line_pt=15.6)
            idx += 1


def _cloze_rows(doc, rows: list[tuple[str, list[str]]]) -> None:
    latin, cjk = profile_fonts()
    total = PROFILE.page.text_width_cm
    widths = [1.1] + [(total - 1.1) / 4] * 4
    table = docxutil.add_table(doc, len(rows), 5, widths, borders=False,
                               align=WD_TABLE_ALIGNMENT.LEFT)
    for r, (no, opts) in enumerate(rows):
        docxutil.write_cell(table.cell(r, 0), f"{no}.", latin=latin, cjk=cjk,
                            size_pt=10.5, line_pt=15.6)
        for c, opt in enumerate(opts[:4]):
            docxutil.write_cell(table.cell(r, c + 1), f"{'ABCD'[c]}. {opt}",
                                latin=latin, cjk=cjk, size_pt=10.5, line_pt=15.6)


def _writing_lines(doc, n: int, width_cm: float | None = None) -> None:
    width = width_cm if width_cm is not None else PROFILE.page.text_width_cm
    table = docxutil.add_table(doc, n, 1, [width], borders=False,
                               align=WD_TABLE_ALIGNMENT.LEFT)
    for row in table.rows:
        row.height = Cm(0.83)
        row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        cell = row.cells[0]
        docxutil.set_cell_borders(cell, bottom=("single", 4, "808080"))
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(10)


def _build_paper(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    _title_block(doc, "Z20 名校联盟 2025 届高三第二次联考", "英语")
    _p(doc, "说明", "以下为模板示例内容，排版时整体替换；样式见「样式」面板。")
    _notice_box(doc, [
        "1. 答卷前，考生务必将自己的姓名、准考证号填写在答题卡上。",
        "2. 回答选择题时，选出每小题答案后，用铅笔把答题卡上对应题目的答案标号涂黑。",
        "3. 考试结束后，将本试卷和答题卡一并交回。",
    ])
    _p(doc, "题型标题", "第一部分 听力（共两节，满分 30 分）")
    _p(doc, "小标题", "第一节（共5小题；每小题1.5分，满分7.5分）")
    _p(doc, "选项", "听下面 5 段对话。每段对话后有一个小题，从题中所给的 A、B、C 三个选项中选出最佳选项。")
    _p(doc, "题目", "1. What's the weather like now?")
    _options_grid(doc, 3, ["Sunny.", "Rainy.", "Cloudy."])
    _p(doc, "题目", "2. What is the probable relationship between the speakers?")
    _options_grid(doc, 2, ["Co-workers.", "Business partners.", "Friends.",
                           "Neighbours."])
    _p(doc, "小标题", "第二节（共5小题；每小题2.5分，满分12.5分）")
    _p(doc, "文章标签", "七选五 36–40")
    _options_grid(doc, 1, ["But it needs a greener solution.",
                           "But the following electric bill can be a shock.",
                           "It's a significant step towards a sustainable future."])
    _p(doc, "题型标题", "第三部分 语言知识运用（共两节，满分 30 分）")
    _p(doc, "小标题", "第一节 完形填空（共15小题；每小题1分，满分15分）")
    _cloze_rows(doc, [
        ("41", ["analysts", "observers", "investigators", "astronauts"]),
        ("42", ["consistent", "conflicting", "amusing", "agreeable"]),
    ])
    _p(doc, "小标题", "第二节 语法填空（共10小题；每小题1.5分，满分15分）")
    p = doc.add_paragraph(style="选项")
    docxutil.add_run(p, "The garden city of Suzhou was ", latin="Times New Roman", cjk="宋体")
    r = docxutil.add_run(p, "　56　", latin="Times New Roman", cjk="宋体")
    docxutil.set_underline(r, "single")
    docxutil.add_run(p, " economic and cultural center in ancient China.", latin="Times New Roman", cjk="宋体")
    _p(doc, "题型标题", "第四部分 写作（共两节，满分 40 分）")
    _p(doc, "小标题", "第一节（满分15分）")
    _p(doc, "选项", "假设你是李华，请根据提示写一封建议信。")
    _p(doc, "写作开篇", "Dear Peter,")
    _writing_lines(doc, 3)


def _build_answers(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    _title_block(doc, "Z20 名校联盟 2025 届高三第二次联考", "英语", "参考答案",
                 answers=True)
    _p(doc, "说明", "以下为模板示例内容，排版时整体替换。")
    _p(doc, "题型标题", "第一部分 听力")
    _p(doc, "答案行", "1-5 BABCA　　6-10 CBCAB　　11-15 ABCAB　　16-20 CACBC")
    _p(doc, "题型标题", "第三部分 语言知识运用")
    _p(doc, "小标题", "第二节 语法填空")
    _p(doc, "答案行", "56. an　　57. for　　58. Featuring　　59. has reflected　　60. that")
    _p(doc, "题型标题", "第四部分 写作")
    _p(doc, "小标题", "第一节 应用文")
    _p(doc, "答案行", "（1）内容要点：给出建议、说明理由；（2）词数 80 左右。")
    p = doc.add_paragraph(style="答案行")
    docxutil.add_run(p, "One possible version:", latin="Times New Roman", cjk="宋体", bold=True)
    _p(doc, "答案行", "Dear Peter, I'd like to suggest the volunteer activity at the railway station …")


# --------------------------------------------------------------------------
# 答题卡
# --------------------------------------------------------------------------
def _build_answer_sheet(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    latin, cjk = profile_fonts()
    text_w = (spec.page or profile.page).text_width_cm

    p = doc.add_paragraph(style="答题卡抬头")
    docxutil.add_run(p, "Z20 名校联盟 2025 届高三第二次联考", latin=latin,
                     cjk="黑体", bold=True, color=PRIMARY)
    p = doc.add_paragraph(style="答题卡名称")
    docxutil.add_run(p, "英语答题卡", latin=latin, cjk="黑体", bold=True,
                     color=PRIMARY)

    # 信息行
    info = docxutil.add_table(doc, 1, 2, [text_w * 0.45, text_w * 0.55],
                              borders=False)
    left = info.cell(0, 0)
    docxutil.clear_cell(left)
    pl = left.paragraphs[0]
    docxutil.add_run(pl, "姓名：", latin=latin, cjk=cjk, size_pt=10)
    docxutil.add_run(pl, "＿＿＿＿＿＿＿＿", latin=latin, cjk=cjk, size_pt=10)
    docxutil.add_run(pl, "　班级：", latin=latin, cjk=cjk, size_pt=10)
    docxutil.add_run(pl, "＿＿＿＿＿＿", latin=latin, cjk=cjk, size_pt=10)
    right = info.cell(0, 1)
    docxutil.clear_cell(right)
    pr = right.paragraphs[0]
    if spec.key.endswith("id"):
        docxutil.add_run(pr, "试室号：", latin=latin, cjk=cjk, size_pt=10)
        docxutil.add_run(pr, "＿＿＿＿", latin=latin, cjk=cjk, size_pt=10)
        docxutil.add_run(pr, "　座位号：", latin=latin, cjk=cjk, size_pt=10)
        docxutil.add_run(pr, "＿＿＿＿", latin=latin, cjk=cjk, size_pt=10)
    else:
        docxutil.add_run(pr, "考生号：", latin=latin, cjk=cjk, size_pt=10)
        for _ in range(10):
            docxutil.add_run(pr, "□ ", latin=latin, cjk=cjk, size_pt=12)

    # 提示框 + 右侧信息框
    body = docxutil.add_table(doc, 2, 2, [text_w * 0.52, text_w * 0.48],
                              borders=False)
    notice_cell = body.cell(0, 0)
    docxutil.clear_cell(notice_cell)
    docxutil.set_cell_borders(notice_cell, top=("single", 8, "000000"),
                              left=("single", 8, "000000"),
                              bottom=("single", 8, "000000"),
                              right=("single", 8, "000000"))
    np_ = notice_cell.paragraphs[0]
    np_.style = doc.styles["答题卡说明"]
    docxutil.add_run(np_, "注意事项", latin=latin, cjk="黑体", size_pt=8, bold=True)
    for line in ("1. 答题前，请将姓名、考生号填写清楚。",
                 "2. 选择题用 2B 铅笔填涂，非选择题用 0.5mm 黑色签字笔书写。",
                 "3. 请按题号在各题目的答题区域内作答，超出区域无效。"):
        pp = notice_cell.add_paragraph(style="答题卡说明")
        docxutil.add_run(pp, line, latin=latin, cjk=cjk, size_pt=8)

    info_cell = body.cell(0, 1)
    docxutil.clear_cell(info_cell)
    if spec.key.endswith("barcode"):
        bp = info_cell.paragraphs[0]
        docxutil.add_run(bp, "条形码粘贴区", latin=latin, cjk=cjk, size_pt=8,
                         color=PRIMARY)
        bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        docxutil.set_cell_borders(
            info_cell, top=("dashed", 6, PRIMARY_HEX),
            left=("dashed", 6, PRIMARY_HEX),
            bottom=("dashed", 6, PRIMARY_HEX),
            right=("dashed", 6, PRIMARY_HEX))
        docxutil.add_run(bp, "＿＿＿＿＿＿＿＿", latin=latin, cjk=cjk, size_pt=8)
        for _ in range(3):
            info_cell.add_paragraph()
    else:
        tp = info_cell.paragraphs[0]
        tp.style = doc.styles["答题卡说明"]
        docxutil.add_run(tp, "考生号填涂区（按数字填涂）", latin=latin, cjk=cjk,
                         size_pt=8)
        _candidate_grid(info_cell, latin, cjk)

    # 第三行：试卷类型 / 填涂样例 / 缺考标记
    marks = docxutil.add_table(doc, 1, 3,
                               [text_w * 0.30, text_w * 0.45, text_w * 0.25],
                               borders=False)
    for col, text in enumerate(("试卷类型：A □　B □",
                                "填涂样例：正确 ☑　错误 ☒",
                                "缺考标记：□")):
        cell = marks.cell(0, col)
        docxutil.clear_cell(cell)
        p = cell.paragraphs[0]
        p.style = doc.styles["答题卡说明"]
        docxutil.add_run(p, text, latin=latin, cjk=cjk, size_pt=8)
        docxutil.set_cell_borders(cell, top=("single", 4, "000000"),
                                  left=("single", 4, "000000"),
                                  bottom=("single", 4, "000000"),
                                  right=("single", 4, "000000"))

    _p(doc, "答题卡区名", "一、选择题（请用 2B 铅笔填涂）")
    _choice_columns(doc, 1, 20, 3, text_w)
    _choice_columns(doc, 21, 40, 4, text_w)
    _choice_columns(doc, 41, 55, 4, text_w)

    _p(doc, "答题卡区名", "二、语法填空（请用 0.5mm 黑色签字笔书写）")
    _blank_grid(doc, 56, 65, 4, text_w)
    _p(doc, "答题卡区名", "三、写作 第一节")
    _writing_lines(doc, 10)
    _p(doc, "答题卡区名", "四、写作 第二节")
    _writing_lines(doc, 18)


PRIMARY_HEX = "FF32A5"


def _candidate_grid(cell, latin: str, cjk: str) -> None:
    """考生号 10×10 填涂格（每行一个数字 0-9）。"""
    table = cell.add_table(rows=10, cols=10)
    docxutil.set_table_layout_fixed(table)
    docxutil.set_table_width(table, 5.0)
    docxutil.set_col_widths(table, [0.5] * 10)
    docxutil.set_table_borders(table, "single", sz=4, color="000000")
    docxutil.set_cell_margins(table)
    for r in range(10):
        table.rows[r].height = Cm(0.4)
        table.rows[r].height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        for c in range(10):
            docxutil.write_cell(table.cell(r, c), str(r), latin=latin, cjk=cjk,
                                size_pt=6, align=WD_ALIGN_PARAGRAPH.CENTER,
                                line_pt=7)


def _choice_columns(doc, start: int, end: int, n_opts: int, text_w: float) -> None:
    latin, cjk = profile_fonts()
    per_col = 5
    numbers = list(range(start, end + 1))
    cols = (len(numbers) + per_col - 1) // per_col
    cell_w = text_w / max(cols, 1)
    table = docxutil.add_table(doc, per_col, cols, [cell_w] * cols,
                               borders=False, align=WD_TABLE_ALIGNMENT.LEFT)
    for idx, no in enumerate(numbers):
        r, c = idx % per_col, idx // per_col
        cell = table.cell(r, c)
        text = f"{no} " + " ".join("ABCD"[:n_opts])
        docxutil.write_cell(cell, text, latin=latin, cjk=cjk, size_pt=8,
                            line_pt=11)


def _blank_grid(doc, start: int, end: int, per_row: int, text_w: float) -> None:
    latin, cjk = profile_fonts()
    count = end - start + 1
    rows = (count + per_row - 1) // per_row
    widths = [text_w / per_row] * per_row
    table = docxutil.add_table(doc, rows, per_row, widths, borders=False,
                               align=WD_TABLE_ALIGNMENT.LEFT)
    for idx in range(count):
        r, c = divmod(idx, per_row)
        cell = table.cell(r, c)
        docxutil.clear_cell(cell)
        p = cell.paragraphs[0]
        p.paragraph_format.line_spacing = Pt(24)
        docxutil.add_run(p, f"{start + idx}. ", latin=latin, cjk=cjk, size_pt=9)
        docxutil.add_run(p, "＿＿＿＿＿＿＿", latin=latin, cjk=cjk, size_pt=9)


# --------------------------------------------------------------------------
# LaTeX 命令映射（texprep 使用）
# --------------------------------------------------------------------------
CONVERSION = {
    "titles": {
        "\\examtitle": ("卷头标题", "卷头科目"),
        "\\answertitle": ("卷头标题", "卷头科目"),
    },
    "headings": {
        "\\parttitle": "题型标题",
        "\\sectitle": "小标题",
        "\\passagelabel": "文章标签",
        "\\writingtitle": "写作开篇",
    },
    "notice_style": "注意事项",
    "notice_label": "注意事项：",
    "answer_title_style": "卷头标题",
    "question": {"cmd": "\\question", "style": "题目"},
    "spans": {
        "\\blanknum": {"style": "填空线", "kind": "blanknum"},
        "\\zd": {"style": "着重号", "kind": "wrap"},
        "\\wave": {"style": "波浪线", "kind": "wrap"},
        "\\uline": {"style": "下划线", "kind": "wrap"},
    },
    "grid_envs": {
        "choices": {"label": "A", "default_cols": 4, "cell_style": "选项"},
        "cloze": {"label": "A", "cols": 4, "cell_style": "选项", "layout": "cloze"},
    },
    "cz": {"cmd": "\\cz", "cell_style": "选项"},
    "writing": {"\\writingpara": "写作开篇", "\\writinglines": "写作行"},
    "answers": {
        "\\answerline": {"style": "答案行"},
        "\\blankanswer": {"kind": "blankanswer"},
        "\\rubricitem": {"kind": "rubricitem"},
    },
    "drop_in_student": [],
    "drop_in_answers": [],
}
