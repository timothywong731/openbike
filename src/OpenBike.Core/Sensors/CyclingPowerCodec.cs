using System.Buffers.Binary;

namespace OpenBike.Core.Sensors;

/// <summary>BalanceLeftPct is the left pedal share (Atom reports reference = left).</summary>
public readonly record struct CyclingPowerData(int PowerW, double? BalanceLeftPct);

public static class CyclingPowerCodec {
  public static CyclingPowerData Parse(ReadOnlySpan<byte> b) {
    int flags = BinaryPrimitives.ReadUInt16LittleEndian(b);
    int power = BinaryPrimitives.ReadInt16LittleEndian(b[2..]);
    return new(power, (flags & 1) != 0 ? b[4] * 0.5 : null);
  }
}
