using OpenBike.Core.Ghosts;

namespace OpenBike.Core.Tests.Ghosts;

public class GhostCurveTests {
  static GhostCurve C(double[] t, double[] d) => new(t, d);
  static GhostCurve Plateau() => C(new double[] { 0, 10, 30, 40 }, new double[] { 0, 100, 100, 200 });

  [Fact] public void DistanceAt_TimeAt_Interpolate() {
    var c = C(new double[] { 0, 10, 20 }, new double[] { 0, 100, 250 });
    Assert.Equal(175, c.DistanceAt(15), 6); Assert.Equal(15, c.TimeAt(175), 6);
  }
  [Fact] public void TimeAt_Plateau_ReturnsFirstArrival() {
    var c = Plateau(); Assert.Equal(10, c.TimeAt(100), 6); Assert.Equal(35, c.TimeAt(150), 6);
  }
  [Fact] public void Slice_Rebases() {
    var s = Plateau().Slice(100, 200); // departs at 30 (not 10): standing time before the start is not replayed
    Assert.Equal(10, s.DurationS, 6); Assert.Equal(5, s.TimeAt(50), 6);
  }
  [Fact] public void Slice_StartsAtDeparture() {
    var c = C(new double[] { 0, 10, 20 }, new double[] { 0, 0, 100 });
    Assert.Equal(10, c.DepartAt(0), 6); Assert.Equal(10, c.Slice(0, 100).DurationS, 6);
  }
  [Fact] public void Ctor_RejectsDecreasingDistance_OrNonIncreasingTime() {
    Assert.Throws<ArgumentException>(() => C(new double[] { 0, 1 }, new double[] { 5, 4 }));
    Assert.Throws<ArgumentException>(() => C(new double[] { 0, 0 }, new double[] { 0, 1 }));
  }
  [Fact] public void TimeAt_BeyondLength_ReturnsFirstTimeLengthReached() {
    Assert.Equal(40, Plateau().TimeAt(250), 6);
    var flat = C(new double[] { 0, 10, 20 }, new double[] { 0, 100, 100 });
    Assert.Equal(10, flat.TimeAt(150), 6);
    Assert.Equal(10, flat.TimeAt(100), 6);
  }
  [Fact] public void Slice_ToPastEnd_ClampsToEnd() {
    var s = Plateau().Slice(100, 999); Assert.Equal(10, s.DurationS, 6); Assert.Equal(100, s.LengthM, 6);
  }
  [Fact] public void Slice_FirstRecordPastStart_KeepsFullLength() {
    var c = C(new double[] { 0, 1, 2, 3 }, new double[] { 3, 10, 20, 30 }); // the first record is already moving
    var s = c.Slice(0, 30);
    Assert.Equal(30, s.LengthM, 9); Assert.Equal(3, s.DistanceAt(0), 9); Assert.Equal(3, s.TimeAt(30), 9);
  }
}
