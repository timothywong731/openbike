namespace OpenBike.Core.Sync;

public static class UploadRules
{
    public static bool ShouldUpload(double durationS, double distanceM, bool simulated) => !simulated && durationS >= 60 && distanceM >= 100;
}

public static class RideTitle
{
    public static string For(string routeName, string? workoutName, int? raceLaps) =>
        "OpenBike – " + (workoutName is { Length: > 0 } ? $"{workoutName} on " : raceLaps is int n ? $"Ghost race · {n} lap{(n == 1 ? "" : "s")} on " : "") + routeName;
}
