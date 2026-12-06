namespace OpenBike.Core.World;

/// <summary>A side street that leaves the network is closed to traffic with a row of black heritage bollards (the London filtered-street
/// look) instead of works barriers. Offsets across the street from its centreline, left to right.</summary>
public static class SideStreetClosure
{
    public const double MinGapM = 1.2, MaxGapM = 1.4, MaxKerbM = 0.6, KerbClearM = 0.3;

    public static double[] Bollards(double widthM)
    {
        // Fewest gaps whose even spacing is 1.2..1.4 m with the end bollards within 0.6 m of the kerbs (and not on them).
        for (var gaps = 1; gaps <= 64; gaps++)
        {
            double lo = Math.Max(MinGapM * gaps, widthM - 2 * (MaxKerbM - 0.05)), hi = Math.Min(MaxGapM * gaps, widthM - KerbClearM);
            if (lo > hi) continue;
            return [.. Enumerable.Range(0, gaps + 1).Select(i => -hi / 2 + hi * i / gaps)];
        }
        return [0]; // ponytail: a street too narrow for a row gets one bollard in the middle
    }
}
