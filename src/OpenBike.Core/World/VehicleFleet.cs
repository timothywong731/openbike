namespace OpenBike.Core.World;

/// <summary>The traffic's models (Traffic.cs): Kenney's Car Kit cars and the generic London bus and cab (tools/assets/vehicles.py). The
/// moving pool's first slots are RiderTraffic's buses (on bus roads only, Buses by detail), a cab every fourth slot of the rest, cars by
/// the rng; parked cars take Parked by their seed (a cab may wait at the kerb, a bus never parks); the distant roads take Distant.</summary>
public static class VehicleFleet {
  public const string Bus = "bus", Cab = "cab";
  public static readonly string[] Cars = ["sedan", "sedan-sports", "hatchback-sports", "suv", "suv-luxury", "van", "delivery"];
  public static readonly string[] Parked = [.. Cars, Cab];
  public static readonly string[] Distant = [.. Cars, Cab, Cab, Bus];

  /// <summary>How many buses ride with <paramref name="oncoming"/> moving cars, in slots of their own on top of them (a bus slot stays
  /// empty off the bus roads, so the cars keep their number): two at High, one at Medium, none at Low.</summary>
  public static int Buses(int oncoming) => oncoming >= 8 ? 2 : oncoming >= 5 ? 1 : 0;

  public static string[] Oncoming(int n, int buses, Random rng) {
    var models = new string[Math.Max(0, n)];
    for (var i = 0; i < models.Length; i++) models[i] = i < buses ? Bus : (i - buses) % 4 == 1 ? Cab : Cars[rng.Next(Cars.Length)];
    return models;
  }
}
