using System.Numerics;
using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>The world life of one streamed chunk of a network area: its footpaths (footpaths.json as LifeData parses it, once, by the
/// streamer: its railing gaps use them too) cut clear of every network road, pavements off the lawns and mapped paths off the water (FootpathNet.Cut), its parking bays (lanes.json) and its arch
/// passages (world.json "arches": a circle over each passage, the footprint's depth along its road + 3 m). Parse never throws: a part that
/// is missing or damaged comes out empty (its reason in Errors) and the others are kept, so a bad life file never costs the chunk its ground.</summary>
public sealed record ChunkLife(List<(Vector2[] Points, bool Closed)> Paths, ParkingBay[] Bays, (double E, double N, double R)[] Arches, string[] Errors) {
  public static ChunkLife Empty => new([], [], [], []);

  /// <param name="ground">Where a walker may walk a pavement (FootpathNet.PavedGround of the chunk's landcover); null: anywhere.</param>
  /// <param name="dry">Where a walker may walk a mapped path (FootpathNet.DryGround); null: anywhere.</param>
  public static ChunkLife Parse(Footpath[] footpaths, string? lanesJson, string? worldJson, FootpathNet.Roads roads, double originE, double originN,
      Func<double, double, bool>? ground = null, Func<double, double, bool>? dry = null) {
    var errors = new List<string>();
    T Part<T>(string what, Func<T> f, T none) { try { return f(); } catch (Exception e) { errors.Add($"{what}: {e.Message}"); return none; } }
    var life = Part("life files", () => LifeData.Parse(null, lanesJson, null), LifeData.Empty);
    var paths = Part("footpaths", () => FootpathNet.Cut(footpaths, roads, originE, originN, ground, dry), []);
    // a bay needs 2 points or more, each with a finite e and n (LifeData only drops null bays and null point lists)
    var bays = life.Lanes.Bays.Where(b => b.Points.Length >= 2 && b.Points.All(p => p is { Length: >= 2 } && double.IsFinite(p[0]) && double.IsFinite(p[1]))).ToArray();
    var arches = Part("arches", () => ArchPassages(worldJson, errors), []);
    return new(paths, bays, arches, [.. errors]);
  }

  // ponytail: 39 of 41 chunks write "arches":[] (compact JSON); those skip the parse of their 0.5 MB world.json
  static (double E, double N, double R)[] ArchPassages(string? json, List<string> errors) {
    if (json is null || !json.Contains("\"arches\"", StringComparison.Ordinal) || json.Contains("\"arches\":[]", StringComparison.Ordinal)) return [];
    using var doc = JsonDocument.Parse(json);
    if (!doc.RootElement.TryGetProperty("arches", out var arches) || arches.ValueKind != JsonValueKind.Array) return [];
    var o = new List<(double, double, double)>();
    foreach (var a in arches.EnumerateArray())
      try {
        double e = a.GetProperty("e").GetDouble(), n = a.GetProperty("n").GetDouble(), h = a.GetProperty("heading_rad").GetDouble();
        var along = a.GetProperty("footprint").EnumerateArray().Select(p => (p[0].GetDouble() - e) * Math.Sin(h) + (p[1].GetDouble() - n) * Math.Cos(h)).ToArray();
        double lo = along.Min(), hi = along.Max();
        o.Add((e + Math.Sin(h) * (lo + hi) / 2, n + Math.Cos(h) * (lo + hi) / 2, (hi - lo) / 2 + 3));
      } catch (Exception x) when (x is KeyNotFoundException or InvalidOperationException or FormatException or IndexOutOfRangeException) {
        errors.Add($"an arch: {x.Message}"); // that arch is left out, the others kept
      }
    return [.. o];
  }
}
