# Simulator score against real MTGO results

Written by `calibration/score.py`; don't edit by hand. Method and limits: [README.md](README.md).

## Latest: Four wasted-play fixes (Lively Dirge, Stoke Genius, Lander Token, Obsessive Pursuit) (2026-12-26)

Source: `results/aggro_misplays/gauntlet_fixes.jsonl`, 1320 best-of-1 games, converted to match win rates. Real records: 2026-11-19 to 2026-12-26.

- **Average gap: 16.5 points** per deck. A perfect simulator would still show about 3.8, because both sides are samples.
- Typical gap with that noise removed: 18.2 points.
- Calling every deck 50% would give an average gap of 2.9.
- Correlation between simulated and real win rates: -0.14 over 11 decks (1 = same order and proportions, 0 = unrelated).

| Deck | Simulated | Real (corrected) | Gap | 95% noise on the gap | Reading |
|---|---|---|---|---|---|
| Mono-Green Landfall | 85.4% | 54.4% | +31.0 | +/-6.9 | simulator too high |
| 4c Control | 26.3% | 52.6% | -26.3 | +/-8.0 | simulator too low |
| Selesnya Ouroboroid | 71.1% | 46.1% | +25.1 | +/-9.3 | simulator too high |
| Mono-Red Aggro | 68.4% | 43.5% | +25.0 | +/-10.5 | simulator too high |
| Jund Sacrifice | 31.6% | 50.7% | -19.0 | +/-8.8 | simulator too low |
| Lifegain | 65.2% | 50.8% | +14.4 | +/-9.9 | simulator too high |
| Dimir Midrange | 59.1% | 46.1% | +12.9 | +/-10.9 | simulator too high |
| Izzet Spellementals | 40.6% | 53.0% | -12.4 | +/-10.3 | simulator too low |
| Dimir Uldaros Theorix | 37.2% | 46.3% | -9.1 | +/-9.0 | simulator too low |
| Azorius Momo | 56.5% | 52.4% | +4.1 | +/-8.3 | within noise |
| Azorius Countersculpt | 53.1% | 50.4% | +2.7 | +/-11.6 | within noise |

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
