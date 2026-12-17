using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>Turns a road's marks and kerbs (RoadMarkings.Place) into one mesh in the game's local frame: paint quads flat on the road
/// (vertex colour = paint, UV = its atlas cell), granite kerbs swept along the edges, tactile paving on the footway behind them.</summary>
public static class RoadMarkingMesh
{
    /// <summary>The atlas is 4 x 4 cells in Glyph order (cell 0, Solid, is plain white).</summary>
    public const int AtlasCells = 4;
    const float Pad = 0.004f;                       // a cell's inset, so mipmaps don't bleed the neighbour in
    const float SurfaceLift = 0.002f, PaintLift = 0.006f, FootwayLift = 0.075f, KerbStepM = 1.8f, FaceSink = 0.06f;
    /// <summary>The deepest a kerb's back reaches below its top (the 0.10 m upstand and a bedded stone).</summary>
    public const double KerbBackM = 0.35;

    /// <summary>A cell's UV rectangle (u0, v0, u1, v1).</summary>
    public static (float U0, float V0, float U1, float V1) Cell(Glyph g)
    {
        int i = (int)g, x = i % AtlasCells, y = i / AtlasCells;
        const float c = 1f / AtlasCells;
        return (x * c + Pad, y * c + Pad, (x + 1) * c - Pad, (y + 1) * c - Pad);
    }

    /// <summary>Linear albedo: worn thermoplastic white and primrose yellow, red-route red, TfL red surfacing, silver-grey granite,
    /// buff and red blister paving (docs/art/surfaces.md).</summary>
    public static Vector3 Colour(Paint p) => p switch
    {
        Paint.White => new(0.62f, 0.61f, 0.58f),
        Paint.Yellow => new(0.66f, 0.40f, 0.035f),
        Paint.Red => new(0.36f, 0.025f, 0.022f),
        Paint.CycleBlue => new(0.032f, 0.085f, 0.136f),
        Paint.BusRed => new(0.20f, 0.045f, 0.040f),
        Paint.Granite => new(0.24f, 0.235f, 0.225f),
        Paint.TactileBuff => new(0.40f, 0.30f, 0.17f),
        _ => new(0.22f, 0.07f, 0.055f),  // TactileRed
    };

    /// <summary>The mesh of <paramref name="road"/>'s marks and kerbs. lift: its ribbon's height over the track; ground(e, n): the
    /// terrain's height (the kerbs' backs and the tactile paving meet it); keep(e, n): is this piece ours (a chunk keeps what lies in it);
    /// kerb(s, side): the kerb stone's colour (linear) there, null for the granite (StreetRules.KerbColour: concrete or granite).</summary>
    public static MeshData Build(MarkRoad road, IReadOnlyList<Mark> marks, IReadOnlyList<KerbRun> kerbs, double originE, double originN, float lift,
        Func<double, double, double> ground, Func<double, double, bool>? keep = null, Func<double, int, Vector3?>? kerb = null)
    {
        var t = new Track(road.Points);
        double Half(double s) => (road.WidthAt?.Invoke(s) ?? road.WidthM) / 2;
        var b = new MeshBuilders.Builder(marks.Count * 4 + kerbs.Sum(k => (int)((k.S1 - k.S0) / KerbStepM + 2) * 16), marks.Count * 6);
        Vector3 L(double e, double n, double h) => WorldFrame.ToLocal(e, n, h, originE, originN);
        double Road(double s) => t.At(s).H + lift;

        // A long dash can bridge a sharp change of gradient. Split solid paint at the
        // centreline samples there so it follows the ribbon (Churchill Place).
        IEnumerable<Mark> Conform()
        {
            foreach (var mark in marks)
            {
                if (mark.Glyph == Glyph.Solid && mark.S1 - mark.S0 > 1 &&
                    Math.Abs(Road((mark.S0 + mark.S1) / 2) - (Road(mark.S0) + Road(mark.S1)) / 2) > .025)
                {
                    var part = mark;
                    foreach (var s in t.Breaks(mark.S0, mark.S1))
                    {
                        var offset = mark.O0 + (mark.O1 - mark.O0) * (s - mark.S0) / (mark.S1 - mark.S0);
                        yield return part with { S1 = s, O1 = offset };
                        part = part with { S0 = s, O0 = offset };
                    }
                    yield return part;
                }
                else yield return mark;
            }
        }

        foreach (var m in Conform())
        {
            var (e0, n0) = t.Offset(m.S0, m.O0); var (e1, n1) = t.Offset(m.S1, m.O1);
            double de = e1 - e0, dn = n1 - n0, d = double.Hypot(de, dn);
            if (d < 1e-4 || keep?.Invoke((e0 + e1) / 2, (n0 + n1) / 2) == false) continue;
            double pe = dn / d * m.W / 2, pn = -de / d * m.W / 2;   // half the width, to the right of the line
            (double E, double N, double S)[] c = [(e0 - pe, n0 - pn, m.S0), (e0 + pe, n0 + pn, m.S0), (e1 - pe, n1 - pn, m.S1), (e1 + pe, n1 + pn, m.S1)];
            double Y((double E, double N, double S) q) => m.Layer switch
            {
                Layer.Footway => Math.Max(ground(q.E, q.N) + FootwayLift, Road(q.S) + RoadMarkings.KerbDropM),
                Layer.Surface => Road(q.S) + SurfaceLift,
                _ => Road(q.S) + PaintLift,
            };
            var col = Colour(m.Paint);
            var (u0, v0, u1, v1) = Cell(m.Glyph);
            var uv = new (float U, float V)[4];
            if (m.Glyph == Glyph.Solid) Array.Fill(uv, ((u0 + u1) / 2, (v0 + v1) / 2));
            else
            {
                var (_, _, _, te, tn) = t.At((m.S0 + m.S1) / 2);
                var (ue, un) = m.Up switch { Up.Ahead => (te, tn), Up.Back => (-te, -tn), Up.Right => (tn, -te), _ => (-tn, te) };
                var (re, rn) = (un, -ue);                                // read along the up direction turned clockwise
                double ce = (e0 + e1) / 2, cn = (n0 + n1) / 2;
                var ra = c.Select(q => (q.E - ce) * re + (q.N - cn) * rn).ToArray();
                var ua = c.Select(q => (q.E - ce) * ue + (q.N - cn) * un).ToArray();
                double rmax = Math.Max(ra.Max(Math.Abs), 1e-6), umax = Math.Max(ua.Max(Math.Abs), 1e-6);
                for (var k = 0; k < 4; k++)
                    uv[k] = ((float)(u0 + (ra[k] / rmax * 0.5 + 0.5) * (u1 - u0)), (float)(v0 + (0.5 - ua[k] / umax * 0.5) * (v1 - v0)));
            }
            var idx = new int[4];
            for (var k = 0; k < 4; k++) idx[k] = b.Vert(L(c[k].E, c[k].N, Y(c[k])), Vector3.UnitY, col.X, col.Y, col.Z, uv[k].U, uv[k].V);
            b.Tri(idx[0], idx[2], idx[1], Vector3.UnitY);
            b.Tri(idx[1], idx[2], idx[3], Vector3.UnitY);
        }

        var granite = Colour(Paint.Granite);
        var unit = 0;
        foreach (var k in kerbs)
        {
            // samples every KerbStepM or less, plus the drop and ramp ends so the drops are crisp
            var ss = new SortedSet<double> { k.S0, k.S1 };
            var steps = Math.Max(1, (int)Math.Ceiling((k.S1 - k.S0) / KerbStepM));
            for (var i = 1; i < steps; i++) ss.Add(k.S0 + (k.S1 - k.S0) * i / steps);
            foreach (var d in k.Drops)
                foreach (var x in new[] { -RoadMarkings.DropHalfM - RoadMarkings.RampM, -RoadMarkings.DropHalfM, RoadMarkings.DropHalfM, RoadMarkings.DropHalfM + RoadMarkings.RampM })
                    if (d + x > k.S0 && d + x < k.S1) ss.Add(d + x);
            var s = ss.ToArray();
            for (var i = 0; i + 1 < s.Length; i++, unit++)
            {
                double a = s[i], z = s[i + 1];
                double edge0 = Half(a) - k.InsetM, edge1 = Half(z) - k.InsetM;
                var (fe0, fn0) = t.Offset(a, k.Side * edge0); var (fe1, fn1) = t.Offset(z, k.Side * edge1);
                var (be0, bn0) = t.Offset(a, k.Side * (edge0 + RoadMarkings.KerbW)); var (be1, bn1) = t.Offset(z, k.Side * (edge1 + RoadMarkings.KerbW));
                if (keep?.Invoke((fe0 + be1) / 2, (fn0 + bn1) / 2) == false) continue;
                double ya = Road(a), yz = Road(z), ta = ya + RoadMarkings.KerbHeight(k, a), tz = yz + RoadMarkings.KerbHeight(k, z);
                // the back meets the terrain, but never hangs more than KerbBackM below the top (a bridge deck over a lake or a railway)
                double ga = Math.Max(Math.Min(ground(be0, bn0) - 0.05, ta - 0.05), ta - KerbBackM),
                    gz = Math.Max(Math.Min(ground(be1, bn1) - 0.05, tz - 0.05), tz - KerbBackM);
                if (k.InsetM > 0) (ga, gz) = (ya - FaceSink, yz - FaceSink);
                var shade = (float)(0.93 + 0.12 * Hash(unit + road.Id.Sum(ch => ch)));   // each stone a touch different
                var stone = kerb?.Invoke((a + z) / 2, k.Side) ?? granite;
                var (cr, cg, cb) = (stone.X * shade, stone.Y * shade, stone.Z * shade);
                var (_, _, _, te, tn) = t.At((a + z) / 2);
                var outward = Vector3.Normalize(new Vector3((float)tn, 0, (float)te)) * k.Side;   // local frame: right of travel is (tn, 0, te)
                // A 15 mm eased edge catches the light. The drop is shallower at driveway ramps.
                const float bevel = .015f;
                var top0 = L(fe0, fn0, ta); var top1 = L(fe1, fn1, tz);
                var lip0 = top0 - Vector3.UnitY * Math.Min(bevel, (float)(ta - ya) * .5f);
                var lip1 = top1 - Vector3.UnitY * Math.Min(bevel, (float)(tz - yz) * .5f);
                var cap0 = Vector3.Lerp(top0, L(be0, bn0, ta), bevel / (float)RoadMarkings.KerbW);
                var cap1 = Vector3.Lerp(top1, L(be1, bn1, tz), bevel / (float)RoadMarkings.KerbW);
                // Negative V distinguishes stone from the painted atlas. U is continuous along the kerb, including drops.
                void Quad(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 nrm, float v0, float v1)
                {
                    int i0 = b.Vert(p0, nrm, cr, cg, cb, (float)a, v0), i1 = b.Vert(p1, nrm, cr, cg, cb, (float)z, v0),
                        i2 = b.Vert(p2, nrm, cr, cg, cb, (float)z, v1), i3 = b.Vert(p3, nrm, cr, cg, cb, (float)a, v1);
                    b.Tri(i0, i1, i2, nrm); b.Tri(i0, i2, i3, nrm);
                }
                Quad(L(fe0, fn0, ya - FaceSink), L(fe1, fn1, yz - FaceSink), lip1, lip0, -outward, -1, -2);
                Quad(lip0, lip1, cap1, cap0, Vector3.Normalize(Vector3.UnitY - outward), -2, -2.1f);
                Quad(cap0, cap1, L(be1, bn1, tz), L(be0, bn0, ta), Vector3.UnitY, -2.1f, -3);
                Quad(L(be0, bn0, ta), L(be1, bn1, tz), L(be1, bn1, gz), L(be0, bn0, ga), outward, -3, -4);
            }
        }
        return b.Build();
    }

    static double Hash(int i)
    {
        unchecked { var x = (uint)i * 2654435761u; x ^= x >> 15; x *= 2246822519u; x ^= x >> 13; return (x & 0xffff) / 65535.0; }
    }
}
