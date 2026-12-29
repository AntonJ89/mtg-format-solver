#!/usr/bin/env python3
"""Fetch recent constructed decklists into one normalized JSONL file (one deck per line).

Sources
  mtgo   MTGO's official decklist pages (www.mtgo.com/decklists). Each event page embeds its data as
         `window.MTGO.decklists.data = {...}`. mtgo.com has no robots.txt restrictions (checked 2026-12-20).
  cache  github.com/Jiliac/MTGODecklistCache, a daily-updated public mirror of the same mtgo.com pages
         plus melee.gg / topdeck.gg events. Use it when mtgo.com is not reachable (e.g. a locked-down
         CI or cloud sandbox). It lags mtgo.com by a few days.

MTGGoldfish and mtgdecks.net are deliberately not used: their robots.txt disallows automated fetching.

usage:
  fetch_decklists.py --format standard --since 2026-11-17 [--until 2026-12-31]
                     [--source mtgo|cache|both] [--leagues] [--cache-dir DIR] -o data/standard.jsonl

Output line: {"source","event","event_id","url","date","player","rank","wins","losses",
              "main":{"card":n,...},"side":{...}}
Leagues are skipped unless --leagues: MTGO publishes only a curated sample of 5-0 league lists,
which over-represents whatever a given day's sample happens to contain.
"""
import argparse, datetime as dt, glob, html, json, os, re, subprocess, sys, time, urllib.request

UA = "mtg-format-solver/0.1 (meta research; +https://github.com/antonj89/mtg-format-solver)"
MTGO = "https://www.mtgo.com"
CACHE_REPO = "https://github.com/Jiliac/MTGODecklistCache"


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # network hiccups: back off and retry
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def slug_of(url):
    return url.split("#")[0].rstrip("/").rsplit("/", 1)[-1].lower()


def is_league(name):
    return "league" in name.lower()


# ---------------------------------------------------------------- mtgo.com
def mtgo_index_page(url, tries=6):
    """An index page. When mtgo.com's backend is slow it answers 200 with an empty event list, so retry."""
    for i in range(tries):
        t = get(url)
        if 'href="/decklist/' in t:
            return t
        time.sleep(5 * (i + 1))
    raise SystemExit(f"mtgo.com returned an empty event list {tries} times for {url}; try again later")


def mtgo_event_slugs(fmt, since, until):
    """Event slugs from the decklist index pages, newest first. The bare /decklists page lists about the
    last month of events; month pages (/decklists/YYYY/MM) are tried too for older ranges."""
    slugs, pages = [], [f"{MTGO}/decklists"]
    d = dt.date(until.year, until.month, 1)
    while d >= dt.date(since.year, since.month, 1):
        pages.append(f"{MTGO}/decklists/{d.year}/{d.month:02d}?filter={fmt.capitalize()}")
        d = (d - dt.timedelta(days=1)).replace(day=1)
    for p in pages:
        t = mtgo_index_page(p)
        for s in re.findall(r'href="/decklist/([a-z0-9-]+)"', t):
            m = re.search(r"-(\d{4})-(\d{2})-(\d{2})", s)
            if not s.startswith(fmt + "-") or not m or s in slugs:
                continue
            day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if since <= day <= until:
                slugs.append(s)
        time.sleep(1)
    return slugs


def parse_mtgo_event(page, slug):
    m = re.search(r"window\.MTGO\.decklists\.data\s*=\s*(\{.*?\});\s*\n", page, re.S)
    if not m:
        raise ValueError("no decklist data on page")
    d = json.loads(m.group(1))
    if not d.get("decklists"):  # happens on mtgo.com's side: brackets published, lists missing
        raise ValueError("event page has no decklists (not published, or not yet)")
    rank = {s.get("loginid"): s for s in d.get("standings") or []}
    wl = {w.get("loginid"): w for w in d.get("winloss") or []}
    out = []
    for dl in d.get("decklists", []):
        def cards(lst):
            c = {}
            for e in lst or []:
                n = html.unescape(e["card_attributes"]["card_name"])
                c[n] = c.get(n, 0) + int(e["qty"])
            return c
        st, w = rank.get(dl.get("loginid"), {}), wl.get(dl.get("loginid"), {})
        out.append({
            "source": "mtgo.com", "event": d.get("description", slug), "event_id": d.get("event_id"),
            "url": f"{MTGO}/decklist/{slug}", "date": (d.get("starttime") or "")[:10],
            "player": dl.get("player"), "rank": int(st["rank"]) if st.get("rank") else None,
            "wins": int(w["wins"]) if w.get("wins") else None, "losses": int(w["losses"]) if w.get("losses") else None,
            "main": cards(dl.get("main_deck")), "side": cards(dl.get("sideboard_deck")),
        })
    return out


def mtgo_event_page(slug, page_dir, tries=6):
    """HTML of one event page. When mtgo.com is slow it answers 200 but redirects to the index page
    instead of the event, so a page without deck data is retried, waiting longer each time.
    Pages with lists are kept in page_dir: published events don't change, and a re-run only fetches what is missing."""
    path = os.path.join(page_dir, slug + ".html")
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    for i in range(tries):
        page = get(f"{MTGO}/decklist/{slug}")
        if "window.MTGO.decklists.data" in page:
            if '"main_deck"' not in page:
                return page  # event without lists: don't keep it, they may be added later
            os.makedirs(page_dir, exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                f.write(page)
            os.replace(path + ".tmp", path)
            time.sleep(1)
            return page
        time.sleep(3 * (i + 1))
    raise ValueError(f"no decklist data after {tries} tries (redirected to the index page)")


def fetch_mtgo(fmt, since, until, leagues, page_dir, skip=()):
    """Returns (decks, slugs of events that could not be fetched). Events in skip are not requested."""
    decks, failed = [], []
    for s in mtgo_event_slugs(fmt, since, until):
        if s in skip or (is_league(s) and not leagues):
            continue
        try:
            got = parse_mtgo_event(mtgo_event_page(s, page_dir), s)
            decks += got
            print(f"mtgo: {s}: {len(got)} decks", file=sys.stderr, flush=True)
        except Exception as e:
            failed.append(s)
            print(f"warn: {s}: {e}", file=sys.stderr, flush=True)
    return decks, failed


# ---------------------------------------------------------------- MTGODecklistCache mirror
def update_shallow(d):
    """Move a depth-1 clone to the newest commit. `git pull` can't: without history the two commits look unrelated."""
    subprocess.run(["git", "-C", d, "fetch", "-q", "--depth", "1", "origin", "HEAD"], check=True)
    subprocess.run(["git", "-C", d, "reset", "-q", "--hard", "FETCH_HEAD"], check=True)


def sync_cache(cache_dir):
    """Shallow, sparse clone of the mirror: only tournament JSON paths are checked out on demand."""
    if not os.path.isdir(os.path.join(cache_dir, ".git")):
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", CACHE_REPO, cache_dir],
                       check=True)
    else:
        update_shallow(cache_dir)


def fetch_cache(fmt, since, until, leagues, cache_dir):
    sync_cache(cache_dir)
    files = subprocess.run(["git", "-C", cache_dir, "ls-tree", "-r", "--name-only", "HEAD", "Tournaments/"],
                           check=True, capture_output=True, text=True).stdout.split()
    want = []
    for f in files:
        m = re.match(r"Tournaments/[^/]+/(\d{4})/(\d{2})/(\d{2})/(.+)\.json$", f)
        if not m or fmt not in m.group(4).lower():
            continue
        if not (since <= dt.date(*map(int, m.group(1, 2, 3))) <= until):
            continue
        if is_league(m.group(4)) and not leagues:
            continue
        want.append(f)
    if want:
        subprocess.run(["git", "-C", cache_dir, "sparse-checkout", "set", "--no-cone"] + ["/" + f for f in want],
                       check=True)
    decks = []
    for f in want:
        d = json.load(open(os.path.join(cache_dir, f), encoding="utf-8-sig"))
        t = d["Tournament"]
        if fmt not in (t.get("Formats") or t.get("Name", "")).lower() and fmt not in t.get("Name", "").lower():
            continue
        st = {s["Player"]: s for s in d.get("Standings") or []}
        src = f.split("/")[1].replace("mtgo.com_limited_data", "mtgo.com")
        for i, dk in enumerate(d.get("Decks") or []):
            s = st.get(dk.get("Player"), {})
            res = dk.get("Result") or ""
            m = re.match(r"(\d+)", res)
            decks.append({
                "source": src, "event": t["Name"], "event_id": t.get("Uri", "").rsplit("/", 1)[-1],
                "url": dk.get("AnchorUri") or t.get("Uri"), "date": t["Date"][:10], "player": dk.get("Player"),
                "rank": s.get("Rank") or (int(m.group(1)) if m and "place" in res.lower() else None),
                "wins": s.get("Wins"), "losses": s.get("Losses"),
                "main": {c["CardName"]: c["Count"] for c in dk.get("Mainboard") or []},
                "side": {c["CardName"]: c["Count"] for c in dk.get("Sideboard") or []},
            })
    return decks


def drop_repeats(decks):
    """The mirror has some MTGO events twice, under two dates (seen in Nov 2026). The event number at the end of the
    address is the same; the later date is the one that fits the neighbouring events, so keep that copy."""
    number = lambda d: slug_of(d["url"])[-8:] if d["source"] == "mtgo.com" else None
    last = {}
    for d in decks:
        if number(d):
            last[number(d)] = max(last.get(number(d), ""), d["date"])
    return [d for d in decks if not number(d) or d["date"] == last[number(d)]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--format", default="standard")
    ap.add_argument("--since", required=True, type=dt.date.fromisoformat)
    ap.add_argument("--until", default=dt.date.today().isoformat(), type=dt.date.fromisoformat)
    ap.add_argument("--source", choices=["mtgo", "cache", "both"], default="mtgo",
                    help="both: the mirror, plus mtgo.com for the events the mirror doesn't have yet")
    ap.add_argument("--leagues", action="store_true", help="include MTGO 5-0 league samples")
    ap.add_argument("--cache-dir", default=os.path.expanduser("~/.cache/MTGODecklistCache"))
    ap.add_argument("--page-dir", default=os.path.expanduser("~/.cache/mtgo-decklists"),
                    help="where fetched mtgo.com event pages are kept")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    fmt = a.format.lower()
    decks, failed = [], []
    if a.source != "mtgo":
        decks = fetch_cache(fmt, a.since, a.until, a.leagues, a.cache_dir)
    if a.source != "cache":
        have = {slug_of(d["url"]) for d in decks}
        fresh, failed = fetch_mtgo(fmt, a.since, a.until, a.leagues, a.page_dir, skip=have)
        decks += fresh
    decks = drop_repeats(decks)
    decks = [d for d in decks if sum(d["main"].values()) >= 60]  # drop broken/partial lists
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for d in sorted(decks, key=lambda d: (d["date"], d["event"], d["rank"] or 999)):
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    ev = len({(d["event"], d["date"], d["event_id"]) for d in decks})
    print(f"{len(decks)} decks from {ev} events, {a.since}..{a.until} -> {a.out}", file=sys.stderr)
    if failed:
        sys.exit(f"INCOMPLETE: {len(failed)} events missing, re-run to retry them: {' '.join(failed)}")


if __name__ == "__main__":
    main()
