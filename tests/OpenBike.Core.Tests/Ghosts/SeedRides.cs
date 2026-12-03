using System.Text.Json;
using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Ghosts;

/// <summary>Past rides for the ghost tests, written as RideRecorder writes them: FIT + camelCase sidecar.</summary>
static class SeedRides {
  static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
  static RideSample S(DateTime utc, double d) => new(utc, 200, 90, null, 10, d, 0, 51.5, -0.1, null, "road", d, 1);
  static DateTime Start(string stem) => DateTime.SpecifyKind(DateTime.ParseExact(stem, "yyyyMMdd-HHmmss", null), DateTimeKind.Utc);

  public static void Sidecar(string dir, string stem, string route = "r", int rideDir = 1, bool simulated = false) =>
    File.WriteAllBytes(Path.Combine(dir, stem + ".json"),
      JsonSerializer.SerializeToUtf8Bytes(new RideSidecar(route, rideDir, [], [], false, simulated), Json));

  /// <summary>One record per (second, distance) point.</summary>
  public static void Raw(string dir, string stem, (int T, double D)[] pts, string route = "r", int rideDir = 1, bool simulated = false) {
    using (var fs = File.Create(Path.Combine(dir, stem + ".fit")))
      FitActivityWriter.Write(fs, pts.Select(p => S(Start(stem).AddSeconds(p.T), p.D)).ToList(), []);
    Sidecar(dir, stem, route, rideDir, simulated);
  }

  /// <summary>One record per second from 0 m; lap k is ridden at constant speed over lapSecs[k] seconds.</summary>
  public static void Laps(string dir, string stem, double lapM, int[] lapSecs, string route = "r", int rideDir = 1, bool simulated = false) {
    var pts = new List<(int, double)> { (0, 0) }; int t = 0;
    for (int k = 0; k < lapSecs.Length; k++)
      for (int i = 1; i <= lapSecs[k]; i++) pts.Add((++t, k * lapM + lapM * i / lapSecs[k]));
    Raw(dir, stem, pts.ToArray(), route, rideDir, simulated);
  }
}
