using OpenBike.Core.Session;

namespace OpenBike.Core.Tests.Session;

public class AppSettingsTests : IDisposable {
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-set-" + Guid.NewGuid().ToString("N"));
  string P => Path.Combine(_dir, "sub", "settings.json");
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  [Fact] public void RoundTrip() {
    var s = new AppSettings(new Profile(80, 180, 250, 30), 0xAABBCCDDEEFF, "Bike", 0x112233445566, "Watch", true);
    SettingsStore.Save(P, s);
    Assert.Equal(s, SettingsStore.Load(P));
  }

  [Fact] public void MissingFile_GivesDefaults() => Assert.Equal(new AppSettings(), SettingsStore.Load(P));

  [Fact] public void Corrupt_GivesDefaults_AndRenamesToBad() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, "{ not json");
    Assert.Equal(new AppSettings(), SettingsStore.Load(P));
    Assert.False(File.Exists(P));
    Assert.True(File.Exists(P + ".bad"));
  }

  [Fact] public void Corrupt_ReplacesOldBad() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P + ".bad", "old"); File.WriteAllText(P, "xx");
    SettingsStore.Load(P);
    Assert.Equal("xx", File.ReadAllText(P + ".bad"));
  }
}
