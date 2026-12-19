import unittest

from tcmgame import data
from tcmgame.engine import Game, Phase

C = data.CARD_BY_NAME


class ForbiddenPairTest(unittest.TestCase):
    def test_eighteen_antagonism_death_on_second_card(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["甘草"], C["海藻"]]
        game.play(0)  # 甘草
        self.assertFalse(game.over)

        game.play(0)  # 海藻，与甘草相反
        self.assertTrue(game.over)
        self.assertFalse(game.won)
        self.assertIs(game.phase, Phase.OVER)
        self.assertEqual(game.hp, 0)
        self.assertEqual(game.death_cause, "forbidden")
        self.assertEqual(set(game.death_pair), {"甘草", "海藻"})


    def test_nineteen_fear_has_no_effect_yet(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["人参"], C["五灵脂"]]
        game.play(0)
        game.play(0)
        self.assertFalse(game.over)
        self.assertIsNone(game.death_cause)

    def test_pair_across_rounds_is_safe(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["甘草"]]
        game.play(0)
        game.end_round()
        game.start_playing()
        game.hand = [C["海藻"]]
        game.play(0)
        self.assertFalse(game.over)
        self.assertIsNone(game.death_cause)

    def test_data_pairs_exist(self):
        for left, right in data.EIGHTEEN_ANTAGONISM_PAIRS:
            self.assertIn(left, data.CARD_BY_NAME)
            self.assertIn(right, data.CARD_BY_NAME)
        for left, right in data.NINETEEN_FEAR_PAIRS:
            self.assertIn(left, data.CARD_BY_NAME)
            self.assertIn(right, data.CARD_BY_NAME)
