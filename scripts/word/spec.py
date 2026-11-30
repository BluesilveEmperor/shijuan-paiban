"""spec.py — 版式规格数据模型与加载器。

每个学科分支只保留一份 ``scripts/word/specs/<subject>.py``，
其中定义 ``PROFILE``（字体/页面/页眉页脚/样式表）与 ``TEMPLATES``（要生成的模板）。
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from pathlib import Path


# --------------------------------------------------------------------------
# 页面 / 字体 / 页眉页脚
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class PageSpec:
    width_cm: float = 21.0
    height_cm: float = 29.7
    top_cm: float = 2.54
    bottom_cm: float = 2.54
    left_cm: float = 1.905
    right_cm: float = 1.905
    header_cm: float = 1.5
    footer_cm: float = 0.92

    @property
    def text_width_cm(self) -> float:
        return self.width_cm - self.left_cm - self.right_cm


@dataclass(frozen=True)
class FontSpec:
    latin: str = "Times New Roman"
    cjk: str = "宋体"
    sans: str = "黑体"
    kai: str = "楷体"
    mono: str = "Consolas"
    size_pt: float = 10.5
    line_pt: float | None = 15.6
    line_multiple: float | None = None
    first_indent_chars: int = 2


@dataclass(frozen=True)
class HeaderSpec:
    left: str = ""
    center: str = ""
    right: str = ""
    footer: str = "第 {PAGE} 页（共 {NUMPAGES} 页）"
    footer_font: str = "cjk"
    footer_size_pt: float | None = None
    footer_bold: bool = False
    head_rule_pt: float = 0.0
    text_color: tuple[int, int, int] | None = None


# --------------------------------------------------------------------------
# 样式
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class StyleDef:
    """kind=para 段落样式；kind=char 字符样式。font 选择 latin/cjk/sans/kai。"""
    kind: str = "para"
    font: str = "cjk"
    size_pt: float | None = None
    bold: bool | None = None
    align: str | None = None
    space_before_pt: float = 0.0
    space_after_pt: float = 0.0
    line_pt: float | None = None
    line_multiple: float | None = None
    first_indent_chars: int = 0
    left_indent_cm: float = 0.0
    color: tuple[int, int, int] | None = None
    underline: str | None = None
    emphasis_dot: bool = False
    keep_with_next: bool = False
    char_spacing_pt: float | None = None


@dataclass(frozen=True)
class SubjectProfile:
    key: str
    page: PageSpec
    fonts: FontSpec
    header: HeaderSpec
    styles: dict[str, StyleDef] = field(default_factory=dict)
    primary_color: tuple[int, int, int] | None = None


# --------------------------------------------------------------------------
# 模板
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class TemplateSpec:
    key: str
    file: str          # 相对 templates/word/ 的路径（含 .docx）
    title: str
    answer_mode: bool = False
    notes: tuple[str, ...] = ()
    # 允许单模板覆盖 profile 的页面/页眉页脚（如答题卡 0.6cm 边距、彩色页脚）
    page: PageSpec | None = None
    footer: str | None = None
    footer_color: tuple[int, int, int] | None = None
    footer_bold: bool | None = None
    header_left: str | None = None
    header_center: str | None = None
    header_right: str | None = None
    header_color: tuple[int, int, int] | None = None
    head_rule_pt: float | None = None
    uses_primary_color: bool = False

    def effective_page(self, profile: SubjectProfile) -> PageSpec:
        return self.page or profile.page

    def effective_footer(self, profile: SubjectProfile) -> str:
        return self.footer if self.footer is not None else profile.header.footer


def load_profile(subject: str = "english") -> SubjectProfile:
    mod = importlib.import_module(f".specs.{subject}", package=__package__)
    return mod.PROFILE


def available_subjects() -> list[str]:
    directory = Path(__file__).resolve().parent / "specs"
    return sorted(p.stem for p in directory.glob("*.py")
                  if p.stem != "__init__")


def default_subject() -> str:
    """每个学科分支只保留一份 spec，默认就取它。"""
    subjects = available_subjects()
    return subjects[0] if len(subjects) == 1 else "english"


def load_templates(subject: str = "english") -> list[TemplateSpec]:
    mod = importlib.import_module(f".specs.{subject}", package=__package__)
    return list(mod.TEMPLATES)


def build_sample(doc, spec: TemplateSpec, profile: SubjectProfile) -> None:
    """调用学科模块的示例正文构建器。"""
    mod = importlib.import_module(f".specs.{profile.key}", package=__package__)
    mod.build_sample(doc, spec, profile)
