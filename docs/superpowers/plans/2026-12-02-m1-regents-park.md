# M1 "Regent's Park on Windows" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ride the Regent's Park Outer Circle on the owner's Wattbike Atom, in a game-style 3D world. M1 covers:
- live power, cadence and heart rate, plus gradient resistance (SIM mode);
- the HUD in layout A;
- a crash-safe ride saved as `.FIT`;
- installation from an MSI.

**Architecture:**
- **OpenBike.Core** (plain .NET) holds all logic: sensor codecs, connector interfaces and simulators, physics, trainer control, route geometry, the ride session, recording and the FIT encoder. It is unit-tested against the real Atom bytes.
- **OpenBike.Ble.Windows** implements the connectors with WinRT GATT.
- **The Godot 4 .NET game** hosts both in-process and only renders and handles input.
- **A Python pipeline** (`tools/worldbuild`) turns OSM data and Environment Agency 1 m LiDAR into world data files. The game builds the meshes from these at load time.

**Tech Stack:**
- C# on .NET 10, with xUnit, `Microsoft.Extensions.TimeProvider.Testing`, and `Garmin.FIT.Sdk` (tests only).
- Godot 4.x .NET (latest stable, ≥ 4.6) on the **Mobile** renderer.
- WinRT `Windows.Devices.Bluetooth`.
- Python 3.13 with pyproj, shapely, numpy, rasterio, requests and pytest.
- WiX Toolset v5+ (`dotnet tool`).

**Spec:** `docs/superpowers/specs/2026-12-02-openbike-design.md` (read it first; this plan implements milestone 1 of §7).

## Global Constraints

- **Offline.** Nothing at ride time touches the network; only the world pipeline (build time) does.
- **Windows 11 only for v1, but Android-portable.**
  - Game code uses only `IBikeConnector`, `IHeartRateConnector` and `IDeviceScanner`; WinRT code lives only in `src/OpenBike.Ble.Windows`.
  - UI works with mouse and touch.
  - Use the Mobile renderer, and give every big mesh a near and a far LOD.
- **Atom limits.**
  - ERG is 40–2000 W in 5 W steps; grade is −10.0% to +25.0% in 0.1% steps. Read them at runtime and use these only as defaults.
  - There is no resistance-level target, and the app never models gears.
  - Data arrives at ~2 Hz from `0x2AD2`.
- **Control sequence:** subscribe to `0x2AD2`, `0x2ADA` and `0x2AD9`; send Request Control `0x00`, then Start `0x07`, then `0x11` (SIM) or `0x05` (ERG); re-request control on status `0xFF`.
- **SIM:** sent grade = road grade × trainer difficulty (default **50%**), clamped to the bike's range. Send only on a change of ≥ 0.1%, at most every 500 ms. Road grade is a ~10 m look-ahead.
- **Physics defaults** live in one JSON file: bike 8 kg, Crr 0.004, CdA 0.32 m², air density 1.225 kg/m³, drivetrain loss 2%, g 9.81.
- **No drafting in M1.**
- **Recording:**
  - **Sampling:** 1 Hz, appended and flushed to disk continuously, so a crash loses at most a few seconds.
  - **Output:** a FIT activity with sport = cycling (2) and sub_sport = virtual_activity (58), in `Documents\OpenBike\Rides\`, plus a JSON sidecar.
  - **Sidecar contents:** route id, direction, lap splits, and the actual path as (road id, dir, time).
  - **Ghosts and best times** come only from complete laps.
- **Encoders and dependencies:**
  - **FIT:** our own encoder; `Garmin.FIT.Sdk` is used **only in tests**.
  - **Code licence:** MIT.
  - **OSM-derived world data:** ODbL; EA terrain needs its OGL attribution.
  - **Assets:** CC0 or CC BY only, never NC or "NoAI".
  - **Git:** generated world data is not committed.
- **Floating origin is deferred to M5.** M1 uses the area's fixed `origin` from `world.json`, because Regent's Park is under 3 km across. `// ponytail: fixed origin; add floating origin when the London network exceeds ~5 km from origin`
- **Look: game-style.** Bright, saturated, stylised and sunny; never photoreal.
- **Roads:** every road is real. Side streets are visible but closed. The roads are empty: no traffic and no lights.
- **Units:** metric.
- **Installer:** an unsigned MSI with a Start-menu shortcut and a clean uninstall that leaves `Documents\OpenBike` alone.

## Review Focus

1. **Bluetooth drops mid-ride, or the Wattbike Hub app grabs the bike.** The ride keeps going at 0 W, the HUD dot turns red, reconnects back off at 1, 2, 4, 8, 15, 15… s, and recording continues. Tests: Task 2 `ReconnectLoopTests`, Task 10 `Disconnect_KeepsRiding_AtZeroWatts`.
2. **The app is killed or the power is cut mid-ride.** On next launch the partial ride, including a half-written last line, becomes a FIT and a sidecar marked `recovered`. Test: Task 6 `RecoverPartials_TruncatedLastLine`.
3. **The watch isn't broadcasting, or HR goes stale for more than 5 s.** HR shows "--", and the FIT has *no* HR values rather than zeros. Tests: Task 5 `NullHeartRate_IsAbsentNotZero`, Task 10 `StaleHeartRate_IsNull`.
4. **The bike refuses a command or reports control lost.** The grade is clamped to the bike's limits, a "control lost" frame is detected, and a resend happens after reconnect. Tests: Task 1 `ControlLostFrame`, Task 4 `Grade_ClampedToBikeLimits`, `Resends_AfterReconnect`.
5. **Stopping, coasting, and steep descents.** Speed decays to 0 with no NaN and no rolling backwards, and a −5% descent reaches a sane terminal speed of ~13.8 m/s. Tests: Task 4 `ZeroPower_Uphill_StopsWithoutRollingBack`, `ZeroPower_Downhill_TerminalSpeed`.

---

### Task 1: Solution skeleton + sensor codecs

**Files:**
- Create: `OpenBike.sln`, `Directory.Build.props` (nullable enable, `LangVersion latest`, `TreatWarningsAsErrors` true), `LICENSE` (MIT), `.gitignore` (append these lines: `bin/`, `obj/`, `.godot/`, `.venv/`, `build/`, `game/world_data/`, `tools/godot/`, `tools/worldbuild/data/`).
- Create: `src/OpenBike.Core/OpenBike.Core.csproj` (`net10.0`), `src/OpenBike.Core/Sensors/GattIds.cs`, `FtmsCodec.cs`, `CyclingPowerCodec.cs`, `HeartRateCodec.cs`.
- Test: `tests/OpenBike.Core.Tests/OpenBike.Core.Tests.csproj` (`net10.0`, xunit, references Core), `tests/OpenBike.Core.Tests/Sensors/CodecTests.cs`. The fixture `tests/fixtures/atom_ride_30s.csv` is copied to the output directory.

**Interfaces:**
- Produces (namespace `OpenBike.Core.Sensors`):
  - `static class GattIds { Guid FromShort(ushort id); Guid Ftms, IndoorBikeData, FtmsFeature, FtmsControlPoint, FtmsStatus, SupportedPowerRange, SupportedInclinationRange, CyclingPower, CyclingPowerMeasurement, HeartRate, HeartRateMeasurement; }` (base UUID `0000xxxx-0000-1000-8000-00805f9b34fb`)
  - `readonly record struct IndoorBikeData(double? SpeedKmh, double? CadenceRpm, int? PowerW)`
  - `readonly record struct ControlPointResponse(byte RequestOpCode, byte Result)` where `Result == 0x01` means success.
  - `static class FtmsCodec`, with:
    - `IndoorBikeData ParseIndoorBikeData(ReadOnlySpan<byte>)`
    - `(int MinW, int MaxW, int StepW) ParseSupportedPowerRange(ReadOnlySpan<byte>)`
    - `(double MinPct, double MaxPct, double StepPct) ParseSupportedInclinationRange(ReadOnlySpan<byte>)`
    - `byte[] RequestControl()`, `byte[] Start()`, `byte[] SetTargetPower(int watts)`
    - `byte[] SetSimulation(double gradePct, double crr = 0.004, double cwKgPerM = 0.51, double windMps = 0)`
    - `ControlPointResponse ParseControlPointResponse(ReadOnlySpan<byte>)`
    - `bool IsControlLost(ReadOnlySpan<byte> statusFrame)`
  - `readonly record struct CyclingPowerData(int PowerW, double? BalanceLeftPct)` and `static class CyclingPowerCodec { CyclingPowerData Parse(ReadOnlySpan<byte>); }`
  - `readonly record struct HeartRateData(int Bpm, IReadOnlyList<double> RrSeconds)` and `static class HeartRateCodec { HeartRateData Parse(ReadOnlySpan<byte>); }`

- [ ] **Step 1: Create the solution and projects**

Run: `dotnet new sln -n OpenBike; dotnet new classlib -o src/OpenBike.Core -f net10.0; dotnet new xunit -o tests/OpenBike.Core.Tests -f net10.0; dotnet sln add src/OpenBike.Core tests/OpenBike.Core.Tests; dotnet add tests/OpenBike.Core.Tests reference src/OpenBike.Core`
Expected: `dotnet build` succeeds.

- [ ] **Step 2: Write the failing tests** (the byte vectors are real Atom frames from the fixture)

```csharp
public class CodecTests {
  static byte[] H(string hex) => Convert.FromHexString(hex);

  [Fact] public void IndoorBikeData_RealAtomFrame() {
    var d = FtmsCodec.ParseIndoorBikeData(H("4400750341001200"));
    Assert.Equal(8.85, d.SpeedKmh!.Value, 3); Assert.Equal(32.5, d.CadenceRpm!.Value, 3); Assert.Equal(18, d.PowerW);
  }
  [Fact] public void IndoorBikeData_MatchesWholeFixture() { // every ibd row: parsed power == pwr_w column, cadence == cad_rpm
    foreach (var (raw, pwr, cad) in Fixture.IndoorBikeRows()) {
      var d = FtmsCodec.ParseIndoorBikeData(H(raw)); Assert.Equal(pwr, d.PowerW); Assert.Equal(cad, d.CadenceRpm!.Value, 3);
    }
  }
  [Fact] public void Ranges_FromProbe() {
    Assert.Equal((40, 2000, 5), FtmsCodec.ParseSupportedPowerRange(H("2800d0070500")));
    Assert.Equal((-10.0, 25.0, 0.1), FtmsCodec.ParseSupportedInclinationRange(H("9cfffa000100")));
  }
  [Fact] public void Commands() {
    Assert.Equal(H("00"), FtmsCodec.RequestControl()); Assert.Equal(H("07"), FtmsCodec.Start());
    Assert.Equal(H("05c800"), FtmsCodec.SetTargetPower(200));
    Assert.Equal(H("110000c2012833"), FtmsCodec.SetSimulation(4.5));
    Assert.Equal(H("11000006ff2833"), FtmsCodec.SetSimulation(-2.5)); // -250 = 0xff06
  }
  [Fact] public void ControlPointResponse_NotSupported() =>
    Assert.Equal(new ControlPointResponse(0x04, 0x02), FtmsCodec.ParseControlPointResponse(H("800402")));
  [Fact] public void ControlLostFrame() { Assert.True(FtmsCodec.IsControlLost(H("ff"))); Assert.False(FtmsCodec.IsControlLost(H("04"))); }
  [Fact] public void CyclingPower_RealAtomFrame() =>
    Assert.Equal(new CyclingPowerData(18, 59.5), CyclingPowerCodec.Parse(H("0300120077")));
  [Fact] public void HeartRate_Formats() {
    Assert.Equal(152, HeartRateCodec.Parse(H("0098")).Bpm);
    Assert.Equal(152, HeartRateCodec.Parse(H("019800")).Bpm);
    var rr = HeartRateCodec.Parse(H("10980004")); Assert.Equal(152, rr.Bpm); Assert.Equal(1.0, rr.RrSeconds[0], 3);
  }
}
```
`Fixture.IndoorBikeRows()` is a small test helper that reads `atom_ride_30s.csv` and yields `(raw, int pwr_w, double cad_rpm)` for rows where `src == "ibd"`.

- [ ] **Step 3: Run, verify the build fails** (types missing): `dotnet test`

- [ ] **Step 4: Implement the codecs in the files listed above.**
  - **`0x2AD2` flags:** bit0 = 0 means instantaneous speed (uint16, 0.01 km/h) is present. Then, in order, each field only if its flag bit is set:
    - bit1: avg speed (2 bytes)
    - bit2: inst cadence (uint16, 0.5 rpm)
    - bit3: avg cadence (2 bytes)
    - bit4: total distance (3 bytes)
    - bit5: resistance (2 bytes)
    - bit6: inst power (sint16)
  - **CPS:** flags are uint16, then power is sint16; if flag bit0 is set, a balance byte follows at 0.5% resolution (this is the left pedal on the Atom, because flags bit1 = reference left).
  - **HRM:** flags bit0 selects a uint16 rather than uint8 value; bit4 means RR intervals (uint16, 1/1024 s) follow.
  - **0x11 scaling:** wind sint16 at 0.001 m/s, grade sint16 at 0.01%, Crr uint8 at 0.0001, Cw uint8 at 0.01 kg/m.

- [ ] **Step 5: Run the tests and verify they pass:** `dotnet test` → all PASS.

- [ ] **Step 6: Commit:** `git add -A && git commit -m "feat(core): solution skeleton and FTMS/CPS/HR codecs"`

---

### Task 2: Connector interfaces, simulators, reconnect, Windows BLE (hardware gate)

**Files:**
- Create: `src/OpenBike.Core/Devices/Connectors.cs` (interfaces and records), `SimulatedBike.cs`, `SimulatedHeartRate.cs`, `ReconnectLoop.cs`.
- Create: `src/OpenBike.Ble.Windows/OpenBike.Ble.Windows.csproj` (`net10.0-windows10.0.19041.0`, references Core), `WinBleScanner.cs`, `WinFtmsBike.cs`, `WinHeartRate.cs`.
- Create: `tools/BleProbe/BleProbe.csproj` (console, `net10.0-windows10.0.19041.0`), `tools/BleProbe/Program.cs`.
- Test: `tests/OpenBike.Core.Tests/Devices/SimulatedBikeTests.cs`, `ReconnectLoopTests.cs`. Add the package `Microsoft.Extensions.TimeProvider.Testing` to the test project.

**Interfaces:**
- Consumes: Task 1 codecs and `GattIds`.
- Produces (namespace `OpenBike.Core.Devices`):
```csharp
public enum LinkState { Disconnected, Connecting, Connected }
public readonly record struct BikeReading(DateTime Utc, int PowerW, double CadenceRpm, double? BalanceLeftPct);
public readonly record struct HeartRateReading(DateTime Utc, int Bpm);
public sealed record BikeLimits(int MinPowerW = 40, int MaxPowerW = 2000, double MinGradePct = -10, double MaxGradePct = 25);
public sealed record DiscoveredDevice(ulong Address, string Name, bool AdvertisesFtms, bool AdvertisesHeartRate, short Rssi);
public interface IBikeConnector : IAsyncDisposable {
  LinkState State { get; } BikeLimits Limits { get; }
  event Action<BikeReading>? Reading; event Action<LinkState>? StateChanged;
  Task ConnectAsync(CancellationToken ct);
  Task<bool> SetGradeAsync(double gradePct, CancellationToken ct);
  Task<bool> SetTargetPowerAsync(int watts, CancellationToken ct);
}
public interface IHeartRateConnector : IAsyncDisposable {
  LinkState State { get; } event Action<HeartRateReading>? Reading; event Action<LinkState>? StateChanged;
  Task ConnectAsync(CancellationToken ct);
}
public interface IDeviceScanner { IAsyncEnumerable<DiscoveredDevice> ScanAsync(TimeSpan duration, CancellationToken ct); }
public sealed class SimulatedBike : IBikeConnector { public SimulatedBike(TimeProvider time); public int Watts { get; set; } public double? LastGradePct { get; } public int GradeCommands { get; } public int? LastTargetPowerW { get; } public void Emit(); public void SimulateLink(LinkState s); /* sets State, raises StateChanged */ }
public sealed class SimulatedHeartRate : IHeartRateConnector { public SimulatedHeartRate(SimulatedBike bike, TimeProvider time); public void Emit(); }
public sealed class ReconnectLoop : IDisposable { public ReconnectLoop(Func<CancellationToken, Task> connect, TimeProvider time); public void OnStateChanged(LinkState s); public static readonly TimeSpan[] Backoff; }
```
- `WinFtmsBike(ulong address) : IBikeConnector`, `WinHeartRate(ulong address) : IHeartRateConnector`, `WinBleScanner : IDeviceScanner` (in namespace `OpenBike.Ble.Windows`).

- [ ] **Step 1: Write the failing tests**

```csharp
[Fact] public void Simulated_EmitsWattsAndCadence() { var t = new FakeTimeProvider(); var b = new SimulatedBike(t); BikeReading? r = null;
  b.Reading += x => r = x; b.Watts = 210; b.Emit(); Assert.Equal(210, r!.Value.PowerW); Assert.Equal(85, r.Value.CadenceRpm);
  b.Watts = 0; b.Emit(); Assert.Equal(0, r.Value.CadenceRpm); }
[Fact] public async Task Simulated_RecordsCommands() { var b = new SimulatedBike(new FakeTimeProvider());
  Assert.True(await b.SetGradeAsync(3.1, default)); Assert.Equal(3.1, b.LastGradePct); }
[Fact] public void SimulatedHr_FollowsWatts() { var t = new FakeTimeProvider(); var b = new SimulatedBike(t) { Watts = 200 };
  var h = new SimulatedHeartRate(b, t); int bpm = 0; h.Reading += x => bpm = x.Bpm; h.Emit(); Assert.Equal(140, bpm); } // 90 + W/4
[Fact] public async Task ReconnectLoopTests_BackoffSchedule() { // 1,2,4,8,15,15 s; stops once Connected
  var t = new FakeTimeProvider(); var calls = new List<TimeSpan>(); var start = t.GetUtcNow();
  using var loop = new ReconnectLoop(_ => { calls.Add(t.GetUtcNow() - start); return Task.CompletedTask; }, t);
  loop.OnStateChanged(LinkState.Disconnected);
  foreach (var s in new[] { 1, 2, 4, 8, 15, 15 }) { t.Advance(TimeSpan.FromSeconds(s)); await Task.Yield(); }
  Assert.Equal(new[] { 1, 3, 7, 15, 30, 45 }, calls.Select(c => (int)c.TotalSeconds));
  loop.OnStateChanged(LinkState.Connected); t.Advance(TimeSpan.FromSeconds(60)); Assert.Equal(6, calls.Count);
}
```

- [ ] **Step 2: Run:** `dotnet test --filter Devices` → FAIL (types missing)

- [ ] **Step 3: Implement the Core types.**
  - `SimulatedBike`: `Emit()` raises a reading `(now, Watts, Watts > 0 ? 85 : 0, 50)`. `ConnectAsync` sets `Connected` and starts a 500 ms `ITimer` from `time.CreateTimer` that calls `Emit`.
  - `SimulatedHeartRate`: emits `90 + bike.Watts / 4`.
  - `ReconnectLoop`: on `Disconnected`, schedules the next `connect` using `Backoff = {1,2,4,8,15}` s, where the last value repeats. On `Connected`, it cancels and resets the index.

- [ ] **Step 4: Run:** `dotnet test --filter Devices` → PASS

- [ ] **Step 5: Implement `OpenBike.Ble.Windows`.**
  - **Scanner:** `BluetoothLEAdvertisementWatcher` (Active scanning) yields every *named* device, flagging FTMS (`0x1826`) or HR (`0x180D`) from the advertised UUIDs. Some Garmin watches don't advertise the HR UUID, so the UI must allow picking any named device.
  - **Connect:**
    - Open `BluetoothLEDevice.FromBluetoothAddressAsync`, then call `GetGattServicesForUuidAsync(id, BluetoothCacheMode.Uncached)`.
    - Retry service discovery up to 3× if the list is partial.
    - Write CCCD Notify on `0x2AD2`/`0x2ADA` and Indicate on `0x2AD9`.
    - Read `0x2AD8`/`0x2AD5` into `Limits`.
    - Also subscribe to CPS `0x2A63` and carry its latest `BalanceLeftPct` into each `BikeReading`. Power and cadence still come from `0x2AD2`.
    - Write `RequestControl()`, then `Start()`.
  - **Commands:** `SetGradeAsync`/`SetTargetPowerAsync` write `WriteValueWithResultAsync` and await the `0x2AD9` indication (2 s timeout). They return `Result == 0x01`.
  - **Control lost:** on `0x2ADA` with `IsControlLost`, re-send `RequestControl()` and `Start()`.
  - **Disconnect:** watch `ConnectionStatusChanged` and set `Disconnected`.
  - **HR:** subscribe to `0x2A37` and emit `HeartRateReading`.

- [ ] **Step 6: BleProbe console.** It scans for 15 s and prints the devices. It connects to the first `WattbikeAtom*` and to a chosen HR device, prints one line per second (`W rpm bpm`), and then sends `SetGradeAsync(2.0)` and prints the result, followed by `SetGradeAsync(0)`.

- [ ] **Step 7: HARDWARE GATE (owner present, Garmin watch in "Broadcast Heart Rate").**
  - Run: `dotnet run --project tools/BleProbe`
  - Expected:
    - `WattbikeAtom26109045` is listed and connects.
    - With the owner pedalling, watts and rpm are non-zero.
    - The watch appears and its bpm is non-zero.
    - Both grade results are `True`, and the owner feels resistance rise at 2%.
  - If the watch never appears, **STOP** and report to the owner (spec §6.1: a BLE strap or ANT+ decision).

- [ ] **Step 8: Commit:** `git commit -am "feat: connector interfaces, simulators, reconnect, WinRT BLE + probe"` (after `git add` of the new files)

---

### Task 2b: Hold on to the owner's devices (added 2026-12-02 at the owner's request)

Spec §6.1 "Holding on to the owner's devices": no jumping to other devices, and no losing the watch or bike to a phone app.

**Files:**
- Modify: `src/OpenBike.Ble.Windows/WinFtmsBike.cs`, `WinHeartRate.cs`, `WinGatt.cs`; `tools/BleProbe/Program.cs`.

**Interfaces:** unchanged (`IBikeConnector` / `IHeartRateConnector`).

- [ ] **Step 1: Keep the link objects for the connector's whole lifetime.**
  - **Lifetime:** `BluetoothLEDevice` and `GattSession` (`MaintainConnection = true`) are created once in the first successful `ConnectAsync`. A link drop does **not** dispose them; only `DisposeAsync` does.
  - **On drop:** when `ConnectionStatus` becomes Disconnected, raise `StateChanged(Disconnected)` and keep the objects. Windows keeps trying to reconnect while the session is maintained.
  - **On return to Connected:** re-discover services (uncached) and re-write the CCCDs. For the bike, also send `RequestControl()` then `Start()`, and resend the last grade or target power if one was set. Then raise `StateChanged(Connected)`.
  - **When `ReconnectLoop` calls `ConnectAsync`:** while a session already exists, `ConnectAsync` just waits up to its timeout for that re-attach instead of building a second device or session.
- [ ] **Step 2: Saved device only.** Connectors connect only to their constructor address. There is no fallback to any other device.
- [ ] **Step 3: BleProbe `--hold <seconds>` mode.** It connects both devices and prints readings and link-state changes for N seconds without ever disconnecting (bike name prefix `WattbikeAtom`, HR by `--hr` name or the first 0x180D device).
- [ ] **Step 4: Build** `dotnet build OpenBike.sln` (0 warnings), then run `dotnet test` (all pass).
- [ ] **Step 5: HARDWARE GATE (controller with the owner).** Run `--hold 120`.
  - (a) While OpenBike holds the watch, the owner opens the phone app that took it earlier. The watch stays on OpenBike.
  - (b) The owner turns watch broadcast off, then on. OpenBike shows `--`, then live bpm again within ~10 s, without restarting.
  - (c) The same check for the bike: power off and on, or walk out of range; Connected returns, and a grade command works afterwards.
- [ ] **Step 6: Commit** `git commit -m "feat(ble): hold devices for app lifetime; OS-maintained reconnect with re-subscribe"`

---

### Task 3: Godot project hosting Core + WinRT in-process (de-risk gate)

**Files:**
- Create: `tools/get-godot.ps1`, which downloads the latest stable Godot 4.x **.NET** win64 zip (≥ 4.6) and its export templates into `tools/godot/` (gitignored), installs the templates under `%APPDATA%\Godot\export_templates\<ver>.mono\`, and prints the exe path.
- Create: `game/project.godot` (app name "OpenBike", `rendering_method="mobile"`, main scene `res://scenes/Main.tscn`).
- Create: `game/OpenBike.csproj` (`Godot.NET.Sdk/<editor version>`, `TargetFramework` `net10.0-windows10.0.19041.0`, ProjectReferences to Core and Ble.Windows); add it to `OpenBike.sln`.
- Create: `game/scenes/Main.tscn`, `game/scripts/Main.cs` (temporary sensor readout, replaced in Task 15).
- Create: `game/export_presets.cfg` (preset "Windows Desktop", include filter `world_data/*`).

**Interfaces:**
- Consumes: Task 2 connectors.

- [ ] **Step 1: Run `tools/get-godot.ps1`.** Expected: it prints the console exe path. Store it as `$env:GODOT` for later commands.
- [ ] **Step 2: Write `Main.cs`.**
  - On ready: scan for 10 s, connect a `WinFtmsBike` to the first `WattbikeAtom*`, and show a `Label` with `"{W} W {rpm} rpm"`, updated from `Reading`. Marshal to the main thread with `CallDeferred`.
  - Press `S` to switch to `SimulatedBike` (↑/↓ = ±10 W).
- [ ] **Step 3: Build:** `& $env:GODOT --headless --path game --build-solutions --quit` → exit code 0.
- [ ] **Step 4: Editor run gate (owner pedals).** `& $env:GODOT --path game` → the label shows live watts.
- [ ] **Step 5: Exported run gate.** `& $env:GODOT --headless --path game --export-release "Windows Desktop" ../build/win/OpenBike.exe`, then run `build/win/OpenBike.exe` → the label shows live watts.
  - If the Windows TFM project fails to build or load in Godot, **STOP** and report.
  - The fallback, which needs the owner's OK because it changes spec §5: a small out-of-process `OpenBike.BleHost.exe` that talks over a named pipe.
- [ ] **Step 6: Commit:** `git commit -m "feat(game): Godot .NET project hosting Core + WinRT BLE in-process"`

---

### Task 4: Physics + trainer control

**Files:**
- Create: `src/OpenBike.Core/Physics/PhysicsConstants.cs`, `RiderPhysics.cs`, `TrainerController.cs`; `game/physics.json` (holds the defaults).
- Test: `tests/OpenBike.Core.Tests/Physics/RiderPhysicsTests.cs`, `TrainerControllerTests.cs`

**Interfaces:**
- Consumes: `IBikeConnector`, `BikeLimits`, `SimulatedBike`.
- Produces:
  - `sealed record PhysicsConstants(double BikeMassKg = 8, double Crr = 0.004, double CdA = 0.32, double AirDensity = 1.225, double DrivetrainLoss = 0.02, double Gravity = 9.81) { static PhysicsConstants Parse(string? json); }`, where null or invalid input gives the defaults.
  - `sealed class RiderPhysics { RiderPhysics(double riderMassKg, PhysicsConstants c); static RiderPhysics WithSpeed(double riderMassKg, PhysicsConstants c, double v0); double SpeedMps { get; } double Step(double powerW, double gradePct, double dtS); }`
  - `sealed class TrainerController { TrainerController(IBikeConnector bike, TimeProvider time); double DifficultyPct { get; set; } = 50; Task UpdateSimAsync(double roadGradePct, CancellationToken ct); double? LastSentPct { get; } }`

- [ ] **Step 1: Write the failing tests** (rider 75 kg; total mass 83 kg)

```csharp
static double Run(double w, double g, double v0, double secs) {
  var r = RiderPhysics.WithSpeed(75, new(), v0); for (int i = 0; i < secs * 20; i++) r.Step(w, g, 0.05); return r.SpeedMps; }
[Fact] public void Flat_200W_SteadyState() => Assert.InRange(Run(200, 0, 0, 300), 9.40, 9.50);
[Fact] public void Climb5_300W_SteadyState() => Assert.InRange(Run(300, 5, 0, 300), 5.77, 5.87);
[Fact] public void ZeroPower_Uphill_StopsWithoutRollingBack() { var v = Run(0, 5, 5, 30); Assert.Equal(0, v); Assert.False(double.IsNaN(v)); }
[Fact] public void ZeroPower_Downhill_TerminalSpeed() => Assert.InRange(Run(0, -5, 0, 400), 13.7, 13.9);
```

```csharp
[Fact] public async Task Sim_FirstCallSends_SmallChangesSkipped_RateLimited() {
  var t = new FakeTimeProvider(); var b = new SimulatedBike(t); var c = new TrainerController(b, t) { DifficultyPct = 50 };
  await c.UpdateSimAsync(6, default); Assert.Equal(3.0, b.LastGradePct);
  t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(6.1, default); Assert.Equal(3.0, b.LastGradePct); // Δ 0.05 < 0.1
  await c.UpdateSimAsync(8, default); Assert.Equal(4.0, b.LastGradePct);
  t.Advance(TimeSpan.FromMilliseconds(200)); await c.UpdateSimAsync(10, default); Assert.Equal(4.0, b.LastGradePct); // < 500 ms
}
[Fact] public async Task Grade_ClampedToBikeLimits() { var t = new FakeTimeProvider(); var b = new SimulatedBike(t);
  var c = new TrainerController(b, t) { DifficultyPct = 100 };
  await c.UpdateSimAsync(30, default); Assert.Equal(25.0, b.LastGradePct);
  t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(-20, default); Assert.Equal(-10.0, b.LastGradePct); }
[Fact] public async Task Resends_AfterReconnect() { var t = new FakeTimeProvider(); var b = new SimulatedBike(t); var c = new TrainerController(b, t);
  await c.UpdateSimAsync(4, default); t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(4, default); Assert.Equal(1, b.GradeCommands);
  b.SimulateLink(LinkState.Disconnected); b.SimulateLink(LinkState.Connected); await c.UpdateSimAsync(4, default); Assert.Equal(2, b.GradeCommands); }
```

- [ ] **Step 2: Run** `dotnet test --filter Physics` → FAIL
- [ ] **Step 3: Implement.** `RiderPhysics.Step` uses an energy update, so there is no division by speed:
```
m = rider + bike; θ = atan(grade/100)
P_resist = v * (m*g*(sin θ + Crr*cos θ) + 0.5*ρ*CdA*v²)
E = 0.5*m*v² + ((1-loss)*P - P_resist) * dt ; E = max(E, 0) ; v = sqrt(2E/m)
```
`TrainerController` works as follows:
  - **Value:** sent = clamp(round(road × difficulty/100, 1), bike.Limits).
  - **When to send:** on the first call, or when |sent − last| ≥ 0.1 and ≥ 500 ms have passed since the last send.
  - **After a reconnect:** a `StateChanged(Connected)` forces the next send.
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `git commit -m "feat(core): rider physics and SIM trainer control"`

---

### Task 5: FIT activity encoder

**Files:**
- Create: `src/OpenBike.Core/Rides/RideSample.cs`, `FitActivityWriter.cs`, `FitCrc.cs`
- Test: `tests/OpenBike.Core.Tests/Rides/FitActivityWriterTests.cs`. Add the package `Garmin.FIT.Sdk` **to the test project only**.

**Interfaces:**
- Produces:
  - `sealed record RideSample(DateTime Utc, int PowerW, double CadenceRpm, int? HeartRate, double SpeedMps, double DistanceM, double AltitudeM, double Lat, double Lon, double? BalanceLeftPct, string RoadId, double RoadOffsetM, int Dir)`
  - `sealed record LapSplit(double StartS, double EndS)`, with seconds measured from the first sample.
  - `static class FitActivityWriter { static void Write(Stream output, IReadOnlyList<RideSample> samples, IReadOnlyList<LapSplit> laps); }`

- [ ] **Step 1: Write the failing tests.** `Samples(60)` makes 60 one-second samples: power = 200 + i, HR = 140, except null for i in 20..29; balance left = 68; distance = i × 9.4; altitude 30.0; lat 51.53, lon −0.155.

```csharp
static FitMessages Decode(byte[] f) { var d = new Decode(); var l = new FitListener(); d.MesgEvent += l.OnMesg;
  Assert.True(d.CheckIntegrity(new MemoryStream(f))); d.Read(new MemoryStream(f)); return l.FitMessages; }
[Fact] public void Session_IsVirtualCycling() { var m = Decode(Write(Samples(60), [])); var s = m.SessionMesgs.Single();
  Assert.Equal(Sport.Cycling, s.GetSport()); Assert.Equal(SubSport.VirtualActivity, s.GetSubSport());
  Assert.Equal(Dynastream.Fit.File.Activity, m.FileIdMesgs.Single().GetType()); Assert.Single(m.ActivityMesgs); }
[Fact] public void Records_RoundTrip() { var r = Decode(Write(Samples(60), [])).RecordMesgs; Assert.Equal(60, r.Count);
  Assert.Equal((ushort)210, r[10].GetPower()); Assert.Equal(94.0f, r[10].GetDistance()!.Value, 1);
  Assert.Equal(30.0f, r[10].GetAltitude()!.Value, 1); Assert.Equal(51.53, r[10].GetPositionLat()!.Value * 180.0 / 2147483648.0, 5);
  Assert.Equal((byte)(0x80 | 32), r[10].GetLeftRightBalance()); }      // right % = 100 - left, flagged right
[Fact] public void NullHeartRate_IsAbsentNotZero() { var r = Decode(Write(Samples(60), [])).RecordMesgs; Assert.Null(r[25].GetHeartRate()); Assert.Equal((byte)140, r[5].GetHeartRate()); }
[Fact] public void Laps_WrittenOnePerSplit_ElseOneWhole() {
  Assert.Equal(2, Decode(Write(Samples(60), [new(0, 30), new(30, 59)])).LapMesgs.Count);
  Assert.Single(Decode(Write(Samples(60), [])).LapMesgs); }
```

- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement.**
  - **Header:** 14 bytes: size 14, protocol `0x20`, profile version `2132` (uint16 LE), data size, `".FIT"`, header CRC.
  - **Messages, in order:**
    1. `file_id` (type 4 activity, manufacturer 255 development, product 1, serial 1, time_created)
    2. `event` (timer, start)
    3. the records
    4. `event` (timer, stop_all)
    5. the laps
    6. `session` (sport 2, sub_sport 58; totals; avg and max power, HR and cadence; total_ascent)
    7. `activity` (num_sessions 1, type 0 manual, event 26, event_type 1 stop, local_timestamp)
  - **Values:** time is seconds since 1989-12-31T00:00:00Z. Positions are semicircles = deg × 2³¹/180. Altitude is (h + 500) × 5 as uint16. Speed is ×1000 (uint16) and distance ×100 (uint32).
  - **Missing values:** a missing value is written as the base type's invalid value (uint8 `0xFF`).
  - **Field numbers:** take them from the FIT Profile (`Profile.xlsx` in the FIT SDK). The decode tests catch mistakes.
  - **CRC (`FitCrc.Update(ushort crc, byte b)`)** is the FIT nibble table:
```csharp
static readonly ushort[] T = {0x0000,0xCC01,0xD801,0x1400,0xF001,0x3C00,0x2800,0xE401,0xA001,0x6C00,0x7800,0xB401,0x5000,0x9C01,0x8801,0x4400};
public static ushort Update(ushort crc, byte b) { ushort t = T[crc & 0xF]; crc = (ushort)((crc >> 4) & 0x0FFF); crc = (ushort)(crc ^ t ^ T[b & 0xF]);
  t = T[crc & 0xF]; crc = (ushort)((crc >> 4) & 0x0FFF); return (ushort)(crc ^ t ^ T[(b >> 4) & 0xF]); }
```
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `git commit -m "feat(core): own FIT activity encoder, validated with Garmin SDK in tests"`

---

### Task 6: Crash-safe ride recorder, sidecar, recovery

**Files:**
- Create: `src/OpenBike.Core/Rides/RideRecorder.cs`, `RideSidecar.cs`
- Test: `tests/OpenBike.Core.Tests/Rides/RideRecorderTests.cs` (uses a temporary directory)

**Interfaces:**
- Consumes: `RideSample`, `LapSplit`, `FitActivityWriter`.
- Produces:
  - `sealed record PathEntry(string RoadId, int Dir, double TS)`
  - `sealed record RideSidecar(string RouteId, int Dir, IReadOnlyList<LapSplit> Laps, IReadOnlyList<PathEntry> Path, bool Recovered)`
  - `sealed record FinishedRide(string FitPath, string SidecarPath, int Samples)`
  - `sealed class RideRecorder : IDisposable`, with:
    - `RideRecorder(string ridesDir, string routeId, double routeLengthM, DateTime startUtc)`
    - `void Append(RideSample s)`
    - `FinishedRide Finish()`
    - `static IReadOnlyList<FinishedRide> RecoverPartials(string ridesDir)`
- File stem: `yyyyMMdd-HHmmss` (UTC start). The partial file is `<stem>.partial.csv`. Its first line is `#route=<id>;length=<m>`, followed by one CSV line per sample, written with invariant culture.

- [ ] **Step 1: Write the failing tests**
```csharp
[Fact] public void Finish_WritesFitAndSidecar_DeletesPartial() { /* 120 samples at 1 s, DistanceM = i*20, route length 1000 → sidecar.Laps == [(0,50),(50,100)] (complete laps only: 1000 m crossed at i=50, 2000 m at i=100; the 20 s after is not a lap); Path == [("outer-circle",1,0)]; .partial.csv gone; .fit decodes 120 records */ }
[Fact] public void Append_IsOnDiskImmediately() { /* after Append, without Finish/Dispose, read the partial file with FileShare.ReadWrite → line count = header + n */ }
[Fact] public void RecoverPartials_TruncatedLastLine() { /* write 30 good lines + "1733150000,20" (cut), no Finish; RecoverPartials → 1 FinishedRide, Samples == 30, sidecar.Recovered == true, partial deleted */ }
[Fact] public void Path_NewEntryOnRoadOrDirChange() { /* samples switch RoadId at i=10 → Path has 2 entries with TS 0 and 10 */ }
```
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement.**
  - `Append` writes one line and calls `Flush(flushToDisk: true)`.
  - A lap is complete each time `DistanceM` crosses k × `routeLengthM`.
  - The sidecar is `System.Text.Json` with camelCase names.
  - `RecoverPartials` skips unparsable lines.
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `git commit -m "feat(core): crash-safe ride recorder with sidecar and recovery"`

---

### Task 7: World data model + route track (C#)

**Files:**
- Create: `src/OpenBike.Core/World/WorldData.cs` (DTOs and `Parse`), `WorldFrame.cs`, `Heightmap.cs`, `RouteTrack.cs`
- Test: `tests/OpenBike.Core.Tests/World/RouteTrackTests.cs`, plus a synthetic `tests/fixtures/world_square/world.json` and `terrain.r32`

**The world data contract** (the pipeline writes it; Core reads it). All coordinates are EPSG:27700 metres; heights are metres above ODN.
```json
{ "area": "regents_park", "crs": "EPSG:27700", "origin": {"e": 0, "n": 0},
  "roads":   [{"id": "outer-circle", "name": "Outer Circle", "rideable": true, "closed": true, "width_m": 7.0,
               "points": [[e, n, h, lat, lon], ...]}],                         // centreline every 2 m; h smoothed; closed loops clockwise, last point != first
  "routes":  [{"id": "regents-park-outer-circle", "name": "Regent's Park Outer Circle",
               "segments": [{"road": "outer-circle", "dir": 1}], "start_offset_m": 0.0}],
  "terrain":   {"file": "terrain.r32",   "e0": 0, "n0": 0, "cell_m": 2.0, "cols": 0, "rows": 0},  // float32 LE, row-major, row 0 = southern edge (n0), col 0 = western edge (e0)
  "landcover": {"file": "landcover.u8",  "classes": {"0": "urban", "1": "grass", "2": "water", "3": "wood", "4": "road"}},     // same grid as terrain
  "water":     [{"polygon": [[e, n], ...], "h": 0.0}],
  "buildings": [{"id": "w123", "name": "", "footprint": [[e, n], ...], "base_h": 0.0, "height_m": 0.0, "style": "brick"}],   // style ∈ nash_stucco|brick|modern|civic
  "trees":     [[e, n, h, height_m], ...],
  "railings":  [[[e, n, h], ...], ...],
  "attribution": ["© OpenStreetMap contributors (ODbL)", "Contains Environment Agency information © Environment Agency and database right"] }
```

**Interfaces:**
- Produces (namespace `OpenBike.Core.World`):
  - `sealed record WorldData(...)`, mirroring the JSON, with `static WorldData Parse(string json)`. It includes `sealed record TerrainInfo(string File, double E0, double N0, double CellM, int Cols, int Rows)`.
  - `static class WorldFrame { static Vector3 ToLocal(double e, double n, double h, double originE, double originN); }`, using `System.Numerics.Vector3`: x = e − E0, y = h, z = −(n − N0).
  - `sealed class Heightmap { static Heightmap FromBytes(byte[] r32, TerrainInfo info); double HeightAt(double e, double n); }` (bilinear, clamped at the edges)
  - `readonly record struct TrackSample(double E, double N, double H, double Lat, double Lon, double HeadingRad, string RoadId, double RoadOffsetM, int Dir)`, where the heading is atan2(dE, dN) (0 = north, clockwise positive).
  - `sealed class RouteTrack`, with:
    - `static RouteTrack Build(WorldData w, string routeId)`
    - `string RouteId`, `string Name`, `double LengthM`, `double TotalClimbM`
    - `TrackSample Sample(double distanceM)`
    - `double GradeAheadPct(double distanceM, double lookAheadM = 10)`
    - `IReadOnlyList<(double DistanceM, double H)> Profile(double stepM = 10)`
  - Core loads data from *contents* (string or bytes), never from paths, because Godot reads them out of the `.pck`.

- [ ] **Step 1: Build the synthetic fixture.** A 400 m square loop with 100 m sides, clockwise, and points every 2 m. h rises linearly 0 → 2 m along side 1 (the east-going side), stays at 2 m, falls 2 → 0 m on side 3, and stays at 0 m on side 4. The terrain is a 3×3 grid with `cell_m` 100, all values 1.0 except the centre at 5.0.
- [ ] **Step 2: Write the failing tests**
```csharp
[Fact] public void Length_And_Wrap() { var t = Track(); Assert.InRange(t.LengthM, 399.9, 400.1);
  Assert.Equal(t.Sample(50).E, t.Sample(450).E, 6); Assert.Equal(t.Sample(50).N, t.Sample(-350).N, 6); }
[Fact] public void GradeAhead_OnClimbingSide() => Assert.Equal(2.0, Track().GradeAheadPct(40), 1);
[Fact] public void TotalClimb_PositiveOnly() => Assert.Equal(2.0, Track().TotalClimbM, 1);
[Fact] public void Heightmap_Bilinear() { var hm = Hm(); Assert.Equal(5.0, hm.HeightAt(100, 100), 6); Assert.Equal(3.0, hm.HeightAt(150, 100), 6); }
[Fact] public void LocalFrame() => Assert.Equal(new Vector3(10, 3, -20), WorldFrame.ToLocal(110, 220, 3, 100, 200));
```
- [ ] **Step 3: Run** → FAIL
- [ ] **Step 4: Implement.**
  - `RouteTrack.Build` concatenates the segments' points, reversing a road if `dir == -1`, and rotates the list to `start_offset_m`.
  - Precompute the cumulative distance; `Sample` uses a binary search plus linear interpolation.
- [ ] **Step 5: Run** → PASS
- [ ] **Step 6: Commit** `git commit -m "feat(core): world data contract, heightmap and route track"`

---

### Task 8: World pipeline A — Outer Circle road, terrain, landcover, water

**Files:**
- Create: `tools/worldbuild/requirements.txt` (pyproj, shapely, numpy, rasterio, requests, pytest) and `tools/worldbuild/README.md`, which covers how to get the inputs, the licences, and how to run.
- Create: `tools/worldbuild/areas/regents_park.toml`:
  - `bbox_bng = [526600, 181900, 529400, 184500]`
  - `origin = [528000, 183200]`
  - lidar paths: `data/raw/lidar/dtm/*.tif`, `data/raw/lidar/dsm/*.tif`
  - the road `{id="outer-circle", osm_name="Outer Circle", width_m=7.0, closed=true, start_near_osm_name="York Gate"}`
  - the route `regents-park-outer-circle` (dir 1)
  - `style_overrides`, which Task 9 uses
- Create: `tools/worldbuild/worldbuild/{__init__,geo,osm,roads,elevation,landcover,build_area}.py`
- Test: `tools/worldbuild/tests/test_roads.py`, `test_elevation.py`, `test_output_regents_park.py`

**Interfaces:**
- Produces:
  - `geo.bng_to_wgs84(e, n) -> (lat, lon)` and `geo.wgs84_to_bng(lat, lon) -> (e, n)` (pyproj, EPSG:27700↔4326)
  - `osm.fetch(bbox_bng, cache_path) -> dict` (Overpass `out geom`; the result is cached and later runs reuse the cache)
  - `roads.chain_loop(ways: list[list[tuple[float,float]]]) -> list[tuple[float,float]]`
  - `roads.orient_clockwise(pts)`
  - `roads.resample(pts, step_m, closed) -> list`
  - `roads.rotate_to_nearest(pts, target)`
  - `elevation.sample(raster_paths, pts) -> np.ndarray`
  - `elevation.smooth(h, step_m, window_m=15.0, closed=True) -> np.ndarray`
  - `elevation.grid(raster_paths, bbox, cell_m=2.0) -> np.ndarray[float32]`
  - `elevation.burn_road(grid, info, road_pts_h, half_width_m)`
  - `landcover.rasterize(osm, info) -> np.ndarray[uint8]`
  - CLI: `python -m worldbuild.build_area regents_park --out ../../game/world_data/regents_park`, which writes `world.json`, `terrain.r32` and `landcover.u8` per the Task 7 contract.

- [ ] **Step 1: Set up the environment:** `py -3.13 -m venv tools/worldbuild/.venv; tools/worldbuild/.venv/Scripts/pip install -r tools/worldbuild/requirements.txt`
- [ ] **Step 2: Get the LiDAR (gate).**
  - Fetch EA "LIDAR Composite DTM 2022 – 1m" and "LIDAR Composite First Return DSM 2022 – 1m" for OS tile **TQ28SE** from the Defra Data Services Platform (`environment.data.gov.uk/survey`).
  - Unzip the GeoTIFFs into `tools/worldbuild/data/raw/lidar/{dtm,dsm}/`.
  - If the portal can't be scripted, ask the owner to download the two zips. Record the exact source and date in the README.
- [ ] **Step 3: Write the failing tests**
```python
def test_chain_loop_joins_reversed_ways():
    ways = [[(0,0),(10,0)], [(10,10),(10,0)], [(10,10),(0,10)], [(0,10),(0,0)]]
    loop = chain_loop(ways); assert len(loop) == 4 and set(loop) == {(0,0),(10,0),(10,10),(0,10)}
def test_orient_clockwise():  # shoelace area < 0 after orientation (clockwise, north-up)
    assert signed_area(orient_clockwise([(0,0),(10,0),(10,10),(0,10)])) < 0
def test_resample_closed_spacing():
    pts = resample([(0,0),(100,0),(100,100),(0,100)], 2.0, closed=True); assert len(pts) == 200
def test_smooth_removes_spike_keeps_trend():
    h = np.linspace(0, 10, 500); h[250] += 5; s = smooth(h, 2.0, 15.0, closed=False)
    assert abs(s[250] - h[249]) < 0.5 and abs(s[100] - h[100]) < 0.1
def test_burn_road_sets_terrain_to_road_height(): ...  # grid cells within half_width+2 m of the centreline == road h ±0.05
```
`test_output_regents_park.py` skips if the output is missing. Otherwise it asserts:
  - loop length 4400 ± 300 m;
  - max |10 m grade| ≤ 6%;
  - the loop lies inside the bbox with ≥ 200 m margin;
  - terrain at the road points equals the road h ± 0.05;
  - every point has lat in 51.52..51.54 and lon in −0.17..−0.14.
- [ ] **Step 4: Run** `tools/worldbuild/.venv/Scripts/python -m pytest tools/worldbuild/tests -q` → FAIL
- [ ] **Step 5: Implement the modules and `build_area`.**
  - **Loop:** the Outer Circle comes from OSM ways whose `name == "Outer Circle"`, chained, oriented clockwise, resampled to 2 m, and rotated to the point nearest the York Gate way.
  - **Heights:** DTM bilinear, then `smooth`.
  - **Terrain:** a 2 m grid with the road burned in.
  - **Landcover classes:**
    - grass: `leisure=park|garden`, `landuse=grass`
    - water: `natural=water`
    - wood: `natural=wood|scrub`
    - road: highway buffers
    - urban: everything else
  - **Water polygons:** `natural=water`, with h = the DTM's 10th percentile inside each polygon.
- [ ] **Step 6: Run the build, then the tests** → all PASS, including the output test.
- [ ] **Step 7: Commit** `git add tools/worldbuild && git commit -m "feat(worldbuild): Outer Circle road, terrain, landcover for Regent's Park"`

---

### Task 9: World pipeline B — buildings, trees, railings

**Files:**
- Create: `tools/worldbuild/worldbuild/buildings.py`, `scatter.py`; modify `build_area.py`
- Test: `tools/worldbuild/tests/test_buildings.py`, `test_scatter.py`; extend `test_output_regents_park.py`

**Interfaces:**
- Produces:
  - `buildings.extract(osm, dtm_paths, dsm_paths, overrides) -> list[dict]`, matching the Task 7 `buildings` entries.
  - `scatter.trees(osm, road_pts, park_polys, dtm, dsm, spacing_m=12, setback_m=8, jitter_m=3, seed=1) -> list[[e,n,h,height]]`
  - `scatter.railings(osm, road_pts, max_dist_m=30) -> list[list[[e,n,h]]]`

- [ ] **Step 1: Write the failing tests**
```python
def test_height_priority():   # OSM height > building:levels*3.2 > DSM-DTM p90 > 10.0
    assert building_height({"height": "21"}, dsm_dtm_p90=30) == 21.0
    assert building_height({"building:levels": "5"}, dsm_dtm_p90=30) == 16.0
    assert building_height({}, dsm_dtm_p90=12.4) == 12.4 and building_height({}, None) == 10.0
def test_style_override_by_name():
    assert style_for({"name": "Cumberland Terrace", "building": "yes"}, [{"osm_name": "Cumberland Terrace", "style": "nash_stucco"}]) == "nash_stucco"
    assert style_for({"building": "office"}, []) == "modern" and style_for({"building": "yes"}, []) == "brick"
def test_trees_stay_off_road_and_inside_parks(): ...  # every tree ≥ setback_m-jitter_m from the road centreline and inside a park polygon (or an OSM natural=tree point)
```
`style_for` maps: `office|commercial|retail` → modern; `civic|public|church|mosque|museum` → civic; otherwise brick, unless an override matches.

In `regents_park.toml` `style_overrides`, Park Crescent, Cumberland Terrace, Chester Terrace, York Terrace, Hanover Terrace, Sussex Place, Cornwall Terrace and Clarence Terrace all map to `nash_stucco`.

The output test adds:
  - ≥ 50 buildings;
  - ≥ 300 trees;
  - ≥ 1 railing;
  - no building footprint intersects the Outer Circle road buffer.
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement and wire into `build_area`.**
  - **Buildings:** within the bbox, with base_h = the DTM minimum under the footprint.
  - **Trees:** OSM `natural=tree` points, plus scatter along the road inside park polygons. Height is DSM−DTM at the point when it's above 3 m, otherwise 10 m.
  - **Railings:** OSM `barrier=fence|railing|wall` ways within 30 m of the road.
- [ ] **Step 4: Run the build, then the tests** → PASS
- [ ] **Step 5: Commit** `git commit -m "feat(worldbuild): buildings, trees, railings for Regent's Park"`

---

### Task 10: Ride session orchestrator

**Files:**
- Create: `src/OpenBike.Core/Session/Profile.cs`, `RideSnapshot.cs`, `RideSession.cs`
- Test: `tests/OpenBike.Core.Tests/Session/RideSessionTests.cs` (synthetic square world, `SimulatedBike`, `FakeTimeProvider`, temp rides dir)

**Interfaces:**
- Consumes: Tasks 2, 4, 6 and 7.
- Produces:
  - `sealed record Profile(double WeightKg = 75, double HeightCm = 178, int FtpW = 200, double TrainerDifficultyPct = 50)`
  - `sealed record RideSnapshot(int PowerW, double WattsPerKg, int? HeartRate, double CadenceRpm, double SpeedKmh, double DistanceM, TimeSpan Elapsed, double ClimbedM, double GradePct, string RouteName, int Lap, double LapFraction, TrackSample Position, LinkState BikeLink, LinkState HrLink)`
  - `sealed class RideSession`, with:
    - `RideSession(IBikeConnector bike, IHeartRateConnector? hr, RouteTrack track, Profile profile, PhysicsConstants pc, string ridesDir, TimeProvider time)`
    - `RideSnapshot Tick(double dtS)`
    - `FinishedRide Finish()`
  - The session owns its `RiderPhysics`, `TrainerController` and `RideRecorder`.

- [ ] **Step 1: Write the failing tests**
```csharp
[Fact] public void Rides_And_Records_1Hz() { /* sim 200 W, Tick(0.05) ×1200 with t.Advance(50ms) each → 60 recorder lines; DistanceM > 400 → Lap == 2; LapFraction in [0,1) */ }
[Fact] public void Disconnect_KeepsRiding_AtZeroWatts() { /* bike raises StateChanged(Disconnected) → subsequent snapshots PowerW == 0, BikeLink == Disconnected, Tick keeps advancing Elapsed, recorder keeps appending */ }
[Fact] public void StaleBikeReading_ZeroAfter3s() { /* no Reading for 3.1 s while Connected → PowerW == 0 */ }
[Fact] public void StaleHeartRate_IsNull() { /* last HR 5.1 s ago → HeartRate == null */ }
[Fact] public void SendsSimGrade_FromLookAhead() { /* on the climbing side at difficulty 50 → bike.LastGradePct == 1.0 */ }
[Fact] public void Climbed_CountsOnlyAscent() { /* one full lap → ClimbedM ≈ 2.0 */ }
```
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement.** On each `Tick`:
  1. Take the latest power, or 0 if the link isn't Connected or the reading is more than 3 s old.
  2. Run physics with `track.GradeAheadPct(distance)`, then advance the distance.
  3. Call `trainer.UpdateSimAsync`, fire-and-forget with exceptions caught and logged.
  4. On each whole-second boundary of `Elapsed`, append a `RideSample` built from `track.Sample(distance)`.
  5. Return the snapshot.

  Wire a `ReconnectLoop` to the bike's and the HR's `StateChanged`. `RideSession` does **not** own the connectors: `Finish()` and disposal unsubscribe its handlers but never disconnect or dispose the bike or HR connector (they live for the app's lifetime).
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `git commit -m "feat(core): ride session orchestrator"`

---

### Task 11: World rendering — terrain, roads, landcover, water, game-style environment

**Files:**
- Create: `src/OpenBike.Core/World/MeshBuilders.cs` (pure geometry); test `tests/OpenBike.Core.Tests/World/MeshBuildersTests.cs`
- Create: `game/scripts/world/WorldLoader.cs` (reads `res://world_data/<area>/` with `Godot.FileAccess`, builds nodes), `game/scripts/world/MeshConvert.cs` (`MeshData` → `ArrayMesh`)
- Create: `game/scenes/Ride.tscn`, `game/scripts/RideScene.cs` (world + free-fly debug camera for now)
- Create: `game/style/GameStyle.tres` (Environment), `game/style/materials/{terrain,road,water}.tres`

**Interfaces:**
- Produces (Core, namespace `OpenBike.Core.World`):
  - `sealed record MeshData(float[] Positions, float[] Normals, float[] Colors, float[] Uvs, int[] Indices)`
  - `static class MeshBuilders`, with:
    - `MeshData RoadRibbon(IReadOnlyList<Vector3> centre, float width, bool closed, float lift = 0.05f)` (UV.x across 0..1, UV.y = metres along, for the centre-line dashes)
    - `MeshData TerrainTile(Heightmap hm, byte[] landcover, TerrainInfo info, int col0, int row0, int size, int stride, double originE, double originN, Func<byte, (float r, float g, float b)> palette)`
    - `MeshData Extrude(IReadOnlyList<Vector2> footprintLocal, float baseY, float height)`
- Produces (game): `WorldLoader.Load(Node3D parent, string area) -> (WorldData world, Heightmap hm)`

- [ ] **Step 1: Write the failing tests**
```csharp
[Fact] public void RoadRibbon_Closed_HasTwoVertsPerPoint_AndWidth() { var m = MeshBuilders.RoadRibbon(Square(100), 7f, true);
  Assert.Equal(200 * 2 * 3, m.Positions.Length); Assert.InRange(Dist(m, 0, 1), 6.99f, 7.01f); Assert.Equal(200 * 6, m.Indices.Length); }
[Fact] public void TerrainTile_Stride_ReducesVerts() { Assert.Equal(17 * 17 * 3, Tile(size: 16, stride: 1).Positions.Length);
  Assert.Equal(5 * 5 * 3, Tile(size: 16, stride: 4).Positions.Length); }
[Fact] public void Extrude_ClosedWithRoof() { var m = MeshBuilders.Extrude(Rect(10, 20), 0, 9); Assert.Equal(4 * 6 + 2 * 3, m.Indices.Length); } // 4 walls × 2 tris + roof 2 tris (convex fan; non-convex → ear clipping)
```
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** (ear clipping for non-convex roofs). **Step 4: Run** → PASS.
- [ ] **Step 5: Wire up Godot.**
  - **Terrain:** 125 × 125-cell tiles (250 m) with two LOD meshes, stride 1 and stride 4, switched by `visibility_range` at 600 m.
  - **Landcover palette:** grass `#6fbf4a`, wood `#4f9a45`, urban `#c9c2b4`, road `#8a9099`, water `#3f9fc4`.
  - **Roads:** rideable roads get `road.tres` (`#5b6169` with a white dashed centre line in the shader). Non-rideable roads are drawn as ribbons at the OSM width, with closed-road barrier props deferred to Task 12.
  - **Water:** flat polygons at h.
  - **Environment:**
    - `ProceduralSkyMaterial`: top `#3d8fd9`, horizon `#bfe3f5`.
    - Sun: warm `#fff4e0` at energy 1.2 with shadows, elevation 50°.
    - Tonemap Filmic, saturation 1.15, ambient from the sky 0.6.
    - Depth fog `#cfe9f7` from 600 m.
- [ ] **Step 6: Run the pipeline output, then `& $env:GODOT --path game res://scenes/Ride.tscn`, and screenshot.** Expected: the Outer Circle loop sits on green parkland, with no terrain poking through the road and the boating lake as water, in a bright, sunny style.
- [ ] **Step 7: Commit** `git commit -m "feat: world rendering of Regent's Park terrain, roads, water"`

---

### Task 12: Scenery — buildings, trees, railings, Regent's Park dressing

**Files:**
- Create: `game/style/shaders/building.gdshader`, which draws a window grid on the walls: floors every 3.2 m, bays every 3.5 m, windows `#5d7690` with off-white frames; flat roofs `#8a9099`.
- Create: `game/style/materials/building_{nash_stucco,brick,modern,civic}.tres`, with base colours `#efe6d2`, `#b5654a`, `#d9dde3` and `#d8c59a`.
- Create: `game/assets/nature/` (CC0 **Kenney Nature Kit** tree GLBs) and `game/assets/SOURCES.md` (asset, URL, licence).
- Create: `game/scripts/world/SceneryBuilder.cs` (buildings per 250 m tile; trees and railings as `MultiMeshInstance3D`).
- Create: `game/world/regents_park/Dressing.tscn` (hand-placed). It contains:
  - **London Central Mosque:** a gold dome and a white minaret.
  - **Snowdon Aviary:** a tensile mesh in stylised grey.
  - **BT Tower:** on the skyline.
  - **Gates and road barriers** at side-road junctions.

  All are low-poly game-style, built from primitives in the scene.

**Interfaces:**
- Consumes: `WorldData.Buildings/Trees/Railings`, `MeshBuilders.Extrude`, `WorldFrame.ToLocal`.

- [ ] **Step 1: Implement `SceneryBuilder`** and call it from `WorldLoader`.
  - **Tree models:** pick by height bucket, scaled to `height_m`, with a random Y rotation seeded by position.
  - **Railings:** a black 1.2 m railing segment instanced every 2 m.
- [ ] **Step 2: Position the dressing.** Take each landmark's position from the OSM feature with that name (mosque `name~"London Central Mosque"`, aviary `name~"Snowdon Aviary"`, BT Tower `name~"BT Tower"`). Store the BNG coordinates in the node metadata, and place them with `WorldFrame.ToLocal`.
- [ ] **Step 3: Visual gate.** Run the Ride scene and take 4 screenshots: along the west side (mosque visible), the north (aviary), the south-east (Park Crescent stucco), and the BT Tower on the skyline. Show them to the owner; the look must read as "game-style Regent's Park".
- [ ] **Step 4: Commit** `git commit -m "feat: Regent's Park scenery and dressing in game-style"`

---

### Task 13: Rider avatar, chase camera, ride loop

**Files:**
- Create: `game/scenes/Rider.tscn`, `game/scripts/RiderAvatar.cs`, and `game/scripts/ChaseCamera.cs`; modify `RideScene.cs`.

**Interfaces:**
- Consumes: `RideSession`, `RideSnapshot`, `TrackSample`, `WorldFrame`.
- Produces: `RiderAvatar.Apply(double cadenceRpm, double speedMps, double dtS)`, and `RideScene.StartRide(IBikeConnector bike, IHeartRateConnector? hr, Profile p)`, which the menu (Task 15) uses.

- [ ] **Step 1: `RiderAvatar` (built from primitives, the reference app-like).**
  - **Look:** a road bike frame, 0.67 m wheels, and a rider in an orange `#ff7a1a` jersey, black shorts and a white helmet.
  - **Cranks:** crank angle += rpm/60 × 2π × dt.
  - **Legs:** two-bone IK from hip to pedal (thigh 0.45 m, shin 0.45 m).
  - **Wheels:** spin at v / 0.335 rad/s.
- [ ] **Step 2: `RideScene._Process`.**
  - In `StartRide`, build the `RideSession` with `PhysicsConstants.Parse(FileAccess.GetFileAsString("res://physics.json"))` and `ridesDir = Documents\OpenBike\Rides`.
  - Call `snap = session.Tick(delta)`.
  - Place the rider at `snap.Position`, offset **1.5 m to the left** of the centreline (UK side), with yaw from the heading. Pitch follows the 10 m grade.
  - `ChaseCamera`: 4.5 m behind, 1.8 m up, looking at the rider + 1 m, smoothed with an exponential factor of 6/s.
  - Simulated bike keys: ↑/↓ ±10 W, Shift ±50 W.
  - `Esc` opens the pause menu (Task 15).
- [ ] **Step 3: Gate.** Ride a full lap on the `SimulatedBike` at 250 W. The lap takes about 7–8 min (~4.4 km at ~35 km/h); the rider stays on the left of the road and the camera is smooth. Then ride 2 minutes on the real Atom: resistance rises on the climb toward the north-east.
- [ ] **Step 4: Commit** `git commit -m "feat(game): rider avatar, chase camera and ride loop"`

---

### Task 14: HUD layout A

**Files:**
- Create: `game/scenes/Hud.tscn`, `game/scripts/hud/Hud.cs`, `ElevationStrip.cs`, `MiniMap.cs`, `game/style/hud_theme.tres`

**Interfaces:**
- Consumes: `RideSnapshot`, `RouteTrack.Profile()`, `RouteTrack.Sample`.
- Produces: `Hud.Update(RideSnapshot s)`, `Hud.Init(RouteTrack track)`.

- [ ] **Step 1: Build the layout.** It matches `docs/superpowers/specs/assets/ride-hud-mockup.html` option A, with panels `rgba(12,22,38,.72)` and a rounded font in tabular numerals.
  - **Top centre:** power in large type `#ff8a2a` with W/kg, HR `#ff4d5e` (shows `--` when null), cadence `#3fd6c6`; then a row with km/h, km, h:mm:ss and m climbed.
  - **Top left:** sensor dots ("Atom", "HR"), green when Connected and red otherwise. The ghost chip is hidden in M1.
  - **Top right:** the grade chip (`▲ 1.8%` / `▼`), then `"{route} · lap {n}"`.
  - **Right:** the rider list with only "You · {W/kg}" in M1.
  - **Bottom:** an `ElevationStrip` that draws the whole lap profile, filled, with a marker at `LapFraction`, and a `MiniMap` that draws the route top-down with a position dot.
  - **Centre:** no junction prompt in M1.
- [ ] **Step 2: Gate.** Screenshot during a ride next to the mockup. Every element in the list above is present, the values update, and at 1280×720 nothing overlaps.
- [ ] **Step 3: Commit** `git commit -m "feat(game): HUD layout A"`

---

### Task 15: Start screen, devices, profile, settings, finish and recovery

**Files:**
- Create: `src/OpenBike.Core/Session/AppSettings.cs`; test `tests/OpenBike.Core.Tests/Session/AppSettingsTests.cs`
- Modify (replacing the Task 3 readout): `game/scenes/Main.tscn`, `game/scripts/Main.cs`
- Create: `game/scenes/PauseMenu.tscn`, `game/scenes/RideSummary.tscn` and their scripts.

**Interfaces:**
- Produces:
  - `sealed record AppSettings(Profile Profile, ulong? BikeAddress, string? BikeName, ulong? HrAddress, string? HrName, bool UseSimulatedBike)`
  - `static class SettingsStore { static AppSettings Load(string path); static void Save(string path, AppSettings s); }`
- Paths: settings in `%APPDATA%\OpenBike\settings.json`; rides in `Documents\OpenBike\Rides`.

- [ ] **Step 1: Write the failing tests:**
  - **Round trip:** Save then Load gives an equal record.
  - **Missing file:** gives the defaults.
  - **Corrupt file:** gives the defaults, and the corrupt file is renamed `settings.json.bad`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** (System.Text.Json). **Step 4: Run** → PASS.
- [ ] **Step 5: Build the screens.**
  - **Main screen, on launch:**
    - Run `RideRecorder.RecoverPartials(ridesDir)` and show a toast `"Recovered ride {date} → saved"` for each recovered ride.
    - Auto-connect the saved devices **at launch** and keep these connector instances for the app's whole lifetime. Rides reuse them; ride end and returning to the menu never disconnect or dispose them (spec §6.1 "Holding on to the owner's devices"). Scan results are only shown, never auto-selected; changing a device is an explicit user pick.
    - If a saved device is not Connected 10 s after launch or after a drop, its row shows: "Not found — it may be connected to another app or phone (Wattbike Hub, Garmin Connect, the reference app…). Close that app or turn off the phone's Bluetooth."
  - **Device rows:** name, status dot, and a [Scan] button that lists the scanner results (any named device can be chosen as HR). There's also a "Simulated bike" toggle.
  - **Profile fields:** weight kg, height cm, FTP W, and a trainer difficulty slider from 0 to 100.
  - **Ride button:** [Ride Regent's Park Outer Circle].
  - **Pause menu (`Esc`):** Resume, or End ride, which calls `session.Finish()` and opens the summary: distance, time, avg power, avg HR, the FIT path, [Open folder] and [Back to menu].
  - **Credits:** the credits button lists the `world.attribution` lines and `game/assets/SOURCES.md`.
  - **Input:** all controls work by mouse and touch, with buttons at least 44 px.
- [ ] **Step 6: Commit** `git commit -m "feat: start screen, devices, profile, settings, ride summary and recovery"`

---

### Task 16: Windows export and MSI

**Files:**
- Create: `installer/OpenBike.wxs` and `build.ps1`; update the `README.md` "Build" section.

- [ ] **Step 1: Install WiX:** `dotnet tool install --global wix` (v5+). `wix --version` should print ≥ 5.
- [ ] **Step 2: Write `OpenBike.wxs`.**
  - `Package`: Name "OpenBike", Manufacturer "OpenBike", Version 0.1.0, a fixed `UpgradeCode` GUID (generate once), `Scope="perUser"`, `MajorUpgrade`, `MediaTemplate EmbedCab="yes"`.
  - Install under `ProgramFiles6432Folder\OpenBike`, which resolves to `%LOCALAPPDATA%\Programs\OpenBike` per-user, and harvest `build\win\**` with the WiX `<Files>` wildcard.
  - Add a Start-menu shortcut "OpenBike".
  - Never touch `Documents\OpenBike`.
- [ ] **Step 3: Write `build.ps1`.**
  1. `dotnet test`
  2. if `-World` is passed, the pipeline build for regents_park
  3. `& $env:GODOT --headless --path game --export-release "Windows Desktop" ../build/win/OpenBike.exe`
  4. `wix build installer/OpenBike.wxs -o build/OpenBike-0.1.0.msi`
- [ ] **Step 4: Verify.**
  - Install: `msiexec /i build\OpenBike-0.1.0.msi /qn /l*v build\install.log` → `%LOCALAPPDATA%\Programs\OpenBike\OpenBike.exe` exists and a Start-menu shortcut exists.
  - Launch it → the start screen appears and the world loads.
  - Uninstall: `msiexec /x build\OpenBike-0.1.0.msi /qn` → the program folder and shortcut are gone, and `Documents\OpenBike\Rides` is still there.
- [ ] **Step 5: Commit** `git commit -m "build: Windows export and per-user MSI"`

---

### Task 12b: Asset pass with pre-built models (added 2026-12-03 at the owner's request)

The owner wants pre-built low-poly models for general modelling instead of code primitives. Owner-suggested sources:
- the Poly Pizza bundles **City Kit** (https://poly.pizza/bundle/City-Kit-0CkvGrBJ0u) and **City Pack** (https://poly.pizza/bundle/City-Pack-q11onRvPoJ);
- Poly Pizza searches for tree, bush, street light, fence, terrace house and building.

**Files:**
- Create: `game/assets/models/<source>/*.glb`.
- Modify: `game/assets/SOURCES.md` (add one row per model: name, author, licence, URL); `game/scripts/world/SceneryBuilder.cs` (plus a small `AssetLibrary.cs` if it helps); the Credits screen, which lists CC BY authors.

- [ ] **Step 1: Pick the models.**
  - Choose CC0 or CC BY models in one consistent bright low-poly style. Prefer the two bundles; never NC or NoAI.
  - Keep the total added size under about 30 MB.
  - Download the GLBs and import them into Godot (commit the `.import` files and `.uid` files).
- [ ] **Step 2: Trees and bushes.**
  - Replace the primitive trees with 3–5 tree models, chosen by height bucket with seeded rotation and scale.
  - Scatter bushes along the park verges inside park polygons near the road (seeded).
  - Use one MultiMesh per 250 m tile, with visibility ranges.
- [ ] **Step 3: Fences.** Replace the primitive railing segment with a black iron fence or railing model, instanced along the railing runs (scale before rotate).
- [ ] **Step 4: Street lights.** One every ~35 m along the Outer Circle on the park side, 1.5 m from the kerb, facing the road; MultiMesh per tile.
- [ ] **Step 5: Furniture.**
  - **Benches and bins:** one of each next to every gate, plus one every ~200 m along the park side.
  - **Barriers:** use the pack's road-barrier model for the side-street barriers if one exists.
- [ ] **Step 6: Façade trial.** For nash_stucco buildings facing the park, try terrace-house models as frontage dressing along the footprint edge that faces the road. Capture before/after screenshots and keep the result only if it looks better; buildings stay on their real OSM footprints either way.
- [ ] **Step 7: Visual and performance gate.**
  - Re-capture the six Task 12 shots as `task12b-*.png`; the controller judges them.
  - Report load time, draw calls and FPS on this PC (target ≥ 60 fps).
- [ ] **Step 8: Commit** `git commit -m "feat: pre-built CC0/CC-BY models for trees, fences, street furniture"`, then bump the MSI version (0.1.1) and rebuild/reinstall with `build.ps1`.

---

### Task 17: Acceptance ride (owner, real hardware)

- [ ] **Step 1:** Install the MSI on this PC. The owner rides 2 laps of the Outer Circle on the Atom, with the Garmin watch broadcasting.
- [ ] **Step 2: Check, together with the owner:**
  - **Live data:** watts, rpm and bpm match the Atom display and the watch within ±2.
  - **Hills:** resistance changes on the gradients.
  - **HUD:** every element works.
  - **Dropout and recovery:** switch off the watch's broadcast for 10 s, then back on. HR shows `--`, then resumes, and the ride continues.
  - **Kill and recover:** kill the app mid-lap with Task Manager, relaunch, and the ride is recovered.
- [ ] **Step 3: File checks.**
  - The FIT opens in Garmin's FitCSVTool or the SDK decoder without errors.
  - Upload it manually to Strava with the owner's OK. It shows as a **Virtual Ride** on the Regent's Park map.
  - Note whether Strava matched any outdoor segments; spec §6.8 needs this answer for M4.
- [ ] **Step 4:** Tag the release: `git tag v0.1.0-m1`.
