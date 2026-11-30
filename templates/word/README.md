# templates/word — Word 模板（由 LaTeX 模板反向制作）

由 `scripts/word/build_templates.py` 生成，**不要手改**；改版式请改
`scripts/word/specs/<subject>.py` 后重新生成。

## 数学（`math/` + 共用 `common/`）

| Word 模板 | 对应 LaTeX | 版式要点 |
|---|---|---|
| `math/gaokao_paper.docx` / `.dotx` | `gaokao-template.tex` | A4，四边 2.5cm；正文 12pt；页脚「数学试题第 N 页（共 M 页）」 |
| `math/gaokao_answer.docx` / `.dotx` | `gaokao-answer-template.tex` | 同版式；页眉居中「参考答案」+ 细线；含答案/解析/详解标签示例 |
| `math/zhuanti.docx` / `.dotx` | `zhuanti_*.tex`（单版本） | 专题卷：分层考点 + 基础巩固 |
| `math/zhoukan.docx` / `.dotx` | `zhoukan_*.tex`（单版本） | 周练卷：单选/多选/填空/解答 + 作答留白 |
| `math/cuoti.docx` / `.dotx` | `cuoti_*.tex`（单版本） | 错题订正：页边距 1.5cm，错因/解法/变式同卷 |
| `common/answer_sheet_a4_19\|22\|23.docx` / `.dotx` | `answersheet.sty` | 答题卡三套预设（新高考19题/模拟考22题/全国卷23题） |
| `math/reference.docx` | — | pandoc 转换母版（样式/字体/页边距/页脚） |

学生版 / 教师版 / 每题一页已合并废止，每卷型只出一个版本。

样式对应：

| 样式名 | 用途 |
|---|---|
| `卷头标题` / `卷头副标题` | 卷头考试名 / 副标题（新高考Ⅰ卷等） |
| `注意事项` | 卷头注意事项条目 |
| `题型标题` | `\noindent\textbf{一、选择题…}` 题型标题 |
| `题目` / `选项` | 题干 / 选项单元格 |
| `解答留白` / `答案行` | `solution` 环境（学生版留白 / 答案版正文） |
| `答案标签` / `解析标签` / `详解标签` / `易错标签` / `评分标签` / `总结标签` | `\daan` / `\jieti` / `\xijie` / `\cuowu` / `\pingfen` / `\zongjie` |
| `说明` / `表格文字` | 小字说明 / 表格单元格 |
| `填空线` / `着重号` / `波浪线` / `下划线` | 行内字符样式 |

## 字体要求

- 西文 Times New Roman，中文 宋体 / 黑体 / 楷体
- 公式字体为 Word 自带 Cambria Math（OMML）
- Linux/macOS 请安装 Noto Serif CJK SC / Source Han Serif SC；缺失时 Word 会回退

## 使用方式

- `.dotx`：双击新建，版式与页脚域已就绪。
- `.docx`：直接编辑；示例内容可整段删除。
- 批量生成 Word 成品：`python scripts/word/tex2docx.py <试卷.tex> -o out/`。
- 修改版式后重新生成并跑结构断言：

```bash
python scripts/word/build_templates.py --subject math
python scripts/word/verify_docx.py --all
```

像素级版式（字距、行距、表格对齐）需在 Word / WPS 中目视验收。
