"""网页版后端测试：不依赖 httpx，直接测服务层 + 路由表。"""
import unittest

from tcmgame import data, rules
from tcmgame.engine import Game, IllegalAction

from server import dto
from server.app import ActionBody, _dispatch, app
from server.store import GameStore

C = data.CARD_BY_NAME


def new_game(seed: int = 1) -> Game:
    return Game(seed=seed, inline_mulligan=True)


class StoreTest(unittest.TestCase):
    def test_create_get_drop(self):
        store = GameStore()
        game_id, game = store.create(seed=1)
        self.assertEqual(len(game_id), 12)
        self.assertIs(store.get(game_id), game)
        store.drop(game_id)
        self.assertIsNone(store.get(game_id))

    def test_unknown_id(self):
        store = GameStore()
        self.assertIsNone(store.get("nope"))

    def test_cap_prunes_oldest(self):
        store = GameStore(max_games=3)
        ids = [store.create(seed=i)[0] for i in range(3)]
        store.create(seed=99)
        self.assertIsNone(store.get(ids[0]))
        self.assertIsNotNone(store.get(ids[-1]))

    def test_create_with_constitution(self):
        store = GameStore()
        _, game = store.create(seed=1, constitution="气虚")
        self.assertEqual(game.max_hp, 18)
        self.assertEqual(len(game.hand), 6)


class DtoTest(unittest.TestCase):
    def test_state_shape(self):
        game = new_game()
        payload = dto.state_dict(game, "abc")
        self.assertEqual(payload["game_id"], "abc")
        self.assertEqual(payload["round"], 1)
        self.assertEqual(payload["phase"], "playing")
        self.assertEqual(payload["max_hp"], data.MAX_HP)
        self.assertEqual(len(payload["hand"]), len(game.hand))
        self.assertEqual(len(payload["env"]["symptoms"]), 2)
        self.assertIn("summary", payload)
        self.assertIn("can", payload)
        for card in payload["hand"]:
            self.assertIn("preview", card)
            self.assertIn("covered", card["preview"])

    def test_constitution_state(self):
        game = Game(seed=1, inline_mulligan=True, constitution="痰湿")
        payload = dto.state_dict(game, "abc")
        self.assertEqual(payload["max_hp"], 15)
        self.assertEqual(payload["constitution"]["name"], "痰湿")
        self.assertIn("生命上限", payload["constitution"]["downside"])

    def test_summary_matches_rules(self):
        game = new_game()
        payload = dto.state_dict(game, "abc")
        covered = rules.coverage(game.env, rules.effects_of(game.played))
        self.assertEqual(payload["summary"]["covered"], covered)
        self.assertEqual(payload["summary"]["damage"], rules.damage(covered, game.syndrome))



    def test_state_has_bonus_fields_and_ap(self):
        game = new_game()
        payload = dto.state_dict(game, "abc")
        self.assertNotIn("fusion_roles", payload)
        self.assertNotIn("roles_used", payload)
        self.assertIsNone(payload["fusion_bonus"])
        self.assertEqual(payload["next_ap_bonus"], 0)
        self.assertGreaterEqual(payload["ap_max"], data.AP_PER_ROUND)

    def test_state_carries_pending_fusion_bonus(self):
        game = new_game()
        game.start_playing()
        game.hand = [C["桂枝"], C["白芍"]]
        game.fuse_formula([0, 1])
        payload = dto.state_dict(game, "abc")
        self.assertEqual(payload["fusion_bonus"]["name"], "调和营卫")
        self.assertIn("免疫误治", payload["fusion_bonus"]["text"])

    def test_formula_plan_exact(self):
        game = new_game()
        game.start_playing()
        game.hand = [C[name] for name in ["桂枝", "白芍", "生姜", "大枣", "甘草"]]
        plan = dto.formula_plan_dict(game, [0, 1, 2, 3, 4])
        self.assertIsNone(plan["error"])
        self.assertEqual(plan["exact"]["name"], "桂枝汤")
        self.assertEqual(plan["exact"]["kind"], "方剂")
        self.assertNotIn("roles", plan["exact"])
        self.assertEqual(plan["exact"]["bonus"]["name"], "啜粥温覆")
        self.assertEqual(plan["exact"]["toxin"], 0)
        self.assertEqual(plan["exact"]["preview"]["covered"], 1)

    def test_formula_plan_candidates(self):
        game = new_game()
        game.start_playing()
        game.hand = [C["桂枝"]]
        plan = dto.formula_plan_dict(game, [0])
        self.assertIsNone(plan["exact"])
        self.assertIsNone(plan["error"])
        self.assertTrue(plan["candidates"])
        self.assertTrue(all("missing" in item for item in plan["candidates"]))

    def test_formula_plan_invalid(self):
        game = new_game()
        game.start_playing()
        game.hand = [C["桂枝"], C["海藻"]]
        plan = dto.formula_plan_dict(game, [0, 1])
        self.assertIsNone(plan["exact"])
        self.assertEqual(plan["error"], "所选药味不构成方剂或药对")



class DispatchTest(unittest.TestCase):
    def test_formula_dispatch(self):
        game = new_game()
        _dispatch(game, ActionBody(type="start"))
        game.hand = [C["桂枝"], C["白芍"]]
        _dispatch(game, ActionBody(type="formula", indices=[0, 1]))
        self.assertEqual(game.fusion_card.name, "桂枝+白芍")

    def test_full_action_flow(self):
        game = new_game(seed=3)
        _dispatch(game, ActionBody(type="start"))
        self.assertEqual(game.phase.value, "playing")
        _dispatch(game, ActionBody(type="play", index=0))
        self.assertEqual(len(game.played), 1)
        _dispatch(game, ActionBody(type="end"))

    def test_mulligan_action(self):
        game = new_game(seed=3)
        before = len(game.hand)
        _dispatch(game, ActionBody(type="mulligan", index=0))
        self.assertEqual(len(game.hand), before)
        self.assertEqual(game.mulligans_left, data.MULLIGANS - 1)


    def test_illegal_action_raises(self):
        game = new_game(seed=3)
        with self.assertRaises(IllegalAction):
            _dispatch(game, ActionBody(type="play", index=99))

    def test_unknown_action_raises(self):
        game = new_game(seed=3)
        with self.assertRaises(IllegalAction):
            _dispatch(game, ActionBody(type="nope"))

    def test_missing_index_raises(self):
        game = new_game(seed=3)
        with self.assertRaises(IllegalAction):
            _dispatch(game, ActionBody(type="play"))

    def test_discard_action(self):
        game = new_game(seed=3)
        _dispatch(game, ActionBody(type="start"))
        game.hand = [C["桂枝"], C["紫苏叶"], C["荆芥"], C["防风"],
                     C["金银花"], C["连翘"], C["石膏"], C["茯苓"]]
        game.round = 1
        game.env = data.ENV_BY_NAME["风寒袭表"]
        _dispatch(game, ActionBody(type="end"))
        self.assertEqual(game.phase.value, "discard")
        _dispatch(game, ActionBody(type="discard", indices=[0]))
        self.assertEqual(game.round, 2)


class RouteTest(unittest.TestCase):
    def test_routes_registered(self):
        paths = {getattr(route, "path", "") for route in app.routes}
        for path in [
            "/",
            "/api/health",
            "/api/games",
            "/api/games/{game_id}",
            "/api/games/{game_id}/actions",
            "/api/games/{game_id}/formula-plan",
        ]:
            self.assertIn(path, paths)

    def test_static_mount(self):
        paths = {getattr(route, "path", "") for route in app.routes}
        self.assertIn("/static", paths)

    def test_web_files_exist(self):
        from pathlib import Path

        web = Path(__file__).resolve().parents[1] / "web"
        for name in ("index.html", "style.css", "game.js"):
            self.assertTrue((web / name).is_file(), f"缺少 {name}")


if __name__ == "__main__":
    unittest.main()
