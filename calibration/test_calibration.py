"""python3 -m unittest calibration/test_calibration.py"""
import json, math, os, random, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_events as fe  # noqa: E402
import matchups  # noqa: E402
import pairings  # noqa: E402
import real_records as rr  # noqa: E402
import score  # noqa: E402


class RealRecords(unittest.TestCase):
    def test_only_cut_events_flatter_the_published_decks(self):
        full, cut = rr.event_model(32, events=1500), rr.event_model(50, events=1500)
        self.assertAlmostEqual(full["win_rate"], 0.5)
        self.assertGreater(cut["win_rate"], 0.57)
        self.assertLess(cut["full"][1], full["full"][1])  # a cut event says less about each list

    def test_tiebreakers_add_information(self):
        m = rr.event_model(40, events=1500)
        self.assertGreater(m["full"][1], m["record"][1])

    def test_average_list_of_an_event_gets_the_offset(self):
        models = {"e": dict(record=([1.0, -1.0], 10.0, 0.01))}
        got = rr.list_edges([("e", "x", "p", [6, 4], 0), ("e", "y", "q", [6, 4], 0)], models)
        self.assertEqual([round(e, 6) for _, _, e, _, _ in got], [0.01, 0.01])

    def test_fit_does_not_credit_the_deck_for_the_pilot(self):
        # ace wins 10 points more than others with any deck; x is played only by ace, y by ace and many others
        edges = [("x", "ace", 0.10, 15, 0)] * 30 + [("y", "ace", 0.10, 15, 0)] * 30 + [("y", str(i), 0.0, 15, 0) for i in range(300)]
        with_pilots, without = rr.fit(edges, 0.4), rr.fit(edges, 0.0)
        self.assertAlmostEqual(without["x"][0], 0.10)
        self.assertLess(with_pilots["x"][0], 0.03)
        self.assertGreater(with_pilots["x"][1], without["x"][1])

    def test_old_events_count_less_and_the_latest_period_is_reported(self):
        edges = [("x", str(i), 0.10 * (i % 2), 15, i % 2) for i in range(400)]  # was +10 points, is now 0
        self.assertLess(rr.fit(edges, 0.2, 0.05)["x"][0], 0.03)
        self.assertAlmostEqual(rr.fit(edges, 0.2, 0.0001)["x"][0], 0.05, delta=0.005)

    def test_recovers_known_strengths_with_honest_errors(self):
        rng, strength, z = random.Random(4), [0.3, 0.1, 0.0, -0.1, -0.3], []
        models = {n: rr.event_model(n, events=2000) for n in (30, 48)}
        for season in range(12):
            rows, size = [], {}
            for e in range(30):
                size[e] = (30, 48)[e % 2]
                rows += [(e, str(d), f"{e}-{i}", f, 0) for i, (d, f) in enumerate(rr.simulate_event(rng, size[e], strength, rr.SKILL_SD))]
            got = rr.fit(rr.list_edges(rows, {e: models[n] for e, n in size.items()}))
            z += [(got[str(d)][0] - (1 / (1 + math.exp(-x)) - 0.5)) / got[str(d)][1] for d, x in enumerate(strength)]
        self.assertAlmostEqual(math.sqrt(sum(x * x for x in z) / len(z)), 1, delta=0.35)


class Results(unittest.TestCase):
    def test_playoff_is_taken_out_of_the_swiss_record(self):
        st = lambda i, n, rank, score: dict(loginid=i, login_name=n, rank=str(rank), score=str(score), opponentmatchwinpercentage="0.5",
                                            gamewinpercentage="0.6", opponentgamewinpercentage="0.5")
        data = dict(standings=[st("1", "a", 1, 12), st("2", "b", 2, 12)], winloss=[dict(loginid="1", wins="4", losses="2"), dict(loginid="2", wins="4", losses="1")],
                    brackets=[dict(matches=[dict(players=[dict(loginid=1, winner=False), dict(loginid=2, winner=True)])])])
        rows, playoff = fe.swiss_and_playoff(data)
        self.assertEqual([r[:4] for r in rows], [["a", 4, 1, 0], ["b", 3, 1, 1]])  # b: 12 points from 3 wins and a bye
        self.assertEqual(playoff, [["b", "a"]])

    def test_event_number_ignores_the_date(self):
        self.assertEqual(rr.event_number("standard-challenge-32-2026-11-0512858925"), rr.event_number("standard-challenge-32-2026-11-2012858925"))

    def test_pairings_of_a_small_event_are_recovered(self):
        try:
            import ortools, numpy  # noqa: F401
        except ImportError:
            self.skipTest("needs ortools and numpy")
        rows, true = pairings.simulate(16, 5)
        got = pairings.solve(rows, samples=6)
        sure = {(a, b) if w > 0.5 else (b, a) for a, b, c, w in got if c * max(w, 1 - w) > 0.99}
        self.assertTrue(sure <= true)
        self.assertGreater(len(sure), 0.6 * len(true))

    def test_matchups_orient_pairs_and_skip_mirrors(self):
        arch = {("1", p): a for p, a in dict(p="B", q="A", r="A").items()}
        ev = [dict(slug="x-2026-01-011", swiss=[["p", "q", 1, 1], ["q", "r", 1, 1]], playoff=[["r", "p"]])]
        self.assertEqual(matchups.tally(ev, arch)[0], {("A", "B"): [1, 2]})

    def test_compare_rewards_a_simulator_that_is_right(self):
        real = {("a", "b"): [70, 100], ("a", "c"): [40, 100]}
        good = matchups.compare(real, {("a", "b"): [700, 1000], ("a", "c"): [400, 1000]}, bo3=True)
        bad = matchups.compare(real, {("a", "b"): [300, 1000], ("a", "c"): [600, 1000]}, bo3=True)
        self.assertGreater(good["gain"], 0)
        self.assertLess(bad["gain"], 0)
        self.assertAlmostEqual(good["slope"], 1, delta=0.05)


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
