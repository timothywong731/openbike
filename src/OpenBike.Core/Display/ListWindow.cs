namespace OpenBike.Core.Display;

/// <summary>The visible slice of a list too long to show whole: the HUD's rider list (centred on the rider) and interval list (a few
/// done rows above the current one).</summary>
public static class ListWindow {
  /// <summary>Up to <paramref name="max"/> rows of <paramref name="count"/>, with <paramref name="lead"/> rows above the focus where the
  /// list allows (clamped at both ends; a focus out of range is clamped to it).</summary>
  public static (int Start, int Count) Around(int count, int focus, int max, int lead) {
    if (count <= 0 || max <= 0) return (0, 0);
    if (count <= max) return (0, count);
    return (Math.Clamp(Math.Clamp(focus, 0, count - 1) - lead, 0, count - max), max);
  }
}
