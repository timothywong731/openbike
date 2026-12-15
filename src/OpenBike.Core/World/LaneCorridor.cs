using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>One step of the lane corridor, in the game's frame (x east, y up, z south). (X, Z) is the centreline point mid-step and
/// (DirX, DirZ) the unit direction of travel; the box runs HalfLengthM either way along it and from FromRightM to ToLeftM across it,
/// measured to the left (the rider's side: left of (DirX, DirZ) is (DirZ, -DirX)). Its floor is the road surface: Y at the centre,
/// rising Grade metres per metre along. AtM: the step's centre, metres along the centreline.</summary>
public readonly record struct OrientedBox(double X, double Z, double DirX, double DirZ, double HalfLengthM, double FromRightM, double ToLeftM,
    double AtM, double Y = 0, double Grade = 0) {
  /// <summary>(along, left, up) of a game-frame point: along and left from the centre, up from the road surface under it.</summary>
  public Vector3 Local(Vector3 p) {
    double dx = p.X - X, dz = p.Z - Z, u = dx * DirX + dz * DirZ;
    return new((float)u, (float)(dx * DirZ - dz * DirX), (float)(p.Y - (Y + Grade * u)));
  }
}

/// <summary>The owner's lane rule as geometry: the corridor from 0.4 m right of a route's centreline to 1.9 m left of it, 0.15-2.3 m
/// above the road, is clear of every static scenery mesh (the lane check walks 1.9 m either side of every rideable road: both ways, and
/// the bots' line on it). Boxes walks a centreline; Hits tests triangles against one box.</summary>
public static class LaneCorridor {
  /// <summary>The corridor's floor and ceiling above the road surface: a kerb under MinH and a canopy over MaxH are legal.</summary>
  public const double MinH = 0.15, MaxH = 2.3;
  /// <summary>Each box reaches this share of a step past both its ends, so the outside of a bend has no gap between two steps.</summary>
  const double Overlap = 0.25;
  /// <summary>A turn sharper than this between two steps (or at a vertex of the line) gets a fan of boxes round its joint, this far apart:
  /// the overlap alone leaves the outside of a sharp turn open.</summary>
  static readonly double FanRad = 15 * Math.PI / 180;
  const float Eps = 1e-3f; // touching the corridor's skin (a kerb top at exactly 0.15 m) is not an intrusion

  /// <summary>Boxes every <paramref name="stepM"/> metres along the centreline (game-frame x, z), and a fan of them round every joint
  /// that turns more than 15 degrees. Their Y and Grade are 0: the caller sets them from the road (<c>box with { Y = …, Grade = … }</c>).</summary>
  public static IEnumerable<OrientedBox> Boxes(IReadOnlyList<(double x, double z)> centreline, double fromRightM = -0.4, double toLeftM = 1.9,
      double stepM = 1.0) {
    if (stepM <= 0) throw new ArgumentOutOfRangeException(nameof(stepM));
    // Points every stepM of arc length, every vertex the line turns sharply at, and the end; then one box per chord between them.
    var pts = new List<(double x, double z, double at)>();
    double at = 0, next = 0;
    for (var i = 0; i + 1 < centreline.Count; i++) {
      var (a, b) = (centreline[i], centreline[i + 1]);
      var len = double.Hypot(b.x - a.x, b.z - a.z);
      for (; next <= at + len; next += stepM) { var t = len > 0 ? (next - at) / len : 0; pts.Add((a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t, next)); }
      at += len;
      if (i + 2 < centreline.Count && Math.Abs(Turn((b.x - a.x, b.z - a.z), (centreline[i + 2].x - b.x, centreline[i + 2].z - b.z))) > FanRad
          && at - pts[^1].at > 1e-6) pts.Add((b.x, b.z, at));
    }
    if (centreline.Count > 0 && (pts.Count == 0 || at - pts[^1].at > 1e-6)) pts.Add((centreline[^1].x, centreline[^1].z, at));
    (double x, double z)? last = null;
    for (var i = 0; i + 1 < pts.Count; i++) {
      var (a, b) = (pts[i], pts[i + 1]);
      var len = double.Hypot(b.x - a.x, b.z - a.z);
      if (len < 1e-6) continue;
      var dir = ((b.x - a.x) / len, (b.z - a.z) / len);
      // the outside of a sharp joint: boxes on the joint, turning from the last step's way to this one's at most FanRad apart
      if (last is { } d0 && Turn(d0, dir) is var turn && Math.Abs(turn) > FanRad)
        for (int k = 1, n = (int)Math.Ceiling(Math.Abs(turn) / FanRad); k < n; k++) {
          var (c, s) = (Math.Cos(turn * k / n), Math.Sin(turn * k / n));
          yield return new OrientedBox(a.x, a.z, d0.x * c - d0.z * s, d0.x * s + d0.z * c, stepM / 2 + stepM * Overlap, fromRightM, toLeftM, a.at);
        }
      yield return new OrientedBox((a.x + b.x) / 2, (a.z + b.z) / 2, dir.Item1, dir.Item2, len / 2 + stepM * Overlap, fromRightM, toLeftM, (a.at + b.at) / 2);
      last = dir;
    }
  }

  /// <summary>How far into each road a junction turn is walked (LaneCheck, LaneGuard).</summary>
  public const double TurnM = 6;

  /// <summary>Every turn at every node between two of its roads, as the lane rule walks it: TurnM in on one edge, TurnM out on the
  /// other (BNG points, ordered along the turn), named turn:{node}:{a}>{b}. The lane check and the placement guard share it.</summary>
  public static IEnumerable<(string Name, List<TrackSample> Points)> Turns(IEnumerable<GraphEdge> edges, double turnM = TurnM) {
    // the points within turnM of an edge's end, ordered towards it
    static IEnumerable<TrackSample> Into(GraphEdge e, bool atTo, double turnM) {
      IReadOnlyList<TrackSample> pts = atTo ? e.Points : [.. e.Points.Reverse()];
      var from = pts.Count - 1;
      for (var d = 0.0; from > 0 && d < turnM; from--) d += double.Hypot(pts[from].E - pts[from - 1].E, pts[from].N - pts[from - 1].N);
      return pts.Skip(from);
    }
    var ends = new Dictionary<string, List<(GraphEdge E, bool AtTo)>>();
    foreach (var e in edges)
      foreach (var (node, atTo) in new[] { (e.From, false), (e.To, true) }) {
        if (!ends.TryGetValue(node, out var l)) ends[node] = l = [];
        l.Add((e, atTo));
      }
    foreach (var (node, l) in ends)
      for (var i = 0; i < l.Count; i++)
        for (var j = i + 1; j < l.Count; j++)
          yield return ($"turn:{node}:{l[i].E.Id}>{l[j].E.Id}", [.. Into(l[i].E, l[i].AtTo, turnM).Concat(Into(l[j].E, l[j].AtTo, turnM).Reverse())]);
  }

  /// <summary>The signed angle from way a to way b (x, z), radians.</summary>
  static double Turn((double x, double z) a, (double x, double z) b) => Math.Atan2(a.x * b.z - a.z * b.x, a.x * b.x + a.z * b.z);

  /// <summary>Does any triangle (three game-frame vertices each) reach into the box between minH and maxH above the road?</summary>
  public static bool Hits(OrientedBox box, ReadOnlySpan<Vector3> triangles, double minH = MinH, double maxH = MaxH) =>
    FirstHit(box, triangles, minH, maxH) >= 0;

  /// <summary>The first triangle (its index: vertices 3i..3i+2) that reaches into the box, else -1.</summary>
  public static int FirstHit(OrientedBox box, ReadOnlySpan<Vector3> triangles, double minH = MinH, double maxH = MaxH) {
    // In the box's (along, left, up) frame the box is axis-aligned (Local is affine, so triangles stay triangles): a separating-axis test.
    var c = new Vector3(0, (float)(box.FromRightM + box.ToLeftM) / 2, (float)(minH + maxH) / 2);
    var e = new Vector3((float)box.HalfLengthM, (float)(box.ToLeftM - box.FromRightM) / 2, (float)(maxH - minH) / 2) - new Vector3(Eps);
    for (var i = 0; i + 2 < triangles.Length; i += 3)
      if (Overlaps(box.Local(triangles[i]) - c, box.Local(triangles[i + 1]) - c, box.Local(triangles[i + 2]) - c, e)) return i / 3;
    return -1;
  }

  /// <summary>Triangle (v0, v1, v2) against the box of half extents e at the origin: the box's three axes, the triangle's normal and the nine
  /// edge-cross-axis directions; overlapping unless one of them separates them.</summary>
  static bool Overlaps(Vector3 v0, Vector3 v1, Vector3 v2, Vector3 e) {
    if (Math.Max(v0.X, Math.Max(v1.X, v2.X)) < -e.X || Math.Min(v0.X, Math.Min(v1.X, v2.X)) > e.X) return false;
    if (Math.Max(v0.Y, Math.Max(v1.Y, v2.Y)) < -e.Y || Math.Min(v0.Y, Math.Min(v1.Y, v2.Y)) > e.Y) return false;
    if (Math.Max(v0.Z, Math.Max(v1.Z, v2.Z)) < -e.Z || Math.Min(v0.Z, Math.Min(v1.Z, v2.Z)) > e.Z) return false;
    Vector3 f0 = v1 - v0, f1 = v2 - v1, f2 = v0 - v2;
    if (Separates(Vector3.Cross(f0, f2), v0, v1, v2, e)) return false; // the triangle's plane
    foreach (var f in (ReadOnlySpan<Vector3>)[f0, f1, f2])
      if (Separates(new(0, -f.Z, f.Y), v0, v1, v2, e) || Separates(new(f.Z, 0, -f.X), v0, v1, v2, e) || Separates(new(-f.Y, f.X, 0), v0, v1, v2, e))
        return false;
    return true;
  }

  static bool Separates(Vector3 axis, Vector3 v0, Vector3 v1, Vector3 v2, Vector3 e) {
    float p0 = Vector3.Dot(axis, v0), p1 = Vector3.Dot(axis, v1), p2 = Vector3.Dot(axis, v2);
    var r = e.X * Math.Abs(axis.X) + e.Y * Math.Abs(axis.Y) + e.Z * Math.Abs(axis.Z);
    return Math.Min(p0, Math.Min(p1, p2)) > r || Math.Max(p0, Math.Max(p1, p2)) < -r;
  }

  /// <summary>The root nodes of the things that move, by their exact names: the rider, the bots, the ghosts, traffic, walkers (the
  /// Palace's gate visitors too), the crowd and the sky. The lane check reads static scenery only.</summary>
  static readonly HashSet<string> Dynamic = ["Rider", "BotRiders", "Ghosts", "Traffic", "Walkers", "Crowd", "SkyLife"];

  /// <summary>Is the node at this path, or one of its ancestors, the root of a moving group?</summary>
  public static bool IsDynamic(string nodePath) => nodePath.Split('/').Any(Dynamic.Contains);
}
