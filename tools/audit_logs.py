#!/usr/bin/env python3
"""Count AI behaviours of interest in game logs written with MTGSIM_TRACE=<dir>.

usage: audit_logs.py <trace_dir> [<trace_dir> ...]
Player A = first deck (Azorius Momo), B = second deck (Mono-Green Landfall) in the test matchup.
"""
import collections, glob, os, re, sys

FETCHES = ("Elven Passage", "Fabled Passage", "Escape Tunnel")
LANDFALL_PAYOFFS = ("Mightform Harmonizer", "Sazh's Chocobo", "Mossborn Hydra", "Earthbender Ascension",
                    "Icetill Explorer", "Sapling Nursery")


def card(s):
    return re.sub(r" \(\d+\)", "", s).strip()


def count_harmonizer(targets, attackers, st):
    for tgt, _ in targets:
        st["harm_trig_precombat"] += 1
        st["harm_trig_precombat_target_attacked"] += tgt in attackers


def audit(path, st):
    turn, active, turn_of = 0, None, {}
    bf = {"A": collections.Counter(), "B": collections.Counter()}  # rough: creatures/enchantments cast & alive
    played_this_turn = {}
    attackers_this_turn = set()
    harm_targets = []
    precombat = False
    paid = []  # lands and creatures tapped for mana since the last phase change
    st["games"] += 1
    for line in open(path, encoding="utf-8", errors="replace"):
        typ, _, msg = line.rstrip("\n").partition("\t")
        if typ == "TURN":
            m = re.match(r"Turn (\d+) \((\w+)\)", msg)
            if m:
                count_harmonizer(harm_targets, attackers_this_turn, st)  # those of the previous turn
                harm_targets, attackers_this_turn = [], set()
                turn, active = int(m.group(1)), m.group(2)
                turn_of.setdefault(active, 0)
                turn_of[active] += 1
            continue
        if typ == "MANA":
            paid.append(msg.split(" - ", 1)[0])
        if typ == "STACK_RESOLVE" and msg.startswith("Defend the Rider"):
            st["defend_token" if "Create a 1/1" in msg else "defend_protects"] += 1
            continue
        if typ == "PHASE":
            paid = []
            precombat = msg.endswith("Main phase, precombat") or msg.endswith("Upkeep step") or msg.endswith("Draw step")
            continue
        if typ == "MULLIGAN":
            m = re.match(r"(\w) has kept a hand of (\d+)", msg)
            if m:
                st[f"keep_{m.group(1)}_{m.group(2)}"] += 1
            continue
        m = re.match(r"(\w) cast (.+?)( targeting.*)?$", msg)
        if typ == "STACK_ADD" and m:
            st[f"cast_{m.group(1)}:{card(m.group(2))}"] += 1
            continue
        m = re.match(r"(\w) played (.+)$", msg)
        if typ == "LAND" and m:
            st[f"land_{m.group(1)}:{card(m.group(2))}"] += 1
            played_this_turn[card(m.group(2))] = turn
            continue
        m = re.match(r"B activated (Elven Passage|Fabled Passage|Escape Tunnel)", msg)
        if typ == "STACK_ADD" and m:
            st["fetch_cracks"] += 1
            st[f"fetch_crack_own_turn"] += active == "B"
            st[f"fetch_crack_turn_{min(turn_of.get('B', 0), 5)}"] += 1
            continue
        m = re.match(r"B activated Ba Sing Se targeting \[(.+)\]", msg)
        if typ == "STACK_ADD" and m:
            st["basingse_earthbend"] += 1
            st["basingse_target_tapped_for_cost"] += m.group(1) in paid[-5:]
            if card(m.group(1)) == "Ba Sing Se":
                st["basingse_targets_self"] += 1
            continue
        m = re.match(r"B triggered Mightform Harmonizer targeting \[(.+)\]", msg)
        if typ == "STACK_ADD" and m:
            if active == "B" and precombat:
                harm_targets.append((card(m.group(1)), turn))
            else:
                st["harm_trig_not_precombat"] += 1
                st["harm_trig_opponents_turn"] += active != "B"
            continue
        if typ == "COMBAT" and "assigned" in msg and "to attack" in msg:
            who = msg.split()[0]
            names = msg.split(" assigned ", 1)[1].rsplit(" to attack", 1)[0]
            for n in re.split(r", | and ", names):
                attackers_this_turn.add(card(n))
                if who == "B" and card(n) in ("Forest", "Ba Sing Se", "Elven Passage", "Fabled Passage",
                                              "Escape Tunnel", "Sapling Nursery", "Demolition Field"):
                    st["B_land_creature_attacks"] += 1
            continue
        if typ == "MANA" and "Springleaf Drum" in msg:
            st["drum_mana"] += 1
    count_harmonizer(harm_targets, attackers_this_turn, st)  # the last turn of the game, often the lethal one


def main():
    st = collections.Counter()
    for d in sys.argv[1:]:
        for p in sorted(glob.glob(os.path.join(d, "game_*.log"))):
            audit(p, st)
    g = st["games"]
    print(f"games: {g}")
    for k in sorted(st):
        if k != "games":
            print(f"{k:<45} {st[k]:>6}  ({st[k] / g:.2f}/game)")


if __name__ == "__main__":
    main()
