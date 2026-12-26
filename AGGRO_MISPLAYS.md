# Why the AI loses too much against aggro (2026-12-26)

Question: the simulator rates Mono-Red Aggro, Mono-Green Landfall and Selesnya Ouroboroid far too high, and Jund Sacrifice and
Izzet Spellementals far too low. Does the AI defend badly, and is patching Forge's AI enough?

Basis: 240 traced best-of-1 games, Jund and Izzet against each of the three aggro decks (40 per pair), with all patches up to
`forge-sideboard-cards-ai.patch`. Counts come from `tools/misplays.py` and the logs.

## What the logs show
- **Clearly bad blocks are rare.** A free creature that could have blocked safely stayed out of combat in 16 of the 240 games, and
  4 games were lost with an untapped creature whose chump block would have kept the player alive. For Izzet, most enemy
  attacks (114 of 185) met no creature at all.
- **Losing races by attacking:** in 9 games the attackers would have survived the turn at home as blockers.
- **Wasted plays**, all fixed in `patches/forge-ai-wasted-cards.patch`:

| Play | Before (240 games) | After (11-deck run, 1,320 games) |
|---|---|---|
| Stoke Genius cast with 3 or more cards still in hand, discarding them | 55 of 60 casts | 0 of 3 casts |
| Lively Dirge cast only to put a card into the graveyard | 29 of 74 casts | 0 of 162 casts |
| Lander Token paid for in the AI's own upkeep, before its spells | 76 of 86 uses | 0 of 121 uses |

  The fourth fix makes blocking decisions count the life Obsessive Pursuit takes in the AI's next upkeep. Seven Jund losses
  ended on Jund's own turn.

## Fixing them did not change the win rate
| Jund and Izzet against the three aggro decks | Wins | 95% range |
|---|---|---|
| Before, two seeds | 127 of 480 (26%) | 23 to 31% |
| With fixes, two builds (each also had other changes that were dropped) | 125 of 480 (26%) | 22 to 30% |

The dropped changes held attackers back when losing the race, took even trades when behind, and preferred damage over bounce. They
showed no gain, so they are not in the patch. The average gap to real results over all 11 decks did not measurably change either:
see "Four wasted-play fixes" in `calibration/REPORT.md`.

## A stronger search helps whichever side has it, and little else
Forge's Monte Carlo search per side (`MTGSIM_AI_A`, `MTGSIM_AI_B`), 120 games each, both sides with the fixes:

| Who searches | Jund and Izzet win |
|---|---|
| Nobody | 26% |
| Jund and Izzet, full strength (`max`) | 40% (32 to 49%) |
| Aggro decks, full strength | 12% (7 to 19%) |
| Both, full strength | 27% (20 to 35%) |
| Both, normal strength (`mc`, without the fixes) | 18% (12 to 25%) |

The 40% was partly luck: a repeat gave 32 of 120, so 33% for the two together (`STRONGER_AI.md`).

**All 11 decks with full-strength search on both sides** (12 games per pair, 660 games, the build with the four fixes):

| Run | Average gap to real results | Jund and Izzet against the three aggro decks |
|---|---|---|
| Ordinary AI | 16.5 points | 34 of 144 (24%) |
| Full-strength search on both sides | 14.9 points | 18 of 72 (25%) |

The change in the gap is -1.6 points (-5.0 to +1.7), so no measurable change, at about 31 seconds a game instead of 4. Landfall (82%
simulated, 54% real), Selesnya (83%, 46%), Mono-Red (72%, 44%) and 4c Control (20%, 53%) are still far off. The order of the decks
is no closer to the real one either (correlation -0.21, against -0.14).

This run is not in `calibration/history.jsonl`, because the rows there compare engine versions with the ordinary AI. To print its score:

    python3 calibration/score.py results/aggro_misplays/gauntlet_max.jsonl --label "Full-strength search" --no-save

Nine games hit the 120-second limit. The runner recorded such games as wins for player A; it now records a draw. Those nine were
replayed with a 900-second limit and are marked `replayed`. No other stored run has a timed-out game. The build predates the opening-hand
fix (PR 21), so Izzet still threw back too many two-land hands here.

## Recommendation
**Neither keep patching single misplays nor build a deeper search.** Both were measured on all 11 decks and neither moved the
simulator measurably closer to real results. What is left untested is a player that knows what each deck is trying to do. Test that on a
few decks first, and only build it out if Jund's or 4c Control's win rate moves clearly towards the real one. Patches are still
worth making for plain faults that show up in the logs, such as a card that is never cast.

Raw games: `results/aggro_misplays/`. The search has a wall-clock budget, so those runs can't be reproduced exactly.
