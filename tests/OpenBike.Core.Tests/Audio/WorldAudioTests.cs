using OpenBike.Core.Audio;
using OpenBike.Core.Camera;
using OpenBike.Core.Tests.World;

namespace OpenBike.Core.Tests.Audio;

public class WorldAudioTests {
  // ---------- the road under the tyres ----------
  [Theory]
  [InlineData("The Mall", RoadSurface.Red)]
  [InlineData("Constitution Hill", RoadSurface.Red)]
  [InlineData("Spur Road", RoadSurface.Red)]          // the red roads the markings draw red (RoadMarkings.RedRoad) sound red
  [InlineData("Queen's Gardens", RoadSurface.Red)]
  [InlineData("Outer Circle", RoadSurface.Asphalt)]
  [InlineData("Oxford Street", RoadSurface.Asphalt)]
  [InlineData("", RoadSurface.Asphalt)]
  [InlineData(null, RoadSurface.Asphalt)]
  public void ForRoad_RedOnTheRedRoads(string? road, RoadSurface s) => Assert.Equal(s, RoadSurfaces.ForRoad(road));

  [Theory]
  [InlineData("sett", RoadSurface.Setts)]
  [InlineData("cobblestone", RoadSurface.Setts)]
  [InlineData(" Unhewn_Cobblestone ", RoadSurface.Setts)]
  [InlineData("gravel", RoadSurface.Gravel)]
  [InlineData("fine_gravel", RoadSurface.Gravel)]
  [InlineData("compacted", RoadSurface.Gravel)]
  [InlineData("asphalt", RoadSurface.Asphalt)]
  [InlineData("red", RoadSurface.Red)]
  [InlineData("paving_stones", null)]   // unknown here: the road's own default stands
  [InlineData(null, null)]
  public void FromTag_MapsOsmSurfaces(string? tag, RoadSurface? s) => Assert.Equal(s, RoadSurfaces.FromTag(tag));

  [Fact] public void LoopIds_OnePerSurface() {
    Assert.Equal(["roll_asphalt_loop", "roll_gravel_loop", "roll_red_loop", "roll_setts_loop"],
      Enum.GetValues<RoadSurface>().Select(RoadSurfaces.LoopId).Order());
    Assert.All(Enum.GetValues<RoadSurface>(), s => Assert.True(AudioFiles.IsLoop(RoadSurfaces.LoopId(s))));
  }

  [Fact] public void Roll_FollowsSpeed_SilentWhenPaused() {
    Assert.Equal(0, BikeLoops.Roll(3, false).Level);
    Assert.Equal(0.5, BikeLoops.Roll(21.5, false).Level, 6);
    Assert.Equal((1, 1.15), BikeLoops.Roll(40, false));
    Assert.Equal((1, 1.15), BikeLoops.Roll(70, false));                 // and no further
    Assert.Equal(0.85, BikeLoops.Roll(0, false).Pitch, 6);
    Assert.Equal(0, BikeLoops.Roll(30, true).Level);                    // ride menu open
    Assert.Equal(0, BikeLoops.Roll(double.NaN, false).Level);
  }

  [Fact] public void NearDb_FirstPersonOnly() {
    Assert.Equal(4, BikeLoops.NearDb(CameraView.FirstPerson));          // the drivetrain and tyres are under your nose
    Assert.Equal(0, BikeLoops.NearDb(CameraView.Chase));
  }

  [Theory]
  [InlineData(3.0, 70, false, true)]
  [InlineData(2.5, 90, false, true)]
  [InlineData(2.4, 90, false, false)]    // London is flat: only the real drags creak (Constitution Hill, The Broad Walk)
  [InlineData(5.0, 0, false, false)]     // coasting: no load
  [InlineData(5.0, 80, true, false)]     // ride menu open
  [InlineData(double.NaN, 80, false, false)]
  public void Creaks_OnlyPedallingUphill(double grade, double cadence, bool paused, bool creaks) =>
    Assert.Equal(creaks, BikeLoops.Creaks(grade, cadence, paused));

  // ---------- traffic ----------
  [Theory]
  [InlineData("bus", 0.9, "bus_pass")]
  [InlineData("delivery", 0.9, "bus_pass")]
  [InlineData("cab", 0.9, "cab_pass")]
  [InlineData("van", 0.9, "cab_pass")]
  [InlineData("sedan", 0.2, "cab_pass")]   // a London saloon is often a cab: one in three
  [InlineData("sedan", 0.5, "car_pass")]
  [InlineData("suv", 0.0, "car_pass")]
  [InlineData("hatchback-sports", 0.0, "car_pass")]
  public void PassBy_PicksByModel(string model, double roll, string id) => Assert.Equal(id, PassBy.Sound(model, roll));

  // ---------- places ----------
  [Fact] public void Spots_OnlyInLondon() {
    Assert.Empty(AmbientSpots.For("regents_park"));
    Assert.Contains(AmbientSpots.For("london_p1"), s => s.Id == "fountain_loop");
    Assert.Contains(AmbientSpots.For("london_p1"), s => s.Id == "plaza_crowd_loop");
    Assert.All(AmbientSpots.London, s => Assert.True(AudioFiles.IsLoop(s.Id) && s.RangeM > 0, s.Id));
  }

  [LondonData] public void Spots_AreNearTheNetwork() { // each is heard from a road the rider can ride
    var pts = London.Data.Value.World.Graph!.Edges.SelectMany(e => e.Points).ToArray();
    foreach (var s in AmbientSpots.London) {
      var d = pts.Min(p => Math.Sqrt((p.E - s.E) * (p.E - s.E) + (p.N - s.N) * (p.N - s.N)));
      Assert.True(d < 120 && d < s.RangeM, $"{s.Id} at {s.E},{s.N}: nearest road {d:0} m");
    }
  }
}
