using System.Collections.Concurrent;

namespace OpenBike.Core.Sync;

public enum SyncTarget { Strava, Intervals }
public enum UploadState { Pending, Done, Failed, NeedsAuth }
public enum UploadOutcome { Done, Retry, Failed, NeedsAuth }

public sealed record UploadResult(UploadOutcome Outcome, string? RemoteId, string? Error, TimeSpan? RetryAfter);

public interface IUploader { Task<UploadResult> UploadAsync(UploadEntry e, CancellationToken ct); }

/// <summary>Null value deletes.</summary>
public interface ISecretStore { string? Get(string key); void Set(string key, string? value); }

/// <summary>In-memory store for tests and non-Windows.</summary>
public sealed class MemorySecretStore : ISecretStore
{
    readonly ConcurrentDictionary<string, string> _d = new();
    public string? Get(string key) => _d.TryGetValue(key, out var v) ? v : null;
    public void Set(string key, string? value) { if (value is null) _d.TryRemove(key, out _); else _d[key] = value; }
}
