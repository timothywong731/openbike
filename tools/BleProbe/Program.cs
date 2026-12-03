using OpenBike.Ble.Windows;
using OpenBike.Core.Devices;
using OpenBike.Core.Diagnostics;

// Usage: dotnet run --project tools/BleProbe -- [--seconds 15] [--scan 15] [--hr <name substring>] [--grade-steps "8:15,0:5"] [--hold <seconds>]
//   [--bike-addr <hex>] [--hr-addr <hex>]: connect by address like the game does (a device held by another app doesn't advertise)
//   [--hr-preset None|Balanced|PowerOptimized|ThroughputOptimized]: link preset for the HR (default PowerOptimized, like the game's HrLinkPreset)
string? Arg(string name) { var i = Array.IndexOf(args, name); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }
var seconds = int.Parse(Arg("--seconds") ?? "15");
var scanSeconds = int.Parse(Arg("--scan") ?? "15");
var hrName = Arg("--hr");
var hold = Arg("--hold") is { } h ? int.Parse(h) : 0; // hold mode: connect both, never disconnect, no grade steps
var gradeSteps = (Arg("--grade-steps") ?? "8:15,0:5").Split(','); // grade%:seconds pairs
DiagLog.Sink = line => Console.WriteLine("[ble] " + line); // same diagnostics lines the game writes to %APPDATA%\OpenBike\logs

Console.WriteLine($"Scanning {scanSeconds}s...");
var found = new Dictionary<ulong, DiscoveredDevice>();
await foreach (var d in new WinBleScanner().ScanAsync(TimeSpan.FromSeconds(scanSeconds), default)) found[d.Address] = d;
foreach (var d in found.Values.OrderByDescending(d => d.Rssi))
  Console.WriteLine($"  {d.Address:X12}  {d.Name,-28} rssi {d.Rssi,4}  {(d.AdvertisesFtms ? "FTMS " : "")}{(d.AdvertisesHeartRate ? "HR" : "")}");

var bikeDev = found.Values.FirstOrDefault(d => d.Name.StartsWith("WattbikeAtom", StringComparison.OrdinalIgnoreCase));
var hrDev = hrName is not null
  ? found.Values.FirstOrDefault(d => d.Name.Contains(hrName, StringComparison.OrdinalIgnoreCase))
  : found.Values.FirstOrDefault(d => d.AdvertisesHeartRate && d != bikeDev);
ulong? Hex(string k) => Arg(k) is { } v ? Convert.ToUInt64(v, 16) : null;
var bikeAddr = Hex("--bike-addr") ?? bikeDev?.Address; var hrAddr = Hex("--hr-addr") ?? hrDev?.Address;
Console.WriteLine($"Bike: {bikeDev?.Name ?? "not in scan"} {bikeAddr:X12}   HR: {hrDev?.Name ?? "not in scan"} {hrAddr:X12}");
if (bikeAddr is null) return 1;

await using var bike = new WinFtmsBike(bikeAddr.Value);
using var bikeLoop = new ReconnectLoop(bike.ConnectAsync, TimeProvider.System, $"bike {bikeAddr:X12}");
bike.StateChanged += s => { Console.WriteLine($"[bike] {s}"); bikeLoop.OnStateChanged(s); };
BikeReading? lastBike = null; bike.Reading += r => lastBike = r;
try { await bike.ConnectAsync(default); } catch (Exception e) { Console.WriteLine($"Bike connect failed (the loop keeps trying): {e.Message}"); }
Console.WriteLine($"Limits: {bike.Limits}");

await using var hr = new WinHeartRate(hrAddr ?? 0, LinkPresets.Parse(Arg("--hr-preset"), LinkPresets.HrDefault));
HeartRateReading? lastHr = null;
using var hrLoop = new ReconnectLoop(hr.ConnectAsync, TimeProvider.System, $"hr {hrAddr ?? 0:X12}");
if (hrAddr is not null) {
  hr.StateChanged += s => { Console.WriteLine($"[hr] {s}"); hrLoop.OnStateChanged(s); };
  hr.Reading += r => lastHr = r;
  try { await hr.ConnectAsync(default); } catch (Exception e) { Console.WriteLine($"HR connect failed: {e.Message}"); }
}

async Task Tick() {
  await Task.Delay(1000);
  var now = DateTime.UtcNow;
  bool Live(LinkState s, DateTime? t) => s == LinkState.Connected && t is { } u && (now - u).TotalSeconds <= 3;
  var bl = Live(bike.State, lastBike?.Utc);
  var hl = Live(hr.State, lastHr?.Utc);
  Console.WriteLine($"{(bl ? lastBike!.Value.PowerW.ToString() : "--"),5} W {(bl ? lastBike!.Value.CadenceRpm.ToString("0.#") : "--"),6} rpm {(hl ? lastHr!.Value.Bpm.ToString() : "--"),4} bpm  balL {(bl ? lastBike!.Value.BalanceLeftPct?.ToString("0.#") ?? "-" : "--")}");
}

for (var i = 0; i < (hold > 0 ? hold : seconds); i++) await Tick();
if (hold > 0) return 0;

foreach (var step in gradeSteps) {
  var (g, secs) = (double.Parse(step.Split(':')[0]), int.Parse(step.Split(':')[1]));
  var ok = await bike.SetGradeAsync(g, default);
  Console.WriteLine($"grade {g:0.0}% for {secs} s -> {ok}");
  for (var i = 0; i < secs; i++) await Tick();
}
return 0;
