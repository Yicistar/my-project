import unittest

from tcmgame import data
from tcmgame.engine import Game, IllegalAction, Phase

C = data.CARD_BY_NAME


class FormulaEngineTest(unittest.TestCase):
    def test_zhizhi_tang_five_cards(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C[name] for name in ["桂枝", "白芍", "生姜", "大枣", "甘草"]]
        game.fuse_formula([0, 1, 2, 3, 4])
        self.assertEqual(game.fusion_card.name, "桂枝汤")
        self.assertEqual(game.fusion_card.kind, "方剂")
        self.assertEqual(set(game.fusion_card.effects), {"解表散寒", "调和"})
        self.assertEqual(game.fusion_card.toxin, 0)
        self.assertEqual(game.ap, 1)
        self.assertEqual(len(game.hand), 0)

        game.play_fusion()
        self.assertEqual(game.round_formula, "桂枝汤")
        self.assertEqual(game.next_ap_bonus, 1)
        self.assertEqual(game.next_draw_bonus, 1)
        self.assertEqual(game.next_heal_bonus, 1)
        self.assertIsNone(game.fusion_card)
        self.assertIs(game.phase, Phase.PLAYING)

    def test_order_does_not_matter(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C[name] for name in ["甘草", "大枣", "生姜", "白芍", "桂枝"]]
        game.fuse_formula([0, 1, 2, 3, 4])
        self.assertEqual(game.fusion_card.name, "桂枝汤")
        self.assertEqual(game.fusion_card.toxin, 0)

    def test_pair_matches(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["桂枝"], C["白芍"]]
        game.fuse_formula([0, 1])
        self.assertEqual(game.fusion_card.name, "桂枝+白芍")
        self.assertEqual(game.fusion_card.kind, "药对")

    def test_freeform_combo_rejected(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["桂枝"], C["大黄"]]
        with self.assertRaises(IllegalAction):
            game.fuse_formula([0, 1])

    def test_only_one_formula_per_game(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["桂枝"], C["白芍"]]
        game.fuse_formula([0, 1])
        game.play_fusion()
        game.end_round()
        game.start_playing()
        game.hand = [C["桂枝"], C["白芍"]]
        with self.assertRaises(IllegalAction):
            game.fuse_formula([0, 1])

    def test_preview_formula_does_not_mutate(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["桂枝"], C["白芍"], C["生姜"], C["大枣"], C["甘草"]]
        before = (game.ap, len(game.hand), game.fusion_used)
        preview = game.preview_formula([0, 1, 2, 3, 4])
        self.assertEqual(before, (game.ap, len(game.hand), game.fusion_used))
        self.assertEqual(preview.covered, 1)
