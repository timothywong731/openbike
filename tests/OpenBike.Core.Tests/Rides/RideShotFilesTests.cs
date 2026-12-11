using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Rides;

public sealed class RideShotFilesTests : IDisposable
{
    readonly string _dir = Path.Combine(Path.GetTempPath(), "openbike-test-" + Guid.NewGuid().ToString("N"));
    string Stem => Path.Combine(_dir, "20261211-093000");
    public RideShotFilesTests() => Directory.CreateDirectory(_dir);
    public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

    void Touch(string name) => File.WriteAllBytes(Path.Combine(_dir, name), [1]);

    [Fact] public void PathFor_NamesTheShotAfterTheRide() =>
        Assert.Equal(Path.Combine(_dir, "20261211-093000-shot-07.jpg"), RideShotFiles.PathFor(Stem, 7));

    [Fact] public void StemOf_TheFitPath() =>
        Assert.Equal(Stem, RideShotFiles.StemOf(Path.Combine(_dir, "20261211-093000.fit")));

    [Fact] public void Of_ListsOnlyThisRidesShots_InTheOrderTaken()
    {
        foreach (var n in new[] { "20261211-093000-shot-10.jpg", "20261211-093000-shot-02.jpg", "20261211-093000-shot-09.jpg",
                     "20261211-093000.fit", "20261211-093000.json", "20261211-093000-shot-03.jpg.tmp", "20261211-093000-shot-xx.jpg",
                     "20261211-103000-shot-01.jpg", "20261211-093000-shot-04.png" })
            Touch(n);
        Assert.Equal(["20261211-093000-shot-02.jpg", "20261211-093000-shot-09.jpg", "20261211-093000-shot-10.jpg"],
            RideShotFiles.Of(Stem).Select(Path.GetFileName));
    }

    [Fact] public void Of_NoFolder_IsEmpty() => Assert.Empty(RideShotFiles.Of(Path.Combine(_dir, "missing", "20261211-093000")));

    [Fact] public void NextNumber_OnePastTheHighest_ZeroAtTheCap()
    {
        Assert.Equal(1, RideShotFiles.NextNumber(Stem));
        Touch("20261211-093000-shot-01.jpg"); Touch("20261211-093000-shot-05.jpg");
        Assert.Equal(6, RideShotFiles.NextNumber(Stem)); // a deleted one's number is not reused: the names keep the order taken
        Touch($"20261211-093000-shot-{RideShotFiles.Max}.jpg");
        Assert.Equal(0, RideShotFiles.NextNumber(Stem));
    }

    [Fact] public void Write_LeavesTheWholeFileUnderItsName_AndNoTemp()
    {
        var p = RideShotFiles.PathFor(Stem, 1);
        RideShotFiles.Write(p, [1, 2, 3]);
        Assert.Equal([1, 2, 3], File.ReadAllBytes(p));
        Assert.Equal([p], Directory.GetFiles(_dir));
    }

    [Fact] public void Delete_TakesTheRidesShotsAndTemps_NothingElse()
    {
        foreach (var n in new[] { "20261211-093000-shot-01.jpg", "20261211-093000-shot-02.jpg.tmp", "20261211-093000.fit", "20261211-103000-shot-01.jpg" })
            Touch(n);
        RideShotFiles.Delete(Stem);
        Assert.Equal(["20261211-093000.fit", "20261211-103000-shot-01.jpg"], Directory.GetFiles(_dir).Select(Path.GetFileName).Order());
    }
}
