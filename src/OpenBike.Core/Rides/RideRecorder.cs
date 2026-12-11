using System.Globalization;
using System.Text;
using System.Text.Json;
using OpenBike.Core.Riders;

namespace OpenBike.Core.Rides;

/// <summary>
/// Appends every sample to a flushed CSV partial; Finish writes FIT + JSON sidecar, RecoverPartials does the same for orphans.
/// Where the rider left and rejoined the route goes in the partial as #leave / #rejoin lines (an M1–M4 partial has none).
/// </summary>
public sealed class RideRecorder : IDisposable
{
    const string PartialExt = ".partial.csv";
    const int Fields = 13;
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, WriteIndented = true };

    readonly string _stem, _routeId, _partialPath, _bots;
    readonly double _routeLengthM;
    readonly bool _simulated;
    readonly FileStream _file;
    readonly StreamWriter _w;
    readonly Microsoft.Win32.SafeHandles.SafeFileHandle _syncHandle; // the disk sync's own handle (see Flush)
    readonly List<RideSample> _samples = [];
    readonly List<(double RideM, double? RouteM)> _turns = []; // left the route at RideM (RouteM null), or rejoined it at progress RouteM
    bool _done;

    /// <summary>The ride's files' path without the extension, fixed at the start: "&lt;rides dir&gt;/yyyyMMdd-HHmmss" (the partial, then the
    /// FIT and the sidecar; the screenshots, RideShotFiles).</summary>
    public string Stem => _stem;

    /// <param name="bots">The sidecar's bots flag ("off" | "group" | "company" | "race"); the partial's header carries any but "off".</param>
    public RideRecorder(string ridesDir, string routeId, double routeLengthM, DateTime startUtc, bool simulated = false, string bots = "off")
    {
        Directory.CreateDirectory(ridesDir);
        _routeId = routeId; _routeLengthM = routeLengthM; _simulated = simulated; _bots = bots = Flag(bots);
        _stem = System.IO.Path.Combine(ridesDir, startUtc.ToUniversalTime().ToString("yyyyMMdd-HHmmss", Inv));
        _partialPath = _stem + PartialExt;
        _file = new FileStream(_partialPath, FileMode.Create, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
        _w = new StreamWriter(_file, new UTF8Encoding(false)) { NewLine = "\n" };
        _syncHandle = File.OpenHandle(_partialPath, FileMode.Open, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete);
        _w.WriteLine(string.Create(Inv, $"#route={routeId};length={routeLengthM:R}") + (simulated ? ";simulated=true" : "") + (bots != "off" ? ";bots=" + bots : "")); // the header carries the flags through a crash
        Flush();
    }

    // Every line goes to the OS at once, so an app crash loses nothing. The disk sync (for a power cut) runs on a worker, one at a time:
    // it can block for 100+ ms on a busy disk, and Append runs on the ride's frame. It flushes through a second handle: the partial's own
    // handle is synchronous, so its next WriteFile would queue behind a FlushFileBuffers on it and stall the frame for the whole flush.
    // FlushFileBuffers through any handle syncs the whole file, so the lines written through _file are synced all the same.
    Task _sync = Task.CompletedTask;
    int _syncFailed; // logged once: a failing sync never reaches Append, Finish or Dispose
    void Flush()
    {
        _w.Flush(); _file.Flush(flushToDisk: false);
        if (!_sync.IsCompleted) return; // the one in flight will carry this line too, or the next Append's will
        _sync = Task.Run(Sync);
    }

    void Sync()
    {
        try { RandomAccess.FlushToDisk(_syncHandle); }
        catch (Exception e) { if (Interlocked.Exchange(ref _syncFailed, 1) == 0) System.Diagnostics.Trace.TraceWarning($"Ride partial disk sync failed: {e.Message}"); }
    }

    public void Append(RideSample s)
    {
        ObjectDisposedException.ThrowIf(_done, this);
        Add(_samples, s);
        _w.WriteLine(ToCsv(s));
        Flush();
    }

    /// <summary>The rider left the route at ride distance <paramref name="rideM"/>: route progress waits there until they rejoin.</summary>
    public void LeftRoute(double rideM) => Turn(rideM, null);

    /// <summary>The rider is back on the route at ride distance <paramref name="rideM"/>, route progress <paramref name="routeM"/>.</summary>
    public void Rejoined(double rideM, double routeM) => Turn(rideM, routeM);

    void Turn(double rideM, double? routeM)
    {
        ObjectDisposedException.ThrowIf(_done, this);
        _turns.Add((rideM, routeM));
        _w.WriteLine(routeM is double r ? $"#rejoin={D(rideM)},{D(r)}" : $"#leave={D(rideM)}");
        Flush();
    }

    public FinishedRide Finish()
    {
        ObjectDisposedException.ThrowIf(_done, this);
        Dispose();
        if (_samples.Count == 0) { File.Delete(_partialPath); RideShotFiles.Delete(_stem); return new FinishedRide("", "", 0); } // nothing to save: the shots go too
        return Complete(_stem, _partialPath, _routeId, _routeLengthM, _samples, _turns, recovered: false, _simulated, _bots);
    }

    public void Dispose()
    {
        if (_done) return;
        _done = true;
        _sync.Wait(); // the one in flight (Sync never throws), before the handles close
        _w.Dispose();
        Sync();       // and the lines written since it started
        _syncHandle.Dispose();
    }

    public static IReadOnlyList<FinishedRide> RecoverPartials(string ridesDir, Action<string, Exception>? onError = null)
    {
        var result = new List<FinishedRide>();
        if (!Directory.Exists(ridesDir)) return result;
        foreach (var path in Directory.GetFiles(ridesDir, "*" + PartialExt).OrderBy(p => p, StringComparer.Ordinal))
        {
            string routeId = "", bots = "off"; double length = 0; bool simulated = false;
            var samples = new List<RideSample>(); var turns = new List<(double, double?)>();
            try {
            using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
            using (var r = new StreamReader(fs, Encoding.UTF8))
            {
                for (string? line; (line = r.ReadLine()) != null;)
                {
                    if (line.StartsWith('#')) { ParseHeader(line, ref routeId, ref length, ref simulated, ref bots, turns); continue; }
                    if (TryParse(line, out var s)) Add(samples, s);
                }
            }
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { Report(onError, path, e); continue; } // unreadable (locked) partial: skip, retry next launch
            try
            {
                if (samples.Count == 0) { File.Delete(path); RideShotFiles.Delete(path[..^PartialExt.Length]); continue; }
                result.Add(Complete(path[..^PartialExt.Length], path, routeId, length, samples, turns, recovered: true, simulated, bots));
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

    static FinishedRide Complete(string stem, string partialPath, string routeId, double lengthM, List<RideSample> samples,
        List<(double RideM, double? RouteM)> turns, bool recovered, bool simulated, string bots)
    {
        var spans = Spans(samples, turns);
        var laps = Laps(samples, spans, lengthM);
        var fit = stem + ".fit"; var side = stem + ".json";
        using (var fs = new FileStream(fit, FileMode.Create, FileAccess.Write))
        { FitActivityWriter.Write(fs, samples, laps); fs.Flush(flushToDisk: true); }
        var sidecar = new RideSidecar(routeId, samples[0].Dir, laps, PathOf(samples), recovered, simulated, spans, bots);
        using (var fs = new FileStream(side, FileMode.Create, FileAccess.Write))
        {
            fs.Write(JsonSerializer.SerializeToUtf8Bytes(sidecar, Json));
            fs.Flush(flushToDisk: true);
        }
        File.Delete(partialPath); // only after FIT + sidecar are safely written
        return new FinishedRide(fit, side, samples.Count, (samples[^1].Utc - samples[0].Utc).TotalSeconds, samples[^1].DistanceM, simulated);
    }

    /// <summary>The on-route stretches: from the first sample (route progress starts with the ride, so there it is the ride distance)
    /// to where the rider left the route, and from each rejoin to the next leave or the last sample. A ride that never left the route,
    /// as every M1–M4 ride, is one span.</summary>
    static List<RouteSpan> Spans(List<RideSample> s, List<(double RideM, double? RouteM)> turns)
    {
        var spans = new List<RouteSpan>();
        (double Ride, double Route)? open = (s[0].DistanceM, s[0].DistanceM);
        foreach (var (ride, route) in turns)
            if (route is double r) open ??= (ride, r);
            else if (open is { } o) { spans.Add(new(o.Ride, Math.Max(o.Ride, ride), o.Route)); open = null; }
        if (open is { } e) spans.Add(new(e.Ride, Math.Max(e.Ride, s[^1].DistanceM), e.Route));
        return spans;
    }

    /// <summary>Complete laps only: one split each time route progress crosses k x lengthM. Off route it waits where the rider left, so
    /// a lap with a detour in it ends back on the route.</summary>
    static List<LapSplit> Laps(List<RideSample> s, List<RouteSpan> spans, double lengthM)
    {
        var laps = new List<LapSplit>();
        if (lengthM <= 0) return laps;
        double prev = 0; int k = 1;
        foreach (var x in s)
            while (RouteSpan.ProgressAt(spans, x.DistanceM, lengthM) >= k * lengthM)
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
    static string Flag(string bots) => BotModes.Flag(BotModes.Parse(bots)); // "off" | "group" | "company" | "race", whatever came in

    // ponytail: RoadId is assumed to contain no commas or newlines (CSV is not quoted).
    static string ToCsv(RideSample s) => string.Join(',',
        s.Utc.ToString("O", Inv), s.PowerW.ToString(Inv), D(s.CadenceRpm), s.HeartRate?.ToString(Inv) ?? "",
        D(s.SpeedMps), D(s.DistanceM), D(s.AltitudeM), D(s.Lat), D(s.Lon), s.BalanceLeftPct is { } b ? D(b) : "",
        s.RoadId, D(s.RoadOffsetM), s.Dir.ToString(Inv));

    static void ParseHeader(string line, ref string routeId, ref double length, ref bool simulated, ref string bots, List<(double, double?)> turns)
    {
        const NumberStyles N = NumberStyles.Float;
        foreach (var part in line.TrimStart('#').Split(';'))
        {
            var kv = part.Split('=', 2);
            if (kv.Length != 2) continue;
            if (kv[0] == "route") routeId = kv[1];
            else if (kv[0] == "length" && double.TryParse(kv[1], N, Inv, out var l)) length = l;
            else if (kv[0] == "simulated") simulated = kv[1] == "true";
            else if (kv[0] == "bots") bots = Flag(kv[1]);
            else if (kv[0] == "leave" && double.TryParse(kv[1], N, Inv, out var at)) turns.Add((at, null));
            else if (kv[0] == "rejoin" && kv[1].Split(',') is [var a, var b]
                && double.TryParse(a, N, Inv, out var ride) && double.TryParse(b, N, Inv, out var route)) turns.Add((ride, route));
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
