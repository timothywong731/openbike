namespace OpenBike.Core.World;

/// <summary>A preset route: a closed loop of (edge, direction) steps over the road graph. LengthM is one lap.</summary>
public sealed record RoutePlan(string Id, string Name, IReadOnlyList<(string Edge, int Dir)> Segments, double LengthM);
