# OpenBike

## Build

Godot 4.7.2 .NET (mono, win64) is expected at `tools/godot/Godot_v4.7.2-stable_mono_win64/` (gitignored), with export templates `4.7.2.stable.mono` installed under `%APPDATA%\Godot\export_templates\`.

- Build: `dotnet build OpenBike.sln`
- Export: `Godot_v4.7.2-stable_mono_win64_console.exe --headless --path game --export-release "Windows Desktop" ../build/win/OpenBike.exe`
- Installer: `./build.ps1` (runs `dotnet test`, exports with Godot, builds `build/OpenBike-0.18.0.msi` with WiX; add `-World` to rebuild the Regent's Park and London world data first). Needs WiX (`dotnet tool install --global wix`, EULA accepted via `-acceptEula wix7`, which `build.ps1` passes) and the built world data in `game/world_data/`: `regents_park/` (world, footpaths, lanes, POI, vegetation) and `london_p1/` (graph, routes, chunks, overview, markings, vegetation, street furniture, park kit, facades). `build.ps1` names any missing file and stops; `./build.ps1 -World` rebuilds them.
- The release build runs the lane-clear gate, which needs a desktop session because it opens a window; `-NoLaneCheck` is for local builds only.
- The MSI is per-user and unsigned (SmartScreen may warn): installs to `%LOCALAPPDATA%\Programs\OpenBike` with a Start-menu shortcut. Uninstall never touches `Documents\OpenBike\Rides`.
- CI (GitHub Actions, every pull request and push to main): `.github/workflows/ci.yml` builds with warnings and the .NET security analyzers as errors, runs the .NET and Python tests and ruff, audits NuGet and pip for CVEs, gates dependency licences, and runs Semgrep and gitleaks; `codeql.yml` runs CodeQL on the C# and the Python. Python tests that read git-ignored data (world, LiDAR, sounds) carry `@pytest.mark.needs(...)` (`tools/conftest.py`) and skip where it is missing.
- Godot 4.7.2's console exe often hangs after "savepack DONE"; `build.ps1` waits for the "DONE savepack" log line plus 5 s (10-minute timeout), then kills it and checks the export output.

## Licence

OpenBike is free and open source. Different parts of the repository have different licences:

| What | Licence |
|---|---|
| Code: everything not listed below (C#, scenes, shaders, Python tools, build scripts) | MIT, [`LICENSE`](LICENSE) |
| OpenBike's original art: 3D models, textures, Blender sources, statues and images made for OpenBike (in `game/assets/`, `content/`, `tools/assets/` and `docs/`) | CC BY-SA 4.0, [`LICENSE-ASSETS`](LICENSE-ASSETS). Credit "OpenBike contributors"; changed versions must stay CC BY-SA. |
| Third-party assets: the CC0 models by Kenney, Quaternius and Kay Lousberg, and the Nunito font | Their own licences (CC0 1.0; SIL OFL 1.1 for the font), listed in [`game/assets/SOURCES.md`](game/assets/SOURCES.md) |
| Sound effects (`content/sfx.7z`, unpacked to `game/assets/sfx/` and `content/sfx-raw/`) | Generated with ElevenLabs and shipped inside the game under ElevenLabs' terms, which forbid making them available as isolated audio files. Git keeps them only in the encrypted archive, whose key the owner holds; a checkout without it builds a game with no sound effects. Not covered by either licence above. |
| Music (`game/assets/music/`, not in the repository) | Supplied by the owner for the installer. Not covered by either licence. |
| Design references supplied by the owner (`docs/superpowers/specs/assets/**/user-*.png`, `reference-sheet.jpg`) | Reference only. Not covered by either licence. |
| World data (`game/world_data/`, built by `tools/worldbuild`) | © OpenStreetMap contributors, ODbL 1.0. Contains Environment Agency information © Environment Agency and database right, Open Government Licence v3.0. Road markings follow the TSRGD 2016 diagrams, Crown copyright, Open Government Licence v3.0. |

The in-game Credits screen lists every attribution. [`CONTRIBUTING.md`](CONTRIBUTING.md) explains the licences contributions come in under.

## Troubleshooting

- **Heart-rate watch keeps dropping out.** Some watches in Broadcast-HR mode (seen on a Garmin Instinct) renegotiate the Bluetooth link to a long connection interval (480 ms) a few seconds after connecting, and then the link drops every few minutes. OpenBike holds the HR link to Windows' `PowerOptimized` preset (90–180 ms interval, 6 s timeout) and asks again if the watch renegotiates. To change this, close OpenBike and set `"HrLinkPreset"` in `%APPDATA%\OpenBike\settings.json` to `PowerOptimized` (the default), `Balanced`, `ThroughputOptimized`, or `None` (leave the link as the watch sets it). The diagnostics log in `%APPDATA%\OpenBike\logs` shows the link parameters on every connect and change.
