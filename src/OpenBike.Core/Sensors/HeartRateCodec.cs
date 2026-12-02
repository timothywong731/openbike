using System.Buffers.Binary;

namespace OpenBike.Core.Sensors;

public readonly record struct HeartRateData(int Bpm, IReadOnlyList<double> RrSeconds);

public static class HeartRateCodec {
  public static HeartRateData Parse(ReadOnlySpan<byte> b) {
    Frame.Need(b, 1, "Heart Rate");
    int flags = b[0], o = 1, bpm;
    Frame.Need(b, (flags & 1) != 0 ? 3 : 2, "Heart Rate");
    if ((flags & 1) != 0) { bpm = BinaryPrimitives.ReadUInt16LittleEndian(b[o..]); o += 2; } else bpm = b[o++];
    if ((flags & 1 << 3) != 0) { Frame.Need(b, o + 2, "Heart Rate"); o += 2; } // energy expended
    var rr = new List<double>();
    if ((flags & 1 << 4) != 0)
      for (; o + 1 < b.Length; o += 2) rr.Add(BinaryPrimitives.ReadUInt16LittleEndian(b[o..]) / 1024.0);
    return new(bpm, rr);
  }
}
