"""网页版端到端冒烟：起一个真实的 uvicorn 子进程，用 requests 走一遍 HTTP。"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PORT = 8123
BASE = f"http://127.0.0.1:{PORT}"


def wait_health(timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            response = requests.get(f"{BASE}/api/health", timeout=1)
            if response.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.2)
    raise SystemExit("服务器没有在 20 秒内启动")


def main() -> int:
    proc = subprocess.Popen(
        [sys.executable, "web_server.py", "--port", str(PORT), "--no-browser"],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_health()

        page = requests.get(f"{BASE}/", timeout=5)
        assert page.status_code == 200 and "中医药生存卡牌" in page.text, "首页不对"
        css = requests.get(f"{BASE}/static/style.css", timeout=5)
        assert css.status_code == 200 and "--accent" in css.text, "CSS 没挂上"
        js = requests.get(f"{BASE}/static/game.js", timeout=5)
        assert js.status_code == 200 and "refreshFormulaPlan" in js.text, "JS 没挂上"
        card_js = requests.get(f"{BASE}/static/card-view.js", timeout=5)
        assert card_js.status_code == 200 and "EFFECT_COLORS" in card_js.text, "卡牌视图 JS 没挂上"

        created = requests.post(f"{BASE}/api/games", timeout=5).json()
        game_id = created["game_id"]
        state = created["state"]
        print("开局：", state["round"], state["phase"], len(state["hand"]), "张手牌")

        state = requests.get(f"{BASE}/api/games/{game_id}", timeout=5).json()["state"]
        print("读取：", state["env"]["name"], "| 生命", state["hp"])

        state = requests.post(
            f"{BASE}/api/games/{game_id}/actions", json={"type": "start"}, timeout=5
        ).json()["state"]
        assert state["phase"] == "playing"

        previews = [card["preview"] for card in state["hand"]]
        best = max(range(len(previews)), key=lambda i: -previews[i]["damage"])
        state = requests.post(
            f"{BASE}/api/games/{game_id}/actions",
            json={"type": "play", "index": best},
            timeout=5,
        ).json()["state"]
        print("出牌后：AP", state["ap"], "| 本回合已出", len(state["played"]))

        result = requests.post(
            f"{BASE}/api/games/{game_id}/actions", json={"type": "end"}, timeout=5
        ).json()
        print("结束回合事件：", [event["kind"] for event in result["events"]])

        plan = requests.post(
            f"{BASE}/api/games/{game_id}/formula-plan",
            json={"indices": [0]},
            timeout=5,
        )
        assert plan.status_code == 200 and "candidates" in plan.json(), plan.text
        print("边选边提示：", len(plan.json()["candidates"]), "条候选")

        bad = requests.post(
            f"{BASE}/api/games/{game_id}/actions",
            json={"type": "formula", "indices": []},
            timeout=5,
        )
        assert bad.status_code == 400, bad.text
        print("非法操作返回：", bad.json()["detail"])

        missing = requests.get(f"{BASE}/api/games/doesnotexist", timeout=5)
        assert missing.status_code == 404

        print("HTTP 冒烟通过")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
