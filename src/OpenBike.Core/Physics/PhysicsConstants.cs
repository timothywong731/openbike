using System.Text.Json;

namespace OpenBike.Core.Physics;

public sealed record PhysicsConstants(double BikeMassKg = 8, double Crr = 0.004, double CdA = 0.32, double AirDensity = 1.225, double DrivetrainLoss = 0.02, double Gravity = 9.81) {
  /// <summary>Null or invalid JSON gives the defaults; missing fields keep their defaults.</summary>
  public static PhysicsConstants Parse(string? json) {
    if (string.IsNullOrWhiteSpace(json)) return new();
    try { return JsonSerializer.Deserialize<PhysicsConstants>(json) ?? new(); }
    catch (JsonException) { return new(); }
  }
}
