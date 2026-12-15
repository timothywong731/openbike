using OpenBike.Core.Camera;
using OpenBike.Core.Devices;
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

  [Fact] public void HrLinkPreset_DefaultsToPowerOptimized_WhenAbsent_AndRoundTrips() {
    Assert.Equal(LinkPresets.HrDefault, LinkPresets.Parse(new AppSettings().HrLinkPreset, LinkPreset.None)); // the default string is the HR default
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, "{\"Profile\":{},\"HrAddress\":1}"); // a settings.json written before the field existed
    Assert.Equal("PowerOptimized", SettingsStore.Load(P).HrLinkPreset);
    SettingsStore.Save(P, new AppSettings() with { HrLinkPreset = "None" });
    Assert.Equal("None", SettingsStore.Load(P).HrLinkPreset);
  }

  [Theory]
  [InlineData("Balanced", LinkPreset.Balanced)] [InlineData(" poweroptimized ", LinkPreset.PowerOptimized)] [InlineData("THROUGHPUTOPTIMIZED", LinkPreset.ThroughputOptimized)]
  [InlineData("None", LinkPreset.None)] [InlineData("none", LinkPreset.None)]                         // explicit None: no request
  [InlineData(null, LinkPreset.PowerOptimized)] [InlineData("", LinkPreset.PowerOptimized)] [InlineData("  ", LinkPreset.PowerOptimized)] // missing: default
  [InlineData("bogus", LinkPreset.PowerOptimized)] [InlineData("2", LinkPreset.PowerOptimized)] [InlineData("+1", LinkPreset.PowerOptimized)] // unknown: default (warned)
  public void LinkPreset_Parse_HrRules(string? s, LinkPreset expected) => Assert.Equal(expected, LinkPresets.Parse(s, LinkPresets.HrDefault));

  [Fact] public void MissingFile_GivesDefaults() => Assert.Equal(new AppSettings(), SettingsStore.Load(P));

  [Fact] public void Corrupt_GivesDefaults_AndRenamesToBad() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, "{ not json");
    Assert.Equal(new AppSettings(), SettingsStore.Load(P));
    Assert.False(File.Exists(P));
    Assert.True(File.Exists(P + ".bad"));
  }

  [Fact] public void InvalidValues_GiveDefaults_AndReset() {
    SettingsStore.Save(P, new AppSettings(new Profile(WeightKg: -5), null, null, null, null, false));
    Assert.Equal(new AppSettings(), SettingsStore.Load(P, out var reset));
    Assert.True(reset); Assert.True(File.Exists(P + ".bad"));
  }

  [Fact] public void NullProfile_GivesDefaults() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, "{\"Profile\":null}");
    Assert.Equal(new AppSettings(), SettingsStore.Load(P, out var reset)); Assert.True(reset);
  }

  [Fact] public void UnreadableFile_GivesDefaults_AndReset() {
    SettingsStore.Save(P, new AppSettings());
    using var lk = new FileStream(P, FileMode.Open, FileAccess.Read, FileShare.None); // locked: ReadAllText throws IOException
    Assert.Equal(new AppSettings(), SettingsStore.Load(P, out var reset));
    Assert.True(reset);
  }

  [Fact] public void Valid_NotReset() { SettingsStore.Save(P, new AppSettings()); SettingsStore.Load(P, out var reset); Assert.False(reset); }

  [Fact] public void Corrupt_ReplacesOldBad() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P + ".bad", "old"); File.WriteAllText(P, "xx");
    SettingsStore.Load(P);
    Assert.Equal("xx", File.ReadAllText(P + ".bad"));
  }

  [Fact] public void Settings_GhostReplay_ParsesWithFallback() {
    Assert.Equal("PersonalBest", new AppSettings().GhostReplay);
    Assert.Equal(OpenBike.Core.Ghosts.GhostReplay.PersonalBest, OpenBike.Core.Ghosts.GhostReplays.Parse(new AppSettings().GhostReplay));
    Assert.Equal(OpenBike.Core.Ghosts.GhostReplay.Both, OpenBike.Core.Ghosts.GhostReplays.Parse(" both "));
    Assert.Equal(OpenBike.Core.Ghosts.GhostReplay.Off, OpenBike.Core.Ghosts.GhostReplays.Parse("bogus", OpenBike.Core.Ghosts.GhostReplay.Off));
    Assert.Equal(OpenBike.Core.Ghosts.GhostReplay.PersonalBest, OpenBike.Core.Ghosts.GhostReplays.Parse(null));
    SettingsStore.Save(P, new AppSettings() with { GhostReplay = "Off" });
    Assert.Equal("Off", SettingsStore.Load(P).GhostReplay);
    File.WriteAllText(P, System.Text.Json.JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // old file, no field
    Assert.Equal("PersonalBest", SettingsStore.Load(P, out var reset).GhostReplay); Assert.False(reset);
  }

  [Fact] public void RouteId_NullForOldFiles_AndRoundTrips() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, System.Text.Json.JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // written before M5b
    var s = SettingsStore.Load(P, out var reset);
    Assert.False(reset); Assert.Null(s.RouteId); // null: the default route (RouteList.Pick)
    SettingsStore.Save(P, s with { RouteId = "hyde-park-loop" });
    Assert.Equal("hyde-park-loop", SettingsStore.Load(P).RouteId);
  }

  [Fact] public void AppSettings_RoundTripsRoamFromId() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, System.Text.Json.JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // written before roam
    Assert.Null(SettingsStore.Load(P).RoamFromId); // null: the first destination by name
    SettingsStore.Save(P, new AppSettings() with { RoamFromId = "trafalgar-square" });
    Assert.Equal("trafalgar-square", SettingsStore.Load(P).RoamFromId);
  }

  [Fact] public void SyncFlags_DefaultForOldFiles_AndRoundTrip() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, System.Text.Json.JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // written before M4
    var s = SettingsStore.Load(P, out var reset);
    Assert.False(reset); Assert.True(s.AutoUpload); Assert.False(s.StravaEnabled); Assert.False(s.IntervalsEnabled);
    SettingsStore.Save(P, s with { AutoUpload = false, StravaEnabled = true, IntervalsEnabled = true });
    var r = SettingsStore.Load(P);
    Assert.False(r.AutoUpload); Assert.True(r.StravaEnabled); Assert.True(r.IntervalsEnabled);
  }
  [Fact] public void RideWith_DefaultsForOldFiles_AndRoundTrips() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, System.Text.Json.JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // written before M6
    var s = SettingsStore.Load(P, out var reset);
    Assert.False(reset); Assert.Equal("Off", s.BotMode); Assert.Equal(2.5, s.GroupLevelWkg); Assert.Equal(100, s.DraftFeelPct);
    SettingsStore.Save(P, s with { BotMode = "Group", GroupLevelWkg = 3.5, DraftFeelPct = 40 });
    var r = SettingsStore.Load(P);
    Assert.Equal("Group", r.BotMode); Assert.Equal(3.5, r.GroupLevelWkg); Assert.Equal(40, r.DraftFeelPct);
  }
  [Fact] public void CameraView_DefaultsToChase_AndRoundTrips() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, System.Text.Json.JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // written before the setting
    var s = SettingsStore.Load(P, out var reset);
    Assert.False(reset); Assert.Equal("Chase", s.CameraView);
    SettingsStore.Save(P, s with { CameraView = "FirstPerson" });
    Assert.Equal("FirstPerson", SettingsStore.Load(P).CameraView);
  }
  [Fact] public void MenuFlyover_DefaultsOn_AndRoundTrips() {
    Directory.CreateDirectory(Path.GetDirectoryName(P)!);
    File.WriteAllText(P, System.Text.Json.JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // written before the setting
    var s = SettingsStore.Load(P, out var reset);
    Assert.False(reset); Assert.True(s.MenuFlyover); Assert.True(new AppSettings().MenuFlyover);
    SettingsStore.Save(P, s with { MenuFlyover = false });
    Assert.False(SettingsStore.Load(P).MenuFlyover);
  }
  [Fact] public void CameraViews_Parse_UnknownIsChase() {
    Assert.Equal(CameraView.FirstPerson, CameraViews.Parse("FirstPerson"));
    Assert.Equal(CameraView.FirstPerson, CameraViews.Parse(" firstperson "));
    Assert.Equal(CameraView.Chase, CameraViews.Parse("Chase"));
    foreach (var bad in new[] { null, "", "Drone" }) Assert.Equal(CameraView.Chase, CameraViews.Parse(bad));
    Assert.Equal(CameraView.FirstPerson, CameraViews.Toggle(CameraView.Chase));
    Assert.Equal(CameraView.Chase, CameraViews.Toggle(CameraView.FirstPerson));
  }
}
