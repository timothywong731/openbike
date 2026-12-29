using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class ContractTests
{
    // Literal JSON in the pipeline contract's shape; deliberately not generated from the C# types.
    const string Json = """
    { "area": "a", "crs": "EPSG:27700", "origin": {"e": 527000, "n": 182000},
      "roads": [{"id": "r1", "name": "R", "rideable": true, "closed": true, "width_m": 7.5,
                 "points": [[1, 2, 3, 51.5, -0.15], [4, 5, 6, 51.6, -0.16], [7, 8, 9, 51.7, -0.17]]}],
      "routes": [{"id": "rt", "name": "Rt", "segments": [{"road": "r1", "dir": -1}], "start_offset_m": 12.5}],
      "terrain": {"file": "terrain.r32", "e0": 526000, "n0": 181000, "cell_m": 2.0, "cols": 3, "rows": 2},
      "landcover": {"file": "landcover.u8", "classes": {"0": "urban", "4": "road"}},
      "water": [{"polygon": [[10, 20], [30, 40], [50, 60]], "h": 7.5}],
      "buildings": [{"id": "w123", "name": "Hall", "footprint": [[1, 2], [3, 4], [5, 6]], "base_h": 11.5, "height_m": 22.5, "style": "nash_stucco"}],
      "trees": [[100, 200, 5, 14.5]],
      "railings": [[[1, 2, 3], [4, 5, 6]]],
      "attribution": ["a1", "a2"] }
    """;

    [Fact] public void Parse_MapsContractFieldNames()
    {
        var w = WorldData.Parse(Json);
        Assert.Equal(527000, w.Origin.E); Assert.Equal(182000, w.Origin.N);
        Assert.Equal(7.5, w.Roads[0].WidthM); Assert.True(w.Roads[0].Closed); Assert.True(w.Roads[0].Rideable);
        Assert.Equal(new[] { 4.0, 5, 6, 51.6, -0.16 }, w.Roads[0].Points[1]);
        Assert.Equal(-1, w.Routes[0].Segments[0].Dir); Assert.Equal("r1", w.Routes[0].Segments[0].Road);
        Assert.Equal(12.5, w.Routes[0].StartOffsetM);
        var t = w.Terrain;
        Assert.Equal((526000.0, 181000.0, 2.0, 3, 2), (t.E0, t.N0, t.CellM, t.Cols, t.Rows));
        Assert.Equal("road", w.Landcover.Classes["4"]);
        Assert.Equal(7.5, w.Water[0].H); Assert.Equal(new[] { 30.0, 40 }, w.Water[0].Polygon[1]);
        var b = w.Buildings[0];
        Assert.Equal((11.5, 22.5, "nash_stucco", "w123"), (b.BaseH, b.HeightM, b.Style, b.Id));
        Assert.Equal(new[] { 5.0, 6 }, b.Footprint[2]);
        Assert.Equal(new[] { 100.0, 200, 5, 14.5 }, w.Trees[0]);
        Assert.Equal(new[] { 4.0, 5, 6 }, w.Railings[0][1]);
        Assert.Equal(2, w.Attribution.Length);
    }

    [Fact] public void Heightmap_Orientation_RowZeroSouth_ColZeroWest()
    {
        // 3 cols x 2 rows. row 0 (south) = 1,2,3; row 1 (north) = 10,20,30.
        var vals = new float[] { 1, 2, 3, 10, 20, 30 };
        var bytes = new byte[24];
        for (int i = 0; i < 6; i++) BitConverter.GetBytes(vals[i]).CopyTo(bytes, i * 4);
        var hm = Heightmap.FromBytes(bytes, new TerrainInfo("t", 1000, 2000, 10, 3, 2));
        Assert.Equal(1, hm.HeightAt(1000, 2000), 6);   // SW
        Assert.Equal(3, hm.HeightAt(1020, 2000), 6);   // SE
        Assert.Equal(10, hm.HeightAt(1000, 2010), 6);  // NW
        Assert.Equal(30, hm.HeightAt(1020, 2010), 6);  // NE
        Assert.Equal(13.75, hm.HeightAt(1015, 2005), 6); // off-corner: mean of 2,3,20,30
        Assert.Equal(1, hm.HeightAt(0, 0), 6);         // clamped SW
    }

    [Fact]
    public void WalkersAvoidSteepCrossfallEvenOnALevelPath()
    {
        float[] row = [2, 2.08f, 2.11f, 6];
        var h = Heightmap.FromBytes(Enumerable.Repeat(row, 3).SelectMany(r => r)
            .SelectMany(BitConverter.GetBytes).ToArray(), new("t", 1000, 2000, 2, 4, 3));
        Assert.True(h.Walkable(1002, 2002));
        Assert.False(h.Walkable(1004, 2002));
        Assert.False(h.Walkable(1006, 2002));
    }

    [Fact]
    public void LevelPavements_FillsBasementTroughsButPreservesRoadsAndBanks()
    {
        float[] heights = [28, 24.5f, 24.5f, 27.98f, 20, 24.5f, 24.5f, 24.5f];
        var hm = Heightmap.FromBytes(Enumerable.Repeat(heights, 3).SelectMany(row => row)
            .SelectMany(BitConverter.GetBytes).ToArray(), new("t", 1000, 2000, 2, 8, 3));
        byte[] cover = new byte[24];
        cover[8] = RoadMarkings.Asphalt;
        cover[13] = RoadMarkings.Water;
        var protectedRoads = new LineIndex().Add([[1002, 2000], [1002, 2004]], .5);
        hm.LevelPavements(cover, protectedRoads, null, null);

        Assert.Equal(28, hm.HeightAt(1000, 2002));
        Assert.Equal(24.5, hm.HeightAt(1002, 2002)); // under a deck
        Assert.Equal(27.9, hm.HeightAt(1004, 2002), 4);
        Assert.Equal(27.98, hm.HeightAt(1006, 2002), 4); // gentle crossfall
        Assert.Equal(20, hm.HeightAt(1008, 2002)); // retaining wall
        Assert.Equal(24.5, hm.HeightAt(1010, 2002)); // water
        Assert.Equal(24.5, hm.HeightAt(1012, 2002)); // beyond water
    }

    [Fact]
    public void LevelPavements_AgreesAcrossIndependentlyClippedRoadMasks()
    {
        float[] heights = [25, 28, 25, 25, 25];
        var grid = heights.SelectMany(h => Enumerable.Repeat(h, 3)).SelectMany(BitConverter.GetBytes).ToArray();
        var west = Heightmap.FromBytes(grid, new("t", 0, 0, 2, 3, 5));
        var east = Heightmap.FromBytes(grid, new("t", 4, 0, 2, 3, 5));
        byte[] cover = new byte[15];
        cover[5] = RoadMarkings.Asphalt;
        west.LevelPavements(cover, new(), null, null);
        east.LevelPavements(new byte[15], new(), cover, null);
        Assert.Equal(27.9, west.HeightAt(4, 6), 4);
        Assert.Equal(west.HeightAt(4, 6), east.HeightAt(4, 6));
    }
}
