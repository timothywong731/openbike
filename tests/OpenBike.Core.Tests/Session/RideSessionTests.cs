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
  [Fact] public void PointToPointStopsRecordingDistanceAtTheFinish() {
    var graph = RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), "[]"));
    var track = RouteTrack.Build(graph, graph.Plan(new("test", "Test", [new("j1j2", 1)], false)));
    var time = new FakeTimeProvider();
    var bike = new SimulatedBike(time) { Watts = 200 }; bike.SimulateLink(LinkState.Connected);
    using var session = new RideSession(bike, null, track, new Profile(), new PhysicsConstants(), _dir, time);
    RideSnapshot end = null!;
    for (int i = 0; i < 1000 && !session.Cursor.Finished; i++) end = Run(time, bike, session, 1);
    Assert.True(session.Cursor.Finished);
    Assert.Equal(track.LengthM, end.DistanceM, 6);
    Assert.Equal(track.LengthM, end.RouteProgressM);
    Assert.Equal(track.Sample(track.LengthM), end.Position);
    Assert.Equal(1, end.Lap);
    Assert.Equal(1, end.LapFraction);
    var saved = session.Finish();
    Assert.Equal(track.LengthM, saved.DistanceM, 6);
    using var fit = File.OpenRead(saved.FitPath);
    Assert.Equal(track.LengthM, OpenBike.Core.Rides.FitRecordReader.ReadDistance(fit)[^1].DistanceM, 2);
    Assert.InRange(saved.DurationS, end.Elapsed.TotalSeconds - 1, end.Elapsed.TotalSeconds + 1);
  }

  int Lines() => ReadLines().Count(l => !l.StartsWith('#'));

  IEnumerable<string> ReadLines() {
    using var fs = new FileStream(Directory.GetFiles(_dir, "*.partial.csv").Single(), FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
    return new StreamReader(fs).ReadToEnd().Split('\n', StringSplitOptions.RemoveEmptyEntries);
  }

  [Fact] public async Task SimulatedBike_ConnectsOnceAndHasNoHardwareShifter() {
    var time = new FakeTimeProvider();
    IBikeConnector bike = new SimulatedBike(time);
    int received = 0;
    bike.Reading += _ => received++;
    await bike.ConnectAsync(default);
    await bike.ConnectAsync(default);
    time.Advance(TimeSpan.FromSeconds(1));
    Assert.Equal(2, received);
    Assert.Null(bike.Gear);
    Assert.Null(bike.ReadButton());
    await bike.DisposeAsync();
    time.Advance(TimeSpan.FromSeconds(1));
    Assert.Equal(2, received);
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
    var r = Run(t, b, s, 40);
    Assert.Equal(0, r.PowerW); Assert.Equal(LinkState.Disconnected, r.BikeLink);
    Assert.Equal(4, (int)r.Elapsed.TotalSeconds); Assert.Equal(4, Lines());
    b.SimulateLink(LinkState.Connected);
    r = Run(t, b, s, 1);
    Assert.Equal(LinkState.Connected, r.BikeLink); Assert.Equal(200, r.PowerW);
  }
  [Fact] public void NoGradeCommands_WhileDisconnected_ResendAfterConnected() {
    var (t, b, _, s) = Make(); Run(t, b, s, 20); var n = b.GradeCommands; Assert.True(n >= 1);
    b.SimulateLink(LinkState.Disconnected); Run(t, b, s, 100); Assert.Equal(n, b.GradeCommands);
    b.SimulateLink(LinkState.Connected); Run(t, b, s, 20); Assert.Equal(n + 1, b.GradeCommands);
  }
  [Fact] public void Finish_DoesNotTouchBike() {
    var (t, b, _, s) = Make(); b.Watts = 200; Run(t, b, s, 40);
    var f = s.Finish();
    Assert.True(f.Samples > 0); Assert.Equal(LinkState.Connected, b.State);
    var cmds = b.GradeCommands; var snap = s.Tick(0.05);
    b.Emit(); b.SimulateLink(LinkState.Disconnected);
    Assert.Equal(snap, s.Tick(0.05)); Assert.Equal(cmds, b.GradeCommands);
  }
  [Fact] public void Dispose_DoesNotTouchBike_AndTickReturnsLast() {
    var (t, b, _, s) = Make(); b.Watts = 200; var last = Run(t, b, s, 40);
    s.Dispose();
    Assert.Equal(LinkState.Connected, b.State);
    b.Emit(); b.SimulateLink(LinkState.Disconnected);
    Assert.Equal(last, s.Tick(0.05));
  }
  sealed class FakeHr(TimeProvider t) : IHeartRateConnector {
    public LinkState State { get; private set; } = LinkState.Connected;
    public event Action<HeartRateReading>? Reading; public event Action<LinkState>? StateChanged;
    public void Emit() => Reading?.Invoke(new(t.GetUtcNow().UtcDateTime, 120));
    public void Link(LinkState s) { State = s; StateChanged?.Invoke(s); }
    public Task ConnectAsync(CancellationToken ct) => Task.CompletedTask;
    public ValueTask DisposeAsync() => ValueTask.CompletedTask;
  }
  [Fact] public void HrDisconnected_HeartRateNull() {
    var (t, b, _, _) = Make(); var hr = new FakeHr(t);
    var s = new RideSession(b, hr, RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r"), new Profile(), new PhysicsConstants(), _dir, t);
    hr.Emit(); Assert.Equal(120, s.Tick(0.05).HeartRate);
    hr.Link(LinkState.Disconnected);
    var r = s.Tick(0.05); Assert.Null(r.HeartRate); Assert.Equal(LinkState.Disconnected, r.HrLink);
  }
  [Fact] public void HrDrop_HeldForDisplayUpTo10s_NeverRecorded() {
    var (t, b, _, _) = Make(); var hr = new FakeHr(t);
    var s = new RideSession(b, hr, RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r"), new Profile(), new PhysicsConstants(), _dir, t);
    hr.Emit(); var r = s.Tick(0.05); Assert.Equal(120, r.HeartRate); Assert.Null(r.HeldHeartRate);
    hr.Link(LinkState.Disconnected);
    for (var i = 0; i < 9; i++) { t.Advance(TimeSpan.FromSeconds(1)); r = s.Tick(0.05); Assert.Null(r.HeartRate); Assert.Equal(120, r.HeldHeartRate); }
    t.Advance(TimeSpan.FromSeconds(1.1)); r = s.Tick(0.05); Assert.Null(r.HeartRate); Assert.Null(r.HeldHeartRate);
    var hrCol = ReadLines().Where(l => !l.StartsWith('#')).Select(l => l.Split(',')[3]).ToList();
    Assert.Equal(10, hrCol.Count); Assert.All(hrCol, v => Assert.Equal("", v)); // held values are display only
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
