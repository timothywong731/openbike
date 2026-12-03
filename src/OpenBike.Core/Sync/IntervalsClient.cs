using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;

namespace OpenBike.Core.Sync;

/// <summary>intervals.icu upload client (personal API key, HTTP Basic). Never throws for HTTP or network problems.</summary>
public sealed class IntervalsClient : IUploader
{
    readonly HttpClient _http;
    readonly Uri _base;
    readonly AuthenticationHeaderValue _auth;

    public IntervalsClient(HttpClient http, string apiKey, Uri? baseUri = null)
    {
        _http = http;
        _base = baseUri ?? new Uri("https://intervals.icu/");
        _auth = new("Basic", Convert.ToBase64String(Encoding.UTF8.GetBytes("API_KEY:" + apiKey)));
    }

    public Task<UploadResult> UploadAsync(UploadEntry e, CancellationToken ct) =>
        UploadAsync(e.FitPath, e.Title, e.Description, ct);

    public async Task<UploadResult> UploadAsync(string fitPath, string name, string? description, CancellationToken ct)
    {
        if (!File.Exists(fitPath)) return new(UploadOutcome.Failed, null, "Ride file not found", null);
        var query = "?name=" + Uri.EscapeDataString(name);
        if (!string.IsNullOrEmpty(description)) query += "&description=" + Uri.EscapeDataString(description);
        try
        {
            using var form = new MultipartFormDataContent();
            await using var fs = File.OpenRead(fitPath);
            form.Add(new StreamContent(fs), "file", Path.GetFileNameWithoutExtension(fitPath) + ".fit");
            using var req = new HttpRequestMessage(HttpMethod.Post, new Uri(_base, "api/v1/athlete/0/activities" + query)) { Content = form };
            req.Headers.Authorization = _auth;
            using var resp = await _http.SendAsync(req, ct);
            var body = await resp.Content.ReadAsStringAsync(ct);
            var code = (int)resp.StatusCode;
            if (code is 200 or 201) return new(UploadOutcome.Done, FirstId(body), null, null);
            if (code == 429)
            {
                var ra = resp.Headers.RetryAfter;
                var wait = ra?.Delta ?? (ra?.Date is { } d ? d - DateTimeOffset.UtcNow : null);
                return new(UploadOutcome.Retry, null, "Rate limited", wait);
            }
            if (code is 401 or 403) return new(UploadOutcome.NeedsAuth, null, "Check your intervals.icu API key", null);
            if (code >= 500) return new(UploadOutcome.Retry, null, $"intervals.icu error {code}", null);
            return new(UploadOutcome.Failed, null, body.Length > 200 ? body[..200] : body, null);
        }
        catch (OperationCanceledException) when (ct.IsCancellationRequested) { throw; }
        // HttpClient timeout surfaces as TaskCanceledException without ct being cancelled.
        catch (Exception ex) when (ex is HttpRequestException or IOException or OperationCanceledException)
        {
            return new(UploadOutcome.Retry, null, ex.Message, null);
        }
    }

    public async Task<bool> TestKeyAsync(CancellationToken ct)
    {
        try
        {
            using var req = new HttpRequestMessage(HttpMethod.Get, new Uri(_base, "api/v1/athlete/0"));
            req.Headers.Authorization = _auth;
            using var resp = await _http.SendAsync(req, ct);
            return resp.StatusCode == HttpStatusCode.OK;
        }
        catch (OperationCanceledException) when (ct.IsCancellationRequested) { throw; }
        catch (Exception ex) when (ex is HttpRequestException or IOException or OperationCanceledException) { return false; }
    }

    static string? FirstId(string body)
    {
        try
        {
            using var doc = JsonDocument.Parse(body);
            if (doc.RootElement is { ValueKind: JsonValueKind.Array } a && a.GetArrayLength() > 0
                && a[0].ValueKind == JsonValueKind.Object && a[0].TryGetProperty("id", out var id))
                return id.ValueKind == JsonValueKind.String ? id.GetString() : id.ToString();
        }
        catch (JsonException) { }
        return null;
    }
}
