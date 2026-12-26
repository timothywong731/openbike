namespace OpenBike.Core.World;

/// <summary>Directed steps over the graph. Loops repeat, point-to-point routes stop at their final node.</summary>
public sealed record RoutePlan(string Id, string Name, IReadOnlyList<(string Edge, int Dir)> Segments, double LengthM, bool Loop = true);
