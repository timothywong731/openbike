using System.Text.Json;
using System.Text.Json.Serialization;

namespace OpenBike.Core.Sync;

public sealed record UploadEntry(string RideId, string FitPath, SyncTarget Target, UploadState State, string Title, string? Description,
    int Attempts, DateTime NextAttemptUtc, string? LastError, string? RemoteId);

/// <summary>Persistent upload queue; thread-safe (one lock), Entries is a snapshot.</summary>
public sealed class UploadQueue
{
    static readonly TimeSpan[] Backoff = [TimeSpan.FromMinutes(1), TimeSpan.FromMinutes(5), TimeSpan.FromMinutes(30), TimeSpan.FromHours(2), TimeSpan.FromHours(6)];
    static readonly JsonSerializerOptions Json = new() { WriteIndented = true, Converters = { new JsonStringEnumConverter() } };

    readonly object _l = new();
    readonly List<UploadEntry> _e = [];
    readonly string _path;
    readonly TimeProvider _time;

    UploadQueue(string path, TimeProvider time) { _path = path; _time = time; }

    /// <summary>Set when the file was corrupt and moved aside to *.bad.</summary>
    public string? LoadWarning { get; private set; }

    DateTime Now => _time.GetUtcNow().UtcDateTime;

    public static UploadQueue Load(string path, TimeProvider time)
    {
        var q = new UploadQueue(path, time);
        if (!File.Exists(path)) return q;
        try
        {
            var list = JsonSerializer.Deserialize<List<UploadEntry>>(File.ReadAllText(path), Json);
            if (list is null || list.Any(x => x is null)) throw new JsonException("null entry");
            q._e.AddRange(list);
        }
        catch (Exception ex) when (ex is JsonException or NotSupportedException)
        {
            File.Move(path, path + ".bad", true);
            q.LoadWarning = $"Upload queue was unreadable and has been reset (old file kept as {Path.GetFileName(path)}.bad): {ex.Message}";
        }
        return q;
    }

    public IReadOnlyList<UploadEntry> Entries { get { lock (_l) return [.. _e]; } }

    int Find(string id, SyncTarget t) => _e.FindIndex(x => x.RideId == id && x.Target == t);

    void Update(string id, SyncTarget t, Func<UploadEntry, UploadEntry> f)
    {
        lock (_l) { var i = Find(id, t); if (i >= 0) _e[i] = f(_e[i]); }
    }

    public void Enqueue(string rideId, string fitPath, SyncTarget t, string title, string? description)
    {
        lock (_l)
            if (Find(rideId, t) < 0) _e.Add(new(rideId, fitPath, t, UploadState.Pending, title, description, 0, Now, null, null));
    }

    /// <summary>Every entry of the ride not yet Done (Pending, Failed, NeedsAuth): a held upload pushed to NeedsAuth keeps the edited title.</summary>
    public void SetTitle(string rideId, string title)
    {
        lock (_l)
            for (var i = 0; i < _e.Count; i++)
                if (_e[i].RideId == rideId && _e[i].State != UploadState.Done) _e[i] = _e[i] with { Title = title };
    }

    /// <summary>A hold that hasn't run out moves to <paramref name="untilUtc"/>: only the ride's held entries (Pending, never tried, not yet
    /// due). True when one changed.</summary>
    public bool RenewHold(string rideId, DateTime untilUtc)
    {
        lock (_l)
        {
            var (n, changed) = (Now, false);
            for (var i = 0; i < _e.Count; i++)
                if (_e[i] is { State: UploadState.Pending, Attempts: 0 } x && x.RideId == rideId && x.NextAttemptUtc > n)
                { _e[i] = x with { NextAttemptUtc = untilUtc }; changed = true; }
            return changed;
        }
    }

    /// <summary>The ride's Pending entries aren't due before <paramref name="untilUtc"/> (held while its title can still change; a hold
    /// until now releases them). Attempts are kept.</summary>
    public void Hold(string rideId, DateTime untilUtc)
    {
        lock (_l)
            for (var i = 0; i < _e.Count; i++)
                if (_e[i].RideId == rideId && _e[i].State == UploadState.Pending) _e[i] = _e[i] with { NextAttemptUtc = untilUtc };
    }

    public IReadOnlyList<UploadEntry> Due()
    {
        lock (_l) { var n = Now; return [.. _e.Where(x => x.State == UploadState.Pending && x.NextAttemptUtc <= n)]; }
    }

    public void MarkDone(string rideId, SyncTarget t, string? remoteId) =>
        Update(rideId, t, x => x with { State = UploadState.Done, RemoteId = remoteId, LastError = null });

    public void MarkRetry(string rideId, SyncTarget t, string error, TimeSpan? after = null) =>
        Update(rideId, t, x =>
        {
            var n = x.Attempts + 1;
            return x with { Attempts = n, LastError = error, NextAttemptUtc = Now + (after ?? Backoff[Math.Min(n, Backoff.Length) - 1]) };
        });

    public void MarkFailed(string rideId, SyncTarget t, string error) =>
        Update(rideId, t, x => x with { State = UploadState.Failed, LastError = error });

    public void MarkNeedsAuth(SyncTarget t, string error)
    {
        lock (_l)
            for (var i = 0; i < _e.Count; i++)
                if (_e[i].Target == t && _e[i].State == UploadState.Pending) _e[i] = _e[i] with { State = UploadState.NeedsAuth, LastError = error };
    }

    public void Requeue(string rideId, SyncTarget t) =>
        Update(rideId, t, x => x.State == UploadState.Done ? x : x with { State = UploadState.Pending, Attempts = 0, NextAttemptUtc = Now, LastError = null });

    /// <summary>After a reconnect: every NeedsAuth entry of the target goes back to Pending, due now.</summary>
    public void RequeueNeedsAuth(SyncTarget t)
    {
        lock (_l)
            for (var i = 0; i < _e.Count; i++)
                if (_e[i].Target == t && _e[i].State == UploadState.NeedsAuth)
                    _e[i] = _e[i] with { State = UploadState.Pending, Attempts = 0, NextAttemptUtc = Now, LastError = null };
    }

    public void Save()
    {
        lock (_l)
        {
            if (Path.GetDirectoryName(_path) is { Length: > 0 } d) Directory.CreateDirectory(d);
            var tmp = _path + ".tmp";
            using (var fs = new FileStream(tmp, FileMode.Create, FileAccess.Write))
            {
                JsonSerializer.Serialize(fs, _e, Json);
                fs.Flush(flushToDisk: true); // on disk before the move (a power cut must not leave an empty queue)
            }
            File.Move(tmp, _path, true);
        }
    }
}
