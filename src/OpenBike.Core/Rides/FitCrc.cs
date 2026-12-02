namespace OpenBike.Core.Rides;

static class FitCrc {
  static readonly ushort[] T = {0x0000,0xCC01,0xD801,0x1400,0xF001,0x3C00,0x2800,0xE401,0xA001,0x6C00,0x7800,0xB401,0x5000,0x9C01,0x8801,0x4400};
  public static ushort Update(ushort crc, byte b) { ushort t = T[crc & 0xF]; crc = (ushort)((crc >> 4) & 0x0FFF); crc = (ushort)(crc ^ t ^ T[b & 0xF]);
    t = T[crc & 0xF]; crc = (ushort)((crc >> 4) & 0x0FFF); return (ushort)(crc ^ t ^ T[(b >> 4) & 0xF]); }
  public static ushort Of(ReadOnlySpan<byte> data, ushort crc = 0) { foreach (var b in data) crc = Update(crc, b); return crc; }
}
