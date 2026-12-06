using Godot;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Time in each power zone as one row of six zone-coloured discs (Z1–Z6) with the share beside each: the workout detail's plan
/// and the ride report's ride.</summary>
public partial class ZoneStrip : Control {
  double[] _share = new double[6];

  public ZoneStrip() { CustomMinimumSize = new Vector2(360, 46); MouseFilter = MouseFilterEnum.Ignore; }

  /// <summary>Seconds per zone, Z1..Z6 (shown as shares of their sum).</summary>
  public void Set(IReadOnlyList<double> seconds) {
    var total = seconds.Sum();
    _share = [.. seconds.Select(s => total > 0 ? s / total : 0)];
    TooltipText = string.Join("\n", Enumerable.Range(1, 6).Select(z => $"Z{z} {PowerZones.Name(z)}: {_share[z - 1] * 100:0}%"));
    QueueRedraw();
  }

  /// <summary>A ride's seconds per zone from its 1 Hz power at <paramref name="ftpW"/> (stopped seconds, 0 W, are not counted).</summary>
  public static double[] RideSeconds(IReadOnlyList<int> power1Hz, int ftpW) {
    var z = new double[6];
    foreach (var w in power1Hz) if (w > 0) z[PowerZones.Of(w / (double)Math.Max(1, ftpW)) - 1]++;
    return z;
  }

  public override void _Notification(int what) { if (what == NotificationResized) QueueRedraw(); }

  public override void _Draw() {
    var f = GetThemeDefaultFont(); var slot = Size.X / 6; var r = Math.Min(Size.Y / 2 - 1, Math.Min(18, slot * 0.2f));
    for (var i = 0; i < 6; i++) {
      var c = new Vector2(i * slot + r + 2, Size.Y / 2);
      DrawCircle(c, r, Ui.ZoneColor(i + 1));
      var z = $"Z{i + 1}"; var zw = f.GetStringSize(z, fontSize: 14).X;
      DrawString(f, new Vector2(c.X - zw / 2, c.Y + 5), z, HorizontalAlignment.Left, -1, 14, i == 3 ? Ui.Navy : Colors.White); // Z4's yellow needs dark text
      DrawString(f, new Vector2(c.X + r + 5, c.Y + 6), $"{_share[i] * 100:0}%", HorizontalAlignment.Left, -1, 17, Colors.White);
    }
  }
}
