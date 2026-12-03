using OpenBike.Core.Sync;

namespace OpenBike.Core.Tests.Sync;

public class LoopbackOAuthTests
{
    static readonly HttpClient Http = new();

    [Fact]
    public async Task Loopback_Denied_Timeout_StrayRequest()
    {
        // stray request (favicon) is answered 404 and ignored; the code still arrives
        using (var l = LoopbackOAuth.Start(0))
        {
            var wait = l.WaitForCodeAsync("S", TimeSpan.FromSeconds(10), default);
            var stray = await Http.GetAsync($"http://127.0.0.1:{l.Port}/favicon.ico");
            Assert.Equal(System.Net.HttpStatusCode.NotFound, stray.StatusCode);
            var ok = await Http.GetAsync($"http://127.0.0.1:{l.Port}/callback?code=abc123&state=S");
            Assert.Contains("close this tab", await ok.Content.ReadAsStringAsync());
            Assert.Equal("abc123", await wait);
        }
        // access_denied
        using (var l = LoopbackOAuth.Start(0))
        {
            var wait = l.WaitForCodeAsync("S", TimeSpan.FromSeconds(10), default);
            var r = await Http.GetAsync($"http://127.0.0.1:{l.Port}/callback?error=access_denied&state=S");
            Assert.Contains("cancelled", await r.Content.ReadAsStringAsync());
            await Assert.ThrowsAsync<OAuthDeniedException>(() => wait);
        }
        // timeout, then the port is released on Dispose
        int port;
        using (var l = LoopbackOAuth.Start(0))
        {
            port = l.Port;
            await Assert.ThrowsAsync<TimeoutException>(() => l.WaitForCodeAsync("S", TimeSpan.FromMilliseconds(200), default));
        }
        using var again = LoopbackOAuth.Start(port);
        Assert.Equal(port, again.Port);
    }

    [Fact]
    public async Task MismatchedState_IsIgnored_MatchingWins()
    {
        using var l = LoopbackOAuth.Start(0);
        var wait = l.WaitForCodeAsync("S", TimeSpan.FromSeconds(10), default);
        foreach (var q in new[] { "code=evil&state=X", "error=access_denied&state=X", "code=evil", "error=access_denied" })
            Assert.Equal(System.Net.HttpStatusCode.NotFound, (await Http.GetAsync($"http://127.0.0.1:{l.Port}/callback?{q}")).StatusCode);
        await Http.GetAsync($"http://127.0.0.1:{l.Port}/callback?code=good&state=S");
        Assert.Equal("good", await wait);
    }

    [Fact]
    public async Task Cancellation_Propagates()
    {
        using var l = LoopbackOAuth.Start(0);
        using var cts = new CancellationTokenSource(100);
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => l.WaitForCodeAsync("S", TimeSpan.FromSeconds(10), cts.Token));
    }

    [Fact]
    public void BusyPreferredPort_FallsBackToFreePort()
    {
        using var a = LoopbackOAuth.Start(0);
        using var b = LoopbackOAuth.Start(a.Port);
        Assert.NotEqual(a.Port, b.Port);
    }
}
