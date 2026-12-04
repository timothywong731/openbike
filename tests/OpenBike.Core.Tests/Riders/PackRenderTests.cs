using OpenBike.Core.Riders;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.Riders;

public class PackRenderTests {
  // The full rig (RiderAvatar.Apply) and the instanced riders both turn their cranks with Advance, and pose k is baked by posing the rig at
  // PoseAngle(k): so pedalling must step the pose 0, 1, 2, ... (the rig's direction), never 7, 6, 5 (backwards).
  [Fact] public void Poses_AdvanceInThePedallingDirection() {
    double a = 0; var last = PackRender.PoseFor(a); var steps = 0;
    for (var f = 0; f < 60 * 3; f++) { // 3 s at 90 rpm, 60 fps: 4.5 turns
      a = PackRender.Advance(a, 90, 1 / 60.0);
      var p = PackRender.PoseFor(a);
      if (p != last) { Assert.Equal((last + 1) % PackRender.Poses, p); steps++; last = p; }
      var off = Math.Abs(PackRender.PoseAngle(p) - a); off = Math.Min(off, Math.Tau - off);
      Assert.True(off <= Math.Tau / PackRender.Poses / 2 + 1e-9, $"pose {p} is {off} rad off the crank at {a}");
    }
    Assert.Equal(36, steps); // 4.5 turns x 8 poses
    for (var k = 1; k < PackRender.Poses; k++) Assert.True(PackRender.PoseAngle(k) > PackRender.PoseAngle(k - 1)); // baked forward
  }

  [Theory]
  [InlineData(0.0, 0)] [InlineData(22.0, 0)] [InlineData(23.0, 1)] [InlineData(90.0, 2)] [InlineData(181.0, 4)] [InlineData(350.0, 0)] [InlineData(-45.0, 7)] [InlineData(765.0, 1)]
  public void PoseFor_NearestBake(double deg, int pose) => Assert.Equal(pose, PackRender.PoseFor(deg * Math.PI / 180));

  [Fact] public void Advance_WrapsAndHoldsAtZeroCadence() {
    Assert.Equal(Math.PI, PackRender.Advance(0, 60, 0.5), 9);          // 60 rpm: half a turn in 0.5 s
    Assert.Equal(0.5, PackRender.Advance(Math.Tau - 0.5, 60, 1 / Math.Tau), 9); // past 2π: wrapped
    Assert.Equal(1.2, PackRender.Advance(1.2, 0, 1), 12);
  }

  [Fact] public void PhaseFor_RidersAtOneCadencePedalOutOfStep() {
    var poses = Enumerable.Range(0, 24).Select(id => PackRender.PoseFor(PackRender.PhaseFor(id))).Distinct().Count();
    Assert.Equal(PackRender.Poses, poses);
    Assert.All(Enumerable.Range(-5, 30), id => Assert.InRange(PackRender.PhaseFor(id), 0, Math.Tau));
  }

  [Fact] public void Smooth_ExponentialAndFrameRateIndependent() {
    Assert.Equal(1.5 * (1 - Math.Exp(-3 * 0.1)), PackRender.Smooth(0, 1.5, 3, 0.1), 12);
    double x = 0; for (var i = 0; i < 60; i++) x = PackRender.Smooth(x, 0.75, PackRender.LateralK, 1 / 60.0);
    Assert.Equal(PackRender.Smooth(0, 0.75, PackRender.LateralK, 1), x, 9); // 60 frames of 1/60 s = one 1 s step
    Assert.InRange(PackRender.Smooth(0, 0.75, PackRender.LateralK, 3), 0.74, 0.75); // settled
    Assert.Equal(1.5, PackRender.Smooth(1.5, 1.5, PackRender.LateralK, 0.1));
  }

  [Fact] public void YawInto_TurnsTowardTheNewLane_Slightly() {
    Assert.Equal(0, PackRender.YawInto(0, 10));
    Assert.Equal(Math.Atan2(0.5, 10), PackRender.YawInto(0.5, 10), 12); // moving left: turned left
    Assert.True(PackRender.YawInto(-0.5, 10) < 0);
    Assert.Equal(PackRender.MaxYawRad, PackRender.YawInto(3, 10));     // capped
    Assert.Equal(-PackRender.MaxYawRad, PackRender.YawInto(-1, 0));    // standing still: no sideways spin
  }

  // A bot crossing DrawM must not pop: it shrinks to nothing over the fade band, with no step anywhere.
  [Fact] public void FadeScale_ContinuousThroughTheBand_ZeroAtDrawM() {
    Assert.InRange(PackRender.DrawM - PackRender.FadeStartM, 50, 100);
    Assert.Equal(1, PackRender.FadeScale(0));
    Assert.Equal(1, PackRender.FadeScale(PackRender.FadeStartM));
    Assert.Equal(0.5, PackRender.FadeScale((PackRender.FadeStartM + PackRender.DrawM) / 2), 9);
    Assert.Equal(0, PackRender.FadeScale(PackRender.DrawM));
    Assert.Equal(0, PackRender.FadeScale(PackRender.DrawM + 50));
    var last = 1.0;
    for (var d = PackRender.FadeStartM - 10; d <= PackRender.DrawM + 10; d += 0.1) { // never jumps, never grows
      var s = PackRender.FadeScale(d);
      Assert.InRange(last - s, 0, 0.002);
      last = s;
    }
  }

  [Fact] public void PickNearest_TheNNearestInRange() {
    double[] d = [50, 5, 700, double.NaN, 30, 12, 599];
    var c = new bool[d.Length];
    PackRender.PickNearest(d, c, 3);
    Assert.Equal([false, true, false, false, true, true, false], c);
    PackRender.PickNearest(d, c = new bool[d.Length], 10); // more slots than riders: all in range, none beyond it or not drawn
    Assert.Equal([true, true, false, false, true, true, true], c);
    PackRender.PickNearest(d, c = new bool[d.Length], 0);
    Assert.DoesNotContain(true, c);
    PackRender.PickNearest(d, c = new bool[d.Length], 5, maxM: 40);
    Assert.Equal([false, true, false, false, true, true, false], c);
  }

  [Fact] public void PickNearest_HysteresisStopsFlicker() {
    var c = new bool[2];
    PackRender.PickNearest([20, 25], c, 1); Assert.Equal([true, false], c);
    PackRender.PickNearest([20, 15], c, 1); Assert.Equal([true, false], c);  // 5 m nearer: not enough
    PackRender.PickNearest([20, 10.5], c, 1); Assert.Equal([true, false], c);
    PackRender.PickNearest([20, 9.5], c, 1); Assert.Equal([false, true], c); // over 10 m nearer: swaps
    PackRender.PickNearest([12, 9.5], c, 1); Assert.Equal([false, true], c); // and stays swapped
    PackRender.PickNearest([20, 650], c, 1); Assert.Equal([true, false], c); // out of draw distance: never kept
  }

  [Fact] public void PickNearest_AllocatesNothing() {
    var d = Enumerable.Range(0, 24).Select(i => 7.0 * i % 610).ToArray(); var c = new bool[24];
    PackRender.PickNearest(d, c, 6); // warm up
    var before = GC.GetAllocatedBytesForCurrentThread();
    for (var i = 0; i < 100; i++) { PackRender.PickNearest(d, c, 6); PackRender.PickNearest(d, c, PackRender.Tags, maxM: PackRender.TagM); }
    Assert.Equal(before, GC.GetAllocatedBytesForCurrentThread());
  }
  [Fact] public void NearTransparency_FadesBotsBetweenTheCameraAndTheRider() {
    Assert.Equal(0f, PackRender.NearTransparency(-30));  // ahead of the rider
    Assert.Equal(0f, PackRender.NearTransparency(0));    // alongside
    Assert.Equal(0f, PackRender.NearTransparency(PackRender.NearFadeM));
    Assert.Equal(0.4f, PackRender.NearTransparency(1.75), 3); // half way
    Assert.Equal(0.8f, PackRender.NearTransparency(3.8), 3);  // on the rider's wheel (1.8 m bike + 2 m gap)
    for (double d = -2; d < 6; d += 0.01) { var t = PackRender.NearTransparency(d) * 20.0; Assert.True(Math.Abs(t - Math.Round(t)) < 1e-4, $"{d}: {t / 20}"); } // 0.05 steps
  }

  // A bot coming the other way is on the rider's right: it rides clear of the oncoming cars (inner edge 2.5 - 0.9 = 1.6 m right of the
  // centreline) and of a rider on the 0.0 m lane, from any lane, in its lanes' order.
  [Fact] public void Oncoming_DrawnClearOfCarsAndRider() {
    double cars = RiderTraffic.LaneM - TrafficPlan.CarHalfM, half = TrafficPlan.RiderHalfM, was = 0;
    foreach (var lane in new[] { 0.0, 0.75, 1.5 }) {
      var y = PackRender.OncomingLeftM(lane); // right of the centreline, seen by the rider
      Assert.InRange(y, PackRender.OncomingMinM, PackRender.OncomingMaxM);
      Assert.True(y + half <= cars - 0.05, $"lane {lane}: drawn {y} m over, into the cars");
      Assert.True(y - half >= half + 0.1, $"lane {lane}: drawn {y} m over, into a rider on the 0.0 m lane");
      Assert.True(y >= was); was = y;
    }
  }

  // Which bots come towards the rider: those on a road of their way ahead, the other way, up to where the way turns back on itself.
  [Fact] public void Oncoming_ByTheRidersWay() {
    static GraphEdge E(string id) => new(id, id + " Rd", "x", "y", [], 100, 7);
    GraphEdge a = E("a"), b = E("b"), c = E("c");
    var way = new List<(GraphEdge, int)> { (a, 1), (b, -1), (c, 1) }; // b ridden backwards (against its From-To)
    Assert.True(PackRender.Oncoming("a", -1, way)); Assert.True(PackRender.Oncoming("b", 1, way)); Assert.True(PackRender.Oncoming("c", -1, way));
    Assert.False(PackRender.Oncoming("a", 1, way)); Assert.False(PackRender.Oncoming("b", -1, way)); // their way, their direction
    Assert.False(PackRender.Oncoming("z", -1, way)); Assert.False(PackRender.Oncoming("a", -1, []));
    // A hairpin in view (an out-and-back's far end): a, b, then back down b and a. Past the turn it is the bots' way: the ones still
    // riding out with the rider aren't oncoming, those coming back are.
    var hairpin = new List<(GraphEdge, int)> { (a, 1), (b, 1), (b, -1), (a, -1) };
    Assert.False(PackRender.Oncoming("b", 1, hairpin)); Assert.False(PackRender.Oncoming("a", 1, hairpin));
    Assert.True(PackRender.Oncoming("b", -1, hairpin)); Assert.True(PackRender.Oncoming("a", -1, hairpin));
  }
}
