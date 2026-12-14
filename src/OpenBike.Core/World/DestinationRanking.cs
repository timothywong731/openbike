namespace OpenBike.Core.World;

/// <summary>The nearest point on the road graph to a destination; OffsetM runs from the edge's From.</summary>
public sealed record Anchor(string EdgeId, double OffsetM, double E, double N);

/// <summary>A destination on a junction way's card, DistanceM away along legal turns.</summary>
public sealed record Card(Destination Destination, double DistanceM);

/// <summary>Roam mode's destination ranking: how far each (edge, direction) is from each destination along the turns
/// <see cref="RoadGraph.Exits"/> allows, and the up-to-two cards a junction shows per way.</summary>
public sealed class DestinationRanking
{
    public const double MaxAnchorM = 300;
    /// <summary>A destination closer than this to the junction gets no card: the rider is effectively there.</summary>
    public const double MinCardM = 150;
    const int MaxCards = 2;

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
        foreach (var e in g.Edges.Values)
            foreach (var dir in new[] { 1, -1 })
                foreach (var x in g.Exits(dir == 1 ? e.To : e.From, e, dir))
                {
                    var t = (x.Edge.Id, x.Dir);
                    if (!pred.TryGetValue(t, out var l)) pred[t] = l = [];
                    l.Add((e.Id, dir));
                }

        foreach (var d in reachable)
        {
            var a = _anchors[d.Id]; var len = g.Edges[a.EdgeId].LengthM;
            var cost = new Dictionary<(string, int), double>();
            var q = new PriorityQueue<(string, int), double>();
            foreach (var (dir, c) in new[] { (1, a.OffsetM), (-1, len - a.OffsetM) }) { cost[(a.EdgeId, dir)] = c; q.Enqueue((a.EdgeId, dir), c); }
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

    /// <summary>For each way (in order) its best 0-2 cards. A destination goes under the one way that reaches it soonest (the first listed on a
    /// tie), so a 15%-of-best keep rule is already met; one under <c>MinCardM</c> away is dropped; cards rank by importance, then distance.</summary>
    public IReadOnlyList<IReadOnlyList<Card>> Cards(IReadOnlyList<(GraphEdge Edge, int Dir)> ways)
    {
        var lists = ways.Select(_ => new List<Card>()).ToArray();
        foreach (var d in Reachable)
            if (BestWay(ways, d.Id) is var (i, dist) && i >= 0 && dist >= MinCardM) lists[i].Add(new Card(d, dist));
        return lists.Select(l => (IReadOnlyList<Card>)l.OrderByDescending(c => c.Destination.Importance).ThenBy(c => c.DistanceM).Take(MaxCards).ToList()).ToList();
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
