using OpenBike.Core.Display;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Display;

public class HudTextTests {
  [Fact] public void Clock_MinutesUnderAnHour_ThenHours() {
    Assert.Equal(["0:00", "0:03", "0:41", "40:21", "59:59", "1:00:00", "1:02:03", "0:00"],
      new[] { 0, 3.9, 41, 2421, 3599.99, 3600, 3723, -5 }.Select(HudText.Clock));
  }

  [Fact] public void Countdown_RoundsUp() {
    Assert.Equal(["0:00", "0:01", "0:30", "10:09", "1:00:00"], new[] { 0, 0.2, 29.5, 608.1, 3599.5 }.Select(HudText.Countdown));
  }

  [Fact] public void Km_AndDistanceToGo() {
    Assert.Equal(["0.00", "0.22", "12.99"], new[] { 0, 224.9, 12994 }.Select(HudText.Km));
    Assert.Equal(["0 m", "40 m", "850 m", "990 m", "1.0 km", "3.2 km", "12.4 km"], new[] { -3, 44, 846, 994, 999.9, 3249, 12401 }.Select(HudText.ToGo));
  }

  [Fact] public void Gaps_SignedWithARealMinus() {
    Assert.Equal(["4.2 s", "4.2 s", "1:05", "0.0 s"], new[] { 4.24, -4.2, 65.2, 0.04 }.Select(HudText.Mag));
    Assert.Equal(["+4.2 s", "−3.1 s", "0.0 s", "+1:05"], new[] { 4.2, -3.1, 0.04, 65 }.Select(HudText.Signed));
  }

  // The power card's GEAR line: only when the snapshot has a gear (nothing sets one yet: virtual shifting comes later).
  [Fact] public void Gear_LineShowsOnlyWithAGear() {
    Assert.Null(HudText.Gear(null));
    Assert.Equal("GEAR 16", HudText.Gear(16));
    var snap = new OpenBike.Core.Session.RideSnapshot(0, 0, null, 0, 0, 0, TimeSpan.Zero, 0, 0, "", 1, 0, default,
      OpenBike.Core.Devices.LinkState.Connected, OpenBike.Core.Devices.LinkState.Connected);
    Assert.Null(HudText.Gear(snap.Gear));
    Assert.Equal("GEAR 3", HudText.Gear((snap with { Gear = 3 }).Gear));
  }

  [Fact] public void LapTime_Tenths() {
    Assert.Equal(["0:00.0", "4:31.2", "1:02:03.5"], new[] { 0, 271.24, 3723.5 }.Select(HudText.LapTime));
  }

  [Fact] public void LapBanner_RankAndDeltaVsPb() {
    var first = HudText.LapBanner(new LapEvent(1, 271.2, null, 1)); // no PB to beat yet: no rank
    Assert.Equal(("", "Lap 1 · 4:31.2", "", (bool?)null), first);
    Assert.Equal(("New PB!", "Lap 2 · 4:22.2 · ", "−9.0 s vs PB", (bool?)true), HudText.LapBanner(new LapEvent(2, 262.2, -9.0, 1)));
    Assert.Equal(("2nd best", "Lap 3 · 4:35.0 · ", "+3.8 s vs PB", (bool?)false), HudText.LapBanner(new LapEvent(3, 275, 3.8, 2)));
    Assert.Equal(("", "Lap 4 · 5:00.0 · ", "+29.0 s vs PB", (bool?)false), HudText.LapBanner(new LapEvent(4, 300, 29, 5)));
  }

  [Fact] public void Stars_TallyOverTheErgBlocks() {
    static WorkoutSegment Seg(double at, SegmentKind k, double f) => new(at, 60, k, f, f, TargetUnit.FtpFraction, null, []);
    var w = new Workout("w", "", [Seg(0, SegmentKind.Erg, 0.5), Seg(60, SegmentKind.Free, 0), Seg(120, SegmentKind.Erg, 1), Seg(180, SegmentKind.Erg, 0.5)]);
    var results = new[] { new SegmentResult(0, 100, 101, 60, 2), new SegmentResult(1, null, 150, 60, 0), new SegmentResult(2, 200, 180, 60, 1) };
    Assert.Equal((3, 6), HudText.Stars(results, w));
    Assert.Equal((0, 6), HudText.Stars([], w));
  }

  [Fact] public void Place_OfAField() => Assert.Equal(["1st / 6", "3rd / 10", "--"], new[] { (1, 6), (3, 10), (0, 6) }.Select(p => HudText.Place(p.Item1, p.Item2)));
}
