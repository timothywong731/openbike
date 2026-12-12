using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class LondonExtensionTests
{
    [Theory]
    [InlineData(519220, 7.4, 0)]
    [InlineData(518215, 11.8, 2)]
    [InlineData(524390, 14.3, 3)]
    public void HomesFollowDistrictAndHeight(double east, double height, int variant)
    {
        var b = new Building("house", "", [], 20, height, "brick");
        var style = WestLondon.Style(b, new FacadeTags(Use: "house"), "side-street", east, 6.5, 42);
        Assert.Equal((LondonBay.WestHouse, (int?)variant, 6.6), style);
    }

    [Fact]
    public void PairedGablesMirrorFrontDoorsAndSingleStoreyShopsKeepTheirTrade()
    {
        var wall = new LondonWall(0, LondonBay.WestHouse, 519220, 180345, 0, -1, 13.2, 2, Elevation: 1);
        Assert.Equal(1, LondonFrontages.Appearance(14, wall, 0).Variant);
        Assert.Equal(0, LondonFrontages.Appearance(14, wall, 1).Variant);
        var b = new Building("shop", "", [], 20, 4, "brick");
        var style = WestLondon.Style(b, new FacadeTags(Shop: "books"), "holland-park-avenue", 524450, 6, 7);
        Assert.Equal(LondonBay.Parade, style?.Bay);
        Assert.False(WestLondon.InDistrict(529000, 180400));
    }

    [LondonData]
    public void TheThreeParksLoopRidesEveryJunctionAndReturnsToTrafalgarSquare()
    {
        var track = London.Track("trafalgar-three-parks");
        var cursor = new NetworkCursor(track.Graph, track.Plan, false);
        for (double d = 0; d < track.LengthM + 25; d += 5)
        {
            var expected = track.Sample(d);
            Assert.True(cursor.OnRoute);
            Assert.Equal((expected.RoadId, expected.Dir), (cursor.EdgeId, cursor.Dir));
            cursor.Advance(5);
        }
        Assert.Equal("pall-mall", cursor.EdgeId);
    }

    [LondonData]
    public void LandmarksFitMappedWallsAndGenerateFiniteGeometry()
    {
        var found = new HashSet<string>();
        foreach (var path in Directory.GetFiles(Path.Combine(London.Dir, "chunks"), "world.json", SearchOption.AllDirectories))
        {
            var world = WorldData.Parse(File.ReadAllText(path));
            foreach (var b in world.Buildings.Where(b => WestLondon.Sites.ContainsKey(b.Id)))
            {
                var fronts = WestElevation.Fit(b, world.Origin, (_,_) => b.BaseH).ToArray();
                Assert.True(fronts.Length == WestLondon.Sites[b.Id].Length, b.Id);
                Assert.True(found.Add(b.Id), b.Id);
                foreach (var (_, front) in fronts)
                {
                    var mesh = front.Mesh;
                    Assert.NotEmpty(mesh.Indices);
                    Assert.True(mesh.Normals.All(float.IsFinite) && mesh.Positions.All(float.IsFinite), b.Id);
                    Assert.InRange(front.Normal.Length(), .999f, 1.001f);
                }
            }
        }
        Assert.Equal(WestLondon.Sites.Keys.Order(), found.Order());
    }
}
