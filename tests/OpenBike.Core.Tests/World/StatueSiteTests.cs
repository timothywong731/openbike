using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class StatueSiteTests
{
    const string Manifest = """
        { "dir": "res://assets/models/statues/", "assets": [
          { "name": "wellington-quadriga", "kit_only": true, "lod1": true,
            "site": { "e": 528445.05, "n": 179799.05, "h": 33.88, "bearing": 270.44, "scale": 0.82 } },
          { "name": "achilles", "kit_only": true, "lod1": true, "site": { "e": 528307, "n": 180014, "h": 24.5, "bearing": 172.35 } },
          { "name": "spare-lion", "kit_only": true } ] }
        """;

    [Fact] public void Parse_ReadsEverySitedEntry_AndSkipsTheRest()
    {
        var (dir, sites) = StatueSite.Parse(Manifest);
        Assert.Equal("res://assets/models/statues/", dir);
        Assert.Equal(["wellington-quadriga", "achilles"], sites.Select(s => s.Name));
        var q = sites[0];
        Assert.Equal((528445.05, 179799.05, 33.88, 270.44, 0.82, true), (q.E, q.N, q.H, q.Bearing, q.Scale, q.Lod1));
        Assert.Equal(1, sites[1].Scale); // the default
    }

    [Theory]
    [InlineData(180, 0)]       // a +Z front already faces south (north is -Z)
    [InlineData(270, -90)]     // west
    [InlineData(90, 90)]       // east
    [InlineData(0, 180)]       // north
    public void Yaw_TurnsAPlusZFrontToTheBearing(double bearing, double degrees)
    {
        var s = new StatueSite("x", false, 0, 0, 0, bearing);
        Assert.Equal(degrees, s.Yaw * 180 / Math.PI, 6);
    }

    [Theory]
    [InlineData(270.44)]
    [InlineData(172.35)]
    [InlineData(33)]
    public void Yaw_PointsTheFrontAlongTheBearing(double bearing)
    {
        // Godot's rotation about +Y takes +Z to (sin yaw, cos yaw) in (X, Z); a bearing's direction is (east, -north) = (sin b, -cos b).
        var yaw = new StatueSite("x", false, 0, 0, 0, bearing).Yaw;
        var b = bearing * Math.PI / 180;
        Assert.Equal(Math.Sin(b), Math.Sin(yaw), 9);
        Assert.Equal(-Math.Cos(b), Math.Cos(yaw), 9);
    }

    [Fact] public void Parse_StandsOneModelAtEachOfItsSites()
    {
        // The four Landseer lions: one model, "sites" instead of "site" (AssetManifest names each model once)
        var (_, sites) = StatueSite.Parse("""
            { "dir": "res://a/", "assets": [ { "name": "nelson", "lod1": true, "site": { "e": 1, "n": 2, "h": 3, "bearing": 163 } },
              { "name": "landseer-lion", "lod1": true, "sites": [ { "e": 10, "n": 20, "h": 11, "bearing": 28 },
                                                                 { "e": 30, "n": 40, "h": 12, "bearing": 118, "scale": 0.5 } ] } ] }
            """);
        Assert.Equal(["nelson", "landseer-lion", "landseer-lion"], sites.Select(s => s.Name));
        Assert.Equal((10.0, 20.0, 11.0, 28.0, 1.0, true), (sites[1].E, sites[1].N, sites[1].H, sites[1].Bearing, sites[1].Scale, sites[1].Lod1));
        Assert.Equal((30.0, 118.0, 0.5), (sites[2].E, sites[2].Bearing, sites[2].Scale));
        Assert.ThrowsAny<Exception>(() => StatueSite.Parse("""{ "dir": "res://a/", "assets": [ { "name": "x", "sites": [ { "e": 1, "n": 2, "h": 3 } ] } ] }"""));
    }

    [Fact] public void Parse_RejectsASiteWithoutItsPosition()
    {
        var e = Assert.ThrowsAny<Exception>(() => StatueSite.Parse("""{ "dir": "res://a/", "assets": [ { "name": "x", "site": { "e": 1, "h": 2, "bearing": 3 } } ] }"""));
        Assert.Contains("x", e.Message);
    }
}
