namespace OpenBike.Core.Rides;

public sealed record PathEntry(string RoadId, int Dir, double TS);

/// <param name="Simulated">Ridden on the simulated bike: such rides are ghosts only for simulated rides. Missing (older sidecars) = false.</param>
/// <param name="Bots">The computer riders on the ride: "off" | "group" | "company" | "race" (BotModes.Flag). Missing (older sidecars) = "off".</param>
public sealed record RideSidecar(string RouteId, int Dir, IReadOnlyList<LapSplit> Laps, IReadOnlyList<PathEntry> Path, bool Recovered, bool Simulated = false,
    IReadOnlyList<RouteSpan>? RouteSpans = null, string Bots = "off");

/// <param name="DurationS">Last sample's time minus the first's.</param><param name="DistanceM">The last sample's distance.</param>
public sealed record FinishedRide(string FitPath, string SidecarPath, int Samples, double DurationS = 0, double DistanceM = 0, bool Simulated = false);
