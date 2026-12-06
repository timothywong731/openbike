using OpenBike.Core.Display;
using OpenBike.Core.Riders;

namespace OpenBike.Core.Tests.Display;

public class RaceBoardTests {
  [Fact] public void Racing_GapsInMetresToTheLeader() {
    var st = new List<RaceEntry> { new(4, "Tamsin Thornbury", null, 2350), new(0, "", null, 2305.4), new(2, "Dev", null, 1150) };
    var rows = new List<BoardRow>();
    RaceBoard.Fill(rows, st, 4400);
    Assert.Equal([
      new BoardRow(1, "Tamsin T.", "", false, true),
      new BoardRow(2, "You", "+45 m", true, false),
      new BoardRow(3, "Dev", "+1.2 km", false, false)], rows);
  }

  [Fact] public void Finished_TimesBehindTheWinner_TheRestToTheLine() {
    var st = new List<RaceEntry> { new(4, "Tamsin Thornbury", 361.24, 4420), new(0, "", 373.5, 4402), new(2, "Dev", null, 4310) };
    var rows = new List<BoardRow>();
    RaceBoard.Fill(rows, st, 4400);
    Assert.Equal(["6:01.2", "+12.3 s", "+90 m"], rows.Select(r => r.Gap));
    RaceBoard.Fill(rows, [], 4400);
    Assert.Empty(rows);
  }

  [Fact] public void PowerBands_ZoneOfWatts_AndTargetMatch() {
    Assert.Equal([1, 2, 3, 4, 5, 6, 1], new[] { 100, 130, 160, 200, 230, 260, 0 }.Select(w => PowerBands.Zone(w, 200)));
    Assert.Equal(6, PowerBands.Zone(100, 0)); // no FTP yet: any power is above it, never a divide by zero
    Assert.Equal(1, PowerBands.Zone(0, 0));
    Assert.Equal([TargetMatch.None, TargetMatch.None, TargetMatch.On, TargetMatch.On, TargetMatch.Near, TargetMatch.Off, TargetMatch.Off],
      new (int, int?)[] { (200, null), (200, 0), (200, 200), (190, 200), (219, 200), (221, 200), (150, 200) }.Select(p => PowerBands.Match(p.Item1, p.Item2)));
  }
}
