# mtgsim: Bo1 matchup simulator prototype (Forge AI vs Forge AI)

Plays N independent Bo1 games between two decklists using the open-source Forge engine
(github.com/Card-Forge/forge, GPL-3.0) with its AI on both sides. Play/draw alternates
strictly (even game index = deck A on the play). Reports win rate overall, on the play,
on the draw, and the general play advantage, each with a 95% Wilson interval.

## Layout
- `simulate.py` : driver. Plays N games on all cores, aggregates JSONL, prints Wilson CIs.
- `forge_server.py`, `runner/src/mtgsim/SimServer.java` : the one Forge process that all games of a run share (see "Speed").
- `runner/src/mtgsim/MatchupRunner.java` : plays games via Forge's Java API, one JSON line per game
  (winner, who was on the play, turns, ms, status, life totals).
- `patches/forge-ai-meta-cards.patch`, `patches/forge-cardscripts.patch` : AI and card-script fixes for the test decks' cards
  (mulligan deck classification, Springleaf Drum, Practiced Offense, Mightform Harmonizer, Ba Sing Se, fetchland timing).
  See `ENGINE_RELIABILITY.md` for what each fixes, the before/after numbers, and the cards that are still unreliable.
- `simulate_bo3.py`, `runner/src/mtgsim/MatchRunner.java` : best-of-3 matches with sideboarding (see "Best of 3").
- `sideboard.py`, `sideboards/standard.json` : the sideboard plans, and tools to view and check them.
- `tools/plan_value.py` : measures whether each sideboard plan raises the win rate.
- `tests/` : `python3 -m unittest discover tests`.
- `patches/forge-landfall-ai.patch` : second pass for the landfall deck (Harmonizer, Ba Sing Se, Defend the Rider, Icetill Explorer),
  applied after the two above.
- `patches/forge-ai-control-cards.patch` : makes the AI cast five cards it never cast (Countersculpt, Jace's Machinations, Salt Vampire,
  Seasoned Cryomancer, Meltstrider's Resolve), applied after those. See `CONTROL_CARDS.md`.
- `patches/forge-sideboard-cards-ai.patch` : Day of Black Sun, Vicious Rivalry, Maelstrom Pulse and Q, Stacking the Deck; applied after those.
- `patches/forge-ai-wasted-cards.patch` : four plays that threw away cards, mana or life (Lively Dirge, Stoke Genius, Lander Token,
  Obsessive Pursuit); applied after those. See `AGGRO_MISPLAYS.md`.
- `patches/forge-speed.patch` : no change to how games play. Lets several games share a process without seeing each other's ids and
  cached results (`GameScope`), and speeds up the busiest lookups (replacement effects, static abilities, card types).
- `patches/forge-removal-and-mulligan-ai.patch` : opening hands of tempo decks, and removal against creatures that grow with every
  land; applied last. See `LANDFALL_EXCESS.md`.
- `runner/src/mtgsim/StateTracer.java`, `tools/misplays.py` : with `MTGSIM_STATE=1` traced logs also hold both players' hands and boards,
  and `misplays.py` counts blocks, races, discards and unspent mana that were plainly worse than another play.
- `MTGSIM_AI_A`, `MTGSIM_AI_B` : pick each side's AI for `simulate.py`: `off` (heuristics), `mc`, `max` (Monte Carlo at full strength),
  `hybrid` or `full` (Forge's simulation AIs). Unset leaves Forge's default.
- `patches/forge-ai-held-main-deck-cards.patch` : Nurturing Pixie, Jeskai Revelation, Together as One and Settle the Wreckage; applied last.
  See `HELD_CARDS.md`.
- `patches/forge-ai-deep-playout.patch` : an experimental stronger AI player, off by default, and `tools/strength_test.py`, which pits AI
  strengths against each other. It plays no better than Forge's full-strength search; see `STRONGER_AI.md`.
- `CLAUDE_PLAYER.md`, `position_test/`, `runner/src/mtgsim/PositionRunner.java`, `patches/forge-position-probe.patch` : test of Claude
  as the player on 228 logged positions, scored against Forge's AI. The patch is off in ordinary games.
- `real_games/`, `runner/src/mtgsim/TurnRunner.java` : positions from AJ's real Arena games (Hammer deck, Explorer), played by Forge's AI and
  compared with what the players did. See `real_games/README.md`.
- `pioneer/` : test of Forge's AI on Pioneer combo decks (Quintorius, Colossus Hammer): decks, results and `combo_audit.py`, which counts
  how often a combo was available and taken. Separate from the Standard setup.
- `patches/forge-pioneer-combos-ai.patch` : Quintorius discover chains and heavy equipment (Colossus Hammer) for the default AI; applied last.
  No effect on the Standard decks. See `pioneer/README.md`.
- `tools/audit_logs.py` : counts per-card AI behaviour (casts, earthbends, fetch cracks, Harmonizer targets, mulligans)
  from game logs written with `MTGSIM_TRACE=<dir>`.
- `calibration/` : scores simulated win rates against real MTGO match records and tracks the gap after every change.
  Latest score: `calibration/REPORT.md`. Real head-to-head results: `calibration/MATCHUPS.md`.
- `runner/src/mtgsim/MulliganProbe.java` : asks the AI to keep or mulligan random opening hands and prints the keep rate by land count.
- `forge-forced-starting-player.patch` : 16-line patch to Forge (GameRules + GameAction) adding
  `setForcedStartingPlayer(i)`, needed because Forge's AI always chooses to play first after a random coin flip.
- `decks/*.txt` (plain list) and `decks/*.dck` (Forge format).
- `results/` : raw JSONL and summaries from the runs below.

## Setup (Linux, JDK 17+, Maven)
`tools/setup_engine.sh` does all of the build below in one go. It uses the Forge commit in `patches/FORGE_COMMIT` and the patch
order in `patches/series`; add new patches there. By hand:

    git clone --depth 1 https://github.com/Card-Forge/forge.git && cd forge
    git apply ../mtgsim/forge-forced-starting-player.patch ../mtgsim/patches/forge-ai-meta-cards.patch ../mtgsim/patches/forge-cardscripts.patch ../mtgsim/patches/forge-landfall-ai.patch ../mtgsim/patches/forge-ai-control-cards.patch ../mtgsim/patches/forge-sideboard-cards-ai.patch ../mtgsim/patches/forge-ai-wasted-cards.patch ../mtgsim/patches/forge-speed.patch ../mtgsim/patches/forge-ai-held-main-deck-cards.patch ../mtgsim/patches/forge-removal-and-mulligan-ai.patch
    mvn -B -q -T 4 -pl forge-gui-desktop -am -DskipTests -Dcheckstyle.skip package     # ~3 min first time
    cp forge-gui-desktop/target/forge-gui-desktop-*-jar-with-dependencies.jar ../mtgsim/forge.jar
    cd ../mtgsim && mkdir -p run && ln -sfn ../forge/forge-gui/res run/res
    mkdir -p runner/classes && javac -cp forge.jar -d runner/classes runner/src/mtgsim/*.java
    python3 simulate.py decks/azorius_momo.dck decks/mono_green_landfall.dck -n 200 -w 4 [--mc on]

Forge commit tested: 080a311d (2026-12-18) for the first table below; 33d18006 (2026-12-19) for the reliability audit.

## Best of 3
    python3 simulate_bo3.py meta/standard/gauntlet/02_azorius_momo.dck meta/standard/gauntlet/04_mono_green_landfall.dck -n 100
    python3 meta/run_gauntlet.py meta/standard/gauntlet --bo3 -n 16 -j 4 -w 1 --out runs/gauntlet_bo3
    python3 sideboard.py show deck.dck opponent.dck        # the swaps for one matchup
    python3 sideboard.py check meta/standard/gauntlet --forge-res run/res

- **Play or draw.** The die roll alternates between the decks for game 1; after that the loser of the previous game
  chooses. Each deck's choice is `on_choice` in the plans file (all "play" now). A drawn or timed-out game is replayed
  with the same player choosing, up to 5 games.
- **Sideboarding.** `sideboards/standard.json` has a plan for every pair of gauntlet decks: `in` and `out` are priority
  lists, `why` is the reason. An optional `"play"` or `"draw"` object replaces either list for that seat. Both decks
  use their plan for games 2 and 3; there is no re-sideboarding between games 2 and 3 beyond the seat.
- **Changed lists.** Plans are found by deck name (`Name=` in the .dck). Cards a list doesn't have are skipped and the
  main deck keeps its size, so tuned lists work without edits. A matchup with no plan, mirrors included, uses Forge's
  own sideboarding and says so. After refreshing the gauntlet, run `sideboard.py check`.
- **`never_cast`.** Cards the AI holds all game. The plans want them, but they stay in the sideboard until they are
  removed from this list. `tools/card_audit.py` on a best-of-3 run also lists the sideboard cards that were seen.
- **Repeatable.** Every match has its own seed, so the same match number gives the same result however many workers run it.
- Output: one JSON line per match with `winner`, `wins_a`, `wins_b` and the full `games`, so tools that read
  `winner` from single-game results also work on match results.

**Results (2026-12-26, default AI, Forge 33d18006 with all six patches).**
- Best-of-3 round robin of the 11-deck gauntlet, 12 matches per pair (660 matches, 1,608 games, no errors or timeouts):
  [matrix](runs/gauntlet_bo3_fixed_ai/matrix.md), [card audit](runs/gauntlet_bo3_fixed_ai/AUDIT.md), raw matches in
  `runs/gauntlet_bo3_fixed_ai/<pair>/results.jsonl` (`deck_a`, `deck_b`, `winner`). Meta-weighted match win rates run
  from Mono-Green Landfall 88%, Selesnya Ouroboroid 70% and Mono-Red Aggro 68% down to 4c Control 32% and Jund Sacrifice 26%.
- `runs/gauntlet_bo3` is the same run before `forge-ai-control-cards.patch` and `forge-sideboard-cards-ai.patch`. The clear
  change is Azorius Countersculpt: 32 of 120 matches won before, 56 of 120 after.
- Do the plans help? Measured one deck at a time against unsideboarded opponents with `tools/plan_value.py`, on the earlier
  8-deck gauntlet: +5.4 points per game on average (95% interval +/- 3.1), from -1 (Landfall) to +12 (Azorius Momo).
  Details in `results/bo3/`. The lists, plans and AI have changed since; re-run it to judge the current plans.
- Compare plans with `plan_value.py`, not with game 1 against games 2 and 3: both decks sideboard in those games.

## Test matchup (lists from MTGGoldfish, 2026-12-17/18 MTGO Challenges)
Azorius Momo (ejk, 4th, Challenge 32 Dec 18) vs Mono-Green Landfall (Davidowiz, 3rd, Challenge 16 Dec 17).

| AI setting | games | Momo win % | 95% Wilson CI | Momo on play | Momo on draw | wall time (4 cores) |
|---|---|---|---|---|---|---|
| default heuristic AI | 200 | 53.0% | 46.1 to 59.8% | 59.0% | 47.0% | 180 s (0.9 s/game) |
| Flat Monte Carlo AI (`--mc on`) | 100 | 39.0% | 30.0 to 48.8% | 42.0% | 36.0% | 261 s (2.6 s/game) |

**Update 2026-12-20 (engine reliability audit, Forge 33d18006):** with the patches, Momo wins 50.0% (default AI, 400 games)
and 51.0% (Monte Carlo, 200 games). Each deck had been handicapped by roughly 16 points and the two cancelled out:
Azorius-side fixes alone give Momo 67%, Mono-Green-side fixes alone give 35%. Details in `ENGINE_RELIABILITY.md`.

## Findings
**Speed.** A 220-match best-of-3 round robin (`run_gauntlet.py --bo3 -n 4 -j 4 -w 1`, 535 games) takes 3 min 33 s on 4
cores, about 9,000 games/hour. It took 16 min 56 s before all games of a run shared one Forge process and
`patches/forge-speed.patch`; the logs of all 535 games are identical. Loading Forge takes about 7 s and the first games
of a fresh JVM are several times slower than later ones, so one long run is quicker than many short ones. The Monte
Carlo AI and `tuning/` still use one process per worker, so they gain little. The same seed gives the same game, except
when the AI runs into its 5-second thinking limit on a huge board (seen in Mono-Green Landfall vs Lifegain).

**The AI setting moves the answer more than the CI width.** Default AI says Momo 53%, Monte Carlo AI says 39%.
Results measure "how these decks perform when Forge plays them", not human-level play. Any solver
built on this needs to report which AI it used and should be calibrated against real match data
(e.g. 17lands-style or MTGO league results) before trusting absolute numbers.

**AI quality issues seen in logs.**
- Mightform Harmonizer: AI can't evaluate "double power" pumps (`SVar 'Double' not defined` warnings every game); likely misplays it.
- Mono-Green sinks 3 to 5 mana into Ba Sing Se earthbend each turn instead of developing, sometimes targeting Ba Sing Se itself, and rarely attacks with earthbent lands.
- Fetch-style lands (Escape Tunnel, Fabled Passage) cracked immediately on turn 1, wasting landfall value.
- Mulligans are AI-scored; Forge AI always chooses to play first.
- Taps out main phase 2 leaving no blockers at low life.

## Next steps
1. **Bo3:** done, see "Best of 3" above.
2. **Meta data:** done and refreshed weekly (`meta/refresh.py`), see `meta/README.md`: fetcher (mtgo.com or its GitHub mirror), archetype labelling + clustering, meta share table, 8-deck gauntlet, round robin and per-card audit. The five never-cast cards it flagged are fixed, see `CONTROL_CARDS.md`.
3. **Deck tuning:** done for one-for-one swaps, see `tuning/README.md`: tries card swaps that real lists support, replays the
   meta-weighted gauntlet with shared shuffles, and keeps a swap only if fresh games prove it better. Next: re-run after each AI fix, and tune the other decks.
4. **Engine reliability:** first pass done for the two test decks (`ENGINE_RELIABILITY.md`). Repeat the traced-game audit
   (`MTGSIM_TRACE` + `tools/audit_logs.py`) for every new meta deck and flag any main-deck card that is never cast or activated.
