using OpenBike.Core.Workouts;

namespace OpenBike.Core.Display;

/// <summary>How close the rider is to the workout's target: within 5 % (On), within 10 % (Near), further (Off); None without a target.</summary>
public enum TargetMatch { None, On, Near, Off }

/// <summary>The HUD's colour decisions (the colours themselves are the game's palette): power zones for the graph's bars, target match
/// for the workout's power figure.</summary>
public static class PowerBands {
  /// <summary>The power zone (1..6) of a power at an FTP; an FTP of 0 puts any power in zone 6.</summary>
  public static int Zone(double watts, int ftpW) => PowerZones.Of(ftpW > 0 ? watts / ftpW : watts > 0 ? double.PositiveInfinity : 0);

  public static TargetMatch Match(int actualW, int? targetW) {
    if (targetW is not { } t || t <= 0) return TargetMatch.None;
    var off = Math.Abs(actualW - t) / (double)t;
    return off <= 0.05 ? TargetMatch.On : off <= 0.10 ? TargetMatch.Near : TargetMatch.Off;
  }
}
