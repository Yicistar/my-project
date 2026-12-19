"""轻量批量模拟：只做冒烟，不追求 1 万局的统计精度。"""
from __future__ import annotations

import random
import statistics

from .engine import Game
from .policy import make_policy
from .runner import run_game


def run_batch(
    games: int = 300,
    seed: int = 1,
    policy_name: str = "greedy",
    constitution: str | None = None,
    fusion_mode: str = "catalog",
) -> dict:
    wins = 0
    hp_left: list[int] = []
    fusions: list[int] = []
    fusion_harmonizer: list[int] = []
    heart_attacks: list[int] = []
    rounds: list[int] = []

    for i in range(games):
        game_seed = seed * 100_003 + i
        game = Game(seed=game_seed, constitution=constitution)
        policy = make_policy(policy_name, random.Random(game_seed), fusion_mode=fusion_mode)
        run_game(game, policy)
        wins += int(game.won)
        hp_left.append(max(0, game.hp))
        fusions.append(game.fusions)
        fusion_harmonizer.append(game.fusions_with_harmonizer)
        heart_attacks.append(game.heart_attacks)
        rounds.append(game.round)

    def median(values: list[int]) -> float:
        return statistics.median(values) if values else 0

    total_fusion = sum(fusions)
    return {
        "games": games,
        "policy": policy_name,
        "constitution": constitution or "无",
        "fusion_mode": fusion_mode,
        "seed": seed,
        "win_rate": wins / games if games else 0.0,
        "hp_median": median(hp_left),
        "fusion_per_game": total_fusion / games if games else 0.0,
        "fusion_harmonizer_ratio": (
            sum(fusion_harmonizer) / total_fusion if total_fusion else 0.0
        ),
        "heart_attacks_per_game": sum(heart_attacks) / games if games else 0.0,
        "rounds_median": median(rounds),
    }


def format_report(stats: dict) -> str:
    return "\n".join(
        [
            f"策略 {stats['policy']} · 体质 {stats['constitution']} · 配伍 {stats['fusion_mode']} · {stats['games']} 局 · 种子 {stats['seed']}",
            f"  胜率              {stats['win_rate']:.1%}",
            f"  通关剩余血量中位数 {stats['hp_median']:.0f}",
            f"  平均配伍次数       {stats['fusion_per_game']:.2f}",
            f"  配伍含调和比例     {stats['fusion_harmonizer_ratio']:.1%}",
            f"  平均攻心次数       {stats['heart_attacks_per_game']:.2f}",
            f"  中位回合数         {stats['rounds_median']:.0f}",
        ]
    )
