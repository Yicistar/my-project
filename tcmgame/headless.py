"""无界面模式：文字渲染 + 自动试玩，用来在写 UI 之前先把规则跑通。"""
from __future__ import annotations

from . import data, rules
from .engine import Game
from .policy import make_policy
from .runner import run_game


def render_snapshot(snapshot) -> str:
    env = snapshot.env
    lines = [
        "─" * 46,
        f"第 {snapshot.round}/{data.ROUNDS} 回合 · {env.name}"
        + ("（强化）" if env.enhanced else ""),
        f"生命 {snapshot.hp}/{snapshot.max_hp}   药毒 {snapshot.toxin}   "
        f"证候 {snapshot.syndrome}   行动点 {snapshot.ap}   "
        f"牌库 {snapshot.deck_size}  弃牌 {snapshot.discard_size}",
    ]
    for i, (symptom, effect) in enumerate(env.symptoms):
        marked = "✓" if effect in rules.effects_of(snapshot.played) else "·"
        lines.append(f"  {marked} {symptom} → {effect}")
    if snapshot.hand:
        hand = "  ".join(f"[{i}] {card}" for i, card in enumerate(snapshot.hand))
        lines.append(f"手牌：{hand}")
    else:
        lines.append("手牌：空")
    if snapshot.fusion_card:
        lines.append(f"待打出：{snapshot.fusion_card}")
    return "\n".join(lines)


def demo(
    seed: int = 1,
    policy_name: str = "greedy",
    out=print,
    constitution: str | None = None,
    fusion_mode: str = "catalog",
) -> Game:
    game = Game(seed=seed, constitution=constitution)
    out(f"种子 {seed}，策略 {policy_name}，体质 {constitution or '无'}，配伍 {fusion_mode}")
    run_game(game, make_policy(policy_name, fusion_mode=fusion_mode))
    for event in game.events:
        out(f"  [{event.kind:9}] {event.text}")
    result = "胜利" if game.won else "失败"
    out(f"结果：{result} · 生命 {game.hp}/{game.max_hp} · 回合 {game.round}/{data.ROUNDS} · "
        f"合方 {game.fusions} 次（含调和 {game.fusions_with_harmonizer}）· 攻心 {game.heart_attacks} 次")
    return game
