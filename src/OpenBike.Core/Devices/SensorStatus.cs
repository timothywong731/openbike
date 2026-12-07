namespace OpenBike.Core.Devices;

/// <summary>A pairing tile's state: no device chosen (Search), or the chosen device's link; NotFound once it has been missing a while.</summary>
public enum SensorState { Search, Connecting, Connected, Retrying, NotFound }

public static class SensorStatus {
  /// <summary>A live reading older than this shows as "--": the sensor stopped sending.</summary>
  public const double StaleAfterS = 3;

  /// <param name="link">The chosen device's link; null when none is chosen.</param>
  /// <param name="notFound">The device has been down long enough to say so (App.Slot.NotFound).</param>
  public static SensorState Of(LinkState? link, bool notFound) => link switch {
    null => SensorState.Search,
    LinkState.Connected => SensorState.Connected,
    _ when notFound => SensorState.NotFound,
    LinkState.Connecting => SensorState.Connecting,
    _ => SensorState.Retrying,
  };

  public static bool Fresh(DateTime readingUtc, DateTime nowUtc) => readingUtc != default && (nowUtc - readingUtc).TotalSeconds <= StaleAfterS;

  public static string Label(SensorState s) => s switch {
    SensorState.Connected => "Connected", SensorState.Connecting => "Connecting…", SensorState.Retrying => "Not connected — retrying",
    SensorState.NotFound => "Not found", _ => "Search",
  };
}
