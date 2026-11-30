"""specs/technology.py — 高中技术（信息技术 + 通用技术）版式规格与命令映射。

数据来源：2611 / 2606 浙江技术卷扫描件（信息试题 / 通用试题 / 解析版）
与 `LaTeX模板/试题卷/信息/main.tex` 草稿。
"""

from __future__ import annotations

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Cm, Pt

from .. import docxutil
from ..spec import (FontSpec, HeaderSpec, PageSpec, StyleDef, SubjectProfile,
                    TemplateSpec)

GRAY = (0x59, 0x59, 0x59)

STYLES = {
    "卷头标题": StyleDef(font="sans", size_pt=16, bold=True, align="center",
                    line_pt=22, space_before_pt=6, space_after_pt=4),
    "卷头副标题": StyleDef(font="sans", size_pt=22, bold=True, align="center",
                     line_pt=28, space_after_pt=8),
    "部分标题": StyleDef(font="sans", size_pt=14, bold=True, line_pt=20,
                    space_before_pt=10, space_after_pt=4, keep_with_next=True),
    "题型标题": StyleDef(font="sans", size_pt=12, bold=True, line_pt=18,
                    space_before_pt=6, space_after_pt=2, keep_with_next=True),
    "材料": StyleDef(size_pt=12, line_pt=18, first_indent_chars=2,
                  space_before_pt=2),
    "材料正文": StyleDef(size_pt=12, line_pt=18, first_indent_chars=2),
    "题目": StyleDef(size_pt=12, line_pt=18, space_before_pt=2),
    "子问题": StyleDef(size_pt=12, line_pt=18, space_before_pt=1),
    "选项": StyleDef(size_pt=12, line_pt=18),
    "代码块": StyleDef(font="mono", size_pt=9.5, line_pt=13,
                   left_indent_cm=0.8, space_before_pt=1, space_after_pt=1),
    "答案行": StyleDef(font="sans", size_pt=12, bold=True, line_pt=18,
                  space_before_pt=3),
    "解析": StyleDef(size_pt=11, line_pt=16.5, first_indent_chars=2),
    "评分说明": StyleDef(size_pt=9, color=GRAY, line_pt=13),
    "说明": StyleDef(size_pt=9, color=GRAY, line_pt=12),
    "表格文字": StyleDef(size_pt=10.5, line_pt=15),
    "填空线": StyleDef(kind="char", underline="single"),
    "着重号": StyleDef(kind="char", emphasis_dot=True),
    "波浪线": StyleDef(kind="char", underline="wave"),
    "下划线": StyleDef(kind="char", underline="single"),
}

PROFILE = SubjectProfile(
    key="technology",
    page=PageSpec(width_cm=21.0, height_cm=29.7, top_cm=2.5, bottom_cm=2.5,
                  left_cm=2.5, right_cm=2.5, header_cm=0.5, footer_cm=1.0),
    fonts=FontSpec(latin="Times New Roman", cjk="宋体", sans="黑体", kai="楷体",
                   mono="Consolas", size_pt=12, line_pt=18,
                   first_indent_chars=0),
    header=HeaderSpec(footer="技术（信息）试题第 {PAGE} 页（共 {NUMPAGES} 页）",
                      footer_font="cjk", footer_size_pt=9),
    styles=STYLES,
    primary_color=None,
)

TEMPLATES = [
    TemplateSpec(key="technology_paper", file="technology/technology_paper.docx",
                 title="技术试题（信息 + 通用）"),
    TemplateSpec(key="technology_answer", file="technology/technology_answer.docx",
                 title="技术试题解析版", answer_mode=True,
                 footer="技术（信息）答案第 {PAGE} 页（共 {NUMPAGES} 页）"),
]

CONVERSION = {
    "titles": {
        "\\examtitle": ("卷头标题", "卷头副标题"),
        "\\answertitle": ("卷头标题", "卷头副标题"),
    },
    "center_style": "卷头标题",
    "section_style": "题型标题",
    "headings": {
        "\\parthead": "部分标题",
        "\\sectionhead": "题型标题",
        "\\material": "材料",
        "\\subq": "子问题",
    },
    "question": {"cmd": "\\question", "style": "题目", "numbered": True},
    "spans": {
        "\\blank": {"style": "填空线", "kind": "blank"},
        "\\tri": {"kind": "circled"},
        "\\zd": {"style": "着重号", "kind": "wrap"},
        "\\wave": {"style": "波浪线", "kind": "wrap"},
        "\\uline": {"style": "下划线", "kind": "wrap"},
    },
    "block_answers": {
        "\\ans": {"kind": "blankanswer", "style": "答案行"},
        "\\analysis": {"style": "解析"},
        "\\scorenote": {"style": "评分说明"},
    },
    "lists": {"enumerate": "ol", "itemize": "ul"},
    "grid_envs": {
        "tasks": {"label": "A", "default_cols": 4,
                  "cell_style": "选项", "indent_cm": 0.85},
    },
    "env_styles": {
        "materialtext": "材料正文",
        "code": {"style": "代码块", "code": True},
    },
    "image_base_width_cm": 15.0,
    "rule_style": "说明",
    "table_cell_style": "表格文字",
}


# --------------------------------------------------------------------------
# 示例正文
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


def _code(doc, lines: list[str]) -> None:
    for line in lines:
        p = doc.add_paragraph(style="代码块")
        docxutil.add_run(p, line, latin=PROFILE.fonts.mono,
                         cjk=PROFILE.fonts.cjk, size_pt=9.5)


def build_sample(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    if spec.answer_mode:
        _build_answer(doc)
    else:
        _build_paper(doc)


def _build_paper(doc) -> None:
    _add(doc, "卷头标题", "金华十校 2025-2026 学年第二学期期末质量检测")
    _add(doc, "卷头副标题", "技术试题")
    _add(doc, "部分标题", "第一部分　信息技术（共 50 分）")
    _add(doc, "题型标题",
         "一、选择题（本大题共 12 小题，每小题 2 分，共 24 分。在每小题给出的四个选项中，"
         "只有一个符合题目要求）")
    _add(doc, "材料", "阅读下列材料，回答第 1 至 2 题：")
    _add(doc, "材料正文",
         "某地果园目前采用无人机来帮助果农更好地管理果树，无人机可以巡查果园，"
         "并拍摄果树分布、果树长势等信息来分析果园情况，还可以辅助果农完成果树的施肥、灌溉等工作。")
    _add(doc, "题目", "1．下列关于无人机采集的数据说法，正确的是（　　）")
    _options(doc, 1, ["采集的图片用 bmp 格式比 jpg 格式更能减轻数据传输压力",
                      "图片中果树植被复杂程度越高，单张图片所占空间越大",
                      "采集的数据结合往年数据，能更好地分析果树的长势好坏",
                      "无人机采集的图像数据是结构化数据"])
    _add(doc, "题目", "2．某算法的部分流程图如图所示，若输入 n 的值为 118，则输出 t 的值是（　　）")
    _options(doc, 4, ["2", "3", "4", "5"])
    _add(doc, "题目", "3．有如下 Python 程序段，执行后 ans 的值为（　　）")
    _code(doc, ["ans, num = 0, 0",
                "for x in s:",
                "    if \"0\" <= x <= \"9\":",
                "        num += 1",
                "    else:",
                "        ans = max(ans, num)",
                "        num = 0"])
    _options(doc, 4, ["1", "2", "3", "4"])
    _add(doc, "题型标题",
         "二、非选择题（本大题共 3 小题，其中第 13 小题 10 分，第 14 小题 7 分，"
         "第 15 小题 9 分，共 26 分）")
    _add(doc, "题目", "13．某矿区在卸料区搭建粉尘与能耗监测系统，请回答下列问题：")
    _add(doc, "子问题", "（1）该系统的网络应用软件实现架构属于＿＿＿（单选，填字母：A. B/S 架构　B. C/S 架构）")
    _add(doc, "子问题", "（2）下列功能更适合在智能终端程序中实现的是 ▲。（单选，填字母）")
    _options(doc, 1, ["响应浏览器访问历史数据的请求",
                      "采集粉尘传感器与功率传感器的数据",
                      "根据数据库中的历史数据生成统计报表"])
    _add(doc, "部分标题", "第二部分　通用技术（共 50 分）")
    _add(doc, "题型标题",
         "一、选择题（本大题共 12 小题，每小题 2 分，共 24 分。每小题列出的四个备选项中"
         "只有一个是符合题目要求的）")
    _add(doc, "材料", "如图所示为某公司研发的载人变形机甲，请根据题图与描述完成 16-17 题。")
    _add(doc, "题目", "16．下列关于载人变形机甲的分析中，不恰当的是（　　）")
    _options(doc, 1, ["可在双足与四足形态中切换以适应不同地形，体现了技术的目的性",
                      "通过精密机床将高强度的金属材料加工成机身主体，体现了技术的实践性",
                      "研发双足直立行走时，平衡技术取得了重大突破，体现了技术的专利性",
                      "融合了材料科学、精密伺服驱动、动态平衡控制等多学科知识，体现了技术的综合性"])
    _add(doc, "题型标题",
         "二、非选择题（本大题共 3 小题，其中第 28 题 8 分，第 29 题 10 分，"
         "第 30 题 8 分，共 26 分）")
    _add(doc, "题目", "28．小明设计一款高度可升降、安全稳固的篮球架，请完成以下任务：")
    _add(doc, "子问题", "（1）下列说法不恰当的是＿＿＿（单选）；")
    _options(doc, 1, ["篮筐高度可在 1.8 m～3.05 m 之间实现无级调节",
                      "为提高篮球架的稳定性，可缩短横杆的长度",
                      "底座上可注水或注沙，使用时增加配重以提高稳定性",
                      "为防止儿童误操作，升降调节机构应设置锁定装置"])


def _build_answer(doc) -> None:
    _add(doc, "卷头标题", "金华十校 2025-2026 学年第二学期期末调研考试")
    _add(doc, "卷头副标题", "技术试题解析版")
    _add(doc, "部分标题", "第一部分　信息技术（共 50 分）")
    _add(doc, "题型标题", "一、选择题（本大题共 12 小题，每小题 2 分，共 24 分）")
    _add(doc, "答案行", "1．C")
    _add(doc, "解析",
         "解析：选项 A，bmp 是无压缩格式，文件更大，加重传输压力；选项 B，图片文件大小主要取决于"
         "像素个数、编码位数与压缩率，与植被复杂程度无直接关系；选项 C，结合历史数据对比分析，"
         "能更好判断长势趋势，正确；选项 D，图像数据是非结构化数据。")
    _add(doc, "答案行", "2．C")
    _add(doc, "解析",
         "解析：选项 A，单点存储无容灾能力；选项 B，原始数据不加密存在泄露风险；"
         "选项 C，定期备份是数据安全的基本措施，正确；选项 D，公开平台暴露数据，不利于安全。")
    _add(doc, "题型标题",
         "二、非选择题（本大题共 3 小题，其中第 13 小题 10 分，第 14 小题 7 分，"
         "第 15 小题 9 分，共 26 分）")
    _add(doc, "答案行", "13．（1）A　（2）B")
    _add(doc, "解析",
         "解析：（1）通过浏览器访问，无需安装客户端，属于 B/S 架构。"
         "（2）采集传感器数据由智能终端完成，响应浏览器请求、生成统计报表由服务器完成。")
    _add(doc, "评分说明", "（1）2 分；（2）2 分。")
    _code(doc, ['df2 = df1[df1["粉尘浓度"] > 8.0]',
                'df3 = df3.sort_values("次数", ascending=False)',
                "plt.plot(df5.index, df5.values)"])
    _add(doc, "评分说明", "每空 1 分，共 3 分。")
    _add(doc, "部分标题", "第二部分　通用技术（共 50 分）")
    _add(doc, "题型标题", "一、选择题（本大题共 12 小题，每小题 2 分，共 24 分）")
    _add(doc, "答案行", "16．C")
    _add(doc, "解析", "解析：平衡技术的突破体现技术的创新性，而非专利性，故选 C。")
    _add(doc, "答案行", "17．C")
    _add(doc, "解析", "解析：加工压杆需先划线，锯割、锉削成形后再钻孔，故选 C。")
