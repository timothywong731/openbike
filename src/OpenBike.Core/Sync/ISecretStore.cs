using System.Collections.Concurrent;

namespace OpenBike.Core.Sync;

public enum SyncTarget { Strava, Intervals }
public enum UploadState { Pending, Done, Failed, NeedsAuth }
public enum UploadOutcome { Done, Retry, Failed, NeedsAuth }

public sealed record UploadResult(UploadOutcome Outcome, string? RemoteId, string? Error, TimeSpan? RetryAfter);

public interface IUploader { Task<UploadResult> UploadAsync(UploadEntry e, CancellationToken ct); }

/// <summary>Null value deletes.</summary>
public interface ISecretStore { string? Get(string key); void Set(string key, string? value); }

/// <summary>Wraps the persistent store (opened by <c>open</c>). Values read or written through it are kept in memory; the first
/// exception from the inner store (opening it included) switches to that copy for the rest of the session: nothing throws, nothing more
/// is persisted, and <c>onFail</c> runs once (on the failing call's thread).</summary>
public sealed class FallbackSecretStore : ISecretStore
{
    readonly object _l = new();
    readonly Dictionary<string, string?> _copy = new();
    readonly Action<Exception> _onFail;
    ISecretStore? _inner;

    public FallbackSecretStore(Func<ISecretStore> open, Action<Exception> onFail)
    {
        _onFail = onFail;
        try { _inner = open(); } catch (Exception e) { Fail(e); }
    }

    /// <summary>True once the inner store has failed (memory only from then on).</summary>
    public bool Failed { get { lock (_l) return _inner is null; } }

    public string? Get(string key)
    {
        lock (_l)
        {
            if (_copy.TryGetValue(key, out var v)) return v;
            try { v = _inner?.Get(key); } catch (Exception e) { Fail(e); } // ponytail: a key first read after a failure reads as missing
            _copy[key] = v;
            return v;
        }
    }

    public void Set(string key, string? value)
    {
        lock (_l)
        {
            _copy[key] = value;
            try { _inner?.Set(key, value); } catch (Exception e) { Fail(e); }
        }
    }

    void Fail(Exception e) // once: only a live inner store (or opening it) can throw
    {
        _inner = null;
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
