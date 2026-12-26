#!/usr/bin/env python3
"""Bo1 matchup simulator: Forge AI vs Forge AI, alternating play/draw, Wilson CIs.

usage: simulate.py deckA.dck deckB.dck -n 200 [-w 4] [--seed 1] [--timeout 120] [--out results.jsonl]
"""
import argparse, json, math, os, sys, time
from concurrent.futures import ThreadPoolExecutor

import forge_server


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def run_worker(server, args, idx, first, count, out):
    """-> None or an error message"""
    job = [os.path.abspath(args.deckA), os.path.abspath(args.deckB),
           count, first, args.seed * 1000 + idx, args.timeout, out]
    if args.mc:
        job.append(args.mc)
    return server.run("MatchupRunner", job, os.environ.get("MTGSIM_TRACE"))


def fmt(label, k, n):
    p, lo, hi = wilson(k, n)
    return f"{label:<22} {k:>4}/{n:<4}  {p:6.1%}  95% CI [{lo:5.1%}, {hi:5.1%}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deckA"); ap.add_argument("deckB")
    ap.add_argument("-n", type=int, default=100)
    ap.add_argument("-w", "--workers", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--mc", choices=["on", "off"])
    ap.add_argument("--out", default="results.jsonl")
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    if os.path.exists(out):
        os.remove(out)
    # Each worker gets an even-sized contiguous block so play/draw stays balanced overall.
    per = [args.n // args.workers + (1 if i < args.n % args.workers else 0) for i in range(args.workers)]
    t0 = time.time()
    parts, jobs, first = [], [], 0
    with forge_server.start(args.workers, out + ".log", separate=forge_server.monte_carlo(args.mc)) as server, ThreadPoolExecutor(args.workers) as ex:
        for i, c in enumerate(per):
            if c == 0:
                continue
            part = f"{out}.part{i}"
            if os.path.exists(part):
                os.remove(part)
            parts.append(part)
            jobs.append(ex.submit(run_worker, server, args, i, first, c, part))
            first += c
    wall = time.time() - t0
    for job in jobs:
        if job.result():
            print(f"WARNING: a worker failed: {job.result()}", file=sys.stderr)

    games = []
    with open(out, "w") as f:
        for part in parts:
            if os.path.exists(part):
                for line in open(part):
                    games.append(json.loads(line)); f.write(line)
    games.sort(key=lambda g: g["game"])
    a, b = os.path.basename(args.deckA), os.path.basename(args.deckB)
    n = len(games)
    decided = [g for g in games if g["winner"] in ("A", "B")]
    wins = sum(g["winner"] == "A" for g in decided)
    play = [g for g in decided if g["a_on_play"]]
    draw = [g for g in decided if not g["a_on_play"]]
    mismatch = sum(1 for g in games if g.get("started") and g["started"] != ("A" if g["a_on_play"] else "B"))
    status = {}
    for g in games:
        status[g["status"]] = status.get(g["status"], 0) + 1

    print(f"\n{a}  vs  {b}")
    print(f"games played: {n} (requested {args.n}); status: {status}; draws/timeouts counted out: {n - len(decided)}")
    print(f"wall time {wall:.0f}s with {args.workers} workers = {wall / max(n,1):.2f}s/game effective; "
          f"mean in-game time {sum(g['ms'] for g in games) / max(n,1) / 1000:.2f}s; "
          f"mean turns {sum(g['turns'] for g in games) / max(n,1):.1f}")
    if mismatch:
        print(f"WARNING: {mismatch} games did not start with the intended player")
    print(fmt(f"{a} overall", wins, len(decided)))
    print(fmt("  A on the play", sum(g['winner'] == 'A' for g in play), len(play)))
    print(fmt("  A on the draw", sum(g['winner'] == 'A' for g in draw), len(draw)))
    onplay_wins = sum((g["winner"] == "A") == g["a_on_play"] for g in decided)
    print(fmt("player on the play", onplay_wins, len(decided)))
    return 0 if n == args.n else 1


if __name__ == "__main__":
    sys.exit(main())
