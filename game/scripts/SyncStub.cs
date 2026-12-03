using System.Collections.Concurrent;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using Godot;

namespace OpenBike;

/// <summary>Dev only (Main's --e2e-sync): a loopback stand-in for Strava (oauth/token, uploads, upload status, activity PUT) and
/// intervals.icu (activities upload, athlete key test) on the --sync-base port. Records every request with its multipart fields.
/// <see cref="Status"/> (e.g. 503: down, 401: key rejected) answers every request with it; <see cref="TokenStatus"/> sets the token exchange's.</summary>
sealed class SyncStub : IDisposable {
  public sealed record Req(string Method, string Path, string Query, string? Auth, string Body, IReadOnlyDictionary<string, string> Fields);
  readonly HttpListener _l = new();
  readonly ConcurrentQueue<Req> _log = new();
  public volatile int Status; // 0: answer normally
  public volatile int TokenStatus = 200;
  long _upload = 1000, _activity = 5000;

  public SyncStub(Uri baseUri) {
    _l.Prefixes.Add(baseUri.GetLeftPart(UriPartial.Authority) + "/");
    _l.Start();
    _ = Task.Run(Loop);
  }

  public IReadOnlyList<Req> Requests => _log.ToArray();

  async Task Loop() {
    while (_l.IsListening) {
      HttpListenerContext c;
      try { c = await _l.GetContextAsync(); } catch (Exception) { return; } // closed
      try { Handle(c); } catch (Exception e) { GD.PushWarning($"[stub] {e.Message}"); try { c.Response.Abort(); } catch (Exception) { } }
    }
  }

  void Handle(HttpListenerContext c) {
    var rq = c.Request; var path = rq.Url!.AbsolutePath;
    var body = new StreamReader(rq.InputStream, Encoding.UTF8).ReadToEnd();
    _log.Enqueue(new Req(rq.HttpMethod, path, rq.Url.Query, rq.Headers["Authorization"], body, Multipart(rq.ContentType, body)));
    var exp = DateTimeOffset.UtcNow.AddHours(6).ToUnixTimeSeconds();
    var (code, json) = Status != 0 ? (Status, "{}") : (rq.HttpMethod, path) switch {
      ("POST", "/oauth/token") => TokenStatus == 200
        ? (200, $$$"""{"access_token":"stub-access","refresh_token":"stub-refresh","expires_at":{{{exp}}},"athlete":{"firstname":"Sam","lastname":"Rider"}}""")
        : (TokenStatus, """{"message":"Bad Request","errors":[{"resource":"Application","field":"client_id","code":"invalid"}]}"""),
      ("POST", "/api/v3/uploads") => (201, $$"""{"id":{{Interlocked.Increment(ref _upload)}},"status":"Your activity is still being processed.","error":null,"activity_id":null}"""),
      ("GET", var p) when p.StartsWith("/api/v3/uploads/") =>
        (200, $$"""{"id":{{p[16..]}},"status":"Your activity is ready.","error":null,"activity_id":{{Interlocked.Increment(ref _activity)}}}"""),
      ("PUT", var p) when p.StartsWith("/api/v3/activities/") => (200, $$"""{"id":{{p[19..]}}}"""),
      ("POST", "/api/v1/athlete/0/activities") => (201, $$"""[{"icu_athlete_id":"i0","id":"i{{Interlocked.Increment(ref _activity)}}"}]"""),
      ("GET", "/api/v1/athlete/0") => (200, """{"id":"i0","name":"Sam Rider"}"""),
      _ => (404, "{}"),
    };
    var bytes = Encoding.UTF8.GetBytes(json);
    c.Response.StatusCode = code; c.Response.ContentType = "application/json"; c.Response.ContentLength64 = bytes.Length;
    c.Response.OutputStream.Write(bytes); c.Response.Close();
  }

  /// <summary>multipart/form-data parts as name → value (a file part's value is its bytes as text); empty for any other body.</summary>
  static Dictionary<string, string> Multipart(string? contentType, string body) {
    var d = new Dictionary<string, string>();
    if (Regex.Match(contentType ?? "", "boundary=\"?([^\";]+)\"?") is not { Success: true } b) return d;
    foreach (var part in body.Split("--" + b.Groups[1].Value)) {
      var i = part.IndexOf("\r\n\r\n", StringComparison.Ordinal);
      if (i < 0 || Regex.Match(part[..i], "\\bname=\"?([^\";\r\n]+)\"?") is not { Success: true } n) continue;
      d[n.Groups[1].Value] = part[(i + 4)..].TrimEnd('\r', '\n');
    }
    return d;
  }

  public void Dispose() => _l.Close();
}
