# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: Control card fixes (PR 7), same 8 decks (2026-12-26)

Source: `results/control_cards/pr2_gauntlet.jsonl`, 672 best-of-1 games, converted to match win rates. Real records: 2026-12-05 to 2026-12-25.

- **Average gap: 11.5 points** per deck. A perfect simulator would still show about 5.6, because both sides are samples.
- Typical gap with that noise removed: 11.4 points.
- Calling every deck 50% would give an average gap of 2.5.
- Correlation between simulated and real win rates: +0.37 over 8 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| 4c Control | 28.3% | 47.8% | -19.4 | +/-10.6 | simulator too low |
| Selesnya Ouroboroid | 65.8% | 47.3% | +18.5 | +/-16.8 | simulator too high |
| Azorius Momo | 71.7% | 54.1% | +17.6 | +/-10.5 | simulator too high |
| Jund Sacrifice | 35.7% | 50.5% | -14.8 | +/-11.7 | simulator too low |
| Mono-Green Landfall | 63.5% | 51.9% | +11.5 | +/-12.2 | within noise |
| Azorius Countersculpt | 53.9% | 45.4% | +8.6 | +/-19.7 | within noise |
| Dimir Uldaros Theorix | 48.7% | 47.8% | +0.9 | +/-12.7 | within noise |
| Dimir Midrange | 52.1% | 51.5% | +0.6 | +/-15.3 | within noise |

## History

Every row uses today's real records. The change is measured only over decks that a run shares with the previous one of the same kind (best-of-1 or best-of-3). A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 14.7 | 5.6 | +0.68 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 11.5 | 5.6 | +0.37 | -3.2 (-7.4 to +1.0, 8 decks) |
