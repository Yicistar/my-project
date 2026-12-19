import unittest

from tcmgame import data
from tcmgame.engine import Game, IllegalAction, Phase

C = data.CARD_BY_NAME


class EngineTest(unittest.TestCase):
    def test_initial_hand_guarantee(self):
        for seed in range(100):
            game = Game(seed=seed)
            # 初始发 6 张 + 第 1 回合抽 1 张 = 7 张
            self.assertEqual(len(game.hand), data.INITIAL_HAND + 1)
            self.assertTrue(
                any(
                    {"解表散寒", "止咳化痰"} & set(card.effects)
                    for card in game.hand
                ),
                f"seed {seed} 没有保底牌",
            )

    def test_schedule_shape(self):
        for seed in range(30):
            game = Game(seed=seed)
            self.assertEqual(game.schedule[0].name, "风寒袭表")
            self.assertEqual(game.schedule[3].name, "寒湿困脾")
            self.assertEqual(game.schedule[6].name, "正虚邪陷")
            self.assertNotEqual(game.schedule[1].name, "风寒袭表")
            self.assertNotEqual(game.schedule[1].name, game.schedule[2].name)
            self.assertNotEqual(game.schedule[4].name, game.schedule[5].name)
            self.assertNotEqual(game.schedule[7].name, game.schedule[8].name)

    def test_draw_reshuffles_discard(self):
        game = Game(seed=1)
        game.hand = []
        game.deck = []
        game.discard = [C["桂枝"]]
        game._draw(1)
        self.assertEqual(len(game.hand), 1)

    def test_ap_exhaust(self):
        game = Game(seed=1)
        game.start_playing()
        self.assertEqual(game.ap, data.AP_PER_ROUND)
        game.hand = [C["桂枝"], C["桔梗"], C["人参"]]
        game.play(0)
        game.play(0)
        with self.assertRaises(IllegalAction):
            game.play(0)




    def test_hand_cap_enters_discard_phase(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [
            C["桂枝"],
            C["紫苏叶"],
            C["荆芥"],
            C["防风"],
            C["金银花"],
            C["连翘"],
            C["石膏"],
            C["茯苓"],
        ]
        game.round = 1
        game.env = data.ENV_BY_NAME["风寒袭表"]
        game.end_round()
        self.assertIs(game.phase, Phase.DISCARD)
        game.discard_hand([0])
        self.assertLessEqual(len(game.hand), 8)
        self.assertEqual(game.round, 2)

    def test_heal_before_judge_can_save(self):
        game = Game(seed=1)
        game.round = 3
        game.hp = 3
        game.env = data.ENV_BY_NAME["风寒袭表"]
        game.played = []
        game.toxin = 0
        game.phase = Phase.PLAYING
        game.end_round()
        self.assertFalse(game.over)
        self.assertEqual(game.hp, 1)  # 3 - 3 + 1

    def test_death_without_heal(self):
        game = Game(seed=1)
        game.round = 2
        game.hp = 2
        game.env = data.ENV_BY_NAME["风寒袭表"]
        game.played = []
        game.toxin = 0
        game.phase = Phase.PLAYING
        game.end_round()
        self.assertTrue(game.over)
        self.assertFalse(game.won)

    def test_win_at_round_nine(self):
        game = Game(seed=1)
        game.round = 9
        game.hp = 10
        game.env = data.ENV_BY_NAME["风寒袭表"]
        game.played = []
        game.toxin = 0
        game.phase = Phase.PLAYING
        game.end_round()
        self.assertTrue(game.over)
        self.assertTrue(game.won)
        self.assertEqual(game.hp, 7)

    def test_heart_attack_triggers_once_per_round(self):
        game = Game(seed=1)
        game.round = 1
        game.hp = 18
        game.toxin = 6
        game.env = data.ENV_BY_NAME["风寒袭表"]
        game.played = []
        game.phase = Phase.PLAYING
        game.end_round()
        self.assertEqual(game.heart_attacks, 1)
        self.assertEqual(game.toxin, 3)  # 6 - 3，不会连环触发

    def test_toxin_persists_across_rounds(self):
        game = Game(seed=1)
        game.start_playing()
        game.hand = [C["麻黄"]]
        game.play(0)
        self.assertEqual(game.toxin, 2)
        game.end_round()
        self.assertEqual(game.toxin, 2)

        self.assertIs(game.phase, Phase.MULLIGAN)
        game.start_playing()
        game.hand = [C["麻黄"]]
        game.play(0)
        self.assertEqual(game.toxin, 4)
        game.end_round()
        self.assertEqual(game.toxin, 1)

    def test_full_cover_zero_damage(self):
        game = Game(seed=1)
        game.round = 1
        game.hp = 18
        game.env = data.ENV_BY_NAME["风寒袭表"]
        game.played = [C["桂枝"], C["桔梗"]]
        game.toxin = 0
        game.phase = Phase.PLAYING
        game.end_round()
        self.assertEqual(game.hp, 18)

    def test_fengre_single_card_covers_two(self):
        game = Game(seed=1)
        game.round = 1
        game.hp = 18
        game.env = data.ENV_BY_NAME["风热犯肺"]
        game.played = [C["金银花"]]
        game.toxin = 0
        game.phase = Phase.PLAYING
        game.end_round()
        self.assertEqual(game.hp, 18)









    # ---------- 换牌内联（网页版 B 流程） ----------
    def test_inline_mulligan_starts_playing(self):
        game = Game(seed=1, inline_mulligan=True)
        self.assertIs(game.phase, Phase.PLAYING)
        self.assertEqual(game.ap, data.AP_PER_ROUND)
        self.assertEqual(game.mulligans_left, data.MULLIGANS)

    def test_inline_mulligan_allowed_during_play(self):
        game = Game(seed=1, inline_mulligan=True)
        before = len(game.hand)
        game.mulligan(0)
        self.assertEqual(len(game.hand), before)
        game.mulligan(0)
        self.assertEqual(game.mulligans_left, 0)
        with self.assertRaises(IllegalAction):
            game.mulligan(0)

    def test_inline_mulligan_allowed_after_spending_ap(self):
        game = Game(seed=1, inline_mulligan=True)
        game.play(0)
        self.assertEqual(game.ap, 1)
        game.mulligan(0)
        self.assertEqual(game.mulligans_left, data.MULLIGANS - 1)

    def test_inline_start_playing_is_noop(self):
        game = Game(seed=1, inline_mulligan=True)
        ap = game.ap
        game.start_playing()
        self.assertEqual(game.ap, ap)


if __name__ == "__main__":
    unittest.main()
