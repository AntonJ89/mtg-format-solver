#!/usr/bin/env python3
"""Count kinds of AI misplays by one player in traced games (MTGSIM_TRACE plus MTGSIM_STATE=1).

usage: misplays.py [--player A] [--cards <forge res>/cardsfolder] game_*.log ...

Each check compares what the AI did with something plainly better that the STATE lines show was open to it.
Checks look at power, toughness, tapped creatures, flying and reach only, so read a few flagged logs before
trusting a count (-v lists them).

  died_with_blockers   lost to combat damage while an untapped creature that could have blocked stayed out of
                       combat, and chump blocks would have kept the player alive that turn
  raced_and_died       lost to combat damage right after attacking; the attackers, had they stayed home as chump
                       blockers, would have kept the player alive that turn
  declined_good_block  an untapped creature could have killed an attacker and lived, or blocked it and lived, and did neither
  dumped_hand          discarded 3 or more cards on its own turn
  idle_clue            the opponent's turn ended with 2+ untapped lands and a Clue (seen at the opponent's end step)
  unspent_mana         own turn ended with a creature in hand that the untapped lands could pay for (colours ignored)
"""
import argparse, collections, functools, os, re


def creatures(s):
    out = []
    for c in filter(None, s.split(";")):
        m = re.match(r"(.*)#(\d+) (-?\d+)/(-?\d+)(.*)$", c)
        out.append(dict(name=m[1], id=m[2], p=int(m[3]), t=int(m[4]), tapped=" T" in m[5], sick=" S" in m[5]))
    return out


class Cards:
    def __init__(self, folder):
        self.folder = folder

    @functools.lru_cache(None)
    def text(self, name):
        slug = re.sub(r"[^a-z0-9]+", "_", re.sub(r"[',.!]", "", name.lower())).strip("_")
        path = os.path.join(self.folder, slug[:1], slug + ".txt")
        return open(path, encoding="utf-8").read().split("ALTERNATE")[0] if os.path.exists(path) else ""

    def flying(self, name):
        return "K:Flying" in self.text(name)

    def reach(self, name):
        return "K:Reach" in self.text(name) or self.flying(name)

    def creature_cost(self, name):
        t = self.text(name)
        m = re.search(r"^ManaCost:(.*)$", t, re.M)
        if not m or not re.search(r"^Types:.*Creature", t, re.M):
            return None
        return sum(int(x) if x.isdigit() else 0 if x == "X" else 1 for x in m[1].split())


def parse(path):
    """Turns: list of dict(active, states[(when, player)], events[(type, text)])."""
    turns = []
    for line in open(path, encoding="utf-8"):
        typ, _, msg = line.rstrip("\n").partition("\t")
        if typ == "TURN":
            turns.append(dict(active=re.search(r"\((.*)\)", msg)[1], states={}, events=[]))
        elif msg.startswith("STATE|") and turns:
            _, when, who, life, mana, hand, crs, other = msg.split("|")
            op, lands = map(int, mana.split("/"))
            turns[-1]["states"][when, who] = dict(life=int(life), open=op, lands=lands, creatures=creatures(crs),
                                                  hand=[c for c in hand.split(";") if c], other=other.split(";"))
        elif turns:
            turns[-1]["events"].append((typ, msg))
    return turns


def lethal_after_chumps(attackers, blockers, life, cards):
    """Would the hits still kill after each blocker stops one attacker it can block, biggest first?"""
    free = list(blockers)
    dmg = 0
    for a in sorted(attackers, key=lambda x: -x["p"]):
        can = [b for b in free if not cards.flying(a["name"]) or cards.reach(b["name"])]
        if can:
            free.remove(min(can, key=lambda b: cards.reach(b["name"])))
        else:
            dmg += max(0, a["p"])
    return dmg >= life


def check(turns, me, cards):
    found = []
    last_attack = None
    for n, t in enumerate(turns):
        st, ev = t["states"], t["events"]
        if t["active"] == me:
            if ("attack", me) in st:
                last_attack = [c["id"] for c in st["attack", me]["creatures"]
                               if any(ty == "COMBAT" and f"({c['id']})" in m and f"{me} assigned" in m and "to attack" in m for ty, m in ev)]
            disc = sum(ty == "DISCARD" and m.startswith(me + " discards") for ty, m in ev)
            if disc >= 3:
                found.append((n, "dumped_hand", f"{disc} cards"))
            s = st.get(("end", me))
            if s:
                can = [c for c in s["hand"] if (cards.creature_cost(c) or 99) <= s["open"]]
                if can:
                    found.append((n, "unspent_mana", ", ".join(can)))
            continue
        s = st.get(("end", me))
        if s and s["open"] >= 2 and any(o.startswith("Clue") for o in s["other"]):
            found.append((n, "idle_clue", f"{s['open']} open"))
        opp = t["active"]
        if ("attack", me) not in st:
            continue
        mine, theirs = st["attack", me], st["attack", opp]
        text = " ".join(m for ty, m in ev if ty == "COMBAT")
        att = [c for c in theirs["creatures"] if re.search(rf"assigned [^.]*\({c['id']}\)[^.]* to attack {me}", text)]
        blocks = " ".join(re.findall(rf"{me} assigned (.*?) to block", text))
        free = [c for c in mine["creatures"] if not c["tapped"] and f"({c['id']})" not in blocks]
        unblocked = [a for a in att if re.search(rf"didn't block [^.]*\({a['id']}\)", text)]
        died = any(ty == "GAME_OUTCOME" and f"{me} has lost" in m for ty, m in ev)
        combat_death = died and any(ty == "DAMAGE" and f" combat damage to {me}." in m for ty, m in ev)
        if combat_death and unblocked:
            if free and not lethal_after_chumps(unblocked, free, mine["life"], cards):
                found.append((n, "died_with_blockers", ", ".join(c["name"] for c in free)))
            elif last_attack:
                home = [c for c in mine["creatures"] if c["id"] in last_attack and c["tapped"]]
                if home and not lethal_after_chumps(unblocked, free + home, mine["life"], cards):
                    found.append((n, "raced_and_died", ", ".join(c["name"] for c in home)))
        for a in unblocked:
            good = [b for b in free if b["t"] > a["p"] > 0 and (not cards.flying(a["name"]) or cards.reach(b["name"]))]
            if good:
                found.append((n, "declined_good_block", f"{good[0]['name']} {good[0]['p']}/{good[0]['t']} vs {a['name']} {a['p']}/{a['t']}"))
                break
    return found


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--player", default="A")
    ap.add_argument("--cards", default=os.path.join(here, "run", "res", "cardsfolder"))
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    cards = Cards(a.cards)
    total, games, losses, lost_with = collections.Counter(), collections.Counter(), 0, collections.Counter()
    for path in a.logs:
        turns = parse(path)
        lost = any(ty == "GAME_OUTCOME" and f"{a.player} has lost" in m for t in turns for ty, m in t["events"])
        losses += lost
        seen = set()
        for n, kind, what in check(turns, a.player, cards):
            total[kind] += 1
            seen.add(kind)
            if a.v:
                print(f"{path} turn {n + 1}: {kind}: {what}")
        for k in seen:
            games[k] += 1
            lost_with[k] += lost
    print(f"{len(a.logs)} games, {losses} lost ({losses / len(a.logs):.0%})")
    print(f"{'kind':<22}{'times':>6}{'games':>7}{'lost':>6}  loss rate with / without")
    for k, c in total.most_common():
        w, o = games[k], len(a.logs) - games[k]
        print(f"{k:<22}{c:>6}{w:>7}{lost_with[k]:>6}  {lost_with[k] / w:.0%} / {(losses - lost_with[k]) / o if o else 0:.0%}")


if __name__ == "__main__":
    main()
