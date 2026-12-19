"""跑完一整局的驱动器，headless 和模拟器共用。"""
from __future__ import annotations

from .engine import Game, Phase


def run_game(game: Game, policy, max_steps: int = 200) -> Game:
    steps = 0
    while not game.over:
        steps += 1
        if steps > max_steps:
            raise RuntimeError("对局没有收敛，可能有死循环")
        if game.phase is Phase.MULLIGAN:
            policy.mulligan(game)
        elif game.phase is Phase.PLAYING:
            policy.play_turn(game)
        elif game.phase is Phase.DISCARD:
            policy.discard(game)
        else:
            break
    return game
