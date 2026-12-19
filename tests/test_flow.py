import random
import unittest

from tcmgame.engine import Game
from tcmgame.policy import make_policy
from tcmgame.runner import run_game


class FlowTest(unittest.TestCase):
    def test_greedy_games_complete(self):
        for seed in range(10):
            game = Game(seed=seed)
            run_game(game, make_policy("greedy"))
            self.assertTrue(game.over, f"seed {seed} 没有结束")
            self.assertGreaterEqual(game.round, 1)
            self.assertLessEqual(game.round, 9)

    def test_random_games_complete(self):
        for seed in range(10):
            game = Game(seed=seed)
            run_game(game, make_policy("random", random.Random(seed)))
            self.assertTrue(game.over, f"seed {seed} 随机策略没有结束")

    def test_catalog_games_complete(self):
        for seed in range(10):
            game = Game(seed=seed)
            run_game(game, make_policy("greedy", fusion_mode="catalog"))
            self.assertTrue(game.over, f"seed {seed} 方剂策略没有结束")

    def test_none_games_complete(self):
        for seed in range(5):
            game = Game(seed=seed)
            run_game(game, make_policy("greedy", fusion_mode="none"))
            self.assertTrue(game.over, f"seed {seed} 禁用策略没有结束")
            self.assertEqual(game.fusions, 0)

    def test_deterministic_event_stream(self):
        first = Game(seed=42)
        run_game(first, make_policy("greedy"))
        second = Game(seed=42)
        run_game(second, make_policy("greedy"))
        self.assertEqual([e.kind for e in first.events], [e.kind for e in second.events])
        self.assertEqual([e.text for e in first.events], [e.text for e in second.events])

    def test_same_seed_same_initial_hand(self):
        first = Game(seed=7)
        second = Game(seed=7)
        self.assertEqual([c.name for c in first.hand], [c.name for c in second.hand])

    def test_different_seeds_differ(self):
        hands = {tuple(card.name for card in Game(seed=seed).hand) for seed in range(5)}
        self.assertGreater(len(hands), 1)


if __name__ == "__main__":
    unittest.main()
