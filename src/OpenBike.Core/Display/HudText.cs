using System.Globalization;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Workouts;

namespace OpenBike.Core.Display;

/// <summary>The in-ride HUD's wording and number formats (invariant culture: the HUD's digits never change with the PC's locale).</summary>
public static class HudText {
  static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

  /// <summary>Elapsed time, whole seconds down: "0:41", "40:21", then "1:02:03".</summary>
  public static string Clock(double s) => Hms((long)Math.Floor(Math.Max(0, s)));
  /// <summary>Time left, whole seconds up (it reads 0:00 only when it is over).</summary>
  public static string Countdown(double s) => Hms((long)Math.Ceiling(Math.Max(0, s) - 1e-6));
  static string Hms(long n) => n >= 3600 ? $"{n / 3600}:{n / 60 % 60:00}:{n % 60:00}" : $"{n / 60}:{n % 60:00}";

  /// <summary>Lap and race times in tenths: "4:31.2", "1:02:03.5".</summary>
  public static string LapTime(double s) {
    var d = (long)Math.Round(s * 10); long h = d / 36000, m = d / 600 % 60, sec = d / 10 % 60, f = d % 10;
    return h > 0 ? $"{h}:{m:00}:{sec:00}.{f}" : $"{m}:{sec:00}.{f}";
  }

  /// <summary>Kilometres to the 10 m: "0.22".</summary>
  public static string Km(double m) => (Math.Max(0, m) / 1000).ToString("0.00", Inv);
  /// <summary>Distance to go: "850 m" (tens) under a kilometre, then "3.2 km".</summary>
  public static string ToGo(double m) {
    m = Math.Max(0, m);
    var tens = (int)Math.Round(m / 10, MidpointRounding.AwayFromZero) * 10;
    return tens < 1000 ? tens.ToString(Inv) + " m" : (m / 1000).ToString("0.0", Inv) + " km";
  }

  /// <summary>"4.2 s" (tenths) under a minute, then "1:05".</summary>
  public static string Mag(double s) {
    var a = Math.Round(Math.Abs(s), 1, MidpointRounding.AwayFromZero);
    if (a < 60) return a.ToString("0.0", Inv) + " s";
    var t = (int)Math.Round(a, MidpointRounding.AwayFromZero); return $"{t / 60}:{t % 60:00}";
  }
  /// <summary>"+4.2 s" behind or slower, "−3.1 s" ahead or faster (a real minus sign), "0.0 s" even.</summary>
  public static string Signed(double s) { var m = Mag(s); return (m == "0.0 s" ? "" : s > 0 ? "+" : "−") + m; }

  /// <summary>The lap banner: a rank title ("New PB!", "2nd best", "3rd best", or none on the very first lap), the lap line (it starts
  /// "Lap N · ") and the delta vs the PB that stood before it, with whether it was faster (null: no PB yet).</summary>
  public static (string Title, string Text, string Delta, bool? Faster) LapBanner(LapEvent e) {
    var lap = $"Lap {e.Lap.ToString(Inv)} · {LapTime(e.TimeS)}";
    if (e.DeltaVsPbS is not { } d) return ("", lap, "", null);
    var title = e.Rank switch { 1 => "New PB!", 2 => "2nd best", 3 => "3rd best", _ => "" };
    return (title, lap + " · ", $"{Signed(d)} vs PB", d <= 0);
  }

  /// <summary>Stars won over the workout's ERG blocks so far, of the most there are to win (2 a block).</summary>
  public static (int Got, int Max) Stars(IReadOnlyList<SegmentResult> results, Workout w) {
    int got = 0, max = 0;
    foreach (var s in w.Segments) if (s.Kind == SegmentKind.Erg) max += 2;
    foreach (var r in results) if (r.Index >= 0 && r.Index < w.Segments.Count && w.Segments[r.Index].Kind == SegmentKind.Erg) got += r.Stars;
    return (got, max);
  }

  /// <summary>The power card's gear line, "GEAR 16"; null (no line) without a gear.</summary>
  public static string? Gear(int? gear) => gear is { } g ? "GEAR " + g.ToString(Inv) : null;

  /// <summary>"3rd / 10"; "--" before there is a place.</summary>
  public static string Place(int place, int field) => place > 0 ? $"{RiderList.Ordinal(place)} / {field.ToString(Inv)}" : "--";
}
