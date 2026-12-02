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
}
