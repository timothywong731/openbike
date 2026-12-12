using OpenBike.Core.Menu;

namespace OpenBike.Core.Tests.Menu;

public class FlyoverShotsTests {
  static readonly FlyoverShot Orbit = new("t", "Test", 1000, 2000, 10, 5, FromBearingDeg: 90, ToBearingDeg: 180, FromRangeM: 200, ToRangeM: 100,
    FromHeightM: 40, ToHeightM: 80, DurationS: 20);

  [Fact] public void Pose_FliesThePolarPath_LookingAtTheLandmark() {
    var a = Orbit.At(0);   // due east of it, 200 m out, 40 m up
    Assert.Equal((1200, 2000, 50), (Math.Round(a.E, 6), Math.Round(a.N, 6), a.H));
    Assert.Equal((1000, 2000, 15), (a.LookE, a.LookN, a.LookH));
    var b = Orbit.At(20);  // due south, 100 m out, 80 m up
    Assert.Equal((1000, 1900, 90), (Math.Round(b.E, 6), Math.Round(b.N, 6), b.H));
    Assert.Equal(Orbit.At(20), Orbit.At(99)); // held at the end
    Assert.Equal(Orbit.At(0), Orbit.At(-1));
  }

  [Fact] public void Ease_StartsAndEndsSlow_ButNeverStops() {
    Assert.Equal(0, FlyoverShot.Ease(0)); Assert.Equal(1, FlyoverShot.Ease(1)); Assert.Equal(0.5, FlyoverShot.Ease(0.5), 9);
    double Speed(double u) => (FlyoverShot.Ease(u + 1e-4) - FlyoverShot.Ease(u)) / 1e-4;
    Assert.True(Speed(0) < Speed(0.5) * 0.5 && Speed(0) > 0.3);   // eased in, still moving
    Assert.True(Speed(0.9999) < Speed(0.5) * 0.5 && Speed(0.9999) > 0.3);
  }

  [Fact] public void London_CoversTheKeyLandmarks_AtDroneHeights() {
    var shots = FlyoverShots.London;
    Assert.Equal(shots.Length, shots.Select(s => s.Id).Distinct().Count());
    foreach (var id in new[] { "wellington-arch", "victoria-memorial", "admiralty-arch", "trafalgar-square", "marble-arch", "serpentine-bridge", "serpentine-lido",
      "regents-terraces", "park-crescent", "cumberland-terrace" })
      Assert.Contains(shots, s => s.Id == id);
    foreach (var s in shots) {
      Assert.InRange(s.DurationS, 20, 30);
      Assert.InRange(s.FovDeg, 30, 70);
      Assert.InRange(Math.Abs(s.ToBearingDeg - s.FromBearingDeg), 10, 90);            // a gentle arc (330 to 15 is -30 to 15: not round the back)
      for (var t = 0.0; t <= s.DurationS; t += 0.5) {
        var p = s.At(t);
        Assert.InRange(p.H - s.GroundH, 25, 120);                                   // a drone's height over the landmark's ground
        Assert.InRange(double.Hypot(p.E - s.E, p.N - s.N), 60, 600);                // never on top of it, never lost in the haze
        Assert.True(p.H > p.LookH, $"{s.Id} looks down on its landmark");
      }
      // in central London's corridor of chunks (BNG): Kensington Gardens to Trafalgar Square, Victoria to Regent's Park's north side
      Assert.InRange(s.E, 526500, 530500); Assert.InRange(s.N, 179500, 184000);
    }
  }

  [Fact] public void Bag_PlaysEveryShotOncePerRound_NoRepeatAcrossRounds_SameSeedSameOrder() {
    var bag = new ShotBag(5, seed: 7);
    var order = Enumerable.Range(0, 50).Select(_ => bag.Next()).ToArray();
    for (var r = 0; r < 10; r++) Assert.Equal([0, 1, 2, 3, 4], order.Skip(r * 5).Take(5).Order());
    for (var i = 1; i < order.Length; i++) Assert.NotEqual(order[i - 1], order[i]);
    var again = new ShotBag(5, seed: 7);
    Assert.Equal(order, Enumerable.Range(0, 50).Select(_ => again.Next()));
    Assert.NotEqual(order.Take(10), NextN(new ShotBag(5, 8), 10)); // another seed, another order
    Assert.Equal([0, 0, 0], NextN(new ShotBag(1, 3), 3)); // one shot: it repeats
  }

  static int[] NextN(ShotBag b, int n) => [.. Enumerable.Range(0, n).Select(_ => b.Next())];

  static FlyoverShot S(string id, double d) => Orbit with { Id = id, DurationS = d };

  [Fact] public void Director_WaitsForTheGround_FadesIn_Plays_FadesOutThroughTheStill_ThenCuts() {
    var shots = new[] { S("a", 20), S("b", 20), S("c", 20) };
    var d = new FlyoverDirector(shots, seed: 1);
    var first = d.Shot; var next = d.Next;
    Assert.NotEqual(first, next);
    d.Tick(1, ready: false); d.Tick(1, ready: false);
    Assert.False(d.Playing); Assert.Equal(0, d.Alpha); Assert.Equal(0, d.T);  // held at the start, the still showing
    d.Tick(0.1, ready: true);                                              // the ground is in: play from the start
    Assert.True(d.Playing); Assert.Equal(0, d.T); Assert.Equal(0, d.Alpha);
    d.Tick(FlyoverDirector.FadeInS / 2, ready: true); Assert.Equal(0.5, d.Alpha, 6);
    d.Tick(5, ready: true); Assert.Equal(1, d.Alpha);
    d.Tick(20 - d.T - FlyoverDirector.FadeOutS / 2, ready: true); Assert.Equal(0.5, d.Alpha, 6);
    Assert.Equal(first.At(d.T), d.Pose);
    d.Tick(1, ready: true);                                                // past the end: the cut, waiting on the next shot
    Assert.False(d.Playing); Assert.Same(next, d.Shot); Assert.Equal(0, d.Alpha); Assert.Equal(next.At(0), d.Pose);
    Assert.NotSame(next, d.Next);
    d.Tick(0.1, ready: true); Assert.False(d.Playing);                     // a beat of the still between shots
    d.Tick(FlyoverDirector.HoldS, ready: true); Assert.True(d.Playing);
  }

  [Fact] public void Director_FixedShot_Loops_AndFrozenTimeHoldsTheFrame() {
    var shots = new[] { S("a", 20), S("b", 20) };
    var d = new FlyoverDirector(shots, seed: 1, fixedId: "b");
    Assert.Equal("b", d.Shot.Id); Assert.Equal("b", d.Next.Id);
    var f = new FlyoverDirector(shots, seed: 1, fixedId: "a", holdAtS: 12);
    f.Tick(1, ready: false); Assert.Equal(0, f.Alpha);
    f.Tick(1, ready: true); Assert.Equal((12, 1.0), (f.T, f.Alpha));
    f.Tick(30, ready: true); Assert.Equal((12, 1.0, "a"), (f.T, f.Alpha, f.Shot.Id));
    Assert.Throws<ArgumentException>(() => new FlyoverDirector(shots, 1, fixedId: "nope"));
  }
}
