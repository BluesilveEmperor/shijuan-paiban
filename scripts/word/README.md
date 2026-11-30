# scripts/word — LaTeX 试卷 → Word 模板 / Word 成品

把 `templates/<subject>/` 的 LaTeX 模板反向落成 Word 版式，并把整份 `.tex`
转成可编辑的 `.docx`（公式为 Word 原生 OMML，TikZ/PDF 图为 600 DPI PNG）。

## 依赖

```bash
pip install -r scripts/word/requirements.txt   # python-docx + PyMuPDF
```

另需 `xelatex`（编译 TikZ）与 `pandoc ≥ 2.11`（LaTeX 数学 → OMML）。
`toolchain.py` 会自动探测 PATH 之外的常见安装位置（如 `~/bin/pandoc.exe`）。

## 生成模板

```bash
# 生成 templates/word/technology/*.docx + .dotx + reference.docx
python scripts/word/build_templates.py --subject technology

# 只生成一套 / 已存在则跳过
python scripts/word/build_templates.py --only technology_paper
python scripts/word/build_templates.py --no-force
```

产物：

| 文件 | 说明 |
|---|---|
| `<key>.docx` | 可直接编辑的模板（含示例题，可整段替换） |
| `<key>.dotx` | 同版式，双击新建文档（改写 content-type 得到） |
| `reference.docx` | pandoc 用版式母版（从 pandoc 默认件派生并套用字体/页边距/页眉页脚） |

## 结构断言

```bash
python scripts/word/verify_docx.py --all
```

检查：docx 可打开、A4 与边距符合 spec、样式齐全、中西文字体正确、
页脚含 PAGE/NUMPAGES 域、dotx content-type、zip 完整。无 LibreOffice 时的兜底验证；
像素级版式仍需在 Word/WPS 目视验收。

## 转 Word

```bash
python scripts/word/tex2docx.py templates/technology/technology_paper.tex -o out/
python scripts/word/tex2docx.py 答案.tex -o out/ --mode answers
python scripts/word/tex2docx.py 试卷.tex -o out/ --dpi 400 --keep-md
```

流程：展开 `\input` → TikZ/PDF 图转 PNG → `texprep` 生成带 `custom-style`
的 Pandoc Markdown → pandoc 转 docx（OMML）→ `postprocess` 把
`@@GRID/@@CLOZE/@@WRITE` 占位符换成表格与写作横线。

`--mode` 缺省按文件名（`答案`/`answers`）或 `\documentclass[answers]` 判定。

## 单独用 TikZ 管线

```bash
python scripts/word/tikz.py content.tex --outdir figures --dpi 600
```

输出 PNG + `<name>.prepared.tex` + `<name>.figures.json`（含每张图的物理宽高 cm）。

## 模块

| 文件 | 职责 |
|---|---|
| `units.py` | pt / cm / twips / em 换算 |
| `docxutil.py` | 页面、样式、页眉页脚域、表格边框、图片、`.dotx` |
| `style.py` | 由 spec 生成样式集（含 pandoc 必需样式） |
| `spec.py` / `specs/<subject>.py` | 版式规格与示例正文（每分支只留本学科） |
| `tikz.py` | TikZ 抽取/编译、PDF→600DPI PNG |
| `texprep.py` | `.tex` → Pandoc Markdown（命令表驱动） |
| `postprocess.py` | 占位符 → 表格/写作横线；图片行距修正 |
| `tex2docx.py` / `build_templates.py` | CLI |
| `verify_docx.py` | 结构断言 |
| `toolchain.py` | xelatex / pandoc 探测 |

## 设计约束

- **reference.docx 必须从 pandoc 默认件派生**：缺失 Body Text / Compact / Caption
  等样式会导致转换后掉字体。
- 页脚页码是 `PAGE`/`NUMPAGES` **域**，不是静态文字。
- 含图片的段落行距用「最小值」：固定行距会把内联图裁成一条。
- 选项用无边框表格（3/2/1 列），比制表位在长选项换行时更稳定。
- 表格 `tblPr` 子元素按 OOXML schema 顺序插入，并关闭 `tblLook` 首行条件格式，
  否则 pandoc 默认表样式会给首行加下边框。
