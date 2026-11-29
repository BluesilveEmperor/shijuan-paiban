#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_subject.py — 学科配置层回归（english 分支：仅英语）

覆盖：默认学科、环境变量切换、答题卡命名、未知学科报错、必备宏包清单。
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import subject  # noqa: E402

FAILS = []


def eq(actual, expected, label):
    if actual != expected:
        FAILS.append(f"FAIL {label}: expected {expected!r}, actual {actual!r}")


def main():
    # 1. 默认学科取 shijuan.config.yaml
    subject.reset_cache()
    os.environ.pop("SHIJUAN_SUBJECT", None)
    configured = subject.resolve_subject()
    eq(configured in subject.PROFILES, True, "默认学科合法")
    eq(configured, "english", "english 分支默认学科为英语")
    eq(subject.get("paper_title"), subject.PROFILES[configured]["paper_title"],
       "默认卷名随学科")

    # 2. 学科档案仅英语
    eq(sorted(subject.PROFILES), ["english"], "只保留英语档案")

    # 3. 环境变量覆盖
    os.environ["SHIJUAN_SUBJECT"] = "english"
    subject.reset_cache()
    eq(subject.resolve_subject(), "english", "环境变量切英语")
    eq(subject.get("name"), "英语", "学科中文名")
    eq(subject.get("md_output_dir"), "english-output", "英语 MD 输出目录")
    eq(subject.get("log_branch"), "log_runtime_english", "英语日志分支")
    eq(subject.get_profile("english")["long_answer_env"], None,
       "英语不强制长答题环境")

    # 4. 答题卡命名
    eq(subject.sheet_stem("2611英语卷-嘉兴一模", "a4"),
       "2611英语答题卡（A4）-嘉兴一模", "英语 A4 命名")
    eq(subject.sheet_stem("2026届高三英语试题", "a3"),
       "2026届高三英语试题-答题卡-A3", "英语无前缀回退")

    # 5. 必备宏包
    pkgs = subject.get_profile("english")["required_packages"]
    for p in ("ctex", "fontspec", "xeCJK", "geometry", "fancyhdr", "lastpage", "tasks"):
        eq(p in pkgs, True, f"英语需要 {p}")

    # 6. 未知学科必须报错，不静默回退
    for key in ("physics", "math", "chinese"):
        try:
            subject.get_profile(key)
            FAILS.append(f"FAIL 未知学科未报错: {key}")
        except ValueError:
            pass

    os.environ.pop("SHIJUAN_SUBJECT", None)
    subject.reset_cache()

    if FAILS:
        for f in FAILS:
            print(f)
        return 1
    print("test_subject: all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
