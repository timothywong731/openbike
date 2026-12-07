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

  /// <summary>The HUD's rider list: up to <paramref name="max"/> lines of the <paramref name="rows"/> built round the rider (row
  /// <paramref name="me"/>), half of them above. When fewer than <paramref name="riding"/> (everyone in the ride) show, the last line says
  /// "+N more", so one row fewer shows and the list never runs past max lines. More: the riders not shown.</summary>
  public static (int Start, int Count, int More) Riders(int rows, int me, int riding, int max) {
    var (s, c) = Around(rows, me, max, max / 2);
    if (riding <= c) return (s, c, 0);
    (s, c) = Around(rows, me, max - 1, (max - 1) / 2);
    return (s, c, riding - c);
  }
}
