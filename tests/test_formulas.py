import unittest

from tcmgame import data, formulas

C = data.CARD_BY_NAME


class FormulaCatalogTest(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(data.FORMULAS), 32)
        self.assertEqual(sum(1 for f in data.FORMULAS if f.kind == "方剂"), 20)
        self.assertEqual(sum(1 for f in data.FORMULAS if f.kind == "药对"), 12)
        self.assertEqual(sum(1 for f in data.FORMULAS if len(f.cards) == 5), 6)

    def test_catalog_validates(self):
        data.validate_data()

    def test_every_formula_has_unique_bonus(self):
        texts = []
        for formula in data.FORMULAS:
            self.assertTrue(formula.bonus_name, formula.name)
            self.assertTrue(formula.bonus_text, formula.name)
            texts.append(formula.bonus_text)
        self.assertEqual(len(texts), len(set(texts)))

    def test_no_forbidden_pair_inside_formula(self):
        for formula in data.FORMULAS:
            for left in formula.cards:
                for right in formula.cards:
                    if left != right:
                        self.assertNotIn(
                            right,
                            data.FORBIDDEN_BY_NAME.get(left, set()),
                            f"{formula.name} 含十八反：{left}+{right}",
                        )


class FormulaMatchTest(unittest.TestCase):
    def test_exact_formula(self):
        picked = [C["桂枝"], C["白芍"], C["生姜"], C["大枣"], C["甘草"]]
        found = formulas.exact_formula(picked)
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "桂枝汤")

    def test_order_does_not_matter(self):
        picked = [C["甘草"], C["大枣"], C["白芍"], C["生姜"], C["桂枝"]]
        self.assertEqual(formulas.exact_formula(picked).name, "桂枝汤")

    def test_pair_and_larger_candidate(self):
        picked = [C["桂枝"], C["白芍"]]
        found = formulas.exact_formula(picked)
        self.assertEqual(found.name, "桂枝+白芍")
        self.assertEqual(found.kind, "药对")

        cands = formulas.candidates(picked)
        names = [item["formula"].name for item in cands]
        self.assertIn("桂枝汤", names)
        guizhi = next(item for item in cands if item["formula"].name == "桂枝汤")
        self.assertEqual(guizhi["missing"], ["生姜", "大枣", "甘草"])

    def test_invalid_combination(self):
        picked = [C["桂枝"], C["海藻"]]
        self.assertIsNone(formulas.exact_formula(picked))
        self.assertEqual(formulas.candidates(picked), [])

    def test_candidate_limit(self):
        cands = formulas.candidates([C["桂枝"]], limit=3)
        self.assertEqual(len(cands), 3)
        self.assertTrue(all("桂枝" in item["formula"].cards for item in cands))

    def test_empty_selection(self):
        self.assertEqual(formulas.candidates([]), [])
        self.assertIsNone(formulas.exact_formula([]))
