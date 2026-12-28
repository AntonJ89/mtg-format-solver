import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pioneer"))
import combo_audit as ca  # noqa: E402


def board(hand, lands, creatures=(), other=()):
    return {"hand": list(hand), "lands": lands, "other": list(other), "life": 20,
            "creatures": [{"name": n, "id": "1", "power": 1, "sick": sick} for n, sick in creatures]}


class HammerRoutes(unittest.TestCase):
    def test_aid_in_play(self):
        s = board([ca.HAMMER], 1, [("Skrelv, Defector Mite", False)], [ca.AID])
        self.assertIn(("Aid in play", 1), ca.hammer_routes(s))

    def test_new_creature_cannot_carry_it(self):
        self.assertEqual(ca.hammer_routes(board([ca.HAMMER], 1, [("Skrelv, Defector Mite", True)], [ca.AID])), [])

    def test_champion_has_haste(self):
        s = board([ca.HAMMER, ca.CHAMPION], 2, [], [ca.AID])
        self.assertEqual(ca.hammer_routes(s), [("Aid in play", 2)])

    def test_champion_equip_costs_five(self):
        ready = [(ca.CHAMPION, False)]
        self.assertEqual(ca.hammer_routes(board([], 4, ready, [ca.HAMMER])), [])
        self.assertEqual(ca.hammer_routes(board([], 5, ready, [ca.HAMMER])), [("equip Champion", 5)])


class GoodPlay(unittest.TestCase):
    def test_four_spark_doubles_deal_exactly_twenty(self):
        self.assertEqual(ca.good_play_kill_rate(4, 0, 20), 1)
        self.assertEqual(ca.good_play_kill_rate(4, 0, 21), 0)

    def test_nothing_left_to_find(self):
        self.assertEqual(ca.good_play_kill_rate(0, 0, 1), 0)


if __name__ == "__main__":
    unittest.main()
