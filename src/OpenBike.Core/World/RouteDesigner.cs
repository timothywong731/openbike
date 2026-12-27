namespace OpenBike.Core.World;

/// <summary>Each edit adds a selected road or a shortest legal path. Undo removes one edit.</summary>
public sealed class RouteDesigner(RoadGraph graph)
{
    readonly List<RouteStep> _steps = [];
    readonly Stack<int> _edits = new();
    public IReadOnlyList<RouteStep> Steps => _steps;
    public string? Start { get; private set; }
    public string? End => _steps.Count == 0 ? Start : Arrival(_steps[^1]);
    string Arrival(RouteStep step) => step.Dir == 1 ? graph.Edges[step.Edge].To : graph.Edges[step.Edge].From;
    public IReadOnlyList<(GraphEdge Edge, int Dir)> Choices => End is not { } node ? []
        : _steps.Count == 0 ? graph.Leaving(node) : graph.Exits(node, graph.Edges[_steps[^1].Edge], _steps[^1].Dir);

    public bool Add(RouteStep step)
    {
        if (!Choices.Any(x => x.Edge.Id == step.Edge && x.Dir == step.Dir)) return false;
        _edits.Push(_steps.Count);
        _steps.Add(step);
        return true;
    }

    public bool Connect(string target)
    {
        if (!graph.Nodes.ContainsKey(target)) return false;
        if (End is not { } start) { Start = target; return true; }
        if (start == target) return false;

        var queue = new PriorityQueue<string, double>();
        var via = new Dictionary<string, (string From, RouteStep Step)>();
        var distances = new Dictionary<string, double> { [start] = 0 };
        queue.Enqueue(start, 0);
        while (queue.TryDequeue(out var node, out var distance))
        {
            if (node == target)
            {
                var path = new Stack<RouteStep>();
                for (var at = node; at != start; at = via[at].From) path.Push(via[at].Step);
                _edits.Push(_steps.Count);
                _steps.AddRange(path);
                return true;
            }
            if (distance > distances[node]) continue;
            // Positive distances exclude an immediate reversal within the path. At the join respect the prior step.
            foreach (var (edge, dir) in node == start ? Choices : graph.Leaving(node))
            {
                var next = dir == 1 ? edge.To : edge.From;
                var cost = distance + edge.LengthM;
                if (cost >= distances.GetValueOrDefault(next, double.PositiveInfinity)) continue;
                distances[next] = cost;
                via[next] = (node, new RouteStep(edge.Id, dir));
                queue.Enqueue(next, cost);
            }
        }
        return false;
    }

    public void Undo()
    {
        if (_edits.TryPop(out int index)) _steps.RemoveRange(index, _steps.Count - index);
        else Start = null;
    }

    public NetworkRoute Route(string id, string name)
    {
        if (_steps.Count == 0) throw new InvalidOperationException("Choose at least one road.");
        var loop = Start == End && Choices.Any(x => x.Edge.Id == _steps[0].Edge && x.Dir == _steps[0].Dir);
        return new(id, name, [.. _steps], loop) { MapRevision = NetworkRoute.LondonRevision };
    }
}
