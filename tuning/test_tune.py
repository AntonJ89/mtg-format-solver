"""python3 tuning/test_tune.py  (no Forge needed)"""
import collections, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tune  # noqa: E402

Card = collections.namedtuple("Card", "types text is_land")
DB = {"Plains": Card("Basic Land Plains", "", True), "Bear": Card("Creature", "", False), "Bolt": Card("Instant", "", False)}
GAUNTLET = [dict(w=0.6, name="x", path="x"), dict(w=0.3, name="y", path="y"), dict(w=0.1, name="z", path="z")]


class FakeEngine:
    """Deck A wins when slot 0 is seen and holds a Bolt; every third seed sees slot 0."""
    def __init__(self): self.calls = []
    def play(self, jobs, label=""):
        self.calls.append(len(jobs))
        return [dict(status="ok", turns=6 if "Odd" in m else 5, seen=[0] if s % 3 == 0 else [1],
                     winner="A" if s % 3 == 0 and m[0] == "Bolt" else "B") for m, _, _, s, _ in jobs]


class Tests(unittest.TestCase):
    def test_swap_keeps_other_slots(self):
        m, s = tune.apply_swap(["Bear", "Bear", "Plains"], [], ["Bear"], ["Bolt"], DB)
        self.assertEqual((m, s), (["Bear", "Bolt", "Plains"], []))

    def test_fifth_copy_comes_from_sideboard_or_is_refused(self):
        m, s = tune.apply_swap(["Bolt"] * 3 + ["Bear"], ["Bolt"], ["Bear"], ["Bolt"], DB)
        self.assertEqual((m, s), (["Bolt"] * 4, ["Bear"]))
        with self.assertRaises(ValueError):
            tune.apply_swap(["Bolt"] * 4 + ["Bear"], [], ["Bear"], ["Bolt"], DB)
        tune.apply_swap(["Plains"] * 9 + ["Bear"], [], ["Bear"], ["Plains"], DB)

    def test_schedule_is_weighted_balanced_and_nested(self):
        g = tune.schedule(GAUNTLET, 200, 1)
        self.assertEqual(collections.Counter(j for j, _, _ in g), {0: 120, 1: 60, 2: 20})
        self.assertEqual(sum(p for _, _, p in g), 100)
        self.assertEqual(tune.schedule(GAUNTLET, 80, 1), g[:80])
        self.assertFalse({s for _, s, _ in g} & {s for _, s, _ in tune.schedule(GAUNTLET, 200, 2)})

    def test_compare_replays_only_seen_slots(self):
        t = tune.Tuner(FakeEngine(), GAUNTLET, probe=4)
        c = tune.Candidate("x", ["Bolt", "Bear"], [], ["Bear", "Bear"])
        games = tune.schedule(GAUNTLET, 60, 0)
        _, (r,) = t.compare(["Bear", "Bear"], [], [c], games, "t")
        self.assertEqual(t.e.calls, [60, 4, 24])
        full = tune.estimate([1.0 if s % 3 == 0 else 0.0 for _, s, _ in games], games, GAUNTLET)[0]
        self.assertAlmostEqual(r["diff"], full)
        self.assertGreater(r["diff"], 0.2)

    def test_compare_replays_everything_when_the_ai_reacts(self):
        t = tune.Tuner(FakeEngine(), GAUNTLET, probe=4)
        c = tune.Candidate("x", ["Odd", "Bear"], [], ["Bear", "Bear"])
        _, (r,) = t.compare(["Bear", "Bear"], [], [c], tune.schedule(GAUNTLET, 60, 0), "t")
        self.assertEqual((r["replayed"], t.saved), (60, 0))

    def test_estimate_reweights_and_ignores_failed_games(self):
        games = [(0, 0, True), (0, 0, False), (1, 1, True), (1, 1, False)]
        g = [dict(w=0.75), dict(w=0.25)]
        self.assertAlmostEqual(tune.estimate([1, 1, 0, 0], games, g)[0], 0.75)
        self.assertAlmostEqual(tune.estimate([1, None, 0, 0], games, g)[0], 0.75)

    def test_rungs_and_swap_text(self):
        self.assertEqual(tune.rungs(16, 100, 2), [(16, 100), (8, 200), (4, 400), (2, 800)])
        self.assertEqual(tune.rungs(2, 100, 2), [(2, 100)])
        self.assertEqual(tune.parse_swap("1 Momo, Friendly Flier, 2 Bear > 3 Plains"),
                         (["Momo, Friendly Flier", "Bear", "Bear"], ["Plains"] * 3))


if __name__ == "__main__":
    unittest.main()
