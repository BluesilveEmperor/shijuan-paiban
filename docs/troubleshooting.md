# 常见问题与排障

> SKILL.md 只留最高频几条；编译、字体、图片、编号、Word 转换类问题在此查。

## LaTeX 编译

| 症状 | 原因 | 修复 |
|------|------|------|
| `Overfull \hbox` | 选项/表格超宽 | 长选项改 `choices(2)` 或 `choices(1)`；表格降列宽 |
| `Undefined control sequence` | 缺少宏包或用了非清单命令 | 只用 `templates/manifest.json` 的 english 命令；缺宏包在 cls/sty 补 |
| 页脚显示「共 ? 页」 | `lastpage` 未稳定 | **连编两遍**；`build.py` 默认 ×2 |
| 编译返回非零但 PDF 正常 | 交叉引用/页码未稳定 | 以 PDF 是否生成 + 日志有无 `^!` 为准（`build.py` 已内置） |
| `Missing character: There is no …` | 字体缺码位，字**静默消失** | `python scripts/quality/scan_log.py *.log` 查缺字；换用覆盖更全的字体 |
| `Font \zf@basefont=SimSun not found` | Linux/macOS 无 Windows 字体 | 装 `Noto Serif CJK SC` / `Source Han Serif SC`；`英语试卷.cls` 已按候选链回退 |
| 七选五 36–40 断号 | 题号埋在短文里、卷面无编号 | 正常现象，**不要自动补题**（EC-006/EC-016） |
| 完形选项被拆成多行 | 误用 `choices` | 用 `cloze(4)` 或 `\cz{41}{A}{B}{C}{D}`，一行一题 |
| 填空题号被当成正文 | OCR 裸数字未补标记 | 在 section 上下文内才补 `\blanknum`（EC-018） |

## 图片

| 症状 | 原因 | 修复 |
|------|------|------|
| 答案中 WMF 过多 | 未批量转换 | `extract_docx.py` 自动 600 DPI PNG（Pillow） |
| 图片丢失 | OCR 阶段被丢弃 | 目前 `md2english` 对图片只告警（EC-009）；手工补 `\includegraphics` |
| 表格错位 | 复杂表被拆成列表 | 整表进 `raw` 块原样保留 |

## Python / 环境

| 症状 | 原因 | 修复 |
|------|------|------|
| `UnicodeEncodeError` | Windows GBK 编码 | 命令前加 `PYTHONIOENCODING=utf-8` |
| Python 匹配不到 LaTeX | 字符串转义 | 用 raw string `r"\begin"` |
| 分页/定位逻辑没生效 | `\b` 被当作退格符 | 含 `\b` 的字符串前加 `r` |
| MinerU 解析失败 | Token / 网络 / 文件过大 | 检查 `~/.mineru/config.yaml`；单文件 ≤ 200MB / 600 页 |
| `subject` 报未知学科 | 本分支只支持 english | 检查 `SHIJUAN_SUBJECT` 与 `shijuan.config.yaml` |

## 答题卡

| 症状 | 做法 |
|------|------|
| 选择题区放不下 | 调 `\engSetup{gA={1/20/3/0}, gB={21/20/4/7}, gC={41/15/4/0}}` 的题量 |
| 无听力卷 | `\engSetup{listening=false}`（该区打「请勿作答」底纹） |
| 黑白打印 | `\engSetup{bw=true}` |
| 写作行数不对 | `wa={标题/行数}`、`wb={标题/行数}` |
| 标题/主色不对 | `title` / `subject` / `color={R,G,B}` |

驱动文档见 `templates/english/answer-sheet/`，参数全表见 `docs/english-branch.md`。

## Word 转换

| 症状 | 原因 | 修复 |
|------|------|------|
| 公式变成图片/乱码 | pandoc 未用 `tex_math_dollars` 或版本过低 | 升级 pandoc ≥2.11；转换统一走 `tex2docx.py` |
| 图片模糊或拉伸 | 未按物理尺寸插入 | 确认 `tikz.py` 的 `FigureInfo` 被 postprocess 应用 |
| 字体变成默认宋体 | `reference.docx` 缺样式 | 用 `build_templates.py` 重新生成 reference.docx，不要手改 |
| 页脚没有页码 | 域代码丢失 | 重新生成模板；页码为 PAGE/NUMPAGES 域，不是静态文字 |
| 模板打开提示损坏 | 手改过 docx zip | 用 `verify_docx.py --all` 定位，重新生成 |
