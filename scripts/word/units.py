"""units.py — 单位换算（Word 使用 twips / EMU，LaTeX 使用 pt / cm / em）。"""

from __future__ import annotations

EMU_PER_CM = 360000
TWIPS_PER_CM = 566.9291338582677  # 1440 twips / 2.54 cm
PT_PER_INCH = 72.0
CM_PER_INCH = 2.54


def cm_to_pt(cm: float) -> float:
    return cm / CM_PER_INCH * PT_PER_INCH


def pt_to_cm(pt: float) -> float:
    return pt / PT_PER_INCH * CM_PER_INCH


def cm_to_twips(cm: float) -> int:
    return int(round(cm * TWIPS_PER_CM))


def pt_to_twips(pt: float) -> int:
    """1 pt = 20 twips。"""
    return int(round(pt * 20))


def pt_to_half_pt(pt: float) -> int:
    """OOXML 字号单位是半磅。"""
    return int(round(pt * 2))


def em_to_pt(em: float, font_size_pt: float) -> float:
    return em * font_size_pt


def cm_to_emu(cm: float) -> int:
    return int(round(cm * EMU_PER_CM))


def emu_to_cm(emu: int) -> float:
    return emu / EMU_PER_CM
