#!/usr/bin/env python3
"""Real match win rate per archetype, corrected for which decks get published and for who plays them.

usage: real_records.py [--decks data/standard_decks.jsonl] [--labels data/standard_labels.jsonl]
                       [--events data/standard_events.jsonl] [--since YYYY-MM-DD] -o calibration/real_records.json

MTGO publishes at most 32 lists per event. In an event with more players, the ones left out are those with
losing records, so every published deck looks better than it is, and good and bad decks look more alike.
 1. Each list is compared with the average published list of the same event, not with 50%.
 2. `event_model` simulates Swiss events plus a top 8 with known deck strengths, and learns how a deck's true edge shows
    in what MTGO publishes about a list: wins, losses, game win rate and the opponents' match and game win rates. That gives
    each list an estimate of its deck's edge and how much that estimate is worth. It covers Swiss pairing too, which
    matches winners with winners.
 3. `fit` turns the lists into one win rate per archetype. The same people enter most events (some 20 times a month), so it
    estimates pilots along with decks: a good pilot's results count less towards the deck. Uncertainty includes this.

    Older events count less: win rates may drift by DRIFT_SD between 3-week periods, and the result is for the latest one.

Known limit: the size of real edges rests on SKILL_SD, how much player skill varies. `--measure` estimates it from
players who entered several events, and drift from how much decks moved between periods.
"""
import argparse, collections, datetime as dt, json, math, os, random, re
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = 32          # most lists MTGO publishes per event
SKILL_SD = 0.25   # spread of player skill, in logits: one SD is about 6 points of match win rate
DRIFT_SD = 0.035  # how much a deck's real win rate moves from one 3-week period to the next, as lists and the field change
PERIOD = 21       # days
DECK_SD = 0.20    # spread of deck strength, in logits: one SD is about 5 points
ARCHETYPES = 11
EVENTS = 8000     # simulated events per event size
DROP = 0.3        # chance that a player with 2+ losses and no winning record leaves before the next round


def solve_linear(A, b):
    """x with A x = b, by Gaussian elimination. A: list of rows; b: list of right-hand-side rows."""
    M = [list(r) + list(v) for r, v in zip(A, b)]
    n = len(M)
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        M[i] = [x / M[i][i] for x in M[i]]
        for r in range(n):
            if r != i and M[r][i]:
                f = M[r][i]
                M[r] = [x - f * y for x, y in zip(M[r], M[i])]
    return [r[n:] for r in M]


def game_rate(p):
    """Chance to win a game that gives chance p to win a best-of-3."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        q = (lo + hi) / 2
        lo, hi = (q, hi) if q * q * (3 - 2 * q) < p else (lo, q)
    return lo


GAME_RATE = [game_rate(i / 400) for i in range(401)]


def simulate_event(rng, players, strength, skill_sd):
    """[(deck, [wins, losses, game win rate, opponents' match rate, opponents' game rate])] of the published lists."""
    deck = [rng.randrange(len(strength)) for _ in range(players)]
    s = [strength[d] + rng.gauss(0, skill_sd) for d in deck]
    w, l, gw, gl, pw, pl = ([0] * players for _ in range(6))
    met, on = [[] for _ in range(players)], [True] * players

    def play(a, b):
        q, x, y = GAME_RATE[round(400 / (1 + math.exp(s[b] - s[a])))], 0, 0
        while x < 2 and y < 2:
            if rng.random() < q:
                x += 1
            else:
                y += 1
        return x, y
    for _ in range(math.ceil(math.log2(players))):
        o = sorted((i for i in range(players) if on[i]), key=lambda i: (-w[i], rng.random()))
        for a, b in zip(o[::2], o[1::2]):
            x, y = play(a, b)
            gw[a] += x; gl[a] += y; gw[b] += y; gl[b] += x
            met[a].append(b); met[b].append(a)
            if x < y:
                a, b = b, a
            w[a] += 1
            l[b] += 1
        for i in o:
            if l[i] >= 2 and w[i] <= l[i] and rng.random() < DROP:
                on[i] = False
    m = [max(1 / 3, w[i] / max(1, w[i] + l[i])) for i in range(players)]
    g = [gw[i] / max(1, gw[i] + gl[i]) for i in range(players)]
    om = [sum(m[j] for j in met[i]) / max(1, len(met[i])) for i in range(players)]
    og = [sum(max(1 / 3, g[j]) for j in met[i]) / max(1, len(met[i])) for i in range(players)]
    o = sorted(range(players), key=lambda i: (-w[i], -om[i]))
    left = o[:8]
    while len(left) > 1:
        nxt = []
        for a, b in zip(left[:len(left) // 2], left[::-1]):
            x, y = play(a, b)
            if x < y:
                a, b = b, a
            pw[a] += 1
            pl[b] += 1
            nxt.append(a)
        left = nxt
    return [(deck[i], [w[i] + pw[i], l[i] + pl[i], g[i], om[i], og[i]]) for i in o[:CUT]]


def event_model(players, skill_sd=SKILL_SD, deck_sd=DECK_SD, events=EVENTS, seed=1):
    """What published standings of an event this size say about deck strength.
    dict: full / record = (weights, information, offset) using all five figures or only wins and losses,
    win_rate = average published match win rate."""
    rng = random.Random(seed * 1000 + players)
    k, n, tw, tl = 5, 0, 0.0, 0.0
    S = [[0.0] * (k + 1) for _ in range(k + 1)]  # sums of products of the centred figures and the deck's edge
    top = 0.0
    for _ in range(events):
        strength = [rng.gauss(0, deck_sd) for _ in range(ARCHETYPES)]
        mean = sum(strength) / ARCHETYPES
        strength = [x - mean for x in strength]
        shown = simulate_event(rng, players, strength, skill_sd)
        avg = [sum(f[c] for _, f in shown) / len(shown) for c in range(k)]
        for d, f in shown:
            v = [x - a for x, a in zip(f, avg)] + [1 / (1 + math.exp(-strength[d])) - 0.5]
            top += v[k]
            for a in range(k + 1):
                va, row = v[a], S[a]
                for b in range(a, k + 1):
                    row[b] += va * v[b]
        n += len(shown)
        tw += avg[0]
        tl += avg[1]
    C = [[S[min(a, b)][max(a, b)] / n for b in range(k + 1)] for a in range(k + 1)]
    offset = top / n  # good decks are published more often, so the average published deck is a little above the field

    def weights(use):
        slope = [C[a][k] / C[k][k] for a in use]
        noise = [[C[a][b] - x * y * C[k][k] for b, y in zip(use, slope)] for a, x in zip(use, slope)]
        c = [r[0] for r in solve_linear(noise, [[x] for x in slope])]
        return c, sum(x * y for x, y in zip(c, slope)), offset
    return dict(full=weights(range(5)), record=weights(range(2)), win_rate=tw / (tw + tl))


def measured_drift(edges, skill_sd, at_least=0.07):
    """Spread of the change in win rate between the two latest periods beyond what chance explains, over decks with enough lists
    (standard error of the change below at_least)."""
    new, old = (fit([e[:4] + (0,) for e in edges if e[4] == t], skill_sd) for t in (0, 1))
    d = [(new[a][0] - old[a][0], new[a][1] ** 2 + old[a][1] ** 2) for a in new if a in old]
    d = [(x, v) for x, v in d if v < at_least ** 2]
    return math.sqrt(max(0.0, sum(x * x - v for x, v in d) / len(d))), len(d)


def event_key(d):
    if d["source"] == "mtgo.com":
        return d["url"].split("#")[0].rstrip("/").rsplit("/", 1)[-1].lower()
    return f"{d['event']} {d['date']}"


def event_number(slug):
    """MTGO's own number for an event: the digits after the date in the slug."""
    return re.sub(r"^.*-\d{4}-\d{2}-\d{2}", "", slug)


def load_labelled(decks, labels, since=None):
    """(decks, labels) that line up one to one, from `since` on. Labels are written in deck order; players can enter two
    same-named events a day, so match by position."""
    labels = [json.loads(l) for l in open(labels, encoding="utf-8")]
    start = min(x["date"] for x in labels)
    decks = [d for d in map(json.loads, open(decks, encoding="utf-8")) if d["date"] >= start]
    key = lambda x: (x["event"], x["date"], x["player"], x["rank"])
    if [key(d) for d in decks] != [key(x) for x in labels]:
        raise SystemExit("labels don't line up with the decklists: re-run meta/archetypes.py on the same file")
    keep = [i for i, d in enumerate(decks) if not since or d["date"] >= since]
    return [decks[i] for i in keep], [labels[i] for i in keep]


def list_edges(rows, models):
    """rows: (event, archetype, player, figures, period); period 0 is the latest. figures = wins, losses and, if known, the three rates.
    Returns [(archetype, player, estimated edge over the field, information in that estimate, period)]."""
    by = collections.defaultdict(list)
    for r in rows:
        by[r[0]].append(r)
    out = []
    for e, rs in by.items():
        full = all(len(r[3]) == 5 for r in rs)
        c, info, offset = models[e]["full" if full else "record"]
        avg = [sum(r[3][i] for r in rs) / len(rs) for i in range(len(c))]
        out += [(a, p, sum(x * (v - m) for x, v, m in zip(c, f, avg)) / info + offset, info, t) for _, a, p, f, t in rs]
    return out


def fit(edges, skill_sd=SKILL_SD, drift_sd=DRIFT_SD):
    """{archetype: (edge, standard error)} in the latest period, from list_edges, with one skill level per player.
    Least squares on edge = deck in that period + pilot + chance. Pilots average 0 and vary by skill_sd; a deck's edge
    moves by drift_sd per period."""
    var = (skill_sd / 4) ** 2  # in win rate units: a logit is worth 25 points at 50%
    oldest = {}
    for a, _, _, _, t in edges:
        oldest[a] = max(t, oldest.get(a, 0))
    nodes = [(a, t) for a in sorted(oldest) for t in range(oldest[a] + 1)]
    at, n = {x: i for i, x in enumerate(nodes)}, len(nodes)
    A, b, pilots = [[0.0] * n for _ in nodes], [0.0] * n, collections.defaultdict(list)
    for (a, t), i in at.items():
        if t:
            k, tie = at[a, t - 1], 1 / drift_sd ** 2
            A[i][i] += tie
            A[k][k] += tie
            A[i][k] -= tie
            A[k][i] -= tie
    for a, p, e, info, t in edges:
        i, j = at[a, t], 1 / (1 / info - var)  # information is measured with pilot skill as noise; take that part out
        A[i][i] += j
        b[i] += j * e
        pilots[p].append((i, e, j))
    for rs in pilots.values():
        if not var:
            break
        total, mean = sum(j for *_, j in rs) + 1 / var, sum(j * e for _, e, j in rs)
        weight = collections.Counter()
        for d, _, j in rs:
            weight[d] += j
        for d, x in weight.items():
            b[d] -= x * mean / total
            for o, y in weight.items():
                A[d][o] -= x * y / total
    X = solve_linear(A, [[b[i]] + [float(i == k) for k in range(n)] for i in range(n)])
    return {a: (X[at[a, 0]][0], math.sqrt(X[at[a, 0]][1 + at[a, 0]])) for a in oldest}


def measured_skill(edges, decks):
    """Skill spread in logits, from how alike the results of one player are across events, given how good their decks are."""
    s = c = 0.0
    by = collections.defaultdict(list)
    for a, p, e, info, _ in edges:
        by[p].append((e - decks[a][0], info))
    for v in by.values():
        s += sum(e * i for e, i in v) ** 2 - sum((e * i) ** 2 for e, i in v)
        c += sum(i for _, i in v) ** 2 - sum(i * i for _, i in v)
    return 4 * math.sqrt(max(0.0, s / c)) if c else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--decks", default=os.path.join(ROOT, "data/standard_decks.jsonl"))
    ap.add_argument("--labels", default=os.path.join(ROOT, "data/standard_labels.jsonl"))
    ap.add_argument("--events", default=os.path.join(ROOT, "data/standard_events.jsonl"))
    ap.add_argument("--since", help="first event date to use (default: all labelled lists)")
    ap.add_argument("--skill-sd", type=float, default=SKILL_SD)
    ap.add_argument("--drift-sd", type=float, default=DRIFT_SD)
    ap.add_argument("--measure", action="store_true", help="only report the skill spread and drift that the data shows")
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "calibration/real_records.json"))
    a = ap.parse_args()
    decks, labels = load_labelled(a.decks, a.labels, a.since)
    latest = dt.date.fromisoformat(max(d["date"] for d in decks))
    events = {e["slug"]: e for e in map(json.loads, open(a.events, encoding="utf-8"))}
    number = {event_number(s): s for s in events}
    rows, no_record, size, shown, used = [], 0, {}, collections.Counter(), set()
    for d, x in zip(decks, labels):
        e = event_key(d)
        if d["source"] == "mtgo.com":
            if event_number(e) not in number:
                raise SystemExit(f"no player count for {e}: run calibration/fetch_events.py")
            e = number[event_number(e)]
        if (e, d["player"]) in used:  # the mirror lists some events twice
            continue
        used.add((e, d["player"]))
        shown[e] += 1
        if d["wins"] is None:
            no_record += 1
            continue
        table = {r[0]: r for r in events.get(e, {}).get("standings") or []}
        s = table.get(d["player"])
        rows.append((e, x["archetype"], d["player"], [d["wins"], d["losses"]] + ([s[5], s[4], s[6]] if s else []),
                     (latest - dt.date.fromisoformat(d["date"])).days // PERIOD))
    for e in {r[0] for r in rows}:
        size[e] = max(8, events[e]["players"] if e in events else shown[e])
    sizes = sorted(set(size.values()))
    with ProcessPoolExecutor() as ex:
        table = dict(zip(sizes, ex.map(event_model, sizes, [a.skill_sd] * len(sizes))))
    edges = list_edges(rows, {e: table[n] for e, n in size.items()})
    fitted = fit(edges, a.skill_sd, a.drift_sd)
    if a.measure:
        print(f"assumed skill spread {a.skill_sd:.2f} logits, measured {measured_skill(edges, fitted):.2f}")
        if any(e[4] == 1 for e in edges):
            x, n = measured_drift(edges, a.skill_sd)
            print(f"assumed drift {a.drift_sd:.3f} per {PERIOD} days, measured {x:.3f} over {n} decks")
        return
    tally = collections.defaultdict(lambda: [0, 0, 0])
    ew = collections.defaultdict(lambda: [0, 0])
    for e, arch, _, f, _ in rows:
        for t, v in ((tally[arch], (1, f[0], f[1])), (ew[e], f[:2])):
            for i, x in enumerate(v):
                t[i] += x
    archetypes = {arch: dict(lists=n, wins=w, losses=l, raw=round(w / max(1, w + l), 4), real=round(0.5 + fitted[arch][0], 4),
                             se=round(fitted[arch][1], 4)) for arch, (n, w, l) in sorted(tally.items(), key=lambda kv: -kv[1][0])}
    result = dict(
        window=[min(d["date"] for d in decks), max(d["date"] for d in decks)], lists=len(used), lists_without_record=no_record,
        model=dict(skill_sd=a.skill_sd, drift_sd=a.drift_sd, deck_sd=DECK_SD, cut=CUT),
        events=[dict(event=e, players=size[e], published=shown[e], published_win_rate=round(ew[e][0] / sum(ew[e]), 3),
                     expected_published_win_rate=round(table[size[e]]["win_rate"], 3)) for e in sorted(size)],
        archetypes=archetypes)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, ensure_ascii=False)
        f.write("\n")
    for arch, r in list(archetypes.items())[:15]:
        print(f"{arch:<28} {r['wins']:>4}-{r['losses']:<4} published {r['raw']:.1%}  corrected {r['real']:.1%} +/- {1.96 * r['se']:.1%}")


if __name__ == "__main__":
    main()
