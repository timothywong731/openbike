namespace OpenBike.Core.World;

public enum TurnChoice { Left, Straight, Right, UTurn }

/// <summary>The next junction ahead. Options run left to right, a U-turn last, each with its destination cards (none without a
/// ranking). Default is the way the cursor will take there: the rider's pick, else the route's way (off route: rejoining at the leave
/// point), else in roam the way toward the goal, else the way closest to straight ahead.</summary>
public sealed record JunctionPrompt(string NodeId, double DistanceM, IReadOnlyList<(TurnChoice Choice, string RoadName, bool IsRoute, IReadOnlyList<Card> Cards)> Options, TurnChoice Default, bool Locked);

/// <summary>A rider on the road network, riding a route plan. Leaving the route at a junction freezes route progress; taking the
/// route's way again at that same junction resumes it. A U-turn mid-road (UTurn) leaves it at that point: passing the point again riding
/// the route's way resumes it. Progress counts on across laps (laps = progress / route length).
/// Roaming (no route) it is never on or off a route: each turn defaults toward the goal, if one is set, until the rider arrives.</summary>
public sealed class NetworkCursor
{
    const double PromptM = 200, ProfileStepM = 10;
    public const double ArriveM = 50; // straight-line metres from the goal's anchor that count as there
    const double StraightRad = Math.PI / 6;  // within 30 degrees either side is straight on
    const double HeadingWindowM = 20;        // junction headings: the chord over the road's 20 m at the node, not one (maybe tiny) leg

    sealed record Way(GraphEdge Edge, int Dir, TurnChoice Choice, double Angle);

    struct State
    {
        public GraphEdge Edge; public int Dir; public double S; // S: metres along Edge in the direction of travel
        public bool OnRoute; public int Seg; public double Progress; // Progress: route progress at the start of Edge (on route) or frozen
        public int RejoinSeg; // off route: the segment that leaves the leave point, so it can only be taken there
        public double? RejoinAt; // off route after a U-turn mid-road: metres along RejoinSeg's edge where it was left (null: at its start)
        public TurnChoice? Pick; public string? PickNode;
    }

    readonly RoadGraph _g;
    readonly IReadOnlyList<(string Edge, int Dir)> _route;
    readonly bool _locked, _open;
    bool FinalEdge(State st) => _open && st.OnRoute && st.Seg == _route.Count - 1;
    public bool Finished => FinalEdge(_st) && _st.S >= _st.Edge.LengthM;
    readonly DestinationRanking? _ranking;
    State _st;

    /// <summary>A route ride. With a ranking the prompt shows destination cards, for display only.</summary>
    public NetworkCursor(RoadGraph g, RoutePlan route, bool turnsLocked, DestinationRanking? ranking = null)
    {
        _open = !route.Loop;
        (_g, _route, _locked, _ranking) = (g, route.Segments, turnsLocked, ranking);
        _st = new State { Edge = g.Edges[route.Segments[0].Edge], Dir = route.Segments[0].Dir, OnRoute = true };
    }

    /// <summary>Roam: no route, from <paramref name="s"/> metres along <paramref name="start"/> riding <paramref name="dir"/>.</summary>
    public NetworkCursor(RoadGraph g, GraphEdge start, int dir, double s, DestinationRanking ranking)
    {
        (_g, _route, _ranking, Roaming) = (g, [], ranking, true);
        _st = new State { Edge = start, Dir = dir, S = s };
    }

    public RoadGraph Graph => _g;
    public bool Roaming { get; }
    /// <summary>Roam: where the turns default toward (null: straight on).</summary>
    public Destination? Goal { get; private set; }
    /// <summary>The goal reached by the last Advance (within ArriveM of its anchor), which also cleared it; null otherwise.</summary>
    public Destination? Arrived { get; private set; }

    /// <summary>Roam only (ignored on a route ride); a destination the ranking can't place clears the goal.</summary>
    public void SetGoal(Destination? d) => Goal = Roaming && d is not null && _ranking!.Reachable.Contains(d) ? d : null;

    /// <summary>Metres to the goal along the way the cursor will go to the next junction, then the shortest legal way (null: no goal,
    /// or it can't be reached).</summary>
    public double? GoalDistanceM
    {
        get
        {
            if (Goal is not { } g) return null;
            var (st, a) = (_st, _ranking!.AnchorOf(g.Id));
            var at = st.Dir == 1 ? a.OffsetM : st.Edge.LengthM - a.OffsetM;
            if (a.EdgeId == st.Edge.Id && at >= st.S) return at - st.S; // ahead on this road
            var node = EndNode(st);
            var w = Pick(st, node, Ways(st, node));
            var m = st.Edge.LengthM - st.S + _ranking.DistanceM(w.Edge.Id, w.Dir, g.Id);
            return double.IsFinite(m) ? m : null;
        }
    }

    public TrackSample Position => Sample(_st.Edge, _st.Dir, _st.S);
    /// <summary>The committed way ahead, a point every <paramref name="stepM"/>: to the next junction, and on along the road
    /// picked there (Choose) once one is.</summary>
    public IReadOnlyList<TrackSample> CommittedAhead(double stepM = 20)
    {
        var end = _st.Edge.LengthM - _st.S;
        if (Chosen is not null && EdgesAhead(end + 1) is { Count: > 1 } next) end += next[1].Edge.LengthM;
        var pts = new List<TrackSample>();
        for (var d = 0.0; d < end; d += stepM) pts.Add(Ahead(d));
        pts.Add(Ahead(end));
        return pts;
    }
    public string EdgeId => _st.Edge.Id;
    public int Dir => _st.Dir;
    public bool OnRoute => _st.OnRoute;
    public double RouteProgressM => _st.OnRoute ? _st.Progress + _st.S : _st.Progress;
    /// <summary>Off route: the road the route goes on along from where it was left (null on route, and roaming).</summary>
    public string? RejoinRoadName => _st.OnRoute || Roaming ? null : _g.Edges[_route[_st.RejoinSeg].Edge].RoadName;

    public void Advance(double ds)
    {
        Arrived = null;
        if (ds > 0 && double.IsFinite(ds)) Move(ref _st, ds);
        if (Goal is { } g && _ranking!.AnchorOf(g.Id) is var a &&
            (!g.Id.StartsWith("turn-", StringComparison.Ordinal) || a.EdgeId == EdgeId) &&
            double.Hypot(Position.E - a.E, Position.N - a.N) <= ArriveM) (Arrived, Goal) = (g, null);
    }

    /// <summary>Turns are locked (a race): no picks, no U-turns.</summary>
    public bool TurnsLocked => _locked;

    /// <summary>Turns the rider round where they are, on the road they are on (false, doing nothing, with turns locked). On the route this
    /// leaves it there: progress waits until the rider passes this point again riding the route's way. A pick ahead is dropped (that
    /// junction is behind them now).</summary>
    public bool UTurn()
    {
        if (_locked || _st.Edge.RoundaboutDir != 0) return false;
        if (_st.OnRoute) (_st.OnRoute, _st.RejoinSeg, _st.RejoinAt, _st.Progress) = (false, _st.Seg, _st.S, _st.Progress + _st.S);
        (_st.Dir, _st.S, _st.Pick, _st.PickNode) = (-_st.Dir, _st.Edge.LengthM - _st.S, null, null);
        if (_st.RejoinAt is { } r && OnRejoinWay(_st) && Math.Abs(_st.S - r) < 1e-6) { _st.S = r; Rejoin(ref _st, r); } // turned straight back
        return true;
    }

    /// <summary>Picks the way at the next junction, if one is within 200 m, offers <paramref name="c"/> and turns aren't locked. Roaming,
    /// a picked card also sets the goal: <paramref name="destinationId"/>, else the way's first card (no card: the goal stands; the way
    /// toward the current goal, or one carrying its card, keeps it). Route rides ignore the destination.</summary>
    public void Choose(TurnChoice c, string? destinationId = null)
    {
        if (_locked || Prompt is not { } p || NextJunction() is not { } j) return;
        for (int i = 0; i < p.Options.Count; i++)
            if (p.Options[i] is var o && o.Choice == c)
            {
                (_st.Pick, _st.PickNode) = (c, p.NodeId);
                var keep = destinationId is null && Goal is { } g
                    && (_ranking!.Toward([.. j.Ways.Select(w => (w.Edge, w.Dir))], g.Id) is var (e, dir) && e == j.Ways[i].Edge && dir == j.Ways[i].Dir
                        || o.Cards.Any(k => k.Destination.Id == g.Id));
                var d = keep ? null : destinationId is null ? o.Cards.FirstOrDefault()?.Destination
                    : o.Cards.FirstOrDefault(k => k.Destination.Id == destinationId)?.Destination ?? _ranking?.Reachable.FirstOrDefault(x => x.Id == destinationId);
                if (Roaming && d is not null) Goal = d;
                return;
            }
    }

    /// <summary>Cycle the offered turns without changing the Roam goal. Picking the card sets the goal separately.</summary>
    public bool StepTurn(bool next)
    {
        if (_locked || NextJunction() is not { } j) return false;
        int current = j.Ways.IndexOf(Pick(j.St, j.Node, j.Ways));
        int count = j.Ways.Count;
        int index = (current + (next ? 1 : -1) + count) % count;
        (_st.Pick, _st.PickNode) = (j.Ways[index].Choice, j.Node);
        return true;
    }

    public JunctionPrompt? Prompt
    {
        get
        {
            if (NextJunction() is not { } j) return null;
            var cards = _ranking?.Cards([.. j.Ways.Select(w => (w.Edge, w.Dir))]);
            return new JunctionPrompt(j.Node, j.D, [.. j.Ways.Select((w, i) => (w.Choice, w.Edge.RoadName, IsRouteWay(j.St, w), cards?[i] ?? NoCards))],
                Pick(j.St, j.Node, j.Ways).Choice, _locked);
        }
    }

    (State St, string Node, double D, List<Way> Ways)? NextJunction()
    {
        var st = _st;
        for (double d = st.Edge.LengthM - st.S; d <= PromptM; d += st.Edge.LengthM)
        {
            var node = EndNode(st);
            if (FinalEdge(st)) break;
            var ways = Ways(st, node);
            if (ways.Count > 1) return (st, node, d, ways);
            Cross(ref st); // a pass-through or dead end: the only way on
        }
        return null;
    }

    /// <summary>Samples every 10 m from the rider over <paramref name="metres"/>, along the way the cursor will go.</summary>
    public IReadOnlyList<TrackSample> AheadProfile(double metres)
    {
        if (!(metres > 0) || !double.IsFinite(metres)) return [];
        var st = _st;
        var l = new List<TrackSample> { Position };
        for (double d = ProfileStepM; d <= metres + 1e-9; d += ProfileStepM)
        {
            Move(ref st, ProfileStepM);
            l.Add(Sample(st.Edge, st.Dir, st.S));
        }
        return l;
    }

    /// <summary>The point <paramref name="metres"/> ahead of the rider along the way the cursor will go (as AheadProfile, one point,
    /// no list); the rider's own position for 0 or less.</summary>
    public TrackSample Ahead(double metres)
    {
        if (!(metres > 0) || !double.IsFinite(metres)) return Position;
        var st = _st;
        Move(ref st, metres);
        return Sample(st.Edge, st.Dir, st.S);
    }

    /// <summary>The edges the cursor will ride, from the one it is on, until <paramref name="metres"/> past the rider (as AheadProfile).</summary>
    public IReadOnlyList<(GraphEdge Edge, int Dir)> EdgesAhead(double metres) { var l = new List<(GraphEdge, int)>(); EdgesAhead(metres, l); return l; }

    /// <summary>EdgesAhead into a list the caller keeps (cleared first).</summary>
    public void EdgesAhead(double metres, List<(GraphEdge Edge, int Dir)> into)
    {
        var st = _st;
        into.Clear(); into.Add((st.Edge, st.Dir));
        for (double d = st.Edge.LengthM - st.S; d < metres && !FinalEdge(st); d += st.Edge.LengthM) { Cross(ref st); into.Add((st.Edge, st.Dir)); }
    }

    /// <summary>The way picked at the next junction (Choose), or null: with the edge and direction, all the way ahead depends on.</summary>
    public (TurnChoice Choice, string Node)? Chosen => _st.Pick is { } c ? (c, _st.PickNode!) : null;

    void Move(ref State st, double ds)
    {
        var from = st.S; st.S += ds;
        while (true)
        {
            if (st.RejoinAt is { } r && from <= r && st.S >= r && OnRejoinWay(st)) Rejoin(ref st, r); // back where a U-turn left the route
            if (FinalEdge(st))
            {
                if (st.S >= st.Edge.LengthM - 1e-7) st.S = st.Edge.LengthM;
                return;
            }
            if (st.S < st.Edge.LengthM) return;
            st.S -= st.Edge.LengthM; Cross(ref st); from = 0;
        }
    }

    bool OnRejoinWay(State st) => !st.OnRoute && st.Edge.Id == _route[st.RejoinSeg].Edge && st.Dir == _route[st.RejoinSeg].Dir;
    // Progress was frozen at the point; on the route it counts from the edge's start.
    static void Rejoin(ref State st, double at) => (st.OnRoute, st.Seg, st.Progress, st.RejoinAt) = (true, st.RejoinSeg, st.Progress - at, null);

    void Cross(ref State st)
    {
        var node = EndNode(st);
        var ways = Ways(st, node);
        var w = Pick(st, node, ways);
        if (ways.Count > 1) st.Pick = null; // a pick is for one junction: the next
        if (st.OnRoute)
        {
            st.Progress += st.Edge.LengthM;
            int next = (st.Seg + 1) % _route.Count;
            if (Is(w, _route[next])) st.Seg = next;
            else (st.OnRoute, st.RejoinSeg) = (false, next);
        }
        else if (!Roaming && st.RejoinAt is null && Is(w, _route[st.RejoinSeg])) (st.OnRoute, st.Seg) = (true, st.RejoinSeg); // a U-turn's: further along
        (st.Edge, st.Dir) = (w.Edge, w.Dir);
    }

    Way Pick(State st, string node, List<Way> ways) =>
        ways.Count == 1 ? ways[0]
        : (st.Pick is { } c && st.PickNode == node ? ways.Find(w => w.Choice == c) : null)
          ?? ways.Find(w => IsRouteWay(st, w)) // on route its way; off it, the rejoin, which only the leave point offers
          ?? (Goal is { } g && _ranking!.Toward([.. ways.Select(w => (w.Edge, w.Dir))], g.Id) is { } t ? ways.Find(w => Is(w, (t.Edge.Id, t.Dir))) : null)
          ?? ways.Where(w => w.Choice != TurnChoice.UTurn).MinBy(w => Math.Abs(w.Angle))!;

    static readonly IReadOnlyList<Card> NoCards = [];

    bool IsRouteWay(State st, Way w) => !Roaming && Is(w, RouteWay(st));

    /// <summary>The route's way on at the next node: the next segment on route; off it, the rejoin (only offered at the leave point).</summary>
    (string Edge, int Dir) RouteWay(State st) => _route[st.OnRoute ? (st.Seg + 1) % _route.Count : st.RejoinSeg];

    List<Way> Ways(State st, string node)
    {
        double arrive = Bearing(st.Edge, st.Dir, arriving: true);
        var turns = new List<Way>(); Way? back = null;
        foreach (var (e, d) in _g.Exits(node, st.Edge, st.Dir))
            if (e.Id == st.Edge.Id && d == -st.Dir) back = new Way(e, d, TurnChoice.UTurn, Math.PI);
            else turns.Add(new Way(e, d, TurnChoice.Straight, Math.IEEERemainder(Bearing(e, d, arriving: false) - arrive, 2 * Math.PI)));
        turns.Sort((a, b) => a.Angle.CompareTo(b.Angle));
        var keys = Keys([.. turns.Select(t => t.Angle)]);
        var ways = turns.Select((t, i) => t with { Choice = keys[i] }).ToList();
        if (back is not null) ways.Add(back);
        return ways;
    }

    // Ways sorted left to right take keys in the same order (Left, Straight, Right), so the arrows sit like the roads. Of those orders,
    // the one moving fewest ways out of their 30-degree class wins; on a tie the way with the smaller angle keeps its class.
    static TurnChoice[] Keys(double[] angles)
    {
        TurnChoice[] best = [], cur = new TurnChoice[angles.Length];
        double bestCost = double.MaxValue;
        void Try(int i, int k, double cost)
        {
            if (i == angles.Length)
            {
                if (cost < bestCost) (bestCost, best) = (cost, [.. cur]);
                return;
            }
            var a = angles[i];
            int natural = (int)(Math.Abs(a) <= StraightRad ? TurnChoice.Straight : a < 0 ? TurnChoice.Left : TurnChoice.Right);
            for (; k <= (int)TurnChoice.Right; k++)
            {
                cur[i] = (TurnChoice)k;
                Try(i + 1, k + 1, cost + Math.Abs(k - natural) * (10 + Math.PI - Math.Abs(a)));
            }
        }
        Try(0, (int)TurnChoice.Left, 0);
        return best;
    }

    static string EndNode(State st) => st.Dir == 1 ? st.Edge.To : st.Edge.From;
    static bool Is(Way w, (string Edge, int Dir) seg) => w.Edge.Id == seg.Edge && w.Dir == seg.Dir;

    /// <summary>Heading of the edge's first (leaving) or last (arriving) 20 m in the direction of travel.</summary>
    static double Bearing(GraphEdge e, int dir, bool arriving)
    {
        double w = Math.Min(HeadingWindowM, e.LengthM), s = arriving ? e.LengthM - w : 0;
        TrackSample a = Sample(e, dir, s), b = Sample(e, dir, s + w);
        return Math.Atan2(b.E - a.E, b.N - a.N);
    }

    /// <summary>The point <paramref name="s"/> metres along <paramref name="e"/> travelling in <paramref name="dir"/>.</summary>
    public static TrackSample Sample(GraphEdge e, int dir, double s)
    {
        var p = e.Points;
        double along = dir == 1 ? s : e.LengthM - s;
        int lo = 0, hi = p.Count - 2; // the leg holding `along`: the last one starting at or before it
        while (lo < hi) { int mid = (lo + hi + 1) / 2; if (p[mid].RoadOffsetM <= along) lo = mid; else hi = mid - 1; }
        if (dir == -1 && lo > 0 && p[lo].RoadOffsetM == along) lo--; // travelling back, a vertex belongs to the leg ahead, as forwards
        TrackSample a = p[lo], b = p[lo + 1];
        double seg = b.RoadOffsetM - a.RoadOffsetM, t = seg > 0 ? (along - a.RoadOffsetM) / seg : 0;
        double Lerp(double x, double y) => x + (y - x) * t;
        var (from, to) = dir == 1 ? (a, b) : (b, a);
        return new TrackSample(Lerp(a.E, b.E), Lerp(a.N, b.N), Lerp(a.H, b.H), Lerp(a.Lat, b.Lat), Lerp(a.Lon, b.Lon),
            Math.Atan2(to.E - from.E, to.N - from.N), e.Id, s, dir);
    }
}
