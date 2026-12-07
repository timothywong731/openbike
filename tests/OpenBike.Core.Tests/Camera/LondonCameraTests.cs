using OpenBike.Core.Camera;
using OpenBike.Core.Tests.World;
using Xunit.Abstractions;

namespace OpenBike.Core.Tests.Camera;

/// <summary>The chase camera's yaw (YawSpring aimed by LookAhead, as ChaseCamera uses them) ridden round every London route.</summary>
public class LondonCameraTests(ITestOutputHelper output) {
  const double Deg = Math.PI / 180, SmoothS = YawSpring.ChaseSmoothS, MaxRate = 90 * Deg, MaxAccel = 240 * Deg, Speed = 9, Dt = 1 / 60.0;

  [LondonData] public void EveryRoute_CameraNeverTurnsFurtherThanTheRoad_NorFasterThanTheBound() {
    // At 9 m/s and 60 fps, a lap and a bit (so a route's start, and an out-and-back's U-turn there, comes round again), every frame:
    // the camera turns no faster than the bound, its turn rate never jumps, and it never looks outside the headings the road takes from 30 m back to the point it
    // aims at (no overshoot), except across a U-turn in place, where either way round is fine.
    foreach (var r in London.Data.Value.World.NetworkRoutes!) {
      var track = London.Track(r.Id); var spring = YawSpring.Chase();
      double last = double.NaN, worstAt = 0, worstRate = 0, worstOut = 0, worstAccel = 0, lastRate = 0;
      for (double d = 0; d < track.LengthM + 200; d += Speed * Dt) {
        var p = track.Sample(d); var ahead = LookAhead.AheadM(Speed, SmoothS); var a = track.Sample(d + ahead);
        var yaw = spring.Step(LookAhead.Bearing(p.E, p.N, a.E, a.N, p.HeadingRad), Dt);
        if (!double.IsNaN(last)) {
          var rate = YawSpring.Wrap(yaw - last) / Dt;
          worstRate = Math.Max(worstRate, Math.Abs(rate)); if (Math.Abs(rate - lastRate) / Dt > worstAccel) (worstAccel, worstAt) = (Math.Abs(rate - lastRate) / Dt, d); lastRate = rate;
        }
        last = yaw;
        double lo = 0, hi = 0;
        for (var s = d - 30; s <= d + ahead; s += 1) { var h = YawSpring.Wrap(track.Sample(s).HeadingRad - p.HeadingRad); lo = Math.Min(lo, h); hi = Math.Max(hi, h); }
        if (hi - lo > 170 * Deg) continue; // a U-turn in place
        var off = YawSpring.Wrap(yaw - p.HeadingRad);
        var outside = Math.Max(lo - off, off - hi);
        Assert.True(outside < 2 * Deg, $"{r.Id} at {d:0} m: the camera looks {outside / Deg:0.0} deg beyond the road");
        worstOut = Math.Max(worstOut, outside);
      }
      output.WriteLine($"{r.Id}: max yaw rate {worstRate / Deg:0.0} deg/s, max yaw accel {worstAccel / Deg:0} deg/s^2 (at {worstAt:0} m), furthest beyond the road {worstOut / Deg:0.00} deg");
      Assert.True(worstRate <= MaxRate * (1 + 1e-9));
      Assert.True(worstAccel <= MaxAccel * 1.01, $"{r.Id}: the camera's turn rate changed at {worstAccel / Deg:0} deg/s^2"); // braking on the way in is free, but gentle here
    }
  }
}
