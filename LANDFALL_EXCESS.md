# Why Mono-Green Landfall wins too much in the simulator

Landfall wins 82% to 85% of its simulated matches against about 54% in real ones. This is what was checked on 2026-12-26.

## Short version

- **Landfall itself looks right.** Its list is typical, its card scripts match the printed text, and the game logs show no
  illegal play.
- **Its opponents are the problem, and not only Landfall's.** All five creature decks beat the six slower decks far more often than
  real players do.
- **One clear bug came out of it: opening hands.** Izzet Spellementals threw back every hand with exactly two lands. Fixed.
- **Removal was aimed and timed badly against Landfall.** Fixed, but it made no measurable difference to the win rate.

## What was ruled out

| Suspect | Check | Result |
|---|---|---|
| Untypical list | gauntlet list against 119 real Landfall lists, 2026-11-19 to 12-26 | every main-deck card is within one copy of the average |
| A card that works too well | scripts of its cards (all but Llanowar Elves) read against the Oracle text in the same file; Earthbend and counter-doubling code read | no difference found |
| Extra land drops | lands played in every Landfall turn of 400 logged games, against 1 + the Icetill Explorers cast | never too many |
| Opponents not casting removal | casts out of copies seen, 400 games | Erode, Get Lost, Bitter Triumph and Requiting Hex: about 90% or more. Inevitable Defeat only 23 of 58, not explained |

## It is the matchup type, not the deck

Creature decks are Landfall, Mono-Red, Selesnya, Lifegain and Momo. Simulated game win rates are from `results/control_cards/combined_11deck.jsonl`
(converted to matches in brackets); real records are from `calibration/MATCHUPS.md`.

| Deck | Simulated against the slower decks | Real matches | Simulated against creature decks | Real matches |
|---|---|---|---|---|
| Mono-Green Landfall | 80% (89%) | 36-26, 58% | 68% (75%) | 22-16, 58% |
| Mono-Red Aggro | 72% (81%) | 9-15, 38% | 46% (44%) | 10-11, 48% |
| Lifegain | 72% (80%) | 13-23, 36% | 49% (48%) | 16-13, 55% |
| Selesnya Ouroboroid | 70% (79%) | 14-17, 45% | 44% (41%) | 12-12, 50% |
| Azorius Momo | 70% (79%) | 49-40, 55% | 44% (41%) | 17-25, 40% |

The other four are about right against each other and 24 to 44 points too high against the slower decks. Landfall is 31 points too high
there and also 17 too high against creature decks, which is not explained; 38 real matches leave a wide range.

## What was fixed

Patch: `patches/forge-removal-and-mulligan-ai.patch`, with `StandardMulliganAiTest` and `RemovalVsLandfallAiTest`.

### Opening hands

Keep rates of 400 random 7-card hands on the play (`mtgsim.MulliganProbe`):

| Deck | Cause | Fix | Two-land hands | All hands |
|---|---|---|---|---|
| Izzet Spellementals | rated a control deck that needs four lands by turn 5, with 22 lands | a control deck with under 40% lands plans on three by turn 4; cheap cantrips count as extra draws | 0% -> 95% | 41% -> 72% |
| Dimir Midrange | three counterspells made it "control", though most of its spells are creatures | a deck that is more than half creatures is not control | 54% -> 91% | 71% -> 78% |
| Mono-Green Landfall | needs four lands by turn 4 and ignored Llanowar Elves | mana creatures count once two lands are there | 0% -> 42% | 71% -> 79% |
| Dimir Uldaros Theorix | Uldaros Theorix in hand counted as a dead reanimation target | not when the deck has the lands to cast it | 91% -> 100% | 76% -> 86% |

The other seven decks were already between 78% and 85% and did not change. The Landfall fix helps Landfall; it is in because it is right.

### Removal against Landfall

| Problem | Fix | In 400 games |
|---|---|---|
| Earthbent lands were removed although they come straight back and trigger landfall | not a target unless the land hits for a third of the AI's life | 21 of 283 removal spells -> 6 of 285 |
| A creature that grows with every land counted by its size of the moment, so Carnivorous Cultivator died before Mossborn Hydra | growth counts when choosing a target | a key creature was in play and was hit: 67% -> 72% |
| Removal was held while the Hydra was still 1/1, as too harmless | growth counts as a threat | Hydras that left play: 96 of 308 -> 96 of 323 |

Landfall's game win rate, 40 games against each of the ten opponents, same seeds (`results/landfall_excess/`):

| Build | Landfall wins | 95% range |
|---|---|---|
| before | 332 of 400, 83.0% | 79.0% to 86.4% |
| better targets | 322 of 400, 80.5% | 76.3% to 84.1% |
| better targets and timing | 325 of 400, 81.2% | 77.1% to 84.8% |

The change is within noise. These runs do not include the opening-hand fix.

## All 11 decks, before and after everything in this patch

1,320 games each, match win rates from `calibration/score.py`. "Before" is the run in `AGGRO_MISPLAYS.md`
(`results/aggro_misplays/gauntlet_fixes.jsonl`), "after" is `results/landfall_excess/gauntlet_all_fixes.jsonl`.

| | before | after | real |
|---|---|---|---|
| Mono-Green Landfall | 85.4% | 85.9% | 54.4% |
| Izzet Spellementals | 40.6% | 49.7% | 53.0% |
| Dimir Uldaros Theorix | 37.2% | 41.0% | 46.3% |
| Dimir Midrange | 59.1% | 56.2% | 46.1% |
| Average gap to real results, 11 decks | 16.5 points | 15.1 points | |
| Creature decks against slower decks, games won | 522 of 720, 72.5% | 518 of 720, 71.9% | |

The average gap changed by -1.5 points (95% range -4.4 to +1.5), so the improvement is not proven. Izzet moved most, but in games that
is 90 to 101 wins of 240, which is also within noise. Landfall did not move.

## What this leaves

The creature decks still beat the slower decks 72% of the time, so what is left is how the AI plays the slower decks, not a
Landfall bug. Not checked: why 4c Control casts so few of its Inevitable Defeats, and why Landfall is also ahead of the other creature decks.
