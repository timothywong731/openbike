# Palace group (M10: E2 + A6) implementation plan

**Goal:** the Buckingham Palace east front at its real height with gilded gates, forecourt railings on their real line and two
sentry boxes; a full Victoria Memorial rebuild at the real layout with the ring-fenced statues; the Memorial Gardens beds, the
Canada Gate and the Australia Gate; and the forecourt and Memorial plaza laid out as they are (red road round the Memorial, beds,
railings) instead of a grey void. Delivery plan §4 E2 and A6, §5 carry-overs (OSM way 48049630; Palace paving west of the Memorial).

**Base:** `main` fae0acc (0.12.0), branch `feat/palace-group`, worktree `D:/Repositories/openbike-palace-group`.
**Budget:** at most +40 draw calls on `hyde-park-corner-charing-cross` (0.12: 1083).

## Measured references (look-only, recorded in SOURCES.md)

- **OSM (ODbL)**, `tools/worldbuild/data/raw/osm_london_p1*.json`: memorial footprint way 374945234 (height 26), the two crescent
  pools 374945230/374945232 (inner radius 16 m, outer 26 m, from 66 to 114 degrees off the Mall axis left open for the steps), the
  fountain groups 554703202 "Art and Science" / 554703205 "Naval and Military Power" at the pools' far ends, the forecourt fence
  153405712 (front line 39 m out from the east front, u +-72.7 m, curved returns to u +-86.6 m), the Memorial Gardens
  (leisure=garden 374951657-63, 1173052793-99), the Australia Gate piers (six "pillory" ways at u 91 m), the roundabout carriageways
  (Queens Gardens at 41 m from the Memorial centre).
- **EA LiDAR (OGL v3)**, DTM/DSM 1 m: platform 7.6 m AOD to a radius of ~15.5 m, steps down to the 5.8 m pavement over 10 m east and
  west, pools at 5.4 m, the lion-group pedestals at the pool ends (~10.3 m either side of the axis), the east front's parapet at
  30.2-30.5 m AOD over a 6.35 m forecourt (24 m: the published height), pavilion pediments 33.6-34.2 m.
- **Wikipedia / Victorian Web (text)**: 25 m tall, the podium 104 ft (32 m) across, Queen facing The Mall, Motherhood the Palace,
  Justice Green Park (north-west), Truth south-east; Victory gilt with Courage and Constancy; Canada Gate at 51.50253 N 0.14135 W,
  a five-portal gilded screen between two Portland stone pillars; Australia Gate at 51 30 04 N 0 08 24 W (the u 91 m piers).

## Tasks

### 1. Worldbuild: the Constitution Hill and Queens Gardens carriageways become side streets
`build_area._build_network` drops a way named like a network road and lying within 25 m of it as "that road's other carriageway".
The constitution-hill road is a cycle track, so its car carriageways (48049630, 406358468, 451984385, and Queens Gardens 48049629 round
the north of the Memorial) were dropped and never drawn. New opt-in road key `side_carriageways = true`: same-name ways whose
highway class is not one of the road's `highways` stay side streets. Set on constitution-hill only.
- Check: new pytest `tools/worldbuild/tests/test_network.py::test_side_carriageways_*` (fails first); full worldbuild pytest green;
  rebuilt london_p1 has `osm-48049630` in chunk 1058_359's `world.json` roads; markings tags it red.

### 2. Core: the real site frame (TDD)
`PalaceSite`: the Memorial centre at the OSM centre (u 0.45, v 98.7 = BNG 529157.1, 179739.2), its own ground (platform, steps,
pools, the paved surround to the roundabout's kerb at 37.5 m), the forecourt inside the railings plus the railing pavement (v <= 44),
the red plaza between them (`InRedPlaza`), the clamp radius and floor from the data.
- Check: `PalaceSiteTests` updated first (red), then green; full `dotnet test`.

### 3. Victoria Memorial rebuild (`tools/assets/palace.py` memorial())
Platform r 15.5 m at the LiDAR height, granite parapet round the pools, fan steps east and west (r 16 to 26 m), crescent pools with
marble retaining walls and water, the fountain groups at the pool ends (bronze), four lion-group pedestals at the pool ends, the
stepped pylon with the Queen's niche (east), Justice, Truth and Motherhood (procedural marble), the upper stage with Courage and
Constancy (procedural gilt) and the globe plinth; the paved surround with a granite kerb. Fewer materials (marble with vertex colour,
gold, bronze, water, paving). Statue markers `Statue_<name>_<k>` at the recipes' mounting heights and facings; the statues
(victory, queen-victoria, memorial-lion x4) are installed per the convention and listed in `game/assets/manifest/statues-palace-group.json`;
`PalaceDressing` places them as LOD pairs.
- Check: `test_memorial.py` rewritten for the new layout (pool radii, platform height, steps, statue markers and facings, nothing
  floating, clamp hidden, Victory top within 0.5 m of 30.8 m AOD); QA gate 0 errors on the new GLB (its allow-list entry lowered, never
  raised); review sheet beside the concept.

### 4. Palace east front and forecourt
Facade heights mapped to the LiDAR (parapet 30.3 m AOD); forecourt railings on the OSM line with the three centre gates gilded;
two sentry boxes in the forecourt; Lamp markers kept.
- Check: `tools/assets/tests/test_palace.py` (height, railing line, gates, sentry boxes, lane clear); untouched-assets table widened on
  purpose; lane check 0.

### 5. Memorial Gardens, Canada Gate, Australia Gate, A6 ground
Forecourt paving only inside the railings and the railing pavement; the invented semicircle beds replaced by the OSM garden beds
(red geraniums, soil, kerbs); Canada Gate (five-portal gilded screen, stone pillars) and Australia Gate (OSM piers, gilded gates);
terrain: the red plaza west of the Memorial (`WorldLoader.LandcoverWeights`).
- Check: test_palace.py (beds inside OSM polygons and off every road, gates at their surveyed positions); lane check 0; top-down capture.

### 6. Verify and evidence
`dotnet build` (0 warnings), `dotnet test`, asset pytest, worldbuild pytest, `--e2e` network and `--legacy-world`, lane check 0, perf gate
on regents-hyde-park and draw calls on hyde-park-corner-charing-cross before/after. Captures: turntable/review sheets, Constitution Hill
to the Memorial, round the Memorial, onto The Mall next to the concept, a top-down of the plaza; look and iterate twice.
Evidence in `D:/Repositories/openbike-research/evidence/wave-c/palace-group/`.
