using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using OpenBike.Core.Updates;
using Xunit;

namespace OpenBike.Core.Tests;

public class ReleaseUpdateTests
{
    static readonly Version Installed = new(1, 8, 6, 0);
    static readonly byte[] FileBytes = "a test installer"u8.ToArray();

    static string Manifest(RSA key, string version)
    {
        var hash = Convert.ToHexStringLower(SHA256.HashData(FileBytes));
        var signature = key.SignData(Encoding.ASCII.GetBytes($"OpenBike {version} {FileBytes.Length} {hash}"),
            HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
        return JsonSerializer.Serialize(new { Version = version, Size = FileBytes.Length, Sha256 = hash, Signature = signature });
    }

    [Fact]
    public void PromptsOnlyForAuthenticNewerStableVersions()
    {
        using var key = RSA.Create(2048);
        foreach (string v in new[] { "1.8.6", "1.8.4", "1.8.7-beta", "1.8.7.1", "2.0", "2.0.0/other" })
            Assert.Null(ReleaseUpdate.Verify(Manifest(key, v), Installed, key));
        var valid = Manifest(key, "1.10.0");
        Assert.Equal(new Version(1, 10, 0), ReleaseUpdate.Verify(valid, Installed, key)!.Version);
        Assert.Null(ReleaseUpdate.Verify(valid.Replace("1.10.0", "1.11.0"), Installed, key));
        Assert.Null(ReleaseUpdate.Read(valid, Installed));
        Assert.Null(ReleaseUpdate.Read("{}", Installed));
    }

    sealed class Response(HttpResponseMessage response) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            Assert.Equal("https://github.com/timothywong731/openbike/releases/download/v1.9.0/OpenBike-1.9.0.msi", request.RequestUri!.AbsoluteUri);
            cancellationToken.ThrowIfCancellationRequested();
            return Task.FromResult(response);
        }
    }

    [Fact]
    public async Task OnlyCompleteVerifiedInstallerReachesDiskAtTheLaunchPath()
    {
        using var key = RSA.Create(2048);
        var update = ReleaseUpdate.Verify(Manifest(key, "1.9.0"), Installed, key)!;
        var folder = Directory.CreateTempSubdirectory();
        var progress = new Progress<int>();
        try
        {
            foreach (byte[] body in new[] { FileBytes[1..], new byte[FileBytes.Length], new byte[FileBytes.Length + 1] })
            {
                using var invalid = new HttpResponseMessage(HttpStatusCode.OK) { Content = new ByteArrayContent(body) };
                using var bad = new HttpClient(new Response(invalid));
                await Assert.ThrowsAsync<InvalidDataException>(() => update.Download(bad, folder.FullName, progress, default));
                Assert.Empty(folder.GetFiles());
            }
            using var valid = new HttpResponseMessage(HttpStatusCode.OK) { Content = new ByteArrayContent(FileBytes) };
            using var http = new HttpClient(new Response(valid));
            await Assert.ThrowsAnyAsync<OperationCanceledException>(() => update.Download(http, folder.FullName, progress, new(true)));
            Assert.Empty(folder.GetFiles());
            var path = await update.Download(http, folder.FullName, progress, default);
            Assert.Equal("OpenBike-1.9.0.msi", Path.GetFileName(path));
            Assert.Equal(FileBytes, await File.ReadAllBytesAsync(path));
        }
        finally { folder.Delete(true); }
    }
}
