using System.Net;
using System.Text;
using OpenBike.Core.Sync;

namespace OpenBike.Core.Tests.Sync;

public sealed class IntervalsClientTests : IDisposable
{
    sealed record Seen(HttpMethod Method, Uri Uri, string? Auth, byte[] Body, string? ContentType);

    sealed class Fake(Func<HttpRequestMessage, HttpResponseMessage> reply) : HttpMessageHandler
    {
        public List<Seen> Requests { get; } = new();
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage r, CancellationToken ct)
        {
            var body = r.Content is null ? [] : await r.Content.ReadAsByteArrayAsync(ct);
            Requests.Add(new(r.Method, r.RequestUri!, r.Headers.Authorization?.ToString(), body, r.Content?.Headers.ContentType?.ToString()));
            return reply(r);
        }
    }

    readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-ic-" + Guid.NewGuid().ToString("N"));
    readonly string _fit;
    public IntervalsClientTests()
    {
        Directory.CreateDirectory(_dir);
        _fit = Path.Combine(_dir, "ride1.fit");
        File.WriteAllBytes(_fit, [1, 2, 3, 4]);
    }
    public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

    static HttpResponseMessage Json(HttpStatusCode c, string body) =>
        new(c) { Content = new StringContent(body, Encoding.UTF8, "application/json") };

    static (IntervalsClient, Fake) Make(Func<HttpRequestMessage, HttpResponseMessage> reply)
    {
        var f = new Fake(reply);
        return (new IntervalsClient(new HttpClient(f), "k"), f);
    }

    [Fact] public async Task Upload_SendsBasicAuth_Multipart_QueryName()
    {
        var (c, f) = Make(_ => Json(HttpStatusCode.Created, "[{\"id\":\"i123\"}]"));
        var r = await c.UploadAsync(_fit, "A & B", "desc 1", default);
        var s = Assert.Single(f.Requests);
        Assert.Equal(HttpMethod.Post, s.Method);
        Assert.Equal("Basic " + Convert.ToBase64String(Encoding.ASCII.GetBytes("API_KEY:k")), s.Auth);
        Assert.Equal("/api/v1/athlete/0/activities", s.Uri.AbsolutePath);
        Assert.Contains("name=A%20%26%20B", s.Uri.Query);
        Assert.Contains("description=desc%201", s.Uri.Query);
        Assert.StartsWith("multipart/form-data", s.ContentType);
        var text = Encoding.Latin1.GetString(s.Body);
        Assert.Contains("name=file", text);
        Assert.Contains("filename=ride1.fit", text);
        Assert.Equal(UploadOutcome.Done, r.Outcome);
        Assert.Equal("i123", r.RemoteId);
    }

    [Fact] public async Task Upload_OmitsEmptyDescription()
    {
        var (c, f) = Make(_ => Json(HttpStatusCode.Created, "[]"));
        await c.UploadAsync(_fit, "T", null, default);
        Assert.DoesNotContain("description", f.Requests[0].Uri.Query);
    }

    [Fact] public async Task Created_And_DuplicateOk_AreDone()
    {
        var (c, _) = Make(_ => Json(HttpStatusCode.Created, "[{\"id\":\"i9\"}]"));
        Assert.Equal("i9", (await c.UploadAsync(_fit, "T", null, default)).RemoteId);
        var (d, _) = Make(_ => Json(HttpStatusCode.OK, "[]"));
        var r = await d.UploadAsync(_fit, "T", null, default);
        Assert.Equal(UploadOutcome.Done, r.Outcome);
        Assert.Null(r.RemoteId);
    }

    [Fact] public async Task BadKey_FailsWithMessage()
    {
        foreach (var code in new[] { HttpStatusCode.Unauthorized, HttpStatusCode.Forbidden })
        {
            var (c, _) = Make(_ => Json(code, "{}"));
            var r = await c.UploadAsync(_fit, "T", null, default);
            Assert.Equal(UploadOutcome.NeedsAuth, r.Outcome);
            Assert.Equal("Check your intervals.icu API key", r.Error);
        }
    }

    [Fact] public async Task RateLimited_UsesRetryAfter()
    {
        var (c, _) = Make(_ =>
        {
            var m = Json((HttpStatusCode)429, "slow down");
            m.Headers.RetryAfter = new(TimeSpan.FromSeconds(42));
            return m;
        });
        var r = await c.UploadAsync(_fit, "T", null, default);
        Assert.Equal(UploadOutcome.Retry, r.Outcome);
        Assert.Equal(TimeSpan.FromSeconds(42), r.RetryAfter);
    }

    [Fact] public async Task ServerError_And_NetworkError_AreRetry()
    {
        var (c, _) = Make(_ => Json(HttpStatusCode.BadGateway, ""));
        Assert.Equal(UploadOutcome.Retry, (await c.UploadAsync(_fit, "T", null, default)).Outcome);
        var (n, _) = Make(_ => throw new HttpRequestException("down"));
        Assert.Equal(UploadOutcome.Retry, (await n.UploadAsync(_fit, "T", null, default)).Outcome);
    }

    [Fact] public async Task NetworkError_IsRetry()
    {
        var (n, _) = Make(_ => throw new HttpRequestException("down"));
        var r = await n.UploadAsync(_fit, "T", null, default);
        Assert.Equal(UploadOutcome.Retry, r.Outcome);
        Assert.Equal("down", r.Error);
    }

    [Fact] public async Task OtherClientError_Fails_WithTruncatedBody()
    {
        var (c, _) = Make(_ => Json(HttpStatusCode.UnprocessableEntity, new string('x', 500)));
        var r = await c.UploadAsync(_fit, "T", null, default);
        Assert.Equal(UploadOutcome.Failed, r.Outcome);
        Assert.Equal(200, r.Error!.Length);
    }

    [Fact] public async Task MissingFile_Fails_WithoutRequest()
    {
        var (c, f) = Make(_ => Json(HttpStatusCode.Created, "[]"));
        var r = await c.UploadAsync(Path.Combine(_dir, "nope.fit"), "T", null, default);
        Assert.Equal(UploadOutcome.Failed, r.Outcome);
        Assert.Equal("Ride file not found", r.Error);
        Assert.Empty(f.Requests);
    }

    [Fact] public async Task Cancellation_Propagates()
    {
        var (c, _) = Make(_ => throw new OperationCanceledException());
        using var cts = new CancellationTokenSource();
        cts.Cancel();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => c.UploadAsync(_fit, "T", null, cts.Token));
    }

    [Fact] public async Task IUploader_Overload_UsesEntryFields()
    {
        var (c, f) = Make(_ => Json(HttpStatusCode.Created, "[{\"id\":\"i1\"}]"));
        IUploader u = c;
        var e = new UploadEntry("r1", _fit, SyncTarget.Intervals, UploadState.Pending, "Title", "D", 0, DateTime.UtcNow, null, null);
        var r = await u.UploadAsync(e, default);
        Assert.Equal("i1", r.RemoteId);
        Assert.Contains("name=Title", f.Requests[0].Uri.Query);
    }

    [Fact] public async Task TestKey_Maps_Statuses()
    {
        var (ok, f) = Make(_ => Json(HttpStatusCode.OK, "{}"));
        Assert.True(await ok.TestKeyAsync(default));
        Assert.Equal("/api/v1/athlete/0", f.Requests[0].Uri.AbsolutePath);
        Assert.Equal(HttpMethod.Get, f.Requests[0].Method);
        var (bad, _) = Make(_ => Json(HttpStatusCode.Unauthorized, ""));
        Assert.False(await bad.TestKeyAsync(default));
        var (net, _) = Make(_ => throw new HttpRequestException());
        Assert.False(await net.TestKeyAsync(default));
    }
}
