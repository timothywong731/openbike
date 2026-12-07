using OpenBike.Core.Riders;

namespace OpenBike.Core.Camera;

/// <summary>Riders straight ahead in the rider's own line, where the chase camera (4.5 m back, 1.8 m up) would see them only behind the
/// rider's back: a single-file group the rider is sitting in.</summary>
public static class GroupAhead {
  /// <summary>In line: a rider within AheadM ahead and LineM across of the rider's line. Once in line, it holds until HoldAheadM and
  /// HoldLineM (so a wheel surging back and forth at the edge doesn't bob the camera).</summary>
  public const double AheadM = 15, LineM = 0.6, HoldAheadM = 18, HoldLineM = 0.8;

  /// <param name="was">The last frame's answer.</param>
  /// <param name="riderM">The rider's route progress; <paramref name="riderLeftM"/> their metres left of the centreline (BotView's).</param>
  public static bool InLine(bool was, double riderM, double riderLeftM, IReadOnlyList<BotView>? bots) {
    if (bots is null) return false;
    double ahead = was ? HoldAheadM : AheadM, line = was ? HoldLineM : LineM;
    foreach (var b in bots) {
      var d = b.ProgressM - riderM;
      if (d > 0 && d <= ahead && Math.Abs(b.LateralM - riderLeftM) <= line) return true;
    }
    return false;
  }
}
