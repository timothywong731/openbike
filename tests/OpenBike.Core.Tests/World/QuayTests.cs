using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class QuayTests
{
    [Theory]
    [InlineData(530359,179966)] // opposite the Eye
    [InlineData(530392,180180)]
    [InlineData(530380,180118)] // DTM drops towards the foreshore
    [InlineData(530531,180498)] // by the Needle
    [InlineData(530843,180727)] // Somerset House
    [InlineData(527480,177645)] // Chelsea
    public void WallFollowsThePavementAndSupportsItsLamp(double e, double n)
    {
        var piece = WestElevation.Quays.SelectMany(r => BoundarySections.Cut(r, (_,_)=>true))
            .Where(p => p.Kind == BoundaryPieceKind.Section).MinBy(p => double.Hypot(p.E-e,p.N-n));
        Assert.InRange(double.Hypot(piece.E-e,piece.N-n),0,3);
        Assert.InRange(piece.H,4.3,5);
        var wall = WestElevation.Quay(piece,new(e,n),true,3,ring:true);
        Assert.True(wall.Positions.All(float.IsFinite));
        var heights = wall.Positions.Where((_,i) => i%3==1).ToList();
        Assert.True(heights.Min() < 0);
        Assert.Equal(piece.H+1.25,heights.Max(),3);
    }

    [Fact]
    public void TemplePierAccessIsOpen()
    {
        var sections = WestElevation.Quays.SelectMany(r => BoundarySections.Cut(r, (_,_)=>true));
        Assert.DoesNotContain(sections, p => double.Hypot(p.E-530919,p.N-180752)<3.5);
    }
}
