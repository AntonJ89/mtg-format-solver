# Meta data: decklists → archetypes → meta share → gauntlet

Turns recent tournament decklists into a meta share table and a set of Forge `.dck` files, one per top
archetype, to simulate candidate decks against.

    # 1. fetch (the GitHub mirror, then mtgo.com for the events it doesn't have yet)
    python3 meta/fetch_decklists.py --format standard --source both --since 2026-11-19 -o data/standard_decks.jsonl
    # 2. label, cluster, write META.md / meta_share.csv / gauntlet/*.dck
    python3 meta/archetypes.py data/standard_decks.jsonl --forge-res run/res --top 11 --share-since 2026-12-05 --labels-out data/standard_labels.jsonl --out meta/standard
    # 3. round robin the gauntlet with traced games, then audit every card
    python3 meta/run_gauntlet.py meta/standard/gauntlet -n 24 -w 4 --out runs/gauntlet_rr
    python3 tools/card_audit.py runs/gauntlet_rr --gauntlet meta/standard/gauntlet --forge-res run/res --out meta/standard/AUDIT.md
    # 4. score the round robin against the decks' real match records (see calibration/README.md)
    python3 calibration/score.py runs/gauntlet_rr --label "what changed"

**Every week** `python3 meta/refresh.py` does steps 1 to 3 against the last commit and reports what changed in
[standard/weekly/REPORT.md](standard/weekly/REPORT.md): decks that join or leave, share moves, and cards the AI can't play.
[WEEKLY.md](WEEKLY.md) says how to handle the result.

Everything is standard-library Python 3.9+ plus git. `run/res` is the Forge resource folder (see top-level README).

## Sources
| Source | What | Notes |
|---|---|---|
| `mtgo` (default) | www.mtgo.com/decklists event pages; each embeds `window.MTGO.decklists.data` JSON | Official Wizards/Daybreak publication. No robots.txt restrictions (checked 2026-12-20). Requests are sequential, 1 s apart, with an identifying User-Agent. The site is slow at times and then answers with an empty event list or redirects an event to the index page; the fetcher retries those, keeps good pages in `~/.cache/mtgo-decklists`, and exits non-zero naming any event it could not get. |
| `cache` | [Jiliac/MTGODecklistCache](https://github.com/Jiliac/MTGODecklistCache), a daily public mirror of the same mtgo.com pages plus melee.gg and topdeck.gg events | For sandboxes that can reach GitHub but not mtgo.com. Lags a few days. Adds paper events (RCQs, NRG, etc.). |
| `both` | the mirror, plus mtgo.com for events the mirror lacks | Recommended for a refresh: few requests to mtgo.com, and current to the day. |

Not used: MTGGoldfish and mtgdecks.net (robots.txt disallows automated fetching).
MTGO 5-0 league lists are skipped by default (`--leagues` to include): MTGO publishes only a small curated sample of them.

Some events are in the mirror twice under two dates; repeats are dropped by event number.
MTGO sells the Spider-Man cards under other names (Kavaero, Mind-Bitten is Superior Spider-Man). `carddb.py` reads those names from
the Forge scripts, and `.dck` files are written with Forge's names.

## Archetypes
1. **Rules** from [Jiliac/MTGOFormatData](https://github.com/Jiliac/MTGOFormatData) `Formats/<Format>/Archetypes`, the
   community definitions used by MTGOArchetypeParser (fetched automatically, or pass `--rules`). Colour prefix from
   the deck's spells (a colour needs 2+ copies of nonland cards; lone splashes are ignored), using Forge card scripts.
2. **Fallbacks** (`Fallbacks/*.json`): unmatched decks go to the generic bucket (Aggro, Control, ...) with the most overlap.
3. **Clustering**: fallback and unnamed decks are clustered (average-linkage, cosine similarity of nonland mainboard,
   threshold 0.55). A cluster with ≥3% of all lists is reported as `<Colours> <signature card> (new)`, where the
   signature card is the spell most over-represented in the cluster. This catches decks the rule files have not caught up with.

Cluster names are kept from the previous run (`labels.jsonl` in `--out`) when most of the same lists are in the cluster,
so a refresh doesn't rename a deck. `--share-since` counts shares and picks lists from a recent window only, while
older lists still help the clustering.

The representative list of each archetype is its **medoid**: the real 75 with the highest mean cosine similarity to the
other lists of the archetype (ties: better finish), preferring lists whose main deck exists in Forge. Real lists, not
averaged ones, so card counts stay legal and coherent.

### Which decks are in the gauntlet
`--top N` takes the N most played. The weekly refresh uses `--enter-share 0.03 --leave-share 0.02 --keep-lists 0.95` instead: a deck
joins at 3%, stays until it falls below 2%, and keeps its list until that list is less than 95% as close to the current lists as
their medoid is. Files keep their numbers too, so the number is not the rank; `gauntlet.json` is in rank order. That keeps results comparable between weeks and sideboard plans valid. A common card that is suddenly in no list for a
week is reported as possibly banned, and lists with it are not used.

## Caveats
- Share = share of *published* lists. Challenges publish only the top 16/32, so this measures what does well, not
  what is played. Match records come from those players' standings and are biased upward for every archetype.
  `calibration/real_records.py` corrects for this.
- Archetype rules are community-maintained and lag new sets; check the "Clusters the rule set does not name" section.
- Forge may not have scripts for the newest cards (META.md then has a "Cards not found in Forge" section). Lists with them
  cannot be simulated as registered; the medoid step avoids them where it can.

## Second run: Standard, 2026-12-05 to 2026-12-25

For the current numbers see [META.md](standard/META.md) and the [weekly report](standard/weekly/REPORT.md).

Data: 1,877 lists from 64 events since Nov 19 (mirror up to Dec 20, mtgo.com directly for Dec 21 to 25). Shares count only
the 874 lists from Dec 5 on, so they show the current field. mtgo.com has the bracket but no decklists for the
Dec 21 Challenge 32, so that event is missing. The direct parser and the mirror gave identical decks, ranks and records
on the two events checked in both (58 lists).

- Shares: 4c Control 11.2%, Azorius Momo 10.9%, Jund Sacrifice 10.5%, Mono-Green Landfall 7.1%,
  Dimir Uldaros Theorix 6.9%, Mono-Red Aggro 5.4%, Izzet Spellementals 4.8%, Lifegain 4.2%, Dimir Midrange 3.8%,
  Selesnya Ouroboroid 3.2%, Azorius Countersculpt 3.0%.
- The gauntlet has 11 decks: Mono-Red Aggro, Izzet Spellementals and Lifegain joined the first run's eight.
- Detect Intrusion in the Azorius Momo sideboard was reported as missing from Forge. It is there as Spider-Sense (see Sources).
- [AUDIT_2026-12-26.md](standard/AUDIT_2026-12-26.md): 216 games (8 per pair) of the three new decks against each other and the
  rest, default AI, before the control-card fixes. All 11 decks load and every game finished. In the new decks the only
  never-cast card is Salt Vampire (2 in Lifegain). Mono-Red won 53/80, Lifegain 47/80, Izzet Spellementals 28/80; Izzet has the best
  real match record of the 11 (62%), so its result here is probably AI play, which has not been investigated.
- MATRIX.md and AUDIT.md now show the full 11-deck round robin (1,320 games) with the landfall and control-card fixes, see
  `../CONTROL_CARDS.md`. The first run's 8-deck versions, described below, are in git history (PR 2).

## First run: Standard, 2026-11-19 to 2026-12-13

The tables of this run are in git history (commit 698bcb7); links below point to the current files.

Data: 1,393 lists from 48 events (MTGO Challenges, Last Chance and Showcase events, plus 167 paper lists from
melee.gg), fetched through the MTGODecklistCache mirror because this run's sandbox could not reach mtgo.com.
The window starts a week after Magic: The Gathering | Star Trek released (Nov 10) and the Nov 30 B&R update
changed nothing in Standard. The mirror stops at Dec 13; re-run with `--source mtgo` for the latest week.

- [META.md](standard/META.md): full table. Top 8: 4c Control 10.3%, Jund Sacrifice 9.0%, Azorius Momo 8.5%,
  Dimir Uldaros Theorix 7.4%, Mono-Green Landfall 6.0%, Selesnya Ouroboroid 5.7%, Azorius Countersculpt (Azorius control) 5.1%,
  Dimir Midrange 5.0%. Together 57% of published lists.
- Three of the top 8 (and Izzet "Ral, Crackling Wit" at 3.5%) are not in the community rule set yet: about 22% of
  lists would otherwise be "Unknown" or a generic fallback.
- 15 cards in the data were reported as missing from Forge. All were MTGO names of Spider-Man cards that Forge has.
- [gauntlet/](standard/gauntlet/): the 8 medoid `.dck` files with `gauntlet.json` (meta weights, source list links).
- [MATRIX.md](standard/MATRIX.md): 24-game round robin (default AI, PR 1's fixes). The aggro decks (Momo 67%, Landfall 67%,
  Ouroboroid 63% meta-weighted) beat every control deck (34 to 43%). Part of that is the AI, see below.
- [AUDIT.md](standard/AUDIT.md): per-card audit over 168 games per deck. Cards the AI never or almost never casts
  although it sees them often:

| Card | Decks | Seen | Cast | Likely cause (from the card script, not yet confirmed in Forge's AI code) |
|---|---|---|---|---|
| Countersculpt | Azorius Countersculpt | 259 | 0 | additional cost "behold a Jace or pay {1}" (`AlternateAdditionalCost:Behold`) |
| Jace's Machinations | Azorius Countersculpt | 231 | 0 | `Effect` spell with no `AILogic`; the AI sees no value in the Empower 8 |
| Salt Vampire | Dimir Uldaros Theorix, Dimir Midrange | 303 | 0 | ETB targets an opponent's hand (`ChangeZone Origin$ Hand Chooser$ You`) |
| Seasoned Cryomancer | Dimir Uldaros Theorix | 182 | 0 (12 graveyard activations) | ETB draw 2 / discard 2 with an immediate trigger |
| Meltstrider's Resolve | Mono-Green Landfall, Selesnya Ouroboroid | 130 | 0 | aura whose value is the ETB fight; `AttachAILogic:Pump` sees only +0/+2 |
| Nurturing Pixie | Azorius Momo | 58 | 2 | ETB "return up to one" bounce; AI prefers to discard it |
| Wolverine, Fierce Fighter | Jund Sacrifice | 83 | 17 | not investigated |
| Demolition Field | Mono-Green Landfall | 48 | 0 (5 activations) | script flagged `AI:RemoveDeck:Random` by Forge's authors |

**Update 2026-12-26:** the first five are fixed (`../CONTROL_CARDS.md`), and the real causes differ from the guesses above.

So the Azorius Countersculpt list plays with 7 dead cards, Dimir Uldaros Theorix with 6 and Dimir Midrange with 2. Their win rates in
MATRIX.md are lower bounds until these are fixed; treat the control-vs-aggro gap as unreliable.
