using System.Collections.Concurrent;

namespace OpenBike.Core.Sync;

public enum SyncTarget { Strava, Intervals }
public enum UploadState { Pending, Done, Failed, NeedsAuth }
public enum UploadOutcome { Done, Retry, Failed, NeedsAuth }

public sealed record UploadResult(UploadOutcome Outcome, string? RemoteId, string? Error, TimeSpan? RetryAfter);

public interface IUploader { Task<UploadResult> UploadAsync(UploadEntry e, CancellationToken ct); }

/// <summary>Null value deletes.</summary>
public interface ISecretStore { string? Get(string key); void Set(string key, string? value); }

/// <summary>Wraps the persistent store (opened by <c>open</c>). Values read or written through it are kept in memory, and memory is the
/// source of truth: nothing throws. Failing to open the store makes it memory-only for the session. A failed Get or Set keeps the store:
/// the next Set tries it again (the DPAPI store writes its whole file, so a later successful write heals it). <c>onFail</c> runs once,
/// on the first failure (on the failing call's thread).</summary>
public sealed class FallbackSecretStore : ISecretStore
{
    readonly object _l = new();
    readonly Dictionary<string, string?> _copy = new();
    readonly Action<Exception> _onFail;
    readonly ISecretStore? _inner;
    bool _failed, _notified;

    public FallbackSecretStore(Func<ISecretStore> open, Action<Exception> onFail)
    {
        _onFail = onFail;
        try { _inner = open(); } catch (Exception e) { Fail(e); }
    }

    /// <summary>True when the store couldn't be opened, or its last call failed (until a Set succeeds): memory holds what it may not.</summary>
    public bool Failed { get { lock (_l) return _inner is null || _failed; } }

    public string? Get(string key)
    {
        lock (_l)
        {
            if (_copy.TryGetValue(key, out var v)) return v;
            try { v = _inner?.Get(key); } catch (Exception e) { Fail(e); return null; } // not cached: a later Get reads it again
            _copy[key] = v;
            return v;
        }
    }

    public void Set(string key, string? value)
    {
        lock (_l)
        {
            _copy[key] = value;
            if (_inner is null) return;
            // ponytail: earlier failed keys aren't replayed; the DPAPI store already holds them and writes them with this one
            try { _inner.Set(key, value); _failed = false; } catch (Exception e) { Fail(e); }
        }
    }

    void Fail(Exception e)
    {
        _failed = true;
        if (_notified) return;
        _notified = true;
        try { _onFail(e); } catch { } // a broken handler must not break the store
    }
}

/// <summary>In-memory store for tests and non-Windows.</summary>
public sealed class MemorySecretStore : ISecretStore
{
    readonly ConcurrentDictionary<string, string> _d = new();
    public string? Get(string key) => _d.TryGetValue(key, out var v) ? v : null;
    public void Set(string key, string? value) { if (value is null) _d.TryRemove(key, out _); else _d[key] = value; }
}
