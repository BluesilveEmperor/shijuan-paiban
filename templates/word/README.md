# templates/word — Word 模板（由 LaTeX 模板反向制作）

由 `scripts/word/build_templates.py` 生成，**不要手改**；改版式请改
`scripts/word/specs/<subject>.py` 后重新生成。

## 语文（`chinese/`）

| Word 模板 | 对应 LaTeX | 版式要点 |
|---|---|---|
| `chinese_paper.docx` / `.dotx` | `templates/chinese/ywexam.sty`（`\examtitle`） | A4，左右 1.905cm、上下 2.54cm；正文 12pt（Times New Roman + 宋体），行距 1.5；页脚「语文试题　第 N 页（共 M 页）」 |
| `chinese_answer.docx` / `.dotx` | `ywexam.sty`（`\answertitle`） | 同版式；卷头两行宋体加粗；含答案行/答案子项/评分说明示例 |
| `chinese/reference.docx` | — | pandoc 转换母版（样式/字体/页边距/页脚） |

样式对应：

| 样式名 | 用途 |
|---|---|
| `卷头标题` / `卷头副标题` | `\examtitle` 考试名（楷体 18pt 粗）/ 卷别（黑体 18pt 粗） |
| `答案卷头标题` / `答案卷头副标题` | `\answertitle` 两行宋体 18pt 粗 |
| `卷首说明` | `\examnote`（楷体） |
| `大题标题` / `小题标题` | `\sechead` / `\subsechead`（黑体加粗） |
| `材料标签` / `材料正文` | `\material` / `materialtext` 环境（黑体 / 楷体） |
| `居中行` / `诗歌` / `译文` / `译文标签` | `\duanju`、`poem`、`translation`、`\translabel` |
| `题目` / `选项` | `\question`、`choices`/`choicesinline` |
| `答案行` / `答案子项` / `评分说明` | `\ans` / `\subans` / `\scorenote` |
| `说明` / `表格文字` | 小字说明 / 表格单元格 |
| `填空线` / `着重号` / `波浪线` / `下划线` | `\blank` / `\zd` / `\wave` / `\uline` |

## 字体要求

- 西文 Times New Roman，中文 宋体 / 黑体 / 楷体
- 公式字体为 Word 自带 Cambria Math（OMML）
- Linux/macOS 请安装 Noto Serif CJK SC / Source Han Serif SC；缺失时 Word 会回退

## 使用方式

- `.dotx`：双击新建，版式与页脚域已就绪。
- `.docx`：直接编辑；示例内容可整段删除。
- 批量生成 Word 成品：`python scripts/word/tex2docx.py <语文卷.tex> -o out/`。
- 修改版式后重新生成并跑结构断言：

```bash
python scripts/word/build_templates.py --subject chinese
python scripts/word/verify_docx.py --all
```

像素级版式（字距、行距、表格对齐）需在 Word / WPS 中目视验收。
