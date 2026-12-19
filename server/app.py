"""FastAPI 应用：服务端权威，前端只发操作、收快照。"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from tcmgame import data
from tcmgame.engine import Game, IllegalAction

from .dto import constitution_dict, event_dict, formula_plan_dict, state_dict
from .store import GameStore

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"

app = FastAPI(title="中医药生存卡牌 · 网页版", version="1.0.0")
store = GameStore()


class ActionBody(BaseModel):
    type: str
    index: int | None = None
    indices: list[int] | None = None


class CreateBody(BaseModel):
    constitution: str | None = None


class FusionPlanBody(BaseModel):
    indices: list[int]


def _require(game_id: str) -> Game:
    game = store.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="对局不存在或已过期，请重新开局")
    return game


def _need_index(value: int | None) -> int:
    if value is None:
        raise IllegalAction("缺少手牌序号")
    return int(value)


def _dispatch(game: Game, body: ActionBody) -> None:
    kind = body.type
    if kind == "mulligan":
        game.mulligan(_need_index(body.index))
    elif kind == "start":
        game.start_playing()
    elif kind == "play":
        game.play(_need_index(body.index))
    elif kind == "formula":
        game.fuse_formula(body.indices or [])
    elif kind == "play_fusion":
        game.play_fusion()
    elif kind == "end":
        game.end_round()
    elif kind == "discard":
        game.discard_hand(body.indices or [])
    else:
        raise IllegalAction(f"未知操作：{kind}")


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/constitutions")
def constitutions():
    return [constitution_dict(item) for item in data.CONSTITUTIONS.values()]


@app.post("/api/games")
def create_game(body: CreateBody | None = None):
    choice = body.constitution if body else None
    if choice is not None and choice not in data.CONSTITUTIONS:
        raise HTTPException(status_code=400, detail=f"未知体质：{choice}")
    game_id, game = store.create(constitution=choice)
    return {"game_id": game_id, "state": state_dict(game, game_id)}


@app.get("/api/games/{game_id}")
def get_game(game_id: str):
    game = _require(game_id)
    return {"game_id": game_id, "state": state_dict(game, game_id)}


@app.delete("/api/games/{game_id}")
def delete_game(game_id: str):
    store.drop(game_id)
    return {"ok": True}


@app.post("/api/games/{game_id}/actions")
def act(game_id: str, body: ActionBody):
    game = _require(game_id)
    start = len(game.events)
    try:
        _dispatch(game, body)
    except IllegalAction as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (ValueError, IndexError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=f"非法操作：{exc}") from exc
    events = game.events[start:]
    return {
        "game_id": game_id,
        "state": state_dict(game, game_id),
        "events": [event_dict(event) for event in events],
    }


@app.post("/api/games/{game_id}/formula-plan")
def formula_plan(game_id: str, body: FusionPlanBody):
    game = _require(game_id)
    try:
        return formula_plan_dict(game, body.indices)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
