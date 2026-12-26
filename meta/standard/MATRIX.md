# Gauntlet round robin: 24 games per pair, default AI

Run 2026-12-26 on Forge `33d18006` with the patches meta-cards, cardscripts, landfall and ai-control-cards. Built without
`forge-sideboard-cards-ai.patch`, which only changes how sideboard cards are played, so these main-deck games are not affected.
Per-game results: `results/control_cards/combined_11deck.jsonl`.

Row deck's win % against the column deck (games decided). Meta-weighted = sum over the gauntlet of weight x win rate, mirror counted as 50%. With this few games each cell's 95% CI is about +/-20 points: use it to spot broken decks, not to rank close matchups.

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | Meta-weighted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1. 4c Control | - | 33% | 67% | 8% | 21% | 4% | 79% | 38% | 33% | 29% | 54% | 39.0% |
| 2. Azorius Momo | 67% | - | 71% | 29% | 88% | 54% | 83% | 42% | 58% | 50% | 54% | 60.0% |
| 3. Jund Sacrifice | 33% | 29% | - | 17% | 46% | 38% | 38% | 38% | 21% | 12% | 29% | 33.8% |
| 4. Mono-Green Landfall | 92% | 71% | 83% | - | 88% | 67% | 79% | 67% | 75% | 67% | 62% | 75.2% |
| 5. Dimir Uldaros Theorix* | 79% | 12% | 54% | 12% | - | 12% | 58% | 12% | 46% | 29% | 38% | 39.5% |
| 6. Mono-Red Aggro | 96% | 46% | 62% | 33% | 88% | - | 58% | 58% | 67% | 46% | 62% | 62.7% |
| 7. Izzet Spellementals | 21% | 17% | 62% | 21% | 42% | 42% | - | 21% | 38% | 42% | 17% | 33.6% |
| 8. Lifegain | 62% | 58% | 62% | 33% | 88% | 42% | 79% | - | 79% | 62% | 58% | 60.9% |
| 9. Dimir Midrange | 67% | 42% | 79% | 25% | 54% | 33% | 62% | 21% | - | 25% | 46% | 50.1% |
| 10. Selesnya Ouroboroid* | 71% | 50% | 88% | 33% | 71% | 54% | 58% | 38% | 75% | - | 58% | 61.0% |
| 11. Azorius Countersculpt* | 46% | 46% | 71% | 38% | 62% | 38% | 83% | 42% | 54% | 42% | - | 52.4% |
