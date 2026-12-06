using System.Numerics;
using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class LondonArchitectureTests
{
    [Theory]
    [InlineData("osm-4266528", LondonMasonry.Stone, LondonBay.CarltonTerrace)]
    [InlineData("osm-20350084", LondonMasonry.RedBrick, LondonBay.AdmiraltyOffice)]
    [InlineData("osm-545040", LondonMasonry.Tudor, LondonBay.TudorCourt)]
    public void MappedCeremonialBuildingsKeepTheirCharacter(string id, LondonMasonry expected, LondonBay bay)
    {
        var b = new Building(id, "", [[529605,180097],[529622,180097],[529622,180109],[529605,180109]], 12, 21, "brick");
        var finish = LondonArchitecture.For(b, 529613, 180103);
        Assert.Equal(expected, finish.Masonry);
        Assert.Contains(new LondonFrontages([]).Walls(b), wall => wall.OutNorth < -.5 && wall.Bay == bay);
    }

    [Fact]
    public void LondonBrickFallbacksVaryByBuilding()
    {
        var b = new Building("osm-example", "", [], 10, 13, "brick");
        var finishes = Enumerable.Range(1, 200).Select(i => LondonArchitecture.For(b with { Id = $"osm-{i}" }, 529474, 180035)).ToArray();
        Assert.True(finishes.Select(f => f.Masonry).Distinct().Count() >= 5);
        Assert.True(finishes.Select(f => f.Finish(13).X).Distinct().Count() >= 40);
    }

    [Fact]
    public void InsetRoofKeepsFootprintAndLegacyMeshIsUnchanged()
    {
        Vector2[] outline = [new(0,0), new(12,0), new(12,7), new(0,7)];
        var mews = new LondonArchitecture(LondonMasonry.Mews, 19);
        var legacy = MeshBuilders.Extrude(outline, 5, 6);
        var dressed = MeshBuilders.Extrude(outline, 5, 6, architecture: mews);
        Assert.Equal(11, legacy.Positions.Where((_, i) => i % 3 == 1).Max());
        Assert.True(dressed.Positions.Where((_, i) => i % 3 == 1).Max() > 12);
        Assert.All(dressed.Positions.Where((_, i) => i % 3 == 0), x => Assert.InRange(x, 0, 12));
        Assert.All(dressed.Positions.Where((_, i) => i % 3 == 2), z => Assert.InRange(z, 0, 7));
        Assert.Equal(4, dressed.Uvs[2]);
    }
}
