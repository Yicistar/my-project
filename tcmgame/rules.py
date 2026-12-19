"""规则层：纯函数、无状态、无 I/O。

所有数值来自 rules-v1.md；这里只做判定，不负责"什么时候调用"。
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

from .data import HEAL_ROUNDS, SYNDROME_CAP, TOXIN_DECAY, TOXIN_THRESHOLD
from .models import Card, EnvCard, Preview


def effects_of(cards: Iterable[Card]) -> frozenset[str]:
    """多张牌的标签并集（去重）。"""
    out: set[str] = set()
    for card in cards:
        out.update(card.effects)
    return frozenset(out)


def coverage(env: EnvCard, effects: Iterable[str]) -> int:
    """本回合覆盖了几个症状（0~2）。

    按"症状"计数，不按标签种类计数：风热犯肺两个症状都是清热，
    一张清热牌也能覆盖 2 个症状。
    """
    effect_set = frozenset(effects)
    return sum(1 for _, effect in env.symptoms if effect in effect_set)


def covered_symptom_indices(env: EnvCard, effects: Iterable[str]) -> list[int]:
    effect_set = frozenset(effects)
    return [i for i, (_, effect) in enumerate(env.symptoms) if effect in effect_set]


def damage(cov: int, syndrome: int) -> int:
    """环境伤害：全覆盖 0；部分对证 2+L；未响应 3+L。"""
    if cov >= 2:
        return 0
    if cov == 1:
        return 2 + syndrome
    return 3 + syndrome


def stacks_syndrome(env: EnvCard, cov: int, syndrome: int) -> bool:
    """强化环境且没做到全覆盖，才叠证候；已满 2 层不再叠。"""
    return bool(env.enhanced) and cov <= 1 and syndrome < SYNDROME_CAP


def heart_attack_triggers(toxin: int) -> bool:
    return toxin >= TOXIN_THRESHOLD


def heart_attack_damage(cov: int, toxin: int) -> int:
    """药毒攻心：毒 ≥3 时，未响应 2 血，已响应 1 血。"""
    if toxin < TOXIN_THRESHOLD:
        return 0
    return 2 if cov == 0 else 1


def fusion_toxin(cards: Sequence[Card]) -> int:
    """配伍毒 = 参与牌毒最大值 − 调和牌张数，最低 0。"""
    if not cards:
        raise ValueError("配伍至少要 1 张牌")
    harmonizers = sum(1 for card in cards if card.harmonizer)
    return max(0, max(card.toxin for card in cards) - harmonizers)


def heal_amount(round_no: int) -> int:
    return HEAL_ROUNDS.get(round_no, 0)


def preview(env: EnvCard, effects: Iterable[str], syndrome: int, toxin: int) -> Preview:
    """出牌前的对证预览。toxin 传入的是"包含将要打出的牌之后"的毒值。"""
    cov = coverage(env, effects)
    return Preview(
        covered=cov,
        damage=damage(cov, syndrome),
        stacks_syndrome=stacks_syndrome(env, cov, syndrome),
        heart_attack=heart_attack_damage(cov, toxin),
        toxin_after=max(0, toxin - TOXIN_DECAY) if toxin >= TOXIN_THRESHOLD else toxin,
    )
