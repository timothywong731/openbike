using System.Numerics;
using OpenBike.Core.World;
using Neighbourhood = OpenBike.Core.World.WestElevation.Neighbourhood;

namespace OpenBike.Core.Tests.World;

public class WestElevationTests
{
    static void CheckMesh(MeshData mesh)
    {
        Assert.NotEmpty(mesh.Indices);
        Assert.Equal(0, mesh.Indices.Length % 3);
        Assert.Equal(0, mesh.Positions.Length % 3);
        int vertices = mesh.Positions.Length / 3;
        Assert.Equal(mesh.Positions.Length, mesh.Normals.Length);
        Assert.Equal(vertices * 4, mesh.Colors.Length);
        Assert.Equal(vertices * 2, mesh.Uvs.Length);
        Assert.True(mesh.Indices.All(i => i >= 0 && i < vertices));
        Assert.True(mesh.Positions.All(float.IsFinite) && mesh.Normals.All(float.IsFinite));
    }

    [Fact]
    public void LandmarkDesignsFitTheSurveyedWallAndFaceThePavement()
    {
        // A synthetic south-facing wall per design, including unlettered sections of multi-wall sites.
        var sites = WestLondon.Sites.SelectMany(pair => pair.Value.Select(site => (pair.Key, Site: site)));
        Assert.Equal(Enum.GetValues<WestLondon.Kind>(), sites.Select(x => x.Site.Design).Distinct().Order());
        foreach (var (id, site) in sites.DistinctBy(x => (x.Site.Design, x.Site.Name.Length == 0)))
        {
            var (e, n, _, name) = site;
            double[][] ring = [[e-10,n], [e+10,n], [e+10,n+12], [e-10,n+12]];
            var building = new Building(id, "", ring, 20, 18, "brick");
            var front = Assert.Single(WestElevation.Fit(building, new(e, n), (_, _) => 20), x => x.Wall == 0).Front;

            Assert.Equal(Vector3.UnitZ, front.Normal);
            CheckMesh(front.Mesh);
            Assert.All(front.Signs, sign =>
            {
                Assert.Equal(name, sign.Name);
                Assert.True(sign.Position.Z > 0 && sign.Width > 0 && sign.Height > 0);
            });
            if (site.Design is WestLondon.Kind.Pub or WestLondon.Kind.Shop) Assert.Single(front.Signs);
        }
    }

    [Theory]
    [InlineData("Uxbridge Road", 518799, 180500, Neighbourhood.Ealing)]
    [InlineData("Uxbridge Road", 518800, 180500, Neighbourhood.Acton)]
    [InlineData("Uxbridge Road", 522450, 180500, Neighbourhood.Bush)]
    [InlineData("Notting Hill Gate", 525240, 180450, Neighbourhood.NottingHill)]
    [InlineData("Kensington High Street", 525840, 179500, Neighbourhood.Kensington)]
    [InlineData("Victoria Street", 529000, 179100, Neighbourhood.Victoria)]
    [InlineData("King's Road", 526000, 177600, Neighbourhood.Chelsea)]
    [InlineData("Lower Richmond Road", 522900, 175800, Neighbourhood.Putney)]
    [InlineData("Lower Richmond Road", 522899, 175800, Neighbourhood.Barnes)]
    [InlineData("Kew Road", 518200, 175521, Neighbourhood.Kew)]
    [InlineData("Kew Road", 518200, 175520, Neighbourhood.Richmond)]
    [InlineData("Upper Ground", 531100, 180300, Neighbourhood.SouthBank)]
    [InlineData("Regent Street", 529000, 180700, Neighbourhood.Regent)]
    public void DistrictFrontSignsOnlyTheShop(string street, double e, double n, Neighbourhood expected)
    {
        Assert.Equal(expected, WestElevation.District(street, e, n));
        var wall = new LondonWall(0, LondonBay.BrickShop, e, n, 1, 0, 12, 2, Street: street);
        var b = new Building("bookshop", "Books", [[e,n-6],[e,n+6],[e-8,n+6],[e-8,n-6]], 0, 14, "brick");
        var shop = WestElevation.StreetFront(b, wall, new(street, Shop: "books"), Vector3.Zero, 14);
        var home = WestElevation.StreetFront(b, wall, new(street, Use: "house"), Vector3.Zero, 14);

        Assert.NotNull(shop);
        Assert.NotNull(home);
        Assert.Equal(Vector3.UnitX, shop.Normal);
        Assert.Equal("Books", Assert.Single(shop.Signs).Name);
        Assert.Empty(home.Signs);
        CheckMesh(shop.Mesh);
        CheckMesh(home.Mesh);
        Assert.Null(WestElevation.StreetFront(b, wall, new(street, Shop: "pub"), Vector3.Zero, 14));
    }

    [Fact] public void ChiswickStoreKeepsItsEntranceAndSignsOnRaisedPaving()
    {
        var b = new Building("osm-1237806831", "B&Q", [[519260.6,178524.2], [519300.6,178524.2],
            [519300.6,178555], [519260.6,178555]], 4, 9, "modern");
        var faces = WestElevation.Trade(b, null, new(519280,178524), (_,_) => 5, new LondonFrontages([]), 1, (_,_,_) => true).ToArray();
        Assert.Equal(4, faces.Length);
        var sign = Assert.Single(faces[0].Front.Signs);
        Assert.Equal("B&Q", sign.Name);
        Assert.Empty(faces[2].Front.Signs);
        CheckMesh(faces[0].Front.Mesh);
    }

    [Fact]
    public void FrontGardensLeaveTheDoorPathOpenAndRespectBlockedPlots()
    {
        var road = new GraphEdge("the-vale", "The Vale", "a", "b", [
            new(-20, -20, 0, 0, 0, 0, "the-vale", 0, 1), new(20, -20, 0, 0, 0, 0, "the-vale", 40, 1)
        ], 40, 8);
        var ground = Heightmap.FromBytes(new byte[4], new("", 0, 0, 1, 1, 1));
        var wall = new LondonWall(0, LondonBay.WestHouse, 0, 0, 0, -1, 13.2, 2, Elevation: 1);
        var site = new LondonFrontages([road]);
        var beds = WestElevation.Gardens(wall, 4, new(0,0), ground, site, (_,_,_) => true).ToArray();

        Assert.Equal(2, beds.Length);
        Assert.All(beds, bed =>
        {
            CheckMesh(bed.Wall);
            // The two doors are at the outer edges of the 13.2 m pair. Leave a metre at either end.
            for (int i = 0; i < bed.Wall.Positions.Length; i += 3)
                Assert.InRange(bed.Wall.Positions[i], -5.6f, 5.6f);
        });
        var left = Assert.IsType<double[]>(beds[0].Tree);
        var right = Assert.IsType<double[]>(beds[1].Tree);
        Assert.Equal(-left[0], right[0], 5);
        Assert.Equal(-7.45, left[1], 5);
        Assert.Empty(WestElevation.Gardens(wall, 4, new(0,0), ground, site, (_,_,_) => false));
    }
}
