import unittest

from tcmgame import data
from tcmgame.engine import Game

C = data.CARD_BY_NAME


class TabooTest(unittest.TestCase):
    def test_env_all_have_taboo(self):
        for env in data.ENV_BY_NAME.values():
            self.assertIn(env.taboo, data.CARD_TAG_NAMES, env.name)

    def test_play_taboo_once_per_round(self):
        game = Game(seed=1)
        game.start_playing()
        self.assertEqual(game.env.name, "风寒袭表")
        self.assertEqual(game.env.taboo, "寒凉")

        game.hand = [C["黄芩"]]
        game.play(0)
        self.assertEqual(game.syndrome, 1)

        game.hand = [C["石膏"]]
        game.play(0)
        self.assertEqual(game.syndrome, 1)  # 本回合只触发一次

    def test_taboo_respects_cap(self):
        game = Game(seed=1)
        game.start_playing()
        game.syndrome = 2
        game.hand = [C["黄芩"]]
        game.play(0)
        self.assertEqual(game.syndrome, 2)

    def test_fusion_inherits_taboo_tags(self):
        game = Game(seed=1)
        game.start_playing()
        game.env = data.ENV_BY_NAME["风热犯肺"]
        game.hand = [C["麻黄"], C["杏仁"]]
        game.fuse_formula([0, 1])
        self.assertIn("辛温", game.fusion_card.tags)
        game.play_fusion()
        self.assertEqual(game.syndrome, 1)
