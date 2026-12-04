using OpenBike.Core.Sync;

namespace OpenBike.Core.Tests.Sync;

public class RideTitleTests
{
    [Fact] public void RideTitle_Formats()
    {
        Assert.Equal("OpenBike – Regent's Park Outer Circle", RideTitle.For("Regent's Park Outer Circle", null, null));
        Assert.Equal("OpenBike – Sweet Spot 3×15 on Regent's Park Outer Circle", RideTitle.For("Regent's Park Outer Circle", "Sweet Spot 3×15", null));
        Assert.Equal("OpenBike – Ghost race · 2 laps on Regent's Park Outer Circle", RideTitle.For("Regent's Park Outer Circle", null, 2));
        Assert.Equal("OpenBike – Ghost race · 1 lap on Regent's Park Outer Circle", RideTitle.For("Regent's Park Outer Circle", null, 1));
        Assert.Equal("OpenBike – Race the bots · 3 laps on Regent's Park Outer Circle", RideTitle.For("Regent's Park Outer Circle", null, 3, bots: true));
    }
}
