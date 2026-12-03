using System.Text;
using OpenBike.Ble.Windows;

namespace OpenBike.Ble.Windows.Tests;

public sealed class DpapiSecretStoreTests : IDisposable
{
    readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-dpapi-" + Guid.NewGuid().ToString("N"));
    string P => Path.Combine(_dir, "secrets.bin");
    public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

    [Fact]
    public void Dpapi_SetGetDelete_RoundTrips()
    {
        var s = new DpapiSecretStore(P);
        Assert.Null(s.Get("k"));
        s.Set("k", "v1");
        Assert.Equal("v1", s.Get("k"));
        s.Set("k", null);
        Assert.Null(s.Get("k"));
        Assert.Null(s.LoadWarning);
    }

    [Fact]
    public void Dpapi_PersistsAcrossInstances_AndIsNotPlaintext()
    {
        new DpapiSecretStore(P).Set("strava.secret", "hunter2-very-secret");
        Assert.Equal("hunter2-very-secret", new DpapiSecretStore(P).Get("strava.secret"));
        var bytes = File.ReadAllBytes(P);
        Assert.DoesNotContain("hunter2", Encoding.Latin1.GetString(bytes));
        Assert.DoesNotContain("hunter2", Encoding.Unicode.GetString(bytes));
    }

    [Fact]
    public void Dpapi_CorruptFile_EmptyStore_RenamedBad_WithWarning()
    {
        Directory.CreateDirectory(_dir);
        File.WriteAllBytes(P, [1, 2, 3, 4, 5]);
        var s = new DpapiSecretStore(P);
        Assert.Null(s.Get("k"));
        Assert.NotNull(s.LoadWarning);
        Assert.True(File.Exists(P + ".bad"));
        Assert.False(File.Exists(P));
        s.Set("k", "v");
        Assert.Equal("v", new DpapiSecretStore(P).Get("k"));
    }

    [Fact]
    public void Dpapi_LockedFile_Throws_LeavesFileIntact_NoBad()
    {
        new DpapiSecretStore(P).Set("k", "v");
        var before = File.ReadAllBytes(P);
        using (new FileStream(P, FileMode.Open, FileAccess.Read, FileShare.None))
            Assert.ThrowsAny<IOException>(() => new DpapiSecretStore(P));
        Assert.Equal(before, File.ReadAllBytes(P));
        Assert.False(File.Exists(P + ".bad"));
        Assert.Equal("v", new DpapiSecretStore(P).Get("k")); // the next launch reads it
    }

    [Fact]
    public void Dpapi_CorruptFile_RenameFails_WarningSaysSo()
    {
        Directory.CreateDirectory(_dir);
        File.WriteAllBytes(P, [1, 2, 3, 4, 5]);
        DpapiSecretStore s;
        using (new FileStream(P, FileMode.Open, FileAccess.Read, FileShare.Read)) s = new DpapiSecretStore(P); // readable, not movable
        Assert.Contains("couldn't be moved aside", s.LoadWarning);
        Assert.DoesNotContain(".bad", s.LoadWarning);
        Assert.False(File.Exists(P + ".bad"));
    }
}
