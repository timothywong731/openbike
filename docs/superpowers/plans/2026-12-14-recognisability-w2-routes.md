# W2: Palace hub and five new rides, implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Victoria Memorial a real junction: Spur Road, Birdcage Walk and Buckingham Gate join The Mall and
Constitution Hill there. Then add five owner-drawn rides, three through that hub and two in the west.

**Architecture:**
- **World data.** The Palace streets are kept off the network today by a global `avoid` list in
  `tools/worldbuild/areas/london_p1.toml`. Removing it lets `worldbuild/rides.py` route through them.
- **Mall split.** New junctions cut The Mall into pieces (`the-mall`, `the-mall~2`, …), and every piece's
  `RoadOffsetM` restarts at 0. The Mall's width profile, lane marks and the Palace's authored kerbs are keyed on the
  distance along the whole road. So Core gains `GraphEdge.BaseOffsetM`, and every Mall and Constitution Hill caller
  measures from the base road's start.
- **New rides.** They are `[[rides]]` with `pins`, routed automatically like `canary-wharf`.

**Tech Stack:** Python 3.13 worldbuild (shapely, pytest), C# net10.0 Core (xUnit), Godot 4.7.2 C# game, headless
Blender 5.3 (`tools/assets/palace.py`).

**Spec:** `docs/superpowers/specs/2026-12-14-london-recognisability-design.md` (W2, decision 2a), with
`docs/superpowers/plans/2026-12-14-recognisability-00-index.md` (contract 7, the waves, the merge seams).

## Global Constraints

- **Lane rule:** nothing static from 0.15 to 2.3 m above the road within 1.9 m of the centreline of any rideable road
  (`game/scripts/LaneCheck.cs`). A release runs it without `-NoLaneCheck`.
- **Junction size:** a junction takes at most 4 road ends (`RoadGraph` throws; `network.py` raises).
- **Performance:**
  - every route, on the default preset for the machine's class (Ultra on a discrete GPU), no frame over 100 ms and a 1% low of at least 30 FPS (`docs/perf/1.4.0-check.md`; it replaced "within 5% of 1.3.0").
- **Google is look-only.** The owner's Google Maps cycling links may be opened to compare a routed line, but nothing
  from them is saved; the pins below are the owner's own.
- **Name rule:** never write the reference app's name in code, comments, docs, commits or branch names.
- **Worktrees:** use `.git/wt/w2-palace-hub` (branch `feat/w2-palace-hub`) and `.git/wt/w2-routes` (branch
  `feat/w2-routes`), both from `release-1.4`.
  - Copy `game/world_data/` from `D:/Repositories/openbike`.
  - Link the OSM/LiDAR cache: `New-Item -ItemType Junction -Path tools/worldbuild/data/raw -Target
    D:/Repositories/openbike/tools/worldbuild/data/raw`.
  - Python is `D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe` (`$py` below), and `$env:GODOT` is
    the primary checkout's console exe.
- **World rebuild:** `cd tools/worldbuild; & $py -m worldbuild.build_area london_p1 --out ../../game/world_data/london_p1;
  cd ../..`, written "rebuild the world" below.
- **Commit subjects:** `type(scope): summary`, ending with the session's attribution lines.

## Review Focus

1. **Removing the avoids re-routes existing rides.**
   - `royal-exchange` already has a "Birdcage Walk" hint that the avoid defeated, and `tower-bridge` leaves the Palace.
   - Expected: only rides that pass the Palace change, and the change is listed. A ghost of an old lap stays
     comparable because the lap lengths of every other ride are unchanged.
   - Pinned by Task A3's snapshot test.
2. **A junction on The Mall cuts it into pieces.**
   - Expected: the Mall keeps one continuous width (9 → 18 → 9 m), lane marks and Palace kerbs across the cut, with no
     narrow ramp restarting mid-avenue.
   - Pinned by Task A1's continuity test.
3. **The hub node offers every way.**
   - Expected: a rider arriving on Spur Road gets a prompt offering both The Mall and Constitution Hill.
   - The node stays within 4 ends.
   - Pinned by Task A3's output test and Task B3's prompt test.
4. **Authored Palace kerbs, lamps or railings standing in a new mouth.**
   - Expected: the lane check is clear within 300 m of the Memorial, on every turn between the hub's roads.
   - Pinned by Task A4.
5. **A pin snaps to a parallel carriageway or street** (for example The Highway vs Narrow Street at Limehouse, or
   Charing Cross Road's one-way pair).
   - Expected: the ride passes within 40 m of each owner pin, and its streets follow the owner's directions.
   - Pinned by the stops tests in Tasks B2 and B3.

---

## Part A: Palace hub (`feat/w2-palace-hub`)

**Parallelism:** A1, A2 and A3 touch different files and can run at once. A4 needs all three.

### Task A1: Base-road offsets in Core, used by every Mall and Constitution Hill caller

**Files:**
- Modify: `src/OpenBike.Core/World/RoadGraph.cs` (the `GraphEdge` record, the constructor, `MakeEdge`)
- Modify: `src/OpenBike.Core/World/NearbySite.cs:239-240` (`PalaceRoadEdge` doc: `along` is now base-road metres)
- Modify: `src/OpenBike.Core/World/WalkerClearance.cs:9-12`
- Modify: `game/scripts/world/WorldLoader.cs:359-366`, `game/scripts/world/RoadMarks.cs:50,88-99`,
  `game/scripts/world/StreetKit.cs:46`, `game/scripts/world/UrbanDressing.cs:162-187`,
  `game/scripts/world/SceneryBuilder.cs:602`
- Test: `tests/OpenBike.Core.Tests/World/NearbySiteTests.cs`, `tests/OpenBike.Core.Tests/World/RoadGraphTests.cs`
  (create it if absent; otherwise add to `NetworkCursorTests.cs`, which builds synthetic graphs)

**Interfaces:**
- Produces:
  - `GraphEdge.BaseOffsetM` (`double`, init-only, default 0): metres from the base road's start (piece `id`) to this
    piece's `From`. Piece `id~k` follows `id~(k-1)`; `id` is piece 1.
  - Every caller of `NearbySite.MallWidth`, `MallLaneMarks` and `PalaceRoadEdge` passes
    `e.BaseOffsetM + roadOffsetM`.

- [ ] **Step 1: Write the failing tests**

```csharp
[Fact] public void SplitPieces_CarryTheirBaseRoadOffset() {
  // a 300 m straight road cut into "the-mall" (0-120), "the-mall~2" (120-300), plus a side road at the cut
  var g = Graph.Split("the-mall", 300, cutAt: 120);   // test helper building GraphNode/GraphEdge lists as the fixtures do
  Assert.Equal(0, g.Edges["the-mall"].BaseOffsetM);
  Assert.Equal(120, g.Edges["the-mall~2"].BaseOffsetM, 3);
  Assert.Equal(0, g.Edges["side"].BaseOffsetM);
}
[Fact] public void MallWidth_IsContinuousAcrossAPieceBoundary() {
  var g = Graph.Split("the-mall", 900, cutAt: 820);   // inside the 795-870 Admiralty narrowing
  var a = g.Edges["the-mall"]; var b = g.Edges["the-mall~2"];
  var end = NearbySite.MallWidth(9, a.BaseOffsetM + a.Points[^1].RoadOffsetM);
  var start = NearbySite.MallWidth(9, b.BaseOffsetM + b.Points[0].RoadOffsetM);
  Assert.Equal(end, start, 6);
  Assert.True(NearbySite.PalaceRoadEdge("constitution-hill~2", 495, true)); // base-road metres, whatever the piece
}
```

- [ ] **Step 2: Run them to see them fail**

Run: `dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~BaseRoadOffset|FullyQualifiedName~MallWidth_IsContinuous"`
Expected: FAIL. `BaseOffsetM` doesn't exist yet.

- [ ] **Step 3: Implement `BaseOffsetM`**
  - In the `RoadGraph` constructor, after all edges are made, group them by `BaseId`. Order each group by suffix (no
    suffix is 1, `~k` is k) and set each piece's `BaseOffsetM` to the running sum of the earlier pieces' `LengthM`.
  - Then update every caller listed under Files to pass `e.BaseOffsetM + …`. In `RoadMarks.cs:96` the lambda becomes
    `s => NearbySite.MallWidth(e.WidthM, e.BaseOffsetM + s)`. In `RoadMarks.cs:99` and `UrbanDressing.cs:187`, add
    `e.BaseOffsetM` to the `along` passed to `PalaceRoadEdge`.
  - `DressEdge` stays per piece, so each junction mouth keeps its 12 m undressed.

- [ ] **Step 4: Run all Core tests and build the game**

Run: `dotnet test` and then `dotnet build OpenBike.sln`
Expected: all pass. The build is clean with TreatWarningsAsErrors. On today's unsplit data the offsets are all 0, so
nothing changes.

- [ ] **Step 5: Commit**

```bash
git add src/OpenBike.Core/World tests/OpenBike.Core.Tests/World game/scripts/world
git commit -m "feat(core): measure split road pieces from their base road so the Mall keeps its profile across junctions"
```

### Task A2: The Palace's authored kerbs follow the Mall's pieces

**Files:**
- Modify: `tools/assets/palace.py:551-600` (`mall_half_width`, `road_edges`), `:811-812` (the two calls)

**Interfaces:**
- Consumes: `graph.json` edges named `<base>`, `<base>~2`, … (network.py), in that order along the road.
- Produces: `road_edges(batch, data, base_id, start, end)`, where `start` and `end` are base-road metres across all
  pieces.

- [ ] **Step 1: Change `road_edges`**
  - Walk every edge whose id is `base_id` or starts with `base_id + "~"`, ordered by suffix, and carry `distance`
    across them.
  - `mall_half_width(distance)` gets the base-road distance.
  - Kerbs stay skipped wherever `data.clear(...)` fails, which already covers a new road's mouth, since `SiteData`
    loads every graph edge.
- [ ] **Step 2: Run the script against today's data (unsplit) to prove nothing changes**

Run: `blender -b --factory-startup --python-exit-code 1 --python tools/assets/palace.py`, then
`& $py -m pytest tools/assets/tests/test_palace.py -q`
Expected: the script exits 0 (its BASE_CHECKS and CLEARANCE_CHECKS asserts pass), the tests pass, and `git diff --stat
game/assets/models/landmarks` shows the GLBs unchanged or byte-identical in size.

- [ ] **Step 3: Commit**

```bash
git add tools/assets/palace.py
git commit -m "feat(assets): lay the Palace kerbs along every piece of a split Mall"
```

### Task A3: Open the Palace streets to the network

**Files:**
- Modify: `tools/worldbuild/areas/london_p1.toml:537-541` (delete the `avoid` line; rewrite the `tower-bridge` comment
  to say the Palace is a hub)
- Test: `tools/worldbuild/tests/test_output_london_p1.py`

**Interfaces:**
- Produces:
  - a rebuilt `graph.json`, with a hub node within 60 m of the Memorial (E 529157.1, N 179739.2) joining The Mall,
    Constitution Hill and Spur Road (or the Queen's Gardens chain leading to it);
  - Birdcage Walk and Buckingham Gate edges reachable from it.

- [ ] **Step 1: Snapshot today's lengths**

Run: `& $py -c "import json;print(json.dumps({r['id']:round(r['lengthM'],1) for r in json.load(open('game/world_data/london_p1/routes.json',encoding='utf-8'))}))" > build/w2-lengths-before.json`

- [ ] **Step 2: Write the failing tests**

```python
PALACE_HUB = (529157.1, 179739.2)

def test_the_palace_hub_joins_the_mall_constitution_hill_and_spur_road(graph):
    nodes = {n["id"]: n for n in graph["nodes"]}
    near = {k for k, n in nodes.items() if math.hypot(n["e"] - PALACE_HUB[0], n["n"] - PALACE_HUB[1]) <= 60}
    names = {e["roadName"] for e in graph["edges"] if e["from"] in near or e["to"] in near}
    assert {"The Mall", "Constitution Hill"} <= names
    assert names & {"Spur Road", "Queen's Gardens", "Queens Gardens"}
    assert {"Birdcage Walk", "Buckingham Gate"} <= {e["roadName"] for e in graph["edges"]}
    mall = [e for e in graph["edges"] if e["id"].split("~")[0] == "the-mall"]
    assert sum(e["lengthM"] for e in mall) == pytest.approx(1021, abs=3)    # the Mall cut, not moved

def test_opening_the_palace_moves_only_rides_that_pass_it(routes):
    before = json.loads((OUT.parents[2] / "build" / "w2-lengths-before.json").read_text())
    passes = {"royal-exchange", "tower-bridge", "hyde-park-corner-charing-cross", "ealing-broadway-trafalgar-square",
              "trafalgar-three-parks", "blackfriars", "canary-wharf", "inner-circle"}   # rides within 400 m of the hub today
    for r in routes:
        if r["id"] in before and r["id"] not in passes:
            assert r["lengthM"] == pytest.approx(before[r["id"]], abs=1), r["id"]
```

The second test is a one-off guard for this branch. It is removed in Task A4 Step 6, once the changed lengths are
written down.

- [ ] **Step 3: Run them to see them fail**

Run: `& $py -m pytest tools/worldbuild/tests/test_output_london_p1.py -q -k "palace_hub or opening_the_palace"`
Expected: `palace_hub` FAILS (no Spur Road edge yet); `opening_the_palace` passes.

- [ ] **Step 4: Delete the avoid, rebuild the world, and run the whole worldbuild suite**

Run: rebuild the world, then `& $py -m pytest tools/worldbuild/tests -q`
Expected: all pass, including `test_no_node_joins_more_than_four_road_ends` and `test_the_nine_rides_pass_the_owners_places`.
- If a node takes 5 ends, add a stop in the ride config (a pin) or let `network.py` split the junction. Never raise the
  limit.
- If `royal-exchange` now rides Birdcage Walk, that is the owner's hint finally honoured. Add a Birdcage Walk stop to its
  entry in `test_the_nine_rides_pass_the_owners_places` (a point taken from the rebuilt Birdcage Walk edge's middle,
  40 m tolerance).

- [ ] **Step 5: Commit**

```bash
git add tools/worldbuild/areas/london_p1.toml tools/worldbuild/tests/test_output_london_p1.py
git commit -m "feat(world): open Spur Road, Queen's Gardens and Horse Guards Road so the Palace is a junction"
```

### Task A4: Fit the Palace scene to the hub and pass the lane rule

**Files:**
- Modify: `tools/assets/palace.py` (move or drop whatever the lane check reports: lamps, railings, kerbs, bollards)
- Modify: `src/OpenBike.Core/World/PalaceSite.cs` (`InRedPlaza`/`InRedRing` only, if the Spur Road mouth needs red
  ground beyond `RedRingM` 58 m)
- Modify: `game/assets/models/landmarks/{buckingham-palace,victoria-memorial,palace-furniture}.glb` (re-exported)
- Test: `tests/OpenBike.Core.Tests/World/PalaceSiteTests.cs`, `tests/OpenBike.Core.Tests/World/LondonNetworkTests.cs`

**Interfaces:**
- Consumes: A1's `BaseOffsetM`, A2's `road_edges`, A3's rebuilt graph.

- [ ] **Step 1: Write the failing hub prompt test**

```csharp
[LondonData] public void PalaceHub_FromSpurRoad_OffersTheMallAndConstitutionHill() {
  var g = London.Data.Value.World.Graph!;
  var spur = g.Edges.Values.First(e => e.RoadName is "Spur Road");
  var hub = new[] { spur.From, spur.To }.MinBy(id => double.Hypot(g.Nodes[id].E - PalaceSite.MemorialE, g.Nodes[id].N - PalaceSite.MemorialN))!;
  var plan = new RoutePlan("hub-test", "hub", [(spur.Id, spur.To == hub ? 1 : -1)], spur.LengthM);   // one edge, ridden towards the hub
  var c = new NetworkCursor(g, plan, false);
  c.Advance(spur.LengthM - 150);
  var p = c.Prompt!;
  var names = p.Options.Select(o => o.RoadName).ToHashSet();
  Assert.Contains("The Mall", names); Assert.Contains("Constitution Hill", names);
}
```

If a ring piece (Queen's Gardens) sits between Spur Road and the hub, ride it in the plan as well, and assert the prompt
at the hub node.

- [ ] **Step 2: Rebuild the Palace and import**

Run: `blender -b --factory-startup --python-exit-code 1 --python tools/assets/palace.py`, then
`& $env:GODOT --headless --path game --import`
Expected: the script exits 0. If CLEARANCE_CHECKS or BASE_CHECKS now fail because a new road crosses an authored item,
move that item off the road in `palace.py`, then rerun.

- [ ] **Step 3: Run the lane check and read the Palace's violations**

Run: the `build.ps1` lane-check block on its own: `./build.ps1 -Version 0.0.0-w2` and stop after the lane check, or
call Godot with `--lane-check $env:TEMP/w2/lane.json` exactly as `build.ps1:76-79` does. Then list every violation
within 300 m of the Memorial:
`& $py -c "import json,math;r=json.load(open(r'$env:TEMP/w2/lane.json'));[print(v) for v in r['violations'] if math.hypot(v['e']-529157.1,v['n']-179739.2)<300]"`
Expected the first time: a short list of authored items (kerbs, lamp markers, railings or memorial steps) on the new
turns.

- [ ] **Step 4: Fix each violation at its source** (`palace.py` for the authored kit; `PalaceSite` predicates for
  ground and vegetation). Re-export, re-import, and re-run Step 3 until the list is empty and the whole report has no
  violations.

- [ ] **Step 5: Look, then measure**
  - Look: `& $env:GODOT --path game -- --palace-view <view> --screenshot $env:TEMP/w2/<view>.png` for the existing views
    plus `route:<metres>` views at the hub on `royal-exchange`. Check that the junction reads as one red surface with
    clean kerbs, and that nothing floats or is buried.
  - Measure: `--perf --perf-lap` on `royal-exchange`, `tower-bridge` and `hyde-park-corner-charing-cross`.
Expected: each meets the bar (no frame over 100 ms, 1% low at least 30 FPS).

- [ ] **Step 6: Record the moved rides, drop the one-off guard, and commit**
  - Write the before and after lengths of every changed ride into the release notes draft (`docs/releases/1.4.md`,
    "Changed rides"). Ghost laps on a changed ride restart.
  - Delete `test_opening_the_palace_moves_only_rides_that_pass_it`.

```bash
git add tools/assets/palace.py src/OpenBike.Core/World/PalaceSite.cs game/assets/models/landmarks tests docs/releases/1.4.md tools/worldbuild/tests
git commit -m "feat(world): make the Victoria Memorial a junction the Palace scene and lane rule agree on"
```

Merge `feat/w2-palace-hub` into `release-1.4` before Task B3 starts.

---

## Part B: five rides (`feat/w2-routes`)

**Parallelism:**
- B1 is shared groundwork; do it first, in minutes.
- B2 (R4, R5) runs in parallel with all of Part A.
- B3 (R1-R3) starts after Part A merges: rebase `feat/w2-routes` on `release-1.4`.
- B4 is last.

Pins are the owner's, as `[lat, lon]`, plus a `"Street"` third value only where a hint is needed. Hints are extra pins
marked `# hint:`, as the existing rides do, added only where the routed line departs from the owner's directions.

| id | name | pins (owner's, in order) |
|---|---|---|
| `palace-limehouse` | Buckingham Palace ⇄ Limehouse | 51.5020481,-0.1401028 / 51.5010008,-0.1242413 / 51.5094137,-0.0740904 / 51.5096783,-0.0369437 |
| `palace-tottenham-court-road` | Buckingham Palace ⇄ Tottenham Court Road | 51.5019628,-0.1400951 / 51.5013187,-0.1298613 / 51.5112474,-0.1284045 / 51.5164681,-0.1304009 |
| `chelsea-bridge-palace` | Chelsea Bridge, Battersea & Victoria | 51.4833967,-0.1495351 / 51.4795083,-0.1654168 / 51.4906829,-0.1499526 / 51.4950718,-0.1460787 / 51.4977407,-0.1441023 / 51.5018725,-0.140034 |
| `acton-kew-bridge` | Acton ⇄ Kew Bridge | 51.501197,-0.2846126 / 51.5084291,-0.276036 / 51.4906091,-0.2844315 / 51.4852191,-0.2873602 |
| `acton-hammersmith` | Acton ⇄ Hammersmith | 51.501197,-0.2846126 / 51.5084291,-0.276036 / 51.4921469,-0.2785518 / 51.492941,-0.2251646 |

The ends are away from the starts, so `rides.lap` makes each an out-and-back (U-turns at both ends), unless the network
closes one sooner.

### Task B1: Tests that name the new rides

**Files:**
- Test: `tools/worldbuild/tests/test_output_london_p1.py`, `tests/OpenBike.Core.Tests/World/LondonNetworkTests.cs`

**Interfaces:**
- Produces:
  - `NEW_RIDES: dict[str, tuple[int, int]]`, the length range in metres per id: palace-limehouse (16000, 24000),
    palace-tottenham-court-road (5000, 9500), chelsea-bridge-palace (9000, 16000), acton-kew-bridge (7000, 12000),
    acton-hammersmith (11000, 18000);
  - `OWNER_PINS: dict[str, list[tuple[float, float]]]`, the table above.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_new_rides_are_loops_of_sane_length_through_the_owners_pins(graph, routes):
    by = {r["id"]: r for r in routes}
    pts = {e["id"]: [(p["e"], p["n"]) for p in e["points"]] for e in graph["edges"]}
    for rid, (lo, hi) in NEW_RIDES.items():
        r = by[rid]
        assert r["loop"] is True and lo <= r["lengthM"] <= hi, (rid, r["lengthM"])
        line = LineString([q for s in r["segments"] for q in pts[s["edge"]][::s["dir"]]])
        for lat, lon in OWNER_PINS[rid]:
            e, n = wgs84_to_bng(lat, lon)
            assert line.distance(Point(e, n)) <= 40, (rid, lat, lon)
```

Update the id set in `test_routes_are_closed_loops_of_legal_turns_with_sane_lengths` to the old 15 plus
`NEW_RIDES.keys()`. The new rides keep their own ranges, not the 9-30 km range of the nine.

```csharp
public static TheoryData<string> NewRides => new() { "palace-limehouse", "palace-tottenham-court-road", "chelsea-bridge-palace", "acton-kew-bridge", "acton-hammersmith" };
[LondonData] [MemberData(nameof(NewRides))]   // LondonData is a FactAttribute; add a LondonTheoryAttribute beside it, same Skip rule
public void NewRide_DefaultRideStaysOnRoute_AndPromptsAtEveryRealJunction(string route) {
  var track = London.Track(route); var g = track.Graph;
  var cursor = new NetworkCursor(g, track.Plan, false);
  for (double d = 0; d <= track.LengthM + 50; d += 5) {
    Assert.True(cursor.OnRoute, $"{route} left its route at {d} m");
    if (cursor.Prompt is { } p) {
      Assert.Single(p.Options, o => o.IsRoute);
      Assert.Equal(p.Options.First(o => o.IsRoute).Choice, p.Default);
    }
    cursor.Advance(5);
  }
  // every node on the route with 3+ ends was announced within 200 m
}
```

The last comment is an assertion: collect the `NodeId`s seen in `Prompt` and compare them with the route's nodes whose
`RoadGraph` leaving count is at least 3, U-turn nodes excepted.

- [ ] **Step 2: Run them to see them fail**

Run: `& $py -m pytest tools/worldbuild/tests/test_output_london_p1.py -q -k new_rides` and
`dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~NewRide_"`
Expected: both FAIL with KeyError / "route not found".

- [ ] **Step 3: Commit**

```bash
git add tools/worldbuild/tests/test_output_london_p1.py tests/OpenBike.Core.Tests/World/LondonNetworkTests.cs
git commit -m "test(world): name the five new rides, their lengths, the owner's pins and their junction prompts"
```

### Task B2: R4 and R5, the west rides (parallel with Part A)

**Files:**
- Modify: `tools/worldbuild/areas/london_p1.toml` (two `[[rides]]` after `inner-circle`, with a comment line each,
  like the nine)
- Modify: `tools/worldbuild/worldbuild/london_live.py:16` (add the two ids to the viewer's route list, so W3's
  look-only links cover them)

**Interfaces:**
- Consumes: B1's tests.
- Produces: routes `acton-kew-bridge` and `acton-hammersmith` in `routes.json`, joined to `acton-high-street` (the
  Ealing ride's road) at Acton.

- [ ] **Step 1: Add both `[[rides]]`** with the owner's pins. The second pin of each is the Red Back Tavern on Acton
  High Street. The R5 comment reads "Acton -> Chiswick High Road -> King Street -> Hammersmith".
- [ ] **Step 2: Rebuild the world, then run B1's tests for these two ids**
  - Expected: pass.
  - If a pin misses by more than 40 m, or the line leaves the owner's directions, open the owner's Google cycling link
    (look only) and add a named hint pin, e.g. `[51.4925, -0.2600, "Chiswick High Road"]`. Then rebuild.
- [ ] **Step 3: Run the full worldbuild and Core suites**

Run: `& $py -m pytest tools/worldbuild/tests -q`, then `dotnet test`
Expected: all pass. The old 15 rides' lengths are unchanged (compare with `build/w2-lengths-before.json`).

- [ ] **Step 4: Commit**

```bash
git add tools/worldbuild/areas/london_p1.toml tools/worldbuild/worldbuild/london_live.py
git commit -m "feat(world): add the Acton to Kew Bridge and Acton to Hammersmith rides"
```

### Task B3: R1-R3, the rides through the Palace hub (after Part A merges)

**Files:**
- Modify: `tools/worldbuild/areas/london_p1.toml` (three `[[rides]]`)
- Modify: `tools/worldbuild/worldbuild/bridges.py` (a `"chelsea-bridge"` entry in `SPANS`: its crown knots measured
  from the EA 1 m DSM along the deck, as the others were)
- Modify: `tools/worldbuild/worldbuild/london_live.py:16` (the three ids)
- Test: `tools/worldbuild/tests/test_output_london_p1.py` (`test_thames_road_meets_surveyed_crown` gains the Chelsea
  Bridge row)

**Interfaces:**
- Consumes: Part A's hub; B1's tests.
- Produces: routes `palace-limehouse`, `palace-tottenham-court-road` and `chelsea-bridge-palace`, all three passing the
  hub node.

- [ ] **Step 1: Add the three `[[rides]]`**, with the owner's pins and these starting hints:
  - **`palace-tottenham-court-road`:** `[51.5008, -0.1303, "Birdcage Walk"]` after the first pin, as `royal-exchange`
    has.
  - **`chelsea-bridge-palace`:** `[51.4985, -0.1395, "Buckingham Gate"]` before the last pin.
  - **`palace-limehouse`:** `[51.5065, -0.1225, "Victoria Embankment"]` after the second pin, and
    `[51.512, -0.039, "Cable Street"]` before the last, the CS3 the spec names.

  Keep each hint only if the routed line needs it to match the owner's directions.
- [ ] **Step 2: Measure Chelsea Bridge's crown**
  - Sample the DSM at 10 m stations along the deck's OSM centreline (OSM way "Chelsea Bridge"), dropping returns on
    vehicles and the towers, as `bridges.py`'s docstring says.
  - Enter the knots in `SPANS["chelsea-bridge"]`, and add the matching `test_thames_road_meets_surveyed_crown` case with
    a 0.3 m tolerance.
- [ ] **Step 3: Rebuild the world; run B1's tests, A3's hub test and A4's hub prompt test**
  - Expected: all pass. All three new rides pass within 60 m of the Memorial.
  - `palace-tottenham-court-road` includes an edge named "Birdcage Walk", and `chelsea-bridge-palace` one named
    "Buckingham Gate" (add both asserts to B1's test).
- [ ] **Step 4: Run the full suites**

Run: `& $py -m pytest tools/worldbuild/tests tools/assets/tests -q`, then `dotnet test`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tools/worldbuild tools/worldbuild/tests
git commit -m "feat(world): add the Palace to Limehouse, Palace to Tottenham Court Road and Chelsea Bridge rides"
```

### Task B4: Release gate for the five rides

**Files:**
- Modify: `docs/releases/1.4.md` ("New rides", "Changed rides")
- Modify: `docs/perf/1.3.0-baseline.md` (append a "1.4 new rides" table; the baseline rows stay as they are)

- [ ] **Step 1: Run the full lane check**, as in Task A4 Step 3, on the rebuilt world with Palace re-imported.
  Expected: exit 0, no violations. Fix any violation at its source (a street kit placement, a landmark, an authored
  scene) and re-run.
- [ ] **Step 2: Measure each new ride**

Run: `& $env:GODOT --path game -- --ride <id> --perf --perf-lap --settings-path $env:TEMP/w2/settings.json --rides-dir $env:TEMP/w2/rides`
Expected: no frame over 100 ms and a 1% low of at least 30 FPS. Record them.

- [ ] **Step 3: Look at each start and each hub approach**

Run: `--palace-view route:<metres>` screenshots on each new ride: its start, its U-turns, and its approach to the hub.
Expected: the start gantry stands clear (`Gantry_ClearOfEveryRoad_AtEveryRouteStart` passes), and the U-turns sit on
plausible ground. Add every visual check you could not do to the owner's final-test list, as previous milestones did.

- [ ] **Step 4: Commit and merge**

```bash
git add docs/releases/1.4.md docs/perf/1.3.0-baseline.md
git commit -m "docs(world): record the five new rides' lane check and frame times"
```

Then merge `feat/w2-routes` into `release-1.4`.

---

## Self-review notes

- **Spec coverage:**
  - the Palace hub (2a) is A1-A4, with the avoids removed in A3;
  - the five rides are B2 and B3;
  - the joins: the Palace node in A3/B3, and Acton in B2;
  - the loop or out-and-back rule is `rides.lap`, unchanged;
  - lane check and `--perf` per ride are B4; the junction-prompt check is B1 (all five) and A4 (the hub).
- **Left to the builder by the spec:** the exact road sequence, met through pins and look-only checks against the
  owner's directions.
- **Not in W2:** the landmarks, audit and levels along the new rides (W3-W5); destination cards (W6).
