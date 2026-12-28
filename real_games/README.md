# Forge against AJ's real games (2026-12-28)

AJ's Arena log held four complete games, all best-of-one Explorer ranked on 26 December 2026, all with AJ's own Hammer deck
(three wins, one loss). There were no Standard games and no Quintorius games. We loaded the exact positions into Forge and let its AI play them.

**Answer: Forge can be put in the same spots, and it missed all three turns on which AJ's equipment won the game. It often attacks as
real players do; where it differed from AJ's opponents, it attacked with more. Four games are far too few to explain why creature decks win too much.**

**Update:** with `patches/forge-pioneer-combos-ai.patch` the default AI finds two of those three turns (games 2 and 4). The tables below are from
before it. See `pioneer/README.md`.

## AJ's own turns (21), a combo deck, so not general habits
| | Default AI | Full-strength search |
|---|---|---|
| Attacked with the same creatures as AJ (or, like AJ, with none) | 11 of 21 | 11 of 21 |
| Found the winning equipment turn | 0 of 3 | 0 of 3 |

One of the ten default differences (game 2, turn 6) can't be judged: the opponent conceded before combat. In six AJ attacked with more,
in three Forge did.

| Winning turn | AJ | Default AI | Full strength |
|---|---|---|---|
| Game 2, turn 6 | Cloud, then Colossus Hammer with Sigarda's Aid out; opponent conceded | Birthright Boon, attacks for 3; Cloud stays in hand | Cloud, attacks for 3, no Hammer attached |
| Game 3, turn 11 | Leyline Axe onto the lifelinking Adanto Vanguard; opponent conceded to the attack | Axe onto Kíli, opponent left at 2 | Axe onto Kíli, opponent left at 4 |
| Game 4, turn 9 | equips Hammer to Fervent Champion for 5 of 5 mana, attacks for 12 against 11 life | spends 1 on Skrelv, attacks for 1 | the same |

Why, from the variants (`variants.txt`):
- **Default AI:** it does find the winning Hammer equip in game 4 when Skrelv is taken away. With Skrelv there it spends one mana on it
  first and can no longer pay. The fault is the order of plays, not the combo itself.
- **Full strength:** it never equipped anything to Fervent Champion at the discounted cost, though the same Hammer went onto Vanguard with
  eight lands. It seems to miss discounts that depend on the target. The code was not traced.
- **Kellan:** the default AI cast the sorcery half (Birthright Boon) on all seven turns it could, and never the creature.
- **Adanto Vanguard:** the default AI never paid 4 life to save it, and lost it to a Swiftspear block. Full strength did pay.

## The opponents, the better guide to ordinary combat
| Decision | Positions | Forge did the same |
|---|---|---|
| Which creatures attack | 13 | 11 |
| Whether to block AJ's attack | 4 | 2 (no real opponent blocked; default AI blocked 7 of 10 times in one spot, always in another) |
| AJ's own blocks | 3 | 3 |

In both attack differences Forge sent more creatures than the real player: a Swiftspear into an untapped Vanguard (game 3, turn 4), and
Nemesis and Swiftspear alongside Steam-Kin (game 3, turn 8). That fits the idea that the AI attacks too freely, but two spots, both by the
same opponent, prove nothing. In both blocking differences it traded with Vanguard, which AJ could have saved by paying 4 life.

## What four games can't show
- How often real players attack, block or hold mana in general: one deck, four opponents, one evening.
- Holding mana: the opponents' hands were hidden, so an untapped land can't be told apart from having nothing to cast.
- Which choice was better. This compares choices; it did not play the games out.
- Anything about Standard.

## How it was done
- Opponents' hands are filled with basic lands, so in Forge nobody can be surprised by a trick. Spells the opponents cast in response are left out.
- Each turn starts at the first main phase with AJ's real hand and board; the library is shuffled again for every try. Main positions got 10
  tries with the default AI and 4 at full strength (2 for three late additions and the variants). Results rarely varied.
- The Den of the Bugbear attack is stood in for by a 3/2 and a 1/1 in the block position.
- The log gives card numbers. Names were found by matching cost, type, size and abilities to Forge's cards. Two large messages were cut
  by Arena, so Cloud being cast on game 2, turn 6 is inferred from the Hammer search and the lands used.
- No raw log, account detail or player name is stored here.

    python3 positions.py                 # writes positions.txt
    cd ../run
    java -cp ../runner/classes:../forge.jar mtgsim.TurnRunner ../real_games/positions.txt 10 out.txt [max]
    python3 ../real_games/summarize.py out.txt

`positions.py` lists every position; `results_default.txt` and `results_max.txt` list what Forge did in each.
