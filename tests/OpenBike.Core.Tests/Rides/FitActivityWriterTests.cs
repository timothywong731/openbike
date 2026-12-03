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
    [Fact] public void TrailingPartialLap_AddedToFit() {
      var laps = Decode(Write(Samples(60), [new(0, 30)])).LapMesgs;
      Assert.Equal(2, laps.Count); Assert.Equal(29.0f, laps[1].GetTotalElapsedTime()!.Value, 1); }
    [Fact] public void Laps_Content() {
      var laps = Decode(Write(Samples(60), [new(0, 30), new(30, 59)])).LapMesgs;
      var t0 = new Dynastream.Fit.DateTime(System.DateTime.SpecifyKind(new System.DateTime(2026, 12, 2, 10, 0, 0), DateTimeKind.Utc));
      Assert.Equal(t0.GetTimeStamp(), laps[0].GetStartTime().GetTimeStamp()); Assert.Equal(t0.GetTimeStamp() + 30, laps[1].GetStartTime().GetTimeStamp());
      Assert.Equal(30f, laps[0].GetTotalElapsedTime()!.Value, 1); Assert.Equal(29f, laps[1].GetTotalElapsedTime()!.Value, 1);
      Assert.Equal(30 * 9.4f, laps[0].GetTotalDistance()!.Value, 1); Assert.Equal(29 * 9.4f, laps[1].GetTotalDistance()!.Value, 1);
      Assert.Equal((ushort)0, laps[0].GetMessageIndex()); Assert.Equal((ushort)1, laps[1].GetMessageIndex()); }
    [Fact] public void Events_StartThenStopAll() { var e = Decode(Write(Samples(60), [])).EventMesgs;
      Assert.Equal(2, e.Count); Assert.Equal(Event.Timer, e[0].GetEvent()); Assert.Equal(EventType.Start, e[0].GetEventType());
      Assert.Equal(Event.Timer, e[1].GetEvent()); Assert.Equal(EventType.StopAll, e[1].GetEventType()); }
    [Fact] public void Activity_Content() { var m = Decode(Write(Samples(60), [])); var a = m.ActivityMesgs.Single();
      Assert.Equal((ushort)1, a.GetNumSessions()); Assert.Equal(Activity.Manual, a.GetType()); Assert.Equal(Event.Activity, a.GetEvent());
      Assert.Equal(EventType.Stop, a.GetEventType()); Assert.Equal(m.RecordMesgs[^1].GetTimestamp().GetTimeStamp(), a.GetLocalTimestamp()); }
    [Fact] public void Session_Speed() { var s = Decode(Write(Samples(60), [])).SessionMesgs.Single();
      Assert.Equal(9.4f, s.GetAvgSpeed()!.Value, 2); Assert.Equal(9.4f, s.GetMaxSpeed()!.Value, 2); }
    [Fact] public void UnspecifiedKind_TreatedAsUtc() {
      var wall = new System.DateTime(2026, 12, 2, 10, 0, 0, DateTimeKind.Unspecified);
      var s = Samples(2).Select((x, i) => x with { Utc = wall.AddSeconds(i) }).ToList();
      var r = Decode(Write(s, [])).RecordMesgs;
      Assert.Equal(new Dynastream.Fit.DateTime(System.DateTime.SpecifyKind(wall, DateTimeKind.Utc)).GetTimeStamp(), r[0].GetTimestamp().GetTimeStamp()); }
}
