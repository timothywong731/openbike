namespace OpenBike.Core.Sensors;

static class Frame {
  /// <summary>Throws FormatException when a BLE frame is shorter than the parser needs.</summary>
  public static void Need(ReadOnlySpan<byte> b, int length, string what) {
    if (b.Length < length) throw new FormatException($"{what} frame too short: need {length} bytes, got {b.Length}.");
  }
}
