# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: Opening-hand and removal fixes (2026-12-26)

Source: `results/landfall_excess/gauntlet_all_fixes.jsonl`, 1320 best-of-1 games, converted to match win rates. Real records: 2026-11-19 to 2026-12-26.

- **Average gap: 15.1 points** per deck. A perfect simulator would still show about 3.8, because both sides are samples.
- Typical gap with that noise removed: 17.6 points.
- Calling every deck 50% would give an average gap of 2.9.
- Correlation between simulated and real win rates: -0.08 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Mono-Green Landfall | 85.9% | 54.4% | +31.6 | +/-7.4 | simulator too high |
| 4c Control | 27.9% | 52.6% | -24.7 | +/-8.3 | simulator too low |
| Jund Sacrifice | 27.2% | 50.7% | -23.5 | +/-8.6 | simulator too low |
| Selesnya Ouroboroid | 69.4% | 46.1% | +23.3 | +/-9.4 | simulator too high |
| Mono-Red Aggro | 66.6% | 43.5% | +23.2 | +/-10.3 | simulator too high |
| Lifegain | 67.8% | 50.8% | +17.0 | +/-10.1 | simulator too high |
| Dimir Midrange | 56.2% | 46.1% | +10.1 | +/-10.4 | within noise |
| Dimir Uldaros Theorix | 41.0% | 46.3% | -5.3 | +/-8.9 | within noise |
| Izzet Spellementals | 49.7% | 53.0% | -3.3 | +/-10.0 | within noise |
| Azorius Momo | 55.0% | 52.4% | +2.5 | +/-8.1 | within noise |
| Azorius Countersculpt | 48.8% | 50.4% | -1.6 | +/-11.6 | within noise |

## History

Every row uses today's real records. The change is against the previous run of the same kind (best-of-1 or best-of-3), and only when both played the same decks, because a win rate depends on the opponents. A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 16.5 | 4.3 | +0.04 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 12.4 | 4.3 | -0.04 | -4.1 (-8.3 to +0.2, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 17.5 | 3.9 | -0.01 | - |
| 2026-12-26 | 11-deck run with all six Forge patches (PR 11) (best-of-3) | 11 | 15.1 | 3.9 | -0.04 | -2.4 (-5.5 to +0.7, 11 decks) |
| 2026-12-26 | 11-deck run with five Forge patches (PR 13) | 11 | 15.5 | 3.9 | -0.05 | different decks |
| 2026-12-26 | Four wasted-play fixes (Lively Dirge, Stoke Genius, Lander Token, Obsessive Pursuit) | 11 | 16.5 | 3.8 | -0.14 | +1.0 (-2.0 to +4.0, 11 decks) |
| 2026-12-26 | Opening-hand and removal fixes | 11 | 15.1 | 3.8 | -0.08 | -1.5 (-4.4 to +1.5, 11 decks) |
