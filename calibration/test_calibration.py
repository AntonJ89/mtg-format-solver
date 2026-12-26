"""python3 -m unittest calibration/test_calibration.py"""
import json, os, random, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import real_records as rr  # noqa: E402
import score  # noqa: E402


class RealRecords(unittest.TestCase):
    def test_small_event_is_compared_with_50_percent(self):
        got = rr.combine([("e", "x", 6, 4), ("e", "y", 4, 6)], {"e": 1.0})
        self.assertAlmostEqual(got["x"]["real"], 0.6)
        self.assertAlmostEqual(got["x"]["se"], 0.5 / 10 ** 0.5, places=4)

    def test_average_deck_of_a_cut_event_is_50_percent(self):
        got = rr.combine([("e", "x", 6, 4), ("e", "y", 6, 4)], {"e": 0.5})
        self.assertAlmostEqual(got["x"]["raw"], 0.6)
        self.assertAlmostEqual(got["x"]["real"], 0.5)

    def test_squeezed_edge_is_scaled_back_up(self):
        got = rr.combine([("e", "x", 55, 45), ("e", "y", 45, 55)], {"e": 0.5})
        self.assertAlmostEqual(got["x"]["real"], 0.6)

    def test_only_cut_events_flatter_the_published_decks(self):
        full, full_rate = rr.visible_share(32, events=1500)
        cut, cut_rate = rr.visible_share(50, events=1500)
        self.assertAlmostEqual(full_rate, 0.5)
        self.assertGreater(cut_rate, 0.58)
        self.assertLess(cut, full)


class Score(unittest.TestCase):
    def test_slug_ignores_rank_prefix_and_matches_archetype_name(self):
        self.assertEqual(score.slug("meta/02_azorius_momo.dck"), score.slug("Azorius Momo"))
        self.assertEqual(score.slug("05_dimir_uldaros_theorix_new.dck"), score.slug("Dimir Uldaros Theorix (new)"))

    def test_load_results_orients_pairs_and_drops_undecided(self):
        rows = [("01_z.dck", "02_a.dck", "A"), ("01_z.dck", "02_a.dck", "B"), ("02_a.dck", "01_z.dck", "A"),
                ("01_z.dck", "02_a.dck", "draw")]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.writelines(json.dumps(dict(A=a, B=b, winner=w)) + "\n" for a, b, w in rows)
        self.addCleanup(os.remove, f.name)
        self.assertEqual(score.load_results(f.name), {("a", "z"): [2, 3]})

    def test_deck_rates(self):
        got = score.deck_rates({("a", "b"): [30, 40]}, dict(a=0.5, b=0.5), bo3=True)
        self.assertAlmostEqual(got["a"][0], 0.5 * 0.5 + 0.5 * 0.75)
        self.assertAlmostEqual(got["a"][0] + got["b"][0], 1)
        bo1 = score.deck_rates({("a", "b"): [30, 40]}, dict(a=0.5, b=0.5), bo3=False)
        self.assertAlmostEqual(bo1["a"][0], 0.25 + 0.5 * 0.84375)

    def test_match_rate_agrees_with_played_out_matches(self):
        rng, wins = random.Random(1), 0
        for _ in range(40000):
            w = [rng.random() < 0.6 for _ in range(3)]
            wins += sum(w) >= 2
        self.assertAlmostEqual(score.match_rate(0.6), wins / 40000, delta=0.01)

    def test_perfect_simulator_scores_at_the_noise_floor(self):
        rng, decks = random.Random(2), {}
        for i in range(3000):
            t = rng.gauss(0.5, 0.05)
            decks[str(i)] = dict(sim=rng.gauss(t, 0.03), sim_se=0.03, real=rng.gauss(t, 0.04), real_se=0.04)
        s = score.summary(decks)
        self.assertAlmostEqual(s["avg_gap"], s["noise_gap"], delta=0.002)
        self.assertLess(s["true_gap"], 0.012)

    def test_change_sees_a_real_improvement_and_ignores_none(self):
        run = lambda off: {str(i): dict(sim=0.5 + off * (-1) ** i, sim_se=0.02, real=0.5, real_se=0.05) for i in range(10)}
        p, lo, hi, n = score.change(run(0.15), run(0.05))
        self.assertAlmostEqual(p, -0.10)
        self.assertLess(hi, 0)
        p, lo, hi, n = score.change(run(0.1), run(0.1))
        self.assertTrue(p == 0 and lo < 0 < hi)

    def test_runs_with_different_decks_are_not_compared(self):
        real = dict(window=["a", "b"], archetypes={d: dict(real=0.5, se=0.05) for d in "xyz"})
        run = lambda label, decks: dict(date="d", label=label, bo3=False, source="s", total=1,
                                        decks={d: dict(sim=s, se=0.02, games=9) for d, s in zip(decks, (0.4, 0.5, 0.6))})
        rows = score.report([run("r1", "xy"), run("r2", "xyz"), run("r3", "xyz")], real, {}).splitlines()
        self.assertIn("different decks", next(r for r in rows if "| r2 |" in r))
        self.assertIn("3 decks", next(r for r in rows if "| r3 |" in r))


if __name__ == "__main__":
    unittest.main()
