namespace OpenBike.Core.Audio;

/// <summary>What the tyres roll on, for the rolling loop (BikeAudio).</summary>
public enum RoadSurface { Asphalt, Red, Setts, Gravel }

public static class RoadSurfaces {
  /// <summary>The Royal Parks' red roads (RoadMarkings.RedRoad: the Mall, Constitution Hill, ...) are red tarmac (their real coarse red
  /// chippings); every other road asphalt, until surface data says otherwise (FromTag).</summary>
  public static RoadSurface ForRoad(string? roadName) =>
    roadName is not null && World.RoadMarkings.RedRoad(roadName) ? RoadSurface.Red : RoadSurface.Asphalt;

  /// <summary>An OSM <c>surface</c> tag (or a name: "red", "setts"), for surface data from the world (the ground track) or the dev flag;
  /// null for anything else, so the road's default stands.</summary>
  public static RoadSurface? FromTag(string? tag) => tag?.Trim().ToLowerInvariant() switch {
    "sett" or "setts" or "cobblestone" or "unhewn_cobblestone" => RoadSurface.Setts,
    "gravel" or "fine_gravel" or "compacted" or "pebblestone" => RoadSurface.Gravel,
    "asphalt" => RoadSurface.Asphalt,
    "red" => RoadSurface.Red,
    _ => null,
  };

  public static string LoopId(RoadSurface s) => s switch {
    RoadSurface.Red => "roll_red_loop", RoadSurface.Setts => "roll_setts_loop", RoadSurface.Gravel => "roll_gravel_loop", _ => "roll_asphalt_loop",
  };
}

public static class PassBy {
  /// <summary>The sound an oncoming car makes passing (Traffic's model names; "bus" and "cab" are the generic London bus and cab still to
  /// come, G1): a bus or delivery lorry the double-decker, a cab or van the diesel cab, a saloon the cab one time in three (London's
  /// saloons are often cabs), the rest car_pass. <paramref name="roll"/> is uniform in [0, 1).</summary>
  public static string Sound(string model, double roll) => model switch {
    "bus" or "delivery" => "bus_pass",
    "cab" or "van" => "cab_pass",
    "sedan" when roll < 1 / 3.0 => "cab_pass",
    _ => "car_pass",
  };
}

/// <summary>A looping sound at a place (British National Grid, metres; H above datum, as the world's heights).</summary>
public sealed record AmbientSpot(string Id, double E, double N, double H, float VolumeDb, float RangeM);

public static class AmbientSpots {
  /// <summary>The landmarks' sounds on the London network: Trafalgar Square's two fountains and its crowd, the Victoria Memorial's fountain
  /// pools and the crowd at the Palace railings, and smaller crowds at Wellington Arch and Marble Arch. Positions from OSM (ODbL).</summary>
  public static readonly AmbientSpot[] London = [
    new("fountain_loop", 529987, 180446, 9.5, 0, 120), new("fountain_loop", 530041, 180454, 9.5, 0, 120),
    new("plaza_crowd_loop", 530014, 180440, 10, 0, 140),
    new("fountain_loop", 529154, 179739, 6.5, 0, 120),
    new("plaza_crowd_loop", 529095, 179705, 7, 0, 140),
    new("plaza_crowd_loop", 528441, 179796, 15.5, -10, 100),
    new("plaza_crowd_loop", 527856, 180963, 28.5, -8, 100),
  ];

  public static IReadOnlyList<AmbientSpot> For(string area) => area == "london_p1" ? London : [];
}
