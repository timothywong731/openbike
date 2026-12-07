using System.Text.Json;
using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class FrontageKitTests
{
    static string Root()
    {
        var dir = AppContext.BaseDirectory;
        while (dir != null && !File.Exists(Path.Combine(dir, "OpenBike.sln"))) dir = Path.GetDirectoryName(dir);
        Assert.NotNull(dir);
        return dir;
    }

    [Fact]
    public void TheShippedKitHasEveryBayFamilyWithItsRoofsInAppearanceOrder()
    {
        var (dir, families, turret) = FrontageKit.Parse(File.ReadAllText(Path.Combine(Root(), "game/assets/manifest/frontages.json")));
        Assert.Equal("res://assets/models/frontages/", dir);
        Assert.Equal(Enum.GetValues<LondonBay>().Order(), families.Select(f => f.Bay).Order());
        foreach (var f in families)
            foreach (var e in f.Files)
            {
                Assert.True(File.Exists(Path.Combine(Root(), "game/assets/models/frontages", e.File + ".glb")), e.File);
                Assert.InRange(e.Height, 7, 27);
                Assert.InRange(e.SignBase, 0, 56);
            }
        var brick = families.Single(f => f.Bay == LondonBay.BrickShop);
        Assert.Equal(["parapet", "parapet", "mansard", "mansard"], brick.Files.Select(e => e.Roof));
        Assert.NotNull(turret);
        Assert.True(File.Exists(Path.Combine(Root(), "game/assets/models/frontages", turret.File + ".glb")), turret.File);
        Assert.InRange(turret.Height, 5, 10);
        Assert.InRange(turret.Reach, 2, 3);
    }

    [Theory]
    [InlineData("""{"families":[]}""")]
    [InlineData("""{"dir":"res://f/","families":[{"bay":"Castle","width":5,"files":[]}]}""")]
    [InlineData("""{"dir":"res://f/","families":[{"bay":"Mews","width":5,"files":[{"file":"a","height":7}]}]}""")]
    [InlineData("""{"dir":"res://f/","families":[{"bay":"Townhouse","width":4,"files":[{"file":"a","height":13,"roof":"mansard"},{"file":"b","height":13,"roof":"parapet"},{"file":"c","height":13,"roof":"mansard"},{"file":"d","height":13,"roof":"mansard"}]}]}""")]
    [InlineData("""{"dir":"res://f/","families":[],"turret":{"file":"dome","height":7}}""")]
    public void ABrokenKitSaysWhat(string json) => Assert.Throws<JsonException>(() => FrontageKit.Parse(json));

    [Fact]
    public void FamiliesWithTheirOwnRoofsMayMixThem()
    {
        var (_, families, turret) = FrontageKit.Parse("""{"dir":"res://f/","families":[{"bay":"Mews","width":4.35,"files":[{"file":"a","height":7.4,"roof":"flat"},{"file":"b","height":8,"roof":"mansard"},{"file":"c","height":8,"roof":"gable"},{"file":"d","height":8}]}]}""");
        Assert.Equal("flat", families[0].Files[3].Roof);
        Assert.Null(turret);   // a kit without a turret has none
    }
}
