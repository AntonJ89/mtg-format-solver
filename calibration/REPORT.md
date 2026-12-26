# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (2026-12-26)

Source: `runs/gauntlet_bo3`, 660 best-of-3 matches. Real records: 2026-12-05 to 2026-12-26.

- **Average gap: 17.9 points** per deck. A perfect simulator would still show about 5.2, because both sides are samples.
- Typical gap with that noise removed: 18.9 points.
- Calling every deck 50% would give an average gap of 4.3.
- Correlation between simulated and real win rates: -0.03 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Mono-Red Aggro | 72.0% | 37.2% | +34.8 | +/-13.7 | simulator too high |
| Mono-Green Landfall | 83.5% | 54.3% | +29.2 | +/-10.6 | simulator too high |
| Selesnya Ouroboroid | 73.8% | 47.2% | +26.7 | +/-14.8 | simulator too high |
| Jund Sacrifice | 27.3% | 50.0% | -22.7 | +/-10.1 | simulator too low |
| Dimir Uldaros Theorix | 30.0% | 47.8% | -17.8 | +/-12.3 | simulator too low |
| Azorius Countersculpt | 29.7% | 46.6% | -16.9 | +/-17.8 | within noise |
| Izzet Spellementals | 44.9% | 59.3% | -14.4 | +/-12.4 | simulator too low |
| Dimir Midrange | 41.7% | 52.3% | -10.6 | +/-14.7 | within noise |
| 4c Control | 38.9% | 48.3% | -9.4 | +/-10.2 | within noise |
| Azorius Momo | 62.8% | 54.3% | +8.5 | +/-10.1 | within noise |
| Lifegain | 60.8% | 54.6% | +6.2 | +/-12.9 | within noise |

## History

Every row uses today's real records. The change is measured only over decks that a run shares with the previous one of the same kind (best-of-1 or best-of-3). A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 14.4 | 5.5 | +0.69 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 11.0 | 5.5 | +0.41 | -3.4 (-7.6 to +0.8, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 17.9 | 5.2 | -0.03 | - |
