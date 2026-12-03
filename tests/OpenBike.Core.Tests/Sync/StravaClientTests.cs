using System.Net;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Sync;

namespace OpenBike.Core.Tests.Sync;

public class StravaClientTests : IDisposable
{
    record Req(HttpMethod Method, string Path, string Body, string? Auth);

    sealed class Fake : HttpMessageHandler
    {
        public readonly List<Req> Requests = new();
        public readonly Dictionary<string, Queue<Func<HttpResponseMessage>>> Routes = new();
        public Action<Req>? OnRequest;
        public void On(string route, params Func<HttpResponseMessage>[] r) => Routes[route] = new(r);
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage m, CancellationToken ct)
        {
            var body = m.Content is null ? "" : await m.Content.ReadAsStringAsync(ct);
            var req = new Req(m.Method, m.RequestUri!.AbsolutePath, body, m.Headers.Authorization?.ToString());
            Requests.Add(req);
            OnRequest?.Invoke(req);
            var key = $"{m.Method} {req.Path}";
            if (!Routes.TryGetValue(key, out var q)) return new HttpResponseMessage(HttpStatusCode.NotFound);
            var f = q.Count > 1 ? q.Dequeue() : q.Peek();
            return f();
        }
    }

    static HttpResponseMessage Json(HttpStatusCode c, string json) =>
        new(c) { Content = new StringContent(json, Encoding.UTF8, "application/json") };
    static HttpResponseMessage Ok(string json) => Json(HttpStatusCode.OK, json);
    static (UploadOutcome, TimeSpan?) Pair(UploadResult r) => (r.Outcome, r.RetryAfter);
    static string Tok(string a, string r, long exp) =>
        $$$"""{"access_token":"{{{a}}}","refresh_token":"{{{r}}}","expires_at":{{{exp}}},"expires_in":21600,"athlete":{"firstname":"Ada","lastname":"Lovelace"}}""";

    readonly Fake _h = new();
    readonly MemorySecretStore _s = new();
    readonly FakeTimeProvider _t = new(new DateTimeOffset(2026, 12, 3, 10, 7, 30, TimeSpan.Zero));
    readonly string _fit = Path.Combine(Path.GetTempPath(), "sc-" + Guid.NewGuid() + ".fit");

    public StravaClientTests() => File.WriteAllBytes(_fit, new byte[] { 1, 2, 3 });
    public void Dispose() { try { File.Delete(_fit); } catch { } }

    StravaClient Client() => new(new HttpClient(_h), "cid", "sec", _s, _t);
    long Now => _t.GetUtcNow().ToUnixTimeSeconds();
    void SeedTokens(string a = "acc", string r = "ref", long? exp = null) =>
        _s.Set("strava.tokens", JsonSerializer.Serialize(new { access = a, refresh = r, expiresAt = exp ?? Now + 3600, athlete = "Ada Lovelace" }));

    // Advance fake time while a poll-delaying task runs.
    async Task<T> Run<T>(Task<T> task)
    {
        while (!task.IsCompleted) { _t.Advance(TimeSpan.FromSeconds(1)); await Task.Yield(); }
        return await task;
    }

    [Fact]
    public void AuthorizeUrl_HasLoopbackRedirectAndScopes()
    {
        var u = StravaClient.AuthorizeUrl("123", 48711, "st4te");
        Assert.StartsWith("https://www.strava.com/oauth/authorize?", u);
        Assert.Contains("client_id=123", u);
        Assert.Contains("response_type=code", u);
        Assert.Contains("redirect_uri=http://127.0.0.1:48711/callback", u);
        Assert.Contains("approval_prompt=auto", u);
        Assert.Contains("scope=activity:write,read", u);
        Assert.Contains("&state=st4te", u);
    }

    [Fact]
    public async Task Exchange_StoresTokensInSecretStore_NotSettings()
    {
        _h.On("POST /oauth/token", () => Ok(Tok("a1", "r1", Now + 21600)));
        var c = Client();
        var t = await c.ExchangeCodeAsync("thecode", default);
        Assert.Equal("a1", t.AccessToken);
        Assert.Equal("Ada Lovelace", t.AthleteName);
        var body = _h.Requests.Single().Body;
        Assert.Contains("code=thecode", body);
        Assert.Contains("grant_type=authorization_code", body);
        Assert.Contains("client_secret=sec", body);
        Assert.Contains("r1", _s.Get("strava.tokens")!);
        Assert.Equal("r1", Client().Tokens!.RefreshToken);
    }

    [Fact]
    public async Task Refresh_RotatesAndPersistsNewToken()
    {
        SeedTokens(exp: Now + 60); // expires within 5 min
        string? storedAtUpload = null;
        _h.On("POST /oauth/token", () => Ok(Tok("a2", "r2", Now + 21600)));
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7,"status":"x","error":null,"activity_id":null}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"id":7,"status":"Your activity is ready.","error":null,"activity_id":99}"""));
        _h.On("PUT /api/v3/activities/99", () => Ok("{}"));
        _h.OnRequest = r => { if (r.Path == "/api/v3/uploads" && r.Method == HttpMethod.Post) storedAtUpload = _s.Get("strava.tokens"); };
        var res = await Run(Client().UploadAsync(_fit, "openbike-1", "T", null, default));
        Assert.Equal(UploadOutcome.Done, res.Outcome);
        Assert.Contains("r2", storedAtUpload);
        Assert.Equal("Bearer a2", _h.Requests.First(r => r.Path == "/api/v3/uploads").Auth);
    }

    [Fact]
    public async Task SecretStoreFailure_StillUploads()
    {
        var c = new StravaClient(new HttpClient(_h), "cid", "sec", new ThrowingStore(_s), _t);
        SeedTokens(exp: Now + 60);
        _h.On("POST /oauth/token", () => Ok(Tok("a2", "r2", Now + 21600)));
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"Your activity is ready.","activity_id":99}"""));
        _h.On("PUT /api/v3/activities/99", () => Ok("{}"));
        Assert.Equal(UploadOutcome.Done, (await Run(c.UploadAsync(_fit, "e", "T", null, default))).Outcome);
        Assert.Equal("r2", c.Tokens!.RefreshToken);
    }

    sealed class ThrowingStore(ISecretStore inner) : ISecretStore
    {
        public string? Get(string key) => inner.Get(key);
        public void Set(string key, string? value) => throw new IOException("locked");
    }

    [Fact]
    public async Task RevokedRefresh_MarksNeedsReconnect()
    {
        SeedTokens(exp: Now + 10);
        _h.On("POST /oauth/token", () => Json(HttpStatusCode.BadRequest, """{"message":"Bad Request","errors":[{"code":"invalid"}]}"""));
        var res = await Client().UploadAsync(_fit, "e", "T", null, default);
        Assert.Equal(UploadOutcome.NeedsAuth, res.Outcome);
        Assert.Equal("Reconnect Strava", res.Error);
        Assert.DoesNotContain(_h.Requests, r => r.Path == "/api/v3/uploads");
    }

    [Fact]
    public async Task Upload_Fields_VirtualRide_NoTrainer_ExternalId()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"Your activity is ready.","activity_id":99}"""));
        _h.On("PUT /api/v3/activities/99", () => Ok("{}"));
        await Run(Client().UploadAsync(_fit, "openbike-42", "Morning ride", "desc here", default));
        var body = _h.Requests.First(r => r.Path == "/api/v3/uploads").Body;
        foreach (var n in new[] { "file", "data_type", "sport_type", "name", "description", "external_id" })
            Assert.Matches($"name=\"?{n}\"?", body);
        Assert.Contains("VirtualRide", body);
        Assert.Contains("openbike-42", body);
        Assert.Contains("Morning ride", body);
        Assert.Contains("desc here", body);
        Assert.DoesNotContain("trainer", body);
    }

    [Fact]
    public async Task Upload_PollsUntilReady_Done()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7",
            () => Ok("""{"status":"Your activity is still being processed.","activity_id":null}"""),
            () => Ok("""{"status":"Your activity is still being processed.","activity_id":null}"""),
            () => Ok("""{"status":"Your activity is ready.","activity_id":555}"""));
        _h.On("PUT /api/v3/activities/555", () => Ok("{}"));
        var res = await Run(Client().UploadAsync(_fit, "e", "T", null, default));
        Assert.Equal(UploadOutcome.Done, res.Outcome);
        Assert.Equal("555", res.RemoteId);
        Assert.Equal(3, _h.Requests.Count(r => r.Method == HttpMethod.Get));
    }

    [Fact]
    public async Task StillProcessingAfter60s_RetriesIn5Min()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"Your activity is still being processed.","activity_id":null}"""));
        var res = await Run(Client().UploadAsync(_fit, "e", "T", null, default));
        Assert.Equal(UploadOutcome.Retry, res.Outcome);
        Assert.Equal(TimeSpan.FromMinutes(5), res.RetryAfter);
    }

    [Fact]
    public async Task OtherPollError_Fails()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"There was an error processing your activity.","error":"The file is malformed","activity_id":null}"""));
        var res = await Run(Client().UploadAsync(_fit, "e", "T", null, default));
        Assert.Equal(UploadOutcome.Failed, res.Outcome);
        Assert.Contains("malformed", res.Error);
    }

    [Fact]
    public async Task Done_PutsSportTypeAndName()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"Your activity is ready.","activity_id":99}"""));
        _h.On("PUT /api/v3/activities/99", () => Json(HttpStatusCode.InternalServerError, "{}")); // failure keeps Done
        var res = await Run(Client().UploadAsync(_fit, "e", "My Title", null, default));
        Assert.Equal(UploadOutcome.Done, res.Outcome);
        var put = _h.Requests.Single(r => r.Method == HttpMethod.Put);
        Assert.Contains("\"sport_type\":\"VirtualRide\"", put.Body);
        Assert.Contains("\"name\":\"My Title\"", put.Body);
        Assert.Equal("Bearer acc", put.Auth);
    }

    [Fact]
    public async Task Duplicate_IsDone_WithParsedId()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"There was an error processing your activity.","error":"openbike.fit duplicate of activity 1234567","activity_id":null}"""));
        _h.On("PUT /api/v3/activities/1234567", () => Ok("{}"));
        var res = await Run(Client().UploadAsync(_fit, "e", "T", null, default));
        Assert.Equal(UploadOutcome.Done, res.Outcome);
        Assert.Equal("1234567", res.RemoteId);
    }

    [Fact]
    public async Task Duplicate_WithoutNumber_IsDone_NullId_NoPut()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"error":"openbike.fit duplicate of activity","activity_id":null}"""));
        var res = await Run(Client().UploadAsync(_fit, "e", "T", null, default));
        Assert.Equal(UploadOutcome.Done, res.Outcome);
        Assert.Null(res.RemoteId);
        Assert.DoesNotContain(_h.Requests, r => r.Method == HttpMethod.Put);
    }

    [Fact]
    public async Task Duplicate_HtmlForm_ParsesId()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"error":"duplicate of <a href='/activities/123'>activity 123</a>","activity_id":null}"""));
        _h.On("PUT /api/v3/activities/123", () => Ok("{}"));
        var res = await Run(Client().UploadAsync(_fit, "e", "T", null, default));
        Assert.Equal(UploadOutcome.Done, res.Outcome);
        Assert.Equal("123", res.RemoteId);
    }

    [Fact]
    public async Task Unauthorized_RefreshesOnceThenRetries()
    {
        SeedTokens();
        _h.On("POST /oauth/token", () => Ok(Tok("a2", "r2", Now + 21600)));
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Unauthorized, "{}"), () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"Your activity is ready.","activity_id":99}"""));
        _h.On("PUT /api/v3/activities/99", () => Ok("{}"));
        var res = await Run(Client().UploadAsync(_fit, "e", "T", null, default));
        Assert.Equal(UploadOutcome.Done, res.Outcome);
        Assert.Equal(1, _h.Requests.Count(r => r.Path == "/oauth/token"));
        var ups = _h.Requests.Where(r => r.Path == "/api/v3/uploads").ToList();
        Assert.Equal(2, ups.Count);
        Assert.Equal("Bearer a2", ups[1].Auth);
    }

    [Fact]
    public async Task RateLimited_RetriesNextQuarterHour()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json((HttpStatusCode)429, "{}"));
        var res = await Client().UploadAsync(_fit, "e", "T", null, default);
        Assert.Equal(UploadOutcome.Retry, res.Outcome);
        Assert.Equal(TimeSpan.FromMinutes(7.5), res.RetryAfter); // 10:07:30 -> 10:15:00
    }

    [Fact]
    public async Task ServerError_And_NetworkError_Retry_MissingFile_Failed()
    {
        SeedTokens(); // ruling R7: transient errors leave RetryAfter null, so the queue's 1m/5m/30m/2h/6h backoff applies
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.BadGateway, "{}"));
        Assert.Equal((UploadOutcome.Retry, (TimeSpan?)null), Pair(await Client().UploadAsync(_fit, "e", "T", null, default)));
        _h.On("POST /api/v3/uploads", () => throw new HttpRequestException("down"));
        Assert.Equal((UploadOutcome.Retry, (TimeSpan?)null), Pair(await Client().UploadAsync(_fit, "e", "T", null, default)));
        SeedTokens(exp: Now + 10); // a refresh that fails transiently (5xx)
        _h.On("POST /oauth/token", () => Json(HttpStatusCode.ServiceUnavailable, "{}"));
        Assert.Equal((UploadOutcome.Retry, (TimeSpan?)null), Pair(await Client().UploadAsync(_fit, "e", "T", null, default)));
        var gone = await Client().UploadAsync(_fit + ".nope", "e", "T", null, default);
        Assert.Equal(UploadOutcome.Failed, gone.Outcome);
        Assert.Equal("Ride file not found", gone.Error);
    }

    [Fact]
    public async Task UploadEntryOverload_UsesExternalIdFromRideId()
    {
        SeedTokens();
        _h.On("POST /api/v3/uploads", () => Json(HttpStatusCode.Created, """{"id":7}"""));
        _h.On("GET /api/v3/uploads/7", () => Ok("""{"status":"Your activity is ready.","activity_id":99}"""));
        _h.On("PUT /api/v3/activities/99", () => Ok("{}"));
        var e = new UploadEntry("r9", _fit, SyncTarget.Strava, UploadState.Pending, "Title", "D", 0, DateTime.UtcNow, null, null);
        IUploader up = Client();
        await Run(up.UploadAsync(e, default));
        Assert.Contains("openbike-r9", _h.Requests.First(r => r.Path == "/api/v3/uploads").Body);
    }

    [Fact]
    public async Task Disconnect_RevokesAndClearsTokens()
    {
        SeedTokens();
        _h.On("POST /oauth/revoke", () => Ok("{}"));
        var c = Client();
        await c.DisconnectAsync(default);
        Assert.Contains(_h.Requests, r => r.Path == "/oauth/revoke" && r.Body.Contains("token=acc") && r.Body.Contains("client_secret=sec"));
        Assert.Null(_s.Get("strava.tokens"));
        Assert.Null(c.Tokens);
    }

    [Fact]
    public async Task Disconnect_FallsBackToDeauthorize_AndStillClears()
    {
        SeedTokens();
        _h.On("POST /oauth/revoke", () => Json(HttpStatusCode.InternalServerError, "{}"));
        _h.On("POST /oauth/deauthorize", () => Json(HttpStatusCode.InternalServerError, "{}"));
        await Client().DisconnectAsync(default);
        Assert.Contains(_h.Requests, r => r.Path == "/oauth/deauthorize" && r.Body.Contains("access_token=acc"));
        Assert.Null(_s.Get("strava.tokens"));
    }
}
