# Would a stronger AI player close the gap to real results? (2026-12-26)

Question: the simulator rates Jund Sacrifice and Izzet Spellementals far too low against Mono-Green Landfall, Mono-Red Aggro and
Selesnya Ouroboroid. `AGGRO_MISPLAYS.md` shows that Forge's own full-strength search helps whichever side has it. Does an even
stronger player bring simulated win rates closer to real ones?

**Answer: not this kind of player.** A prototype that looks further ahead plays no better than Forge's full-strength search, and
with it on both sides the two decks still win about as often as with the ordinary AI.

## The prototype
`patches/forge-ai-deep-playout.patch` extends Forge's Monte Carlo search. It is off unless asked for, so ordinary runs are unchanged.
- **Deep playouts:** each option is played on for several turns by both players (Forge's rules make the moves), not one.
- **Attacks look ahead too:** Forge scores an attack at the end of the AI's own turn; here the opponent's reply counts.
- **Blocks are searched:** Forge's search never considers them. In 8 traced games (one cut short) it looked at 12 blocks and kept Forge's choice every time.

Choose a player per deck with `tools/strength_test.py`, or with `MTGSIM_AI_A` and `MTGSIM_AI_B` for the other run scripts. The
names and settings are listed in `runner/src/mtgsim/PlayerSpec.java`, for example `deep:turns=4,blocks=1`.

## Results
Jund and Izzet against the three aggro decks, best-of-1, 20 games per pair, the same opening shuffles in every row:

| Jund and Izzet play with | Aggro decks play with | Jund and Izzet win | 95% range | Change from the first row |
|---|---|---|---|---|
| ordinary AI | ordinary AI | 24 of 119 (20%) | 14 to 28% | |
| Forge full-strength search | ordinary AI | 32 of 120 (27%) | 20 to 35% | +6 (-2 to +14) |
| prototype | ordinary AI | 32 of 119 (27%) | 20 to 36% | +7 (-1 to +15) |
| prototype | prototype | 29 of 120 (24%) | 17 to 33% | +3 (-5 to +12) |

In real events the two decks won 25 of 49 matches against these three (51%, 95% range 37 to 64%).

Earlier versions, stopped before 20 games per pair and compared with Forge's full-strength search on the games both played:

| Version | Difference in win rate |
|---|---|
| 6 turns ahead, result counts for 70% | -5 +/- 14 (39 games) |
| 4 turns ahead, result counts for 25%, no block search | +4 +/- 11 (52 games) |
| 1 turn ahead, for attacks as well | +2 +/- 4 (55 games) |
| Forge's search with twice the time | +2 +/- 4 (55 games) |

## How to read this
- **More search has stopped paying.** Doubling the time or looking further ahead makes no measurable difference.
- **The one-sided gain is smaller than first reported.** Forge's full-strength search won 48 of 120 here in `AGGRO_MISPLAYS.md` and
  32 of 120 in this test: 33% together, against 26% for the ordinary AI in the larger earlier sample.
- **A likely reason, not tested:** the playouts let Forge's rules play both decks, so the search judges a Jund or Izzet plan by how
  badly the rules carry it out. A player that learned from games, or rules written for these decks, would not share that limit.
- These games ran on the engine before PRs 18 to 21 (wasted plays, speed, held cards, opening hands). The searches are limited by time, so games
  can't be repeated exactly.
- Cost: about 30 seconds a game with the prototype on one side and 47 on both, against 2 with the ordinary AI.

## Recommendation
Don't build a full version of this player. Fixing single faults hasn't measurably closed the gap either (`AGGRO_MISPLAYS.md`,
`LANDFALL_EXCESS.md`). The cheapest test of the remaining idea is one deck: write rules for how Jund Sacrifice wants to win, and
see whether its win rate against the ordinary AI moves. If it doesn't, AI quality is probably not worth more work.

Raw games: `results/stronger_ai/games.jsonl`. Tables:

    python3 tools/strength_test.py --a 03,07 --b 04,06,10 --report --out results/stronger_ai/games.jsonl \
        --players default/default max/default deep:blocks=1/default deep:blocks=1/deep:blocks=1
