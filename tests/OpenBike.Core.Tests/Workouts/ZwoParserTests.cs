using System.Globalization;
using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Workouts;

public class ZwoParserTests {
  static string Wrap(string body, string head = "") =>
    $"<workout_file><name>T</name><description>D</description>{head}<workout>{body}</workout></workout_file>";

  [Fact] public void Steady_And_Ramps_Map_StartEnd() {
    var w = ZwoParser.Parse(Wrap("""
      <Warmup Duration="600" PowerLow="0.25" PowerHigh="0.75"/>
      <SteadyState Duration="300" Power="0.9"/>
      <Cooldown Duration="300" PowerLow="0.75" PowerHigh="0.45"/>
      """));
    Assert.Equal(3, w.Segments.Count);
    Assert.Equal(new[] { 0.0, 600, 900 }, w.Segments.Select(s => s.StartS));
    Assert.Equal(new[] { (0.25, 0.75), (0.9, 0.9), (0.75, 0.45) }, w.Segments.Select(s => (s.StartTarget, s.EndTarget)));
    Assert.All(w.Segments, s => { Assert.Equal(SegmentKind.Erg, s.Kind); Assert.Equal(TargetUnit.FtpFraction, s.Unit); });
    Assert.Equal(1200, w.DurationS);
    Assert.Equal("T", w.Name);
    Assert.Equal("D", w.Description);
  }

  [Fact] public void IntervalsT_Expands_With_Messages_On_First_Repeat() {
    var w = ZwoParser.Parse(Wrap("""
      <IntervalsT Repeat="3" OnDuration="60" OnPower="1.2" OffDuration="120" OffPower="0.5">
        <textevent timeoffset="10" message="Go!"/>
      </IntervalsT>
      """));
    Assert.Equal(6, w.Segments.Count);
    Assert.Equal(540, w.DurationS);
    Assert.Equal(new[] { 1.2, 0.5, 1.2, 0.5, 1.2, 0.5 }, w.Segments.Select(s => s.StartTarget));
    Assert.Equal(new[] { new CoachMessage(10, "Go!") }, w.Segments[0].Messages);
    Assert.Empty(w.Segments[2].Messages);
  }

  [Fact] public void IntervalsT_Falls_Back_To_PowerOnHigh() {
    var w = ZwoParser.Parse(Wrap("""<IntervalsT Repeat="1" OnDuration="30" OffDuration="30" PowerOnHigh="1.1" PowerOffHigh="0.4"/>"""));
    Assert.Equal(new[] { 1.1, 0.4 }, w.Segments.Select(s => s.StartTarget));
  }

  [Fact] public void FreeRide_And_MaxEffort_Are_Free() {
    var w = ZwoParser.Parse(Wrap("""<FreeRide Duration="60"/><MaxEffort Duration="30"/>"""));
    Assert.Equal(2, w.Segments.Count);
    Assert.All(w.Segments, s => { Assert.Equal(SegmentKind.Free, s.Kind); Assert.Equal(0, s.StartTarget); Assert.Equal(0, s.EndTarget); });
  }

  [Fact] public void Cadence_Attribute_Carried() {
    var w = ZwoParser.Parse(Wrap("""<SteadyState Duration="60" Power="0.5" Cadence="90"/><SteadyState Duration="60" Power="0.5"/>"""));
    Assert.Equal(90, w.Segments[0].CadenceRpm);
    Assert.Null(w.Segments[1].CadenceRpm);
  }

  [Fact] public void Malformed_Throws_FormatException() =>
    Assert.Throws<FormatException>(() => ZwoParser.Parse("<workout_file><workout>"));

  [Fact] public void Doctype_Rejected() =>
    Assert.Throws<FormatException>(() => ZwoParser.Parse(
      "<!DOCTYPE w [<!ENTITY a \"aaaa\">]>" + Wrap("<SteadyState Duration=\"60\" Power=\"0.5\"/>").Replace("<name>T", "<name>&a;")));

  [Fact] public void RunWorkout_Rejected() {
    var ex = Assert.Throws<FormatException>(() => ZwoParser.Parse(Wrap("""<SteadyState Duration="60" Power="0.5"/>""", "<sportType>run</sportType>")));
    Assert.Contains("Not a cycling workout", ex.Message);
  }

  [Fact] public void UnknownElements_Skipped_Counted() {
    var w = ZwoParser.Parse(Wrap("""<Foo Duration="60"/><SteadyState Duration="60" Power="0.5"/>"""), out var skipped);
    Assert.Single(w.Segments);
    Assert.Equal(1, skipped);
  }

  [Fact] public void NonPositiveDuration_Skipped() {
    var w = ZwoParser.Parse(Wrap("""<SteadyState Duration="0" Power="0.5"/><SteadyState Duration="-5" Power="0.5"/><SteadyState Duration="60" Power="0.5"/>"""), out var skipped);
    Assert.Single(w.Segments);
    Assert.Equal(2, skipped);
  }

  [Fact] public void NoSegments_Throws() {
    var ex = Assert.Throws<FormatException>(() => ZwoParser.Parse(Wrap("")));
    Assert.Equal("Workout has no usable segments", ex.Message);
  }

  [Fact] public void HugeRepeat_Capped() {
    var w = ZwoParser.Parse(Wrap("""<IntervalsT Repeat="100000" OnDuration="1" OnPower="1" OffDuration="1" OffPower="0.5"/>"""));
    Assert.Equal(200, w.Segments.Count);
  }

  [Fact] public void InvariantCulture_Numbers() {
    var old = CultureInfo.CurrentCulture;
    CultureInfo.CurrentCulture = new CultureInfo("de-DE");
    try {
      var w = ZwoParser.Parse(Wrap("""<SteadyState Duration="60" Power="0.9"/>"""));
      Assert.Equal(0.9, w.Segments[0].StartTarget);
    } finally { CultureInfo.CurrentCulture = old; }
  }

  [Fact] public void HugeDuration_IsSkippedAndCounted() {
    var w = ZwoParser.Parse(Wrap("""<SteadyState Duration="1e9" Power="0.5"/><SteadyState Duration="60" Power="0.5"/>"""), out var skipped);
    Assert.Single(w.Segments); Assert.Equal(1, skipped);
  }
  [Fact] public void SegmentCount_IsCapped() {
    const string iv = """<IntervalsT Repeat="100" OnDuration="1" OffDuration="1" OnPower="1" OffPower="0.5"/>""";
    var w = ZwoParser.Parse(Wrap(string.Concat(Enumerable.Repeat(iv, 12))), out var skipped);
    Assert.Equal(2000, w.Segments.Count); Assert.Equal(2, skipped);
  }
  [Fact] public void SolidState_IsSteadyState() {
    var w = ZwoParser.Parse(Wrap("""<SolidState Duration="60" Power="0.8"/>"""));
    Assert.Equal(0.8, w.Segments[0].StartTarget);
  }
}
