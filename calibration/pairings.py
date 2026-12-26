#!/usr/bin/env python3
"""Work out who played whom, and who won, in the Swiss rounds of MTGO events from the published tiebreakers.

usage: pairings.py [--events data/standard_events.jsonl] [-o data/standard_matches.jsonl] [--redo]
       pairings.py --self-test 20        (simulated events with known pairings)

MTGO publishes results only for the top 8. But each player's standing has the average match win rate and the average game
win rate of their opponents, to five decimals, and everyone's own rates are published too. When all players are published,
usually only one or a few sets of opponents give exactly those averages. The rest is a puzzle: if A played B then B played A,
everyone's wins and losses add up, players in a round have about the same score, and players who drop out stay out.
A constraint solver finds the pairings and results; several solutions are sampled, and what they disagree on is
reported as uncertain. Events with unpublished players have too many solutions, so only their top 8 is used.

Tiebreaker rules (they reproduce every published value): win rates count at least 1/3 each; a bye counts as a match won.

Output, one line per event: {"slug", "date", "players", "swiss": [[a, b, chance they met, chance a won if they met], ...],
"playoff": [[winner, loser], ...]}. Events already in the output are kept unless --redo.
Needs numpy and ortools (pip install numpy ortools). Nothing else in calibration/ does.
"""
import argparse, collections, itertools, json, math, os, random, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOL = 1.6e-5      # published averages are rounded to five decimals, some of them twice
FLOOR = 1 / 3
SAMPLES = 12


def rates(w, l, bye, gw):
    return max(FLOOR, (w + bye) / max(1, w + l + bye)), max(FLOOR, gw)


def opponent_sets(players):
    """For each player, the sets of opponents that fit both averages."""
    import numpy as np
    n = len(players)
    m, g = np.array([rates(p[1], p[2], p[3], p[5]) for p in players]).T
    out = []
    for i, p in enumerate(players):
        r = p[1] + p[2]
        C = np.array(list(itertools.combinations([j for j in range(n) if j != i], r)), dtype=int).reshape(math.comb(n - 1, r), r)
        ok = (abs(r * p[4] - m[C].sum(1)) < max(r, 1) * TOL) & (abs(r * p[6] - g[C].sum(1)) < max(r, 1) * TOL)
        out.append([frozenset(c) for c in C[ok].tolist()])
    changed = True
    while changed:  # drop sets that contradict what is already certain about the others
        changed = False
        can = [frozenset().union(*s) for s in out]
        must = [frozenset.intersection(*s) if s else frozenset() for s in out]
        for i in range(n):
            bad, need = {j for j in can[i] if i not in can[j]}, {j for j in range(n) if i in must[j]}
            keep = [c for c in out[i] if not c & bad and need <= c]
            if len(keep) < len(out[i]):
                out[i], changed = keep, True
    return out


def game_splits(w, l, bye, rate):
    """(games won in lost matches, games lost in won matches) that give this game win rate."""
    return [(a, b) for a in range(l + 1) for b in range(w + 1) for y in {0, 2 * bye}
            if abs((2 * w + a + y) / max(1, 2 * w + 2 * l + a + b + y) - rate) < TOL]


def solve(players, samples=SAMPLES, seconds=20, sample_seconds=3):
    """[(a, b, chance they met, chance a won if they met)] by index into players, or None if nothing fits."""
    from ortools.sat.python import cp_model
    n = len(players)
    rounds = max(p[1] + p[2] + p[3] for p in players)
    sets = opponent_sets(players)
    if not all(sets):
        return None
    M = cp_model.CpModel()
    new = lambda k: [M.NewBoolVar("") for _ in range(k)]
    can = [frozenset().union(*s) for s in sets]
    edges = [(i, j) for i in range(n) for j in sorted(can[i]) if i < j]
    beat, three = {}, {}
    for i, j in edges:
        for a, b in ((i, j), (j, i)):
            for t, v in enumerate(new(rounds)):
                beat[a, b, t] = v
            three[a, b] = M.NewBoolVar("")
            M.Add(three[a, b] <= sum(beat[a, b, t] for t in range(rounds)))
    met = {(i, j): sum(beat[a, b, t] for a, b in ((i, j), (j, i)) for t in range(rounds)) for i, j in edges}
    for v in met.values():
        M.Add(v <= 1)
    score, odd = [[0] * (rounds + 1) for _ in players], []
    for i, (_, w, l, bye, _, rate, _) in enumerate(players):
        z = new(len(sets[i]))
        M.AddExactlyOne(z)
        for j in can[i]:
            M.Add(sum(v for v, c in zip(z, sets[i]) if j in c) == met[min(i, j), max(i, j)])
        byes = new(rounds)
        M.Add(sum(byes) == bye)
        for t in range(rounds):
            won = sum(beat[i, j, t] for j in can[i])
            lost = sum(beat[j, i, t] for j in can[i])
            M.Add(won + lost + byes[t] == int(t < w + l + bye))  # who drops out stays out
            score[i][t + 1] = score[i][t] + won + byes[t]
        M.Add(score[i][rounds] == w + bye)
        splits = game_splits(w, l, bye, rate)
        if splits:  # soft: a match that times out can end 1-0
            q = new(len(splits))
            M.AddExactlyOne(q)
            for side, pairs in ((0, [(j, i) for j in can[i]]), (1, [(i, j) for j in can[i]])):
                miss, seen = M.NewIntVar(0, 9, ""), sum(three[e] for e in pairs)
                want = sum(v * s[side] for v, s in zip(q, splits))
                M.Add(seen - want <= miss)
                M.Add(want - seen <= miss)
                odd.append(miss)
    floats = []
    for i, j in edges:
        for t in range(1, rounds):
            f = M.NewBoolVar("")
            floats.append(f)
            for a, b in ((i, j), (j, i)):
                M.Add(score[a][t] - score[b][t] <= f).OnlyEnforceIf(beat[a, b, t])
                M.Add(score[b][t] - score[a][t] <= f).OnlyEnforceIf(beat[a, b, t])

    def run(seed, seconds):
        s = cp_model.CpSolver()
        s.parameters.num_workers, s.parameters.max_time_in_seconds, s.parameters.random_seed = 4, seconds, seed
        return s if s.Solve(M) in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None
    cost = 3 * sum(odd) + sum(floats)
    M.Minimize(cost)
    best = run(0, seconds)
    if not best:
        return None
    M.Add(cost <= int(best.ObjectiveValue()) + 1)
    seen, won = collections.Counter(), collections.Counter()
    rng, done = random.Random(1), 0
    for k in range(samples):  # a random goal each time, to land on different solutions
        M.Maximize(sum(rng.randint(-9, 9) * v for v in beat.values()))
        s = run(k + 1, sample_seconds)
        if not s:
            continue
        done += 1
        for (a, b, t), v in beat.items():
            if s.Value(v):
                seen[min(a, b), max(a, b)] += 1
                won[min(a, b), max(a, b)] += a < b
    return [(a, b, round(c / done, 2), round(won[a, b] / c, 2)) for (a, b), c in sorted(seen.items())] if done else None


def simulate(total, seed, cut=32):
    """(published standings, {(winner, loser)}) of a random event, with MTGO's tiebreakers."""
    rng = random.Random(seed)
    P = [dict(s=rng.gauss(0, 0.4), w=0, l=0, bye=0, gw=0, gl=0, opp=[], on=True) for _ in range(total)]
    played = []
    for _ in range(math.ceil(math.log2(total))):
        o = sorted((i for i in range(total) if P[i]["on"]), key=lambda i: (-P[i]["w"] - P[i]["bye"], rng.random()))
        if len(o) % 2:
            b = [i for i in o if not P[i]["bye"]][-1]
            P[b]["bye"] += 1
            o.remove(b)
        while o:
            a = o.pop(0)
            b = next((x for x in o if x not in P[a]["opp"]), None)
            if b is None:  # only a rematch is left: both sit out
                continue
            o.remove(b)
            if rng.random() >= 1 / (1 + math.exp(P[b]["s"] - P[a]["s"])):
                a, b = b, a
            x = rng.random() < 0.4
            for p, q, k in ((a, b, "w"), (b, a, "l")):
                P[p][k] += 1
                P[p]["opp"].append(q)
            P[a]["gw"] += 2; P[a]["gl"] += x; P[b]["gl"] += 2; P[b]["gw"] += x
            played.append((a, b))
        for p in P:
            if p["l"] >= 2 and p["w"] <= p["l"] and rng.random() < 0.3:
                p["on"] = False
    gwr = lambda p: (p["gw"] + 2 * p["bye"]) / max(1, p["gw"] + p["gl"] + 2 * p["bye"])
    avg = lambda p, k: sum(rates(P[j]["w"], P[j]["l"], P[j]["bye"], gwr(P[j]))[k] for j in p["opp"]) / max(1, len(p["opp"]))
    order = sorted(range(total), key=lambda i: (-P[i]["w"] - P[i]["bye"], -avg(P[i], 0)))[:cut]
    at = {i: k for k, i in enumerate(order)}
    rows = [[str(i), P[i]["w"], P[i]["l"], P[i]["bye"], round(avg(P[i], 0), 5), round(gwr(P[i]), 5), round(avg(P[i], 1), 5)] for i in order]
    return rows, {(at[a], at[b]) for a, b in played if a in at and b in at}


def self_test(count, sizes):
    met = pairs = sure = sure_right = 0
    failed, brier, n = [], 0.0, 0
    for k in range(count):
        total = sizes[k % len(sizes)]
        rows, true = simulate(total, 100 + k)
        got = solve(rows)
        if got is None:
            failed.append(total)
            continue
        pairs += len(true)
        for a, b, c, w in got:
            real = (a, b) in true or (b, a) in true
            met += c * real
            if real:
                n += 1
                brier += (w - ((a, b) in true)) ** 2
            if c * max(w, 1 - w) > 0.99:
                sure += 1
                sure_right += ((a, b) if w > 0.5 else (b, a)) in true
        print(f"{k + 1}: {total} players, {len(true)} matches between published players", file=sys.stderr, flush=True)
    if not pairs:
        raise SystemExit("no event solved")
    print(f"{count - len(failed)} of {count} events solved (failed sizes: {failed}); pairings right {met / pairs:.1%} of {pairs}; "
          f"results reported as certain: {sure / pairs:.1%}, of which right {sure_right / max(1, sure):.1%}; "
          f"winner error (0 = known, 0.25 = coin flip) {brier / max(1, n):.3f}")


def save(path, events):
    with open(path, "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--events", default=os.path.join(ROOT, "data/standard_events.jsonl"))
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "data/standard_matches.jsonl"))
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--self-test", type=int, metavar="EVENTS")
    ap.add_argument("--sizes", default="24,27,30,31", help="event sizes for --self-test")
    a = ap.parse_args()
    if a.self_test:
        return self_test(a.self_test, [int(x) for x in a.sizes.split(",")])
    old = {}
    if os.path.exists(a.out) and not a.redo:
        old = {e["slug"]: e for e in map(json.loads, open(a.out, encoding="utf-8"))}
    todo, out = [json.loads(l) for l in open(a.events, encoding="utf-8")], []
    for e in todo:  # saved after every event: a hard one can take a minute
        if len(out):
            save(a.out, out + [old[x["slug"]] for x in todo[len(out):] if x["slug"] in old])
        if e["slug"] in old:
            out.append(old[e["slug"]])
            continue
        rows, swiss = e.get("standings") or [], []
        if rows and e["players"] == len(rows):
            got = solve(rows)
            print(f"{e['slug']}: {e['players']} players, " + ("no solution" if got is None else
                  f"{sum(c for _, _, c, _ in got):.0f} matches, {sum(c * max(w, 1 - w) > 0.99 for _, _, c, w in got)} certain"),
                  file=sys.stderr, flush=True)
            swiss = [[rows[i][0], rows[j][0], c, w] for i, j, c, w in got or []]
        out.append(dict(slug=e["slug"], date=e["date"], players=e["players"], swiss=swiss, playoff=e.get("playoff") or []))
    save(a.out, out)


if __name__ == "__main__":
    main()
