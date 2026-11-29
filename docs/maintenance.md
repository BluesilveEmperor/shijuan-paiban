# 题库维护与批量整理

> 收纳与「排版核心流程」无关的题库运维知识：语料根目录、`build.py` 部署、
> 整理规范、Windows 执行纪律。技能主流程见 [SKILL.md](../SKILL.md)。

## 英语语料根目录

路径不写死在代码里。优先读环境变量 `SHIJUAN_ENGLISH_CORPUS`，未设置时用
`evals/fixtures_english/manifest.json` 的 `corpus_root`（本机历史位置）。
换机器只改环境变量，不改文档。下文用 `{语料根}` 代指该目录。

## 语料库结构

```
{语料根}\
├── <考试名>\                  # 每套：原卷 PDF + 答案 PDF + 转排产物
└── 52份转排\
    ├── md\                    # MinerU vlm OCR Markdown（52 份）
    ├── tex\                   # 人工校准成品 tex（52 份）+ cls/sty 快照
    └── README.md              # MD→TEX 识别规则与人工核对项
```

仓库内只保留 md / tex / ir / manifest，**原卷与答案 PDF 不入库**。

## build.py（两种变体）

母本：`scripts/build/build.py`（单文件自包含，只依赖标准库；`rich` / `tqdm` 可选）。

| 变体 | 位置 | 行为 |
|------|------|------|
| 通用版 | 每个试卷文件夹 | 编译文件夹内全部 `*.tex` ×2，统计 log 中 `^!` 行数为错误数，清理 `.aux/.log/.out`，保留 PDF |
| 书稿版 | `main.tex` 工程 | 只编译 `main.tex` ×3（目录页码稳定）；根目录只有 `main.tex` 时通用版自动切换 |

- 以脚本所在目录为工作目录，可从任意位置运行（如 `python "D:\...\某卷\build.py"`）
- `find_xelatex()` 按机器实际探测：`shutil.which` → 各盘 `texlive\<年份>\bin\windows`
  → MiKTeX → Linux/macOS 路径，命中即用；**不假设固定盘符/年份**
- 新整理的含 tex 文件夹都部署一份 `build.py`（手工复制即可）

## 整理规范

- **只动副本**：先复制到目标位置，再在副本里删除/改名；原件永不修改
- **图片先核实再删**：grep `\includegraphics` / `\graphicspath` 建引用集，未引用的才删
- **编译产物判定**：`pdfinfo` 看 Creator——`LaTeX with hyperref` 等即为编译产物可删
- **全量验证**：整理完对全部文件夹并行编译，0 error 才算完成

## Windows 执行纪律

- PowerShell 会吃掉 `$`、`$(...)`、`2>/dev/null`、内联 for——**含 `$` 的命令写成脚本文件**
  再执行，不要内联
- Windows 版 `xelatex.exe` 不能写 WSL `/tmp`（`-output-directory=/tmp/...` 静默失败）：就地编译再清理
- TeX Live 安装位置因机而异，先探测（`where xelatex` / `shutil.which` / 遍历各盘
  `?:\texlive\*\bin\windows\`），用探测结果，不写死路径

## 历史脚本

`scripts/legacy/` 只保留 `convert_docx.ps1`（Word COM：DOCX → PDF，OCR 前置）。
数学/语文分支专属的批量转换脚本已随 english 分支清理移除，需要时从
`pre-english-cleanup` tag 或对应学科分支取回。

现役路线：

- 英语：MinerU → `scripts/render/md2english.py` → `scripts/render/render_english.py`
- 成品往返：`tex2english.py` → `render_english.py`
