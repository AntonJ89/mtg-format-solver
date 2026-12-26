#!/usr/bin/env python3
"""Real match win rate per archetype, corrected for which decks get published.

usage: real_records.py [--decks data/standard_decks.jsonl] [--labels meta/standard/labels.jsonl]
                       [--events data/standard_events.jsonl] -o calibration/real_records.json

MTGO publishes at most 32 lists per event. In an event with more players, the ones left out are those with
losing records, so every published deck looks better than it is, and good and bad decks look more alike.
Two corrections:
 1. Compare each deck with the average published deck of the same event, not with 50%.
    In an event of 32 players or fewer that average is 50% anyway.
 2. Undo the squeeze. `visible_share` simulates Swiss events plus a top 8 with known deck strengths, and measures what
    share of a deck's true edge is still visible in the published records. Each event's result is weighted accordingly, so
    events where everything is published count most. This also covers Swiss pairing, which matches winners with winners.

Known limit: the simulated events assume how much player skill varies (SKILL_SD). A larger value means larger real edges.
"""
import argparse, collections, json, math, os, random
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = 32          # most lists MTGO publishes per event
SKILL_SD = 0.35   # spread of player skill, in logits: one SD is about 9 points of match win rate
DECK_SD = 0.20    # spread of deck strength, in logits: one SD is about 5 points
ARCHETYPES = 11
EVENTS = 12000    # simulated events per event size


def visible_share(players, skill_sd=SKILL_SD, deck_sd=DECK_SD, events=EVENTS, seed=1):
    """(share of a deck's true edge visible in the published records, average published match win rate)."""
    rng = random.Random(seed * 1000 + players)
    rounds = math.ceil(math.log2(players))
    num = den = tw = tl = 0.0
    for _ in range(events):
        strength = [rng.gauss(0, deck_sd) for _ in range(ARCHETYPES)]
        mean = sum(strength) / ARCHETYPES
        deck = [rng.randrange(ARCHETYPES) for _ in range(players)]
        s = [strength[d] - mean + rng.gauss(0, skill_sd) for d in deck]
        w, l = [0] * players, [0] * players

        def play(a, b):
            if rng.random() >= 1 / (1 + math.exp(s[b] - s[a])):
                a, b = b, a
            w[a] += 1
            l[b] += 1
            return a

        def standings():
            return sorted(range(players), key=lambda i: (-w[i], rng.random()))
        for _ in range(rounds):
            o = standings()
            for i in range(0, players - 1, 2):
                play(o[i], o[i + 1])
        o = standings()
        left = o[:8]
        while len(left) > 1:
            left = [play(left[i], left[-1 - i]) for i in range(len(left) // 2)]
        shown = o[:CUT]
        ew, el = sum(w[i] for i in shown), sum(l[i] for i in shown)
        avg = ew / (ew + el)
        tw, tl = tw + ew, tl + el
        for i in shown:
            edge = 1 / (1 + math.exp(-(strength[deck[i]] - mean))) - 0.5
            n = w[i] + l[i]
            num += (w[i] - n * avg) * edge
            den += n * edge * edge
    return num / den, tw / (tw + tl)


def event_key(d):
    if d["source"] == "mtgo.com":
        return d["url"].split("#")[0].rstrip("/").rsplit("/", 1)[-1].lower()
    return f"{d['event']} {d['date']}"


def combine(rows, share):
    """rows: (event, archetype, wins, losses); share: event -> visible share. Returns per-archetype records."""
    ev = collections.defaultdict(lambda: [0, 0])
    for e, _, w, l in rows:
        ev[e][0] += w
        ev[e][1] += l
    acc = collections.defaultdict(lambda: dict(lists=0, wins=0, losses=0, num=0.0, den=0.0))
    for e, arch, w, l in rows:
        r, n = acc[arch], w + l
        r["lists"] += 1
        r["wins"] += w
        r["losses"] += l
        if n:
            r["num"] += share[e] * (w - n * ev[e][0] / sum(ev[e]))
            r["den"] += share[e] ** 2 * n
    out = {}
    for arch, r in acc.items():
        n = r["wins"] + r["losses"]
        if n:
            out[arch] = dict(lists=r["lists"], wins=r["wins"], losses=r["losses"], raw=round(r["wins"] / n, 4),
                             real=round(0.5 + r["num"] / r["den"], 4), se=round(0.5 / math.sqrt(r["den"]), 4))
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["lists"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--decks", default=os.path.join(ROOT, "data/standard_decks.jsonl"))
    ap.add_argument("--labels", default=os.path.join(ROOT, "meta/standard/labels.jsonl"))
    ap.add_argument("--events", default=os.path.join(ROOT, "data/standard_events.jsonl"))
    ap.add_argument("--skill-sd", type=float, default=SKILL_SD)
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "calibration/real_records.json"))
    a = ap.parse_args()
    labels = [json.loads(l) for l in open(a.labels, encoding="utf-8")]
    start = min(x["date"] for x in labels)
    decks = [d for d in map(json.loads, open(a.decks, encoding="utf-8")) if d["date"] >= start]
    # labels.jsonl is written in deck order; players can enter two same-named events a day, so match by position
    key = lambda x: (x["event"], x["date"], x["player"], x["rank"])
    if [key(d) for d in decks] != [key(x) for x in labels]:
        raise SystemExit("labels don't line up with the decklists: re-run meta/archetypes.py on the same file")
    count = {e["slug"]: e["players"] for e in map(json.loads, open(a.events, encoding="utf-8"))}
    rows, no_record, size, shown = [], 0, {}, collections.Counter()
    for d, x in zip(decks, labels):
        e = event_key(d)
        shown[e] += 1
        if d["wins"] is None:
            no_record += 1
            continue
        if d["source"] == "mtgo.com" and e not in count:
            raise SystemExit(f"no player count for {e}: run calibration/fetch_events.py")
        rows.append((e, x["archetype"], d["wins"], d["losses"]))
    for e in {r[0] for r in rows}:
        size[e] = max(8, count.get(e, shown[e]))
    sizes = sorted(set(size.values()))
    with ProcessPoolExecutor() as ex:
        table = dict(zip(sizes, ex.map(visible_share, sizes, [a.skill_sd] * len(sizes))))
    ew = collections.defaultdict(lambda: [0, 0])
    for e, _, w, l in rows:
        ew[e][0] += w
        ew[e][1] += l
    result = dict(
        window=[start, max(x["date"] for x in labels)], lists=len(decks), lists_without_record=no_record,
        model=dict(skill_sd=a.skill_sd, deck_sd=DECK_SD, cut=CUT),
        events=[dict(event=e, players=size[e], published=shown[e], published_win_rate=round(ew[e][0] / sum(ew[e]), 3),
                     expected_published_win_rate=round(table[size[e]][1], 3), visible_share=round(table[size[e]][0], 3))
                for e in sorted(size)],
        archetypes=combine(rows, {e: table[n][0] for e, n in size.items()}))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, ensure_ascii=False)
        f.write("\n")
    for arch, r in list(result["archetypes"].items())[:15]:
        print(f"{arch:<28} {r['wins']:>4}-{r['losses']:<4} published {r['raw']:.1%}  corrected {r['real']:.1%} +/- {1.96 * r['se']:.1%}")


if __name__ == "__main__":
    main()
