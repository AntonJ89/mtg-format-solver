#!/usr/bin/env python3
"""Pit AI players of different strength against each other over a set of matchups.

usage: tools/strength_test.py --a 03,07 --b 04,06,10 --players default/default deep/default -n 20 --out runs/strength.jsonl

Each "X/Y" gives the --a decks player X and the --b decks player Y (specs: runner/src/mtgsim/PlayerSpec.java).
Every setup plays the same game numbers from the same shuffles, half of them on the play. Setups are interleaved, so
a run that is stopped early still compares like with like, and a rerun carries on where it stopped. The searches are
limited by time: keep -j at or below the number of cores, and don't compare runs made under different load.
"""
import argparse, json, math, os, queue, subprocess, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from simulate import wilson

GAUNTLET = os.path.join(ROOT, "meta", "standard", "gauntlet")


def deck(number):
    return next(os.path.join(GAUNTLET, f) for f in sorted(os.listdir(GAUNTLET))
                if f.startswith(number + "_") and f.endswith(".dck"))


def read(path):
    return [json.loads(line) for line in open(path)] if os.path.exists(path) else []


def key(g):
    return g["players"], g["a"], g["b"], g["game"], g["seed"]


def worker(args, jobs, lock, idx):
    """One warm JVM that plays games from the queue until it is empty; a JVM that dies loses only its current game."""
    # MTGSIM_OVERRIDE: classes to use instead of the ones in forge.jar, for trying an engine change without a full build
    cp = ":".join(filter(None, [os.environ.get("MTGSIM_OVERRIDE"), args.classes, os.path.join(ROOT, "forge.jar")]))
    proc = None
    with open(f"{args.out}.worker{idx}.log", "a") as log:
        while True:
            try:
                players, a, b, index = jobs.get_nowait()
            except queue.Empty:
                break
            if proc is None or proc.poll() is not None:
                proc = subprocess.Popen(["java", "-Xmx3g", "-XX:+UseSerialGC", "-Djava.awt.headless=true", "-cp", cp,
                                         "mtgsim.StrengthRunner"], cwd=os.path.join(ROOT, "run"), text=True,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
            try:
                proc.stdin.write("\t".join([deck(a), deck(b), *players.split("/"), str(index), str(args.seed), str(args.timeout)]) + "\n")
                proc.stdin.flush()
                line = next((l for l in proc.stdout if l.startswith("RESULT\t")), None)
            except BrokenPipeError:
                line = None
            if line is None:
                print(f"no result: {players} {a} vs {b} game {index}, see {log.name}", file=sys.stderr)
                proc = None
                continue
            row = {"players": players, "a": a, "b": b, "seed": args.seed, **json.loads(line.split("\t", 1)[1])}
            with lock, open(args.out, "a") as f:
                f.write(json.dumps(row) + "\n")
        if proc:
            proc.stdin.close()
            proc.wait()


def summary(rows, setups):
    lines, results = [], {}
    for players in setups:
        mine = [g for g in rows if g["players"] == players]
        if not mine:
            continue
        lines.append(f"\n{players}")
        won = decided_total = 0
        for a, b in sorted({(g["a"], g["b"]) for g in mine}):
            games = [g for g in mine if (g["a"], g["b"]) == (a, b)]
            decided = [g for g in games if g["winner"] in ("A", "B")]
            wins = sum(g["winner"] == "A" for g in decided)
            won += wins
            decided_total += len(decided)
            for g in decided:
                results[players, a, b, g["game"], g["seed"]] = g["winner"] == "A"
            lines.append(f"  {a} vs {b}: {wins:3}/{len(decided):<3} undecided {len(games) - len(decided)}"
                         f"  {sum(g['ms'] for g in games) / len(games) / 1000:.0f} s/game")
        p, lo, hi = wilson(won, decided_total)
        lines.append(f"  all: {won}/{decided_total} = {p:.1%}  95% [{lo:.1%}, {hi:.1%}]")
    base = setups[0]
    for players in setups[1:]:  # same shuffles, so compare game by game
        d = [results[k] - results[(base,) + k[1:]] for k in results if k[0] == players and (base,) + k[1:] in results]
        if len(d) > 1:
            m = sum(d) / len(d)
            se = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1) / len(d))
            lines.append(f"{players} minus {base}: {m:+.1%} +/- {1.96 * se:.1%} over {len(d)} shared games")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a", required=True, type=lambda s: s.split(","), help="gauntlet numbers, e.g. 03,07")
    ap.add_argument("--b", required=True, type=lambda s: s.split(","))
    ap.add_argument("--players", nargs="+", required=True)
    ap.add_argument("-n", type=int, default=20, help="games per matchup and setup")
    ap.add_argument("-j", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=900, help="seconds per game")
    ap.add_argument("--out", default="runs/strength.jsonl")
    ap.add_argument("--classes", default=os.path.join(ROOT, "runner", "classes"))
    ap.add_argument("--report", action="store_true", help="only summarise what has been played")
    args = ap.parse_args()
    args.out, args.classes = os.path.abspath(args.out), os.path.abspath(args.classes)
    if not args.report:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        done = {key(g) for g in read(args.out)}
        jobs = queue.Queue()
        for i in range(args.n):
            for a in args.a:
                for b in args.b:
                    for p in args.players:
                        if (p, a, b, i, args.seed) not in done:
                            jobs.put((p, a, b, i))
        lock = threading.Lock()
        threads = [threading.Thread(target=worker, args=(args, jobs, lock, i)) for i in range(args.j)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    print(summary(read(args.out), args.players))


if __name__ == "__main__":
    main()
