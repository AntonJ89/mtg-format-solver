# Weekly refresh: what to do

The scheduled run follows this page. It also works by hand.

1. Start a branch from the latest `main`.
2. `pip install numpy ortools` (the head-to-head records need them), then `python3 meta/refresh.py` (on a fresh machine it first builds the engine with `tools/setup_engine.sh`). The log goes to
   stderr and the report to `meta/standard/weekly/REPORT.md`. If it stops with an error, fix the cause; don't commit half a run.
3. Read REPORT.md and `git diff --stat`, and check that:
   - nothing under "Problems in this run" makes the numbers wrong. One or two missing events are fine, mtgo.com sometimes has none of
     an event's lists. A stale mirror is not.
   - the share changes are believable. A deck that jumps or vanishes may just have been relabelled: look at the cluster and rule
     conflict sections of META.md.
4. **New gauntlet deck:** write its best-of-3 plans in `sideboards/standard.json`, both its own and every other deck's plan against
   it, in the style of the plans there. A deck with a new list may also need changes. `python3 sideboard.py check meta/standard/gauntlet --forge-res run/res`
   must find a plan for every pair.
5. **New card flags:** read the card's script in `run/res/cardsfolder` and say in one line why the AI doesn't play it, if the
   script shows it. Don't fix the AI in this run.
6. Run `python3 -m unittest meta/test_refresh.py` and `python3 -m unittest discover tests`, then commit everything the
   refresh changed, `data/` and `calibration/` included, and open a pull request with the gauntlet changes, the biggest share moves and the new flags.

What the refresh decides by itself is in the docstring of `meta/refresh.py`. The limits are constants at the top of that file.
Old results in `runs/` and `results/` belong to the gauntlet they were played with; the refresh doesn't replay them.
