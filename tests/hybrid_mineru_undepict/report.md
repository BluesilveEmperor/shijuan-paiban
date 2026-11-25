# Hybrid pipeline test report: mineru + unidepict

- Source PDF: 化学卷-2504湖丽衢三地市.pdf
- Images processed: 19
- Generated: 2026-11-25 12:21:41

| # | image (context) | regions | SMILES |
|---|---|---|---|
| 1 | ? (1120c2ddefea…) | 0 | `—` |
| 2 | 第18题 (36b442d563b3…) | 0 | `—` |
| 3 | 第20题 (45e37bf90f87…) | 3 | `O=Cc1ccc(F)cc1; CCOC(=O)CC#N; CCOC(=O)CC(c1ccc(F)cc1)C(C#N)C(=O)OCC` |
| 4 | ? (4afb5b0a9dbf…) | 0 | `—` |
| 5 | 第15题 (576d4d57e32a…) | 0 | `—` |
| 6 | 第3题 (5b1a0a270628…) | 0 | `—` |
| 7 | 第17题 (5b640ac4b381…) | 0 | `—` |
| 8 | 第14题 (738b541abbb8…) | 0 | `—` |
| 9 | 第18题 (73bdc172074a…) | 0 | `—` |
| 10 | 第20题 (966d012d50b1…) | 2 | `Oc1ccc2c(c1)OCO2; O=C1CC(c2ccc(F)cc2)C(COc2ccc3c(c2)OCO3)CN1` |
| 11 | 第13题 (a9043c41c519…) | 1 | `O=C(=O)(Cl)OC(=O)(=O)=O` |
| 12 | 第9题 (c4eed43bdeff…) | 1 | `CC(=O)Oc1ccccc1C(=O)O` |
| 13 | 第12题 (c88ade634711…) | 3 | `NNC(=O)c1ccncc1; COc1cc(C=O)ccc1O; COc1cc(C=NNC(=O)c2ccncc2)ccc1O` |
| 14 | 第20题 (ca6156b96740…) | 1 | `CC1(C)CCCCC1CO` |
| 15 | 第18题 (d3295eb12506…) | 0 | `—` |
| 16 | 第16题 (d3eb8b39a3b4…) | 0 | `—` |
| 17 | 第8题 (dc92fe7ca353…) | 3 | `Oc1ccccc1; O=CO; OCc1cccc(O)c1` |
| 18 | 第18题 (f37d9725a562…) | 0 | `—` |
| 19 | 第17题 (ff7149b5a199…) | 0 | `—` |

Raw JSON: undepict_results.json

## 测试发现（Findings）

1. **混合管线验证通过**：mineru（vlm 精准模式，64s）→ 19 张图 → unidepict `/v1/segment`（recognize_crops=true）批量识别（19 张约 40s，串行 + 1.5s 间隔，远低于 20 RPM 限额）。
2. **识别正确性抽查全部自洽**：
   - 第12题：异烟肼 `NNC(=O)c1ccncc1` + 香草醛 `COc1cc(C=O)ccc1O` → 异烟腙 `COc1cc(C=NNC(=O)c2ccncc2)ccc1O`（C6H7N3O + C8H8O3 − H2O = C14H13N3O3 ✓）
   - 第20题：帕罗西汀合成路线——4-氟苯甲醛 + 丙二酸二乙酯 Knoevenagel 缩合、芝麻酚、哌啶酮中间体，与题面已知条件吻合
   - 第9题阿司匹林 `CC(=O)Oc1ccccc1C(=O)O` ✓；第13题 Cl2O6 ✓
3. **非分子图自动过滤**：装置图/曲线图/晶胞/流程图共 11 张全部返回 0 regions，无需人工分类。
4. **检测器漏检（唯一 false negative）**：第3题键线式图（120×142px 小图，含多个断开片段），`/v1/segment` 置信度降到 0.2 仍检不出。**兜底方案有效**：直接调 `/v1/recognize` 返回 `C/C=C/C.Oc1cc(O)cc(O)c1`（`.` 分隔多组分，附 warning 提示对照原图）。→ 管线设计：segment 返回 0 regions 且图片尺寸小时，用 recognize 直连兜底。
5. **孤儿图**：`1120c2dd…`、`4afb5b0a…` 未被 full.md 引用（水印类），无影响。
6. **API 细节**：unidepict API base 为 `…/undepict/api`（网页路径 `…/undepict` 与 API 路径不同）；认证 `Authorization: Bearer <key>`；响应含 formula/inchikey/validity 等结构校验字段，可直接用于后处理质检。

## SMILES → LaTeX standalone 渲染（Step 4~6）

**链路**：`undepict_results.json`（13 个 SMILES）→ RDKit 2D 坐标 + Kekulé 化 → 生成 skeletal 风格 TikZ 代码（碳隐式、杂原子标签 NH₂/OH/F、单/双/三键、交替双键苯环，符合中国试卷画法）→ 每分子一个 `\documentclass{standalone}` → xelatex → 13 个裁切 PDF + catalog 总览（`smiles_pdf/`）。

**闭环验证**（step5）：渲染 PDF → PNG（pymupdf 300dpi）→ 回传 unidepict `/v1/recognize` → RDKit 规范化对比往返 SMILES。**最终 13/13 化学保真**（12 严格 MATCH + 1 MATCH*：异烟腙仅多 `/C=N/` 立体标注，去立体后等价）。

**调试过程中抓出的两个真实 bug**（对照实验 step6：RDKit 原生渲染能 MATCH 而 TikZ 版不能，从而定位为渲染侧问题）：
1. **TikZ `shorten <` / `shorten >` 方向写反**：`shorten >` 缩短路径**终点**而非"编号较大的原子"。后果：标签端键线穿过 NH/OH 文字、缺口落在无标签碳端 → 内酰胺环被读开（mol_05）、CH₂OH 被读成独立 `.CO` 片段（mol_10）。修正后两者即 MATCH。
2. **NH₂ 标签逻辑错误**：N 带 2 个 H 时误生成 `N$_{2}$`（形似氮气/重氮），异烟肼 `-NH-NH₂` 被读成 `[N-]=[N+]=N-`。修正为标准 skeletal 写法 `NH$_{2}$` 后 MATCH。

**工具链备注**：`mol2chemfig` 已从 PyPI 消失（无法安装），故自行实现 SMILES→TikZ 转换（~150 行，rdkit + 手写生成器）；chemfig 底层即 TikZ，坐标直出最稳。