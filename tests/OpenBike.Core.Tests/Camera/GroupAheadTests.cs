using OpenBike.Core.Camera;
using OpenBike.Core.Riders;

namespace OpenBike.Core.Tests.Camera;

public class GroupAheadTests {
  static BotView Bot(double progressM, double lateralM) => new(1, "Ada A.", 0, progressM, lateralM, 9, 85, 2.5, "ride");
  const double RiderM = 1000, Line = 1.5;

  [Theory]
  [InlineData(1.8, 1.5)] [InlineData(8, 1.2)] [InlineData(15, 2.05)]
  public void RiderInLineWithin15m_IsInLine(double aheadM, double lateralM) =>
    Assert.True(GroupAhead.InLine(false, RiderM, Line, [Bot(RiderM - 30, Line), Bot(RiderM + aheadM, lateralM)]));

  [Theory]
  [InlineData(-3, 1.5)] [InlineData(0, 1.5)] [InlineData(16, 1.5)] [InlineData(6, 0.75)] [InlineData(6, 2.25)]
  public void BehindBesideOrFar_IsNot(double aheadM, double lateralM) =>
    Assert.False(GroupAhead.InLine(false, RiderM, Line, [Bot(RiderM + aheadM, lateralM)]));

  [Fact] public void Hysteresis_HoldsTo18mAnd0_8mOffTheLine() {
    Assert.True(GroupAhead.InLine(true, RiderM, Line, [Bot(RiderM + 17.5, Line)])); // held: the camera doesn't bob as a wheel surges
    Assert.False(GroupAhead.InLine(false, RiderM, Line, [Bot(RiderM + 17.5, Line)]));
    Assert.True(GroupAhead.InLine(true, RiderM, Line, [Bot(RiderM + 6, Line + 0.75)]));
    Assert.False(GroupAhead.InLine(true, RiderM, Line, [Bot(RiderM + 18.5, Line)]));
    Assert.False(GroupAhead.InLine(true, RiderM, Line, [Bot(RiderM + 6, Line - 0.9)]));
  }

  [Fact] public void NoRiders_IsNot() {
    Assert.False(GroupAhead.InLine(true, RiderM, Line, null));
    Assert.False(GroupAhead.InLine(true, RiderM, Line, []));
  }
}
