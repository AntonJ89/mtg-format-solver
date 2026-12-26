"""python3 -m unittest discover tests"""
import glob, json, os, sys, tempfile, unittest
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sideboard as sb  # noqa: E402


def deck(main, side):
    return sb.Deck("Test", OrderedDict(main), OrderedDict(side))


class ApplyPlan(unittest.TestCase):
    def setUp(self):
        self.deck = deck({"Bolt": 4, "Bear": 2, "Forest": 24}, {"Duress": 3, "Bolt": 0, "Bear": 1})

    def test_swaps_and_keeps_the_75(self):
        b = sb.apply_plan(self.deck, {"in": ["2 Duress", "1 Bear"], "out": ["3 Bolt"]})
        self.assertEqual(b.deck.main, {"Bolt": 1, "Bear": 3, "Forest": 24, "Duress": 2})
        self.assertEqual(b.deck.side["Bolt"], 3)
        self.assertNotIn("Bear", b.deck.side)
        self.assertEqual(self.deck.main["Bolt"], 4, "the game 1 deck is untouched")

    def test_missing_cards_never_change_the_deck_size(self):
        b = sb.apply_plan(self.deck, {"in": ["2 Negate", "4 Duress"], "out": ["1 Swan", "2 Bear", "4 Bolt"]})
        self.assertEqual(sum(b.deck.main.values()), 30)
        self.assertEqual((b.cards_in, b.cards_out), (["3 Duress"], ["2 Bear", "1 Bolt"]))
        self.assertEqual(b.skipped, ["2 Negate", "1 Duress", "1 Swan"])


class Plans(unittest.TestCase):
    PLANS = {"mydeck": {"on_choice": "draw", "vs": {"Dimir X (new)": {"in": ["1 A"], "out": ["1 B"], "draw": {"in": ["1 C"]}}}}}

    def test_seat_override_and_names(self):
        self.assertEqual(sb.find_plan(self.PLANS, "My Deck", "dimir_x", True), {"in": ["1 A"], "out": ["1 B"]})
        self.assertEqual(sb.find_plan(self.PLANS, "My Deck", "Dimir X", False), {"in": ["1 C"], "out": ["1 B"]})
        self.assertIsNone(sb.find_plan(self.PLANS, "My Deck", "Other"))

    def test_choice(self):
        self.assertEqual(sb.choice(self.PLANS, "My Deck"), "draw")
        self.assertEqual(sb.choice(self.PLANS, "Other"), "play")

    def test_never_cast_cards_stay_out(self):
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "p.json")
            with open(path, "w") as f:
                json.dump({"never_cast": {"X": ""}, "decks": {"D": {"vs": {"O": {"in": ["1 X", "1 Y"], "out": ["2 Z"]}}}}}, f)
            self.assertEqual(sb.find_plan(sb.load_plans(path), "D", "O")["in"], ["1 Y"])

    def test_every_gauntlet_deck_survives_a_round_trip(self):
        plans = sb.load_plans()
        decks = [sb.read_dck(p) for p in glob.glob(os.path.join(ROOT, "meta", "standard", "gauntlet", "*.dck"))]
        self.assertTrue(decks)
        for d in decks:
            for o in decks:
                plan = sb.find_plan(plans, d.name, o.name)
                if plan is None:
                    continue
                b = sb.apply_plan(d, plan).deck
                with tempfile.TemporaryDirectory() as t:
                    path = os.path.join(t, "x.dck")
                    sb.write_dck(b, path)
                    self.assertEqual(sb.read_dck(path), b)
                self.assertEqual(sum(b.main.values()), sum(d.main.values()))
                total = lambda x: {c: x.main.get(c, 0) + x.side.get(c, 0) for c in {**x.main, **x.side}}
                self.assertEqual(total(b), total(d))


if __name__ == "__main__":
    unittest.main()
