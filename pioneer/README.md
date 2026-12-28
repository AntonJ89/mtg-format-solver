# Pioneer combo test (2026-12-28)

Can Forge's AI play AJ's combo decks well enough for Pioneer win rates to mean anything? A small test, separate from the Standard setup.

**Answer: much closer after fixing the mistakes the test found, but not yet a fair measure of the decks.** The AI now casts Quintorius on
118 of 124 turns it could (was 68 of 269) and wins on the spot in 74 of 133 chains (was 16 of 101; a simple model of good play gives about
half). Hammer attacks on 63 of 83 turns it could (was 26 of 62).

## Before and after `patches/forge-pioneer-combos-ai.patch`
Win rate, 60 games per pairing, default AI, best of one:

| | Izzet Lessons | Golgari | Mono-Red | All 180 |
|---|---|---|---|---|
| AJ's Hammer | 78% → 82% | 22% → 47% | 25% → 43% | 75 → 103 wins |
| Quintorius, Spark Double | 85% → 92% | 40% → 67% | 5% → 28% | 78 → 112 wins |
| Quintorius, Madcap | 68% → 67% | 37% → 48% | 8% → 13% | 68 → 77 wins (could be chance) |

Each cell is uncertain by about 7 to 13 points. The shuffles differ between the two runs, so compare them as separate samples.

| Mistake | Before | After |
|---|---|---|
| Quintorius (Spark version) cast when castable | 68 of 269 turns | 118 of 124 |
| Combo started on the first possible turn, Spark version | 34 of 106 games | 104 of 107 |
| Release to the Wind on something other than Quintorius | 44 of 44 | 0 of 119 |
| Spark Double copying something else during a chain | 35 of 113 | 10 of 236 |
| Hammer cast before Sigarda's Aid, both cast in one turn | 9 of 16 | 0 of 17 |
| Hammer attack possible but missed (opponent didn't respond) | 32 of 62 turns | 12 of 83 |
| Adanto Vanguard cast, of those seen | 0 of 153 | 121 of 167 |

**AJ's real winning turns** (`real_games/`): the AI now finds two of three, was none. It casts Cloud and then Hammer (game 2, turn 6), and equips
Hammer to Fervent Champion for 5 before spending mana on Skrelv (game 4, turn 9). It still puts Leyline Axe on Kíli, not Vanguard (game 3, turn 11).

**Standard is unaffected.** All 55 Standard pairings, 6 games each, with and without the patch: 326 of 330 games are identical. The other four
are in one pairing (Mono-Green Landfall against Azorius Countersculpt), whose games also vary from run to run without the patch.

### What was wrong
- The AI casts its biggest creature first and leaves other permanents for after combat, so Quintorius waited. It also paid {3} for the
  companion (Keruga) first thing in the turn, before casting its hand.
- Clones copied the best body, and Release to the Wind only ever looked at the opponent's cards.
- It spent mana on small creatures before an equip, and did not look for the target that makes the equip cheaper.
- Vanguard's script told the AI never to cast it.

### What is left
- 12 missed Hammer turns, and Leyline Axe on the wrong creature.
- The Madcap version still holds U.S.S. Discovery (cast on 60 of 110 turns) and Trumpeting Carnosaur (30 of 49).
- Only the default AI was measured again, not the full-strength search.
- The opponents' play was not checked, and these are still Forge's win rates, not real ones.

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

## The first run, before the fixes: 60 games per pairing, default AI, best of one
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

## The mistakes it showed (default AI, before the fixes)
1. **Quintorius waits in hand.** The AI casts creatures, removal or nothing at all instead.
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

`results/audit.txt` has every count, `results/*.jsonl` the games; `results/after_fixes/` the same with the patch (played with `-w 1`).
