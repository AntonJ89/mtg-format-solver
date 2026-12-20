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
| Mightform Harmonizer (Monte Carlo AI) | **unreliable** | Under Monte Carlo only a third of Harmonizer triggers happen before combat (0.20 of 0.61 per game); the MC AI often plays its land in main phase 2, wasting the double-power. The default AI is fine (~54% before combat, target attacks 78–85%). |
| Ba Sing Se | partly fixed | Earthbend now waits for development, but the land choice (`getBestLandToAnimate`) spreads counters over new lands instead of growing one, exposing more lands to removal and wraths. Earthbent lands attack about once a game. Not checked against expert play. |
| Defend the Rider | weak | 83% of casts take the 1/1 Pilot mode (105 of 127); the AI rarely holds it to protect a creature from removal (Erode). |
| Fetchlands + Icetill Explorer | unverified | The AI does replay lands from the graveyard, but how well it loops fetchlands with Icetill was not measured. |
| Springleaf Drum | works, unrated | Now cast and used; the AI may tap a creature it wanted to attack or block with. |
| Practiced Offense | works, unrated | Cast on itself every time; the choice of double strike vs lifelink uses generic logic; may be cast with only one creature out. |
| Low-life tap-outs | not addressed | General AI behaviour (README), not card-specific. |

Cards with no issue seen in the logs: Momo, Sage of the Skies, Steamcore Scholar, Quantum Riddler (incl. warp),
Starfield Shepherd, Daydream, Erode, Seam Rip, The Wondrous Wasp, Guiding Hydra, the Azorius lands, Llanowar Elves,
Sazh's Chocobo, Carnivorous Cultivator / Enroot, Mossborn Hydra, Earthbender Ascension, Sapling Nursery, Keen-Eyed Curator,
Surrak, Lumbering Worldwagon (crewed and attacked 25 times in 400 games), Demolition Field (casts and targets look sensible; play quality not judged move by move).

## How to reproduce

    cd forge && git checkout 33d18006
    git apply ../mtgsim/forge-forced-starting-player.patch ../mtgsim/patches/forge-ai-meta-cards.patch ../mtgsim/patches/forge-cardscripts.patch
    # build as in README, then:
    MTGSIM_TRACE=/tmp/trace python3 simulate.py decks/azorius_momo.dck decks/mono_green_landfall.dck -n 400 -w 4 --seed 7
    python3 tools/audit_logs.py /tmp/trace                      # per-card behaviour counts
    (cd run && java -cp ../runner/classes:../forge.jar mtgsim.MulliganProbe ../decks/azorius_momo.dck 400)  # keep rate by land count

Note: card scripts are read from `run/res` at run time, not from the jar, so the card-script patch must be applied to the
Forge checkout that `run/res` points at.

## Next steps for reliability

1. Send the mulligan, `KWChoice` and `Double` fixes upstream to Card-Forge; they are general bugs, not deck-specific.
2. Make MC play lands before combat when a landfall payoff is out.
3. Add the audit to every new matchup: run 40 traced games, flag any main-deck card that is never cast or never activated.
