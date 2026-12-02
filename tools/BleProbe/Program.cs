using OpenBike.Ble.Windows;
using OpenBike.Core.Devices;

// Usage: dotnet run --project tools/BleProbe -- [--seconds 15] [--scan 15] [--hr <name substring>]
string? Arg(string name) { var i = Array.IndexOf(args, name); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }
var seconds = int.Parse(Arg("--seconds") ?? "15");
var scanSeconds = int.Parse(Arg("--scan") ?? "15");
var hrName = Arg("--hr");

Console.WriteLine($"Scanning {scanSeconds}s...");
var found = new Dictionary<ulong, DiscoveredDevice>();
await foreach (var d in new WinBleScanner().ScanAsync(TimeSpan.FromSeconds(scanSeconds), default)) found[d.Address] = d;
foreach (var d in found.Values.OrderByDescending(d => d.Rssi))
  Console.WriteLine($"  {d.Address:X12}  {d.Name,-28} rssi {d.Rssi,4}  {(d.AdvertisesFtms ? "FTMS " : "")}{(d.AdvertisesHeartRate ? "HR" : "")}");

var bikeDev = found.Values.FirstOrDefault(d => d.Name.StartsWith("WattbikeAtom", StringComparison.OrdinalIgnoreCase));
var hrDev = hrName is not null
  ? found.Values.FirstOrDefault(d => d.Name.Contains(hrName, StringComparison.OrdinalIgnoreCase))
  : found.Values.FirstOrDefault(d => d.AdvertisesHeartRate && d != bikeDev);
Console.WriteLine($"Bike: {bikeDev?.Name ?? "NOT FOUND"}   HR: {hrDev?.Name ?? "NOT FOUND"}");
if (bikeDev is null) return 1;

await using var bike = new WinFtmsBike(bikeDev.Address);
bike.StateChanged += s => Console.WriteLine($"[bike] {s}");
BikeReading? lastBike = null; bike.Reading += r => lastBike = r;
await bike.ConnectAsync(default);
Console.WriteLine($"Limits: {bike.Limits}");

await using var hr = new WinHeartRate(hrDev?.Address ?? 0);
HeartRateReading? lastHr = null;
if (hrDev is not null) {
  hr.StateChanged += s => Console.WriteLine($"[hr] {s}");
  hr.Reading += r => lastHr = r;
  try { await hr.ConnectAsync(default); } catch (Exception e) { Console.WriteLine($"HR connect failed: {e.Message}"); }
}

for (var i = 0; i < seconds; i++) {
  await Task.Delay(1000);
  Console.WriteLine($"{lastBike?.PowerW ?? -1,5} W {lastBike?.CadenceRpm ?? -1,6:0.#} rpm {lastHr?.Bpm ?? -1,4} bpm  balL {lastBike?.BalanceLeftPct?.ToString("0.#") ?? "-"}");
}

Console.WriteLine($"SetGrade(2.0) -> {await bike.SetGradeAsync(2.0, default)}");
await Task.Delay(3000);
Console.WriteLine($"SetGrade(0)   -> {await bike.SetGradeAsync(0, default)}");
return 0;
