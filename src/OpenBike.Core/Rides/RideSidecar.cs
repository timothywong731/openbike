namespace OpenBike.Core.Rides;

public sealed record PathEntry(string RoadId, int Dir, double TS);

/// <param name="Simulated">Ridden on the simulated bike: such rides are ghosts only for simulated rides. Missing (older sidecars) = false.</param>
public sealed record RideSidecar(string RouteId, int Dir, IReadOnlyList<LapSplit> Laps, IReadOnlyList<PathEntry> Path, bool Recovered, bool Simulated = false,
    IReadOnlyList<RouteSpan>? RouteSpans = null);

public sealed record FinishedRide(string FitPath, string SidecarPath, int Samples);
