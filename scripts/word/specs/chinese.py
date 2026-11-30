"""specs/chinese.py — 语文学科版式规格、Word 模板与 LaTeX 命令映射。

数据来源：templates/chinese/ywexam.sty、scripts/render/render_chinese.py 的 IR、
templates/manifest.json 的 chinese 条目。
"""

from __future__ import annotations

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Cm, Pt

from .. import docxutil
from ..spec import (FontSpec, HeaderSpec, PageSpec, StyleDef, SubjectProfile,
                    TemplateSpec)

GRAY = (0x59, 0x59, 0x59)

STYLES = {
    "卷头标题": StyleDef(font="kai", size_pt=18, bold=True, align="center",
                    line_pt=24, space_before_pt=11, space_after_pt=4),
    "卷头副标题": StyleDef(font="sans", size_pt=18, bold=True, align="center",
                     line_pt=24),
    "答案卷头标题": StyleDef(size_pt=18, bold=True, align="center", line_pt=24,
                      space_before_pt=11, space_after_pt=4),
    "答案卷头副标题": StyleDef(size_pt=18, bold=True, align="center", line_pt=24),
    "卷首说明": StyleDef(font="kai", size_pt=12, line_pt=18, space_after_pt=7),
    "大题标题": StyleDef(font="sans", size_pt=12, bold=True, line_pt=18,
                    space_before_pt=6, space_after_pt=2, keep_with_next=True),
    "小题标题": StyleDef(font="sans", size_pt=12, bold=True, line_pt=18,
                    space_before_pt=4, keep_with_next=True),
    "材料标签": StyleDef(font="sans", size_pt=12, line_pt=18, space_before_pt=2),
    "材料正文": StyleDef(font="kai", size_pt=12, line_pt=18, first_indent_chars=2),
    "居中行": StyleDef(size_pt=12, align="center", line_pt=18),
    "诗歌": StyleDef(font="kai", size_pt=12, align="center", line_pt=18),
    "题目": StyleDef(size_pt=12, line_pt=18, space_before_pt=2),
    "选项": StyleDef(size_pt=12, line_pt=18),
    "答案行": StyleDef(size_pt=12, line_pt=18),
    "答案子项": StyleDef(size_pt=12, line_pt=18, left_indent_cm=1.0),
    "评分说明": StyleDef(size_pt=9, color=GRAY, line_pt=13),
    "译文标签": StyleDef(font="sans", size_pt=12, bold=True, line_pt=18),
    "译文": StyleDef(font="kai", size_pt=12, line_pt=18, first_indent_chars=2),
    "说明": StyleDef(size_pt=9, color=GRAY, line_pt=12),
    "表格文字": StyleDef(size_pt=10.5, line_pt=15),
    "填空线": StyleDef(kind="char", underline="single"),
    "着重号": StyleDef(kind="char", emphasis_dot=True),
    "波浪线": StyleDef(kind="char", underline="wave"),
    "下划线": StyleDef(kind="char", underline="single"),
}

PROFILE = SubjectProfile(
    key="chinese",
    page=PageSpec(width_cm=21.0, height_cm=29.7, top_cm=2.54, bottom_cm=2.54,
                  left_cm=1.905, right_cm=1.905, header_cm=0.4, footer_cm=1.1),
    fonts=FontSpec(latin="Times New Roman", cjk="宋体", sans="黑体", kai="楷体",
                   size_pt=12, line_pt=18, first_indent_chars=2),
    header=HeaderSpec(footer="语文试题　第 {PAGE} 页（共 {NUMPAGES} 页）",
                      footer_font="cjk", footer_size_pt=10.5),
    styles=STYLES,
    primary_color=None,
)

TEMPLATES = [
    TemplateSpec(key="chinese_paper", file="chinese/chinese_paper.docx",
                 title="高考语文试卷"),
    TemplateSpec(key="chinese_answer", file="chinese/chinese_answer.docx",
                 title="高考语文参考答案", answer_mode=True),
]

CONVERSION = {
    # \examtitle{考试名}{卷别}：楷体标题 + 黑体卷别
    # \answertitle{考试名}{副标题}：两行均为宋体加粗
    "titles": {
        "\\examtitle": ("卷头标题", "卷头副标题"),
        "\\answertitle": ("答案卷头标题", "答案卷头副标题"),
    },
    "center_style": "卷头标题",
    "section_style": "大题标题",
    "headings": {
        "\\sechead": "大题标题",
        "\\subsechead": "小题标题",
        "\\material": "材料标签",
        "\\translabel": "译文标签",
        "\\examnote": "卷首说明",
        "\\duanju": "居中行",
    },
    "question": {"cmd": "\\question", "style": "题目", "numbered": True},
    "spans": {
        "\\blank": {"style": "填空线", "kind": "blank"},
        "\\xq": {"kind": "circled"},
        "\\zd": {"style": "着重号", "kind": "wrap"},
        "\\wave": {"style": "波浪线", "kind": "wrap"},
        "\\uline": {"style": "下划线", "kind": "wrap"},
    },
    "block_answers": {
        "\\ans": {"kind": "blankanswer", "style": "答案行"},
        "\\subans": {"kind": "subans", "style": "答案子项"},
        "\\scorenote": {"style": "评分说明"},
    },
    "lists": {
        "choices": {"kind": "alpha", "style": "选项"},
        "enumerate": "ol",
        "itemize": "ul",
    },
    "grid_envs": {
        "choicesinline": {"label": "A", "default_cols": 4,
                          "cell_style": "选项", "indent_cm": 0.85},
    },
    "env_styles": {
        "materialtext": "材料正文",
        "poem": "诗歌",
        "translation": "译文",
    },
    "image_base_width_cm": 17.0,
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


def _blank_line(doc, prefix: str = "", suffix: str = "") -> None:
    p = _add(doc, "题目", prefix)
    run = docxutil.add_run(p, "　　　　", latin=PROFILE.fonts.latin,
                           cjk=PROFILE.fonts.cjk)
    docxutil.set_underline(run)
    if suffix:
        docxutil.add_run(p, suffix, latin=PROFILE.fonts.latin,
                         cjk=PROFILE.fonts.cjk)


def _rule(doc) -> None:
    p = doc.add_paragraph()
    docxutil.set_paragraph_border_bottom(p, sz_eighth_pt=8, space_pt=2)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)


def build_sample(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    if spec.answer_mode:
        _build_answer(doc)
    else:
        _build_paper(doc)


def _build_paper(doc) -> None:
    _add(doc, "卷头标题", "202X年普通高等学校招生全国统一考试")
    _add(doc, "卷头副标题", "语　文")
    for line in ("1．答卷前，考生务必将自己的姓名、准考证号填写在答题卡上。",
                 "2．回答选择题时，选出每小题答案后，用铅笔把答题卡上对应题目的答案标号涂黑。",
                 "3．考试结束后，将本试卷和答题卡一并交回。"):
        _add(doc, "卷首说明", line)
    _rule(doc)
    _add(doc, "大题标题", "一、现代文阅读（35分）")
    _add(doc, "小题标题", "（一）现代文阅读Ⅰ（本题共5小题，17分）")
    _add(doc, "材料标签", "材料一：")
    _add(doc, "材料正文",
         "二十四节气是上古农耕文明的产物，它在我国传统农耕文化中占有极其重要的位置。"
         "节气之名，记录了先民对自然节律的观察与总结，也承载着顺应天时、不违农时的生活智慧。")
    _add(doc, "题目", "1．下列对材料相关内容的理解和分析，不正确的一项是")
    _options(doc, 4, ["节气源于上古农耕文明", "节气体系在汉代完全定型",
                      "节气与农事活动密切相关", "节气文化具有世界影响"])
    _add(doc, "小题标题", "（二）古代诗歌阅读（本题共2小题，9分）")
    _add(doc, "诗歌", "春江潮水连海平，海上明月共潮生。")
    _add(doc, "诗歌", "滟滟随波千万里，何处春江无月明！")
    _add(doc, "题目", "2．下列对这首诗的理解和赏析，不正确的一项是")
    _add(doc, "题目", "3．名篇名句默写：")
    _blank_line(doc, "（1）《劝学》中强调学习要持之以恒的句子是“",
                "，金石可镂”。")
    _blank_line(doc, "（2）苏轼《赤壁赋》中描写月出之景的句子是“",
                "，水光接天”。")
    _add(doc, "大题标题", "二、语言文字运用（20分）")
    _add(doc, "题目", "4．文中画波浪线的句子有语病，请加以修改。")
    _add(doc, "说明", "参考答案见《高考语文参考答案》模板。")


def _build_answer(doc) -> None:
    _add(doc, "答案卷头标题", "202X年普通高等学校招生全国统一考试")
    _add(doc, "答案卷头副标题", "语文参考答案")
    _rule(doc)
    _add(doc, "大题标题", "一、现代文阅读（35分）")
    _add(doc, "答案行", "1．B")
    _add(doc, "答案子项", "【解析】A 项“源于上古农耕文明”与材料一第一段一致；"
                      "B 项“汉代完全定型”无中生有，材料只说节气体系在汉代趋于完善。")
    _add(doc, "评分说明", "答对得 3 分，多选、错选不得分。")
    _add(doc, "答案行", "2．D")
    _add(doc, "答案子项", "【解析】“滟滟”写月光随波荡漾，并非写江水的颜色。")
    _add(doc, "答案行", "3．（1）锲而不舍　（2）月出于东山之上")
    _add(doc, "评分说明", "每空 1 分，有错别字该空不得分。")
    _add(doc, "大题标题", "二、语言文字运用（20分）")
    _add(doc, "答案行", "4．将“通过”或“使”删去其一，使句子成分完整。")
    _add(doc, "答案子项", "【解析】原句“通过……使……”造成主语残缺。")
