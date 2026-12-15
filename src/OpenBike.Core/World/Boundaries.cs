using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>One boundary run of boundaries.json (worldbuild boundaries.py; docs/superpowers/specs/2026-12-14-street-furniture-layers.md):
/// its type T (iron-rail, railing-on-wall, dwarf-wall, brick-wall-tall, stone-parapet, fence-closeboard, fence-palisade, fence-chainlink,
/// fence-weldmesh, fence-bowtop, front-hedge, guard-rail-osm, hedge, heras-panel), height H in metres (0: the type's own), the polyline
/// Pts as [e, n, h] (BNG metres, ground height), its source Src ("osm/way/123" or "rule:front") and the Gaps along it, [s0, s1]
/// metres from its first point, where gates or open plots break it; Piers (R-FRONT, worldbuild's extra), metres along it where a plot
/// boundary's pier stands.</summary>
public sealed record BoundaryRun(string T, double H, double[][] Pts, string Src, double[][]? Gaps = null, double[]? Piers = null);

/// <summary>The area's boundaries.json; absent or unreadable: Empty, and the game falls back to the chunks' untyped railings.</summary>
public sealed class BoundariesData
{
    sealed record File(BoundaryRun?[]? Runs);
    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly BoundariesData Empty = new([]);

    public IReadOnlyList<BoundaryRun> Runs { get; }

    BoundariesData(BoundaryRun[] runs) => Runs = runs;

    public static BoundariesData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try
        {
            var f = JsonSerializer.Deserialize<File>(json, Options);
            return new([.. (f?.Runs ?? []).Where(r => r?.T is not null && r.Pts is { Length: >= 2 }).Select(r => r!)]);
        }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }
}

/// <summary>One piece of a boundary run as built: a Section (its centre, ground height, unit direction along the run and length), a
/// Post at a run's end or either edge of a cut or a gap, a Corner post where the run turns, or a Gate in a gate-wide gap.</summary>
public readonly record struct BoundaryPiece(BoundaryPieceKind Kind, double E, double N, double H, double Te, double Tn, double LengthM);

public enum BoundaryPieceKind { Section, Post, Corner, Gate }

/// <summary>A boundary run cut into its modular sections (furniture plan §4.4.4): SectionM long (a Heras panel HerasM), stretched to
/// fit each leg of the polyline whole; a section is kept only where <c>ok</c> holds at both its ends and its middle (the lane guard: a
/// run across a ridden road is cut 2.2 m either side of its centreline), and never inside one of the run's gaps. Posts close every
/// kept stretch, corners stand where the run turns more than CornerRad, gates in the gaps GateMinM-GateMaxM wide.</summary>
public static class BoundarySections
{
    public const double SectionM = 2, HerasM = 3.5, GateMinM = 0.8, GateMaxM = 1.4;
    static readonly double CornerRad = 20 * Math.PI / 180;

    public static double Length(string t) => t == "heras-panel" ? HerasM : SectionM;

    public static List<BoundaryPiece> Cut(BoundaryRun run, Func<double, double, bool> ok)
    {
        var pieces = new List<BoundaryPiece>();
        var pts = run.Pts;
        var gaps = run.Gaps ?? [];
        var unit = Length(run.T);
        bool InGap(double a, double b) => gaps.Any(g => g.Length >= 2 && a < g[1] && b > g[0]);
        double at = 0;
        var open = false;   // the last section was kept: a cut after it closes with a post
        (double E, double N, double H) last = default;
        double lte = 0, ltn = 0;
        for (var i = 0; i + 1 < pts.Length; i++)
        {
            double[] a = pts[i], b = pts[i + 1];
            var len = double.Hypot(b[0] - a[0], b[1] - a[1]);
            if (len < 1e-3) continue;
            double te = (b[0] - a[0]) / len, tn = (b[1] - a[1]) / len;
            if (open && i > 0 && Math.Abs(Math.Atan2(lte * tn - ltn * te, lte * te + ltn * tn)) > CornerRad)
                pieces.Add(new(BoundaryPieceKind.Corner, a[0], a[1], a[2], te, tn, 0));
            var count = Math.Max(1, (int)Math.Round(len / unit));
            var step = len / count;
            for (var j = 0; j < count; j++)
            {
                double f0 = j * step, f1 = f0 + step, fm = (f0 + f1) / 2;
                (double E, double N, double H) P(double f) => (a[0] + te * f, a[1] + tn * f, a[2] + (b[2] - a[2]) * f / len);
                var (s, m, e) = (P(f0), P(fm), P(f1));
                var kept = !InGap(at + f0, at + f1) && ok(s.E, s.N) && ok(m.E, m.N) && ok(e.E, e.N);
                if (kept && !open) pieces.Add(new(BoundaryPieceKind.Post, s.E, s.N, s.H, te, tn, 0));
                if (!kept && open) pieces.Add(new(BoundaryPieceKind.Post, last.E, last.N, last.H, lte, ltn, 0));
                if (kept) pieces.Add(new(BoundaryPieceKind.Section, m.E, m.N, m.H, te, tn, step));
                open = kept; last = e; (lte, ltn) = (te, tn);
            }
            at += len;
        }
        if (open) pieces.Add(new(BoundaryPieceKind.Post, last.E, last.N, last.H, lte, ltn, 0));
        // a gate in each gate-wide gap, on the run at the gap's middle; a post at each plot boundary's pier off the gaps
        foreach (var (mid, kind) in gaps.Where(g => g.Length >= 2 && g[1] - g[0] is >= GateMinM and <= GateMaxM)
            .Select(g => ((g[0] + g[1]) / 2, BoundaryPieceKind.Gate))
            .Concat((run.Piers ?? []).Where(s => !InGap(s - 0.2, s + 0.2)).Select(s => (s, BoundaryPieceKind.Post))))
        {
            double run0 = 0;
            for (var i = 0; i + 1 < pts.Length; i++)
            {
                double[] a = pts[i], b = pts[i + 1];
                var len = double.Hypot(b[0] - a[0], b[1] - a[1]);
                if (mid > run0 + len) { run0 += len; continue; }
                var f = len < 1e-9 ? 0 : (mid - run0) / len;
                var (ge, gn) = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f);
                if (ok(ge, gn) && !pieces.Any(p => p.Kind == BoundaryPieceKind.Post && double.Hypot(p.E - ge, p.N - gn) < 0.3))
                    pieces.Add(new(kind, ge, gn, a[2] + (b[2] - a[2]) * f, (b[0] - a[0]) / Math.Max(len, 1e-9), (b[1] - a[1]) / Math.Max(len, 1e-9), 0));
                break;
            }
        }
        return pieces;
    }
}
