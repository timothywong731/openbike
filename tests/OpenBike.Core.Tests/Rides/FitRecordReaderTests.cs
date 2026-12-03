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
}
