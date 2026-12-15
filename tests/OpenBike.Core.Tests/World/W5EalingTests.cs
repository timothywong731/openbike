using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 ealing: each landmark's OSM building is replaced by its GLB, and only when that GLB shipped.</summary>
public class W5EalingTests
{
    [Theory]
    // Id-level checks only: the royal-crescent ids are the survey footprint plus the two round end houses the model builds over.
    [InlineData("osm-89702384", "christ-the-saviour-ealing")]
    [InlineData("osm-318887955", "acton-police-station")]
    [InlineData("osm-1067597609", "acton-hill-church")]
    [InlineData("osm-108646380", "old-fire-station-acton")]
    [InlineData("osm-26295319", "acton-supermarket")]
    [InlineData("osm-107288953", "st-mary-acton")]
    [InlineData("osm-1066503791", "george-and-dragon-acton")]
    [InlineData("osm-1065872462", "acton-library")]
    [InlineData("osm-543985620", "former-dominion-cinema-acton")]
    [InlineData("osm-112603207", "bush-theatre")]
    [InlineData("osm-790740428", "royal-crescent")]
    [InlineData("osm-790740430", "royal-crescent")]
    [InlineData("osm-790740427", "royal-crescent")]
    [InlineData("osm-790669284", "royal-crescent-east")]
    [InlineData("osm-790669283", "royal-crescent-east")]
    [InlineData("osm-790669282", "royal-crescent-east")]
    public void A_landmark_replaces_its_osm_building_only_with_its_glb(string id, string model)
    {
        var heroes = new HashSet<string> { model };
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));
        Assert.True(NearbySite.Replaces("london_p1", id, heroes));
        Assert.True(StreetFurniture.FaceM("london_p1", id, heroes, RegentsSet.Empty) > 0);
    }
}
