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

// Roam rides on the NetworkCursorRoamTests fixture: "near" on A>B 900 m along, "lane" on East Lane, "east-end" at E.
public class RideSessionRoamTests : IDisposable {
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-sessr-" + Guid.NewGuid().ToString("N"));
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  readonly FakeTimeProvider _t = new(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
  static readonly RoadGraph G = RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), NetworkCursorTests.Routes));
  static Destination D(string id, double e, double n, int imp) => new(id, id, e, n, imp, null);
  static readonly DestinationRanking R = new(G, [D("near", 900, 20, 1), D("lane", 250, 480, 2), D("east-end", 2000, -20, 3)]);
  static Destination Dest(string id) => R.Reachable.Single(d => d.Id == id);
  static readonly JsonSerializerOptions Camel = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

  SimulatedBike Bike() { var b = new SimulatedBike(_t); b.SimulateLink(LinkState.Connected); return b; }
  RideSession Roam(SimulatedBike b, string from) => new(b, null, new RoamStart(G, R, Dest(from)), new Profile(), new PhysicsConstants(), _dir, _t);

  RideSnapshot RideUntil(SimulatedBike b, RideSession s, Func<RideSnapshot, bool> done) {
    b.Watts = 500;
    for (int n = 0; ; n++) {
      Assert.True(n < 50_000, "the ride never got there");
      _t.Advance(TimeSpan.FromMilliseconds(100)); b.Emit();
      var r = s.Tick(0.1);
      if (done(r)) return r;
    }
  }

  [Fact] public void Roam_RidesFromTheDestination() {
    foreach (var from in new[] { "near", "lane", "east-end" }) { // east-end sits on a dead end: ridden back from it
      var b = Bike(); using var s = Roam(b, from);
      var r = s.Tick(0.1); var a = R.AnchorOf(from);
      Assert.InRange(Math.Sqrt(Math.Pow(r.Position.E - a.E, 2) + Math.Pow(r.Position.N - a.N, 2)), 0, 1);
      Assert.Equal($"Roam from {from}", r.RouteName); Assert.Equal((1, 0.0), (r.Lap, r.LapFraction));
      Assert.Equal(new RoamState(from, null, null, null), r.Roam);
    }
  }

  [Fact] public void Roam_GoalAndArrival_InSnapshot() {
    var b = Bike(); using var s = Roam(b, "near");
    s.Cursor.SetGoal(Dest("east-end"));
    var first = s.Tick(0.1);
    Assert.Equal(("east-end", true), (first.Roam!.GoalName, first.Roam.GoalDistanceM > 0));
    var arrived = RideUntil(b, s, r => r.Roam!.ArrivedName is not null);
    Assert.Equal("east-end", arrived.Roam!.ArrivedName);
    Assert.Null(arrived.Roam.GoalName); Assert.Null(arrived.Roam.GoalDistanceM);
    Assert.Null(s.Tick(0.1).Roam!.ArrivedName); // one frame only
  }

  [Fact] public void Roam_SavedRide_HasNoLaps_AndRouteRoam() {
    var b = Bike(); using var s = Roam(b, "near");
    var last = RideUntil(b, s, r => r.DistanceM >= 300);
    var fin = s.Finish();
    var side = JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(fin.SidecarPath), Camel)!;
    Assert.Equal("roam", side.RouteId); Assert.Empty(side.Laps);
    using var fit = File.OpenRead(fin.FitPath);
    Assert.InRange(fin.DistanceM, 1, last.DistanceM); // the FIT's last record is the last whole second
    Assert.InRange(Math.Abs(fin.DistanceM - FitRecordReader.ReadDistance(fit).Last().DistanceM), 0, 1);
  }

  [Fact] public void Roam_RideIsNeverAGhost() {
    var b = Bike(); using var s = Roam(b, "near");
    RideUntil(b, s, r => r.DistanceM > 4100);
    s.Finish(); // longer than the 4000 m lap asked for: only the route id keeps it out
    Assert.Null(GhostIndex.Build(_dir, "square", 1, 4000).Best(1));
  }
}
