namespace OpenBike.Core.World;

/// <summary>A side street that leaves the network is closed to traffic with a row of black heritage bollards (the London filtered-street
/// look) instead of works barriers. Offsets across the street from its centreline, left to right.</summary>
public static class SideStreetClosure
{
    public const double MinGapM = 1.2, MaxGapM = 1.4, MaxKerbM = 0.6, KerbClearM = 0.3, SingleUnderM = 2.6;

    public static double[] Bollards(double widthM)
    {
        if (widthM < SingleUnderM) return [0]; // a footpath or cycle track: one bollard in the middle, as the parks' paths have
        // Fewest gaps whose even spacing is 1.2..1.4 m with the end bollards within 0.6 m of the kerbs (and not on them).
        for (var gaps = 1; gaps <= 64; gaps++)
        {
            double lo = Math.Max(MinGapM * gaps, widthM - 2 * (MaxKerbM - 0.05)), hi = Math.Min(MaxGapM * gaps, widthM - KerbClearM);
            if (lo > hi) continue;
            return [.. Enumerable.Range(0, gaps + 1).Select(i => -hi / 2 + hi * i / gaps)];
        }
        return [0]; // ponytail: a street too narrow for a row gets one bollard in the middle
    }

    /// <summary>The bollards of a closure at (e, n) across a street heading <paramref name="headingRad"/> (as TrackSample.HeadingRad): each
    /// one's offset (as <see cref="Bollards"/>; + is at (e - o cos h, n + o sin h), the game's barrier frame) and the height of its foot,
    /// the higher of the ground under it and the street's ribbon, drawn flat across at <paramref name="ribbonH"/> (null: none drawn).
    /// So on a cross-sloping street no bollard floats over the low kerb or stands buried in the high bank.</summary>
    public static (double Offset, double FootH)[] Row(double e, double n, double headingRad, double widthM, double? ribbonH,
        Func<double, double, double> ground) =>
        [.. Bollards(widthM).Select(o => (o, Math.Max(ground(e - o * Math.Cos(headingRad), n + o * Math.Sin(headingRad)), ribbonH ?? double.MinValue)))];

    /// <summary>The height of the nearest of <paramref name="lines"/> ([e, n, h] points) at (e, n), along its nearest segment; null when
    /// none passes within <paramref name="maxM"/>.</summary>
    public static double? HeightNear(IEnumerable<IReadOnlyList<double[]>> lines, double e, double n, double maxM)
    {
        double? h = null; var best = maxM;
        foreach (var p in lines)
            for (var i = 0; i + 1 < p.Count; i++)
            {
                double[] a = p[i], b = p[i + 1];
                double de = b[0] - a[0], dn = b[1] - a[1], len2 = de * de + dn * dn;
                var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - a[0]) * de + (n - a[1]) * dn) / len2, 0, 1);
                var d = double.Hypot(e - a[0] - de * t, n - a[1] - dn * t);
                if (d <= best) (best, h) = (d, a[2] + (b[2] - a[2]) * t);
            }
        return h;
    }
}
