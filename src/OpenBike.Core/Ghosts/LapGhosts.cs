using OpenBike.Core.Diagnostics;

namespace OpenBike.Core.Ghosts;

public enum GhostReplay { PersonalBest, MostRecent, Both, Off }
/// <param name="DistanceM">Absolute along the route.</param>
public sealed record GhostView(string Label, double DistanceM, double? GapS);
/// <param name="DeltaVsPbS">Versus the PB that stood before this lap; null if there was no prior lap.</param>
public sealed record LapEvent(int Lap, double TimeS, double? DeltaVsPbS, int Rank);

public static class GhostReplays {
  /// <summary>Case-insensitive name; null/blank/unknown gives <paramref name="fallback"/> (unknown is logged).</summary>
  public static GhostReplay Parse(string? s, GhostReplay fallback = GhostReplay.PersonalBest) {
    if (string.IsNullOrWhiteSpace(s)) return fallback;
    foreach (var p in Enum.GetValues<GhostReplay>()) if (p.ToString().Equals(s.Trim(), StringComparison.OrdinalIgnoreCase)) return p;
    DiagLog.Write($"unknown ghost replay '{s}', using {fallback}");
    return fallback;
  }

  /// <summary>Lap event for lap <paramref name="lap"/> of <paramref name="timeS"/>, against the index and the earlier laps of the same ride.</summary>
  internal static LapEvent MakeEvent(int lap, double timeS, GhostIndex index, IReadOnlyList<double> earlier) {
    double? pb = index.Best(1)?.TimeS;
    foreach (var e in earlier) if (pb is null || e < pb) pb = e;
    return new LapEvent(lap, timeS, pb is double p ? timeS - p : null, index.Rank(1, timeS) + earlier.Count(e => e < timeS));
  }
}

/// <summary>Free-ride lap ghosts: each lap replays the PB lap and/or the previous lap, and completing a lap yields a LapEvent.
/// Distances are route progress: off the route it waits where the rider left, so a lap with a detour in it ends back on the route.</summary>
public sealed class LapGhosts {
  readonly GhostReplay _mode; readonly double _lapM; readonly GhostIndex _index;
  readonly List<double> _t = new(), _d = new();            // this ride's trace since departure
  readonly List<(double TimeS, GhostCurve? Curve)> _laps = new();
  bool _started; double _lapStart;
  (double TimeS, GhostCurve Curve)? _idxPb, _pb; GhostCurve? _prev;

  public LapGhosts(GhostReplay mode, double lapLengthM, GhostIndex index) {
    if (!(lapLengthM > 0)) throw new ArgumentOutOfRangeException(nameof(lapLengthM));
    _mode = mode; _lapM = lapLengthM; _index = index;
    if (index.Best(1) is { } b) _idxPb = (b.TimeS, index.Curve(b));
    Refresh();
  }

  public (IReadOnlyList<GhostView> Ghosts, LapEvent? Completed, double LapElapsedS) Tick(double rideTimeS, double distanceM, double cadenceRpm) {
    if (!double.IsFinite(rideTimeS) || !double.IsFinite(distanceM)) return (Views(0, 0), null, 0);
    if (!_started) {
      if (cadenceRpm <= 0) return (Views(0, distanceM), null, 0);
      _started = true; _lapStart = rideTimeS; _t.Add(rideTimeS); _d.Add(distanceM);
      return (Views(0, distanceM), null, 0);
    }
    double t0 = _t[^1], d0 = _d[^1], t1 = rideTimeS, d1 = Math.Max(distanceM, d0);
    if (t1 <= t0) return (Views(t0 - _lapStart, d0), null, t0 - _lapStart);
    _t.Add(t1); _d.Add(d1);
    LapEvent? done = null;
    for (int k = _laps.Count + 1; k * _lapM <= d1; k++) {
      double tc = t0 + (k * _lapM - d0) / (d1 - d0) * (t1 - t0), lapT = tc - _lapStart;
      done = GhostReplays.MakeEvent(k, lapT, _index, _laps.Select(l => l.TimeS).ToList());
      GhostCurve? c = null;
      try { c = new GhostCurve(_t, _d).Slice((k - 1) * _lapM, k * _lapM); } catch (ArgumentException ex) { DiagLog.Write($"lap {k} ghost curve dropped: {ex.Message}"); } // ponytail: rebuilt once per lap; fine for hour-long rides
      _laps.Add((lapT, c)); _lapStart = tc;
    }
    // Waiting on a lap line (off route: the rider left there): the lap starts when they set off from it, as GhostIndex times it.
    if (_laps.Count > 0 && d1 == _laps.Count * _lapM) _lapStart = t1;
    if (done != null) Refresh();
    return (Views(t1 - _lapStart, d1), done, t1 - _lapStart);
  }

  void Refresh() {
    _pb = _idxPb;
    foreach (var (time, c) in _laps) if (c != null && (_pb is null || time < _pb.Value.TimeS)) _pb = (time, c);
    _prev = _laps.Count > 0 ? _laps[^1].Curve : null;
    if (_prev is null && _index.MostRecent(1) is { } m) _prev = _index.Curve(m);
  }

  IReadOnlyList<GhostView> Views(double elapsed, double distance) {
    if (_mode == GhostReplay.Off) return [];
    double off = _laps.Count * _lapM;
    var list = new List<GhostView>(2);
    void Add(string label, GhostCurve? c) {
      if (c != null) list.Add(new GhostView(label, off + c.DistanceAt(elapsed), elapsed - c.TimeAt(distance - off)));
    }
    if (_mode is GhostReplay.PersonalBest or GhostReplay.Both) Add("PB", _pb?.Curve);
    if (_mode is GhostReplay.MostRecent or GhostReplay.Both) Add("PREV", _prev);
    return list;
  }
}
