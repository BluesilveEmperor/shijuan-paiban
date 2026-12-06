# 试卷排版（english 分支）

把英语试卷文件（DOCX / PDF / MinerU Markdown）自动排版成可编译的 LaTeX，
并生成 Word 模板与 Word 成品。**本分支只含英语学科**。

## 能做什么

- **输入两条通道**
  - `.docx` → pandoc 提取文本 + 内置 `extract_docx.py` 解包取图（WMF→PNG）
  - `.pdf` → MinerU SDK（`mineru-open-sdk`）提取 Markdown + 图片
- **英语模板**：`templates/english/英语试卷.cls` + `.sty`（试题 / `answers` 参考答案两态）
- **块流 IR**：OCR Markdown → `english.json` → LaTeX，确定性与保真优先；
  52 套基准样本 `tex → IR → tex` 逐字节往返
- **答题卡**：全国卷英语 A4，条形码版 / 考生号版（纯 TikZ 画布，随卷编译）
- **Word 模板与转换**：`templates/word/english/` 提供 `.docx` / `.dotx`；
  `scripts/word/` 把 LaTeX 试卷转成 Word（公式为可编辑 OMML，TikZ/PDF 图为 600 DPI PNG）
- **验证**：XeLaTeX 连编两遍、Overfull 检测、`visual_verify.py` 视觉抽查、`tests/run_all.py` 回归

## 目录结构

```
templates/
  english/                     英语试卷.cls / .sty + 答题卡（2 版）
  manifest.json                模板清单：命令、环境、字体、版式
  word/english/                Word 模板（.docx / .dotx / reference.docx）
evals/
  evals.json                   人工评估用例
  fixtures_english/            52 套基准样本（md / tex / ir / manifest）
docs/                          分支说明与排障
scripts/
  subject.py                   学科配置（english 分支仅英语）
  build/build.py               一键编译（部署到试卷目录后运行）
  extract/                     DOCX / PDF 提取
  render/                      English IR 渲染、OCR Markdown 解析、tex↔IR
  quality/                     编译日志体检、答案匹配、视觉验证
  ops/                         批量流水线、日志上传
  word/                        Word 模板生成与 LaTeX→docx 转换
tests/                         回归测试（python tests/run_all.py）
```

## 依赖

| 依赖 | 用途 | 安装 |
|---|---|---|
| XeLaTeX（TeX Live / MiKTeX） | 编译试卷与 TikZ 图 | 安装后加入 PATH，需 `ctex`、`fontspec`、`xeCJK`、`tasks`、`lastpage`、`tikz` |
| Python 3.9+ | 全部脚本 | — |
| `pandoc`（≥2.11） | DOCX→Markdown、LaTeX→docx（OMML） | https://pandoc.org |
| `Pillow` | WMF→PNG | `pip install Pillow` |
| `mineru-open-sdk` | PDF OCR | `pip install mineru-open-sdk` |
| `python-docx` | 生成 Word 模板 | `pip install python-docx` |
| `PyMuPDF` | TikZ/PDF → 600 DPI PNG | `pip install PyMuPDF` |

```bash
pip install -r scripts/word/requirements.txt   # python-docx + PyMuPDF
```

MinerU 需要 API token：`echo "token: '你的API密钥'" > ~/.mineru/config.yaml`

字体：正文 Times New Roman + 宋体，黑体 SimHei，楷体 STKaiti（缺失时 WPS/Linux 会回退）。

## 三种入口

| 场景 | 用法 |
|---|---|
| DOCX 试卷 | `pandoc` 提取 → 解包取图 → 写 `.tex` → 编译 |
| PDF 试卷 | MinerU 提取 → `md2english.py` → `render_english.py` → 编译 |
| 已有 `.tex` | 直接编译；或转 Word（见下） |

### 1. DOCX / PDF → LaTeX

```bash
# DOCX：提取文本结构 + 图片
pandoc "试卷.docx" -t markdown --wrap=none --track-changes=all
python scripts/extract/extract_docx.py "试卷.docx" --outdir extract/

# PDF：MinerU OCR
python scripts/extract/pdf_extract.py "试卷.pdf" --outdir english-output/

# OCR Markdown → IR → LaTeX
python scripts/render/md2english.py extract/试卷.md -o english.json
python scripts/render/render_english.py english.json -o 英语卷-某考试.tex --copy-sty
```

### 2. 编译

`build.py` 设计为**复制到试卷目录后运行**（中间产物进 `_build/`）：

```bash
cd <试卷目录>
copy <repo>\scripts\build\build.py .
python build.py            # 连编 2 遍，检查 ! 错误与 Overfull \hbox
python build.py --keep-build   # 保留中间产物排查
```

### 3. LaTeX → Word

```bash
# 生成/更新 Word 模板（含 reference.docx 与 .dotx）
python scripts/word/build_templates.py --subject english

# 单份试卷转 Word（公式 OMML，TikZ/PDF 图 600 DPI PNG）
python scripts/word/tex2docx.py 英语卷-某考试.tex -o out/
```

## 英语模板速查

```latex
% !TEX program = xelatex
\documentclass{英语试卷}              % 试题；\documentclass[answers]{英语试卷} 为参考答案
\begin{document}
\examtitle[绝密★启用前]{考试名}{英语}
\begin{notice}
\par 1. 答题前……
\end{notice}
\parttitle{第一部分 听力（共两节，满分 30 分）}
\sectitle{第一节（共5小题；每小题1.5分，满分7.5分）}
\question{1. What are the speakers probably doing?}
\begin{choices}(3)
  \item Discussing at work.
  \item Talking on phone.
  \item Driving on the way.
\end{choices}
\end{document}
```

| 场景 | 命令 / 环境 |
|---|---|
| 卷头 | `\examtitle` / `\answertitle` |
| 分节 | `\parttitle`（12pt 黑体）/ `\sectitle`（10.5pt 粗体） |
| 听力 3 选 1 | `choices(3)` |
| 阅读 4 选 1 | `choices(2)`（A/B 一行，C/D 一行） |
| 七选五 A–G | `choices(1)` |
| 完形 4 选 1 | `cloze(4)` 或 `\cz{41}{A}{B}{C}{D}` |
| 语法填空空位 | `\blanknum{56}` |
| 写作 | `\writinglines{10}` / `\writingpara{Paragraph 1: …}` |
| 答案 | `\answerline{1-5 BABCA}` / `\blankanswer{56}{a}` / `\rubricitem{…}` |

版式：A4，上下 2.54cm、左右 1.905cm；正文 10.5pt（Times New Roman + 宋体），
行距固定 15.6pt；答案模式 23.7pt。页脚用 `lastpage`，**必须连编两次**。
完整命令/环境表见 `templates/manifest.json` 的 `english` 条目。

## 答题卡

`templates/english/answer-sheet/` 下两套驱动文档共用 `英语答题卡.sty`：

| 文件 | 抬头形式 |
|---|---|
| `全国卷英语A4答题卡条形码版/英语答题卡A4条形码版.tex` | 准考证号方框 + 7.7×2.3cm 条形码粘贴区 |
| `全国卷英语A4答题卡考生号版/英语答题卡A4考生号版.tex` | 10×10 考生号填涂格 |

参数集中在 `\engSetup{...}`：`title / subject / color / bw / id / listening / letter /
gA / gB / gC / blanks / wa / wafront / wb / dear / yours / sign / cont`。
默认值对应全国卷 2025：选择题 1–55、语法填空 56–65、应用文 18 行（其中 3 行排在第 1 面底部，
其余 15 行接第 2 面）、读后续写 21 行为上限（按可用高度自动收缩）。
写作横线行距 0.65cm（应用文与续写统一）；应用文标题在第 1 面黑框外上方，
第 2 面的续框为完整矩形、不印标题；读后续写的两段给定首句印在横线上，横线在句后继续。

版面两页：第 1 面 = 页眉 + 选择题 + 语法填空 + 应用文起头；第 2 面 = 应用文续 + 读后续写。
各框位置由组距自动推算（`\eng@rowSep` / `\eng@groupGap` / `\eng@blankRow` / `\eng@secGap`），
紧凑度只改这几个常量。

## 基准样本

`evals/fixtures_english/manifest.json` 索引 52 套卷（md / tex / ir / 原卷 PDF 相对路径）。
原卷与答案 PDF 不入库，按 manifest 的 `source_dir` / `source_pdf` 到题库根目录定位
（`SHIJUAN_ENGLISH_CORPUS` 可覆盖）。`tex/` 内的 `.cls` / `.sty` 是 `templates/english/`
的逐字节快照，由 `tests/test_english_fixtures.py` 校验。

## 验证

```bash
python tests/run_all.py            # 全部静态回归
python tests/run_all.py --with-tex # 额外真编译抽样（需 XeLaTeX）
python scripts/word/verify_docx.py --all   # Word 模板结构断言
python scripts/quality/visual_verify.py <pdf>   # PDF → PNG 目视抽查
```

## 常见问题

- 编译报缺字形 / Overfull：见 `docs/troubleshooting.md`
- 模板命令与环境：见 `docs/english-branch.md`
- 52 套样本规律与异常卷：见 `docs/english-corpus-findings.md`
- 双仓库推送与 Git 环境：见 `docs/repo-ops.md`
- 题库维护：见 `docs/maintenance.md`

## 许可

见 `LICENSE`。
