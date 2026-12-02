namespace OpenBike.Core.World;

public readonly record struct TrackSample(double E, double N, double H, double Lat, double Lon,
    double HeadingRad, string RoadId, double RoadOffsetM, int Dir);

/// <summary>Rideable closed loop. Distances wrap, so any distance (incl. negative) is valid.</summary>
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

    RouteTrack(string id, string name, Pt[] pts, double startOffset)
    {
        RouteId = id; Name = name; _pts = pts; _startOffset = startOffset;
        _cum = new double[pts.Length + 1];
        double climb = 0;
        for (int i = 1; i <= pts.Length; i++)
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
        var route = w.Routes.FirstOrDefault(r => r.Id == routeId)
            ?? throw new ArgumentException($"unknown route '{routeId}'", nameof(routeId));
        var pts = new List<Pt>();
        foreach (var seg in route.Segments)
        {
            var road = w.Roads.FirstOrDefault(r => r.Id == seg.Road)
                ?? throw new ArgumentException($"route '{routeId}' references unknown road '{seg.Road}'");
            // ponytail: closed loops only for now; open roads/out-and-back need a non-wrapping track later.
            if (!road.Closed) throw new ArgumentException($"road '{road.Id}' is not closed; only closed loops are supported");
            var src = seg.Dir == -1 ? road.Points.Reverse().ToArray() : road.Points;
            double off = 0;
            for (int i = 0; i < src.Length; i++)
            {
                var p = src[i];
                if (i > 0) off += Math.Sqrt(Math.Pow(p[0] - src[i - 1][0], 2) + Math.Pow(p[1] - src[i - 1][1], 2));
                pts.Add(new Pt(p[0], p[1], p[2], p[3], p[4], road.Id, off, seg.Dir == -1 ? -1 : 1));
            }
        }
        if (pts.Count < 3) throw new ArgumentException($"route '{routeId}' has too few points");
        return new RouteTrack(route.Id, route.Name, pts.ToArray(), route.StartOffsetM);
    }

    double Wrap(double d)
    {
        double x = (d + _startOffset) % LengthM;
        return x < 0 ? x + LengthM : x;
    }

    public TrackSample Sample(double distanceM)
    {
        double d = Wrap(distanceM);
        int i = Array.BinarySearch(_cum, d);
        if (i < 0) i = ~i - 1;
        i = Math.Min(i, _pts.Length - 1);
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
