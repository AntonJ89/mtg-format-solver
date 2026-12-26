#!/usr/bin/env python3
"""Best-of-3 match simulator: sideboard plans between games, loser chooses play or draw.

usage: simulate_bo3.py deckA.dck deckB.dck -n 100 [-w 4] [--seed 1] [--sideboard plans|auto|none] [--out results.jsonl]

--sideboard plans  the swaps in --plans; a matchup without a plan falls back to Forge's own sideboarding (default)
            auto   Forge's own sideboarding for both decks
            none   both decks keep their game 1 list, for comparison

Writes one JSON line per match (its games nested under "games") and prints match and game win rates.
The sideboarded decks are written next to the results as <out>.A_play.dck and so on.
"""
import argparse, collections, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

import sideboard
from simulate import CLASSES, JAR, RUNDIR, fmt


def boarded_specs(deck, opponent, plans, mode, prefix, side):
    """The runner's two arguments (on the play, on the draw) for a side's games 2 and 3, printing the swaps."""
    if mode == "none":
        return ["-", "-"]
    specs, lines = [], []
    for seat in ("play", "draw"):
        plan = sideboard.find_plan(plans, deck.name, opponent.name, seat == "play") if mode == "plans" else None
        if plan is None:
            specs.append("auto")
            continue
        b = sideboard.apply_plan(deck, plan)
        path = f"{prefix}.{side}_{seat}.dck"
        sideboard.write_dck(b.deck, path)
        specs.append(path)
        line = f"+{', '.join(b.cards_in) or 'nothing'}  -{', '.join(b.cards_out) or 'nothing'}"
        if b.skipped:
            line += f"  (planned but not in this list: {', '.join(b.skipped)})"
        lines.append(line)
    if not lines:
        print(f"{side} {deck.name}: " + ("no plan for this matchup, using" if mode == "plans" else "using") + " Forge's own sideboarding")
    elif len(set(lines)) == 1:
        print(f"{side} {deck.name}: {lines[0]}")
    else:
        for seat, line in zip(("play", "draw"), lines):
            print(f"{side} {deck.name} on the {seat}: {line}")
    return specs


def run_worker(args, first, count, out, specs):
    cmd = ["java", "-Xmx3g", "-Djava.awt.headless=true", "-cp", f"{CLASSES}:{JAR}", "mtgsim.MatchRunner",
           os.path.abspath(args.deckA), os.path.abspath(args.deckB), str(count), str(first), str(args.seed),
           str(args.timeout), out, args.mc or "default"] + specs
    for _ in range(2):  # parallel workers can collide creating ~/.forge on a fresh machine (see simulate.py)
        if os.path.exists(out):
            os.remove(out)
        with open(out + ".log", "w") as log:
            code = subprocess.run(cmd, cwd=RUNDIR, stdout=log, stderr=subprocess.STDOUT).returncode
        if code == 0:
            break
    return code


def report(matches, a, b):
    decided = [m for m in matches if m["winner"] in ("A", "B")]
    print(fmt(f"{a} matches", sum(m["winner"] == "A" for m in decided), len(decided)))
    games = [g for m in matches for g in m["games"] if g["winner"] in ("A", "B")]
    g1 = [g for g in games if g["g"] == 1]
    post = [g for g in games if g["g"] > 1]
    won = lambda gs: sum(g["winner"] == "A" for g in gs)
    print(fmt("  game 1", won(g1), len(g1)))
    print(fmt("  sideboarded games", won(post), len(post)))
    print(fmt("  A on the play", won([g for g in games if g["a_on_play"]]), sum(g["a_on_play"] for g in games)))
    print(fmt("  A on the draw", won([g for g in games if not g["a_on_play"]]), sum(not g["a_on_play"] for g in games)))
    print(fmt("player on the play", sum((g["winner"] == "A") == g["a_on_play"] for g in games), len(games)))
    print(fmt("game 1 winner wins match", *g1_holds(matches)))


def g1_holds(matches):
    ms = [m for m in matches if m["winner"] in ("A", "B") and m["games"][0]["winner"] in ("A", "B")]
    return sum(m["winner"] == m["games"][0]["winner"] for m in ms), len(ms)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deckA"); ap.add_argument("deckB")
    ap.add_argument("-n", type=int, default=100, help="matches")
    ap.add_argument("-w", "--workers", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=120, help="seconds per game")
    ap.add_argument("--mc", choices=["on", "off"])
    ap.add_argument("--sideboard", choices=["plans", "auto", "none"], default="plans")
    ap.add_argument("--plans", default=sideboard.DEFAULT_PLANS)
    ap.add_argument("--out", default="results_bo3.jsonl")
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    da, db = sideboard.read_dck(args.deckA), sideboard.read_dck(args.deckB)
    plans = sideboard.load_plans(args.plans)
    print(f"{da.name}  vs  {db.name}, best of 3")
    specs = boarded_specs(da, db, plans, args.sideboard, out, "A") + boarded_specs(db, da, plans, args.sideboard, out, "B")
    specs += [sideboard.choice(plans, da.name), sideboard.choice(plans, db.name)]

    per = [args.n // args.workers + (i < args.n % args.workers) for i in range(args.workers)]
    t0, first, jobs = time.time(), 0, []
    with ThreadPoolExecutor(args.workers) as ex:
        for i, count in enumerate(per):
            if count:
                part = f"{out}.part{i}"
                jobs.append((part, ex.submit(run_worker, args, first, count, part, specs)))
                first += count
    wall = time.time() - t0

    matches = []
    with open(out, "w") as f:
        for part, job in jobs:
            if job.result():
                print(f"WARNING: a worker failed, see {part}.log", file=sys.stderr)
            if os.path.exists(part):
                for line in open(part):
                    m = {"deck_a": os.path.basename(args.deckA), "deck_b": os.path.basename(args.deckB), **json.loads(line)}
                    matches.append(m)
                    f.write(json.dumps(m) + "\n")
    games = [g for m in matches for g in m["games"]]
    status = dict(collections.Counter(g["status"] for g in games))
    print(f"matches played: {len(matches)} (requested {args.n}), {len(games)} games, status: {status}; "
          f"drawn matches counted out: {sum(m['winner'] == 'draw' for m in matches)}")
    print(f"wall time {wall:.0f}s with {args.workers} workers")
    wrong = sum(g["started"] != ("A" if g["a_on_play"] else "B") for g in games)
    if wrong:
        print(f"WARNING: {wrong} games did not start with the intended player")
    report(matches, da.name, db.name)
    return 0 if len(matches) == args.n else 1


if __name__ == "__main__":
    sys.exit(main())
