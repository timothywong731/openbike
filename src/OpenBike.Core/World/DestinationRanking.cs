namespace OpenBike.Core.World;

/// <summary>The nearest point on the road graph to a destination; OffsetM runs from the edge's From.</summary>
public sealed record Anchor(string EdgeId, double OffsetM, double E, double N);

/// <summary>A destination on a junction way's card, DistanceM away along legal turns.</summary>
public sealed record Card(Destination Destination, double DistanceM);

/// <summary>Roam mode's destination ranking: how far each (edge, direction) is from each destination along the turns
/// <see cref="RoadGraph.Exits"/> allows, and the local card shown in each direction.</summary>
public sealed class DestinationRanking
{
    public const double MaxAnchorM = 300;
    /// <summary>A destination closer than this to the junction gets no card: the rider is effectively there.</summary>
    public const double MinCardM = 150;
    public const double MaxCardM = 600;
    readonly Dictionary<(string, int), Card> _roads = [];
    readonly Dictionary<(string, int), IReadOnlyList<Card>> _cards = [];
    public IEnumerable<Card> RoadCards => _roads.Values;

    readonly Dictionary<string, Anchor> _anchors = [];
    readonly Dictionary<string, Dictionary<(string, int), double>> _dist = [];

    public IReadOnlyList<Destination> Reachable { get; }

    // ponytail: computed at load, no cache; cache per world-data hash if the graph grows past ~10k edges
    public DestinationRanking(RoadGraph g, IReadOnlyList<Destination> all, Action<string>? log = null)
    {
        var reachable = new List<Destination>();
        foreach (var d in all)
        {
            var (a, dist) = Nearest(g, d);
            if (dist > MaxAnchorM) { log?.Invoke($"destination '{d.Id}' dropped: {dist:F0} m from the nearest road, over the {MaxAnchorM:F0} m limit"); continue; }
            _anchors[d.Id] = a; reachable.Add(d);
        }
        Reachable = reachable;

        // pred[t] = the states that can turn into t, exactly as Exits allows.
        var pred = new Dictionary<(string, int), List<(string, int)>>();
        var choices = new HashSet<(string, int)>();
        foreach (var e in g.Edges.Values)
            foreach (var dir in new[] { 1, -1 })
            {
                if (e.RoundaboutDir == -dir) continue;
                var exits = g.Exits(dir == 1 ? e.To : e.From, e, dir);
                foreach (var x in exits)
                {
                    var t = (x.Edge.Id, x.Dir);
                    if (exits.Count > 1) choices.Add(t);
                    if (!pred.TryGetValue(t, out var l)) pred[t] = l = [];
                    l.Add((e.Id, dir));
                }
            }

        // Anchor each road card on its own exit, even at crossings where two roads share coordinates.
        foreach (var e in g.Edges.Values)
            foreach (var dir in new[] { 1, -1 })
            {
                if (!choices.Contains((e.Id, dir))) continue;
                var node = dir == 1 ? e.From : e.To;
                var other = g.Exits(node, e, -dir);
                var s = Math.Min(450, e.LengthM);
                var point = NetworkCursor.Sample(e, dir, s);
                var id = $"turn-{e.Id}-{(dir == 1 ? "f" : "r")}";
                // Short links can share a name with the main road. Signpost the street they lead into.
                var street = e.RoadName;
                if (s < 40 && street != "Strand")
                {
                    var onward = g.Exits(dir == 1 ? e.To : e.From, e, dir).Where(x => x.Edge.Id != e.Id).ToArray();
                    if (onward.Length == 1) street = onward[0].Edge.RoadName;
                }
                // On Tower Hill, sign the short southern link for the bridge it leads onto.
                if (street == "Tower Hill" && s < 110 &&
                    g.Exits(dir == 1 ? e.To : e.From, e, dir).Any(x => x.Edge.RoadName == "Tower Bridge Approach"))
                    street = "Tower Bridge";
                var name = street switch
                {
                    "Outer Circle" => "Regent’s Park Outer Loop",
                    "Inner Circle" => "Regent’s Park Inner Loop",
                    "York Bridge" => dir == 1 ? "Regent’s Park Outer Loop" : "Regent’s Park Inner Loop",
                    _ => street
                };
                if (other.Any(x => x.Edge.RoadName == street && (x.Edge.Id != e.Id || x.Dir != dir)))
                {
                    var start = NetworkCursor.Sample(e, dir, 0);
                    var ahead = NetworkCursor.Sample(e, dir, Math.Min(s, 60));
                    double de = ahead.E - start.E, dn = ahead.N - start.N;
                    name += Math.Abs(de) > Math.Abs(dn) ? de > 0 ? " east" : " west" : dn > 0 ? " north" : " south";
                }
                var road = new Destination(id, name, point.E, point.N, 1, $"res://assets/cameos/{id}.webp");
                _roads[(e.Id, dir)] = new Card(road, s);
                _cards[(e.Id, dir)] = LocalCards(e, dir, _roads[(e.Id, dir)]);
                _anchors[id] = new Anchor(e.Id, dir == 1 ? s : e.LengthM - s, point.E, point.N);
            }

        foreach (var d in reachable.Concat(RoadCards.Select(c => c.Destination)))
        {
            var a = _anchors[d.Id]; var len = g.Edges[a.EdgeId].LengthM;
            var cost = new Dictionary<(string, int), double>();
            var q = new PriorityQueue<(string, int), double>();
            foreach (var (dir, c) in new[] { (1, a.OffsetM), (-1, len - a.OffsetM) })
                if (g.Edges[a.EdgeId].RoundaboutDir != -dir)
                {
                    cost[(a.EdgeId, dir)] = c;
                    q.Enqueue((a.EdgeId, dir), c);
                }
            while (q.TryDequeue(out var s, out var c))
            {
                if (c > cost[s]) continue; // stale entry
                if (!pred.TryGetValue(s, out var ps)) continue;
                foreach (var p in ps)
                {
                    var nc = g.Edges[p.Item1].LengthM + c;
                    if (nc < cost.GetValueOrDefault(p, double.PositiveInfinity)) { cost[p] = nc; q.Enqueue(p, nc); }
                }
            }
            _dist[d.Id] = cost;
        }
    }

    public Anchor AnchorOf(string destinationId) => _anchors[destinationId];

    /// <summary>Metres from the start of (edge, dir) to the destination, legal turns only; infinity when it can't be reached.</summary>
    public double DistanceM(string edgeId, int dir, string destinationId) =>
        _dist.TryGetValue(destinationId, out var m) ? m.GetValueOrDefault((edgeId, dir), double.PositiveInfinity) : double.PositiveInfinity;

    /// <summary>Prefer nearby places on this exit. Never advertise a return trip or a turn beyond another fork.</summary>
    public IReadOnlyList<IReadOnlyList<Card>> Cards(IReadOnlyList<(GraphEdge Edge, int Dir)> ways) =>
        [.. ways.Select(w => _cards.GetValueOrDefault((w.Edge.Id, w.Dir)) ?? Array.Empty<Card>())];

    IReadOnlyList<Card> LocalCards(GraphEdge edge, int dir, Card road)
    {
        if (edge.RoadName is "Inner Circle" or "Outer Circle" or "York Bridge" or "Strand" or "Tower Bridge Approach" || road.Destination.Name == "Tower Bridge") return [road];
        var start = NetworkCursor.Sample(edge, dir, 0);
        var ahead = NetworkCursor.Sample(edge, dir, Math.Min(60, edge.LengthM));
        bool Forward(double e, double n) => (e - start.E) * (ahead.E - start.E) + (n - start.N) * (ahead.N - start.N) > 0;
        var nearby = new List<Card>();
        foreach (var d in Reachable)
        {
            var a = _anchors[d.Id];
            if (a.EdgeId != edge.Id) continue;
            var m = dir == 1 ? a.OffsetM : edge.LengthM - a.OffsetM;
            if (m is < MinCardM or > MaxCardM || !Forward(a.E, a.N) || !Forward(d.E, d.N)) continue;
            nearby.Add(new Card(d, m));
        }
        var best = nearby.OrderBy(c => c.DistanceM).ThenByDescending(c => c.Destination.Importance).Take(2).ToList();
        return best.Count == 0 || best[0].Destination.Importance < 2 ? [road] : best;
    }

    /// <summary>The way with the shortest <see cref="DistanceM"/> to the destination (the first listed on a tie), or null when none reaches it.</summary>
    public (GraphEdge Edge, int Dir)? Toward(IReadOnlyList<(GraphEdge Edge, int Dir)> ways, string destinationId) =>
        BestWay(ways, destinationId) is var (i, _) && i >= 0 ? ways[i] : null;

    (int Index, double DistanceM) BestWay(IReadOnlyList<(GraphEdge Edge, int Dir)> ways, string destinationId)
    {
        var best = (Index: -1, DistanceM: double.PositiveInfinity);
        for (int i = 0; i < ways.Count; i++)
            if (DistanceM(ways[i].Edge.Id, ways[i].Dir, destinationId) is var m && m < best.DistanceM) best = (i, m);
        return best;
    }

    static (Anchor, double) Nearest(RoadGraph g, Destination d)
    {
        Anchor? best = null; var bd = double.PositiveInfinity;
        foreach (var e in g.Edges.Values)
            for (int i = 1; i < e.Points.Count; i++)
            {
                var (a, b) = (e.Points[i - 1], e.Points[i]);
                double dx = b.E - a.E, dy = b.N - a.N, l2 = dx * dx + dy * dy;
                var t = l2 > 0 ? Math.Clamp(((d.E - a.E) * dx + (d.N - a.N) * dy) / l2, 0, 1) : 0;
                double pe = a.E + t * dx, pn = a.N + t * dy, dist = double.Hypot(d.E - pe, d.N - pn);
                if (dist < bd) { bd = dist; best = new Anchor(e.Id, a.RoadOffsetM + t * Math.Sqrt(l2), pe, pn); }
            }
        return (best!, bd);
    }
}
