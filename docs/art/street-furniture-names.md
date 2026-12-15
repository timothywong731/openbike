# Street furniture 1.4: frozen asset names

Step 0 of the furniture plan (`build/furniture-1.4/furniture-plan.md` §3, §5). WP-E codes placement against these ids, so a package
may build fewer than listed (a missing GLB is skipped: `kit.Urban.ContainsKey`) but never renames one. A package that needs a new id
adds it here in its own commit, inside its own kit rows.

Conventions:

- GLBs go to `game/assets/models/street/<id>.glb`, listed in the package's manifest (`dir: res://assets/models/street/`).
  "LOD1" means a far `<id>-lod1.glb` too (`"lod1": true`).
- `<id>` is the family's default silhouette; a suffix (`-posttop`, `-dent`) is another variant GLB of the same family.
  Colour is never a variant: tints come from the palette (`street-palettes.json`), states from UV2 (art bible §3).
- **Kit rows:** A 23-26, B 27-30, C 31-34, as below.
- **Palette family** is the `kind` passed to `PropVariation.For` and the key in `street-palettes.json`.

## WP-A: lighting, signals, signs

| row | id | LOD1 | palette family | notes |
|---|---|---|---|---|
| 23 | `lamp-column-5`, `lamp-column-5-posttop`, `lamp-column-5-sleeve` | yes | lamp | 0.5 m outreach (default); post-top lantern; cast-iron-look sleeve |
| 23 | `lamp-column-8`, `lamp-column-8-cobra`, `lamp-column-8-banner` | yes | lamp | flat LED (default); legacy cobra head; banner arms |
| 23 | `lamp-column-10`, `lamp-column-10-twin`, `lamp-column-12` | yes | lamp | single; twin (reserve only); 12 m trunk |
| 23 | `heritage-bishops-crook`, `heritage-bishops-crook-double` | yes | lamp | |
| 23 | `heritage-windsor`, `heritage-windsor-wall` | yes | lamp | post-top; wall bracket |
| 23 | `embankment-dolphin-lamp` | yes | (none) | landmark-grade, untinted |
| 23 | `wall-lantern`, `wall-bracket-led` | yes | lamp | on the building face |
| 24 | `signal-pole-primary`, `signal-pole-primary-plain`, `signal-pole-primary-puffin`, `signal-pole-cycle` | yes | signal | backboard (default); no backboard; with nearside pedestrian unit and button; low-level cycle head |
| 24 | `signal-pole-secondary`, `signal-pole-secondary-b2b`, `signal-pole-secondary-high` | yes | signal | single; back-to-back; 4.5 m high-level |
| 24 | `signal-mast-arm`, `signal-mast-arm-twin` | yes | signal | 1 or 2 heads on the arm |
| 24 | `signal-cabinet-large` | no | cabinet | beside the existing `signal-cabinet` |
| 25 | `ads-sign`, `ads-sign-map`, `ads-sign-small` | yes | (none) | stack; map-type; route confirmation |
| 25 | `street-name-plate`, `street-name-plate-posts`, `street-name-plate-cast` | no | (none) | wall; two low posts; old cast-iron |
| 25 | `cycle-finger-post-1`, `cycle-finger-post-2`, `cycle-finger-post-3` | yes | (none) | fingers |
| 26 | `sign-give-way` (602), `sign-stop` (601.1), `sign-no-right-turn` (612), `sign-no-left-turn` (613), `sign-no-u-turn` (614) | no | sign | |
| 26 | `sign-turn-left-ahead`, `sign-turn-right-ahead`, `sign-ahead-only` (606, 609), `sign-keep-left` (610) | no | sign | |
| 26 | `sign-bus-lane-ahead` (958), `sign-bus-lane` (959), `sign-cycle-lane` (959.1), `sign-cycle-track` (957), `sign-shared-route` (956) | no | sign | |
| 26 | `sign-red-route`, `sign-school` (545), `sign-hump` (557.1), `sign-zone-20` (674), `sign-no-motor-vehicles` (619), `sign-no-cycling` (951), `sign-cpz` | no | sign | |
| 26 | `sign-plate-time`, `sign-plate-distance`, `sign-plate-text` | no | sign | supplementary plates, stacked under a sign |
| 26 | `sign-bracket` | no | sign | clamp for a sign on a lamp column or signal pole (signs come on their own single post, like the existing six) |

Diagram numbers are checked against TSRGD 2016 when each sign is drawn; a corrected number changes the note, not the id. Plate size
by road class is the placement's scale (WP-E), not a GLB. Mask retrofit, same ids and rows: `modern-lamp`, `swan-neck-lamp`,
`westminster-lamp`, `park-lantern`, `crown-lantern`, `road-signal`, `compact-road-signal`, `cycle-road-signal`, and the six signs.

## WP-B: barriers, fences, walls, edges

| row | id | LOD1 | palette family | notes |
|---|---|---|---|---|
| 27 | `guard-rail`, `guard-rail-visibility`, `guard-rail-westminster`, `guard-rail-end` | yes (not end) | pgr | 2 m section, vertical bars (default) |
| 27 | `heras-panel`, `heras-panel-netting`, `heras-panel-scrim`, `heras-foot` | yes (not foot) | heras | 3.5 m panel |
| 27 | `jersey-barrier`, `jersey-barrier-plastic` | yes | jersey | concrete 3.0 m; water-filled 1.5 m |
| 28 | `anti-ram-block-1200`, `anti-ram-block-1800`, `anti-ram-block-2400`, `planter-block` | yes | block, planter | |
| 28 | `hvm-bollard`, `hvm-bollard-black`, `hvm-bollard-city`, `rising-bollard` | yes (not rising) | bollard | stainless (default); black with band; City |
| 28 | `bollard-timber`, `bollard-concrete`, `bollard-doric` | no | bollard | |
| 28 | `lift-gate-3`, `lift-gate-5`, `cycle-chicane`, `island-nose`, `island-nose-bollards` | yes (lift gates) | (none) | |
| 29 | `fence-closeboard`, `fence-closeboard-1200`, `fence-closeboard-concrete`, `fence-closeboard-trellis` | yes | fence | 2 m sections; 1.8 m timber posts (default) |
| 29 | `fence-palisade`, `fence-chainlink`, `fence-chainlink-barbed`, `fence-weldmesh`, `fence-weldmesh-1800`, `fence-bowtop` | yes | fence | weldmesh 2.4 m (default) |
| 29 | `front-hedge-privet`, `front-hedge-laurel` | yes | hedge | 2 m per section |
| 30 | `dwarf-wall-brick-600`, `dwarf-wall-brick-900`, `dwarf-wall-saddle-600`, `dwarf-wall-saddle-900`, `dwarf-wall-flat-600`, `dwarf-wall-flat-900` | yes | wall | coping brick-on-edge, stone saddleback, flat stone; height mm |
| 30 | `wall-pier`, `wall-pier-ball` | yes | wall | flat cap; ball finial |
| 30 | `railing-on-wall`, `railing-on-wall-fleur`, `railing-on-wall-plain` | yes | wall | spear (default) |
| 30 | `brick-wall-tall`, `stone-parapet`, `stone-parapet-plain` | yes | wall | |
| 30 | `orca`, `wand` | no | (none) | P2 |

Mask retrofit, same ids and rows: `keep-left-bollard`, `black-bollard`, `banded-bollard`, `stone-bollard`, `iron-rail`, `hoop-fence`,
`finial-fence`, `rail-end`, `rail-corner`, `iron-gate`. The bollards are palette family `bollard` (slot 1 the body; keep-left and
stone keep fixed colours, a blank mask), the ironwork family `railing` (slot 1 the iron, slot 2 the finials and edge trim).

Sections run along X with their ends at x = +-1 m and the same outline at both ends (piers, `guard-rail-end` and `heras-foot` are
single pieces). `lift-gate-*` pivots at its housing with the arm along +X.

`boundaries.json` run types map to sections: `iron-rail` (existing), `railing-on-wall*`, `dwarf-wall-*` (+ `wall-pier*` at plot
boundaries), `brick-wall-tall`, `stone-parapet*`, `fence-closeboard*`, `fence-palisade`, `fence-chainlink*`, `fence-weldmesh*`,
`fence-bowtop`, `front-hedge-*` (and `hedge`), `guard-rail-osm` -> `guard-rail*`, `heras-panel*`.

## WP-C: clutter and shop props

| row | id | LOD1 | palette family | notes |
|---|---|---|---|---|
| 31 | `litter-bin-westminster`, `litter-bin-westminster-dent`, `litter-bin-dual`, `litter-bin-square`, `litter-bin-square-dent`, `litter-bin-city`, `litter-bin-lamp` | yes (not lamp) | bin | (a)-(e) of §3.7 |
| 31 | `wheelie-bin-240`, `eurobin-1100`, `eurobin-1100-dome` | eurobins | wheelie, eurobin | |
| 31 | `recycling-bank-glass`, `recycling-bank-paper`, `grit-bin` | banks | recycling, grit | |
| 32 | `telecom-cabinet-pcp`, `telecom-cabinet-fibre`, `telecom-cabinet-tv` | no | cabinet | |
| 32 | `utility-pole`, `utility-pole-crossarm`, `cctv-pole`, `cctv-pole-ptz` | yes | utility-pole, cctv | |
| 32 | `hydrant-plate-wall`, `ev-charger-bollard`, `ev-charger-bollard-twin`, `parcel-locker`, `parcel-locker-wide` | no | (none), charger, locker | `hydrant-marker` (existing) is the post plate |
| 32 | `phone-hub`, `phone-kiosk-glass`, `cycle-hangar`, `pay-and-display-solar` | hub, kiosk, hangar | hangar | |
| 32 | `planter-trough`, `telecom-mast`, `post-box-lamp` | no | planter | P3 |
| 33 | `ad-panel-6sheet`, `ad-panel-6sheet-digital`, `billboard-48sheet`, `billboard-48sheet-wall` | yes | advert | poster cell from the atlas (manifest `poster`) |
| 33 | `bus-shelter-2bay`, `bus-shelter-cantilever`, `bus-shelter-countdown` | yes | shelter | beside the existing `bus-shelter` |
| 34 | `a-board-chalk`, `a-board-poster`, `a-board-menu` | no | a-board | |
| 34 | `cafe-barrier-fabric`, `cafe-barrier-glass`, `cafe-barrier-timber` | no | cafe-barrier | |
| 34 | `market-stall-fruit`, `market-stall-flowers`, `market-stall-general`, `newsstand`, `newsstand-flower` | yes | market | |
| 34 | `shopping-trolley`, `trolley-row-4`, `trolley-row-8`, `trolley-bay-4`, `trolley-bay-2` | yes | trolley, trolley-bay | |

`litter-bin-lamp`, `hydrant-plate-wall`, `post-box-lamp` and `billboard-48sheet-wall` are built standing on the ground; placement lifts
them by the manifest's `mount_z` (0.85, 0.9, 1.0 and 3.0 m) onto their column or wall.

## State slots per family (UV2.y; `_variation.state`)

Weights for each slot's states live in `street-palettes.json` `states`; rules (WP-E) may force a state (R-EV sets the socket).

| family | slot 0 | slot 1 | slot 2 |
|---|---|---|---|
| lamp | EV socket box (1 shown) | sticker band (1 shown) | banner on `lamp-column-8-banner`'s arms (1 shown) |
| signal | sticker band on the pole (1 shown) | visors: long hoods (0) / short cut-away hoods (1) | |
| sign | sticker on the post or the plate's back (1 shown) | its own post (0 shown; 1 hidden, for a sign on `sign-bracket`, a lamp column or a signal pole) | |
| name plate (`street-name-plate*`, palette `plate`) | the red postal district code (1 shown: `district-red`) | the name stand-in strokes (0 shown; 1 blank, for lettering the game adds) | |
| direction sign (`ads-sign`, `ads-sign-small`) | the legend's words and road numbers, not its arrows (0 shown; 1 blank, for the rows the game letters: generic place words, real road numbers) | | |
| bin | bag peeking out (1 shown) | stickers (1 shown) | |
| cabinet | graffiti tag (1) | stickers (1) | |
| eurobin | lid closed (0) / open (1) | overflow bags (1) | |
| wheelie | lid closed (0) / open (1) | | |
| planter | plant fill A (0) / B (1) | | |
| trolley-bay | first row (1) | second row (1) | third row (1) |
| charger | cable hanging (1) | | |
| recycling, shelter | graffiti (1) | | |
| grit | lid closed (0) / open (1) | | |
| hangar | stickers (1) | | |
| trolley | shopping bags in the basket (1) | | |
| market | newsstand shutter down (0) / up (1) | | |
| hedge | trim sharp (0) / shaggy (1) | | |
| pgr | sticker (1 shown) | | |
| heras | banner wrap (1 shown) | | |
| jersey | graffiti (1 shown) | | |
| bollard | `rising-bollard` up (0) / down (1) | | |
| wall | graffiti (1 shown) | railing bar present (0) / missing (1) | |
| (lift gates) | arm down (0) / raised (1) | | |

Paint slots (UV2.x) per family: 1 the body, 2 a band, lid or second colour (`bin.2` the Westminster gold band, `wheelie.2` the lid,
`bollard.2` the City white band, `lamp.2` the Royal Parks gold), 3 an accent where a family needs one. WP-B: `heras` frame,
`heras.2` netting or scrim, `heras.3` banner or scrim band; `jersey` the plastic barrier (concrete is fixed); `block` the anti-ram
block (the planter's granite is fixed); `fence` the timber stain, `fence.2` metal; `wall` brick or render, `wall.2` the railing.
