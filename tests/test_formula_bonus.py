"""v1.11 方效回归：32 条配方逐条验证。

每条测试都用固定手牌走真实路径：fuse_formula → play_fusion（必要时 end_round）。
条件里的「已覆盖 X」= 环境需求含 X，且本回合已打出的牌带 X。
"""
import unittest

from tcmgame import data
from tcmgame.engine import Game

C = data.CARD_BY_NAME
F = data.FORMULA_BY_NAME


def new_game(env="风寒袭表", *, hp=18, syndrome=0, toxin=0, round_no=1):
    game = Game(seed=1, inline_mulligan=True)
    game.round = round_no
    game.env = data.ENV_BY_NAME[env]
    game.hp = hp
    game.syndrome = syndrome
    game.toxin = toxin
    game.played = []
    game.discard = []
    game.ap = 2
    return game


def cast(game, name):
    formula = F[name]
    game.hand = [C[card] for card in formula.cards]
    game.fuse_formula(list(range(len(formula.cards))))
    game.play_fusion()
    return formula


class FiveCardBonusTest(unittest.TestCase):
    def test_guizhi_tang_delayed_boons(self):
        game = new_game()
        cast(game, "桂枝汤")
        self.assertEqual((game.next_ap_bonus, game.next_draw_bonus, game.next_heal_bonus), (1, 1, 1))
        game.end_round()
        self.assertEqual(game.round, 2)
        self.assertEqual(game.ap, 3)          # 2 + 1
        self.assertEqual(len(game.hand), 2)    # 回合抽 1 + 方效抽 1
        self.assertEqual(game.hp, 17)         # 18 − 2 伤害 + 1 方效回血

    def test_zhenwu_tang_clears_syndrome_when_damp_covered(self):
        game = new_game("寒湿困脾", hp=10, syndrome=2)
        cast(game, "真武汤")
        self.assertEqual(game.syndrome, 1)
        self.assertEqual(game.hp, 11)

    def test_fuzi_tang_blocks_syndrome_and_heart_attack(self):
        game = new_game("正虚邪陷", syndrome=1, toxin=4)
        cast(game, "附子汤")
        game.end_round()
        self.assertEqual(game.syndrome, 1)     # 强化环境也不叠了
        self.assertEqual(game.hp, 15)          # 18 − (2 + 1) 环境伤害
        self.assertEqual(game.heart_attacks, 0)
        self.assertEqual(game.toxin, 7)        # 未攻心，毒也不衰减

    def test_huangqi_guizhi_wuwu_tang_immunity_and_next_ap(self):
        game = new_game("肺气不宣")
        cast(game, "黄芪桂枝五物汤")
        self.assertFalse(game.taboo_triggered)  # 温补本会被误治，被方效挡下
        self.assertEqual(game.syndrome, 0)
        self.assertEqual(game.next_ap_bonus, 1)

    def test_guizhi_fuzi_tang_clears_toxin_and_heals(self):
        game = new_game("风寒袭表", hp=10, toxin=2)
        cast(game, "桂枝附子汤")
        self.assertEqual(game.toxin, 0)
        self.assertEqual(game.hp, 11)

    def test_yigong_san_dual_branch(self):
        game = new_game("湿困脾胃", hp=10)
        cast(game, "异功散")
        self.assertEqual(game.hp, 11)          # 已覆盖补气
        self.assertEqual(len(game.hand), 1)    # 已覆盖祛湿


class FourCardBonusTest(unittest.TestCase):
    def test_mahuang_tang_adds_one_coverage(self):
        game = new_game("寒湿困脾")            # 强化环境：解表 + 祛湿
        cast(game, "麻黄汤")                    # 只覆盖解表 → 方效 +1 → 2
        self.assertEqual(game.round_cover_bonus, 1)
        game.end_round()
        self.assertEqual(game.hp, 18)
        self.assertEqual(game.syndrome, 0)

    def test_maxisugan_tang_clears_toxin_and_weakens_heart_attack(self):
        game = new_game("痰热壅肺", toxin=5)
        cast(game, "麻杏石甘汤")
        self.assertEqual(game.toxin, 4)
        self.assertEqual(game.round_heart_damage_reduction, 1)
        game.end_round()
        self.assertEqual(game.hp, 18)          # 攻心 1 − 1
        self.assertEqual(game.heart_attacks, 1)
        self.assertEqual(game.toxin, 1)

    def test_erchen_tang_clears_syndrome_and_draws(self):
        game = new_game("痰蒙清窍", syndrome=1)
        cast(game, "二陈汤")
        self.assertEqual(game.syndrome, 0)
        self.assertEqual(len(game.hand), 1)

    def test_sijunzi_tang_heals_two(self):
        game = new_game(hp=10)
        cast(game, "四君子汤")
        self.assertEqual(game.hp, 12)

    def test_linggui_zhugan_tang_draws_two_next_round(self):
        game = new_game("寒湿困脾")
        cast(game, "苓桂术甘汤")
        self.assertEqual(game.next_draw_bonus, 2)
        game.end_round()
        self.assertEqual(len(game.hand), 3)    # 回合抽 1 + 下回合额外 2

    def test_gancao_fuzi_tang_reduces_both_damages(self):
        game = new_game("风寒袭表", toxin=1)
        cast(game, "甘草附子汤")               # 只覆盖解表 → 覆盖 1
        game.end_round()
        self.assertEqual(game.hp, 17)          # 环境 2 → 1
        self.assertEqual(game.heart_attacks, 1)
        self.assertEqual(game.toxin, 0)        # 攻心 1 → 0，仍触发并衰减

    def test_tongxie_yaofang_recycles_and_heals(self):
        game = new_game("湿困脾胃", hp=10)
        game.discard = [C["人参"]]
        cast(game, "痛泻要方")
        self.assertEqual(len(game.hand), 1)
        self.assertEqual(len(game.discard), 4)  # 1 + 4 方牌 − 1 取回
        self.assertEqual(game.hp, 11)


class ThreeCardBonusTest(unittest.TestCase):
    def test_yupingfeng_san_heals_when_unharmed(self):
        game = new_game("湿困脾胃", hp=10)
        cast(game, "玉屏风散")
        game.end_round()
        self.assertEqual(game.hp, 11)          # 全覆盖 0 伤害，方效回 1

    def test_yupingfeng_san_immune_to_taboo(self):
        game = new_game("痰热壅肺")            # 忌温补；玉屏风带温补
        cast(game, "玉屏风散")
        self.assertFalse(game.taboo_triggered)
        self.assertEqual(game.syndrome, 0)

    def test_sannao_tang_draws_and_clears_toxin(self):
        game = new_game("风寒袭表", toxin=2)
        cast(game, "三拗汤")
        self.assertEqual(game.toxin, 2)        # 2 + 1 − 1
        self.assertEqual(len(game.hand), 1)

    def test_banxia_san_undoes_taboo_syndrome(self):
        game = new_game("肺气不宣")            # 忌温补；甘草带温补
        cast(game, "半夏散及汤")
        self.assertTrue(game.taboo_triggered)
        self.assertEqual(game.syndrome, 0)     # 加了 1 层又被方效撤销
        self.assertEqual(len(game.hand), 1)

    def test_banxia_san_no_taboo_no_draw(self):
        game = new_game("风寒袭表")            # 忌寒凉；此方不带
        cast(game, "半夏散及汤")
        self.assertFalse(game.taboo_triggered)
        self.assertEqual(game.syndrome, 0)
        self.assertEqual(len(game.hand), 0)


class TwoCardBonusTest(unittest.TestCase):
    def test_shaoyao_gancao_tang_reduces_env_damage(self):
        game = new_game("风寒袭表")
        cast(game, "芍药甘草汤")
        game.end_round()
        self.assertEqual(game.hp, 16)          # 3 − 1

    def test_danggui_buxue_tang_draws(self):
        game = new_game()
        cast(game, "当归补血汤")
        self.assertEqual(len(game.hand), 1)

    def test_shenfu_tang_scales_with_low_hp(self):
        low = new_game(hp=7)
        cast(low, "参附汤")
        self.assertEqual(low.hp, 9)
        high = new_game(hp=10)
        cast(high, "参附汤")
        self.assertEqual(high.hp, 11)

    def test_jiegeng_tang_clears_toxin_when_cough_covered(self):
        game = new_game("风寒袭表", toxin=1)
        cast(game, "桔梗汤")
        self.assertEqual(game.toxin, 0)

    def test_guizhi_baishao_immune_to_taboo(self):
        game = new_game("风热犯肺")            # 忌辛温；桂枝带辛温
        cast(game, "桂枝+白芍")
        self.assertFalse(game.taboo_triggered)
        self.assertEqual(game.syndrome, 0)

    def test_mahuang_xingren_next_draw(self):
        game = new_game("风寒袭表")
        cast(game, "麻黄+杏仁")
        self.assertEqual(game.next_draw_bonus, 1)

    def test_mahuang_guizhi_draws(self):
        game = new_game("风寒袭表")
        cast(game, "麻黄+桂枝")
        self.assertEqual(len(game.hand), 1)

    def test_mahuang_shigao_next_ap(self):
        game = new_game("风热犯肺")
        cast(game, "麻黄+石膏")
        self.assertEqual(game.next_ap_bonus, 1)

    def test_banxia_chenpi_no_heart_attack(self):
        game = new_game("风寒袭表", toxin=5)
        cast(game, "半夏+陈皮")
        self.assertTrue(game.round_no_heart_attack)
        game.end_round()
        self.assertEqual(game.hp, 16)          # 覆盖 1 → 2 伤害，无攻心
        self.assertEqual(game.heart_attacks, 0)
        self.assertEqual(game.toxin, 7)        # 未攻心，毒不衰减

    def test_renshen_baizhu_draws(self):
        game = new_game("湿困脾胃")
        cast(game, "人参+白术")
        self.assertEqual(len(game.hand), 1)

    def test_fuling_baizhu_clears_toxin(self):
        game = new_game("湿困脾胃", toxin=1)
        cast(game, "茯苓+白术")
        self.assertEqual(game.toxin, 0)

    def test_huangqi_fangfeng_heals_when_no_taboo(self):
        game = new_game("风寒袭表", hp=10)
        cast(game, "黄芪+防风")
        game.end_round()
        self.assertEqual(game.hp, 9)           # 10 − 2 + 1

    def test_baizhu_fangfeng_next_round_immunity(self):
        game = new_game("寒湿困脾")
        cast(game, "白术+防风")
        self.assertTrue(game.next_taboo_immune)
        game.end_round()
        self.assertTrue(game.round_taboo_immune)

    def test_jinyinhua_lianqiao_blocks_heart_attack(self):
        game = new_game("风热犯肺", toxin=5)
        cast(game, "金银花+连翘")
        self.assertEqual(game.toxin, 4)
        game.end_round()
        self.assertEqual(game.hp, 18)
        self.assertEqual(game.heart_attacks, 0)
        self.assertEqual(game.toxin, 4)        # 不攻心，也不衰减

    def test_beimu_gualou_draws_when_env_needs_heat_clear(self):
        game = new_game("风热犯肺")
        cast(game, "贝母+瓜蒌")
        self.assertEqual(len(game.hand), 1)

    def test_fuzi_baizhu_heals_when_damp_covered(self):
        game = new_game("寒湿困脾", hp=10)
        cast(game, "附子+白术")
        self.assertEqual(game.hp, 11)


if __name__ == "__main__":
    unittest.main()
