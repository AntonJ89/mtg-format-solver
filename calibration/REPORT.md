# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: Opening-hand and removal fixes (2026-12-26)

Source: `results/landfall_excess/gauntlet_all_fixes.jsonl`, 1320 best-of-1 games, converted to match win rates. Real records: 2026-11-22 to 2026-12-27.

- **Average gap: 15.2 points** per deck. A perfect simulator would still show about 3.8, because both sides are samples.
- Typical gap with that noise removed: 17.5 points.
- Calling every deck 50% would give an average gap of 2.8.
- Correlation between simulated and real win rates: -0.04 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Mono-Green Landfall | 85.9% | 53.9% | +32.0 | +/-7.4 | simulator too high |
| 4c Control | 27.9% | 52.2% | -24.4 | +/-8.3 | simulator too low |
| Jund Sacrifice | 27.2% | 50.7% | -23.5 | +/-8.7 | simulator too low |
| Mono-Red Aggro | 66.6% | 43.8% | +22.8 | +/-10.4 | simulator too high |
| Selesnya Ouroboroid | 69.4% | 48.0% | +21.3 | +/-9.7 | simulator too high |
| Lifegain | 67.8% | 51.0% | +16.7 | +/-10.2 | simulator too high |
| Dimir Midrange | 56.2% | 44.9% | +11.3 | +/-10.5 | simulator too high |
| Dimir Uldaros Theorix | 41.0% | 46.3% | -5.3 | +/-8.9 | within noise |
| Izzet Spellementals | 49.7% | 54.7% | -5.0 | +/-10.0 | within noise |
| Azorius Momo | 55.0% | 51.5% | +3.5 | +/-8.1 | within noise |
| Azorius Countersculpt | 48.8% | 49.9% | -1.1 | +/-11.8 | within noise |

## History

Every row uses today's real records. The change is against the previous run of the same kind (best-of-1 or best-of-3), and only when both played the same decks, because a win rate depends on the opponents. A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 16.4 | 4.3 | +0.06 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 12.5 | 4.3 | -0.01 | -3.9 (-8.2 to +0.3, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 17.4 | 3.9 | +0.05 | - |
| 2026-12-26 | 11-deck run with all six Forge patches (PR 11) (best-of-3) | 11 | 15.2 | 3.9 | -0.01 | -2.2 (-5.3 to +0.9, 11 decks) |
| 2026-12-26 | 11-deck run with five Forge patches (PR 13) | 11 | 15.7 | 3.9 | -0.09 | different decks |
| 2026-12-26 | Four wasted-play fixes (Lively Dirge, Stoke Genius, Lander Token, Obsessive Pursuit) | 11 | 16.7 | 3.9 | -0.13 | +1.0 (-2.0 to +4.0, 11 decks) |
| 2026-12-26 | Opening-hand and removal fixes | 11 | 15.2 | 3.8 | -0.04 | -1.5 (-4.5 to +1.4, 11 decks) |
