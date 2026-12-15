using System.Runtime.CompilerServices;

namespace OpenBike.Core.World;

/// <summary>The lane rule at placement time (furniture plan §4.4): the same corridor boxes the lane check walks (LaneCorridor.Boxes,
/// 1.9 m either side of every graph edge and every junction turn, LaneCorridor.Turns), in BNG. A prop is blocked when its vertical
/// extent overlaps the corridor's 0.15-2.3 m and its footprint, a disc r round (e, n) plus MarginM, touches any box. Built once per
/// graph (thousands of boxes per km, hashed in CellM cells); safe to read from any thread once built.</summary>
public sealed class LaneGuard
{
    /// <summary>MaxRadiusM: the widest footprint Blocks answers for exactly (a billboard's half width); wider ones are clamped to it.</summary>
    public const double HalfM = 1.9, MarginM = 0.15, MaxRadiusM = 3.5;
    const double CellM = 8;
    readonly List<OrientedBox> _boxes = [];
    readonly Dictionary<(int, int), List<int>> _cells = [];

    /// <param name="centrelines">The ridden centrelines (BNG e, n): the edges and the turns.</param>
    public LaneGuard(IEnumerable<IReadOnlyList<(double E, double N)>> centrelines, double halfM = HalfM)
    {
        foreach (var line in centrelines)
        {
            if (line.Count < 2) continue;
            // ponytail: the game frame mirrored (x e, z -n) without its origin: the boxes are symmetric, so left and right don't matter
            foreach (var b in LaneCorridor.Boxes([.. line.Select(p => (p.E, -p.N))], -halfM, halfM))
            {
                var i = _boxes.Count; _boxes.Add(b);
                var reach = double.Hypot(b.HalfLengthM, halfM) + MaxRadiusM + MarginM;   // a query reaching it from any cell it lists
                for (var x = Cell(b.X - reach); x <= Cell(b.X + reach); x++)
                    for (var z = Cell(b.Z - reach); z <= Cell(b.Z + reach); z++)
                    {
                        if (!_cells.TryGetValue((x, z), out var l)) _cells[(x, z)] = l = [];
                        l.Add(i);
                    }
            }
        }
    }

    static int Cell(double v) => (int)Math.Floor(v / CellM);

    static readonly ConditionalWeakTable<object, LaneGuard> Cache = new();

    /// <summary>The guard of a network's edges and their junction turns, made once per edge collection (the streamer passes the same
    /// array to every chunk).</summary>
    public static LaneGuard For(IReadOnlyCollection<GraphEdge> edges) => Cache.GetValue(edges, _ => new(
        edges.Select(e => (IReadOnlyList<(double, double)>)[.. e.Points.Select(p => (p.E, p.N))])
            .Concat(LaneCorridor.Turns(edges).Select(t => (IReadOnlyList<(double, double)>)[.. t.Points.Select(p => (p.E, p.N))]))));

    /// <summary>Would a prop r in radius at (e, n), standing from z0 to z1 m above the road, reach into a lane's corridor?</summary>
    public bool Blocks(double e, double n, double r, double z0 = 0, double z1 = 3)
    {
        if (z1 <= LaneCorridor.MinH || z0 >= LaneCorridor.MaxH) return false;   // ground-flush, or wholly overhead
        double x = e, z = -n, reach = Math.Min(r, MaxRadiusM) + MarginM;
        if (!_cells.TryGetValue((Cell(x), Cell(z)), out var l)) return false;
        foreach (var i in l)
        {
            var b = _boxes[i];
            double dx = x - b.X, dz = z - b.Z, u = dx * b.DirX + dz * b.DirZ, v = dx * b.DirZ - dz * b.DirX;
            double du = Math.Max(0, Math.Abs(u) - b.HalfLengthM), dv = Math.Max(0, Math.Max(b.FromRightM - v, v - b.ToLeftM));
            if (du * du + dv * dv <= reach * reach) return true;
        }
        return false;
    }
}
