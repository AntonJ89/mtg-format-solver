# Tuning 02_azorius_momo

Win-rate changes are in percentage points against the meta-weighted gauntlet, with 95% intervals. They measure how Forge's AI plays the cards, in best-of-1 games.

## Round 1: -1 Get Lost, +1 Erode

**Not proven**: +1.3 (-1.5 to +4.1) points over 400 fresh games. The deck stays as it was.

Starting deck: 58.7% (53.9 to 63.6) against the gauntlet.

| Opponent | Weight | Games | Before | After |
|---|---|---|---|---|
| 4c Control | 15.8% | 62 | 61.3% | 59.7% |
| Azorius Momo | 15.3% | 62 | 43.5% | 46.8% |
| Jund Sacrifice | 14.8% | 60 | 71.7% | 75.0% |
| Mono-Green Landfall | 10.0% | 40 | 30.0% | 27.5% |
| Dimir Uldaros Theorix | 9.7% | 38 | 73.7% | 76.3% |
| Mono-Red Aggro | 7.6% | 30 | 56.7% | 53.3% |
| Izzet Spellementals | 6.8% | 28 | 78.6% | 71.4% |
| Lifegain | 6.0% | 24 | 66.7% | 62.5% |
| Dimir Midrange | 5.3% | 22 | 68.2% | 77.3% |
| Selesnya Ouroboroid | 4.5% | 18 | 27.8% | 27.8% |
| Azorius Countersculpt | 4.2% | 16 | 75.0% | 100.0% |

Screening (used only to pick the swap to test; the leader's number here is biased upwards):

| Swap | Games | Replayed | Change |
|---|---|---|---|
| -1 Get Lost, +1 Erode | 176 | 82 | +1.3 (-3.3 to +5.9) |
| -1 Practiced Offense, +1 Seam Rip | 176 | 71 | -0.6 (-4.8 to +3.6) |
| -1 Get Lost, +1 Seam Rip | 88 | 46 | -0.0 (-6.8 to +6.7) |
| -1 Get Lost, +1 Fatehold Charm | 88 | 46 | -2.1 (-8.7 to +4.6) |
| -1 The Wondrous Wasp, +1 Seam Rip | 44 | 24 | -0.9 (-11.4 to +9.6) |
| -1 Practiced Offense, +1 Erode | 44 | 23 | -2.0 (-11.3 to +7.3) |
| -1 Plains, +1 Abandoned Air Temple | 44 | 44 | -3.2 (-16.8 to +10.4) |
| -1 The Wondrous Wasp, +1 Erode | 44 | 24 | -5.3 (-17.5 to +6.8) |

Not tried, because the AI audit says the AI does not play them: Nurturing Pixie.

Played 1082 games in 12 minutes on 4 workers; 742 more did not need playing, because the swapped card never came up. Forge build 6876171605be4f22.
