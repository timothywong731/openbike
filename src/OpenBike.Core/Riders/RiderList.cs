using OpenBike.Core.Ghosts;

namespace OpenBike.Core.Riders;

public enum RiderKind { You, Ghost, Bot }

/// <summary>A row of the HUD's rider list.</summary>
/// <param name="Index">Into the ghosts (Ghost) or the bots (Bot) the list was filled from; -1 for You.</param>
/// <param name="AheadM">Metres ahead of the human along the route (behind if negative); a bot's the nearer way round the loop.</param>
/// <param name="GapS">How far the human is behind this rider in seconds (+ behind it, − ahead of it), as a ghost's GapS: timed where the human
/// is, so a bot's is its metres at its own speed (when it passed there, or will get there); null for You.</param>
public readonly record struct RiderRow(RiderKind Kind, int Index, double AheadM, double? GapS);

/// <summary>The HUD's rider list: the human, every ghost and the <see cref="NearestBots"/> bots nearest along the route, leader first.</summary>
public static class RiderList {
  public const int NearestBots = 6;
  /// <summary>A bot's gap in seconds is its distance at its own speed, but never slower than this (a group waiting at the line: no infinite gaps).</summary>
  public const double GapFloorMps = 2;
  static readonly Comparison<RiderRow> LeaderFirst = static (a, b) =>
    b.AheadM.CompareTo(a.AheadM) is var c and not 0 ? c : a.Kind != b.Kind ? ((int)a.Kind).CompareTo((int)b.Kind) : a.Index.CompareTo(b.Index); // (int): Enum.CompareTo boxes

  /// <summary>Refills <paramref name="rows"/> (allocates nothing once it has grown).</summary>
  /// <param name="progressM">The human's route progress, laps included, as the ghosts' and bots'.</param>
  /// <param name="loopM">The loop's length, for the nearer way round to a bot; 0 = no wrap.</param>
  /// <param name="nearestBots">How many of the nearest bots to keep (the HUD's list windows a longer list round the human).</param>
  public static void Fill(List<RiderRow> rows, double progressM, IReadOnlyList<GhostView>? ghosts, IReadOnlyList<BotView>? bots, double loopM,
      int nearestBots = NearestBots) {
    rows.Clear();
    rows.Add(new(RiderKind.You, -1, 0, null));
    if (ghosts is not null) for (int i = 0; i < ghosts.Count; i++) rows.Add(new(RiderKind.Ghost, i, ghosts[i].DistanceM - progressM, ghosts[i].GapS));
    if (bots is not null && nearestBots > 0) {
      int from = rows.Count;
      for (int i = 0; i < bots.Count; i++) {
        var d = bots[i].ProgressM - progressM; if (loopM > 0) d -= loopM * Math.Floor(d / loopM + 0.5);
        var row = new RiderRow(RiderKind.Bot, i, d, d / Math.Max(bots[i].SpeedMps, GapFloorMps));
        if (rows.Count - from < nearestBots) { rows.Add(row); continue; }
        int far = from; // ponytail: a linear scan for the farthest kept, 24 x 11 at most
        for (int k = from + 1; k < rows.Count; k++) if (Math.Abs(rows[k].AheadM) > Math.Abs(rows[far].AheadM)) far = k;
        if (Math.Abs(d) < Math.Abs(rows[far].AheadM)) rows[far] = row;
      }
    }
    rows.Sort(LeaderFirst);
  }

  /// <summary>"Tamsin T." for "Tamsin Thornbury"; a single name as it is.</summary>
  public static string ShortName(string name) {
    var i = name.LastIndexOf(' ');
    return i <= 0 || i == name.Length - 1 ? name : name[..name.IndexOf(' ')] + " " + name[i + 1] + ".";
  }

  /// <summary>"1st", "2nd", "3rd", "4th", "11th", "21st"…</summary>
  public static string Ordinal(int n) => n + (n % 100 is 11 or 12 or 13 ? "th" : (n % 10) switch { 1 => "st", 2 => "nd", 3 => "rd", _ => "th" });

  /// <summary>The human's place in race standings (1 = first); 0 when they aren't in them.</summary>
  public static int Place(IReadOnlyList<RaceEntry> standings) {
    for (int i = 0; i < standings.Count; i++) if (standings[i].IsHuman) return i + 1;
    return 0;
  }
}
