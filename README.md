<p align="center"><img src="docs/images/openbike-icon.svg" width="128" height="128" alt="OpenBike app icon: a white road bike on an orange rounded square"></p>

<h1 align="center">OpenBike</h1>

<p align="center"><b>Free, open-source indoor cycling for Windows.</b><br>Ride real central London on your smart trainer, with heart rate, workouts and races. No account, no subscription, no internet needed.</p>

![Riding the Mall towards Admiralty Arch, with the ride HUD](docs/images/ride.jpg)

## Features

- **Five London rides.** Ride the Regent's Park Outer Loop (4.4 km) or Richmond Park Loop (10.9 km). For a one-way ride, head from Ealing Broadway to the Royal Exchange at Bank (15.8 km), Canary Wharf to Hyde Park (12.8 km), or Waterloo to Oxford Circus (3.4 km). The roads and elevations use OpenStreetMap and Environment Agency LiDAR.
- **Design a route.** Open **Routes → Design route** and zoom in to choose a start junction. Tap another dot for the shortest legal connection or choose a road from the list. Add stops, undo a section, or return to the start for a loop. Name the route and choose **Save and select** to keep it on this PC. Point-to-point rides finish at the destination. You can still explore freely at junctions outside a race.
- **Your smart trainer and heart-rate strap.** Any Bluetooth trainer that speaks the standard fitness-machine protocol (FTMS), tested on a Wattbike Atom. The road's gradient sets the resistance (Trainer difficulty in your profile scales it; 50% to start). Any Bluetooth heart-rate strap, or a watch broadcasting heart rate.
- **Structured workouts.** 19 built-in workouts from recovery spins to VO2 max intervals, and a ramp test that measures your FTP and offers to save it. ERG mode holds the target power for you. Import your own `.zwo` workout files.
- **Never ride alone.** Race your own past rides as ghosts, race computer riders, or ride in a pace group at the level you pick.
- **A HUD you can read from the saddle.** Power, zone, cadence, heart rate, speed, distance, climb, the route map and elevation, riders nearby, and an action bar for U-turn, screenshot, camera view, graph and rider list.
- **Your rides stay yours.** Every ride is saved on your PC as a standard FIT file, with any screenshots you took. Connect intervals.icu or Strava to upload rides automatically (see [Uploading rides](#uploading-rides)).
- **London around you.** Traffic, pedestrians, park life, day-time lighting moods, music and the sounds of the city.

<p align="center">
  <img src="docs/images/flyover.jpg" width="49%" alt="The drone flyover behind the menus: the Victoria Memorial and Buckingham Palace">
  <img src="docs/images/workout.jpg" width="49%" alt="A VO2 max workout in ERG mode">
</p>
<p align="center">
  <img src="docs/images/routes.jpg" width="49%" alt="The route picker with its map of the London roads">
  <img src="docs/images/report.jpg" width="49%" alt="The ride report with the ride's screenshots">
</p>
<p align="center"><sub>Map and world data © OpenStreetMap contributors (ODbL). Heights: Environment Agency LiDAR (OGL v3). Contains OS data © Crown copyright and database right 2026. Street trees: London Datastore (OGL v3).</sub></p>

## Quick start

**Updates.** If you have 1.8.5 or earlier, install this release once using the MSI. Choose your folder, review the location and click **Install**. The final screen lets you open the game immediately.

From 1.8.6, starting the installed game checks GitHub for a signed release notice. **Update now** downloads and verifies the installer, closes the game and installs in the existing folder. **Not now** skips this launch. No ride or device data is sent. Offline play works without the check.

1. **Install.** Download [OpenBike-1.8.8.msi](../../releases/download/v1.8.8/OpenBike-1.8.8.msi) and run it. It needs 64-bit Windows 10 or 11 and installs for your user only, with no admin rights. The Windows installer is unsigned. Windows may show a SmartScreen warning and an unknown publisher.
2. **Wake your devices.** Pedal to wake the trainer and put on your heart-rate strap. Close any other app that is connected to them (Wattbike Hub, a phone app), because a trainer talks to one app at a time.
3. **Pair.** Start OpenBike and choose **Pair devices** (later, the **Trainer · HR** chip at the top right opens the same page), then tap the **Power source** tile to pick your trainer and **Heart rate** to pick your strap. OpenBike remembers them and reconnects next time. No trainer to hand? Turn on **Simulated bike (no hardware)** to try everything; its rides are saved but never uploaded.
4. **Set your profile.** Tap the FTP and weight chip at the top right and enter your weight and FTP (or ride the ramp test from **Workouts** to measure it).
5. **Ride.** Pick a route on **Routes**, choose **Free ride**, **Workout** or **Race** on **Home**, then press the big orange button (**Ride …**, **Ride workout: …**, **Start ramp test** or **Race …**).
6. **Finish.** Press **Menu** (or Esc) and **End ride**. The ride report shows your numbers, and the FIT file and screenshots are in `Documents\OpenBike\Rides`.

### Ride controls

| Key | Action |
|---|---|
| Left, Up, Right | Choose your way at a junction (not in a race) |
| Down | U-turn (not in a race) |
| F12 | Screenshot, HUD included, kept with the ride |
| C | Camera: chase or first person |
| G / R | Show or hide the power graph / the rider list |
| Esc | Ride menu: resume, audio and world, end ride |
| In a workout: E, Tab, - and + | ERG on or off, skip the block, intensity down or up 5% (in the ramp test ERG stays on and Tab skips only the warm-up) |
| Simulated bike: Up, Shift+Up, Shift+Down | Power +10 W, +50 W, −50 W (it starts at 150 W; while a junction prompt shows, Up picks straight on) |

Move the mouse or tap the screen to bring up the action bar, which has the same controls as buttons.

**Junctions and minimap.** Each turn shows a local preview and the distance from the junction. Grey roads are rideable, orange shows where you have ridden this session and the arrow points in your direction of travel.

**Wattbike Atom.** When the junction cards appear, tap **left Up** for the next turn or **left Down** for the previous one. You'll take the turn with the orange name pill. In Roam, press the **left red button** to make that card's destination your goal for later junctions. Turns stay locked in races. If the shifter is asleep, tap once to wake it.

Press **left red** to take a screenshot whenever there is no Roam decision on screen, including during route rides, races and workouts.

**Right Up / Down** change gear. The power panel shows the gear once the bike reports it. **Right red** switches ERG on or off in a workout. In ERG (on by default in workouts, always on in the ramp test) the trainer holds the target power whatever the gear.

## Uploading rides

Open **Connections** on the Home page. For intervals.icu, paste your API key (intervals.icu → Settings → Developer Settings). For Strava, create a free API app in your Strava settings and paste its Client ID and Secret; Connections shows the steps. Each ride then uploads when you close its report; turn off **Upload rides automatically** to upload by hand. Rides on the simulated bike, and rides under a minute or 100 m, are never uploaded. Neither service takes photos from apps, so add your screenshots on the activity's page: the ride report's **Open folder** shows them.

## Troubleshooting

- **The trainer isn't listed.** The trainer list shows only devices that advertise FTMS, and the heart-rate list only heart-rate sensors. Make sure the trainer is awake and not connected to another app or phone, then tap its tile on **Paired devices** to scan again. **Show all devices** lists everything found, for a trainer that speaks FTMS without advertising it; a trainer without FTMS can't be used.
- **Heart-rate watch keeps dropping out.** Some watches in Broadcast-HR mode (seen on a Garmin Instinct) renegotiate the Bluetooth link to a long connection interval (480 ms) a few seconds after connecting, and then the link drops every few minutes. On Windows 11, OpenBike holds the HR link to Windows' `PowerOptimized` preset (90–180 ms interval, 6 s timeout) and asks again if the watch renegotiates. To change this (Windows 11 only; Windows 10 can't ask for a link preset, so the setting does nothing there), close OpenBike and set `"HrLinkPreset"` in `%APPDATA%\OpenBike\settings.json` to `PowerOptimized` (the default), `Balanced`, `ThroughputOptimized`, or `None` (leave the link as the watch sets it). The diagnostics log in `%APPDATA%\OpenBike\logs` shows the link parameters on every connect and change (Windows 11).

## Building from source

You need the .NET 10 SDK and Godot 4.7.2 .NET (mono, win64) at `tools/godot/Godot_v4.7.2-stable_mono_win64/` (gitignored; `build.ps1` uses `$env:GODOT` instead when it is set), with export templates `4.7.2.stable.mono` installed under `%APPDATA%\Godot\export_templates\`.

- Build: `dotnet build OpenBike.sln`
- Export: `Godot_v4.7.2-stable_mono_win64_console.exe --headless --path game --export-release "Windows Desktop" ../build/win/OpenBike.exe`
- Installer: `./build.ps1` (runs `dotnet test`, exports with Godot, builds `build/OpenBike-1.8.8.msi` with WiX; add `-World` to rebuild the Regent's Park and London world data first). Needs WiX (`dotnet tool install --global wix`, EULA accepted via `-acceptEula wix7`, which `build.ps1` passes) and the built world data in `game/world_data/`: `regents_park/` (world, footpaths, lanes, POI, vegetation) and `london_p1/` (graph, routes, chunks, overview, markings, vegetation, street furniture, park kit, facades). `build.ps1` names any missing file and stops; `./build.ps1 -World` rebuilds them.
- The release build runs the lane-clear gate, which needs a desktop session because it opens a window; `-NoLaneCheck` is for local builds only.
- For an Authenticode build, install a trusted code-signing certificate with its private key in the current user’s Personal store and install Windows SDK SignTool. Run `./build.ps1 -Sign -SigningThumbprint <thumbprint>` or set `OPENBIKE_SIGNING_THUMBPRINT`. The build signs and timestamps the exported executable before packaging and the MSI afterwards. It fails if either signature or timestamp cannot be verified. Local builds without signing credentials are unsigned. [SmartScreen reputation](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) can still affect newly signed downloads.
- The per-user MSI defaults to `%LOCALAPPDATA%\Programs\OpenBike` with a Start-menu shortcut. Uninstall never touches `Documents\OpenBike\Rides`.
- For a public release run `./build.ps1 -SignUpdate` under the release operator's Windows account. Publish both the MSI and `build/OpenBike-update.json` on the same stable GitHub release. The notice signs the version, size and SHA-256 of the final MSI with the Windows CNG RSA key `OpenBike.Release.1`. Only the public modulus in `installer/update-key.txt` ships in the game. Keep the private key backed up securely. Losing it requires a manual upgrade to trust a new key. This signature is separate from Windows publisher signing.
- CI (GitHub Actions, every pull request and push to main): `.github/workflows/ci.yml` builds with warnings and the .NET security analyzers as errors, runs the .NET and Python tests and ruff, audits NuGet and pip for CVEs, gates dependency licences, and runs Semgrep and gitleaks; `codeql.yml` runs CodeQL on the C# and the Python. CI requires at least 95% unit test line coverage for OpenBike.Core and for Core and the Windows Bluetooth adapter combined. It counts each source line once across both test suites and omits compiler-generated `.g.cs` files. Python tests that read git-ignored data (the built world, the LiDAR and OSM caches) carry `@pytest.mark.needs(...)` (`tools/conftest.py`) and skip where it is missing.
- Godot 4.7.2's console exe often hangs after "savepack DONE"; `build.ps1` waits for the "DONE savepack" log line plus 5 s (10-minute timeout), then kills it and checks the export output.


## Licence

OpenBike is free and open source. Different parts of the repository have different licences:

| What | Licence |
|---|---|
| Code: everything not listed below (C#, scenes, shaders, Python tools, build scripts) | MIT, [`LICENSE`](LICENSE) |
| OpenBike's original art: 3D models, textures, Blender sources, statues and images made for OpenBike (in `game/assets/`, `content/`, `tools/assets/` and `docs/`) | CC BY-SA 4.0, [`LICENSE-ASSETS`](LICENSE-ASSETS). Credit "OpenBike contributors"; changed versions must stay CC BY-SA. |
| Third-party assets: the CC0 models by Kenney, Quaternius and Kay Lousberg, and the Nunito, Cinzel and Fira Sans fonts | Their own licences (CC0 1.0; SIL OFL 1.1 for the fonts), listed in [`game/assets/SOURCES.md`](game/assets/SOURCES.md) |
| Sound effects (`game/assets/sfx/`, raw takes in `content/sfx-raw/`) | Generated with ElevenLabs on the owner's paid plan, as part of the game. Contributors may use and edit them for OpenBike. ElevenLabs' terms allow them only combined with the game: don't republish them on their own, as a sound library or pack. Not covered by either licence above. |
| Music (`game/assets/music/`) | The owner's tracks and tracks generated with ElevenLabs Music under the owner's account, part of the game. Use them only as part of OpenBike, never as a separate music collection. Not covered by either licence above. |
| Design references supplied by the owner (`docs/superpowers/specs/assets/**/user-*.png`, `reference-sheet.jpg`) | Reference only. Not covered by either licence. |
| World data (`game/world_data/`, built by `tools/worldbuild`) | © OpenStreetMap contributors, ODbL 1.0. Contains Environment Agency information © Environment Agency and database right, Open Government Licence v3.0. Contains OS data © Crown copyright and database right 2026 (OS OpenMap Local building outlines, Open Government Licence v3.0). Street trees from the London Datastore's Local Authority Maintained Trees (Greater London Authority, Open Government Licence v3.0). Road markings follow the TSRGD 2016 diagrams, Crown copyright, Open Government Licence v3.0. |

The in-game Credits screen lists the world data, model, statue, sound, music, font and Godot engine attributions. [`CONTRIBUTING.md`](CONTRIBUTING.md) explains the licences contributions come in under.

