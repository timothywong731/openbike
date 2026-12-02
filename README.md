# OpenBike

## Build

Godot 4.7.2 .NET (mono, win64) is expected at `tools/godot/Godot_v4.7.2-stable_mono_win64/` (gitignored), with export templates `4.7.2.stable.mono` installed under `%APPDATA%\Godot\export_templates\`.

- Build: `dotnet build OpenBike.sln`
- Export: `Godot_v4.7.2-stable_mono_win64_console.exe --headless --path game --export-release "Windows Desktop" ../build/win/OpenBike.exe`
