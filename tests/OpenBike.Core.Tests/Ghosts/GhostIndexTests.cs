using System.Text.Json;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Ghosts;

public class GhostIndexTests : IDisposable {
  const double L = 1000;
  readonly string _dir = Directory.CreateTempSubdirectory("ghostidx").FullName;
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

  void Sidecar(string stem, string route, int dir) =>
    File.WriteAllBytes(Path.Combine(_dir, stem + ".json"),
      JsonSerializer.SerializeToUtf8Bytes(new RideSidecar(route, dir, [], [], false), Json));

  /// <summary>One sample per second; lap k is ridden at constant speed over lapSecs[k] seconds.</summary>
  void Ride(string stem, int[] lapSecs, string route = "r", int dir = 1) {
    var start = DateTime.SpecifyKind(DateTime.ParseExact(stem, "yyyyMMdd-HHmmss", null), DateTimeKind.Utc);
    var samples = new List<RideSample>(); int t = 0;
    samples.Add(S(start, 0));
    for (int k = 0; k < lapSecs.Length; k++)
      for (int i = 1; i <= lapSecs[k]; i++) { t++; samples.Add(S(start.AddSeconds(t), k * L + L * i / lapSecs[k])); }
    using (var fs = File.Create(Path.Combine(_dir, stem + ".fit"))) FitActivityWriter.Write(fs, samples, []);
    Sidecar(stem, route, dir);
  }
  static RideSample S(DateTime utc, double d) => new(utc, 200, 90, null, 10, d, 0, 51.5, -0.1, null, "road", d, 1);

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
  void Raw(string stem, (int T, double D)[] pts) {
    var start = DateTime.SpecifyKind(DateTime.ParseExact(stem, "yyyyMMdd-HHmmss", null), DateTimeKind.Utc);
    using (var fs = File.Create(Path.Combine(_dir, stem + ".fit")))
      FitActivityWriter.Write(fs, pts.Select(p => S(start.AddSeconds(p.T), p.D)).ToList(), []);
    Sidecar(stem, "r", 1);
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
}
