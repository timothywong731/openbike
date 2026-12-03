# OpenBike

## Build

Godot 4.7.2 .NET (mono, win64) is expected at `tools/godot/Godot_v4.7.2-stable_mono_win64/` (gitignored), with export templates `4.7.2.stable.mono` installed under `%APPDATA%\Godot\export_templates\`.

- Build: `dotnet build OpenBike.sln`
- Export: `Godot_v4.7.2-stable_mono_win64_console.exe --headless --path game --export-release "Windows Desktop" ../build/win/OpenBike.exe`
- Installer: `./build.ps1` (runs `dotnet test`, exports with Godot, builds `build/OpenBike-0.1.0.msi` with WiX; add `-World` to rebuild the Regent's Park world data first). Needs WiX (`dotnet tool install --global wix`, EULA accepted via `-acceptEula wix7`, which `build.ps1` passes) and `game/world_data/regents_park/`.
- The MSI is per-user and unsigned (SmartScreen may warn): installs to `%LOCALAPPDATA%\Programs\OpenBike` with a Start-menu shortcut. Uninstall never touches `Documents\OpenBike\Rides`.
- Godot 4.7.2's console exe often hangs after "savepack DONE"; `build.ps1` waits for the "DONE savepack" log line plus 5 s (10-minute timeout), then kills it and checks the export output.
