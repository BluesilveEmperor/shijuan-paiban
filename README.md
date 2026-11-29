# shijuan-paiban

试卷文件（PDF / DOCX）自动转换为 LaTeX 排版并编译为 PDF 的 Skill。

## 核心特性

- **双格式输入**：支持 DOCX 和 PDF 两种输入格式，自动识别分流
- **DOCX 通道**：pandoc 提取文本 + 解包取图片 + WMF 批量转 PNG
- **PDF 通道**：基于 MinerU SDK 提取 Markdown + 图片，公式已为 LaTeX 格式可直接引用
- **自动模板选择**：根据文件名是否含"答案"自动选用试题模板或答案模板
- **三段式试题匹配**：答案文档自动查找同目录对应的 `.tex` 试题文件
- **教师版生成**：试题文档自动生成解答题分页的教师版
- **图片智能处理**：WMF→PNG 批量转换（DOCX）、wrapfigure/minipage 环绕排版、`\graphicspath` 自动对齐
- **编译验证**：自动 XeLaTeX 编译、Overfull 检测、页数验证

## 快速开始

### 前置条件

**通用依赖：**
- XeLaTeX（TeX Live / MiKTeX）
- Python 3.8+
- pandoc

**DOCX 输入额外依赖：**
- Pillow（`pip install Pillow`）— WMF→PNG 转换
- docx skill（解包脚本）

**PDF 输入额外依赖：**
- MinerU SDK（`pip install mineru-open-sdk`）
- MinerU API Token（[获取地址](https://mineru.net/apiManage/token)）

### 安装

```bash
# 1. 克隆仓库
git clone https://github.com/BluesilveEmperor/shijuan-paiban.git
cd shijuan-paiban

# 2. 安装通用依赖
pip install Pillow

# 3. 如需 PDF 输入支持
pip install mineru-open-sdk
mkdir -p ~/.mineru
echo "token: '你的API密钥'" > ~/.mineru/config.yaml
```

> **注意**：MinerU API Token 请前往 https://mineru.net/apiManage/token 注册获取。

## 使用方法

### DOCX 输入

```bash
# 排版 DOCX 试题文档
# （在 Claude / DevEco 中直接说）
"帮我把 2024高考真题.docx 排版成 LaTeX"

# 排版 DOCX 答案文档（文件名含"答案"自动识别）
"排版这个答案文档 新一卷数学-答案.docx"
```

**流程**：pandoc 提取 → 解包取图片 → WMF→PNG → 模板排版 → 编译验证

### PDF 输入

```bash
# 排版 PDF 试卷
"帮我把 2024高考真题.pdf 排版成 LaTeX"

# 排版 PDF 答案文档
"排版这个 pdf 答案 新一卷数学-答案.pdf"
```

**流程**：检查 MinerU 配置 → MinerU SDK 提取 Markdown+图片 → 模板排版 → 编译验证

### 编译（scripts/build.py）

`build.py` 是 `build_zhuanti_zhoukan.bat` / `run_build.bat` 的 Python 版本：自动探测 xelatex、
中间产物统一写入 `_build/`、连编两遍、检查 `!` 错误与 `Overfull \hbox`、彩色进度条、退出码判成败。

```bash
# 模板模式：编译 templates/<type>_<version>.tex，输出 <work>/<name>_<version>.pdf
python scripts/build.py --work . --name week5_math --type zhoukan --version all
python scripts/build.py --work out --name 2025-06 --type zhuanti --version student

# 通用模式：编译当前目录（或指定）的 .tex
python scripts/build.py
python scripts/build.py templates/zhuanti_student.tex --times 3
python scripts/build.py --keep-build          # 保留 _build/ 与 .log 排查
```

```
[OK] xelatex: D:\texlive\2026\bin\windows\xelatex.EXE
编译 week5_math（zhoukan，版本 student,teacher,onepage）
  [OK]   zhoukan_student             4 页 -> out/week5_math_student.pdf
  [OK]   zhoukan_teacher             5 页 -> out/week5_math_teacher.pdf
  [OK]   zhoukan_onepage             2 页 -> out/week5_math_onepage.pdf
完成：3/3 成功
```

## 工作流概览

```
用户提供文件路径
    ↓
识别文件类型 (.docx / .pdf)
    ├── .docx → pandoc 提取结构 → 解包取图片/WMF→PNG
    └── .pdf  → 检查 MinerU SDK → MinerU 提取 Markdown+图片
    ↓
读模板 → 知能力（自动选择试题/答案模板）
    ↓
写 LaTeX → 逐题转换
    ├── 答案文档 → 跳过教师版
    └── 试题文档 → 生成教师版（解答题分页）
    ↓
编译 → 验证（XeLaTeX × 2）
    ↓
清理辅助文件
```

## 模板系统

### 自动模板选择

| 条件 | 使用模板 |
|------|---------|
| 文件名含"答案" | `gaokao-answer-template.tex`（答案模板） |
| 明显是高考数学试卷 | `gaokao-template.tex`（试题模板） |
| 用户明确指定 | 按指定模板 |

### 内嵌模板

两个模板已内嵌在 SKILL.md 中，无需额外文件：

- **gaokao-template.tex**：高考数学试卷模板，支持学生版/教师版
  - 12pt + 2.5cm 边距、tasks 选择题环境、examenum 大题编号
  - 自定义命令：`\blank`、`\mycircled`、`\Parallel` 等

- **gaokao-answer-template.tex**：高考数学参考答案模板
  - `\daan{...}` 答案、`\jieti` 解析、`\xijie` 详解
  - `\xiaoI`/`\xiaoII` 小问详解、`\eqimg` 公式图片

## 图片处理

### DOCX 输入

| 场景 | 处理方式 |
|------|---------|
| 试题文档图片 | 解包到 `media/` 目录 |
| 答案文档 PNG | 复制到 `Images-{文件名}/` 目录 |
| 答案文档 WMF | 批量转 PNG（600 DPI），保存到 `Images-{文件名}/` |
| 列表环境外图片 | `wrapfigure` 右侧环绕 |
| 列表环境内图片 | `minipage` 左右并排 |

### PDF 输入

MinerU SDK 自动提取图片，保存到输出目录。图片目录命名为 `Images-{PDF文件名}`。

## 三段式试题匹配

答案文档自动查找同目录对应的 `.tex` 试题文件：

1. **精确剥离**：移除 `-答案`/`_答案`/`答案` 等后缀后匹配 `.tex`
2. **公共前缀匹配**：计算与同目录 `.tex` 文件的最长公共前缀（≥3字符）
3. **回退**：以上均失败时从输入文件中提取题目文本

## 答案文档 vs 试题文档

| 特性 | 试题文档 | 答案文档 |
|------|---------|---------|
| 模板 | gaokao-template.tex | gaokao-answer-template.tex |
| 教师版 | 生成（解答题分页） | 不生成 |
| 选项排版 | `tasks` 环境 | `\eqimg` 或 LaTeX 公式 |
| 答案结构 | 无 | `\daan` → `\jieti` → `\xijie` |
| 页数控制 | 严格匹配标注页数 | 无限制 |

## 常见问题

| 症状 | 修复 |
|------|------|
| Overfull \hbox | 选项改 2 列；`\dfrac` 改 `\frac`；缩短公式 |
| 图片错位/消失 | 列表环境中改用 `minipage` 方案 |
| 页数超限 | 加 `\linespread{1.05}\selectfont` 压缩行距 |
| MinerU 解析失败（PDF） | 检查 Token；文件 ≤ 200MB/600 页；扫描件加 `--ocr` |
| UnicodeEncodeError（Windows） | 加 `PYTHONIOENCODING=utf-8` 前缀 |
| 中文不显示 | 确认模板用 `ctexart` |

## MinerU API 限制（PDF 输入）

| 限制项 | 数值 |
|--------|------|
| 单文件大小 | ≤ 200MB |
| 单文件页数 | ≤ 600 页 |
| 日限额（免费版） | 2000 页 |
| 上传链接有效期 | 24 小时 |
| 解析结果保存 | 30 天 |

## 文件结构

```
shijuan-paiban/
├── README.md              # 本文件
├── SKILL.md               # Skill 主文档（完整工作流 + 嵌入式模板）
├── LICENSE                # MIT 许可证
├── docs/
│   ├── 试卷排版技能工作流与排版细节.md    # 完整说明（Markdown 版）
│   ├── 试卷排版技能工作流与排版细节.tex    # 完整说明（LaTeX 源文件）
│   └── 试卷排版技能工作流与排版细节.pdf    # 完整说明（编译成品）
├── evals/
│   └── evals.json         # 评估用例
└── scripts/
    └── math_pdf_extract.py  # MinerU SDK PDF→Markdown 提取脚本（内嵌，无需外部依赖）
```

## 依赖 Skill

- **docx**：DOCX 解包脚本（`scripts/office/unpack.py`）
- **PDF 提取脚本已内嵌**：`scripts/math_pdf_extract.py`（封装 MinerU SDK，无需外部 math-reference-read skill）

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 相关链接

- [MinerU 官网](https://mineru.net)
- [工作流与排版细节全解](docs/试卷排版技能工作流与排版细节.pdf) — 完整技能说明（含 [Markdown](docs/试卷排版技能工作流与排版细节.md) / [LaTeX](docs/试卷排版技能工作流与排版细节.tex) 源文件）
