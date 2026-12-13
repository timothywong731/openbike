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
    public void TheNineRoutesDistrictsHaveTheirOwnMix()
    {
        // An untagged 15 m block, an untagged 60 m tower: the City's Portland stone, Canary Wharf's glass, Richmond's Georgian brick.
        static LondonMasonry[] All(double e, double n, double h) => [.. Enumerable.Range(0, 200).Select(i =>
            LondonArchitecture.For(new Building($"osm-{i}", "", [[e, n], [e + 10, n], [e + 10, n + 10], [e, n + 10]], 5, h, "brick"), e, n).Masonry).Distinct()];
        Assert.Contains(LondonMasonry.Stone, All(532500, 181200, 15));
        Assert.DoesNotContain(LondonMasonry.Stucco, All(532500, 181200, 15));
        Assert.Equal([LondonMasonry.ModernStone, LondonMasonry.Glass], All(537600, 180200, 60).Order());
        Assert.All(All(517900, 175100, 12), m => Assert.Contains(m, new[] { LondonMasonry.Georgian, LondonMasonry.StockBrick, LondonMasonry.RedBrick, LondonMasonry.Stucco }));
        Assert.Null(LondonArchitecture.District(529600, 180100, 15, 1));   // St James's: as before
    }

    [Fact]
    public void TheCumberlandHotelIsPortlandStone()
    {
        // 0.17: The Cumberland (osm-107065569, 1933, faced in Portland stone) has no OSM material, so Great Cumberland Place's mix
        // made its 33 m shell a red-brick slab behind Marble Arch.
        var b = new Building("osm-107065569", "The Cumberland Hotel", [[527830, 181000], [527920, 181000], [527920, 181080], [527830, 181080]], 30, 33, "brick");
        var tags = new FacadeTags("Great Cumberland Place", Eaves: 30.7, Ridge: 37.9, Roof: "flat", Shop: "food", Units: 3);
        Assert.Equal(LondonMasonry.Stone, LondonArchitecture.For(b, 527875, 181040, tags).Masonry);
    }

    [Fact]
    public void ASmallWhiteGardenBuildingIsStuccoNotAServiceBox()
    {
        // Park Crescent Gardens' single-storey building (OSM 163827146: building:colour white, 1 level; the LiDAR's 2.9 m flat roof)
        // read as a dark grey cube: under 3.8 m every building took the service finish whatever OSM said.
        var b = new Building("osm-163827146", "", [[528765.4, 182170.5], [528770.1, 182171.9], [528767.7, 182175.8], [528764.3, 182173.9]], 28.19, 3.2, "brick");
        Assert.Equal(LondonMasonry.Stucco, LondonArchitecture.For(b, 528767, 182173, new FacadeTags(Levels: 1, Colour: "white")).Masonry);
        Assert.Equal(LondonMasonry.Service, LondonArchitecture.For(b, 528767, 182173).Masonry);                      // untagged: as before
        Assert.Equal(LondonMasonry.Service, LondonArchitecture.For(b, 528767, 182173, new FacadeTags(Colour: "grey")).Masonry);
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
