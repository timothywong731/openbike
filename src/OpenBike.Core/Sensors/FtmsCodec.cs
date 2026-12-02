using System.Buffers.Binary;

namespace OpenBike.Core.Sensors;

public readonly record struct IndoorBikeData(double? SpeedKmh, double? CadenceRpm, int? PowerW);

/// <summary>Result == 0x01 means success.</summary>
public readonly record struct ControlPointResponse(byte RequestOpCode, byte Result);

public static class FtmsCodec {
  static ushort U16(ReadOnlySpan<byte> b, int o) => BinaryPrimitives.ReadUInt16LittleEndian(b[o..]);
  static short S16(ReadOnlySpan<byte> b, int o) => BinaryPrimitives.ReadInt16LittleEndian(b[o..]);

  public static IndoorBikeData ParseIndoorBikeData(ReadOnlySpan<byte> b) {
    Frame.Need(b, 2, "Indoor Bike Data");
    int flags = U16(b, 0), o = 2;
    double? speed = null, cad = null; int? pwr = null;
    if ((flags & 1) == 0) { Frame.Need(b, o + 2, "Indoor Bike Data"); speed = U16(b, o) * 0.01; o += 2; }
    if ((flags & 1 << 1) != 0) { Frame.Need(b, o + 2, "Indoor Bike Data"); o += 2; }
    if ((flags & 1 << 2) != 0) { Frame.Need(b, o + 2, "Indoor Bike Data"); cad = U16(b, o) * 0.5; o += 2; }
    if ((flags & 1 << 3) != 0) { Frame.Need(b, o + 2, "Indoor Bike Data"); o += 2; }
    if ((flags & 1 << 4) != 0) { Frame.Need(b, o + 3, "Indoor Bike Data"); o += 3; }
    if ((flags & 1 << 5) != 0) { Frame.Need(b, o + 2, "Indoor Bike Data"); o += 2; }
    if ((flags & 1 << 6) != 0) { Frame.Need(b, o + 2, "Indoor Bike Data"); pwr = S16(b, o); }
    return new(speed, cad, pwr);
  }

  public static (int MinW, int MaxW, int StepW) ParseSupportedPowerRange(ReadOnlySpan<byte> b) {
    Frame.Need(b, 6, "Supported Power Range");
    return (S16(b, 0), S16(b, 2), U16(b, 4));
  }

  public static (double MinPct, double MaxPct, double StepPct) ParseSupportedInclinationRange(ReadOnlySpan<byte> b) {
    Frame.Need(b, 6, "Supported Inclination Range");
    return (S16(b, 0) * 0.1, S16(b, 2) * 0.1, U16(b, 4) * 0.1);
  }

  public static byte[] RequestControl() => [0x00];
  public static byte[] Start() => [0x07];

  public static byte[] SetTargetPower(int watts) {
    var r = new byte[3]; r[0] = 0x05;
    BinaryPrimitives.WriteInt16LittleEndian(r.AsSpan(1), Fit(watts, short.MinValue, short.MaxValue, nameof(watts)));
    return r;
  }

  public static byte[] SetSimulation(double gradePct, double crr = 0.004, double cwKgPerM = 0.51, double windMps = 0) {
    var r = new byte[7]; r[0] = 0x11;
    BinaryPrimitives.WriteInt16LittleEndian(r.AsSpan(1), Fit(Math.Round(windMps / 0.001), short.MinValue, short.MaxValue, nameof(windMps)));
    BinaryPrimitives.WriteInt16LittleEndian(r.AsSpan(3), Fit(Math.Round(gradePct / 0.01), short.MinValue, short.MaxValue, nameof(gradePct)));
    r[5] = (byte)Fit(Math.Round(crr / 0.0001), 0, byte.MaxValue, nameof(crr));
    r[6] = (byte)Fit(Math.Round(cwKgPerM / 0.01), 0, byte.MaxValue, nameof(cwKgPerM));
    return r;
  }

  // Throws instead of wrapping; clamping to bike limits is the caller's job.
  static short Fit(double v, double min, double max, string name) =>
    v >= min && v <= max ? (short)v : throw new ArgumentOutOfRangeException(name, v, $"Value cannot be encoded in the FTMS field (range {min}..{max}).");

  public static ControlPointResponse ParseControlPointResponse(ReadOnlySpan<byte> b) {
    Frame.Need(b, 3, "Control Point response");
    return new(b[1], b[2]);
  }

  public static bool IsControlLost(ReadOnlySpan<byte> statusFrame) => statusFrame.Length > 0 && statusFrame[0] == 0xFF;
}
