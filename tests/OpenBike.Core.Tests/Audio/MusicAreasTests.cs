using OpenBike.Core.Audio;

namespace OpenBike.Core.Tests.Audio;

public class MusicAreasTests {
  static string Shipped() {
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d != null && !File.Exists(Path.Combine(d.FullName, "game", "assets", "music", "areas.json"))) d = d.Parent;
    return File.ReadAllText(Path.Combine((d ?? throw new DirectoryNotFoundException("game/assets/music/areas.json")).FullName, "game", "assets", "music", "areas.json"));
  }

  const string Two = """
    { "areas": [
      { "id": "inner", "name": "Inner", "polygon": [[10,10],[20,10],[20,20],[10,20]] },
      { "id": "outer", "name": "Outer", "polygon": [[0,0],[100,0],[100,100],[0,100]] },
      { "id": "bad", "name": "Too few points", "polygon": [[0,0],[1,1]] }
    ] }
    """;

  [Fact] public void Lookup_FirstAreaWins_OutsideIsNull() {
    var a = MusicAreas.Parse(Two);
    Assert.Equal(2, a.Areas.Count); // the two-point polygon is dropped
    Assert.Equal("inner", a.At(15, 15));
    Assert.Equal("outer", a.At(50, 50));
    Assert.Null(a.At(150, 50));
    Assert.Null(a.At(-1, -1));
  }

  [Theory] [InlineData(null)] [InlineData("")] [InlineData("{not json")] [InlineData("{\"areas\": null}")]
  public void Lookup_MissingOrDamagedFile_HasNoAreas(string? json) => Assert.Null(MusicAreas.Parse(json).At(530000, 180400));

  [Theory]
  [InlineData(530000, 180400, "westminster")]       // Trafalgar Square
  [InlineData(530270, 179640, "westminster")]       // Parliament Square, the clock tower
  [InlineData(529030, 179650, "westminster")]       // Buckingham Palace
  [InlineData(529520, 180700, "west-end")]          // Piccadilly Circus
  [InlineData(530370, 180880, "west-end")]          // Covent Garden
  [InlineData(532700, 181100, "city")]              // Bank
  [InlineData(532100, 181100, "city")]              // St Paul's
  [InlineData(533700, 180250, "tower-bridge")]      // Tower Bridge
  [InlineData(532600, 180000, "tower-bridge")]      // Borough
  [InlineData(537600, 180300, "canary-wharf")]      // Canada Square
  [InlineData(536500, 180850, "canary-wharf")]      // Limehouse, Narrow Street
  [InlineData(529000, 181200, "oxford-regent")]     // Oxford Circus
  [InlineData(528000, 182800, "regents-park")]
  [InlineData(527000, 180300, "hyde-park")]         // the Serpentine
  [InlineData(526600, 179550, "south-ken")]         // the Albert Hall
  [InlineData(527500, 177400, "chelsea-battersea")] // Albert Bridge
  [InlineData(522500, 178600, "chiswick-hammersmith")] // King Street
  [InlineData(517800, 180800, "ealing-acton")]      // Ealing Broadway
  [InlineData(518000, 175000, "kew-richmond")]      // Richmond
  [InlineData(518500, 176800, "kew-richmond")]      // Kew Gardens
  [InlineData(540000, 185000, null)]                // Stratford: no area
  public void ShippedAreas_PlaceLandmarks(double e, double n, string? area) => Assert.Equal(area, MusicAreas.Parse(Shipped()).At(e, n));

  [Fact] public void ShippedAreas_ThirteenWithUniqueIds() {
    var ids = MusicAreas.Parse(Shipped()).Areas.Select(a => a.Id).ToList();
    Assert.Equal(13, ids.Count); Assert.Equal(ids.Count, ids.Distinct().Count());
  }

  [Fact] public void Tracker_FirstPositionSetsTheAreaAtOnce() {
    var t = new MusicAreaTracker();
    Assert.True(t.Update("city", 0, 0)); Assert.Equal("city", t.Current);
    var u = new MusicAreaTracker();
    Assert.False(u.Update(null, 0, 0)); Assert.Null(u.Current); // starting outside every area: the general music, no change
  }

  [Fact] public void Tracker_SwitchesAfter150m() {
    var t = new MusicAreaTracker(); t.Update("a", 0, 0);
    for (var i = 0; i < 14; i++) Assert.False(t.Update("b", 10, 0.5)); // 140 m, 7 s
    Assert.Equal("a", t.Current);
    Assert.True(t.Update("b", 10, 0.5)); Assert.Equal("b", t.Current); // 150 m
  }

  [Fact] public void Tracker_SwitchesAfter15sWhenSlowOrStopped() {
    var t = new MusicAreaTracker(); t.Update("a", 0, 0);
    for (var i = 0; i < 14; i++) Assert.False(t.Update("b", 0, 1)); // stopped at lights over the border
    Assert.True(t.Update("b", 0, 1)); Assert.Equal("b", t.Current);
  }

  [Fact] public void Tracker_SkimmingABorder_NeverFlips() {
    var t = new MusicAreaTracker(); t.Update("a", 0, 0);
    for (var i = 0; i < 200; i++) Assert.False(t.Update(i % 10 < 8 ? "b" : "a", 12, 1)); // 96 m and 8 s over the line, then back
    Assert.Equal("a", t.Current);
  }

  [Fact] public void Tracker_LeavingEveryArea_FallsBackWithTheSameHysteresis() {
    var t = new MusicAreaTracker(); t.Update("a", 0, 0);
    Assert.False(t.Update(null, 100, 1));
    Assert.True(t.Update(null, 60, 1)); Assert.Null(t.Current);
    Assert.False(t.Update(null, 1000, 100)); // staying out changes nothing
  }

  [Fact] public void Tracker_CandidateRestartsWhenItChanges() {
    var t = new MusicAreaTracker(); t.Update("a", 0, 0);
    Assert.False(t.Update("b", 140, 1));
    Assert.False(t.Update("c", 140, 1)); // b's 140 m don't count towards c
    Assert.True(t.Update("c", 10, 1)); Assert.Equal("c", t.Current);
  }

  [Fact] public void Tracker_Reset_NextRideStartsFresh() {
    var t = new MusicAreaTracker(); t.Update("a", 0, 0); t.Reset();
    Assert.Null(t.Current);
    Assert.True(t.Update("b", 0, 0)); Assert.Equal("b", t.Current);
  }

  [Fact] public void Bags_PerArea_FallBackToGeneral() {
    var p = new AreaPlaylists(["g1", "g2"], new Dictionary<string, List<string>> { ["west"] = ["west/w1.ogg", "west/w2.ogg", "west/w3.ogg"], ["empty"] = [] }, new Random(3));
    Assert.Equal(5, p.Count);
    Assert.Equal(["west"], p.AreasWithMusic);
    Assert.Equal("west", p.BagFor("west"));
    Assert.Null(p.BagFor("empty")); Assert.Null(p.BagFor("unknown")); Assert.Null(p.BagFor(null));
    var west = Enumerable.Range(0, 3).Select(_ => p.Next("west")).ToHashSet();
    Assert.Equal(["west/w1.ogg", "west/w2.ogg", "west/w3.ogg"], west.Order()); // one pass of the area's bag plays each of its tracks once
    Assert.All(Enumerable.Range(0, 10), _ => Assert.StartsWith("g", p.Next("empty")));
    Assert.All(Enumerable.Range(0, 10), _ => Assert.StartsWith("g", p.Next(null)));
  }

  [Fact] public void Bags_AreIndependent_AreaVisitKeepsTheGeneralBag() {
    var p = new AreaPlaylists(["g1", "g2", "g3"], new Dictionary<string, List<string>> { ["a"] = ["a/1", "a/2"] }, new Random(5));
    var first = p.Next(null); p.Next("a"); p.Next("a"); p.Next("a");
    var rest = new[] { p.Next(null), p.Next(null) };
    Assert.Equal(["g1", "g2", "g3"], rest.Append(first).Order()); // the general pass carried on where it left off
  }

  [Theory] [InlineData(0f)] [InlineData(0.25f)] [InlineData(0.5f)] [InlineData(0.8f)] [InlineData(1f)]
  public void Crossfade_EqualPower_KeepsThePower(float t) {
    var (o, n) = AudioLevels.Crossfade(t, true);
    Assert.Equal(1, o * o + n * n, 4);
    var (lo, ln) = AudioLevels.Crossfade(t, false);
    Assert.Equal(1, lo + ln, 4); // the track-to-track fade stays linear
  }

  [Fact] public void Crossfade_EndsAndClamps() {
    Assert.Equal((1f, 0f), AudioLevels.Crossfade(-1, true));
    var (o, n) = AudioLevels.Crossfade(2, true); Assert.Equal(0, o, 5); Assert.Equal(1, n, 5);
  }

  [Fact] public void MusicTracks_AreaFolder_ExportedNames() {
    var found = AudioFiles.MusicTracks(["Changing of the Gears.ogg.import", "Changing of the Gears.ogg", "Sovereign Sprint.ogg.remap", "areas.json"]);
    Assert.Equal(["Changing of the Gears.ogg", "Sovereign Sprint.ogg"], found);
  }
}
