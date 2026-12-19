"""把引擎状态转成前端能直接渲染的 JSON。"""
from __future__ import annotations

from tcmgame import data, formulas, rules
from tcmgame.engine import Game


def preview_dict(preview) -> dict:
    return {
        "covered": preview.covered,
        "damage": preview.damage,
        "heart_attack": preview.heart_attack,
        "toxin_after": preview.toxin_after,
        "stacks_syndrome": preview.stacks_syndrome,
    }


def event_dict(event) -> dict:
    return {"kind": event.kind, "text": event.text, "value": event.value}


def card_dict(card, index: int | None = None, preview=None) -> dict:
    payload = {
        "name": card.name,
        "effects": list(card.effects),
        "toxin": card.toxin,
        "kind": card.kind,
        "tags": list(card.tags),
    }
    if index is not None:
        payload["index"] = index
    if preview is not None:
        payload["preview"] = preview_dict(preview)
    return payload


def env_dict(env, played_effects: frozenset[str]) -> dict:
    return {
        "name": env.name,
        "enhanced": env.enhanced,
        "stage": env.stage,
        "taboo": env.taboo,
        "symptoms": [
            {"name": name, "effect": effect, "covered": effect in played_effects}
            for name, effect in env.symptoms
        ],
    }


def constitution_dict(constitution) -> dict | None:
    if constitution is None:
        return None
    return {
        "name": constitution.name,
        "title": constitution.title,
        "desc": constitution.desc,
        "downside": constitution.downside,
    }


def forbidden_partners(game: Game, card) -> list[str]:
    names = set(game.round_cards)
    names.update(
        other.name for other in game.hand if other is not card
    )
    return sorted(data.FORBIDDEN_BY_NAME.get(card.name, set()) & names)


def state_dict(game: Game, game_id: str) -> dict:
    played_effects = rules.effects_of(game.played)
    covered = game.current_coverage()
    hand = []
    for index, card in enumerate(game.hand):
        try:
            preview = game.preview_card(index)
        except Exception:
            preview = None
        payload = card_dict(card, index=index, preview=preview)
        payload["forbidden_with"] = forbidden_partners(game, card)
        hand.append(payload)

    phase = game.phase.value
    fusion_bonus = None
    if game.fusion_card is not None:
        fusion_formula = data.FORMULA_BY_NAME.get(game.fusion_card.name)
        if fusion_formula is not None:
            fusion_bonus = {
                "name": fusion_formula.bonus_name,
                "text": fusion_formula.bonus_text,
            }
    return {
        "game_id": game_id,
        "round": game.round,
        "rounds": data.ROUNDS,
        "phase": phase,
        "hp": max(0, game.hp),
        "max_hp": game.max_hp,
        "constitution": constitution_dict(game.constitution),
        "toxin": game.toxin,
        "syndrome": game.syndrome,
        "taboo_triggered": game.taboo_triggered,
        "ap": game.ap,
        "ap_max": max(data.AP_PER_ROUND, game.ap),
        "next_ap_bonus": game.next_ap_bonus,
        "env": env_dict(game.env, played_effects),
        "hand": hand,
        "played": [card_dict(card) for card in game.played],
        "fusion_card": card_dict(game.fusion_card) if game.fusion_card else None,
        "fusion_bonus": fusion_bonus,
        "deck": len(game.deck),
        "discard": len(game.discard),
        "mulligans_left": game.mulligans_left,
        "fusion_used": game.fusion_used,
        "death_cause": game.death_cause,
        "death_pair": list(game.death_pair) if game.death_pair else None,
        "over": game.over,
        "won": game.won,
        "summary": {
            "covered": covered,
            "damage": rules.damage(covered, game.syndrome),
        },
        "log": [event_dict(event) for event in game.events[-12:]],
        "can": {
            "mulligan": (
                (phase == "mulligan" and game.mulligans_left > 0)
                or (
                    phase == "playing"
                    and game.inline_mulligan
                    and game.mulligans_left > 0
                    and game.fusion_card is None
                )
            ),
            "start": phase == "mulligan",
            "play": phase == "playing" and game.ap >= 1 and game.fusion_card is None,
            "fuse": (
                phase == "playing"
                and game.ap >= data.AP_PER_ROUND
                and not game.fusion_used
                and game.fusion_card is None
                and len(game.hand) >= 2
            ),
            "end": phase == "playing" and game.fusion_card is None,
            "discard": phase == "discard",
        },
    }


def formula_payload(game: Game, formula, preview=None) -> dict:
    cards = [data.CARD_BY_NAME[name] for name in formula.cards]
    return {
        "name": formula.name,
        "kind": formula.kind,
        "source": formula.source,
        "cards": list(formula.cards),
        "bonus": {"name": formula.bonus_name, "text": formula.bonus_text},
        "effects": sorted({effect for card in cards for effect in card.effects}),
        "toxin": game.fusion_toxin(cards),
        "preview": preview_dict(preview) if preview is not None else None,
    }


def formula_plan_dict(game: Game, indices: list[int]) -> dict:
    """边选边提示：完全匹配 / 候选缺药 / 无匹配。"""
    if len(indices) < 1 or len(indices) > 5:
        raise ValueError("配伍需要 2~5 张手牌")
    if len(set(indices)) != len(indices):
        raise ValueError("配伍选牌不能重复")
    if any(not 0 <= i < len(game.hand) for i in indices):
        raise ValueError("手牌序号越界")
    selected = [game.hand[i] for i in indices]
    exact = formulas.exact_formula(selected)
    candidates = formulas.candidates(selected, limit=3)
    return {
        "selected": [card.name for card in selected],
        "exact": (
            formula_payload(game, exact, game.preview_formula(indices))
            if exact is not None
            else None
        ),
        "candidates": [
            {
                "name": item["formula"].name,
                "kind": item["formula"].kind,
                "source": item["formula"].source,
                "missing": item["missing"],
                "exact": item["exact"],
                "bonus_name": item["formula"].bonus_name,
            }
            for item in candidates
        ],
        "error": None if exact is not None or len(selected) < 2 else "所选药味不构成方剂或药对",
    }
