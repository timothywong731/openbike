using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Rides;

public class TrainingStressTests {
  [Fact] public void OneHourAtFtp_Is100() {
    Assert.Equal(100, TrainingStress.Tss(Enumerable.Repeat(250, 3600).ToList(), 250));
    Assert.Null(TrainingStress.Tss(Enumerable.Repeat(250, 29).ToList(), 250)); // under 30 s
    Assert.Null(TrainingStress.Tss(Enumerable.Repeat(250, 3600).ToList(), 0));
  }
}
