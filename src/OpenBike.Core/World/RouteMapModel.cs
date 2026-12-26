using System.Text.Json;
using OpenBike.Core.Physics;

namespace OpenBike.Core.World;

/// <summary>A box in BNG metres.</summary>
public readonly record struct MapBounds(double E0, double N0, double E1, double N1)
{
    public double CenterE => (E0 + E1) / 2;
    public double CenterN => (N0 + N1) / 2;
    public MapBounds Union(MapBounds o) => new(Math.Min(E0, o.E0), Math.Min(N0, o.N0), Math.Max(E1, o.E1), Math.Max(N1, o.N1));
    public bool Overlaps(MapBounds o) => E0 <= o.E1 && o.E0 <= E1 && N0 <= o.N1 && o.N0 <= N1;
    /// <summary>The square <paramref name="halfM"/> each way of (e, n).</summary>
    public static MapBounds Around(double e, double n, double halfM) => new(e - halfM, n - halfM, e + halfM, n + halfM);

    public static MapBounds Of(IEnumerable<(double E, double N)> pts)
    {
        double e0 = double.MaxValue, n0 = double.MaxValue, e1 = double.MinValue, n1 = double.MinValue;
        foreach (var (e, n) in pts) { e0 = Math.Min(e0, e); n0 = Math.Min(n0, n); e1 = Math.Max(e1, e); n1 = Math.Max(n1, n); }
        return new(e0, n0, e1, n1);
    }
}

/// <summary>A north-up map view of a W x H pixel control: the map point at its centre and the scale. Screen y runs down (south).</summary>
public readonly record struct MapView(double CenterE, double CenterN, double PxPerM, double W, double H)
{
    public (double X, double Y) ToScreen(double e, double n) => ((e - CenterE) * PxPerM + W / 2, (CenterN - n) * PxPerM + H / 2);
    public (double E, double N) ToMap(double x, double y) => (CenterE + (x - W / 2) / PxPerM, CenterN - (y - H / 2) / PxPerM);

    /// <summary>The view showing all of <paramref name="b"/>, centred, at one scale for both axes, <paramref name="marginPx"/> clear of
    /// the edges on the axis that limits it.</summary>
    public static MapView Fit(MapBounds b, double w, double h, double marginPx) =>
        new(b.CenterE, b.CenterN, Math.Min((w - 2 * marginPx) / Math.Max(b.E1 - b.E0, 1), (h - 2 * marginPx) / Math.Max(b.N1 - b.N0, 1)), w, h);

    /// <summary>Scaled by <paramref name="factor"/> (clamped to the limits), the map point under (x, y) staying under it.</summary>
    public MapView ZoomAt(double factor, double x, double y, double minPxPerM, double maxPxPerM)
    {
        var (e, n) = ToMap(x, y);
        var k = Math.Clamp(PxPerM * factor, minPxPerM, maxPxPerM);
        return this with { PxPerM = k, CenterE = e - (x - W / 2) / k, CenterN = n + (y - H / 2) / k };
    }

    /// <summary>Part way from a to b (t 0..1): the centre in a line, the scale evenly in ratio (so a zoom eases at one pace).</summary>
    public static MapView Lerp(MapView a, MapView b, double t) =>
        b with { CenterE = a.CenterE + (b.CenterE - a.CenterE) * t, CenterN = a.CenterN + (b.CenterN - a.CenterN) * t, PxPerM = a.PxPerM * Math.Pow(b.PxPerM / a.PxPerM, t) };
}

/// <summary>A box on screen in pixels, y down.</summary>
public readonly record struct ScreenBox(double X0, double Y0, double X1, double Y1)
{
    public bool Overlaps(ScreenBox o) => X0 < o.X1 && o.X0 < X1 && Y0 < o.Y1 && o.Y0 < Y1;
    public ScreenBox Grow(double d) => new(X0 - d, Y0 - d, X1 + d, Y1 + d);

    /// <summary>The segment a-b crosses or lies in the box (Liang-Barsky clipping).</summary>
    public bool Hits((double X, double Y) a, (double X, double Y) b)
    {
        double t0 = 0, t1 = 1, dx = b.X - a.X, dy = b.Y - a.Y;
        bool Clip(double p, double q)
        {
            if (p == 0) return q >= 0;
            var r = q / p;
            if (p < 0) { if (r > t1) return false; t0 = Math.Max(t0, r); }
            else { if (r < t0) return false; t1 = Math.Min(t1, r); }
            return true;
        }
        return Clip(-dx, a.X - X0) && Clip(dx, X1 - a.X) && Clip(-dy, a.Y - Y0) && Clip(dy, Y1 - a.Y);
    }
}

/// <summary>Where the map's names go on screen.</summary>
public static class LabelLayout
{
    /// <summary>Places labels (centre, width, height; most important first) each at the first of its centre, a line above or a line
    /// below that is wholly inside the W x H view and clear of the blocked boxes (the selected route's markers), the lines (the selected
    /// route, by <paramref name="linePad"/> px) and the labels already placed. Null: nowhere clear, so it is left out.</summary>
    public static (double X, double Y)?[] Place(IReadOnlyList<(double X, double Y, double W, double H)> labels, double w, double h,
        IReadOnlyList<ScreenBox> blocked, IReadOnlyList<(double X, double Y)[]> lines, double linePad, bool compact = false)
    {
        var lineBoxes = lines.Select(l => (Box: Of(l).Grow(linePad), Pts: l)).ToArray();
        var placed = new List<ScreenBox>(blocked);
        var at = new (double X, double Y)?[labels.Count];
        for (var i = 0; i < labels.Count; i++)
        {
            var (x, y, lw, lh) = labels[i];
            // A small HUD has little free space between a turn and the gradient chip.
            // Try nearby positions to either side, keeping the picker centred by default.
            foreach (var (cx, cy) in Candidates(x, y, lh, compact))
            {
                var b = new ScreenBox(cx - lw / 2, cy - lh / 2, cx + lw / 2, cy + lh / 2);
                if (b.X0 < 0 || b.Y0 < 0 || b.X1 > w || b.Y1 > h || placed.Any(b.Overlaps)) continue;
                var g = b.Grow(linePad);
                if (lineBoxes.Any(l => l.Box.Overlaps(g) && Enumerable.Range(1, l.Pts.Length - 1).Any(k => g.Hits(l.Pts[k - 1], l.Pts[k])))) continue;
                placed.Add(b); at[i] = (cx, cy);
                break;
            }
        }
        return at;
    }

    static IEnumerable<(double, double)> Candidates(double x, double y, double height, bool compact)
    {
        yield return (x, y);
        yield return (x, y - height * 1.2);
        yield return (x, y + height * 1.2);
        if (!compact) yield break;
        // Search in small steps so a short label can still fit inside a loop.
        foreach (var dy in new[] { 0, -1.5, 1.5, -1.2, 1.2 })
            for (int step = 0; step <= 4; ++step)
            {
                var shift = step * height * .4;
                if (step != 0) yield return (x - shift, y + height * dy);
                if (step != 0 || Math.Abs(dy) > 1.2) yield return (x + shift, y + height * dy);
            }
    }

    static ScreenBox Of((double X, double Y)[] p) => p.Length == 0 ? new(0, 0, 0, 0) : new(p.Min(q => q.X), p.Min(q => q.Y), p.Max(q => q.X), p.Max(q => q.Y));
}

public sealed record MapLabel(string Text, double E, double N, string Kind);
public sealed record MapRoad(string Cls, double[][] Pts);

/// <summary>An area's overview.json (the pipeline's overview step): the map's context around the network, in BNG metres. Water and parks
/// are closed rings of [e, n]; roads are primary, secondary or tertiary. A missing file is an empty overview: the map then shows the
/// network's roads alone.</summary>
public sealed class MapOverview
{
    public double[] Bbox { get; init; } = [];
    public double[][][] Water { get; init; } = [];
    public double[][][] Parks { get; init; } = [];
    public MapRoad[] Roads { get; init; } = [];
    public MapLabel[] Labels { get; init; } = [];

    public MapBounds? Bounds => Bbox.Length == 4 ? new MapBounds(Bbox[0], Bbox[1], Bbox[2], Bbox[3]) : null;

    MapBounds[]? _waterBox, _parkBox, _roadBox; // each item's bounds, worked out on the first Within

    /// <summary>The water, parks and roads whose bounds meet <paramref name="window"/>, labels and bbox kept. The HUD minimap draws this
    /// window round the rider: Godot's canvas renders every command of a drawn item each frame, seen or clipped, so all of London's
    /// context cost about 9 ms of render CPU a frame.</summary>
    public MapOverview Within(MapBounds window)
    {
        static MapBounds Box(double[][] pts) => MapBounds.Of(pts.Select(p => (p[0], p[1])));
        _waterBox ??= [.. Water.Select(Box)]; _parkBox ??= [.. Parks.Select(Box)]; _roadBox ??= [.. Roads.Select(r => Box(r.Pts))];
        return new MapOverview
        {
            Bbox = Bbox, Labels = Labels,
            Water = [.. Water.Where((_, i) => _waterBox[i].Overlaps(window))],
            Parks = [.. Parks.Where((_, i) => _parkBox[i].Overlaps(window))],
            Roads = [.. Roads.Where((_, i) => _roadBox[i].Overlaps(window))],
        };
    }

    public static readonly MapOverview Empty = new();
    static readonly JsonSerializerOptions Options = new() { PropertyNameCaseInsensitive = true, RespectNullableAnnotations = true };

    /// <summary>Reads overview.json. Items of the wrong shape (valid JSON, but a point without two numbers, a ring under 3 points, a road
    /// under 2 or without a class, a label without text) are left out, so the map draws the rest; JSON that isn't an overview throws.</summary>
    public static MapOverview Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        var o = JsonSerializer.Deserialize<MapOverview>(json, Options) ?? Empty;
        static bool Pt(double[]? p) => p is { Length: >= 2 } && double.IsFinite(p[0]) && double.IsFinite(p[1]);
        static double[][][] Rings(double[][][]? rs) => [.. (rs ?? []).Where(r => r is { Length: >= 3 } && r.All(Pt))];
        return new MapOverview
        {
            Bbox = o.Bbox is { Length: 4 } b && b.All(double.IsFinite) && b[2] > b[0] && b[3] > b[1] ? b : [],
            Water = Rings(o.Water), Parks = Rings(o.Parks),
            Roads = [.. (o.Roads ?? []).Where(r => r is { Cls: not null, Pts.Length: >= 2 } && r.Pts.All(Pt))],
            Labels = [.. (o.Labels ?? []).Where(l => l is not null && !string.IsNullOrWhiteSpace(l.Text) && double.IsFinite(l.E) && double.IsFinite(l.N))],
        };
    }
}

/// <summary>The route picker's map geometry: the network's roads, each route's roads, picking a route by a tap, and what is drawn on the
/// selected one (profile, direction chevrons, U-turns). Every route's track is built over the same road graph.</summary>
public sealed class RouteMapModel
{
    /// <summary>Taps within this of the nearest route's distance are on a road it shares: those routes take turns.</summary>
    const double SharedM = 2;

    public IReadOnlyList<RouteTrack> Routes { get; }
    /// <summary>Every road of the network (a graph edge), a point every few metres.</summary>
    public IReadOnlyDictionary<string, (double E, double N)[]> Roads { get; }
    /// <summary>Each route's roads, each once (an out-and-back rides some both ways).</summary>
    public IReadOnlyList<string[]> RouteRoads { get; }
    public MapBounds Network { get; }

    public RouteMapModel(IReadOnlyList<RouteTrack> routes, double stepM = 5)
    {
        if (routes.Count == 0) throw new ArgumentException("no routes", nameof(routes));
        Routes = routes;
        Roads = NetworkRoads(routes[0].Graph, stepM);
        RouteRoads = [.. routes.Select(r => r.Plan.Segments.Select(s => s.Edge).Distinct().ToArray())];
        Network = MapBounds.Of(Roads.Values.SelectMany(p => p));
    }

    public static IReadOnlyDictionary<string, (double E, double N)[]> NetworkRoads(RoadGraph graph, double stepM) =>
        graph.Edges.Values.ToDictionary(e => e.Id, e => e.Points
            .Where((p, i) => i == 0 || i == e.Points.Count - 1 || (int)(p.RoadOffsetM / stepM) != (int)(e.Points[i - 1].RoadOffsetM / stepM))
            .Select(p => (p.E, p.N)).ToArray());

    public MapBounds RouteBounds(int i) => MapBounds.Of(RouteRoads[i].SelectMany(id => Roads[id]));

    /// <summary>The route a tap at (e, n) picks, or -1 when none is within <paramref name="tolM"/>: the nearest; where several share the
    /// road there, the one after <paramref name="current"/> (round again) when it is one of them, else the nearest.</summary>
    /// <param name="cycle">False for a hover: <paramref name="current"/> itself when it is one of them (its line is drawn on top there).</param>
    public int HitTest(double e, double n, double tolM, int current, bool cycle = true)
    {
        var road = new Dictionary<string, double>();
        double RoadDist(string id)
        {
            if (road.TryGetValue(id, out var d)) return d;
            var p = Roads[id]; d = double.MaxValue;
            for (var i = 1; i < p.Length; i++) d = Math.Min(d, SegmentDist(e, n, p[i - 1], p[i]));
            return road[id] = d;
        }
        var dist = RouteRoads.Select(r => r.Min(RoadDist)).ToArray();
        var best = dist.Min();
        if (best > tolM) return -1;
        var near = Enumerable.Range(0, dist.Length).Where(i => dist[i] <= Math.Min(tolM, best + SharedM)).ToList();
        var at = near.IndexOf(current);
        return at < 0 ? near.MinBy(i => dist[i]) : cycle ? near[(at + 1) % near.Count] : current;
    }

    static double SegmentDist(double e, double n, (double E, double N) a, (double E, double N) b)
    {
        double de = b.E - a.E, dn = b.N - a.N, len2 = de * de + dn * dn;
        var t = len2 > 0 ? Math.Clamp(((e - a.E) * de + (n - a.N) * dn) / len2, 0, 1) : 0;
        return double.Hypot(e - (a.E + t * de), n - (a.N + t * dn));
    }

    /// <summary>The lap's height at <paramref name="samples"/> + 1 even steps, from the start to the finish (the start again).</summary>
    public static IReadOnlyList<(double DistanceM, double H)> Profile(RouteTrack t, int samples = 200) =>
        [.. Enumerable.Range(0, samples + 1).Select(i => { var d = t.LengthM * i / samples; return (d, t.Sample(d).H); })];

    /// <summary>Direction marks midway through every <paramref name="everyM"/> of the lap (none on the start line), each with the way
    /// the route goes there (radians clockwise from north) and whether the lap rides that road both ways (each way's marks then go
    /// beside the line, on its own side).</summary>
    public static IReadOnlyList<(double E, double N, double HeadingRad, bool BothWays)> Chevrons(RouteTrack t, double everyM = 500)
    {
        var both = BothWays(t); var l = new List<(double, double, double, bool)>();
        for (var d = everyM / 2; d < t.LengthM; d += everyM) { var s = t.Sample(d); l.Add((s.E, s.N, s.HeadingRad, both.Contains(s.RoadId))); }
        return l;
    }

    /// <summary>The roads the lap rides both ways.</summary>
    static HashSet<string> BothWays(RouteTrack t)
    {
        var s = t.Plan.Segments;
        return [.. s.Where(a => s.Any(b => b.Edge == a.Edge && b.Dir == -a.Dir)).Select(a => a.Edge)];
    }

    /// <summary>An out-and-back: the lap rides every one of its roads both ways. A loop with an out-and-back up a spur is a loop.</summary>
    public static bool IsOutAndBack(RouteTrack t) { var both = BothWays(t); return t.Plan.Segments.All(a => both.Contains(a.Edge)); }

    /// <summary>Where the route turns back on itself: a road ridden out then straight back (an out-and-back's far end, and its start).</summary>
    public static (double E, double N)[] UTurns(RouteTrack t)
    {
        var s = t.Plan.Segments; var l = new List<(double, double)>();
        for (var i = 0; i < s.Count - (t.Plan.Loop ? 0 : 1); i++)
        {
            var (a, b) = (s[i], s[(i + 1) % s.Count]);
            if (a.Edge != b.Edge || a.Dir != -b.Dir) continue;
            var p = t.Graph.Edges[a.Edge].Points; var end = a.Dir == 1 ? p[^1] : p[0];
            l.Add((end.E, end.N));
        }
        return [.. l];
    }

    /// <summary>One lap's time at a steady <paramref name="watts"/>, ridden by the game's physics over the route's grades from a standing
    /// start (NaN for no power). An estimate: a real ride's power varies.</summary>
    public static double EstimateTimeS(RouteTrack t, double riderKg, double watts, PhysicsConstants pc)
    {
        if (!(watts > 0)) return double.NaN;
        var p = RiderPhysics.WithSpeed(riderKg, pc, 0);
        double d = 0, s = 0;
        while (s < 86_400)
        {
            var v = p.Step(watts, t.GradeAheadPct(d), 1);
            if (d + v >= t.LengthM) return s + (t.LengthM - d) / v;
            d += v; s += 1;
        }
        return double.NaN; // a climb too steep for the power
    }

    /// <summary>The place a route starts: the nearest label within <paramref name="withinM"/> of its start, else its first road's name.</summary>
    public string StartName(int i, IReadOnlyList<MapLabel> labels, double withinM = 400)
    {
        var s = Routes[i].Sample(0);
        var near = labels.MinBy(l => double.Hypot(l.E - s.E, l.N - s.N));
        return near is not null && double.Hypot(near.E - s.E, near.N - s.N) <= withinM ? near.Text : Routes[i].Graph.Edges[s.RoadId].RoadName;
    }
}
