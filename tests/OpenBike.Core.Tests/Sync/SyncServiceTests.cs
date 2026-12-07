using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Sync;

namespace OpenBike.Core.Tests.Sync;

public sealed class SyncServiceTests : IDisposable
{
    sealed class Fake(Func<UploadEntry, CancellationToken, Task<UploadResult>> f) : IUploader
    {
        public int Calls;
        public Task<UploadResult> UploadAsync(UploadEntry e, CancellationToken ct) { Interlocked.Increment(ref Calls); return f(e, ct); }
    }
    static UploadResult Ok(string id = "1") => new(UploadOutcome.Done, id, null, null);

    readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-ss-" + Guid.NewGuid().ToString("N"));
    readonly FakeTimeProvider _t = new(new DateTimeOffset(2026, 1, 1, 12, 0, 0, TimeSpan.Zero));
    // A hang guard, not a speed check: the loop runs on the thread pool, which a 2-vCPU CI runner under the parallel test run
    // starved for 16 s (a 5 s wait fired at 21 s). Done work returns at once, so the size only matters when something hangs.
    static readonly TimeSpan Hang = TimeSpan.FromSeconds(60);
    public SyncServiceTests() => Directory.CreateDirectory(_dir);
    public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

    UploadQueue Q() => UploadQueue.Load(Path.Combine(_dir, "q.json"), _t);
    static readonly SyncTarget[] Both = [SyncTarget.Strava, SyncTarget.Intervals];
    static UploadEntry E(UploadQueue q, SyncTarget t, string id = "r1") => q.Entries.Single(e => e.RideId == id && e.Target == t);

    [Fact] public void RideSaved_EnqueuesEnabledTargets_OnlyWhenShouldUpload()
    {
        var q = Q();
        using var s = new SyncService(q, _ => null, _t);
        s.RideSaved("short", "a.fit", "T", 30, 5000, false, Both);
        s.RideSaved("sim", "b.fit", "T", 600, 5000, true, Both);
        Assert.Empty(q.Entries);
        s.RideSaved("r1", "c.fit", "T", 600, 5000, false, [SyncTarget.Intervals]);
        Assert.Equal(SyncTarget.Intervals, Assert.Single(q.Entries).Target);
        Assert.True(File.Exists(Path.Combine(_dir, "q.json")));
    }

    [Fact] public async Task RideSaved_WithHold_UploadsOnlyAfterTheHold()
    {
        var q = Q();
        var up = new Fake((_, _) => Task.FromResult(Ok()));
        using var s = new SyncService(q, _ => up, _t);
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, Both, TimeSpan.FromMinutes(10));
        await s.RunOnceAsync(default);
        Assert.Equal(0, up.Calls);
        Assert.Equal(_t.GetUtcNow().UtcDateTime.AddMinutes(10), E(q, SyncTarget.Strava).NextAttemptUtc);
        _t.Advance(TimeSpan.FromMinutes(10));   // the safety net: uploads even if nobody releases it
        await s.RunOnceAsync(default);
        Assert.Equal(2, up.Calls);
    }

    [Fact] public async Task Offline_ThenOnline_UploadsOnce()
    {
        var q = Q();
        var n = 0;
        var up = new Fake((_, _) => ++n <= 2 ? throw new HttpRequestException("offline") : Task.FromResult(Ok("77")));
        using var s = new SyncService(q, t => t == SyncTarget.Strava ? up : null, _t);
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, [SyncTarget.Strava]);
        await s.RunOnceAsync(default);
        Assert.Equal(1, E(q, SyncTarget.Strava).Attempts);
        await s.RunOnceAsync(default);          // not due yet
        Assert.Equal(1, up.Calls);
        _t.Advance(TimeSpan.FromMinutes(1));
        await s.RunOnceAsync(default);
        Assert.Equal(2, E(q, SyncTarget.Strava).Attempts);
        _t.Advance(TimeSpan.FromMinutes(5));
        await s.RunOnceAsync(default);
        Assert.Equal(UploadState.Done, E(q, SyncTarget.Strava).State);
        Assert.Equal("77", E(q, SyncTarget.Strava).RemoteId);
        _t.Advance(TimeSpan.FromDays(1));
        await s.RunOnceAsync(default);
        Assert.Equal(3, up.Calls);
        Assert.Contains("\"Done\"", File.ReadAllText(Path.Combine(_dir, "q.json")));
    }

    [Fact] public async Task NeedsAuth_StopsThatTarget_OthersContinue()
    {
        var q = Q();
        var strava = new Fake((_, _) => Task.FromResult(new UploadResult(UploadOutcome.NeedsAuth, null, "401", null)));
        var icu = new Fake((_, _) => Task.FromResult(Ok()));
        using var s = new SyncService(q, t => t == SyncTarget.Strava ? strava : icu, _t);
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, Both);
        s.RideSaved("r2", "b.fit", "T", 600, 5000, false, Both);
        await s.RunOnceAsync(default);
        Assert.Equal(1, strava.Calls);
        Assert.Equal(UploadState.NeedsAuth, E(q, SyncTarget.Strava, "r2").State);
        Assert.Equal(2, icu.Calls);
        Assert.All(q.Entries.Where(e => e.Target == SyncTarget.Intervals), e => Assert.Equal(UploadState.Done, e.State));
    }

    [Fact] public async Task Unconfigured_TargetStaysPending()
    {
        var q = Q();
        using var s = new SyncService(q, _ => null, _t);
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, Both);
        await s.RunOnceAsync(default);
        Assert.All(q.Entries, e => { Assert.Equal(UploadState.Pending, e.State); Assert.Equal(0, e.Attempts); });
    }

    [Fact] public async Task Failed_AndRetryAfter_AreMapped()
    {
        var q = Q();
        var up = new Fake((e, _) => Task.FromResult(e.RideId == "r1"
            ? new UploadResult(UploadOutcome.Failed, null, "rejected", null)
            : new UploadResult(UploadOutcome.Retry, null, "slow down", TimeSpan.FromMinutes(15))));
        using var s = new SyncService(q, _ => up, _t);
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, [SyncTarget.Strava]);
        s.RideSaved("r2", "b.fit", "T", 600, 5000, false, [SyncTarget.Strava]);
        await s.RunOnceAsync(default);
        Assert.Equal(UploadState.Failed, E(q, SyncTarget.Strava, "r1").State);
        Assert.Equal(_t.GetUtcNow().UtcDateTime.AddMinutes(15), E(q, SyncTarget.Strava, "r2").NextAttemptUtc);
    }

    [Fact] public async Task SaveFailure_DoesNotCrash_AndRaisesChanged()
    {
        var dir = Path.Combine(_dir, "blocked");
        File.WriteAllText(dir, "x");                      // a file where the directory should be: Save throws
        var q = UploadQueue.Load(Path.Combine(dir, "q.json"), _t);
        var up = new Fake((_, _) => Task.FromResult(Ok()));
        var changed = 0;
        using var s = new SyncService(q, _ => up, _t);
        s.Changed += () => changed++;
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, [SyncTarget.Strava]);
        await s.RunOnceAsync(default);
        Assert.Equal(UploadState.Done, E(q, SyncTarget.Strava).State);
        Assert.True(changed > 0);
    }

    [Fact] public async Task Start_UploadsAfterRideSaved_ViaKick()
    {
        var q = Q();
        var done = new TaskCompletionSource();
        var up = new Fake((_, _) => Task.FromResult(Ok()));
        using var s = new SyncService(q, _ => up, _t);
        s.Changed += () => { if (q.Entries.All(e => e.State == UploadState.Done)) done.TrySetResult(); };
        s.Start(TimeSpan.FromHours(1));
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, [SyncTarget.Strava]);
        await done.Task.WaitAsync(Hang);
        Assert.Equal(1, up.Calls);
    }

    [Fact] public async Task Dispose_CancelsInFlight_EntryStaysPending()
    {
        var q = Q();
        var started = new TaskCompletionSource();
        var up = new Fake(async (_, ct) => { started.SetResult(); await Task.Delay(Timeout.Infinite, ct); return Ok(); });
        var s = new SyncService(q, _ => up, _t);
        s.Start(TimeSpan.FromHours(1));
        s.RideSaved("r1", "a.fit", "T", 600, 5000, false, [SyncTarget.Strava]);
        await started.Task.WaitAsync(Hang);
        s.Dispose();
        var e = E(q, SyncTarget.Strava);
        Assert.Equal(UploadState.Pending, e.State);
        Assert.Equal(0, e.Attempts);
    }
}
