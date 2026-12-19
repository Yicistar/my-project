"""方剂/药对匹配：按药味集合精确匹配，并给出“还差哪几味”的候选。"""
from __future__ import annotations

from . import data
from .models import Card, Formula


def _name(item: Card | str) -> str:
    return item.name if isinstance(item, Card) else str(item)


def selected_names(cards) -> list[str]:
    return [_name(card) for card in cards]


def exact_formula(cards) -> Formula | None:
    return data.FORMULA_BY_CARDS.get(frozenset(selected_names(cards)))


def candidates(cards, limit: int | None = None) -> list[dict]:
    """返回包含当前已选药味的方剂/药对，按“缺得少、方剂优先、方名”排序。"""
    selected = set(selected_names(cards))
    if not selected:
        return []
    found = []
    for formula in data.FORMULAS:
        formula_cards = set(formula.cards)
        if selected <= formula_cards:
            missing = [name for name in formula.cards if name not in selected]
            found.append(
                {
                    "formula": formula,
                    "missing": missing,
                    "exact": not missing,
                }
            )
    found.sort(
        key=lambda item: (
            len(item["missing"]),
            0 if item["formula"].kind == "方剂" else 1,
            item["formula"].name,
        )
    )
    return found[:limit] if limit is not None else found


def match(cards) -> dict:
    names = selected_names(cards)
    exact = exact_formula(names)
    return {
        "selected": names,
        "exact": exact,
        "candidates": candidates(names),
    }
