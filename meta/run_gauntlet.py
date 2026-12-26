#!/usr/bin/env python3
"""Round-robin the gauntlet decks against each other with simulate.py, keeping traced game logs.

usage: run_gauntlet.py meta/standard/gauntlet -n 24 [-w 4] [--mc on] [--seed 1] [--bo3] [-j 1] --out runs/gauntlet_rr
Writes <out>/<i>_vs_<j>/ (game logs, results.jsonl, summary.txt), <out>/pairs.json and <out>/matrix.md
(row deck's win rate vs column deck, plus each deck's meta-weighted win rate against the whole gauntlet,
including an implied 50% mirror). With --bo3 every -n is a best-of-3 match with sideboarding (simulate_bo3.py).
-j plays that many pairs at once. All pairs share one Forge process with j x w games at a time (see forge_server.py), except with
the Monte Carlo AI. A stopped or failed run continues where it was when started again. Feed <out> to tools/card_audit.py.
"""
import argparse, contextlib, itertools, json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import forge_server  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gauntlet")
    ap.add_argument("-n", type=int, default=24)
    ap.add_argument("-w", "--workers", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--mc", choices=["on", "off"])
    ap.add_argument("-j", "--jobs", type=int, default=1, help="pairs to play at once, each with -w workers")
    ap.add_argument("--bo3", action="store_true", help="best-of-3 matches with sideboarding instead of single games")
    ap.add_argument("--sideboard", choices=["plans", "auto", "none"], default="plans", help="with --bo3")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    g = json.load(open(os.path.join(a.gauntlet, "gauntlet.json")))["gauntlet"]
    os.makedirs(a.out, exist_ok=True)
    threads = a.jobs * a.workers
    shared = not forge_server.monte_carlo(a.mc)
    # Best-of-3 results don't depend on -w, so with a shared process every pair offers it enough matches to keep all
    # cores busy to the end. The seeds of single games do depend on it.
    workers = threads if a.bo3 and shared else a.workers
    pairs, todo = [], []
    for i, j in itertools.combinations(range(len(g)), 2):
        d = os.path.join(a.out, f"{i + 1:02d}_vs_{j + 1:02d}")
        os.makedirs(d, exist_ok=True)
        res = os.path.join(d, "results.jsonl")
        pairs.append(dict(dir=os.path.basename(d), A=g[i]["file"], B=g[j]["file"]))
        if os.path.exists(os.path.join(d, "summary.txt")):
            continue  # resume
        cmd = [sys.executable, os.path.join(ROOT, "simulate_bo3.py" if a.bo3 else "simulate.py"), os.path.join(a.gauntlet, g[i]["file"]),
               os.path.join(a.gauntlet, g[j]["file"]), "-n", str(a.n), "-w", str(workers),
               "--seed", str(a.seed), "--out", res]
        if a.mc:
            cmd += ["--mc", a.mc]
        if a.bo3:
            cmd += ["--sideboard", a.sideboard]
        todo.append((f"{g[i]['archetype']} vs {g[j]['archetype']}", cmd, d))

    def play(job, env):
        label, cmd, d = job
        print(label, file=sys.stderr, flush=True)
        r = subprocess.run(cmd, env=dict(env, MTGSIM_TRACE=os.path.abspath(d)), capture_output=True, text=True)
        if r.returncode:
            print(f"{label} failed:\n{r.stdout}{r.stderr}", file=sys.stderr, flush=True)
            return False
        open(os.path.join(d, "summary.txt"), "w").write(r.stdout + r.stderr)
        return True

    if todo:
        server = forge_server.start(threads, os.path.join(a.out, "server.log")) if shared else contextlib.nullcontext()
        with server as s, ThreadPoolExecutor(a.jobs) as ex:
            env = s.env() if s else os.environ
            failed = len(todo) - sum(ex.map(lambda job: play(job, env), todo))
        if failed:
            sys.exit(f"{failed} pairs failed; run the same command again to finish them")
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
    unit = "matches" if a.bo3 else "games"
    names = [x["archetype"].replace(" (new)", "*") for x in g]
    md = [f"# Gauntlet round robin: {a.n} {'best-of-3 matches' if a.bo3 else 'games'} per pair, {'Monte Carlo' if a.mc == 'on' else 'default'} AI", "",
          f"Row deck's win % against the column deck ({unit} decided). Meta-weighted = sum over the gauntlet of "
          f"weight x win rate, mirror counted as 50%. With this few {unit} each cell's 95% CI is about +/-20 points: "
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
