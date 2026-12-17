using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class TradeFrontsTests
{
    static readonly Building Unit = new("unit","",[[0,0],[34,0],[34,25],[0,25]],0,7,"modern");
    static readonly GraphEdge Street = new("road","Road","a","b",
        [new(0,-10,0,0,0,0,"road",0,1),new(60,-10,0,0,0,0,"road",60,1)],60,6);

    [Fact]
    public void OnlyWideSingleOccupantShedsGetTradeFronts()
    {
        var shed = new FacadeTags(Use:"industrial");
        static WestElevation[] Fit(FacadeTags tags, int quality = 0) =>
            WestElevation.Trade(Unit,tags,new(0,0),(_,_)=>0,new([Street]),quality,(_,_,_)=>true)
                .Select(f => f.Front).ToArray();
        var walls = Fit(shed);
        Assert.Equal(4,walls.Length);
        Assert.All(walls, wall => {
            Assert.Empty(wall.Signs);
            Assert.True(wall.Mesh.Positions.All(float.IsFinite));
        });
        Assert.True(Fit(shed,3)[0].Mesh.Indices.Length > walls[0].Mesh.Indices.Length);
        Assert.Empty(Fit(shed with { Grade = "II" }));
        Assert.Empty(Fit(shed with { Use = "house" }));
        Assert.Empty(Fit(shed with { Units = 3 }));
        Assert.Empty(Fit(shed with { Material = "brick" }));
    }

    [Fact]
    public void MappedBrickSurvivesTheLowBuildingFallback()
    {
        var tags = new FacadeTags(Material:"brick", Colour:"red");
        Assert.Equal(LondonMasonry.RedBrick, LondonArchitecture.For(Unit,519310,178530,tags).Masonry);
    }

    [Fact]
    public void AnUnnamedAccessLaneKeepsTheSetbackClear()
    {
        var drive = new Road("service","",false,false,3,[[0,-2],[35,-2]]);
        var site = new LondonFrontages([Street],[drive]);
        Assert.False(site.GardenClear(15,-2,1));
        var wall = WestElevation.Trade(Unit,new(Use:"warehouse"),new(0,0),(_,_)=>0,site,3,(_,_,_)=>true).First();
        Assert.True(wall.Front.Mesh.Positions.Where((_,i) => i%3==2).Max() < 1);
    }

    [Fact]
    public void ChiswickRailingsLeaveTheDriveOpen()
    {
        var fences = WestElevation.Boundary(Unit with { Id = "osm-1237806831" },new(519300,178500),(_,_)=>10,new([]),3).ToList();
        Assert.NotEmpty(fences);
        Assert.All(fences, mesh => Assert.DoesNotContain(mesh.Positions.Where((_,i) => i%3==2), z => z is > -8 and < 1));
    }
}
