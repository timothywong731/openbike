# W6 Roam mode and destination cards: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a roam ride. The rider starts at a named destination, picks destinations from cards at each junction, and
rides with no fixed length. Route rides show the same cards, display only. The cards' images are our own renders,
repainted in one style.

**Architecture:**
- `OpenBike.Core.World` gains three pieces:
  - `Destinations`: reads `destinations.json`.
  - `DestinationRanking`: a reverse Dijkstra per destination over the directed edges of `RoadGraph`, legal turns only.
  - A route-less, goal-driven mode of `NetworkCursor`.
- `RideSession` gains a roam constructor that reuses its existing off-route code paths: the cursor places the rider, the
  grade comes from `AheadProfile`, and there are no laps.
- The game adds a Roam ride type, a roam HUD, and destination cards in `JunctionPrompt`.
- The cameo cards are made in two steps:
  - the `--cameo-shot` dev flag renders each destination;
  - `tools/cameos/paint.py` repaints the render with Gemini or OpenAI image editing into a small WebP.

**Tech stack:** C# / .NET 10, xUnit, Godot 4.7.2, Python 3.13 with requests and Pillow; the Gemini and OpenAI REST
image-edit endpoints.

**Spec:**
- `docs/superpowers/specs/2026-12-14-london-recognisability-design.md` (W6, owner's decision 1a);
- `docs/superpowers/plans/2026-12-14-recognisability-00-index.md` (contract 5 is exact; the waves).

**Branches:** Part 1 (Tasks 1-7) is `feat/w6-roam`; Part 2 (Tasks 8-10) is `feat/w6-cameos`. Both come from `release-1.5`,
or `release-1.4` if it is still open (index, Wave A takes W6 core). Each has its own worktree under `.git/wt/`.

## Global constraints

- **destinations.json, exactly:**
  `{"destinations":[{"id","name","e","n","importance":1|2|3,"cameo":"res://assets/cameos/<id>.webp"|null}]}`.
  - Path: `game/assets/manifest/destinations.json`; Core reader `OpenBike.Core.World.Destinations`.
  - W6 seeds it; W5 appends one entry per new named landmark.
- **The reference app:** its layout and flow are imitated (cards in a row above the arrows, the countdown bar). Its name,
  trademarks, palette, font and icons never appear anywhere: code, comments, docs, commits or branch names. The look is
  OpenBike's: Nunito (`Hud.Heavy`), `Ui.Orange`, the HUD's navy `1a3354`, and `Hud.Card()` panels.
- **Roam rides have:**
  - no laps, ghosts, bots, race or workout;
  - a HUD with distance and time only (no lap bar, distance to go or elevation strip);
  - saved rides and FIT export as today;
  - no "off route" or "rejoin".
- **Default turns:**
  - in roam: the rider's pick, then the way toward the goal, then straight ahead;
  - on route rides: unchanged;
  - races: still "Turns locked".
- **Card ranking:** for each way, keep a destination when the path through that way is the best, or within 15% of the
  best, from the junction. Rank by importance, then distance. Keep the top 1-2 per way, distinct across ways.
- **Image generation:**
  - Keys `GEMINI_API_KEY` / `OPENAI_API_KEY` come from the environment, else the primary checkout's `.env`, as
    `london_live.api_key` does. They are never printed, logged or committed.
  - Inputs are only `--cameo-shot` renders: no Google or third-party images.
  - Each card is a WebP of about 512 px, under 100 KB, recorded in `content/cameos/SOURCES.md` (provider, model, date,
    prompt).
- **Flags that save rides** need a `--rides-dir` under the temp folder; use `--settings-path` so the owner's settings stay
  untouched.
- `TreatWarningsAsErrors` is on, and commit subjects are `type(scope): summary`.

## Review focus

1. **A destination unreachable from a way** (one-way chains, dead ends, a destination over 300 m from every road): no
   card, no crash, and the anchor is dropped with a logged reason. Owned by Task 2.
2. **Two junctions within 200 m:** a card pick (way plus goal) applies to the nearest junction only, as `Choose` does
   today. Owned by Task 3.
3. **Arriving at the goal while a pick is pending:** the goal clears and the arrival fires once, and the pending pick
   still applies. Owned by Task 3.
4. **A saved roam ride must never show up** as a lap ghost or race opponent on any route. `GhostIndex.Build` filters by
   route id, and "roam" matches no route. Owned by Task 4.
5. **A destination whose cameo is null or missing on disk:** a text-only card, never a broken texture. Owned by Task 10;
   the repo test in Task 1 pins the files.

## Parallelism

- Task 1 comes first.
- After Task 1, Tasks 2, 8 and 9 run in parallel. Task 9 needs only sample PNGs and mocked HTTP.
- After Task 2 comes Task 3.
- After Task 3, Tasks 4 and 7 run in parallel.
- After Task 4, Tasks 6 and then 5 (5 calls 6's HUD entry).
- Task 10 needs Tasks 7 and 9.

---

### Task 1: destinations.json and the Core reader

**Files:**
- Create: `src/OpenBike.Core/World/Destinations.cs`
- Create: `game/assets/manifest/destinations.json`
- Test: `tests/OpenBike.Core.Tests/World/DestinationsTests.cs`

**Interfaces:**
- Produces:
  - `public sealed record Destination(string Id, string Name, double E, double N, int Importance, string? Cameo)`;
  - `public static class Destinations { public static IReadOnlyList<Destination> Parse(string json); }`. It throws
    `JsonException` naming the entry for a missing id, name, e or n, an importance outside 1-3, a duplicate id, or a
    cameo that isn't `null` or `res://assets/cameos/<id>.webp` with its own id.

- [ ] **Step 1: Write the failing tests**

```csharp
[Fact] public void Parse_ReadsEntries() {
  var d = Destinations.Parse("""{"destinations":[{"id":"trafalgar-square","name":"Trafalgar Square","e":529989,"n":180525,"importance":3,"cameo":null}]}""");
  Assert.Equal(new Destination("trafalgar-square", "Trafalgar Square", 529989, 180525, 3, null), d.Single());
}
[Theory]
[InlineData("""{"destinations":[{"id":"a","name":"A","e":1,"n":2,"importance":4,"cameo":null}]}""", "a")]   // importance 1-3
[InlineData("""{"destinations":[{"id":"a","name":"A","e":1,"n":2,"importance":1,"cameo":null},{"id":"a","name":"B","e":1,"n":2,"importance":1,"cameo":null}]}""", "a")] // duplicate
[InlineData("""{"destinations":[{"id":"a","name":"A","e":1,"n":2,"importance":1,"cameo":"res://assets/cameos/b.webp"}]}""", "a")] // cameo names another id
[InlineData("""{"destinations":[{"id":"a","name":"A","n":2,"importance":1,"cameo":null}]}""", "a")]           // no e
public void Parse_RejectsBadEntries(string json, string named) => Assert.Contains(named, Assert.Throws<JsonException>(() => Destinations.Parse(json)).Message);

[Fact] public void ShippedManifest_ParsesAndCameosExist() {
  var root = /* repo root, as RepoHygieneTests finds it */;
  var d = Destinations.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/destinations.json")));
  Assert.True(d.Count >= 20);
  foreach (var x in d.Where(x => x.Cameo is not null)) {
    var f = new FileInfo(Path.Combine(root, "game", x.Cameo!["res://".Length..]));
    Assert.True(f.Exists && f.Length < 100_000, x.Id);
  }
}
```

- [ ] **Step 2:** Run `dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~DestinationsTests"`. Expected:
  FAIL, `Destinations` is not defined.
- [ ] **Step 3:** Implement `Destinations.Parse` with `System.Text.Json`, in `HeritageSite.Parse`'s style (private `Entry`
  / `File` records, snake_case-insensitive options).
- [ ] **Step 4: Seed `destinations.json`.** All cameos are `null` until Task 10.
  - One entry per sited landmark that is a place a rider names. Take them from `game/assets/manifest/heritage.json`
    (with a display name; skip small furniture such as fountains and pedestals) and from `regents.json` (one per terrace
    group).
  - Plus these area centres, importance 3: Trafalgar Square, Buckingham Palace, Hyde Park Corner, Marble Arch, Piccadilly
    Circus, Westminster, Tower of London, Canary Wharf, Richmond Hill, Ealing Broadway, Hammersmith, Kensington High
    Street.
  - Importance: 3 for world-famous, 2 for district landmarks, 1 for the rest.
  - Ids are kebab-case and match the heritage name where there is one. BNG from the manifests' `site`.
- [ ] **Step 5:** Run the tests. Expected: PASS.
- [ ] **Step 6:** Commit with `feat(world): read destinations for roam and junction cards`.

### Task 2: DestinationRanking (graph distances and cards)

**Files:**
- Create: `src/OpenBike.Core/World/DestinationRanking.cs`
- Test: `tests/OpenBike.Core.Tests/World/DestinationRankingTests.cs` (the `NetworkCursorTests.Graph()` fixture)

**Interfaces:**
- Consumes: `RoadGraph`, `RoadGraph.Exits(nodeId, from, dir)`, `Destination`.
- Produces:
  - `public sealed record Anchor(string EdgeId, double OffsetM, double E, double N)`: the nearest point on the graph,
    `OffsetM` from the edge's `From`.
  - `public sealed record Card(Destination Destination, double DistanceM)`.
  - `public sealed class DestinationRanking`:
    - `public DestinationRanking(RoadGraph g, IReadOnlyList<Destination> all, Action<string>? log = null)`. It drops,
      through `log`, any destination over `MaxAnchorM = 300` from every edge.
    - `public IReadOnlyList<Destination> Reachable { get; }` and `public Anchor AnchorOf(string destinationId)`.
    - `public double DistanceM(string edgeId, int dir, string destinationId)`: metres from the start of (edge, dir), legal
      turns only. `double.PositiveInfinity` when unreachable.
    - `public IReadOnlyList<IReadOnlyList<Card>> Cards(IReadOnlyList<(GraphEdge Edge, int Dir)> ways)`: one list per way,
      in the same order, each holding 0-2 cards.
    - `public (GraphEdge Edge, int Dir)? Toward(IReadOnlyList<(GraphEdge Edge, int Dir)> ways, string destinationId)`: the
      way with the smallest `DistanceM`, or null when none reaches it.

- [ ] **Step 1: Write the failing tests** against fixture destinations placed on the test network.
  - `DistanceM_FollowsLegalTurnsOnly`: a destination 300 m along `bc` from B. `DistanceM("ab",1,id)` == 1000 + 300; going
    the other way round the square is longer and must not win.
  - `Unreachable_IsInfinity_AndHasNoCard`: a destination on the dead end `G` reached only by a U-turn the graph forbids,
    approached so it can't be reached → `PositiveInfinity`, absent from `Cards`.
  - `FarDestination_IsDroppedWithReason`: a destination 400 m from every edge is not in `Reachable`; `log` received its id
    and "300 m".
  - `Cards_KeepWithin15Percent_RankByImportanceThenDistance`: at junction B, three destinations reached best via East Rd.
    The importance-3 one comes first even though it is farther; the third is dropped (max 2).
  - `Cards_AreDistinctAcrossWays`: a destination equally close through two ways appears only under the way with the
    shorter path; on a tie, the way listed first.
  - `Toward_PicksShortestWay`.
- [ ] **Step 2:** Run `dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~DestinationRankingTests"`.
  Expected: FAIL.
- [ ] **Step 3: Implement.**
  - **States:** directed edges `(edgeId, dir)`, meaning "at the start of this edge, riding dir".
  - **Predecessors:** for each state `s` and each `t` in `Exits(end(s), edge(s), dir(s))`, add `s` to `pred[t]`.
  - **One reverse Dijkstra per destination** from its anchor. The state on the anchor's edge in direction `d` has cost
    `d == 1 ? OffsetM : LengthM - OffsetM`. Relax `cost[p] = LengthM(p) + cost[s]` for each `p` in `pred[s]`.
  - **Store** `Dictionary<(string, int), double>[]`, one per destination.
  - **Cards:** for each way, from the junction, the destination's distance is `DistanceM(way)`, and `best` is the minimum
    over all ways.
    - Keep `(way, dest)` when `dist <= 1.15 * best`.
    - Assign each destination to its argmin way only.
    - Sort each way's list by `(-Importance, DistanceM)` and take 2.
  - The graph has 218 nodes and 237 edges, so computing at load is cheap. Add
    `// ponytail: computed at load, no cache; cache per world-data hash if the graph grows past ~10k edges`.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit with `feat(world): rank destinations per junction way over the road graph`.

### Task 3: NetworkCursor roam mode

**Files:**
- Modify: `src/OpenBike.Core/World/NetworkCursor.cs` (constructor, `Choose`, `Pick`, `Cross`/`Move`, `Prompt`, `RejoinRoadName`)
- Modify: `src/OpenBike.Core/World/JunctionView.cs` (carry cards)
- Test: `tests/OpenBike.Core.Tests/World/NetworkCursorRoamTests.cs`, and existing `NetworkCursorTests` stay green

**Interfaces:**
- Consumes: `DestinationRanking` (Task 2).
- Produces:
  - **Constructors:**
    - `public NetworkCursor(RoadGraph g, GraphEdge start, int dir, double s, DestinationRanking ranking)`: roam, no
      route.
    - The route constructor gains an optional `DestinationRanking? ranking = null` for display-only cards.
  - **Members:**
    - `public bool Roaming { get; }`
    - `public Destination? Goal { get; }`
    - `public void SetGoal(Destination? d)`
    - `public double? GoalDistanceM { get; }`: along the default way.
    - `public Destination? Arrived { get; }`: set by the `Advance` that brings the rider within `ArriveM = 50` (straight
      line) of the goal's anchor; cleared by the next `Advance`. The goal is cleared on arrival.
    - `public void Choose(TurnChoice c, string? destinationId = null)`. In roam it sets the goal to `destinationId`, or to
      the way's first card when null and the way has one; on route rides the destination is ignored.
  - **The prompt:** `JunctionPrompt.Options` becomes `IReadOnlyList<(TurnChoice Choice, string RoadName, bool IsRoute,
    IReadOnlyList<Card> Cards)>`, and `JunctionOption` gains `IReadOnlyList<Card> Cards`. Cards are empty when the cursor
    has no ranking.

- [ ] **Step 1: Write the failing tests** (fixture graph; ranking over fixture destinations).
  - `Roam_NoGoal_DefaultIsStraightest`.
  - `Roam_Goal_DefaultTurnsTowardIt` at every junction until arrival.
  - `Roam_Arrival_FiresOnceAndClearsGoal`: `Arrived` is non-null for exactly one `Advance`, and `Goal` is null after it.
  - `Roam_CardPick_SetsWayAndGoal`: `Choose(Right, "east-end")` gives `Chosen` == Right and `Goal.Id` == "east-end".
  - `Roam_PickAppliesToNearestJunctionOnly` (the J1/J2 fixture, 100 m apart).
  - `Roam_PendingPickSurvivesArrival`: arrival between the pick and the junction keeps the pick.
  - `Roam_IsNeverOffRoute`: `OnRoute` false, `RejoinRoadName` null, `JunctionView.For(...).Status` null.
  - `Roam_UTurnAllowedWhereGraphAllows`.
  - `RouteRide_CardsAreDisplayOnly`: the route constructor with a ranking has cards in `Prompt`, but
    `Choose(c, "id")` leaves `Goal` null and the default way unchanged.
- [ ] **Step 2:** Run `dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~NetworkCursor"`. Expected: the
  new tests FAIL and the old ones PASS.
- [ ] **Step 3: Implement.**
  - **Roam has an empty `_route`.** Guard every `_route[...]` behind `_st.OnRoute || !Roaming`, and keep the
    `State.OnRoute` path for route rides untouched.
  - **`Pick` order:** the rider's pick → `RouteWay` (route rides only) → `_ranking.Toward(ways, Goal.Id)` (roam with a
    goal) → straightest.
  - **`Prompt`** fills `Cards` from `_ranking.Cards(ways)`.
  - **Arrival is checked in `Advance`**, after `Move`, against `Position`.
  - **`JunctionView.For`** passes the cards through; `Accepts` is unchanged.
- [ ] **Step 4:** Run all `NetworkCursor*` and `JunctionView*` tests. Expected: PASS.
- [ ] **Step 5:** Commit with `feat(world): goal-driven roam mode for the network cursor`.

### Task 4: RideSession roam constructor

**Files:**
- Modify: `src/OpenBike.Core/Session/RideSession.cs`
- Modify: `src/OpenBike.Core/Session/RideSnapshot.cs`
- Create: `src/OpenBike.Core/Session/RoamStart.cs`
- Test: `tests/OpenBike.Core.Tests/Session/RideSessionRoamTests.cs` (the `RideSessionNetworkTests` fixtures:
  `FakeTimeProvider`, `SimulatedBike`, `RideUntil`)

**Interfaces:**
- Consumes: the roam constructor of `NetworkCursor`, `DestinationRanking`, `Destination`.
- Produces:
  - `public sealed record RoamStart(RoadGraph Graph, DestinationRanking Ranking, Destination From)` and
    `public static (GraphEdge Edge, int Dir, double S) RoamStart.Place(RoadGraph g, DestinationRanking r, Destination from)`:
    the anchor's edge and offset, with dir 1, or -1 when the edge's `To` is a dead end.
  - `public RideSession(IBikeConnector bike, IHeartRateConnector? hr, RoamStart roam, Profile profile, PhysicsConstants pc,
    string ridesDir, TimeProvider time, bool simulated = false)`.
  - `public sealed record RoamState(string FromName, string? GoalName, double? GoalDistanceM, string? ArrivedName)` and
    `RideSnapshot.Roam` (`RoamState? Roam = null`, a new trailing optional parameter).
  - The recorder gets route id `"roam"` and length `0`.
  - The snapshot's `RouteName` is `$"Roam from {From.Name}"`, with `Lap` 1 and `LapFraction` 0.

- [ ] **Step 1: Write the failing tests.**
  - `Roam_RidesFromTheDestination`: the first snapshot's `Position` is within 1 m of the anchor.
  - `Roam_GoalAndArrival_InSnapshot`: `SetGoal` via `Cursor`, ride until `Roam.ArrivedName` is non-null; `GoalName` is
    null after.
  - `Roam_SavedRide_HasNoLaps_AndRouteRoam`: `Finish()` gives a sidecar with `RouteId` "roam", empty `Laps`, and a FIT
    file that `FitRecordReader` reads back with the ride's distance within 1 m.
  - `Roam_RideIsNeverAGhost`: after saving a roam ride into `_dir`,
    `GhostIndex.Build(_dir, "square", 1, 4000).Best(1)` is null.
- [ ] **Step 2:** Run `dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~RideSessionRoamTests"`.
  Expected: FAIL.
- [ ] **Step 3: Implement.**
  - **Constructors:** make `_track` nullable. The roam constructor and the route constructor chain to one private
    constructor.
  - **Roam branches:**
    - `Pos()` is `Cursor.Position` and `Grade()` is `AheadProfile(10)`; these are the existing off-route branches, reached
      because `Cursor.OnRoute` is always false.
    - `_lastH` is the start sample's H.
    - Laps, ghosts and bots are skipped (all null).
    - `Move` only does `_distance += ds; Cursor.Advance(ds);`.
  - **Route-only members:** each one that reads `_track` (`Tick`'s laps block, `RaceLap`) is guarded with `_track is
    null`.
- [ ] **Step 4:** Run `dotnet test`. Expected: all PASS, the existing session tests included.
- [ ] **Step 5:** Commit with `feat(core): roam ride session without laps or ghosts`.

### Task 5: the Roam ride type on the start screen and in RideScene

**Files:**
- Modify: `src/OpenBike.Core/Session/AppSettings.cs` (`string? RoamFromId = null`)
- Modify: `game/scripts/Main.cs` (the ride-type row, the NEXT RIDE card, `StartRide`, the summary, `ExportGpx`)
- Modify: `game/scripts/RideScene.cs` (`public RoamStart? Roam` set before `AddChild`; `_Ready` and `StartRide` roam
  paths; the `--roam <id>` dev flag)
- Modify: `game/scripts/App.cs` (`App.I.Destinations` / `App.I.Ranking`, built once off the main thread with the world, as
  `RouteMapModel` is in `RoutePicker`)
- Test: `tests/OpenBike.Core.Tests/Session/AppSettingsTests.cs` (round-trips `RoamFromId`)

**Interfaces:**
- Consumes: Task 4's `RoamStart`, Task 6's `Hud.InitRoam(NetworkCursor cursor, MapOverview overview)`.
- Produces: the `--roam <destination-id>` dev flag. With `--ride <s>` it rides the simulated bike from that destination,
  prints `[roam] from <id> goal <id|-> arrived <id|->` each time a goal changes, and works with `--hud-shot`.

- [ ] **Step 1:** Write the failing test `AppSettings_RoundTripsRoamFromId`. Run it (FAIL), add the field, run it (PASS).
- [ ] **Step 2: Main.cs.**
  - Add a fourth ride-type button, "Roam", after "Race". It selects roam and clears any workout and race.
  - In roam, the NEXT RIDE card shows "ROAM FROM" and an `OptionButton` of `App.I.Ranking.Reachable` sorted by name,
    saving `RoamFromId`. `_routeKind` reads "ROAM", and the ETA, Change route and Export GPX controls are hidden.
  - `StartRide` sets `rs.Roam` before `AddChild` and calls `rs.StartRoam(bike, hr, profile)`.
  - The summary has no lap table; its title is "Roam from <name>".
- [ ] **Step 3: RideScene.**
  - With `Roam` set, `_Ready` loads chunks around `RoamStart.Place(...)`. The gantry and crowd are skipped (`arch` null),
    and `home` is the start point.
  - `StartRoam` builds `new RideSession(bike, hr, Roam, ...)`, then `_hud.InitRoam(...)` and `_hud.InitNetwork(cursor)`.
  - Grep every `_track` use in `RideScene.cs` (lines 101, 350, 381, 426-443, 466, 522, 540 and 663 at the time of
    writing). Gate each one: in roam, `_track` is null and the road's surface comes from `Roam.Graph.Edges[...]`.
- [ ] **Step 4:** Run `& $env:GODOT --path game -- --roam trafalgar-square --ride 90 --sim --rides-dir
  $env:TEMP/ob-roam --settings-path $env:TEMP/ob-roam/settings.json --hud-shot $env:TEMP/ob-roam/hud.png`. Expected: a
  `[roam]` line, a saved ride under `$env:TEMP/ob-roam` with `"routeId":"roam"`, and a HUD shot with no lap bar.
- [ ] **Step 5:** Run `dotnet build OpenBike.sln` and `dotnet test`. Expected: PASS.
- [ ] **Step 6:** Commit with `feat(game): roam ride type from a chosen destination`.

### Task 6: the roam HUD

**Files:**
- Modify: `game/scripts/hud/Hud.cs` (`InitRoam`, the roam branch of the per-frame update)
- Modify: `game/scripts/hud/MiniMap.cs` (`InitRoam(MapOverview overview)`: the network and the rider, no route line)

**Interfaces:**
- Consumes: `RideSnapshot.Roam` (Task 4).
- Produces: `public void InitRoam(NetworkCursor cursor, MapOverview overview)` on `Hud`.

- [ ] **Step 1: Implement `InitRoam`.**
  - Hide `_lapBar`, the lap chip, the lap timer, distance to go and `_elevPanel`. Distance, time, power, HR, cadence,
    speed and grade stay.
  - The route-name label shows the goal as "→ <GoalName> · <km to 1 dp> km", or "Roam from <FromName>" with no goal.
  - On `ArrivedName`, toast "Arrived: <name>" with `banner_pop`.
- [ ] **Step 2: Check.**
  - Task 5's `--hud-shot`, with a goal set by `--hud-turn Right` at the first junction: the shot shows the goal line, and
    no lap bar or elevation strip.
  - The existing `--hud-shot` on a route ride is unchanged (compare with a shot from before the change).
- [ ] **Step 3:** Commit with `feat(game): roam HUD with goal distance and arrival`.

### Task 7: text-only destination cards in the junction prompt

**Files:**
- Modify: `game/scripts/hud/JunctionPrompt.cs`
- Modify: `game/scripts/RideScene.cs` (pass `App.I.Ranking` to the route cursor; `RideSession`'s route constructor takes
  `DestinationRanking? ranking = null` and hands it on)

**Interfaces:**
- Consumes: `JunctionOption.Cards` (Task 3), `NetworkCursor.Choose(c, destinationId)`.
- Produces: `internal Button CardFor(TurnChoice c, int i)` (dev checks tap it).

- [ ] **Step 1: Implement.**
  - **Layout:** each way's column is a `VBoxContainer`: up to two card buttons (destination name, Heavy 16, with
    "2.4 km" beneath at Hud 14), then the existing arrow and road button. All 4×2 card buttons are made once in the
    constructor and only updated, keeping the class's no-churn rule.
  - **Styles:**
    - Card: `Hud.Card()` style on navy `1a3354`, 12 px corners, minimum 150×64.
    - The goal's card: filled `Ui.Orange`.
    - Route rides: cards dimmed 0.85 and not clickable.
  - **Input:**
    - Roam: a tap on card i calls `_cursor.Choose(c, card.Destination.Id)`. The arrow keys pick the way and its first
      card (Task 3's default).
    - Route rides: cards are display only.
  - **Image slot:** a `TextureRect` 150×84 above each card's name, hidden while the cameo is null (Task 10 fills it).
- [ ] **Step 2: Check.**
  - `& $env:GODOT --path game -- --roam hyde-park-corner --ride 60 --sim --junction-check --rides-dir
    $env:TEMP/ob-jc --settings-path $env:TEMP/ob-jc/settings.json`. Expected: the junction check taps `CardFor(...)` and
    prints the goal set, and exits 0.
  - A `--hud-shot` at a junction shows the cards above the arrows and the countdown bar below.
- [ ] **Step 3:** Run `dotnet build OpenBike.sln`. Expected: PASS.
- [ ] **Step 4:** Commit with `feat(game): destination cards above the junction arrows`.

---

## Part 2: cameo cards (`feat/w6-cameos`)

### Task 8: the `--cameo-shot` dev flag

**Files:**
- Modify: `game/scripts/RideScene.cs` (header comment, the flag)
- Create: `tools/cameos/views.json` (optional per-destination camera overrides:
  `{"<id>":{"e","n","h","yaw_deg","pitch_deg","fov_deg"}}`)

**Interfaces:**
- Consumes: `destinations.json` (Task 1).
- Produces: `--cameo-shot <dir> [--cameo-only <id>] [--cameo-views <views.json>]`. It writes `<dir>/<id>.png` at
  1024×1024, plus `<dir>/cameo-shot.json` = `{"<id>":"<sha256 of the png>"}`. It refuses a `<dir>` that isn't under the
  temp folder.

- [ ] **Step 1: Implement.**
  - **Default view:** for each destination, the camera stands on the road 70 m from the anchor, back along the anchor's
    edge in the direction of the longer side, 18 m up, looking at the destination's site at 15 m above the ground. The
    FOV is 50°.
  - **Overrides** from `--cameo-views` replace the default view.
  - **Each shot:** wait for `ChunkStreamer` to finish loading around the camera, plus 2 s; hide the HUD; set golden-hour
    light (`TimeOfDay = GoldenHour`); save.
- [ ] **Step 2:** Run `& $env:GODOT --path game -- --cameo-shot $env:TEMP/ob-cameo --cameo-only trafalgar-square`.
  Expected: `trafalgar-square.png` (1024×1024) and `cameo-shot.json` with its hash.
- [ ] **Step 3:** Commit with `feat(game): render destination cameo shots`.

### Task 9: the paint pipeline (`tools/cameos/paint.py`)

**Files:**
- Create: `tools/cameos/paint.py`, `tools/cameos/style.toml`, `tools/cameos/requirements.txt` (Pillow, pinned to the
  release current at install, on top of `tools/worldbuild/requirements.txt`, as `tools/sfx/requirements.txt` does),
  `tools/cameos/README.md`
- Create: `content/cameos/SOURCES.md`
- Test: `tools/cameos/tests/test_paint.py` (HTTP mocked, as `tools/sfx/tests`)

**Interfaces:**
- Consumes: the `--cameo-shot` output (Task 8).
- Produces:
  - **CLI:** `python tools/cameos/paint.py <shot-dir> [--provider gemini|openai] [--only <id>] [--sheet]`. It writes
    `build/cameos/raw/<id>.png` (gitignored), `game/assets/cameos/<id>.webp`, and with `--sheet`
    `build/cameos/sheet.png`. It appends one row per card to `content/cameos/SOURCES.md`.
  - **`style.toml`:** `prompt` (one painted style for all cards, written to fit the art bible: flat-shaded, warm light,
    crisp rooflines, no text, no people's faces, no logos); `[gemini] model`, `[openai] model`, `size = 512`,
    `max_bytes = 100000`.
  - **Models:** as named in the providers' docs on 2026-12-14 (Context7): Gemini image models through
    `POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`, with the PNG as `inline_data`
    and `generationConfig.responseModalities=["IMAGE"]`; OpenAI through `POST https://api.openai.com/v1/images/edits`,
    multipart `model`, `image`, `prompt`, reading `data[0].b64_json`. Use `requests`; no new SDKs. The default model ids
    go in `style.toml`, re-checked at run time against the providers' model lists.

- [ ] **Step 1: Write the failing tests.**
  - `test_key_never_printed`: run with a fake key, then assert it is absent from `capsys`, the log and SOURCES.md.
  - `test_refuses_unhashed_input`: a PNG not listed in `cameo-shot.json`, or listed with a wrong hash, gives a non-zero
    exit naming the file.
  - `test_webp_under_limit`: a mocked 1024 px response becomes a WebP ≤ 100,000 bytes at 512 px. Quality steps down from
    85 by 5 until it fits; it exits non-zero if it is still too big at 40.
  - `test_sources_row_appended`: the row has the id, provider, model, ISO date and a short prompt hash. The full prompt
    stays in `style.toml`.
  - `test_key_loading_order`: the environment beats the primary checkout's `.env`; the worktree layout `.git/wt/<x>` is
    found, as `london_live.api_key` finds it.
- [ ] **Step 2:** Run `& $py -m pytest tools/cameos/tests -q`. Expected: FAIL.
- [ ] **Step 3:** Implement `paint.py`. Factor key loading into `api_key(name, root)`, mirroring `london_live.api_key`
  for any variable name. Never echo request headers or URLs that carry the key.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit with `feat(assets): paint destination cameos from our own renders`.

### Task 10: cards show their cameos

**Files:**
- Modify: `game/scripts/hud/JunctionPrompt.cs` (load and cache textures by id)
- Modify: `game/assets/manifest/destinations.json` (set `cameo` for each card made)
- Add: `game/assets/cameos/*.webp` (after `& $env:GODOT --headless --path game --import`)

- [ ] **Step 1:** Generate and review.
  - Run Task 8 for all destinations, then `paint.py --sheet`.
  - An agent reviews `build/cameos/sheet.png` against the art bible.
  - Failures are regenerated once; a second failure ships the plain render through the same WebP step, as the spec
    allows.
  - Add the cards to the owner's final-test list.
- [ ] **Step 2: Implement.**
  - When `Cameo` is non-null and `ResourceLoader.Exists(cameo)`, the card's `TextureRect` shows it, loaded once per id
    into a static cache.
  - Otherwise the slot stays hidden: a text-only card (Review focus 5).
- [ ] **Step 3: Check.**
  - `dotnet test --filter "FullyQualifiedName~DestinationsTests"`: the shipped cameos exist and are under 100 KB.
  - A `--hud-shot` at a junction shows the images.
- [ ] **Step 4:** Commit with `feat(game): show cameo images on junction cards`.

---

## Self-review notes

- **Spec coverage:** destinations (T1), ranking within 15% and the top 1-2 (T2), the goal and arrival (T3), no laps,
  ghosts or bots and saved rides and FIT (T4), the start picker (T5), the roam HUD (T6), cards with route rides display
  only and races locked (T3 and T7), the `--cameo-shot` flag (T8), img2img with keys and the WebP limit and SOURCES (T9),
  the person's review (T10).
- **Deviation:** the spec's "cached per world-data hash" is dropped as YAGNI at 237 edges (ponytail comment in T2).
