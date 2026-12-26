#!/usr/bin/env python3
"""Weekly refresh: new decklists, meta shares, gauntlet and a list of the cards the AI can't play, with a report of
what changed since the last run.

usage: refresh.py [--until YYYY-MM-DD] [-n 4] [-j 4] [--skip-fetch] [--skip-games] [--skip-calibration]

Steps, all against the committed files in meta/standard/:
 1. fetch the last 37 days of lists (mirror + mtgo.com; the mirror alone if mtgo.com is down)
 2. count shares over the last 21 days and update the gauntlet. A deck joins at 3% and leaves below 2%; a deck that
    stays keeps its list until that is no longer typical, so results stay comparable from week to week
 3. rebuild the real match records and head-to-head results that calibration/ uses
 4. build the engine if needed, play a small best-of-3 round robin, and audit which cards the AI casts
 5. write meta/standard/weekly/: REPORT.md, AUDIT.md, flags.json (open card flags), share_history.csv

It changes files only; look at `git diff` and REPORT.md before committing. Re-running on the same day is safe: the comparison
is always with the last commit. The round robin is for the audit. It is too small to rank decks.
"""
import argparse, collections, csv, datetime as dt, io, json, os, re, shutil, subprocess, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]
import carddb  # noqa: E402
import sideboard  # noqa: E402

META = "meta/standard"
WEEKLY = f"{META}/weekly"
DECKS = "data/standard_decks.jsonl"
EVENTS = "data/standard_events.jsonl"
LABELS = "data/standard_labels.jsonl"  # every list in DECKS; META/labels.jsonl covers the share window only
WINDOW, SHARE_WINDOW = 37, 21          # days of lists fetched, and counted for the shares
ENTER, LEAVE, TOP = 0.03, 0.02, 14     # gauntlet membership; 14 decks are already 91 pairings
KEEP_LISTS = 0.95
MIN_SEEN = 20                          # copies the AI must have seen before "never cast" means something


def sh(*cmd, check=True):
    print("+", " ".join(cmd), file=sys.stderr, flush=True)
    return subprocess.run(cmd, cwd=ROOT, check=check, text=True, stdout=subprocess.DEVNULL).returncode


def committed(path):
    """The file as of the last commit, or None: the previous run, however often today's run is repeated."""
    r = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def read_shares(text):
    return {r["archetype"]: (int(r["decks"]), float(r["share"])) for r in csv.DictReader(io.StringIO(text or ""))}


# ---------------------------------------------------------------- steps
def fetch(until, notes):
    since = until - dt.timedelta(days=WINDOW)
    def run(source):
        cmd = [sys.executable, "meta/fetch_decklists.py", "--format", "standard", "--source", source,
               "--since", str(since), "--until", str(until), "-o", DECKS]
        print("+", " ".join(cmd), file=sys.stderr, flush=True)
        r = subprocess.run(cmd, cwd=ROOT, stderr=subprocess.PIPE, text=True)
        print(r.stderr, file=sys.stderr)
        return r
    r = run("both")
    m = re.search(r"INCOMPLETE: .*?: (.+)$", r.stderr, re.M)
    if m:
        notes.append("Events that could not be fetched: " + ", ".join(m.group(1).split()) + ".")
    elif r.returncode:
        notes.append("mtgo.com could not be read, so this run uses only the GitHub mirror, which lags a few days.")
        if run("cache").returncode:
            raise SystemExit("neither mtgo.com nor the mirror could be read")
    newest = max(json.loads(l)["date"] for l in open(os.path.join(ROOT, DECKS), encoding="utf-8"))
    if (until - dt.date.fromisoformat(newest)).days > 7:
        raise SystemExit(f"the newest list is from {newest}: nothing new to refresh from")


def calibrate(notes):
    fetched = sh(sys.executable, "calibration/fetch_events.py", DECKS, "-o", EVENTS, check=False)
    ok = (sh(sys.executable, "calibration/real_records.py", check=False) == 0 and
          sh(sys.executable, "calibration/score.py", "--report", check=False) == 0)
    if fetched or not ok:
        notes.append("The real match records for the calibration score " +
                     ("are missing some events." if ok else "could not be rebuilt."))
    if (sh(sys.executable, "calibration/pairings.py", check=False) or  # needs numpy and ortools
            sh(sys.executable, "calibration/matchups.py", check=False)):
        notes.append("The real head-to-head results could not be rebuilt.")


def play_and_audit(out, n, jobs):
    sh(sys.executable, "meta/run_gauntlet.py", f"{META}/gauntlet", "--bo3", "-n", str(n), "-j", str(jobs), "-w", "1", "--out", out)
    sh(sys.executable, "tools/card_audit.py", out, "--gauntlet", f"{META}/gauntlet", "--forge-res", "run/res",
       "--min-seen", str(MIN_SEEN), "--out", f"{WEEKLY}/AUDIT.md", "--json", os.path.join(out, "flags.json"))
    pairs = json.load(open(os.path.join(ROOT, out, "pairs.json")))
    done = sum(sum(1 for _ in open(os.path.join(ROOT, out, p["dir"], "results.jsonl"))) for p in pairs)
    return done, len(pairs) * n, json.load(open(os.path.join(ROOT, out, "flags.json"), encoding="utf-8"))


# ---------------------------------------------------------------- card flags
def script_name(card):
    """Forge's file name for a card script (two-faced cards have both names in it)."""
    s = unicodedata.normalize("NFKD", card).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[\s-]+", "_", re.sub(r"[^a-z0-9\s-]", "", s)).strip("_") + ".txt"


def newest_forge_scripts():
    """File names of the card scripts in Forge's latest version, or None when it can't be fetched."""
    forge = os.path.realpath(os.path.join(ROOT, "run", "res"))
    if subprocess.run(["git", "-C", forge, "fetch", "-q", "origin", "HEAD"]).returncode:
        return None
    r = subprocess.run(["git", "-C", forge, "ls-tree", "-r", "--name-only", "--full-tree", "FETCH_HEAD", "forge-gui/res/cardsfolder"],
                       capture_output=True, text=True)
    return {os.path.basename(p) for p in r.stdout.splitlines()} or None


def in_newest(card, newest):
    stem = script_name(card)[:-4]
    return any(f == stem + ".txt" or f.startswith(stem + "_") for f in newest)


def missing_cards(decks, labels, db):
    """{card: usage} for every card in the share window that this Forge build has no script for."""
    use = collections.defaultdict(lambda: dict(lists=0, main=0, decks=collections.Counter()))
    for d, l in zip(decks, labels):
        for c in set(d["main"]) | set(d["side"]):
            if carddb.lookup(db, c) is None:
                u = use[c]
                u["lists"] += 1
                u["main"] += c in d["main"]
                u["decks"][l["archetype"]] += 1
    return use


def collect_flags(missing, audit, n_lists, newest):
    """One entry per problem card: {card: {kind, decks, detail}}."""
    flags = {}
    for c, u in missing.items():
        detail = f"in {u['lists']} of {n_lists} lists, {u['main']} of them in the main deck"
        if newest is not None:
            detail += "; the latest Forge seems to have it" if in_newest(c, newest) else "; not in the latest Forge either"
        flags[c] = dict(kind="not in Forge", decks=[a for a, _ in u["decks"].most_common(3)], detail=detail)
    seen = collections.defaultdict(lambda: [0, 0, 0, [], set()])
    for x in audit:
        s = seen[x["card"]]
        s[0] += x["seen"]; s[1] += x["cast"]; s[2] += x["activated"]
        s[3].append(x["deck"]); s[4].update(x["flags"])
    for c, (n, cast, act, in_decks, fl) in seen.items():
        if "NEVER_USED" in fl:
            kind = "never cast"
        elif "RARELY_CAST" in fl:
            kind = "rarely cast"
        else:
            continue  # NOT_IN_FORGE is covered above; script and log warnings stay in AUDIT.md
        if c not in flags:
            flags[c] = dict(kind=kind, decks=in_decks, detail=f"drawn {n} times, cast {cast}" + (f", activated {act}" if act else ""))
    return flags


def date_flags(flags, before, today):
    """Carry over the date each problem was first seen; returns (new cards, cards no longer flagged)."""
    for c, f in flags.items():
        old = before.get(c)
        f["since"] = old["since"] if old and old["kind"] == f["kind"] else today
    return [c for c in flags if c not in before or before[c]["kind"] != flags[c]["kind"]], [c for c in before if c not in flags]


# ---------------------------------------------------------------- report
def missing_plans(gdir, plans):
    """{deck: opponents its sideboard plans don't cover}."""
    decks = [g["archetype"] for g in json.load(open(os.path.join(gdir, "gauntlet.json"), encoding="utf-8"))["gauntlet"]]
    out = {}
    for d in decks:
        gaps = [o for o in decks if o != d and sideboard.find_plan(plans, d, o) is None]
        if gaps:
            out[d] = gaps
    return out


def gauntlet_changes(old, new):
    src = lambda g: (g["source_list"]["player"], g["source_list"]["url"])
    o, n = {g["archetype"]: g for g in old}, {g["archetype"]: g for g in new}
    return ([a for a in n if a not in o], [a for a in o if a not in n],
            [a for a in n if a in o and src(n[a]) != src(o[a])])


def flag_table(flags, cards):
    order = {"never cast": 0, "not in Forge": 1, "rarely cast": 2}
    md = ["| Card | Problem | Decks | Detail | Since |", "|---|---|---|---|---|"]
    for c in sorted(cards, key=lambda c: (order[flags[c]["kind"]], c)):
        f = flags[c]
        md.append(f"| {c} | {f['kind']} | {', '.join(f['decks'])} | {f['detail']} | {f['since']} |")
    return md


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--until", default=dt.date.today().isoformat(), type=dt.date.fromisoformat)
    ap.add_argument("-n", type=int, default=4, help="best-of-3 matches per pairing for the card audit")
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--skip-fetch", action="store_true", help=f"use the lists already in {DECKS}")
    ap.add_argument("--skip-games", action="store_true", help="no engine build or audit; card flags from play are carried over")
    ap.add_argument("--skip-calibration", action="store_true")
    a = ap.parse_args()
    today, since = str(a.until), str(a.until - dt.timedelta(days=SHARE_WINDOW))
    notes = []
    os.makedirs(os.path.join(ROOT, WEEKLY), exist_ok=True)

    if not a.skip_games:
        sh("tools/setup_engine.sh")
    if not a.skip_fetch:
        fetch(a.until, notes)

    # start from the committed state, so a second run on the same day compares with last week and not with the first
    prev_shares = read_shares(committed(f"{META}/meta_share.csv"))
    prev_gauntlet = json.loads(committed(f"{META}/gauntlet/gauntlet.json") or '{"gauntlet": []}')["gauntlet"]
    prev_flags = json.loads(committed(f"{WEEKLY}/flags.json") or "{}")
    history = committed(f"{WEEKLY}/share_history.csv") or "date,archetype,lists,share\n"
    shutil.rmtree(os.path.join(ROOT, META, "gauntlet"), ignore_errors=True)
    sh("git", "checkout", "HEAD", "--", f"{META}/gauntlet", f"{META}/labels.jsonl")

    sh(sys.executable, "meta/archetypes.py", DECKS, "--forge-res", "run/res", "--share-since", since, "--top", str(TOP),
       "--enter-share", str(ENTER), "--leave-share", str(LEAVE), "--keep-lists", str(KEEP_LISTS), "--labels-out", LABELS, "--out", META)
    if not a.skip_calibration:
        calibrate(notes)

    path = lambda p: os.path.join(ROOT, p)
    shares = read_shares(open(path(f"{META}/meta_share.csv"), encoding="utf-8").read())
    gauntlet = json.load(open(path(f"{META}/gauntlet/gauntlet.json"), encoding="utf-8"))["gauntlet"]
    labels = [json.loads(l) for l in open(path(f"{META}/labels.jsonl"), encoding="utf-8")]
    decks = [d for d in map(json.loads, open(path(DECKS), encoding="utf-8")) if d["date"] >= since]
    assert len(decks) == len(labels)
    db = carddb.load(path("run/res"))

    games = None
    if a.skip_games:
        audit = []
    else:
        out = f"runs/weekly/{today}"
        shutil.rmtree(path(out), ignore_errors=True)
        done, planned, audit = play_and_audit(out, a.n, a.jobs)
        games = f"{done} best-of-3 matches"
        if done < planned:
            notes.append(f"Only {done} of {planned} audit matches finished; see `{out}`.")
    flags = collect_flags(missing_cards(decks, labels, db), audit, len(decks), newest_forge_scripts())
    if a.skip_games:
        flags.update({c: f for c, f in prev_flags.items() if f["kind"] != "not in Forge" and c not in flags})
    new_flags, gone_flags = date_flags(flags, prev_flags, today)
    with open(path(f"{WEEKLY}/flags.json"), "w", encoding="utf-8") as f:
        json.dump(dict(sorted(flags.items())), f, indent=1, ensure_ascii=False)
        f.write("\n")
    kept = [l for l in history.splitlines() if not l.startswith(today + ",")]
    with open(path(f"{WEEKLY}/share_history.csv"), "w", encoding="utf-8") as f:
        f.write("\n".join(kept + [f'{today},"{k}",{n},{s:.4f}' for k, (n, s) in shares.items()]) + "\n")

    # the 21-day window moves slowly, so also show the newest week on its own
    last = dt.date.fromisoformat(max(l["date"] for l in labels))
    week = [l["archetype"] for l in labels if l["date"] > str(last - dt.timedelta(days=7))]
    joined, left, relisted = gauntlet_changes(prev_gauntlet, gauntlet)
    plans = missing_plans(path(f"{META}/gauntlet"), sideboard.load_plans())
    in_gauntlet = {g["archetype"] for g in gauntlet}
    vanished = re.search(r"## Cards that disappeared.*?\n\n.*?\n\n(.*?)(\n\n|$)", open(path(f"{META}/META.md"), encoding="utf-8").read(), re.S)

    md = [f"# Weekly meta refresh, {today}", "",
          "Written by `meta/refresh.py`; don't edit by hand. Full tables: [META.md](../META.md)" +
          (", [AUDIT.md](AUDIT.md)." if games else "."), "",
          f"{len(decks)} lists from {min(l['date'] for l in labels)} to {last}; {len(week)} of them from the last 7 days.", ""]
    if notes:
        md += ["**Problems in this run**", ""] + [f"- {n}" for n in notes] + [""]
    md += ["## Gauntlet", "",
           f"- Joined: {', '.join(joined) or 'none'}", f"- Left: {', '.join(left) or 'none'}",
           f"- New list, because the old one was no longer typical: {', '.join(relisted) or 'none'}"]
    for d, gaps in plans.items():
        md.append(f"- No sideboard plan: {d} against " + ("every deck" if len(gaps) == len(gauntlet) - 1 else ", ".join(gaps)))
    if vanished:
        md.append("- Possibly banned (common earlier, in no list for a week): " +
                  ", ".join(l[2:] for l in vanished.group(1).splitlines() if l.startswith("- ")))
    md += ["", "## Meta share", "", "| Archetype | Share, last 21 days | Previous run | Change | Last 7 days | In gauntlet |", "|---|---|---|---|---|---|"]
    for k, (n, s) in shares.items():
        if s < 0.01 and k not in left:
            continue
        p = prev_shares.get(k, (0, 0.0))[1]
        md.append(f"| {k} | {s:.1%} | {p:.1%} | {100 * (s - p):+.1f} | {week.count(k) / len(week):.1%} | {'yes' if k in in_gauntlet else ''} |")
    md += ["", "Under 1% left out. Change is in points; the two windows overlap, so it moves slowly.", "",
           "## Cards the AI can't play", ""]
    md.append(f"From {games} between the gauntlet decks, plus every card in the lists that Forge has no script for." if games else
              "No games this run: play problems are carried over from the last one.")
    md += ["\"Rarely cast\" can be right for a reactive card, so read the card before calling it an AI bug.", ""]
    if new_flags:
        md += ["### New this week", ""] + flag_table(flags, new_flags) + [""]
    still = [c for c in flags if c not in new_flags]
    if still:
        md += ["### Still open", ""] + flag_table(flags, still) + [""]
    if gone_flags:
        md += ["### No longer flagged", "", "Fixed, or no longer played or drawn often enough to tell.", ""]
        md += [f"- {c} (was: {prev_flags[c]['kind']})" for c in sorted(gone_flags)] + [""]
    with open(path(f"{WEEKLY}/REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md).rstrip() + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
