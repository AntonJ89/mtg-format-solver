#!/usr/bin/env python3
"""Does each sideboard plan help? Plays the sideboarded deck against the opponent's game 1 deck and compares the win
rate with ordinary game 1s, so only one deck changes at a time.

usage: plan_value.py meta/standard/gauntlet --baseline runs/gauntlet_rr runs/gauntlet_bo3 -n 24 [-j 4] --out runs/plan_value

--baseline  finished meta/run_gauntlet.py folders of the same decks on the same engine build; Bo1 games and the first
            games of best-of-3 matches are both used
Writes <out>/<i>_vs_<j>/ and <out>/plan_value.md. Finished matchups are kept, so a stopped run resumes.
"""
import argparse, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import forge_server  # noqa: E402
import sideboard  # noqa: E402


def baseline_games(folders, files):
    """{(i, j): [wins of i, games]} of game 1 lists for every ordered pair of deck numbers."""
    rec = {}
    for folder in folders:
        for p in json.load(open(os.path.join(folder, "pairs.json"))):
            i, j = files.index(p["A"]), files.index(p["B"])
            for line in open(os.path.join(folder, p["dir"], "results.jsonl")):
                g = json.loads(line)
                g = g["games"][0] if "games" in g else g
                if g["winner"] in ("A", "B"):
                    for pair, side in (((i, j), "A"), ((j, i), "B")):
                        r = rec.setdefault(pair, [0, 0])
                        r[0] += g["winner"] == side
                        r[1] += 1
    return rec


def rate_var(k, n):
    """Win rate and its variance; the variance is smoothed so that 0% and 100% do not look certain."""
    q = (k + 1) / (n + 2)
    return k / n, q * (1 - q) / n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gauntlet")
    ap.add_argument("--baseline", nargs="+", required=True)
    ap.add_argument("--plans", default=sideboard.DEFAULT_PLANS)
    ap.add_argument("-n", type=int, default=24)
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    files = [g["file"] for g in json.load(open(os.path.join(a.gauntlet, "gauntlet.json")))["gauntlet"]]
    decks = [sideboard.read_dck(os.path.join(a.gauntlet, f)) for f in files]
    plans = sideboard.load_plans(a.plans)
    base = baseline_games(a.baseline, files)

    def play(pair, server):
        i, j = pair
        plan = sideboard.find_plan(plans, decks[i].name, decks[j].name)
        if plan is None:
            return pair, None
        d = os.path.join(a.out, f"{i + 1:02d}_vs_{j + 1:02d}")
        res = os.path.join(d, "results.jsonl")
        if not os.path.exists(os.path.join(d, "summary.txt")):
            os.makedirs(d, exist_ok=True)
            deck = os.path.join(d, "boarded.dck")
            sideboard.write_dck(sideboard.apply_plan(decks[i], plan).deck, deck)
            r = subprocess.run([sys.executable, os.path.join(ROOT, "simulate.py"), deck, os.path.join(a.gauntlet, files[j]),
                                "-n", str(a.n), "-w", "1", "--seed", str(a.seed + 100 * i + j), "--out", res],
                               capture_output=True, text=True, env=server.env())
            open(os.path.join(d, "summary.txt"), "w").write(r.stdout + r.stderr)
        games = [json.loads(line) for line in open(res)]
        games = [g for g in games if g["winner"] in ("A", "B")]
        return pair, [sum(g["winner"] == "A" for g in games), len(games)]

    pairs = [(i, j) for i in range(len(decks)) for j in range(len(decks)) if i != j]
    os.makedirs(a.out, exist_ok=True)
    with forge_server.start(a.jobs, os.path.join(a.out, "server.log")) as server, ThreadPoolExecutor(a.jobs) as ex:
        boarded = dict(ex.map(lambda pair: play(pair, server), pairs))

    md = ["# Value of the sideboard plans", "",
          "Win rate of the sideboarded deck against the opponent's game 1 list, minus the win rate of the game 1 list. "
          "The average weighs every matchup equally; +/- is a 95% interval. Single matchups have wide intervals, so read "
          "them only for plans that go badly wrong.", "",
          "| Deck | Game 1 list | Sideboarded | Change |", "|---|---|---|---|"]
    detail = ["", "## By matchup", "", "| Deck | Opponent | Game 1 list | Sideboarded | Change |", "|---|---|---|---|---|"]
    for i, d in enumerate(decks):
        rows = []
        for j, o in enumerate(decks):
            if i == j or not boarded[(i, j)] or (i, j) not in base:
                continue
            (p0, v0), (p1, v1) = rate_var(*base[(i, j)]), rate_var(*boarded[(i, j)])
            rows.append((p0, p1, v0 + v1))
            detail.append(f"| {d.name} | {o.name} | {p0:.0%} of {base[(i, j)][1]} | {p1:.0%} of {boarded[(i, j)][1]} | "
                          f"{100 * (p1 - p0):+.0f} +/- {196 * math.sqrt(v0 + v1):.0f} |")
        if rows:
            k = len(rows)
            p0, p1 = sum(r[0] for r in rows) / k, sum(r[1] for r in rows) / k
            half = 196 * math.sqrt(sum(r[2] for r in rows)) / k
            md.append(f"| {d.name} | {p0:.1%} | {p1:.1%} | {100 * (p1 - p0):+.1f} +/- {half:.1f} |")
    text = "\n".join(md + detail) + "\n"
    open(os.path.join(a.out, "plan_value.md"), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
