import unittest

from tcmgame import data, rules

C = data.CARD_BY_NAME


class CoverageTest(unittest.TestCase):
    def test_partial_and_full(self):
        env = data.ENV_BY_NAME["风寒袭表"]
        self.assertEqual(rules.coverage(env, set()), 0)
        self.assertEqual(rules.coverage(env, {"解表散寒"}), 1)
        self.assertEqual(rules.coverage(env, {"止咳化痰"}), 1)
        self.assertEqual(rules.coverage(env, {"解表散寒", "止咳化痰"}), 2)

    def test_duplicate_effect_counts_two_symptoms(self):
        env = data.ENV_BY_NAME["风热犯肺"]
        self.assertEqual(rules.coverage(env, {"清热"}), 2)

    def test_irrelevant_effect(self):
        env = data.ENV_BY_NAME["风寒袭表"]
        self.assertEqual(rules.coverage(env, {"祛湿"}), 0)

    def test_card_union(self):
        env = data.ENV_BY_NAME["风寒袭表"]
        self.assertEqual(
            rules.coverage(env, rules.effects_of([C["桂枝"], C["桔梗"]])), 2
        )


class DamageTest(unittest.TestCase):
    def test_table(self):
        self.assertEqual(rules.damage(0, 0), 3)
        self.assertEqual(rules.damage(1, 0), 2)
        self.assertEqual(rules.damage(2, 0), 0)
        self.assertEqual(rules.damage(0, 1), 4)
        self.assertEqual(rules.damage(1, 1), 3)
        self.assertEqual(rules.damage(2, 1), 0)
        self.assertEqual(rules.damage(0, 2), 5)
        self.assertEqual(rules.damage(1, 2), 4)
        self.assertEqual(rules.damage(2, 2), 0)


class SyndromeTest(unittest.TestCase):
    def setUp(self):
        self.enhanced = data.ENV_BY_NAME["寒湿困脾"]
        self.normal = data.ENV_BY_NAME["风寒袭表"]

    def test_enhanced_stacks_when_not_full(self):
        self.assertTrue(rules.stacks_syndrome(self.enhanced, 0, 0))
        self.assertTrue(rules.stacks_syndrome(self.enhanced, 1, 1))
        self.assertFalse(rules.stacks_syndrome(self.enhanced, 2, 0))

    def test_normal_never_stacks(self):
        self.assertFalse(rules.stacks_syndrome(self.normal, 0, 0))

    def test_cap_two(self):
        self.assertFalse(rules.stacks_syndrome(self.enhanced, 0, 2))


class HeartAttackTest(unittest.TestCase):
    def test_threshold(self):
        self.assertFalse(rules.heart_attack_triggers(2))
        self.assertTrue(rules.heart_attack_triggers(3))

    def test_damage(self):
        self.assertEqual(rules.heart_attack_damage(0, 2), 0)
        self.assertEqual(rules.heart_attack_damage(0, 3), 2)
        self.assertEqual(rules.heart_attack_damage(1, 3), 1)
        self.assertEqual(rules.heart_attack_damage(2, 9), 1)


class FusionTest(unittest.TestCase):
    def test_toxin_max_not_sum(self):
        self.assertEqual(rules.fusion_toxin([C["麻黄"], C["附子"]]), 3)
        self.assertEqual(rules.fusion_toxin([C["麻黄"], C["甘草"]]), 1)
        self.assertEqual(rules.fusion_toxin([C["甘草"], C["生姜"]]), 0)

    def test_guizhi_does_not_reduce_toxin(self):
        # 桂枝带调和标签，但不是调和牌
        self.assertEqual(rules.fusion_toxin([C["桂枝"], C["麻黄"]]), 2)

class HealTest(unittest.TestCase):
    def test_heal_rounds(self):
        self.assertEqual(rules.heal_amount(1), 0)
        self.assertEqual(rules.heal_amount(3), 1)
        self.assertEqual(rules.heal_amount(6), 1)
        self.assertEqual(rules.heal_amount(9), 0)


class PreviewTest(unittest.TestCase):
    def test_preview(self):
        env = data.ENV_BY_NAME["风寒袭表"]
        preview = rules.preview(env, {"解表散寒"}, 1, 4)
        self.assertEqual(preview.covered, 1)
        self.assertEqual(preview.damage, 3)
        self.assertEqual(preview.heart_attack, 1)
        self.assertEqual(preview.toxin_after, 1)

    def test_preview_full_cover(self):
        env = data.ENV_BY_NAME["风寒袭表"]
        preview = rules.preview(env, {"解表散寒", "止咳化痰"}, 0, 2)
        self.assertEqual(preview.covered, 2)
        self.assertEqual(preview.damage, 0)
        self.assertEqual(preview.heart_attack, 0)
        self.assertEqual(preview.toxin_after, 2)


if __name__ == "__main__":
    unittest.main()
