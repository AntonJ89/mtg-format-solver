"""The positions from AJ's four Explorer games of 2026-12-26, written as Forge game states (positions.txt).

usage: python3 positions.py            writes positions.txt, next to this file

Three kinds, told apart by the id (g<game>t<turn>, turns count both players'):
  g1t02        AJ's own turn, from the first main phase, with AJ's real hand
  g3t08-block  AJ is attacked and may block
  g1t05-opp    the opponent's turn from just before combat, with nothing left to cast (p0 is then the opponent)
  g3t05-oppblock  AJ attacked as in the real game and the opponent may block (p0 is again the opponent)
The opponents' hands were hidden, so they are filled with basic lands: neither side sees a trick coming or can use one.
"""
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
DECK = Counter({
    "Adanto Vanguard": 4, "Fervent Champion": 4, "Kíli the Resourceful": 4, "Cloud, Midgar Mercenary": 4, "Skrelv, Defector Mite": 3,
    "Kellan, the Fae-Blooded": 2, "Colossus Hammer": 4, "Leyline Axe": 3, "Dragonfire Blade": 2, "Shadowspear": 1, "Sigarda's Aid": 4,
    "Sheltered by Ghosts": 2, "Super-Soldier Serum": 1, "Battlefield Forge": 4, "Sacred Foundry": 4, "Inspiring Vantage": 4,
    "Sunbillow Verge": 4, "Plains": 3, "The Lonely Mountain": 2, "Eiganjo, Seat of the Empire": 1})
SHORT = {
    "Van": "Adanto Vanguard", "Champ": "Fervent Champion", "Kili": "Kíli the Resourceful", "Cloud": "Cloud, Midgar Mercenary",
    "Skrelv": "Skrelv, Defector Mite", "Kellan": "Kellan, the Fae-Blooded", "Hammer": "Colossus Hammer", "Axe": "Leyline Axe",
    "Blade": "Dragonfire Blade", "Spear": "Shadowspear", "Aid": "Sigarda's Aid", "Ghosts": "Sheltered by Ghosts",
    "Forge": "Battlefield Forge", "Foundry": "Sacred Foundry", "Vantage": "Inspiring Vantage", "Verge": "Sunbillow Verge",
    "Lonely": "The Lonely Mountain", "Eiganjo": "Eiganjo, Seat of the Empire",
    "Gran": "Gran-Gran", "Vents": "Steam Vents", "RVerge": "Riverpyre Verge", "Tablet": "Tablet of Discovery", "Thor": "Thor, God of Thunder",
    "Tomb": "Overgrown Tomb", "Marsh": "Blooming Marsh", "Wastes": "Llanowar Wastes", "Tresp": "Graveyard Trespasser",
    "Swift": "Monastery Swiftspear", "Steam": "Runaway Steam-Kin", "Nemesis": "Screaming Nemesis", "Bug": "Den of the Bugbear",
    "Embereth": "Castle Embereth", "Soul": "Soul-Scar Mage", "Lava": "Ghitu Lavarunner",
    # stand-ins with the same size: the animated Den of the Bugbear (3/2) and its Goblin token (1/1)
    "Bug32": "Goblin Roughrider", "Token": "Mons's Goblin Raiders"}


def zone(text):
    """'Champ:T:a, Axe>a' -> Forge card list. :T tapped, :S summoning sick, :A attacking, :+1 a +1/+1 counter, >x attached to x."""
    out, ids = [], {}
    for item in filter(None, (t.strip() for t in text.split(","))):
        item, _, to = item.partition(">")
        name, *flags = item.split(":")
        card = [SHORT.get(name, name)]
        for f in flags:
            if f in ("T", "S", "A"):
                card.append({"T": "Tapped", "S": "SummonSick", "A": "Attacking"}[f])
            elif f == "+1":
                card.append("Counters:P1P1=1")
            elif f == "adv":
                card.append("OnAdventure")
            else:
                ids[f] = 1000 + sum(map(ord, f)) + len(f) * 7
                card.append(f"Id:{ids[f]}")
        if to:
            card.append(f"AttachedTo:{ids[to]}")
        out.append("|".join(card))
    return out


def state(turn, active, phase, me, opp):
    lines = [f"turn={turn}", f"activeplayer=p{active}", f"activephase={phase}"]
    for i, p in enumerate((me, opp)):
        hand = p.get("hand", 0)
        cards = ["Mountain"] * hand if isinstance(hand, int) else zone(hand)
        board = zone(p["board"])
        library = ["Mountain"] * 30
        if not isinstance(hand, int):
            used = Counter(c.split("|")[0] for c in cards + board + zone(p.get("exile", "") + "," + p.get("gone", "")))
            library = list((DECK - used).elements())
        lines += [f"p{i}life={p['life']}", f"p{i}landsplayed={p.get('landsplayed', 0)}", f"p{i}hand={';'.join(cards)}",
                  f"p{i}battlefield={';'.join(board)}", f"p{i}exile={';'.join(zone(p.get('exile', '')))}", f"p{i}library={';'.join(library)}"]
    return "\n".join(lines)


def p(life, hand, board, **kw):
    return dict(life=life, hand=hand, board=board, **kw)


TURNS = [  # id, turn, AJ, opponent
    ("g1t02", 2, p(20, "Aid,Plains,Spear,Champ,Kili,Champ,Foundry", "Axe"), p(18, 5, "Vents:T,Gran")),
    ("g1t04", 4, p(17, "Forge,Aid,Plains,Spear,Champ,Kili", "Foundry,Champ:a,Axe>a"), p(14, 5, "Vents,RVerge,Gran:T")),
    ("g1t06", 6, p(19, "Kellan,Aid,Plains,Kili", "Foundry,Forge,Champ:a,Axe>a,Spear>a", gone="Champ"), p(11, 5, "Vents,RVerge,Gran:T")),
    ("g1t08", 8, p(19, "Champ,Kellan", "Foundry,Forge,Plains,Aid,Kili:a,Axe>a,Spear", gone="Champ,Champ"), p(11, 4, "Vents,RVerge,Island,Gran")),
    ("g1t10", 10, p(18, "Aid,Kellan", "Foundry,Forge,Plains,Aid,Axe,Spear", gone="Champ,Champ,Champ,Kili"),
     p(11, 6, "Vents:T,RVerge:T,Island:T,RVerge:T,Gran:T")),
    ("g1t12", 12, p(17, "Kellan,Blade", "Foundry,Forge,Plains,Aid,Aid,Axe,Spear", exile="Kellan:adv", gone="Champ,Champ,Champ,Kili"),
     p(9, 6, "Vents:T,RVerge:T,Island:T,RVerge:T,Vents,Gran:T,Tablet,Tablet")),
    ("g1t14", 14, p(16, "Van,Kellan,Blade", "Foundry,Forge,Plains,Aid,Aid,Axe,Spear", gone="Kellan,Champ,Champ,Champ,Kili"),
     p(9, 4, "Vents:T,RVerge:T,Island:T,RVerge:T,Vents:T,Island,Gran:T,Tablet,Tablet,Thor")),
    ("g2t02", 2, p(20, "Champ,Forge,Blade,Foundry,Cloud,Aid,Ghosts", "", gone="Kili"), p(18, 5, "Marsh:T")),
    ("g2t04", 4, p(18, "Kellan,Champ,Forge,Blade,Cloud,Ghosts", "Foundry,Aid", gone="Kili"), p(18, 5, "Marsh,Tomb:T")),
    ("g2t06", 6, p(17, "Verge,Kellan,Cloud,Ghosts", "Foundry,Forge,Aid,Champ:a,Blade>a", gone="Kili"), p(16, 4, "Marsh:T,Tomb:T,Wastes:T,Tresp")),
    ("g3t01", 1, p(20, "Ghosts,Van,Aid,Champ,Vantage,Foundry,Lonely", ""), p(20, 6, "")),
    ("g3t03", 3, p(19, "Aid,Ghosts,Van,Aid,Foundry,Lonely", "Vantage,Champ"), p(19, 5, "Bug:T,Swift:T")),
    ("g3t05", 5, p(17, "Forge,Aid,Ghosts,Aid,Lonely", "Vantage,Foundry,Van,Champ"), p(18, 4, "Bug:T,Mountain:T,Steam,Swift")),
    ("g3t07", 7, p(17, "Kili,Aid,Lonely", "Vantage,Foundry,Forge,Aid,Van", gone="Champ,Ghosts"),
     p(13, 3, "Bug:T,Mountain:T,Embereth:T,Steam,Swift:T")),
    ("g3t09", 9, p(15, "Ghosts", "Vantage,Foundry,Forge,Lonely,Aid,Aid,Kili,Van", gone="Champ,Ghosts"),
     p(10, 2, "Bug:T,Mountain:T,Embereth:T,Mountain,Steam:T:+1,Swift,Nemesis")),
    ("g3t11", 11, p(14, "Axe", "Vantage,Foundry,Forge,Lonely,Aid,Aid,Kili,Van:a,Ghosts>a", gone="Champ,Ghosts"),
     p(6, 2, "Bug:T,Mountain:T,Embereth:T,Mountain:T,Mountain:T,Steam:T:+1,Swift")),
    ("g4t01", 1, p(20, "Skrelv,Hammer,Vantage,Eiganjo,Skrelv,Van,Vantage", ""), p(20, 7, "")),
    ("g4t03", 3, p(20, "Champ,Hammer,Vantage,Eiganjo,Skrelv,Van", "Vantage,Skrelv"), p(20, 6, "Mountain:T,Soul")),
    ("g4t05", 5, p(19, "Foundry,Champ,Hammer,Eiganjo,Skrelv", "Vantage,Vantage,Van,Skrelv"), p(20, 5, "Mountain:T,Mountain:T,Soul:T")),
    ("g4t07", 7, p(17, "Forge,Hammer,Eiganjo,Skrelv", "Vantage,Vantage,Foundry,Champ,Van", gone="Skrelv"),
     p(15, 6, "Mountain:T,Mountain:T,Mountain:T,Soul:T")),
    ("g4t09", 9, p(8, "Aid,Eiganjo", "Vantage,Vantage,Foundry,Forge,Hammer,Skrelv,Champ", gone="Skrelv,Van"),
     p(11, 5, "Mountain:T,Mountain:T,Mountain:T,Mountain:T,Soul:T,Lava:T")),
]
BLOCKS = [  # AJ is attacked; the opponent is p1 and active
    ("g3t08-block", 8, p(17, "", "Vantage:T,Foundry:T,Forge:T,Lonely:T,Aid,Aid,Kili,Van:T"),
     p(10, 2, "Bug:T,Mountain:T,Embereth:T,Mountain,Steam:T:A:+1,Swift,Nemesis")),
    ("g3t10-block", 10, p(19, "", "Vantage:T,Foundry:T,Forge,Lonely,Aid,Aid,Kili,Van:a:T,Ghosts>a"),
     p(6, 2, "Mountain:T,Embereth:T,Mountain:T,Mountain:T,Steam:T:A:+1,Swift,Bug32:T:A,Token:T:A")),
    ("g4t04-block", 4, p(20, "Champ,Hammer,Eiganjo,Skrelv", "Vantage:T,Vantage:T,Van,Skrelv"), p(20, 6, "Mountain,Mountain,Soul:T:A")),
]
OPP_ATTACKS = [  # p0 is the opponent, at the start of its combat; p1 is AJ
    ("g1t03-opp", 3, p(14, 5, "Vents,RVerge,Gran"), p(18, 5, "Foundry:T,Champ:a:T,Axe>a")),
    ("g1t05-opp", 5, p(11, 5, "Vents,RVerge,Gran"), p(20, 3, "Foundry:T,Forge:T,Champ:a:T,Axe>a,Spear>a")),
    ("g1t07-opp", 7, p(11, 4, "Vents,RVerge,Island,Gran"), p(19, 1, "Foundry:T,Forge:T,Plains:T,Aid,Kili:a,Axe>a,Spear")),
    ("g1t11-opp", 11, p(9, 6, "Vents:T,RVerge:T,Island:T,RVerge:T,Vents,Gran,Tablet,Tablet"), p(18, 1, "Foundry:T,Forge:T,Plains:T,Aid,Aid,Axe,Spear")),
    ("g1t13-opp", 13, p(9, 4, "Vents:T,RVerge:T,Island:T,RVerge:T,Vents:T,Island,Gran,Tablet,Tablet,Thor:S"),
     p(17, 2, "Foundry:T,Forge:T,Plains:T,Aid,Aid,Axe,Spear")),
    ("g3t02-opp", 2, p(19, 5, "Bug:T,Swift"), p(20, 5, "Vantage:T,Champ:T")),
    ("g3t04-opp", 4, p(18, 4, "Bug:T,Mountain:T,Swift,Steam:S"), p(17, 4, "Vantage:T,Foundry:T,Champ:T,Van")),
    ("g3t06-opp", 6, p(13, 3, "Bug:T,Mountain:T,Embereth:T,Swift,Steam:S"), p(19, 2, "Vantage:T,Foundry:T,Forge:T,Aid,Van:T")),
    ("g3t08-opp", 8, p(10, 2, "Bug:T,Mountain:T,Embereth:T,Mountain,Steam:+1,Swift,Nemesis"),
     p(17, 0, "Vantage:T,Foundry:T,Forge:T,Lonely:T,Aid,Aid,Kili,Van:T")),
    ("g3t10-opp", 10, p(6, 2, "Bug,Mountain,Embereth,Mountain,Mountain,Steam:+1,Swift"),
     p(19, 0, "Vantage:T,Foundry:T,Forge,Lonely,Aid,Aid,Kili,Van:a:T,Ghosts>a")),
    ("g4t04-opp", 4, p(20, 6, "Mountain,Mountain,Soul"), p(20, 4, "Vantage:T,Vantage:T,Van,Skrelv")),
    ("g4t06-opp", 6, p(15, 6, "Mountain:T,Mountain:T,Mountain,Soul"), p(19, 3, "Vantage:T,Vantage:T,Foundry,Champ:T,Van:T,Skrelv:T")),
    ("g4t08-opp", 8, p(11, 5, "Mountain:T,Mountain:T,Mountain:T,Mountain:T,Soul,Lava"),
     p(13, 1, "Vantage:T,Vantage:T,Foundry,Forge,Hammer,Skrelv:S,Champ:T")),
]
OPP_BLOCKS = [  # p0 is the opponent, attacked by AJ
    ("g1t02-oppblock", 2, p(18, 5, "Vents:T,Gran"), p(18, 5, "Foundry:T,Champ:a:T:A,Axe>a")),
    ("g3t05-oppblock", 5, p(18, 4, "Bug:T,Mountain:T,Swift"), p(17, 2, "Vantage:T,Foundry:T,Forge:T,Aid,Champ:a:T:A,Ghosts>a,Van:T:A")),
    ("g3t07-oppblock", 7, p(13, 3, "Bug:T,Mountain:T,Embereth:T,Steam,Swift:T"),
     p(17, 0, "Vantage:T,Foundry:T,Forge:T,Lonely:T,Aid,Aid,Kili:S,Van:T:A")),
    ("g3t09-oppblock", 9, p(10, 2, "Bug:T,Mountain:T,Embereth:T,Mountain,Steam:T:+1,Swift"),
     p(15, 0, "Vantage:T,Foundry:T,Forge,Lonely,Aid,Aid,Kili,Van:a:T:A,Ghosts>a")),
]


def main():
    out = []
    for i, t, me, opp in TURNS:
        out.append(f"=== {i}\n" + state(t, 0, "MAIN1", me, opp))
    for i, t, me, opp in BLOCKS + OPP_BLOCKS:
        out.append(f"=== {i}\n" + state(t, 1, "COMBAT_DECLARE_ATTACKERS", me, opp))
    for i, t, me, opp in OPP_ATTACKS:
        out.append(f"=== {i}\n" + state(t, 0, "MAIN1", dict(me, landsplayed=1), opp))
    (HERE / "positions.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
