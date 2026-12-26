#!/usr/bin/env python3
"""Player counts, standings and playoff results of the MTGO events behind a decklist file, and match records that were
missing when it was fetched.

usage: fetch_events.py data/standard_decks.jsonl --since 2026-12-05 -o data/standard_events.jsonl

MTGO publishes at most 32 lists per event, so real_records.py needs to know how many players are missing.
"standings" holds the Swiss rounds only, one row per published player: name, wins, losses, byes, then MTGO's tiebreakers
(opponents' match win rate, own game win rate, opponents' game win rate). "playoff" holds [winner, loser] pairs.
Events the GitHub mirror lists twice under two dates share an event number and are kept once.
Decks without a match record (mtgo.com adds records a little after the lists) are filled in, in the decklist file itself.
Requests go one at a time through meta/fetch_decklists.py, which keeps pages in ~/.cache/mtgo-decklists.
Events already in the output are not requested again unless they lack standings or one of their decks lacks a record.
"""
import argparse, collections, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "meta"))
import fetch_decklists as fd  # noqa: E402

PAGE_DIR = os.path.expanduser("~/.cache/mtgo-decklists")


def event_number(slug):
    """MTGO's own number for an event: the digits after the date in the slug."""
    return re.sub(r"^.*-\d{4}-\d{2}-\d{2}", "", slug)


def swiss_and_playoff(data):
    """(standings, playoff) of one event page's data. MTGO's win-loss totals include the playoff; the standings don't."""
    name = {str(s["loginid"]): s["login_name"] for s in data.get("standings") or []}
    playoff, extra = [], collections.defaultdict(lambda: [0, 0])
    for m in (m for b in data.get("brackets") or [] for m in b["matches"]):
        ps = m["players"]
        if len(ps) != 2 or sum(bool(p["winner"]) for p in ps) != 1:
            continue
        win, lose = sorted((str(p["loginid"]) for p in ps), key=lambda i: not next(p["winner"] for p in ps if str(p["loginid"]) == i))
        extra[win][0] += 1
        extra[lose][1] += 1
        playoff.append([name.get(win), name.get(lose)])
    total = {str(w["loginid"]): (int(w["wins"]), int(w["losses"])) for w in data.get("winloss") or []}
    rows = []
    for s in sorted(data.get("standings") or [], key=lambda s: int(s["rank"])):
        i = str(s["loginid"])
        if i in total:
            w, l = total[i][0] - extra[i][0], total[i][1] - extra[i][1]
            rows.append([s["login_name"], w, l, int(s["score"]) // 3 - w, float(s["opponentmatchwinpercentage"]),
                         float(s["gamewinpercentage"]), float(s["opponentgamewinpercentage"])])
    return rows, playoff


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("decks")
    ap.add_argument("--since", default="0000-00-00")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    decks = [json.loads(l) for l in open(a.decks, encoding="utf-8")]
    events = {}
    if os.path.exists(a.out):
        events = {e["slug"]: e for e in map(json.loads, open(a.out, encoding="utf-8"))}
    todo = collections.defaultdict(list)
    for d in decks:
        if d["source"] == "mtgo.com" and d["date"] >= a.since:
            todo[fd.slug_of(d["url"])].append(d)
    last = {event_number(s): s for s in sorted(todo)}  # of two slugs for one event, keep the later date
    todo = {s: ds for s, ds in todo.items() if last[event_number(s)] == s}
    failed, filled = [], 0
    for slug, ds in sorted(todo.items()):
        no_record = [d for d in ds if d["wins"] is None]
        if "standings" in events.get(slug, {}) and not no_record:
            continue
        cached = os.path.join(PAGE_DIR, slug + ".html")
        if no_record and os.path.exists(cached):
            os.remove(cached)  # this copy predates the records
        try:
            page = fd.mtgo_event_page(slug, PAGE_DIR)
            data = json.loads(re.search(r"window\.MTGO\.decklists\.data\s*=\s*(\{.*?\});\s*\n", page, re.S).group(1))
            if "player_count" not in data or not data.get("standings"):
                os.remove(cached)  # mtgo.com sometimes serves a page with the lists only
                raise ValueError("page came without player count or standings")
            events[slug] = dict(slug=slug, date=ds[0]["date"], players=int(data["player_count"]["players"]), published=len(ds))
            events[slug]["standings"], events[slug]["playoff"] = swiss_and_playoff(data)
            rec = {d["player"]: d for d in fd.parse_mtgo_event(page, slug)} if no_record else {}
        except Exception as e:
            failed.append(slug)
            print(f"warn: {slug}: {e}", file=sys.stderr, flush=True)
            continue
        for d in no_record:
            r = rec.get(d["player"])
            if r and r["wins"] is not None:
                d["wins"], d["losses"] = r["wins"], r["losses"]
                filled += 1
        print(f"{slug}: {events[slug]['players']} players", file=sys.stderr, flush=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for e in sorted(events.values(), key=lambda e: (e["date"], e["slug"])):
            f.write(json.dumps(e) + "\n")
    if filled:
        with open(a.decks, "w", encoding="utf-8") as f:
            for d in decks:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"{len(events)} events, {filled} missing match records filled in", file=sys.stderr)
    if failed:
        sys.exit(f"INCOMPLETE: {len(failed)} events missing, re-run to retry them: {' '.join(failed)}")


if __name__ == "__main__":
    main()
