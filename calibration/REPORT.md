# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: 11-deck run with five Forge patches (PR 13) (2026-12-26)

Source: `results/control_cards/combined_11deck.jsonl`, 1320 best-of-1 games, converted to match win rates. Real records: 2026-12-05 to 2026-12-26.

- **Average gap: 15.9 points** per deck. A perfect simulator would still show about 5.1, because both sides are samples.
- Typical gap with that noise removed: 17.3 points.
- Calling every deck 50% would give an average gap of 4.3.
- Correlation between simulated and real win rates: -0.13 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Izzet Spellementals | 28.4% | 59.3% | -30.9 | +/-12.0 | simulator too low |
| Mono-Green Landfall | 82.4% | 54.3% | +28.2 | +/-10.2 | simulator too high |
| Mono-Red Aggro | 65.0% | 37.2% | +27.8 | +/-13.7 | simulator too high |
| Jund Sacrifice | 27.7% | 50.0% | -22.3 | +/-10.3 | simulator too low |
| Selesnya Ouroboroid | 64.4% | 47.2% | +17.3 | +/-15.0 | simulator too high |
| 4c Control | 36.8% | 48.3% | -11.5 | +/-9.6 | simulator too low |
| Dimir Uldaros Theorix | 37.7% | 47.8% | -10.0 | +/-11.5 | within noise |
| Lifegain | 64.6% | 54.6% | +10.0 | +/-13.5 | within noise |
| Azorius Momo | 63.2% | 54.3% | +8.9 | +/-9.8 | within noise |
| Azorius Countersculpt | 52.9% | 46.6% | +6.3 | +/-18.4 | within noise |
| Dimir Midrange | 50.1% | 52.3% | -2.2 | +/-14.7 | within noise |

## History

Every row uses today's real records. The change is against the previous run of the same kind (best-of-1 or best-of-3), and only when both played the same decks, because a win rate depends on the opponents. A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 14.4 | 5.5 | +0.69 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 11.0 | 5.5 | +0.41 | -3.4 (-7.6 to +0.8, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 17.9 | 5.2 | -0.03 | - |
| 2026-12-26 | 11-deck run with all six Forge patches (PR 11) (best-of-3) | 11 | 15.3 | 5.2 | -0.04 | -2.6 (-5.7 to +0.5, 11 decks) |
| 2026-12-26 | 11-deck run with five Forge patches (PR 13) | 11 | 15.9 | 5.1 | -0.13 | different decks |
