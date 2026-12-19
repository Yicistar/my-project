"""数据模型：卡牌、环境、事件、预览、快照。

这一层只描述"是什么"，不含任何规则判定；规则在 rules.py，流程在 engine.py。
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Card:
    """一张药牌 / 调和牌 / 峻药，或运行时生成的合方牌。"""

    name: str
    effects: tuple[str, ...]
    toxin: int
    kind: str  # "功效" | "调和" | "峻药" | "合方"
    harmonizer: bool = False  # 只有甘草/生姜/大枣/蜂蜜为 True，合方时降毒
    tags: tuple[str, ...] = ()  # 药性标签：寒凉/辛温/温补/滋腻/峻猛/渗利

    def __str__(self) -> str:
        tags = "+".join(self.effects)
        return f"{self.name}[{tags}]毒{self.toxin}"


@dataclass(frozen=True)
class EnvCard:
    """一张环境牌：2 个症状，每个症状对应 1 个功效。"""

    name: str
    symptoms: tuple[tuple[str, str], ...]  # ((症状名, 功效), ...)
    enhanced: bool
    stage: int
    taboo: str | None = None  # 本环境忌用的药性标签

    @property
    def effects(self) -> tuple[str, ...]:
        return tuple(effect for _, effect in self.symptoms)


@dataclass(frozen=True)
class Constitution:
    """开局体质：一个规则型被动 + 一个明确代价。"""

    name: str
    title: str
    desc: str
    downside: str
    max_hp_delta: int = 0
    initial_hand_delta: int = 0
    heal_bonus: int = 0
    heat_toxin: int = 0
    damp_draw: int = 0
    qi_heal: int = 0


@dataclass(frozen=True)
class Formula:
    """一首固定方剂或固定药对：药味、出处、独有的方效都写死。"""

    name: str
    cards: tuple[str, ...]  # 精确药味集合，按展示顺序
    source: str
    kind: str = "方剂"  # "方剂" | "药对"
    note: str = ""
    bonus_name: str = ""  # 方效名，如「啜粥温覆」
    bonus_text: str = ""  # 方效规则文本，打出配伍牌时自动结算


@dataclass
class Event:
    """一条给玩家看的结算事件，UI 和 headless 共用。"""

    kind: str  # round/draw/mulligan/play/fuse/damage/syndrome/toxin/heal/judge/discard/win/lose
    text: str
    value: int = 0


@dataclass
class Preview:
    """出牌前展示的对证预览，信息完全明示。"""

    covered: int
    damage: int
    stacks_syndrome: bool
    heart_attack: int
    toxin_after: int


@dataclass
class Snapshot:
    """给 UI 只读使用的当前状态快照。"""

    round: int
    phase: str
    hp: int
    max_hp: int
    toxin: int
    syndrome: int
    ap: int
    env: EnvCard | None
    hand: tuple[Card, ...] = field(default_factory=tuple)
    deck_size: int = 0
    discard_size: int = 0
    played: tuple[Card, ...] = field(default_factory=tuple)
    fusion_card: Card | None = None
    fusion_used: bool = False
    mulligans_left: int = 0
    events: tuple[Event, ...] = field(default_factory=tuple)
    over: bool = False
    won: bool = False
