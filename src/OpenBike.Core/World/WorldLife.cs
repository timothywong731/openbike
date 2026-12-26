using System.Numerics;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Session;

namespace OpenBike.Core.World;

/// <summary>How much sky, route dressing and people a World detail setting (AppSettings.WorldDetail) draws.</summary>
/// <param name="Walkers">People on the footpaths and pavements (pairs count two), raised in 1.5: London's streets looked empty.</param>
/// <param name="Spectators">The crowd at the start/finish gantry.</param>
/// <param name="Oncoming">Cars driving the oncoming lane round the rider.</param>
/// <param name="Parked">Cars parked at the left kerb.</param>
/// <param name="Distant">Cars on the distant roads (Marylebone Road, Park Road).</param>
/// <param name="BotRigs">Computer riders drawn with the full rider rig (the nearest); the rest are instanced (BotRiders).</param>
public sealed record WorldDetailLevel(int Clouds, int Flocks, bool Banners, int Walkers, int Spectators, int Oncoming, int Parked, int Distant, int BotRigs) {
  /// <summary>The setting's values, in the menu's order.</summary>
  public static readonly string[] Names = ["Low", "Medium", "High", "Ultra"];
  public const int High = 2;

  /// <summary>Index into Names of a setting (trimmed, any case); unknown or missing is High, the default. The setting is also the
  /// Graphics preset (GraphicsPreset.For).</summary>
  public static int IndexOf(string? setting) {
    var i = Array.FindIndex(Names, n => string.Equals(n, setting?.Trim(), StringComparison.OrdinalIgnoreCase));
    return i < 0 ? High : i;
  }

  public static WorldDetailLevel For(string? setting) => IndexOf(setting) switch {
    0 => new(15, 1, false, 20, 12, 3, 6, 10, 2),
    1 => new(25, 3, true, 40, 24, 5, 9, 15, 4),
    3 => new(50, 5, true, 90, 40, 8, 12, 20, 6), // Ultra: High's life, a fuller sky
    _ => new(40, 5, true, 70, 40, 8, 12, 20, 6),
  };
}

/// <summary>Clouds drift with the wind and wrap round a square box that follows the camera. They shrink to nothing near its edge, so a
/// wrap never pops into view.</summary>
public static class CloudDrift {
  public const double HalfBoxM = 1500, FadeM = 300, SpeedMps = 2;

  /// <summary>x wrapped into [centre - half, centre + half).</summary>
  public static double Wrap(double x, double centre, double half = HalfBoxM) {
    var r = (x - centre + half) % (2 * half);
    return centre - half + (r < 0 ? r + 2 * half : r);
  }

  /// <summary>1 inside the box, easing to 0 over the last FadeM before its edge (dx, dz from the box centre).</summary>
  public static double EdgeScale(double dx, double dz, double half = HalfBoxM, double fade = FadeM) {
    var t = Math.Clamp((half - Math.Max(Math.Abs(dx), Math.Abs(dz))) / fade, 0, 1);
    return t * t * (3 - 2 * t);
  }
}

/// <summary>One bird: position in the local frame (WorldFrame.ToLocal: x east, y up, z south), unit direction of flight, its flock, and
/// whether the flock is gliding (wings held still).</summary>
public readonly record struct Bird(Vector3 Position, Vector3 Forward, int Flock, bool Gliding);

/// <summary>Flocks circling tree clusters on a Lissajous orbit (an x:z ellipse at 1:1, the altitude bobbing at 2:1) with per-bird jitter.
/// Every 45-120 s a flock glides straight to another cluster near the camera, wings still. Pure: a seeded Random, time advanced by Tick.</summary>
public sealed class BirdFlocks {
  public const float MinAltM = 25, MaxAltM = 60;
  const float MinRadiusM = 20, MaxRadiusM = 45, SpreadM = 6, SpreadYM = 1.5f, JitterM = 1.2f, BobM = 4, SpeedMps = 9, GlideSpeedMps = 10;
  const double RampS = 4, MinGapS = 45, MaxGapS = 120, MinHopM = 80;
  const int GlideChoices = 6;
  /// <summary>How far a circling bird gets from its cluster, horizontally: orbit radius + place in the flock + jitter.</summary>
  public const float MaxReachM = MaxRadiusM + SpreadM + JitterM;

  sealed class Flock {
    public int Home, From;            // gliding from From to Home while GlideS >= 0
    public double GlideS = -1, GlideLenS, NextGlideS;
    public float R, K, Alt, Omega, Phase, BobPhase;
    public Vector3[] Off = [], JitF = [], JitP = []; // per bird: place in the flock, jitter frequencies and phases
  }

  readonly Vector3[] _c;
  readonly Random _rng;
  readonly List<Flock> _f = [];
  readonly List<Bird> _birds = [];
  double _t;

  public IReadOnlyList<Bird> Birds => _birds;
  /// <summary>Each flock's cluster index (the destination while it glides).</summary>
  public IReadOnlyList<int> Homes => _f.ConvertAll(f => f.Home);

  /// <param name="clusters">Tree clusters, local frame, y = ground height.</param>
  /// <param name="near">Where the camera is: flocks start at, and later glide to, clusters near it.</param>
  public BirdFlocks(IReadOnlyList<Vector3> clusters, int flocks, Vector3 near, Random rng) {
    _c = clusters.ToArray(); _rng = rng;
    if (_c.Length == 0) return;
    var pool = Nearest(near, flocks * 2).OrderBy(_ => rng.Next()).ToArray();
    const float margin = BobM + SpreadYM + JitterM; // keeps every bird inside the altitude band
    for (var i = 0; i < flocks; i++) {
      var n = rng.Next(6, 13);
      var r = Rand(MinRadiusM, MaxRadiusM);
      var f = new Flock {
        Home = pool[i % pool.Length], R = r, K = Rand(0.6f, 1), Alt = Rand(MinAltM + margin, MaxAltM - margin),
        Omega = SpeedMps / r * (rng.Next(2) == 0 ? 1 : -1), Phase = Rand(0, MathF.Tau), BobPhase = Rand(0, MathF.Tau), NextGlideS = Gap(),
        Off = new Vector3[n], JitF = new Vector3[n], JitP = new Vector3[n],
      };
      f.From = f.Home;
      for (var j = 0; j < n; j++) {
        var a = Rand(0, MathF.Tau); var d = SpreadM * MathF.Sqrt(Rand(0, 1));
        f.Off[j] = new Vector3(d * MathF.Cos(a), Rand(-SpreadYM, SpreadYM), d * MathF.Sin(a));
        f.JitF[j] = new Vector3(Rand(0.4f, 1.1f), Rand(0.4f, 1.1f), Rand(0.4f, 1.1f));
        f.JitP[j] = new Vector3(Rand(0, MathF.Tau), Rand(0, MathF.Tau), Rand(0, MathF.Tau));
      }
      _f.Add(f);
    }
    Update();
  }

  public void Tick(double dtS, Vector3 near) {
    _t += dtS;
    foreach (var f in _f) {
      if (f.GlideS >= 0 && (f.GlideS += dtS) >= f.GlideLenS) { f.GlideS = -1; f.From = f.Home; f.NextGlideS = _t + Gap(); }
      if (f.GlideS >= 0 || _t < f.NextGlideS) continue;
      var hops = Nearest(near, GlideChoices).Where(k => Flat(_c[k] - _c[f.Home]).Length() >= MinHopM).ToArray();
      if (hops.Length == 0) { f.NextGlideS = _t + Gap(); continue; }
      f.From = f.Home; f.Home = hops[_rng.Next(hops.Length)];
      f.GlideS = 0; f.GlideLenS = Math.Max(Flat(_c[f.Home] - _c[f.From]).Length() / GlideSpeedMps, 2 * RampS);
    }
    Update();
  }

  void Update() {
    _birds.Clear();
    for (var i = 0; i < _f.Count; i++)
      for (var j = 0; j < _f[i].Off.Length; j++) {
        var p = Pos(_f[i], j, _t);
        var v = Pos(_f[i], j, _t + 0.05) - p;
        _birds.Add(new Bird(p, v.LengthSquared() > 1e-8f ? Vector3.Normalize(v) : -Vector3.UnitZ, i, _f[i].GlideS >= 0));
      }
  }

  // The orbit shrinks into the flock's centre over RampS as a glide starts and grows back as it ends; the centre eases between the clusters.
  Vector3 Pos(Flock f, int j, double t) {
    float w = 1, s = 1;
    if (f.GlideS >= 0) {
      var g = Math.Min(t - _t + f.GlideS, f.GlideLenS);
      w = 1 - (float)Math.Clamp(Math.Min(g, f.GlideLenS - g) / RampS, 0, 1); // 1 at both ends, 0 mid-glide
      var u = (float)(g / f.GlideLenS); s = u * u * (3 - 2 * u);
    }
    var centre = Vector3.Lerp(_c[f.From], _c[f.Home], s);
    var th = f.Omega * (float)t + f.Phase;
    var orbit = new Vector3(f.R * MathF.Cos(th), BobM * MathF.Sin(2 * th + f.BobPhase), f.K * f.R * MathF.Sin(th)) * w;
    var jf = f.JitF[j] * (float)t + f.JitP[j];
    var jitter = new Vector3(MathF.Sin(jf.X), MathF.Sin(jf.Y), MathF.Sin(jf.Z)) * JitterM;
    return centre + new Vector3(0, f.Alt, 0) + orbit + f.Off[j] + jitter;
  }

  int[] Nearest(Vector3 p, int k) =>
    Enumerable.Range(0, _c.Length).OrderBy(i => Flat(_c[i] - p).LengthSquared()).Take(Math.Max(1, k)).ToArray();

  static Vector2 Flat(Vector3 v) => new(v.X, v.Z);
  float Rand(float lo, float hi) => lo + (float)_rng.NextDouble() * (hi - lo);
  double Gap() => MinGapS + _rng.NextDouble() * (MaxGapS - MinGapS);
}

/// <summary>A polyline of [e, n, ...] points, measured along its length (open: distances clamp at the ends).</summary>
public sealed class Polyline {
  readonly double[][] _p;
  readonly double[] _cum;

  public Polyline(double[][] points) {
    _p = points; _cum = new double[points.Length];
    for (var i = 1; i < points.Length; i++) _cum[i] = _cum[i - 1] + Math.Sqrt(Math.Pow(points[i][0] - points[i - 1][0], 2) + Math.Pow(points[i][1] - points[i - 1][1], 2));
  }

  public double LengthM => _cum.Length == 0 ? 0 : _cum[^1];

  public (double E, double N) At(double d) {
    if (_p.Length == 1) return (_p[0][0], _p[0][1]);
    d = Math.Clamp(d, 0, LengthM);
    var i = Array.BinarySearch(_cum, d);
    if (i < 0) i = ~i - 1;
    i = Math.Clamp(i, 0, _p.Length - 2);
    var seg = _cum[i + 1] - _cum[i]; var t = seg > 0 ? (d - _cum[i]) / seg : 0;
    return (_p[i][0] + (_p[i + 1][0] - _p[i][0]) * t, _p[i][1] + (_p[i + 1][1] - _p[i][1]) * t);
  }

  /// <summary>How far the line turns (radians, 0..π) between the chords d-w to d and d to d+w: about 0 on a straight.</summary>
  public double TurnRad(double d, double w) {
    var (ae, an) = At(d - w); var (be, bn) = At(d); var (ce, cn) = At(d + w);
    var turn = Math.Atan2(ce - be, cn - bn) - Math.Atan2(be - ae, bn - an);
    return Math.Abs(Math.IEEERemainder(turn, 2 * Math.PI));
  }
}

/// <summary>The start/finish gantry's board, mirroring the HUD: READY before a race (it starts on the first pedal stroke, so there is no
/// countdown), GO as it starts (the HUD's "GO!" banner), LAP n/N in a race or LAP n otherwise, and FINISH once the race is over.</summary>
public static class GantryBoard {
  const double GoS = 3;
  sealed record Lap(int N, int Of, string Text);
  static Lap _lap = new(0, 0, "");

  /// <summary>Called every frame: the lap text is made only when the lap changes (one reference swap, safe across threads).</summary>
  public static string Text(RideSnapshot s) => s.Race switch {
    { Phase: RacePhase.Waiting } => "READY",
    { Phase: RacePhase.Finished } => "FINISH",
    { ElapsedS: < GoS } => "GO",
    { } r => LapText(r.Lap, r.Laps),
    null => LapText(s.Lap, 0),
  };

  static string LapText(int n, int of) {
    var l = _lap;
    if (l.N != n || l.Of != of) _lap = l = new(n, of, of > 0 ? $"LAP {n}/{of}" : $"LAP {n}");
    return l.Text;
  }
}

/// <summary>Where a network route's start/finish gantry stands. A network route starts at a junction: the road the rider comes in on can
/// arrive from another way, and other roads pass beside the line. So the arch stands BackM back along the route, across the road the
/// rider comes in on, its pillars' centres PillarOutM outside that road's kerbs (as M5a's); while a pillar would stand on any network
/// road's carriageway (within its half-width + PillarHalfM of its centreline), it narrows to TightOutM, then steps back StepM at a time,
/// up to MaxBackM. An out-and-back route comes in on its first road, ridden back, so its arch stands over the road it starts on, facing
/// the finish. The crowd stands along the arch's straight line (At), so its two sides never cross over. Null when nowhere fits.</summary>
public static class GantryPlacement {
  public const double BackM = 3, StepM = 1, MaxBackM = 60, PillarOutM = 1, TightOutM = 0.4, PillarHalfM = 0.35;

  /// <summary>The arch: its centre (BNG, H the road's height), the way riders come through it (bearing), from its centre to each pillar's
  /// centre, the width of the road under it, and how far back along the route from the line it stands.</summary>
  public readonly record struct Arch(double E, double N, double H, double HeadingRad, double HalfSpanM, double RoadWidthM, double BackM) {
    /// <summary>The point <paramref name="along"/> metres ahead (in HeadingRad) and <paramref name="left"/> metres to the left of the centre.</summary>
    public (double E, double N) At(double along, double left) =>
      (E + Math.Sin(HeadingRad) * along - Math.Cos(HeadingRad) * left, N + Math.Cos(HeadingRad) * along + Math.Sin(HeadingRad) * left);
  }

  public static Arch? For(RouteTrack track) {
    var line = track.Sample(track.LengthM);
    var near = new List<(double Ae, double An, double Be, double Bn, double Clear)>(); // the network's segments near the line
    foreach (var e in track.Graph.Edges.Values)
      for (var i = 0; i + 1 < e.Points.Count; i++) {
        TrackSample a = e.Points[i], b = e.Points[i + 1];
        if (Math.Min(double.Hypot(a.E - line.E, a.N - line.N), double.Hypot(b.E - line.E, b.N - line.N)) < MaxBackM + 50)
          near.Add((a.E, a.N, b.E, b.N, e.WidthM / 2 + PillarHalfM));
      }
    bool Clear((double E, double N) p) => near.TrueForAll(s => Dist(p.E, p.N, s.Ae, s.An, s.Be, s.Bn) >= s.Clear);
    for (var back = BackM; back <= MaxBackM; back += StepM) {
      var s = track.Sample(track.Plan.Loop ? -back : track.LengthM - back);
      var w = track.Graph.Edges[s.RoadId].WidthM;
      foreach (var outM in (ReadOnlySpan<double>)[PillarOutM, TightOutM]) {
        var arch = new Arch(s.E, s.N, s.H, s.HeadingRad, w / 2 + outM, w, back);
        if (Clear(arch.At(0, arch.HalfSpanM)) && Clear(arch.At(0, -arch.HalfSpanM))) return arch;
      }
    }
    return null;
  }

  static double Dist(double pe, double pn, double ae, double an, double be, double bn) {
    double dx = be - ae, dn = bn - an, len2 = dx * dx + dn * dn;
    var t = len2 > 0 ? Math.Clamp(((pe - ae) * dx + (pn - an) * dn) / len2, 0, 1) : 0;
    return double.Hypot(ae + dx * t - pe, an + dn * t - pn);
  }
}
