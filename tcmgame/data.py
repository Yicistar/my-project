"""静态数据：28 张牌、9 张环境、阶段池、数值常量。

规则来源：workspace 根目录的 rules-v1.md。改数值只改这里，其它层不许写死数字。
"""
from __future__ import annotations

from dataclasses import replace

from .models import Card, Constitution, EnvCard, Formula

# ---------- 全局数值 ----------
MAX_HP = 18  # v1.4：24 → 18，最优打法胜率从 100% 压到 83%
ROUNDS = 9
INITIAL_HAND = 6
HAND_CAP = 7
MULLIGANS = 2
AP_PER_ROUND = 2
HEAL_ROUNDS: dict[int, int] = {3: 1, 6: 1}

CONSTITUTIONS: dict[str, Constitution] = {
    "阳虚": Constitution(
        name="阳虚",
        title="阳虚 · 怕冷",
        desc="第 3、6 回合回血 +1。",
        downside="每张带清热的牌额外 +1 药毒（合方按 1 张算）；生命上限 -2。",
        max_hp_delta=-2,
        heal_bonus=1,
        heat_toxin=1,
    ),
    "痰湿": Constitution(
        name="痰湿",
        title="痰湿 · 重浊",
        desc="每回合第一张祛湿牌打出后抽 1 张。",
        downside="生命上限 -3。",
        max_hp_delta=-3,
        damp_draw=1,
    ),
    "气虚": Constitution(
        name="气虚",
        title="气虚 · 乏力",
        desc="每回合第一张补气牌打出后回 2 血。",
        downside="初始手牌 -1。",
        initial_hand_delta=-1,
        qi_heal=2,
    ),
}
TOXIN_THRESHOLD = 3
TOXIN_DECAY = 3
SYNDROME_CAP = 2

EFFECTS = ("解表散寒", "清热", "祛湿", "止咳化痰", "补气", "调和")

# ---------- 28 张牌 ----------
def _card(name: str, effects: tuple[str, ...], toxin: int, kind: str, harmonizer: bool = False) -> Card:
    return Card(name=name, effects=effects, toxin=toxin, kind=kind, harmonizer=harmonizer)


DECK: tuple[Card, ...] = (
    # 功效牌 20 张（毒 0~1）
    _card("桂枝", ("解表散寒", "调和"), 0, "功效"),
    _card("紫苏叶", ("解表散寒",), 0, "功效"),
    _card("荆芥", ("解表散寒",), 0, "功效"),
    _card("防风", ("解表散寒",), 0, "功效"),
    _card("金银花", ("清热",), 0, "功效"),
    _card("连翘", ("清热",), 0, "功效"),
    _card("黄芩", ("清热",), 1, "功效"),
    _card("石膏", ("清热",), 0, "功效"),
    _card("茯苓", ("祛湿",), 0, "功效"),
    _card("白术", ("祛湿", "补气"), 0, "功效"),
    _card("藿香", ("祛湿",), 0, "功效"),
    _card("杏仁", ("止咳化痰",), 1, "功效"),
    _card("桔梗", ("止咳化痰",), 0, "功效"),
    _card("陈皮", ("止咳化痰", "调和"), 0, "功效"),
    _card("人参", ("补气",), 0, "功效"),
    _card("黄芪", ("补气",), 0, "功效"),
    _card("党参", ("补气",), 0, "功效"),
    _card("白芍", ("调和",), 0, "功效"),
    _card("当归", ("调和",), 0, "功效"),
    _card("酸枣仁", ("调和",), 0, "功效"),
    # 调和牌 4 张（毒 0；合方时降毒）
    _card("甘草", ("调和",), 0, "调和", harmonizer=True),
    _card("生姜", ("调和",), 0, "调和", harmonizer=True),
    _card("大枣", ("调和",), 0, "调和", harmonizer=True),
    _card("蜂蜜", ("调和",), 0, "调和", harmonizer=True),
    # 峻药 4 张（毒 2~3；附子、大黄已各补 1 个标签）
    _card("麻黄", ("解表散寒", "止咳化痰"), 2, "峻药"),
    _card("附子", ("补气", "解表散寒"), 3, "峻药"),
    _card("大黄", ("清热", "祛湿"), 2, "峻药"),
    _card("半夏", ("止咳化痰", "祛湿"), 2, "峻药"),
    # v1.9 反畏牌 8 张
    _card("海藻", ("祛湿", "止咳化痰"), 0, "功效"),
    _card("甘遂", ("祛湿",), 3, "峻药"),
    _card("大戟", ("祛湿",), 3, "峻药"),
    _card("芫花", ("祛湿",), 3, "峻药"),
    _card("五灵脂", ("调和",), 0, "功效"),
    _card("藜芦", ("祛湿",), 3, "峻药"),
    _card("瓜蒌", ("清热", "止咳化痰"), 0, "功效"),
    _card("贝母", ("清热", "止咳化痰"), 0, "功效"),
)

# 十八反（本牌库可触发 9 对；同回合服下即死）
EIGHTEEN_ANTAGONISM_PAIRS: tuple[tuple[str, str], ...] = (
    ("甘草", "海藻"),
    ("甘草", "甘遂"),
    ("甘草", "大戟"),
    ("甘草", "芫花"),
    ("藜芦", "人参"),
    ("藜芦", "白芍"),
    ("附子", "半夏"),
    ("附子", "瓜蒌"),
    ("附子", "贝母"),
)
# 十九畏（暂不生效，待定）
NINETEEN_FEAR_PAIRS: tuple[tuple[str, str], ...] = (
    ("人参", "五灵脂"),
)

FORBIDDEN_BY_NAME: dict[str, set[str]] = {}
for _a, _b in EIGHTEEN_ANTAGONISM_PAIRS:
    FORBIDDEN_BY_NAME.setdefault(_a, set()).add(_b)
    FORBIDDEN_BY_NAME.setdefault(_b, set()).add(_a)

FEAR_BY_NAME: dict[str, set[str]] = {}
for _a, _b in NINETEEN_FEAR_PAIRS:
    FEAR_BY_NAME.setdefault(_a, set()).add(_b)
    FEAR_BY_NAME.setdefault(_b, set()).add(_a)

# v1.8 药性标签：用于“误治加重”
CARD_TAGS: dict[str, tuple[str, ...]] = {
    "金银花": ("寒凉",),
    "连翘": ("寒凉",),
    "黄芩": ("寒凉",),
    "石膏": ("寒凉",),
    "大黄": ("寒凉", "峻猛"),
    "桂枝": ("辛温",),
    "紫苏叶": ("辛温",),
    "荆芥": ("辛温",),
    "防风": ("辛温",),
    "麻黄": ("辛温", "峻猛"),
    "藿香": ("辛温",),
    "陈皮": ("辛温",),
    "生姜": ("辛温",),
    "半夏": ("辛温", "峻猛"),
    "附子": ("辛温", "峻猛"),
    "白术": ("温补",),
    "人参": ("温补",),
    "黄芪": ("温补",),
    "党参": ("温补",),
    "甘草": ("温补",),
    "当归": ("温补",),
    "大枣": ("温补", "滋腻"),
    "蜂蜜": ("温补", "滋腻"),
    "茯苓": ("渗利",),
    "海藻": ("寒凉", "渗利"),
    "甘遂": ("寒凉", "峻猛"),
    "大戟": ("寒凉", "峻猛"),
    "芫花": ("辛温", "峻猛"),
    "五灵脂": ("辛温",),
    "藜芦": ("寒凉", "峻猛"),
    "瓜蒌": ("寒凉",),
    "贝母": ("寒凉",),
}
CARD_TAG_NAMES = ("寒凉", "辛温", "温补", "滋腻", "峻猛", "渗利")

DECK = tuple(replace(card, tags=CARD_TAGS.get(card.name, ())) for card in DECK)

CARD_BY_NAME = {card.name: card for card in DECK}


# ---------- 方剂表：20 首方 + 12 对（v1.11 方效） ----------
def _formula(
    name: str,
    cards: list[str],
    source: str,
    kind: str = "方剂",
    note: str = "",
) -> Formula:
    return Formula(
        name=name,
        cards=tuple(cards),
        source=source,
        kind=kind,
        note=note,
    )


FORMULAS: tuple[Formula, ...] = (
    # 5 味
    _formula(
        "桂枝汤",
        ["桂枝", "白芍", "生姜", "大枣", "甘草"],
        "《伤寒论》",
    ),
    _formula(
        "真武汤",
        ["附子", "茯苓", "白术", "生姜", "白芍"],
        "《伤寒论》",
    ),
    _formula(
        "附子汤",
        ["附子", "人参", "白术", "茯苓", "白芍"],
        "《伤寒论》",
    ),
    _formula(
        "黄芪桂枝五物汤",
        ["黄芪", "桂枝", "白芍", "生姜", "大枣"],
        "《金匮要略》",
    ),
    _formula(
        "桂枝附子汤",
        ["桂枝", "附子", "生姜", "大枣", "甘草"],
        "《伤寒论》",
    ),
    _formula(
        "异功散",
        ["人参", "白术", "茯苓", "甘草", "陈皮"],
        "《小儿药证直诀》",
    ),
    # 4 味
    _formula(
        "麻黄汤",
        ["麻黄", "桂枝", "杏仁", "甘草"],
        "《伤寒论》",
    ),
    _formula(
        "麻杏石甘汤",
        ["麻黄", "石膏", "杏仁", "甘草"],
        "《伤寒论》",
    ),
    _formula(
        "二陈汤",
        ["半夏", "陈皮", "茯苓", "甘草"],
        "《太平惠民和剂局方》",
    ),
    _formula(
        "四君子汤",
        ["人参", "白术", "茯苓", "甘草"],
        "《太平惠民和剂局方》",
    ),
    _formula(
        "苓桂术甘汤",
        ["茯苓", "桂枝", "白术", "甘草"],
        "《金匮要略》",
    ),
    _formula(
        "甘草附子汤",
        ["附子", "白术", "桂枝", "甘草"],
        "《伤寒论》",
    ),
    _formula(
        "痛泻要方",
        ["白术", "白芍", "陈皮", "防风"],
        "《丹溪心法》",
    ),
    # 3 味
    _formula(
        "玉屏风散",
        ["黄芪", "白术", "防风"],
        "《医方类聚》",
    ),
    _formula(
        "三拗汤",
        ["麻黄", "杏仁", "甘草"],
        "《太平惠民和剂局方》",
    ),
    _formula(
        "半夏散及汤",
        ["半夏", "桂枝", "甘草"],
        "《伤寒论》",
    ),
    # 2 味
    _formula(
        "芍药甘草汤",
        ["白芍", "甘草"],
        "《伤寒论》",
    ),
    _formula(
        "当归补血汤",
        ["黄芪", "当归"],
        "《内外伤辨惑论》",
    ),
    _formula(
        "参附汤",
        ["人参", "附子"],
        "《正体类要》",
    ),
    _formula(
        "桔梗汤",
        ["桔梗", "甘草"],
        "《伤寒论》",
    ),
    # 药对（方剂内固定配伍）
    _formula(
        "桂枝+白芍",
        ["桂枝", "白芍"],
        "《伤寒论》桂枝汤",
        kind="药对",
    ),
    _formula(
        "麻黄+杏仁",
        ["麻黄", "杏仁"],
        "《伤寒论》麻黄汤",
        kind="药对",
    ),
    _formula(
        "麻黄+桂枝",
        ["麻黄", "桂枝"],
        "《伤寒论》麻黄汤",
        kind="药对",
    ),
    _formula(
        "麻黄+石膏",
        ["麻黄", "石膏"],
        "《伤寒论》麻杏石甘汤",
        kind="药对",
    ),
    _formula(
        "半夏+陈皮",
        ["半夏", "陈皮"],
        "《太平惠民和剂局方》二陈汤",
        kind="药对",
    ),
    _formula(
        "人参+白术",
        ["人参", "白术"],
        "《太平惠民和剂局方》四君子汤",
        kind="药对",
    ),
    _formula(
        "茯苓+白术",
        ["茯苓", "白术"],
        "《太平惠民和剂局方》四君子汤",
        kind="药对",
    ),
    _formula(
        "黄芪+防风",
        ["黄芪", "防风"],
        "《医方类聚》玉屏风散",
        kind="药对",
    ),
    _formula(
        "白术+防风",
        ["白术", "防风"],
        "《医方类聚》玉屏风散",
        kind="药对",
    ),
    _formula(
        "金银花+连翘",
        ["金银花", "连翘"],
        "《温病条辨》银翘散",
        kind="药对",
    ),
    _formula(
        "贝母+瓜蒌",
        ["贝母", "瓜蒌"],
        "《医学心悟》贝母瓜蒌散",
        kind="药对",
    ),
    _formula(
        "附子+白术",
        ["附子", "白术"],
        "《伤寒论》真武汤",
        kind="药对",
    ),
)


# ---------- 方效表：32 条配方各一条唯一增益（v1.11） ----------
FORMULA_BONUSES: dict[str, tuple[str, str]] = {
    # 5 味
    "桂枝汤": ("啜粥温覆", "下回合开始额外获得 1 点行动点、抽 1 张牌并回复 1 点生命。"),
    "真武汤": ("温阳利水", "本回合结束时若已覆盖「祛湿」，清除 1 层证候并回复 1 点生命。"),
    "附子汤": ("温经助阳", "本回合不增加证候，且本回合药毒不攻心。"),
    "黄芪桂枝五物汤": ("和血通痹", "本回合免疫误治；下回合开始额外获得 1 点行动点。"),
    "桂枝附子汤": ("温经散寒", "本回合结束时若已覆盖「解表散寒」，药毒清零并回复 1 点生命。"),
    "异功散": ("行气化滞", "本回合结束时若已覆盖「补气」则回复 1 点生命；若已覆盖「祛湿」则抽 1 张牌。"),
    # 4 味
    "麻黄汤": ("发汗解表", "本回合覆盖数 +1（最高 2）。"),
    "麻杏石甘汤": ("辛凉清肺", "若本回合已覆盖「清热」，药毒 −2，且本回合攻心伤害 −1。"),
    "二陈汤": ("燥湿化痰", "本回合结束时若已覆盖「止咳化痰」，清除 1 层证候并抽 1 张牌。"),
    "四君子汤": ("益气健脾", "回复 2 点生命。"),
    "苓桂术甘汤": ("温阳化饮", "本回合结束时若已覆盖「祛湿」，下回合开始抽 2 张牌。"),
    "甘草附子汤": ("缓急止痛", "本回合受到的环境伤害 −1，攻心伤害 −1。"),
    "痛泻要方": ("补脾柔肝", "本回合结束时从弃牌堆随机取回 1 张牌；若已覆盖「祛湿」，再回复 1 点生命。"),
    # 3 味
    "玉屏风散": ("益气固表", "本回合免疫误治；本回合结束时若未受到环境伤害，回复 1 点生命。"),
    "三拗汤": ("宣肺平喘", "本回合结束时若已覆盖「止咳化痰」，抽 1 张牌、药毒 −1。"),
    "半夏散及汤": ("散寒通阳", "本回合若触发误治，撤销该层证候并抽 1 张牌。"),
    # 2 味方
    "芍药甘草汤": ("缓急止痛", "本回合受到的环境伤害 −1。"),
    "当归补血汤": ("补气生血", "立即抽 1 张牌。"),
    "参附汤": ("回阳固脱", "生命低于上限一半时回复 2 点，否则回复 1 点。"),
    "桔梗汤": ("宣肺利咽", "本回合已覆盖「止咳化痰」时，药毒 −1。"),
    # 药对
    "桂枝+白芍": ("调和营卫", "本回合免疫误治。"),
    "麻黄+杏仁": ("宣肺平喘", "本回合结束时若已覆盖「止咳化痰」，下回合开始抽 1 张牌。"),
    "麻黄+桂枝": ("发汗解表", "本回合已覆盖「解表散寒」时，抽 1 张牌。"),
    "麻黄+石膏": ("辛凉宣泄", "本回合已覆盖「清热」时，下回合开始额外获得 1 点行动点。"),
    "半夏+陈皮": ("燥湿化痰", "本回合已覆盖「止咳化痰」时，本回合药毒不攻心。"),
    "人参+白术": ("益气健脾", "本回合已覆盖「补气」时，抽 1 张牌。"),
    "茯苓+白术": ("健脾渗湿", "本回合已覆盖「祛湿」时，药毒 −1。"),
    "黄芪+防风": ("益气固表", "本回合结束时若未触发误治，回复 1 点生命。"),
    "白术+防风": ("健脾祛风", "本回合已覆盖「解表散寒」时，下回合免疫误治。"),
    "金银花+连翘": ("清热解毒", "本回合药毒不攻心，且药毒 −1。"),
    "贝母+瓜蒌": ("清热化痰", "本回合环境带「清热」需求时，抽 1 张牌。"),
    "附子+白术": ("温阳健脾", "本回合已覆盖「祛湿」时，回复 1 点生命。"),
}

FORMULAS = tuple(
    replace(formula, bonus_name=FORMULA_BONUSES[formula.name][0], bonus_text=FORMULA_BONUSES[formula.name][1])
    for formula in FORMULAS
)

FORMULA_BY_NAME: dict[str, Formula] = {formula.name: formula for formula in FORMULAS}
FORMULA_BY_CARDS: dict[frozenset[str], Formula] = {
    frozenset(formula.cards): formula for formula in FORMULAS
}


# ---------- 9 张环境 ----------
_ENVS: tuple[EnvCard, ...] = (
    # 阶段 1
    EnvCard("风寒袭表", (("恶寒", "解表散寒"), ("咳嗽", "止咳化痰")), False, 1),
    EnvCard("风热犯肺", (("发热", "清热"), ("咽痛", "清热")), False, 1),
    EnvCard("湿困脾胃", (("头身困重", "祛湿"), ("乏力", "补气")), False, 1),
    EnvCard("肺气不宣", (("鼻塞", "解表散寒"), ("胸闷", "调和")), False, 1),
    # 阶段 2
    EnvCard("寒湿困脾", (("恶寒", "解表散寒"), ("腹泻", "祛湿")), True, 2),
    EnvCard("痰热壅肺", (("咳嗽痰黄", "止咳化痰"), ("发热", "清热")), False, 2),
    EnvCard("气虚外感", (("恶风", "解表散寒"), ("气短", "补气")), False, 2),
    EnvCard("湿热中阻", (("口苦", "清热"), ("身重", "祛湿")), False, 2),
    EnvCard("肝郁脾虚", (("胁胀", "调和"), ("食少", "补气")), False, 2),
    # 阶段 3
    EnvCard("正虚邪陷", (("高热", "清热"), ("脉微", "补气")), True, 3),
    EnvCard("痰蒙清窍", (("神昏", "止咳化痰"), ("痰鸣", "祛湿")), False, 3),
    EnvCard("热极生风", (("高热", "清热"), ("抽搐", "调和")), False, 3),
    EnvCard("阳气暴脱", (("气短", "补气"), ("喘促", "止咳化痰")), False, 3),
    EnvCard("表寒里热", (("恶寒", "解表散寒"), ("发热", "清热")), False, 3),
)

ENV_TABOO: dict[str, str] = {
    "风寒袭表": "寒凉",
    "风热犯肺": "辛温",
    "湿困脾胃": "寒凉",
    "肺气不宣": "温补",
    "寒湿困脾": "寒凉",
    "痰热壅肺": "温补",
    "气虚外感": "峻猛",
    "湿热中阻": "温补",
    "肝郁脾虚": "峻猛",
    "正虚邪陷": "峻猛",
    "痰蒙清窍": "滋腻",
    "热极生风": "辛温",
    "阳气暴脱": "寒凉",
    "表寒里热": "温补",
}

_ENVS = tuple(replace(env, taboo=ENV_TABOO.get(env.name)) for env in _ENVS)

ENV_BY_NAME = {env.name: env for env in _ENVS}


# ---------- 阶段与固定回合 ----------
FIXED_ROUNDS: dict[int, str] = {
    1: "风寒袭表",
    4: "寒湿困脾",
    7: "正虚邪陷",
}

# 阶段池（阶段 1 的池里包含第 1 回合固定牌，抽之前要先移出）
STAGE_POOLS: dict[int, tuple[str, ...]] = {
    1: ("风寒袭表", "风热犯肺", "湿困脾胃", "肺气不宣"),
    2: ("痰热壅肺", "气虚外感", "湿热中阻", "肝郁脾虚"),
    3: ("痰蒙清窍", "热极生风", "阳气暴脱", "表寒里热"),
}


def validate_data() -> None:
    """启动自检：任何一条对不上就立刻炸，避免带着错数据跑。"""
    assert len(DECK) == 36, f"牌数应为 36，实际 {len(DECK)}"
    kinds = {}
    for card in DECK:
        kinds[card.kind] = kinds.get(card.kind, 0) + 1
    assert kinds.get("功效") == 24, f"功效牌应为 24，实际 {kinds.get('功效')}"
    assert kinds.get("调和") == 4, f"调和牌应为 4，实际 {kinds.get('调和')}"
    assert kinds.get("峻药") == 8, f"峻药应为 8，实际 {kinds.get('峻药')}"

    tag_total = sum(len(card.effects) for card in DECK)
    assert tag_total == 46, f"标签实例应为 46，实际 {tag_total}"

    harmonizers = {card.name for card in DECK if card.harmonizer}
    assert harmonizers == {"甘草", "生姜", "大枣", "蜂蜜"}, f"调和牌不对：{harmonizers}"

    for card in DECK:
        assert set(card.tags) <= set(CARD_TAG_NAMES), f"{card.name} 有未知药性标签：{card.tags}"

    for left, right in EIGHTEEN_ANTAGONISM_PAIRS:
        assert left in CARD_BY_NAME and right in CARD_BY_NAME, f"十八反牌不存在：{left}+{right}"
    for left, right in NINETEEN_FEAR_PAIRS:
        assert left in CARD_BY_NAME and right in CARD_BY_NAME, f"十九畏牌不存在：{left}+{right}"

    assert len(FORMULAS) == 32, f"方剂表应为 32 条，实际 {len(FORMULAS)}"
    assert sum(1 for formula in FORMULAS if formula.kind == "方剂") == 20
    assert sum(1 for formula in FORMULAS if formula.kind == "药对") == 12
    assert len(FORMULA_BY_NAME) == 32, "方名不能重复"
    assert len(FORMULA_BY_CARDS) == 32, "方剂/药对的药味集合不能重复"
    assert set(FORMULA_BONUSES) == set(FORMULA_BY_NAME), "方效表必须覆盖全部配方"
    seen_bonus: set[str] = set()
    for formula in FORMULAS:
        assert formula.source, f"{formula.name} 缺出处"
        assert formula.kind in ("方剂", "药对"), f"{formula.name} 类型无效"
        assert 2 <= len(formula.cards) <= 5, f"{formula.name} 药味数应在 2~5"
        assert len(set(formula.cards)) == len(formula.cards), f"{formula.name} 有重复药味"
        assert all(name in CARD_BY_NAME for name in formula.cards), f"{formula.name} 有牌库外的药"
        assert formula.bonus_name, f"{formula.name} 缺方效名"
        assert formula.bonus_text, f"{formula.name} 缺方效文本"
        assert formula.bonus_text not in seen_bonus, f"{formula.name} 的方效与其它配方重样"
        seen_bonus.add(formula.bonus_text)
        for i, left in enumerate(formula.cards):
            for right in formula.cards[i + 1:]:
                assert right not in FORBIDDEN_BY_NAME.get(left, set()), (
                    f"{formula.name} 含十八反：{left}+{right}"
                )

    # 每种功效至少有一张 0 毒牌
    for effect in EFFECTS:
        assert any(
            effect in card.effects and card.toxin == 0 for card in DECK
        ), f"功效 {effect} 没有 0 毒牌"

    assert len(_ENVS) == 14, f"环境应为 14 张（3 阶段共 14 张），实际 {len(_ENVS)}"
    combos = [tuple(sorted(env.effects)) for env in _ENVS]
    assert len(set(combos)) == len(combos), "环境功效组合不能重复：每个环境必须是一道不同的题"
    for env in _ENVS:
        assert env.taboo in CARD_TAG_NAMES, f"{env.name} 的忌用标签无效：{env.taboo}"
    for round_no, name in FIXED_ROUNDS.items():
        env = ENV_BY_NAME[name]
        assert env.enhanced == (round_no in (4, 7)), f"{name} 的强化标记不对"
    for stage, pool in STAGE_POOLS.items():
        for name in pool:
            assert ENV_BY_NAME[name].stage == stage, f"{name} 不属于阶段 {stage}"
    # 强化牌只出现在固定回合
    for env in _ENVS:
        if env.enhanced:
            assert env.name in FIXED_ROUNDS.values(), f"强化环境 {env.name} 不在固定回合里"
