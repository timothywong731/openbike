namespace OpenBike.Core.Riders;

public sealed record BotView(int Id, string Name, int Jersey, double ProgressM, double LateralM, double SpeedMps, double CadenceRpm, double WattsPerKg, string Move);
