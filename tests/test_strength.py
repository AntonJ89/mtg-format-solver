"""python3 -m unittest discover tests"""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import strength_test as st  # noqa: E402


def game(players, index, winner, b="04"):
    return {"players": players, "a": "03", "b": b, "game": index, "seed": 1, "winner": winner, "ms": 1000}


class Summary(unittest.TestCase):
    def test_draws_are_not_counted_and_setups_are_compared_game_by_game(self):
        rows = [game("default/default", 0, "B"), game("default/default", 1, "A"), game("default/default", 2, "draw"),
                game("deep/default", 0, "A"), game("deep/default", 1, "A"), game("deep/default", 2, "A")]
        text = st.summary(rows, ["default/default", "deep/default"])
        self.assertIn("all: 1/2 = 50.0%", text)
        self.assertIn("all: 3/3 = 100.0%", text)
        self.assertIn("deep/default minus default/default: +50.0%", text)
        self.assertIn("over 2 shared games", text)

    def test_setups_without_games_are_left_out(self):
        self.assertNotIn("max/default", st.summary([game("default/default", 0, "A")], ["default/default", "max/default"]))

    def test_a_rerun_skips_only_the_same_game(self):
        a = game("deep/default", 0, "A")
        self.assertEqual(st.key(a), st.key(dict(a, winner="B")))
        for change in ({"game": 1}, {"seed": 2}, {"players": "default/deep"}, {"b": "06"}):
            self.assertNotEqual(st.key(a), st.key(dict(a, **change)))


if __name__ == "__main__":
    unittest.main()
