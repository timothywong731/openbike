using OpenBike.Core.Audio;
using OpenBike.Core.Session;

namespace OpenBike.Core.Tests.Audio;

public class PlaylistTests {
  [Fact] public void Playlist_NoImmediateRepeat_Crossfades() {
    string[] tracks = ["a", "b", "c", "d", "e", "f"];
    var p = new Playlist(tracks, new Random(7));
    var seen = new HashSet<string>(); string? prev = null;
    for (var i = 0; i < 1000; i++) {
      var t = p.Next()!; Assert.NotEqual(prev, t); seen.Add(t); prev = t;
    }
    Assert.Equal(tracks.Length, seen.Count);
  }

  [Fact] public void Playlist_TwoTracks_Alternate() {
    var p = new Playlist(["a", "b"], new Random(1)); string? prev = null;
    for (var i = 0; i < 100; i++) { var t = p.Next(); Assert.NotEqual(prev, t); prev = t; }
  }

  [Fact] public void Playlist_SingleTrack_Repeats() {
    var p = new Playlist(["only"], new Random(1));
    Assert.All(Enumerable.Range(0, 5), _ => Assert.Equal("only", p.Next()));
  }

  [Fact] public void Playlist_Empty_ReturnsNull() => Assert.Null(new Playlist([], new Random(1)).Next());

  [Fact] public void MissingFiles_Silent() {
    Assert.Null(AudioFiles.ResolveSfx("nope", _ => false));
    Assert.Equal("res://assets/sfx/x.mp3", AudioFiles.ResolveSfx("x", p => p.EndsWith(".mp3")));
    Assert.Equal("res://assets/sfx/x.wav", AudioFiles.ResolveSfx("x", _ => true)); // wav is tried first
    Assert.True(AudioFiles.IsLoop("bike_loop")); Assert.False(AudioFiles.IsLoop("ding"));
  }

  [Theory] [InlineData(0, false)] [InlineData(1, false)] [InlineData(3, false)] [InlineData(3.1, true)] [InlineData(180, true)] [InlineData(double.NaN, false)]
  public void BadTracks_AreNotPlayable(double len, bool ok) => Assert.Equal(ok, AudioFiles.IsPlayableTrack(len, 3));

  [Fact] public void MusicTracks_FilterAndStripImportSuffix() {
    var found = AudioFiles.MusicTracks(["Spring Into Motion (1).mp3", "Get Moving.mp3.import", "a.OGG", "readme.txt", "x.wav", "Get Moving.mp3"]);
    Assert.Equal(3, found.Count); Assert.DoesNotContain("readme.txt", found); Assert.Contains("Get Moving.mp3", found);
  }

  [Fact] public void Settings_AudioDefaults_AndOldFilesLoad() {
    var d = new AppSettings();
    Assert.True(d.MusicOn); Assert.Equal(0.6, d.MusicVolume); Assert.Equal(0.8, d.EffectsVolume); Assert.Equal(0.6, d.AmbienceVolume); Assert.Equal("High", d.WorldDetail);
    var f = Path.Combine(Path.GetTempPath(), "ob-aud-" + Guid.NewGuid().ToString("N") + ".json");
    try {
      File.WriteAllText(f, "{\"Profile\":{},\"HrAddress\":1}");
      var s = SettingsStore.Load(f, out var reset);
      Assert.False(reset); Assert.True(s.MusicOn); Assert.Equal(0.6, s.MusicVolume); Assert.Equal("High", s.WorldDetail);
      SettingsStore.Save(f, s with { MusicOn = false, EffectsVolume = 0.1, WorldDetail = "Low" });
      var r = SettingsStore.Load(f); Assert.False(r.MusicOn); Assert.Equal(0.1, r.EffectsVolume); Assert.Equal("Low", r.WorldDetail);
    } finally { File.Delete(f); }
  }
}
