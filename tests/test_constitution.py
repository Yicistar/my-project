import unittest

from tcmgame import data
from tcmgame.engine import Game, Phase

C = data.CARD_BY_NAME


class ConstitutionTest(unittest.TestCase):
    def test_stats(self):
        self.assertEqual(Game(seed=1, constitution="阳虚").max_hp, 16)
        damp = Game(seed=1, constitution="痰湿")
        self.assertEqual(damp.max_hp, 15)
        self.assertEqual(damp.hp, 15)
        qi = Game(seed=1, constitution="气虚")
        self.assertEqual(qi.max_hp, 18)
        self.assertEqual(len(qi.hand), 6)  # 初始 5 + 第 1 回合抽 1
        self.assertEqual(len(Game(seed=1).hand), 7)

    def test_unknown_constitution(self):
        with self.assertRaises(ValueError):
            Game(seed=1, constitution="不存在")

    def test_yang_heat_penalty(self):
        game = Game(seed=1, constitution="阳虚")
        game.start_playing()
        game.hand = [C["黄芩"]]
        game.play(0)
        self.assertEqual(game.toxin, 2)  # 黄芩 1 + 阳虚 1

    def test_yang_heal_bonus(self):
        game = Game(seed=1, constitution="阳虚")
        game.round = 3
        game.hp = 10
        game.env = data.ENV_BY_NAME["风寒袭表"]
        game.played = [C["桂枝"], C["桔梗"]]
        game.toxin = 0
        game.phase = Phase.PLAYING
        game.end_round()
        self.assertEqual(game.hp, 12)  # 基础 1 + 阳虚 1

    def test_damp_draw_once(self):
        game = Game(seed=1, constitution="痰湿")
        game.start_playing()
        game.hand = [C["茯苓"]]
        game.play(0)
        self.assertEqual(len(game.hand), 1)  # 祛湿触发抽 1

        game.hand = [C["茯苓"]]
        game.play(0)
        self.assertEqual(len(game.hand), 0)  # 本回合已触发过

    def test_qi_heal_once(self):
        game = Game(seed=1, constitution="气虚")
        game.start_playing()
        game.hp = 10
        game.hand = [C["人参"]]
        game.play(0)
        self.assertEqual(game.hp, 12)

        game.hand = [C["黄芪"]]
        game.play(0)
        self.assertEqual(game.hp, 12)  # 本回合已触发过
