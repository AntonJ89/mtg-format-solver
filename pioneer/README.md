# Pioneer combo test (2026-12-28)

Can Forge's AI play AJ's combo decks well enough for Pioneer win rates to mean anything? A small test, separate from the Standard setup.

**Answer: not yet. It knows the pieces but misplays them.** It cast Quintorius on 25% of the turns it could, and finished
the kill in 16 of 101 chains where good play would have won about half. It took the Colossus Hammer attack on 26 of 62 turns.
The mistakes are few and specific, so they look fixable.

## Decks
All cards in all six decks exist in Forge (commit in `patches/FORGE_COMMIT`), sideboards included.

| File (`decks/`) | Source |
|---|---|
| `aj_boros_hammer` | AJ's own list from the Arena log; some land names and Super-Soldier Serum are best fits (see `real_games/`) |
| `quintorius_classic` | Quintorius + Spark Double, steelleaf51, 25th, MTGO Challenge 16, 2026-12-20 |
| `quintorius_madcap` | Quintorius + Madcap Experiment, taku123, 9th, MTGO Challenge 16, 2026-12-05 |
| `izzet_lessons` | Venom01, 1st, MTGO Challenge 32, 2026-12-10 (about 12% of recent tournament lists) |
| `golgari_midrange` | blastoids, 1st, MTGO Challenge 16, 2026-12-13 (black midrange is about 11%) |
| `mono_red` | deleon91, 2nd, MTGO Challenge 32, 2026-12-15 (red aggro is about 3%, chosen because AJ met it twice) |

The three opponents are the archetypes AJ met in the four logged Arena games. Quintorius is rare on MTGO now: 8 lists of 1,226 since 15 November,
6 of them with Madcap Experiment.

## Results: 60 games per pairing, default AI, best of one
| Win rate against | Izzet Lessons | Golgari | Mono-Red |
|---|---|---|---|
| AJ's Hammer | 78% | 22% | 25% |
| Quintorius, Spark Double | 85% | 40% | 5% |
| Quintorius, Madcap | 68% | 37% | 8% |

These measure Forge's play, not the decks. Each is uncertain by about 9 to 13 points.

| Quintorius, Spark Double (180 games) | |
|---|---|
| Games where Quintorius or Trumpeting Carnosaur was castable | 106 |
| ... and was cast at some point / on the first possible turn | 74 / 34 |
| Turns Quintorius was castable with none in play / cast | 269 / 68 |
| Turns with a Quintorius discover / that won the same turn | 101 / 16 (good play: about 53%) |

| Hammer (180 games) | |
|---|---|
| Games with a turn where Hammer could attack | 44 |
| ... and Hammer attacked at some point | 29 |
| Such turns / attacked / opponent responded / missed | 62 / 26 / 4 / 32 |

Madcap version: Madcap Experiment is cast on 145 of 153 castable turns, so that deck starts on time in 119 of 156 games. Quintorius (30 of 202)
and U.S.S. Discovery (17 of 213) mostly stay in hand. How well its chains were played was not measured.

**Full-strength search doesn't solve it.** 24 games each against Golgari (`MTGSIM_AI_A=max`): it cast Quintorius on 19 of 46 castable turns
(default AI in that pairing: 26 of 100) but won on 3 of 24 chains (default 7 of 47), and made the Hammer attack on 2 of 9 turns. It does cast Adanto Vanguard.

## The mistakes (default AI)
1. **Quintorius waits in hand.** The AI casts creatures, removal or nothing at all instead. The cause in the code was not traced.
2. **Release to the Wind is aimed at the opponent**, 44 of 44 times during a chain, handing them a free recast. It should exile the
   used Quintorius, which is recast free with fresh loyalty.
3. **Spark Double copies the biggest creature** instead of Quintorius in 35 of 113 copies. `CloneAi` picks the best card on board.
   Some of these copied Carnosaur, which also discovers, so not every one is a mistake.
4. **Hammer before Sigarda's Aid.** With both in hand the AI cast them on one turn 16 times, Hammer first in 9, losing the free attach.
   With Aid in hand rather than in play, it made the attack on 1 of 18 turns.
5. **Adanto Vanguard is never cast**, 0 of 153 seen: its script is marked `AI:RemoveDeck:All`.

`real_games/README.md` adds two more from AJ's own turns: mana spent on Skrelv before the equip, and Kellan always cast as Birthright Boon.

## Limits
- "Could" is judged from hand, board and lands at the start of the turn. For Quintorius, lands fetched by spells are not counted for colours.
  Holding back was sometimes right (blockers, counterspells); the audit does not judge that.
- Good play for Quintorius is a simple model: random library, nobody interferes, only Quintorius, Spark Double and Release count.
- Hammer attacks are recognised by an attacker with 11 or more power.
- Published lists, not AJ's Quintorius deck.

## Reproduce
    mkdir -p runs/p && MTGSIM_STATE=1 MTGSIM_TRACE=runs/p python3 simulate.py pioneer/decks/quintorius_classic.dck pioneer/decks/izzet_lessons.dck -n 60 --seed 7 --out runs/p/results.jsonl
    python3 pioneer/combo_audit.py runs/p

`results/audit.txt` has every count, `results/*.jsonl` the games.
