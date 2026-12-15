# W5 Landmarks and Local Types Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lift every route to at least 10% of its roadside footprints modelled as a named landmark or a local building
type, with at least one named landmark per built-up km, starting with the weakest routes.

**Architecture:**
- A coverage CLI measures the target from the world data.
- A shared survey script measures each landmark from OSM footprints (already in the chunks) and EA LiDAR.
- Shared prep makes parallel waves merge cleanly:
  - a district registry in Core that generalises `WestLondon.Style`;
  - per-wave frontage modules that `frontages.py` discovers;
  - one enum value per line.
- **Each wave** is one route on its own branch, all waves in parallel:
  - named landmarks, scripted in headless Blender, sited by `heritage.json` and swapped in by `NearbySite.ReplacedBy`;
  - two to four local frontage families, built in Blender, picked by a district box;
  - the route's W3 empty-frontage rows filled.

**Tech Stack:**
- Python 3.13 (worldbuild venv: shapely, rasterio, numpy, pytest);
- Blender 5.3 headless (`tools/assets/build_assets.py`);
- C# net10.0 (`OpenBike.Core`, xUnit);
- Godot 4.7.2 (lane check, `--perf`).

**Spec:** `docs/superpowers/specs/2026-12-14-london-recognisability-design.md` (W5, "Measuring", "Checks by eye"). The
programme index `docs/superpowers/plans/2026-12-14-recognisability-00-index.md` fixes contracts 1, 2, 4 and 5. Read both.

## Global Constraints

- **Targets per route:**
  - at least 10% of the footprints within 30 m covered by a named landmark or a local type;
  - at least one named landmark per km;
  - no `empty_frontage` row left in W3's `build/audit/<route>.csv` (or a written reason, e.g. "the ground really is
    empty").
- **What counts:**
  - **Named:** a footprint replaced by `NearbySite.ReplacedBy` with its GLB present, or by `regents.json` `replaces`.
  - **Local type:** a footprint drawn by a footprint-level kit model or styled by a district-specific frontage family,
    existing ones included (`acton-gable`, `holland-stucco`, …).
  - **Generic:** families and style overrides such as plain brick do not count.
  - **Unit:** OSM footprints within 15 m and 30 m of each route's edges.
- **Sources (spec Constraints):** every shape, height and name comes from OSM (ODbL), EA LiDAR DSM/DTM (OGL v3), Historic
  England list entries, OS OpenData, or look-only CC photographs (Geograph, Wikimedia Commons, Mapillary).
- **Google:** look-only, through `tools/worldbuild/worldbuild/london_live.py`. Nothing from Google is saved anywhere,
  including `data/raw/`. SOURCES.md says "consulted for comparison only" where Google was looked at.
- **Art bible (`docs/art/art-bible.md`):**
  - flat-shaded facets, vertex colour, one full-detail model per landmark: no LOD, `meshes/generate_lods=false`;
  - hero budget 15 000 triangles (22 000 only with a written reason in the script);
  - frontage modules 4 500 (`TRI_BUDGET` in `frontages.py`);
  - at most two materials.
- **QA gate:** `build_assets.py`. A new GLB is allowed no defects (`qa_allowlist.json` gets no new entries). Each asset
  gets a review sheet and its own pytest.
- **Lane rule:** nothing static from 0.15 to 2.3 m above the road within 1.9 m of the centreline of any rideable road.
  `LaneCheck` stays at 0.
- **Lettering:** only through `tools/assets/_lettering.py`
  `inscription(m, words, width, y, z, color, x=0, font="roman", cap=None)` (W1, contract 1). Only historic carved or cast
  inscriptions with a cited source. No shop, operator or brand names or logos (as SOURCES.md has done since M10).
- **Perf:** every route, on the default preset for the machine's class (Ultra on a discrete GPU), no frame over 100 ms and a 1% low of at least 30 FPS
  (`docs/perf/1.4.0-check.md`; it replaced "within 5% of 1.3.0").
- **Repo rules:**
  - Never write the reference app's name anywhere.
  - Binaries stay small: a landmark GLB under 1.5 MB.
  - Commit subjects are `type(scope): summary`.
  - Every wave branch has its own worktree under `.git/wt/`.

## Review Focus

1. **A landmark whose GLB is missing or not yet built:** the game must keep drawing the OSM building, not leave a hole.
   This is pinned in Task 5 step 6 (`NearbySite.Replaces(area, id, emptySet)` is false for every new id).
2. **Frontage walls, signs or street furniture left inside or against a replaced footprint:** the rider sees two
   buildings in one place. Pinned in Task 5 step 6 (`StreetFurniture.FaceM` > 0 for every new id;
   `NearbySite.Replaces(area, id, {model})` is true, the filter `SceneryBuilder.Common` applies before it fits any
   frontage, so the replaced building gets no walls).
3. **A landmark on sloping ground (Richmond Hill, Putney High Street):** its base must meet the lowest DTM point of its
   footprint, and no face may float on the high side. Pinned in the wave template's test step
   (`test_base_meets_lowest_ground`).
4. **Double counting in coverage:** an out-and-back route passes a building twice; a building's footprint sits in two
   chunks; two routes share a street. Each footprint must count once per route and once in the all-routes total. Pinned in
   Task 1 (`test_out_and_back_counts_once`, `test_footprint_in_two_chunks_counts_once`).
5. **Brand or operator lettering slipping onto a model** (a department store's or theatre's name). Every inscription must
   come from the wave's `INSCRIPTIONS` table with a source. Pinned in the wave template's test step
   (`test_inscriptions_are_sourced`).

---

## File structure

| Path | Responsibility | Task |
|---|---|---|
| `tools/worldbuild/worldbuild/coverage.py` | coverage CLI (contract 4): load routes, classify footprints, table or `--json` | 1 |
| `tools/worldbuild/tests/test_coverage.py` | fixture-world tests for coverage | 1 |
| `tools/worldbuild/local_types.json` | district boxes and their local families, written by Core's golden test, read by coverage | 2 |
| `src/OpenBike.Core/World/LocalDistricts.cs` | district registry: boxes, families, `Style` dispatch (West = today's `WestLondon.Style`) | 2 |
| `tests/OpenBike.Core.Tests/World/LocalDistrictsTests.cs` | registry tests plus the golden JSON check | 2 |
| `tools/assets/_landmark_survey.py` | shared survey: footprint plus LiDAR into `tools/assets/<wave>_survey.json` | 3 |
| `tools/assets/tests/test_landmark_survey.py` | survey tests on a stub LiDAR | 3 |
| `tools/assets/frontages.py` | discovers `tools/assets/_frontages_<wave>.py` modules; drops the fixed `== 89` count | 4 |
| `tools/assets/_frontages_<wave>.py` | one wave's frontage family builders and `FAMILIES` entries | each wave |
| `tools/assets/<wave>_landmarks.py` | one wave's landmark builders (Blender), reading `<wave>_survey.json` | each wave |
| `tools/assets/tests/test_<wave>_landmarks.py` | one wave's landmark tests | each wave |

---

### Task 1: Coverage CLI

Branch `feat/w5-coverage` (worktree `.git/wt/w5-coverage`). Port the 2026-12-14 baseline script
(`C:\Users\Timothy Wong\AppData\Local\Temp\claude\s\816432840162\scratchpad\lm.py`, copied into the task's notes) to a
module. Load only the chunks a route's 30 m buffer touches: chunk folder `<i>_<j>` covers E `i*500`, N `j*500`. The
baseline took over 5 minutes because it parsed all 306 chunks. Read every JSON with `encoding="utf-8"`.

**Files:**
- Create: `tools/worldbuild/worldbuild/coverage.py`
- Create: `tools/worldbuild/tests/test_coverage.py`
- Create: `tools/worldbuild/local_types.json` (seed below; Task 2 makes it a golden file)

**Interfaces:**
- Consumes:
  - `game/world_data/<area>/{graph.json,routes.json,facades.json,chunks/*/world.json}`;
  - `src/OpenBike.Core/World/NearbySite.cs`, parsed by the regex `((?:"osm-[\d-]+"(?:\s*or\s*)?)+)\s*=>\s*"([\w-]+)"`;
  - `game/assets/manifest/regents.json` (`assets[].replaces`);
  - `game/assets/models/**/*.glb` (present models);
  - `tools/worldbuild/local_types.json`.
- Produces:
  - `named_ids(root: Path) -> dict[str, str]`: footprint id to model name, only models with a GLB under
    `game/assets/models/`.
  - `load_local_types(root: Path) -> list[District]`, where
    `District(name: str, box: tuple[float, float, float, float], families: list[str], max_height_m: float)`.
  - `classify(building: dict, facade: dict | None, named: dict[str, str], districts: list[District]) -> str`, one of
    `"named"`, `"local_type"` or `"generic"`.
  - `route_coverage(world: Path, root: Path, route_ids: list[str] | None = None) -> list[RouteCoverage]`, where
    `RouteCoverage(route: str, length_m: float, built_km: float, near15: Counts, near30: Counts, named_models: int)` and
    `Counts(total: int, named: int, local_type: int, generic: int)`, plus the property
    `RouteCoverage.share30 -> float` (named plus local type, over total, at 30 m) and `RouteCoverage.per_km -> float`
    (named models over `built_km`).
  - CLI: `python -m worldbuild.coverage [--area london_p1] [--route <id>] [--json]`. It prints one row per route plus an
    `ALL` row of unique footprints, and exits 0.
  - `candidates(world: Path, route_id: str, nhle: Path | None) -> list[Candidate]`, where
    `Candidate(along_m: int, id: str, name: str, grade: str | None, nhle: str | None, height_m: float, named: bool)`. It
    lists the footprints within 30 m that carry an OSM listing tag (`facades.json` `grade`/`nhle`) or contain a point of
    Historic England's open listed-building dataset (NHLE "Listed Buildings" points, OGL v3), sorted by `along_m`.
    - The dataset is downloaded by hand once to `tools/worldbuild/data/raw/nhle/` (gitignored); its path is the default
      of `--nhle`.
    - OSM tags only about 500 of the 46 364 footprints, so the NHLE points are what find Barnes's and Richmond's listed
      buildings.
    - CLI: `--route <id> --candidates`.

`local_types.json` seed, which is today's West district (`WestLondon.InDistrict`, `WestLondon.Style`'s outer guard):

```json
{"districts": [{"name": "west", "box": [517450, 179650, 525940, 181150], "families": ["WestHouse", "Parade"], "max_height_m": 22}]}
```

- [ ] **Step 1: Write the failing tests** in `tools/worldbuild/tests/test_coverage.py`. Use a `tmp_path` world:
  - one straight edge from (0,0) to (1000,0);
  - a route `r` over it in `dir` 1;
  - an out-and-back route `rb` over it twice, `dir` 1 then −1;
  - buildings at 10 m, 25 m and 50 m from the edge;
  - building `osm-7`'s footprint written into two chunk files;
  - a fake `NearbySite.cs` with `"osm-1" => "hero-a"` and `"osm-2" => "hero-b"`, with only `hero-a.glb` present;
  - a district box covering building `osm-3`, which has a `street` in `facades.json`.

```python
def test_named_needs_its_glb(world): assert coverage.named_ids(world.root) == {"osm-1": "hero-a"}
def test_classify_named_local_generic(world):
    assert [coverage.classify(b, world.facades.get(b["id"]), world.named, world.districts) for b in world.buildings] == \
        ["named", "generic", "local_type", "generic"]          # osm-1, osm-2 (no GLB), osm-3 (in box, fronts a street), osm-7
def test_bands(world):
    r, = coverage.route_coverage(world.dir, world.root, ["r"])
    assert (r.near15.total, r.near30.total) == (2, 3)          # 10 m and 25 m in 30; only 10 m in 15 (+ the two-chunk one at 12 m)
def test_out_and_back_counts_once(world):
    r, rb = coverage.route_coverage(world.dir, world.root, ["r", "rb"])
    assert rb.near30 == r.near30
def test_footprint_in_two_chunks_counts_once(world):
    r, = coverage.route_coverage(world.dir, world.root, ["r"])
    assert r.near30.generic == 2                                # osm-7 once
def test_local_type_respects_height(world): ...                # osm-3 at 23 m tall -> "generic" (max_height_m 22)
def test_cli_json(world, capsys):
    coverage.main(["--area", world.area, "--route", "r", "--json"], root=world.root)
    assert json.loads(capsys.readouterr().out)[0]["route"] == "r"
def test_candidates_from_tags_and_nhle(world):                  # osm-3 tagged II*; osm-7 holds a fixture NHLE point (grade I)
    assert [(c.id, c.grade) for c in coverage.candidates(world.dir, "r", world.nhle)] == [("osm-3", "II*"), ("osm-7", "I")]
def test_real_baseline():                                       # skipped when game/world_data is not built
    r = {c.route: c for c in coverage.route_coverage(WORLD, ROOT, ["albert-bridge"])}["albert-bridge"]
    assert (r.near30.total, r.near30.named) == (1326, 5)        # 2026-12-14 baseline, before any wave
```

  The fixture's positions set the counts. Write the fixture so the comments hold, and fix the numbers in the assertions
  to match the fixture. `test_real_baseline` pins the baseline table in the spec conversation (albert-bridge: 1326
  footprints, 5 landmark footprints, at 30 m) and is updated by each wave.

- [ ] **Step 2: Run them to verify they fail.**
  Run: `& $py -m pytest tools/worldbuild/tests/test_coverage.py -q`. Expected: FAIL (`ModuleNotFoundError:
  worldbuild.coverage`).

- [ ] **Step 3: Implement `coverage.py`.**
  - `classify`: `named` if the id is in `named`. Otherwise `local_type` when the footprint centroid lies in a district
    box, `facade` has a `street`, and `height_m <= max_height_m`. Otherwise `generic`.
    `# ponytail: mirrors LocalDistricts.Style's outer guards only (box, fronts a street, height); exact per-wall
    attribution would need a Core export.`
  - `built_km`: count 1 km steps along the route that have at least one footprint within 30 m, so park stretches don't
    dilute the per-km figure. This is my call (spec gap); it is stated in the table header.

- [ ] **Step 4: Run the tests to verify they pass.** Run the same command. Expected: PASS.

- [ ] **Step 5: Print the real table.**
  Run: `& $py -m worldbuild.coverage` from `tools/worldbuild` with `game/world_data` copied in from the primary checkout.
  Expected: 15 rows plus `ALL`, at 30 m: `ALL 6408 … named 142`. The `local_type` column is non-zero on the Ealing run.

- [ ] **Step 6: Commit.**
  `git add tools/worldbuild/worldbuild/coverage.py tools/worldbuild/tests/test_coverage.py tools/worldbuild/local_types.json`
  then `git commit -m "feat(worldbuild): measure landmark and local-type coverage per route"`.

### Task 2: District registry in Core

Same branch as Task 1. Generalise the West district hook in `LondonFrontages.Walls`
(`src/OpenBike.Core/World/LondonFrontages.cs:89` and `:138-145`) so every wave adds a district without touching that
method.

**Files:**
- Create: `src/OpenBike.Core/World/LocalDistricts.cs`
- Modify: `src/OpenBike.Core/World/LondonFrontages.cs:3` (the `LondonBay` enum, one value per line, so waves append without
  conflicts), `:89` and `:138-145`
- Create: `tests/OpenBike.Core.Tests/World/LocalDistrictsTests.cs`
- Modify: `tools/worldbuild/local_types.json` (now a golden file)

**Interfaces:**
- Produces:
  - `public sealed record LocalDistrict(string Name, double E0, double N0, double E1, double N1, IReadOnlyList<LondonBay> Families, double MaxHeightM, LocalStyle Style)`;
  - `public delegate (LondonBay Bay, int? Elevation, double Pitch)? LocalStyle(Building b, FacadeTags? tags, string road, double east, double north, double width, uint seed)`;
  - `public static class LocalDistricts`, with `IReadOnlyList<LocalDistrict> All` and
    `LocalDistrict? At(double e, double n)` (the first whose box holds the point);
  - `public static string Json()`: the `local_types.json` text, `{"districts":[{name, box:[E0,N0,E1,N1], families:[…], max_height_m}]}`,
    indented with 1 space and ending in a newline.
  - `All[0]` is `west`: box `(517450, 179650, 525940, 181150)`, families `[WestHouse, Parade]`, `MaxHeightM` 22, and
    `Style` calls `WestLondon.Style`, ignoring `north`.
- Consumes: `WestLondon.Style`, `WestLondon.InDistrict` (unchanged).

- [ ] **Step 1: Write the failing tests** in `LocalDistrictsTests.cs`:
  - `West_matches_WestLondon_InDistrict`: for 200 seeded random points in an envelope 1 km wider than the West box,
    `(LocalDistricts.At(e, n)?.Name == "west") == WestLondon.InDistrict(e, n)`.
  - `Boxes_do_not_overlap`: for every pair in `All`, the boxes are disjoint.
  - `Golden_json_is_current`: `File.ReadAllText(<repo>/tools/worldbuild/local_types.json) == LocalDistricts.Json()`, with
    the repo root found as `FrontageKitTests` finds it. The failure message says to regenerate with
    `dotnet test --filter Golden_json_is_current -e OPENBIKE_WRITE_GOLDEN=1`; with that variable set, the test writes
    the file and passes.
  - `LondonFrontageTests` stays green unchanged. That proves the West walls are byte-identical.
- [ ] **Step 2: Run them to verify they fail.**
  Run: `dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~LocalDistrictsTests"`. Expected: FAIL to
  compile (`LocalDistricts` missing).
- [ ] **Step 3: Implement the registry.** In `LondonFrontages.Walls`:
  - replace `var west = WestLondon.InDistrict(...)` with `var local = LocalDistricts.At(ring[0][0], ring[0][1]);`;
  - replace the `west && … WestLondon.Style(...)` condition with
    `local is not null && road is not null && local.Style(building, tags, road, east, north, width, seed) is { } style && (_kit is null || _kit.ContainsKey(style.Bay))`.

  Split the `LondonBay` enum to one value per line.
- [ ] **Step 4: Run the whole suite.**
  Run: `dotnet test` (Core and Ble). Expected: all PASS, with no change in `LondonFrontageTests`, `LondonFacadesTests` or
  `NearbySiteTests`.
- [ ] **Step 5: Commit.**
  `git commit -am "refactor(core): district registry for local frontage families"`. Add the new files first.
- [ ] **Step 6: Open the PR.** Merge `feat/w5-coverage` into `release-1.4` before any wave branches off.

### Task 3: Shared landmark survey

Same branch. One survey for every wave, so wave scripts never re-implement `_city_survey.py`. Reuse `_city_survey.Lidar`
(tile cache, `at(kind, pts)`) and `_city_survey.grid`.

**Files:**
- Create: `tools/assets/_landmark_survey.py`
- Create: `tools/assets/tests/test_landmark_survey.py`

**Interfaces:**
- Produces:
  - `survey_site(name: str, ids: list[str], world: Path, lidar, toward: tuple[float, float] | None = None) -> dict`.
    The result has `{"ways": [osm ids], "site": [e, n], "bearing": deg, "ground": m, "ground_min": m, "eaves": m, "top": m,
    "levels": int, "outline": [[x, y], …], "grade": str | None, "nhle": str | None}`.
    - The outline is the union of the ids' chunk footprints, counter-clockwise, simplified 0.3 m, relative to `site`.
    - `site` is the outline centroid, rounded to 0.1 m.
    - `bearing` faces the nearest point of `toward` (the route): +y points at the street.
    - `ground` is the DTM median on a 1 m grid inside the outline; `ground_min` is its minimum.
    - `eaves` is the DSM 60th percentile; `top` is the DSM maximum.
    - `levels` is `round((eaves - ground) / 3.4)`, at least 1.
    - `grade` and `nhle` come from `facades.json`.
  - `main(argv)`: `python tools/assets/_landmark_survey.py <wave> <name>=<id>[,<id>…] … [--route <route-id>]`. It writes
    or merges `tools/assets/<wave>_survey.json`, keys sorted, indented with 1 space.
- The output's keys are a superset of `districts.json`'s per-plot keys, so `district_landmarks.elevation`, `entrance` and
  `roof` can build a plain block from it. Each wave writes bespoke builders for its landmarks.

- [ ] **Step 1: Write the failing tests** with a stub LiDAR whose `at("dtm", pts)` is `10 + 0.1 * e_local` (a slope) and
  whose `at("dsm", pts)` is 25 inside a 20 × 10 m square:
  - `test_outline_ccw_and_relative`: signed area > 0; the centroid of the outline is within 0.05 m of (0, 0).
  - `test_heights_on_slope`: `ground_min < ground`; `top == 25`.
  - `test_bearing_faces_toward`: with `toward` 30 m due south, the bearing is 180 ± 1.
  - `test_two_ids_union`: two adjacent squares give one ring.
  - `test_grade_from_facades`: `grade == "II*"` for a fixture `facades.json` entry.
- [ ] **Step 2: Run them to verify they fail.**
  Run: `& $py -m pytest tools/assets/tests/test_landmark_survey.py -q`. Expected: FAIL (import error).
- [ ] **Step 3: Implement `_landmark_survey.py`.**
- [ ] **Step 4: Run the tests to verify they pass.** Expected: PASS.
- [ ] **Step 5: Commit.** `feat(assets): shared footprint and LiDAR survey for route landmarks`

### Task 4: Per-wave frontage modules

Same branch. Today `frontages.py` hard-codes its families and asserts `len(models) == 89`. Parallel waves would conflict
there and in the regenerated `frontages.json`.

**Files:**
- Modify: `tools/assets/frontages.py:1500-1614` (`FAMILIES`, `OWN_ROOFS`, `main`)
- Modify: `tools/assets/tests/test_frontages.py`

**Interfaces:**
- Produces: a module `tools/assets/_frontages_<wave>.py` exposes:
  - `MODELS: dict[str, Callable[[], Bay]]`;
  - `FAMILIES: dict[str, list[tuple[str, int]]]` (bay name to `(file, sign_base)`, four entries, or one for a single
    store);
  - `OWN_ROOFS: set[str]`.

  `frontages.main` imports every `HERE.glob("_frontages_*.py")` in sorted order and merges them; a duplicate name raises.
  `Bay` and the builders (`west_house`, `parade`, `low_shop`, `mansion_block`, `shopfront_variant`, …) are importable
  from `frontages`.
- Consumes: `Bay`, `TRI_BUDGET`, `manifest()`.

- [ ] **Step 1: Write the failing test** `test_wave_modules_merge`. It writes a temporary `_frontages_zz.py` with one
  family of four `west_house` variants and asserts that `frontages.collect()` (new: returns `(models, families,
  own_roofs)`) contains them. A second module repeating a name raises `ValueError`.
- [ ] **Step 2: Run it to verify it fails.**
  Run: `& $py -m pytest tools/assets/tests/test_frontages.py -q -k wave_modules`. Expected: FAIL (`collect` missing).
- [ ] **Step 3: Add `collect()`.** Replace `assert len(models) == … == 89` with the uniqueness check `collect()` does.
- [ ] **Step 4: Rebuild and compare.** Run `& $py tools/assets/build_assets.py frontages` and the asset tests. Expected:
  PASS, and `git diff --stat game/assets/manifest/frontages.json` is empty: no wave modules exist yet, so the output is
  identical.
- [ ] **Step 5: Commit.** `refactor(assets): frontage families from per-wave modules`

---

## Wave template (Tasks 5-12 each follow it)

**Every wave is its own branch, `feat/w5-wave-<route-id>`, cut from `release-1.4` after Tasks 1-4 merge. Its worktree is
`.git/wt/w5-<route-id>`. All waves run in parallel.** Each dispatches its landmarks to parallel subagents in Blender (one
model per subagent), then serialises steps W5-W7.

Merge seams between parallel waves. Two branches that each add a line straight after the same line conflict in git, so
the shared C# lists carry one anchor comment per wave, each followed by a blank line, and a wave adds its lines only
directly under its own anchor. The anchors are `// W5 albert-bridge`, `// W5 barnes`, `// W5 richmond`,
`// W5 albert-hall`, `// W5 ealing-broadway-trafalgar-square`, `// W5 task-10 (R1, R2)`, `// W5 task-11 (R3)` and
`// W5 task-12 (R4, R5)`.

| Seam | Rule |
|---|---|
| `NearbySite.ReplacedBy` (`NearbySite.cs`) | Add arms under the wave's anchor, above `_ => null`. Before adding an arm, check the release branch for the id: a duplicate switch arm fails to compile after the merge. An id in the shared Knightsbridge and Chelsea streets belongs to the earliest wave that lists it. |
| `LondonBay` enum (`LondonFrontages.cs`) | One value per line under the wave's anchor. |
| `LocalDistricts.All` (`LocalDistricts.cs`) | The wave's entries under its anchor. |
| `LondonFacades.HasRoofline` (`LondonFacades.cs`) | One `or LondonBay.<Bay>` line per family under the wave's anchor (the `or` leads the line). |
| Core tests | In a new per-wave file, `tests/OpenBike.Core.Tests/World/W5<Route>Tests.cs`, not appended to `LocalDistrictsTests` or `NearbySiteTests`. |
| `heritage.json`, `destinations.json` | Append entries. |
| `content/landmarks/SOURCES.md` and `content/urban/SOURCES.md` | One new `##` section per wave. |
| `frontages.json`, `tools/worldbuild/local_types.json` | After a merge, regenerate on the release branch (`build_assets.py frontages`; `OPENBIKE_WRITE_GOLDEN=1`), never hand-merge them. |
| The rebuilt frontage kit | A wave commits its new GLBs, their `.import` files and its regenerated `frontages.json` (FrontageKitTests reads it). `build_assets.py frontages` also rewrites every existing kit GLB and `content/urban/london-frontages.blend` (3.9 MB); revert only those after the wave's local rebuild. On merge, a `frontages.json` conflict is settled by regenerating it, never by hand-merging. A single-store family needs `FrontageKit.cs:44` relaxed, in the wave that adds it. The release branch rebuilds the kit once after the merges, as "chore(assets): rebuild the wave G frontage kit" did. |
| `qa_allowlist.json` | Untouched. |

Each wave owns:

- `tools/assets/<wave>_landmarks.py` (`<wave>` is the route id with `-` changed to `_`)
- `tools/assets/<wave>_survey.json`
- `tools/assets/tests/test_<wave>_landmarks.py`
- `tools/assets/_frontages_<wave>.py`
- a `LocalDistricts.All` entry
- its `NearbySite` arms
- `tests/OpenBike.Core.Tests/World/W5<Route>Tests.cs`

**W1. Survey.**
- Run `& $py -m worldbuild.coverage --route <id>` and save the table in the PR description as "before".
- Read `build/audit/<id>.csv` (W3); if it is absent, run `python -m worldbuild.audit_route <id>`.
- List the candidates: run `& $py -m worldbuild.coverage --route <id> --candidates`, then add the named OSM buildings
  within 30 m and the wave's list below.
- **Local landmarks, too.** Walk the whole route in `london_live.py` (Street View and 3D Tiles), and use the Places API
  in the same look-only way.
  - Note every building a local would steer by, listed or not: police and fire stations, town halls, libraries,
    stations, big supermarkets, pubs on corners, cinemas, churches, odd towers. The owner's examples are Acton Police
    Station and Morrisons.
  - For each, find the OSM building id and the name OSM gives it. The repo stores only OSM ids and names. No Places
    data, ids or ratings are saved.
- Open the worst 20 audit rows and each candidate in `london_live.py`, look only, and note what a local would name there.
  Write the notes in the PR, not in the repo.
- **Brands.** A recognisable shop or supermarket is modelled by its shape, materials and colours. Its brand name, logo
  and trade dress stay off, as the urban SOURCES.md says; the fascia gets a generic trade word. Civic crests (for
  example the Met Police's) stay off too; a plain "POLICE" in W1 lettering is fine.

**W2. Pick.** Choose named landmarks by local recognisability first (what a rider would say "I'm at the X" by, listed
or not), then grade, then prominence, and two to four local types until the plan meets the
targets on paper:

- **landmarks needed** = `ceil(built_km) − named_models_now`;
- **local-type footprints needed** = `0.10 × near30.total − named − local_type_now`.

Record the picks with each one's OSM ids and NHLE number in the script docstring.

**W3. Survey the picks.** Run
`& $py tools/assets/_landmark_survey.py <wave> <name>=<osm-id>[,…] … --route <id>` to write `<wave>_survey.json`. Commit it.

**W4. Model each landmark.** Dispatch one subagent per landmark, in parallel, each in Blender 5.3. Load the
blender-hardsurface-modeling and blender-asset-qa skills.

- The builder `def <name>(p: dict) -> KitMesh` goes in `<wave>_landmarks.py`, in the style of
  `district_landmarks.py`/`civic.py`. Import `KitMesh`, `slab_y`, `prism`, `lathe`, `rod` and `export` from
  `city_landmarks` and `urban`, and use `inscription` from `_lettering`.
- Build in the survey frame: x across, y along the bearing, z metres OD. Export with `export(name, m, 15000, p["bearing"])`.
- Silhouette first (art bible §1). Proportions come from the list entry and look-only photographs. Never trace.
- Each script has a module-level `INSCRIPTIONS: dict[str, list[tuple[str, str]]]` mapping a model to its `(text, source)`
  pairs. The builder letters only those.
- Write the test file `test_<wave>_landmarks.py`, parametrised over the wave's models, with the shapes of
  `test_nine_landmarks.py` and `test_city_landmarks.py`:
  - `test_sited_at_survey` (`heritage.json` site equals the survey site);
  - `test_top_matches_lidar` (top within 1.5 m of `top`, or a cited spire or statue above it);
  - `test_base_meets_lowest_ground` (lowest vertex ≤ `ground_min` + 0.05, and every outline vertex has geometry down to
    the DTM under it ± 0.1);
  - `test_finish_and_budget` (`COLOR_0` on every primitive, faces ≤ 15 000);
  - `test_inscriptions_are_sourced` (each `INSCRIPTIONS` entry has a non-empty source, and no text equals the OSM `name`
    of a building within 50 m, except a church or institution's carved dedication cited in the list entry; OSM's `brand`
    is not in the world data, neither `facades.json`, the chunks nor `poi.json`, so the name is the only check);
  - `test_lane_corridors_of_every_mapped_road_are_clear` (copy the helper in `test_city_landmarks.py:146-200`).
- Run `& $py tools/assets/build_assets.py <wave>_landmarks`. Expected: built, QA clean (0 floating, 0 inside-out,
  0 z-fighting), review sheets in `build/asset-review/`, tests PASS. Read each sheet against the look-only photographs,
  and iterate until the silhouette and proportions read right.

**W5. Model the local types.** In `_frontages_<wave>.py`, write two to four families of four elevations each, built from
`frontages.py`'s builders, each within the 4 500-triangle budget. Families with a roofline need two non-mansards, then two
mansards; otherwise add the family to `OWN_ROOFS`. Then:

- add the `LondonBay` values (one per line, under the wave's anchor). A district family's wall takes its count from its
  `Style`'s pitch, so it needs no arm in `Walls`' `expectedWidth` switch;
- if a family has no roofline split, add it to `LondonFacades.HasRoofline`;
- add the `LocalDistricts.All` entry, with a box drawn tight to the route's streets (not overlapping any other box) and
  a `Style` function shaped like `WestLondon.Style`. Its guards are height, use and shop tags from `facades.json`, and
  eastings or northings for the stretches;
  - inside a district, `Walls` no longer skips buildings under 4.7 m (`LondonFrontages.cs:133`). Where `Style` returns
    null, a low building of mews masonry falls through to the mews rule, which has no height guard (`:201`, and the
    primary-wall rule at `:203-206`). `Style` should return a bay for low buildings, or guard them on purpose;
- regenerate `local_types.json` (`OPENBIKE_WRITE_GOLDEN=1`);
- add a theory to the wave's `W5<Route>Tests.cs`: three real buildings from the district (ids from `facades.json`) get
  the expected bays.

Run `& $py tools/assets/build_assets.py frontages` and `dotnet test`. Expected: PASS.

**W6. Wire in.**
- Append each landmark to `heritage.json` as `{"name", "kit_only": true, "site": {"e", "n"}}`. Add its `.glb.import` with
  `meshes/generate_lods=false`, then run `& $env:GODOT --headless --path game --import`.
- Add its arms in `NearbySite.ReplacedBy`.
- Append its `destinations.json` entry (contract 5): `importance` 3 for grade I or the route's headline, 2 for grade
  II\*, 1 otherwise; `cameo` null (W6 fills it).
- **Test step:** in the wave's `W5<Route>Tests.cs`, add `InlineData` for every new id, asserting:
  - `ReplacedBy` returns the model;
  - `Replaces(area, id, emptySet)` is false (Review Focus 1);
  - `StreetFurniture.FaceM(area, id, {model}, regents) > 0`;
  - `NearbySite.Replaces("london_p1", id, {model})` is true (Review Focus 2). `SceneryBuilder.Common` skips a building
    this returns true for (`SceneryBuilder.cs:354`) before `frontages?.Fit` fits its walls, so the replaced building
    gets no frontage. `LondonFrontages.Walls` itself knows nothing of replacement.

  Use `WorldFixture` if the building is in its fixture; otherwise build the `Building` from the survey outline.
- Run `dotnet test`. Expected: PASS.

**W7. Sources, measure and ride.**
- Write one `content/landmarks/SOURCES.md` section and one `content/urban/SOURCES.md` section per wave, in the existing
  sections' wording. They cover the OSM ways, LiDAR tiles, NHLE list entries and look-only photograph links; add
  "Street View and 3D Tiles consulted for comparison only" where they were used, and the fonts used for lettering.
- Run `dotnet test tests/OpenBike.Core.Tests --filter Write_local_walls -e OPENBIKE_WRITE_LOCAL_WALLS=1` (it writes
  `build/coverage/london_p1_local_walls.json`, the walls `coverage` counts as local types), then
  `& $py -m worldbuild.coverage --route <id>`. Expected: `share30 ≥ 0.10` and `per_km ≥ 1.0`; update
  `test_real_baseline`'s figures.
- Re-run the audit. Expected: no `empty_frontage` row, or each remaining one has a reason in the PR.
- Run `./build.ps1` without `-NoLaneCheck`. Expected: lane check 0.
- Run `& $env:GODOT --path game -- --ride <id> --perf --perf-lap --settings-path $env:TEMP/ob-perf/s.json --rides-dir
  $env:TEMP/ob-perf/rides`. Expected: no frame over 100 ms, 1% low at least 30 FPS.
- Capture in-game screenshots (`--screenshot` at each new landmark) for the owner's final-test list.
- Commit: `feat(assets): <route> landmarks and local types (W5)`. Open the PR into `release-1.4` (or `release-1.5`).

---

### Task 5: Wave 1, `albert-bridge` (Putney, Albert Bridge and Knightsbridge)

Branch `feat/w5-wave-albert-bridge`.

**Baseline:** 14.5 km; 1 326 footprints within 30 m, 5 named (0.4%), 4 models.
**Targets:** about 13 built km means ≥ 13 named models, so about 10 new; ≥ 133 named or local-type footprints.

**Named landmark candidates**, all within 30 m of the route. The OSM ids, and the grades and NHLE numbers where OSM tags
them, come from the chunks and `facades.json` (2026-12-14). OSM tags only some listed buildings, so W1 checks every grade
against the list entry. Priority order:

| # | Model | OSM | Grade, NHLE (OSM tag) | Why |
|---|---|---|---|---|
| 1 | `harrods` | osm-25739565 | II\*, 1294346 | terracotta and dome on Brompton Road; no lettering |
| 2 | `v-and-a` | osm-29795 | tagged II, 1190187 (check) | Victoria and Albert Museum: Aston Webb's Cromwell Road front and crown lantern. The footprint is 32 789 m²: the survey cannot split a footprint, so the model replaces the whole OSM footprint and builds the back ranges as plain blocks |
| 3 | `brompton-oratory` | osm-851727368 | tagged II, 1358123 (check) | dome and Italian Baroque front on Brompton Road |
| 4 | `st-lukes-chelsea` | osm-38215816 | I, 1265622 | Gothic Revival church, flying buttresses and tower, Sydney Street |
| 5 | `the-lanesborough` | osm-38318289 | II\*, 1277491 | Wilkins's stucco front at Hyde Park Corner, beside existing Apsley House |
| 6 | `royal-artillery-memorial` | osm-185084284 | I, 1231613 | Jagger's memorial at Hyde Park Corner. A monument: its bronze figures follow `tools/assets/statues/README.md` |
| 7 | `the-ritz` | osm-26706806 | II\*, 1226499 | French château front and arcade on Piccadilly |
| 8 | `cambridge-house` | osm-237702955 | I, 1226748 | 94 Piccadilly, Palladian front behind its forecourt |
| 9 | `burlington-house` | osm-3848545 | (check) | the Royal Academy's Piccadilly range and arch |
| 10 | `palace-theatre` | osm-149173471 | II\*, 1066339 | red brick and terracotta at Cambridge Circus |
| 11 | `shaftesbury-avenue-theatres` | osm-149173469, osm-149173453, osm-149173466, osm-149173477 | II: 1264706, 1236173, 1236174, 1236175 | Lyric, Apollo, Gielgud and Sondheim: four GLBs from one builder, with no theatre names lettered |
| 12 | `st-mary-putney` | osm-96128938 | (check) | Putney's church by the bridge; Perpendicular tower |
| 13 | `park-tower-knightsbridge` | osm-300351504 | not listed | 1973 cylindrical tower, the Knightsbridge skyline |
| 14 | `brompton-road-station` | osm-231522322 | (check) | ox-blood faience station front |

Also within 30 m and grade I: `osm-237697402` (106 Piccadilly, 1226811) and the Albany courtyard pieces (`osm-217873693`,
1209755). Model these only if the targets need them.

**Local types**, two to four of these:

| District box (W5 sets the exact box) | Family | Look |
|---|---|---|
| Putney (High Street, Lower Richmond Road) | `PutneyParade` | Victorian two-to-three-storey shops over a parade, stock brick, stone dressings |
| Wandsworth and Battersea riverside (York Road) | `RiversideBlock` | 2000s balconied brick-and-glass blocks |
| Chelsea (Oakley Street) and Knightsbridge (Hans Place, Brompton Road) | `RedMansion` | "Pont Street Dutch" red brick and terracotta mansion blocks with shaped gables |
| Piccadilly (Mayfair edge) | none | the existing `DepartmentStore` and `StoneArch` cover it; generic, it does not count |

- [ ] Steps W1-W7 above, for `albert-bridge`.

### Task 6: Wave 2, `barnes` (Richmond Park to Shepherd's Bush)

Branch `feat/w5-wave-barnes`.

**Baseline:** 7.3 km; 724 footprints within 30 m, 3 named (0.4%).
**Targets:** ≥ about 7 named models, so about 4 new; ≥ 73 named or local-type footprints.

**Named landmark candidates.** OSM tags only one listed building within 30 m (`osm-857606451` Templeton House, II,
1065517, Priory Lane), so W1 relies on the NHLE points (Task 1 `candidates`):
- `st-mary-barnes` (osm-462981981)
- `castelnau-library` (osm-633322861)
- the Old Fire Station, Shepherd's Bush (osm-13132325 and osm-13132325-1, both ids)
- Shepherd's Bush station (osm-112603228)
- Barnes village's Church Road parade buildings (W1 picks from `facades.json` grades)

Existing on the route: Hammersmith Bridge, Hammersmith Library, Olympic Studios, Bush Empire.

**Local types:**
- `CastelnauVilla`: paired 1840s stucco villas with shallow hipped roofs, Castelnau. The route's longest uniform stretch.
- `BarnesVillage`: Church Road's low brick and weatherboard shops.
- `BushTerrace`: Shepherd's Bush Road's Victorian terraces, now hotels.

- [ ] Steps W1-W7 above, for `barnes`.

### Task 7: Wave 3, `richmond` (Richmond Park and Kew Bridge)

Branch `feat/w5-wave-richmond`.

**Baseline:** 18.9 km; 657 footprints within 30 m, 3 named (0.5%).
**Targets:** the park loop has no buildings, so `built_km` is about 9; ≥ about 9 named models, so about 6 new;
≥ 66 named or local-type footprints.

**Named landmark candidates.** No building within 30 m carries an OSM listing tag, so W1 relies on the NHLE points:
- Richmond station
- the Royal Star and Garter Home on Richmond Hill (W1 checks it is within 30 m)
- Marianne North Gallery (osm-454770779)
- Museum No. 1, Kew (osm-55458978)
- the Jodrell Laboratory (osm-4805708; low priority)
- the London Museum of Water and Steam's standpipe tower at Kew Bridge
- Kew Bridge itself: a span model as `nine_landmarks.crossing`, through `worldbuild.bridges.SPANS`
- the Orange Tree Theatre (osm-432769892): its front is already measured in `WestLondon.Sites`; a model replaces that

Existing on the route: Richmond Old Town Hall, Richmond Theatre, St Anne's Kew, Palm House, Pagoda, Richmond Gate Lodge,
Pembroke Lodge.

**Local types:**
- `RichmondGeorgian`: Georgian brick terraces with parapets and fanlit doors, on Richmond Hill and Kew Green.
- `KewRoadVilla`: Victorian semi-detached villas with bays on Kew Road.
- `RichmondParade`: George Street's Victorian shopfronts.

- [ ] Steps W1-W7 above, for `richmond`.

### Tasks 8-12: later waves (template instances)

Same steps W1-W7. Each starts when its inputs exist:

- **Task 8:** `albert-hall` (1.1%). After W3's audit.
- **Task 9:** `ealing-broadway-trafalgar-square` (1.4%; the West district families already count). After W3's audit.
- **Task 10:** R1 and R2 (Palace to Limehouse, Palace to Tottenham Court Road). After W2's routes merge; R1 takes W3's
  Shadwell `empty_frontage` rows.
- **Task 11:** R3 (Battersea bridges to the Palace). After W2's routes merge; shares Chelsea and Battersea local types
  with Task 5. Reuse its `LocalDistricts` entries, don't duplicate them.
- **Task 12:** R4 and R5 (Acton to Kew Bridge and to Hammersmith). After W2's routes merge; reuse Tasks 5-7's Chiswick,
  Kew and West families where the boxes allow.

Each fills in its candidate table in W1-W2 before modelling.

## Self-review notes

- **Spec coverage:**
  - The W5 waves, the weakest-first order, both kinds of local type, the empty-frontage fill, the three targets,
    `coverage.py` as a committed tool, `destinations.json` appends, the Google-only-for-looking rule, W1 lettering, and the
    lane and perf gates are all covered.
  - Footprint-level kit models for repeated building types are not in Wave 1-3's picks: each district's repeated type
    reads as a frontage family. Add a footprint kit only when a wave's W2 finds a type a frontage can't express (e.g.
    freestanding Castelnau pairs seen end-on). `coverage.classify` already counts anything `LocalDistricts` styles.
- **Spec gap I decided:** "one named landmark per km" is measured per built-up km (`built_km`), or the Richmond Park loop
  could never pass.
