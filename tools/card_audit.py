#!/usr/bin/env python3
"""Per-card AI audit for any set of decks, from traced games (generalises tools/audit_logs.py, which is
specific to the Momo vs Landfall test matchup).

usage: card_audit.py <run_dir> --gauntlet meta/standard/gauntlet --forge-res run/res [--out AUDIT.md]
  run_dir: output of meta/run_gauntlet.py (pairs.json + one folder of game_*.log per pair).

For every main-deck card (and any sideboard card brought in during a best-of-3 run, copies = 0) it reports
copies seen (left the library: drawn, milled or tutored; from the
SEEN lines MatchupRunner writes), casts, activations, land drops, and the cast rate per copy seen.
Flags:
  NOT_IN_FORGE     the card has no Forge script; the deck cannot be loaded as listed
  AI_REMOVEDECK    the script carries AI:RemoveDeck:All/Random; Forge's own authors say the AI plays it badly
  NEVER_USED       seen in >= 10 copies but never cast or activated
  RARELY_CAST      cast per copy seen < 0.25 (seen >= 10); a reactive card may legitimately sit here,
                   so read the card before treating it as an AI bug
  ENGINE_WARN      the card is named in engine warnings or exceptions in the worker logs
"""
import argparse, collections, glob, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "meta"))
import carddb  # noqa: E402


def read_dck(path):
    main, sec = collections.OrderedDict(), None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("["):
            sec = line.lower()
            continue
        m = re.match(r"(\d+)\s+(.+?)(\|.*)?$", line)
        if m and sec == "[main]":
            main[m.group(2)] = main.get(m.group(2), 0) + int(m.group(1))
    return main


def norm(name):
    name = re.sub(r" \(\d+\)$", "", name.strip())
    return carddb.FACES.get(name, name)


def audit_logs(d, stats):
    """stats[player_side][card] counters, for one pair directory."""
    games = 0
    for p in sorted(glob.glob(os.path.join(d, "game_*.log"))):
        games += 1
        for line in open(p, encoding="utf-8", errors="replace"):
            parts = line.rstrip("\n").split("\t")
            typ = parts[0]
            if typ == "SEEN" and len(parts) == 4:
                stats[parts[1]][parts[2]]["seen"] += int(parts[3])
                continue
            if len(parts) < 2:
                continue
            msg = parts[1]
            m = re.match(r"(A|B) cast (.+?)(?: targeting .*)?$", msg)
            if typ == "STACK_ADD" and m:
                stats[m.group(1)][norm(m.group(2))]["cast"] += 1
                continue
            m = re.match(r"(A|B) activated (.+?)(?: targeting .*)?$", msg)
            if typ == "STACK_ADD" and m:
                stats[m.group(1)][norm(m.group(2))]["activated"] += 1
                continue
            m = re.match(r"(A|B) played (.+)$", msg)
            if typ == "LAND" and m:
                stats[m.group(1)][norm(m.group(2))]["played"] += 1
    return games


WARN = re.compile(r"(warn|exception|error|not defined|unsupported|cannot)", re.I)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--gauntlet", required=True)
    ap.add_argument("--forge-res", required=True)
    ap.add_argument("--min-seen", type=int, default=10)
    ap.add_argument("--out")
    ap.add_argument("--json", help="also write the flagged cards here, one object per deck and card")
    a = ap.parse_args()
    db = carddb.load(a.forge_res)
    meta = {g["file"]: g for g in json.load(open(os.path.join(a.gauntlet, "gauntlet.json")))["gauntlet"]}
    pairs = json.load(open(os.path.join(a.run_dir, "pairs.json")))

    per_deck = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    games = collections.Counter()
    warnings = collections.defaultdict(collections.Counter)
    for p in pairs:
        d = os.path.join(a.run_dir, p["dir"])
        st = {"A": collections.defaultdict(collections.Counter), "B": collections.defaultdict(collections.Counter)}
        n = audit_logs(d, st)
        for side in "AB":
            games[p[side]] += n
            for c, cnt in st[side].items():
                per_deck[p[side]][c].update(cnt)
        cards = set(read_dck(os.path.join(a.gauntlet, p["A"]))) | set(read_dck(os.path.join(a.gauntlet, p["B"])))
        for log in glob.glob(os.path.join(d, "*.part*.log")):
            for line in open(log, encoding="utf-8", errors="replace"):
                if not WARN.search(line) or "Picked up" in line:
                    continue
                for c in cards:
                    if c in line:
                        warnings[c][line.strip()[:160]] += 1

    out = ["# Card audit of the gauntlet decks", "",
           f"Traced games from `{os.path.basename(os.path.normpath(a.run_dir))}`; each deck played every other gauntlet deck.",
           "Seen = copies that left the library (drawn, milled, tutored). Cast/seen is casts per copy seen; "
           "cards with flashback, warp or other recasts can exceed 1.", ""]
    flagged_all = []
    for f in sorted(per_deck):
        main = read_dck(os.path.join(a.gauntlet, f))
        st = per_deck[f]
        rows, flags_deck = [], []
        # sideboard cards show up in the logs of best-of-3 runs; list the ones that were seen (copies: 0 in the main deck)
        brought_in = {c: 0 for c, k in st.items() if k["seen"] and c not in main}
        for c, n in {**main, **brought_in}.items():
            card = carddb.lookup(db, c)
            s = st.get(c, collections.Counter())
            seen, cast, act, played = s["seen"], s["cast"], s["activated"], s["played"]
            flags = []
            if card is None:
                flags.append("NOT_IN_FORGE")
            elif card.ai_flags:
                flags.append("AI_REMOVEDECK:" + "/".join(card.ai_flags))
            is_land = bool(card and card.is_land)
            rate = cast / seen if seen else 0.0
            if seen >= a.min_seen and not is_land:
                if cast == 0 and act == 0:
                    flags.append("NEVER_USED")
                elif rate < 0.25:
                    flags.append("RARELY_CAST")
            if c in warnings:
                flags.append("ENGINE_WARN")
            rows.append((c, n, seen, cast, act, played, rate, is_land, flags))
            if flags:
                flags_deck.append((c, flags))
                flagged_all.append((meta.get(f, {}).get("archetype", f), c, flags, seen, cast, act))
        out += [f"## {meta.get(f, {}).get('archetype', f)} (`{f}`, {games[f]} games)", "",
                "| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |", "|---|---|---|---|---|---|---|---|"]
        for c, n, seen, cast, act, played, rate, is_land, flags in sorted(rows, key=lambda r: (r[7], r[0])):
            out.append(f"| {c} | {n} | {seen} | {cast} | {act} | {played if is_land else ''} | "
                       f"{'' if is_land else f'{rate:.2f}'} | {' '.join(flags)} |")
        out.append("")
    summary = ["## Flagged cards", "", "| Deck | Card | Flags | Seen | Cast | Activated |", "|---|---|---|---|---|---|"]
    summary += [f"| {d} | {c} | {' '.join(fl)} | {s} | {ca} | {ac} |" for d, c, fl, s, ca, ac in flagged_all]
    if warnings:
        summary += ["", "### Engine warnings naming gauntlet cards", ""]
        for c, w in warnings.items():
            for line, k in w.most_common(3):
                summary.append(f"- **{c}** ({k}x): `{line}`")
    out = out[:5] + summary + [""] + out[5:]
    text = "\n".join(out) + "\n"
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump([dict(deck=d, card=c, flags=fl, seen=s, cast=ca, activated=ac)
                       for d, c, fl, s, ca, ac in flagged_all], f, indent=1, ensure_ascii=False)
    if a.out:
        open(a.out, "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
