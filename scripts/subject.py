#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""subject.py — 学科差异的唯一配置入口（english 分支：仅英语）

把散落在各脚本里的学科硬编码（答题卡命名、MD 输出目录、日志分支、
默认卷名、必备宏包）收敛到本文件 + 仓库根 ``shijuan.config.yaml``。

学科解析优先级（高 → 低）::

    1. 环境变量 SHIJUAN_SUBJECT
    2. 仓库根 shijuan.config.yaml 的 ``subject:`` 字段
    3. "english"

本分支只保留英语档案；其它学科 key 会明确报错，避免静默走错流水线。

用法::

    from subject import get_profile, get, sheet_stem

    get("md_output_dir")            # -> "english-output"
    get_profile("english")["name"]  # -> "英语"
    sheet_stem("2611英语卷-嘉兴一模", "a4")

只依赖标准库；PyYAML 缺失时降级为顶层 ``key: value`` 行解析。
"""

from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "shijuan.config.yaml"

# 学科档案。english 分支仅保留英语；新增学科请在对应学科分支维护。
PROFILES = {
    "english": {
        "name": "英语",
        "md_output_dir": "english-output",
        "log_branch": "log_runtime_english",
        "paper_title": "英语试卷",
        "sheet_prefix_word": "英语",
        "sheet_prefix_re": r"^(?P<yy>\d{0,4})英语(?:卷|试卷)[-—](?P<exam>.+)$",
        "sheet_named": "{yy}{word}{kind}（{side}）-{exam}",
        # 英语试卷.cls/.sty：ctexart + fontspec/xeCJK + geometry + tasks
        "required_packages": ("ctex", "fontspec", "xeCJK", "geometry",
                              "fancyhdr", "lastpage", "tasks"),
        "required_packages_answer": ("ctex", "fontspec", "xeCJK", "geometry",
                                     "fancyhdr", "lastpage", "tasks", "xcolor"),
        "template_hints": ("template", "english"),
        # 写作区用 \writinglines，不强制 examenum / enumerate 长答题环境
        "long_answer_env": None,
        # 英语小节：听力 / 阅读 / 七选五 / 完形 / 语法填空 / 写作
        "section_keywords": {
            "multi": ("多选", "多项选择", "不定项"),
            "single": ("听力", "阅读", "完形", "七选五", "选择"),
            "fill": ("语法填空", "填空", "短文改错"),
            "solve": ("写作", "应用文", "读后续写", "翻译", "简答"),
        },
    },
}

DEFAULT_SUBJECT = "english"
_cache: dict[str, str] = {}


def _parse_config(path: Path) -> dict:
    """读取 shijuan.config.yaml；无 PyYAML 时只解析顶层 key: value。"""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001 - 缺 PyYAML 或格式异常都走降级
        data = {}
        for line in text.splitlines():
            line = line.split("#", 1)[0].strip()
            if ":" in line and not line.startswith(("-", " ")):
                key, val = line.split(":", 1)
                data[key.strip()] = val.strip().strip("'\"")
        return data


def resolve_subject(explicit: str | None = None) -> str:
    """按优先级确定当前学科 key；未知学科名直接报错。"""
    if explicit is None:
        explicit = os.environ.get("SHIJUAN_SUBJECT") or _cache.get("config_subject")
    if explicit is None:
        if "config_subject" not in _cache:
            cfg = _parse_config(CONFIG_PATH)
            _cache["config_subject"] = str(cfg.get("subject") or DEFAULT_SUBJECT).strip()
        explicit = _cache["config_subject"]

    key = str(explicit).strip().lower() or DEFAULT_SUBJECT
    if key not in PROFILES:
        raise ValueError(
            f"未知学科 {key!r}，本分支仅支持：{', '.join(sorted(PROFILES))}"
            f"（由 SHIJUAN_SUBJECT 或 {CONFIG_PATH.name} 指定）"
        )
    return key


def get_profile(subject: str | None = None) -> dict:
    """返回学科档案的浅拷贝（调用方可随意改字段名而不会污染全局）。"""
    prof = dict(PROFILES[resolve_subject(subject)])
    prof["subject"] = resolve_subject(subject)
    return prof


def get(key: str, default=None, subject: str | None = None):
    """取单个配置项。"""
    return get_profile(subject).get(key, default)


def sheet_stem(paper_stem: str, layout: str, suffix: str = "答题卡",
               subject: str | None = None) -> str:
    """由试卷名推导答题卡文件名（不含扩展名），layout ∈ {a4, a3}。

      2611英语卷-嘉兴一模 → 2611英语答题卡（A4）-嘉兴一模
      无前缀时回退 <卷名>-答题卡-A4
    """
    prof = get_profile(subject)
    side = "A4" if layout == "a4" else "A3"
    m = re.match(prof["sheet_prefix_re"], paper_stem)
    if m and m.group("exam"):
        return prof["sheet_named"].format(
            yy=m.group("yy"), word=prof["sheet_prefix_word"],
            kind=suffix, side=side, exam=m.group("exam"))
    return f"{paper_stem}-{suffix}-{side}"


def reset_cache() -> None:
    """清空已读配置（测试切学科时用）。"""
    _cache.clear()
