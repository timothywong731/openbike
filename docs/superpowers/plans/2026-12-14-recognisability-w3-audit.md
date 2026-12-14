# W3 Gap and Level Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `python -m worldbuild.audit_route <route-id>`. For every route it reports, against EA LiDAR and OSM, where
the game is missing standing structure and where it has the ground at the wrong level. Each finding comes with a link
for a look-only check in the local Google viewer.

**Architecture:**
- **Module:** a new `tools/worldbuild/worldbuild/audit_route.py`.
- **Pure core:** tag parsing, thresholds, clustering and the report writers, unit-tested with no data.
- **Data glue:** reads what the game draws (chunk `world.json` buildings and trees, the manifest sites), the game's own
  ground (`terrain.r32`), the cached EA DSM/DTM tiles and the cached OSM highway ways.
- **Viewer:** `london_live.py` learns every route and a `#route=<id>&m=<metres>` deep link, so each finding links to its
  spot.
- **Outputs:** go to `build/audit/` (gitignored) only.

**Tech Stack:** Python 3.13 (worldbuild venv), numpy, shapely 2, the existing `worldbuild.elevation`, `worldbuild.lidar`
and `worldbuild.osm`, and pytest. No new dependencies: there is no scipy in the venv, so connected components come from
`shapely.unary_union` of cell squares.

**Spec:** `docs/superpowers/specs/2026-12-14-london-recognisability-design.md` (W3). The index is
`docs/superpowers/plans/2026-12-14-recognisability-00-index.md`; its shared contracts 2 and 6 bind this plan.

## Global Constraints

**Output contract (index contract 2, verbatim):**
- The CSV is `build/audit/<route-id>.csv`, with columns `route,along_m,e,n,kind,severity,detail,live_url`.
- `kind` is `empty_frontage`, `deck` or `sunken`. `severity` is 1-3, 3 the worst.
- `build/audit/<route-id>.md` is the human summary.
- The CLI is `python -m worldbuild.audit_route <route-id> [--area london_p1]`.

**Rules from the spec:**
- **Empty frontage (spec):** the DSM minus the DTM shows standing structure **over 3 m** within **40 m** of the centreline,
  where the game places no building, kit model or landmark.
- **Level errors (spec):** the DSM shows a deck or walkway with ground clear under it where the game has ground. Or the DTM
  shows ground metres below the street, with stairs or ramps in OSM, where the game has flat ground. Candidates are
  confirmed against OSM.
- **Report (spec):** the worst 20 locations, each with a `london_live.py` URL.

**Google (index contract 6):** look-only, through `london_live.py`. The audit never calls Google; it only writes local
viewer URLs. Nothing from Google is saved.

**Working rules:**
- Outputs go under `build/` only. It is gitignored, so audit outputs are never committed.
- Python is `D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe`. Run from `tools/worldbuild`.
- World data and the raw cache come from the primary checkout: `game/world_data/london_p1` copied into the worktree, and
  `tools/worldbuild/data/raw` read through `--raw` (default `<primary>/tools/worldbuild/data/raw`).
- Tests that need built world data, the OSM cache or LiDAR tiles skip without them, like
  `tests/test_output_london_p1.py:15`.
- Never write the reference app's name. Commit subjects are `feat(worldbuild): …` / `test(worldbuild): …`.

## Review Focus

1. **Tree canopy on park and avenue routes read as missing buildings.** The DSM includes crowns. A park route must not fill
   with `empty_frontage` findings. This is pinned in Task 3 (the Hyde Park negative control) and Task 2 (a cluster under
   a tree mask is dropped).
2. **The same spot reported twice** on an out-and-back route, or one walkway reported once per 25 m. There is one finding
   per OSM way and one per frontage cluster. Pinned in Task 2 (`test_findings_dedupe_by_key`).
3. **No-data cells.** The Thames, tile edges and missing tiles give NaN in the DSM or DTM. They count as not tall, never
   crash and never flag. Pinned in Task 2 (`test_nan_cells_are_never_tall`).
4. **Indoor mall corridors at Canary Wharf** (`indoor=yes`, `covered=yes`, e.g. Cabot Place Mall) are not decks.
   **Covered footbridges** (Adams Plaza Bridge, `bridge=yes covered=yes`) are. Pinned in Task 2
   (`test_way_kind_covered_bridge_vs_indoor`).
5. **An unknown route id** exits with the list of valid ids and writes nothing. Pinned in Task 3
   (`test_unknown_route_lists_ids`).

## Parallelism

- **Task 1** (viewer) and **Task 2** (pure core) touch different files and run in parallel.
- **Task 3** (data glue, CLI, acceptance) needs both.
- **Task 4** (full run, calibration, docs) needs Task 3.

Branch `feat/w3-audit` from `release-1.4`, worktree `.git/wt/w3-audit`. Tasks 1 and 2 may run in two sub-worktrees
merged back into it, or one after the other.

---

### Task 1: Viewer knows every route and deep-links to a spot

**Files:**
- Modify: `tools/worldbuild/worldbuild/london_live.py:13-14` (`NINE`), `:38-57` (`viewpoints`)
- Modify: `tools/worldbuild/worldbuild/london_live.html:146-153` (startup)
- Test: `tools/worldbuild/tests/test_london_live.py`

**Interfaces:**
- **Produces:**
  - `london_live.ROUTE_IDS: tuple[str, ...] | None = None`. None means every route in `routes.json`, in file order. This
    replaces `NINE`.
  - `london_live.live_url(route_id: str, along_m: float, port: int = 8769) -> str`, which returns
    `f"http://127.0.0.1:{port}/#route={route_id}&m={round(along_m)}"`.
- **Page:** on load and on `hashchange`, `london_live.html` selects the route option whose value is `route` and moves the
  slider to the last stop whose `metres` is at or below `m`. Stops are every 25 m, so `index` is about `m/25`.

- [ ] **Step 1: Write the failing tests**

```python
def test_live_url_is_local_and_rounds_metres():
    assert live.live_url("canary-wharf", 1234.6) == "http://127.0.0.1:8769/#route=canary-wharf&m=1235"
    assert live.live_url("richmond", 0, port=9000) == "http://127.0.0.1:9000/#route=richmond&m=0"

def test_viewpoints_default_to_every_route(tmp_path, monkeypatch):
    # world with two routes "a" and "b" in routes.json (reuse the fixture builder of
    # test_reversed_route_positions_face_against_edge); ROUTE_IDS left None
    assert [r["id"] for r in live.viewpoints(tmp_path)] == ["a", "b"]
```

Also change `test_reversed_route_positions_face_against_edge:19` to `monkeypatch.setattr(live, "ROUTE_IDS",
("example",))`.

- [ ] **Step 2: Run them and confirm they fail**

Run `& $py -m pytest tests/test_london_live.py -q`. Expected: FAIL. `live_url` and `ROUTE_IDS` are not defined.

- [ ] **Step 3: Implement `ROUTE_IDS`, `live_url`, and `viewpoints` iterating `ROUTE_IDS or [r["id"] for r in routes]`.
  Add the hash handling to the HTML startup block.** No other behaviour changes. The `/street`, `/places` and `/tiles`
  guards stay as they are.

- [ ] **Step 4: Run the tests and confirm they pass**

Run `& $py -m pytest tests/test_london_live.py -q`. Expected: PASS, all tests in the file.

- [ ] **Step 5: Manual check**

Run `& $py -m worldbuild.london_live` and open `http://127.0.0.1:8769/#route=canary-wharf&m=5000`. The canary-wharf route
is selected and the slider sits at about 5000 m. Use no Google buttons for this check.

- [ ] **Step 6: Commit**

```bash
git add tools/worldbuild/worldbuild/london_live.py tools/worldbuild/worldbuild/london_live.html tools/worldbuild/tests/test_london_live.py
git commit -m "feat(worldbuild): open every route in the London viewer and deep-link to a spot"
```

---

### Task 2: Audit core: tags, thresholds, clusters, writers

**Files:**
- Create: `tools/worldbuild/worldbuild/audit_route.py` (pure part)
- Test: `tools/worldbuild/tests/test_audit_route.py`

**Interfaces:**
- **Produces:**
  - Calibration knobs, as module constants:
    - `TALL_M = 3.0` (spec) and `FLAT_M = 0.5`: a cell is flat when |DSM − median of its 3×3 DSM| < `FLAT_M`;
    - `MIN_FLAT = 0.6` and `MIN_AREA_M2 = 60.0`;
    - `FRONTAGE_NEAR_M = 6.0` (the carriageway is skipped) and `FRONTAGE_FAR_M = 40.0` (spec);
    - `LEVEL_FAR_M = 60.0`, `DECK_GAP_M = 2.5`, `SUNKEN_DROP_M = 2.5`;
    - `PLACED_PAD_M = 1.5`, `SITE_RADIUS_M = 8.0`, `GENUS_CROWN_M = 5.0`;
    - `HEADER = ("route","along_m","e","n","kind","severity","detail","live_url")`.
  - `@dataclass(frozen=True) class Finding: route: str; along_m: float; e: float; n: float; kind: str; severity: int;
    detail: str; key: str; magnitude: float`. `magnitude` is the gap, the drop or the area, used for ranking. `key` is the
    dedupe identity: `"way-<id>"` or `"cluster-<e>-<n>"` rounded to 5 m.
  - `levels(value: str | None) -> list[int]` parses `"1"`, `"-1;0"`, `"-1,-4"` and `"0;1"`. Missing or garbage gives `[]`.
  - `way_kind(tags: dict) -> str | None`. It returns None for `tunnel` (any value but `no`) and for `indoor=yes`, and for
    highway values outside footway, path, pedestrian, steps, cycleway and corridor. It returns `"deck"` for `bridge`
    (any value but `no`), for `layer` ≥ 1, or when `min(levels(level))` ≥ 1. Otherwise it returns `"sunken"`, because
    every remaining open-air pedestrian way is a sunken candidate, decided later by heights.
  - `deck_severity(dsm_minus_game: float) -> int | 0`: 0 below `DECK_GAP_M`; 3 at ≥ 5.0; 2 at ≥ 3.5; else 1.
  - `sunken_severity(street_minus_dtm: float) -> int | 0`: the same cut-points, with `SUNKEN_DROP_M`.
  - `tree_radius(height_m: float) -> float`, which returns `min(8.0, max(2.0, 0.3 * height_m))`.
  - `clusters(xy: np.ndarray, rise: np.ndarray, flat: np.ndarray, masked: np.ndarray, cell: float = 1.0) -> list[dict]`.
    - Keep cells with `rise > TALL_M` (NaN never passes) that are not masked.
    - Union their cell squares, then split into polygons.
    - Keep polygons with area ≥ `MIN_AREA_M2` whose kept cells are at least `MIN_FLAT` flat.
    - Each dict is `{"centroid": (e, n), "area": m2, "max_rise": m}`.
  - `frontage_severity(area_m2: float) -> int`: 3 at ≥ 400; 2 at ≥ 150; else 1.
  - `dedupe(findings: list[Finding]) -> list[Finding]` keeps the highest severity per `key`, then the lowest `along_m`.
  - `ranked(findings) -> list[Finding]` sorts by severity descending, then `magnitude` descending, then `along_m`.
  - `write_csv(path: Path, findings, live: Callable[[str, float], str]) -> None` writes `HEADER`, then one row per finding.
    `along_m`, `e` and `n` are rounded to 1 decimal place.
  - `write_md(path: Path, route_id: str, findings, live) -> None` writes:
    - a count per kind and severity;
    - the top 20 of `ranked`, each a line `- **<kind> s<severity>** at <along_m> m (E <e>, N <n>): <detail>. [look](<url>)`;
    - a footer: "Google views are a look-only check. Take every shape and height from OSM and LiDAR."

- [ ] **Step 1: Write the failing tests**

```python
def test_levels_parse_lists_and_garbage():
    assert levels("1") == [1]; assert levels("-1;0") == [-1, 0]; assert levels("-1,-4") == [-1, -4]
    assert levels(None) == [] and levels("roof") == []

def test_way_kind_covered_bridge_vs_indoor():
    assert way_kind({"highway": "footway", "bridge": "yes", "covered": "yes", "layer": "1"}) == "deck"   # Adams Plaza Bridge
    assert way_kind({"highway": "footway", "indoor": "yes", "covered": "yes", "layer": "-1"}) is None    # Cabot Place Mall
    assert way_kind({"highway": "footway", "layer": "-1", "tunnel": "yes"}) is None                      # Jubilee Place
    assert way_kind({"highway": "steps", "level": "0;1", "bridge": "yes"}) == "deck"
    assert way_kind({"highway": "pedestrian", "area": "yes", "level": "0"}) == "sunken"                  # Adams Plaza
    assert way_kind({"highway": "primary"}) is None

def test_severity_cuts():
    assert deck_severity(2.4) == 0 and deck_severity(2.5) == 1 and deck_severity(3.5) == 2 and deck_severity(7.1) == 3
    assert sunken_severity(5.0) == 3 and frontage_severity(399) == 2 and frontage_severity(60) == 1

def test_cluster_needs_area_flatness_and_no_mask():
    # 10x10 block of 1 m cells, rise 8 m, flat -> one cluster of ~100 m2; same block masked -> none;
    # same block rough (flat False) -> none; 5x5 block -> none (25 m2 < 60)
    ...

def test_nan_cells_are_never_tall():
    # a 10x10 block whose rise is NaN -> no cluster, no exception

def test_findings_dedupe_by_key():
    a = Finding("r", 100, 1, 1, "deck", 2, "x", "way-7", 3.0); b = Finding("r", 900, 1, 1, "deck", 3, "x", "way-7", 6.0)
    assert dedupe([a, b]) == [b]

def test_writers_follow_contract(tmp_path):
    write_csv(tmp_path / "r.csv", [Finding("r", 12.34, 5.0, 6.0, "sunken", 3, "drop 5.0 m", "way-1", 5.0)], lambda r, m: f"u{m}")
    assert (tmp_path / "r.csv").read_text().splitlines()[0] == ",".join(HEADER)
    # second row == "r,12.3,5.0,6.0,sunken,3,drop 5.0 m,u12.34"; md contains "[look](u12.34)" and the footer sentence
```

The `...` bodies build the arrays with `np.meshgrid`. Write them out in full.

- [ ] **Step 2: Run them and confirm they fail**

Run `& $py -m pytest tests/test_audit_route.py -q`. Expected: FAIL on import (the module does not exist).

- [ ] **Step 3: Implement the interfaces above in `audit_route.py`.**
  - `clusters`: `shapely.box` per kept cell, then `unary_union`, then `.geoms`. The flat fraction is counted over the cells
    whose centres fall in each polygon (`shapely.contains_xy`).
  - Comment it: `# ponytail: unary_union of cell boxes, O(cells); a raster labeller if routes ever exceed ~200k tall cells`.

- [ ] **Step 4: Run the tests and confirm they pass**

Run `& $py -m pytest tests/test_audit_route.py -q`. Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tools/worldbuild/worldbuild/audit_route.py tools/worldbuild/tests/test_audit_route.py
git commit -m "feat(worldbuild): audit core for empty frontage, decks and sunken ground"
```

---

### Task 3: Data glue, CLI and acceptance at the three sample sites

**Files:**
- Modify: `tools/worldbuild/worldbuild/audit_route.py` (data and CLI part)
- Test: `tools/worldbuild/tests/test_audit_route.py` (acceptance, data-gated)

**Interfaces:**
- **Consumes:**
  - From Task 1: `london_live.live_url(route_id, along_m)`.
  - From Task 2: everything listed there.
  - Existing:
    - `worldbuild.elevation.sample(raster_paths, pts) -> np.ndarray`, bilinear, NaN outside;
    - `worldbuild.lidar.tiles(bbox, geom)` and `worldbuild.lidar.ensure(bbox, out_dir, kind, geom)`. Tiles are cached as
      `<raw>/lidar/{dsm,dtm}/<e>_<n>.tif`;
    - `worldbuild.osm.fetch_area(area, bbox, raw)` and `worldbuild.osm.lines(osm) -> (tags, [(e, n)], way_id)`. These are
      the cached highway ways, footways included.
- **Produces:**
  - `route_points(world: Path, route_id: str) -> list[tuple[float, float, float]]`: (e, n, h), walking `routes.json`
    segments through `graph.json` edges in `dir` order, the same walk as `london_live.viewpoints`.
  - `game_ground(world: Path, pts: np.ndarray) -> np.ndarray`: bilinear from each point's chunk
    `chunks/<e//500>_<n//500>/terrain.r32`, `<f4` shaped `[rows, cols]`. Row 0 is `n0` and column 0 is `e0`, at the
    `cell_m` spacing in `world.json["terrain"]`. NaN where there is no chunk.
  - `drawn(world: Path, bbox) -> shapely geometry`: the union of every chunk building footprint buffered `PLACED_PAD_M`,
    plus every `game/assets/manifest/*.json` asset `site` {e, n} buffered `SITE_RADIUS_M`.
    - Replaced buildings stay in: their model stands on the footprint (`SceneryBuilder.Common` skips only the box, and
      `NearbySite`, `Regents`, `ParkKit` and `PalaceSite` place the model).
    - Comment it: `# ponytail: hand-placed game/world/london_p1/*.tscn content is not read; it sits at the Palace and
      Trafalgar, where the spec's gaps are not`.
  - `tree_mask(world: Path, bbox) -> shapely geometry`: chunk `trees` `[e, n, base, height]` buffered
    `tree_radius(height)`, plus `vegetation.json` `genera` points buffered `GENUS_CROWN_M`.
  - `audit(route_id: str, area: str = "london_p1", world: Path | None = None, raw: Path | None = None) -> list[Finding]`,
    built from four parts:
    - **(a) Empty frontage:**
      - Corridor: a 1 m grid over `buffer(FRONTAGE_FAR_M) − buffer(FRONTAGE_NEAR_M)` of the route line.
      - Masked: covered by `drawn` or `tree_mask`.
      - `rise = DSM − DTM`; flatness from the DSM in a 3×3 window via `numpy.lib.stride_tricks.sliding_window_view`.
      - Then `clusters`, then `Finding` with kind `empty_frontage`, `frontage_severity(area)` and detail
        `"<area> m² standing <max_rise> m, nothing drawn"`. `key` is `cluster-…`.
    - **(b) Decks:**
      - OSM ways within `LEVEL_FAR_M` of the line where `way_kind` is `"deck"`.
      - Sample every 2 m along the way: `gap = median(DSM − game_ground)`.
      - Keep it if `deck_severity(gap) > 0`. Detail: `"deck <gap> m over the game's ground (OSM way <id>)"`.
    - **(c) Sunken:**
      - OSM ways within `LEVEL_FAR_M` where `way_kind` is `"sunken"` and the way is not inside a drawn footprint.
      - `drop = h(nearest route point) − median(DTM along the way)`.
      - Keep it if `sunken_severity(drop) > 0`, `drop` is at least 1 m more than the median of
        (`h(route) − game_ground`), and the way is a closed area, `steps`, or has a negative level/layer. The middle rule
        means the game hasn't already lowered it.
      - Detail: `"<drop> m below the street (OSM way <id>)"`.
    - **(d) Finish:** `dedupe`; `along_m` comes from `LineString.project(Point(e, n))`.
    - Missing LiDAR tiles are fetched with `lidar.ensure`, as the world build does.
  - CLI: `python -m worldbuild.audit_route <route-id> [--area london_p1] [--world PATH] [--raw PATH]`.
    - It writes `<repo>/build/audit/<route-id>.csv` and `.md` with `live_url`, and prints both paths and the count per
      kind.
    - An unknown route raises `SystemExit("unknown route '<id>'; routes: <comma list>")` before any file is written.

- [ ] **Step 1: Write the failing acceptance tests**

The world is `game/world_data/london_p1`; the raw cache is from the primary checkout. Gate the module with
`pytest.mark.skipif` unless `graph.json`, `<raw>/lidar/dsm/*.tif` and `<raw>/osm_london_p1_nine.json` all exist. Run
`audit("canary-wharf")` once per module (a fixture).

```python
CANADA_MID = (537583.0, 180341.0)     # between One Canada Square (OSM way 5986754, centroid 537550,180304)
                                      # and 5 Canada Square (way 175512094, centroid 537617,180378)
ADAMS_PLAZA_WAY = 342133421           # highway=pedestrian area, level 0; DTM 6.3, deck streets ~11.3
ADAMS_BRIDGE_WAY = 704503449          # bridge=yes covered=yes layer 1; DSM 13.3 over game ground 6.2 (2026-12-14 probe)

def test_deck_between_one_and_five_canada_square(cw):
    assert any(f.kind == "deck" and math.dist((f.e, f.n), CANADA_MID) <= 30 for f in cw)

def test_adams_plaza_bridge_is_a_deck(cw):
    assert any(f.kind == "deck" and f.key == f"way-{ADAMS_BRIDGE_WAY}" and f.severity >= 2 for f in cw)

def test_adams_plaza_is_sunken(cw):
    assert any(f.kind == "sunken" and f.key == f"way-{ADAMS_PLAZA_WAY}" for f in cw)

def test_cable_street_shadwell_has_empty_frontage(cw):
    assert any(f.kind == "empty_frontage" and 535000 <= f.e <= 535800 and 180600 <= f.n <= 181000 for f in cw)

def test_hyde_park_canopy_is_not_missing_buildings():
    assert not [f for f in audit("hyde-park-loop") if f.kind == "empty_frontage" and f.severity == 3]

def test_unknown_route_lists_ids(tmp_path):
    with pytest.raises(SystemExit, match="routes: .*canary-wharf"):
        main(["no-such-route"])
    # and build/audit/no-such-route.csv does not exist
```

The canary-wharf route runs through Cable Street (CS3): 814 m of it lies within E 535000-535800, N 180600-181000. The
probe found 1,733 of 5,044 tall corridor cells there not covered by a chunk footprint, before the tree mask.

- [ ] **Step 2: Run them and confirm they fail**

Run `& $py -m pytest tests/test_audit_route.py -q -k "canada or adams or cable or hyde or unknown"`. Expected: FAIL.
`audit` and `main` are not defined. If the data is absent, the tests SKIP; then copy `game/world_data/` from the primary
checkout.

- [ ] **Step 3: Implement the "Produces" list above in `audit_route.py`, and its `main(argv=None)`.**

- [ ] **Step 4: Run the tests and confirm they pass**

Run `& $py -m pytest tests/test_audit_route.py -q`. Expected: PASS.
- **If the Cable Street or Hyde Park test fails,** print that corridor's counts: tall, drawn-covered, tree-masked, and
  clusters with area and flat fraction. Tune only `FLAT_M`, `MIN_FLAT`, `MIN_AREA_M2` and `tree_radius`.
- **Never** lower `TALL_M` below 3.0 or raise `FRONTAGE_FAR_M` above 40; those are the spec's.
- **If no setting passes both tests,** stop and report the counts rather than weakening a test.

- [ ] **Step 5: Run the whole worldbuild suite**

Run `& $py -m pytest tests -q`. Expected: PASS (data-gated tests may skip).

- [ ] **Step 6: Commit**

```bash
git add tools/worldbuild/worldbuild/audit_route.py tools/worldbuild/tests/test_audit_route.py
git commit -m "feat(worldbuild): audit routes for empty frontage, decks and sunken plazas against LiDAR and OSM"
```

---

### Task 4: Run every route, document, hand off

**Files:**
- Modify: `tools/worldbuild/README.md` (an "Audit" section)
- Output only (not committed): `build/audit/<route-id>.{csv,md}` for every route in `routes.json`

**Interfaces:**
- **Consumes:** the Task 3 CLI.
- **Produces:** the `build/audit/` files that W4 and W5 read (index contract 2).

- [ ] **Step 1: Run all routes.** Run `foreach ($r in (Get-Content ../../game/world_data/london_p1/routes.json |
  ConvertFrom-Json).id) { & $py -m worldbuild.audit_route $r }`. Expected: 15 CSV/MD pairs, no tracebacks.

- [ ] **Step 2: Sanity read.** Open `build/audit/canary-wharf.md`. The top 20 include the Adams Plaza Bridge deck and
  a Cable Street `empty_frontage`. Open three `look` links with `london_live` running, and confirm the spots match what
  the report says. This check is look-only: record nothing from Google.

- [ ] **Step 3: Document it in the README.** Cover the command, the loop above, the outputs, what each `kind` means, the
  knobs and that they're tuned against the Task 3 tests, and the Google look-only rule (index contract 6).

- [ ] **Step 4: Commit**

```bash
git add tools/worldbuild/README.md
git commit -m "docs(worldbuild): document the route audit"
```

- [ ] **Step 5: Hand off.** Post the per-route counts (kind × severity) in the merge request. W4 and W5 read
  `build/audit/` from the primary checkout after `feat/w3-audit` merges into `release-1.4`. The R1-R5 routes are audited
  when W2 lands them, using the same command.
