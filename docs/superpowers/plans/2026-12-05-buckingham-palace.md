# Buckingham Palace Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver the approved Buckingham Palace world-detail pilot in Godot, with editable Blender sources and gameplay evidence.

**Architecture:** Populate the existing Mall dressing scene with three locally authored GLB exports. Use small tested site rules to replace overlapping generated scenery; retain existing roads, people, lighting and chunk streaming. New meshes use Godot import LODs and distance visibility.

**Tech Stack:** Existing Godot 4.7.2 .NET Mobile renderer, C#, Blender Python and glTF. No dependencies added.

**Spec:** `docs/superpowers/specs/2026-12-05-buckingham-palace-design.md` (approved by user: "go ahead").

## Global Constraints

- Palace pilot only; preserve road graph, widths, heights, turn choices and ride recordings.
- Network origin BNG `(528000,183200)`; metres, Y up, north -Z in Godot.
- Leave the live unsaved Blender scene untouched. Save a separate `.blend` and source generator.
- Use original geometry and existing CC0 people; record provenance. No paid/restricted models or Street View-derived assets.
- Authoring ceilings: Palace 30k, memorial 25k, visible props 45k triangles, subject to measured Godot performance.
- Detail settings retain population caps; match the supplied concept quality using in-game captures.

## Review Focus

- Missing dressing assets must leave generated scenery intact: gate exclusions on asset availability.
- Exclusions must not affect other areas or remove the cycling track: test site boundaries and building identities.
- Shared road materials must not recolour other roads or shift markings: test the distance blend and preserve existing ribbon UVs.
- Anchored models must meet varied ground heights without floating: inspect both approaches and kerb contacts.
- Static hand dressing must remain after chunk reloads and world regeneration: rebuild/reload and capture the same views.

### Task 1: Site contract, capture baseline and integration

**Files:** `src/OpenBike.Core/World/PalaceSite.cs` (new), `tests/OpenBike.Core.Tests/World/PalaceSiteTests.cs` (new), `game/scripts/world/SceneryBuilder.cs`, `WorldLoader.cs`, `game/scripts/RideScene.cs`.

**Interfaces:** `PalaceSite` supplies the exact building ID, site-space transform and narrow replacement masks. `WorldKit` caches whether the custom assets exist. Existing `Common`, `Furniture` and `NetworkRoads` consume those rules. A dev-only site camera/performance mode reuses the loaded ride scene.

- [ ] Write and run failing tests for exact-building replacement, mask boundaries, local coordinate frame, road blend at 0/250/300 m, unaffected roads and visitor budgeting.
- [ ] Implement the minimal pure rules and integrate conditional exclusions. Keep legacy scenery unaffected.
- [ ] Add a repeatable Palace-local screenshot/performance option to the existing ride harness, using scratch settings/rides.
- [ ] Record original-scene site measurements and baseline frames/performance for Low/Medium/High before loading the new assets.
- [ ] Run focused tests and commit the integration.

### Task 2: Blender blockout and landmark detail

**Files:** `tools/assets/palace.py` (new), `content/landmarks/buckingham-palace.blend` (new), `game/assets/models/landmarks/buckingham-palace.glb`, `victoria-memorial.glb`, `palace-furniture.glb` (new), `game/world/london_p1/the_mall.tscn`.

**Interfaces:** All exports share a measured BNG anchor. The root scene applies `WorldFrame` conversion once; exported geometry remains in metres. The builder reads existing graph/height/footprint data without changing it.

- [ ] Block out the east front, Palace rear mass, memorial, forecourt and gardens against the existing roads and terrain.
- [ ] Inspect registration from the Mall, Constitution Hill and overhead before refining.
- [ ] Model recessed architectural bays, cornices, balcony, pediments, balustrades, gates, gilding and memorial sculpture silhouettes.
- [ ] Add assert-based asset checks for triangle budgets, finite geometry, metre scale, road clearance and exported files; save the editable source and exports.
- [ ] Import in Godot with LOD generation and inspect the actual render; fix scale, shading, normals and terrain contacts before proceeding.

### Task 3: Foreground, foliage and life

**Files:** source/exports/scene above, existing world-life/people files only as required.

- [ ] Complete raised kerbs, paving joints, drains, formal flowerbeds, faceted mature crowns and ornate lamps. Batch repeated static shapes, use MultiMesh for repeated complete props where practical.
- [ ] Apply localized red Mall surface via a duplicated material with distance blending, retaining the original ribbon/UVs.
- [ ] Reuse existing CC0 idle/walking figures, reserving their count from the existing population budget.
- [ ] Inspect close, riding-distance and transition views; remove duplicate furniture and resolve clipping/occlusion.

### Task 4: Validate and deliver

**Files:** source/scene, `content/landmarks/SOURCES.md`, `game/assets/SOURCES.md`, `docs/superpowers/specs/assets/buckingham-palace/` evidence and verification report.

- [ ] Run `dotnet build OpenBike.sln` and `dotnet test OpenBike.sln`; import/export Godot and inspect errors.
- [ ] Compare the three matched gameplay captures and close-ups; record an unaccelerated 30–45 s ride-through.
- [ ] Measure Low/Medium/High frame times, draw calls, triangle counts and loading at the site; target 60 fps here and investigate >15% frame-time regression.
- [ ] Rebuild London data using the existing pipeline and check that authored detail survives; ride both directions twice and check chunk reloads/transitions.
- [ ] Request one independent whole-change review, fix material findings, update provenance and evidence, and commit the completed pilot on its feature branch.

## Execution record

The detailed progress ledger is `.superpowers/sdd/2026-12-05-buckingham-palace/progress.md`. Visual approval of the delivered pilot remains Timothy's; no work begins in another area.
