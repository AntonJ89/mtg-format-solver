# Card audit of the gauntlet decks

Traced games from `gauntlet_bo3_fixed_ai`; each deck played every other gauntlet deck.
Seen = copies that left the library (drawn, milled, tutored). Cast/seen is casts per copy seen; cards with flashback, warp or other recasts can exceed 1.

## Flagged cards

| Deck | Card | Flags | Seen | Cast | Activated |
|---|---|---|---|---|---|
| 4c Control | Together as One | RARELY_CAST | 198 | 47 | 0 |
| Azorius Momo | Nurturing Pixie | NEVER_USED | 38 | 0 | 0 |
| Jund Sacrifice | Vicious Rivalry | RARELY_CAST | 17 | 4 | 0 |
| Mono-Green Landfall | Demolition Field | AI_REMOVEDECK:Random | 103 | 0 | 13 |
| Dimir Uldaros Theorix (new) | Sphinx of False Conclusions | RARELY_CAST | 93 | 20 | 0 |
| Dimir Uldaros Theorix (new) | Three Steps Ahead | ENGINE_WARN | 137 | 109 | 0 |
| Lifegain | Lunar Convocation | AI_REMOVEDECK:Random | 283 | 211 | 331 |
| Selesnya Ouroboroid (new) | Guiding Hydra | RARELY_CAST | 25 | 6 | 0 |
| Azorius Countersculpt (new) | Three Steps Ahead | ENGINE_WARN | 22 | 21 | 0 |

### Engine warnings naming gauntlet cards

- **Three Steps Ahead** (3x): `Warning: default (ie. inherited from base class) implementation of chkAIDrawback is used by Three Steps Ahead for forge.ai.ability.CopyPermanentAi. Consider dec`

## 4c Control (`01_4c_control.dck`, 300 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Beza, the Bounding Spring | 0 | 50 | 32 | 0 |  | 0.64 |  |
| Consult the Star Charts | 2 | 213 | 150 | 0 |  | 0.70 |  |
| Day of Judgment | 2 | 320 | 199 | 0 |  | 0.62 |  |
| Emeritus of Ideation | 0 | 45 | 21 | 0 |  | 0.47 |  |
| Fire Magic | 2 | 215 | 145 | 0 |  | 0.67 |  |
| Flashback | 2 | 205 | 172 | 0 |  | 0.84 |  |
| Flashfreeze | 0 | 19 | 10 | 0 |  | 0.53 |  |
| Inevitable Defeat | 4 | 577 | 298 | 0 |  | 0.52 |  |
| Jeskai Revelation | 4 | 587 | 192 | 0 |  | 0.33 |  |
| Negate | 0 | 47 | 17 | 0 |  | 0.36 |  |
| No More Lies | 3 | 368 | 151 | 0 |  | 0.41 |  |
| Outrageous Robbery | 0 | 28 | 11 | 0 |  | 0.39 |  |
| Pinnacle Starcage | 0 | 54 | 28 | 15 |  | 0.52 |  |
| Sear | 2 | 214 | 187 | 0 |  | 0.87 |  |
| Spell Snare | 2 | 231 | 94 | 0 |  | 0.41 |  |
| Stock Up | 4 | 487 | 449 | 0 |  | 0.92 |  |
| Strategic Betrayal | 0 | 43 | 42 | 0 |  | 0.98 |  |
| Tablet of Discovery | 4 | 568 | 430 | 0 |  | 0.76 |  |
| Together as One | 2 | 198 | 47 | 0 |  | 0.24 | RARELY_CAST |
| Twinned Vision | 1 | 72 | 97 | 0 |  | 1.35 |  |
| Cori Mountain Monastery | 1 | 111 | 0 | 140 | 96 |  |  |
| Gloomlake Verge | 2 | 228 | 0 | 0 | 191 |  |  |
| Godless Shrine | 1 | 111 | 0 | 0 | 90 |  |  |
| Great Hall of the Biblioplex | 4 | 497 | 0 | 375 | 443 |  |  |
| Hallowed Fountain | 2 | 213 | 0 | 0 | 168 |  |  |
| Island | 1 | 114 | 0 | 0 | 80 |  |  |
| Mistrise Village | 1 | 104 | 0 | 0 | 87 |  |  |
| Multiversal Passage | 1 | 82 | 0 | 0 | 61 |  |  |
| Plains | 1 | 90 | 0 | 0 | 70 |  |  |
| Sacred Foundry | 3 | 335 | 0 | 0 | 251 |  |  |
| Shattered Sanctum | 2 | 218 | 0 | 0 | 186 |  |  |
| Steam Vents | 4 | 456 | 0 | 0 | 373 |  |  |
| Stormcarved Coast | 1 | 114 | 0 | 0 | 90 |  |  |
| Sunbillow Verge | 1 | 117 | 0 | 0 | 107 |  |  |
| Sundown Pass | 1 | 107 | 0 | 0 | 90 |  |  |

## Azorius Momo (`02_azorius_momo.dck`, 287 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Clarion Conqueror | 0 | 33 | 25 | 0 |  | 0.76 |  |
| Daydream | 4 | 321 | 265 | 0 |  | 0.83 |  |
| Erode | 1 | 85 | 68 | 0 |  | 0.80 |  |
| Get Lost | 1 | 73 | 54 | 0 |  | 0.74 |  |
| Guiding Hydra | 1 | 65 | 53 | 0 |  | 0.82 |  |
| Momo, Friendly Flier | 4 | 358 | 274 | 0 |  | 0.77 |  |
| No More Lies | 0 | 58 | 25 | 0 |  | 0.43 |  |
| Nurturing Pixie | 1 | 38 | 0 | 0 |  | 0.00 | NEVER_USED |
| Practiced Offense | 4 | 369 | 545 | 0 |  | 1.48 |  |
| Pyrrhic Strike | 0 | 11 | 8 | 0 |  | 0.73 |  |
| Quantum Riddler | 4 | 280 | 330 | 0 |  | 1.18 |  |
| Sage of the Skies | 4 | 406 | 417 | 0 |  | 1.03 |  |
| Seam Rip | 1 | 142 | 116 | 0 |  | 0.82 |  |
| Spell Pierce | 0 | 20 | 6 | 0 |  | 0.30 |  |
| Sphinx of False Conclusions | 0 | 17 | 6 | 0 |  | 0.35 |  |
| Springleaf Drum | 4 | 308 | 268 | 0 |  | 0.87 |  |
| Starfield Shepherd | 4 | 371 | 428 | 0 |  | 1.15 |  |
| Steamcore Scholar | 4 | 367 | 230 | 0 |  | 0.63 |  |
| The Theorist, Jace Beleren | 0 | 13 | 11 | 34 |  | 0.85 |  |
| The Wondrous Wasp | 2 | 177 | 132 | 0 |  | 0.75 |  |
| Floodfarm Verge | 4 | 373 | 0 | 0 | 335 |  |  |
| Gleaming Bastion | 3 | 289 | 0 | 0 | 271 |  |  |
| Hallowed Fountain | 4 | 385 | 0 | 0 | 318 |  |  |
| Island | 1 | 125 | 0 | 0 | 94 |  |  |
| Multiversal Passage | 2 | 199 | 0 | 0 | 131 |  |  |
| Plains | 7 | 1018 | 0 | 0 | 800 |  |  |

## Jund Sacrifice (`03_jund_sacrifice.dck`, 287 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Biotech Specialist | 4 | 335 | 310 | 0 |  | 0.93 |  |
| Bitter Triumph | 1 | 125 | 106 | 0 |  | 0.85 |  |
| Duress | 0 | 84 | 70 | 0 |  | 0.83 |  |
| Fire Magic | 0 | 43 | 33 | 0 |  | 0.77 |  |
| Gene Pollinator | 4 | 323 | 287 | 0 |  | 0.89 |  |
| Ghost Vacuum | 0 | 8 | 6 | 19 |  | 0.75 |  |
| Greedy Freebooter | 4 | 336 | 309 | 0 |  | 0.92 |  |
| Guerrilla Gorilla | 0 | 3 | 3 | 0 |  | 1.00 |  |
| Leatherhead, Swamp Stalker | 0 | 17 | 9 | 0 |  | 0.53 |  |
| Lively Dirge | 4 | 236 | 193 | 0 |  | 0.82 |  |
| Maelstrom Pulse | 0 | 26 | 24 | 0 |  | 0.92 |  |
| Obsessive Pursuit | 4 | 281 | 210 | 0 |  | 0.75 |  |
| Q, Stacking the Deck | 0 | 27 | 13 | 0 |  | 0.48 |  |
| Smaug the Magnificent | 1 | 136 | 87 | 0 |  | 0.64 |  |
| Tarrian's Journal | 1 | 47 | 39 | 30 |  | 0.83 |  |
| Test of Courage | 0 | 1 | 1 | 0 |  | 1.00 |  |
| The Ooze | 1 | 45 | 40 | 85 |  | 0.89 |  |
| The Sackville-Bagginses | 4 | 315 | 245 | 0 |  | 0.78 |  |
| Torch the Tower | 4 | 214 | 157 | 0 |  | 0.73 |  |
| Umbral Collar Zealot | 3 | 235 | 233 | 223 |  | 0.99 |  |
| Vicious Rivalry | 0 | 17 | 4 | 0 |  | 0.24 | RARELY_CAST |
| Witherbloom Charm | 1 | 48 | 47 | 0 |  | 0.98 |  |
| Wolverine, Fierce Fighter | 1 | 96 | 26 | 0 |  | 0.27 |  |
| Blazemire Verge | 2 | 177 | 0 | 0 | 169 |  |  |
| Blood Crypt | 4 | 334 | 0 | 0 | 297 |  |  |
| Blooming Marsh | 4 | 341 | 0 | 0 | 299 |  |  |
| Forest | 1 | 141 | 0 | 0 | 50 |  |  |
| Mountain | 1 | 129 | 0 | 0 | 56 |  |  |
| Overgrown Tomb | 1 | 57 | 0 | 0 | 51 |  |  |
| Starting Town | 4 | 341 | 0 | 0 | 318 |  |  |
| Stomping Ground | 4 | 309 | 0 | 0 | 274 |  |  |
| Swamp | 1 | 189 | 0 | 0 | 65 |  |  |
| Thornspire Verge | 1 | 69 | 0 | 0 | 60 |  |  |

## Mono-Green Landfall (`04_mono_green_landfall.dck`, 279 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Carnivorous Cultivator | 4 | 380 | 360 | 0 |  | 0.95 |  |
| Earthbender Ascension | 4 | 339 | 183 | 0 |  | 0.54 |  |
| Esper Origins | 2 | 110 | 134 | 0 |  | 1.22 |  |
| Icetill Explorer | 4 | 313 | 214 | 0 |  | 0.68 |  |
| Keen-Eyed Curator | 0 | 31 | 20 | 21 |  | 0.65 |  |
| Llanowar Elves | 4 | 339 | 201 | 0 |  | 0.59 |  |
| Meltstrider's Resolve | 0 | 124 | 69 | 0 |  | 0.56 |  |
| Mightform Harmonizer | 4 | 399 | 271 | 0 |  | 0.68 |  |
| Mossborn Hydra | 4 | 289 | 168 | 0 |  | 0.58 |  |
| Sandman, Shifting Scoundrel | 0 | 51 | 34 | 36 |  | 0.67 |  |
| Sapling Nursery | 3 | 296 | 156 | 46 |  | 0.53 |  |
| Sazh's Chocobo | 4 | 379 | 276 | 0 |  | 0.73 |  |
| Surrak, Elusive Hunter | 0 | 65 | 29 | 0 |  | 0.45 |  |
| Warg Tactics | 0 | 9 | 7 | 0 |  | 0.78 |  |
| Ba Sing Se | 3 | 329 | 0 | 295 | 242 |  |  |
| Demolition Field | 1 | 103 | 0 | 13 | 77 |  | AI_REMOVEDECK:Random |
| Elven Passage | 4 | 430 | 0 | 467 | 479 |  |  |
| Escape Tunnel | 1 | 103 | 0 | 131 | 131 |  |  |
| Fabled Passage | 4 | 425 | 0 | 503 | 498 |  |  |
| Forest | 13 | 2252 | 0 | 0 | 689 |  |  |
| Pit of Offerings | 1 | 104 | 0 | 0 | 38 |  |  |

## Dimir Uldaros Theorix (new) (`05_dimir_uldaros_theorix_new.dck`, 298 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Bitter Triumph | 2 | 202 | 167 | 0 |  | 0.83 |  |
| Day of Black Sun | 0 | 79 | 48 | 0 |  | 0.61 |  |
| Deadly Cover-Up | 2 | 186 | 84 | 0 |  | 0.45 |  |
| Deceit | 4 | 431 | 369 | 0 |  | 0.86 |  |
| Disdainful Stroke | 0 | 20 | 7 | 0 |  | 0.35 |  |
| Duress | 0 | 52 | 38 | 0 |  | 0.73 |  |
| Emeritus of Ideation | 1 | 88 | 45 | 0 |  | 0.51 |  |
| Flashfreeze | 0 | 59 | 21 | 0 |  | 0.36 |  |
| Ghost Vacuum | 0 | 9 | 10 | 31 |  | 1.11 |  |
| M.O.D.O.K. | 0 | 28 | 14 | 30 |  | 0.50 |  |
| Negate | 0 | 23 | 14 | 0 |  | 0.61 |  |
| Overlord of the Balemurk | 1 | 91 | 81 | 0 |  | 0.89 |  |
| Requiting Hex | 4 | 326 | 211 | 0 |  | 0.65 |  |
| Salt Vampire | 3 | 331 | 258 | 0 |  | 0.78 |  |
| Seasoned Cryomancer | 3 | 313 | 201 | 59 |  | 0.64 |  |
| Spell Snare | 0 | 97 | 42 | 0 |  | 0.43 |  |
| Sphinx of False Conclusions | 1 | 93 | 20 | 0 |  | 0.22 | RARELY_CAST |
| Superior Spider-Man | 4 | 421 | 229 | 0 |  | 0.54 |  |
| The Theorist, Jace Beleren | 3 | 213 | 118 | 199 |  | 0.55 |  |
| Three Steps Ahead | 2 | 137 | 109 | 0 |  | 0.80 | ENGINE_WARN |
| Uldaros Theorix | 2 | 180 | 78 | 0 |  | 0.43 |  |
| Vraska's Final Mercy | 2 | 216 | 150 | 0 |  | 0.69 |  |
| Cavern of Souls | 2 | 189 | 0 | 0 | 149 |  |  |
| Gloomlake Verge | 4 | 433 | 0 | 0 | 349 |  |  |
| Multiversal Passage | 3 | 314 | 0 | 0 | 198 |  |  |
| Restless Reef | 3 | 351 | 0 | 338 | 266 |  |  |
| Shipwreck Marsh | 3 | 316 | 0 | 0 | 254 |  |  |
| Swamp | 3 | 349 | 0 | 0 | 246 |  |  |
| The Unicomplex | 1 | 118 | 0 | 0 | 93 |  |  |
| Undercity Sewers | 3 | 350 | 0 | 0 | 248 |  |  |
| Watery Grave | 4 | 423 | 0 | 0 | 328 |  |  |

## Mono-Red Aggro (`06_mono_red_aggro.dck`, 292 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Burst Lightning | 4 | 200 | 152 | 0 |  | 0.76 |  |
| Captain James T. Kirk | 4 | 288 | 204 | 0 |  | 0.71 |  |
| Emberheart Challenger | 3 | 148 | 156 | 0 |  | 1.05 |  |
| Ghost Vacuum | 0 | 6 | 9 | 16 |  | 1.50 |  |
| Giant Cindermaw | 0 | 18 | 14 | 0 |  | 0.78 |  |
| Hexing Squelcher | 0 | 36 | 40 | 0 |  | 1.11 |  |
| Hired Claw | 4 | 342 | 303 | 91 |  | 0.89 |  |
| Impractical Joke | 0 | 19 | 15 | 0 |  | 0.79 |  |
| Manifold Mouse | 2 | 56 | 47 | 0 |  | 0.84 |  |
| Master of Barbs | 4 | 279 | 235 | 0 |  | 0.84 |  |
| Nova Hellkite | 3 | 187 | 94 | 0 |  | 0.50 |  |
| Sear | 0 | 18 | 18 | 0 |  | 1.00 |  |
| Stadium Headliner | 4 | 269 | 233 | 33 |  | 0.87 |  |
| Sunspine Lynx | 4 | 294 | 209 | 0 |  | 0.71 |  |
| The Legend of Roku | 0 | 36 | 19 | 2 |  | 0.53 |  |
| The Naked Time | 4 | 301 | 177 | 0 |  | 0.59 |  |
| Torch the Tower | 0 | 54 | 43 | 0 |  | 0.80 |  |
| Vengeful Tracker | 0 | 31 | 29 | 0 |  | 0.94 |  |
| Mountain | 15 | 1278 | 0 | 0 | 970 |  |  |
| Quark's Bar | 4 | 279 | 0 | 0 | 249 |  |  |
| Rockface Village | 3 | 246 | 0 | 153 | 239 |  |  |
| Soulstone Sanctuary | 2 | 168 | 0 | 124 | 161 |  |  |

## Izzet Spellementals (`07_izzet_spellementals.dck`, 287 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Anthropological Mission | 1 | 60 | 53 | 0 |  | 0.88 |  |
| Avengers Disassembled | 0 | 79 | 71 | 0 |  | 0.90 |  |
| Burst Lightning | 3 | 208 | 173 | 0 |  | 0.83 |  |
| Colorstorm Stallion | 0 | 59 | 61 | 0 |  | 1.03 |  |
| Disdainful Stroke | 0 | 24 | 12 | 0 |  | 0.50 |  |
| Eddymurk Crab | 4 | 415 | 239 | 0 |  | 0.58 |  |
| Flashfreeze | 0 | 16 | 8 | 0 |  | 0.50 |  |
| Flow State | 2 | 190 | 146 | 0 |  | 0.77 |  |
| Get Out | 2 | 215 | 134 | 0 |  | 0.62 |  |
| Ghost Vacuum | 0 | 13 | 11 | 26 |  | 0.85 |  |
| Hearth Elemental | 4 | 402 | 462 | 0 |  | 1.15 |  |
| Impractical Joke | 2 | 154 | 121 | 0 |  | 0.79 |  |
| Negate | 0 | 25 | 16 | 0 |  | 0.64 |  |
| Opt | 4 | 403 | 329 | 0 |  | 0.82 |  |
| Prismari Charm | 4 | 384 | 319 | 0 |  | 0.83 |  |
| Sleight of Hand | 4 | 396 | 320 | 0 |  | 0.81 |  |
| Spell Pierce | 1 | 77 | 42 | 0 |  | 0.55 |  |
| Spell Snare | 2 | 210 | 82 | 0 |  | 0.39 |  |
| Stock Up | 1 | 70 | 51 | 0 |  | 0.73 |  |
| Sunderflock | 4 | 434 | 166 | 0 |  | 0.38 |  |
| Sunspine Lynx | 0 | 15 | 11 | 0 |  | 0.73 |  |
| The Legend of Kuruk | 0 | 7 | 7 | 0 |  | 1.00 |  |
| Traumatic Critique | 2 | 202 | 147 | 0 |  | 0.73 |  |
| Cavern of Souls | 1 | 118 | 0 | 0 | 108 |  |  |
| Island | 6 | 640 | 0 | 0 | 497 |  |  |
| Riverpyre Verge | 4 | 461 | 0 | 0 | 396 |  |  |
| Spirebluff Canal | 4 | 440 | 0 | 0 | 363 |  |  |
| Steam Vents | 4 | 447 | 0 | 0 | 375 |  |  |
| Stormcarved Coast | 1 | 105 | 0 | 0 | 87 |  |  |

## Lifegain (`08_lifegain.dck`, 300 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Amalia Benavides Aguirre | 4 | 350 | 277 | 0 |  | 0.79 |  |
| Aunt May | 1 | 69 | 62 | 0 |  | 0.90 |  |
| Case of the Uneaten Feast | 4 | 416 | 349 | 0 |  | 0.84 |  |
| Clarion Conqueror | 0 | 24 | 24 | 0 |  | 1.00 |  |
| Crystal Barricade | 0 | 7 | 4 | 0 |  | 0.57 |  |
| Duress | 0 | 58 | 48 | 0 |  | 0.83 |  |
| Enlightened Confidant | 4 | 411 | 388 | 0 |  | 0.94 |  |
| Erode | 3 | 205 | 172 | 0 |  | 0.84 |  |
| Haliya, Guided by Light | 4 | 341 | 437 | 0 |  | 1.28 |  |
| Hinterland Sanctifier | 4 | 338 | 315 | 0 |  | 0.93 |  |
| Liliana the Faultless | 2 | 95 | 83 | 1 |  | 0.87 |  |
| Lunar Convocation | 3 | 283 | 211 | 331 |  | 0.75 | AI_REMOVEDECK:Random |
| Moseo, Vein's New Dean | 3 | 277 | 234 | 0 |  | 0.84 |  |
| Professor Dellian Fel | 1 | 60 | 45 | 87 |  | 0.75 |  |
| Pyrrhic Strike | 0 | 47 | 23 | 0 |  | 0.49 |  |
| Salt Vampire | 2 | 226 | 211 | 0 |  | 0.93 |  |
| Seam Rip | 0 | 84 | 75 | 0 |  | 0.89 |  |
| Shattered Acolyte | 0 | 22 | 21 | 3 |  | 0.95 |  |
| Starscape Cleric | 2 | 136 | 125 | 0 |  | 0.92 |  |
| Concealed Courtyard | 3 | 312 | 0 | 0 | 277 |  |  |
| Federation Outpost | 4 | 428 | 0 | 0 | 389 |  |  |
| Godless Shrine | 4 | 408 | 0 | 0 | 372 |  |  |
| Great Arashin City | 1 | 91 | 0 | 137 | 87 |  |  |
| Multiversal Passage | 4 | 411 | 0 | 0 | 314 |  |  |
| Plains | 3 | 287 | 0 | 0 | 223 |  |  |
| Starting Town | 4 | 401 | 0 | 0 | 366 |  |  |

## Dimir Midrange (`09_dimir_midrange.dck`, 288 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Bitter Triumph | 2 | 151 | 122 | 0 |  | 0.81 |  |
| Day of Black Sun | 0 | 54 | 29 | 0 |  | 0.54 |  |
| Disdainful Stroke | 0 | 54 | 26 | 0 |  | 0.48 |  |
| Dream Beavers | 4 | 361 | 339 | 0 |  | 0.94 |  |
| Duress | 0 | 66 | 54 | 0 |  | 0.82 |  |
| Enduring Curiosity | 4 | 359 | 221 | 0 |  | 0.62 |  |
| Flashfreeze | 0 | 22 | 13 | 0 |  | 0.59 |  |
| Floodpits Drowner | 3 | 232 | 276 | 77 |  | 1.19 |  |
| Kaito, Bane of Nightmares | 4 | 321 | 166 | 551 |  | 0.52 |  |
| Requiting Hex | 3 | 239 | 173 | 0 |  | 0.72 |  |
| Salt Vampire | 2 | 126 | 119 | 0 |  | 0.94 |  |
| Shoot the Sheriff | 1 | 115 | 98 | 0 |  | 0.85 |  |
| Spell Snare | 2 | 191 | 98 | 0 |  | 0.51 |  |
| Spyglass Siren | 4 | 372 | 397 | 0 |  | 1.07 |  |
| Strategic Betrayal | 1 | 112 | 102 | 0 |  | 0.91 |  |
| The Wondrous Wasp | 1 | 55 | 49 | 0 |  | 0.89 |  |
| Tishana's Tidebinder | 1 | 74 | 52 | 0 |  | 0.70 |  |
| Wan Shi Tong, Librarian | 1 | 57 | 62 | 0 |  | 1.09 |  |
| We Say Thee Nay! | 3 | 224 | 116 | 0 |  | 0.52 |  |
| Gloomlake Verge | 4 | 341 | 0 | 0 | 307 |  |  |
| Hidden Lair | 1 | 104 | 0 | 0 | 100 |  |  |
| Island | 4 | 423 | 0 | 0 | 358 |  |  |
| Multiversal Passage | 1 | 114 | 0 | 0 | 94 |  |  |
| Ni'Var Science Academy | 1 | 74 | 0 | 0 | 57 |  |  |
| Restless Reef | 1 | 106 | 0 | 130 | 95 |  |  |
| Shipwreck Marsh | 2 | 187 | 0 | 0 | 167 |  |  |
| Soulstone Sanctuary | 2 | 184 | 0 | 158 | 176 |  |  |
| Swamp | 4 | 383 | 0 | 0 | 324 |  |  |
| Watery Grave | 4 | 390 | 0 | 0 | 344 |  |  |

## Selesnya Ouroboroid (new) (`10_selesnya_ouroboroid_new.dck`, 301 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Bejeweled Warg | 4 | 295 | 268 | 0 |  | 0.91 |  |
| Brightglass Gearhulk | 2 | 123 | 88 | 0 |  | 0.72 |  |
| Erode | 0 | 32 | 27 | 0 |  | 0.84 |  |
| Gene Pollinator | 3 | 280 | 229 | 0 |  | 0.82 |  |
| Get Lost | 0 | 35 | 18 | 0 |  | 0.51 |  |
| Guiding Hydra | 1 | 25 | 6 | 0 |  | 0.24 | RARELY_CAST |
| Jennifer Walters | 0 | 10 | 11 | 2 |  | 1.10 |  |
| Lavaspur Boots | 1 | 33 | 37 | 59 |  | 1.12 |  |
| Leatherhead, Swamp Stalker | 2 | 144 | 91 | 0 |  | 0.63 |  |
| Llanowar Elves | 4 | 289 | 256 | 0 |  | 0.89 |  |
| Meltstrider's Resolve | 1 | 24 | 18 | 0 |  | 0.75 |  |
| Michelangelo, Weirdness to 11 | 4 | 258 | 179 | 0 |  | 0.69 |  |
| Ouroboroid | 4 | 260 | 123 | 0 |  | 0.47 |  |
| Pawpatch Recruit | 4 | 330 | 328 | 0 |  | 0.99 |  |
| Practiced Offense | 4 | 250 | 413 | 0 |  | 1.65 |  |
| Seam Rip | 1 | 66 | 53 | 0 |  | 0.80 |  |
| Sheltered by Ghosts | 0 | 47 | 40 | 0 |  | 0.85 |  |
| Storm, Windrider | 0 | 76 | 49 | 0 |  | 0.64 |  |
| Surrak, Elusive Hunter | 2 | 104 | 84 | 0 |  | 0.81 |  |
| Abandoned Air Temple | 2 | 145 | 0 | 160 | 140 |  |  |
| Ba Sing Se | 1 | 47 | 0 | 76 | 45 |  |  |
| Forest | 7 | 598 | 0 | 0 | 550 |  |  |
| Hushwood Verge | 4 | 334 | 0 | 0 | 321 |  |  |
| Multiversal Passage | 3 | 208 | 0 | 0 | 173 |  |  |
| Plains | 2 | 210 | 0 | 0 | 159 |  |  |
| Temple Garden | 4 | 318 | 0 | 0 | 305 |  |  |

## Azorius Countersculpt (new) (`11_azorius_countersculpt_new.dck`, 297 games)

| Card | Copies | Seen | Cast | Activated | Land drops | Cast/seen | Flags |
|---|---|---|---|---|---|---|---|
| Captain Marvel, Earth's Protector | 1 | 225 | 150 | 77 |  | 0.67 |  |
| Consult the Star Charts | 4 | 501 | 389 | 0 |  | 0.78 |  |
| Countersculpt | 4 | 526 | 367 | 0 |  | 0.70 |  |
| Day of Judgment | 4 | 520 | 305 | 0 |  | 0.59 |  |
| Emeritus of Ideation | 0 | 30 | 24 | 0 |  | 0.80 |  |
| Erode | 0 | 61 | 52 | 0 |  | 0.85 |  |
| Get Lost | 4 | 517 | 407 | 0 |  | 0.79 |  |
| Jace's Machinations | 3 | 281 | 196 | 0 |  | 0.70 |  |
| Negate | 0 | 28 | 13 | 0 |  | 0.46 |  |
| No More Lies | 3 | 343 | 194 | 0 |  | 0.57 |  |
| Pinnacle Starcage | 1 | 113 | 46 | 27 |  | 0.41 |  |
| Seam Rip | 4 | 390 | 309 | 0 |  | 0.79 |  |
| Spell Snare | 2 | 294 | 169 | 0 |  | 0.57 |  |
| Sphinx of False Conclusions | 0 | 63 | 30 | 0 |  | 0.48 |  |
| The Theorist, Jace Beleren | 4 | 566 | 380 | 1011 |  | 0.67 |  |
| Three Steps Ahead | 0 | 22 | 21 | 0 |  | 0.95 | ENGINE_WARN |
| Wan Shi Tong, Librarian | 0 | 28 | 32 | 0 |  | 1.14 |  |
| Deserted Beach | 4 | 490 | 0 | 0 | 426 |  |  |
| Floodfarm Verge | 4 | 504 | 0 | 0 | 449 |  |  |
| Fountainport | 1 | 135 | 0 | 554 | 122 |  |  |
| Hallowed Fountain | 4 | 526 | 0 | 0 | 426 |  |  |
| Island | 3 | 380 | 0 | 0 | 308 |  |  |
| Meticulous Archive | 2 | 253 | 0 | 0 | 180 |  |  |
| Petrified Hamlet | 3 | 367 | 0 | 0 | 338 |  |  |
| Plains | 2 | 268 | 0 | 0 | 212 |  |  |
| Restless Anchorage | 1 | 124 | 0 | 300 | 98 |  |  |
| Theorist's Sanctum | 2 | 251 | 0 | 406 | 208 |  |  |

