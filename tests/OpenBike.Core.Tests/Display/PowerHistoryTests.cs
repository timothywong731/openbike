using OpenBike.Core.Display;

namespace OpenBike.Core.Tests.Display;

public class PowerHistoryTests {
  static List<PowerHistory.Second> All(PowerHistory h) => Enumerable.Range(0, h.Count).Select(i => h[i]).ToList();

  [Fact] public void Second_IsTheTimeWeightedMean_AndTheLastHr() {
    var h = new PowerHistory(10);
    h.Add(0.0, 999, null); // starts the clock: no time has passed
    h.Add(0.25, 100, 120); // 0.25 s at 100 W
    Assert.Equal(0, h.Count);
    h.Add(1.0, 200, 130);  // 0.75 s at 200 W: second 0 is done
    Assert.Equal([new PowerHistory.Second(0, 175, 130)], All(h));
  }

  [Fact] public void Frame_SplitAcrossASecondBoundary() {
    var h = new PowerHistory(10);
    h.Add(0, 0, null); h.Add(0.9, 100, null); h.Add(1.3, 300, null); h.Add(2.0, 300, null);
    Assert.Equal([new PowerHistory.Second(0, 120, null), new PowerHistory.Second(1, 300, null)], All(h)); // 0.9 x 100 + 0.1 x 300
  }

  [Fact] public void PausedClock_AddsNothing() {
    var h = new PowerHistory(10);
    h.Add(0, 0, null); h.Add(0.5, 200, null);
    for (var i = 0; i < 50; i++) h.Add(0.5, 0, null); // a paused workout: its clock stands still while the rider freewheels
    h.Add(1.0, 200, null);
    Assert.Equal([new PowerHistory.Second(0, 200, null)], All(h));
  }

  [Fact] public void ClockJump_LeavesAGap_NotFiller() {
    var h = new PowerHistory(10);
    h.Add(0, 0, null); h.Add(1, 150, null); h.Add(1.5, 150, null);
    h.Add(60.2, 250, null);                     // a skipped block: the clock jumps 58.7 s
    h.Add(61, 250, null);
    Assert.Equal([new PowerHistory.Second(0, 150, null), new PowerHistory.Second(1, 150, null), new PowerHistory.Second(60, 250, null)], All(h));
  }

  [Fact] public void Ring_KeepsTheNewest_OldestFirst() {
    var h = new PowerHistory(3);
    h.Add(0, 0, null);
    for (var t = 1; t <= 5; t++) h.Add(t, t * 10, null);
    Assert.Equal([2, 3, 4], All(h).Select(s => s.T));
    Assert.Equal([30, 40, 50], All(h).Select(s => s.PowerW));
    Assert.Equal(5, h.Version);
    Assert.Throws<ArgumentOutOfRangeException>(() => h[3]);
  }

  [Fact] public void Add_AllocatesNothing() {
    var h = new PowerHistory(180);
    double t = 0;
    for (var i = 0; i < 5000; i++) h.Add(t += 0.016, 200, 140); // warm up
    var a0 = GC.GetAllocatedBytesForCurrentThread();
    for (var i = 0; i < 2000; i++) { h.Add(t += 0.016, 200 + i % 7, 140); _ = h[h.Count - 1]; }
    Assert.Equal(0, GC.GetAllocatedBytesForCurrentThread() - a0);
  }
}
