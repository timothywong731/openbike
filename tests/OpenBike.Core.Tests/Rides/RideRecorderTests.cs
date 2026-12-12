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

    static string Line(RideSample s) => string.Join(',', new object?[] { s.Utc.ToString("O", System.Globalization.CultureInfo.InvariantCulture), s.PowerW, s.CadenceRpm, s.HeartRate, s.SpeedMps, s.DistanceM, s.AltitudeM, s.Lat, s.Lon, s.BalanceLeftPct, s.RoadId, s.RoadOffsetM, s.Dir }
        .Select(v => v is IFormattable f ? f.ToString(null, System.Globalization.CultureInfo.InvariantCulture) : v?.ToString() ?? ""));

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

    // Screenshots are the ride's from the first one (RideShotFiles): a discarded ride takes them with it, a saved or recovered one keeps them.
    [Fact] public void Stem_IsTheRidesName_FromTheStart()
    {
        using var r = new RideRecorder(_dir, "x", 1000, T0);
        Assert.Equal(Path.Combine(_dir, "20261202-100000"), r.Stem);
    }

    [Fact] public void Finish_ZeroSamples_DeletesTheRidesShots()
    {
        using var r = new RideRecorder(_dir, "x", 1000, T0);
        System.IO.File.WriteAllBytes(RideShotFiles.PathFor(r.Stem, 1), [1]);
        r.Finish();
        Assert.Empty(Directory.GetFiles(_dir));
    }

    [Fact] public void Finish_KeepsTheShotsBesideTheFit()
    {
        FinishedRide f;
        using (var r = new RideRecorder(_dir, "x", 1000, T0)) { System.IO.File.WriteAllBytes(RideShotFiles.PathFor(r.Stem, 1), [1]); r.Append(S(0)); f = r.Finish(); }
        Assert.Equal([RideShotFiles.PathFor(Path.Combine(_dir, "20261202-100000"), 1)], RideShotFiles.Of(RideShotFiles.StemOf(f.FitPath)));
    }

    [Fact] public void Recovery_KeepsTheShotsWithTheRecoveredRide_AnEmptyPartialTakesThem()
    {
        string kept, gone;
        using (var r = new RideRecorder(_dir, "x", 1000, T0)) { kept = RideShotFiles.PathFor(r.Stem, 1); System.IO.File.WriteAllBytes(kept, [1]); r.Append(S(0)); } // crash
        using (var r = new RideRecorder(_dir, "x", 1000, T0.AddHours(1))) { gone = RideShotFiles.PathFor(r.Stem, 1); System.IO.File.WriteAllBytes(gone, [1]); } // crash before a sample
        var f = Assert.Single(RideRecorder.RecoverPartials(_dir));
        Assert.Equal([kept], RideShotFiles.Of(RideShotFiles.StemOf(f.FitPath)));
        Assert.False(System.IO.File.Exists(gone));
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

    [Fact] public void Dispose_SyncsAndClosesBothHandles() // the partial's own and the disk sync's: nothing holds the file after the ride
    {
        var r = new RideRecorder(_dir, "x", 1000, T0);
        for (int i = 0; i < 50; i++) r.Append(S(i)); // each Append starts a sync if none is in flight: one usually is, by the end
        r.Dispose();
        var path = Path.Combine(_dir, "20261202-100000.partial.csv");
        using (var fs = new FileStream(path, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) // exclusive: fails while any handle is open
            Assert.Equal(51, new StreamReader(fs).ReadToEnd().Split('\n', StringSplitOptions.RemoveEmptyEntries).Length);
        r.Dispose(); // twice is fine
        Assert.Single(RideRecorder.RecoverPartials(_dir)); // the partial left by a ride that never finished recovers whole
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

    [Theory, InlineData(true), InlineData(false)]
    public void RecoverPartials_ReturnsDurationDistanceAndSimulated(bool sim) // App queues recovered rides for upload from these
    {
        using (var r = new RideRecorder(_dir, "x", 1000, T0, sim)) { for (int i = 0; i < 90; i++) r.Append(S(i)); } // crash
        var f = Assert.Single(RideRecorder.RecoverPartials(_dir));
        Assert.Equal((89.0, 89 * 20.0, sim), (f.DurationS, f.DistanceM, f.Simulated));
        FinishedRide g;
        using (var r = new RideRecorder(_dir, "x", 1000, T0.AddHours(1), sim)) { for (int i = 0; i < 5; i++) r.Append(S(i)); g = r.Finish(); }
        Assert.Equal((4.0, 80.0, sim), (g.DurationS, g.DistanceM, g.Simulated));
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

    [Fact] public void Recovery_RoundTripsAllFields()
    {
        using (var r = new RideRecorder(_dir, "x", 1000, T0))
        { r.Append(S(0, "a")); r.Append(new RideSample(T0.AddSeconds(1), 321, 87.5, 150, 6.25, 123.5, 42.5, 51.5312, -0.1551, 40, "road-b", 77.5, -1)); }
        var f = Assert.Single(RideRecorder.RecoverPartials(_dir));
        Assert.Equal([new PathEntry("a", 1, 0), new PathEntry("road-b", -1, 1)], Side(f).Path);
        var r1 = Decode(f.FitPath).RecordMesgs[1];
        Assert.Equal((ushort)321, r1.GetPower()); Assert.Equal(87.5, r1.GetCadence()!.Value, 1.0);
        Assert.Equal(6.25f, r1.GetSpeed()!.Value, 1); Assert.Equal(123.5f, r1.GetDistance()!.Value, 1);
        Assert.Equal(42.5f, r1.GetAltitude()!.Value, 0.25f); Assert.Equal((byte)150, r1.GetHeartRate());
        Assert.Equal(51.5312, r1.GetPositionLat()!.Value * 180.0 / 2147483648.0, 5);
        Assert.Equal(-0.1551, r1.GetPositionLong()!.Value * 180.0 / 2147483648.0, 5);
    }

    [Fact] public void RecoverPartials_LockedPartialDoesNotBlockOthers()
    {
        Directory.CreateDirectory(_dir);
        var bad = Path.Combine(_dir, "20261202-090000.partial.csv");
        System.IO.File.WriteAllText(bad, "#route=x;length=1000\n" + Line(S(0)));
        System.IO.File.WriteAllText(Path.Combine(_dir, "20261202-100000.partial.csv"), "#route=x;length=1000\n" + Line(S(0)));
        var errors = new List<(string Path, Exception E)>();
        using (new FileStream(bad, FileMode.Open, FileAccess.Read, FileShare.None))
        {
            var f = Assert.Single(RideRecorder.RecoverPartials(_dir, (p, e) => errors.Add((p, e))));
            var err = Assert.Single(errors); Assert.Equal(bad, err.Path); Assert.IsAssignableFrom<IOException>(err.E);
            Assert.EndsWith("20261202-100000.fit", f.FitPath);
        }
        Assert.True(System.IO.File.Exists(bad));
    }

    [Fact] public void Path_NewEntryOnRoadOrDirChange()
    {
        FinishedRide f;
        using (var r = new RideRecorder(_dir, "x", 1000, T0))
        { for (int i = 0; i < 20; i++) r.Append(S(i, i < 10 ? "a" : "b")); f = r.Finish(); }
        Assert.Equal([new PathEntry("a", 1, 0), new PathEntry("b", 1, 10)], Side(f).Path);
    }

    // FIT timestamps are whole seconds and must strictly increase: a sample in the same whole second as the last one replaces it.
    static RideSample At(double s, double d) => S(0) with { Utc = T0.AddSeconds(s), DistanceM = d };

    [Fact] public void Append_SameWholeSecond_ReplacesPrevious()
    {
        FinishedRide f;
        using (var r = new RideRecorder(_dir, "x", 1000, T0))
        { r.Append(At(0, 0)); r.Append(At(1, 0)); r.Append(At(1.6, 0.5)); r.Append(At(2.6, 9)); f = r.Finish(); }
        Assert.Equal(3, f.Samples);
        var rec = Decode(f.FitPath).RecordMesgs;
        Assert.Equal([0.0, 0.5, 9.0], rec.Select(m => Math.Round((double)m.GetDistance()!.Value, 2)));
    }

    [Fact] public void Recovery_SameWholeSecond_ReplacesPrevious()
    {
        using (var r = new RideRecorder(_dir, "x", 1000, T0)) { r.Append(At(0, 0)); r.Append(At(1, 0)); r.Append(At(1.6, 0.5)); r.Append(At(2.6, 9)); }
        var f = Assert.Single(RideRecorder.RecoverPartials(_dir));
        Assert.Equal(3, f.Samples);
        Assert.Equal([0.0, 0.5, 9.0], Decode(f.FitPath).RecordMesgs.Select(m => Math.Round((double)m.GetDistance()!.Value, 2)));
    }

    // Route progress waits off route: laps come only from on-route riding. 1000 m laps, one sample a second.
    [Fact] public void Laps_OnlyOnRoute()
    {
        static RideSample At(DateTime t0, int s, double d) => S(0) with { Utc = t0.AddSeconds(s), DistanceM = d };
        FinishedRide f;
        // 10 m/s. Off route from ride 1505 m (progress 1505) for 2000 m; back on at the leave point; on to ride 5000 m (progress 3000).
        // The lap in progress when the rider left still counts: it was finished on the route, with the time off route in it.
        using (var r = new RideRecorder(_dir, "x", 1000, T0))
        {
            for (int i = 0; i <= 500; i++)
            {
                r.Append(At(T0, i, 10.0 * i));
                if (i == 150) r.LeftRoute(1505);
                if (i == 350) r.Rejoined(3505, 1505);
            }
            f = r.Finish();
        }
        var sc = Side(f);
        Assert.Equal([new LapSplit(0, 100), new LapSplit(100, 400), new LapSplit(400, 500)], sc.Laps);
        Assert.Equal([new RouteSpan(0, 1505, 0), new RouteSpan(3505, 5000, 1505)], sc.RouteSpans!);

        // 7 m/s. Off route exactly on the lap-2 line (ride 2000 m, between the samples at 1995 m and 2002 m), never back: lap 2 still
        // ends there, and the 1500 m ridden after it count for nothing.
        var t1 = T0.AddHours(1);
        using (var r = new RideRecorder(_dir, "x", 1000, t1))
        {
            for (int i = 0; i <= 500; i++)
            {
                r.Append(At(t1, i, 7.0 * i));
                if (i == 285) r.LeftRoute(2000);
            }
            f = r.Finish();
        }
        Assert.Equal([new LapSplit(0, 143), new LapSplit(143, 286)], Side(f).Laps);
    }

    [Fact] public void Recovery_MidDetour_LastSpanEndsAtTheLeave()
    {
        using (var r = new RideRecorder(_dir, "x", 1000, T0))
            for (int i = 0; i < 30; i++) { r.Append(S(i)); if (i == 20) r.LeftRoute(405); } // a crash off the route: no #rejoin
        Assert.Equal([new RouteSpan(0, 405, 0)], Side(Assert.Single(RideRecorder.RecoverPartials(_dir))).RouteSpans!);
    }

    [Fact] public void LegacyPartial_RecoversAsOneSpan()
    {
        Directory.CreateDirectory(_dir); // an M1–M4 partial: no route lines, and the whole ride was on the loop
        System.IO.File.WriteAllText(Path.Combine(_dir, "20261202-100000.partial.csv"),
            "#route=x;length=1000\n" + string.Join('\n', Enumerable.Range(0, 120).Select(i => Line(S(i)))) + "\n");
        var sc = Side(Assert.Single(RideRecorder.RecoverPartials(_dir)));
        Assert.Equal([new RouteSpan(0, 2380, 0)], sc.RouteSpans!);
        Assert.Equal([new LapSplit(0, 50), new LapSplit(50, 100)], sc.Laps);
    }

    [Theory, InlineData(true), InlineData(false)]
    public void SimulatedFlag_InSidecar_AndKeptByRecovery(bool sim)
    {
        FinishedRide f;
        using (var r = new RideRecorder(_dir, "x", 1000, T0, sim)) { r.Append(S(0)); f = r.Finish(); }
        Assert.Equal(sim, Side(f).Simulated);
        Assert.Equal(sim, System.IO.File.ReadAllText(f.SidecarPath).Contains("\"simulated\": true"));
        using (var r = new RideRecorder(_dir, "x", 1000, T0.AddHours(1), sim)) r.Append(S(0)); // dispose without Finish = crash
        Assert.Equal(sim, Side(Assert.Single(RideRecorder.RecoverPartials(_dir))).Simulated);
    }
}
