namespace OpenBike.Core.Rides;

/// <summary>An on-route stretch of a ride: ride distance <paramref name="RideStartM"/> to <paramref name="RideEndM"/> covered route
/// progress from <paramref name="RouteStartM"/>, metre for metre.</summary>
public sealed record RouteSpan(double RideStartM, double RideEndM, double RouteStartM)
{
    /// <summary>Route progress at ride distance <paramref name="rideM"/> of a ride with these spans (in ride order): along a span, its
    /// progress; past its end (off route), the progress where the rider left, until the next span.</summary>
    internal static double ProgressAt(IReadOnlyList<RouteSpan> spans, double rideM, double lapM)
    {
        if (spans.Count == 0) return 0;
        int i = spans.Count - 1;
        while (i > 0 && spans[i].RideStartM > rideM) i--;
        var s = spans[i];
        return OnLine(s.RouteStartM + (Math.Clamp(rideM, s.RideStartM, s.RideEndM) - s.RideStartM), lapM);
    }

    /// <summary>Progress within 1 µm of a lap line is on it. Progress at a node is a sum of edge lengths and a lap line k × the route's
    /// length: they can differ in the last bits, and a rider who leaves the route at its start line has finished that lap.</summary>
    internal static double OnLine(double progressM, double lapM)
    {
        if (!(lapM > 0)) return progressM;
        double line = Math.Round(progressM / lapM) * lapM;
        return Math.Abs(progressM - line) < 1e-6 ? line : progressM;
    }
}
