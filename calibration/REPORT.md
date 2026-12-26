# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: 11-deck run with five Forge patches (PR 13) (2026-12-26)

Source: `results/control_cards/combined_11deck.jsonl`, 1320 best-of-1 games, converted to match win rates. Real records: 2026-11-19 to 2026-12-26.

- **Average gap: 15.5 points** per deck. A perfect simulator would still show about 3.9, because both sides are samples.
- Typical gap with that noise removed: 16.8 points.
- Calling every deck 50% would give an average gap of 2.9.
- Correlation between simulated and real win rates: -0.05 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Mono-Green Landfall | 82.4% | 54.4% | +28.1 | +/-7.8 | simulator too high |
| Izzet Spellementals | 28.4% | 53.0% | -24.6 | +/-9.5 | simulator too low |
| Jund Sacrifice | 27.7% | 50.7% | -23.0 | +/-8.6 | simulator too low |
| Mono-Red Aggro | 65.0% | 43.5% | +21.5 | +/-10.3 | simulator too high |
| Selesnya Ouroboroid | 64.4% | 46.1% | +18.4 | +/-10.4 | simulator too high |
| 4c Control | 36.8% | 52.6% | -15.8 | +/-7.9 | simulator too low |
| Lifegain | 64.6% | 50.8% | +13.8 | +/-11.0 | simulator too high |
| Azorius Momo | 63.2% | 52.4% | +10.8 | +/-8.4 | simulator too high |
| Dimir Uldaros Theorix | 37.7% | 46.3% | -8.6 | +/-8.5 | simulator too low |
| Dimir Midrange | 50.1% | 46.1% | +4.0 | +/-10.8 | within noise |
| Azorius Countersculpt | 52.9% | 50.4% | +2.5 | +/-11.5 | within noise |

## History

Every row uses today's real records. The change is against the previous run of the same kind (best-of-1 or best-of-3), and only when both played the same decks, because a win rate depends on the opponents. A range that spans 0 means no measurable change.

| Date | Run | Decks | Average gap | Noise floor | Correlation | Change (95% range) |
|---|---|---|---|---|---|---|
| 2026-12-20 | First 8-deck gauntlet (PR 1 fixes) | 8 | 16.5 | 4.3 | +0.04 | - |
| 2026-12-26 | Control card fixes (PR 7), same 8 decks | 8 | 12.4 | 4.3 | -0.04 | -4.1 (-8.3 to +0.2, 8 decks) |
| 2026-12-26 | First 11-deck run (PR 9), without the PR 6 and PR 7 card fixes (best-of-3) | 11 | 17.5 | 3.9 | -0.01 | - |
| 2026-12-26 | 11-deck run with all six Forge patches (PR 11) (best-of-3) | 11 | 15.1 | 3.9 | -0.04 | -2.4 (-5.5 to +0.7, 11 decks) |
| 2026-12-26 | 11-deck run with five Forge patches (PR 13) | 11 | 15.5 | 3.9 | -0.05 | different decks |
