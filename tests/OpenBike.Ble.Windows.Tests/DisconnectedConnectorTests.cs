using OpenBike.Core.Devices;

namespace OpenBike.Ble.Windows.Tests;

public class DisconnectedConnectorTests
{
    [Fact]
    public async Task DisconnectedTrainerRejectsCommandsWithoutThrowing()
    {
        await using var bike = new WinFtmsBike(0);
        Assert.Equal(new BikeLimits(), bike.Limits);
        Assert.Null(bike.ReadButton());
        Assert.Null(bike.Gear);
        Assert.False(await bike.SetGradeAsync(5, CancellationToken.None));
        Assert.False(await bike.SetTargetPowerAsync(200, CancellationToken.None));
        Assert.False(await bike.SetGradeAsync(double.NaN, CancellationToken.None));
        Assert.False(await bike.SetTargetPowerAsync(int.MaxValue, CancellationToken.None));
        Assert.Equal(LinkState.Disconnected, bike.State);
    }

    [Fact]
    public async Task CancelledConnectKeepsBothSensorsIdleAndDisposalPreventsAnotherAttempt()
    {
        var bike = new WinFtmsBike(0);
        var watch = new WinHeartRate(0);
        var states = new List<LinkState>();
        bike.StateChanged += states.Add;
        watch.StateChanged += states.Add;
        var cancelled = new CancellationToken(canceled: true);
        await using (bike)
        await using (watch)
        {
            await Assert.ThrowsAnyAsync<OperationCanceledException>(() => bike.ConnectAsync(cancelled));
            await Assert.ThrowsAnyAsync<OperationCanceledException>(() => watch.ConnectAsync(cancelled));
            Assert.Equal(LinkState.Disconnected, bike.State);
            Assert.Equal(LinkState.Disconnected, watch.State);
        }
        await Assert.ThrowsAsync<ObjectDisposedException>(() => bike.ConnectAsync(cancelled));
        await Assert.ThrowsAsync<ObjectDisposedException>(() => watch.ConnectAsync(cancelled));
        Assert.Empty(states);
    }
}
