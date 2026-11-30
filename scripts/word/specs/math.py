"""specs/math.py — 数学学科版式规格、Word 模板与 LaTeX 命令映射。

数据来源：templates/math/*.tex、templates/common/answer-sheet/、
templates/manifest.json 的 math 条目。
"""

from __future__ import annotations

from docx.enum.table import (WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT)
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from .. import docxutil
from ..spec import (FontSpec, HeaderSpec, PageSpec, StyleDef, SubjectProfile,
                    TemplateSpec)

RED = (0xC0, 0x00, 0x00)
GRAY = (0x59, 0x59, 0x59)
BLUE = (0x1F, 0x4E, 0x79)
ORANGE = (0xC5, 0x5A, 0x11)
TEAL = (0x1F, 0x6F, 0x6F)
BROWN = (0x7B, 0x3F, 0x00)

STYLES = {
    "卷头标题": StyleDef(size_pt=22, bold=True, align="center", line_pt=28,
                    keep_with_next=True),
    "卷头副标题": StyleDef(size_pt=16, bold=True, align="center", line_pt=22,
                     keep_with_next=True),
    "注意事项": StyleDef(size_pt=12, line_pt=18, space_before_pt=2,
                    space_after_pt=2),
    "题型标题": StyleDef(size_pt=12, bold=True, line_pt=18, space_before_pt=12,
                    space_after_pt=2, keep_with_next=True),
    "小标题": StyleDef(size_pt=12, bold=True, line_pt=18, space_before_pt=6,
                   keep_with_next=True),
    "题目": StyleDef(size_pt=12, line_pt=18, space_before_pt=2),
    "选项": StyleDef(size_pt=12, line_pt=18),
    "解答留白": StyleDef(size_pt=12, space_after_pt=141, line_pt=18),
    "答案行": StyleDef(size_pt=12, line_pt=18),
    "说明": StyleDef(size_pt=9, color=GRAY, line_pt=12),
    "答题卡抬头": StyleDef(size_pt=18, bold=True, align="center", line_pt=22),
    "答题卡区名": StyleDef(size_pt=12, bold=True, line_pt=16,
                     space_before_pt=6, keep_with_next=True),
    "答题卡说明": StyleDef(size_pt=9, line_pt=12),
    "表格文字": StyleDef(size_pt=11, line_pt=15),
    # ---- 字符 ----
    "答案标签": StyleDef(kind="char", bold=True, color=RED),
    "解析标签": StyleDef(kind="char", bold=True, color=GRAY),
    "详解标签": StyleDef(kind="char", bold=True, color=BLUE),
    "易错标签": StyleDef(kind="char", bold=True, color=ORANGE),
    "评分标签": StyleDef(kind="char", bold=True, color=TEAL),
    "总结标签": StyleDef(kind="char", bold=True, color=BROWN),
    "填空线": StyleDef(kind="char", underline="single"),
    "着重号": StyleDef(kind="char", emphasis_dot=True),
    "波浪线": StyleDef(kind="char", underline="wave"),
    "下划线": StyleDef(kind="char", underline="single"),
}

PROFILE = SubjectProfile(
    key="math",
    page=PageSpec(top_cm=2.5, bottom_cm=2.5, left_cm=2.5, right_cm=2.5,
                  header_cm=1.2, footer_cm=1.0),
    fonts=FontSpec(latin="Times New Roman", cjk="宋体", sans="黑体",
                   kai="楷体", size_pt=12, line_pt=None, line_multiple=1.25,
                   first_indent_chars=0),
    header=HeaderSpec(footer="数学试题第 {PAGE} 页（共 {NUMPAGES} 页）",
                      footer_font="cjk", footer_size_pt=10.5),
    styles=STYLES,
    primary_color=RED,
)

TEMPLATES = [
    TemplateSpec(key="gaokao_student", file="math/gaokao_student.docx",
                 title="高考数学试卷（学生版）"),
    TemplateSpec(key="gaokao_answer", file="math/gaokao_answer.docx",
                 title="高考数学参考答案", answer_mode=True,
                 header_center="参考答案", head_rule_pt=0.4),
    TemplateSpec(key="zhuanti_student", file="math/zhuanti_student.docx",
                 title="专题卷（学生版）"),
    TemplateSpec(key="zhuanti_teacher", file="math/zhuanti_teacher.docx",
                 title="专题卷（教师版）", answer_mode=True),
    TemplateSpec(key="zhuanti_onepage", file="math/zhuanti_onepage.docx",
                 title="专题卷（每题一页）"),
    TemplateSpec(key="zhoukan_student", file="math/zhoukan_student.docx",
                 title="周练卷（学生版）"),
    TemplateSpec(key="zhoukan_teacher", file="math/zhoukan_teacher.docx",
                 title="周练卷（教师版）", answer_mode=True),
    TemplateSpec(key="zhoukan_onepage", file="math/zhoukan_onepage.docx",
                 title="周练卷（每题一页）"),
    TemplateSpec(key="cuoti_student", file="math/cuoti_student.docx",
                 title="错题订正（学生版）",
                 page=PageSpec(top_cm=1.5, bottom_cm=1.5, left_cm=1.5,
                               right_cm=1.5, header_cm=1.0, footer_cm=0.8)),
    TemplateSpec(key="cuoti_teacher", file="math/cuoti_teacher.docx",
                 title="错题订正（教师版）", answer_mode=True,
                 page=PageSpec(top_cm=1.5, bottom_cm=1.5, left_cm=1.5,
                               right_cm=1.5, header_cm=1.0, footer_cm=0.8)),
    TemplateSpec(key="answer_sheet_19",
                 file="common/answer_sheet_a4_19.docx",
                 title="数学答题卡（新高考 19 题）",
                 page=PageSpec(top_cm=1.5, bottom_cm=1.5, left_cm=1.5,
                               right_cm=1.5, header_cm=0.8, footer_cm=0.6)),
    TemplateSpec(key="answer_sheet_22",
                 file="common/answer_sheet_a4_22.docx",
                 title="数学答题卡（模拟考 22 题）",
                 page=PageSpec(top_cm=1.5, bottom_cm=1.5, left_cm=1.5,
                               right_cm=1.5, header_cm=0.8, footer_cm=0.6)),
    TemplateSpec(key="answer_sheet_23",
                 file="common/answer_sheet_a4_23.docx",
                 title="数学答题卡（全国卷 23 题）",
                 page=PageSpec(top_cm=1.5, bottom_cm=1.5, left_cm=1.5,
                               right_cm=1.5, header_cm=0.8, footer_cm=0.6)),
]


# --------------------------------------------------------------------------
# 公共小工具
# --------------------------------------------------------------------------
def _add(doc, style: str, text: str = ""):
    p = doc.add_paragraph(style=style)
    if text:
        docxutil.add_run(p, text, latin=PROFILE.fonts.latin,
                         cjk=PROFILE.fonts.cjk)
    return p


def _options(doc, cols: int, items: list[str]) -> None:
    text_w = PROFILE.page.text_width_cm
    rows = (len(items) + cols - 1) // cols
    widths = [text_w / cols] * cols
    table = docxutil.add_table(doc, rows, cols, widths, borders=False,
                               align=WD_TABLE_ALIGNMENT.LEFT)
    docxutil.set_table_indent(table, 0.85)
    for idx, item in enumerate(items):
        r, c = divmod(idx, cols)
        docxutil.write_cell(table.cell(r, c), f"{'ABCD'[idx]}. {item}",
                            latin=PROFILE.fonts.latin, cjk=PROFILE.fonts.cjk,
                            size_pt=12, line_pt=18)


def _info_table(doc, fields: list[str], extra: str | None = None) -> None:
    text_w = PROFILE.page.text_width_cm
    cols = len(fields)
    widths = [text_w / cols] * cols
    table = docxutil.add_table(doc, 1, cols, widths, borders=False,
                               align=WD_TABLE_ALIGNMENT.LEFT)
    for idx, field in enumerate(fields):
        docxutil.write_cell(table.cell(0, idx), field,
                            latin=PROFILE.fonts.latin, cjk=PROFILE.fonts.cjk,
                            size_pt=12, line_pt=20)
    if extra:
        p = _add(doc, "题目", extra)
        p.paragraph_format.first_line_indent = Pt(0)


def _answer_space(doc, height_cm: float = 5.0) -> None:
    p = doc.add_paragraph(style="解答留白")
    p.paragraph_format.space_after = Cm(height_cm)


def _rule(doc) -> None:
    p = doc.add_paragraph()
    docxutil.set_paragraph_border_bottom(p, sz_eighth_pt=8, space_pt=2)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)


# --------------------------------------------------------------------------
# 示例正文
# --------------------------------------------------------------------------
def build_sample(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    key = spec.key
    if key.startswith("answer_sheet"):
        _build_answer_sheet(doc, spec, key.rsplit("_", 1)[-1])
    elif key == "gaokao_answer":
        _build_gaokao_answer(doc)
    elif key == "gaokao_student":
        _build_gaokao(doc)
    elif key.startswith("zhuanti"):
        _build_zhuanti(doc, teacher=spec.answer_mode, onepage=key.endswith("onepage"))
    elif key.startswith("zhoukan"):
        _build_zhoukan(doc, teacher=spec.answer_mode)
    elif key.startswith("cuoti"):
        _build_cuoti(doc, teacher=spec.answer_mode)
    else:
        _build_gaokao(doc)


def _build_gaokao(doc) -> None:
    _add(doc, "卷头标题", "202X年全国统一高考数学试卷")
    _add(doc, "卷头副标题", "新高考Ⅰ卷")
    _add(doc, "注意事项", "注意事项：")
    for line in ("1. 答卷前，考生务必将自己的姓名、准考证号填写在答题卡上。",
                 "2. 回答选择题时，选出每小题答案后，用铅笔把答题卡上对应题目的答案标号涂黑。",
                 "3. 考试结束后，将本试卷和答题卡一并交回。"):
        _add(doc, "注意事项", line)
    _add(doc, "题型标题", "一、选择题：本题共8小题，每小题5分，共40分。在每小题给出的四个选项中，只有一项是符合题目要求的。")
    _add(doc, "题目", "1. 已知集合 A = {x | x² − 3x + 2 = 0}，B = {0, 1, 2}，则 A ∪ B =")
    _options(doc, 4, ["{0}", "{0, 1, 2}", "{1, 2}", "{0, 1}"])
    _add(doc, "题型标题", "二、选择题：本题共3小题，每小题6分，共18分。在每小题给出的选项中，有多项符合题目要求。")
    _add(doc, "题目", "9. 设 z = 3 + 2i，则")
    _options(doc, 2, ["z̄ = 3 − 2i", "|z| = 5", "z² = 5 + 12i", "(z+3)/(z−i) ∈ R"])
    _add(doc, "题型标题", "三、填空题：本题共3小题，每小题5分，共15分。")
    _add(doc, "题目", "12. 若直线 y = 2x + 5 是曲线 y = eˣ + x + a 的一条切线，则 a = ＿＿＿＿＿＿")
    _add(doc, "题型标题", "四、解答题：本题共5小题，共77分。解答应写出文字说明、证明过程或演算步骤。")
    _add(doc, "题目", "15.（13分）已知数列 {aₙ} 中，a₁ = 3，aₙ₊₁/n = aₙ/(n+1) + 1/[n(n+1)]。")
    _add(doc, "题目", "（1）证明：数列 {naₙ} 是等差数列；")
    _add(doc, "题目", "（2）给定正整数 m，设函数 f(x) = a₁x + a₂x² + ⋯ + aₘxᵐ，求 f′(−2)。")
    _answer_space(doc, 5.0)


def _build_gaokao_answer(doc) -> None:
    _add(doc, "卷头标题", "202X年普通高等学校招生全国统一考试·数学")
    _add(doc, "卷头副标题", "参考答案")
    _add(doc, "题型标题", "一、选择题")
    _add(doc, "答案行", "1. B　2. C　3. A　4. D")
    _add(doc, "答案行", "9. ABD　10. BC　11. ACD")
    _add(doc, "题型标题", "三、填空题")
    _add(doc, "答案行", "12. 1　13. 2　14. √3")
    _add(doc, "题型标题", "四、解答题")
    p = doc.add_paragraph(style="答案行")
    docxutil.add_run(p, "【答案】", latin="Times New Roman", cjk="宋体",
                     bold=True, color=RED)
    docxutil.add_run(p, "（1）略；（2）f′(−2) = 2ᵐ⁺¹(m−1) + 2。",
                     latin="Times New Roman", cjk="宋体")
    _add(doc, "答案行", "【解析】由 aₙ₊₁/n = aₙ/(n+1) + 1/[n(n+1)] 得 (n+1)aₙ₊₁ = naₙ + 1，故 {naₙ} 是公差为 1 的等差数列。")
    _add(doc, "答案行", "【详解】略。")


def _build_zhuanti(doc, *, teacher: bool, onepage: bool = False) -> None:
    _add(doc, "卷头标题", "专题：函数与导数")
    _info_table(doc, ["年级：高三", "日期：2025-11", "班级：", "姓名："])
    _rule(doc)
    _add(doc, "题型标题", "核心考点")
    for line in ("1. 函数的单调性与极值", "2. 导数的几何意义", "3. 含参讨论"): 
        _add(doc, "题目", line)
    _add(doc, "题型标题", "基础巩固")
    _add(doc, "题型标题", "一、选择题（单选，每题 5 分）")
    _add(doc, "题目", "1. 已知集合 A = {x | x² − 3x + 2 = 0}，B = {0, 1, 2}，则 A ∪ B =")
    _options(doc, 4, ["{0}", "{0, 1, 2}", "{1, 2}", "{0, 1}"])
    if teacher:
        p = doc.add_paragraph(style="答案行")
        docxutil.add_run(p, "【答案】", latin="Times New Roman", cjk="宋体",
                         bold=True, color=RED)
        docxutil.add_run(p, "B", latin="Times New Roman", cjk="宋体")
        _add(doc, "答案行", "【解析】解方程得 A = {1, 2}，故 A ∪ B = {0, 1, 2}。")
        _add(doc, "答案行", "【详解】本题考查集合的并集运算。")
        _add(doc, "答案行", "【易错分析】注意 x² − 3x + 2 = 0 的根为 1, 2。")
    else:
        _answer_space(doc, 5.0)
    if onepage:
        doc.add_page_break()


def _build_zhoukan(doc, *, teacher: bool) -> None:
    _add(doc, "卷头标题", "数学周练")
    _info_table(doc, ["日期：", "建议用时：45分钟", "班级：", "姓名："])
    _add(doc, "题目", "本周重点：函数的单调性与极值")
    _rule(doc)
    _add(doc, "题型标题", "一、选择题（单选，共 4 小题，每小题 5 分）")
    _add(doc, "题目", "1. 已知向量 a = (1, 2)，b = (3, 4)，则 |a + b| =")
    _options(doc, 4, ["2√5", "2√10", "10", "20"])
    _add(doc, "题型标题", "二、选择题（多选，共 1 小题，每小题 6 分）")
    _add(doc, "题目", "5. 下列说法正确的是")
    _options(doc, 2, ["命题的否定形式唯一", "充分条件与必要条件可互化",
                      "全称量词命题的否定是存在量词命题", "空集是任何集合的子集"])
    _add(doc, "题型标题", "三、填空题（共 2 小题，每小题 5 分）")
    _add(doc, "题目", "6. 函数 f(x) = x³ − 3x 的极大值为 ＿＿＿＿＿＿")
    _add(doc, "题型标题", "四、解答题（共 1 小题）")
    _add(doc, "题目", "7.（12分）已知函数 f(x) = x³ − 3x² + 2，求其单调区间与极值。")
    if teacher:
        _add(doc, "答案行", "【答案】增区间 (−∞, 0)、(2, +∞)，减区间 (0, 2)；极大值 f(0) = 2，极小值 f(2) = −2。")
        _add(doc, "答案行", "【解析】f′(x) = 3x² − 6x = 3x(x − 2)。")
        _add(doc, "答案行", "【评分标准】求导 3 分，列表 4 分，结论 5 分。")
        _add(doc, "答案行", "【周总结】含参讨论先定导函数零点，再列表判号。")
    else:
        _answer_space(doc, 2.5)


def _build_cuoti(doc, *, teacher: bool) -> None:
    _add(doc, "卷头标题", "错题订正专练")
    _info_table(doc, ["年级：高三", "日期：2025-11", "班级：", "姓名："],
                extra="错题来源：")
    _rule(doc)
    p = doc.add_paragraph(style="题目")
    docxutil.add_run(p, "【选择题】", latin="Times New Roman", cjk="宋体",
                     bold=True, color=BLUE)
    docxutil.add_run(p, " ★★★　已知 f(x) = x³ − 3x，则 f(x) 的极小值为",
                     latin="Times New Roman", cjk="宋体")
    _options(doc, 4, ["−2", "0", "2", "−1"])
    _add(doc, "说明", "错误解法：求导后未判断导数符号变化，直接取端点值。")
    if teacher:
        _add(doc, "答案行", "【错因分析】忽略导数在驻点两侧的符号变化。")
        _add(doc, "答案行", "【正确解法】f′(x) = 3(x − 1)(x + 1)，x = 1 处由负变正，极小值 f(1) = −2。")
        _add(doc, "答案行", "【方法总结】列表判号是求极值的必要步骤。")
        _add(doc, "答案行", "【同类变式】求 f(x) = x³ − 3x² + 2 的极值。")
    else:
        _add(doc, "说明", "错因分析 / 正确解法 / 方法总结：")
        _answer_space(doc, 5.0)


def _build_answer_sheet(doc, spec: TemplateSpec, preset: str) -> None:
    counts = {
        "19": (8, 3, 3, 5),
        "22": (8, 4, 4, 6),
        "23": (12, 0, 4, 6),
    }.get(preset, (8, 3, 3, 5))
    single, multi, blank, solve = counts
    text_w = spec.effective_page(PROFILE).text_width_cm

    _add(doc, "答题卡抬头", "数学答题卡")
    p = doc.add_paragraph(style="答题卡说明")
    docxutil.add_run(p, "姓名：＿＿＿＿＿＿　　班级：＿＿＿＿＿＿　　考号：＿＿＿＿＿＿＿＿＿＿",
                     latin="Times New Roman", cjk="宋体", size_pt=10)
    _add(doc, "答题卡区名", "一、选择题（请用 2B 铅笔填涂）")
    _choice_block(doc, 1, single, 4, text_w)
    if multi:
        _choice_block(doc, single + 1, single + multi, 4, text_w)
    _add(doc, "答题卡区名", f"二、填空题（{single + multi + 1}–{single + multi + blank}）")
    _blank_block(doc, single + multi + 1, single + multi + blank, 3, text_w)
    _add(doc, "答题卡区名", f"三、解答题（{single + multi + blank + 1}–{single + multi + blank + solve}）")
    for no in range(single + multi + blank + 1, single + multi + blank + solve + 1):
        p = doc.add_paragraph(style="答题卡说明")
        docxutil.add_run(p, f"{no}.", latin="Times New Roman", cjk="宋体",
                         size_pt=10, bold=True)
        _answer_box(doc, text_w, 5.5)


def _choice_block(doc, start: int, end: int, n_opts: int, text_w: float) -> None:
    per_col = 5
    numbers = list(range(start, end + 1))
    cols = max(1, (len(numbers) + per_col - 1) // per_col)
    width = (text_w - 1.0) / cols
    table = docxutil.add_table(doc, per_col, cols, [width] * cols,
                               borders=False, align=WD_TABLE_ALIGNMENT.LEFT)
    for idx, no in enumerate(numbers):
        r, c = idx % per_col, idx // per_col
        docxutil.write_cell(table.cell(r, c),
                            f"{no} " + " ".join("ABCD"[:n_opts]),
                            latin="Times New Roman", cjk="宋体",
                            size_pt=10, line_pt=14)


def _blank_block(doc, start: int, end: int, per_row: int, text_w: float) -> None:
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
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        docxutil.add_run(p, f"{start + idx}. ", latin="Times New Roman",
                         cjk="宋体", size_pt=10)
        docxutil.add_run(p, "＿＿＿＿＿＿＿", latin="Times New Roman",
                         cjk="宋体", size_pt=10)


def _answer_box(doc, text_w: float, height_cm: float) -> None:
    table = docxutil.add_table(doc, 1, 1, [text_w], borders=True,
                               align=WD_TABLE_ALIGNMENT.CENTER)
    docxutil.set_table_borders(table, "single", sz=4, color="808080")
    table.rows[0].height = Cm(height_cm)
    table.rows[0].height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
    cell = table.cell(0, 0)
    docxutil.clear_cell(cell)


# --------------------------------------------------------------------------
# LaTeX 命令映射
# --------------------------------------------------------------------------
CONVERSION = {
    "titles": {},
    "center_style": "卷头标题",
    "section_style": "题型标题",
    "headings": {},
    "bold_heading_prefix": "\\noindent\\textbf",
    "bold_heading_style": "题型标题",
    "notice_style": "注意事项",
    "notice_heading": "注意事项",
    "table_cell_style": "表格文字",
    "question": {},
    "spans": {
        "\\mycircled": {"kind": "circled"},
        "\\xq": {"kind": "circled"},
        "\\blank": {"style": "填空线", "kind": "blank"},
        "\\zd": {"style": "着重号", "kind": "wrap"},
        "\\wave": {"style": "波浪线", "kind": "wrap"},
        "\\uline": {"style": "下划线", "kind": "wrap"},
        "\\difficulty": {"kind": "stars"},
    },
    "symbols": {
        "\\Parallel": "∥",
        "\\bigstarraised": "★",
        "\\mi": "i",
        "\\me": "e",
        "\\typeChoice": "【选择题】",
        "\\typeJudge": "【判断题】",
        "\\typeFill": "【填空题】",
        "\\typeSolve": "【解答题】",
    },
    "answers": {
        "\\daan": {"style": "答案标签", "text": "【答案】"},
        "\\jieti": {"style": "解析标签", "text": "【解析】", "label_only": True},
        "\\xijie": {"style": "详解标签", "text": "【详解】", "label_only": True},
        "\\xiaoI": {"style": "详解标签", "text": "【小问一详解】", "label_only": True},
        "\\xiaoII": {"style": "详解标签", "text": "【小问二详解】", "label_only": True},
        "\\xiaoIII": {"style": "详解标签", "text": "【小问三详解】", "label_only": True},
        "\\cuowu": {"style": "易错标签", "text": "【易错分析】", "label_only": True},
        "\\pingfen": {"style": "评分标签", "text": "【评分标准】", "label_only": True},
        "\\zongjie": {"style": "总结标签", "text": "【周总结】", "label_only": True},
    },
    "grid_envs": {
        "tasks": {"label": "A", "default_cols": 4, "cell_style": "选项",
                  "indent_cm": 0.85},
    },
    "lists": {"enumerate": "ol", "examenum": "ol", "itemize": "ul"},
    "solution": {"student_style": "解答留白", "answer_style": "答案行"},
    "image_base_width_cm": 16.0,
    "rule_style": "说明",
}
