using System.Diagnostics;

namespace OpenBike.Core.Sync;

/// <summary>
/// Drains the <see cref="UploadQueue"/> on a background loop, one upload at a time. Never runs an upload on the
/// caller's thread, never throws from the loop. <see cref="Changed"/> is raised on the background thread.
/// </summary>
public sealed class SyncService : IDisposable
{
    readonly UploadQueue _q;
    readonly Func<SyncTarget, IUploader?> _uploaders;
    readonly TimeProvider _time;
    readonly CancellationTokenSource _cts = new();
    readonly SemaphoreSlim _run = new(1, 1);
    TaskCompletionSource _kick = NewKick();
    Task? _loop;
    bool _disposed;

    public SyncService(UploadQueue queue, Func<SyncTarget, IUploader?> uploaders, TimeProvider time)
    { _q = queue; _uploaders = uploaders; _time = time; }

    /// <summary>Raised after each state change, on whatever thread made it (usually the background loop).</summary>
    public event Action? Changed;

    static TaskCompletionSource NewKick() => new(TaskCreationOptions.RunContinuationsAsynchronously);

    public void Kick() => Volatile.Read(ref _kick).TrySetResult();

    /// <param name="hold">Not due before now + hold (UploadQueue.Hold): the title can still change; null uploads at once.</param>
    public void RideSaved(string rideId, string fitPath, string title, double durationS, double distanceM, bool simulated, IEnumerable<SyncTarget> enabled,
        TimeSpan? hold = null)
    {
        if (!UploadRules.ShouldUpload(durationS, distanceM, simulated)) return;
        foreach (var t in enabled.Distinct()) _q.Enqueue(rideId, fitPath, t, title, null);
        if (hold is { } h) _q.Hold(rideId, _time.GetUtcNow().UtcDateTime + h);
        TrySave();
        RaiseChanged();
        Kick();
    }

    public void Start(TimeSpan pollEvery)
    {
        if (_disposed || _loop is not null) return;
        _loop = Task.Run(() => Loop(pollEvery));
    }

    async Task Loop(TimeSpan pollEvery)
    {
        var ct = _cts.Token;
        while (!ct.IsCancellationRequested)
        {
            Interlocked.Exchange(ref _kick, NewKick()); // a kick during RunOnce lands on the fresh signal
            try
            {
                await RunOnceAsync(ct).ConfigureAwait(false);
                using var wait = CancellationTokenSource.CreateLinkedTokenSource(ct);
                await Task.WhenAny(Volatile.Read(ref _kick).Task, Task.Delay(pollEvery, _time, wait.Token)).ConfigureAwait(false);
                wait.Cancel(); // drop the poll timer when a kick won
            }
            catch (OperationCanceledException) { break; }
            catch (Exception ex) { Debug.WriteLine($"SyncService loop: {ex}"); await SafeDelay(pollEvery, ct); }
        }
    }

    async Task SafeDelay(TimeSpan d, CancellationToken ct)
    {
        try { await Task.Delay(d, _time, ct).ConfigureAwait(false); } catch (OperationCanceledException) { }
    }

    /// <summary>Processes every due entry once, sequentially. Never runs concurrently with itself.</summary>
    public async Task RunOnceAsync(CancellationToken ct)
    {
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(ct, _cts.Token);
        var token = linked.Token;
        await _run.WaitAsync(token).ConfigureAwait(false);
        try
        {
            foreach (var due in _q.Due())
            {
                token.ThrowIfCancellationRequested();
                // state may have moved on (e.g. NeedsAuth earlier in this pass)
                var e = _q.Entries.FirstOrDefault(x => x.RideId == due.RideId && x.Target == due.Target);
                if (e is not { State: UploadState.Pending }) continue;
                IUploader? up;
                try { up = _uploaders(e.Target); }
                catch (Exception ex) { Debug.WriteLine($"SyncService uploader factory: {ex}"); continue; }
                if (up is null) continue; // not configured: stays Pending

                UploadResult r;
                try { r = await up.UploadAsync(e, token).ConfigureAwait(false); }
                catch (OperationCanceledException) when (token.IsCancellationRequested) { return; } // entry stays Pending
                catch (Exception ex) { r = new(UploadOutcome.Retry, null, ex.Message, null); }

                switch (r.Outcome)
                {
                    case UploadOutcome.Done: _q.MarkDone(e.RideId, e.Target, r.RemoteId); break;
                    case UploadOutcome.Retry: _q.MarkRetry(e.RideId, e.Target, r.Error ?? "retry", r.RetryAfter); break;
                    case UploadOutcome.Failed: _q.MarkFailed(e.RideId, e.Target, r.Error ?? "failed"); break;
                    case UploadOutcome.NeedsAuth: _q.MarkNeedsAuth(e.Target, r.Error ?? "needs sign-in"); break;
                }
                TrySave();
                RaiseChanged();
            }
        }
        finally { _run.Release(); }
    }

    // Save can throw (antivirus holding the file); memory stays correct and the next save retries.
    void TrySave()
    {
        try { _q.Save(); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { Debug.WriteLine($"SyncService save: {ex.Message}"); }
    }

    void RaiseChanged()
    {
        try { Changed?.Invoke(); } catch (Exception ex) { Debug.WriteLine($"SyncService Changed handler: {ex}"); }
    }

    public void Dispose()
    {
        if (_disposed) return;
        _disposed = true;
        _cts.Cancel();
        try { _loop?.Wait(TimeSpan.FromSeconds(2)); } catch (AggregateException) { }
        // ponytail: _cts/_run are not disposed so a late in-flight call can't hit a disposed object.
    }
}
