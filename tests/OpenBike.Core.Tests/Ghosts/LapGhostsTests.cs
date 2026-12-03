using OpenBike.Core.Ghosts;
using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Ghosts;

public class LapGhostsTests : IDisposable {
  const double L = 1000;
  readonly List<string> _dirs = new();
  public void Dispose() { foreach (var d in _dirs) try { Directory.Delete(d, true); } catch { } }
  string NewDir() { var d = Directory.CreateTempSubdirectory("lapghosts").FullName; _dirs.Add(d); return d; }

  static readonly System.Text.Json.JsonSerializerOptions Json = new() { PropertyNamingPolicy = System.Text.Json.JsonNamingPolicy.CamelCase };
  static RideSample S(DateTime utc, double d) => new(utc, 200, 90, null, 10, d, 0, 51.5, -0.1, null, "road", d, 1);
  /// <summary>Index seeded with one past ride, lap k ridden over lapSecs[k] seconds; no args = empty index.</summary>
  GhostIndex Index(params int[] lapSecs) {
    var dir = NewDir();
    if (lapSecs.Length > 0) {
      const string stem = "20260101-100000";
      var start = DateTime.SpecifyKind(DateTime.ParseExact(stem, "yyyyMMdd-HHmmss", null), DateTimeKind.Utc);
      var samples = new List<RideSample> { S(start, 0) }; int t = 0;
      for (int k = 0; k < lapSecs.Length; k++)
        for (int i = 1; i <= lapSecs[k]; i++) { t++; samples.Add(S(start.AddSeconds(t), k * L + L * i / lapSecs[k])); }
      using (var fs = File.Create(Path.Combine(dir, stem + ".fit"))) FitActivityWriter.Write(fs, samples, []);
      File.WriteAllBytes(Path.Combine(dir, stem + ".json"),
        System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new RideSidecar("r", 1, [], [], false), Json));
    }
    return GhostIndex.Build(dir, "r", 1, L);
  }

  /// <summary>Starts the ride at t=0, then rides each lap at constant speed over lapSecs[k], one tick per second; returns every lap event.</summary>
  static List<LapEvent> Ride(LapGhosts g, ref double t, int k0, params int[] lapSecs) {
    var ev = new List<LapEvent>();
    if (k0 == 0) g.Tick(t, 0, 80);
    for (int k = 0; k < lapSecs.Length; k++)
      for (int i = 1; i <= lapSecs[k]; i++) {
        var r = g.Tick(++t, (k0 + k) * L + L * i / lapSecs[k], 80);
        if (r.Completed != null) ev.Add(r.Completed);
      }
    return ev;
  }

  [Fact] public void LapGhosts_PbAndPrev_FromIndex_FirstLap() {
    var g = new LapGhosts(GhostReplay.Both, L, Index(300, 320));
    g.Tick(0, 0, 80);
    var (gh, ev, el) = g.Tick(100, 400, 80);
    Assert.Null(ev); Assert.Equal(100, el);
    var pb = gh.Single(x => x.Label == "PB"); var prev = gh.Single(x => x.Label == "PREV");
    Assert.Equal(1000.0 / 3, pb.DistanceM, 1); Assert.Equal(100 - 120, pb.GapS!.Value, 3);     // PB = 300 s lap
    Assert.Equal(312.5, prev.DistanceM, 3); Assert.Equal(100 - 128, prev.GapS!.Value, 3);       // PREV = most recent lap, 320 s
  }

  [Fact] public void LapGhosts_UseCurrentRideLaps() {
    var g = new LapGhosts(GhostReplay.Both, L, Index(300, 320)); double t = 0;
    Ride(g, ref t, 0, 310, 200);                               // lap 2 beats every indexed lap
    var (gh, _, el) = g.Tick(t + 100, 2 * L + 500, 80);        // 100 s into lap 3, level with lap 2 (5 m/s)
    Assert.Equal(100, el);
    var pb = gh.Single(x => x.Label == "PB"); var prev = gh.Single(x => x.Label == "PREV");
    Assert.Equal(2 * L + 500, pb.DistanceM, 3); Assert.Equal(0, pb.GapS!.Value, 3);
    Assert.Equal(2 * L + 500, prev.DistanceM, 3); Assert.Equal(0, prev.GapS!.Value, 3);
  }

  [Fact] public void LapEvent_DeltaVsPb_AndRank() {
    var g = new LapGhosts(GhostReplay.PersonalBest, L, Index(300, 320)); double t = 0;
    var ev = Ride(g, ref t, 0, 310, 290, 295);
    Assert.Equal(3, ev.Count);
    Assert.Equal((1, 310.0, 10.0, 2), (ev[0].Lap, Math.Round(ev[0].TimeS, 6), Math.Round(ev[0].DeltaVsPbS!.Value, 6), ev[0].Rank));
    Assert.Equal((2, 290.0, -10.0, 1), (ev[1].Lap, Math.Round(ev[1].TimeS, 6), Math.Round(ev[1].DeltaVsPbS!.Value, 6), ev[1].Rank));
    Assert.Equal((3, 295.0, 5.0, 2), (ev[2].Lap, Math.Round(ev[2].TimeS, 6), Math.Round(ev[2].DeltaVsPbS!.Value, 6), ev[2].Rank));
  }

  [Fact] public void LapEvent_NoPriorLap_HasNullDelta_AndRankOne() {
    var g = new LapGhosts(GhostReplay.PersonalBest, L, Index()); double t = 0;
    var ev = Ride(g, ref t, 0, 300);
    Assert.Null(ev.Single().DeltaVsPbS); Assert.Equal(1, ev.Single().Rank);
    Assert.Single(g.Tick(t + 1, L + 5, 80).Ghosts); // lap 2 has a PB (lap 1) now
  }

  [Fact] public void Off_NoGhosts_ButLapEventsStill() {
    var g = new LapGhosts(GhostReplay.Off, L, Index(300)); double t = 0;
    Assert.Empty(g.Tick(0, 0, 80).Ghosts);
    var ev = Ride(g, ref t, 0, 310);
    Assert.Equal(310, ev.Single().TimeS, 6); Assert.Empty(g.Tick(t + 5, L + 10, 80).Ghosts);
    Assert.Equal(5, g.Tick(t + 5, L + 10, 80).LapElapsedS, 6);
  }

  [Fact] public void LapTimer_WaitsForFirstPedalStroke() {
    var g = new LapGhosts(GhostReplay.Off, L, Index());
    Assert.Equal(0, g.Tick(5, 0, 0).LapElapsedS);
    g.Tick(10, 0, 80);
    Assert.Equal(3, g.Tick(13, 20, 80).LapElapsedS, 6);
  }
}
