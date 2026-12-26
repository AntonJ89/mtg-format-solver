#!/usr/bin/env python3
"""Tune a deck against the meta: swap cards, replay the gauntlet, keep what is proven better.

usage: tune.py deck.dck --archetype "Azorius Momo" [--dry-run] [--out runs/tune_momo]
       tune.py deck.dck --swap "1 Erode > 1 Get Lost" --swap "2 Plains > 1 Island, 1 Fabled Passage"

See tuning/README.md for the method and how to read the report.
"""
import argparse, collections, glob, hashlib, json, math, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "meta")]
import carddb  # noqa: E402
from engine import Engine, dck_text, read_dck  # noqa: E402

SEEN_SHARE = 0.38  # share of a 60-card deck that leaves the library in an average game (measured with Azorius Momo)


# ---------------------------------------------------------------- candidates
class Candidate:
    def __init__(self, label, main, side, base, prior=0.0):
        self.label, self.main, self.side, self.prior = label, main, side, prior
        self.changed = frozenset(i for i, (a, b) in enumerate(zip(base, main)) if a != b)


def copy_limit(db, name):
    c = carddb.lookup(db, name)
    if c and ("Basic" in c.types.split() or "A deck can have any number of cards named" in c.text):
        return 999
    return 4


def apply_swap(main, side, outs, ins, db):
    """Put each new card into the slot of a removed one. Raises ValueError if the result is not a legal deck."""
    if len(outs) != len(ins):
        raise ValueError("a swap must remove and add the same number of cards")
    main, side, taken = list(main), list(side), set()
    for o, i in zip(outs, ins):
        slots = [k for k, c in enumerate(main) if c == o and k not in taken]
        if not slots:
            raise ValueError(f"{o} is not in the main deck often enough")
        k = slots[-1]
        taken.add(k)
        main[k] = i
        if main.count(i) + side.count(i) > copy_limit(db, i):
            if i not in side:
                raise ValueError(f"more than 4 copies of {i}")
            side[side.index(i)] = o  # the extra copy comes out of the sideboard, the removed card takes its place
    for c in set(outs) | set(ins):
        if main.count(c) + side.count(c) > copy_limit(db, c):
            raise ValueError(f"more than 4 copies of {c}")
    return main, side


def parse_swap(text):
    def cards(part):
        out = []
        for item in re.split(r",\s*(?=\d+ )", part.strip()):
            m = re.fullmatch(r"(\d+) (.+)", item.strip())
            if not m:
                raise SystemExit(f"cannot read '{item}' in --swap; write e.g. \"1 Erode > 1 Get Lost\"")
            out += [m.group(2)] * int(m.group(1))
        return out
    if text.count(">") != 1:
        raise SystemExit("--swap needs exactly one '>'")
    return tuple(cards(p) for p in text.split(">"))


def field_lists(archetype, decks_path, labels_path):
    key = lambda d: (d["event"], d["date"], d["player"], d["rank"])
    wanted = {key(b) for b in map(json.loads, open(labels_path)) if b["archetype"] == archetype}
    return [d["main"] for d in map(json.loads, open(decks_path)) if key(d) in wanted]


def generate(main, side, lists, extra, args, db, unplayable):
    """1-for-1 swaps that real lists of the archetype support, most common choices first."""
    have, n = collections.Counter(main), len(lists)
    is_land = lambda c: bool((x := carddb.lookup(db, c)) and x.is_land)
    more, fewer = {}, {}
    for c in set(have) | {c for l in lists for c in l}:
        name = carddb.lookup(db, c)
        more[c] = sum(l.get(c, 0) > have[c] for l in lists) / n if n and name else 0
        fewer[c] = sum(l.get(c, 0) < have[c] for l in lists) / n if n else 0
    for c in extra:
        more[c] = 1.0
    skipped = sorted(c for c, f in more.items() if f >= args.min_play and c in unplayable)
    out = []
    for o in sorted(have):
        if fewer[o] < args.min_play:
            continue
        for i in sorted(more):
            if i == o or more[i] < args.min_play or i in unplayable:
                continue
            if is_land(o) != is_land(i) and not args.allow_land_count:
                continue
            try:
                m, s = apply_swap(main, side, [o], [i], db)
            except ValueError:
                continue
            out.append(Candidate(f"-1 {o}, +1 {i}", m, s, main, fewer[o] * more[i]))
    out.sort(key=lambda c: (-c.prior, c.label))
    return out, skipped


def audit_flags(path):
    """Cards the AI audit marked as never or rarely used: a simulation says nothing about their real value."""
    if not os.path.exists(path):
        return set()
    return {r.split("|")[2].strip() for r in open(path) if r.startswith("|") and re.search(r"NEVER_USED|RARELY_CAST", r)}


def scripts_digest(db, res):
    h = hashlib.sha256("\0".join(db[c].text for c in sorted(db)).encode())
    for p in sorted(glob.glob(os.path.join(res, "ai", "*"))):
        if os.path.isfile(p):
            h.update(open(p, "rb").read())
    return h.hexdigest()


# ---------------------------------------------------------------- games
def schedule(gauntlet, n, block):
    """n games (rounded up to pairs): each pair is one opponent and one seed, played once from each seat. Opponents
    come up in proportion to meta weight, and a longer schedule starts with the shorter one."""
    count, games = [0] * len(gauntlet), []
    for p in range((n + 1) // 2):
        j = max(range(len(gauntlet)), key=lambda j: (gauntlet[j]["w"] * (p + 1) - count[j], -j))
        count[j] += 1
        for play in (True, False):
            games.append((j, block * 1_000_000 + p, play))
    return games


def score(r):
    return {"A": 1.0, "B": 0.0}.get(r["winner"], 0.5) if r["status"] != "error" else None


def weights(games, gauntlet, ok):
    cnt = collections.Counter(j for (j, _, _), k in zip(games, ok) if k)
    tot = sum(gauntlet[j]["w"] for j in cnt)
    n = sum(cnt.values())
    return [gauntlet[j]["w"] / tot * n / cnt[j] if k else 0.0 for (j, _, _), k in zip(games, ok)]


def estimate(values, games, gauntlet, floor=0.0):
    """Meta-weighted mean and standard error. floor: pseudo-count of squared deviation, so that a candidate with
    hardly any changed games does not get an error bar of zero."""
    ok = [v is not None for v in values]
    n = sum(ok)
    if n < 2:
        return 0.0, float("inf")
    x = [w * v for w, v, k in zip(weights(games, gauntlet, ok), values, ok) if k]
    m = sum(x) / n
    return m, math.sqrt((sum((v - m) ** 2 for v in x) + floor) / (n - 1) / n)


class Tuner:
    """Compares decks on identical games. If a changed slot never leaves the library, both decks usually play the
    same game card for card, and it need not be played twice. That holds only while the AI does not react to what is
    left in its library (it does count mana sources, for instance), so it is tested for every swap: a few such games
    are really played, and one difference is enough to replay all games of that swap from then on."""

    def __init__(self, engine, gauntlet, probe):
        self.e, self.g, self.probe, self.saved, self.reacts = engine, gauntlet, probe, 0, set()

    def jobs(self, main, side, games):
        return [(main, side, self.g[j]["path"], seed, play) for j, seed, play in games]

    def compare(self, base, base_side, cands, games, label):
        b = self.e.play(self.jobs(base, base_side, games), f"{label}, current deck")
        unseen = [[k for k, r in enumerate(b) if r["status"] == "ok" and not c.changed & set(r["seen"])] for c in cands]
        same = lambda x, y: all(x[f] == y[f] for f in ("winner", "turns", "seen"))
        probes = [(c, k) for c, ks in zip(cands, unseen) if c.label not in self.reacts for k in ks[:self.probe]]
        for (c, k), r in zip(probes, self.e.play([self.jobs(c.main, c.side, [games[k]])[0] for c, k in probes], f"{label}, probe")):
            if r["status"] == "ok" and not same(r, b[k]):
                self.reacts.add(c.label)
        plan, work = [], []
        for c, ks in zip(cands, unseen):
            skip = set() if c.label in self.reacts else set(ks[self.probe:])
            plan.append([k for k in range(len(games)) if k not in skip])
            work += self.jobs(c.main, c.side, [games[k] for k in plan[-1]])
            self.saved += len(skip)
        res = iter(self.e.play(work, f"{label}, swaps"))
        bs, out = [score(r) for r in b], []
        for c, hit in zip(cands, plan):
            diff = [None if s is None else 0.0 for s in bs]
            for k in hit:
                s = score(next(res))
                diff[k] = None if s is None or bs[k] is None else s - bs[k]
            m, se = estimate(diff, games, self.g, floor=1.0)
            out.append(dict(cand=c, diff=m, se=se, n=len(games), replayed=len(hit), diffs=diff))
        return b, out


def rungs(k, screen, keep):
    """Successive halving: [(candidates, games each)], doubling the games as the field halves."""
    out, n = [], screen
    while True:
        out.append((k, n))
        if k <= keep:
            return out
        k, n = max(keep, math.ceil(k / 2)), n * 2


def pct(x, sign=False):
    return f"{100 * x:{'+' if sign else ''}.1f}"


def ci(m, se):
    return f"{pct(m, True)} ({pct(m - 1.96 * se, True)} to {pct(m + 1.96 * se, True)})"


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--gauntlet", default=os.path.join(ROOT, "meta/standard/gauntlet"))
    ap.add_argument("--archetype", help="take swap ideas from the real lists with this label (see meta_share.csv)")
    ap.add_argument("--decks", default=os.path.join(ROOT, "data/standard_decks.jsonl"))
    ap.add_argument("--labels", default=os.path.join(ROOT, "meta/standard/labels.jsonl"))
    ap.add_argument("--audit", default=os.path.join(ROOT, "meta/standard/AUDIT.md"),
                    help="cards flagged NEVER_USED or RARELY_CAST here are not swapped in")
    ap.add_argument("--add", action="append", default=[], metavar="CARD", help="also try this card; repeatable")
    ap.add_argument("--swap", action="append", default=[], help='test exactly this swap, e.g. "1 Erode > 1 Get Lost"; repeatable')
    ap.add_argument("--allow-land-count", action="store_true", help="also swap lands for spells and back")
    ap.add_argument("--min-play", type=float, default=0.08, help="share of lists that must support a cut or an addition")
    ap.add_argument("--max-candidates", type=int, default=16)
    ap.add_argument("--screen", type=int, default=100, help="games per candidate in the first screening rung")
    ap.add_argument("--keep", type=int, default=2, help="stop screening when this many candidates are left")
    ap.add_argument("--confirm", type=int, default=1000, help="fresh games for the final test of the best swap")
    ap.add_argument("--rounds", type=int, default=1, help="after a proven swap, tune the new deck again, up to this many times")
    ap.add_argument("--probe", type=int, default=10,
                    help="games per swap and stage that test whether games without the swapped card can be skipped")
    ap.add_argument("-w", "--workers", type=int, default=os.cpu_count())
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--forge-res", default=os.path.join(ROOT, "run/res"))
    ap.add_argument("--out", default=os.path.join(ROOT, "runs/tune"))
    ap.add_argument("--dry-run", action="store_true", help="list the candidates and the number of games, then stop")
    a = ap.parse_args()

    db = carddb.load(a.forge_res)
    main_, side = read_dck(a.deck)
    for c in main_ + a.add:
        if not carddb.lookup(db, c):
            raise SystemExit(f"Forge has no card named '{c}'")
    side = [c for c in side if carddb.lookup(db, c)]
    gauntlet = [dict(path=os.path.join(a.gauntlet, g["file"]), name=g["archetype"].replace(" (new)", ""), w=g["gauntlet_weight"])
                for g in json.load(open(os.path.join(a.gauntlet, "gauntlet.json")))["gauntlet"]]
    lists = field_lists(a.archetype, a.decks, a.labels) if a.archetype else []
    if a.archetype and not lists:
        raise SystemExit(f"no lists labelled '{a.archetype}' in {a.labels}")
    if not (lists or a.swap or a.add):
        raise SystemExit("nothing to try: pass --archetype, --add or --swap")
    unplayable = audit_flags(a.audit)

    def candidates(main_, side):
        if a.swap:
            out = []
            for s in a.swap:
                outs, ins = parse_swap(s)
                for c in ins:
                    if not carddb.lookup(db, c):
                        raise SystemExit(f"Forge has no card named '{c}'")
                try:
                    m, sd = apply_swap(main_, side, outs, ins, db)
                except ValueError as e:
                    raise SystemExit(f"--swap \"{s}\": {e}")
                out.append(Candidate(s, m, sd, main_))
            return out, []
        return generate(main_, side, lists, a.add, a, db, unplayable)

    cands, not_tried = candidates(main_, side)
    found, cands = len(cands), cands[:max(a.max_candidates, len(a.swap))]
    plan = rungs(len(cands), a.screen, a.keep) if len(cands) > 1 else []
    touch = lambda c: 1 - (1 - SEEN_SHARE) ** len(c.changed)
    share = sum(map(touch, cands)) / max(1, len(cands))
    base_games = (plan[-1][1] if plan else 0) + a.confirm
    prev, new = 0, 0
    for k, n in plan:
        new += k * (n - prev); prev = n
    print(f"{len(cands)} candidate swaps (of {found} possible), screening {plan}, then {a.confirm} fresh games for the best")
    print(f"{base_games + share * (new + a.confirm):.0f} to {base_games + new + a.confirm} games to play per round, "
          "depending on how often the AI reacts to a swap before drawing it")
    for c in cands:
        print("  " + c.label + (f"   (support {c.prior:.2f})" if c.prior else ""))
    if not_tried:
        print("not tried, the AI does not play them: " + ", ".join(not_tried))
    if a.dry_run or not cands:
        return

    os.makedirs(a.out, exist_ok=True)
    t0, name = time.time(), os.path.splitext(os.path.basename(a.deck))[0]
    engine = Engine(a.out, a.workers, a.timeout, scripts=scripts_digest(db, a.forge_res))
    tuner = Tuner(engine, gauntlet, a.probe)
    md = [f"# Tuning {name}", "",
          "Win-rate changes are in percentage points against the meta-weighted gauntlet, with 95% intervals. "
          "They measure how Forge's AI plays the cards, in best-of-1 games.", ""]
    log, accepted = [], []
    try:
        for rnd in range(1, a.rounds + 1):
            if rnd > 1:
                if a.swap:
                    break
                cands = candidates(main_, side)[0][:a.max_candidates]
                if not cands:
                    break
                plan = rungs(len(cands), a.screen, a.keep) if len(cands) > 1 else []
            last, field = {}, cands
            for k, n in plan:
                games = schedule(gauntlet, n, 2 * rnd - 1)
                _, res = tuner.compare(main_, side, field[:k], games, f"round {rnd}, {n} games")
                res.sort(key=lambda r: -r["diff"])
                for r in res:
                    last[r["cand"].label] = r
                field = [r["cand"] for r in res]
            best = field[0]
            games = schedule(gauntlet, a.confirm, 2 * rnd)
            base_res, (conf,) = tuner.compare(main_, side, [best], games, f"round {rnd}, confirm")
            lo, hi = conf["diff"] - 1.96 * conf["se"], conf["diff"] + 1.96 * conf["se"]
            verdict = "better" if lo > 0 else "worse" if hi < 0 else "not proven"
            bm, bse = estimate([score(r) for r in base_res], games, gauntlet)
            bad = collections.Counter(r["status"] for r in base_res if r["status"] != "ok")

            md += [f"## Round {rnd}: {best.label}", "",
                   f"**{verdict.capitalize()}**: {ci(conf['diff'], conf['se'])} points over {conf['n']} fresh games. "
                   + ("The swap is kept." if verdict == "better" else "The deck stays as it was."), "",
                   f"Starting deck: {pct(bm)}% ({pct(bm - 1.96 * bse)} to {pct(bm + 1.96 * bse)}) against the gauntlet."
                   + (f" Games without a result: {dict(bad)}." if bad else ""), "",
                   "| Opponent | Weight | Games | Before | After |", "|---|---|---|---|---|"]
            for j, g in enumerate(gauntlet):
                ks = [k for k, x in enumerate(games) if x[0] == j and conf["diffs"][k] is not None]
                if ks:
                    before = sum(score(base_res[k]) for k in ks) / len(ks)
                    after = before + sum(conf["diffs"][k] for k in ks) / len(ks)
                    md.append(f"| {g['name']} | {pct(g['w'])}% | {len(ks)} | {pct(before)}% | {pct(after)}% |")
            if last:
                md += ["", "Screening (used only to pick the swap to test; the leader's number here is biased upwards):", "",
                       "| Swap | Games | Replayed | Change |", "|---|---|---|---|"]
                for r in sorted(last.values(), key=lambda r: (-r["n"], -r["diff"])):
                    md.append(f"| {r['cand'].label} | {r['n']} | {r['replayed']} | {ci(r['diff'], r['se'])} |")
            md.append("")
            log.append(dict(round=rnd, swap=best.label, verdict=verdict, diff=conf["diff"], se=conf["se"], games=conf["n"],
                            replayed=conf["replayed"], base_win=bm, base_se=bse,
                            screening=[dict(swap=r["cand"].label, diff=r["diff"], se=r["se"], games=r["n"], replayed=r["replayed"])
                                       for r in last.values()]))
            if verdict != "better":
                break
            main_, side = best.main, best.side
            accepted.append(best.label)
    finally:
        engine.close()
    if not_tried:
        md += ["Not tried, because the AI audit says the AI does not play them: " + ", ".join(not_tried) + ".", ""]
    md += [f"Played {engine.played} games in {(time.time() - t0) / 60:.0f} minutes on {a.workers} workers; "
           f"{tuner.saved} more did not need playing, because the swapped card never came up. Forge build {engine.build}.", ""]
    open(os.path.join(a.out, "TUNE.md"), "w").write("\n".join(md))
    json.dump(dict(deck=a.deck, forge=engine.build, accepted=accepted, rounds=log), open(os.path.join(a.out, "tune.json"), "w"), indent=1)
    if accepted:
        path = os.path.join(a.out, name + "_tuned.dck")
        open(path, "w", encoding="utf-8").write(dck_text(name + " tuned", main_, side))
        print("tuned deck: " + path)
    print("\n".join(md))


if __name__ == "__main__":
    main()
