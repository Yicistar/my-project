"""AI 策略：随机 + 贪心。

贪心只做"当回合最优"：枚举单张牌与 2~3 张合方（含丢标签方案），
按「预计环境伤害 + 攻心 + 残余毒」打分，打一张重算一次。
"""
from __future__ import annotations

import itertools
import random

from . import data, rules
from .engine import Game, IllegalAction, Phase


def _score(preview: rules.Preview) -> float:
    """分越高越好：少掉血、少攻心、少留毒。"""
    return -(preview.damage * 10.0) - (preview.heart_attack * 6.0) - preview.toxin_after * 0.6


def _forbidden(game: Game, cards) -> bool:
    """这些牌和本回合已用的牌是否构成十八反。"""
    names = set(game.round_cards)
    for card in cards:
        if data.FORBIDDEN_BY_NAME.get(card.name, set()) & names:
            return True
        names.add(card.name)
    return False


class RandomPolicy:
    """均匀随机策略，用来给模拟器做下限。"""

    def __init__(self, rng: random.Random | None = None, fusion_mode: str = "catalog") -> None:
        if fusion_mode not in ("catalog", "none"):
            raise ValueError(f"未知配伍模式：{fusion_mode}")
        self.rng = rng or random.Random(0)
        self.fusion_mode = fusion_mode

    def mulligan(self, game: Game) -> None:
        for _ in range(data.MULLIGANS):
            if game.phase is not Phase.MULLIGAN:
                break
            if game.mulligans_left <= 0:
                break
            if self.rng.random() < 0.5 and game.hand:
                game.mulligan(self.rng.randrange(len(game.hand)))
        if game.phase is Phase.MULLIGAN:
            game.start_playing()

    def play_turn(self, game: Game) -> None:
        guard = 0
        while game.phase is Phase.PLAYING:
            guard += 1
            if guard > 30:
                raise RuntimeError("随机策略没有收敛")
            acts = game.legal_actions()
            if not acts:
                break
            act = self.rng.choice(acts)
            if act[0] == "end_round":
                game.end_round()
                return
            if act[0] == "play":
                if _forbidden(game, [game.hand[act[1]]]):
                    game.end_round()
                    return
                game.play(act[1])
            elif act[0] == "play_fusion":
                game.play_fusion()
            elif act[0] == "fuse":
                if self.fusion_mode == "none":
                    game.end_round()
                    return
                hand_names = [card.name for card in game.hand]
                choices = [
                    formula
                    for formula in data.FORMULAS
                    if all(name in hand_names for name in formula.cards)
                ]
                if not choices:
                    game.end_round()
                    return
                formula = self.rng.choice(choices)
                idx = tuple(hand_names.index(name) for name in formula.cards)
                if _forbidden(game, [game.hand[i] for i in idx]):
                    game.end_round()
                    return
                game.fuse_formula(idx)
                continue

    def discard(self, game: Game) -> None:
        need = len(game.hand) - data.HAND_CAP
        idx = self.rng.sample(range(len(game.hand)), need)
        game.discard_hand(idx)


class GreedyPolicy:
    """当回合贪心：少掉血 > 少攻心 > 少留毒；配伍额外算手牌成本和方效。"""

    FUSION_COST = 1.5

    def __init__(self, fusion_mode: str = "catalog") -> None:
        if fusion_mode not in ("catalog", "none"):
            raise ValueError(f"未知配伍模式：{fusion_mode}")
        self.fusion_mode = fusion_mode

    def mulligan(self, game: Game) -> None:
        for _ in range(data.MULLIGANS):
            if game.phase is not Phase.MULLIGAN or game.mulligans_left <= 0:
                break
            if rules.coverage(game.env, rules.effects_of(game.hand)) >= 1:
                break
            env_effects = set(game.env.effects)

            def key(i: int) -> tuple:
                card = game.hand[i]
                covers = bool(set(card.effects) & env_effects)
                return (not covers, card.toxin, len(card.effects))

            game.mulligan(max(range(len(game.hand)), key=key))
        if game.phase is Phase.MULLIGAN:
            game.start_playing()

    def play_turn(self, game: Game) -> None:
        while game.phase is Phase.PLAYING:
            if game.fusion_card is not None:
                game.play_fusion()
                continue
            if game.ap <= 0:
                game.end_round()
                return
            base = rules.preview(
                game.env,
                rules.effects_of(game.played),
                game.syndrome,
                game.toxin,
            )
            best = self._best_action(game)
            if best is None or best[0] <= _score(base):
                game.end_round()
                return
            action = best[1]
            if action[0] == "play":
                game.play(action[1])
            else:
                game.fuse_formula(action[1])
                game.play_fusion()
        if game.phase is Phase.PLAYING:
            game.end_round()

    def _taboo_cost(self, game: Game, cards) -> float:
        if game.taboo_triggered or not game.env.taboo:
            return 0.0
        if any(game.env.taboo in card.tags for card in cards):
            return 4.0
        return 0.0

    def _best_action(self, game: Game):
        played = rules.effects_of(game.played)
        best_single = None
        for i in range(len(game.hand)):
            card = game.hand[i]
            if _forbidden(game, [card]):
                continue
            score = _score(game.preview_card(i)) - self._taboo_cost(game, [card])
            if best_single is None or score > best_single[0]:
                best_single = (score, ("play", i))

        if self.fusion_mode != "none" and game.ap >= data.AP_PER_ROUND and not game.fusion_used:
            # 合方要和「2 点打两张牌」比，而不是和一张牌比，否则会无脑合方
            best_two = self._best_two_singles(game, played)
            best_fusion = self._best_fusion(game, played)
            if best_fusion is not None and (
                best_two is None or best_fusion[0] > best_two[0]
            ):
                return best_fusion
        return best_single

    def _best_two_singles(self, game: Game, played: frozenset[str]):
        best = None
        for i, j in itertools.combinations(range(len(game.hand)), 2):
            if _forbidden(game, [game.hand[i], game.hand[j]]):
                continue
            effects = played | set(game.hand[i].effects) | set(game.hand[j].effects)
            toxin = game.toxin + game.hand[i].toxin + game.hand[j].toxin
            score = _score(rules.preview(game.env, effects, game.syndrome, toxin))
            score -= self._taboo_cost(game, [game.hand[i], game.hand[j]])
            if best is None or score > best[0]:
                best = (score, ("play", i))
        return best

    @staticmethod
    def _bonus_value(detail: dict) -> float:
        """把预览里看不到的方效收益折成分数：回血、清证候、抽牌、下回合挂账。"""
        if not detail:
            return 0.0
        return (
            detail["hp_gain"] * 5.0
            - detail["syndrome_change"] * 6.0
            + detail["hand_gain"] * 1.5
            + detail["next_ap_gain"] * 4.0
            + detail["next_draw_gain"] * 1.2
            + detail["next_heal_gain"] * 2.5
            + (1.0 if detail["next_taboo_immune"] else 0.0)
        )

    def _best_catalog(self, game: Game):
        best = None
        hand_names = [card.name for card in game.hand]
        for formula in data.FORMULAS:
            if not all(name in hand_names for name in formula.cards):
                continue
            idx = tuple(hand_names.index(name) for name in formula.cards)
            cards = [game.hand[i] for i in idx]
            if _forbidden(game, cards):
                continue
            preview, detail = game.preview_formula_detail(idx)
            taboo_cost = self._taboo_cost(game, cards)
            if detail and not (detail["taboo_triggered"] and not game.taboo_triggered):
                taboo_cost = 0.0
            score = (
                _score(preview)
                - self.FUSION_COST
                - taboo_cost
                + self._bonus_value(detail)
            )
            if best is None or score > best[0]:
                best = (score, ("formula", idx))
        return best

    def _best_fusion(self, game: Game, played: frozenset[str]):
        return self._best_catalog(game)

    def discard(self, game: Game) -> None:
        need = len(game.hand) - data.HAND_CAP
        env_effects = set(game.env.effects)

        def value(i: int) -> tuple:
            card = game.hand[i]
            covers = len(set(card.effects) & env_effects)
            return (covers, -card.toxin, len(card.effects))

        idx = sorted(range(len(game.hand)), key=value)[:need]
        game.discard_hand(idx)


def make_policy(name: str, rng: random.Random | None = None, fusion_mode: str = "catalog"):
    if fusion_mode not in ("catalog", "none"):
        raise ValueError(f"未知配伍模式：{fusion_mode}")
    if name == "random":
        return RandomPolicy(rng, fusion_mode=fusion_mode)
    if name == "greedy":
        return GreedyPolicy(fusion_mode=fusion_mode)
    raise ValueError(f"未知策略：{name}")
