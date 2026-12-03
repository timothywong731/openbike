using System.Globalization;
using System.Text;
using System.Text.Json;

namespace OpenBike.Core.Rides;

/// <summary>
/// Appends every sample to a flushed CSV partial; Finish writes FIT + JSON sidecar, RecoverPartials does the same for orphans.
/// </summary>
public sealed class RideRecorder : IDisposable
{
    const string PartialExt = ".partial.csv";
    const int Fields = 13;
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, WriteIndented = true };

    readonly string _stem, _routeId, _partialPath;
    readonly double _routeLengthM;
    readonly bool _simulated;
    readonly FileStream _file;
    readonly StreamWriter _w;
    readonly List<RideSample> _samples = [];
    bool _done;

    public RideRecorder(string ridesDir, string routeId, double routeLengthM, DateTime startUtc, bool simulated = false)
    {
        Directory.CreateDirectory(ridesDir);
        _routeId = routeId; _routeLengthM = routeLengthM; _simulated = simulated;
        _stem = System.IO.Path.Combine(ridesDir, startUtc.ToUniversalTime().ToString("yyyyMMdd-HHmmss", Inv));
        _partialPath = _stem + PartialExt;
        _file = new FileStream(_partialPath, FileMode.Create, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
        _w = new StreamWriter(_file, new UTF8Encoding(false)) { NewLine = "\n" };
        _w.WriteLine(string.Create(Inv, $"#route={routeId};length={routeLengthM:R}") + (simulated ? ";simulated=true" : "")); // the header carries the flag through a crash
        Flush();
    }

    void Flush() { _w.Flush(); _file.Flush(flushToDisk: true); }

    public void Append(RideSample s)
    {
        ObjectDisposedException.ThrowIf(_done, this);
        Add(_samples, s);
        _w.WriteLine(ToCsv(s));
        Flush();
    }

    public FinishedRide Finish()
    {
        ObjectDisposedException.ThrowIf(_done, this);
        Dispose();
        if (_samples.Count == 0) { File.Delete(_partialPath); return new FinishedRide("", "", 0); }
        return Complete(_stem, _partialPath, _routeId, _routeLengthM, _samples, recovered: false, _simulated);
    }

    public void Dispose()
    {
        if (_done) return;
        _done = true;
        _w.Dispose();
    }

    public static IReadOnlyList<FinishedRide> RecoverPartials(string ridesDir, Action<string, Exception>? onError = null)
    {
        var result = new List<FinishedRide>();
        if (!Directory.Exists(ridesDir)) return result;
        foreach (var path in Directory.GetFiles(ridesDir, "*" + PartialExt).OrderBy(p => p, StringComparer.Ordinal))
        {
            string routeId = ""; double length = 0; bool simulated = false;
            var samples = new List<RideSample>();
            try {
            using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
            using (var r = new StreamReader(fs, Encoding.UTF8))
            {
                for (string? line; (line = r.ReadLine()) != null;)
                {
                    if (line.StartsWith('#')) { ParseHeader(line, ref routeId, ref length, ref simulated); continue; }
                    if (TryParse(line, out var s)) Add(samples, s);
                }
            }
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { Report(onError, path, e); continue; } // unreadable (locked) partial: skip, retry next launch
            try
            {
                if (samples.Count == 0) { File.Delete(path); continue; }
                result.Add(Complete(path[..^PartialExt.Length], path, routeId, length, samples, recovered: true, simulated));
            }
            catch (Exception e) { Report(onError, path, e); } // leave the bad partial in place and keep recovering the rest
        }
        return result;
    }

    /// <summary>FIT timestamps are whole seconds and must strictly increase: a sample in the same whole second as the last one replaces it.
    /// The partial keeps both lines; recovery applies the same rule, so it rebuilds the same ride.</summary>
    static void Add(List<RideSample> list, RideSample s)
    {
        if (list.Count > 0 && list[^1].Utc.Ticks / TimeSpan.TicksPerSecond == s.Utc.Ticks / TimeSpan.TicksPerSecond) list[^1] = s;
        else list.Add(s);
    }

    static void Report(Action<string, Exception>? onError, string path, Exception e)
    {
        System.Diagnostics.Debug.WriteLine($"RecoverPartials skipped {path}: {e}");
        onError?.Invoke(path, e);
    }

    static FinishedRide Complete(string stem, string partialPath, string routeId, double lengthM, List<RideSample> samples, bool recovered, bool simulated)
    {
        var laps = Laps(samples, lengthM);
        var fit = stem + ".fit"; var side = stem + ".json";
        using (var fs = new FileStream(fit, FileMode.Create, FileAccess.Write))
        { FitActivityWriter.Write(fs, samples, laps); fs.Flush(flushToDisk: true); }
        var sidecar = new RideSidecar(routeId, samples[0].Dir, laps, PathOf(samples), recovered, simulated);
        using (var fs = new FileStream(side, FileMode.Create, FileAccess.Write))
        {
            fs.Write(JsonSerializer.SerializeToUtf8Bytes(sidecar, Json));
            fs.Flush(flushToDisk: true);
        }
        File.Delete(partialPath); // only after FIT + sidecar are safely written
        return new FinishedRide(fit, side, samples.Count, (samples[^1].Utc - samples[0].Utc).TotalSeconds, samples[^1].DistanceM, simulated);
    }

    /// <summary>Complete laps only: one split each time DistanceM crosses k x lengthM.</summary>
    static List<LapSplit> Laps(List<RideSample> s, double lengthM)
    {
        var laps = new List<LapSplit>();
        if (lengthM <= 0) return laps;
        double prev = 0; int k = 1;
        foreach (var x in s)
            while (x.DistanceM >= k * lengthM)
            {
                var t = (x.Utc - s[0].Utc).TotalSeconds;
                laps.Add(new LapSplit(prev, t)); prev = t; k++;
            }
        return laps;
    }

    static List<PathEntry> PathOf(List<RideSample> s)
    {
        var p = new List<PathEntry>();
        foreach (var x in s)
            if (p.Count == 0 || p[^1].RoadId != x.RoadId || p[^1].Dir != x.Dir)
                p.Add(new PathEntry(x.RoadId, x.Dir, (x.Utc - s[0].Utc).TotalSeconds));
        return p;
    }

    static string D(double v) => v.ToString("R", Inv);

    // ponytail: RoadId is assumed to contain no commas or newlines (CSV is not quoted).
    static string ToCsv(RideSample s) => string.Join(',',
        s.Utc.ToString("O", Inv), s.PowerW.ToString(Inv), D(s.CadenceRpm), s.HeartRate?.ToString(Inv) ?? "",
        D(s.SpeedMps), D(s.DistanceM), D(s.AltitudeM), D(s.Lat), D(s.Lon), s.BalanceLeftPct is { } b ? D(b) : "",
        s.RoadId, D(s.RoadOffsetM), s.Dir.ToString(Inv));

    static void ParseHeader(string line, ref string routeId, ref double length, ref bool simulated)
    {
        foreach (var part in line.TrimStart('#').Split(';'))
        {
            var kv = part.Split('=', 2);
            if (kv.Length != 2) continue;
            if (kv[0] == "route") routeId = kv[1];
            else if (kv[0] == "length" && double.TryParse(kv[1], NumberStyles.Float, Inv, out var l)) length = l;
            else if (kv[0] == "simulated") simulated = kv[1] == "true";
        }
    }

    static bool TryParse(string line, out RideSample s)
    {
        s = null!;
        var f = line.Split(',');
        if (f.Length != Fields) return false;
        const NumberStyles N = NumberStyles.Float;
        if (!DateTime.TryParse(f[0], Inv, DateTimeStyles.RoundtripKind, out var utc)
            || !int.TryParse(f[1], NumberStyles.Integer, Inv, out var pw)
            || !double.TryParse(f[2], N, Inv, out var cad)
            || !double.TryParse(f[4], N, Inv, out var spd)
            || !double.TryParse(f[5], N, Inv, out var dist)
            || !double.TryParse(f[6], N, Inv, out var alt)
            || !double.TryParse(f[7], N, Inv, out var lat)
            || !double.TryParse(f[8], N, Inv, out var lon)
            || !double.TryParse(f[11], N, Inv, out var off)
            || !int.TryParse(f[12], NumberStyles.Integer, Inv, out var dir)) return false;
        int? hr = null; double? bal = null;
        if (f[3].Length > 0) { if (!int.TryParse(f[3], NumberStyles.Integer, Inv, out var h)) return false; hr = h; }
        if (f[9].Length > 0) { if (!double.TryParse(f[9], N, Inv, out var bb)) return false; bal = bb; }
        s = new RideSample(utc, pw, cad, hr, spd, dist, alt, lat, lon, bal, f[10], off, dir);
        return true;
    }
}
