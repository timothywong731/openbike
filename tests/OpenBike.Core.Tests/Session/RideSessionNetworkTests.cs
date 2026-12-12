using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Physics;
using OpenBike.Core.Rides;
using OpenBike.Core.Session;
using OpenBike.Core.Tests.World;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.Session;

public class RideSessionNetworkTests : IDisposable {
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-sessn-" + Guid.NewGuid().ToString("N"));
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  readonly FakeTimeProvider _t = new(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
  SimulatedBike Bike() { var b = new SimulatedBike(_t); b.SimulateLink(LinkState.Connected); return b; }

  // The Task 2 test network (NetworkCursorTests.Graph) with two 4000 m routes round the same loop: "square" starts at A (not a
  // junction), "fromB" at the junction B, so a rider can leave the route right on its lap line; and "loopE", Loop Rd from the junction E.
  const string Routes = """
    [{"id":"square","name":"Square","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cd","dir":1},{"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}]},
     {"id":"fromB","name":"From B","segments":[{"edge":"bc","dir":1},{"edge":"cd","dir":1},{"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1},{"edge":"ab","dir":1}]},
     {"id":"loopE","name":"Loop E","segments":[{"edge":"loop","dir":1}]}]
    """;
  static readonly double LoopM = 800 + 400 * Math.Sqrt(2); // Loop Rd: E > (2400,0) > (2400,400) > E
  static RouteTrack Net(string route, string? graph = null) =>
    RouteTrack.Build(WorldData.Parse(WorldFixture.Json()).WithNetwork(graph ?? NetworkCursorTests.Graph(), Routes), route);
  static readonly JsonSerializerOptions Camel = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
  static RideSidecar Side(string path) => JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(path), Camel)!;

  /// <summary>Rides 0.1 s frames at 500 W until <paramref name="done"/>; every snapshot also goes to <paramref name="each"/>.</summary>
  RideSnapshot RideUntil(SimulatedBike b, RideSession s, Func<RideSnapshot, bool> done, Action<RideSnapshot>? each = null) {
    b.Watts = 500;
    for (int n = 0; ; n++) {
      Assert.True(n < 50_000, "the ride never got there");
      _t.Advance(TimeSpan.FromMilliseconds(100)); b.Emit();
      var r = s.Tick(0.1); each?.Invoke(r);
      if (done(r)) return r;
    }
  }

  [Fact] public void RouteSpans_RecordedOnLeaveAndRejoin() {
    var b = Bike(); using var s = new RideSession(b, null, Net("square"), new Profile(), new PhysicsConstants(), _dir, _t);
    RideUntil(b, s, r => r.RouteProgressM >= 850); // the junction B is within 200 m
    s.Cursor.Choose(TurnChoice.Straight);          // East Rd: off the route
    var off = RideUntil(b, s, _ => !s.Cursor.OnRoute);
    Assert.Equal(1000, off.RouteProgressM, 9);     // frozen at B, where the rider left
    Assert.Equal(("be", 1), (off.Position.RoadId, off.Position.Dir)); // off the route the cursor places the rider
    // No input: straight on at E round Loop Rd, back along East Rd, and at B the default rejoins the route (ruling R5).
    RideUntil(b, s, _ => s.Cursor.OnRoute, r => { if (!s.Cursor.OnRoute) Assert.Equal(1000, r.RouteProgressM, 9); });
    var end = RideUntil(b, s, r => r.RouteProgressM >= 1500);
    var crash = Directory.CreateDirectory(Path.Combine(_dir, "crash")).FullName;
    var partial = Directory.GetFiles(_dir, "*.partial.csv").Single();
    using (var src = new FileStream(partial, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
    using (var dst = File.Create(Path.Combine(crash, Path.GetFileName(partial)))) src.CopyTo(dst);
    var side = Side(s.Finish().SidecarPath); s.Dispose();

    // Exactly where the rider left and rejoined, not at the recorded seconds either side: ride distance is progress up to B, then
    // the detour (B > E, Loop Rd, E > B) brings the rider back to progress 1000.
    var spans = side.RouteSpans!;
    Assert.Equal(2, spans.Count);
    Assert.Equal((0.0, 0.0), (spans[0].RideStartM, spans[0].RouteStartM));
    Assert.Equal(1000, spans[0].RideEndM, 6);
    Assert.Equal(2000 + LoopM + 1000, spans[1].RideStartM, 6); Assert.Equal(1000, spans[1].RouteStartM, 6);
    Assert.InRange(spans[1].RideEndM, end.DistanceM - 20, end.DistanceM); // the last recorded second
    Assert.Equal(new[] { ("ab", 1), ("be", 1), ("loop", 1), ("be", -1), ("bc", 1) }, side.Path.Select(p => (p.RoadId, p.Dir))); // the path taken
    Assert.Empty(side.Laps);
    Assert.Equal(spans, Side(RideRecorder.RecoverPartials(crash).Single().SidecarPath).RouteSpans!); // a crash keeps them
  }

  // Review focus 1, on route "fromB" (lap line at the junction B). In lap 1 the rider turns up the North Spur at C, turns round at its
  // dead end and rejoins at C: a mid-lap detour, so lap 1 still counts, with the time off route in it. At the end of lap 1 they leave
  // at B, right on the line, ride Loop Rd twice and rejoin at B: lap 2 starts when they set off from the line again. Laps count route
  // progress only, and the saved ride's lap times are the ones the HUD showed.
  [Fact] public void RouteSpans_GhostIndexIgnoresOffRoute() {
    var track = Net("fromB");
    var lg = new LapGhosts(GhostReplay.PersonalBest, track.LengthM, GhostIndex.Build(_dir, "fromB", 1, track.LengthM));
    var b = Bike(); using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t, lapGhosts: lg);
    var hud = new List<LapEvent>();
    void Lap(RideSnapshot r) { if (r.LapCompleted is { } e) hud.Add(e); }
    void OffAtLine(RideSnapshot r) { Lap(r); if (!s.Cursor.OnRoute) Assert.Equal(0, r.LapElapsedS); } // lap 2 hasn't started
    RideUntil(b, s, r => r.RouteProgressM >= 850, Lap); s.Cursor.Choose(TurnChoice.Straight); // up the North Spur at C
    RideUntil(b, s, _ => !s.Cursor.OnRoute, Lap);
    RideUntil(b, s, _ => s.Cursor.OnRoute, Lap);                                            // round at G, back on at C
    RideUntil(b, s, r => r.RouteProgressM >= 3850, Lap); s.Cursor.Choose(TurnChoice.Straight); // East Rd at B, on the line
    var off = RideUntil(b, s, _ => !s.Cursor.OnRoute, OffAtLine);
    Assert.Equal(4000, off.RouteProgressM); Assert.Equal(2, off.Lap);
    Assert.Single(hud);
    RideUntil(b, s, _ => s.Cursor.EdgeId == "loop" && s.Cursor.Prompt is not null, OffAtLine);
    s.Cursor.Choose(TurnChoice.Left);                                                        // round Loop Rd again
    RideUntil(b, s, _ => s.Cursor.OnRoute, OffAtLine);
    RideUntil(b, s, r => r.RouteProgressM >= 8100, Lap);
    s.Finish(); s.Dispose();

    Assert.Equal(2, hud.Count);
    Assert.True(hud[0].TimeS > hud[1].TimeS * 1.15); // lap 1 holds its 1 km detour, lap 2 none of the 4.7 km one
    var ix = GhostIndex.Build(_dir, "fromB", 1, track.LengthM);
    Assert.Empty(ix.Errors);
    var laps = ix.Efforts(1).OrderBy(e => e.FirstLap).ToList();
    Assert.Equal(2, laps.Count); // 13.8 km ridden: two laps of route progress
    for (int i = 0; i < 2; i++) Assert.Equal(hud[i].TimeS, laps[i].TimeS, 0.2);
  }

  /// <summary>Rides "loopE" for <paramref name="laps"/> laps and leaves it at E, right on the lap line, onto East Rd: the first
  /// snapshot off the route and the HUD's lap events.</summary>
  (RideSnapshot Off, List<LapEvent> Hud) LeaveOnTheLine(RouteTrack track, int laps) {
    var b = Bike(); var hud = new List<LapEvent>();
    using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t,
      lapGhosts: new LapGhosts(GhostReplay.Off, track.LengthM, GhostIndex.Empty()));
    void Lap(RideSnapshot r) { if (r.LapCompleted is { } e) hud.Add(e); }
    RideUntil(b, s, r => r.RouteProgressM >= laps * track.LengthM - 150, Lap);
    s.Cursor.Choose(s.Cursor.Prompt!.Options.Single(o => !o.IsRoute).Choice);
    return (RideUntil(b, s, _ => !s.Cursor.OnRoute, Lap), hud);
  }

  // Loop Rd's last point 0.36 m short of E (the graph accepts 0.5 m): the ends are snapped onto the nodes, so the route's track (edges
  // joined at their points) and the cursor (edge lengths, node to node) agree on the lap, and leaving at the lap line ends it.
  [Fact] public void SnappedEnds_LeaveOnTheLineEndsTheLap() {
    var graph = NetworkCursorTests.Graph().Replace("""{"e":2400,"n":400,"h":20,"lat":51.5,"lon":-0.15},{"e":2000,"n":0,""",
      """{"e":2400,"n":400,"h":20,"lat":51.5,"lon":-0.15},{"e":2000.3,"n":0.2,""");
    Assert.NotEqual(NetworkCursorTests.Graph(), graph);
    var track = Net("loopE", graph);
    Assert.Equal(track.Plan.LengthM, track.LengthM, 1e-6);
    var (off, hud) = LeaveOnTheLine(track, 1);
    Assert.Equal(track.LengthM, off.RouteProgressM);
    Assert.Equal(1, Assert.Single(hud).Lap);
  }

  // After 7 laps of Loop Rd, 7 x L / L rounds just below 7 in doubles. Waiting on the line, the HUD shows lap 8 just begun, not lap 7 full.
  [Fact] public void WaitingOnTheLine_ShowsTheNextLap() {
    var track = Net("loopE");
    Assert.True((int)(7 * track.LengthM / track.LengthM) < 7); // the case this pins
    var (off, hud) = LeaveOnTheLine(track, 7);
    Assert.Equal(7 * track.LengthM, off.RouteProgressM);
    Assert.Equal(7, hud.Count);
    Assert.Equal((8, 0.0), (off.Lap, off.LapFraction));
  }

  // The U-turn tile / Down key mid-road: the rider turns round where they are, route progress waits there while the ride distance
  // counts on, and when they turn back and pass that point the route picks up again. The saved ride's spans are exact.
  [Fact] public void UTurn_ProgressWaitsUntilBackAtTheTurningPoint() {
    var b = Bike(); using var s = new RideSession(b, null, Net("square"), new Profile(), new PhysicsConstants(), _dir, _t);
    var at = RideUntil(b, s, r => r.RouteProgressM >= 300);
    Assert.True(s.UTurn());
    Assert.False(s.Cursor.OnRoute);
    var back = RideUntil(b, s, r => r.DistanceM >= at.DistanceM + 100, r => Assert.Equal(at.RouteProgressM, r.RouteProgressM, 9));
    Assert.Equal(at.Position.E - 100, back.Position.E, 0.5); // back west along the road it came in on
    Assert.True(s.UTurn());                                   // and round again: off the route until the turning point
    var on = RideUntil(b, s, _ => s.Cursor.OnRoute, r => { if (!s.Cursor.OnRoute) Assert.Equal(at.RouteProgressM, r.RouteProgressM, 9); });
    Assert.InRange(on.RouteProgressM - at.RouteProgressM, 0, 3);           // one frame past it
    Assert.Equal(on.Position.E, on.RouteProgressM, 6);                       // where the route's track puts that progress
    var end = RideUntil(b, s, r => r.RouteProgressM >= 1200);
    var side = Side(s.Finish().SidecarPath); s.Dispose();
    var spans = side.RouteSpans!;
    Assert.Equal(2, spans.Count);
    Assert.Equal(at.DistanceM, spans[0].RideEndM, 6);
    var turnedBackM = on.DistanceM - (on.RouteProgressM - at.RouteProgressM); // ride distance at the turning point, the second time
    Assert.Equal(turnedBackM, spans[1].RideStartM, 6); Assert.Equal(at.RouteProgressM, spans[1].RouteStartM, 6);
    Assert.InRange(spans[1].RideEndM, end.DistanceM - 20, end.DistanceM);
  }

  [Fact] public void UTurn_RefusedInARace() {
    var track = Net("square");
    var race = new GhostRace(1, track.LengthM, new GhostCurve([0, 400], [0, 4000]), GhostIndex.Build(_dir, "square", 1, track.LengthM), "RIVAL");
    var b = Bike(); using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    var at = RideUntil(b, s, r => r.RouteProgressM >= 300);
    Assert.False(s.UTurn());
    Assert.True(s.Cursor.OnRoute);
    var on = RideUntil(b, s, r => r.DistanceM >= at.DistanceM + 50);
    Assert.Equal(on.DistanceM, on.RouteProgressM, 9); // still riding the route: progress is the ride distance
  }

  [Fact] public void Race_OnNetworkRoute_ProgressDriven() {
    var track = Net("square");
    var race = new GhostRace(1, track.LengthM, new GhostCurve([0, 400], [0, 4000]), GhostIndex.Build(_dir, "square", 1, track.LengthM), "RIVAL");
    var b = Bike(); using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    RideUntil(b, s, r => r.RouteProgressM >= 850);
    s.Cursor.Choose(TurnChoice.Straight); // a race locks the turns: the press is ignored
    Assert.True(s.Cursor.Prompt!.Locked);
    var edges = new List<string>();
    var fin = RideUntil(b, s, r => r.Race!.Phase == RacePhase.Finished, r => {
      Assert.True(s.Cursor.OnRoute);
      Assert.Equal(r.DistanceM, r.RouteProgressM); // never off the route: progress is the ride distance
      Assert.Equal(track.Sample(r.RouteProgressM).RoadId, r.Position.RoadId);
      if (r.Ghosts is [var g]) Assert.Equal(r.Race!.GhostDistanceM, g.DistanceM);
      if (edges.LastOrDefault() != r.Position.RoadId) edges.Add(r.Position.RoadId);
    });
    Assert.Equal(new[] { "ab", "bc", "cd", "dj1", "j1j2", "j2a" }, edges.Take(6));
    RideUntil(b, s, r => r.DistanceM > fin.DistanceM + 40); // a recorded sample past the line
    s.Finish(); s.Dispose();
    var best = GhostIndex.Build(_dir, "square", 1, track.LengthM).Best(1);
    Assert.NotNull(best); Assert.Equal(fin.Race!.Result!.TimeS, best!.TimeS, 0.2);
  }

  // Pinned on the M1–M4 session (commit 14d1ddb) before the network refactor: every snapshot of a free ride with lap ghosts and of a
  // 2-lap race on the single loop, then the saved FIT (bytes) and the sidecar's laps and path. Any change in distance, laps, grade,
  // position or the race / lap clocks changes the hash. After a deliberate change, run this test and paste the hash its failure prints.
  [Fact] public void LegacyLoop_SessionUnchanged() {
    var sb = new StringBuilder();
    void D(double v) => sb.Append(v.ToString("R", CultureInfo.InvariantCulture)).Append(',');
    void Ride(Func<double, GhostIndex, (GhostRace?, LapGhosts?)> make, int ticks) {
      var dir = Path.Combine(_dir, sb.Length.ToString(CultureInfo.InvariantCulture));
      var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
      var (race, lg) = make(track.LengthM, GhostIndex.Build(dir, "r", 1, track.LengthM));
      var b = Bike();
      using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), dir, _t, race: race, lapGhosts: lg);
      for (int i = 0; i < ticks; i++) {
        b.Watts = i < 30 ? 0 : 120 + i * 7 % 230; // stand at the line, then a varying effort
        var dt = i % 97 == 96 ? 0.1 : 0.05;        // now and then a capped hitch: the wall clock moves 0.5 s
        _t.Advance(TimeSpan.FromMilliseconds(dt == 0.1 ? 500 : 50)); b.Emit();
        var r = s.Tick(dt);
        sb.Append(r.PowerW).Append(','); D(r.SpeedKmh); D(r.DistanceM); D(r.Elapsed.TotalSeconds); D(r.ClimbedM); D(r.GradePct);
        sb.Append(r.Lap).Append(','); D(r.LapFraction);
        var p = r.Position; D(p.E); D(p.N); D(p.H); D(p.HeadingRad); sb.Append(p.RoadId).Append(','); D(p.RoadOffsetM); sb.Append(p.Dir).Append(',');
        if (r.Race is { } rs) { sb.Append(rs.Phase).Append(rs.Lap).Append(','); D(rs.ElapsedS); D(rs.GapS ?? -1); D(rs.GhostDistanceM ?? -1); D(rs.Result?.TimeS ?? -1); }
        foreach (var g in r.Ghosts ?? []) { sb.Append(g.Label).Append(','); D(g.DistanceM); D(g.GapS ?? -1); }
        if (r.LapCompleted is { } e) { sb.Append(e.Lap).Append(','); D(e.TimeS); D(e.DeltaVsPbS ?? -1); sb.Append(e.Rank).Append(','); }
        D(r.LapElapsedS); sb.Append('\n');
      }
      var fin = s.Finish(); s.Dispose();
      sb.Append(Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(fin.FitPath)))).Append('\n');
      var side = Side(fin.SidecarPath);
      foreach (var l in side.Laps) { D(l.StartS); D(l.EndS); }
      foreach (var pe in side.Path) { sb.Append(pe.RoadId).Append(pe.Dir).Append(','); D(pe.TS); }
      sb.Append('\n');
    }
    Ride((len, ix) => (null, new LapGhosts(GhostReplay.Both, len, ix)), 3600);
    Ride((len, ix) => (new GhostRace(2, len, new GhostCurve([0, 100], [0, 800]), ix, "RIVAL"), null), 2400);
    var hash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(sb.ToString())));
    Assert.True(hash == "6E413B15DF2FE5CA82700B2B39CCB8AD9D96DDC440A71F0F863BAB48224981AF", $"the legacy session changed: its hash is now {hash}");
  }
}
