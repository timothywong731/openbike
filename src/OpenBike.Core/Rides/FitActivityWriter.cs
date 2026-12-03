using System.Buffers.Binary;
using System.Text;

namespace OpenBike.Core.Rides;

/// <summary>Minimal FIT activity encoder (virtual ride). Field numbers per the FIT profile.</summary>
public static class FitActivityWriter {
  // FIT base types
  const byte Enum = 0x00, U8 = 0x02, S32 = 0x85, U16 = 0x84, U32 = 0x86, U32Z = 0x8C;
  const byte Inv8 = 0xFF; const ushort Inv16 = 0xFFFF;
  const int Sint32Invalid = 0x7FFFFFFF;
  static readonly DateTime Epoch = new(1989, 12, 31, 0, 0, 0, DateTimeKind.Utc);

  // (field number, size, base type)
  static readonly (byte N, byte Size, byte Type)[] FileId = { (0, 1, Enum), (1, 2, U16), (2, 2, U16), (3, 4, U32Z), (4, 4, U32) };
  static readonly (byte, byte, byte)[] Event = { (253, 4, U32), (0, 1, Enum), (1, 1, Enum) };
  static readonly (byte, byte, byte)[] Record = { (253, 4, U32), (0, 4, S32), (1, 4, S32), (2, 2, U16), (3, 1, U8), (4, 1, U8), (5, 4, U32), (6, 2, U16), (7, 2, U16), (30, 1, U8) };
  static readonly (byte, byte, byte)[] Lap = { (253, 4, U32), (2, 4, U32), (7, 4, U32), (8, 4, U32), (9, 4, U32), (254, 2, U16) };
  static readonly (byte, byte, byte)[] Session = { (253, 4, U32), (2, 4, U32), (5, 1, Enum), (6, 1, Enum), (7, 4, U32), (8, 4, U32), (9, 4, U32),
    (14, 2, U16), (15, 2, U16), (16, 1, U8), (17, 1, U8), (18, 1, U8), (19, 1, U8), (20, 2, U16), (21, 2, U16), (22, 2, U16), (25, 2, U16), (26, 2, U16), (254, 2, U16) };
  static readonly (byte, byte, byte)[] Activity = { (253, 4, U32), (0, 4, U32), (1, 2, U16), (2, 1, Enum), (3, 1, Enum), (4, 1, Enum), (5, 4, U32) };

  static ushort Clamp16(double v) => !(v > 0) ? (ushort)0 : v >= Inv16 ? (ushort)(Inv16 - 1) : (ushort)Math.Round(v);
  static byte Clamp8(double v) => !(v > 0) ? (byte)0 : v >= Inv8 ? (byte)(Inv8 - 1) : (byte)Math.Round(v);
  static int Semi(double deg) => double.IsFinite(deg) ? (int)Math.Round(deg * 2147483648.0 / 180.0) : Sint32Invalid;
  static ushort Alt(double m) => double.IsFinite(m) ? Clamp16((m + 500) * 5) : Inv16;
  static uint Ts(DateTime t) => (uint)((t.Kind == DateTimeKind.Unspecified ? DateTime.SpecifyKind(t, DateTimeKind.Utc) : t.ToUniversalTime()) - Epoch).TotalSeconds;
  static uint Ms(double s) => (uint)Math.Round(Math.Max(0, s) * 1000);

  public static void Write(Stream output, IReadOnlyList<RideSample> samples, IReadOnlyList<LapSplit> laps) {
    if (samples.Count == 0) throw new ArgumentException("No samples", nameof(samples));
    var body = new MemoryStream();
    var first = samples[0].Utc; var last = samples[^1].Utc;
    double elapsed = (last - first).TotalSeconds;

    void Def(byte local, ushort global, (byte N, byte Size, byte Type)[] f) {
      body.WriteByte((byte)(0x40 | local)); body.WriteByte(0); body.WriteByte(0); // reserved, little-endian
      Span<byte> g = stackalloc byte[2]; BinaryPrimitives.WriteUInt16LittleEndian(g, global); body.Write(g);
      body.WriteByte((byte)f.Length);
      foreach (var (n, s, t) in f) { body.WriteByte(n); body.WriteByte(s); body.WriteByte(t); }
    }
    void Data(byte local, params object[] vals) {
      body.WriteByte(local);
      Span<byte> b = stackalloc byte[4];
      foreach (var v in vals) switch (v) {
        case byte x: body.WriteByte(x); break;
        case ushort x: BinaryPrimitives.WriteUInt16LittleEndian(b, x); body.Write(b[..2]); break;
        case uint x: BinaryPrimitives.WriteUInt32LittleEndian(b, x); body.Write(b); break;
        case int x: BinaryPrimitives.WriteInt32LittleEndian(b, x); body.Write(b); break;
        default: throw new InvalidOperationException();
      }
    }

    Def(0, 0, FileId); Data(0, (byte)4, (ushort)255, (ushort)1, 1u, Ts(first));
    Def(1, 21, Event); Data(1, Ts(first), (byte)0, (byte)0);

    Def(2, 20, Record);
    foreach (var s in samples)
      Data(2, Ts(s.Utc), Semi(s.Lat), Semi(s.Lon), Alt(s.AltitudeM),
        s.HeartRate is { } hr ? Clamp8(hr) : Inv8, Clamp8(s.CadenceRpm),
        (uint)Math.Max(0, Math.Round(s.DistanceM * 100)), Clamp16(s.SpeedMps * 1000), Clamp16(s.PowerW),
        s.BalanceLeftPct is { } l ? (byte)(0x80 | Clamp8(100 - l)) : Inv8);

    Data(1, Ts(last), (byte)0, (byte)4);

    // Lap distance uses the samples inside the window.
    double LapDist(double a, double b) {
      var inside = samples.Where(s => (s.Utc - first).TotalSeconds >= a && (s.Utc - first).TotalSeconds <= b).ToList();
      return inside.Count == 0 ? 0 : inside[^1].DistanceM - inside[0].DistanceM;
    }
    var splits = laps.Count > 0 ? laps.ToList() : new List<LapSplit> { new(0, elapsed) };
    if (laps.Count > 0 && elapsed - splits[^1].EndS >= 1) splits.Add(new(splits[^1].EndS, elapsed)); // trailing partial lap (FIT only)
    Def(3, 19, Lap);
    for (int i = 0; i < splits.Count; i++) {
      var sp = splits[i]; double secs = sp.EndS - sp.StartS;
      Data(3, Ts(first.AddSeconds(sp.EndS)), Ts(first.AddSeconds(sp.StartS)), Ms(secs), Ms(secs), (uint)Math.Round(LapDist(sp.StartS, sp.EndS) * 100), (ushort)i);
    }

    var hrs = samples.Where(s => s.HeartRate.HasValue).Select(s => s.HeartRate!.Value).ToList();
    double ascent = 0;
    for (int i = 1; i < samples.Count; i++) ascent += Math.Max(0, samples[i].AltitudeM - samples[i - 1].AltitudeM);
    double dTot = samples[^1].DistanceM - samples[0].DistanceM;
    Def(4, 18, Session);
    Data(4, Ts(last), Ts(first), (byte)2, (byte)58, Ms(elapsed), Ms(elapsed), (uint)Math.Max(0, Math.Round(dTot * 100)),
      elapsed > 0 ? Clamp16(dTot / elapsed * 1000) : (ushort)0, Clamp16(samples.Max(s => s.SpeedMps) * 1000),
      hrs.Count > 0 ? Clamp8(hrs.Average()) : Inv8, hrs.Count > 0 ? Clamp8(hrs.Max()) : Inv8,
      Clamp8(samples.Average(s => s.CadenceRpm)), Clamp8(samples.Max(s => s.CadenceRpm)),
      Clamp16(samples.Average(s => s.PowerW)), Clamp16(samples.Max(s => s.PowerW)), Clamp16(ascent),
      (ushort)0, (ushort)splits.Count, (ushort)0);

    Def(5, 34, Activity);
    Data(5, Ts(last), Ms(elapsed), (ushort)1, (byte)0, (byte)26, (byte)1, Ts(last)); // local_timestamp = UTC; no zone is tracked

    var header = new byte[14];
    header[0] = 14; header[1] = 0x20;
    BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(2), 2132);
    BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(4), (uint)body.Length);
    Encoding.ASCII.GetBytes(".FIT").CopyTo(header, 8);
    BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(12), FitCrc.Of(header.AsSpan(0, 12)));
    var bytes = body.ToArray();
    output.Write(header);
    output.Write(bytes);
    Span<byte> c = stackalloc byte[2];
    BinaryPrimitives.WriteUInt16LittleEndian(c, FitCrc.Of(bytes, FitCrc.Of(header)));
    output.Write(c);
  }
}
