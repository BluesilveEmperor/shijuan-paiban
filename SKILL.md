---
name: shijuan-paiban-english
description: >-
  把英语试卷文件（DOCX / PDF / 已排好的 .tex）转排为 LaTeX 并编译成 PDF，可同时生成 A4 答题卡
  （条形码版 / 考生号版）与 Word 模板/成品。DOCX 走 pandoc + extract_docx.py，
  PDF 走 MinerU OCR → md2english（块流 IR）→ render_english。
  当用户说「排版这套英语卷」「把这份英语 docx/pdf 转成 tex」「生成英语答题卡」
  「把英语卷转成 Word」「用英语试卷.cls 重新排版」时使用。本分支只处理英语。
compatibility:
  require_tools:
    - Bash
    - Read
    - Write
    - Edit
---

# 英语试卷 → LaTeX 自动排版

## 工作流概览

```mermaid
flowchart TD
    A[用户提供文件路径] --> B{文件类型?}
    B -- DOCX --> C[pandoc 提取文本]
    C --> C1{有文字层?}
    C1 -- 是 --> F[extract_docx.py 解包取图 / WMF→PNG]
    C1 -- 扫描件 --> C2[解包页面图 + MinerU OCR]
    B -- PDF --> D[MinerU 提取 Markdown + 图片]
    B -- TEX --> T[已有成品 .tex]
    F --> H[读模板 → 写 english.json 或直接写 tex]
    C2 --> H
    D --> H
    H --> I[render_english.py 渲染]
    I --> J[xelatex ×2 编译]
    T --> J
    J --> K[验证：页数/页脚/越界/题号连续性]
    K --> L{需要答题卡?}
    L -- 是 --> M[编译答题卡 条形码版/考生号版]
    L -- Word --> N[tex2docx.py 生成 docx]
```

## 一句话原则

**内容归内容，版式归模板。** 你只产出内容（`english.json` 或正文 `\question`/`choices` 序列），
编号、列数、卷头、页脚、写作行全部交给 `英语试卷.cls/.sty` 与渲染器。

## ⛔ 硬约束：技能安装目录只读（`ACCESS-001`）

- 不要在仓库里生成 `__pycache__`：脚本已设 `sys.dont_write_bytecode = True`。
- 中间产物（`.aux/.log/.out`、`_build/`）只写在试卷工作目录。
- 不要改动 `templates/english/` 下的 `.cls/.sty`——它们是 52 套样本的编译基准，
  改版式需同步改样本并重跑回归。

## 临时脚本目录（`ACCESS-002`）

每卷一次性的提取/转换脚本放 `<试卷目录>/temp_scripts/` 并从该目录运行，
不要散落在试卷根目录；收尾时可重命名为 `.temp_scripts/`（Windows 同时设隐藏属性）。

## 关键约定：图片目录命名

`Images-<文件名去扩展名>`：

- `2603英语卷-杭州二模.docx` → `Images-2603英语卷-杭州二模/`
- 答案文档同理：`2603英语卷-杭州二模-答案.docx` → `Images-2603英语卷-杭州二模-答案/`

`extract_docx.py` 不传 `--images-dir` 时即用该默认值。

## 标准产物集

```
<卷名>.tex / .pdf                试卷（唯一版本）
英语答题卡（A4）-<考试名>.tex/.pdf   可选
Images-<卷名>/                    图片目录（无图可缺省）
build.py                         编译脚本（从 scripts/build/ 复制）
```

答案文档（文件名含「答案」）只出 `<卷名>.tex/.pdf` + `Images-<卷名>/` + `build.py`，不生成答题卡。

## 使用前环境检查（必须首先执行）

```bash
xelatex --version                      # 1. XeLaTeX
pandoc --version                       # 2. pandoc ≥ 2.11
python --version                       # 3. Python ≥ 3.9
python -c "import PIL; print(PIL.__version__)"          # 4. Pillow（DOCX）
python -c "import mineru; print('ok')"                  # 5. MinerU（PDF）
python -c "import yaml,os;print(os.path.expanduser('~/.mineru/config.yaml'))"  # 6. MinerU 配置
python -c "import docx, fitz; print('word ok')"         # 7. Word 模板/转换
```

MinerU 配置：`echo "token: '你的API密钥'" > ~/.mineru/config.yaml`。
缺依赖时明确告知用户并提供安装命令，不要静默降级。

## 标准工作流

### 步骤 1：读取输入 → 看结构

```bash
# DOCX：文本结构
pandoc "试卷.docx" -t markdown --wrap=none --track-changes=all
# PDF：MinerU OCR（约 35-45 秒/份）
python scripts/extract/pdf_extract.py "试卷.pdf" --outdir english-output/
```

判断要点：题号分段（1–35 `\question`；36–40 七选五 `\blanknum`；41–55 完形 `\cz`；
56–65 语法填空 `\blanknum`；写作 66/67 不编号）、听力是否有无题号例题、七选五空位在文内。

### 步骤 2：提取图片

```bash
python scripts/extract/extract_docx.py "试卷.docx"            # 默认 Images-<文件名>/
python scripts/extract/extract_docx.py "试卷.docx" --images-dir Images-某考试
```

PNG 直接复制；WMF/EMF 自动转 600 DPI PNG（Pillow）。

### 步骤 3：读模板 → 知能力

读 `templates/english/英语试卷.cls`、`英语试卷.sty` 与 `templates/manifest.json` 的
`english` 条目，只使用清单内命令/环境，不要自造宏。

### 步骤 4：生成 LaTeX

两条路线，优先 IR：

```bash
# A. OCR Markdown → IR → tex（推荐，确定性）
python scripts/render/md2english.py 试题.md -o english.json
python scripts/render/render_english.py english.json -o 英语卷-某考试.tex --copy-sty

# B. 直接写正文（结构简单时）
#    \examtitle → \parttitle → \sectitle → \question → choices/cloze → \writinglines
```

答案卷：

```bash
python scripts/render/md2english_answer.py 答案.md -o daan.english.json
python scripts/render/render_english.py daan.english.json -o 英语答案-某考试.tex --copy-sty
```

渲染后立即自检：题号连续性、每道 `\question` 后必有选项、填空号 36–65 无重号、
`\begin`/`\end` 配对。

### 步骤 5：编译 → 验证

```bash
cd <试卷目录>
python build.py                # 连编 2 遍；! 错误与 Overfull \hbox 会列出
```

验收：PDF 页数合理、页脚「英语试题 第 N 页（共 M 页）」正确、无 Overfull、
图片未越界、选项 3/2/1 列符合题型、写作横线行数正确。

### 步骤 6：答题卡（可选）

复制对应驱动文档到试卷目录后编译（需 `英语答题卡.sty` 同目录）：

```bash
cp templates/english/answer-sheet/英语答题卡.sty .
cp "templates/english/answer-sheet/全国卷英语A4答题卡条形码版/英语答题卡A4条形码版.tex" .
xelatex 英语答题卡A4条形码版.tex && xelatex 英语答题卡A4条形码版.tex
```

版面两页：第 1 面页眉 → 选择题 → 语法填空 → 应用文起头（`wafront` 行，默认 3），
第 2 面应用文续（完整矩形框、不印标题）→ 读后续写（`wb` 是上限，按可用高度自动收缩）。
写作横线行距 0.65cm；应用文标题在第 1 面黑框外上方；给定首句印在横线上，横线在句后继续。
各框位置由组距自动推算，紧凑度改 `\eng@profile` 里的 `\eng@rowSep`/`\eng@groupGap`/
`\eng@blankRow`/`\eng@secGap`，详见 `docs/english-branch.md`。

### 步骤 7：转 Word（可选）

```bash
python scripts/word/tex2docx.py 英语卷-某考试.tex -o out/
```

产物：`out/英语卷-某考试.docx`。公式为 Word 原生 OMML（可编辑），
TikZ / PDF 图按 600 DPI PNG 插入并保持物理尺寸。

### 步骤 8：清理

删除中间产物，保留 `.tex/.pdf/Images-*/build.py`；临时脚本移入 `.temp_scripts/`。

## 常用参数

| 脚本 | 参数 | 用途 |
|---|---|---|
| `extract_docx.py` | `--images-dir`、`--no-pandoc` | 解包取图 / 跳过 pandoc |
| `pdf_extract.py` | `--outdir`、`--model` | MinerU OCR |
| `md2english.py` | `-o`、`--schema` | OCR Markdown → IR |
| `md2english_answer.py` | `-o`、`--no-scripts` | 答案 OCR → 答案 IR |
| `render_english.py` | `-o`、`--copy-sty`、`--compare-with`、`--schema` | IR → LaTeX |
| `tex2english.py` | `-o` | 成品 tex → IR（往返基准） |
| `build.py` | `--times N`、`--keep-build`、`--no-bar` | 连编 N 遍 |
| `build_templates.py` | `--subject english`、`--force` | 生成 Word 模板 |
| `tex2docx.py` | `-o`、`--dpi 600`、`--reference` | LaTeX → docx |
| `verify_docx.py` | `--all` | Word 模板结构断言 |
| `batch_english.py` | `--only`、`--kind`、`--limit`、`--dry-run`、`--output-dir` | 批量流水线 |

## 常见失败模式

1. **页脚「共 ? 页」**：只编了一遍。必须 xelatex ×2。
2. **填空题号被当成正文**：OCR 裸数字需在 section 上下文内才补 `\blanknum`，见 `docs/english-corpus-findings.md` EC-018。
3. **完形选项串行**：`\cz{41}{A}{B}{C}{D}` 一行一题，禁止拆成 `choices`。
4. **七选五断号 36–40**：题号埋在短文里、卷面无编号，属正常，不要自动补题。
5. **表格式内容**：走 `raw` 块原样保留，不要试图拆成列表。
6. **Word 公式变图片**：检查 pandoc ≥2.11 且 `-f markdown+tex_math_dollars`；OMML 由 pandoc 生成。
7. **Word 图片模糊/拉伸**：确认 `tikz.py` 输出的 `FigureInfo` 宽高被 postprocess 应用；不要手动拉宽。

## 参考文档

- `docs/english-branch.md`：模板速查、IR 结构、批量流水线
- `docs/english-corpus-findings.md`：52 套样本规律与 EC 规则
- `docs/troubleshooting.md`：编译/图片/环境排障
- `docs/maintenance.md`：题库维护
- `docs/repo-ops.md`：双仓库推送
