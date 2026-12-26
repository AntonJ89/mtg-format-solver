# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (2026-12-26)

Source: `runs/gauntlet_bo3`, 660 best-of-3 matches. Real records: 2026-12-05 to 2026-12-25.

- **Average gap: 18.1 points** per deck. A perfect simulator would still show about 5.3, because both sides are samples.
- Typical gap with that noise removed: 19.3 points.
- Calling every deck 50% would give an average gap of 4.5.
- Correlation between simulated and real win rates: -0.08 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Mono-Red Aggro | 72.0% | 37.0% | +35.0 | +/-13.8 | simulator too high |
| Mono-Green Landfall | 83.5% | 51.9% | +31.6 | +/-10.8 | simulator too high |
| Selesnya Ouroboroid | 73.8% | 47.3% | +26.5 | +/-15.2 | simulator too high |
| Jund Sacrifice | 27.3% | 50.5% | -23.2 | +/-10.3 | simulator too low |
| Dimir Uldaros Theorix | 30.0% | 47.8% | -17.8 | +/-12.6 | simulator too low |
| Izzet Spellementals | 44.9% | 61.8% | -16.9 | +/-12.6 | simulator too low |
| Azorius Countersculpt | 29.7% | 45.4% | -15.6 | +/-18.2 | within noise |
| Dimir Midrange | 41.7% | 51.5% | -9.8 | +/-15.0 | within noise |
| 4c Control | 38.9% | 47.8% | -8.9 | +/-10.4 | within noise |
| Azorius Momo | 62.8% | 54.1% | +8.7 | +/-10.4 | within noise |
| Lifegain | 60.8% | 55.3% | +5.5 | +/-13.3 | within noise |

## History

Every row uses today's real records. The change is measured only over decks that a run shares with the previous one of the same kind (best-of-1 or best-of-3). A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 14.7 | 5.6 | +0.68 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 11.5 | 5.6 | +0.37 | -3.2 (-7.4 to +1.0, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 18.1 | 5.3 | -0.08 | - |
