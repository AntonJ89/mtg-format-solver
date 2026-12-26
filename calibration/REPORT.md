# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: 11-deck run with five Forge patches (PR 13) (2026-12-26)

Source: `results/control_cards/combined_11deck.jsonl`, 1320 best-of-1 games, converted to match win rates. Real records: 2026-12-05 to 2026-12-25.

- **Average gap: 16.4 points** per deck. A perfect simulator would still show about 5.2, because both sides are samples.
- Typical gap with that noise removed: 18.1 points.
- Calling every deck 50% would give an average gap of 4.5.
- Correlation between simulated and real win rates: -0.23 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Izzet Spellementals | 28.4% | 61.8% | -33.4 | +/-12.2 | simulator too low |
| Mono-Green Landfall | 82.4% | 51.9% | +30.5 | +/-10.4 | simulator too high |
| Mono-Red Aggro | 65.0% | 37.0% | +28.0 | +/-13.7 | simulator too high |
| Jund Sacrifice | 27.7% | 50.5% | -22.8 | +/-10.4 | simulator too low |
| Selesnya Ouroboroid | 64.4% | 47.3% | +17.1 | +/-15.4 | simulator too high |
| 4c Control | 36.8% | 47.8% | -11.0 | +/-9.8 | simulator too low |
| Dimir Uldaros Theorix | 37.7% | 47.8% | -10.1 | +/-11.8 | within noise |
| Lifegain | 64.6% | 55.3% | +9.4 | +/-13.9 | within noise |
| Azorius Momo | 63.2% | 54.1% | +9.1 | +/-10.1 | within noise |
| Azorius Countersculpt | 52.9% | 45.4% | +7.5 | +/-18.7 | within noise |
| Dimir Midrange | 50.1% | 51.5% | -1.3 | +/-14.9 | within noise |

## History

Every row uses today's real records. The change is against the previous run of the same kind (best-of-1 or best-of-3), and only when both played the same decks, because a win rate depends on the opponents. A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 14.7 | 5.6 | +0.68 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 11.5 | 5.6 | +0.37 | -3.2 (-7.4 to +1.0, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 18.1 | 5.3 | -0.08 | - |
| 2026-12-26 | 11-deck run with all six Forge patches (PR 11) (best-of-3) | 11 | 15.7 | 5.3 | -0.12 | -2.4 (-5.5 to +0.7, 11 decks) |
| 2026-12-26 | 11-deck run with five Forge patches (PR 13) | 11 | 16.4 | 5.2 | -0.23 | different decks |
