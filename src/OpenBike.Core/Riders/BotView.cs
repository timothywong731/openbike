namespace OpenBike.Core.Riders;

/// <summary>One computer rider as the game draws it: progress along the route plan, metres left of the centreline, and what it is doing.</summary>
public sealed record BotView(int Id, string Name, int Jersey, double ProgressM, double LateralM, double SpeedMps, double CadenceRpm, double WattsPerKg, string Move);
