# Calibration: simulated win rates against real results

Answers two questions: how far is each deck's simulated win rate from its real one, and did the last change help?
The current answer is in [REPORT.md](REPORT.md).

    # after a change to the AI, the decks or the engine: run the gauntlet, then score it
    python3 meta/run_gauntlet.py meta/standard/gauntlet -n 24 -w 4 --out runs/my_change
    python3 calibration/score.py runs/my_change --label "what changed"            # --no-save to only look
    python3 calibration/score.py results/bo3.jsonl --bo3 --label "what changed"   # one best-of-3 match per line

    # after refreshing the decklists (meta/README.md): rebuild the real records, then the report
    python3 calibration/fetch_events.py data/standard_decks.jsonl --since 2026-12-05 -o data/standard_events.jsonl
    python3 calibration/real_records.py
    python3 calibration/score.py --report

    python3 -m unittest calibration/test_calibration.py

`history.jsonl` keeps one line per scored run with each deck's simulated win rate, so the report can restate old runs
against newer real records. `real_records.json` holds the real side.

## The real side
Source: match records of published MTGO lists plus two melee.gg events, the same lists as `meta/standard/META.md`.
MTGO publishes at most 32 lists per event. When more people played, the missing ones have losing records, which
does two things to the published records:

- **Everyone looks good.** Published lists win 56% on average, so each deck is compared with the average published
  deck of the same event instead of with 50%.
- **Decks look alike.** A weak deck shows up only through its luckier pilots. Simulated Swiss events with known deck
  strengths show how much of a deck's true edge survives: about 88% with 30 players, 57% with 39, 36% with 50 and 26% with
  65. Results are scaled back up by that share, and events with few missing lists count most.

As a check, the same simulated events predict the average win rate of published lists for each event size. The prediction is
within about 3 points of the actual figure in every MTGO event, and usually a little high because it has no players dropping out.

## The simulated side
Win rate against the gauntlet, weighted by meta share with the mirror at 50%. Best-of-1 results are converted
per pairing to a best-of-3 match win rate, p²(3-2p), which ignores sideboarding. Best-of-3 runs need no conversion.

## Limits
- **Real records are small samples.** The 95% range is about 7 points either way for the most played decks and 16 for
  Azorius Countersculpt. A gap smaller than the "95% noise" column says nothing about that deck.
- **The size of real edges rests on one assumption**, how much player skill varies (`--skill-sd`, default 0.35 logits).
  Across a plausible range (0.2 to 0.6) Izzet Spellementals moves between 61.0% and 63.5% and Mono-Red Aggro between 37.9%
  and 34.9%; the other gauntlet decks move by about 1 point or less.
- **Pilots differ.** If better players favour a deck, its record rises for reasons the simulator can't show.
- Real opponents include the 29% of the field outside the gauntlet; simulated ones don't.
- Correlation over 8 to 11 decks swings a lot by chance. Judge changes by the average gap and its range.
- To shrink the real-side noise, use a longer window of events. More simulated games shrink the other side.
