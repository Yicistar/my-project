"""命令行入口：python -m tcmgame（网页版请用 web_server.py）。"""
from __future__ import annotations

import argparse
import sys

from . import data


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tcmgame",
        description="中医药生存卡牌：规则引擎 / 批量模拟（网页版请运行 web_server.py）",
    )
    parser.add_argument("--headless", action="store_true", help="不开窗口，打印文字对局")
    parser.add_argument("--demo", action="store_true", help="自动试玩一局（隐含 headless）")
    parser.add_argument("--sim", type=int, default=0, metavar="N", help="跑 N 局冒烟模拟")
    parser.add_argument("--seed", type=int, default=None, help="随机种子")
    parser.add_argument(
        "--policy", choices=["greedy", "random"], default="greedy", help="自动对局策略"
    )
    parser.add_argument(
        "--constitution",
        choices=sorted(data.CONSTITUTIONS),
        default=None,
        help="开局体质（默认无）",
    )
    parser.add_argument(
        "--fusion-mode",
        choices=["catalog", "none"],
        default="catalog",
        help="合方模式：方剂表配伍 / 禁用",
    )
    return parser


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    args = build_parser().parse_args(argv)
    seed = args.seed if args.seed is not None else 1

    if args.sim:
        from .sim import format_report, run_batch

        print(
            format_report(
                run_batch(
                    args.sim,
                    seed,
                    args.policy,
                    args.constitution,
                    args.fusion_mode,
                )
            )
        )
        return 0

    if args.headless or args.demo:
        from .headless import demo

        demo(
            seed=seed,
            policy_name=args.policy,
            constitution=args.constitution,
            fusion_mode=args.fusion_mode,
        )
        return 0

    print("桌面版已移除：请运行 `python web_server.py` 打开网页版。")
    return 1
