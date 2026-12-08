namespace OpenBike.Core.Display;

/// <summary>How quickly a second tap must follow the first to make a double tap: the system's double-click time (Windows: Mouse
/// settings, GetDoubleClickTime), or Windows' default 500 ms when it can't be read or is out of range.</summary>
public static class DoubleTap {
  public const uint DefaultMs = 500;
  /// <param name="systemMs">The system's setting; null where there is none.</param>
  public static uint WindowMs(uint? systemMs) => systemMs is >= 100 and <= 5000 ? systemMs.Value : DefaultMs; // 5000: SetDoubleClickTime's cap
}
