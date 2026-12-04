using System.Globalization;
using System.Text.Json;
using OpenBike.Core.Rides;

namespace OpenBike.Core.Ghosts;

/// <param name="RideId">File stem "yyyyMMdd-HHmmss".</param>
public sealed record LapEffort(string RideId, DateTime StartUtc, int FirstLap, int Laps, double TimeS);

/// <summary>Every window of consecutive complete laps ridden on one route and direction, timed from the FIT curves as route progress
/// (the sidecar's route spans; none, as M1–M4 rides, is one span over the whole ride): distance ridden off the route never makes a lap.</summary>
public sealed class GhostIndex
{
    static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

    sealed record Ride(string Id, DateTime StartUtc, GhostCurve Curve, int CompleteLaps);

    readonly List<Ride> _rides = [];
    readonly List<string> _errors = [];
    readonly Dictionary<(string, int, int), GhostCurve> _slices = [];
    const double FitUnitM = 0.01 + 1e-6; // FIT distance is quantised to 1 cm; a finished lap can read just short
    readonly double _lapM;

    GhostIndex(double lapLengthM) => _lapM = lapLengthM;

    public IReadOnlyList<string> Errors => _errors;

    /// <summary>No past rides: a ride with no ghosts (the game's fallback when the index can't be built).</summary>
    public static GhostIndex Empty() => new(0);

    /// <param name="simulated">Ruling R8: only rides of the same mode count, real against real, simulated against simulated.</param>
    public static GhostIndex Build(string ridesDir, string routeId, int dir, double lapLengthM, bool simulated = false)
    {
        var ix = new GhostIndex(lapLengthM);
        if (lapLengthM <= 0 || !Directory.Exists(ridesDir)) return ix;
        string[] files;
        try { files = Directory.GetFiles(ridesDir, "*.json"); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException) { ix._errors.Add($"{ridesDir}: {e.Message}"); return ix; }
        foreach (var json in files.OrderBy(p => p, StringComparer.Ordinal))
        {
            try { ix.Add(json, routeId, dir, simulated); }
            catch (Exception e) { ix._errors.Add($"{Path.GetFileName(json)}: {e.Message}"); } // never throw for a bad ride
        }
        return ix;
    }

    void Add(string jsonPath, string routeId, int dir, bool simulated)
    {
        var side = JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(jsonPath), Json) ?? throw new FormatException("empty sidecar");
        if (side.RouteId != routeId || side.Dir != dir || side.Simulated != simulated) return;
        var stem = Path.GetFileNameWithoutExtension(jsonPath);
        var start = DateTime.SpecifyKind(DateTime.ParseExact(stem, "yyyyMMdd-HHmmss", CultureInfo.InvariantCulture), DateTimeKind.Utc);
        GhostCurve? curve;
        using (var fs = File.OpenRead(Path.ChangeExtension(jsonPath, ".fit"))) curve = GhostCurve.FromFit(fs);
        if (curve is null) return; // too short for a lap: nothing to race, and not an error
        if (side.RouteSpans is { } spans) curve = curve.OnRoute(spans, _lapM);
        _rides.Add(new Ride(stem, start, curve, (int)Math.Floor((curve.LengthM + FitUnitM) / _lapM)));
    }

    // Window from lap i spanning n laps: first pedal stroke after (i-1)L to first arrival at (i-1+n)L.
    double Time(Ride r, int first, int n) => r.Curve.TimeAt((first - 1 + n) * _lapM) - r.Curve.DepartAt((first - 1) * _lapM);

    public IReadOnlyList<LapEffort> Efforts(int laps) =>
        laps < 1 ? [] : _rides
            .SelectMany(r => Enumerable.Range(1, Math.Max(0, r.CompleteLaps - laps + 1))
                .Select(i => new LapEffort(r.Id, r.StartUtc, i, laps, Time(r, i, laps))))
            .OrderBy(e => e.TimeS).ThenBy(e => e.StartUtc).ThenBy(e => e.FirstLap).ToList();

    public LapEffort? Best(int laps) => Efforts(laps).FirstOrDefault();

    public LapEffort? MostRecent(int laps)
    {
        if (laps < 1) return null;
        var r = _rides.Where(x => x.CompleteLaps >= laps).MaxBy(x => x.StartUtc);
        if (r is null) return null;
        int i = r.CompleteLaps - laps + 1;
        return new LapEffort(r.Id, r.StartUtc, i, laps, Time(r, i, laps));
    }

    public int Rank(int laps, double timeS) => 1 + Efforts(laps).Count(e => e.TimeS < timeS);

    public GhostCurve Curve(LapEffort e)
    {
        var key = (e.RideId, e.FirstLap, e.Laps);
        if (_slices.TryGetValue(key, out var c)) return c;
        var r = _rides.First(x => x.Id == e.RideId);
        return _slices[key] = r.Curve.Slice((e.FirstLap - 1) * _lapM, (e.FirstLap - 1 + e.Laps) * _lapM);
    }
}
