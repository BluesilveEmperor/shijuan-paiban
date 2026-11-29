# templates/word — Word 模板（由 LaTeX 模板反向制作）

由 `scripts/word/build_templates.py` 生成，**不要手改**；改版式请改
`scripts/word/specs/<subject>.py` 后重新生成。

## 英语（`english/`）

| Word 模板 | 对应 LaTeX | 版式要点 |
|---|---|---|
| `paper_student.docx` / `.dotx` | `英语试卷.cls`（默认） | A4，上下 2.54cm、左右 1.905cm；正文 10.5pt（Times New Roman + 宋体），行距 15.6pt；页脚「英语试题 第 N 页（共 M 页）」 |
| `paper_answers.docx` / `.dotx` | `\documentclass[answers]{英语试卷}` | 行距 23.7pt；页脚「英语参考答案」；含答案行/评分要点示例 |
| `answer_sheet_barcode.docx` / `.dotx` | `英语答题卡A4条形码版.tex` | A4，四周 0.6cm；主色 RGB(255,50,165)；考生号 10 格 + 条形码粘贴区 |
| `answer_sheet_id.docx` / `.dotx` | `英语答题卡A4考生号版.tex` | 同上，抬头为「试室号/座位号」+ 10×10 考生号填涂格 |
| `reference.docx` | — | pandoc 转换母版（样式/字体/页边距/页脚） |

样式对应：

| 样式名 | 用途 |
|---|---|
| `卷头标题` / `卷头科目` | 卷头考试名（16pt 粗）/ 学科（18pt 黑体，1.4em 字距） |
| `题型标题` / `小标题` / `文章标签` | `\parttitle` / `\sectitle` / `\passagelabel` |
| `题目` / `选项` / `完形行` | `\question` / `choices` / `\cz` |
| `写作开篇` / `写作行` | `\writingpara` / `\writinglines`（表格横线） |
| `答案行` | `\answerline`（答案模式 23.7pt） |
| `填空线` / `着重号` / `波浪线` / `下划线` / `答案标签` | 行内字符样式 |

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
python scripts/word/build_templates.py --subject english
python scripts/word/verify_docx.py --all
```

像素级版式（字距、行距、表格对齐）需在 Word / WPS 中目视验收。
