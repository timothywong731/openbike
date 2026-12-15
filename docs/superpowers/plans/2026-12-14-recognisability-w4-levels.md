# W4 Multi-level Structures Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** London's raised walkways, footbridges, stairs and sunken plazas stand at their real levels, Canary Wharf first.

**Architecture:**
- **Canary Wharf (Blender heroes):** a LiDAR survey (`_wharf_levels_survey.py`) feeds the scripted Blender pieces in
  `wharf_public.py`, which are placed by `heritage.json`. A terrain pad (`pads.py`) drops the ground under the sunken
  plazas.
- **The rest of London (generic):** `worldbuild.levels` reads OSM and LiDAR into `levels.json` (contract 3). Core's
  `LevelsData`/`Levels` holds the rules: chunk ownership, clearance and piers. The game's `LevelsDressing` builds deck
  slabs and retaining walls procedurally, and instances a Blender parapet, pier and stair kit along them.
- **Riding:** all of it is scenery. The road graph is unchanged.

**Tech Stack:** Python 3.13 (shapely, numpy, rasterio, pytest), Blender 5.3 headless (`tools/assets/build_assets.py`), C#
`net10.0` + xUnit, Godot 4.7.2 C#.

**Spec:** `docs/superpowers/specs/2026-12-14-london-recognisability-design.md` (W4), with
`docs/superpowers/plans/2026-12-14-recognisability-00-index.md` (contracts 2, 3 and 6).

## Global Constraints

- Branch `feat/w4-levels` from `release-1.4`, worktree `.git/wt/w4-levels`. Data and tools come from the primary checkout
  (AGENTS.md).
- `game/world_data/london_p1/levels.json` is exactly
  `{"attribution":[...],"decks":[...],"stairs":[...],"sunken":[...]}`, all in BNG. It is optional to the game and
  required by `build.ps1`. The Core reader is `OpenBike.Core.World.LevelsData`.
- Structures are scenery. No riding on them; `graph.json` and `routes.json` are unchanged.
- Lane rule: nothing static from 0.15 to 2.3 m above any rideable road within 1.9 m of its centreline. Release lane check
  without `-NoLaneCheck`.
- Sources: OSM (ODbL) and EA LiDAR DSM/DTM (OGL v3) for every shape and height. Google is look-only, through
  `london_live.py`, never saved; SOURCES.md says "consulted for comparison only".
- Art bible: flat-shaded facets and vertex colour. Asset QA gate: no new defects beyond `tools/assets/qa_allowlist.json`.
- Performance: the Canary Wharf, Royal Exchange and Tower Bridge routes meet the release bar: on the default preset for the machine's class (Ultra on a discrete GPU), no frame over 100 ms and a 1% low of at least 30 FPS
  (`docs/perf/1.4.0-check.md`; it replaced "within 5% of 1.3.0").
- Never write the reference app's name. Commit subjects are `type(scope): summary`.

## Review Focus

1. **A deck over a rideable road with too little clearance.** A low footbridge must be dropped at build time and never
   reach the lane check. Task 5 tests `Levels.ClearsRoad`; Task 4 tests that the extractor drops it.
2. **DSM lift that is really a tree canopy or a building roof.** It must not become a deck at canopy height. Task 4 test
   `test_deck_needs_osm_tag_and_consistent_lift`.
3. **A sunken plaza touching a ridden carriageway's burn reach.** The route's road height must never change. Task 3 test
   `test_wharf_pad_never_lowers_the_route`.
4. **A deck crossing a chunk seam.** It must be built exactly once, with no gap. Task 5 test
   `Segments_PartitionAcrossAdjacentChunks`.
5. **Canary Wharf drawn twice:** the Blender heroes and the generic OSM extraction overlapping. Task 4 test
   `test_wharf_hero_regions_are_excluded`.

---

## Parallelism

| Task | Depends on | Runs with |
|---|---|---|
| 1 Wharf survey | none | 4, 5, 6 |
| 2 Wharf Blender pieces | 1 | 3 |
| 3 Wharf terrain pad | 1 | 2 |
| 4 `worldbuild.levels` | none (reads Task 1's JSON for exclusions; until then a stub region list) | 1, 5, 6 |
| 5 Core `LevelsData`/`Levels` | none | 1, 4, 6 |
| 6 Blender levels kit | none | 1, 4, 5 |
| 7 Game `LevelsDressing` | 4, 5, 6 | 2, 3 |
| 8 Build wiring and output tests | 4, 7 | none |
| 9 Audit-driven sweep | 2, 3, 8 and W3 merged | none |

Tasks 1, 4, 5 and 6 are Wave A for this plan. Each runs in its own sub-worktree off `feat/w4-levels` and merges back in
order.

---

### Task 1: Canary Wharf levels survey

**Files:**
- Create: `tools/assets/_wharf_levels_survey.py`, `tools/assets/wharf_levels.json` (generated, committed)
- Test: `tools/assets/tests/test_wharf_levels.py`

**Interfaces:**
- Produces `wharf_levels.json`:
  - `{"sites": {<name>: {"outline": [[e,n],...], "floor": h, "street": h, "deck": [[e,n,h],...] | null, "osm": [ids]}}}`
  - site names: `adams-plaza`, `canada-square-link` (the walkway between One and Five Canada Square), `jubilee-place`,
    `crossrail-place-edge`.
  - `floor` is the lowest walkable level: the 10th percentile of DTM points inside the outline.
  - `street` is the surrounding upper level: the median DTM on a ring 3-6 m outside the outline.
  - `deck` is a DSM profile every 2 m along the walkway centreline, using only points where DSM-DTM is 2.5-15 m.
- Consumed by Tasks 2, 3 and 4.

- [ ] **Step 1: Write the failing test**

```python
def test_survey_has_the_four_sites_at_plausible_levels():
    s = json.loads((HERE.parent / "wharf_levels.json").read_text())["sites"]
    assert set(s) == {"adams-plaza", "canada-square-link", "jubilee-place", "crossrail-place-edge"}
    for name in ("adams-plaza", "jubilee-place"):
        assert s[name]["street"] - s[name]["floor"] >= 3.0          # sunken: a storey or more below the upper level
    link = s["canada-square-link"]["deck"]
    assert len(link) >= 10 and all(p[2] - s["canada-square-link"]["floor"] >= 4.0 for p in link)   # raised: clear of the ground
```

- [ ] **Step 2: Run it**

  `& $py -m pytest tools/assets/tests/test_wharf_levels.py -q`. Expected: FAIL (no `wharf_levels.json`).

- [ ] **Step 3: Implement `_wharf_levels_survey.py`**

  - Follow `_city_survey.py`: Overpass extracts and LiDAR 500 m tiles cached in `tools/worldbuild/data/raw/`, sampled
    with `worldbuild.elevation.sample`.
  - Outlines come from OSM: the Adams Plaza and Jubilee Place pedestrian areas and channels, the Crossrail Place
    building, and the footway or `building=bridge` linking One and Five Canada Square. Each OSM id goes in the site's
    `osm` list.
  - If OSM has no outline for a site, the script exits non-zero naming it. Do not draw one by hand.
  - Before committing, compare each site with `london_live.py` Street View and 3D Tiles, look-only. If the DSM misses a
    level the view shows, record that in SOURCES.md as a known gap; do not change the numbers.

- [ ] **Step 4: Run it**

  `& $py tools/assets/_wharf_levels_survey.py`, then run the test. Expected: PASS.

- [ ] **Step 5: Commit**

  `feat(assets): survey Canary Wharf's sunken plazas and walkway levels`

### Task 2: Canary Wharf Blender pieces at their real levels

**Files:**
- Modify: `tools/assets/wharf_public.py`. `plaza()` becomes sunken. New makers: `canada_square_link`, `jubilee_place`,
  `crossrail_edge`, added to `MODELS`.
- Modify: `game/assets/manifest/heritage.json` (`adams-plaza` re-sited if its origin moves; three new entries)
- Modify: `content/landmarks/SOURCES.md` (the Wharf public spaces paragraph)
- Test: `tools/assets/tests/test_wharf_levels.py`

**Interfaces:**
- Consumes `wharf_levels.json` (Task 1).
- Produces GLBs `adams-plaza`, `canada-square-link`, `jubilee-place`, `crossrail-place-edge` in
  `game/assets/models/landmarks/`. Each origin is its site's outline centroid, with z in metres OD as the existing
  `MODELS` angles expect.

- [ ] **Step 1: Write the failing test**

```python
@pytest.mark.parametrize("name", ["adams-plaza", "jubilee-place"])
def test_sunken_piece_floor_sits_at_the_survey_floor(name, glb_bounds):
    s = survey()[name]
    lo, hi = glb_bounds(name)                     # _glb_helpers: world-space AABB in metres OD
    assert abs(lo.z - (s["floor"] - .3)) < .4     # floor slab 0.3 m thick, on the surveyed floor
    assert abs(hi.z - (s["street"] + 1.1)) < .3   # balustrade top 1.1 m over the upper level

def test_link_deck_follows_the_dsm_profile(glb_bounds):
    d = survey()["canada-square-link"]["deck"]
    lo, hi = glb_bounds("canada-square-link")
    assert hi.z == pytest.approx(max(p[2] for p in d) + 1.1, abs=.4)   # glazed parapet 1.1 m over the deck top
```

- [ ] **Step 2: Run it**

  `& $py -m pytest tools/assets/tests/test_wharf_levels.py -q`. Expected: FAIL.

- [ ] **Step 3: Model the four pieces in Blender**

  Use the existing `KitMesh` and `PAINT` vocabulary.
  - **Adams Plaza:** a floor slab at `floor`, granite retaining walls up to `street`, and a stone balustrade (1.1 m) on
    the rim. The two reflecting channels stay at the floor level. A broad stair plus an escalator pair rises to
    Crossrail Place's side, following the outline's long axis.
  - **Jubilee Place:** the sunken entrance court, built the same way.
  - **The link:** a deck slab along `deck` (0.6 m structure, soffit lit stone), glazed parapets, and round steel piers
    every 12-15 m where the ground is clear.
  - **Crossrail Place edge:** the timber-lattice roof edge and its planted rim, at the DSM's roof height.
- [ ] **Step 4: Run the gate**

  `& $py tools/assets/build_assets.py wharf_public`. Expected: QA gate passes with no new defects; review sheets appear in
  `build/asset-review/`. Then `& $env:GODOT --headless --path game --import`.
- [ ] **Step 5: Run the test**

  `& $py -m pytest tools/assets/tests/test_wharf_levels.py -q`. Expected: PASS.
- [ ] **Step 6: Commit**

  `feat(assets): rebuild Adams Plaza sunken and add the Canada Square walkway` (GLBs, script, manifest, SOURCES.md).

### Task 3: Terrain pad under the Wharf's sunken plazas

Terrain approach (the builder's call, recorded here): **a lowered patch.** The DTM is levelled to `floor` inside each
sunken outline with a hard edge (blend 0), through the existing `pads` → `elevation.level` path. So terrain, trees,
footpaths and building bases all agree. The Blender retaining walls hide the 2 m grid's step. A hole mask would need game
terrain changes for no visual gain.

**Files:**
- Modify: `tools/worldbuild/worldbuild/pads.py`: add `wharf_pads()`; `area_pads` appends it.
- Test: `tools/worldbuild/tests/test_pads.py`

**Interfaces:**
- Consumes `tools/assets/wharf_levels.json`.
- Produces `wharf_pads() -> list[tuple[Polygon, Callable, float]]`: (outline, constant `floor`, blend 0.0), for
  `adams-plaza` and `jubilee-place` only.

- [ ] **Step 1: Write the failing tests**

```python
def test_wharf_pad_lowers_the_plaza_to_its_floor():
    arr, tf = _dtm(9.0)
    level_array(arr, tf, [(box(10, 10, 30, 30), lambda e, n: np.full(len(e), 4.0), 0.0)])
    assert _at(arr, tf, 20.5, 20.5) == 4.0 and _at(arr, tf, 9.5, 20.5) == 9.0    # hard edge: no bank outside

def test_wharf_pad_never_lowers_the_route():
    arr, tf = _dtm(9.0)
    level_array(arr, tf, [(box(10, 10, 30, 30), lambda e, n: np.full(len(e), 4.0), 0.0)], keep_out=box(0, 18, 40, 22))
    assert _at(arr, tf, 20.5, 20.5) == 9.0

def test_area_pads_include_the_wharf_sunken_sites():
    regions = [r for r, *_ in pads.wharf_pads()]
    assert len(regions) == 2 and all(r.area > 100 for r in regions)
```

- [ ] **Step 2: Run them**

  `& $py -m pytest tools/worldbuild/tests/test_pads.py -q`. Expected: the new test FAILs (`wharf_pads` missing).
- [ ] **Step 3: Implement `wharf_pads()` and append it in `area_pads`**

  Add the pads' outlines to the `own` argument of `others()`, so Crossrail Place's walls do not block the drop.
- [ ] **Step 4: Run the tests**

  Same command. Expected: PASS.
- [ ] **Step 5: Commit**

  `feat(worldbuild): lower the terrain under Adams Plaza and Jubilee Place`

### Task 4: `worldbuild.levels`: decks, stairs and sunken areas from OSM and LiDAR

**Files:**
- Create: `tools/worldbuild/worldbuild/levels.py` (CLI like `parkkit.py`:
  `python -m worldbuild.levels london_p1 --out ../../game/world_data/london_p1`)
- Modify: `tools/worldbuild/worldbuild/pads.py`: `area_pads` also takes `levels.sunken_pads(...)` for the generic sunken
  areas.
- Test: `tools/worldbuild/tests/test_levels.py`

**Interfaces:**
- Consumes:
  - the build_area caches via `osm.fetch_area` (the base OSM has every `highway` way with tags);
  - `elevation.sample(dtm|dsm, pts)`;
  - the network edges from `graph.json`;
  - `tools/assets/wharf_levels.json` outlines as exclusion regions.
- Produces `build(osm, sample_dtm, sample_dsm, net_lines, exclude) -> dict`, the levels.json content:
  - `decks[]`: `{"id":"osm-<way>","line":[[e,n],...],"top":[h,...],"width":w,"parapet":"glass"|"steel"|"stone"}`.
    `top` is per line point.
  - `stairs[]`: `{"id","line":[[e,n,h],...],"width":w}`, with `h` rising along the line.
  - `sunken[]`: `{"id","ring":[[e,n],...],"floor":h,"street":h,"edge":"balustrade"|"wall"}`.
- Produces `sunken_pads(osm, sample_dtm, exclude) -> list[(Polygon, Callable, float)]`, built from the same `sunken[]`
  rule (one function computes both).
- `run(area, out_dir, raw=None)` writes `levels.json` and prints the counts.

**Rules (values pinned here):**
- **Deck candidates:** non-network `highway` ways in `footway|path|pedestrian|cycleway|steps` with `bridge` ≠ `no`, or
  `layer` ≥ 1, and closed `man_made=bridge` areas, sampled every 2 m. A way within 2 m of a network centreline along
  more than half its length is the network's own deck (`landcover.decks`) and is skipped.
- **Deck height:** a sample counts as lifted where DSM−DTM is 2.5-15 m. Keep a deck only if at least 60% of its samples
  are lifted. `top` is the median-filtered (5 samples) DSM on lifted samples, linearly interpolated across the rest.
- **Clearance:** where a deck crosses a rideable road, `top − 0.6 − road height` must be ≥ 3.0 m. Otherwise drop it and
  log `dropped deck osm-<id>: clearance <x> m`.
- **Stairs:** `highway=steps`. `h` is the DTM at each end, or the end deck's top where a deck meets it within 3 m.
- **Sunken areas:** closed `highway=pedestrian` / `place=square` / `area=yes` with `layer` ≤ -1, or with
  `street − floor` ≥ 1.5 m on the Task 1 percentile rule. `edge` is `"wall"` when the depth is over 3 m, else
  `"balustrade"`.
- **Parapet:** `glass` where the way or bridge has `material=glass` or lies in the Canary Wharf/City box
  `[531000,180000,538500,181500]`; `stone` where `historic` or `heritage` is tagged; `steel` otherwise.
- **Exclusions:** anything meeting an `exclude` region is skipped. Those are Task 2's heroes.

- [ ] **Step 1: Write the failing tests** (synthetic OSM built like `test_parkkit.py`; DTM and DSM as lambdas)

```python
def test_footbridge_with_lift_becomes_a_deck():
    d = build(osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 11, e0=0, e1=40), [], [])
    assert d["decks"][0]["id"] == "osm-1" and all(10.5 <= h <= 11.5 for h in d["decks"][0]["top"])

def test_deck_needs_osm_tag_and_consistent_lift():
    canopy = build(osm(way(1, line_e(0, 40, n=10), highway="footway")), dtm(5), dsm_lift(5, 18, e0=0, e1=40), [], [])
    patchy = build(osm(way(2, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 11, e0=0, e1=10), [], [])
    assert canopy["decks"] == [] and patchy["decks"] == []

def test_low_deck_over_a_ridden_road_is_dropped():
    road = [[(20, -50), (20, 50)]]
    d = build(osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 8.5, e0=0, e1=40), road, [])
    assert d["decks"] == []

def test_sunken_square_reads_floor_and_street():
    sq = build(osm(area(3, square(20, 20, 16), highway="pedestrian", area="yes", layer="-1")), dtm_pit(9, 4, square(20, 20, 16)), dtm(9), [], [])
    s = sq["sunken"][0]
    assert s["floor"] == pytest.approx(4, abs=.2) and s["street"] == pytest.approx(9, abs=.2) and s["edge"] == "wall"

def test_wharf_hero_regions_are_excluded():
    d = build(osm(way(1, line_e(0, 40, n=10), highway="footway", bridge="yes")), dtm(5), dsm_lift(5, 11, e0=0, e1=40), [], [box(-5, 0, 45, 20)])
    assert d["decks"] == []
```

- [ ] **Step 2: Run them**

  `& $py -m pytest tools/worldbuild/tests/test_levels.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement `levels.py`**

  Implement the rules above, plus `sunken_pads` (blend 0, as in Task 3), and hook it into `pads.area_pads`.
- [ ] **Step 4: Run the tests**

  Same command. Expected: PASS. Then `& $py -m pytest tools/worldbuild/tests -q`: no regressions.
- [ ] **Step 5: Commit**

  `feat(worldbuild): extract raised decks, stairs and sunken squares into levels.json`

### Task 5: Core `LevelsData` and `Levels` rules

**Files:**
- Create: `src/OpenBike.Core/World/Levels.cs`
- Test: `tests/OpenBike.Core.Tests/World/LevelsTests.cs`

**Interfaces:**
- Produces:
  - `public sealed record Deck(string Id, double[][] Line, double[] Top, double Width, string Parapet)`
  - `public sealed record Stair(string Id, double[][] Line, double Width)`: the points are `[e,n,h]`
  - `public sealed record Sunken(string Id, double[][] Ring, double Floor, double Street, string Edge)`
  - `public sealed class LevelsData { static LevelsData Empty; static LevelsData Parse(string? json); IReadOnlyList<string> Attribution; IReadOnlyList<Deck> Decks; IReadOnlyList<Stair> Stairs; IReadOnlyList<Sunken> Sunken; }`.
    It is snake_case and case-insensitive like `ParkKitData`. Absent or broken JSON gives `Empty`.
  - `public static class Levels`:
    - `const double DeckDepthM = 0.6, ParapetM = 1.1, PierEveryM = 13, ClearanceM = 3.0`
    - `static IEnumerable<(int From, int To)> Segments(double[][] line, double e0, double n0, double e1, double n1)`:
      the segment index ranges whose midpoints fall in [e0,e1)×[n0,n1).
    - `static bool ClearsRoad(double deckTop, double roadH)`: `deckTop - DeckDepthM - roadH >= ClearanceM`.
    - `static IEnumerable<(double E, double N, double Top)> Piers(Deck d, Func<double,double,bool> onCarriageway)`: every
      `PierEveryM` along the line, skipping points within 2.5 m of a carriageway (`onCarriageway(e,n)`).

- [ ] **Step 1: Write the failing tests**

```csharp
[Fact] public void Parse_ReadsAllThreeLists_AndBrokenIsEmpty() { /* decks/stairs/sunken counts 1/1/1 from a literal; Parse("{x") == Empty */ }
[Fact] public void Segments_PartitionAcrossAdjacentChunks() {
    double[][] line = [[490, 0], [500, 0], [510, 0], [520, 0]];
    var a = Levels.Segments(line, 0, -250, 500, 250).ToList(); var b = Levels.Segments(line, 500, -250, 1000, 250).ToList();
    Assert.Equal(3, a.Sum(s => s.To - s.From) + b.Sum(s => s.To - s.From));   // every segment exactly once
}
[Theory, InlineData(9.6, 6.0, true), InlineData(9.5, 6.0, false)]
public void ClearsRoad_NeedsThreeMetresUnderTheSoffit(double top, double road, bool ok) => Assert.Equal(ok, Levels.ClearsRoad(top, road));
[Fact] public void Piers_KeepOffCarriageways() { /* 40 m deck, carriageway at e 15..25: piers at 0 and 39 only (13 and 26 are 2 m and 1 m from the carriageway's edges; the 2.5 m clearance drops them) */ }
```

- [ ] **Step 2: Run them**

  `dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~LevelsTests"`. Expected: FAIL (does not compile).
- [ ] **Step 3: Implement `Levels.cs`**
- [ ] **Step 4: Run the tests**

  Same command. Expected: PASS. Then `dotnet build OpenBike.sln`: no warnings.
- [ ] **Step 5: Commit**

  `feat(core): read levels.json and place deck piers clear of the roads`

### Task 6: Blender levels kit

**Files:**
- Create: `tools/assets/levels_kit.py`, `game/assets/manifest/levels-kit.json`
- Modify: `content/urban/SOURCES.md`
- Test: `tools/assets/tests/test_levels_kit.py`

**Interfaces:**
- Produces GLBs in `game/assets/models/urban/`. Each is 1 m long along +X (the game scales X to the run), with its origin
  at the deck top or stair nosing:
  - `parapet-glass`, `parapet-steel`, `balustrade-stone`: 1.1 m high;
  - `deck-pier`: 1 m tall unit, scaled in Y to the deck's height;
  - `stair-flight`: 1 m of run, 0.6 m rise, 3 m wide, scaled in Z to width;
  - `wall-coping`: 0.35 m.
- Each has a `-lod1`, matching the urban kit's convention.

- [ ] **Step 1: Write the failing test**

  Each GLB exists with its `-lod1`. Its bounds are length 1.0±0.02 m. Heights: parapets 1.1±0.05; the stair rise
  0.6±0.02. Triangle budgets are at most 400 (parapets, coping), 300 (pier) and 900 (stair flight).
- [ ] **Step 2: Run it**

  `& $py -m pytest tools/assets/tests/test_levels_kit.py -q`. Expected: FAIL.
- [ ] **Step 3: Model the kit in Blender**

  Use the art bible's faceted style: a steel-framed glass panel with a handrail, painted steel bars, Portland stone
  balusters on a plinth, a round steel pier, a stair flight with nosings and side strings, and a granite coping.
- [ ] **Step 4: Run the gate**

  `& $py tools/assets/build_assets.py levels_kit`, then the test. Expected: QA gate passes; the test passes.
- [ ] **Step 5: Commit**

  `feat(assets): add the parapet, pier, stair and coping kit for raised walkways`

### Task 7: Game `LevelsDressing`

**Files:**
- Create: `game/scripts/world/LevelsDressing.cs`
- Modify:
  - `game/scripts/world/WorldLoader.cs`: `public readonly LevelsData Levels`, read like `ReadParkKit`, network area only,
    and the kit loaded via `AssetLibrary`;
  - `game/scripts/world/SceneryBuilder.cs`: `Chunk()` calls `LevelsDressing.Chunk(...)` after `ParkKitDressing.Chunk`.

**Interfaces:**
- Consumes Task 5's `LevelsData`, `Levels.Segments` and `Levels.Piers`; Task 6's kit names; `MeshBuilders.Extrude`.
- Produces `internal static class LevelsDressing { static void Chunk(Steps steps, WorldData chunk, Heightmap hm, ChunkInfo c, WorldKit kit, LineIndex carriageways); }`.

What it builds:
- **Per deck segment the chunk owns:** a slab `DeckDepthM` deep under `Top`, and parapets either side as MultiMesh
  instances of the kit part, scaled along the segment. Piers come from `Levels.Piers`.
- **Per stair:** `stair-flight` units along the line, scaled to its width and rise.
- **Per sunken area:** a retaining wall ring from `Floor − 0.3` to `Street`. On top, `wall-coping` for `edge="wall"`, or
  `balustrade-stone` for `"balustrade"`.
- Everything is merged per 250 m tile like `ParkKitDressing` (one draw call per material) and culled at 350 m.

- [ ] **Step 1: Build and check**

  Run `dotnet build OpenBike.sln`, then:
  `& $env:GODOT --path game -- --ride canary-wharf --screenshot $env:TEMP/ob-w4/wharf.png --settings-path $env:TEMP/ob-w4/s.json --rides-dir $env:TEMP/ob-w4/rides`.
  Expected: decks and walls visible, no errors in the log.
- [ ] **Step 2: Run the lane check**

  Run `./build.ps1` (with its lane check) on a desktop session. Expected: zero violations. A violation means a Task 4 or
  Task 5 rule is wrong: fix it there, not here.
- [ ] **Step 3: Check performance**

  Run `--perf --perf-lap` on `canary-wharf`, `royal-exchange` and `tower-bridge`. Expected: the release bar
  (Global Constraints).
- [ ] **Step 4: Commit**

  `feat(game): build raised decks, stairs and sunken-square walls from levels.json`

### Task 8: Build wiring and output tests

**Files:**
- Modify: `build.ps1`:
  - in `-World`: `Run '.venv/Scripts/python' @('-m', 'worldbuild.levels', 'london_p1', '--out', '../../game/world_data/london_p1')`,
    after `facades`;
  - add `'london_p1/levels.json'` to `$missing`, and a line to the comment about what the game shows without it.
- Modify: `tools/worldbuild/tests/test_output_london_p1.py`
- Modify: `tools/worldbuild/README.md` (the layer list)

- [ ] **Step 1: Write the failing output test** (skips without built data, like its neighbours)

```python
def test_levels_layer_has_decks_and_no_low_crossings():
    d = json.loads((OUT / "levels.json").read_text(encoding="utf-8"))
    assert d["attribution"] and len(d["decks"]) >= 5 and d["sunken"] is not None
    assert all(len(x["line"]) == len(x["top"]) for x in d["decks"])
```

- [ ] **Step 2: Rebuild the world**

  Run `./build.ps1 -World -NoLaneCheck` locally, then `& $py -m pytest tools/worldbuild/tests -q`. Expected: PASS.
- [ ] **Step 3: Commit**

  `build(world): require levels.json and build it with the world`

### Task 9: Audit-driven sweep beyond Canary Wharf

**Files:**
- Modify: `tools/worldbuild/worldbuild/levels.py` (rule fixes only), or a site's Blender script for a bespoke structure
  OSM cannot describe.
- Modify: `content/urban/SOURCES.md`

**Interfaces:**
- Consumes `build/audit/<route-id>.csv` (contract 2), rows with `kind` in `deck|sunken` and `severity` ≥ 2.

- [ ] **Step 1: Run the audit on every route**

  `& $py -m worldbuild.audit_route <id>` for each route. List every `deck`/`sunken` row with severity ≥ 2.
- [ ] **Step 2: Resolve each row** with exactly one of:
  - it is now in `levels.json` (re-run the audit; the row is gone);
  - a rule fix in `levels.py`, with a new test in `test_levels.py` reproducing it from synthetic data;
  - a bespoke Blender piece placed by `heritage.json`;
  - a written reason in `build/audit/<route-id>.md`'s "accepted" list (for example "DSM lift is a canopy, not a deck").

  Compare each in `london_live.py`, look-only.
- [ ] **Step 3: Re-run the audit, lane check and performance**

  Expected: no unresolved severity ≥ 2 `deck`/`sunken` rows; lane check clean; `--perf` meets the release bar on each changed route.
- [ ] **Step 4: Commit**

  `fix(world): resolve the audit's raised and sunken findings on <routes>` (one commit per route batch).
