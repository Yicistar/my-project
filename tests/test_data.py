import unittest

from tcmgame import data


class DataTest(unittest.TestCase):
    def test_deck_size(self):
        self.assertEqual(len(data.DECK), 36)

    def test_kind_counts(self):
        kinds = {}
        for card in data.DECK:
            kinds[card.kind] = kinds.get(card.kind, 0) + 1
        self.assertEqual(kinds["功效"], 24)
        self.assertEqual(kinds["调和"], 4)
        self.assertEqual(kinds["峻药"], 8)

    def test_tag_total(self):
        self.assertEqual(sum(len(card.effects) for card in data.DECK), 46)

    def test_harmonizers_are_exactly_four(self):
        names = {card.name for card in data.DECK if card.harmonizer}
        self.assertEqual(names, {"甘草", "生姜", "大枣", "蜂蜜"})

    def test_guizhi_has_tiaohuo_tag_but_is_not_harmonizer(self):
        card = data.CARD_BY_NAME["桂枝"]
        self.assertIn("调和", card.effects)
        self.assertFalse(card.harmonizer)

    def test_harsh_cards_have_two_tags(self):
        self.assertEqual(data.CARD_BY_NAME["附子"].effects, ("补气", "解表散寒"))
        self.assertEqual(data.CARD_BY_NAME["附子"].toxin, 3)
        self.assertEqual(data.CARD_BY_NAME["大黄"].effects, ("清热", "祛湿"))
        self.assertEqual(data.CARD_BY_NAME["大黄"].toxin, 2)

    def test_every_effect_has_zero_toxin_card(self):
        for effect in data.EFFECTS:
            self.assertTrue(
                any(effect in c.effects and c.toxin == 0 for c in data.DECK),
                f"{effect} 没有 0 毒牌",
            )

    def test_env_count_and_fixed_rounds(self):
        self.assertEqual(len(data.FIXED_ROUNDS), 3)
        self.assertEqual(data.ENV_BY_NAME[data.FIXED_ROUNDS[1]].name, "风寒袭表")
        self.assertEqual(data.ENV_BY_NAME[data.FIXED_ROUNDS[4]].name, "寒湿困脾")
        self.assertEqual(data.ENV_BY_NAME[data.FIXED_ROUNDS[7]].name, "正虚邪陷")
        for round_no in (4, 7):
            self.assertTrue(data.ENV_BY_NAME[data.FIXED_ROUNDS[round_no]].enhanced)

    def test_fengre_has_duplicate_effect(self):
        env = data.ENV_BY_NAME["风热犯肺"]
        self.assertEqual([effect for _, effect in env.symptoms], ["清热", "清热"])

    def test_stage_pools(self):
        self.assertIn("风寒袭表", data.STAGE_POOLS[1])
        self.assertEqual(len(data.STAGE_POOLS[2]), 4)
        self.assertEqual(len(data.STAGE_POOLS[3]), 4)
        # 阶段 2/3 的固定强化牌不在池里
        self.assertNotIn("寒湿困脾", data.STAGE_POOLS[2])
        self.assertNotIn("正虚邪陷", data.STAGE_POOLS[3])

    def test_validate_data(self):
        data.validate_data()


if __name__ == "__main__":
    unittest.main()
