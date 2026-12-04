namespace OpenBike.Core.Sync;

public static class UploadRules
{
    public static bool ShouldUpload(double durationS, double distanceM, bool simulated) => !simulated && durationS >= 60 && distanceM >= 100;
}

public static class RideTitle
{
    /// <param name="bots">The race was against the bots, not a ghost.</param>
    public static string For(string routeName, string? workoutName, int? raceLaps, bool bots = false) =>
        "OpenBike – " + (workoutName is { Length: > 0 } ? $"{workoutName} on " : raceLaps is int n ? $"{(bots ? "Race the bots" : "Ghost race")} · {n} lap{(n == 1 ? "" : "s")} on " : "") + routeName;
}
