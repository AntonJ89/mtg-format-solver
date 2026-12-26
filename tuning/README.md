# Deck tuning against the meta

`tune.py` swaps cards in a deck, replays the gauntlet with each version, and keeps a swap only if fresh games prove
it better. Every win rate is weighted by the meta shares in `meta/standard/gauntlet/gauntlet.json`.

    # what would be tried, and how many games it takes
    python3 tuning/tune.py meta/standard/gauntlet/02_azorius_momo.dck --archetype "Azorius Momo" --dry-run
    # run it (stop and restart freely: finished games are kept in <out>/games.jsonl)
    python3 tuning/tune.py meta/standard/gauntlet/02_azorius_momo.dck --archetype "Azorius Momo" --out runs/tune_momo
    # or test your own ideas
    python3 tuning/tune.py my_deck.dck --swap "1 Erode > 1 Get Lost" --swap "2 Plains > 1 Island, 1 Fabled Passage"

Set up Forge as in the top-level README and compile both runners:
`javac -cp forge.jar -d runner/classes runner/src/mtgsim/*.java`. The report goes to `<out>/TUNE.md` and
`tune.json`, and an improved deck to `<out>/<deck>_tuned.dck`.

## Method
1. **Candidates.** One-for-one swaps that real lists support: a card is cut only if at least 8% of the archetype's
   lists play fewer copies, and added only if at least 8% play more (`--min-play`). Lands swap with lands and spells
   with spells unless `--allow-land-count` is set. `--add CARD` tries any other card, `--swap` replaces the
   generated list. The 16 best supported go in (`--max-candidates`).
2. **Same games for every version.** The opening shuffle permutes deck slots, not cards, and the seeds are shared,
   so two versions get identical draws except where the swapped slot turns up. Comparing game by game removes most
   of the luck that two separate runs would add.
3. **Skipping.** If the swapped slot never leaves the library, both versions usually play the same game move for
   move, and it need not be replayed. This is not always so: Forge's AI also looks at what is left in its library.
   So 10 such games per swap are really played (`--probe`), and one difference is enough to replay every game of
   that swap. The "Replayed" column shows which case applied.
4. **Screening.** All candidates play a few games, the better half plays twice as many, and so on down to two.
5. **Confirmation.** The leader plays `--confirm` games with seeds the screening never used. It is kept only if the
   whole 95% interval is above zero. The screening number of a leader is biased upwards and decides nothing.
   With `--rounds N` a proven swap becomes the new starting deck and the search repeats.

## Limits
- **It tunes for Forge's AI, not for people.** Cards the audit flags as never or rarely used are not swapped in, but
  a badly played card that is already in the deck, or in an opposing deck, still distorts the result. Re-run after
  every AI fix; old games are not reused, because the cache is tied to `forge.jar` and the card scripts.
- **Small gains need many games.** One card in 60 rarely moves the win rate by more than a point or two, so "not
  proven" is the usual answer, and it does not mean the swap is bad.
- Best-of-1 only; the sideboard is carried along but not tuned.

## Checks so far
- Repeating 192 games in a different order on fresh workers gave 192 identical games.
- A known improvement is found: Azorius Momo with its 4 Quantum Riddlers replaced by Plains, tuned with
  `--swap "4 Plains > 4 Quantum Riddler" --confirm 200`, gave +8.3 points (+1.4 to +15.2), verdict "better".
  (Run on the build before `patches/forge-landfall-ai.patch`.)
- Example on the refreshed gauntlet, 8 swaps of Azorius Momo ([report](../runs/tune_momo/TUNE.md)): no swap proven.
  The leader, -1 Get Lost +1 Erode, gave +1.3 points (-1.5 to +4.1) over 400 fresh games.
- Speed of that run: 1,082 games in 12 minutes on 4 cores (start-up included), with 742 more skipped. From its error
  bar, proving a 1-point gain for one spell-for-spell swap takes about 3,100 confirmation games, roughly 45 minutes.

Unit tests: `python3 tuning/test_tune.py`.
