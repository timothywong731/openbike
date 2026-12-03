using System.Globalization;

namespace OpenBike.Core.World;

/// <summary>The start screen's route list.</summary>
public static class RouteList
{
    /// <summary>The route M1 rode, and still the default.</summary>
    public const string DefaultId = "regents-park-outer-circle";

    /// <summary>The index of the route to ride: the saved one while the world has it, else the default, else the first.</summary>
    public static int Pick(IReadOnlyList<string> ids, string? saved)
    {
        var i = saved is null ? -1 : ids.ToList().IndexOf(saved);
        return i >= 0 ? i : Math.Max(0, ids.ToList().IndexOf(DefaultId));
    }

    /// <summary>"4.4 km · 26 m climb" (one lap).</summary>
    public static string Stats(double lengthM, double climbM) => string.Create(CultureInfo.InvariantCulture, $"{lengthM / 1000:0.0} km · {climbM:0} m climb");

    public static string Line(string name, double lengthM, double climbM) => $"{name} · {Stats(lengthM, climbM)}";
}
