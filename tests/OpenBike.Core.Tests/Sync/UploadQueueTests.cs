using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Sync;

namespace OpenBike.Core.Tests.Sync;

public sealed class UploadQueueTests : IDisposable
{
    readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-uq-" + Guid.NewGuid().ToString("N"));
    readonly FakeTimeProvider _t = new(new DateTimeOffset(2026, 1, 1, 12, 0, 0, TimeSpan.Zero));
    string P => Path.Combine(_dir, "queue.json");
    public UploadQueueTests() => Directory.CreateDirectory(_dir);
    public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

    UploadEntry Get(UploadQueue q, string id, SyncTarget t) => q.Entries.Single(e => e.RideId == id && e.Target == t);

    [Fact] public void Enqueue_Idempotent_PerRideAndTarget()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T2", null);
        q.Enqueue("r1", "a.fit", SyncTarget.Intervals, "T", "d");
        Assert.Equal(2, q.Entries.Count);
        Assert.Equal("T", Get(q, "r1", SyncTarget.Strava).Title);
        Assert.Single(q.Due(), e => e.Target == SyncTarget.Intervals);
    }

    [Fact] public void Queue_PersistsAcrossRestart_AndBacksOff()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", "d");
        var now = _t.GetUtcNow().UtcDateTime;
        foreach (var m in new[] { 1, 5, 30 })
        {
            q.MarkRetry("r1", SyncTarget.Strava, "boom");
            Assert.Equal(now.AddMinutes(m), Get(q, "r1", SyncTarget.Strava).NextAttemptUtc);
        }
        Assert.Empty(q.Due());
        var e = Get(q, "r1", SyncTarget.Strava);
        Assert.Equal(3, e.Attempts);
        foreach (var h in new[] { 2, 6, 6, 6 }) { q.MarkRetry("r1", SyncTarget.Strava, "boom"); Assert.Equal(now.AddHours(h), Get(q, "r1", SyncTarget.Strava).NextAttemptUtc); }
        q.MarkRetry("r1", SyncTarget.Strava, "x", TimeSpan.FromSeconds(90));
        Assert.Equal(now.AddSeconds(90), Get(q, "r1", SyncTarget.Strava).NextAttemptUtc);
        q.Save();
        var q2 = UploadQueue.Load(P, _t);
        Assert.Null(q2.LoadWarning);
        Assert.Equal(q.Entries, q2.Entries);
        _t.Advance(TimeSpan.FromSeconds(91));
        Assert.Single(q2.Due());
    }

    [Fact] public void CorruptFile_LoadsEmpty_RenamesBad()
    {
        File.WriteAllText(P + ".bad", "old");
        File.WriteAllText(P, "{not json");
        var q = UploadQueue.Load(P, _t);
        Assert.Empty(q.Entries);
        Assert.NotNull(q.LoadWarning);
        Assert.False(File.Exists(P));
        Assert.Equal("{not json", File.ReadAllText(P + ".bad"));
    }

    [Fact] public void MissingFile_LoadsEmpty_NoWarning()
    {
        var q = UploadQueue.Load(P, _t);
        Assert.Empty(q.Entries);
        Assert.Null(q.LoadWarning);
    }

    [Fact] public void MarkNeedsAuth_AffectsOnlyThatTarget_Requeue_Restores()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.Enqueue("r1", "a.fit", SyncTarget.Intervals, "T", null);
        q.MarkRetry("r1", SyncTarget.Strava, "e");
        q.MarkNeedsAuth(SyncTarget.Strava, "401");
        Assert.Equal(UploadState.NeedsAuth, Get(q, "r1", SyncTarget.Strava).State);
        Assert.Equal(UploadState.Pending, Get(q, "r1", SyncTarget.Intervals).State);
        Assert.DoesNotContain(q.Due(), e => e.Target == SyncTarget.Strava);
        q.Requeue("r1", SyncTarget.Strava);
        var e = Get(q, "r1", SyncTarget.Strava);
        Assert.Equal(UploadState.Pending, e.State);
        Assert.Equal(0, e.Attempts);
        Assert.Equal(_t.GetUtcNow().UtcDateTime, e.NextAttemptUtc);
        Assert.Equal(2, q.Due().Count);
    }

    [Fact] public void MarkDone_AndFailed_KeepAttempts()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.Enqueue("r2", "b.fit", SyncTarget.Strava, "T", null);
        q.MarkRetry("r1", SyncTarget.Strava, "e");
        q.MarkDone("r1", SyncTarget.Strava, "99");
        q.MarkFailed("r2", SyncTarget.Strava, "bad");
        var a = Get(q, "r1", SyncTarget.Strava); var b = Get(q, "r2", SyncTarget.Strava);
        Assert.Equal((UploadState.Done, "99", 1), (a.State, a.RemoteId, a.Attempts));
        Assert.Equal((UploadState.Failed, "bad"), (b.State, b.LastError));
        Assert.Empty(q.Due());
    }

    [Fact] public void SetTitle_EveryEntryButDone()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.Enqueue("r1", "a.fit", SyncTarget.Intervals, "T", null);
        q.MarkDone("r1", SyncTarget.Strava, "1");
        q.SetTitle("r1", "New");
        Assert.Equal("T", Get(q, "r1", SyncTarget.Strava).Title);
        Assert.Equal("New", Get(q, "r1", SyncTarget.Intervals).Title);
        q.Enqueue("r2", "b.fit", SyncTarget.Strava, "T", null); q.MarkNeedsAuth(SyncTarget.Strava, "401"); // a held upload pushed to NeedsAuth
        q.Enqueue("r2", "b.fit", SyncTarget.Intervals, "T", null); q.MarkFailed("r2", SyncTarget.Intervals, "400");
        q.SetTitle("r2", "Edited");
        Assert.Equal((UploadState.NeedsAuth, "Edited"), (Get(q, "r2", SyncTarget.Strava).State, Get(q, "r2", SyncTarget.Strava).Title));
        Assert.Equal((UploadState.Failed, "Edited"), (Get(q, "r2", SyncTarget.Intervals).State, Get(q, "r2", SyncTarget.Intervals).Title));
    }

    [Fact] public void RenewHold_MovesOnlyHeldEntries()
    {
        var q = UploadQueue.Load(P, _t);
        var now = _t.GetUtcNow().UtcDateTime;
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.Enqueue("r1", "a.fit", SyncTarget.Intervals, "T", null);
        q.Hold("r1", now.AddMinutes(10));
        q.MarkRetry("r1", SyncTarget.Intervals, "503");   // tried: waits out its backoff, not the hold
        var retry = Get(q, "r1", SyncTarget.Intervals);
        q.Enqueue("r2", "b.fit", SyncTarget.Strava, "T", null); // not held: due now
        _t.Advance(TimeSpan.FromMinutes(9));
        Assert.True(q.RenewHold("r1", _t.GetUtcNow().UtcDateTime.AddMinutes(10)));
        Assert.False(q.RenewHold("r2", _t.GetUtcNow().UtcDateTime.AddMinutes(10)));
        Assert.Equal(now.AddMinutes(19), Get(q, "r1", SyncTarget.Strava).NextAttemptUtc);
        Assert.Equal(retry, Get(q, "r1", SyncTarget.Intervals));
        _t.Advance(TimeSpan.FromMinutes(5));                // past the first hold: still held
        Assert.DoesNotContain(q.Due(), e => e.RideId == "r1" && e.Target == SyncTarget.Strava);
        q.Hold("r1", _t.GetUtcNow().UtcDateTime);          // released
        Assert.False(q.RenewHold("r1", _t.GetUtcNow().UtcDateTime.AddMinutes(10)));
    }

    [Fact] public void Entries_IsSnapshot_AndThreadSafe()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r0", "a.fit", SyncTarget.Strava, "T", null);
        var snap = q.Entries;
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        Assert.Single(snap);
        Parallel.For(0, 200, i => { q.Enqueue("p" + i, "f", SyncTarget.Strava, "T", null); q.SetTitle("p" + i, "x"); _ = q.Entries; q.Save(); });
        Assert.Equal(202, q.Entries.Count);
        Assert.Equal(202, UploadQueue.Load(P, _t).Entries.Count);
    }

    [Fact] public void ShouldUpload_Rules()
    {
        Assert.False(UploadRules.ShouldUpload(59, 4000, false));
        Assert.False(UploadRules.ShouldUpload(600, 50, false));
        Assert.False(UploadRules.ShouldUpload(600, 4000, true));
        Assert.True(UploadRules.ShouldUpload(600, 4000, false));
        Assert.True(UploadRules.ShouldUpload(60, 100, false));
    }

    [Fact] public void Requeue_IgnoresDone_ClearsLastError()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.MarkDone("r1", SyncTarget.Strava, "9");
        q.Requeue("r1", SyncTarget.Strava);
        Assert.Equal(UploadState.Done, Get(q, "r1", SyncTarget.Strava).State);
        q.Enqueue("r2", "b.fit", SyncTarget.Strava, "T", null);
        q.MarkFailed("r2", SyncTarget.Strava, "bad");
        q.Requeue("r2", SyncTarget.Strava);
        var e = Get(q, "r2", SyncTarget.Strava);
        Assert.Equal(UploadState.Pending, e.State);
        Assert.Null(e.LastError);
    }

    [Fact] public void RequeueNeedsAuth_OnlyThatTarget_ResetsAttempts()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.Enqueue("r1", "a.fit", SyncTarget.Intervals, "T", null);
        q.MarkRetry("r1", SyncTarget.Strava, "x");
        q.MarkNeedsAuth(SyncTarget.Strava, "401");
        q.MarkNeedsAuth(SyncTarget.Intervals, "401");
        q.RequeueNeedsAuth(SyncTarget.Strava);
        var s = Get(q, "r1", SyncTarget.Strava);
        Assert.Equal(UploadState.Pending, s.State);
        Assert.Equal(0, s.Attempts);
        Assert.Null(s.LastError);
        Assert.Equal(_t.GetUtcNow().UtcDateTime, s.NextAttemptUtc);
        Assert.Equal(UploadState.NeedsAuth, Get(q, "r1", SyncTarget.Intervals).State);
    }

    [Fact] public void Hold_DelaysOnlyThatRidesPending_KeepsAttempts_HoldUntilNowReleases()
    {
        var q = UploadQueue.Load(P, _t);
        q.Enqueue("r1", "a.fit", SyncTarget.Strava, "T", null);
        q.Enqueue("r1", "a.fit", SyncTarget.Intervals, "T", null);
        q.MarkDone("r1", SyncTarget.Intervals, "7");
        q.Enqueue("r2", "b.fit", SyncTarget.Strava, "T", null);
        q.MarkRetry("r2", SyncTarget.Strava, "503"); // attempts 1, due in 1 min
        var now = _t.GetUtcNow().UtcDateTime; var done = Get(q, "r1", SyncTarget.Intervals);
        q.Hold("r1", now.AddMinutes(10));
        q.Hold("r2", now.AddMinutes(10));
        Assert.Equal(now.AddMinutes(10), Get(q, "r1", SyncTarget.Strava).NextAttemptUtc);
        Assert.Equal(done, Get(q, "r1", SyncTarget.Intervals)); // Done: untouched
        Assert.Equal((1, "503"), (Get(q, "r2", SyncTarget.Strava).Attempts, Get(q, "r2", SyncTarget.Strava).LastError));
        _t.Advance(TimeSpan.FromMinutes(5));
        Assert.Empty(q.Due());
        q.Hold("r1", _t.GetUtcNow().UtcDateTime); // release
        var d = Assert.Single(q.Due());
        Assert.Equal(("r1", SyncTarget.Strava, 0), (d.RideId, d.Target, d.Attempts));
        _t.Advance(TimeSpan.FromMinutes(5));
        Assert.Equal(2, q.Due().Count); // r2's hold ran out
    }

    [Fact] public void FallbackSecretStore_InnerFails_KeepsWorkingFromMemory_NotifiesOnce()
    {
        var inner = new ThrowingStore();
        var fails = new List<Exception>();
        var s = new FallbackSecretStore(() => inner, fails.Add);
        s.Set("a", "1");
        Assert.Equal("1", inner.D["a"]);
        inner.D["b"] = "2";
        Assert.Equal("2", s.Get("b"));      // read through before any failure
        inner.Throw = true;
        s.Set("c", "3");                     // inner throws: kept in memory, no exception
        Assert.True(s.Failed);
        Assert.Equal(("1", "2", "3"), (s.Get("a"), s.Get("b"), s.Get("c")));
        s.Set("a", null); s.Set("d", "4");   // still tried (failing again): no more notices
        Assert.Equal((null, "4"), (s.Get("a"), s.Get("d")));
        Assert.Equal(3, inner.SetsAfterThrow);
        Assert.Null(s.Get("never-read"));    // the inner Get throws: missing
        Assert.Single(fails);

        var opened = new List<Exception>();
        var none = new FallbackSecretStore(() => throw new PlatformNotSupportedException("no DPAPI"), opened.Add);
        none.Set("k", "v");
        Assert.Equal("v", none.Get("k"));
        Assert.True(none.Failed);
        Assert.IsType<PlatformNotSupportedException>(Assert.Single(opened));
    }

    [Fact] public void FallbackSecretStore_SetFailsOnce_NextSetHealsTheInnerStore()
    {
        var inner = new ThrowingStore { Throw = true };
        var fails = new List<Exception>();
        var s = new FallbackSecretStore(() => inner, fails.Add);
        s.Set("k", "old");                   // throws (e.g. antivirus holding the file)
        Assert.True(s.Failed);
        Assert.False(inner.D.ContainsKey("k"));
        inner.Throw = false;
        s.Set("k", "new");                   // tried again: reaches the inner store
        Assert.Equal("new", inner.D["k"]);
        Assert.False(s.Failed);
        Assert.Equal("new", s.Get("k"));
        inner.Throw = true; s.Set("k", "newer"); // fails again: still one notice
        Assert.Equal("newer", s.Get("k"));
        Assert.Single(fails);
    }

    sealed class ThrowingStore : ISecretStore
    {
        public readonly Dictionary<string, string> D = new();
        public bool Throw; public int SetsAfterThrow;
        public string? Get(string key) => Throw ? throw new IOException("locked") : D.GetValueOrDefault(key);
        public void Set(string key, string? value)
        {
            if (Throw) { SetsAfterThrow++; throw new IOException("locked"); }
            if (value is null) D.Remove(key); else D[key] = value;
        }
    }

    [Fact] public async Task MemorySecretStore_SetGetDelete()
    {
        var s = new MemorySecretStore();
        Assert.Null(s.Get("k"));
        s.Set("k", "v"); Assert.Equal("v", s.Get("k"));
        s.Set("k", null); Assert.Null(s.Get("k"));
        await Task.CompletedTask;
    }
}
