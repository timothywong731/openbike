namespace OpenBike.Core.World;

/// <summary>A junction (or road end). UTurn marks a node where riders may turn back; a dead end always forces it.</summary>
public sealed record GraphNode(string Id, double E, double N, double H, double Lat, double Lon, bool UTurn = false);

/// <summary>A road between two nodes. Points run From to To; each point's RoadOffsetM is its distance from From. Cars: it carries motor traffic.</summary>
public sealed record GraphEdge(string Id, string RoadName, string From, string To, IReadOnlyList<TrackSample> Points, double LengthM, double WidthM,
    bool Cars = false, int RoundaboutDir = 0)
{
    /// <summary>Metres from the base road's start (piece `id`) to this piece's From: pieces `id~k` follow `id~(k-1)`. 0 for an unsplit road.</summary>
    public double BaseOffsetM { get; init; }

    /// <summary>The configured edge this is a piece of (<see cref="RoadGraph.BaseId"/>): what the dressing and frontage rules name.</summary>
    public string BaseId => RoadGraph.BaseId(Id);
}

/// <summary>The rideable road network. RoundaboutDir restricts circulation (1 = From to To, -1 = back, 0 = both ways). A single-loop world
/// (M1, no graph.json) loads as one edge per rideable road, a closed road being a self-loop at its first point.</summary>
public sealed class RoadGraph
{
    /// <summary>A ride's junction on a configured road cuts its edge into pieces `id`, `id~2`, `id~3`... (worldbuild network.py, the
    /// edge's points unchanged): the id they were before the cut.</summary>
    public static string BaseId(string id) => id.IndexOf('~') is var i and >= 0 ? id[..i] : id;

    const double EndToleranceM = 0.5; // an edge's end points sit on its nodes: the cursor steps from one edge's end to the next's start
    readonly Dictionary<string, List<(GraphEdge Edge, int Dir)>> _leaving = [];
    readonly Dictionary<string, RoutePlan> _routes = [];

    public IReadOnlyDictionary<string, GraphNode> Nodes { get; }
    public IReadOnlyDictionary<string, GraphEdge> Edges { get; }

    RoadGraph(IEnumerable<GraphNode> nodes, IEnumerable<GraphEdge> edges, IEnumerable<NetworkRoute> routes)
    {
        var ns = new Dictionary<string, GraphNode>();
        foreach (var n in nodes) { ns.Add(n.Id, n); _leaving[n.Id] = []; }
        var es = new Dictionary<string, GraphEdge>();
        var made = new List<GraphEdge>();
        foreach (var e in edges)
        {
            if (!ns.TryGetValue(e.From, out var f) || !ns.TryGetValue(e.To, out var t))
                throw new ArgumentException($"edge '{e.Id}' joins an unknown node ('{e.From}', '{e.To}')");
            if (double.Hypot(e.Points[0].E - f.E, e.Points[0].N - f.N) > EndToleranceM || double.Hypot(e.Points[^1].E - t.E, e.Points[^1].N - t.N) > EndToleranceM)
                throw new ArgumentException($"edge '{e.Id}' must run from node '{e.From}' to node '{e.To}': its end points are over 0.5 m off them");
            // Snapped onto the nodes (and re-measured): the route's track joins edges at their points, the cursor at the nodes, and the
            // two must agree on every length. A single-loop world's nodes are its roads' own end points: there this changes nothing.
            var p = e.Points.Select(x => (x.E, x.N, x.H, x.Lat, x.Lon)).ToArray();
            (p[0].E, p[0].N, p[^1].E, p[^1].N) = (f.E, f.N, t.E, t.N);
            made.Add(MakeEdge(e.Id, e.RoadName, e.From, e.To, e.WidthM, p, e.Cars, e.RoundaboutDir));
        }
        // Each piece of a cut road starts where the earlier pieces (no suffix = 1st, `~k` = kth) end.
        var starts = new Dictionary<string, double>(); var offsets = new Dictionary<string, double>();
        foreach (var m in made.OrderBy(m => m.Id.Contains('~') ? int.Parse(m.Id[(m.Id.IndexOf('~') + 1)..]) : 1))
        {
            offsets[m.Id] = starts.GetValueOrDefault(m.BaseId);
            starts[m.BaseId] = offsets[m.Id] + m.LengthM;
        }
        foreach (var m in made) // in input order: Exits lists them so
        {
            var se = m with { BaseOffsetM = offsets[m.Id] };
            es.Add(se.Id, se);
            if (se.RoundaboutDir is < -1 or > 1) throw new ArgumentException($"edge '{se.Id}' has invalid roundabout direction");
            if (se.RoundaboutDir != -1) _leaving[se.From].Add((se, 1));
            if (se.RoundaboutDir != 1) _leaving[se.To].Add((se, -1));
        }
        (Nodes, Edges) = (ns, es);
        // ponytail: the prompt has left/straight/right, so a crossroads at most; the pipeline splits a bigger junction into nodes.
        foreach (var (id, ends) in _leaving)
            if (ends.Count > 4) throw new ArgumentException($"node '{id}' joins {ends.Count} road ends; a junction takes at most 4");

        foreach (var route in routes) _routes.Add(route.Id, Plan(route));
    }

    public RoutePlan Plan(NetworkRoute route)
    {
        var steps = route.Segments;
        if (steps is not { Length: > 0 }) throw new ArgumentException($"route '{route.Id}' has no segments");
        double length = 0;
        for (int i = 0; i < steps.Length; i++)
        {
            var step = steps[i];
            if (step?.Edge is null || !Edges.TryGetValue(step.Edge, out var e) || step.Dir is not (1 or -1)
                || e.RoundaboutDir == -step.Dir)
                throw new ArgumentException($"route '{route.Id}' has a bad segment at {i}");
            length += e.LengthM;
            if (!route.Loop && i == steps.Length - 1) break;
            var next = steps[(i + 1) % steps.Length];
            var node = step.Dir == 1 ? e.To : e.From;
            if (next is null || !Exits(node, e, step.Dir).Any(x => x.Edge.Id == next.Edge && x.Dir == next.Dir))
                throw new ArgumentException($"route '{route.Id}' can't go from '{e.Id}' to '{next?.Edge}' at '{node}'");
        }
        return new(route.Id, route.Name, steps.Select(s => (s.Edge, s.Dir)).ToArray(), length, route.Loop);
    }

    public IReadOnlyList<(GraphEdge Edge, int Dir)> Leaving(string node) => _leaving[node];

    public static RoadGraph Load(WorldData w)
    {
        if (w.Graph is { } g)
            return new(g.Nodes,
                g.Edges.Select(e => MakeEdge(e.Id, e.RoadName, e.From, e.To, e.WidthM, e.Points.Select(p => (p.E, p.N, p.H, p.Lat, p.Lon)).ToArray(), e.Cars, e.RoundaboutDir)),
                w.NetworkRoutes ?? []);

        var nodes = new List<GraphNode>(); var edges = new List<GraphEdge>();
        foreach (var r in w.Roads.Where(r => r.Rideable))
        {
            GraphNode End(string end, double[] p) => new($"{r.Id}:{end}", p[0], p[1], p[2], p[3], p[4]);
            var a = End("a", r.Points[0]); var b = r.Closed ? a : End("b", r.Points[^1]);
            nodes.Add(a); if (!r.Closed) nodes.Add(b);
            var pts = r.Closed ? [.. r.Points, r.Points[0]] : r.Points;
            edges.Add(MakeEdge(r.Id, r.Name, a.Id, b.Id, r.WidthM, pts.Select(p => (p[0], p[1], p[2], p[3], p[4])).ToArray()));
        }
        return new(nodes, edges, w.Routes.Select(r => new NetworkRoute(r.Id, r.Name, r.Segments.Select(s => new RouteStep(s.Road, s.Dir == -1 ? -1 : 1)).ToArray())));
    }

    public RoutePlan Route(string id) => _routes.TryGetValue(id, out var r) ? r : throw new ArgumentException($"unknown route '{id}'", nameof(id));

    /// <summary>The ways on from <paramref name="nodeId"/> for a rider arriving along <paramref name="from"/> in <paramref name="dir"/>:
    /// every road end there except straight back, which is offered only at a node marked for U-turns, and forced at a dead end.</summary>
    public IReadOnlyList<(GraphEdge Edge, int Dir)> Exits(string nodeId, GraphEdge from, int dir)
    {
        var all = _leaving[nodeId];
        var on = all.FindAll(x => x.Edge.Id != from.Id || x.Dir != -dir);
        return on.Count == 0 || Nodes[nodeId].UTurn ? all : on;
    }

    static GraphEdge MakeEdge(string id, string road, string from, string to, double widthM, (double E, double N, double H, double Lat, double Lon)[] p,
        bool cars = false, int roundaboutDir = 0)
    {
        if (p.Length < 2) throw new ArgumentException($"edge '{id}' needs at least 2 points");
        var s = new TrackSample[p.Length];
        double off = 0;
        for (int i = 0; i < p.Length; i++)
        {
            if (i > 0) off += Math.Sqrt(Math.Pow(p[i].E - p[i - 1].E, 2) + Math.Pow(p[i].N - p[i - 1].N, 2)); // as M1's RouteTrack, to the bit
            var (a, b) = i + 1 < p.Length ? (p[i], p[i + 1]) : (p[i - 1], p[i]);
            s[i] = new TrackSample(p[i].E, p[i].N, p[i].H, p[i].Lat, p[i].Lon, Math.Atan2(b.E - a.E, b.N - a.N), id, off, 1);
        }
        if (!(off > 0)) throw new ArgumentException($"edge '{id}' has no length");
        return new GraphEdge(id, road, from, to, s, off, widthM, cars, roundaboutDir);
    }
}
