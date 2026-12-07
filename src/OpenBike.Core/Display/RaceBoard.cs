using System.Globalization;
using OpenBike.Core.Riders;

namespace OpenBike.Core.Display;

/// <summary>A row of the live results board: place, short name ("You" for the human), the gap and who it is.</summary>
public readonly record struct BoardRow(int Rank, string Name, string Gap, bool IsHuman, bool IsLeader);

/// <summary>The HUD's live results board in "Race the bots": the standings in place order. The leader shows its finish time once across
/// the line; the others their time behind the winner once both are across, else how far they are behind the leader (or the line, once the
/// leader has crossed it).</summary>
public static class RaceBoard {
  static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

  /// <param name="lineM">The finish line in race progress (laps x the lap).</param>
  public static void Fill(List<BoardRow> rows, IReadOnlyList<RaceEntry> standings, double lineM) {
    rows.Clear();
    if (standings.Count == 0) return;
    var lead = standings[0]; var refM = lead.FinishS is null ? lead.ProgressM : lineM;
    for (int i = 0; i < standings.Count; i++) {
      var e = standings[i];
      var gap = i == 0 ? lead.FinishS is { } f ? HudText.LapTime(f) : ""
        : e.FinishS is { } t && lead.FinishS is { } w ? HudText.Signed(t - w) : Metres(refM - e.ProgressM);
      rows.Add(new(i + 1, e.IsHuman ? "You" : RiderList.ShortName(e.Name), gap, e.IsHuman, i == 0));
    }
  }

  static string Metres(double m) => m < 999.5 ? $"+{Math.Round(Math.Max(0, m)).ToString(Inv)} m" : $"+{(m / 1000).ToString("0.0", Inv)} km";
}
