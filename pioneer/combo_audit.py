#!/usr/bin/env python3
"""How often could the AI have started its combo, and how often did it?

usage: combo_audit.py [--forge-res run/res] <trace_dir> [...]
  trace_dir: game_*.log files written by simulate.py with MTGSIM_TRACE=<dir> MTGSIM_STATE=1, combo deck as deck A.
  The deck is recognised by its cards: Colossus Hammer, Quintorius with Spark Double, or Quintorius with Madcap Experiment.

A combo counts as available on a turn when the cards were in hand or play at the start of main phase 1 and the lands
could pay for it. A land still in hand counts only if it can enter untapped. For Quintorius the lands played earlier
must also make the right colours; lands fetched by a spell are not in the log by name, so that count errs low.
"""
import argparse, collections, glob, itertools, os, random, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "meta"))
import carddb  # noqa: E402

QUINT, CARNOSAUR, MADCAP = "Quintorius Kand", "Trumpeting Carnosaur", "Madcap Experiment"
DISCOVERY = "U.S.S. Discovery, at Black Alert"
HAMMER, AID, CHAMPION = "Colossus Hammer", "Sigarda's Aid", "Fervent Champion"
BASIC = {"Plains": "W", "Island": "U", "Swamp": "B", "Mountain": "R", "Forest": "G"}
EQUIPMENT = {HAMMER, "Leyline Axe", "Dragonfire Blade", "Shadowspear"}
STORIED = EQUIPMENT | {"Skrelv, Defector Mite", "Kíli the Resourceful", "Cloud, Midgar Mercenary", "Kellan, the Fae-Blooded"}
db = {}


# ------------------------------------------------------------------ lands
def is_land(name):
    c = carddb.lookup(db, name)
    return bool(c and c.is_land)


def colours(name):
    c = carddb.lookup(db, name)
    out = {BASIC[t] for t in c.types.split() if t in BASIC}
    for made in re.findall(r"Produced\$ ([^|\n]+)", c.text):
        out |= set("WUBRG") if "Any" in made else set(made.replace("Combo", "").split()) & set("WUBRG")
    return out


def enters_tapped(name, lands, equipment=False):
    """With this many other lands (and an Equipment, for The Lonely Mountain) in play."""
    text = carddb.lookup(db, name).text.split("Oracle:")[-1]
    if "you may pay 2 life" in text:
        return False
    if "unless you control two or fewer other lands" in text:
        return lands > 2
    if "unless you control two or more other lands" in text:
        return lands < 2
    if "unless you control an Equipment" in text:
        return not equipment
    if re.search(r"first, second, or third turn", text):
        return lands >= 3
    return bool(re.search(r"enters( the battlefield)? tapped", text))


# ------------------------------------------------------------------ logs
def state(msg):
    f = msg.split("|")
    creatures = []
    for x in f[6].split(";"):
        m = re.match(r"(.+)#(\d+) (-?\d+)/(-?\d+)(.*)", x)
        if m:
            creatures.append({"name": m[1], "id": m[2], "power": int(m[3]), "sick": " S" in m[5]})
    return {"life": int(f[3]), "lands": int(f[4].split("/")[1]), "hand": [x for x in f[5].split(";") if x],
            "creatures": creatures, "other": [re.sub(" T$", "", x) for x in f[7].split(";") if x]}


def own_turns(path):
    """A's turns: number, events, both players' state at main phase 1, A's casts, lands A played before this turn."""
    turns = []
    for line in open(path, encoding="utf-8"):
        typ, _, msg = line.rstrip("\n").partition("\t")
        if typ == "TURN":
            m = re.match(r"Turn (\d+) \((\w)\)", msg)
            turns.append({"turn": int(m[1]), "own": (int(m[1]) + 1) // 2, "who": m[2], "events": []})
        elif turns:
            turns[-1]["events"].append((typ, msg))
    played = []
    for t in turns:
        ev = t["events"]
        if t["who"] == "A":
            for who, key in (("A", "a"), ("B", "b")):
                t[key] = next((state(m) for _, m in ev if m.startswith(f"STATE|main1|{who}|")), None)
            t["casts"] = [m[len("A cast "):] for ty, m in ev if ty == "STACK_ADD" and m.startswith("A cast ")]
            t["played"] = list(played)
            t["interference"] = any(ty == "STACK_ADD" and m.startswith("B ") for ty, m in ev)
            if t["a"]:
                yield t
        played += [m[1] for ty, x in ev if ty == "LAND" for m in [re.match(r"A played (.+) \(\d+\)", x)] if m]


# ------------------------------------------------------------------ Hammer
def hammer_routes(s):
    """[(way to put Colossus Hammer on a creature that can attack this turn, mana it needs)] that the lands can pay."""
    hand, other, creatures = s["hand"], s["other"], s["creatures"]
    equipment = any(o in EQUIPMENT for o in other)
    lands = s["lands"] + any(is_land(x) and not enters_tapped(x, s["lands"], equipment) for x in hand)
    ready = [c for c in creatures if not c["sick"]]
    in_hand, in_play = HAMMER in hand, HAMMER in other
    if not (in_hand or in_play) or not (ready or CHAMPION in hand):
        return []
    body = 0 if ready else 1  # Fervent Champion has haste
    routes = []
    if in_hand and AID in other:
        routes.append(("Aid in play", 1 + body))
    elif in_hand and AID in hand:
        routes.append(("Aid in hand", 2 + body))
    if any(c["name"] == CHAMPION for c in ready):
        routes.append(("equip Champion", 5 + in_hand))
    elif CHAMPION in hand:
        routes.append(("equip Champion", 6 + in_hand))
    if ready:
        routes.append(("equip for 8", 8 + in_hand))
        # Kíli's enduring story: three artifacts and legends, then the first equip each turn is free
        story = sum(c["name"] in STORIED for c in creatures) + sum(o in STORIED for o in other) + in_hand
        if any(c["name"].startswith("Kíli") for c in creatures) and story >= 3:
            routes.append(("Kíli free equip", int(in_hand)))
    return [r for r in routes if r[1] <= lands]


def hammer_attack(t):
    """Did a creature with 11 or more power (nothing else in the deck gets there without Hammer soon) attack?"""
    ids = set(re.findall(r"\((\d+)\)", " ".join(m for ty, m in t["events"] if ty == "COMBAT" and m.startswith("A assigned"))))
    for _, m in t["events"]:
        if m.startswith("STATE|attack|A|") and any(c["id"] in ids and c["power"] >= 11 for c in state(m)["creatures"]):
            return True
        q = re.match(r".*\((\d+)\) deals (\d+) combat", m)
        if q and q[1] in ids and int(q[2]) >= 11:
            return True
    return False


def audit_hammer(paths):
    n, routes = collections.Counter(), collections.Counter()
    for p in paths:
        available = attacked = False
        for t in own_turns(p):
            hit = hammer_attack(t)
            attacked |= hit
            casts = [c.split(" targeting")[0] for c in t["casts"]]
            if HAMMER in casts and AID in casts:
                n["Hammer and Aid cast on one turn"] += 1
                n["  of those, Hammer first (no free attach)"] += casts.index(HAMMER) < casts.index(AID)
            if any(not c["sick"] and c["power"] >= 11 for c in t["a"]["creatures"]):
                continue  # Hammer was already on from an earlier turn
            r = hammer_routes(t["a"])
            if not r:
                continue
            available = True
            tried = HAMMER in casts or any(ty == "STACK_ADD" and m.startswith("A activated " + HAMMER) for ty, m in t["events"])
            result = "attacked" if hit else "opponent responded" if tried and t["interference"] else "missed"
            n["turns available"] += 1
            n["turns " + result] += 1
            routes[min(r, key=lambda x: x[1])[0], result] += 1
        n["games"] += 1
        n["games available"] += available
        n["games available, Hammer attacked at some point"] += available and attacked
        log = open(p, encoding="utf-8").read()
        for card in ("Adanto Vanguard",):
            n[f"{card} seen"] += sum(map(int, re.findall(rf"^SEEN\tA\t{card}\t(\d+)", log, re.M)))
            n[f"{card} cast"] += len(re.findall(rf"^STACK_ADD\tA cast {card}", log, re.M))
    for (route, result), k in sorted(routes.items()):
        n[f"cheapest way: {route}: {result}"] = k
    return n


# ------------------------------------------------------------------ Quintorius
def castable(t, need):
    """Starters in hand that the lands can pay for. need: {card: (mana, colours)}"""
    s = t["a"]
    drops = [x for x in s["hand"] if is_land(x) and not enters_tapped(x, s["lands"])] + [None]
    out = []
    for card, (mana, cols) in need.items():
        if card in s["hand"] and any(
                s["lands"] + (d is not None) >= mana
                and any(cols[0] in x and cols[-1] in y
                        for x, y in itertools.permutations([colours(x) for x in t["played"] + [d] * (d is not None)], 2))
                for d in drops):
            out.append(card)
    return out


def good_play_kill_rate(sparks, releases, life, tries=400):
    """Share of random library orders in which a chain from one Quintorius kills if nobody interferes: Spark Double
    always copies Quintorius, Release to the Wind always exiles a used Quintorius, which is recast for a fresh one."""
    kills = 0
    for _ in range(tries):
        hits, quints, damage = ["S"] * sparks + ["R"] * releases, 1, 0
        random.shuffle(hits)
        for h in hits:
            damage += 2 * quints
            if h == "S":
                quints += 1
            else:
                damage += 2 * (quints - 1)
        kills += damage >= life
    return kills / tries


def audit_quintorius(paths, need):
    n, ideal = collections.Counter(), []
    for p in paths:
        first = started = None
        used = collections.Counter()
        for t in own_turns(p):
            casts = [c.split(" targeting")[0] for c in t["casts"]]
            quint_out = any(QUINT == o for o in t["a"]["other"])
            can = [c for c in castable(t, need) if not (c == QUINT and quint_out)]  # a second one hits the legend rule
            if can:
                first = first or t["own"]
                n["turns available"] += 1
                n["turns started"] += any(c in casts for c in can)
                n["turns available, nothing cast"] += not casts
                if any(c in casts for c in can):
                    started = started or t["own"]
                for c in can:
                    n[f"{c}: castable"] += 1
                    n[f"{c}: cast"] += c in casts
            discovers = sum(bool(re.match(rf"{QUINT} \(\d+\) - A discovers", m)) for ty, m in t["events"] if ty == "STACK_RESOLVE")
            if discovers and MADCAP not in need:
                left = {c: max(0, k - used[c] - t["a"]["hand"].count(c)) for c, k in (("Spark Double", 4), ("Release to the Wind", 2))}
                ideal.append(good_play_kill_rate(left["Spark Double"], left["Release to the Wind"], t["b"]["life"]))
                copies = [m[1] for _, x in t["events"] for m in [re.match(r"You may have (.+) enter as a copy of a creature or planeswalker", x)] if m]
                release = [c for c in t["casts"] if c.startswith("Release to the Wind")]
                n["chains"] += 1
                n["chains that won that turn"] += any(ty == "GAME_OUTCOME" and m.startswith("A has won") for ty, m in t["events"])
                n[f"chains with {min(discovers, 3)}{'+' if discovers > 2 else ''} discover(s)"] += 1
                n["Spark Double copies during a chain"] += len(copies)
                n["  of those, not of Quintorius"] += sum(c != QUINT for c in copies)
                n["Release to the Wind during a chain"] += len(release)
                n["  of those, not on a Quintorius"] += sum(QUINT not in c for c in release)
                n["chains with either mistake"] += any(c != QUINT for c in copies) or any(QUINT not in c for c in release)
            for c in casts:
                used[c] += 1
        n["games"] += 1
        n["games available"] += first is not None
        n["games started"] += started is not None
        n["games started on the first possible turn"] += started is not None and started == first
    if ideal:
        n["good play would win that turn, % of chains"] = round(100 * sum(ideal) / len(ideal))
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--forge-res", default="run/res")
    a = ap.parse_args()
    random.seed(1)
    db.update(carddb.load(a.forge_res))
    groups = collections.defaultdict(list)
    for d in a.dirs:
        paths = sorted(glob.glob(os.path.join(d, "game_*.log")))
        seen = " ".join(m for p in paths for m in re.findall(r"^SEEN\tA\t(.+)\t", open(p, encoding="utf-8").read(), re.M))
        kind = "hammer" if HAMMER in seen else "madcap" if MADCAP in seen else "spark"
        groups[kind].append((d, paths))
    spark = {QUINT: (5, "RW"), CARNOSAUR: (6, "RR")}
    audits = {"hammer": audit_hammer, "spark": lambda p: audit_quintorius(p, spark),
              "madcap": lambda p: audit_quintorius(p, {MADCAP: (4, "R"), DISCOVERY: (5, "GG"), **spark})}
    for kind, runs in groups.items():
        for name, paths in [(os.path.basename(os.path.normpath(d)), p) for d, p in runs] + [(f"all {kind}", sum((p for _, p in runs), []))]:
            print(f"\n## {name}")
            for k, v in audits[kind](paths).items():
                print(f"{v:5d}  {k}")


if __name__ == "__main__":
    main()
