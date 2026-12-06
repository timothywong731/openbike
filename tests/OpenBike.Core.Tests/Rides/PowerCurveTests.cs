using System.Text.Json;
using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Rides;

public class PowerCurveTests {
  static readonly DateTime T0 = new(2026, 1, 1, 8, 0, 0, DateTimeKind.Utc);

  static RideSample S(int s, int w, int? hr = 140, double cad = 90) => new(T0.AddSeconds(s), w, cad, hr, 8, s * 8.0, 10, 51.5, -0.1, null, "r", 0, 1);

  static byte[] Fit(IReadOnlyList<RideSample> samples) {
    var ms = new MemoryStream(); FitActivityWriter.Write(ms, samples, []); return ms.ToArray();
  }

  [Fact] public void ReadRecords_RoundTripsPowerCadenceAndHeartRate() {
    var r = FitRecordReader.ReadRecords(new MemoryStream(Fit([S(0, 210, 141, 88), S(1, 0, null, 0), S(2, 1500, 190, 120)])));
    Assert.Equal(3, r.Count);
    Assert.Equal((210, 88, 141), (r[0].PowerW, r[0].CadenceRpm, r[0].HeartRate));
    Assert.Equal((0, 0, (int?)null), (r[1].PowerW, r[1].CadenceRpm, r[1].HeartRate)); // no HR sensor: invalid, not zero
    Assert.Equal(1500, r[2].PowerW);
    Assert.Equal(16, r[2].DistanceM!.Value, 6);
    Assert.Equal(1u, r[1].TimestampS - r[0].TimestampS);
  }

  [Fact] public void Series_OneSampleASecond_GapsAreZeroPower() {
    var recs = new FitRecord[] { new(10, 0, 200, 90, 140), new(11, 8, 210, 91, 141), new(11, 8, 999, 99, 199), new(14, 30, 220, 92, null) };
    var s = RideSeries.FromRecords(recs);
    Assert.Equal(new[] { 200, 210, 0, 0, 220 }, s.PowerW); // the repeated second is dropped; 12 and 13 are missing: zero
    Assert.Equal(new[] { 90, 91, 0, 0, 92 }, s.CadenceRpm);
    Assert.Equal(new int?[] { 140, 141, null, null, null }, s.HeartRate);
  }

  [Fact] public void Series_NoRecords_IsEmpty() => Assert.Empty(RideSeries.FromRecords([]).PowerW);

  [Fact] public void Series_AbsurdGap_IsCapped() =>
    Assert.Equal(2 + RideSeries.MaxGapS, RideSeries.FromRecords([new(0, 0, 100, 80, null), new(1_000_000, 0, 100, 80, null)]).PowerW.Length);

  [Fact] public void Of_IsTheBestAverageAtEachDuration() {
    var p = Enumerable.Repeat(150, 400).Concat(Enumerable.Repeat(600, 5)).Concat(Enumerable.Repeat(150, 400)).ToArray();
    var c = PowerCurve.Of(p);
    Assert.Equal(600, c.At(5)!.Value, 6);
    Assert.Equal(RideMetrics.BestAverage(p, 300)!.Value, c.At(300)!.Value, 6);
    Assert.Null(c.At(1200)); // the ride is shorter
    Assert.Null(c.At(7)); // not a curve duration
    Assert.Equal(PowerCurve.Durations, c.DurationsS);
  }

  [Fact] public void Best_TakesEachDurationsMaximum() {
    var a = PowerCurve.Of(Enumerable.Repeat(300, 70).ToArray());
    var b = PowerCurve.Of(Enumerable.Repeat(200, 400).ToArray());
    var best = PowerCurve.Best([a, b]);
    Assert.Equal(300, best.At(60)!.Value, 6);
    Assert.Equal(200, best.At(300)!.Value, 6); // only b is that long
    Assert.Null(best.At(1200));
    Assert.All(PowerCurve.Durations, d => Assert.Null(PowerCurve.Best([]).At(d)));
  }

  [Fact] public void Headline_IsFiveSecondsToTwentyMinutes() => Assert.Equal(new[] { 5, 60, 300, 1200 }, PowerCurve.Headline);

  [Fact] public void Load_ReadsRidesOfTheSameModeOnly() {
    var dir = Directory.CreateTempSubdirectory("ob-curve").FullName;
    try {
      void Ride(string stem, int watts, bool sim, bool sidecar = true) {
        File.WriteAllBytes(Path.Combine(dir, stem + ".fit"), Fit(Enumerable.Range(0, 90).Select(i => S(i, watts)).ToList()));
        if (sidecar) File.WriteAllText(Path.Combine(dir, stem + ".json"), JsonSerializer.Serialize(new RideSidecar("r", 1, [], [], false, sim),
          new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase }));
      }
      Ride("20260101-080000", 250, false);
      Ride("20260102-080000", 400, true); // simulated: never a real best
      Ride("20260103-080000", 500, false, sidecar: false); // no sidecar: not a saved ride
      File.WriteAllText(Path.Combine(dir, "20260104-080000.fit"), "junk");
      File.WriteAllText(Path.Combine(dir, "20260104-080000.json"), "{\"routeId\":\"r\",\"dir\":1,\"laps\":[],\"path\":[],\"recovered\":false}");
      var errors = new List<string>();
      var real = PowerCurve.Load(dir, simulated: false, (f, _) => errors.Add(f));
      Assert.Equal(250, real.At(60)!.Value, 6);
      Assert.Single(errors); // the junk FIT, reported and skipped
      Assert.Equal(400, PowerCurve.Load(dir, simulated: true).At(60)!.Value, 6);
      Assert.Null(PowerCurve.Load(Path.Combine(dir, "missing"), false).At(5));
    } finally { Directory.Delete(dir, true); }
  }
}
