#!/usr/bin/env python3
"""Score simulated win rates against real MTGO match records, and keep a history of the scores.

usage: score.py RESULTS --label "what changed" [--date YYYY-MM-DD] [--no-save]
       score.py --report        (only rewrite the report from the history)

RESULTS is a run_gauntlet.py output folder (pairs.json plus <pair>/results.jsonl), or one JSONL file whose lines name the
deck files in "A" and "B" and the "winner" ("A" or "B"). Add --bo3 if each line is a best-of-3 match, not a game.

For each deck: simulated match win rate against the gauntlet (weighted by meta share, mirror = 50%), minus the real one
from real_records.json. Best-of-1 results are converted per pairing with p*p*(3-2p), the chance to win two games
before losing two. That ignores sideboarding.

Appends to calibration/history.jsonl and rewrites calibration/REPORT.md. Scoring a label again replaces its old entry.
"""
import argparse, collections, datetime as dt, json, math, os, random, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "calibration")
HISTORY, REPORT = os.path.join(HERE, "history.jsonl"), os.path.join(HERE, "REPORT.md")
Z = 1.96


def slug(name):
    """Deck identity across gauntlet versions: file names carry a rank prefix that changes ('02_azorius_momo.dck')."""
    s = re.sub(r"\.dck$", "", os.path.basename(name))
    s = re.sub(r"^\d+_", "", s)
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def load_results(path):
    """{(slug_a, slug_b): [wins_a, decided]} with slug_a < slug_b; games without a winner are left out."""
    if os.path.isdir(path):
        rows = []
        for p in json.load(open(os.path.join(path, "pairs.json"))):
            for line in open(os.path.join(path, p["dir"], "results.jsonl")):
                rows.append(dict(json.loads(line), A=p["A"], B=p["B"]))
    else:
        with open(path) as f:
            rows = [json.loads(line) for line in f if line.strip()]
    out = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r["winner"] not in ("A", "B"):
            continue
        a, b = slug(r["A"]), slug(r["B"])
        if a == b:
            continue
        first = min(a, b)
        out[first, max(a, b)][0] += (a if r["winner"] == "A" else b) == first
        out[first, max(a, b)][1] += 1
    return dict(out)


def match_rate(p):
    return p * p * (3 - 2 * p)


def deck_rates(pairs, weights, bo3):
    """{deck: (win rate, standard error, games)}. Weighted by meta share over the opponents that were played."""
    out = {}
    for d in weights:
        num, den, var, games = 0.5 * weights[d], weights[d], 0.0, 0
        for o in weights:
            w, n = pairs.get((min(d, o), max(d, o)), (0, 0))
            if o == d or not n:
                continue
            p = w / n if d < o else 1 - w / n
            q = (p * n + 1) / (n + 2)  # smoothed, so a 24-0 pairing does not count as certain
            v = q * (1 - q) / n
            if not bo3:
                p, v = match_rate(p), v * (6 * q * (1 - q)) ** 2
            num, den, var, games = num + weights[o] * p, den + weights[o], var + weights[o] ** 2 * v, games + n
        if games:
            out[d] = (num / den, math.sqrt(var) / den, games)
    return out


def pearson(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sx, sy = math.sqrt(sum((a - mx) ** 2 for a in x)), math.sqrt(sum((b - my) ** 2 for b in y))
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else 0.0


def avg_gap(sim, real, decks):
    return sum(abs(sim[d] - real[d]) for d in decks) / len(decks)


def summary(decks):
    """Headline numbers for {deck: {sim, sim_se, real, real_se}}."""
    ds = sorted(decks)
    sim, real = {d: decks[d]["sim"] for d in ds}, {d: decks[d]["real"] for d in ds}
    var = [decks[d]["sim_se"] ** 2 + decks[d]["real_se"] ** 2 for d in ds]
    ms = sum((sim[d] - real[d]) ** 2 for d in ds) / len(ds)
    return dict(avg_gap=avg_gap(sim, real, ds),
                noise_gap=sum(math.sqrt(2 * v / math.pi) for v in var) / len(ds),
                true_gap=math.sqrt(max(0.0, ms - sum(var) / len(ds))),
                coin_flip_gap=sum(abs(0.5 - real[d]) for d in ds) / len(ds),
                correlation=pearson([sim[d] for d in ds], [real[d] for d in ds]))


def change(old, new, draws=4000, seed=1):
    """Change in average gap over the decks both runs share, with a 95% range.
    The real records are the same on both sides, so only the simulated games add noise to the change."""
    ds = sorted(set(old) & set(new))
    real = {d: new[d]["real"] for d in ds}
    rng = random.Random(seed)
    def gap(run, noisy):
        return avg_gap({d: run[d]["sim"] + (rng.gauss(0, run[d]["sim_se"]) if noisy else 0) for d in ds}, real, ds)
    point = gap(new, False) - gap(old, False)
    # Extra noise pushes every average gap up, so use only the spread of the draws, not their centre.
    diffs = [gap(new, True) - gap(old, True) for _ in range(draws)]
    m = sum(diffs) / draws
    sd = math.sqrt(sum((x - m) ** 2 for x in diffs) / draws)
    return point, point - Z * sd, point + Z * sd, len(ds)


def with_real(entry, real):
    """Rejoin a stored run with the current real records, so old and new scores share one yardstick."""
    return {d: dict(sim=s["sim"], sim_se=s["se"], games=s["games"], real=real[d]["real"], real_se=real[d]["se"])
            for d, s in entry["decks"].items() if d in real}


def verdict(r):
    gap, se = r["sim"] - r["real"], math.hypot(r["sim_se"], r["real_se"])
    if abs(gap) < Z * se:
        return "within noise"
    return "simulator too low" if gap < 0 else "simulator too high"


def report(history, real_doc, names):
    real = {slug(k): v for k, v in real_doc["archetypes"].items()}
    last = history[-1]
    decks = with_real(last, real)
    s = summary(decks)
    pct = lambda x: f"{100 * x:.1f}"
    pts = lambda x: f"{100 * x:+.1f}"
    unit = "best-of-3 matches" if last["bo3"] else "best-of-1 games, converted to match win rates"
    md = ["# Simulator score against real MTGO results", "",
          "Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).", "",
          f"## Latest: {last['label']} ({last['date']})", "",
          f"Source: `{last['source']}`, {last['total']} {unit}. "
          f"Real records: {real_doc['window'][0]} to {real_doc['window'][1]}.", "",
          f"- **Average gap: {pct(s['avg_gap'])} points** per deck. A perfect simulator would still show about "
          f"{pct(s['noise_gap'])}, because both sides are samples.",
          f"- Typical gap with that noise removed: {pct(s['true_gap'])} points.",
          f"- Calling every deck 50% would give an average gap of {pct(s['coin_flip_gap'])}.",
          f"- Correlation between simulated and real win rates: {s['correlation']:+.2f} over {len(decks)} decks "
          "(1 = same order and proportions, 0 = unrelated).", "",
          "| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |", "|---|---|---|---|---|---|"]
    for d, r in sorted(decks.items(), key=lambda kv: -abs(kv[1]["sim"] - kv[1]["real"])):
        md.append(f"| {names.get(d, d)} | {pct(r['sim'])}% | {pct(r['real'])}% | {pts(r['sim'] - r['real'])} | "
                  f"+/-{pct(Z * math.hypot(r['sim_se'], r['real_se']))} | {verdict(r)} |")
    md += ["", "## History", "",
           "Every row uses today's real records. The change is against the previous run of the same kind (best-of-1 or "
           "best-of-3), and only when both played the same decks, because a win rate depends on the opponents. "
           "A range that spans 0 means no measurable change.", "",
           "| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |", "|---|---|---|---|---|---|---|"]
    prev = {}
    for h in history:
        k = with_real(h, real)
        t, c = summary(k), "-"
        if h["bo3"] in prev and set(prev[h["bo3"]]) != set(k):
            c = "different decks"
        elif h["bo3"] in prev:
            p, lo, hi, n = change(prev[h["bo3"]], k)
            c = f"{pts(p)} ({pts(lo)} to {pts(hi)}, {n} decks)"
        prev[h["bo3"]] = k
        md.append(f"| {h['date']} | {h['label']}{' (best-of-3)' if h['bo3'] else ''} | {len(k)} | {pct(t['avg_gap'])} | "
                  f"{pct(t['noise_gap'])} | {t['correlation']:+.2f} | {c} |")
    return "\n".join(md) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="?")
    ap.add_argument("--label")
    ap.add_argument("--bo3", action="store_true", help="each result line is a best-of-3 match")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--real", default=os.path.join(HERE, "real_records.json"))
    ap.add_argument("--gauntlet", default=os.path.join(ROOT, "meta/standard/gauntlet/gauntlet.json"))
    ap.add_argument("--no-save", action="store_true", help="print the report without touching the history")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if not a.report and not (a.results and a.label):
        ap.error("give RESULTS and --label, or --report")
    real_doc = json.load(open(a.real, encoding="utf-8"))
    names = {slug(k): k.replace(" (new)", "") for k in real_doc["archetypes"]}
    history = [json.loads(l) for l in open(HISTORY, encoding="utf-8")] if os.path.exists(HISTORY) else []
    if not a.report:
        weights = {slug(g["file"]): g["gauntlet_weight"] for g in json.load(open(a.gauntlet, encoding="utf-8"))["gauntlet"]}
        pairs = load_results(a.results)
        unknown = {d for p in pairs for d in p} - set(weights)
        if unknown:
            print(f"warning: not in the gauntlet, left out: {', '.join(sorted(unknown))}")
        rates = deck_rates(pairs, weights, a.bo3)
        if not rates:
            raise SystemExit("no results for gauntlet decks in that file")
        missing = [f"{x} vs {y}" for x in rates for y in rates if x < y and (x, y) not in pairs]
        if missing:
            raise SystemExit(f"not a full round robin, so the decks can't be compared. Missing: {'; '.join(missing)}")
        entry = dict(date=a.date, label=a.label, bo3=a.bo3, source=os.path.relpath(os.path.abspath(a.results), ROOT),
                     total=sum(n for (x, y), (_, n) in pairs.items() if x in rates and y in rates),
                     decks={d: dict(sim=round(p, 4), se=round(se, 4), games=n) for d, (p, se, n) in rates.items()})
        same = [i for i, h in enumerate(history) if (h["label"], h["bo3"]) == (a.label, a.bo3)]
        if same:
            history[same[0]] = entry
        else:
            history.append(entry)
    if not history:
        raise SystemExit("no history yet")
    text = report(history, real_doc, names)
    print(text)
    if not a.no_save:
        with open(HISTORY, "w", encoding="utf-8") as f:
            for h in history:
                f.write(json.dumps(h) + "\n")
        open(REPORT, "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    main()
