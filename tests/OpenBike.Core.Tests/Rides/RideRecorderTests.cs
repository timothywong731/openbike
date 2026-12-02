using System.Text.Json;
using Dynastream.Fit;
using OpenBike.Core.Rides;
using DateTime = System.DateTime;

namespace OpenBike.Core.Tests.Rides;

public sealed class RideRecorderTests : IDisposable
{
    readonly string _dir = Path.Combine(Path.GetTempPath(), "openbike-test-" + Guid.NewGuid().ToString("N"));
    static readonly DateTime T0 = new(2026, 12, 2, 10, 0, 0, DateTimeKind.Utc);
    static readonly JsonSerializerOptions Camel = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
    public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

    static RideSample S(int i, string road = "outer-circle") =>
        new(T0.AddSeconds(i), 200, 90, i % 7 == 0 ? null : 140, 5.5, i * 20.0, 30.5, 51.53, -0.155, i % 3 == 0 ? null : 48.5, road, i * 20.0, 1);

    static string Line(RideSample s) => string.Join(',', s.Utc.ToString("O"), s.PowerW, s.CadenceRpm, s.HeartRate, s.SpeedMps, s.DistanceM, s.AltitudeM, s.Lat, s.Lon, s.BalanceLeftPct, s.RoadId, s.RoadOffsetM, s.Dir);

    static RideSidecar Side(FinishedRide f) => JsonSerializer.Deserialize<RideSidecar>(System.IO.File.ReadAllText(f.SidecarPath), Camel)!;

    static FitMessages Decode(string path)
    {
        var d = new Decode(); var b = new MesgBroadcaster(); var l = new FitListener();
        d.MesgEvent += b.OnMesg; d.MesgDefinitionEvent += b.OnMesgDefinition; b.MesgEvent += l.OnMesg;
        using var fs = System.IO.File.OpenRead(path);
        Assert.True(d.CheckIntegrity(fs)); fs.Position = 0; d.Read(fs);
        return l.FitMessages;
    }

    [Fact] public void Finish_WritesFitAndSidecar_DeletesPartial()
    {
        FinishedRide f;
        using (var r = new RideRecorder(_dir, "regents-park", 1000, T0))
        { for (int i = 0; i < 120; i++) r.Append(S(i)); f = r.Finish(); }
        Assert.Equal(120, f.Samples);
        Assert.Empty(Directory.GetFiles(_dir, "*.partial.csv"));
        Assert.Equal("20261202-100000.fit", Path.GetFileName(f.FitPath));
        var sc = Side(f);
        Assert.Equal([new LapSplit(0, 50), new LapSplit(50, 100)], sc.Laps);
        Assert.Equal([new PathEntry("outer-circle", 1, 0)], sc.Path);
        Assert.False(sc.Recovered);
        Assert.Contains("\"routeId\"", System.IO.File.ReadAllText(f.SidecarPath));
        Assert.Equal(120, Decode(f.FitPath).RecordMesgs.Count);
    }

    [Fact] public void Finish_ZeroSamples_DeletesPartialAndReturnsEmpty()
    {
        using var r = new RideRecorder(_dir, "x", 1000, T0);
        Assert.Equal(new FinishedRide("", "", 0), r.Finish());
        Assert.Empty(Directory.GetFiles(_dir));
    }

    [Fact] public void Append_IsOnDiskImmediately()
    {
        using var r = new RideRecorder(_dir, "x", 1000, T0);
        for (int i = 0; i < 5; i++) r.Append(S(i));
        using var fs = new FileStream(Path.Combine(_dir, "20261202-100000.partial.csv"), FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
        var lines = new StreamReader(fs).ReadToEnd().Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(6, lines.Length);
        Assert.Equal("#route=x;length=1000", lines[0]);
    }

    [Fact] public void RecoverPartials_TruncatedLastLine()
    {
        Directory.CreateDirectory(_dir);
        var lines = new List<string> { "#route=regents-park;length=1000" };
        lines.AddRange(Enumerable.Range(0, 30).Select(i => Line(S(i))));
        System.IO.File.WriteAllText(Path.Combine(_dir, "20261202-100000.partial.csv"), string.Join('\n', lines) + "\n1733150000,20");
        var f = Assert.Single(RideRecorder.RecoverPartials(_dir));
        Assert.Equal(30, f.Samples);
        var sc = Side(f);
        Assert.True(sc.Recovered); Assert.Equal("regents-park", sc.RouteId);
        Assert.Empty(Directory.GetFiles(_dir, "*.partial.csv"));
        Assert.Equal(30, Decode(f.FitPath).RecordMesgs.Count);
    }

    [Fact] public void RecoverPartials_NoParseableSamples_DeletesFile()
    {
        Directory.CreateDirectory(_dir);
        System.IO.File.WriteAllText(Path.Combine(_dir, "20261202-100000.partial.csv"), "#route=x;length=1000\n1733150000,20");
        Assert.Empty(RideRecorder.RecoverPartials(_dir));
        Assert.Empty(Directory.GetFiles(_dir));
    }

    [Fact] public void Csv_RoundTripsNullables()
    {
        using (var r = new RideRecorder(_dir, "x", 1000, T0)) { for (int i = 0; i < 8; i++) r.Append(S(i)); } // dispose without Finish = crash
        var f = Assert.Single(RideRecorder.RecoverPartials(_dir));
        var rec = Decode(f.FitPath).RecordMesgs;
        Assert.Null(rec[0].GetHeartRate()); Assert.Equal((byte)140, rec[1].GetHeartRate());
        Assert.Null(rec[0].GetLeftRightBalance()); Assert.NotNull(rec[1].GetLeftRightBalance()); // i=0 has null balance, i=1 has 48.5
    }

    [Fact] public void Path_NewEntryOnRoadOrDirChange()
    {
        FinishedRide f;
        using (var r = new RideRecorder(_dir, "x", 1000, T0))
        { for (int i = 0; i < 20; i++) r.Append(S(i, i < 10 ? "a" : "b")); f = r.Finish(); }
        Assert.Equal([new PathEntry("a", 1, 0), new PathEntry("b", 1, 10)], Side(f).Path);
    }
}
