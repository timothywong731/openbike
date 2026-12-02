namespace OpenBike.Core.Rides;

public sealed record PathEntry(string RoadId, int Dir, double TS);

public sealed record RideSidecar(string RouteId, int Dir, IReadOnlyList<LapSplit> Laps, IReadOnlyList<PathEntry> Path, bool Recovered);

public sealed record FinishedRide(string FitPath, string SidecarPath, int Samples);
