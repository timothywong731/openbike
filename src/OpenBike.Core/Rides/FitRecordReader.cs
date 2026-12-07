using System.Buffers.Binary;

namespace OpenBike.Core.Rides;

/// <summary>One Record message: the timestamp (FIT seconds) and whichever of distance, power, cadence and heart rate it holds (null when
/// absent or invalid).</summary>
public readonly record struct FitRecord(uint TimestampS, double? DistanceM, int? PowerW, int? CadenceRpm, int? HeartRate);

/// <summary>Minimal FIT reader: pulls timestamp, distance, power, cadence and heart rate from Record messages.</summary>
public static class FitRecordReader {
  record Def(bool Big, ushort Global, (byte N, int Size)[] Fields, int DevBytes) {
    public int Length => Fields.Sum(f => f.Size) + DevBytes;
  }

  /// <summary>Record messages with a valid timestamp and distance (field 5, uint32, 1/100 m). See ReadRecords.</summary>
  public static IReadOnlyList<(uint TimestampS, double DistanceM)> ReadDistance(Stream fit) =>
    ReadRecords(fit).Where(r => r.DistanceM is not null).Select(r => (r.TimestampS, r.DistanceM!.Value)).ToList();

  /// <summary>Record messages (global 20) with a valid timestamp (field 253, uint32 s): distance (5, uint32, 1/100 m), power (7, uint16 W),
  /// cadence (4, uint8 rpm) and heart rate (3, uint8 bpm). Skips other messages and developer fields. Throws FormatException on a bad
  /// header, bad data size or truncation.</summary>
  public static IReadOnlyList<FitRecord> ReadRecords(Stream fit) {
    var b = new MemoryStream(); fit.CopyTo(b);
    var buf = b.ToArray(); int p = 0;
    void Need(int n) { if (n < 0 || buf.Length - p < n) throw new FormatException("Truncated FIT data"); }
    byte U8() { Need(1); return buf[p++]; }

    Need(12);
    int hs = buf[0];
    if (hs != 12 && hs != 14) throw new FormatException("Bad FIT header size");
    Need(hs);
    if (buf[8] != '.' || buf[9] != 'F' || buf[10] != 'I' || buf[11] != 'T') throw new FormatException("Bad FIT signature");
    uint dataSize = BinaryPrimitives.ReadUInt32LittleEndian(buf.AsSpan(4));
    if (dataSize > (uint)(buf.Length - hs)) throw new FormatException("FIT data size runs past end");
    int end = hs + (int)dataSize; p = hs;

    var defs = new Def?[16]; var rows = new List<FitRecord>();
    while (p < end) {
      byte h = U8(); int local; bool isDef = false;
      if ((h & 0x80) != 0) local = (h >> 5) & 3;            // compressed-timestamp data message
      else { local = h & 0x0F; isDef = (h & 0x40) != 0; }
      if (isDef) {
        Need(5); p++; bool big = buf[p++] == 1;
        ushort g = big ? BinaryPrimitives.ReadUInt16BigEndian(buf.AsSpan(p)) : BinaryPrimitives.ReadUInt16LittleEndian(buf.AsSpan(p)); p += 2;
        int n = U8(); Need(n * 3);
        var f = new (byte, int)[n];
        for (int i = 0; i < n; i++) { f[i] = (buf[p], buf[p + 1]); p += 3; }
        int dev = 0;
        if ((h & 0x20) != 0) { int dn = U8(); Need(dn * 3); for (int i = 0; i < dn; i++) { dev += buf[p + 1]; p += 3; } }
        defs[local] = new Def(big, g, f, dev);
      } else {
        var d = defs[local] ?? throw new FormatException("Data message with unknown local type");
        if (p + d.Length > end) throw new FormatException("FIT message runs past data end");
        if (d.Global == 20) {
          uint? ts = null, dist = null; int? power = null, cad = null, hr = null; int q = p;
          foreach (var (n, size) in d.Fields) {
            if (size == 4 && (n == 253 || n == 5)) {
              uint v = d.Big ? BinaryPrimitives.ReadUInt32BigEndian(buf.AsSpan(q)) : BinaryPrimitives.ReadUInt32LittleEndian(buf.AsSpan(q));
              if (v != uint.MaxValue) { if (n == 253) ts = v; else dist = v; }
            } else if (size == 2 && n == 7) {
              ushort v = d.Big ? BinaryPrimitives.ReadUInt16BigEndian(buf.AsSpan(q)) : BinaryPrimitives.ReadUInt16LittleEndian(buf.AsSpan(q));
              if (v != ushort.MaxValue) power = v;
            } else if (size == 1 && n is (3 or 4) && buf[q] != byte.MaxValue) {
              if (n == 3) hr = buf[q]; else cad = buf[q];
            }
            q += size;
          }
          if (ts is { } t) rows.Add(new FitRecord(t, dist / 100.0, power, cad, hr));
        }
        p += d.Length;
      }
    }
    return rows;
  }
}
