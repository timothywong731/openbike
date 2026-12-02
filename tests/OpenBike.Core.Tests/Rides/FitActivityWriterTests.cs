using Dynastream.Fit;
using OpenBike.Core.Rides;
using DateTime = System.DateTime;

namespace OpenBike.Core.Tests.Rides;

public class FitActivityWriterTests
{
    static List<RideSample> Samples(int n)
    {
        var t0 = new DateTime(2026, 12, 2, 10, 0, 0, DateTimeKind.Utc);
        return Enumerable.Range(0, n).Select(i => new RideSample(t0.AddSeconds(i), 200 + i, 90,
            i is >= 20 and <= 29 ? null : 140, 9.4, i * 9.4, 30.0, 51.53, -0.155, 68, "road", i * 9.4, 1)).ToList();
    }

    static byte[] Write(IReadOnlyList<RideSample> s, IReadOnlyList<LapSplit> l)
    {
        var ms = new MemoryStream();
        FitActivityWriter.Write(ms, s, l);
        return ms.ToArray();
    }

    static FitMessages Decode(byte[] f)
    {
        var d = new Decode(); var b = new MesgBroadcaster(); var l = new FitListener();
        d.MesgEvent += b.OnMesg; d.MesgDefinitionEvent += b.OnMesgDefinition;
        b.MesgEvent += l.OnMesg;
        Assert.True(d.CheckIntegrity(new MemoryStream(f)));
        d.Read(new MemoryStream(f));
        return l.FitMessages;
    }

    [Fact] public void Session_IsVirtualCycling() { var m = Decode(Write(Samples(60), [])); var s = m.SessionMesgs.Single();
      Assert.Equal(Sport.Cycling, s.GetSport()); Assert.Equal(SubSport.VirtualActivity, s.GetSubSport());
      Assert.Equal(Dynastream.Fit.File.Activity, m.FileIdMesgs.Single().GetType()); Assert.Single(m.ActivityMesgs); }
    [Fact] public void Records_RoundTrip() { var r = Decode(Write(Samples(60), [])).RecordMesgs; Assert.Equal(60, r.Count);
      Assert.Equal((ushort)210, r[10].GetPower()); Assert.Equal(94.0f, r[10].GetDistance()!.Value, 1);
      Assert.Equal(30.0f, r[10].GetAltitude()!.Value, 1); Assert.Equal(51.53, r[10].GetPositionLat()!.Value * 180.0 / 2147483648.0, 5);
      Assert.Equal((byte)(0x80 | 32), r[10].GetLeftRightBalance()); }
    [Fact] public void NullHeartRate_IsAbsentNotZero() { var r = Decode(Write(Samples(60), [])).RecordMesgs; Assert.Null(r[25].GetHeartRate()); Assert.Equal((byte)140, r[5].GetHeartRate()); }
    [Fact] public void Laps_WrittenOnePerSplit_ElseOneWhole() {
      Assert.Equal(2, Decode(Write(Samples(60), [new(0, 30), new(30, 59)])).LapMesgs.Count);
      Assert.Single(Decode(Write(Samples(60), [])).LapMesgs); }
    [Fact] public void Session_Totals() { var s = Decode(Write(Samples(60), [])).SessionMesgs.Single();
      Assert.Equal(59.0f, s.GetTotalTimerTime()!.Value, 1); Assert.Equal(59 * 9.4f, s.GetTotalDistance()!.Value, 1);
      Assert.Equal((ushort)230, s.GetAvgPower()); Assert.Equal((ushort)259, s.GetMaxPower()); Assert.Equal((byte)140, s.GetAvgHeartRate());
      Assert.Equal((byte)90, s.GetAvgCadence()); Assert.Equal((ushort)0, s.GetTotalAscent()); Assert.Equal((ushort)1, s.GetNumLaps()); }
}
