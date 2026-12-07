using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;

namespace OpenBike.Core.Tests.Riders;

public class RiderListTests {
  static BotView Bot(int id, double progressM, double speedMps = 10) => new(id, $"Rider {id}", id % 8, progressM, 1.5, speedMps, 88, 2.5, "ride");

  [Fact] public void Rows_NearestSixBots_GhostsAndYou_LeaderFirst() {
    // the human at 1,000 m of a 4,400 m loop; ten bots riding 10 m/s, the nearest six of them the nearer way round the loop
    var bots = new[] { 1300.0, 1040, 980, 1500, 1010, 900, 4390, 2600, 995, 1070 }.Select((p, i) => Bot(i + 1, p)).ToList();
    var ghosts = new List<GhostView> { new("PB", 1020, 2.1), new("PREV", 970, -3.0) };
    var rows = new List<RiderRow>();
    RiderList.Fill(rows, 1000, ghosts, bots, 4400);

    // bots by distance: 995 (5), 1010 (10), 980 (20), 1040 (40), 1070 (70), 900 (100) | not 1300, 1500, 2600, 4390 (-1010 the near way)
    Assert.Equal([1070, 1040, 1020, 1010, 1000, 995, 980, 970, 900], rows.Select(r => Math.Round(1000 + r.AheadM)));
    Assert.Equal([RiderKind.Bot, RiderKind.Bot, RiderKind.Ghost, RiderKind.Bot, RiderKind.You, RiderKind.Bot, RiderKind.Bot, RiderKind.Ghost, RiderKind.Bot], rows.Select(r => r.Kind));
    Assert.Equal(6, rows.Count(r => r.Kind == RiderKind.Bot));
    var you = rows.Single(r => r.Kind == RiderKind.You); Assert.Null(you.GapS); Assert.Equal(-1, you.Index);
    // a bot's gap: its metres ahead at its own speed, + ahead (you are behind it), - behind, as a ghost's GapS
    Assert.Equal(7.0, rows.Single(r => r.Kind == RiderKind.Bot && r.Index == 9).GapS!.Value, 9);   // 1070: 70 m ahead at 10 m/s
    Assert.Equal(-10.0, rows.Single(r => r.Kind == RiderKind.Bot && r.Index == 5).GapS!.Value, 9);  // 900: 100 m behind
    Assert.Equal(2.1, rows.Single(r => r.Kind == RiderKind.Ghost && r.Index == 0).GapS); // a ghost keeps its own gap
    Assert.Equal(1, rows.Single(r => r.Kind == RiderKind.Ghost && r.Index == 1).Index);
  }

  [Fact] public void Fill_TakesMoreNearestBots_WhenAsked() {
    var bots = Enumerable.Range(1, 20).Select(i => Bot(i, 1000 + (i % 2 == 0 ? i : -i) * 10.0)).ToList(); // 10, 20 .. 200 m either side
    var rows = new List<RiderRow>();
    RiderList.Fill(rows, 1000, null, bots, 4400, nearestBots: 11);
    Assert.Equal(11, rows.Count(r => r.Kind == RiderKind.Bot));
    Assert.True(rows.Where(r => r.Kind == RiderKind.Bot).All(r => Math.Abs(r.AheadM) <= 110)); // the 11 nearest: 10 .. 110 m
    RiderList.Fill(rows, 1000, null, bots, 4400);
    Assert.Equal(RiderList.NearestBots, rows.Count(r => r.Kind == RiderKind.Bot));
  }

  [Fact] public void Rows_WrapTheLoop_AndFloorTheSpeed() {
    var rows = new List<RiderRow>();
    RiderList.Fill(rows, 10, null, [Bot(1, 4390, 8), Bot(2, 30, 0)], 4400); // just past the line; one bot waiting there
    Assert.Equal([20.0, 0, -20], rows.Select(r => Math.Round(r.AheadM, 6)));
    Assert.Equal(20 / RiderList.GapFloorMps, rows[0].GapS!.Value, 9); // a bot standing still: its gap at the floor speed, never infinite
    Assert.Equal(-2.5, rows[2].GapS!.Value, 9);                       // 20 m behind at 8 m/s: it gets here in 2.5 s
    RiderList.Fill(rows, 10, null, [], 4400);
    Assert.Single(rows);
    RiderList.Fill(rows, 100, null, [Bot(1, 4490)], 0); // no loop: raw progress
    Assert.Equal(4390, rows[0].AheadM, 9);
  }

  [Fact] public void Rows_StableOnTies() {
    var rows = new List<RiderRow>();
    RiderList.Fill(rows, 0, [new("PB", 0, null)], [Bot(1, 0)], 4400); // all at the line before the start
    Assert.Equal([RiderKind.You, RiderKind.Ghost, RiderKind.Bot], rows.Select(r => r.Kind));
  }

  [Fact] public void Fill_AllocatesNothing() {
    var bots = Enumerable.Range(1, 24).Select(i => Bot(i, i * 37.0)).ToList();
    var ghosts = new List<GhostView> { new("PB", 300, 1) };
    var rows = new List<RiderRow>();
    long One(int i) { var a0 = GC.GetAllocatedBytesForCurrentThread(); RiderList.Fill(rows, 400 + i, ghosts, bots, 4400); return GC.GetAllocatedBytesForCurrentThread() - a0; }
    for (int i = 0; i < 3000; i++) One(i); // warm up: the list grows once, the methods tier up
    // A real allocation shows in every pass; the runtime (tiering, the tests running beside this one) can put a few KB on this thread
    // once (8168 B at one call, seen in a full run), so a pass that shows any is run again, up to twice (as NetworkLifeTests does).
    long sum = 0; var at = new List<(int, long)>();
    for (var pass = 0; pass < 3 && (pass == 0 || sum != 0); pass++) {
      sum = 0; at.Clear();
      for (int i = 0; i < 200; i++) { var a = One(i); sum += a; if (a != 0) at.Add((i, a)); }
    }
    Assert.True(sum == 0, string.Join(",", at));
  }

  [Fact] public void ShortName_AndOrdinal() {
    Assert.Equal("Tamsin T.", RiderList.ShortName("Tamsin Thornbury"));
    Assert.Equal("Dev", RiderList.ShortName("Dev"));
    Assert.Equal("", RiderList.ShortName(""));
    Assert.Equal(["1st", "2nd", "3rd", "4th", "10th", "11th", "12th", "13th", "21st", "22nd", "23rd", "101st", "111th"],
      new[] { 1, 2, 3, 4, 10, 11, 12, 13, 21, 22, 23, 101, 111 }.Select(RiderList.Ordinal));
  }

  [Fact] public void Place_OfTheHuman() {
    var st = new List<RaceEntry> { new(3, "A B", 300, 4400), new(0, "", 305, 4400), new(2, "C D", null, 4300) };
    Assert.Equal(2, RiderList.Place(st));
    Assert.Equal(0, RiderList.Place([new(2, "C D", null, 4300)]));
  }
}
