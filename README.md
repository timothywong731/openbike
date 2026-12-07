# OpenBike

## Build

Godot 4.7.2 .NET (mono, win64) is expected at `tools/godot/Godot_v4.7.2-stable_mono_win64/` (gitignored), with export templates `4.7.2.stable.mono` installed under `%APPDATA%\Godot\export_templates\`.

- Build: `dotnet build OpenBike.sln`
- Export: `Godot_v4.7.2-stable_mono_win64_console.exe --headless --path game --export-release "Windows Desktop" ../build/win/OpenBike.exe`
- Installer: `./build.ps1` (runs `dotnet test`, exports with Godot, builds `build/OpenBike-0.15.0.msi` with WiX; add `-World` to rebuild the Regent's Park and London world data first). Needs WiX (`dotnet tool install --global wix`, EULA accepted via `-acceptEula wix7`, which `build.ps1` passes) and the built world data in `game/world_data/`: `regents_park/` (world, footpaths, lanes, POI, vegetation) and `london_p1/` (graph, routes, chunks, overview, markings, vegetation, street furniture, park kit, facades). `build.ps1` names any missing file and stops; `./build.ps1 -World` rebuilds them.
- The release build runs the lane-clear gate, which needs a desktop session because it opens a window; `-NoLaneCheck` is for local builds only.
- The MSI is per-user and unsigned (SmartScreen may warn): installs to `%LOCALAPPDATA%\Programs\OpenBike` with a Start-menu shortcut. Uninstall never touches `Documents\OpenBike\Rides`.
- Godot 4.7.2's console exe often hangs after "savepack DONE"; `build.ps1` waits for the "DONE savepack" log line plus 5 s (10-minute timeout), then kills it and checks the export output.

## Troubleshooting

- **Heart-rate watch keeps dropping out.** Some watches in Broadcast-HR mode (seen on a Garmin Instinct) renegotiate the Bluetooth link to a long connection interval (480 ms) a few seconds after connecting, and then the link drops every few minutes. OpenBike holds the HR link to Windows' `PowerOptimized` preset (90–180 ms interval, 6 s timeout) and asks again if the watch renegotiates. To change this, close OpenBike and set `"HrLinkPreset"` in `%APPDATA%\OpenBike\settings.json` to `PowerOptimized` (the default), `Balanced`, `ThroughputOptimized`, or `None` (leave the link as the watch sets it). The diagnostics log in `%APPDATA%\OpenBike\logs` shows the link parameters on every connect and change.
