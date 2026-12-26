# Engine reliability audit: Azorius Momo vs Mono-Green Landfall

Date: 2026-12-20. Forge commit `33d18006` (2026-12-19) with `forge-forced-starting-player.patch`.
All numbers below come from runs on that same commit, so "before" and "after" differ only by the patches here.

## Short version

- Both decks were being played with a large handicap, and the two handicaps happened to cancel out.
  With only the Azorius fixes, Momo wins **67%**; with only the Mono-Green fixes, Momo wins **35%**; with both, **50%**.
  The old ~51% answer was right by accident, so any matchup where only one side has a broken card would have been badly wrong.
- With the fixes, the default AI and the Monte Carlo AI now agree (50.0% vs 51.0%). On this Forge commit they were
  already close before the fixes (51.2% vs 48.5%); the 53% vs 39% gap in the first prototype came from the older Forge
  build and a 100-game sample.
- The biggest single bug was not a card: Forge's opening-hand logic counted **sideboard** cards when classifying the deck,
  saw 3 counterspells in Momo's sideboard, called it a CONTROL deck, and mulliganed **every 2-land hand** (Momo kept 7
  cards in 45% of games; now 77%). This affects every deck with 3+ counterspells in its sideboard.

## Results (Momo's win rate, 95% Wilson CI)

| Build | AI | games | Momo overall | Momo on play | Momo on draw |
|---|---|---|---|---|---|
| stock | default | 400 | 51.2% [46.4, 56.1] | 56.0% | 46.5% |
| stock | Monte Carlo | 200 | 48.5% [41.7, 55.4] | 53.0% | 44.0% |
| all fixes | default | 400 | 50.0% [45.1, 54.9] | 61.0% | 39.0% |
| all fixes | Monte Carlo | 200 | 51.0% [44.1, 57.8] | 63.0% | 39.0% |
| Azorius-side fixes only | default | 400 | 67.0% [62.2, 71.4] | 71.0% | 63.0% |
| Mono-Green-side fixes only | default | 400 | 35.0% [30.5, 39.8] | 43.0% | 27.0% |

Azorius-side = mulligan fix, Springleaf Drum, Practiced Offense (and the Harmonizer targeting change, which shares a file).
Mono-Green-side = Ba Sing Se earthbend and fetchland timing. Raw games and summaries: `results/reliability/`.

The fixed games are shorter (12.0 vs 13.5 turns) and the play/draw split is much larger (the player on the play wins
61%, was 55%), which fits two fast decks that now curve out properly.

## What was fixed

Patches: `patches/forge-ai-meta-cards.patch` (Java, forge-ai) and `patches/forge-cardscripts.patch` (card scripts).

| Card / area | Problem found | Fix | Effect (default AI, per game) |
|---|---|---|---|
| Mulligans (all decks) | `DeckPlan.classify` counted sideboard cards; Momo's 2 Spell Pierce + Disdainful Stroke made it CONTROL, whose keep rule wants 4 lands by turn 5, so all 2-landers were mulliganed | skip cards in the sideboard | Momo keeps 7: 45% → 77%. Probe: 2-land 7s kept 0% → 99% |
| Springleaf Drum | script has `AI:RemoveDeck:All`; the heuristic AI then never casts it (only Monte Carlo can) | remove the flag (the AI already pays mana abilities with a tap-a-creature cost) | cast 0 → 0.81, mana used 0 → 0.99 |
| Practiced Offense | its pump offers a *choice* of keywords (`KWChoice`); the pump AI only read `KW`, saw no gain, and refused the whole spell | treat every `KWChoice` option as a possible keyword | cast 0 → 1.59 (incl. flashback), always on itself |
| Mightform Harmonizer | `NumAtt$ Double` can't be computed without a target (the `SVar 'Double' not defined` warnings), so the AI saw +0 power and fell back to "best creature" | power gain = the target's power; prefer the strongest creature that can still attack | small here: it already picked the Harmonizer itself; now it can pick another attacker. Warnings gone |
| Ba Sing Se | earthbend AI always said yes: it spent {2}{G} every turn even with a castable spell in hand, and could animate Ba Sing Se itself (tapped by the cost) | don't target the land that taps for the cost; wait while a sorcery-speed spell in hand could be cast now but not after paying | earthbends 2.36 → 1.06, self-target 0.07 → 0 |
| Fetchlands (Fabled Passage, Escape Tunnel, Elven Passage) | cracked whenever possible | in a deck with 4+ landfall permanents: on your own turn, crack only with a landfall permanent out or when the new land enters untapped; on the opponent's turn, wait for the end step | cracks 2.65 → 2.39. Turn-1 cracks were already rare (0.08) |

## Cards still unreliable (flag results that lean on these)

| Card | Status | What we see |
|---|---|---|
| Defend the Rider | fixed, one gap | See the second pass below. The AI does not yet leave a mana open for it when casting creatures, only when paying for Ba Sing Se. |
| Ba Sing Se | fixed, unrated | See the second pass below. Not checked against expert play. |
| Springleaf Drum | works, unrated | Now cast and used; the AI may tap a creature it wanted to attack or block with. |
| Practiced Offense | works, unrated | Cast on itself every time; the choice of double strike vs lifelink uses generic logic; may be cast with only one creature out. |
| Low-life tap-outs | not addressed | General AI behaviour (README), not card-specific. |

Cards with no issue seen in the logs: Momo, Sage of the Skies, Steamcore Scholar, Quantum Riddler (incl. warp),
Starfield Shepherd, Daydream, Erode, Seam Rip, The Wondrous Wasp, Guiding Hydra, the Azorius lands, Llanowar Elves,
Sazh's Chocobo, Carnivorous Cultivator / Enroot, Mossborn Hydra, Earthbender Ascension, Sapling Nursery, Keen-Eyed Curator,
Surrak, Lumbering Worldwagon (crewed and attacked 25 times in 400 games), Demolition Field (casts and targets look sensible; play quality not judged move by move).

## Second pass: the landfall cards (2026-12-26)

Patch: `patches/forge-landfall-ai.patch`, applied after the other two. It includes `LandfallDeckAiTest` (13 tests, 11 fail
without the patch). "Before" is the first pass above: 100 default and 60 Monte Carlo traced games; "after" is 400 and 200.

| Card | Cause | Fix | Before -> after (default / Monte Carlo) |
|---|---|---|---|
| Mightform Harmonizer | Both AIs cast every creature after combat unless told otherwise, so its lands came too late; Monte Carlo also held the fetchlands until it was cast. It was often warped in after combat, for nothing | With an attacker and a land still to come: cast it first, then the land, then crack fetchlands before combat. With no attacker, fetchlands wait. No warp without a pump to use | pumps before combat per game: 1.20 -> 2.07 / 0.43 -> 1.95 |
| Ba Sing Se | Two problems: counters always went on a new land, and the AI often tapped that same land to pay the cost, so its haste was wasted | The animated land pays last. Spread while a 2/2 can attack safely, otherwise grow the land that already has counters. Its own lost mana is counted | target tapped for the cost: 73 of 99 -> 23 of 181 / 27 of 50 -> 15 of 93 |
| Defend the Rider | The token mode was always acceptable, so the card was gone before a removal spell came | Token only to chump when life is in danger, or at the opponent's end step when the card is spare | casts that protect something: 4 of 32 -> 55 of 72 / 9 of 25 -> 25 of 40 |
| Icetill Explorer | The loop already worked: the extra land drop was used on nearly every turn. It came down after combat, and often replayed a Forest over a fetchland | Cast before the lands; play fetchlands first and from the graveyard first; stop with 6 cards left in the library | fetchland cracks per game: 2.34 -> 3.25 / 2.38 -> 3.13 |

The Harmonizer counts here include the last turn of each game, which `audit_logs.py` used to leave out, so they are not
comparable with the first pass's 0.20 per game.

Spreading Ba Sing Se's counters is less risky than the first pass assumed: an earthbent land that dies or is exiled comes back.

### Effect on results

| Momo's win rate vs Landfall | first pass | second pass |
|---|---|---|
| default AI, 400 games | 50.0% [45.1, 54.9] | **27.3%** [23.1, 31.8] |
| Monte Carlo AI, 200 games | 51.0% [44.1, 57.8] | **30.0%** [24.1, 36.7] |

Against the other seven gauntlet decks as of PR 2 (24 games each, default AI), Landfall went from 113 of 168 wins (67%) to
144 of 168 (86%). **Do not read this as Landfall's real strength.** It is now the only deck whose cards have had two rounds of
fixes, so its opponents are probably still played worse than it is. `meta/standard/MATRIX.md` predates this patch.

Some of the gain applies to any deck with landfall permanents; other decks' plays are not meant to change.

Forge's own AI tests (`forge.ai.**`, 2,989): 2 fail, with or without this patch. Both assert that Springleaf Drum is marked
`AI:RemoveDeck:All`, the flag the first pass removes on purpose.

## Third pass: sideboard cards the AI never cast (2026-12-26)

Patch: `patches/forge-sideboard-cards-ai.patch`, applied last. It includes `HeldSideboardCardsAiTest` (5 tests, 4 fail
without the patch; the fifth checks that a wipe that hurts the AI more still waits).

Casts out of copies seen, 40 games per AI setting against Selesnya Ouroboroid, with test lists that main-deck extra copies
(`results/held_cards/`):

| Card | Cause | Fix | default | Monte Carlo |
|---|---|---|---|---|
| Day of Black Sun | the script first notes the creatures, a step the AI never starts a spell with, then destroys the noted ones, of which there are none while it is deciding | judge the whole spell, with the X that gains most | 0 of 37 -> 32 of 36 | 0 of 39 -> 27 of 46 |
| Vicious Rivalry | X was always the most the AI could pay, here all of its life, so the cost check refused it | the X that gains most, counting the life; keeps at least 5 life | 0 of 28 -> 10 of 27 | 0 of 22 -> 8 of 23 |
| Maelstrom Pulse | judged as a wipe that must win by 200 points, and refused in the second main phase | judged as removal for one good permanent, plus its namesakes | 2 of 22 -> 21 of 28 | 0 of 23 -> 21 of 25 |
| Q, Stacking the Deck | its enters trigger starts with a shuffle, which the AI rejects as pointless | a shuffle that leads to something else is fine | 0 of 13 -> 15 of 21 | 0 of 23 -> 12 of 29 |

In the logs the wipes take two or more creatures nearly every time and Rivalry pays 1 to 4 life. Still open: the AI never
used the ability Q gives the exiled card ("exile a card from your hand: copy it"), so Q is played as little more than a 4/4.

The X choice applies to every untargeted spell that destroys things with mana value X or less, and the
second-main-phase change to every sorcery that picks a target and then harms it. Win rates of these test lists are not
meaningful.

## How to reproduce

    cd forge && git checkout 33d18006
    git apply ../mtgsim/forge-forced-starting-player.patch ../mtgsim/patches/forge-ai-meta-cards.patch ../mtgsim/patches/forge-cardscripts.patch ../mtgsim/patches/forge-landfall-ai.patch ../mtgsim/patches/forge-sideboard-cards-ai.patch
    # build as in README, then:
    MTGSIM_TRACE=/tmp/trace python3 simulate.py decks/azorius_momo.dck decks/mono_green_landfall.dck -n 400 -w 4 --seed 7
    python3 tools/audit_logs.py /tmp/trace                      # per-card behaviour counts
    (cd run && java -cp ../runner/classes:../forge.jar mtgsim.MulliganProbe ../decks/azorius_momo.dck 400)  # keep rate by land count

Note: card scripts are read from `run/res` at run time, not from the jar, so the card-script patch must be applied to the
Forge checkout that `run/res` points at.

## Next steps for reliability

1. Send the mulligan, `KWChoice` and `Double` fixes upstream to Card-Forge; they are general bugs, not deck-specific.
2. Hold a mana open for Defend the Rider when casting creatures.
3. Add the audit to every new matchup: run 40 traced games, flag any main-deck card that is never cast or never activated.
