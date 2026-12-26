import os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import misplays  # noqa: E402


def log(*lines):
    with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as f:
        f.write("\n".join(lines))
    return f.name


class MisplaysTest(unittest.TestCase):
    cards = misplays.Cards(os.devnull)

    def kinds(self, *lines):
        return [k for _, k, _ in misplays.check(misplays.parse(log(*lines)), "A", self.cards)]

    def test_dies_with_a_free_blocker(self):
        blocker = "STATE|attack|A|3|0/0||Bear#1 2/2;|"
        state = ["TURN\tTurn 2 (B)", "INFORMATION\t" + blocker, "INFORMATION\tSTATE|attack|B|20|0/0||Ogre#2 3/3 T;|",
                 "COMBAT\tB assigned Ogre (2) to attack A.", "COMBAT\tA didn't block Ogre (2)."]
        end = "GAME_OUTCOME\tA has lost because life total reached 0"
        self.assertEqual(self.kinds(*state, "DAMAGE\tOgre (2) deals 3 combat damage to A.", end), ["died_with_blockers"])
        self.assertEqual(self.kinds(*state, "DAMAGE\tBolt (3) deals 3 non-combat damage to A.", end), [])

    def test_dumped_hand_only_on_own_turn(self):
        discards = ["DISCARD\tA discards Island."] * 3
        self.assertEqual(self.kinds("TURN\tTurn 1 (A)", *discards), ["dumped_hand"])
        self.assertEqual(self.kinds("TURN\tTurn 1 (B)", *discards), [])


if __name__ == "__main__":
    unittest.main()
