"""Minimal card database built from Forge's card scripts (forge-gui/res/cardsfolder/**/*.txt).

Gives each card's colors, types and whether it is a land, and lets us check that every card in a
decklist exists in Forge under the same name. Only the front face of multi-face cards is used for
colors and types, which matches how MTGO names double-faced cards.
"""
import glob, os, re

COLOR_LETTERS = "WUBRG"
FACES = {}  # back-face / adventure / split-half name -> front-face name, filled by load()


class Card:
    __slots__ = ("name", "colors", "types", "path", "ai_flags", "text")

    def __init__(self, name, colors, types, path, ai_flags, text):
        self.name, self.colors, self.types, self.path, self.ai_flags, self.text = name, colors, types, path, ai_flags, text

    @property
    def is_land(self):
        return "Land" in self.types.split()


def _colors_from_cost(cost):
    if not cost or cost == "no cost":
        return set()
    return {c for c in COLOR_LETTERS if c in cost.upper().replace("X", "")}


_NAME_COLORS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}


def load(res_dir):
    """res_dir: Forge's forge-gui/res directory (or the run/res symlink)."""
    db = {}
    for p in glob.glob(os.path.join(res_dir, "cardsfolder", "**", "*.txt"), recursive=True):
        try:
            text = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        front = text.split("\nALTERNATE")[0]
        name = re.search(r"^Name:(.+)$", front, re.M)
        if not name:
            continue
        name = name.group(1).strip()
        cost = re.search(r"^ManaCost:(.+)$", front, re.M)
        types = re.search(r"^Types:(.+)$", front, re.M)
        colors = _colors_from_cost(cost.group(1) if cost else "")
        override = re.search(r"^Color:(.+)$", front, re.M)
        if override:
            colors = {_NAME_COLORS[w.strip().lower()] for w in override.group(1).split(",") if w.strip().lower() in _NAME_COLORS}
        flags = re.findall(r"^AI:RemoveDeck:(\w+)", text, re.M)
        db[name] = Card(name, frozenset(colors), types.group(1).strip() if types else "", p, flags, text)
        # Split / adventure / MDFC cards: also index "A // B" and the MTGO "A/B" spelling under the front name.
        alt = re.search(r"\nALTERNATE\s*\n+Name:(.+)", text)
        if alt:
            FACES[alt.group(1).strip()] = name
            for spell in (f"{name} // {alt.group(1).strip()}", f"{name}/{alt.group(1).strip()}"):
                db.setdefault(spell, db[name])
        # Cards MTGO sells under another name (the Spider-Man set is "Through the Omenpaths" there)
        for other in re.findall(r"^Variant:\w+:FlavorName:(.+)$", text, re.M):
            db.setdefault(other.strip(), db[name])
    return db


def lookup(db, name):
    if name in db:
        return db[name]
    for variant in (name.replace(" / ", " // "), name.split(" // ")[0], name.split("/")[0].strip()):
        if variant in db:
            return db[variant]
    return None


GUILDS = {
    "W": "Mono-White", "U": "Mono-Blue", "B": "Mono-Black", "R": "Mono-Red", "G": "Mono-Green",
    "WU": "Azorius", "UB": "Dimir", "BR": "Rakdos", "RG": "Gruul", "WG": "Selesnya",
    "WB": "Orzhov", "UR": "Izzet", "BG": "Golgari", "WR": "Boros", "UG": "Simic",
    "WUB": "Esper", "UBR": "Grixis", "BRG": "Jund", "WRG": "Naya", "WUG": "Bant",
    "WBG": "Abzan", "WUR": "Jeskai", "UBG": "Sultai", "WBR": "Mardu", "URG": "Temur",
    "": "Colorless",
}


def color_name(colors):
    key = "".join(c for c in COLOR_LETTERS if c in colors)
    return GUILDS.get(key, f"{len(key)}c")
