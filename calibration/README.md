# Calibration: simulated win rates against real results

Answers two questions: how far is each deck's simulated win rate from its real one, and did the last change help?
The current answer is in [REPORT.md](REPORT.md).

    # after a change to the AI, the decks or the engine: run the gauntlet, then score it
    python3 meta/run_gauntlet.py meta/standard/gauntlet -n 24 -w 4 --out runs/my_change
    python3 calibration/score.py runs/my_change --label "what changed"            # --no-save to only look
    python3 calibration/score.py results/bo3.jsonl --bo3 --label "what changed"   # one best-of-3 match per line

    # after refreshing the decklists (meta/README.md): rebuild the real records, then the report
    python3 calibration/fetch_events.py data/standard_decks.jsonl -o data/standard_events.jsonl
    python3 calibration/real_records.py
    python3 calibration/score.py --report

    # real head-to-head results (MATCHUPS.md), and how well a run predicts them
    python3 calibration/pairings.py                     # needs: pip install numpy ortools
    python3 calibration/matchups.py
    python3 calibration/matchups.py --score runs/my_change

    python3 -m unittest calibration/test_calibration.py

`history.jsonl` keeps one line per scored run with each deck's simulated win rate, so the report can restate old runs
against newer real records. `real_records.json` holds the real side.

## The real side
Source: match records and tiebreakers of published MTGO lists plus the melee.gg events already in the decklist file.
MTGO publishes at most 32 lists per event. When more people played, the missing ones have losing records, which
does two things to the published records:

- **Everyone looks good.** Published lists win about 57% on average, so each list is compared with the average published
  list of the same event instead of with 50%.
- **Decks look alike.** A weak deck shows up only through its luckier pilots.

`real_records.py` works in three steps:

1. **What a list says about its deck.** Simulated Swiss events with known deck strengths, one set per event size, show how a
   true edge appears in what MTGO publishes: wins, losses, game win rate and both opponents' win rates. That gives each list
   an estimate and a weight. It includes the effect of Swiss pairing, so nothing is scaled up afterwards.
2. **Pilot or deck.** The same people enter most events, so pilots are estimated together with decks. Results of someone who
   does well with everything count less towards the deck.
3. **Age.** Lists from earlier 3-week periods count less, because win rates move. The result is for the latest period.

Two settings come from the data; `real_records.py --measure` re-estimates them:

| Setting | Used | Measured (2026-12-26) |
|---|---|---|
| Player skill spread | 0.25 logits, about 6 points | 0.26 |
| Drift of a deck per 3 weeks | 3.5 points | 2.9 (uncertain: 10 decks, one step) |

Checks: on 60 simulated seasons with known strengths the errors were as large as claimed (ratio 1.02), and a third smaller than with
the previous method on the same events (2.4 against 3.7 points). That test had no drift. The simulated events predict the
average win rate of published lists within 1.6 points in all 53 MTGO events.

## Head-to-head results
MTGO publishes pairings only for the top 8. In events where every player is published (32 or fewer), `pairings.py` works out
the Swiss rounds too: each player's tiebreakers are averages over their opponents to five decimals, which leaves one or a few
possible sets of opponents, and wins, losses, rounds and dropouts settle the rest. On 8 simulated events with known pairings it found
97.6% of the pairings, and 99.1% of the results it called certain were right. Bigger events have too many solutions.

[MATCHUPS.md](MATCHUPS.md) has the table. Most pairs have fewer than 20 matches, so read it as a whole:
`matchups.py --score` asks how well a run explains all of them together. The slope it prints is pulled towards 0 when a run has few games per
pair (roughly by a third at 12 matches), so compare runs of similar size.

## The simulated side
Win rate against the gauntlet, weighted by meta share with the mirror at 50%. Best-of-1 results are converted
per pairing to a best-of-3 match win rate, p²(3-2p), which ignores sideboarding. Best-of-3 runs need no conversion.

## Limits
- **Real records are small samples.** The 95% range is 4.4 to 7 points either way for the gauntlet decks. A gap smaller than
  the "95% noise" column says nothing about that deck.
- **The size of real edges rests on the skill spread.** Between 0.15 and 0.35 logits Izzet Spellementals moves from 54.0% to
  52.0% and Mono-Red Aggro from 44.4% to 42.4%; the other gauntlet decks move by at most 1.6 points.
- **Pilots differ.** Skill is taken out only as far as a player's results show it; skill with one particular deck is not.
- Real opponents include the 29% of the field outside the gauntlet; simulated ones don't.
- Correlation over 8 to 11 decks swings a lot by chance. Judge changes by the average gap and its range.
- To shrink the real-side noise further, more events are needed. Events more than 6 weeks old add little because of drift.
- melee.gg gives API access only to event organisers and their staff, and topdeck.gg needs an API key, so neither is fetched here.
