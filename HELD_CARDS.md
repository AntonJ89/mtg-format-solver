# Held cards: four more fixes for Forge's AI

Date: 2026-12-26. Forge commit `33d18006`. Patch: `patches/forge-ai-held-main-deck-cards.patch`.

The first weekly refresh flagged three main-deck cards that the AI draws and rarely or never casts. Settle the Wreckage was the last
card the sideboard plans had to leave out for the same reason.

| Card | Why the AI held it | Fix |
|---|---|---|
| Nurturing Pixie | "Return up to one target permanent **you** control" went through the code that looks for an opponent's permanent to bounce, found none and vetoed the creature | `ChangeZoneAi`: picks a card of its own that is worth casting again (warped in, about to die, a cheap creature that draws or does something on entering, a tapped Springleaf Drum), or no target |
| Jeskai Revelation | judged as a plain bounce spell, so seven mana had to pay for itself in tempo; with the mana available it was refused far more often than cast | `AILogic$ BounceWithRiders` in the script: cast in main phase 2, the opponent's end step, against an attack or an expensive spell |
| Together as One | refused whenever the draw would go over seven cards; its damage counted as 0, because no mana has been spent yet when the AI decides, so it could never aim at a creature on purpose | `DrawAi`, `DamageDealAi` |
| Settle the Wreckage | a check copied from graveyard effects only allowed it while the opponent's **graveyard** was empty | `ChangeZoneAllAi`; also not spent on a single small attacker |

Revelation also aimed the bounce and the 4 damage at the same creature, so the damage did nothing. `DamageDealAi` now skips a
permanent that an earlier part of the same spell removes. Both this and the converge count are general fixes.

## Results

20 games against each of the 10 other gauntlet decks per seed, default AI, with and without this patch on both sides. 4c Control was
run with two seeds. No crashes or timeouts. These runs were built before `forge-ai-wasted-cards.patch` and `forge-speed.patch` were merged.

| Card | Drawn / cast before | Drawn / cast after |
|---|---|---|
| Nurturing Pixie | 54 / 0 | 62 / 54 |
| Jeskai Revelation | 887 / 356 (40%) | 824 / 397 (48%) |
| Together as One | 444 / 132 (30%) | 429 / 208 (48%) |
| Settle the Wreckage | 22 / 0 (sideboarded games of the first best-of-3 run) | 67 / 34 (40 games of a test deck with four copies) |

| Deck | Wins before | Wins after | Change (95% CI) |
|---|---|---|---|
| 4c Control | 130 of 400 (32.5%) | 152 of 400 (38%) | +5.5 points (±6.6), not proven |
| Azorius Momo | 105 of 200 | 105 of 200 | 0 (±10); it plays one Pixie |

In a traced sample of 12 games the AI no longer refused Revelation or Together as One in main phase 2 when it could pay for them. The
copies still held were drawn too late or lacked the mana, which is normal for cards that cost six and seven.

Raw games: `results/held_main_deck/`.

## Tests

`HeldMainDeckCardsAiTest` (in the patch) has 11 tests. Forge's own AI tests, with all nine patches applied: 2 fail, the
Springleaf Drum ones that fail since the first reliability pass (see `CONTROL_CARDS.md`).

## Still open

- "Q, Stacking the Deck": the AI never uses the copy ability. One sideboard card of Jund Sacrifice.
- Defend the Rider: no mana is saved for it when the AI casts creatures.
- The value of the sideboard plans that now bring in Settle the Wreckage has not been measured.
