# Does Claude play Magic better than Forge's AI? (2026-12-26)

Question: would Claude make a better player for the simulator than Forge's own AI, does the model matter (Haiku, Sonnet, Opus),
and does a researched briefing on the deck and matchup help?

**Answer: a little better, and only in some kinds of decision.** Over 221 tricky positions, Claude's choices won about 1.5
percentage points more often per decision than Forge's (95% range -0.1 to +3.4). Opus, Sonnet and Haiku can't be told apart, and
the briefings didn't help. That is too small to justify full games played by Claude now. The positions where Claude gained most
point to faults in Forge's rules that can be fixed for free.

## The test
- 228 positions from fresh Forge games: Jund Sacrifice, Izzet Spellementals and Azorius Countersculpt, 14 matchups in all. A script
  picked them. Each has two to nine legal options, including the one Forge's rules make.
- Haiku, Sonnet and Opus each chose twice: once with card texts only, once with a briefing on how the deck plays, what matters in
  the matchup, and both deck lists. They never saw the opponent's hand or either library, or which option Forge chose.
- No Claude judged the answers. Every option was forced and the game played to the end by Forge's AI, 8 times, and 24 times where
  the first 8 were not all wins or all losses. Hidden cards were dealt again each time, the same way for every option. An option's
  score is its win rate.
- 7 positions are left out because some options could not be simulated.

## Results
Win-rate points gained per decision over Forge's choice. Forge's choices won 48.4%, a random option 47.0%.

| Player | Card texts only | With briefing | Effect of the briefing |
|---|---|---|---|
| Haiku | +1.6 (-0.1 to +3.7) | +1.3 (-0.5 to +3.4) | -0.3 (-1.3 to +0.5) |
| Sonnet | +1.6 (+0.2 to +3.5) | +0.9 (-1.1 to +3.0) | -0.7 (-1.8 to +0.2) |
| Opus | +1.9 (+0.4 to +3.7) | +1.6 (-0.3 to +3.6) | -0.4 (-1.4 to +0.7) |

- The comparison fixed in advance was each model *with* the briefing against Forge. None of those three is clearly above zero.
  Two of the three without it are, but with six comparisons that is weak evidence.
- Opus against Haiku: +0.3 (-0.5 to +1.1). Opus against Sonnet: +0.5 (-0.2 to +1.2).
- Most decisions didn't matter: Claude's option had the same win rate as Forge's in about three of four positions. Opus without a
  briefing did better than Forge in 36 and worse in 13.
- The best option by playouts beat Forge's by about +2.6 (+0.5 to +4.9), so there is not much more to gain one decision at a time.

| Kind of decision | Positions | Range over the six players |
|---|---|---|
| Blocks | 24 | +2.8 to +5.9 |
| Own main phase | 106 | +1.8 to +3.2 |
| Attacks | 38 | +0.4 to +0.8 |
| Responding on the stack | 39 | -1.5 to +0.6 |

(The other 14 are end-of-turn and after-blocks decisions, too few to report.)

| Claude's deck | Positions | All six players against Forge |
|---|---|---|
| Jund Sacrifice | 66 | +3.0 (+0.9 to +5.8) |
| Izzet Spellementals | 78 | +2.1 (-1.2 to +6.2) |
| Azorius Countersculpt | 77 | -0.4 (-2.6 to +1.6) |

## Where the gains came from
A few positions carry most of the average.
- **Sunderflock:** in two positions Forge cast Traumatic Critique or Eddymurk Crab when Sunderflock was castable. Casting Sunderflock
  won all 24 playouts in both, Forge's play 8% and 42%.
- **Early blocks with Jund against Mono-Red:** Forge didn't block, or blocked with too few creatures. The better block
  gained 29 and 38 points in two such positions, and 17 in a third.
- **Where Claude was worse:** in one position four of the six passed instead of countering with Get Out (21% against 88%). The other large
  losses were mostly main-phase plays with the Countersculpt deck against Mono-Green Landfall.

## What to do next
Fix the Sunderflock timing and the early-block rules in Forge's AI, then measure them with ordinary simulations. Those are single
examples so far, so check them on fresh games before trusting the size of the gain.

## Limits
- Forge's AI plays out the rest of each game. A plan it carries out badly, such as holding up a counterspell, can look worse than it
  is. This may hide some of Claude's skill and some of the value of the briefings, mostly with the Countersculpt deck.
- These are single decisions. A full game has many, and the test doesn't show how the gains add up.
- The positions come from games Forge's AI played, with three decks. Other decks may differ.
- The scoring was corrected twice after the models had answered, both times because of a fault in the simulator, and the second time
  after a first look at the results. The first correction let players act on the opponent's turn. The second stopped Forge from being
  scored too low when it waits for its second main phase, and it lowered Claude's lead. `position_test/METHOD.md` has both.
- 15 second-round results didn't match their original position, probably because Forge's per-decision time limit struck on a busy
  machine. They were thrown away and run again; all results used match.

## Files and how to repeat it
Everything is in `position_test/`: `METHOD.md` (rules), `INSTRUCTIONS.md` (what the players were told), `briefings/`, `positions/`,
`answers/`, `playouts/` and the scripts. `python3 score.py` there prints the numbers above, and `python3 look.py 10 16` lists the
biggest losses and gains.

The playouts come from `runner/src/mtgsim/PositionRunner.java` and `patches/forge-position-probe.patch`, which changes nothing in
ordinary games. From `run/`:

    java -cp ../runner/classes:../forge.jar mtgsim.PositionRunner dump deckA.dck deckB.dck 03v06 6 5 out.jsonl   # positions
    java -Xmx9g -cp ../runner/classes:../forge.jar mtgsim.PositionRunner queue jobs.txt outdir 3                  # playouts

`jobs.py` writes `jobs.txt`. With `POSITION_FREE=1`, `queue` plays Forge's own unforced continuation instead.
