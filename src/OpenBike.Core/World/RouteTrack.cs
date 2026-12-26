namespace OpenBike.Core.World;

public readonly record struct TrackSample(double E, double N, double H, double Lat, double Lon,
    double HeadingRad, string RoadId, double RoadOffsetM, int Dir);

/// <summary>Rideable path: a route plan laid out end to end over the road graph (in a single-loop world, its one edge).
/// Distances wrap on loops and clamp at each end on open routes.</summary>
public sealed class RouteTrack
{
    readonly record struct Pt(double E, double N, double H, double Lat, double Lon, string Road, double RoadOff, int Dir);

    readonly Pt[] _pts;
    readonly double[] _cum; // _cum[i] = distance of point i from point 0; _cum[^1] = LengthM (closing leg)
    readonly double _startOffset;

    public string RouteId { get; }
    public string Name { get; }
    public double LengthM { get; }
    public double TotalClimbM { get; }

    public RoadGraph Graph { get; }
    public RoutePlan Plan { get; }

    RouteTrack(RoadGraph graph, RoutePlan plan, Pt[] pts, double startOffset)
    {
        Graph = graph; Plan = plan; RouteId = plan.Id; Name = plan.Name; _pts = pts; _startOffset = startOffset;
        _cum = new double[pts.Length + (plan.Loop ? 1 : 0)];
        double climb = 0;
        for (int i = 1; i < _cum.Length; i++)
        {
            Pt a = pts[i - 1], b = pts[i % pts.Length];
            _cum[i] = _cum[i - 1] + Math.Sqrt((b.E - a.E) * (b.E - a.E) + (b.N - a.N) * (b.N - a.N));
            if (b.H > a.H) climb += b.H - a.H;
        }
        LengthM = _cum[^1];
        TotalClimbM = climb;
    }

    public static RouteTrack Build(WorldData w, string routeId)
    {
        var g = RoadGraph.Load(w);
        return Build(g, g.Route(routeId), w.Graph is null ? w.Routes.First(r => r.Id == routeId).StartOffsetM : 0);
    }

    public static RouteTrack Build(RoadGraph g, RoutePlan plan, double startOffset = 0)
    {
        var pts = new List<Pt>();
        foreach (var (id, dir) in plan.Segments)
        {
            var e = g.Edges[id];
            // An edge's last point is the next edge's first (the last edge's, the route's start): the closing leg reaches it.
            for (int i = 0; i < e.Points.Count - 1; i++)
            {
                var p = e.Points[dir == 1 ? i : e.Points.Count - 1 - i];
                pts.Add(new Pt(p.E, p.N, p.H, p.Lat, p.Lon, id, dir == 1 ? p.RoadOffsetM : e.LengthM - p.RoadOffsetM, dir));
            }
        }
        if (!plan.Loop)
        {
            var (id, dir) = plan.Segments[^1];
            var edge = g.Edges[id];
            var p = dir == 1 ? edge.Points[^1] : edge.Points[0];
            pts.Add(new Pt(p.E, p.N, p.H, p.Lat, p.Lon, id, edge.LengthM, dir));
        }
        if (pts.Count < (plan.Loop ? 3 : 2)) throw new ArgumentException($"route '{plan.Id}' has too few points");
        return new RouteTrack(g, plan, pts.ToArray(), startOffset);
    }

    double Wrap(double d)
    {
        if (!Plan.Loop) return Math.Clamp(d, 0, LengthM);
        double x = (d + _startOffset) % LengthM;
        return x < 0 ? x + LengthM : x;
    }

    public TrackSample Sample(double distanceM)
    {
        double d = Wrap(distanceM);
        int i = Array.BinarySearch(_cum, d);
        if (i < 0) i = ~i - 1;
        i = Math.Min(i, _cum.Length - 2);
        Pt a = _pts[i], b = _pts[(i + 1) % _pts.Length];
        double seg = _cum[i + 1] - _cum[i];
        double t = seg > 0 ? (d - _cum[i]) / seg : 0;
        double Lerp(double x, double y) => x + (y - x) * t;
        return new TrackSample(Lerp(a.E, b.E), Lerp(a.N, b.N), Lerp(a.H, b.H), Lerp(a.Lat, b.Lat), Lerp(a.Lon, b.Lon),
            Math.Atan2(b.E - a.E, b.N - a.N), a.Road, a.RoadOff + (d - _cum[i]), a.Dir);
    }

    public double GradeAheadPct(double distanceM, double lookAheadM = 10)
    {
        if (lookAheadM <= 0) return 0;
        return (Sample(distanceM + lookAheadM).H - Sample(distanceM).H) / lookAheadM * 100.0;
    }

    public IReadOnlyList<(double DistanceM, double H)> Profile(double stepM = 10)
    {
        if (stepM <= 0) throw new ArgumentOutOfRangeException(nameof(stepM));
        var l = new List<(double, double)>();
        for (double d = 0; d < LengthM - 1e-9; d += stepM) l.Add((d, Sample(d).H));
        return l;
    }
}
