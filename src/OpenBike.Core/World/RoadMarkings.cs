namespace OpenBike.Core.World;

/// <summary>What a mark is painted or laid in: road paint, the red surfacing of bus lanes, granite kerbs, tactile paving.</summary>
public enum Paint { White, Yellow, Red, BusRed, CycleBlue, Granite, TactileBuff, TactileRed }

/// <summary>A cell of the markings atlas (game/assets/textures/ground/markings.png, tools/assets/road_markings.py); Solid is plain paint.</summary>
public enum Glyph { Solid, LookRight, LookLeft, BusLane, Ahead, Left, Right, AheadLeft, AheadRight, Cycle, GiveWay, Blister }

/// <summary>Which way a glyph's top points, in road terms: Ahead = +s (the road's point order), Right = +offset (right of +s).</summary>
public enum Up { Ahead, Back, Right, Left }

/// <summary>Surface: under the paint (bus lane red). Paint: on the road. Footway: on the pavement behind the kerb (tactile paving).</summary>
public enum Layer { Surface, Paint, Footway }

/// <summary>One flat mark in road terms: a strip from (S0, O0) to (S1, O1) (metres along the road, metres right of its centreline),
/// W wide across that line. A transverse line has S0 == S1. A glyph fills the strip, its top pointing Up.</summary>
public readonly record struct Mark(double S0, double O0, double S1, double O1, double W, Paint Paint, Glyph Glyph = Glyph.Solid, Up Up = Up.Ahead,
    Layer Layer = Layer.Paint);

/// <summary>A granite kerb along one side (Side -1 left, 1 right) from S0 to S1, dropped flush at each crossing in Drops.</summary>
public sealed record KerbRun(double S0, double S1, int Side, IReadOnlyList<double> Drops, double InsetM = 0, double WidthM = RoadMarkings.KerbW);

/// <summary>A stretch of a road with one OSM way's tags; Rev: the way runs against the road's point order.</summary>
public sealed record MarkSpan(double From, WayTags Tags, bool Rev = false);

/// <summary>A road to mark: its centreline (BNG e, n, h), carriageway width (WidthAt: a width that changes along it), its stretches of
/// tags (sorted by From; none: an untagged road) and its tag in the carriageway index (its own ribbon is never "another road").
/// EdgeLines: a park or ceremonial road, with edge lines along the kerbs that carry no other line (<see cref="RoadMarkings.ParkRoad"/>).
/// Cars: a network edge that carries motor traffic, kerbed end to end whatever way each stretch matched.</summary>
public sealed record MarkRoad(string Id, double[][] Points, double WidthM, IReadOnlyList<MarkSpan> Spans, int Tag, Func<double, double>? WidthAt = null,
    bool EdgeLines = false, bool Cars = false, int RoundaboutDir = 0);

/// <summary>A centreline: arc length, points and frames along it (BNG). Right of travel is (tn, -te).</summary>
public sealed class Track
{
    readonly double[][] _p;
    readonly double[] _cum;
    public double Length => _cum[^1];

    public Track(IReadOnlyList<double[]> pts)
    {
        var keep = new List<double[]>();
        foreach (var p in pts)
            if (keep.Count == 0 || double.Hypot(p[0] - keep[^1][0], p[1] - keep[^1][1]) > 1e-3) keep.Add(p);
        if (keep.Count < 2) throw new ArgumentException("a track needs two distinct points");
        _p = [.. keep];
        _cum = new double[_p.Length];
        for (var i = 1; i < _p.Length; i++) _cum[i] = _cum[i - 1] + double.Hypot(_p[i][0] - _p[i - 1][0], _p[i][1] - _p[i - 1][1]);
    }

    int Seg(double s)
    {
        var k = Array.BinarySearch(_cum, s);
        return Math.Clamp(k < 0 ? ~k - 1 : k, 0, _p.Length - 2);
    }

    internal IEnumerable<double> Breaks(double start, double end)
    {
        for (var i = Seg(start) + 1; i < _cum.Length && _cum[i] < end - .001; i++)
            if (_cum[i] > start + .001) yield return _cum[i];
    }

    /// <summary>Position, height (0 when the points have none) and unit tangent at arc length s (clamped to the track).</summary>
    public (double E, double N, double H, double Te, double Tn) At(double s)
    {
        s = Math.Clamp(s, 0, Length);
        var i = Seg(s);
        double[] a = _p[i], b = _p[i + 1];
        var len = _cum[i + 1] - _cum[i];
        var f = (s - _cum[i]) / len;
        double H(double[] p) => p.Length > 2 ? p[2] : 0;
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, H(a) + (H(b) - H(a)) * f, (b[0] - a[0]) / len, (b[1] - a[1]) / len);
    }

    /// <summary>The point <paramref name="o"/> metres right of the centreline at s.</summary>
    public (double E, double N) Offset(double s, double o)
    {
        var (e, n, _, te, tn) = At(s);
        return (e + tn * o, n - te * o);
    }

    /// <summary>The arc length of the nearest centreline point and its distance.</summary>
    public (double S, double D) Nearest(double e, double n)
    {
        (double S, double D) best = (0, double.MaxValue);
        for (var i = 0; i + 1 < _p.Length; i++)
        {
            double ae = _p[i][0], an = _p[i][1], de = _p[i + 1][0] - ae, dn = _p[i + 1][1] - an, len2 = de * de + dn * dn;
            var t = Math.Clamp(((e - ae) * de + (n - an) * dn) / len2, 0, 1);
            var d = double.Hypot(e - ae - de * t, n - an - dn * t);
            if (d < best.D) best = (_cum[i] + t * Math.Sqrt(len2), d);
        }
        return best;
    }

    /// <summary>Where the segment a-b crosses the centreline (arc length), if it does.</summary>
    public double? Cross(double[] a, double[] b)
    {
        for (var i = 0; i + 1 < _p.Length; i++)
        {
            double px = _p[i][0], py = _p[i][1], rx = _p[i + 1][0] - px, ry = _p[i + 1][1] - py, sx = b[0] - a[0], sy = b[1] - a[1];
            var den = rx * sy - ry * sx;
            if (Math.Abs(den) < 1e-9) continue;
            double qx = a[0] - px, qy = a[1] - py, t = (qx * sy - qy * sx) / den, u = (qx * ry - qy * rx) / den;
            if (t is >= 0 and <= 1 && u is >= 0 and <= 1) return _cum[i] + t * (_cum[i + 1] - _cum[i]);
        }
        return null;
    }
}

/// <summary>The carriageways around the roads being marked (BNG): where each runs, its half width and rank, so a road knows where another
/// one crosses or joins it, which is busier, and which roads merely continue it (the next OSM way of the same street, straight on).</summary>
public sealed class Carriageways
{
    readonly LineIndex _index = new();
    readonly Dictionary<int, (double[][] Pts, int Rank)> _roads = [];

    public Carriageways Add(int tag, IReadOnlyList<double[]> pts, double halfM, int rank = -1)
    {
        if (pts.Count < 2) return this;
        _index.Add(pts, halfM, tag); _roads[tag] = ([.. pts], rank);
        return this;
    }

    public int Rank(int tag) => _roads.TryGetValue(tag, out var r) ? r.Rank : -1;

    public bool Near(double e, double n, double marginM, Func<int, bool> include) => _index.Near(e, n, marginM, include);

    // the unit direction from a to b, and a point about 6 m in from an end (at == 0: the first point)
    static (double, double) Dir(double[] a, double[] b) { var d = Math.Max(double.Hypot(b[0] - a[0], b[1] - a[1]), 1e-9); return ((b[0] - a[0]) / d, (b[1] - a[1]) / d); }
    static double[] Inward(IReadOnlyList<double[]> p, bool first)
    {
        var walked = 0.0;
        for (var k = 1; k < p.Count; k++)
        {
            double[] a = p[first ? k - 1 : p.Count - k], b = p[first ? k : p.Count - 1 - k];
            walked += double.Hypot(b[0] - a[0], b[1] - a[1]);
            if (walked >= 6) return b;
        }
        return p[first ? p.Count - 1 : 0];
    }

    /// <summary>The roads (tags) that carry this one straight on at either end: an end within 2 m of its end, heading on within 40 degrees.</summary>
    public HashSet<int> Continuations(int self, IReadOnlyList<double[]> pts)
    {
        var res = new HashSet<int>();
        foreach (var first in new[] { true, false })
        {
            var end = first ? pts[0] : pts[^1];
            var (oe, on) = Dir(Inward(pts, first), end);   // leaving this road at that end
            foreach (var (tag, r) in _roads)
                if (tag != self)
                    foreach (var rf in new[] { true, false })
                    {
                        var rend = rf ? r.Pts[0] : r.Pts[^1];
                        if (double.Hypot(rend[0] - end[0], rend[1] - end[1]) > 2) continue;
                        var (de, dn) = Dir(rend, Inward(r.Pts, rf));
                        if (oe * de + on * dn > 0.766) res.Add(tag);
                    }
        }
        return res;
    }
}

/// <summary>Road markings and kerbs after the Traffic Signs Regulations and General Directions 2016 (TSRGD, Crown copyright, OGL v3) at
/// the nominal sizes of the Traffic Signs Manual chapter 5 for streets up to 40 mph. Marks lie flat on the road: never a lane obstacle.
/// Kerbs stand KerbUpM over the road, under the lane corridor's 0.15 m floor.</summary>
public static class RoadMarkings
{
    // Longitudinal lines (diagrams 1004 centre, 1005 lane, 1008 hazard warning): mark, gap, width.
    public const double CentreDashM = 4, CentreGapM = 5, LineW = 0.10, HazardDashM = 6, HazardGapM = 3, HazardW = 0.15, HazardM = 30;
    public const double MinCentreWidthM = 5.0;                    // TSM: no centre line on narrower roads
    // Give way (1003: two broken lines 0.6 m marks, 0.3 m gaps, 0.2 m wide, 0.3 m apart; 1023 triangle 15 m before it).
    public const double GiveWayDashM = 0.6, GiveWayGapM = 0.3, TransverseW = 0.2, GiveWayPairM = 0.5, TriangleBackM = 15, TriangleM = 2.8, TriangleW = 1.25;
    public const double StopLineW = 0.2, StopBackM = 3.0, AslDepthM = 5.0;   // 1001 stop line; 1001.2 advanced stop line box
    // Crossings: 1048 zebra stripes (0.6 m white, 0.6 m gap), crossing 3 m wide; 1003.1 give way 1.1 m before; 1001.3 zig-zags 8 x 2 m,
    // 500 mm across the 100 mm line's outer edges (the Pedestrian Crossing Regulations 1997 drawing TSRGD 2016 carries on: apexes 0.2 m
    // either side of the line's centre), 250 mm from the kerb; 1055.1 studs as broken lines; squares (cycle crossings) 0.5 m at 1 m.
    public const double CrossingHalfM = 1.5, StripeW = 0.6, StripePitchM = 1.2, ZebraGiveWayM = 1.1, ZigM = 2, Zigs = 8, ZigAmpM = 0.20;
    public const double SquareM = 0.5, SquarePitchM = 1.0;
    /// <summary>A signal crossing with another road this close along the street (a junction's crossing, set back by the corner's
    /// radius: its <see cref="CrossingLine.Clear"/>) belongs to the signal junction: no zig-zags.</summary>
    public const double JunctionCrossingM = 15;
    // Kerbside (1018.1 double yellow, 1017 single, red routes the same in red; 1028.4 bays): from the kerb face.
    public const double KerbLine1M = 0.25, KerbLine2M = 0.45, BayM = 2.0;
    public const double TrackInsetM = CycleLaneM + KerbW;
    public const double BusLaneM = 3.0, BusLineW = 0.25, CycleLaneM = 1.5, CycleLineW = 0.15, TextEveryM = 150, SymbolEveryM = 100;
    public const double ArrowM = 4, ArrowW = 1.0;
    public const double EdgeLineM = 0.225;                         // 1012.1 edge line: 100 mm, its centre this far in from the kerb face
    public const double BeaconBackM = 0.55;                        // a Belisha beacon's post: on the footway, this far behind the kerb face
    public const double BeaconAlongM = CrossingHalfM + 0.3;        // ... and this far from the crossing's centre line: clear of the blister (1.4) and the flush dropped kerb (DropHalfM)
    // Kerbs: BS EN 1340 granite, 0.19 m wide here (tools/assets/urban.py kerb()), 0.10 m upstand, 0.02 m dropped, 1 m ramps.
    public const double KerbUpM = 0.10, KerbDropM = 0.02, KerbW = 0.19, DropHalfM = 1.6, RampM = 1.0, BlisterRedM = 1.2, BlisterBuffM = 0.8;
    /// <summary>Landcover classes (worldbuild terrain.py): urban paving (footways are not rasterised, so they read as it), water, and the
    /// road raster's asphalt.</summary>
    public const byte Paving = 0, Water = 2, Asphalt = 4;

    public const int MajorRank = 5; // tertiary and above, including their links
    static readonly Dictionary<string, int> Rank = new()
    {
        ["motorway"] = 9, ["trunk"] = 8, ["primary"] = 7, ["secondary"] = 6, ["tertiary"] = MajorRank, ["busway"] = 5, ["unclassified"] = 4,
        ["residential"] = 4, ["living_street"] = 3, ["service"] = 2,
    };

    /// <summary>The Royal Parks' ceremonial red asphalt, by name (OSM tags almost none of it; worldbuild/markings.py RED_NAMES).</summary>
    public static bool RedRoad(string name) => name is "The Mall" or "Constitution Hill" or "Queen's Gardens" or "Queens Gardens" or "Spur Road";

    /// <summary>The Royal Parks' roads (the red ones, the Outer Circle, the Carriage Drives, Serpentine Road, the Wellington Arch track):
    /// edge lines along their kerbs (diagram 1012.1), as the concepts show; London's town streets carry yellow lines or bays instead.</summary>
    public static bool ParkRoad(string name) => RedRoad(name) || name is "Outer Circle" or "North Carriage Drive" or "West Carriage Drive"
        or "South Carriage Drive" or "Serpentine Road" or "Wellington Arch";

    /// <summary>A way's rank among carriageways (trunk 8 ... service 2; -1 for a track, footway or plaza): where two roads overlap, the
    /// higher (or either of two equal) owns the paint there.</summary>
    public static int RankOf(WayTags t) => Rank.TryGetValue(t.Hw.EndsWith("_link") ? t.Hw[..^5] : t.Hw, out var r) ? r : -1;

    /// <summary>Does this way carry motor traffic (its markings: centre and lane lines, kerbside lines, bus lanes)?</summary>
    public static bool Carriageway(WayTags t) => Rank.ContainsKey(t.Hw.EndsWith("_link") ? t.Hw[..^5] : t.Hw);

    // Width includes the cycle space. Only motor lanes count towards OSM lanes and turn:lanes.
    internal static double CycleSpace(WayTags t, int side, bool rev, double width)
    {
        if (Side(t.Track, side, rev) is not null) return width >= 10.5 ? 2.3 : TrackInsetM;
        return Side(t.Cycle, side, rev) is not null && Side(t.Bus, side, rev) is null ? CycleLaneM : 0;
    }

    static double LaneEdge(WayTags t, bool rev, double width, double fraction)
    {
        var left = CycleSpace(t, -1, rev, width);
        var right = CycleSpace(t, 1, rev, width);
        return left + Math.Max(0, width - left - right) * fraction - width / 2;
    }

    /// <summary>Lanes forward (along +s) and back on a stretch, and the centre line's offset as a fraction of the half width (-1 left kerb).</summary>
    public static (int Fwd, int Back, double CentreFrac) Lanes(WayTags t, bool rev, double widthM)
    {
        var oneway = t.Oneway * (rev ? -1 : 1);
        var motorWidth = widthM - CycleSpace(t, -1, rev, widthM) - CycleSpace(t, 1, rev, widthM);
        var n = t.Lanes ?? (oneway != 0 ? (motorWidth >= 6.5 ? 2 : 1) : widthM >= (Carriageway(t) ? MinCentreWidthM : 3) ? 2 : 1); // a two-way track: one each way
        n = Math.Max(1, n);
        int wf = t.Fwd ?? (t.Oneway == 1 ? n : t.Oneway == -1 ? 0 : n / 2), wb = t.Bwd ?? n - wf;
        if (t.Fwd is null && t.Bwd is not null) wf = n - wb;
        var (f, b) = rev ? (wb, wf) : (wf, wb);
        if (f + b <= 0) (f, b) = (oneway < 0 ? 0 : 1, oneway < 0 ? 1 : 0);
        return (f, b, widthM > 0 ? LaneEdge(t, rev, widthM, (double)f / (f + b)) * 2 / widthM : 0);
    }

    internal static string? Side(string? v, int side, bool rev) => v is null ? null :
        v == "both" || v == (side < 0 != rev ? "left" : "right") ? v : null;

    /// <summary>Side-street gullies against the outer kerb, clear of junction mouths, dividers and dropped crossings.</summary>
    public static IEnumerable<(double S, int Side)> Gullies(IReadOnlyList<KerbRun> kerbs)
    {
        foreach (var k in kerbs)
        {
            if (k.InsetM > 0 || k.S1 - k.S0 < 10) continue;
            var count = (int)Math.Ceiling((k.S1 - k.S0) / 36);
            for (var i = 0; i < count; i++)
            {
                var s = k.S0 + (i + .5) * (k.S1 - k.S0) / count;
                if (k.Drops.All(d => Math.Abs(d - s) > DropHalfM + RampM + .5)) yield return (s, k.Side);
            }
        }
    }

    /// <summary>The marks and kerbs of one road. <paramref name="others"/>: every carriageway near it (this road tagged road.Tag): where
    /// another one is, kerbs and kerbside lines stop and a road end meets a junction. <paramref name="kerbOk"/>(e, n): may a kerb stand here
    /// (not where an authored landmark already has its own). No paint lies where a road of the same or a higher rank overlaps this one (a
    /// junction's box belongs to the busier road), no tactile paving on any other carriageway; the roads that only continue this one are
    /// neither junctions nor overlaps. Beacons: the Belisha beacons' placement points (road terms) at the zebras, one on each kerb at each
    /// end of the crossing, on the footway behind the kerb (never on a carriageway, so never in a lane). <paramref name="ground"/>(e, n): the
    /// landcover class there (null off the grid): a kerb (not a car edge's) needs ground behind it that is not asphalt or water, where the road raster and
    /// the mapped carriageways disagree (Hyde Park Corner), and tactile paving needs footway paving under it.</summary>
    public static (List<Mark> Marks, List<KerbRun> Kerbs, List<(double S, double O)> Beacons) Place(MarkRoad road, MarkingsData data, Carriageways others,
        Func<double, double, bool>? kerbOk = null, Func<double, double, byte?>? ground = null)
    {
        var marks = new List<Mark>(); var kerbs = new List<KerbRun>(); var beacons = new List<(double S, double O)>();
        var t = new Track(road.Points);
        var len = t.Length;
        double Half(double s) => (road.WidthAt?.Invoke(s) ?? road.WidthM) / 2;
        var spans = road.Spans.Count > 0 ? road.Spans : [new MarkSpan(0, WayTags.None)];
        // The game's island may combine opposing OSM ways. Paint every arm in its ride direction.
        if (road.RoundaboutDir != 0)
            spans = spans.Select(sp => sp with { Tags = sp.Tags with {
                Round = 1, Oneway = sp.Rev ? -road.RoundaboutDir : road.RoundaboutDir,
                Fwd = null, Bwd = null, TurnF = null, TurnB = null
            } }).ToArray();
        (int I, double From, double To) SpanAt(double s) { var i = 0; while (i + 1 < spans.Count && spans[i + 1].From <= s) i++; return (i, i == 0 ? 0 : spans[i].From, i + 1 < spans.Count ? spans[i + 1].From : len); }
        var cont = others.Continuations(road.Tag, road.Points);
        bool OnOther(double e, double n, double margin) => others.Near(e, n, margin, tg => tg != road.Tag && !cont.Contains(tg));
        bool CentreOnOther(double s, double margin) { var (e, n, _, _, _) = t.At(s); return OnOther(e, n, margin); }

        // Where the road ends at a junction: walk in from the end until the centreline leaves the other carriageway (its kerb line).
        double? Mouth(double from, int dir, double maxM = 25)
        {
            if (!CentreOnOther(from, 0.05)) return null;
            for (var d = 0.5; d <= maxM && from - dir * d >= 0 && from - dir * d <= len; d += 0.5)
                if (!CentreOnOther(from - dir * d, 0.05))
                {
                    double lo = d - 0.5, hi = d;   // the kerb line to 5 cm
                    while (hi - lo > 0.05) { var mid = (lo + hi) / 2; if (CentreOnOther(from - dir * mid, 0.05)) lo = mid; else hi = mid; }
                    return from - dir * hi;
                }
            return null;
        }

        // Kerb lines: clear (the kerbside paint) where no other carriageway is and a kerb may stand. The kerb itself also drops where the
        // ground 0.5 m and 1.5 m behind it is asphalt or water (two depths: a narrow island the raster only half covers keeps its kerb), but
        // never on a car edge (kerbed end to end: the Serpentine Bridge, the Mall), and its edge line runs on over the at-grade apron.
        bool Bare(double s, int side, double back) => t.Offset(Math.Min(s, len), side * (Half(s) + KerbW + back)) is var (ge, gn)
            && ground?.Invoke(ge, gn) is Asphalt or Water;
        var clear = new Dictionary<int, List<(double A, double B)>>(); var kerbClear = new Dictionary<int, List<(double A, double B)>>();
        List<(double A, double B)> Runs(Func<double, bool> ok)
        {
            var runs = new List<(double, double)>(); double? start = null; var last = 0.0;
            for (var s = 0.0; s <= len + 1e-6; s += 1)
                if (ok(s)) { start ??= s; last = Math.Min(s, len); }
                else if (start is { } a) { runs.Add((a, last)); start = null; }
            if (start is { } a2) runs.Add((a2, len));
            return [.. runs.Select(r => (A: r.Item1 + (r.Item1 > 0 ? 0.5 : 0), B: r.Item2 - (r.Item2 < len ? 0.5 : 0))).Where(r => r.B - r.A >= 2)];
        }
        foreach (var side in new[] { -1, 1 })
        {
            // A tight return can fold its inside kerb back across the same carriageway (Westferry Road).
            bool Ok(double s) => t.Offset(Math.Min(s, len), side * (Half(s) + 0.1)) is var (e, n)
                && !OnOther(e, n, 0.05) && !others.Near(e, n, -0.35, tag => tag == road.Tag) && kerbOk?.Invoke(e, n) != false;
            clear[side] = Runs(Ok);
            kerbClear[side] = road.Cars || ground is null ? clear[side] : Runs(s => Ok(s) && !(Bare(s, side, 0.5) && Bare(s, side, 1.5)));
        }
        bool KerbAt(int side, double s) => kerbClear[side].Any(r => s >= r.A && s <= r.B);
        var myRank = spans.Max(sp => RankOf(sp.Tags));
        bool Covered(double e, double n, double margin) => others.Near(e, n, margin, tg => tg != road.Tag && !cont.Contains(tg) && others.Rank(tg) >= myRank);

        // Crossings over this road.
        var crossings = new List<(double S, CrossingLine C)>();
        var box = road.Points.Aggregate((E0: double.MaxValue, N0: double.MaxValue, E1: double.MinValue, N1: double.MinValue),
            (b, p) => (Math.Min(b.E0, p[0]), Math.Min(b.N0, p[1]), Math.Max(b.E1, p[0]), Math.Max(b.N1, p[1])));
        foreach (var c in data.CrossingsNear(box.E0 - 20, box.N0 - 20, box.E1 + 20, box.N1 + 20))
            for (var i = 0; i + 1 < c.Points.Length; i++)
                if (t.Cross(c.Points[i], c.Points[i + 1]) is { } s && s > 2 && s < len - 2 && !crossings.Any(x => Math.Abs(x.S - s) < 4))
                {
                    var (ce, cn, _, _, _) = t.At(s);
                    if (!Covered(ce, cn, -0.3)) crossings.Add((s, c));   // where a busier road overlaps, that road marks it
                    break;
                }
        crossings.Sort((a, b) => a.S.CompareTo(b.S));

        var blockedCentre = new List<(double, double)>(); var hazard = new List<(double, double)>(); var blockedKerbside = new List<(double, double)>();
        var blockedLanes = new List<(double, double)>(); var zigAreas = new List<(double A, double Z)>();

        foreach (var (s, c) in crossings)
        {
            var span = spans[SpanAt(s).I];
            var (f, b, cf) = Lanes(span.Tags, span.Rev, Half(s) * 2);
            double h = Half(s), co = cf * h;
            var controlled = c.Kind is "zebra" or "signals";
            if (controlled)
            {
                // the approach line: 1003.1 give way at a zebra, 1001 stop line at signals
                var back = c.Kind == "zebra" ? ZebraGiveWayM : StopBackM;
                var zig0 = Zig0(c);
                foreach (var dir in new[] { 1, -1 })
                {
                    if ((dir > 0 ? f : b) == 0) continue;
                    var at = s - dir * (CrossingHalfM + back);
                    var (o0, o1) = dir > 0 ? (-h + 0.15, b == 0 ? h - 0.15 : co) : (f == 0 ? -h + 0.15 : co, h - 0.15);
                    if (c.Kind == "zebra") Across(marks, at, o0, o1, TransverseW, Paint.White, GiveWayDashM, GiveWayGapM);
                    else Across(marks, at, o0, o1, StopLineW, Paint.White);
                }
                // 1001.3 zig-zags: a stand-alone crossing's controlled area, Zigs marks each side, ending 0.5 m short of the next road's
                // mouth (two marks or none). A junction's signal crossings have none (TSRGD 2016 Sch. 14, TSM ch. 5): their stop lines and
                // studs only. Both from the crossing's Clear, measured over the whole road set: never from this chunk's own side roads.
                // A car-free track has none: no motor traffic to keep from stopping or overtaking there. Nor over the next controlled
                // crossing's own approach line (two less than about 21 m apart): the area stops there, to run on as one between them.
                var (ahead, behind) = ClearAlong(c, t, s);
                if ((road.Cars || Carriageway(span.Tags)) && (c.Kind == "zebra" || Math.Min(ahead, behind) > JunctionCrossingM))
                    foreach (var dir in new[] { 1, -1 })
                    {
                        var room = Math.Min(dir > 0 ? ahead : behind, dir > 0 ? len - s : s) - zig0;   // to the next road or the road's end
                        var n = Math.Min(Zigs, (int)Math.Floor((room - 0.5) / ZigM + 1e-9));
                        if (n < 2) continue;
                        var (a, z) = dir > 0 ? (s + zig0, s + zig0 + n * ZigM) : (s - zig0 - n * ZigM, s - zig0);
                        foreach (var (s2, c2) in crossings)
                            if (c2.Kind is "zebra" or "signals")
                            {
                                if (s2 > s) z = Math.Min(z, s2 - Zig0(c2));
                                else if (s2 < s) a = Math.Max(a, s2 + Zig0(c2));
                            }
                        if (z - a >= ZigM) zigAreas.Add((a, z));   // two marks of 1 m at least, or none
                    }
                blockedCentre.Add((s - zig0, s + zig0)); blockedKerbside.Add((s - zig0, s + zig0)); blockedLanes.Add((s - zig0, s + zig0));
                // 1029 LOOK RIGHT / LOOK LEFT on the carriageway at each kerb, read from the kerb
                var oneway = f == 0 ? -1 : b == 0 ? 1 : 0;
                foreach (var side in new[] { -1, 1 })
                {
                    var right = oneway == 0 || oneway == -side;   // a one-way's far kerb looks the other way
                    var o = side * (h - 0.25 - 0.3);
                    marks.Add(new Mark(s - 1.2, o, s + 1.2, o, 0.6, Paint.White, right ? Glyph.LookRight : Glyph.LookLeft, side < 0 ? Up.Right : Up.Left));
                }
            }
            if (c.Kind == "zebra")
            {
                for (var o = -h + 0.15 + StripeW / 2; o + StripeW / 2 <= h - 0.15; o += StripePitchM)
                    marks.Add(new Mark(s - CrossingHalfM, o, s + CrossingHalfM, o, StripeW, Paint.White));
                foreach (var side in new[] { -1, 1 })
                    foreach (var q in new[] { s - BeaconAlongM, s + BeaconAlongM })
                    {
                        var o = side * (Half(q) + BeaconBackM);
                        if (KerbAt(side, q) && t.Offset(q, o) is var (be, bn) && !OnOther(be, bn, 0)) beacons.Add((q, o));
                    }
            }
            if (c.Kind == "signals")
                foreach (var e in new[] { -CrossingHalfM, CrossingHalfM })
                    Across(marks, s + e, -h + 0.15, h - 0.15, 0.15, Paint.White, 0.3, 0.3);
            if (c.Kind == "cycle")
                foreach (var e in new[] { -CrossingHalfM - 0.1, CrossingHalfM + 0.1 })
                    Across(marks, s + e, -h + 0.15, h - 0.15, SquareM, Paint.White, SquareM, SquarePitchM - SquareM);
            if (c.Kind is "cycle" or "plain") { blockedKerbside.Add((s - DropHalfM, s + DropHalfM)); blockedCentre.Add((s - CrossingHalfM, s + CrossingHalfM)); }
            blockedLanes.Add((s - CrossingHalfM - 0.5, s + CrossingHalfM + 0.5));
            // tactile paving behind the dropped kerbs: red blister at controlled crossings, buff at the rest (DfT guidance)
            if (c.Tactile != 0)
                foreach (var side in new[] { -1, 1 })
                    if (KerbAt(side, s) && t.Offset(s, side * (Half(s) + KerbW + 0.6)) is var (te0, tn0) && !OnOther(te0, tn0, 0)
                        && ground?.Invoke(te0, tn0) is null or Paving)
                    {
                        var depth = controlled ? BlisterRedM : BlisterBuffM;
                        double o0 = side * (h + KerbW), o1 = side * (h + KerbW + depth);
                        marks.Add(new Mark(s - 1.4, (o0 + o1) / 2, s + 1.4, (o0 + o1) / 2, depth, controlled ? Paint.TactileRed : Paint.TactileBuff,
                            Glyph.Blister, Up.Ahead, Layer.Footway));
                    }
        }

        // The controlled areas' zig-zags at both kerbs and the centre, laid once: two crossings' areas that meet run on as one between them
        // (TSM ch. 5), its marks stretched to fit, so the marks stay in step and never cross (laid twice they made diamonds).
        zigAreas.Sort();
        var areas = new List<(double A, double Z)>();
        foreach (var r in zigAreas)
            if (areas.Count > 0 && r.A <= areas[^1].Z + 1e-6) areas[^1] = (areas[^1].A, Math.Max(areas[^1].Z, r.Z));
            else areas.Add(r);
        foreach (var (a, z) in areas)
        {
            blockedKerbside.Add((a, z)); blockedCentre.Add((a, z));
            var span = spans[SpanAt((a + z) / 2).I];
            var (f, b, _) = Lanes(span.Tags, span.Rev, Half((a + z) / 2) * 2);
            // the kerb lines' outer edges 250 mm from the kerb (0.50 - ZigAmpM - LineW / 2: SI 1997/2400 diagram 1)
            var lines = new List<Func<double, double>> { q => -Half(q) + 0.50, q => Half(q) - 0.50 };
            if (f > 0 && b > 0) lines.Add(q => Lanes(span.Tags, span.Rev, Half(q) * 2).CentreFrac * Half(q));
            var count = Math.Max(2, (int)Math.Round((z - a) / ZigM));
            foreach (var o in lines)
                for (var k = 0; k < count; k++)
                {
                    double q0 = a + (z - a) * k / count, q1 = a + (z - a) * (k + 1) / count;
                    var sign = k % 2 == 0 ? -1 : 1;
                    marks.Add(new Mark(q0, o(q0) + sign * ZigAmpM, q1, o(q1) - sign * ZigAmpM, LineW, Paint.White));
                }
        }

        // Road ends: give way where the way gives way, else just stop the centre line at the junction.
        foreach (var (end, dir) in new[] { (len, 1), (0.0, -1) })
        {
            var span = spans[dir > 0 ? spans.Count - 1 : 0];
            if (Mouth(end, dir) is not { } m) continue;
            var (ee, en, _, _, _) = t.At(end);
            var gives = span.Tags.Giveway?.Any(p => double.Hypot(p[0] - ee, p[1] - en) < 4) == true && Carriageway(span.Tags);
            var (f, b, cf) = Lanes(span.Tags, span.Rev, Half(m) * 2);
            var line = m - dir * 0.3;
            blockedCentre.Add(dir > 0 ? (line - 0.5, len) : (0, line + 0.5)); blockedLanes.Add(dir > 0 ? (line, len) : (0, line));
            if (!gives || (dir > 0 ? f : b) == 0) continue;
            double h = Half(line), co = cf * h;
            var (o0, o1) = dir > 0 ? (-h + 0.1, b == 0 ? h - 0.1 : co) : (f == 0 ? -h + 0.1 : co, h - 0.1);
            Across(marks, line, o0, o1, TransverseW, Paint.White, GiveWayDashM, GiveWayGapM);
            Across(marks, line - dir * GiveWayPairM, o0, o1, TransverseW, Paint.White, GiveWayDashM, GiveWayGapM);
            hazard.Add(dir > 0 ? (line - HazardM, line) : (line, line + HazardM));
            var tri = line - dir * TriangleBackM;
            if (tri > TriangleM && tri < len - TriangleM && (o1 - o0) > TriangleW + 0.4)
                marks.Add(new Mark(tri - TriangleM / 2, (o0 + o1) / 2, tri + TriangleM / 2, (o0 + o1) / 2, TriangleW, Paint.White, Glyph.GiveWay, dir > 0 ? Up.Back : Up.Ahead));
        }

        // Junction signals (OSM traffic_signals nodes): a stop line on each approach, an advanced stop line where a cycle lane arrives.
        // UK mappers put a signal node on each side of a signal crossing, about 10 m out: one within a controlled crossing's reach (its stop
        // line and zig-zags) is that crossing's. A node marks the junction at it or just ahead of it (mapped on the approach); with no
        // junction there it marks nothing.
        const double crossingReach = CrossingHalfM + StopBackM + 0.1 + Zigs * ZigM;
        double? JunctionAhead(double s0, int dir)
        {
            for (var d = 0.0; d <= 12; d += 0.5)
            {
                var q = s0 + dir * d;
                if (q < 0 || q > len) break;
                if (CentreOnOther(q, 0.05)) return Mouth(q, dir, 20);
            }
            return null;
        }
        foreach (var sg in data.Signals)
        {
            if (sg[0] < box.E0 - 15 || sg[0] > box.E1 + 15 || sg[1] < box.N0 - 15 || sg[1] > box.N1 + 15) continue;
            var (sj, d) = t.Nearest(sg[0], sg[1]);
            if (d > Half(sj) + 2 || crossings.Any(x => Math.Abs(x.S - sj) < (x.C.Kind is "zebra" or "signals" ? crossingReach : 10))) continue;
            var stops = new List<double>();
            foreach (var dir in new[] { 1, -1 })
            {
                var span = spans[SpanAt(sj).I];
                var (f, b, cf) = Lanes(span.Tags, span.Rev, Half(sj) * 2);
                if ((dir > 0 ? f : b) == 0 || JunctionAhead(sj, dir) is not { } m) continue;
                var stop = m - dir * 2.0;
                if (stop < 1 || stop > len - 1) continue;
                double h = Half(stop), co = cf * h;
                var (o0, o1) = dir > 0 ? (-h + 0.1, b == 0 ? h - 0.1 : co) : (f == 0 ? -h + 0.1 : co, h - 0.1);
                var near = dir > 0 ? -1 : 1;
                var asl = Side(span.Tags.Cycle, near, span.Rev) is not null && Carriageway(span.Tags);
                Across(marks, stop, o0, o1, StopLineW, Paint.White);
                stops.Add(stop);
                if (asl)
                {
                    var motor = stop - dir * AslDepthM;
                    Across(marks, motor, o0, o1, StopLineW, Paint.White);
                    marks.Add(new Mark(stop - dir * 3.4, (o0 + o1) / 2, stop - dir * 1.6, (o0 + o1) / 2, 0.9, Paint.White, Glyph.Cycle, dir > 0 ? Up.Ahead : Up.Back));
                    stops.Add(motor);
                }
            }
            if (stops.Count > 0) { blockedCentre.Add((stops.Min(), stops.Max())); blockedLanes.Add((stops.Min(), stops.Max())); }
        }

        // Yellow box junctions (1043) where OSM maps one on this road.
        foreach (var bx in data.Boxes)
        {
            var (sb, d) = t.Nearest(bx[0], bx[1]);
            if (d > Half(sb) + 1) continue;
            var h = Half(sb);
            if (sb - h < 0 || sb + h > len) continue;
            BoxJunction(marks, sb, h);
            blockedCentre.Add((sb - h, sb + h)); blockedLanes.Add((sb - h, sb + h)); blockedKerbside.Add((sb - h, sb + h));
        }

        // Per stretch: centre and lane lines, kerbside lines, bus and cycle lanes, turn arrows.
        for (var i = 0; i < spans.Count; i++)
        {
            var sp = spans[i];
            double a = i == 0 ? 0 : sp.From, z = i + 1 < spans.Count ? spans[i + 1].From : len;
            if (z - a < 0.5) continue;
            var tg = sp.Tags;
            var car = Carriageway(tg);
            var mid = (a + z) / 2;
            var (f, b, cf) = Lanes(tg, sp.Rev, Half(mid) * 2);
            var n = f + b;
            var lines = tg.Nolines == 0 && tg.Round == 0 || tg.Round != 0 && n >= 2;
            if (!car && Half(mid) * 2 > 6) lines = false;   // a wide car-free plaza (Apsley Way) has no lines
            if (lines && f > 0 && b > 0 && Half(mid) * 2 >= (car ? MinCentreWidthM : 3))
            {
                Func<double, double> co = q => LaneEdge(tg, sp.Rev, 2 * Half(q), (double)f / n);
                foreach (var (p, q) in Subtract([(a, z)], [.. blockedCentre, .. hazard]))
                    Along(marks, p, q, co, LineW, Paint.White, CentreDashM, CentreGapM);
                foreach (var (p, q) in Subtract(Intersect([(a, z)], hazard), blockedCentre))
                    Along(marks, p, q, co, HazardW, Paint.White, HazardDashM, HazardGapM);
            }
            if (lines && n >= 2)
                for (var k = 1; k < n; k++)
                {
                    if (k == f && f > 0 && b > 0) continue;   // the centre line
                    var kk = k;
                    foreach (var (p, q) in Subtract([(a, z)], blockedLanes))
                        Along(marks, p, q, s => LaneEdge(tg, sp.Rev, 2 * Half(s), (double)kk / n), LineW, Paint.White, CentreDashM, CentreGapM);
                }
            // A separately mapped cycleway has its own ribbon. Preserve ceremonial red and paved paths.
            if (tg.Hw == "cycleway" && !road.Cars && tg.Red == 0 && tg.Surf is null && Half(mid) >= 1)
            {
                foreach (var (p, q) in Subtract([(a, z)], blockedCentre))
                {
                    bool both = tg.Oneway == 0 && Half(mid) >= 1.5;
                    for (var s = p + 5; s < q - 2; s += 42)
                    {
                        double off = both ? Half(s) / 2 : 0;
                        var up = (tg.Oneway < 0) != sp.Rev && !both ? Up.Back : Up.Ahead;
                        marks.Add(new Mark(s - .85, -off, s + .85, -off, .82, Paint.White, Glyph.Cycle, up));
                        if (both) marks.Add(new Mark(s - .85, off, s + .85, off, .82, Paint.White, Glyph.Cycle, Up.Back));
                    }
                }
            }
            var edged = road.EdgeLines && (car || Half(mid) * 2 <= 6);   // a park road, or its track (not a wide plaza)
            if (!car && !edged) continue;
            foreach (var side in new[] { -1, 1 })
            {
                var runs = Subtract(Intersect([(a, z)], clear[side]), blockedKerbside);
                var traffic = side < 0 ? Up.Ahead : Up.Back;   // the nearside lane's traffic (keep left)
                var track = car && Side(tg.Track, side, sp.Rev) is not null;
                var bus = car && !track && Side(tg.Bus, side, sp.Rev) is not null && (side < 0 ? f : b) > 0;
                var cycle = !bus && (track || car && Side(tg.Cycle, side, sp.Rev) is not null);
                if (bus)
                    foreach (var (p, q) in runs)
                    {
                        Along(marks, p, q, s => side * (Half(s) - BusLaneM / 2), BusLaneM, Paint.BusRed, layer: Layer.Surface);
                        Along(marks, p, q, s => side * (Half(s) - BusLaneM), BusLineW, Paint.White);
                        for (var s = p + 12; s + 2 < q; s += TextEveryM)
                            marks.Add(new Mark(s - 0.8, side * (Half(s) - BusLaneM / 2), s + 0.8, side * (Half(s) - BusLaneM / 2), BusLaneM - 0.6,
                                Paint.White, Glyph.BusLane, traffic));
                    }
                if (cycle)
                    foreach (var (p, q) in runs)
                    {
                        // Clear of driveways, crossings and stop boxes. Ramp down at both ends of each island.
                        var inset = CycleSpace(tg, side, sp.Rev, road.WidthM);
                        var width = inset > TrackInsetM ? 1.85 : CycleLaneM;
                        bool island = track && road.WidthAt is null && road.WidthM >= 8.5 && q - p > 8;
                        if (island)
                            foreach (var (lo, hi) in Subtract([(p, q)], blockedCentre))
                                if (hi - lo > 8)
                                    kerbs.Add(new KerbRun(lo + 1, hi - 1, side, [lo - DropHalfM + 1, hi + DropHalfM - 1], inset, inset - width));
                        if (track || Half(mid) >= 3.5)
                            Along(marks, p, q, s => side * (Half(s) - width / 2), width - .04, Paint.CycleBlue, layer: Layer.Surface);
                        Along(marks, p, q, s => side * (Half(s) - width + (island ? .1 : 0)), CycleLineW, Paint.White);
                        for (var s = p + (track && q - p > 22 ? 14 : 6); s + 2 < q; s += track ? 42 : SymbolEveryM)
                            marks.Add(new Mark(s - 0.9, side * (Half(s) - width / 2), s + 0.9, side * (Half(s) - width / 2), 0.9,
                                Paint.White, Glyph.Cycle, traffic));
                    }
                var kerb = !car || cycle ? null : sp.Rev ? (side < 0 ? tg.KerbR : tg.KerbL) : (side < 0 ? tg.KerbL : tg.KerbR);
                if (edged && !bus && !cycle && kerb is null)   // 1012.1 edge line, cut like the kerbside lines
                    foreach (var (p, q) in runs)
                        Along(marks, p, q, s => side * (Half(s) - EdgeLineM), LineW, Paint.White);
                foreach (var (p, q) in runs)
                    switch (kerb)
                    {
                        case "dy" or "dr":
                            var paint = kerb == "dy" ? Paint.Yellow : Paint.Red;
                            Along(marks, p, q, s => side * (Half(s) - KerbLine1M), LineW, paint);
                            Along(marks, p, q, s => side * (Half(s) - KerbLine2M), LineW, paint);
                            break;
                        case "sy":
                            Along(marks, p, q, s => side * (Half(s) - KerbLine1M), LineW, Paint.Yellow);
                            break;
                        case "bay" when q - p >= 6:
                            Along(marks, p, q, s => side * (Half(s) - BayM), LineW, Paint.White);
                            foreach (var e in new[] { p, q })
                                Across(marks, e, side < 0 ? -Half(e) + 0.1 : Half(e) - BayM, side < 0 ? -Half(e) + BayM : Half(e) - 0.1, LineW, Paint.White);
                            break;
                    }
            }
            if (!car) continue;
            // 1038/1039 lane arrows from turn:lanes, near the end the lanes lead to
            foreach (var (turn, dir) in new[] { (sp.Rev ? tg.TurnB : tg.TurnF, sp.Rev ? -1 : 1), (sp.Rev ? tg.TurnF : tg.TurnB, sp.Rev ? 1 : -1) })
            {
                var count = dir > 0 ? f : b;
                if (turn is null || count == 0 || z - a < 20) continue;
                var lanes = turn.Split('|');
                if (lanes.Length != count) continue;
                var end = dir > 0 ? z : a;
                foreach (var back in z - a >= 45 ? new[] { 10.0, 32.0 } : new[] { 10.0 })
                {
                    var s = end - dir * back;
                    if (blockedLanes.Any(r => s > r.Item1 - ArrowM && s < r.Item2 + ArrowM)) continue;
                    var left = LaneEdge(tg, sp.Rev, 2 * Half(s), 0);
                    var right = LaneEdge(tg, sp.Rev, 2 * Half(s), 1);
                    var laneW = (right - left) / n;
                    for (var k = 0; k < lanes.Length; k++)
                    {
                        var glyph = ArrowFor(lanes[k]);
                        if (glyph is null) continue;
                        var o = dir > 0 ? left + (k + 0.5) * laneW : right - (k + 0.5) * laneW;
                        marks.Add(new Mark(s - ArrowM / 2, o, s + ArrowM / 2, o, Math.Min(ArrowW, laneW * 0.6), Paint.White, glyph.Value, dir > 0 ? Up.Ahead : Up.Back));
                    }
                }
            }
        }

        if (road.RoundaboutDir != 0)
        {
            foreach (var (a, z) in Subtract([(0, len)], blockedLanes))
            {
                if (z - a < 12) continue;
                var s = (a + z) / 2;
                var span = spans[SpanAt(s).I];
                var (f, b, _) = Lanes(span.Tags, span.Rev, 2 * Half(s));
                for (var k = 0; k < f + b; k++)
                {
                    var o = LaneEdge(span.Tags, span.Rev, 2 * Half(s), (k + .5) / (f + b));
                    marks.Add(new Mark(s - ArrowM / 2, o, s + ArrowM / 2, o, ArrowW, Paint.White, Glyph.Ahead,
                        road.RoundaboutDir > 0 ? Up.Ahead : Up.Back));
                }
            }
        }
        marks.RemoveAll(m => m.Layer != Layer.Footway && t.Offset((m.S0 + m.S1) / 2, (m.O0 + m.O1) / 2) is var (me, mn) && Covered(me, mn, -0.3));
        // Kerbs line a carriageway or the ceremonial red asphalt (Constitution Hill is a cycleway in OSM, kerbed in life); a stretch over
        // a park path (footway, untagged, a cycle track, the paved plaza by Wellington Arch even where it is named red) has none. A car
        // edge is a carriageway end to end: its kerbs never break where a stretch matched a side way (the Serpentine Bridge's cycle track).
        var bare = road.Cars ? [] : spans.Select((sp, i) => (Sp: sp, From: i == 0 ? 0 : sp.From, To: i + 1 < spans.Count ? spans[i + 1].From : len))
            .Where(x => !Carriageway(x.Sp.Tags) && !(x.Sp.Tags.Red == 1 && x.Sp.Tags.Surf is null)).Select(x => (x.From, x.To)).ToList();
        foreach (var side in new[] { -1, 1 })
            foreach (var (a, z) in Subtract(kerbClear[side], bare).Where(r => r.Item2 - r.Item1 >= 2))
                kerbs.Add(new KerbRun(a, z, side, [.. crossings.Select(c => c.S).Where(s => s >= a - DropHalfM && s <= z + DropHalfM)]));
        // A separate cycleway already has its own centreline. Only border the side beside a motor road.
        if (!road.Cars && spans.Any(sp => sp.Tags.Hw == "cycleway" && sp.Tags.Surf is null && sp.Tags.Red == 0))
            foreach (var side in new[] { -1, 1 })
            {
                bool BesideRoad(double s)
                {
                    var tags = spans[SpanAt(s).I].Tags;
                    if (tags.Hw != "cycleway" || tags.Surf is not null || tags.Red != 0) return false;
                    var (e, n) = t.Offset(s, side * (Half(s) + .18));
                    return others.Near(e, n, 2.4, tag => tag != road.Tag && others.Rank(tag) >= 0);
                }
                foreach (var (a, z) in Subtract(Intersect(Runs(BesideRoad), clear[side]), [.. blockedCentre, .. blockedKerbside]))
                {
                    if (z - a < 9) continue;
                    kerbs.Add(new KerbRun(a + 1, z - 1, side, [a + 1 - DropHalfM, z - 1 + DropHalfM]));
                    Along(marks, a + 1, z - 1, s => side * (Half(s) - .18), .08, Paint.White);
                }
            }
        return (marks, kerbs, beacons);
    }

    /// <summary>A controlled crossing's controlled area starts this far from its centre line: just past its give way or stop line.</summary>
    static double Zig0(CrossingLine c) => CrossingHalfM + (c.Kind == "zebra" ? ZebraGiveWayM : StopBackM) + 0.1;

    /// <summary>A controlled crossing's <see cref="CrossingLine.Clear"/> at s on this track: metres clear ahead (+s) and behind
    /// (infinite when it has none): ahead is the crossing's left where the track heads to the left of its line as drawn.</summary>
    static (double Ahead, double Behind) ClearAlong(CrossingLine c, Track t, double s)
    {
        if (c.Clear is not [var left, var right]) return (double.PositiveInfinity, double.PositiveInfinity);
        var (_, _, _, te, tn) = t.At(s);
        double de = c.Points[^1][0] - c.Points[0][0], dn = c.Points[^1][1] - c.Points[0][1];
        return de * tn - dn * te > 0 ? (left, right) : (right, left);
    }

    /// <summary>The atlas arrow for one lane of turn:lanes ("through", "left;through", ...), or null (none, or one not drawn).</summary>
    public static Glyph? ArrowFor(string lane)
    {
        var parts = lane.Split(';').Select(p => p.Replace("slight_", "").Replace("sharp_", "").Trim()).ToHashSet();
        bool T = parts.Contains("through"), L = parts.Contains("left"), R = parts.Contains("right");
        return (T, L, R) switch
        {
            (true, false, false) => Glyph.Ahead, (false, true, false) => Glyph.Left, (false, false, true) => Glyph.Right,
            (true, true, false) => Glyph.AheadLeft, (true, false, true) => Glyph.AheadRight, _ => null,
        };
    }

    /// <summary>The kerb's height over the road at s: dropped flush at each crossing, ramping back up over RampM.</summary>
    public static double KerbHeight(KerbRun k, double s)
    {
        var up = KerbUpM;
        foreach (var d in k.Drops)
        {
            var x = Math.Abs(s - d);
            up = Math.Min(up, x <= DropHalfM ? KerbDropM : x >= DropHalfM + RampM ? KerbUpM : KerbDropM + (KerbUpM - KerbDropM) * (x - DropHalfM) / RampM);
        }
        return up;
    }

    // A longitudinal line from p to q at offset o(s): dashed (anchored at s = 0) or solid in 3 m pieces, so it follows the road and its width.
    static void Along(List<Mark> m, double p, double q, Func<double, double> o, double w, Paint paint, double dash = 0, double gap = 0, Layer layer = Layer.Paint)
    {
        if (q - p < 0.3) return;
        if (dash <= 0)
        {
            var pieces = Math.Max(1, (int)Math.Ceiling((q - p) / 3));
            for (var k = 0; k < pieces; k++)
            {
                double a = p + (q - p) * k / pieces, b = p + (q - p) * (k + 1) / pieces;
                m.Add(new Mark(a, o(a), b, o(b), w, paint, Layer: layer));
            }
            return;
        }
        var pitch = dash + gap;
        for (var a = Math.Floor(p / pitch) * pitch; a < q; a += pitch)
        {
            double s0 = Math.Max(a, p), s1 = Math.Min(a + dash, q);
            if (s1 - s0 >= Math.Min(0.5, dash * 0.5)) m.Add(new Mark(s0, o(s0), s1, o(s1), w, paint, Layer: layer));
        }
    }

    // A transverse line across the road at s from offset o0 to o1, w deep: solid, or dashed from o0.
    static void Across(List<Mark> m, double s, double o0, double o1, double w, Paint paint, double dash = 0, double gap = 0)
    {
        if (o1 - o0 < 0.1) return;
        if (dash <= 0) { m.Add(new Mark(s, o0, s, o1, w, paint)); return; }
        for (var o = o0; o < o1 - 0.05; o += dash + gap) m.Add(new Mark(s, o, s, Math.Min(o + dash, o1), w, paint));
    }

    // 1043 yellow box: the border and diagonals both ways 2 m apart, within s +- h.
    static void BoxJunction(List<Mark> m, double s, double h)
    {
        const double W = 0.15, Step = 2;
        Across(m, s - h, -h, h, W, Paint.Yellow); Across(m, s + h, -h, h, W, Paint.Yellow);
        m.Add(new Mark(s - h, -h, s + h, -h, W, Paint.Yellow)); m.Add(new Mark(s - h, h, s + h, h, W, Paint.Yellow));
        for (var c = -2 * h + Step; c < 2 * h; c += Step)
            foreach (var sign in new[] { 1, -1 })
            {
                // the line x - sign*y = c clipped to the square [-h, h]^2 (x along s, y across)
                double x0 = Math.Max(-h, c - h), x1 = Math.Min(h, c + h);
                if (x1 - x0 < 0.2) continue;
                m.Add(new Mark(s + x0, sign * (x0 - c), s + x1, sign * (x1 - c), W, Paint.Yellow));
            }
    }

    /// <summary>The intervals of <paramref name="a"/> outside every interval of <paramref name="cut"/>.</summary>
    public static List<(double, double)> Subtract(IEnumerable<(double, double)> a, IEnumerable<(double, double)> cut)
    {
        var res = a.ToList();
        foreach (var (c0, c1) in cut)
            res = [.. res.SelectMany(r => new[] { (r.Item1, Math.Min(r.Item2, c0)), (Math.Max(r.Item1, c1), r.Item2) }).Where(r => r.Item2 - r.Item1 > 1e-6)];
        return res;
    }

    /// <summary>The overlaps of <paramref name="a"/> with <paramref name="b"/>.</summary>
    public static List<(double, double)> Intersect(IEnumerable<(double, double)> a, IEnumerable<(double, double)> b) =>
        [.. a.SelectMany(x => b.Select(y => (Math.Max(x.Item1, y.Item1), Math.Min(x.Item2, y.Item2)))).Where(r => r.Item2 - r.Item1 > 1e-6)];
}
