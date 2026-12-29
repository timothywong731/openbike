using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace OpenBike.Core.Updates;

/// <summary>Only the version and size of a signed, newer stable release may reach the prompt.</summary>
public sealed class ReleaseUpdate
{
    const string Releases = "https://github.com/timothywong731/openbike/releases/";
    public const string Feed = Releases + "latest/download/OpenBike-update.json";
    sealed record Manifest(string Version, long Size, string Sha256, string Signature);

    public Version Version { get; }
    public long Size { get; }
    readonly byte[] _hash;

    ReleaseUpdate(Version version, long size, byte[] hash) => (Version, Size, _hash) = (version, size, hash);

    public static ReleaseUpdate? Read(string json, Version current)
    {
        using var reader = new StreamReader(typeof(ReleaseUpdate).Assembly.GetManifestResourceStream("OpenBike.UpdateKey")!);
        using var key = RSA.Create();
        key.ImportParameters(new RSAParameters { Modulus = Convert.FromBase64String(reader.ReadToEnd()), Exponent = [1, 0, 1] });
        return Verify(json, current, key);
    }

    internal static ReleaseUpdate? Verify(string json, Version current, RSA key)
    {
        var m = JsonSerializer.Deserialize<Manifest>(json);
        if (m is null || !Version.TryParse(m.Version, out var v) || v.Build < 0 || v.Revision >= 0 ||
            v.ToString() != m.Version || v <= current || m.Size is <= 0 or > 2_000_000_000 ||
            m.Sha256?.Length != 64 || string.IsNullOrEmpty(m.Signature)) return null;

        var message = string.Create(CultureInfo.InvariantCulture, $"OpenBike {v} {m.Size} {m.Sha256}");
        if (!key.VerifyData(Encoding.ASCII.GetBytes(message), Convert.FromBase64String(m.Signature),
            HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1)) return null;
        return new(v, m.Size, Convert.FromHexString(m.Sha256));
    }

    public async Task<string> Download(HttpClient http, string folder, IProgress<int> progress, CancellationToken cancel)
    {
        var name = $"OpenBike-{Version}.msi";
        using var response = await http.GetAsync($"{Releases}download/v{Version}/{name}",
            HttpCompletionOption.ResponseHeadersRead, cancel).ConfigureAwait(false);
        response.EnsureSuccessStatusCode();
        await using var input = await response.Content.ReadAsStreamAsync(cancel).ConfigureAwait(false);
        Directory.CreateDirectory(folder);
        var part = Path.Combine(folder, Path.GetRandomFileName());
        var target = Path.Combine(folder, name);
        try
        {
            await using (var output = new FileStream(part, FileMode.CreateNew, FileAccess.Write, FileShare.None, 65536, true))
            {
                using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
                byte[] buffer = new byte[131072];
                int last = -1;
                int n;
                while ((n = await input.ReadAsync(buffer, cancel).ConfigureAwait(false)) > 0)
                {
                    if (output.Position + n > Size) throw new InvalidDataException("Oversized installer");
                    hash.AppendData(buffer, 0, n);
                    await output.WriteAsync(buffer.AsMemory(0, n), cancel).ConfigureAwait(false);
                    int percent = (int)(100 * output.Position / Size);
                    if (percent != last) progress.Report(last = percent);
                }
                if (output.Position != Size || !CryptographicOperations.FixedTimeEquals(hash.GetHashAndReset(), _hash))
                    throw new InvalidDataException("Incomplete or invalid installer");
            }
            cancel.ThrowIfCancellationRequested();
            File.Move(part, target, true);
            return target;
        }
        finally { File.Delete(part); }
    }
}
