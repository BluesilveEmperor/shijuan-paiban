# scripts/legacy/ — 历史脚本（已归档）

本目录只保留**仍可能被手工调用**的通用工具；数学/语文分支专属的批量转换脚本
已随 english 分支清理移除（需要时从 `pre-english-cleanup` tag 或对应学科分支取回）。

| 脚本 | 用途 |
|------|------|
| `convert_docx.ps1` | Word COM：DOCX → PDF（OCR 前置，英文试卷扫描件流程仍可用） |

迁移方向：新流程请走 `scripts/render/`（英语 IR → LaTeX）与 `scripts/extract/`
（DOCX/PDF 提取），不要在主流流程里引用本目录。
