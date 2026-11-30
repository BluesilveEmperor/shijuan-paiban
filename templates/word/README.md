# templates/word — Word 模板（由 LaTeX 模板反向制作）

由 `scripts/word/build_templates.py` 生成，**不要手改**；改版式请改
`scripts/word/specs/<subject>.py` 后重新生成。

## 技术（`technology/`）

| Word 模板 | 对应 LaTeX | 版式要点 |
|---|---|---|
| `technology_paper.docx` / `.dotx` | `technology/technology_paper.tex` | A4，四周 2.5cm；正文 12pt（Times New Roman + 宋体），行距 1.5；页脚「技术（信息）试题第 N 页（共 M 页）」 |
| `technology_answer.docx` / `.dotx` | `technology/technology_answer.tex` | 同版式；页脚「技术（信息）答案」；含答案行/解析/评分说明示例 |
| `technology/reference.docx` | — | pandoc 转换母版（样式/字体/页边距/页脚） |

样式对应：

| 样式名 | 用途 |
|---|---|
| `卷头标题` / `卷头副标题` | `\examtitle` / `\answertitle`（考试名 16pt 粗 / 卷名 22pt 粗，黑体） |
| `部分标题` | `\parthead{第一部分}{信息技术}{共 50 分}`（14pt 黑体粗） |
| `题型标题` | `\sectionhead{一、选择题…}`（12pt 黑体粗） |
| `材料` / `材料正文` | `\material` / `materialtext`（正文缩进两字） |
| `题目` / `子问题` | `\question{题号}{题干}` / `\subq{（1）…}` |
| `选项` | `tasks` 环境（1 列纵排或 4 列横排） |
| `代码块` | `code` 环境（Consolas 9.5pt，缩进保留） |
| `答案行` / `解析` / `评分说明` | `\ans` / `\analysis` / `\scorenote` |
| `说明` / `表格文字` | 小字说明 / 表格单元格 |
| `填空线` / `着重号` / `波浪线` / `下划线` | `\blank` / `\zd` / `\wave` / `\uline` |

## 字体要求

- 西文 Times New Roman，代码 Consolas，中文 宋体 / 黑体 / 楷体
- 公式字体为 Word 自带 Cambria Math（OMML）
- Linux/macOS 请安装 Noto Serif CJK SC / Source Han Serif SC；缺失时 Word 会回退

## 使用方式

- `.dotx`：双击新建，版式与页脚域已就绪。
- `.docx`：直接编辑；示例内容可整段删除。
- 批量生成 Word 成品：`python scripts/word/tex2docx.py <技术卷.tex> -o out/`。
- 修改版式后重新生成并跑结构断言：

```bash
python scripts/word/build_templates.py --subject technology
python scripts/word/verify_docx.py --all
```

像素级版式（字距、行距、表格对齐）需在 Word / WPS 中目视验收。
