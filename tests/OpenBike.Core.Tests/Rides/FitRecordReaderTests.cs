using OpenBike.Core.Ghosts;
using OpenBike.Core.Rides;

namespace OpenBike.Core.Tests.Rides;

public class FitRecordReaderTests {
  static byte[] Fit() {
    var t0 = new DateTime(2026, 1, 1, 8, 0, 0, DateTimeKind.Utc);
    var samples = Enumerable.Range(0, 120).Select(i => new RideSample(t0.AddSeconds(i), 200, 90, 140, 8, i * 8.0, 10, 51.5, -0.1, 50, "r", 0, 1)).ToList();
    var ms = new MemoryStream(); FitActivityWriter.Write(ms, samples, new[] { new LapSplit(0, 119) }); return ms.ToArray();
  }

  [Fact] public void RoundTrip_FitActivityWriter() {
    var r = FitRecordReader.ReadDistance(new MemoryStream(Fit()));
    Assert.Equal(120, r.Count);
    Assert.Equal(480, r[60].DistanceM, 0.5);
    Assert.Equal(1u, r[1].TimestampS - r[0].TimestampS);
  }

  [Fact] public void Truncated_Throws_FormatException() {
    var b = Fit();
    Assert.Throws<FormatException>(() => FitRecordReader.ReadDistance(new MemoryStream(b[..(b.Length / 2)])));
  }

  [Fact] public void BadHeader_Throws_FormatException() {
    var b = Fit(); b[8] = (byte)'X';
    Assert.Throws<FormatException>(() => FitRecordReader.ReadDistance(new MemoryStream(b)));
  }

  static byte[] L(params uint[] v) => v.SelectMany(BitConverter.GetBytes).ToArray();
  static byte[] B(params uint[] v) => v.SelectMany(x => BitConverter.GetBytes(x).Reverse()).ToArray();
  static byte[] Cat(params byte[][] p) => p.SelectMany(x => x).ToArray();
  static byte[] Fit(params byte[][] body) {
    var b = Cat(body);
    return Cat(new byte[] { 14, 0x10, 0, 0 }, L((uint)b.Length), ".FIT"u8.ToArray(), new byte[] { 0, 0 }, b, new byte[] { 0, 0 });
  }
  static readonly byte[] F2 = { 253, 4, 0x86, 5, 4, 0x86 };
  static byte[] DefLe() => Cat(new byte[] { 0x40, 0, 0, 20, 0, 2 }, F2);
  static byte[] Data(byte h, byte[] v) => Cat(new[] { h }, v);
  static IReadOnlyList<(uint TimestampS, double DistanceM)> Read(byte[] b) => FitRecordReader.ReadDistance(new MemoryStream(b));

  [Fact] public void BigEndian_DefinitionAndData() {
    var r = Read(Fit(Cat(new byte[] { 0x40, 0, 1, 0, 20, 2 }, F2), Data(0, B(1000, 250)), Data(0, B(1001, 400))));
    Assert.Equal(new[] { (1000u, 2.5), (1001u, 4.0) }, r);
  }

  [Fact] public void DeveloperFields_Skipped() {
    var def = Cat(new byte[] { 0x60, 0, 0, 20, 0, 2 }, F2, new byte[] { 1, 0, 3, 0 }); // 1 dev field: num0, size3
    var r = Read(Fit(def, Data(0, Cat(L(10, 100), new byte[] { 9, 9, 9 })), Data(0, Cat(L(11, 200), new byte[] { 9, 9, 9 }))));
    Assert.Equal(new[] { (10u, 1.0), (11u, 2.0) }, r);
  }

  [Fact] public void CompressedTimestampHeader_Read() {
    var r = Read(Fit(DefLe(), Data(0, L(10, 100)), Data(0x85, L(11, 200)), Data(0, L(12, 300))));
    Assert.Equal(3, r.Count); Assert.Equal(3.0, r[2].DistanceM);
  }

  [Fact] public void InvalidValue_Skipped() =>
    Assert.Single(Read(Fit(DefLe(), Data(0, L(10, 100)), Data(0, L(11, uint.MaxValue)))));

  [Fact] public void UnknownLocalType_Throws() =>
    Assert.Throws<FormatException>(() => Read(Fit(DefLe(), Data(3, L(10, 100)))));

  [Fact] public void TruncatedMessage_InsideLoop_Throws() =>
    Assert.Throws<FormatException>(() => Read(Fit(DefLe(), Data(0, L(10)))));

  [Fact] public void TruncatedDefinition_InsideLoop_Throws() =>
    Assert.Throws<FormatException>(() => Read(Fit(DefLe()[..8])));

  [Fact] public void FromFit_DropsDecreasingDistance_RebasesTime() {
    var c = GhostCurve.FromFit(new MemoryStream(Fit(DefLe(), Data(0, L(100, 0)), Data(0, L(101, 500)), Data(0, L(102, 300)), Data(0, L(103, 1000)))));
    Assert.Equal(3, c.DurationS, 6); Assert.Equal(10, c.LengthM, 6); Assert.Equal(5, c.DistanceAt(1), 6);
  }

  [Fact] public void FromFit_TooFewRecords_Throws_FormatException() {
    Assert.Throws<FormatException>(() => GhostCurve.FromFit(new MemoryStream(Fit(DefLe()))));
    Assert.Throws<FormatException>(() => GhostCurve.FromFit(new MemoryStream(Fit(DefLe(), Data(0, L(1, 5))))));
  }
}
