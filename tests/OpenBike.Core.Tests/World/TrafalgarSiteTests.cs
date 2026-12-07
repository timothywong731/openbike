using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class TrafalgarSiteTests
{
    static readonly HashSet<string> Both = ["nelson-column", "trafalgar-square"];
    const double Oe = 528000, On = 183200;

    static Vector2 At(double x, double y) { var (e, n) = TrafalgarSite.Bng(x, y); var v = WorldFrame.ToLocal(e, n, 0, Oe, On); return new(v.X, v.Z); }

    [Fact] public void Frame_RoundTripsAndPutsTheColumnAtItsOrigin()
    {
        Assert.Equal((TrafalgarSite.E, TrafalgarSite.N), TrafalgarSite.Bng(0, 0));
        var (e, n) = TrafalgarSite.Bng(0, -10);                   // frame -y: down Whitehall, bearing 163.3
        Assert.Equal(163.3, (Math.Atan2(e - TrafalgarSite.E, n - TrafalgarSite.N) * 180 / Math.PI + 360) % 360, 6);
        var (x, y) = TrafalgarSite.Local(TrafalgarSite.Bng(12.5, -7.25).E, TrafalgarSite.Bng(12.5, -7.25).N);
        Assert.Equal((12.5, -7.25), (Math.Round(x, 9), Math.Round(y, 9)));
    }

    [Fact] public void WalkersKeepOffTheSquaresSolids()
    {
        // The points the review found walkers crossing (frame metres from the column's axis), and the solids' interiors
        var roads = new FootpathNet.Roads(TrafalgarSite.WalkClearings(Both), Oe, On);
        foreach (var (x, y, what) in new[] {
            (52.4, 36.0, "the east side wall (OSM 221671318), where footway 267214216 runs on it"),
            (51.3, 10.6, "the police box's Bude column"), (52.3, 11.9, "beside the police box's column"),
            (-51.2, 10.9, "the south-west Bude column"), (-51.1, 28.2, "a west wall-lamp pier"),
            (-41.6, 62.0, "the Fourth Plinth's corner"), (-39.9, 59.5, "the Fourth Plinth"), (41.2, 59.5, "George IV's plinth"),
            (-40.1, 11.0, "Napier's plinth"), (40.5, 10.4, "Havelock's plinth"),
            (-16.7, 61.0, "the terrace wall"), (13.9, 66.0, "the east stair cheek"),
            (26.4, 48.6, "the east basin's coping"), (26.4, 40.0, "the east basin"), (-24.2, 34.1, "the west basin's pool"),
            (9.4, -9.4, "the south-east lion on its plinth"), (13.4, -13.4, "the south-east lion arm's steps"),
            (0, 0, "the column"), (9.5, 0, "the podium's steps"),
            (-16.1, 16.3, "a lamp standard"), (40.4, 70.9, "a Bude mast") })
            Assert.False(roads.Clear(At(x, y)), what);
        foreach (var (x, y, what) in new[] {
            (1.0, 34.0, "the lower square between the fountains"), (15.0, 0, "the square beside the podium, between two lions"),
            (0, -20.0, "the square south of the column"), (0, 66.0, "the central stair"), (-45.0, 40.0, "the square's west side") })
            Assert.True(roads.Clear(At(x, y)), what);
    }

    [Fact] public void WalkClearings_OnlyForTheModelsThere()
    {
        Assert.Empty(TrafalgarSite.WalkClearings(new HashSet<string>()));
        var column = new FootpathNet.Roads(TrafalgarSite.WalkClearings(new HashSet<string> { "nelson-column" }), Oe, On);
        Assert.False(column.Clear(At(9.5, 0)));        // the podium
        Assert.True(column.Clear(At(52.4, 36.0)));     // the side wall: the square's model is not there
        var square = new FootpathNet.Roads(TrafalgarSite.WalkClearings(new HashSet<string> { "trafalgar-square" }), Oe, On);
        Assert.True(square.Clear(At(9.5, 0)));
        Assert.False(square.Clear(At(52.4, 36.0)));
    }

    [LondonData] public void SquaresFootpaths_KeepOffItsSolids_AndStillCrossIt()
    {
        // As NetworkLife cuts each streamed chunk: every network road, then the square's solids. No walker (a pair's side step off the
        // path) comes within reach of a wall, plinth, lamp, basin or the podium, and walkers keep most of the square (847 of its 1219 m).
        var cuts = WalkerClearance.Cuts(RoadGraph.Load(London.Data.Value.World).Edges.Values, true).Concat(TrafalgarSite.WalkClearings(Both));
        var roads = new FootpathNet.Roads(cuts, Oe, On);
        var paths = new[] { "1059_360", "1059_361", "1060_360", "1060_361" }.SelectMany(c =>
            LifeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", c, "footpaths.json")), null, null).Footpaths).ToArray();
        var pieces = FootpathNet.Cut(paths, roads, Oe, On);
        var solids = TrafalgarSite.Solids(Both).ToArray();
        var inSquare = 0.0;
        foreach (var (points, closed) in pieces)
            for (var i = 0; i < points.Length - (closed ? 0 : 1); i++)
                for (var t = 0.0; t < 1; t += .25) {
                    var p = Vector2.Lerp(points[i], points[(i + 1) % points.Length], (float)t);
                    var (x, y) = TrafalgarSite.Local(Oe + p.X, On - p.Y);
                    if (Math.Abs(x) < 54 && y is > -20 and < 72) inSquare += Vector2.Distance(points[i], points[(i + 1) % points.Length]) / 4;
                    foreach (var s in solids) {
                        var gap = Gap(s, x, y) - s.ReachM - Pedestrians.PairSideM;
                        Assert.True(gap > 0, $"a footpath at frame ({x:0.0}, {y:0.0}) is {-gap:0.00} m into the solid at ({s.Points[0].X:0.0}, {s.Points[0].Y:0.0})");
                    }
                }
        Assert.True(inSquare > 600, $"only {inSquare:0} m of footpath left in the square");
    }

    /// <summary>How far (x, y) is from a solid's outline or line: negative inside an area.</summary>
    static double Gap(TrafalgarSite.Solid s, double x, double y)
    {
        var p = s.Points;
        var d = double.MaxValue;
        var inside = false;
        for (int i = 0, n = p.Length; i < (s.Area ? n : Math.Max(1, n - 1)); i++) {
            var (a, b) = (p[i], p[(i + 1) % n]);
            double dx = b.X - a.X, dy = b.Y - a.Y, l2 = dx * dx + dy * dy;
            var t = l2 > 0 ? Math.Clamp(((x - a.X) * dx + (y - a.Y) * dy) / l2, 0, 1) : 0;
            d = Math.Min(d, double.Hypot(x - a.X - t * dx, y - a.Y - t * dy));
            if (s.Area && (a.Y <= y) != (b.Y <= y) && x < a.X + (y - a.Y) / (b.Y - a.Y) * dx) inside = !inside;
        }
        return inside ? -d : d;
    }
}
