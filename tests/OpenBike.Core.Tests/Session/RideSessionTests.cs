using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Physics;
using OpenBike.Core.Session;
using OpenBike.Core.Tests.World;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.Session;

public class RideSessionTests : IDisposable {
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-sess-" + Guid.NewGuid().ToString("N"));
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  (FakeTimeProvider t, SimulatedBike b, SimulatedHeartRate hr, RideSession s) Make() {
    var t = new FakeTimeProvider(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
    var b = new SimulatedBike(t); b.SimulateLink(LinkState.Connected);
    var hr = new SimulatedHeartRate(b, t);
    var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
    return (t, b, hr, new RideSession(b, hr, track, new Profile(), new PhysicsConstants(), _dir, t));
  }
  static RideSnapshot Run(FakeTimeProvider t, SimulatedBike b, RideSession s, int ticks) {
    RideSnapshot r = null!;
    for (int i = 0; i < ticks; i++) { t.Advance(TimeSpan.FromMilliseconds(50)); b.Emit(); r = s.Tick(0.05); }
    return r;
  }
  int Lines() => ReadLines().Count(l => !l.StartsWith('#'));

  IEnumerable<string> ReadLines() {
    using var fs = new FileStream(Directory.GetFiles(_dir, "*.partial.csv").Single(), FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
    return new StreamReader(fs).ReadToEnd().Split('\n', StringSplitOptions.RemoveEmptyEntries);
  }

  [Fact] public void Rides_And_Records_1Hz() {
    var (t, b, _, s) = Make(); b.Watts = 200;
    var r = Run(t, b, s, 1200);
    Assert.Equal(60, Lines());
    Assert.True(r.DistanceM > 400); Assert.Equal(2, r.Lap); Assert.InRange(r.LapFraction, 0, 0.9999);
  }
  [Fact] public void Disconnect_KeepsRiding_AtZeroWatts() {
    var (t, b, _, s) = Make(); b.Watts = 200; Run(t, b, s, 40);
    b.SimulateLink(LinkState.Disconnected);
    var r = Run(t, b, s, 10); // < 1 s: the reconnect loop has not retried yet
    Assert.Equal(0, r.PowerW); Assert.Equal(LinkState.Disconnected, r.BikeLink);
    Run(t, b, s, 30); Assert.Equal(LinkState.Connected, s.Tick(0.05).BikeLink); // reconnect loop restored it
    Assert.Equal(4, Lines());
  }
  [Fact] public void StaleBikeReading_ZeroAfter3s() {
    var (t, b, _, s) = Make(); b.Watts = 200; b.Emit();
    Assert.Equal(200, s.Tick(0.05).PowerW);
    t.Advance(TimeSpan.FromSeconds(3.1)); Assert.Equal(0, s.Tick(0.05).PowerW);
  }
  [Fact] public void StaleHeartRate_IsNull() {
    var (t, b, hr, s) = Make(); hr.ConnectAsync(default); hr.DisposeAsync(); hr.Emit();
    Assert.NotNull(s.Tick(0.05).HeartRate);
    t.Advance(TimeSpan.FromSeconds(5.1)); Assert.Null(s.Tick(0.05).HeartRate);
  }
  [Fact] public void SendsSimGrade_FromLookAhead() {
    var (t, b, _, s) = Make(); b.Watts = 200; Run(t, b, s, 1);
    Assert.Equal(1.0, b.LastGradePct);
  }
  [Fact] public void Climbed_CountsOnlyAscent() {
    var (t, b, _, s) = Make(); b.Watts = 200;
    RideSnapshot r;
    do r = Run(t, b, s, 1); while (r.Lap == 1);
    Assert.InRange(r.ClimbedM, 1.9, 2.1); // descent on side 3 is not subtracted
  }
}
