"""Tests for the weekly refresh: python3 -m unittest meta/test_refresh.py"""
import os, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archetypes as ar  # noqa: E402
import carddb  # noqa: E402
import fetch_decklists as fd  # noqa: E402
import refresh as rf  # noqa: E402


def row(name, share):
    return dict(archetype=name, share=share)


class Gauntlet(unittest.TestCase):
    def test_a_deck_joins_at_one_share_and_leaves_at_a_lower_one(self):
        rows = [row("A", .10), row("Old", .025), row("Newcomer", .025), row("Fading", .019)]
        got = ar.pick_gauntlet(rows, {"A": 1, "Old": 1, "Fading": 1}, 14, .03, .02)
        self.assertEqual([r["archetype"] for r in got], ["A", "Old"])

    def test_without_shares_it_is_the_top_n(self):
        self.assertEqual(len(ar.pick_gauntlet([row("A", .1), row("B", .001)], {}, 2)), 2)

    def test_list_is_kept_only_while_typical(self):
        now = [{"Bolt": 4, "Shock": 4, "Mountain": 20}] * 3
        self.assertTrue(ar.still_typical({"Bolt": 4, "Shock": 3, "Mountain": 21}, now, 1.0, {}, .95))
        self.assertFalse(ar.still_typical({"Counterspell": 8, "Island": 20}, now, 1.0, {}, .95))

    def test_file_names_survive_a_change_of_rank(self):
        prev = {"A": dict(file="01_a.dck"), "B": dict(file="02_b.dck"), "Gone": dict(file="03_gone.dck")}
        self.assertEqual(ar.file_names(["B", "A", "New One"], prev), {"B": "02_b.dck", "A": "01_a.dck", "New One": "03_new_one.dck"})
        self.assertEqual(ar.file_names(["B", "A"], {}), {"B": "01_b.dck", "A": "02_a.dck"})

    def test_changes(self):
        g = lambda a, p: dict(archetype=a, source_list=dict(player=p, url="u"))
        self.assertEqual(rf.gauntlet_changes([g("A", 1), g("B", 1), g("C", 1)], [g("A", 1), g("B", 2), g("D", 1)]),
                         (["D"], ["C"], ["B"]))


class Vanished(unittest.TestCase):
    def test_banned_card_is_found_and_a_rare_one_is_not(self):
        old = [dict(date="2026-12-01", main={"Banned": 4, "Bolt": 4, **({"Rare": 1} if i == 0 else {})}, side={}) for i in range(50)]
        new = [dict(date="2026-12-20", main={"Bolt": 4}, side={}) for _ in range(20)]
        self.assertEqual(ar.vanished_cards(old + new), ["Banned"])


class Mirror(unittest.TestCase):
    def test_shallow_clone_moves_to_a_new_commit(self):
        with tempfile.TemporaryDirectory() as t:
            src, clone = os.path.join(t, "src"), os.path.join(t, "clone")
            git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], check=True)
            def commit(text):
                with open(os.path.join(src, "f"), "w") as f:
                    f.write(text)
                git("-C", src, "add", "f")
                git("-C", src, "commit", "-q", "-m", text)
            git("init", "-q", src)
            commit("one")
            git("clone", "-q", "--depth", "1", "file://" + src, clone)
            commit("two")
            commit("three")
            fd.update_shallow(clone)
            with open(os.path.join(clone, "f")) as f:
                self.assertEqual(f.read(), "three")


class Names(unittest.TestCase):
    def test_repeated_event_is_counted_once(self):
        d = lambda day, n: dict(source="mtgo.com", date=f"2026-11-{day}", url=f"https://www.mtgo.com/decklist/standard-challenge-32-2026-11-{day}{n}#deck_x")
        got = fd.drop_repeats([d("05", 12858925), d("20", 12858925), d("20", 12858930)])
        self.assertEqual([x["date"] for x in got], ["2026-11-20", "2026-11-20"])

    def test_mtgo_only_name_finds_the_forge_card(self):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "cardsfolder"))
            with open(os.path.join(t, "cardsfolder", "s.txt"), "w") as f:
                f.write("Name:Superior Spider-Man\nVariant:UniversesWithin:FlavorName:Kavaero, Mind-Bitten\nManaCost:2 U B\nTypes:Creature\n")
            db = carddb.load(t)
        self.assertEqual(carddb.lookup(db, "Kavaero, Mind-Bitten").name, "Superior Spider-Man")
        self.assertEqual(ar.forge_names("Name=X\n[Main]\n4 Kavaero, Mind-Bitten\n", db), "Name=X\n[Main]\n4 Superior Spider-Man\n")


class Flags(unittest.TestCase):
    def test_script_names(self):
        self.assertEqual(rf.script_name("Jace's Machinations"), "jaces_machinations.txt")
        self.assertEqual(rf.script_name("Séance-Caller, the Old"), "seance_caller_the_old.txt")

    def test_same_card_in_two_decks_is_one_flag(self):
        audit = [dict(deck=d, card="Vampire", flags=["NEVER_USED"], seen=30, cast=0, activated=0) for d in ("X", "Y")]
        f = rf.collect_flags({}, audit, 100, None)
        self.assertEqual((f["Vampire"]["decks"], f["Vampire"]["detail"]), (["X", "Y"], "drawn 60 times, cast 0"))

    def test_first_seen_date_is_kept_until_the_problem_changes(self):
        before = {"A": dict(kind="never cast", since="d1"), "B": dict(kind="never cast", since="d1"), "C": dict(kind="never cast", since="d1")}
        now = {"A": dict(kind="never cast"), "B": dict(kind="rarely cast")}
        self.assertEqual(rf.date_flags(now, before, "d2"), (["B"], ["C"]))
        self.assertEqual((now["A"]["since"], now["B"]["since"]), ("d1", "d2"))


if __name__ == "__main__":
    unittest.main()
