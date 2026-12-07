# kit-street (M9, delivery plan section 4 D P1): plan

Base: main fae0acc (0.12.0). Branch feat/kit-street. Draw-call budget: +60 on regents-hyde-park (perf gate: High, 1920x1080,
`--sim --sim-watts 300 --perf --perf-lap --route regents-hyde-park --time-scale 6`).

## Audit: D P1 items 1-15 against the kit (manifests, kit rows 0-8, art bible 6)

| # | item | in the kit at 0.12.0 | gap this track closes |
|---|---|---|---|
| 1 | kerbs, tactile | RoadMarks swept kerbs + blisters (markings.json); kerb GLBs | none (ground track) |
| 2 | street trees | 15 species (trees.py) | none (tidy track) |
| 3 | Westminster lamp column, Mall crowned lamp | park-lantern, crown-lantern, ceremonial-lantern, swan-neck, modern; mall-crown-lamp | a Westminster column (a tall cast-iron column, single lantern on top, ladder bar), on the Georgian street (Baker Street) |
| 4 | zebras + Belisha beacons | zebra markings and `belisha_beacon` points, no model | `belisha-beacon`, stood on every point |
| 5 | road markings | done (ground) | none |
| 6 | red surfacing | done (ground) | none |
| 7 | spear-head railings, guard rail | iron-rail, hoop-fence, finial-fence | none |
| 8 | signal heads and poles | road-signal, compact, cycle, pedestrian | none |
| 9 | bollards | black, stone, banded, keep-left | none |
| 10 | bus stops and shelters, no roundel | none | `bus-stop-flag`, `bus-shelter` (+lod1) at OSM's stops |
| 11 | pillar boxes, no logo or cypher | none | `pillar-box` at OSM's post boxes |
| 12 | Sheffield stands, cycle-hire docks | `cycle-stands` (three Sheffield stands with bikes) | `cycle-hire-dock` (+lod1), unbranded; OSM bicycle_parking gets the existing stands |
| 13 | benches | park-bench | none |
| 14 | litter bins | street-bin, park-bin | none |
| 15 | traffic signs: 20/30, no entry, one way, cycle route, parking | none | `sign-20-mph`, `sign-30-mph`, `sign-no-entry`, `sign-one-way`, `sign-cycle-route`, `sign-parking` (TSRGD, OGL v3) |

## Tasks (each committed on its own)

1. **Manifest hygiene.** `AssetManifest.RequiredGroup(group, min)` throws a message naming the group instead of a `% Length`
   DivideByZero; UrbanDressing's shrub and groundcover groups use it. Proof: `AssetManifestTests` (RequiredGroup throws/returns; every
   shipped entry's Path and `-lod1.glb` exist under game/).
2. **Crossing keep-out (carry-over).** Core `CrossingZones` from markings.json crossings: the dropped-kerb mouth and blister of every
   crossing, and the zig-zag zone of the controlled ones. Mall lamps, street lamps, bins, benches, kerb railings and the street furniture
   keep out of the mouths (a Mall lamp slides along the kerb rather than leave its pair); Belisha points move 0.3 m beyond the crossing
   edge so the post clears the blister. Proof: `CrossingZonesTests`, `RoadMarkingsTests` (beacon clears blister and mouth); in game, a
   count of moved/dropped lamps in the log; lane check 0.
3. **Assets** `tools/assets/street_kit.py` -> `game/assets/models/street/`, manifest `game/assets/manifest/street-kit.json`, kit row 16.
   Proof: `build_assets.py street_kit` (QA gate 0 errors, no allowlist entry), `tools/assets/tests/test_street_kit.py` (heights,
   footprints, budgets, palette, pivot, front +Y, no brand colours/marks), review sheets read beside the concepts, kit-view capture.
4. **OSM extraction** `tools/worldbuild/worldbuild/street_furniture.py` -> `game/world_data/london_p1/street_furniture.json`: post boxes,
   bus stops (shelter yes/no), bicycle parking and rental (capacity), mapped traffic signs, plus signs derived from the road ways (one-way
   entries and exits, maxspeed changes, cycle track entries, parking lanes). Proof: `tools/worldbuild/tests/test_street_furniture.py`
   (synthetic OSM), build.ps1 and README required-file lists.
5. **Placement rules (Core)** `StreetFurniture`: parse, snap to the footway side of the kerb at a per-kind setback, face the road (signs
   face their traffic), keep out of crossing mouths (slide along the kerb), bus stops out of zig-zags, never on any carriageway, spacing
   per kind; only real OSM points, no invented stops. Proof: `StreetFurnitureTests`.
6. **Placement (game)** `game/scripts/world/StreetKit.cs` (new file, one call from SceneryBuilder.Chunk; beacons from RoadMarks' points):
   one merged mesh per 250 m tile (a draw call per material, about 3, whatever the mix: a MultiMesh per model per tile would cost ~10x),
   merged off the main thread, to the medium props' LOD switch (~217 m), and the medium models' LOD1 to 350 m; Baker Street's lamps
   become the Westminster column. Beacons: a MultiMesh per chunk. Proof: lane check 0, `--e2e` network and `--legacy-world`, perf gate (draw
   calls before/after, <= +60).
7. **Evidence**: kit gallery; eye-level captures (Baker Street, Oxford Street, The Mall, Outer Circle) beside the concepts, two rounds of
   fixes; density report per street type (items per 100 m vs the bible's section 7) from `street_furniture.json` placements.
