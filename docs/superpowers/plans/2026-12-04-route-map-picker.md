# Route map picker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** turn the Routes screen from a plain list into a map of central London with every route option drawn on it. The selected route is highlighted, with its start and direction marked, and its details and elevation profile sit beside the map. Tapping a route on the map selects it.

**Owner request (2026-12-04):** "In 'routes' menu, use a map to show the whole london and highlight various routes options."

**Architecture:**
- **Pipeline:** a new worldbuild step, `overview`, fetches a wide OSM context for the network area: the Thames, parks, water, major roads and place labels. It writes `game/world_data/<area>/overview.json` as simplified polygons and polylines in BNG metres. The file is small, under 1 MB.
- **Game:** a `RouteMap` control draws, in order:
  1. that context;
  2. every network road (graph edges) in a soft colour;
  3. each route on top.

  It handles hover, selection, fitting the view to a route, and pan/zoom.
- **Core:** `RouteMapModel` does the pure geometry: projection, fitting, hit-testing a tap to the nearest route, and the elevation profile. All of it is tested.

**Spec:** `docs/superpowers/specs/2026-12-02-openbike-design.md` §6.3 says the London network has "the map". Research is in `D:/Repositories/openbike-research/research_notes/Route picker map UX/` and the research repo's reference-app features report. The reference app's picker draws the route over the world map, with the lead-in and loop highlighted.

## Global Constraints

- **Trademark:** the reference app's trademark never appears anywhere in the project. `RepoHygieneTests` enforces this.
- **Look:** keep OpenBike's bright, game-style look. Use the HUD A palette: navy panels, orange accent for the selected route, white for other routes, grey roads, green parks, blue water.
- **Layout and input:**
  - It must work at 1280×720 with mouse and touch. Buttons are at least 44 px.
  - The current list behaviour stays usable: keyboard or tap a row to select, then Close.
- **No GPS imagery or tiles.** Everything is drawn from our own OSM-derived data. The app stays offline. OSM attribution is already in the credits.
- **Legacy mode** (`--legacy-world`, no network) shows a map of Regent's Park with its one route.
- **No effect on riding:** the picker only changes `AppSettings.RouteId`, as today.
- **Old data still loads:** if `overview.json` is missing, the map shows graph roads only, with no context layers.

## Review Focus

1. **Tap selection:** a tap near overlapping routes picks the nearest one. Shared roads cycle on repeated taps. The test is `HitTest_SharedEdges_Cycles`.
2. **Fit:** selecting a route fits it with margins, and "All routes" fits the network. The test is `Fit_KeepsAspect_AndMargins`.
3. **Draw order and readability:** the selected route is always on top. Other routes are dimmed but still visible.
4. **Missing data:** no overview file, or a single legacy loop, must still render.
5. **Performance:** the map draws its static layers once into a cached image, or with a cheap redraw. Opening the picker takes under 200 ms.

---

### Task 1: Overview context export (pipeline)

**Files:**
- `tools/worldbuild/worldbuild/overview.py`
- a CLI entry in `__main__`/`build_area`
- tests in `tools/worldbuild/tests/test_overview.py`
- a README section

**Output:** `overview.json`. All coordinates are BNG metres, simplified to about 5–10 m with Douglas–Peucker.
```json
{"bbox":[e0,n0,e1,n1], "water":[[[e,n],...],...], "parks":[[[e,n],...],...],
 "roads":[{"cls":"primary|secondary|tertiary","pts":[[e,n],...]}],
 "labels":[{"text":"Regent's Park","e":..,"n":..,"kind":"park|place|landmark"}]}
```
- **Bounding box:** the network's bbox plus about 1.5 km on every side, enough to include the Thames.
- **Contents:** parks are leisure=park/garden and landuse=grass larger than 1 ha. Water is natural=water plus the Thames polygon. Roads are primary, secondary and tertiary only.
- **Labels:** major parks plus a short curated list: Buckingham Palace, Trafalgar Square, Marble Arch, Hyde Park Corner, Baker Street, The Mall, the Thames.
- **Size:** keep the file under 1 MB.

- [ ] **Step 1:** Write failing tests. Run red, implement, then run green.
  - Simplification keeps the shape within tolerance.
  - The bbox margin is correct.
  - Labels sit inside the bbox.
  - The JSON schema is valid.
  - Size is under 1 MB on a fixture.
- [ ] **Step 2:** Run it for `london_p1`, which only needs Overpass and the cache. Record the file size and counts, and plot a PNG for evidence.
- [ ] **Step 3:** Make `build.ps1`'s data check include `overview.json`. Missing data warns rather than fails, so old data still builds.
- [ ] **Step 4:** Commit: `feat(worldbuild): overview map context for the route picker`

### Task 2: Route map picker (Core + game)

**Files:**
- `src/OpenBike.Core/World/RouteMapModel.cs`, with tests
- `game/scripts/RoutePicker.cs`, rebuilt as a two-pane layout
- `game/scripts/ui/RouteMap.cs`, the drawing control

**Layout at 1280×720:**
- **Left pane (about 380 px):** route cards. Each shows name, km, climb, a ⇄/loop icon, and a small coloured swatch. The selected card has an orange outline.
- **Right pane:** the map, filling the rest of the space.
- **Under the map:** the selected route's elevation profile, plus distance, climb, laps or out-and-back, and start point name.
- **Buttons:** "All routes" fits the whole network. "Ride this route" (or Close) keeps today's flow.

**Map drawing:**
- **Layers, bottom to top:** water, parks, context roads, network roads (light), the other routes (white, 60% alpha), then the selected route (orange, wide, with a darker outline).
- **Markers on the selected route:** a start/finish flag and direction chevrons every ~500 m. Out-and-back routes get a U-turn marker.
- **Labels:** drawn with collision skipping.

**Interaction:**
- Hovering a route brightens it.
- Click or tap selects. Repeated taps on shared roads cycle through the routes there.
- Mouse wheel and pinch zoom between 1× and 6×. Drag pans. Double-tap resets.
- Selecting a card animates the fit to that route over 0.3 s.

- [ ] **Step 1:** Write failing Core tests. Run red, implement, then run green.
  - `Project_RoundTrips`
  - `Fit_KeepsAspect_AndMargins`
  - `HitTest_NearestRoute_WithinTolerance`
  - `HitTest_SharedEdges_Cycles`
  - `Profile_MatchesRouteTrack`
  - `Chevrons_PointAlongTravel`
- [ ] **Step 2:** Implement the control and the layout.
  - Screenshots: `routemap-all.png` (all routes), `routemap-selected.png` (Hyde Park Corner ⇄ Charing Cross selected) and `routemap-legacy.png`.
  - Run the e2e flows that touch the picker: `--menu-shot --routes`, `--route-row`, and `--e2e`. Run them in both modes.
- [ ] **Step 3:** Commit: `feat(game): route picker map of London with highlighted routes`

### Task 3: Release

- [ ] Review, then build the MSI. Merge and push only if the owner confirms. The standing authorization covered the build steps, which are now complete.
