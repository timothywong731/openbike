using Godot;

namespace OpenBike;

/// <summary>In-ride screenshots: the action bar's camera button and the screenshot key. Kept with the ride they were taken on.</summary>
public static class RideShots {
  /// <summary>Saves the current frame, HUD included, for the ride in progress. Returns the file's path, or null if nothing was saved.</summary>
  public static string? Capture(Viewport viewport) => null; // filled in by the screenshots work
}
