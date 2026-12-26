# Never-cast cards: five fixes for Forge's AI

Date: 2026-12-26. Forge commit `33d18006`. Patch: `patches/forge-ai-control-cards.patch`, applied after the patches
already in the README's setup line.

The first gauntlet audit (PR 2) found five main-deck cards that the AI drew 1,105 times and never cast. Two of the control
decks were built around them. All five are now cast, for five different reasons they weren't before.

## What was wrong

| Card | Why the AI never cast it | Fix |
|---|---|---|
| Countersculpt | Forge's AI had no logic at all for the Empower mechanic, and an ability without logic vetoes the whole spell. The additional cost (behold a Jace or pay {1}) was never the problem. | new `EmpowerAi` |
| Jace's Machinations | the same Empower gap, and its first effect had no AI hint | `EmpowerAi`, and `AILogic$ AtOppEOT` in the script: cast at the end of the opponent's turn |
| Salt Vampire | its trigger can only target an opponent, but the script doesn't mark it as harmful, so the AI looked for a friendly target and gave up | `ChangeZoneAi`: taking a card you choose from an opponent's hand is good for you. Also cast into an empty hand, for the 2/2 lifelink body |
| Seasoned Cryomancer | before casting, the AI checked the "tap up to that many creatures" part, when nothing had been discarded yet, and saw zero targets | `AILogic$ Always` on that trigger in the script; targets are still chosen when it resolves |
| Meltstrider's Resolve | before casting, the AI asked who the enchanted creature would fight, and no creature was enchanted yet | `FightAi` and `AttachAi`: enchant the creature that wins the most valuable fight, counting the Aura's own bonus. Held while no fight can be won |

Two side effects showed up in the game logs and are fixed in the same patch:

- **Jace tokens wasted their loyalty.** They used "-1: Surveil 1" in the first main phase and rarely reached "-3: Draw a card",
  which the AI saves for the second. Surveil now waits while the draw is available (`SurveilAi`).
- **Theorist's Sanctum** ({2}{U}, {T}: Empower Jace 2) was activated in the AI's own upkeep, tying up four lands. It is now only
  used at the end of the opponent's turn.

The Empower, Salt Vampire and Aura-fight fixes are general, so other cards with the same mechanics benefit too.

## Results on the PR 2 gauntlet

Same decks, seed and game count as the PR 2 round robin (24 games per pair, 168 per deck, default AI), so the only difference is
this patch. No crashes or timeouts.

| Card | Seen | Cast before | Cast after |
|---|---|---|---|
| Countersculpt | 333 | 0 | 246 |
| Jace's Machinations | 281 | 0 | 225 |
| Salt Vampire | 319 | 0 | 255 |
| Seasoned Cryomancer | 199 | 0 | 116 |
| Meltstrider's Resolve | 133 | 0 | 79 |

("Seen" is from the new run.)

| Deck | Fixed cards | Wins before | Wins after | Change (95% CI) |
|---|---|---|---|---|
| Azorius Countersculpt | 7 | 50 (30%) | 92 (55%) | **+25 points** (±10) |
| Dimir Uldaros Theorix | 6 | 67 (40%) | 80 (48%) | +8 (±11) |
| Dimir Midrange | 2 | 97 (58%) | 77 (46%) | -12 (±11) |
| Mono-Green Landfall | 1 | 113 (67%) | 99 (59%) | -8 (±10) |
| Selesnya Ouroboroid | 2 | 109 (65%) | 103 (61%) | -4 (±10) |
| Azorius Momo | 0 | 115 (68%) | 111 (66%) | -2 (±10) |
| Jund Sacrifice | 0 | 59 (35%) | 58 (35%) | -1 (±10) |
| 4c Control | 0 | 62 (37%) | 52 (31%) | -6 (±10) |

- Only the Countersculpt result is clearly outside the noise. Uldaros Theorix probably improved, but this sample can't prove it.
- Dimir Midrange fell mostly because of two opponents that got better: it went from 88% to 17% against Countersculpt and from
  58% to 38% against Uldaros Theorix.
- 4c Control has none of these cards and is still at 31%, so something else is holding it back, or it is simply weak in this field.

Raw games, matrix and audit: `results/control_cards/pr2_gauntlet*`. These predate the landfall fixes and the 11-deck gauntlet.

## Results on the 11-deck gauntlet, all fixes combined

1,320 games (24 per pair, 240 per deck, default AI), no crashes or timeouts. All five cards are cast in every deck that plays
them, 58% to 99% of the copies seen. Each win rate is about ±6 points.

| Deck | Games won |
|---|---|
| Mono-Green Landfall | 75% |
| Lifegain | 62% |
| Mono-Red Aggro | 62% |
| Azorius Momo | 60% |
| Selesnya Ouroboroid | 60% |
| Azorius Countersculpt | 52% |
| Dimir Midrange | 45% |
| 4c Control | 37% |
| Dimir Uldaros Theorix | 35% |
| Izzet Spellementals | 32% |
| Jund Sacrifice | 30% |

There is no 11-deck run without this patch, so this shows where the decks stand now, not what the patch changed. The run was built
without `forge-sideboard-cards-ai.patch`, which doesn't affect any main-deck card here. Matrix and audit: `meta/standard/MATRIX.md`
and `meta/standard/AUDIT.md`. Per-game results: `results/control_cards/combined_11deck.jsonl`.

## Tests

`NeverCastCardsTest` (in the patch, under `forge-gui-desktop/src/test`) has 12 tests covering each card and both side effects.
The seven first written for casting the five cards fail on Forge without this patch.

    mvn -pl forge-gui-desktop -am -Dcheckstyle.skip -Dtest=NeverCastCardsTest -Dsurefire.failIfNoSpecifiedTests=false test

Forge's own AI tests (`forge.ai.**`, 2,978), with all patches applied: 2 fail, both already failing before this patch. They assert that
Springleaf Drum is marked `AI:RemoveDeck:All`, the flag the first reliability pass removes on purpose.

## Still open

- **Nurturing Pixie** (Azorius Momo): seen 66 times, cast 0. Not part of this pass; fixed later, see `HELD_CARDS.md`.
- Not checked: whether Countersculpt is spent on the right spells, or whether Machinations at the end of turn beats casting it on
  your own turn. The Monte Carlo AI was not measured with these fixes.
