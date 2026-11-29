"""scripts/word 包：LaTeX 试题卷 → Word 模板 / Word 成品。

子模块：
  units        pt / cm / twips / em 换算
  docxutil     低层 OOXML 操作（页面、样式、页眉页脚域、表格边框、图片、dotx）
  style        由 spec 生成 Word 样式集（含 pandoc 必需样式）
  spec         加载 specs/<subject>.py，暴露 TEMPLATES / CONVERSION
  tikz         TikZ 抽取、standalone 编译、PDF → 600DPI PNG
  texprep      .tex → Pandoc Markdown（含占位符）
  postprocess  占位符 → 表格 / 写作行；页面与页眉页脚覆写
  tex2docx     CLI：texprep → pandoc → postprocess
  build_templates CLI：生成 templates/word/**
  verify_docx  结构断言
"""

__all__ = ["units", "docxutil", "style", "spec", "tikz"]
