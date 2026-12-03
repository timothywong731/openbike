using System.Diagnostics;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace OpenBike.Core.Sync;

public sealed record StravaTokens(string AccessToken, string RefreshToken, DateTime ExpiresAtUtc, string? AthleteName);

/// <summary>Uploads FIT rides to the owner's own Strava API app. Never throws for HTTP/network problems.</summary>
public sealed partial class StravaClient : IUploader
{
    const string SecretKey = "strava.tokens";
    const string Reconnect = "Reconnect Strava";
    static readonly TimeSpan PollEvery = TimeSpan.FromSeconds(1);
    const int PollMax = 60;

    readonly HttpClient _http;
    readonly string _id, _secret;
    readonly ISecretStore _secrets;
    readonly TimeProvider _time;
    readonly Uri _api, _oauth;
    StravaTokens? _mem;

    sealed record Stored(string Access, string Refresh, long ExpiresAt, string? Athlete);

    public StravaClient(HttpClient http, string clientId, string clientSecret, ISecretStore secrets, TimeProvider time,
        Uri? apiBase = null, Uri? oauthBase = null)
    {
        _http = http; _id = clientId; _secret = clientSecret; _secrets = secrets; _time = time;
        _api = apiBase ?? new Uri("https://www.strava.com/api/v3/");
        _oauth = oauthBase ?? new Uri("https://www.strava.com/oauth/");
    }

    public static string AuthorizeUrl(string clientId, int port, string state, Uri? oauthBase = null) =>
        new Uri(oauthBase ?? new Uri("https://www.strava.com/oauth/"), "authorize").AbsoluteUri +
        $"?client_id={clientId}&response_type=code&redirect_uri=http://127.0.0.1:{port}/callback&approval_prompt=auto&scope=activity:write,read&state={Uri.EscapeDataString(state)}";

    public StravaTokens? Tokens => _mem ??= Load();

    StravaTokens? Load()
    {
        try
        {
            var raw = _secrets.Get(SecretKey);
            var s = raw is null ? null : JsonSerializer.Deserialize<Stored>(raw, JsonSerializerOptions.Web);
            return s is null ? null : new(s.Access, s.Refresh, DateTimeOffset.FromUnixTimeSeconds(s.ExpiresAt).UtcDateTime, s.Athlete);
        }
        catch (Exception e) when (e is JsonException or IOException) { return null; }
    }

    void Save(StravaTokens t)
    {
        _mem = t; // keep using the in-memory tokens even if persisting fails
        try { _secrets.Set(SecretKey, JsonSerializer.Serialize(new Stored(t.AccessToken, t.RefreshToken, new DateTimeOffset(t.ExpiresAtUtc, TimeSpan.Zero).ToUnixTimeSeconds(), t.AthleteName), JsonSerializerOptions.Web)); }
        catch (Exception e) { Trace.TraceWarning($"Strava tokens not persisted: {e.Message}"); }
    }

    public async Task<StravaTokens> ExchangeCodeAsync(string code, CancellationToken ct)
    {
        using var r = await _http.PostAsync(new Uri(_oauth, "token"), Form(("client_id", _id), ("client_secret", _secret), ("code", code), ("grant_type", "authorization_code")), ct);
        r.EnsureSuccessStatusCode();
        var t = await ParseTokens(r, null, ct) ?? throw new InvalidDataException("Strava returned no tokens");
        Save(t);
        return t;
    }

    async Task<StravaTokens?> ParseTokens(HttpResponseMessage r, string? previousAthlete, CancellationToken ct)
    {
        var j = await r.Content.ReadFromJsonAsync<JsonElement>(ct);
        if (!j.TryGetProperty("access_token", out var a) || !j.TryGetProperty("refresh_token", out var rt)) return null;
        string? athlete = previousAthlete;
        if (j.TryGetProperty("athlete", out var at) && at.ValueKind == JsonValueKind.Object)
            athlete = $"{Str(at, "firstname")} {Str(at, "lastname")}".Trim();
        var exp = j.TryGetProperty("expires_at", out var e) ? DateTimeOffset.FromUnixTimeSeconds(e.GetInt64()).UtcDateTime
                : _time.GetUtcNow().UtcDateTime.AddSeconds(j.TryGetProperty("expires_in", out var ei) ? ei.GetInt64() : 3600);
        return new(a.GetString()!, rt.GetString()!, exp, athlete);
    }

    static string? Str(JsonElement o, string p) => o.TryGetProperty(p, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;

    static FormUrlEncodedContent Form(params (string, string)[] f) =>
        new(f.Select(x => new KeyValuePair<string, string>(x.Item1, x.Item2)));

    enum Refresh { Ok, Revoked, Transient }

    async Task<Refresh> RefreshAsync(StravaTokens old, CancellationToken ct)
    {
        try
        {
            using var r = await _http.PostAsync(new Uri(_oauth, "token"), Form(("client_id", _id), ("client_secret", _secret), ("grant_type", "refresh_token"), ("refresh_token", old.RefreshToken)), ct);
            if (r.StatusCode is HttpStatusCode.BadRequest or HttpStatusCode.Unauthorized) return Refresh.Revoked;
            if (!r.IsSuccessStatusCode) return Refresh.Transient;
            var t = await ParseTokens(r, old.AthleteName, ct);
            if (t is null) return Refresh.Transient;
            Save(t); // persist the (possibly rotated) refresh token before anything else
            return Refresh.Ok;
        }
        catch (Exception e) when (e is HttpRequestException or JsonException or TaskCanceledException && !ct.IsCancellationRequested)
        {
            return Refresh.Transient;
        }
    }

    public Task<UploadResult> UploadAsync(UploadEntry e, CancellationToken ct) =>
        UploadAsync(e.FitPath, "openbike-" + e.RideId, e.Title, e.Description, ct);

    public async Task<UploadResult> UploadAsync(string fitPath, string externalId, string name, string? description, CancellationToken ct)
    {
        if (!File.Exists(fitPath)) return new(UploadOutcome.Failed, null, "Ride file not found", null);
        var tokens = Tokens;
        if (tokens is null) return NeedsAuth();
        try
        {
            if (tokens.ExpiresAtUtc <= _time.GetUtcNow().UtcDateTime.AddMinutes(5) && await RefreshAsync(tokens, ct) is var rf && rf != Refresh.Ok)
                return rf == Refresh.Revoked ? NeedsAuth() : Retry("Couldn't refresh Strava token");
            tokens = Tokens!;

            var up = await PostUpload(tokens);
            if (up.StatusCode == HttpStatusCode.Unauthorized)
            {
                up.Dispose();
                if (await RefreshAsync(tokens, ct) is var r2 && r2 != Refresh.Ok)
                    return r2 == Refresh.Revoked ? NeedsAuth() : Retry("Couldn't refresh Strava token");
                tokens = Tokens!;
                up = await PostUpload(tokens);
                if (up.StatusCode == HttpStatusCode.Unauthorized) { up.Dispose(); return NeedsAuth(); }
            }
            using (up)
            {
                if (Map(up) is { } bad) return bad;
                var id = (await up.Content.ReadFromJsonAsync<JsonElement>(ct)).GetProperty("id").GetInt64();
                return await PollAsync(tokens, id, name, ct);
            }
        }
        catch (Exception ex) when (ex is HttpRequestException or JsonException or KeyNotFoundException or InvalidOperationException
                                   || ex is TaskCanceledException && !ct.IsCancellationRequested)
        {
            return Retry(ex.Message);
        }

        async Task<HttpResponseMessage> PostUpload(StravaTokens t)
        {
            using var form = new MultipartFormDataContent
            {
                { new StreamContent(File.OpenRead(fitPath)), "file", Path.GetFileName(fitPath) },
                { new StringContent("fit"), "data_type" },
                { new StringContent("VirtualRide"), "sport_type" }, // no "trainer" field: the owner wants the map shown
                { new StringContent(name), "name" },
                { new StringContent(description ?? ""), "description" },
                { new StringContent(externalId), "external_id" },
            };
            using var req = new HttpRequestMessage(HttpMethod.Post, new Uri(_api, "uploads")) { Content = form };
            req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", t.AccessToken);
            return await _http.SendAsync(req, ct);
        }
    }

    async Task<UploadResult> PollAsync(StravaTokens t, long id, string name, CancellationToken ct)
    {
        for (var i = 0; i < PollMax; i++)
        {
            using var req = new HttpRequestMessage(HttpMethod.Get, new Uri(_api, $"uploads/{id}"));
            req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", t.AccessToken);
            using var r = await _http.SendAsync(req, ct);
            if (Map(r) is { } bad) return bad;
            var j = await r.Content.ReadFromJsonAsync<JsonElement>(ct);
            var err = Str(j, "error");
            var activity = j.TryGetProperty("activity_id", out var a) && a.ValueKind == JsonValueKind.Number ? a.GetInt64().ToString() : null;
            if (!string.IsNullOrEmpty(err))
            {
                var m = DuplicateOf().Match(err);
                if (!m.Success) return new(UploadOutcome.Failed, null, err, null);
                return await Done(t, m.Groups[1].Value is { Length: > 0 } n ? n : null, name, ct);
            }
            if (activity is not null) return await Done(t, activity, name, ct);
            await Task.Delay(PollEvery, _time, ct);
        }
        return Retry("Strava is still processing the upload", TimeSpan.FromMinutes(5));
    }

    /// <summary>Type guard: force VirtualRide and the current title; a failure here never undoes Done.</summary>
    async Task<UploadResult> Done(StravaTokens t, string? activityId, string name, CancellationToken ct)
    {
        if (activityId is null) return new(UploadOutcome.Done, null, null, null);
        try
        {
            using var req = new HttpRequestMessage(HttpMethod.Put, new Uri(_api, $"activities/{activityId}"))
            { Content = JsonContent.Create(new { sport_type = "VirtualRide", name }) };
            req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", t.AccessToken);
            using var r = await _http.SendAsync(req, ct);
            if (!r.IsSuccessStatusCode) Trace.TraceWarning($"Strava type guard PUT failed: {(int)r.StatusCode}");
        }
        catch (Exception e) when (!ct.IsCancellationRequested)
        {
            Trace.TraceWarning($"Strava type guard PUT failed: {e.Message}");
        }
        return new(UploadOutcome.Done, activityId, null, null);
    }

    /// <summary>Maps non-success statuses to a result; null means the response is usable.</summary>
    UploadResult? Map(HttpResponseMessage r)
    {
        if (r.IsSuccessStatusCode) return null;
        var code = (int)r.StatusCode;
        if (code == 429) return Retry("Strava rate limit", NextQuarterHour());
        if (code >= 500) return Retry($"Strava error {code}");
        if (code == 401) return NeedsAuth();
        return new(UploadOutcome.Failed, null, $"Strava rejected the upload ({code})", null);
    }

    TimeSpan NextQuarterHour()
    {
        var now = _time.GetUtcNow();
        var minute = (now.Minute / 15 + 1) * 15;
        var next = new DateTimeOffset(now.Year, now.Month, now.Day, now.Hour, 0, 0, TimeSpan.Zero).AddMinutes(minute);
        return next - now;
    }

    static UploadResult NeedsAuth() => new(UploadOutcome.NeedsAuth, null, Reconnect, null);
    /// <summary>No <paramref name="after"/>: the queue's backoff (1m, 5m, 30m, 2h, 6h; ruling R7).</summary>
    static UploadResult Retry(string why, TimeSpan? after = null) => new(UploadOutcome.Retry, null, why, after);

    public async Task DisconnectAsync(CancellationToken ct)
    {
        try
        {
            if (Tokens is { } t)
            {
                var ok = false;
                try { using var r = await _http.PostAsync(new Uri(_oauth, "revoke"), Form(("client_id", _id), ("client_secret", _secret), ("token", t.AccessToken)), ct); ok = r.IsSuccessStatusCode; }
                catch (HttpRequestException) { }
                if (!ok)
                {
                    try { using var r = await _http.PostAsync(new Uri(_oauth, "deauthorize"), Form(("access_token", t.AccessToken)), ct); }
                    catch (HttpRequestException) { }
                }
            }
        }
        finally
        {
            _mem = null;
            try { _secrets.Set(SecretKey, null); } catch (Exception e) { Trace.TraceWarning($"Strava tokens not deleted: {e.Message}"); }
        }
    }

    [GeneratedRegex(@"duplicate of\D*(\d*)", RegexOptions.IgnoreCase)]
    private static partial Regex DuplicateOf();
}
