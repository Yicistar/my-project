"""回合状态机：把 rules.py 的判定串成 rules-v1.md 的 11 步流程。

设计原则：
- UI / headless / 模拟器都只通过这里的公开方法改状态；
- 所有随机走 self.rng，同种子完全可复现；
- 每个动作都产出 Event，UI 逐条播放。
"""
from __future__ import annotations

import copy
import random
from enum import Enum

from . import data, formulas, rules
from .models import Card, EnvCard, Event, Snapshot


class IllegalAction(Exception):
    """非法操作：UI 捕获后提示，不崩游戏。"""


class Phase(str, Enum):
    MULLIGAN = "mulligan"
    PLAYING = "playing"
    DISCARD = "discard"
    OVER = "over"


class Game:
    def __init__(
        self,
        seed: int | None = None,
        inline_mulligan: bool = False,
        constitution: str | None = None,
    ) -> None:
        data.validate_data()
        if constitution is not None and constitution not in data.CONSTITUTIONS:
            raise ValueError(f"未知体质：{constitution}")
        self.seed = seed
        self.inline_mulligan = inline_mulligan
        self.constitution = data.CONSTITUTIONS.get(constitution)
        self.max_hp = data.MAX_HP + (self.constitution.max_hp_delta if self.constitution else 0)
        self.initial_hand = data.INITIAL_HAND + (
            self.constitution.initial_hand_delta if self.constitution else 0
        )
        self.rng = random.Random(seed)

        self.round = 0
        self.phase = Phase.OVER
        self.hp = self.max_hp
        self.syndrome = 0
        self.toxin = 0
        self.constitution_triggered = False
        self.taboo_triggered = False
        self.round_cards: set[str] = set()
        self.death_cause: str | None = None
        self.death_pair: tuple[str, str] | None = None
        self.hand: list[Card] = []
        self.deck: list[Card] = []
        self.discard: list[Card] = []
        self.ap = 0
        self.fusion_used = False
        self.mulligans_left = 0
        self.env: EnvCard | None = None
        self.played: list[Card] = []
        self.fusion_card: Card | None = None
        self.fusion_pending: list[Card] = []
        self.next_ap_bonus = 0
        self.next_draw_bonus = 0
        self.next_heal_bonus = 0
        self.next_taboo_immune = False
        self.round_formula: str | None = None
        self.round_cover_bonus = 0
        self.round_env_damage_reduction = 0
        self.round_heart_damage_reduction = 0
        self.round_syndrome_block = False
        self.round_taboo_immune = False
        self.round_no_heart_attack = False
        self.events: list[Event] = []
        self.over = False
        self.won = False
        self.fusions = 0
        self.fusions_with_harmonizer = 0
        self.heart_attacks = 0

        self.schedule = self._build_schedule()
        self._setup()

    # ---------- 开局 ----------
    def _build_schedule(self) -> list[EnvCard]:
        envs: list[EnvCard] = []
        # 阶段 1：风寒袭表固定，池里先移出它，剩 3 张不放回抽 2
        envs.append(data.ENV_BY_NAME[data.FIXED_ROUNDS[1]])
        pool1 = [data.ENV_BY_NAME[n] for n in data.STAGE_POOLS[1] if n != data.FIXED_ROUNDS[1]]
        self.rng.shuffle(pool1)
        envs.extend(pool1[:2])
        # 阶段 2：固定牌不在池内，池 4 抽 2
        envs.append(data.ENV_BY_NAME[data.FIXED_ROUNDS[4]])
        pool2 = [data.ENV_BY_NAME[n] for n in data.STAGE_POOLS[2]]
        self.rng.shuffle(pool2)
        envs.extend(pool2[:2])
        # 阶段 3：同上
        envs.append(data.ENV_BY_NAME[data.FIXED_ROUNDS[7]])
        pool3 = [data.ENV_BY_NAME[n] for n in data.STAGE_POOLS[3]]
        self.rng.shuffle(pool3)
        envs.extend(pool3[:2])
        assert len(envs) == data.ROUNDS
        return envs

    def _setup(self) -> None:
        self.deck = list(data.DECK)
        self.rng.shuffle(self.deck)
        # 初始保底：先抽 1 张匹配第 1 回合环境的牌（解表散寒/止咳化痰），再随机发 5 张
        match = [
            i
            for i, card in enumerate(self.deck)
            if {"解表散寒", "止咳化痰"} & set(card.effects)
        ]
        if not match:  # 28 张里不可能没有，留作断言
            raise RuntimeError("牌库里找不到匹配第 1 回合环境的牌")
        chosen = self.deck.pop(self.rng.choice(match))
        self.hand = [chosen]
        for _ in range(self.initial_hand - 1):
            self.hand.append(self.deck.pop())
        self.round = 1
        self._begin_round()
        if self.constitution:
            self._log(
                "constitution",
                f"体质：{self.constitution.title}；{self.constitution.desc} 代价：{self.constitution.downside}",
            )

    # ---------- 日志 ----------
    def _log(self, kind: str, text: str, value: int = 0) -> None:
        self.events.append(Event(kind, text, value))

    # ---------- 回合开始 ----------
    def _begin_round(self) -> None:
        self.env = self.schedule[self.round - 1]
        self.ap = 0
        self.played = []
        self.constitution_triggered = False
        self.taboo_triggered = False
        self.round_cards = set()
        self.fusion_card = None
        self.fusion_pending = []
        self.round_formula = None
        self.round_cover_bonus = 0
        self.round_env_damage_reduction = 0
        self.round_heart_damage_reduction = 0
        self.round_syndrome_block = False
        self.round_taboo_immune = False
        self.round_no_heart_attack = False
        self.mulligans_left = data.MULLIGANS
        tag = "（强化）" if self.env.enhanced else ""
        self._log("round", f"第 {self.round} 回合 · {self.env.name}{tag}")
        self._draw(1)
        if self.next_draw_bonus:
            n = self.next_draw_bonus
            self.next_draw_bonus = 0
            self._draw(n)
            self._log("draw", f"方效：回合开始额外抽 {n} 张牌")
        if self.next_heal_bonus:
            n = self.next_heal_bonus
            self.next_heal_bonus = 0
            gained = self._heal(n)
            self._log("heal", f"方效：回合开始回复 {gained} 点生命", gained)
        if self.next_taboo_immune:
            self.next_taboo_immune = False
            self.round_taboo_immune = True
            self._log("bonus", "方效：本回合免疫误治")
        if self.inline_mulligan:
            self.phase = Phase.PLAYING
            self._grant_ap()
        else:
            self.phase = Phase.MULLIGAN

    def _grant_ap(self) -> None:
        self.ap = data.AP_PER_ROUND + self.next_ap_bonus
        if self.next_ap_bonus:
            self._log("ap", f"方效：本回合额外 +{self.next_ap_bonus} 行动点")
            self.next_ap_bonus = 0
        self._log("ap", f"获得 {self.ap} 点行动点")

    def _draw(self, n: int = 1) -> None:
        for _ in range(n):
            if not self.deck:
                if self.discard:
                    self.deck = list(self.discard)
                    self.discard.clear()
                    self.rng.shuffle(self.deck)
                    self._log("draw", f"牌库抽空，弃牌堆 {len(self.deck)} 张洗回")
                else:
                    self._log("draw", "牌库与弃牌堆都空了，本次抽牌跳过")
                    return
            self.hand.append(self.deck.pop())

    # ---------- 换牌 ----------
    def mulligan(self, index: int) -> None:
        allowed = self.phase is Phase.MULLIGAN or (
            self.inline_mulligan and self.phase is Phase.PLAYING
        )
        if not allowed:
            raise IllegalAction("当前不是换牌窗口")
        if self.fusion_card is not None:
            raise IllegalAction("合方牌要先打出去")
        if self.mulligans_left <= 0:
            raise IllegalAction("本回合换牌次数已用完")
        if not 0 <= index < len(self.hand):
            raise IllegalAction("手牌序号越界")
        card = self.hand.pop(index)
        self.discard.append(card)
        self.mulligans_left -= 1
        self._log("mulligan", f"弃掉 {card.name}，再抽 1 张")
        self._draw(1)

    def start_playing(self) -> None:
        if self.phase is Phase.MULLIGAN:
            self.phase = Phase.PLAYING
            self._grant_ap()
            return
        if self.inline_mulligan and self.phase is Phase.PLAYING:
            return
        raise IllegalAction("当前不是换牌窗口")

    # ---------- 出牌 ----------
    def play(self, index: int) -> None:
        if self.phase is not Phase.PLAYING:
            raise IllegalAction("当前不能出牌")
        if self.fusion_card is not None:
            raise IllegalAction("合方牌必须先打出")
        if self.ap < 1:
            raise IllegalAction("行动点不足")
        if not 0 <= index < len(self.hand):
            raise IllegalAction("手牌序号越界")
        card = self.hand.pop(index)
        self.played.append(card)
        self.ap -= 1
        pair = self._forbidden_pair(card.name)
        self.round_cards.add(card.name)
        if pair:
            self._die_forbidden(pair)
            return
        penalty = self._heat_penalty(card)
        self.toxin += card.toxin + penalty
        self._log("play", f"打出 {card}")
        if penalty:
            self._log("toxin", f"阳虚：清热牌额外 +{penalty} 药毒 → {self.toxin}")
        self._constitution_after_play(card)
        self._taboo_check(card)

    def _formula_parts(self, indices):
        idx = list(indices)
        if len(idx) not in (2, 3, 4, 5):
            raise IllegalAction("配伍需要 2~5 张手牌")
        if len(set(idx)) != len(idx):
            raise IllegalAction("配伍选牌不能重复")
        if any(not (0 <= i < len(self.hand)) for i in idx):
            raise IllegalAction("手牌序号越界")
        picked = [self.hand[i] for i in idx]
        formula = formulas.exact_formula(picked)
        if formula is None:
            raise IllegalAction("所选药味不构成方剂或药对")
        ordered = [data.CARD_BY_NAME[name] for name in formula.cards]
        effects = tuple(sorted({effect for card in ordered for effect in card.effects}))
        return idx, formula, ordered, effects

    def fuse_formula(self, indices) -> None:
        """按方剂表配伍：药味集合必须精确匹配一首方或一个药对。"""
        if self.phase is not Phase.PLAYING:
            raise IllegalAction("当前不能配伍")
        if self.fusion_card is not None or self.fusion_used:
            raise IllegalAction("本局已经配伍过了")
        if self.ap < data.AP_PER_ROUND:
            raise IllegalAction("配伍需要 2 点行动点")
        idx, formula, ordered, effects = self._formula_parts(indices)
        toxin = self.fusion_toxin(ordered)
        tags = tuple(sorted({tag for card in ordered for tag in card.tags}))
        self.fusion_card = Card(
            name=formula.name,
            effects=effects,
            toxin=toxin,
            kind=formula.kind,
            tags=tags,
        )
        self.fusion_pending = ordered
        for i in sorted(idx, reverse=True):
            self.hand.pop(i)
        self.ap -= 1
        self.fusion_used = True
        self.fusions += 1
        if any(card.harmonizer for card in ordered):
            self.fusions_with_harmonizer += 1
        self._log(
            "fuse",
            f"配伍 {formula.name}（{formula.source}）：毒 {toxin}，标签 {'+'.join(effects)}，"
            f"方效「{formula.bonus_name}」",
        )

    def play_fusion(self) -> None:
        if self.fusion_card is None:
            raise IllegalAction("当前没有待打出的合方牌")
        if self.ap < 1:
            raise IllegalAction("行动点不足")
        card = self.fusion_card
        sources = list(self.fusion_pending)
        names = [source.name for source in sources]
        pair = self._forbidden_in(set(names) | self.round_cards)
        if pair:
            self.played.append(card)
            self.discard.extend(sources)
            self.fusion_pending = []
            self.fusion_card = None
            self.ap -= 1
            self.round_cards.update(names)
            self._die_forbidden(pair)
            return
        self.round_cards.update(names)
        self.played.append(card)
        self.discard.extend(self.fusion_pending)
        self.fusion_pending = []
        self.fusion_card = None
        self.ap -= 1
        self.toxin += card.toxin
        self._log("play", f"打出 {card}")
        formula = data.FORMULA_BY_NAME.get(card.name)
        if formula is not None:
            self._apply_formula_bonus_play(formula)
        self._constitution_after_play(card)
        self._taboo_check(card)
        if formula is not None:
            self._apply_formula_bonus_after_taboo(formula)

    def _covered(self, effect: str) -> bool:
        """本回合环境需要 effect，且已打出的牌带 effect。"""
        if self.env is None:
            return False
        return effect in self.env.effects and effect in rules.effects_of(self.played)

    def _heal(self, n: int) -> int:
        before = self.hp
        self.hp = min(self.max_hp, self.hp + n)
        return self.hp - before

    def _apply_formula_bonus_play(self, formula) -> None:
        """方效的打出时部分：即时结算、挂本回合标记、挂下回合收益。"""
        name = formula.name
        self.round_formula = name
        prefix = f"方效「{formula.bonus_name}」："

        def log(text: str) -> None:
            self._log("bonus", prefix + text)

        if name == "桂枝汤":
            self.next_ap_bonus += 1
            self.next_draw_bonus += 1
            self.next_heal_bonus += 1
            log("下回合开始行动点 +1、抽 1 张牌并回复 1 点生命")
        elif name == "真武汤":
            if self._covered("祛湿"):
                self.syndrome = max(0, self.syndrome - 1)
                gained = self._heal(1)
                log(f"已覆盖「祛湿」：清除 1 层证候并回复 {gained} 点生命")
        elif name == "附子汤":
            self.round_syndrome_block = True
            self.round_no_heart_attack = True
            log("本回合不增加证候，且药毒不攻心")
        elif name == "黄芪桂枝五物汤":
            self.round_taboo_immune = True
            self.next_ap_bonus += 1
            log("本回合免疫误治；下回合开始行动点 +1")
        elif name == "桂枝附子汤":
            if self._covered("解表散寒"):
                self.toxin = 0
                gained = self._heal(1)
                log(f"已覆盖「解表散寒」：药毒清零并回复 {gained} 点生命")
        elif name == "异功散":
            parts = []
            if self._covered("补气"):
                gained = self._heal(1)
                parts.append(f"回复 {gained} 点生命")
            if self._covered("祛湿"):
                self._draw(1)
                parts.append("抽 1 张牌")
            if parts:
                log("；".join(parts))
        elif name == "麻黄汤":
            self.round_cover_bonus += 1
            log("本回合覆盖数 +1（最高 2）")
        elif name == "麻杏石甘汤":
            if self._covered("清热"):
                self.toxin = max(0, self.toxin - 2)
                self.round_heart_damage_reduction += 1
                log("已覆盖「清热」：药毒 −2，本回合攻心伤害 −1")
        elif name == "二陈汤":
            if self._covered("止咳化痰"):
                self.syndrome = max(0, self.syndrome - 1)
                self._draw(1)
                log("已覆盖「止咳化痰」：清除 1 层证候并抽 1 张牌")
        elif name == "四君子汤":
            gained = self._heal(2)
            log(f"回复 {gained} 点生命")
        elif name == "苓桂术甘汤":
            if self._covered("祛湿"):
                self.next_draw_bonus += 2
                log("已覆盖「祛湿」：下回合开始抽 2 张牌")
        elif name == "甘草附子汤":
            self.round_env_damage_reduction += 1
            self.round_heart_damage_reduction += 1
            log("本回合受到的环境伤害 −1，攻心伤害 −1")
        elif name == "痛泻要方":
            parts = []
            if self.discard:
                back = self.discard.pop(self.rng.randrange(len(self.discard)))
                self.hand.append(back)
                parts.append(f"从弃牌堆取回「{back.name}」")
            if self._covered("祛湿"):
                gained = self._heal(1)
                parts.append(f"回复 {gained} 点生命")
            if parts:
                log("；".join(parts))
        elif name == "玉屏风散":
            self.round_taboo_immune = True
            log("本回合免疫误治")
        elif name == "三拗汤":
            if self._covered("止咳化痰"):
                self._draw(1)
                self.toxin = max(0, self.toxin - 1)
                log("已覆盖「止咳化痰」：抽 1 张牌，药毒 −1")
        elif name == "半夏散及汤":
            pass  # 误治撤销在 _taboo_check 之后结算
        elif name == "芍药甘草汤":
            self.round_env_damage_reduction += 1
            log("本回合受到的环境伤害 −1")
        elif name == "当归补血汤":
            self._draw(1)
            log("抽 1 张牌")
        elif name == "参附汤":
            n = 2 if self.hp * 2 < self.max_hp else 1
            gained = self._heal(n)
            log(f"回复 {gained} 点生命")
        elif name == "桔梗汤":
            if self._covered("止咳化痰"):
                self.toxin = max(0, self.toxin - 1)
                log("已覆盖「止咳化痰」：药毒 −1")
        elif name == "桂枝+白芍":
            self.round_taboo_immune = True
            log("本回合免疫误治")
        elif name == "麻黄+杏仁":
            if self._covered("止咳化痰"):
                self.next_draw_bonus += 1
                log("已覆盖「止咳化痰」：下回合开始抽 1 张牌")
        elif name == "麻黄+桂枝":
            if self._covered("解表散寒"):
                self._draw(1)
                log("已覆盖「解表散寒」：抽 1 张牌")
        elif name == "麻黄+石膏":
            if self._covered("清热"):
                self.next_ap_bonus += 1
                log("已覆盖「清热」：下回合开始行动点 +1")
        elif name == "半夏+陈皮":
            if self._covered("止咳化痰"):
                self.round_no_heart_attack = True
                log("已覆盖「止咳化痰」：本回合药毒不攻心")
        elif name == "人参+白术":
            if self._covered("补气"):
                self._draw(1)
                log("已覆盖「补气」：抽 1 张牌")
        elif name == "茯苓+白术":
            if self._covered("祛湿"):
                self.toxin = max(0, self.toxin - 1)
                log("已覆盖「祛湿」：药毒 −1")
        elif name == "黄芪+防风":
            pass  # 回合结束时看是否触发过误治
        elif name == "白术+防风":
            if self._covered("解表散寒"):
                self.next_taboo_immune = True
                log("已覆盖「解表散寒」：下回合免疫误治")
        elif name == "金银花+连翘":
            self.round_no_heart_attack = True
            self.toxin = max(0, self.toxin - 1)
            log("本回合药毒不攻心，且药毒 −1")
        elif name == "贝母+瓜蒌":
            if self.env is not None and "清热" in self.env.effects:
                self._draw(1)
                log("环境带「清热」需求：抽 1 张牌")
        elif name == "附子+白术":
            if self._covered("祛湿"):
                gained = self._heal(1)
                log(f"已覆盖「祛湿」：回复 {gained} 点生命")
        else:
            raise AssertionError(f"方效未实现：{name}")

    def _apply_formula_bonus_after_taboo(self, formula) -> None:
        """半夏散及汤：误治已经结算，再把这一层撤销。"""
        if formula.name == "半夏散及汤" and self.taboo_triggered:
            if self.syndrome > 0:
                self.syndrome -= 1
            self._draw(1)
            self._log("bonus", f"方效「{formula.bonus_name}」：撤销 1 层证候并抽 1 张牌")

    def _apply_formula_bonus_end(self, dmg: int) -> None:
        """方效的回合结束时部分：条件看本回合最终结果。"""
        name = self.round_formula
        if name == "玉屏风散" and dmg == 0:
            gained = self._heal(1)
            self._log("bonus", f"方效「益气固表」：未受环境伤害，回复 {gained} 点生命")
        elif name == "黄芪+防风" and not self.taboo_triggered:
            gained = self._heal(1)
            self._log("bonus", f"方效「益气固表」：未触发误治，回复 {gained} 点生命")

    # ---------- 结算 ----------
    def end_round(self) -> list[Event]:
        if self.phase is not Phase.PLAYING:
            raise IllegalAction("当前不能结束回合")
        if self.fusion_card is not None:
            raise IllegalAction("配伍牌还没打出，不能结束回合")
        start = len(self.events)

        cov = self.current_coverage()
        dmg = rules.damage(cov, self.syndrome)
        if self.round_env_damage_reduction:
            dmg = max(0, dmg - self.round_env_damage_reduction)
            self._log(
                "bonus",
                f"方效：环境伤害 −{self.round_env_damage_reduction} → {dmg}",
            )
        self.hp -= dmg
        self._log(
            "damage",
            f"环境伤害 {dmg}（覆盖 {cov}/2，证候 {self.syndrome}）→ 生命 {self.hp}",
            -dmg,
        )

        if rules.stacks_syndrome(self.env, cov, self.syndrome) and not self.round_syndrome_block:
            self.syndrome += 1
            self._log("syndrome", f"强化环境未全覆盖，叠 1 层证候 → {self.syndrome}")

        if rules.heart_attack_triggers(self.toxin) and not self.round_no_heart_attack:
            atk = rules.heart_attack_damage(cov, self.toxin)
            if self.round_heart_damage_reduction:
                atk = max(0, atk - self.round_heart_damage_reduction)
                self._log("bonus", f"方效：攻心伤害 −{self.round_heart_damage_reduction} → {atk}")
            self.hp -= atk
            self.heart_attacks += 1
            self.toxin = max(0, self.toxin - data.TOXIN_DECAY)
            self._log(
                "toxin",
                f"药毒攻心 {atk} 点，药毒剩 {self.toxin} → 生命 {self.hp}",
                -atk,
            )

        heal = rules.heal_amount(self.round)
        if heal and self.constitution:
            heal += self.constitution.heal_bonus
        if heal:
            before = self.hp
            self.hp = min(self.max_hp, self.hp + heal)
            self._log("heal", f"回合回血 {self.hp - before} → 生命 {self.hp}", self.hp - before)

        self._apply_formula_bonus_end(dmg)

        if self.hp <= 0:
            self.over = True
            self.won = False
            self.phase = Phase.OVER
            self._log("lose", f"生命 {self.hp} ≤ 0，失败")
        elif self.round >= data.ROUNDS:
            self.over = True
            self.won = True
            self.phase = Phase.OVER
            self._log("win", "第 9 回合结束仍存活，胜利")
        elif len(self.hand) > data.HAND_CAP:
            self.phase = Phase.DISCARD
            self._log(
                "discard",
                f"手牌 {len(self.hand)} 张，超过上限 {data.HAND_CAP}，请弃 {len(self.hand) - data.HAND_CAP} 张",
            )
        else:
            self._advance_round()
        return self.events[start:]

    def discard_hand(self, indices) -> list[Event]:
        if self.phase is not Phase.DISCARD:
            raise IllegalAction("当前不是弃牌阶段")
        need = len(self.hand) - data.HAND_CAP
        idx = sorted(set(indices))
        if len(idx) != need:
            raise IllegalAction(f"需要弃 {need} 张，实际选了 {len(idx)} 张")
        if any(not (0 <= i < len(self.hand)) for i in idx):
            raise IllegalAction("手牌序号越界")
        start = len(self.events)
        for i in reversed(idx):
            card = self.hand.pop(i)
            self.discard.append(card)
            self._log("discard", f"弃掉 {card.name}")
        self._advance_round()
        return self.events[start:]

    def _advance_round(self) -> None:
        if self.round >= data.ROUNDS:
            return
        self.round += 1
        self._begin_round()

    # ---------- 查询 ----------
    def _forbidden_pair(self, name: str, existing=None) -> tuple[str, str] | None:
        pool = self.round_cards if existing is None else set(existing)
        hits = data.FORBIDDEN_BY_NAME.get(name, set()) & pool
        if not hits:
            return None
        return tuple(sorted((name, sorted(hits)[0])))

    def _forbidden_in(self, names) -> tuple[str, str] | None:
        pool = set(names)
        for name in sorted(pool):
            hits = data.FORBIDDEN_BY_NAME.get(name, set()) & pool
            if hits:
                return tuple(sorted((name, sorted(hits)[0])))
        return None

    def _die_forbidden(self, pair: tuple[str, str]) -> None:
        self.hp = 0
        self.over = True
        self.won = False
        self.phase = Phase.OVER
        self.death_cause = "forbidden"
        self.death_pair = pair
        self._log("forbidden", f"十八反：{pair[0]} 与 {pair[1]} 同用，毒发身亡")

    def _heat_penalty(self, card: Card) -> int:
        if self.constitution and self.constitution.heat_toxin and "清热" in card.effects:
            return self.constitution.heat_toxin
        return 0

    def fusion_toxin(self, cards) -> int:
        toxin = rules.fusion_toxin(cards)
        if self.constitution and self.constitution.heat_toxin:
            if "清热" in rules.effects_of(cards):
                toxin += self.constitution.heat_toxin
        return max(0, toxin)

    def _constitution_after_play(self, card: Card) -> None:
        constitution = self.constitution
        if constitution is None or self.constitution_triggered:
            return
        if constitution.damp_draw and "祛湿" in card.effects:
            before_hand = len(self.hand)
            self._draw(constitution.damp_draw)
            self.constitution_triggered = True
            self._log("draw", f"痰湿：祛湿牌触发，抽 1 张（手牌 {before_hand} → {len(self.hand)}）")
        elif constitution.qi_heal and "补气" in card.effects:
            before = self.hp
            self.hp = min(self.max_hp, self.hp + constitution.qi_heal)
            self.constitution_triggered = True
            self._log("heal", f"气虚：补气牌触发，回血 {self.hp - before} → 生命 {self.hp}", self.hp - before)

    def _taboo_check(self, card: Card) -> None:
        if self.taboo_triggered or self.env is None or not self.env.taboo:
            return
        if self.env.taboo not in card.tags:
            return
        if self.round_taboo_immune:
            return
        self.taboo_triggered = True
        if self.round_syndrome_block:
            self._log("taboo", f"误治：{card.name} 带「{self.env.taboo}」，但本回合不增加证候")
            return
        if self.syndrome < data.SYNDROME_CAP:
            self.syndrome += 1
            self._log(
                "taboo",
                f"误治：{card.name} 带「{self.env.taboo}」，加重{self.env.name} → 证候 {self.syndrome}",
            )
        else:
            self._log("taboo", f"误治：{card.name} 带「{self.env.taboo}」，但证候已满")

    def preview_card(self, index: int) -> rules.Preview:
        if not 0 <= index < len(self.hand):
            raise IllegalAction("手牌序号越界")
        card = self.hand[index]
        effects = set(rules.effects_of(self.played)) | set(card.effects)
        toxin = card.toxin + self._heat_penalty(card)
        return rules.preview(self.env, effects, self.syndrome, self.toxin + toxin)

    def current_coverage(self) -> int:
        """本回合当前覆盖数（含方效的覆盖加成，最高 2）。"""
        cov = rules.coverage(self.env, rules.effects_of(self.played))
        return min(2, cov + self.round_cover_bonus)

    def preview_formula(self, indices) -> rules.Preview:
        """按「现在配伍并打出这组牌」推演本回合结算；在副本上试算，不消耗行动点。"""
        preview, _ = self.preview_formula_detail(indices)
        return preview

    def preview_formula_detail(self, indices) -> tuple[rules.Preview, dict]:
        """预览 + 给贪心策略用的逐项增量（回血、抽牌、下回合挂账等）。"""
        _, formula, ordered, effects = self._formula_parts(indices)
        if (
            self.phase is Phase.PLAYING
            and self.ap >= data.AP_PER_ROUND
            and not self.fusion_used
            and self.fusion_card is None
        ):
            clone = copy.deepcopy(self)
            clone.fuse_formula(indices)
            clone.play_fusion()
            cov = clone.current_coverage()
            dmg = max(0, rules.damage(cov, clone.syndrome) - clone.round_env_damage_reduction)
            stacks = (
                rules.stacks_syndrome(clone.env, cov, clone.syndrome)
                and not clone.round_syndrome_block
            )
            if clone.round_no_heart_attack or not rules.heart_attack_triggers(clone.toxin):
                atk = 0
                toxin_after = clone.toxin
            else:
                atk = max(
                    0,
                    rules.heart_attack_damage(cov, clone.toxin)
                    - clone.round_heart_damage_reduction,
                )
                toxin_after = max(0, clone.toxin - data.TOXIN_DECAY)
            preview = rules.Preview(
                covered=cov,
                damage=dmg,
                stacks_syndrome=stacks,
                heart_attack=atk,
                toxin_after=toxin_after,
            )
            detail = {
                "hp_gain": clone.hp - self.hp,
                "hand_gain": len(clone.hand) - (len(self.hand) - len(formula.cards)),
                "syndrome_change": clone.syndrome - self.syndrome,
                "next_ap_gain": clone.next_ap_bonus - self.next_ap_bonus,
                "next_draw_gain": clone.next_draw_bonus - self.next_draw_bonus,
                "next_heal_gain": clone.next_heal_bonus - self.next_heal_bonus,
                "next_taboo_immune": clone.next_taboo_immune and not self.next_taboo_immune,
                "taboo_triggered": clone.taboo_triggered,
            }
            return preview, detail
        # 非出牌窗口（例如只有选牌预览时）至少给出不含方效的底数
        toxin = self.fusion_toxin(ordered)
        combined = set(rules.effects_of(self.played)) | set(effects)
        return rules.preview(self.env, combined, self.syndrome, self.toxin + toxin), {}

    def legal_actions(self) -> list[tuple]:
        acts: list[tuple] = []
        if self.phase is Phase.MULLIGAN:
            acts.extend(("mulligan", i) for i in range(len(self.hand)))
            acts.append(("start_playing",))
        elif self.phase is Phase.PLAYING:
            if self.fusion_card is not None:
                acts.append(("play_fusion",))
            else:
                if self.inline_mulligan and self.mulligans_left > 0:
                    acts.extend(("mulligan", i) for i in range(len(self.hand)))
                if self.ap >= 1:
                    acts.extend(("play", i) for i in range(len(self.hand)))
                if self.ap >= data.AP_PER_ROUND and not self.fusion_used and len(self.hand) >= 2:
                    acts.append(("fuse",))
                acts.append(("end_round",))
        elif self.phase is Phase.DISCARD:
            acts.append(("discard",))
        return acts

    def snapshot(self, event_tail: int = 8) -> Snapshot:
        return Snapshot(
            round=self.round,
            phase=self.phase.value,
            hp=self.hp,
            max_hp=self.max_hp,
            toxin=self.toxin,
            syndrome=self.syndrome,
            ap=self.ap,
            env=self.env,
            hand=tuple(self.hand),
            deck_size=len(self.deck),
            discard_size=len(self.discard),
            played=tuple(self.played),
            fusion_card=self.fusion_card,
            fusion_used=self.fusion_used,
            mulligans_left=self.mulligans_left,
            events=tuple(self.events[-event_tail:]),
            over=self.over,
            won=self.won,
        )
