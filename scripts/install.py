#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install all skills into WorkBuddy's user-level skills directory."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _common import ROOT, SKILL_NAMES, ValidationError, install_skills, workbuddy_home


def main() -> int:
    parser = argparse.ArgumentParser(
        description="把 5 个医疗器械技能安装到 WorkBuddy 用户技能目录（默认 ~/.workbuddy/skills）"
    )
    parser.add_argument("--home", type=Path, default=None, help="WorkBuddy 用户目录；默认读取 WORKBUDDY_HOME 或 ~/.workbuddy")
    parser.add_argument("--only", action="append", choices=SKILL_NAMES, help="只安装指定技能，可重复传入")
    parser.add_argument("--dry-run", action="store_true", help="只显示将执行的操作，不写入文件")
    parser.add_argument("--no-backup", action="store_true", help="不保留旧版本备份（失败时仍会回滚本次安装）")
    parser.add_argument("--root", type=Path, default=ROOT, help="包含 skills/ 的包根目录")
    args = parser.parse_args()

    home = workbuddy_home(args.home)
    try:
        result = install_skills(
            args.root,
            home,
            selected=args.only,
            dry_run=args.dry_run,
            backup=not args.no_backup,
        )
    except (ValidationError, OSError) as exc:
        print(f"[失败] {exc}", file=sys.stderr)
        return 1

    print(f"WorkBuddy 用户目录：{result['home']}")
    print(f"技能安装目录：    {result['target_root']}")
    if result["dry_run"]:
        for action in result["planned"]:
            state = "将备份后替换" if action["existing"] else "将新增"
            print(f"[dry-run] {action['name']} -> {action['target']}（{state}）")
        print("预演完成，未写入任何文件。")
        return 0
    for name in result["installed"]:
        suffix = "（旧版本已备份）" if name in result["backups"] else ""
        print(f"[已安装] {name}{suffix}")
    if result["backup_root"]:
        print(f"旧版本备份：{result['backup_root']}")
    print(f"完成：安装/更新 {len(result['installed'])} 个技能。请新开 WorkBuddy 会话或刷新技能列表后使用。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
