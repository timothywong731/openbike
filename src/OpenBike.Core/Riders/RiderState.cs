namespace OpenBike.Core.Riders;

/// <summary>A rider, human or bot, on the route for the draft model.</summary>
/// <param name="ProgressM">Route progress (laps included, or not: the draft model wraps it on the loop).</param>
/// <param name="LateralM">Offset left of the road's centreline (the rider lanes are +1.5, +0.75 and 0.0 m).</param>
/// <param name="Dir">+1 along the route, -1 against it (a U-turn), 0 = not on the route.</param>
public readonly record struct RiderState(int Id, double ProgressM, double LateralM, double SpeedMps, int Dir);
