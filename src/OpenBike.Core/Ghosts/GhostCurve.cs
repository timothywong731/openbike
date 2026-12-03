using OpenBike.Core.Rides;

namespace OpenBike.Core.Ghosts;

/// <summary>A past ride as distance-over-time (piecewise linear), used to replay a ghost.</summary>
public sealed class GhostCurve {
  readonly double[] _t, _d;
  public double DurationS => _t[^1];
  public double LengthM => _d[^1];

  public GhostCurve(IReadOnlyList<double> timeS, IReadOnlyList<double> distanceM) {
    if (timeS.Count != distanceM.Count || timeS.Count < 2) throw new ArgumentException("Need at least two matching points");
    for (int i = 0; i < timeS.Count; i++) {
      if (!double.IsFinite(timeS[i]) || !double.IsFinite(distanceM[i])) throw new ArgumentException("Non-finite value");
      if (i > 0 && timeS[i] <= timeS[i - 1]) throw new ArgumentException("Time must strictly increase");
      if (i > 0 && distanceM[i] < distanceM[i - 1]) throw new ArgumentException("Distance must not decrease");
    }
    _t = timeS.ToArray(); _d = distanceM.ToArray();
  }

  static double Lerp(double x, double x0, double x1, double y0, double y1) => y0 + (x - x0) / (x1 - x0) * (y1 - y0);

  public double DistanceAt(double tS) {
    if (tS <= _t[0]) return _d[0];
    if (tS >= DurationS) return LengthM;
    int i = Array.BinarySearch(_t, tS);
    if (i >= 0) return _d[i];
    i = ~i; // first index with t > tS
    return Lerp(tS, _t[i - 1], _t[i], _d[i - 1], _d[i]);
  }

  public double TimeAt(double dM) {
    if (dM <= 0) return 0;
    dM = Math.Min(dM, LengthM);
    int i = Array.FindIndex(_d, x => x >= dM); // ponytail: linear scan, binary search if called per frame on huge curves
    if (i < 0) i = _d.Length - 1;
    if (i == 0) return _t[0];
    return _d[i] == dM ? _t[i] : Lerp(dM, _d[i - 1], _d[i], _t[i - 1], _t[i]);
  }

  public double DepartAt(double dM) {
    if (dM < _d[0]) return _t[0];
    if (dM >= LengthM) return DurationS;
    int j = Array.FindLastIndex(_d, x => x <= dM); // d[j+1] > dM
    return Lerp(dM, _d[j], _d[j + 1], _t[j], _t[j + 1]);
  }

  public GhostCurve Slice(double fromM, double toM) {
    double t0 = DepartAt(fromM), t1 = TimeAt(toM);
    if (!(t1 > t0)) throw new ArgumentException("Empty slice");
    // Rebased on fromM, not on DistanceAt(t0): a ride whose first record is already moving (or float error) must not leave the slice short.
    var ts = new List<double> { 0 }; var ds = new List<double> { Math.Max(0, DistanceAt(t0) - fromM) };
    for (int i = 0; i < _t.Length; i++)
      if (_t[i] > t0 && _t[i] < t1) { ts.Add(_t[i] - t0); ds.Add(Math.Max(ds[^1], _d[i] - fromM)); }
    ts.Add(t1 - t0); ds.Add(Math.Max(ds[^1], DistanceAt(t1) - fromM));
    return new GhostCurve(ts, ds);
  }

  /// <summary>This ride (ride distance over time) as route progress over time, through its on-route spans: progress waits where the
  /// rider left the route until they rejoin. The exact leave and rejoin points are added, so a lap that ends or starts at one is timed
  /// as the ride timed it.</summary>
  internal GhostCurve OnRoute(IReadOnlyList<RouteSpan> spans, double lapM) {
    var pts = _t.Select((t, i) => (T: t, D: RouteSpan.ProgressAt(spans, _d[i], lapM))).ToList();
    foreach (var s in spans)
      foreach (var m in (double[])[s.RideStartM, s.RideEndM]) pts.Add((TimeAt(m), RouteSpan.ProgressAt(spans, m, lapM)));
    pts.Sort();
    var ts = new List<double>(); var ds = new List<double>();
    foreach (var (t, d) in pts)
      if (ts.Count > 0 && t <= ts[^1]) ds[^1] = Math.Max(ds[^1], d);
      else { ts.Add(t); ds.Add(ds.Count > 0 ? Math.Max(ds[^1], d) : d); }
    return new GhostCurve(ts, ds);
  }

  /// <summary>Null when the ride has fewer than two usable records (too short to have a lap); a corrupt file throws FormatException.</summary>
  public static GhostCurve? FromFit(Stream fit) {
    var rows = FitRecordReader.ReadDistance(fit);
    var ts = new List<double>(); var ds = new List<double>();
    foreach (var (t, d) in rows) {
      if (ts.Count == 0) { ts.Add(0); ds.Add(d); continue; }
      double rt = (double)t - rows[0].TimestampS;
      if (rt <= ts[^1] || d < ds[^1]) continue;
      ts.Add(rt); ds.Add(d);
    }
    return ts.Count < 2 ? null : new GhostCurve(ts, ds);
  }
}
