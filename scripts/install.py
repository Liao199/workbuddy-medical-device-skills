#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install the five WorkBuddy skills and the native regulatory Expert."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _common import ROOT, SKILL_NAMES, ValidationError, install_skills, validate_package, workbuddy_home
from _expert import EXPERT_NAME, install_expert, validate_expert_package


def main() -> int:
    parser = argparse.ArgumentParser(
        description="把 5 个医疗器械技能和原生专家「BHKY合规领航员」安装到 WorkBuddy 用户目录"
    )
    parser.add_argument("--home", type=Path, default=None, help="WorkBuddy 用户目录；默认读取 WORKBUDDY_HOME、WORKBUDDY_CONFIG_DIR 或 ~/.workbuddy")
    parser.add_argument("--only", action="append", choices=SKILL_NAMES, help="只安装指定技能，可重复传入（此时跳过专家）")
    parser.add_argument("--no-skills", action="store_true", help="只安装专家，跳过 5 个独立用户技能")
    parser.add_argument("--no-expert", action="store_true", help="只安装独立用户技能，跳过原生专家")
    parser.add_argument("--dry-run", action="store_true", help="只显示将执行的操作，不写入文件")
    parser.add_argument("--no-backup", action="store_true", help="不保留旧版本备份（失败时仍会回滚本次安装）")
    parser.add_argument("--root", type=Path, default=ROOT, help="包根目录（含 skills/ 与 expert/）")
    args = parser.parse_args()

    if args.no_skills and args.only:
        parser.error("--only 与 --no-skills 不能同时使用")
    if args.no_skills and args.no_expert:
        parser.error("--no-skills 与 --no-expert 不能同时使用")
    install_skill_set = (not args.no_skills) and not args.no_expert or bool(args.only)
    install_native_expert = (not args.no_expert) and not args.only

    home = workbuddy_home(args.home)
    try:
        # Preflight both components before making any filesystem change.
        if install_skill_set:
            validate_package(args.root)
        if install_native_expert:
            validate_expert_package(args.root)

        expert_result = None
        if install_native_expert:
            expert_result = install_expert(
                args.root,
                home,
                dry_run=args.dry_run,
                backup=not args.no_backup,
            )
        skill_result = None
        if install_skill_set:
            skill_result = install_skills(
                args.root,
                home,
                selected=args.only,
                dry_run=args.dry_run,
                backup=not args.no_backup,
            )
    except (ValidationError, OSError) as exc:
        print(f"[失败] {exc}", file=sys.stderr)
        return 1

    print(f"WorkBuddy 用户目录：{home}")
    if skill_result is not None:
        print(f"技能安装目录：    {skill_result['target_root']}")
        if skill_result["dry_run"]:
            for action in skill_result["planned"]:
                state = "将备份后替换" if action["existing"] else "将新增"
                print(f"[dry-run] 技能 {action['name']} -> {action['target']}（{state}）")
        else:
            for name in skill_result["installed"]:
                suffix = "（旧版本已备份）" if name in skill_result["backups"] else ""
                print(f"[已安装技能] {name}{suffix}")
            if skill_result["backup_root"]:
                print(f"技能旧版备份：{skill_result['backup_root']}")
    if expert_result is not None:
        print(f"专家安装目录：    {expert_result['target']}")
        if expert_result["dry_run"]:
            state = "将备份后替换" if expert_result["existing"] else "将新增并注册到 my-experts"
            print(f"[dry-run] 专家 {expert_result['display_name']}（{EXPERT_NAME}）：{state}")
        else:
            suffix = "（旧版本与旧清单已备份）" if expert_result["backup_root"] else ""
            print(f"[已安装专家] {expert_result['display_name']}（{EXPERT_NAME}，agent 型，内置 5 个技能）{suffix}")
            if expert_result["backup_root"]:
                print(f"专家旧版备份：{expert_result['backup_root']}")
    if args.dry_run:
        print("预演完成，未写入任何文件。")
    else:
        pieces = []
        if skill_result is not None:
            pieces.append(f"{len(skill_result['installed'])} 个技能")
        if expert_result is not None:
            pieces.append(f"1 个原生专家（{expert_result['display_name']}）")
        print("完成：安装/更新 " + "、".join(pieces) + "。请新开 WorkBuddy 会话，或在专家中心刷新/重启后使用。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
