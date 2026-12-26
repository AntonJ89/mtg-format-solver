# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: 11-deck run with all six Forge patches (PR 11) (2026-12-26)

Source: `runs/gauntlet_bo3_fixed_ai`, 660 best-of-3 matches. Real records: 2026-12-05 to 2026-12-25.

- **Average gap: 15.7 points** per deck. A perfect simulator would still show about 5.3, because both sides are samples.
- Typical gap with that noise removed: 18.1 points.
- Calling every deck 50% would give an average gap of 4.5.
- Correlation between simulated and real win rates: -0.12 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Mono-Green Landfall | 87.6% | 51.9% | +35.7 | +/-10.6 | simulator too high |
| Mono-Red Aggro | 68.2% | 37.0% | +31.2 | +/-13.8 | simulator too high |
| Jund Sacrifice | 25.6% | 50.5% | -24.9 | +/-10.4 | simulator too low |
| Selesnya Ouroboroid | 70.0% | 47.3% | +22.7 | +/-15.2 | simulator too high |
| Izzet Spellementals | 43.4% | 61.8% | -18.3 | +/-12.5 | simulator too low |
| 4c Control | 31.9% | 47.8% | -15.8 | +/-10.4 | simulator too low |
| Dimir Uldaros Theorix | 40.0% | 47.8% | -7.7 | +/-12.4 | within noise |
| Azorius Momo | 59.7% | 54.1% | +5.6 | +/-10.3 | within noise |
| Lifegain | 60.9% | 55.3% | +5.6 | +/-13.2 | within noise |
| Dimir Midrange | 47.3% | 51.5% | -4.2 | +/-14.8 | within noise |
| Azorius Countersculpt | 46.4% | 45.4% | +1.0 | +/-18.4 | within noise |

## History

Every row uses today's real records. The change is measured only over decks that a run shares with the previous one of the same kind (best-of-1 or best-of-3). A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 14.7 | 5.6 | +0.68 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 11.5 | 5.6 | +0.37 | -3.2 (-7.4 to +1.0, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 18.1 | 5.3 | -0.08 | - |
| 2026-12-26 | 11-deck run with all six Forge patches (PR 11) (best-of-3) | 11 | 15.7 | 5.3 | -0.12 | -2.4 (-5.5 to +0.7, 11 decks) |
