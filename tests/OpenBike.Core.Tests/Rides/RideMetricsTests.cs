using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Rides;

public class RideMetricsTests {
  static int[] Steps(params (int W, int S)[] parts) => parts.SelectMany(p => Enumerable.Repeat(p.W, p.S)).ToArray();

  [Fact] public void NormalizedPower_SteadyRide_IsThePower() => Assert.Equal(200, RideMetrics.NormalizedPower(Steps((200, 600)))!.Value, 6);

  [Fact] public void NormalizedPower_UsesThe30sRollingMean() {
    // 30 s at 400 then 30 s at 0: the 31 rolling means fall 400, 400·29/30 … 0, so NP = (mean of (400·k/30)^4, k = 30..0)^(1/4)
    var expected = Math.Pow(Enumerable.Range(0, 31).Average(k => Math.Pow(400.0 * k / 30, 4)), 0.25);
    Assert.Equal(expected, RideMetrics.NormalizedPower(Steps((400, 30), (0, 30)))!.Value, 6);
    Assert.True(expected > 200); // above the 200 W average: surges count more
  }

  [Fact] public void NormalizedPower_NullUnder30s() {
    Assert.Null(RideMetrics.NormalizedPower(Steps((300, 29))));
    Assert.NotNull(RideMetrics.NormalizedPower(Steps((300, 30))));
  }

  [Fact] public void Kilojoules_IsWattsTimesSecondsOverAThousand() {
    Assert.Equal(900, RideMetrics.Kilojoules(Steps((250, 3600))), 6);
    Assert.Equal(0, RideMetrics.Kilojoules([]));
  }

  [Fact] public void Kcal_IsAboutTheKilojoules() => Assert.Equal(900, RideMetrics.Kcal(900), 6);

  [Fact] public void AveragePower_ZeroForNoSamples() {
    Assert.Equal(150, RideMetrics.AveragePower(Steps((100, 10), (200, 10))), 6);
    Assert.Equal(0, RideMetrics.AveragePower([]));
  }

  [Fact] public void BestAverage_FindsTheBestWindow() {
    var p = Steps((150, 100), (500, 5), (300, 60), (150, 100));
    Assert.Equal(500, RideMetrics.BestAverage(p, 5)!.Value, 6);
    Assert.Equal((500 * 5 + 300 * 55) / 60.0, RideMetrics.BestAverage(p, 60)!.Value, 6); // starts on the sprint
    Assert.Equal(500, RideMetrics.BestAverage(p, 1)!.Value, 6);
  }

  [Fact] public void BestAverage_NullWhenTheRideIsShorter() {
    Assert.Null(RideMetrics.BestAverage(Steps((200, 59)), 60));
    Assert.Equal(200, RideMetrics.BestAverage(Steps((200, 60)), 60)!.Value, 6);
  }
}
