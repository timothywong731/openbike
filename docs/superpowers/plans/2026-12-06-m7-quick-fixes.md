# M7 Quick Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the broken things the owner can see in 0.10.0:
- the Victoria Memorial floats and pokes through the ground;
- Nelson's Column is skewed and faces the wrong way;
- trees are deformed and their crowns drift;
- red-and-white works barriers clutter plazas;
- a bench stands on its end;
- the cycling lane has no automated guarantee that it is clear.

The fixes ship as 0.10.1.

**Architecture:**
- **Landmarks and trees.** These are GLBs regenerated from the headless Blender scripts in `tools/assets/*.py` with Blender 5.3. Each regenerated GLB passes a geometry QA gate: a vendored checker plus pure-Python GLB inspection tests.
- **Placement and the lane check.** These are C# changes in the game, with pure logic in Core where it can be unit-tested.
- **Renderer.** The renderer stays on Mobile for this milestone. Forward+ is M8.

**Tech Stack:**
- Godot 4.7.2 .NET with C# .NET 10 and xUnit.
- Blender 5.3 headless, at `C:/Program Files/Blender Foundation/Blender 5.3/blender.exe`.
- Python with pytest, using the worldbuild venv at `D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe`.

**Spec:**
- `D:/Repositories/openbike-research/reports/OpenBike delivery plan.md`: §4A for the backlog A1–A5, §5 for M7.
- The root causes, with file:line references, are in `D:/Repositories/openbike-research/research_notes/Visual overhaul/codex_pipeline_audit.md`.
- The defect screenshots are in `D:/Repositories/openbike-research/evidence/visual-gap-2026-12-06/current/` (`closeup-*`) and `compare/defects-*.jpg`.

## Global Constraints

- **Trademark.** The market-leading cycling app's trademark (it starts "Zw…") never appears in any file, string, comment or commit message. `RepoHygieneTests` enforces this. Before release, also run `git log <branch> -i -G<name>` on the branch and check that it is empty. Call that app "the reference app".
- **Licence.** OpenBike's licence is undecided. Write fresh code. Vendored MIT files keep their copyright and licence header, plus a line in `tools/assets/README` or the nearest `SOURCES.md`. Never copy AGPL code.
- **Reproducible assets.**
  - Every GLB is rebuilt from its script with Blender 5.3: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/assets/<script>.py`.
  - Never hand-edit GLBs.
  - Untouched assets must come out byte-identical, or at least with identical vertex counts.
  - Use the `blender-core` and `blender-asset-qa` skills.
  - Headless only. The single live Blender MCP session is not to be used by implementers.
- **Lane rule (owner, hard).** The cycling lane is always clear. It is the corridor from 0.4 m right of the route centreline to 1.9 m left of it, from 0.15 m to 2.3 m above the road surface. This covers the rider's main line at 1.5 m and the bot lanes at +0.75 m and 0.0 m. It must be clear of every static scenery mesh along every route.
- **Performance gate.** On the High preset, the existing `--perf --perf-lap` run on `regents-hyde-park` must keep a median of 60 fps and a 1% low of at least 45 fps (no-VSync flags if the display sleeps).
- **Data.** World data in `game/world_data/` is git-ignored and is not regenerated in M7. All fixes are in asset scripts, GLBs or game and Core code.
- **Tools.**
  - Godot: `D:/Repositories/openbike/tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe`.
  - Always pass a scratch `--settings-path`, `--rides-dir` and `--workouts-dir`.
  - Keep each agent's scratch work in a unique scratchpad subfolder.
  - Restore `.import` line-ending noise with `git checkout -- game/assets` before committing.
  - Never kill a process you didn't start, including the owner's OpenBike and Blender.
  - Never read `.env`.

## Review Focus

1. **Shared builder scripts.** `palace.py` builds the palace, the memorial and the furniture, and `urban.py` builds the whole urban kit. Regenerating one asset must not silently change the others. Test: `test_untouched_assets_unchanged`, which compares the vertex counts of every GLB the script writes against the committed ones, except those the task names.
2. **Chunk streaming.** A tree on a chunk boundary must get the same model and size from both chunks, as today. The legacy `regents_park` loop must also render its trees. Test: `TreeSize_DeterministicPerPosition`, plus a `--legacy-world` e2e run.
3. **Canopy overhang.** A tree canopy, lamp head or arch soffit that overhangs the road above 2.3 m is legal. Low branches below 2.3 m over the lane are not. Test: `LaneCorridor_IgnoresAbove2_3m`.
4. **Moving actors.** The lane check must not flag the rider, bots, cars, walkers or crowd. It checks static scenery only. Test: `LaneCheck_SkipsDynamicGroups`.
5. **Performance with new trees.** OSM alone lists about 6,700 trees in the area. The perf gate above applies, and LOD0 has a triangle budget. Test: `test_tree_lod0_triangle_budget`.

---

### Task 1: Victoria Memorial, seated and whole (A1)

**Files:**
- Modify: `tools/assets/palace.py:328-374` (`memorial()`).
- Create: `tools/assets/glb_inspect.py`, a pure-Python GLB reader that returns per-mesh vertex arrays and connected components. It uses numpy only.
- Create: `tools/assets/qa_check.py`, vendored from the blender-skills `blender-asset-qa/scripts/qa_check.py` (MIT). Keep its header and add the attribution line.
- Create: `tools/assets/tests/test_memorial.py` and `tools/assets/tests/conftest.py`.
- Modify: the terrain under the memorial, wherever the game builds the Palace site (`game/scripts/world/PalaceDressing.cs` and `src/OpenBike.Core/World/PalaceSite.cs`). Find where the heightmap is sampled for that area.
- Test: `tests/OpenBike.Core.Tests/World/PalaceSiteTests.cs`.

**Interfaces:**
- Produces: `glb_inspect.load(path) -> list[Mesh]`, where `Mesh` has `name`, `vertices (N,3)` in Godot axes and `faces (M,3)`. Also `glb_inspect.components(mesh) -> list[np.ndarray]` and `glb_inspect.lowest_gap(component, others) -> float`, the vertical distance from a component's lowest vertex down to the nearest surface beneath it. Tasks 2 and 3 use these.
- Produces: `PalaceSite.MemorialGround(double e, double n, double terrainH) -> double`, the terrain height to draw inside the memorial footprint.

- [ ] **Step 1: Write failing tests** (`tools/assets/tests/test_memorial.py`).
  - `test_no_floating_parts`: every connected component of the memorial GLB has `lowest_gap <= 0.05` m. This includes the gold Victory, the trim collars and the side figures.
  - `test_victory_seated`: the Victory group's lowest point sits within 0.05 m of the top of the drum or platform beneath it. Today the gap is about 1.9 m (`base+18` against a platform top of `base+16.1`).
  - `test_no_interpenetration_side_figures`: the side figures' bounding boxes overlap the shaft box by no more than 0.05 m. Today the overlap is about 0.5 m.
  - `test_untouched_assets_unchanged`: every other GLB that `palace.py` writes keeps its committed vertex count.
- [ ] **Step 2: Run the tests and see them fail.** Command: `.venv python -m pytest tools/assets/tests/test_memorial.py -v`. Expected: the first three fail.
- [ ] **Step 3: Fix `memorial()`.**
  - Add a drum or plinth under the Victory, up to its feet. Do not lower the figure, because its real top height matters for the skyline.
  - Snap the trim collars onto the shaft.
  - Move the side figures out to the shaft faces.
  - Replace the hard-coded `base = 5.9`. Seat the lowest step at the rim's lowest terrain, measured from the area heightmap at r = 25.8 m around (529154, 179739). Give the bottom disc a skirt that reaches 0.3 m below that point.
- [ ] **Step 4: Terrain.**
  - Inside r ≤ 25.8 m, the drawn terrain must sit at most 0.02 m below the lowest disc's top. Today the ground runs from 8.39 m at the centre to 4.9 m at the rim and pokes through the discs.
  - Implement `MemorialGround` in Core and use it wherever the terrain mesh is built for that tile.
  - Core test `MemorialGround_ClampsInsideFootprint_LeavesOutsideAlone`.
- [ ] **Step 5: Regenerate and check.**
  - Regenerate with Blender 5.3 and run the vendored `qa_check.py` on the GLB. Zero floating or detached parts and zero inverted normals.
  - Run pytest and `dotnet test`; both pass.
  - Capture `closeup-victoria-memorial-{mall,south,top}.png`. Use the commands in `evidence/visual-gap-2026-12-06/notes.md` and the capture tools in `capture-tools/`. Save them to `.superpowers/sdd/<plan>/evidence/` and look at them.
- [ ] **Step 6: Commit** `fix(assets): Victoria Memorial seated on its platform, nothing floating, ground clear of the steps`.

### Task 2: Nelson's Column aligned with the square (A2)

**Files:**
- Modify: `tools/assets/route_landmarks.py:279` (`nelson()`, site yaw) and the statue and lion placement inside it.
- Test: `tools/assets/tests/test_nelson.py`.

**Interfaces:**
- Consumes: `glb_inspect.load` and `glb_inspect.components` from Task 1. If Task 1 hasn't merged yet, copy `glb_inspect.py` exactly as Task 1's Interfaces define it. The later merge takes Task 1's version.

- [ ] **Step 1: Verify the real geometry from sources.** Cite each one in the commit body and the report.
  - **The plinth frame.** It must match the square's frame (`trafalgar()` uses +16.7°). The audit measured the column base 33° off the square's grid because `nelson()` uses −16.7°.
  - **Nelson's facing.** Check it against Historic England's list entry, Wikimedia Commons aerial or plan images, and OSM. The working assumption is about 163° (looking down Whitehall).
  - **The lions.** Confirm the actual placement of the four lions (which corners, which way they face). Do not assume a diagonal layout: the current north/south layout may be right.
- [ ] **Step 2: Write failing tests** (`test_nelson.py`).
  - `test_base_aligned_with_square`: the column base's minimum-area rectangle is within 1° of the square's frame.
  - `test_statue_faces_whitehall`: the statue's facing vector is the verified bearing, ±5°.
  - `test_lions_match_sources`: the lions match the verified positions and facings, ±5°.
  - `test_untouched_assets_unchanged`: the other GLBs from `route_landmarks.py` keep their vertex counts.
- [ ] **Step 3: Run the tests and see them fail.** Fix the yaw sign and the statue and lion orientation. Regenerate with Blender 5.3.
- [ ] **Step 4: Run the tests and see them pass.** `qa_check.py` must report no floating parts. Capture `closeup-nelsons-column-{south,west,statue}.png` and look at them.
- [ ] **Step 5: Commit** `fix(assets): Nelson's Column square to Trafalgar Square, Nelson facing Whitehall`.

### Task 3: One tree style, undeformed, swaying from the root (A3)

**Files:**
- Create: `tools/assets/trees.py`, a Blender 5.3 tree generator. It covers two species now: `london-plane` for streets and `lime` for parks. M9 adds more.
- Modify:
  - `tools/assets/urban.py:464-` (`tree()`): remove it, and have the kit import its trees from `trees.py`.
  - `tools/assets/london_streets.py` (its tree builder, near line 157): the same change.
  - `tools/assets/palace.py` (the palace crowns, `_leaf` meshes): use `trees.py`.
  - `game/scripts/world/SceneryBuilder.cs:251-276`: tree placement and scale.
  - `game/scripts/world/UrbanDressing.cs:9` (`Trees`).
  - `game/scripts/world/PalaceDressing.cs:25-29`: the sway amplitude hack.
  - The `foliage_sway` shader under `game/style/`.
  - The kit tree types in `AssetLibrary`/`WorldKit`, which today are Quaternius trees indexed by `type`.
- Create: `src/OpenBike.Core/World/TreeSizing.cs`.
- Tests: `tools/assets/tests/test_trees.py` and `tests/OpenBike.Core.Tests/World/TreeSizingTests.cs`.

**Interfaces:**
- Produces: `TreeSizing.Size(double dsmHeightM, int seed, string species) -> float`, the height in metres used as a uniform scale. It is clamped per species: plane 10–24 m, lime 8–20 m, and the small "ht < 7" ornamental 4–8 m. A ±10% seeded variation is kept.
- Produces: GLBs `tree-london-plane-{0,1,2}.glb` and `tree-lime-{0,1,2}.glb`. Each is unit height, has its origin at the trunk base, and carries the sway weight in vertex colour alpha: 0 at the trunk base, rising with height above 2 m.

- [ ] **Step 1: Write failing Python tests** (`test_trees.py`).
  - `test_trunk_single_connected_tapering`: the trunk and branches form one connected component, and the radius never increases going outward.
  - `test_leaf_clusters_attached`: every leaf-cluster component lies within 0.3 m of a branch tip.
  - `test_no_nonuniform_scale`: no node in the GLB has a non-uniform scale.
  - `test_sway_weight_zero_at_base`: vertex alpha is 0 for vertices below 2 m, and monotonic with height.
  - `test_tree_lod0_triangle_budget`: LOD0 is at most 3,500 triangles per tree.
  - `test_untouched_assets_unchanged`: every non-tree GLB that `urban.py`, `london_streets.py` and `palace.py` write keeps its committed vertex count.
- [ ] **Step 2: Write failing C# tests** (`TreeSizingTests`).
  - `TreeSize_ClampsMergedCanopyGiants`: a 31 m DSM height gives at most 24 m for a plane.
  - `TreeSize_DeterministicPerPosition`: the same seed gives the same size.
- [ ] **Step 3: Implement the generator.**
  - Build a smooth trunk and branch skeleton, with no per-vertex jitter and no random radius jitter.
  - Add faceted leaf clusters: low-poly clumps, flat shaded, two-tone vertex colour (sunlit tops yellow-green, shaded undersides deep green), following the concept palette in `C:/Users/Timothy Wong/Downloads/examples`.
  - Make 3 variants per species. Use the `blender-environment-kits` and `blender-geometry-nodes` skills as needed.
- [ ] **Step 4: Game wiring.**
  - Every tree source (OSM trees, park scatter, dressed streets, palace crowns, the legacy loop) uses the new GLBs. That leaves one style, and the Quaternius trees are retired from placement.
  - Apply `TreeSizing.Size`.
  - The sway shader reads the vertex-alpha weight and uses world-unit amplitude, so crowns no longer shift off their trunks. Delete the `amplitude` override in `PalaceDressing`.
- [ ] **Step 5: Verify.**
  - Run pytest and `dotnet test`.
  - Run e2e: `--e2e` in network and in `--legacy-world`.
  - Run the perf gate.
  - Capture `closeup-tree-*.png` (kit gallery plus in-game on Constitution Hill and in the park) and look at them.
- [ ] **Step 6: Commit** `feat(assets): one tree style - London plane and lime with real branching, sway from the root`.

### Task 4: No works barriers in the scene, benches upright (A4)

**Files:**
- Modify: `game/scripts/world/SceneryBuilder.cs:181-191` (side-street barriers, `BarrierUnits`) and the bench placement or asset in `SceneryBuilder.Furniture` / `UrbanDressing` / `urban.py` (`park-bench`).
- Create: `src/OpenBike.Core/World/SideStreetClosure.cs`.
- Test: `tests/OpenBike.Core.Tests/World/SideStreetClosureTests.cs`.

**Interfaces:**
- Produces: `SideStreetClosure.Bollards(double widthM) -> double[]`, the offsets across the street for black heritage bollards. Spacing is at most 1.4 m and gaps are at least 1.2 m, so the street reads as closed to traffic.
- Ruling built into this plan: side streets that leave the network are closed with a row of `black-bollard`s, a real London filtered-street look, instead of red-and-white works barriers. The game-side change keeps `barriers.json` as it is.

- [ ] **Step 1: Write failing tests.**
  - `Bollards_SpanTheStreet`: the first and last bollards sit within 0.6 m of each kerb.
  - `Bollards_Spacing`: spacing is between 1.2 and 1.4 m.
- [ ] **Step 2: Implement.** Swap the barrier mesh for bollard rows. Keep the start/finish gantry's crowd barriers in `Crowd.cs`; those are intended.
- [ ] **Step 3: The tipped bench.**
  - Find the bench standing on its end (see `closeup-tree-4-ingame-constitution-hill-a.png`, bottom right) and its root cause: the asset's up-axis, or a placement transform.
  - Fix it at the source.
  - Add a test that every placed `park-bench` transform has up · Y > 0.99, if the placement is in Core. If not, add a check in Task 5's lane-check scene walk that logs any prop with a tilted up-axis.
- [ ] **Step 4: Verify.** Capture the Trafalgar Square and Buckingham Palace eye views again (same commands as the gap captures). There must be no red-and-white panels. Run e2e in both modes.
- [ ] **Step 5: Commit** `fix(world): side streets closed by heritage bollards, not works barriers; benches upright`.

### Task 5: Automated lane-clear check on every route (A5)

**Files:**
- Create: `src/OpenBike.Core/World/LaneCorridor.cs`, the pure geometry: corridor boxes along a route, plus triangle–box intersection.
- Create: `game/scripts/LaneCheck.cs`, a dev mode `--lane-check <report.json>`. It loads each london_p1 route and the legacy loop, streams the chunks along them, walks the corridor in 1 m steps, and tests every static scenery mesh (`MeshInstance3D` surfaces and `MultiMesh` instances) against the corridor. AABB first, then triangles.
- Modify: `game/scripts/Main.cs` (flag dispatch). Also fix whatever placement code the check flags. The known suspect is railings: `SceneryBuilder.cs` railings and `world.Railings`.
- Test: `tests/OpenBike.Core.Tests/World/LaneCorridorTests.cs`.

**Interfaces:**
- Produces: `LaneCorridor.Boxes(IReadOnlyList<(double x, double z)> centreline, double fromRightM = -0.4, double toLeftM = 1.9, double stepM = 1.0) -> IEnumerable<OrientedBox>`, plus `LaneCorridor.Hits(OrientedBox box, ReadOnlySpan<Vector3> triangles, double minH = 0.15, double maxH = 2.3) -> bool`.
- Produces: the report JSON `{route, metres, node, mesh, e, n, h}[]`. Exit code 1 if it is non-empty.

- [ ] **Step 1: Write failing Core tests.**
  - `LaneCorridor_FlagsRailingAcrossLane`.
  - `LaneCorridor_IgnoresAbove2_3m`: a canopy at 3 m over the lane is not flagged.
  - `LaneCorridor_IgnoresKerbBelow0_15m`.
  - `LaneCorridor_ArchOpeningClear`: a synthetic arch whose opening spans the corridor is not flagged; its piers outside the corridor are fine.
- [ ] **Step 2: Implement the Core geometry, then the game dev mode.**
  - Skip dynamic groups: rider, bots, ghosts, traffic, walkers and crowd. Test: `LaneCheck_SkipsDynamicGroups` in Core, as a filter over node-path names.
  - Use left and right in the network's driving convention: the rider is on the left of the centreline.
- [ ] **Step 3: Run on all routes.**
  - Commands: `--lane-check` on london_p1, and with `--legacy-world`.
  - Fix every violation at its source in the placement code, then re-run until the report is empty.
  - Save the before and after reports in the evidence folder.
- [ ] **Step 4: Release gate.** Add the lane check to `build.ps1`, after the tests and before export. Skip it with `-NoLaneCheck` for quick local builds.
- [ ] **Step 5: Commit** `feat(world): automated lane-clear check on every route; fix the railings it found`.

### Task 6: Release 0.10.1

- [ ] **Merge.** After the final whole-branch review and its fix wave, merge into main. Use squash if `git log m7-quick-fixes -i -G<name>` finds anything.
- [ ] **Build and install.**
  - Build: `build.ps1 -Version 0.10.1`. This includes the lane check.
  - Install the MSI.
  - Run `--e2e` against the installed app.
- [ ] **Evidence and sign-off.** Make side-by-side before/after sheets for the memorial, Nelson's Column, trees and Trafalgar Square/Palace, and send them to the owner as the screenshot sign-off.
- [ ] **Push.** Tag `v0.10.1`, push, then delete the branch and worktree.
- [ ] **Archive and tracking.**
  - Archive the evidence and the ledger to `D:/Repositories/openbike-research/evidence/m7/`.
  - Add M7's unverified items to the final-test memory.

## Execution waves

- **Wave 1, in parallel worktrees:**
  - Task 1 (opus) in `openbike-m7`.
  - Task 2 (sonnet) in `openbike-m7-nelson`, on branch `m7-nelson`.
  - Task 3 (opus) in `openbike-m7-trees`, on branch `m7-trees`.

  Tasks 1 and 3 both touch `palace.py`, but different functions, so the merge is hunk-level.
- **Wave 2, after Wave 1 merges into `m7-quick-fixes`, in parallel:**
  - Task 4 (sonnet).
  - Task 5 (opus). Task 5 runs on the merged trees and landmarks, so its check sees the final geometry.
- **Then:** the final review, then Task 6.

## Deferred, by ruling

A6, the Palace forecourt and Memorial plaza layout, moves to M10 (E2 Palace group). It needs the real Memorial Gardens and forecourt layout, which is landmark work rather than a quick fix.
