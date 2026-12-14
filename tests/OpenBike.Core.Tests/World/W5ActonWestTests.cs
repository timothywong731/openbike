using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 acton-west: five landmark models standing in for their OSM buildings.</summary>
public class W5ActonWestTests
{
    [Theory]
    [InlineData("osm-1580241909", "red-lion-and-pineapple")]
    [InlineData("osm-23729672", "kew-bridge-court")]
    [InlineData("osm-23729643", "fountain-leisure-centre")]
    [InlineData("osm-840980021", "our-lady-of-grace-chiswick")]
    [InlineData("osm-4576696", "chiswick-tower")]
    public void A_landmark_replaces_its_osm_building_only_with_its_model(string id, string model)
    {
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));   // no GLB: the OSM building stays
        Assert.True(NearbySite.Replaces("london_p1", id, new HashSet<string> { model }));
        Assert.True(StreetFurniture.FaceM("london_p1", id, new HashSet<string> { model }, RegentsSet.Empty) > 0);
    }

    // The Red Lion and Pineapple's frontage pub sign (WestLondon.Sites) is drawn as part of the building's walls; SceneryBuilder.Common
    // skips a replaced building (NearbySite.Replaces) before it fits frontages, so no walls and no floating sign while the model stands.
}
