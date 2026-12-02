using OpenBike.Ble.Windows;
using OpenBike.Core.Devices;

// Usage: dotnet run --project tools/BleProbe -- [--seconds 15] [--scan 15] [--hr <name substring>] [--grade-steps "8:15,0:5"] [--hold <seconds>]
string? Arg(string name) { var i = Array.IndexOf(args, name); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }
var seconds = int.Parse(Arg("--seconds") ?? "15");
var scanSeconds = int.Parse(Arg("--scan") ?? "15");
var hrName = Arg("--hr");
var hold = Arg("--hold") is { } h ? int.Parse(h) : 0; // hold mode: connect both, never disconnect, no grade steps
var gradeSteps = (Arg("--grade-steps") ?? "8:15,0:5").Split(','); // grade%:seconds pairs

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
using var bikeLoop = new ReconnectLoop(bike.ConnectAsync, TimeProvider.System);
bike.StateChanged += s => { Console.WriteLine($"[bike] {s}"); bikeLoop.OnStateChanged(s); };
BikeReading? lastBike = null; bike.Reading += r => lastBike = r;
await bike.ConnectAsync(default);
Console.WriteLine($"Limits: {bike.Limits}");

await using var hr = new WinHeartRate(hrDev?.Address ?? 0);
HeartRateReading? lastHr = null;
using var hrLoop = new ReconnectLoop(hr.ConnectAsync, TimeProvider.System);
if (hrDev is not null) {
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
