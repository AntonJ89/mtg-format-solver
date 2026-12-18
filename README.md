# mtgsim: Bo1 matchup simulator prototype (Forge AI vs Forge AI)

Plays N independent Bo1 games between two decklists using the open-source Forge engine
(github.com/Card-Forge/forge, GPL-3.0) with its AI on both sides. Play/draw alternates
strictly (even game index = deck A on the play). Reports win rate overall, on the play,
on the draw, and the general play advantage, each with a 95% Wilson interval.

## Layout
- `simulate.py` : driver. Splits N games across parallel JVM workers, aggregates JSONL, prints Wilson CIs.
- `runner/src/mtgsim/MatchupRunner.java` : plays games via Forge's Java API, one JSON line per game
  (winner, who was on the play, turns, ms, status, life totals).
- `forge-forced-starting-player.patch` : 16-line patch to Forge (GameRules + GameAction) adding
  `setForcedStartingPlayer(i)`, needed because Forge's AI always chooses to play first after a random coin flip.
- `decks/*.txt` (plain list) and `decks/*.dck` (Forge format).
- `results/` : raw JSONL and summaries from the runs below.

## Setup (Linux, JDK 17+, Maven)
    git clone --depth 1 https://github.com/Card-Forge/forge.git && cd forge
    git apply ../mtgsim/forge-forced-starting-player.patch
    mvn -B -q -T 4 -pl forge-gui-desktop -am -DskipTests -Dcheckstyle.skip package     # ~3 min first time
    cp forge-gui-desktop/target/forge-gui-desktop-*-jar-with-dependencies.jar ../mtgsim/forge.jar
    cd ../mtgsim && mkdir -p run && ln -sfn ../forge/forge-gui/res run/res
    mkdir -p runner/classes && javac -cp forge.jar -d runner/classes runner/src/mtgsim/MatchupRunner.java
    python3 simulate.py decks/azorius_momo.dck decks/mono_green_landfall.dck -n 200 -w 4 [--mc on]

Forge commit tested: 080a311d (2026-12-18).

## Test matchup (lists from MTGGoldfish, 2026-12-17/18 MTGO Challenges)
Azorius Momo (ejk, 4th, Challenge 32 Dec 18) vs Mono-Green Landfall (Davidowiz, 3rd, Challenge 16 Dec 17).

| AI setting | games | Momo win % | 95% Wilson CI | Momo on play | Momo on draw | wall time (4 cores) |
|---|---|---|---|---|---|---|
| default heuristic AI | 200 | 53.0% | 46.1 to 59.8% | 59.0% | 47.0% | 180 s (0.9 s/game) |
| Flat Monte Carlo AI (`--mc on`) | 100 | 39.0% | 30.0 to 48.8% | 42.0% | 36.0% | 261 s (2.6 s/game) |

## Findings
**Speed.** About 8 s JVM start-up per worker, then 1 to 5 s per game (median 2.5 s, worst 15 s) with the default AI.
4 cores give about 4,000 games/hour. Monte Carlo AI is about 3x slower. No crashes or timeouts in 300 games.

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
1. **Bo3:** Forge already has `GameRules.setAISideboardingEnabled`; its AI sideboarding is generic. Better: supply per-matchup sideboard plans (in/out lists) and apply them between games; loser chooses play/draw.
2. **Meta scraping:** MTGGoldfish and mtgdecks block automated fetching (robots.txt). Options: MTGO official decklists on mtgo.com, Melee.gg, or a paid/partner API. Need archetype clustering to turn lists into a meta share table.
3. **Deck generation:** start with local search: swap N cards from the sideboard/card pool, re-sim vs a meta-weighted gauntlet, keep improvements (needs ~1–2k games per candidate for ±2–3% CIs, so parallel cloud workers).
4. **Engine reliability:** audit each meta card for AI support (`AI:RemoveDeck` flags in card scripts, SVar warnings) and flag matchups that rely on poorly-played cards.
