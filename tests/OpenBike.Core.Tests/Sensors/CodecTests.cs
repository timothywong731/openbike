using System.Globalization;
using OpenBike.Core.Devices;
using OpenBike.Core.Sensors;

namespace OpenBike.Core.Tests.Sensors;

static class Fixture {
  public static IEnumerable<(string Raw, int Pwr, double Cad)> IndoorBikeRows() {
    var lines = File.ReadAllLines(Path.Combine(AppContext.BaseDirectory, "atom_ride_30s.csv"));
    var h = lines[0].Split(',').ToList();
    int iSrc = h.IndexOf("src"), iRaw = h.IndexOf("raw"), iPwr = h.IndexOf("pwr_w"), iCad = h.IndexOf("cad_rpm");
    foreach (var l in lines.Skip(1)) {
      var c = l.Split(',');
      if (c[iSrc] == "ibd")
        yield return (c[iRaw], (int)double.Parse(c[iPwr], CultureInfo.InvariantCulture), double.Parse(c[iCad], CultureInfo.InvariantCulture));
    }
  }
}

public class CodecTests {
  static byte[] H(string hex) => Convert.FromHexString(hex);

  [Fact] public void AtomLeftShifter_OncePerPress() {
    var buttons = new WattbikeButtons();
    buttons.Receive(H("4503C90404000000000000000000000000000000"), 0);
    buttons.Receive(H("4603C90404000000000000000000000000000000"), 1500);
    buttons.Receive(H("4703C90404000000000000000000000000000000"), 1800);
    buttons.Receive(H("4803C90204000000000000000000000000000000"), 1900);
    buttons.Receive(H("4303C90104000000000000000000000000000000"), 2000);
    Assert.Equal(BikeButton.Up, buttons.Read());
    Assert.Equal(BikeButton.Up, buttons.Read());
    Assert.Equal(BikeButton.Down, buttons.Read());
    Assert.Equal(BikeButton.Action, buttons.Read());
    Assert.Null(buttons.Read());
  }

  [Fact] public void AtomRightShifter_ReportsAbsoluteGearsAndSeparateRedPresses() {
    Assert.Equal(Guid.Parse("b4cc1223-bc02-4cae-adb9-1217ad2860d1"), GattIds.Wattbike);
    Assert.Equal(Guid.Parse("b4cc1224-bc02-4cae-adb9-1217ad2860d1"), GattIds.WattbikeNotify);
    var buttons = new WattbikeButtons();
    buttons.Receive(H("2C03055501000000000000000000000000000000"), 0);
    Assert.Null(buttons.Gear);
    buttons.Receive(H("2D03B60B00000000000000000000000000000000"), 0);
    Assert.Equal(11, buttons.Gear);
    buttons.Receive(H("2F03B60C00000000000000000000000000000000"), 240);
    Assert.Equal(12, buttons.Gear);
    buttons.Receive(H("3103B60B00000000000000000000000000000000"), 2220);
    buttons.Receive(H("3303B60A00000000000000000000000000000000"), 2700);
    buttons.Receive(H("3303B6FF00000000000000000000000000000000"), 2900);
    Assert.Equal(10, buttons.Gear);
    Assert.Null(buttons.Read());
    buttons.Receive(H("3403055504000000000000000000000000000000"), 5580);
    buttons.Receive(H("3503055504000000000000000000000000000000"), 6000);
    Assert.Equal(BikeButton.Mode, buttons.Read());
    Assert.Equal(BikeButton.Mode, buttons.Read());
    Assert.Null(buttons.Read());
  }

  [Fact] public void AtomLeftShifter_IgnoresOtherFrames() {
    var buttons = new WattbikeButtons();
    buttons.Receive(H("4503C904"), 0);
    buttons.Receive(H("4503C90804000000000000000000000000000000"), 500);
    buttons.Receive(H("3203C40401000000000000000000000000000000"), 1000);
    buttons.Receive(H("3303CE0101000000000000000000000000000000"), 1500);
    buttons.Receive(H("4D03C30402000000000000000000000000000000"), 2000);
    buttons.Receive(H("4E03B60C00000000000000000000000000000000"), 2500);
    Assert.Null(buttons.Read());
  }

  [Fact] public void IndoorBikeData_RealAtomFrame() {
    var d = FtmsCodec.ParseIndoorBikeData(H("4400750341001200"));
    Assert.Equal(8.85, d.SpeedKmh!.Value, 3); Assert.Equal(32.5, d.CadenceRpm!.Value, 3); Assert.Equal(18, d.PowerW);
  }
  [Fact] public void IndoorBikeData_MatchesWholeFixture() {
    int n = 0;
    foreach (var (raw, pwr, cad) in Fixture.IndoorBikeRows()) {
      var d = FtmsCodec.ParseIndoorBikeData(H(raw)); Assert.Equal(pwr, d.PowerW); Assert.Equal(cad, d.CadenceRpm!.Value, 3); n++;
    }
    Assert.True(n > 0);
  }
  [Fact] public void Ranges_FromProbe() {
    Assert.Equal((40, 2000, 5), FtmsCodec.ParseSupportedPowerRange(H("2800d0070500")));
    Assert.Equal((-10.0, 25.0, 0.1), FtmsCodec.ParseSupportedInclinationRange(H("9cfffa000100")));
  }
  [Fact] public void Commands() {
    Assert.Equal(H("00"), FtmsCodec.RequestControl()); Assert.Equal(H("07"), FtmsCodec.Start());
    Assert.Equal(H("05c800"), FtmsCodec.SetTargetPower(200));
    Assert.Equal(H("110000c2012833"), FtmsCodec.SetSimulation(4.5));
    Assert.Equal(H("11000006ff2833"), FtmsCodec.SetSimulation(-2.5));
  }
  [Fact] public void ControlPointResponse_NotSupported() =>
    Assert.Equal(new ControlPointResponse(0x04, 0x02), FtmsCodec.ParseControlPointResponse(H("800402")));
  [Fact] public void ControlLostFrame() { Assert.True(FtmsCodec.IsControlLost(H("ff"))); Assert.False(FtmsCodec.IsControlLost(H("04"))); }
  [Fact] public void CyclingPower_RealAtomFrame() =>
    Assert.Equal(new CyclingPowerData(18, 59.5), CyclingPowerCodec.Parse(H("0300120077")));
  [Fact] public void HeartRate_Formats() {
    Assert.Equal(152, HeartRateCodec.Parse(H("0098")).Bpm);
    Assert.Equal(152, HeartRateCodec.Parse(H("019800")).Bpm);
    var rr = HeartRateCodec.Parse(H("10980004")); Assert.Equal(152, rr.Bpm); Assert.Equal(1.0, rr.RrSeconds[0], 3);
  }

  [Fact] public void ShortFrames_ThrowFormatException() {
    Assert.Throws<FormatException>(() => FtmsCodec.ParseIndoorBikeData(H("")));
    Assert.Throws<FormatException>(() => FtmsCodec.ParseIndoorBikeData(H("440075")));
    Assert.Throws<FormatException>(() => FtmsCodec.ParseControlPointResponse(H("8004")));
    Assert.Throws<FormatException>(() => FtmsCodec.ParseSupportedPowerRange(H("2800")));
    Assert.Throws<FormatException>(() => FtmsCodec.ParseSupportedInclinationRange(H("")));
    Assert.Throws<FormatException>(() => CyclingPowerCodec.Parse(H("")));
    Assert.Throws<FormatException>(() => CyclingPowerCodec.Parse(H("0300")));
    Assert.Throws<FormatException>(() => CyclingPowerCodec.Parse(H("01001200")));
    Assert.Throws<FormatException>(() => HeartRateCodec.Parse(H("")));
    Assert.Throws<FormatException>(() => HeartRateCodec.Parse(H("01")));
    Assert.Throws<FormatException>(() => FtmsCodec.ParseIndoorBikeData(H("02000000"))); // avg speed bit set, skipped field truncated
    Assert.Throws<FormatException>(() => FtmsCodec.ParseIndoorBikeData(H("1000000000"))); // total distance (3 bytes) truncated
    Assert.Throws<FormatException>(() => HeartRateCodec.Parse(H("085700"))); // energy-expended bit set, 1 of 2 bytes
    Assert.False(FtmsCodec.IsControlLost(H("")));
  }
  [Fact] public void OutOfRangeCommands_Throw() {
    Assert.Throws<ArgumentOutOfRangeException>(() => FtmsCodec.SetTargetPower(40000));
    Assert.Throws<ArgumentOutOfRangeException>(() => FtmsCodec.SetSimulation(4.5, cwKgPerM: 3.0));
    Assert.Throws<ArgumentOutOfRangeException>(() => FtmsCodec.SetSimulation(400));
    Assert.Throws<ArgumentOutOfRangeException>(() => FtmsCodec.SetSimulation(4.5, crr: 0.03));
    Assert.Throws<ArgumentOutOfRangeException>(() => FtmsCodec.SetSimulation(4.5, windMps: 40));
  }
}
