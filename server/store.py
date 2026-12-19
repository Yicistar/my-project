"""内存对局仓库：一局一个 game_id，刷新页面靠 id 找回。"""
from __future__ import annotations

import time
import uuid

from tcmgame.engine import Game


class GameStore:
    def __init__(self, ttl_seconds: int = 2 * 60 * 60, max_games: int = 200) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_games = max_games
        self._games: dict[str, tuple[Game, float]] = {}

    def create(self, seed: int | None = None, constitution: str | None = None) -> tuple[str, Game]:
        self._prune()
        game = Game(seed=seed, inline_mulligan=True, constitution=constitution)
        game_id = uuid.uuid4().hex[:12]
        self._games[game_id] = (game, time.time())
        return game_id, game

    def get(self, game_id: str) -> Game | None:
        entry = self._games.get(game_id)
        if entry is None:
            return None
        game, _ = entry
        self._games[game_id] = (game, time.time())
        return game

    def drop(self, game_id: str) -> None:
        self._games.pop(game_id, None)

    def _prune(self) -> None:
        now = time.time()
        expired = [
            game_id
            for game_id, (_, touched) in self._games.items()
            if now - touched > self.ttl_seconds
        ]
        for game_id in expired:
            self._games.pop(game_id, None)
        while len(self._games) >= self.max_games:
            oldest = min(self._games, key=lambda key: self._games[key][1])
            self._games.pop(oldest, None)
