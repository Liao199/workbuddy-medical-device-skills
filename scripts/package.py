#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build WorkBuddy-importable ZIPs and an all-in-one distribution ZIP."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _common import ROOT, ValidationError, package_all


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 WorkBuddy 技能压缩包")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist", help="输出目录（默认 ./dist）")
    parser.add_argument("--root", type=Path, default=ROOT, help="包含 skills/ 的包根目录")
    args = parser.parse_args()
    try:
        outputs = package_all(args.root, args.output_dir)
    except (ValidationError, OSError) as exc:
        print(f"[失败] {exc}", file=sys.stderr)
        return 1
    print("WorkBuddy 分发包已生成：")
    for item in outputs:
        print(f"- {item}  ({item.stat().st_size:,} bytes)")
    print("提示：workbuddy-experts/*.zip 是原生专家包，workbuddy-skills/*.zip 是单技能包；整体 ZIP 解压后运行 install.ps1 可一次安装。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
