#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate the WorkBuddy distribution without starting WorkBuddy."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _common import ROOT, ValidationError, validate_package
from _expert import validate_expert_package


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 WorkBuddy 医疗器械技能包")
    parser.add_argument("--root", type=Path, default=ROOT, help="包含 skills/ 的包根目录")
    args = parser.parse_args()
    try:
        report = validate_package(args.root)
        expert = validate_expert_package(args.root)
    except ValidationError as exc:
        print(f"[失败] {exc}", file=sys.stderr)
        return 1
    print("WorkBuddy 技能包校验通过")
    print(f"- 技能（{len(report.skills)}）：" + ", ".join(skill.name for skill in report.skills))
    print(f"- SKILL.md / references 本地 Markdown 链接：{report.local_links} 个可用")
    print(f"- GMP 清单：{report.manifest_files} 个文件哈希、汇总哈希与证明文件一致")
    print(
        f"- WorkBuddy 专家：{expert.display_name_zh}（{expert.name} {expert.version}，agent 型，{len(expert.skills)} 个内置技能）"
    )
    print(
        f"- 专家头像：{expert.avatar_width}×{expert.avatar_height} PNG，{expert.avatar_bytes:,} bytes；专家内技能与主技能包逐文件一致"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
