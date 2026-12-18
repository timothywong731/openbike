namespace OpenBike.Core.Sensors;

public static class GattIds {
  public static Guid FromShort(ushort id) => new($"0000{id:x4}-0000-1000-8000-00805f9b34fb");

  public static readonly Guid Ftms = FromShort(0x1826);
  public static readonly Guid IndoorBikeData = FromShort(0x2AD2);
  public static readonly Guid FtmsFeature = FromShort(0x2ACC);
  public static readonly Guid FtmsControlPoint = FromShort(0x2AD9);
  public static readonly Guid FtmsStatus = FromShort(0x2ADA);
  public static readonly Guid SupportedPowerRange = FromShort(0x2AD8);
  public static readonly Guid SupportedInclinationRange = FromShort(0x2AD5);
  public static readonly Guid CyclingPower = FromShort(0x1818);
  public static readonly Guid CyclingPowerMeasurement = FromShort(0x2A63);
  public static readonly Guid HeartRate = FromShort(0x180D);
  public static readonly Guid HeartRateMeasurement = FromShort(0x2A37);
  public static readonly Guid Wattbike = new("b4cc1223-bc02-4cae-adb9-1217ad2860d1");
  public static readonly Guid WattbikeNotify = new("b4cc1224-bc02-4cae-adb9-1217ad2860d1");
}
