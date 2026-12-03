using System.Net;
using System.Net.Sockets;
using System.Text;

namespace OpenBike.Core.Sync;

public sealed class OAuthDeniedException : Exception
{
    public OAuthDeniedException() : base("Strava connection cancelled") { }
}

/// <summary>One-shot loopback listener that receives the OAuth redirect on http://127.0.0.1:port/callback.</summary>
public sealed class LoopbackOAuth : IDisposable
{
    readonly HttpListener _l;
    public int Port { get; }

    LoopbackOAuth(HttpListener l, int port) { _l = l; Port = port; }

    /// <summary>The preferred port first (a stable redirect), else any free port; 0 means "any free port".</summary>
    public static LoopbackOAuth Start(int preferredPort = 48711)
    {
        if (preferredPort > 0 && TryListen(preferredPort) is { } l) return new(l, preferredPort);
        for (var i = 0; i < 5; i++)
        {
            var p = FreePort();
            if (TryListen(p) is { } l2) return new(l2, p);
        }
        throw new IOException("Couldn't open a local port for Strava sign-in");
    }

    static HttpListener? TryListen(int port)
    {
        var l = new HttpListener();
        l.Prefixes.Add($"http://127.0.0.1:{port}/");
        try { l.Start(); return l; }
        catch (HttpListenerException) { l.Close(); return null; }
    }

    static int FreePort()
    {
        var t = new TcpListener(IPAddress.Loopback, 0);
        t.Start();
        try { return ((IPEndPoint)t.LocalEndpoint).Port; } finally { t.Stop(); }
    }

    public async Task<string> WaitForCodeAsync(string expectedState, TimeSpan timeout, CancellationToken ct)
    {
        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ct);
        cts.CancelAfter(timeout);
        try
        {
            while (true)
            {
                var next = _l.GetContextAsync();
                // ponytail: HttpListener has no cancellable accept; Dispose closes it and abandons this task
                await Task.WhenAny(next, Task.Delay(Timeout.Infinite, cts.Token));
                cts.Token.ThrowIfCancellationRequested();
                var ctx = await next;
                var q = ctx.Request.QueryString;
                if (ctx.Request.Url?.AbsolutePath != "/callback" || q["state"] != expectedState || (q["code"] is null && q["error"] is null))
                {
                    await Reply(ctx, 404, "Not found");
                    continue;
                }
                if (q["error"] is not null || string.IsNullOrEmpty(q["code"]))
                {
                    await Reply(ctx, 200, "Strava connection cancelled.");
                    throw new OAuthDeniedException();
                }
                await Reply(ctx, 200, "OpenBike is connected to Strava — you can close this tab.");
                return q["code"]!;
            }
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            throw new TimeoutException("Timed out waiting for Strava sign-in");
        }
    }

    static async Task Reply(HttpListenerContext ctx, int status, string text)
    {
        var bytes = Encoding.UTF8.GetBytes($"<!doctype html><meta charset=utf-8><title>OpenBike</title><body style=\"font-family:sans-serif;text-align:center;margin-top:20vh\"><p>{text}</p>");
        try // a browser that already closed must not lose the code
        {
            ctx.Response.StatusCode = status;
            ctx.Response.ContentType = "text/html; charset=utf-8";
            ctx.Response.ContentLength64 = bytes.Length;
            await ctx.Response.OutputStream.WriteAsync(bytes);
            ctx.Response.Close();
        }
        catch (Exception e) when (e is HttpListenerException or IOException or ObjectDisposedException) { }
    }

    public void Dispose() => _l.Close();
}
