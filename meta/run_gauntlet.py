#!/usr/bin/env python3
"""Round-robin the gauntlet decks against each other with simulate.py, keeping traced game logs.

usage: run_gauntlet.py meta/standard/gauntlet -n 24 [-w 4] [--mc on] [--seed 1] --out runs/gauntlet_rr
Writes <out>/<i>_vs_<j>/ (game logs, results.jsonl, summary.txt), <out>/pairs.json and <out>/matrix.md
(row deck's win rate vs column deck, plus each deck's meta-weighted win rate against the whole gauntlet,
including an implied 50% mirror). Feed <out> to tools/card_audit.py.
"""
import argparse, itertools, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gauntlet")
    ap.add_argument("-n", type=int, default=24)
    ap.add_argument("-w", "--workers", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--mc", choices=["on", "off"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    g = json.load(open(os.path.join(a.gauntlet, "gauntlet.json")))["gauntlet"]
    os.makedirs(a.out, exist_ok=True)
    pairs = []
    for i, j in itertools.combinations(range(len(g)), 2):
        d = os.path.join(a.out, f"{i + 1:02d}_vs_{j + 1:02d}")
        os.makedirs(d, exist_ok=True)
        res = os.path.join(d, "results.jsonl")
        pairs.append(dict(dir=os.path.basename(d), A=g[i]["file"], B=g[j]["file"]))
        if os.path.exists(os.path.join(d, "summary.txt")):
            continue  # resume
        cmd = [sys.executable, os.path.join(ROOT, "simulate.py"), os.path.join(a.gauntlet, g[i]["file"]),
               os.path.join(a.gauntlet, g[j]["file"]), "-n", str(a.n), "-w", str(a.workers),
               "--seed", str(a.seed), "--out", res]
        if a.mc:
            cmd += ["--mc", a.mc]
        print(f"{g[i]['archetype']} vs {g[j]['archetype']}", file=sys.stderr, flush=True)
        r = subprocess.run(cmd, env=dict(os.environ, MTGSIM_TRACE=os.path.abspath(d)), capture_output=True, text=True)
        open(os.path.join(d, "summary.txt"), "w").write(r.stdout + r.stderr)
    json.dump(pairs, open(os.path.join(a.out, "pairs.json"), "w"), indent=1)

    # matrix
    k = len(g)
    win = [[None] * k for _ in range(k)]
    tot = [[0] * k for _ in range(k)]
    for p in pairs:
        i = next(x for x in range(k) if g[x]["file"] == p["A"])
        j = next(x for x in range(k) if g[x]["file"] == p["B"])
        games = [json.loads(l) for l in open(os.path.join(a.out, p["dir"], "results.jsonl"))]
        dec = [x for x in games if x["winner"] in ("A", "B")]
        wa = sum(x["winner"] == "A" for x in dec)
        win[i][j], win[j][i] = wa, len(dec) - wa
        tot[i][j] = tot[j][i] = len(dec)
    names = [x["archetype"].replace(" (new)", "*") for x in g]
    md = [f"# Gauntlet round robin: {a.n} games per pair, {'Monte Carlo' if a.mc == 'on' else 'default'} AI", "",
          "Row deck's win % against the column deck (games decided). Meta-weighted = sum over the gauntlet of "
          "weight x win rate, mirror counted as 50%. With this few games each cell's 95% CI is about +/-20 points: "
          "use it to spot broken decks, not to rank close matchups.", "",
          "| | " + " | ".join(f"{c + 1}" for c in range(k)) + " | Meta-weighted |", "|---" * (k + 2) + "|"]
    for i in range(k):
        cells, mw = [], 0.0
        for j in range(k):
            if i == j:
                cells.append("-"); mw += g[j]["gauntlet_weight"] * 0.5
            elif tot[i][j]:
                r = win[i][j] / tot[i][j]; cells.append(f"{r:.0%}"); mw += g[j]["gauntlet_weight"] * r
            else:
                cells.append("?")
        md.append(f"| {i + 1}. {names[i]} | " + " | ".join(cells) + f" | {mw:.1%} |")
    open(os.path.join(a.out, "matrix.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
