# Scoring rules, fixed 2026-12-26 before any model saw a position
1. Positions come from fresh Forge AI games (seed 5), sampled by script (sel.py) with quotas per matchup and decision type. Nobody hand-picks or drops them.
2. The options are the ones Forge's own search lists, always including the play Forge's rules make. Letters are shuffled; players are not told which one Forge chose.
3. "Best play" is not judged by Claude. Each option is forced, then the game is played to the end many times by Forge's rule-based AI on both sides, with the opponent's hand and both libraries redealt each time (the same deals for every option). An option's score is its win percentage.
4. A player's score is the mean, over positions, of the win percentage of its option minus that of Forge's option. Main comparison: each model with briefing against Forge. Second: with minus without briefing. 95% ranges by bootstrap over games.
5. Also reported: the same on positions where the options clearly differ (best minus worst at least 15 points in one half of the deals, scored on the other half), and per decision type.
6. Options that cannot be simulated in all deals are dropped from scoring; a model that picked one is scored as missing for that position, for all players.
7. Known bias: Forge's AI plays out the rest of every game, so plans it carries out badly (holding a counterspell, for example) can be underrated.

## Correction to rule 3, 2026-12-26 23:57 UTC, after the models had answered
The first playouts used Forge's search simulator, which never lets anyone act on the other player's turn. That made counterspells and other held-up instants worthless, so those results were thrown away. Playouts now hand the copied position to Forge's ordinary game loop, exactly as in normal simulated games. The change was made because of that fault, seen in positions where every option lost every time; the positions, options, answers and scoring formula are unchanged. "Cast nothing more this turn" now means just that: the AI passes for the rest of the turn.
Playouts: 8 deals per option for every position, then more deals for positions where the first 8 were not all wins or all losses.

## Correction to Forge's own score, 2026-12-27 00:32 UTC, after a first look at the results
Forge often passes in the first main phase and casts in the second. Its option 0 then reads "Cast nothing more this turn", which forces it to skip the second main phase too, so Forge was scored too low (47 of 107 main-phase positions). For those positions Forge is now scored by a playout in which nothing is forced and its rules simply go on. A player who picks "Cast nothing more" still gets the forced version, as the wording says.

## Re-run of 17 second-round positions, 2026-12-27, about 01:30 UTC
15 second-round results came from a replay that had drifted from the original position (found by the position check) and 2 were unfinished. They were discarded and run again with fewer games at once; every result now matches.
