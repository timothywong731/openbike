using OpenBike.Core.Ghosts;

namespace OpenBike.Core.Tests.Ghosts;

public class GhostIndexTests : IDisposable {
  const double L = 1000;
  readonly string _dir = Directory.CreateTempSubdirectory("ghostidx").FullName;
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  void Sidecar(string stem, string route, int dir) => SeedRides.Sidecar(_dir, stem, route, dir);
  void Ride(string stem, int[] lapSecs, string route = "r", int dir = 1) => SeedRides.Laps(_dir, stem, L, lapSecs, route, dir);
  void Raw(string stem, (int T, double D)[] pts) => SeedRides.Raw(_dir, stem, pts);

  [Fact] public void Efforts_FastestFirst_AllWindows() {
    Ride("20260101-100000", [300, 290, 310]); Ride("20260102-100000", [280, 295]);
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    Assert.Equal(new double[] { 280, 290, 295, 300, 310 }, ix.Efforts(1).Select(e => Math.Round(e.TimeS, 3)));
    var b = ix.Best(2)!; Assert.Equal("20260102-100000", b.RideId); Assert.Equal(575, b.TimeS, 3);
  }
  [Fact] public void Filters_RouteAndDirection() {
    Ride("20260101-100000", [300]); Ride("20260102-100000", [200], route: "other"); Ride("20260103-100000", [100], dir: -1);
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    Assert.Single(ix.Efforts(1)); Assert.Equal("20260101-100000", ix.Best(1)!.RideId); Assert.Empty(ix.Errors);
  }
  [Fact] public void MostRecent_IsNewestRidesLastWindow() {
    Ride("20260101-100000", [300, 290, 310]); Ride("20260102-100000", [280, 295]); Ride("20260103-100000", [250]);
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    var m = ix.MostRecent(1)!; Assert.Equal("20260103-100000", m.RideId);
    var m2 = ix.MostRecent(2)!; Assert.Equal("20260102-100000", m2.RideId); Assert.Equal(575, m2.TimeS, 3);
    var m1 = GhostIndex.Build(_dir, "r", 1, L).MostRecent(1)!; Assert.Equal(new DateTime(2026, 1, 3, 10, 0, 0, DateTimeKind.Utc), m1.StartUtc);
  }
  [Fact] public void MostRecent_UsesLastWindow() {
    Ride("20260101-100000", [300, 290, 310]);
    var e = GhostIndex.Build(_dir, "r", 1, L).MostRecent(1)!; Assert.Equal(3, e.FirstLap); Assert.Equal(310, e.TimeS, 3);
  }
  [Fact] public void Rank_CountsStrictlyFaster() {
    Ride("20260101-100000", [300, 290, 310]); Ride("20260102-100000", [280, 295]);
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    Assert.Equal(2, ix.Rank(1, 285)); Assert.Equal(1, ix.Rank(1, 280));
  }
  [Fact] public void Efforts_NoneForUnseenLapCount() {
    Ride("20260101-100000", [300]);
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    Assert.Empty(ix.Efforts(5)); Assert.Null(ix.Best(5)); Assert.Null(ix.MostRecent(5));
  }
  [Fact] public void Build_SkipsBadFiles_CollectsErrors() {
    Ride("20260101-100000", [300]);
    Ride("20260102-100000", [300]);
    var f = Path.Combine(_dir, "20260102-100000.fit"); File.WriteAllBytes(f, File.ReadAllBytes(f)[..20]); // truncated
    File.WriteAllText(Path.Combine(_dir, "20260103-100000.json"), "{ nope");                           // malformed
    Sidecar("20260104-100000", "r", 1);                                                                  // no .fit
    File.WriteAllText(Path.Combine(_dir, "20260105-100000.partial.csv"), "#route=r;length=1000\n");
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    Assert.Single(ix.Efforts(1)); Assert.Equal(3, ix.Errors.Count);
  }
  [Fact] public void Build_MissingDir_IsEmpty() {
    var ix = GhostIndex.Build(Path.Combine(_dir, "nope"), "r", 1, L);
    Assert.Empty(ix.Efforts(1)); Assert.Empty(ix.Errors);
  }
  [Fact] public void Curve_SlicesWindow() {
    Ride("20260102-100000", [280, 295]);
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    var e = ix.Efforts(1).Single(x => x.FirstLap == 2);
    Assert.Equal(295, ix.Curve(e).DurationS, 3);
  }
  [Fact] public void LapEndingJustShortOfLength_StillCounts() {
    Raw("20260101-100000", [(0, 0), (100, L - 0.01), (200, 2 * L - 0.01)]);
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    var e = ix.Efforts(2).Single(); Assert.InRange(e.TimeS, 199.9, 200.1);
    Assert.InRange(ix.Curve(e).DurationS, 199.9, 200.1); Assert.Equal(2, ix.Efforts(1).Count);
  }
  [Fact] public void Window_ExcludesStandingStartDwell() {
    Raw("20260101-100000", [(0, 0), (30, 0), (130, L)]); // 30 s standing at the line, then a 100 s lap
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    var e = ix.Efforts(1)[0]; Assert.Equal(100, e.TimeS, 3); Assert.Equal(e.TimeS, ix.Curve(e).DurationS, 3);
  }
  [Fact] public void Build_TooShortRide_SkippedSilently_CorruptStillReported() {
    Raw("20260101-100000", [(0, 0)]);                                    // one record: a ride ended at once, not an error
    Raw("20260102-100000", [(0, 0), (100, L)]);
    var f = Path.Combine(_dir, "20260102-100000.fit"); File.WriteAllBytes(f, File.ReadAllBytes(f)[..20]); // truncated: still an error
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    Assert.Empty(ix.Efforts(1)); Assert.StartsWith("20260102-100000", Assert.Single(ix.Errors));
  }
  [Fact] public void Build_OnlyRidesOfTheSameMode_RealOrSimulated() {
    SeedRides.Laps(_dir, "20260101-100000", L, [300]);
    SeedRides.Laps(_dir, "20260102-100000", L, [200], simulated: true);
    Assert.Equal("20260101-100000", Assert.Single(GhostIndex.Build(_dir, "r", 1, L).Efforts(1)).RideId);
    Assert.Equal("20260102-100000", Assert.Single(GhostIndex.Build(_dir, "r", 1, L, simulated: true).Efforts(1)).RideId);
  }
  // A sidecar without routeSpans (M1–M4) is one span over the whole ride: every metre was on the loop. Written out, that span
  // gives the same laps; spans that leave a stretch out drop the distance ridden off the route.
  [Fact] public void LegacySidecar_IsOneSpan() {
    Ride("20260101-100000", [300, 290, 310]);
    var path = Path.Combine(_dir, "20260101-100000.json");
    File.WriteAllText(path, """{"routeId":"r","dir":1,"laps":[],"path":[],"recovered":false}"""); // as M1–M4 wrote it
    var legacy = GhostIndex.Build(_dir, "r", 1, L).Efforts(1).Select(e => (e.FirstLap, e.TimeS)).ToList();
    Assert.Equal(new double[] { 290, 300, 310 }, legacy.Select(e => Math.Round(e.TimeS, 3)));
    File.WriteAllText(path, """{"routeId":"r","dir":1,"laps":[],"path":[],"recovered":false,"routeSpans":[{"rideStartM":0,"rideEndM":3000,"routeStartM":0}]}""");
    Assert.Equal(legacy, GhostIndex.Build(_dir, "r", 1, L).Efforts(1).Select(e => (e.FirstLap, e.TimeS)));
    // Off route for the ride's middle 1000 m, from the lap-1 line and back to it: two laps of route progress, the second timed from
    // when the rider set off from the line again (a two-lap window still holds the 290 s off route between them).
    File.WriteAllText(path, """{"routeId":"r","dir":1,"laps":[],"path":[],"recovered":false,"routeSpans":[{"rideStartM":0,"rideEndM":1000,"routeStartM":0},{"rideStartM":2000,"rideEndM":3000,"routeStartM":1000}]}""");
    var ix = GhostIndex.Build(_dir, "r", 1, L);
    Assert.Equal(new double[] { 300, 310 }, ix.Efforts(1).OrderBy(x => x.FirstLap).Select(x => Math.Round(x.TimeS, 3)));
    Assert.Equal(900, Assert.Single(ix.Efforts(2)).TimeS, 3);
  }

  [Fact] public void Build_SidecarWithoutSimulatedField_IsReal() {
    Raw("20260101-100000", [(0, 0), (100, L)]);
    File.WriteAllText(Path.Combine(_dir, "20260101-100000.json"), """{"routeId":"r","dir":1,"laps":[],"path":[],"recovered":false}"""); // as M1/M2 wrote it
    Assert.Single(GhostIndex.Build(_dir, "r", 1, L).Efforts(1));
    Assert.Empty(GhostIndex.Build(_dir, "r", 1, L, simulated: true).Efforts(1));
  }
}
