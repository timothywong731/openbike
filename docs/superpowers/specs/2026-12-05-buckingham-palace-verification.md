# Buckingham Palace pilot: implemented review

**Status: implemented on `feat/buckingham-palace`; awaiting Timothy's visual inspection.** No other area's design pass has begun. Workspace: `D:/Repositories/openbike-palace`. The original `D:/Repositories/openbike` checkout remains on main.

## Inspect the actual game

![Before and implemented views](assets/buckingham-palace/implemented/comparison.jpg)

- [40-second silent ride-through with HUD](../../../build/palace-preview/Palace-ride-through.mp4)
- [Windows preview app](../../../build/palace-preview/OpenBike.exe): select **Hyde Park Corner ⇄ Charing Cross** and start a simulated ride to inspect in the normal app.
- [Live Palace inspection launcher](../../../build/palace-preview/InspectPalace.cmd): opens the implemented site immediately using the local Godot tools. WASD/QE move, right mouse looks, Shift moves faster; close the window when finished.
- [Palace facade and gates](assets/buckingham-palace/implemented/facade.png), [memorial and north-side turn](assets/buckingham-palace/implemented/turn.png), [site overview](assets/buckingham-palace/implemented/overview.png).

These are actual Godot captures, not generated concept images. The comparison sheet uses reduced-size copies; full-resolution originals are linked below. The concept remains a style target rather than a measured reconstruction or a claim that Timothy has accepted the achieved finish.

| View | Original | Implemented |
|---|---|---|
| Constitution Hill approach, about 850 m | [Before](assets/buckingham-palace/current-constitution-approach.png) | [After](assets/buckingham-palace/implemented/gameplay-constitution.png) |
| Return down The Mall, about 2,880 m | [Before](assets/buckingham-palace/current-mall.png) | [After](assets/buckingham-palace/implemented/gameplay-mall.png) |
| Leaving the Palace on Constitution Hill, about 3,200 m | [Before](assets/buckingham-palace/current-constitution-return.png) | [After](assets/buckingham-palace/implemented/gameplay-return.png) |

The three gameplay stills use the existing simulated-ride harness with time acceleration to reach each location. Traffic, clouds and passers-by vary between runs. The video uses fixed 30 fps physics with no time-scale acceleration; its motion is at native game speed. It is rendered offline, so the HUD's wall-clock timer is not an activity-timing benchmark. All generated FITs and settings used for checks are in scratch directories under Windows Temp.

## Delivered

- Original editable [Blender source](../../../content/landmarks/buckingham-palace.blend) and [rebuild script](../../../tools/assets/palace.py).
- Fitted Palace facade with recessed window bays, sills, cornices, balcony, pediments, balustrades and quieter side elevations.
- Victoria Memorial with stepped base, fountain basins, seated figures, bronze lion groups and gilded winged silhouette.
- Black-and-gold gates, piers, ornate lanterns, grade-fitted forecourt, raised roadside kerbs, paving joints, drains, formal scarlet beds and faceted trees.
- Existing people/idle poses, water and foliage shaders reused. Gate visitors reserve visible walker slots only near the site; other areas retain their population settings.
- Exact generated-building replacement IDs and localized furniture/vegetation masks. Missing model exports retain the generated scenery. A dev-only `--palace-off` supports direct A/B checks.
- Existing rideable graph, ribbon widths, gradients, marking UVs, devices, workouts and ride recorder retained.

New source geometry totals **91,197 triangles**: Palace 20,960; memorial 7,140; furniture/ground/whole avenue 63,097. The total stays below the original combined 100k allowance; unused landmark capacity was reassigned to the site dressing. The GLB import settings generate LODs and shadow meshes. Repeated static detail is merged by material, avoiding thousands of individual nodes. [Sources and licences](../../../content/landmarks/SOURCES.md).

## Verification

- `dotnet build OpenBike.sln`: passed, **0 warnings / 0 errors**.
- `dotnet test OpenBike.sln`: **578 passed** (573 Core, 5 BLE). The 16 new site cases cover exact area/ID gating, site coordinates, masks, colour fades, visitor reservation and retention of original road joins/UVs/closed seams.
- Blender generator assertions: passed for finite geometry, metre registration, road clearance, fitted bases, output presence and triangle limits.
- Godot import: completed without model/shader import errors. Six fixed site cameras plus three normal gameplay views inspected.
- Two complete out-and-back laps: 38 chunk loads, 20 unloads, **0 missing-ground frames**, and the authored Palace scene still present with its 15 model/visitor children. Both approaches were traversed twice.
- Fresh worldbuild run: completed in 255 s, **16 nodes, 18 edges, 41 chunks**. The fresh output was loaded in a separate test project sharing the authored assets; [regenerated-world capture](assets/buckingham-palace/implemented/regenerated-turn.png) confirms the dressing survives regeneration. The original world's files were not swapped or replaced.
- Windows debug preview exported successfully. Its normal menu/ride harness loaded all three models and rendered a Palace gameplay frame. A final post-cleanup packaged run reached the Constitution Hill approach with 20 chunk loads, 4 unloads, 0 holes and no shutdown resource warnings. Export templates disallow command-line scene-path overrides, so the packaged smoke check uses the normal menu entry point.

### Independent review and fixes

One fresh reviewer checked the complete change and found no critical issue. All three concrete findings were fixed:

1. **Service-road joins:** removing masked courtyard quads now preserves one intact original ribbon. A failing regression test was added first; it now verifies original positions, bend joins, metre UVs and the closing segment.
2. **Kerbs/drains:** kerbs sit beyond the full riding width, while drains use actual graph points and normals. New geometry checks reproduced the encroachment before the fix and now pass for the generated footprints.
3. **Floating bases:** gate piers, lamps and span/return heights follow local ground/paving heights. The generator's new base checks reproduced the floating placements and pass after fitting. Although labeled minor by the reviewer, this was treated as important because ground contact is part of the approved visual requirements.

Automated shutdown also exposed temporary model/visitor-material references surviving until garbage collection. The new scene explicitly releases its temporary PackedScene and skin-material handles after assigning their native owners. Repeated 3,200 m and final 8,100 m gameplay/streaming checks then exited without the earlier resource-use warnings. The final Windows preview was re-exported after this fix.

### Performance

Measurements use the existing Palace-local fixed camera, 1280×720, Godot 4.7.2 Mobile/Vulkan and the local RTX 4090, with four seconds warm-up followed by eight seconds sampling. They are desktop observations, not an Android performance claim. The first after-pass showed variable 1% lows, so direct alternating A/B checks were added before accepting the performance result.

| Detail | Original median / 1% low | Pilot median / 1% low | Original → pilot draw calls |
|---|---|---|---|
| Low | 59.9 / 34.0 fps | 59.9 / 38.7 fps | 174 → 223 |
| Medium | 59.8 / 36.3 fps | 59.1 / 31.1 fps | 175 → 223 |
| High | 59.9 / 35.3 fps | 59.4 / 28.0 fps | 174 → 223 |

Because the initial tails varied, High was then checked in **three alternating original/pilot pairs**, with model state verified in each log. Median-of-run-medians was **60.0 fps for both**. Original 1% lows ranged **26.1–37.7 fps**; pilot 1% lows ranged **29.7–32.7 fps**. The median of those tails was 37.1 versus 32.6 fps (about 13.8% higher p99 frame time). No single run establishes a smooth 60 fps floor.

With VSync disabled, the original/pilot medians were **1200.5 / 1148.1 fps**, with 1% lows **297.6 / 566.9 fps** and approximately **0.2 ms average GPU time** in both short runs. This supports ample rendering headroom on this machine; it does not explain every wall-clock/presentation hitch or predict low-power hardware. The observed variability is retained here rather than reporting only the favorable median. [Timing summaries](assets/buckingham-palace/implemented/performance.json).

## Implementation decisions and limits

- A linked feature worktree reuses the existing ignored world/tool/music data through junctions; authored assets and code are isolated from main.
- Blender MCP's background runner lacked `BLENDER_PATH`; the installed Blender 4.2 executable built the separate source file. The live unsaved Blender scene was not changed.
- Sculpture, heraldry and rear elevations are stylized simplifications. There are no interiors, new vehicles, guard ceremonies, avatar redesign or citywide lighting changes.
- Static repeated detail is merged per material instead of adding a new MultiMesh placement layer. That uses more baked vertices, while keeping node/draw overhead and source complexity bounded for this pilot.
- The site uses the existing terrain with local colour blending. Separate lawn overlays were removed when inspection exposed terrain poke-through.
- Public rideable roads keep their original geometry. Courtyard service-road triangles and old fountain surfaces are replaced visually; no graph/physics data is edited.
- Some fixed-camera art views are outside the riding line and are labeled as inspection views. The gameplay stills and video retain the actual chase camera and HUD.
- Android, lower-power GPUs and physical trainer operation are outside this graphics verification. The existing BLE tests pass, but no real ride/device session was initiated.

**Next gate:** Timothy inspects this Palace build. Acceptance of another area has not been assumed.
