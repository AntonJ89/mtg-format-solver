#!/usr/bin/env python3
"""Real head-to-head results between archetypes, and how well a simulated round robin predicts them.

usage: matchups.py                          (rebuild real_matchups.json and MATCHUPS.md)
       matchups.py --score RUN [--bo3]      (also compare a run_gauntlet.py folder or results file with them; prints only)

Source: data/standard_matches.jsonl from pairings.py, i.e. the Swiss rounds of fully published MTGO events plus every
published top 8. Swiss results the solver was unsure of count by their probability.
Mirrors are left out. Few pairs have enough matches to judge alone, so --score judges all real matches together:
it asks how likely the real results are under the simulated win rates, compared with calling every match 50/50.
"""
import argparse, collections, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import real_records as rr  # noqa: E402
import score  # noqa: E402


def tally(events, archetype):
    """{(a, b): [expected wins of a, matches]} with a < b. archetype: (event number, player) -> name."""
    out = collections.defaultdict(lambda: [0.0, 0.0])
    unlabelled = 0
    for e in events:
        n = rr.event_number(e["slug"])
        for a, b, met, won in e["swiss"] + [[w, l, 1, 1] for w, l in e["playoff"]]:
            x, y = archetype.get((n, a)), archetype.get((n, b))
            if not x or not y:
                unlabelled += 1
                continue
            if x == y:
                continue
            if x > y:
                x, y, won = y, x, 1 - won
            out[x, y][0] += met * won
            out[x, y][1] += met
    return dict(out), unlabelled


def interval(w, n, z=1.96):
    """Wilson 95% range."""
    p, d = w / n, 1 + z * z / n
    m, r = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return m - r, m + r


def compare(real, sim, bo3):
    """How well simulated rates explain the real matches. real, sim: {(slug, slug): [wins of the first, n]}."""
    n = gain = 0.0
    sxy = sxx = 0.0
    for k, (w, m) in real.items():
        if not sim.get(k, (0, 0))[1]:
            continue
        sw, sn = sim[k]
        p = (sw + 1) / (sn + 2)  # smoothed: a 12-0 pairing is not certain
        if not bo3:
            p = score.match_rate(p)
        n += m
        gain += w * math.log(p / 0.5) + (m - w) * math.log((1 - p) / 0.5)
        sxy += (p - 0.5) * (w - m / 2)
        sxx += m * (p - 0.5) ** 2
    if not sxx:
        return None
    return dict(matches=n, gain=gain, slope=sxy / sxx, slope_se=0.5 / math.sqrt(sxx))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--decks", default=os.path.join(ROOT, "data/standard_decks.jsonl"))
    ap.add_argument("--labels", default=os.path.join(ROOT, "data/standard_labels.jsonl"))
    ap.add_argument("--matches", default=os.path.join(ROOT, "data/standard_matches.jsonl"))
    ap.add_argument("--gauntlet", default=os.path.join(ROOT, "meta/standard/gauntlet/gauntlet.json"))
    ap.add_argument("--since")
    ap.add_argument("--score", metavar="RUN")
    ap.add_argument("--bo3", action="store_true", help="the run's results are best-of-3 matches")
    a = ap.parse_args()
    decks, labels = rr.load_labelled(a.decks, a.labels, a.since)
    arch = {(rr.event_number(rr.event_key(d)), d["player"]): x["archetype"] for d, x in zip(decks, labels) if d["source"] == "mtgo.com"}
    numbers = {n for n, _ in arch}
    events = [e for e in map(json.loads, open(a.matches, encoding="utf-8")) if rr.event_number(e["slug"]) in numbers]
    pairs, unlabelled = tally(events, arch)
    top = [g["archetype"] for g in json.load(open(a.gauntlet, encoding="utf-8"))["gauntlet"]]
    if a.score:
        real = {}
        for (x, y), (w, n) in pairs.items():
            if x in top and y in top:
                x, y = score.slug(x), score.slug(y)
                real[min(x, y), max(x, y)] = (w if x < y else n - w, n)
        r = compare(real, score.load_results(a.score), a.bo3)
        if not r:
            raise SystemExit("no real matches for the pairs in that run")
        print(f"{r['matches']:.0f} real matches between decks in the run")
        print(f"evidence for the simulated matchups over 50/50: {r['gain']:+.1f} (log-likelihood; negative = worse than 50/50)")
        print(f"for each 10 points the simulator says a deck is favoured, it really is by {10 * r['slope']:.1f} "
              f"+/- {19.6 * r['slope_se']:.1f} (10 = right size, 0 = no relation)")
        return
    total = sum(n for _, n in pairs.values())
    solved = sum(bool(e["swiss"]) for e in events)
    doc = dict(window=[min(e["date"] for e in events), max(e["date"] for e in events)], events=len(events), events_with_swiss=solved,
               matches=round(total), pairs=[dict(a=x, b=y, wins=round(w, 1), matches=round(n, 1))
                                            for (x, y), (w, n) in sorted(pairs.items(), key=lambda kv: -kv[1][1])])
    with open(os.path.join(HERE, "real_matchups.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    get = lambda x, y: pairs.get((x, y)) or (lambda t: (t[1] - t[0], t[1]))(pairs.get((y, x), (0, 0)))
    short = lambda s: s.replace(" (new)", "")
    md = ["# Real head-to-head results", "", "Written by `calibration/matchups.py`; don't edit by hand.", "",
          f"{total:.0f} non-mirror matches from {len(events)} MTGO events, {doc['window'][0]} to {doc['window'][1]}: all Swiss rounds of "
          f"{solved} fully published events (pairings worked out by `pairings.py`) and the published top 8s.", "",
          "Row deck's match wins-losses against the column deck. Most cells are too small to read alone.", "",
          "| | " + " | ".join(map(short, top)) + " |", "|---" * (len(top) + 1) + "|"]
    for x in top:
        cells = []
        for y in top:
            w, n = get(x, y)
            cells.append("-" if x == y or not n else f"{w:.0f}-{n - w:.0f}")
        md.append(f"| **{short(x)}** | " + " | ".join(cells) + " |")
    md += ["", "## Most played pairs", "", "| Pair | Record | First deck wins | 95% range |", "|---|---|---|---|"]
    for (x, y), (w, n) in sorted(((k, v) for k, v in pairs.items() if k[0] in top and k[1] in top), key=lambda kv: -kv[1][1])[:15]:
        lo, hi = interval(w, n)
        md.append(f"| {short(x)} vs {short(y)} | {w:.0f}-{n - w:.0f} | {w / n:.0%} | {lo:.0%} to {hi:.0%} |")
    open(os.path.join(HERE, "MATCHUPS.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))
    if unlabelled:
        print(f"\n{unlabelled} matches left out: a player has no list in the data", file=sys.stderr)


if __name__ == "__main__":
    main()
