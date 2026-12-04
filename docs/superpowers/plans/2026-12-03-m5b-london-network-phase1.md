# M5b "London network — phase 1" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the network engine, which turns the single Regent's Park loop into a real road graph. Then prove it with a first slice: **Regent's Park, a real connector south to Marble Arch, the Hyde Park loop, and (owner request 2026-12-03) Hyde Park Corner through Wellington Arch, along Green Park to Buckingham Palace, down The Mall through Admiralty Arch to Trafalgar Square and Charing Cross**. The slice needs to deliver:
- junction choices 200 m ahead;
- off-route handling;
- chunked world streaming;
- a route picker covering the three routes (Regent's Park, Hyde Park, and Regent's ⇄ Hyde Park).

Later phases reuse the engine to add the rest of London:
- phase 2: Westminster, St Paul's, Embankment, Tower Hill, CS3, Isle of Dogs;
- phase 3: Ealing spine, Kew, Richmond Park, Highgate/Swain's Lane, Grand Tour;
- phase 4: landmarks.

**Architecture:**
- **Pipeline:** the Python pipeline goes from one closed loop to a **network area**.
  - It reads a `network.toml` of named real roads (OSM).
  - It builds a graph: nodes are junctions where two OpenBike roads meet, and edges are road segments with real geometry, heights and lat/lon.
  - It exports `graph.json` and `routes.json` (preset routes as edge sequences).
  - It also exports **500 m world chunks**: terrain, landcover, buildings, trees, railings and barriers at closed side streets, plus the M5a life data.
- **Core:**
  - `RoadGraph` and `NetworkCursor` follow edges, pick exits at junctions and track on-route state and route progress.
  - `RouteTrack` stays as a thin adapter, so the M1–M4 code keeps working.
  - Recording stores route spans, so laps and ghosts count only on-route distance.
- **Game:**
  - chunk streaming around the rider (async);
  - the junction prompt;
  - a network minimap;
  - a route picker.

**Tech Stack:**
- Python worldbuild: pyproj, rasterio, shapely, plus networkx if useful.
- C# .NET 10 Core with xUnit.
- Godot 4.7.2 .NET, Mobile renderer.
- Data from OSM Overpass and EA LiDAR WCS.

**Spec:** `docs/superpowers/specs/2026-12-02-openbike-design.md`:
- §6.3 London road network: graph, map, preset routes, riding the network, path storage.
- §6.4 world pipeline: chunks plus LOD streamed by distance; generated base, per-route dressing and landmarks layers.
- §6.5 modes.
- §7 milestone 5.

**Owner decision (2026-12-03):** step 5 includes both this plan and M5a, the living world and audio.

## Global Constraints

- **Trademark (owner hard rule):** the reference app's trademarked name must never appear in any project file or commit. `RepoHygieneTests` enforces this.
- **Real roads only:** every edge is a real OSM road, with no invented roads. All roads are rideable in both directions.
- **Turns:** turns are possible only at nodes where two OpenBike roads meet. Other side streets are visible but closed with barriers.
- **Free rides and workouts:**
  - The choices appear 200 m before a junction. The rider picks with ←/↑/→ or by tapping or clicking.
  - With no input, the rider stays on the current route.
  - Off route, the default at each junction is the exit closest to straight ahead.
  - Off route, the elevation strip shows the next 2 km along the default path, and laps are not counted.
  - The rider is back on the route as soon as they rejoin it at the point where they left it.
- **Ghost races:** turns are locked to the route.
- **Path storage:** every ride stores the actual path taken, as edge, direction and time entered. A route id and lap splits are stored only for on-route stretches.
- **Ghosts and best times:** they come only from **complete laps** of a preset route. M3's `GhostIndex` and `GhostRace` must stay correct when a ride wandered off route earlier.
- **World:**
  - Coordinates are British National Grid (EPSG:27700) metres, with WGS84 per point.
  - Elevation comes from the EA 1 m DTM, smoothed.
  - Chunks are streamed by distance.
  - The look stays bright, stylised, low-poly, matching M1.
  - Per-route dressing scenes are never overwritten by regeneration.
- **Data and licences:**
  - The OSM and EA attributions on the Credits screen extend to the new areas.
  - `game/world_data/` stays gitignored: it is built locally and packed into the MSI.
  - Record the MSI size. If it goes over 1 GB, rule on the terrain resolution.
- **Compatibility:** the M1–M4 behaviour on the Regent's Park loop is unchanged. Rides, ghosts, workouts, sync and FIT all keep working.
- **Performance:** at least 60 fps median while streaming. No hitch over 50 ms when a chunk loads: load asynchronously and build meshes off the main thread where possible.
- **Unchanged rules:** only `Platform.cs` touches Windows types. TreatWarningsAsErrors. The UI works with mouse and touch, with buttons ≥ 44 px.

## Review Focus

1. **Rejoining from an off-route ride.** The rider wanders off, rides two side loops and rejoins the route at the leave point. Route progress resumes exactly there. Laps already completed stay valid, and the lap in progress counts only if it was completed on route. Ghost lap times read from the saved ride match what the HUD showed.
   - Tests: Task 2 `OffRoute_Rejoin_ResumesProgress`; Task 3 `RouteSpans_GhostIndexIgnoresOffRoute`.
2. **Two junctions close together** (under 200 m apart), and U-turns at dead ends. The prompt shows the nearer junction first, a choice is never applied to the wrong node, and dead ends force a turnaround. A U-turn is only possible at nodes where the graph allows it.
   - Test: Task 2 `CloseJunctions_ChoiceAppliesToNearest`.
3. **Riding fast past chunk boundaries, or crossing several chunks in a hitch.** No holes in the terrain or road, no rider fall-through, and no frame over 50 ms.
   - Evidence: the Task 5 streaming `--perf` log.
4. **The old single-loop data.** The Regent's Park world built by M1 (no `graph.json`) still loads and rides exactly as before, via the adapter.
   - Test: Task 2 `LegacyLoop_AdapterUnchanged`.
5. **Races on a network route.** Turns are locked, the junction prompt shows "Turns locked", and ghosts follow the same edge sequence.
   - Test: Task 4 `Race_LocksTurns`.

---

### Task 1: Network pipeline (graph, routes, chunks)

**Files:**
- Create:
  - `tools/worldbuild/worldbuild/network.py` (graph build: chain OSM ways by name, split at mutual intersections, snap, smooth, heights, lat/lon);
  - `tools/worldbuild/worldbuild/chunks.py` (500 m tiling: terrain, landcover, buildings, trees, railings, side-street barriers, M5a footpaths and lanes per chunk);
  - `tools/worldbuild/areas/london_p1.toml`;
  - tests in `tools/worldbuild/tests/test_network.py` and `test_chunks.py`.
- Modify: `build_area.py` (dispatch on `[network]` areas), `lidar.py` (fetch along corridors: a 200 m buffer around roads, not the full bbox), README.

**`london_p1.toml` contents:**
- **Roads:**
  - Outer Circle (closed);
  - Park Square / Marylebone Rd crossing via Baker St **or** Gloucester Pl (the builder picks the real cycle-friendly one and records why);
  - Baker St / Gloucester Pl south to Oxford St / Marble Arch;
  - Park Lane;
  - the Hyde Park loop (South Carriage Drive, West Carriage Drive, North Carriage Drive, the Serpentine Rd east part, Broad Walk).
- **Routes:**
  - `regents-park-outer-circle` (unchanged id);
  - `hyde-park-loop`;
  - `regents-hyde-park` (Outer Circle partial → connector → Hyde Park loop → back).

**Outputs:**
- `graph.json`:
  - nodes `{id, e, n, h, lat, lon}`;
  - edges `{id, roadName, from, to, points:[{e,n,h,lat,lon}], lengthM, widthM}`.
- `routes.json`: `{id, name, segments:[{edge, dir}], lengthM, loop:true}`.
- `chunks/<cx>_<cz>/…` holding the same per-chunk layers as M1's single area.
- `chunks/index.json`.

- [ ] **Step 1:** Write the failing tests:
  - graph topology from a small synthetic OSM fixture (a T junction and a crossroads);
  - edges split only where two OpenBike roads meet;
  - routes reference existing edges and close as loops;
  - chunk tiling covers the corridors;
  - side-street barrier positions sit at non-OpenBike junctions;
  - the legacy area still builds.

  Run them red, implement, then run them green.
- [ ] **Step 2:** Build `london_p1` for real. This is a long job: it downloads LiDAR along the corridors.
  - Record the route lengths, which must be sane: Hyde Park loop about 4–5 km.
  - Record the chunk count and size.
  - Plot an overview PNG of the graph and routes as evidence.
- [ ] **Step 3:** Commit `git commit -m "feat(worldbuild): road network graph, preset routes and chunked world export"`

---

### Task 1b: Royal parks extension — Wellington Arch to Charing Cross (owner request 2026-12-03)

The owner asked: "Hyde Park - make sure add wellington arch entrance (riders can go through the arch). Path connects to Green Park, Buckingham palace, the mall, Trafalgar Square, Charing Cross."

**Files:**
- Modify `tools/worldbuild/areas/london_p1.toml`, `network.py` and `chunks.py` as needed.
- Add tests in `tools/worldbuild/tests/`.

**Roads:**
- Hyde Park Corner (the existing Hyde Park loop / Park Lane node) → **through Wellington Arch** across the Hyde Park Corner island.
- Constitution Hill, along Green Park, with its two-way cycle track.
- Queen Victoria Memorial roundabout, in front of Buckingham Palace.
- The Mall → **through Admiralty Arch**.
- Trafalgar Square (south side) → Charing Cross, the junction of the Strand, Whitehall and Cockspur St.

**Connectors:**
- Use real OSM ways, including highway=cycleway/path where that is the real cycle route.
- The Wellington Arch passage: if OSM has no way through the arch, build one straight connector across the island, through the arch's central opening, between the nearest real road nodes.
  - Record this as the one deliberate owner-requested exception to "real roads only".
- Nodes must still have at most 4 road ends. Split busy junctions (Hyde Park Corner, Queen Victoria Memorial, Trafalgar Square) into nodes a few metres apart if needed.

**Arches (ride-through buildings):**
- Any OSM building footprint that an OpenBike edge passes through (Wellington Arch, Admiralty Arch) must NOT be extruded as a solid block.
- Export it instead as an `arches` entry: `{name, footprint, heading, clearOpeningWidthM, heightM}`, from OSM tags with sensible defaults.
- The game renders it as an arch with an opening over the road (Task 5).
- Add a test that no extruded building intersects any edge's 3.5 m half-width corridor.

**New preset route:** `hyde-park-corner-charing-cross`, "Hyde Park Corner ⇄ Charing Cross".
- It goes out through Wellington Arch, Constitution Hill and The Mall to Charing Cross, then back.
- A U-turn node (`"uTurn": true`) at Charing Cross closes it as a legal loop.

**Steps:**
- [ ] **Step 1:** write failing tests: the arch carve-out, the corridor test, the route closing via the U-turn, and the extension's endpoints contract. Run them red, implement, then run them green.
- [ ] **Step 2:** rebuild `london_p1`.
  - Record the new route length (≈ 2.6 km each way), the chunk count and the size.
  - Update the overview PNG, with arches marked.
- [ ] **Step 3:** commit: `git commit -m "feat(worldbuild): Wellington Arch, Constitution Hill, The Mall and Trafalgar Square extension"`.

---

### Task 2: Core road graph and network cursor

**Files:**
- Create:
  - `src/OpenBike.Core/World/RoadGraph.cs`;
  - `src/OpenBike.Core/World/NetworkCursor.cs`;
  - `src/OpenBike.Core/World/RoutePlan.cs`;
  - tests in `tests/OpenBike.Core.Tests/World/NetworkCursorTests.cs`.
- Modify: `WorldData` (optional graph and routes), and `RouteTrack` (becomes an adapter: a single-loop route as a one-edge graph, with the same public API).

**Interfaces:**
```csharp
public sealed record GraphNode(string Id, double E, double N, double H, double Lat, double Lon);
public sealed record GraphEdge(string Id, string RoadName, string From, string To, IReadOnlyList<TrackSample> Points, double LengthM, double WidthM);
public sealed class RoadGraph { public static RoadGraph Load(WorldData w); public IReadOnlyList<(GraphEdge Edge, int Dir)> Exits(string nodeId, GraphEdge from, int dir); }
public sealed record RoutePlan(string Id, string Name, IReadOnlyList<(string Edge, int Dir)> Segments, double LengthM);
public enum TurnChoice { Left, Straight, Right, UTurn }
public sealed record JunctionPrompt(string NodeId, double DistanceM, IReadOnlyList<(TurnChoice Choice, string RoadName, bool IsRoute)> Options, TurnChoice Default, bool Locked);
public sealed class NetworkCursor {
  public NetworkCursor(RoadGraph g, RoutePlan route, bool turnsLocked);
  public void Advance(double ds);                    // moves along edges, applying the pending/default choice at nodes
  public void Choose(TurnChoice c);                  // applies to the NEXT junction within 200 m only
  public TrackSample Position { get; } public string EdgeId { get; } public int Dir { get; }
  public bool OnRoute { get; } public double RouteProgressM { get; }  // progress along the route; frozen while off-route
  public JunctionPrompt? Prompt { get; }             // non-null within 200 m of a junction with >1 exit
  public IReadOnlyList<TrackSample> AheadProfile(double metres); // along route (on-route) or default path (off-route)
}
```

**Exit classification:** classify exits by their heading change. Within ±30° is Straight, more than 30° to the left is Left, and to the right is Right. Ties go to the smaller angle.

- [ ] **Step 1:** Write the failing tests:
  - `Advance_FollowsRouteAcrossEdges`
  - `Junction_PromptAt200m_DefaultStaysOnRoute`
  - `Choose_TakesExit_GoesOffRoute`
  - `OffRoute_DefaultIsStraightest`
  - `OffRoute_Rejoin_ResumesProgress`
  - `CloseJunctions_ChoiceAppliesToNearest`
  - `DeadEnd_ForcesUTurn`
  - `Locked_IgnoresChoices`
  - `AheadProfile_FollowsDefaultPath`
  - `LegacyLoop_AdapterUnchanged` (all M1–M4 tests stay green)

  Run them red, implement, then run them green and the full suite.
- [ ] **Step 2:** Commit `git commit -m "feat(core): road graph and network cursor with junction choices and off-route state"`

---

### Task 3: Session, recording and ghosts on a network

**Files:**
- Modify:
  - `RideSession` (uses `NetworkCursor`: distance comes from physics, the cursor gives position, grade and route progress);
  - `RideSample` / `RideRecorder` (record `EdgeId` and `Dir` as `RoadId`/`Dir` already do, plus `RouteProgressM?`, null when off route; the partial CSV stays backward compatible);
  - the sidecar (adds `routeSpans: [{rideStartM, rideEndM, routeStartM}]`, and lap splits only from on-route progress);
  - `GhostIndex` (complete laps come only from route spans, using route progress; a legacy sidecar without spans is treated as one span covering the whole ride);
  - `GhostRace` and `LapGhosts` (use route progress, not ride distance).
- Test: Core tests for each of these.

- [ ] **Step 1:** Write the failing tests:
  - `RouteSpans_RecordedOnLeaveAndRejoin`
  - `RouteSpans_GhostIndexIgnoresOffRoute`
  - `Laps_OnlyOnRoute`
  - `LegacySidecar_IsOneSpan`
  - `Race_OnNetworkRoute_ProgressDriven`

  Also keep every M3 test green, including `RaceResult_MatchesIndexAfterSave`.

  Run them red, implement, then run them green.
- [ ] **Step 2:** Commit `git commit -m "feat(core): route spans for laps and ghosts on the road network"`

---

### Task 4: Game — chunk streaming, junction prompt, minimap, route picker

**Files:**
- Create:
  - `game/scripts/world/ChunkStreamer.cs` (loads chunks within about 1.2 km asynchronously with threaded loading, unloads beyond about 1.6 km, with a hysteresis gap; holds the M1 SceneryBuilder logic per chunk);
  - `game/scripts/hud/JunctionPrompt.cs`;
  - `game/scripts/RoutePicker.cs`.
- Modify:
  - `RideScene.cs` (network mode when `graph.json` exists, otherwise the legacy single loop);
  - `Hud.cs`;
  - `MiniMap.cs` (shows nearby graph edges, the route highlighted, and the rider);
  - `ElevationStrip.cs` (feeds from `AheadProfile`);
  - `Main.cs` (route picker: route name, length and climb; Free ride, Workouts and Ghost race all use the chosen route; the default is Regent's Park);
  - `App` (world-area loading).

**Junction prompt:**
- Centre-top, from 200 m out.
- Shows arrows with road names, with the route's option highlighted.
- ←/↑/→ keys and touch buttons, each ≥ 48 px.
- Shows a countdown bar to the junction.
- In races, shows "Turns locked".
- Off route, shows "Off route — rejoin at <road>".

- [ ] **Step 1:** Implement, build with 0 warnings, and run `dotnet test`.
- [ ] **Step 2:** Capture evidence:
  - `m5b-junction.png` (the prompt);
  - `m5b-minimap.png`;
  - `m5b-route-picker.png`;
  - `m5b-hyde-park.png`;
  - a streaming `--perf` log over a full `regents-hyde-park` sim ride at time-scale, with the max frame time.
- [ ] **Step 3:** Run all e2e runs: M1, M2, M3 and M4's if merged. They must still print OK.
- [ ] **Step 4:** Commit `git commit -m "feat(game): network riding with streaming chunks, junction prompts, minimap and route picker"`

---

### Task 5: Dressing, barriers, credits, release

- [ ] **Ride-through arches (owner request):** render each `arches` entry (Wellington Arch, Admiralty Arch) as a bright, low-poly arch built procedurally from its footprint. The road passes through the opening with clearance; nothing blocks the rider or the camera. Screenshot riding under each one.
- [ ] **Per-route dressing:** add per-route dressing scenes for Hyde Park, the connector and the Mall extension (railings, gates and street furniture, reusing the M1 CC0 kit). These are never overwritten by regeneration.
- [ ] **Credits and size:** the Credits screen shows the OSM and EA attribution for all areas. Record the MSI size.
- [ ] **Release:** merge with M5a, run the final whole-branch review, then MSI 0.5.0. Merge and push under the standing authorization.

---

## Later phases (separate plans, same engine)

- **Phase 2:** Westminster, Embankment, Strand, Fleet St, St Paul's, Tower Hill, CS3, Limehouse, Isle of Dogs (routes: Westminster loop, Isle of Dogs loop).
- **Phase 3:** Ealing, Uxbridge Rd, Shepherd's Bush, Bayswater Rd, South Ealing Rd, Kew Bridge, Richmond Park loop, Highgate Rd, Swain's Lane (routes: Richmond Park loop, Highgate Climb, Ealing ⇄ St Paul's, London Grand Tour).
- **Phase 4:** landmarks, using CC0 or CC BY models only, restyled and with LODs, recorded in `content/landmarks/SOURCES.md`: St Paul's, Tower Bridge, the Tower of London, One Canada Square, Elizabeth Tower and Parliament, Buckingham Palace, the Victoria Memorial, Admiralty Arch, Nelson's Column, the Royal Courts of Justice, Marble Arch and the London Eye.
