"""What the AI did in each position: the number of tries, then the plays in order.

usage: python3 summarize.py out.txt [more.txt ...]      (files written by mtgsim.TurnRunner)
"""
import re
import sys
from collections import Counter, defaultdict


def plays(lines):
    """[(position id, 'play + play + ...')] for every try."""
    out = []
    for line in lines:
        line = re.sub(r" \(\d+\)", "", line.rstrip("\n"))
        if line.startswith("=== "):
            out.append((line.split()[1], []))
            continue
        kind, _, text = line.partition("\t")
        if kind == "ERROR" or line.startswith("ERROR"):
            out[-1][1].append(line)
        elif kind == "LAND":
            out[-1][1].append("land " + text.split("played ")[1])
        elif kind == "STACK_ADD" and re.match(r"\w+ (cast|activated) ", text):
            out[-1][1].append(re.sub(r"^(ME|OPP) ", lambda m: "" if m[1] == "ME" else "opp ", text).replace(" targeting", " on"))
        elif kind == "COMBAT":
            out[-1][1].append(text)
        elif line.startswith("END OPP life"):
            out[-1][1].append("opp at " + line.split()[3])
    return [(i, " + ".join(p)) for i, p in out]


def main():
    seen = defaultdict(Counter)
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            for i, p in plays(f):
                seen[i][p] += 1
    for i, c in seen.items():
        print("##", i)
        for p, n in c.most_common():
            print("  ", n, p)


if __name__ == "__main__":
    main()
