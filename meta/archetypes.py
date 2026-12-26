#!/usr/bin/env python3
"""Group decklists into archetypes and write a meta share table plus one Forge .dck per top archetype.

Labelling, in order:
 1. Rules: the community archetype definitions in github.com/Jiliac/MTGOFormatData (Formats/<Format>/Archetypes),
    the same rule files MTGOArchetypeParser uses (InMainboard, OneOrMoreInMainboard, DoesNotContain, Variants...).
    Colour prefixes ("Azorius Momo") come from the deck's spells, using Forge's card scripts.
 2. Fallbacks: decks no rule matches are scored against the generic fallback lists (Aggro, Control, Midrange...).
 3. Clustering: everything still unnamed, plus fallback decks, is clustered by cosine similarity of the
    nonland mainboard. Clusters big enough to matter are reported as "new" archetypes named after their
    colours and most-played signature card, so a stale rule set cannot hide a rising deck.

Representative list per archetype = its medoid: the real decklist with the highest mean cosine similarity
to the other lists of that archetype (ties broken by best finish). It is a real, registered 75, not an average.

usage: archetypes.py data/standard_decks.jsonl --rules MTGOFormatData/Formats/Standard --forge-res run/res
                     [--top 8] [--min-share 0.03] [--share-since YYYY-MM-DD] --out meta/standard
"""
import argparse, collections, datetime as dt, glob, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carddb  # noqa: E402

BASICS = {"Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"}


# ---------------------------------------------------------------- rules
def load_json_lenient(path):
    t = open(path, encoding="utf-8-sig").read()
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", t))  # some rule files have trailing commas


def cond_ok(c, deck):
    typ, cards = c["Type"].lower(), c["Cards"]
    main, side = deck["main"], deck["side"]
    if typ == "inmainboard":
        return all(x in main for x in cards)
    if typ == "insideboard":
        return all(x in side for x in cards)
    if typ == "inmainorsideboard":
        return all(x in main or x in side for x in cards)
    if typ == "oneormoreinmainboard":
        return any(x in main for x in cards)
    if typ == "oneormoreinsideboard":
        return any(x in side for x in cards)
    if typ == "oneormoreinmainorsideboard":
        return any(x in main or x in side for x in cards)
    if typ == "twoormoreinmainboard":
        return sum(x in main for x in cards) >= 2
    if typ == "twoormoreinmainorsideboard":
        return sum(x in main or x in side for x in cards) >= 2
    if typ == "doesnotcontain":
        return not any(x in main or x in side for x in cards)
    if typ == "doesnotcontainmainboard":
        return not any(x in main for x in cards)
    if typ == "doesnotcontainsideboard":
        return not any(x in side for x in cards)
    raise ValueError(f"unknown condition type {c['Type']}")


RULES_REPO = "https://github.com/Jiliac/MTGOFormatData"


def sync_rules(fmt):
    import subprocess
    d = os.path.expanduser("~/.cache/MTGOFormatData")
    if not os.path.isdir(os.path.join(d, ".git")):
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", RULES_REPO, d], check=True)
    else:
        subprocess.run(["git", "-C", d, "pull", "-q", "--depth", "1"], check=True)
    subprocess.run(["git", "-C", d, "sparse-checkout", "set", f"Formats/{fmt}"], check=True)
    sha = subprocess.run(["git", "-C", d, "log", "-1", "--format=%h %cs"], capture_output=True, text=True).stdout.strip()
    print(f"archetype rules: {RULES_REPO} @ {sha}", file=sys.stderr)
    return os.path.join(d, "Formats", fmt)


def load_rules(rules_dir):
    arch = [load_json_lenient(p) for p in sorted(glob.glob(os.path.join(rules_dir, "Archetypes", "*.json")))]
    fb = [load_json_lenient(p) for p in sorted(glob.glob(os.path.join(rules_dir, "Fallbacks", "*.json")))]
    return arch, fb


def rule_label(deck, archetypes):
    hits = []
    for a in archetypes:
        if all(cond_ok(c, deck) for c in a["Conditions"]):
            name, color = a["Name"], a.get("IncludeColorInName", False)
            for v in a.get("Variants") or []:
                if all(cond_ok(c, deck) for c in v["Conditions"]):
                    name, color = v["Name"], v.get("IncludeColorInName", False)
                    break
            hits.append((name, color))
    return hits


def fallback_label(deck, fallbacks, nonland):
    best, score = None, 0.0
    spells = [c for c in deck["main"] if c in nonland]
    if not spells:
        return None
    for f in fallbacks:
        common = set(f.get("CommonCards") or [])
        s = sum(c in common for c in spells) / len(spells)
        if s > score:
            best, score = f, s
    return (best["Name"], best.get("IncludeColorInName", True)) if best and score >= 0.1 else None


# ---------------------------------------------------------------- colours / vectors
def deck_colors(deck, db):
    count = collections.Counter()
    for name, n in deck["main"].items():
        c = carddb.lookup(db, name)
        if c and not c.is_land:
            for col in c.colors:
                count[col] += n
    return frozenset(col for col, n in count.items() if n >= 2)  # ignore a lone 1-of splash


def vec(deck, nonland_only, nonland):
    return {c: n for c, n in deck["main"].items() if not nonland_only or c in nonland}


def cos(a, b):
    dot = sum(n * b.get(c, 0) for c, n in a.items())
    na = math.sqrt(sum(n * n for n in a.values()))
    nb = math.sqrt(sum(n * n for n in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def cluster(decks, vecs, threshold):
    """Average-linkage agglomerative clustering on cosine similarity, stopping below threshold."""
    clusters = [[i] for i in range(len(decks))]
    sim = {}
    def s(i, j):
        k = (min(i, j), max(i, j))
        if k not in sim:
            sim[k] = cos(vecs[i], vecs[j])
        return sim[k]
    while len(clusters) > 1:
        best, pair = -1, None
        for x in range(len(clusters)):
            for y in range(x + 1, len(clusters)):
                a, b = clusters[x], clusters[y]
                v = sum(s(i, j) for i in a for j in b) / (len(a) * len(b))
                if v > best:
                    best, pair = v, (x, y)
        if best < threshold:
            break
        x, y = pair
        clusters[x] += clusters.pop(y)
    return clusters


def medoid(idx, vecs, decks, ok=None):
    """ok: optional predicate; when some lists satisfy it (e.g. every card exists in Forge), pick among those."""
    cand = [i for i in idx if ok(i)] if ok else idx
    cand = cand or idx
    def key(i):
        m = sum(cos(vecs[i], vecs[j]) for j in idx if j != i) / max(1, len(idx) - 1)
        return (m, -(decks[i].get("rank") or 999))
    best = max(cand, key=key)
    return best, key(best)[0]


def vanished_cards(decks, days=7, expect=10):
    """Cards that were common and then disappear from the newest `days` days of lists: most likely a ban.
    A card counts when its earlier play rate predicts at least `expect` recent lists and there are none."""
    newest = dt.date.fromisoformat(max(d["date"] for d in decks))
    cut = (newest - dt.timedelta(days=days - 1)).isoformat()
    old, new = [d for d in decks if d["date"] < cut], [d for d in decks if d["date"] >= cut]
    if not old:
        return []
    count = collections.Counter(c for d in old for c in set(d["main"]) | set(d["side"]))
    recent = {c for d in new for c in list(d["main"]) + list(d["side"])}
    return sorted(c for c, k in count.items() if c not in recent and k / len(old) * len(new) >= expect)


# ---------------------------------------------------------------- stable gauntlet
def read_main(path):
    """Main deck of a .dck written by write_dck."""
    text = open(path, encoding="utf-8").read().split("[Main]\n")[1].split("[Sideboard]")[0]
    return {name: int(n) for n, name in (line.split(" ", 1) for line in text.split("\n") if line.strip())}


def load_gauntlet(gdir):
    """Decks of the previous run by archetype: their gauntlet.json entry plus the .dck text and main deck."""
    path = os.path.join(gdir, "gauntlet.json")
    if not os.path.exists(path):
        return {}
    return {g["archetype"]: dict(g, text=open(os.path.join(gdir, g["file"]), encoding="utf-8").read(),
                                 main=read_main(os.path.join(gdir, g["file"])))
            for g in json.load(open(path, encoding="utf-8"))["gauntlet"]}


def forge_names(text, db):
    """A .dck text with every card under the name Forge uses now."""
    def fix(m):
        card = carddb.lookup(db, m.group(2))
        return f"{m.group(1)} {card.name if card else m.group(2)}"
    return re.sub(r"^(\d+) (.+)$", fix, text, flags=re.M)


def pick_gauntlet(rows, prev, top, enter=None, leave=None):
    """The `top` most played archetypes. With enter/leave shares, a deck joins at `enter` and stays until it drops
    below `leave`, so one hovering around a single cut-off doesn't come and go every week."""
    if enter is not None:
        rows = [r for r in rows if r["share"] >= (leave if r["archetype"] in prev else enter)]
    return rows[:top]


def file_names(archetypes, prev):
    """File name per archetype. Decks that were in the gauntlet keep theirs, so a change of rank doesn't rename files that
    earlier results refer to; new decks get the next free numbers."""
    out = {a: prev[a]["file"] for a in archetypes if a in prev}
    n = max((int(f.split("_")[0]) for f in out.values()), default=0)
    for a in archetypes:
        if a not in out:
            n += 1
            out[a] = f"{n:02d}_{slug(a)}.dck"
    return out


def still_typical(old_main, members, best, db, keep):
    """True when the previous list is at least `keep` times as close to today's lists as their medoid (`best`) is."""
    def front(cards):
        out = collections.Counter()
        for c, n in cards.items():
            card = carddb.lookup(db, c)
            out[card.name if card else c] += n
        return out
    old = front(old_main)
    return sum(cos(old, front(m)) for m in members) / len(members) >= keep * best


# ---------------------------------------------------------------- output
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def write_dck(path, name, deck, db):
    def lines(cards):
        out = []
        for c, n in sorted(cards.items(), key=lambda kv: (carddb.lookup(db, kv[0]) is not None and carddb.lookup(db, kv[0]).is_land, kv[0])):
            card = carddb.lookup(db, c)
            out.append(f"{n} {card.name if card else c}")
        return out
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"[metadata]\nName={name}\n[Main]\n" + "\n".join(lines(deck["main"])) +
                "\n[Sideboard]\n" + "\n".join(lines(deck["side"])) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("decks")
    ap.add_argument("--rules", help="MTGOFormatData/Formats/<Format>; default: sparse-clone it into ~/.cache")
    ap.add_argument("--format", default="Standard", help="format folder name in MTGOFormatData (with --rules unset)")
    ap.add_argument("--forge-res", required=True, help="Forge res dir (for colours and name checks)")
    ap.add_argument("--top", type=int, default=8, help="export this many archetypes as gauntlet decks")
    ap.add_argument("--min-share", type=float, default=0.03, help="smallest cluster share to report as a new archetype")
    ap.add_argument("--share-since", metavar="YYYY-MM-DD",
                    help="count shares and pick gauntlet lists only from this date on; older lists still help the clustering")
    ap.add_argument("--labels-out", metavar="FILE", help="also write the label of every deck, including those before --share-since")
    ap.add_argument("--enter-share", type=float, help="gauntlet by share instead of rank: an archetype joins at this share "
                    "(--top is then only an upper limit)")
    ap.add_argument("--leave-share", type=float, help="with --enter-share: a deck already in the gauntlet stays down to this share")
    ap.add_argument("--keep-lists", type=float, metavar="R", help="keep the previous run's list of an archetype while it is at least "
                    "R times as close to the current lists as their medoid is (e.g. 0.95); default: always take the new medoid")
    ap.add_argument("--cluster-threshold", type=float, default=0.55)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    if (a.enter_share is None) != (a.leave_share is None):
        ap.error("--enter-share and --leave-share go together")
    if not a.rules:
        a.rules = sync_rules(a.format)
    decks = [json.loads(l) for l in open(a.decks, encoding="utf-8")]
    db = carddb.load(a.forge_res)
    archetypes, fallbacks = load_rules(a.rules)
    allcards = {c for d in decks for c in list(d["main"]) + list(d["side"])}
    missing = sorted(c for c in allcards if carddb.lookup(db, c) is None)
    missing_set = set(missing)
    nonland = {c for c in allcards if (carddb.lookup(db, c) is None and c not in BASICS) or
               (carddb.lookup(db, c) and not carddb.lookup(db, c).is_land)}

    labels, how, conflicts = [], [], collections.Counter()
    for d in decks:
        cols = deck_colors(d, db)
        hits = rule_label(d, archetypes)
        if len(hits) > 1:
            conflicts[" / ".join(sorted(h[0] for h in hits))] += 1
        if hits:
            name, color = hits[0]
            src = "rule" if len(hits) == 1 else "rule-conflict"
        else:
            fb = fallback_label(d, fallbacks, nonland)
            name, color = fb if fb else ("Unknown", True)
            src = "fallback" if fb else "none"
        cn = carddb.color_name(cols)
        prefixed = any(name.startswith(g + " ") for g in carddb.GUILDS.values())
        labels.append(f"{cn} {name}" if color and not prefixed else name)
        how.append(src)

    # Names given to clusters by the previous run in --out, so a refresh keeps calling the same deck the same thing
    prev, prev_path = {}, os.path.join(a.out, "labels.jsonl")
    if os.path.exists(prev_path):
        for line in open(prev_path, encoding="utf-8"):
            p = json.loads(line)
            if p["labelled_by"] == "cluster":
                prev[p["event"], p["date"], p["player"]] = p["archetype"]

    # Cluster the decks rules could not name
    pool = [i for i, h in enumerate(how) if h in ("fallback", "none")]
    vecs_nl = [vec(d, True, nonland) for d in decks]
    new_archetypes = []
    if pool:
        cl = cluster([decks[i] for i in pool], [vecs_nl[i] for i in pool], a.cluster_threshold)
        for c in cl:
            members = [pool[k] for k in c]
            if len(members) / len(decks) < a.min_share:
                continue
            cnt = collections.Counter()
            for i in members:
                for card in decks[i]["main"]:
                    if card in nonland:
                        cnt[card] += 1
            # signature = most common nonland card that is rare outside this cluster
            outside = collections.Counter(card for j, d in enumerate(decks) if j not in set(members) for card in d["main"])
            sig = max(cnt, key=lambda card: cnt[card] / len(members) - outside[card] / max(1, len(decks) - len(members)))
            cols = collections.Counter(carddb.color_name(deck_colors(decks[i], db)) for i in members).most_common(1)[0][0]
            nm = f"{cols} {sig} (new)"
            old = collections.Counter(prev.get((decks[i]["event"], decks[i]["date"], decks[i]["player"])) for i in members)
            old.pop(None, None)
            if old:
                cand, k = old.most_common(1)[0]
                if k > sum(v == cand for v in prev.values()) / 2 and cand not in {x[0] for x in new_archetypes}:
                    nm = cand
            new_archetypes.append((nm, len(members), dict(cnt.most_common(8))))
            for i in members:
                labels[i], how[i] = nm, "cluster"

    if a.labels_out:
        with open(a.labels_out, "w", encoding="utf-8") as f:
            for d, l, h in zip(decks, labels, how):
                f.write(json.dumps(dict(event=d["event"], date=d["date"], player=d["player"], rank=d.get("rank"),
                                        archetype=l, labelled_by=h), ensure_ascii=False) + "\n")

    if a.share_since:
        keep = [i for i, d in enumerate(decks) if d["date"] >= a.share_since]
        if not keep:
            sys.exit(f"no decks on or after {a.share_since}")
        decks, labels, how, vecs_nl = ([x[i] for i in keep] for x in (decks, labels, how, vecs_nl))

    vanished = vanished_cards(decks)
    unusable = missing_set | set(vanished)

    # Meta table
    by = collections.defaultdict(list)
    for i, l in enumerate(labels):
        by[l].append(i)
    n = len(decks)
    vecs_all = [vec(d, False, nonland) for d in decks]
    rows = []
    for l, idx in by.items():
        w = sum(decks[i]["wins"] or 0 for i in idx)
        lo = sum(decks[i]["losses"] or 0 for i in idx)
        top8 = sum(1 for i in idx if decks[i].get("rank") and decks[i]["rank"] <= 8)
        wins_ev = sum(1 for i in idx if decks[i].get("rank") == 1)
        m, coh = medoid(idx, vecs_all, decks, ok=lambda i: not any(c in unusable for c in decks[i]["main"]))
        rows.append(dict(archetype=l, decks=len(idx), share=len(idx) / n, top8=top8, wins=wins_ev,
                         match_w=w, match_l=lo, medoid=m, cohesion=coh,
                         labelled_by=collections.Counter(how[i] for i in idx).most_common(1)[0][0]))
    rows.sort(key=lambda r: -r["decks"])
    named = [r for r in rows if not r["archetype"].endswith("Unknown") and r["archetype"] != "Unknown"]

    os.makedirs(a.out, exist_ok=True)
    gdir = os.path.join(a.out, "gauntlet")
    os.makedirs(gdir, exist_ok=True)
    prev_gauntlet = load_gauntlet(gdir)
    for old in glob.glob(os.path.join(gdir, "*.dck")):
        os.remove(old)
    gauntlet = []
    top = pick_gauntlet(named, prev_gauntlet, a.top, a.enter_share, a.leave_share)
    top_total = sum(r["decks"] for r in top)
    names = file_names([r["archetype"] for r in top], prev_gauntlet if a.keep_lists else {})
    for r in top:
        d = decks[r["medoid"]]
        fn = names[r["archetype"]]
        entry = dict(file=fn, archetype=r["archetype"], meta_share=round(r["share"], 4),
                     gauntlet_weight=round(r["decks"] / top_total, 4))
        old = prev_gauntlet.get(r["archetype"])
        if (a.keep_lists and old and not any(f" {c}\n" in old["text"] for c in vanished) and
                still_typical(old["main"], [decks[i]["main"] for i in by[r["archetype"]]], r["cohesion"], db, a.keep_lists)):
            with open(os.path.join(gdir, fn), "w", encoding="utf-8") as f:
                f.write(forge_names(old["text"], db))
            gauntlet.append(dict(entry, missing_in_forge=[c for c in old["missing_in_forge"] if c in missing_set],
                                 source_list=old["source_list"]))
            continue
        write_dck(os.path.join(gdir, fn), r["archetype"], d, db)
        gauntlet.append(dict(entry,
                             missing_in_forge=sorted(c for c in list(d["main"]) + list(d["side"]) if c in missing_set),
                             source_list=dict(player=d["player"], event=d["event"], date=d["date"],
                                              rank=d.get("rank"), url=d["url"])))
    json.dump(dict(generated=dt.date.today().isoformat(), decks=n, gauntlet=gauntlet),
              open(os.path.join(gdir, "gauntlet.json"), "w"), indent=2)

    with open(os.path.join(a.out, "meta_share.csv"), "w") as f:
        f.write("archetype,decks,share,top8,event_wins,match_wins,match_losses,labelled_by,cohesion\n")
        for r in rows:
            f.write(f"\"{r['archetype']}\",{r['decks']},{r['share']:.4f},{r['top8']},{r['wins']},{r['match_w']},"
                    f"{r['match_l']},{r['labelled_by']},{r['cohesion']:.3f}\n")

    dates = sorted(d["date"] for d in decks)
    events = {(d["event"], d["date"], d["event_id"]) for d in decks}
    srcs = collections.Counter(d["source"] for d in decks)
    md = [f"# Meta share: {n} decklists, {len(events)} events, {dates[0]} to {dates[-1]}", "",
          "Sources: " + ", ".join(f"{s} ({k} lists)" for s, k in srcs.most_common()) + ".",
          "Share = fraction of published lists (MTGO publishes the top 16 or 32 of each Challenge, so this is a "
          "share of *successful* decks, not of the whole field). Match record is from the published standings "
          "of those same players, so it is biased upward for everyone; compare archetypes with each other, not with 50%.",
          "", "| # | Archetype | Lists | Share | 95% CI | Top 8s | Event wins | Match W-L (published lists) | Label |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, r in enumerate(rows, 1):
        lo, hi = wilson(r["decks"], n)
        mwl = f"{r['match_w']}-{r['match_l']} ({r['match_w'] / (r['match_w'] + r['match_l']):.0%})" if r["match_w"] + r["match_l"] else ""
        md.append(f"| {k} | {r['archetype']} | {r['decks']} | {r['share']:.1%} | {lo:.1%} to {hi:.1%} | {r['top8']} | "
                  f"{r['wins']} | {mwl} | {r['labelled_by']} |")
    md += ["", f"## Gauntlet ({len(gauntlet)} decks, `gauntlet/`)", "",
           "Each deck is the medoid list of its archetype" +
           (", or the previous run's list while that is still typical" if a.keep_lists else "") + ". "
           "`gauntlet_weight` renormalises meta share over the gauntlet "
           "so a meta-weighted win rate is sum(weight x matchup win rate).", "",
           "| File | Archetype | Meta share | Weight | Source list |", "|---|---|---|---|---|"]
    for g in gauntlet:
        s = g["source_list"]
        md.append(f"| `{g['file']}` | {g['archetype']} | {g['meta_share']:.1%} | {g['gauntlet_weight']:.1%} | "
                  f"[{s['player']}, {s['event']} {s['date']}" + (f", #{s['rank']}" if s["rank"] else "") + f"]({s['url']}) |")
    if new_archetypes:
        md += ["", "## Clusters the rule set does not name", "",
               "Found by clustering decks that no archetype rule matched. Worth adding rules for upstream.", ""]
        for nm, k, cards in new_archetypes:
            md.append(f"- **{nm}**: {k} lists. Most common spells: " + ", ".join(f"{c} ({v})" for c, v in cards.items()))
    if conflicts:
        md += ["", "## Rule conflicts (deck matched several archetypes; first match used)", ""]
        md += [f"- {k}: {v}" for k, v in conflicts.most_common()]
    if vanished:
        md += ["", "## Cards that disappeared in the last week (banned?)", "",
               "Common earlier in the window, in no list since. Lists with them are not used for the gauntlet.", ""]
        md += [f"- {c}" for c in vanished]
    if missing:
        md += ["", "## Cards not found in Forge (lists containing them cannot be simulated)", ""]
        md += [f"- {c}" for c in missing]
    open(os.path.join(a.out, "META.md"), "w").write("\n".join(md) + "\n")
    with open(os.path.join(a.out, "labels.jsonl"), "w") as f:
        for d, l, h in zip(decks, labels, how):
            f.write(json.dumps(dict(event=d["event"], date=d["date"], player=d["player"], rank=d.get("rank"),
                                    archetype=l, labelled_by=h), ensure_ascii=False) + "\n")
    print("\n".join(md[:len(rows) + 8]))


if __name__ == "__main__":
    main()
