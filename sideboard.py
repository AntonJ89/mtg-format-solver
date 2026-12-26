#!/usr/bin/env python3
"""Sideboard plans: which cards go in and out for each matchup, and whether a deck plays or draws when it may choose.

usage: sideboard.py show  deck.dck opponent.dck [--plans sideboards/standard.json]
       sideboard.py check <folder of .dck files>  [--plans ...] [--forge-res run/res]

Plans are keyed by deck name (the Name= line of the .dck file; case, punctuation and a trailing "(new)" are ignored).
`in` and `out` are priority lists. Cards the list does not have (another version of the archetype, a tuned deck) are
skipped, and the swap stops when either list runs out, so the main deck always keeps its size.
Cards under "never_cast" stay in the sideboard whatever the plans say, because Forge's AI holds them all game. Remove
a card from there once the AI plays it, and the plans that want it take effect.
"""
import argparse, glob, json, os, re, sys
from collections import OrderedDict, namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PLANS = os.path.join(HERE, "sideboards", "standard.json")

Deck = namedtuple("Deck", "name main side")
Boarded = namedtuple("Boarded", "deck cards_in cards_out skipped")


def key(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\(new\)", "", name.lower()))


def read_dck(path):
    name, sec = os.path.splitext(os.path.basename(path))[0], None
    pools = {"[main]": OrderedDict(), "[sideboard]": OrderedDict()}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("["):
            sec = line.lower()
        elif sec == "[metadata]" and line.lower().startswith("name="):
            name = line[5:].strip()
        elif sec in pools and line:
            n, card = parse_entry(line)
            pools[sec][card] = pools[sec].get(card, 0) + n
    return Deck(name, pools["[main]"], pools["[sideboard]"])


def write_dck(deck, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"[metadata]\nName={deck.name}\n[Main]\n")
        f.writelines(f"{n} {c}\n" for c, n in deck.main.items())
        f.write("[Sideboard]\n")
        f.writelines(f"{n} {c}\n" for c, n in deck.side.items())


def parse_entry(entry):
    m = re.match(r"(\d+)\s+(.+)$", entry)
    if not m:
        raise ValueError(f"expected '<count> <card>', got {entry!r}")
    return int(m.group(1)), m.group(2)


def load_plans(path=DEFAULT_PLANS):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    held = data.get("never_cast", {})
    for d in data["decks"].values():
        for plan in d.get("vs", {}).values():
            for seat in (plan, plan.get("play", {}), plan.get("draw", {})):
                if "in" in seat:
                    seat["in"] = [e for e in seat["in"] if parse_entry(e)[1] not in held]
    return {key(name): d for name, d in data["decks"].items()}


def find_plan(plans, deck, opponent, on_play=True):
    """The {in, out} plan of `deck` against `opponent`, or None. A plan may override either list for one seat with
    a "play" or "draw" object."""
    plan = plans.get(key(deck), {}).get("vs", {})
    plan = {key(k): v for k, v in plan.items()}.get(key(opponent))
    if plan is None:
        return None
    seat = plan.get("play" if on_play else "draw", {})
    return {k: seat.get(k, plan.get(k, [])) for k in ("in", "out")}


def choice(plans, deck):
    """play or draw: what the deck does when it may choose."""
    return plans.get(key(deck), {}).get("on_choice", "play")


def take(entries, pool):
    """Single copies of the listed cards that the pool has, in list order, and the copies it lacks."""
    left, got, missing = dict(pool), [], []
    for e in entries:
        n, card = parse_entry(e)
        have = min(n, left.get(card, 0))
        left[card] = left.get(card, 0) - have
        got += [card] * have
        if have < n:
            missing.append(f"{n - have} {card}")
    return got, missing


def apply_plan(deck, plan):
    ins, miss_in = take(plan["in"], deck.side)
    outs, miss_out = take(plan["out"], deck.main)
    n = min(len(ins), len(outs))
    ins, outs = ins[:n], outs[:n]
    main, side = OrderedDict(deck.main), OrderedDict(deck.side)
    for src, dst, cards in ((side, main, ins), (main, side, outs)):
        for c in cards:
            src[c] -= 1
            dst[c] = dst.get(c, 0) + 1
            if not src[c]:
                del src[c]
    return Boarded(Deck(deck.name, main, side), counted(ins), counted(outs), miss_in + miss_out)


def counted(cards):
    return [f"{cards.count(c)} {c}" for c in dict.fromkeys(cards)]


def cmd_show(a):
    plans, deck, opp = load_plans(a.plans), read_dck(a.deck), read_dck(a.opponent)
    print(f"{deck.name} vs {opp.name}  (chooses to {choice(plans, deck.name)})")
    for on_play in (True, False):
        plan = find_plan(plans, deck.name, opp.name, on_play)
        if plan is None:
            sys.exit("no plan for this matchup")
        b = apply_plan(deck, plan)
        print(f"  on the {'play' if on_play else 'draw'}: +{', '.join(b.cards_in) or 'nothing'}  -{', '.join(b.cards_out) or 'nothing'}")
        if b.skipped:
            print(f"    not in this list: {', '.join(b.skipped)}")


def cmd_check(a):
    """Every ordered pair needs a plan that swaps at least one card; report what does not fit the lists."""
    plans = load_plans(a.plans)
    decks = [read_dck(p) for p in sorted(glob.glob(os.path.join(a.folder, "*.dck")))]
    db = None
    if a.forge_res:
        sys.path.insert(0, os.path.join(HERE, "meta"))
        import carddb
        db = carddb.load(a.forge_res)
    problems = 0
    for d in decks:
        for o in decks:
            if key(d.name) == key(o.name):
                continue
            for seat in (True, False):
                plan = find_plan(plans, d.name, o.name, seat)
                notes = []
                if plan is None:
                    notes.append("no plan")
                else:
                    b = apply_plan(d, plan)
                    if not b.cards_in:
                        notes.append("plan swaps nothing")
                    if b.skipped:
                        notes.append("not in list: " + ", ".join(b.skipped))
                    n_in, n_out = (sum(parse_entry(e)[0] for e in plan[k]) for k in ("in", "out"))
                    if n_in > n_out:
                        notes.append(f"{n_in} in but only {n_out} out")
                    for e in b.cards_in if db else ():
                        c = carddb.lookup(db, parse_entry(e)[1])
                        if c is None or "All" in c.ai_flags:
                            notes.append(f"{parse_entry(e)[1]}: " + ("not in Forge" if c is None else "the AI never casts it"))
                if notes:
                    problems += 1
                    print(f"{d.name} vs {o.name} ({'play' if seat else 'draw'}): {'; '.join(notes)}")
    print(f"{len(decks)} decks, {problems} problem(s)")
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show"); s.add_argument("deck"); s.add_argument("opponent")
    c = sub.add_parser("check"); c.add_argument("folder"); c.add_argument("--forge-res")
    for p in (s, c):
        p.add_argument("--plans", default=DEFAULT_PLANS)
    a = ap.parse_args()
    return cmd_show(a) if a.cmd == "show" else cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())
