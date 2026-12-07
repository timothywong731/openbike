# OpenBike: design

Date: 2026-12-02 · Status: draft for approval
Background research: the reference-app UX research (kept outside the repo).

## 1. Intent

OpenBike is a personal, **fully offline** Windows app for indoor cycling on the owner's **Wattbike Atom**, in the spirit of commercial indoor-cycling apps. You ride a bright, game-style 3D world built from **real London roads**. Hills in the game change the resistance on the bike. You can follow built-in structured workouts, and you can race replays ("ghosts") of your own earlier rides, with computer-controlled riders coming later. Rides are saved locally and can be uploaded to Strava when you choose.

Why: the owner wants their own local, offline version of a commercial indoor-cycling app for 3D racing and exercise. It must not depend on a subscription, a server, or other riders being online.

## 2. Goals, non-goals, anti-goals

**Goals (v1, Windows)**
- Connect to the Atom and to a heart-rate source (chest strap, or a Garmin watch in "Broadcast HR" mode). Reconnect automatically.
- Ride a connected network of real London roads at true gradients. At junctions you choose which way to go, as in the reference app.
- Free ride in SIM mode (the road gradient drives resistance), workouts in ERG mode (the bike holds the target watts), and ghost races.
- A game-style in-ride screen: layout A (see §6.6).
- Save every ride as a `.FIT` file. Optional upload to Strava and intervals.icu. Export routes as GPX.
- Install from an **MSI**.

**Non-goals for v1 (deliberately deferred)**
- Computer riders (milestone 6), the Android tablet build (v2), and Box Hill (needs ~25 km of real RideLondon road).
- Multiplayer, accounts, servers, events, racing scores.
- XP, levels, currency, badges, PowerUps, avatar/bike customisation.
- Weather and day/night cycles, traffic, ANT+, the reference app's proprietary controllers, virtual gearing (the Atom shifts internally), a Garmin Connect API, and a generator that turns any GPX file into a world.
- iPad (no Mac in the house).

**Anti-goals (failure even if it "works")**
- Needing the internet to ride.
- Invented roads. Every road in the world is a real road at its real position, length and gradient.
- Climbs that don't feel like the real climb, for example from a wrong gradient scale or noisy elevation.
- Losing a ride. A crash or disconnect mid-ride must not lose what was recorded.
- Copying the reference app's assets, names (its world names and so on) or branding. The style may be *similar*; the content is ours.
- Windows-only shortcuts that block the Android port (§5).

## 3. Constraints and known facts

**The owner's Atom** (probed over BLE from this PC, 2026-12-02; it advertises as `WattbikeAtom26109045`):
- **Services:** FTMS `0x1826`, Cycling Power `0x1818`, CSC `0x1816`, plus a proprietary `b4cc1223-…` service, which we don't need. Connects unpaired; there is no Device Information service.
- **FTMS features:** reports cadence and power. Accepts targets for **power (ERG)**, **inclination** and **indoor-bike simulation (0x11)**. Does **not** support a resistance-level target (the bike answers `80 04 02`).
- **Ranges:** ERG **40–2000 W in 5 W steps**; grade **−10.0% to +25.0% in 0.1% steps**. Read these at runtime rather than hard-coding them.
- **Indoor Bike Data `0x2AD2`:** flags `0x0044`, giving speed, cadence and power at **~2 Hz**. FTMS power and CPS power are identical. CPS adds left/right balance.
- **Gears:** the Atom shifts its 22 gears internally, so the app sends grade and does not model gears.
- **Reference data:** `tests/fixtures/atom_ride_30s.csv` holds a 30 s live recording with raw notification bytes. `atom_gatt_probe.txt` holds the full GATT dump, and the probe scripts sit alongside it.
- **Bluetooth so far:** this was proven only from Python (bleak). The first task of M1 is to prove the same from C# WinRT.

**Platform:** Windows 11, a Godot 4.6 .NET build, and C# (.NET 10 installed; Godot 4.6 needs .NET ≥ 8). The world spans roughly 22 km east–west (Ealing to the Isle of Dogs) by 18 km north–south (Highgate to Richmond Park), which is beyond comfortable single-precision range. Use a **floating origin** (or Godot's double-precision build).

**Project licence (owner: "free open source project", used just by the owner):**
- **Code:** MIT. This was my call, then the owner's decision on 2026-12-07: others may sell closed forks, and the owner wants to sell a paid, extended version one day. It's compatible with Godot (MIT), with CC BY assets, and with using Garmin's FIT SDK as a test-only dependency.
- **Original art:** CC BY-SA 4.0 (`LICENSE-ASSETS`; owner's decision, 2026-12-07: reuse with credit, changed versions stay open). The ElevenLabs sound effects, the owner's music and third-party files are excluded; README, section Licence, has the map.
- **World data built from OSM:** ODbL. The road graph, the per-point lat/lon and GPX exports are a derivative database.
- **EA-derived terrain:** carries the OGL attribution.
- **Third-party assets:** CC0 or CC BY only; no NC or NoAI.
- **What goes in git:** large generated world data is a build output shipped in the MSI or release downloads, not committed. Committed: the pipeline, the hand-made dressing scenes, and the landmark sources.

**Data licences:**
- **OpenStreetMap (ODbL):** attribution in the credits. Treat rendered output as a "produced work".
- **Environment Agency LiDAR DTM/DSM 1 m (Open Government Licence):** attribution in the credits.
- **Garmin FIT SDK:** has a proprietary licence. OpenBike writes FIT with **its own minimal encoder** (*my call*), and Garmin's `Garmin.FIT.Sdk` NuGet package is used **only in tests**, to decode and validate what we write.
- **Google Photorealistic 3D Tiles:** excluded (their terms forbid offline use).

**Strava (rules since June 2026):** the owner registers their **own** Strava API app. Single-athlete capacity is enough. Strava now requires a paid subscription for developer apps. The client secret is never shipped. If there's no Strava subscription, manual FIT upload always works.

## 4. Approaches considered

**Engine:**

| | Godot 4.6 + C# (**chosen**) | Unity 6 + C# | Electron + three.js |
|---|---|---|---|
| BLE on Windows | in-process WinRT, as already proven | needs a native plugin or helper process | Web Bluetooth |
| Big streamed world | fine with chunking, but young tooling | most mature (Rouvy uses Unity) | weakest |
| Cost / openness | free, MIT | free personal tier, closed source | free |
| Android later | C# on Android is "experimental, good enough" | mature | n/a |

Chosen by the owner: Godot + C#. Unreal was ruled out as C++-heavy and overkill for one developer.

**World content:** hand-polished predefined real routes (**chosen**) versus generating any GPX into a world. The owner prefers fewer routes that look much better.

**Connecting routes:** real connecting roads only (**chosen by the owner**) versus game-style invented links. As a result, Box Hill is deferred.

**HUD:** layout A, the full display (**chosen**), versus B, a clean bottom bar.

## 5. Architecture

```
OpenBike.sln
├─ src/OpenBike.Core/            .NET class library, no Godot or WinRT dependency
│   ├─ Sensors/   FTMS/CPS/CSC/HRS parsers + FTMS control commands; IBikeConnector, IHeartRateConnector
│   ├─ Sim/       SimulatedBike (fake power/cadence; replays recorded CSV) for riding without the bike
│   ├─ Physics/   power → speed; grade → trainer command
│   ├─ Routes/    road graph, routes, navigation, junction choice
│   ├─ Workouts/  .zwo parser, ERG scheduler, built-in library loader
│   ├─ Rides/     1 Hz recorder (crash-safe), ghost index/replay, FIT writer, GPX export
│   └─ Sync/      Strava + intervals.icu clients, upload queue
├─ src/OpenBike.Ble.Windows/     WinRT GATT implementation of the connectors (net10.0-windows10.0.19041.0)
├─ tests/OpenBike.Core.Tests/    xUnit; fixtures = real Atom notification bytes
├─ game/                         Godot project: scenes, HUD, rider, world streaming, menus
├─ tools/worldbuild/             offline pipeline: OSM + EA LiDAR → road graph + terrain + buildings
├─ content/landmarks/            Blender sources for hand-modelled landmarks
└─ installer/                    WiX MSI
```

**Portability rule (for the Android v2):** game code talks only to the `IBikeConnector` and `IHeartRateConnector` interfaces. All the WinRT code lives in `OpenBike.Ble.Windows`. The UI must work with both touch and mouse. Graphics must stay within what Godot's Mobile renderer can do, and every mesh must have LODs.

## 6. Behaviour

### 6.1 Devices
- **Heart rate:** the owner rides with a **Garmin watch** using "Broadcast Heart Rate". OpenBike reads it over **BLE** (`0x180D`). Before M1 starts, confirm the watch shows up in a BLE scan. If the model only broadcasts over ANT+, stop and ask: the options are a BLE chest strap, or adding ANT+ (a USB stick plus an `IHeartRateConnector` implementation).
- **Holding on to the owner's devices** (owner requirement, 2026-12-02: "ensure connectivity, no jumping to other devices"). The watch and the Atom each accept only one Bluetooth app at a time. If OpenBike lets go, a phone app (Garmin Connect, Wattbike Hub) grabs the device. So:
  - **Connect by saved address only:** OpenBike only ever connects to the saved device and never switches to another one on its own.
  - **Connect early, hold for the app's lifetime:** connect at app launch, keep the link for the whole time the app is open (not just during a ride), and never disconnect between rides.
  - **On a drop, Windows reconnects by itself:** keep the Windows GATT session (`MaintainConnection`) alive across drops, so Windows reconnects the moment the device advertises again. On reconnect, re-subscribe, and for the bike re-request control.
  - **Explain a missing device:** if a saved device isn't found for 10 s, the device row explains that it is probably held by another app or phone and says to close that app or turn off the phone's Bluetooth. OpenBike can't take a link away from another app; it can only grab it first and keep it.
- **First run:** scan, then pick the bike (name starts `WattbikeAtom`, or anything advertising FTMS) and an HR source (anything advertising `0x180D`). Remember the device IDs. Auto-connect on later launches, and auto-reconnect with backoff if the connection drops mid-ride. The ride keeps going and the HUD marks the sensor red.
- **Atom control sequence:** subscribe to `0x2AD2`, `0x2ADA` and the `0x2AD9` indications, then *Request Control (0x00)* and *Start (0x07)*. After that, send *Set Indoor Bike Simulation (0x11)* in SIM mode or *Set Target Power (0x05)* in ERG mode. If the bike reports control lost (`0xFF` status), request control again.
- **What to use from each sensor:**
  - Power and cadence come from `0x2AD2`.
  - CPS left/right balance is recorded to the FIT file but not shown on the HUD.
  - The bike's own speed figure is ignored, because OpenBike computes speed itself.
  - HR comes from `0x2A37`.
- **SimulatedBike:** a SimulatedBike connector stands in for the Atom so the game can run without it (keyboard sets the watts, or a recorded CSV is replayed).

### 6.2 Physics and resistance
- **Model:** speed comes from the standard steady-state cycling power model (Martin et al. 1998), with gravity, rolling resistance, aero drag and drivetrain loss, integrated every frame.
- **Starting constants (tunable):**
  - **Mass:** rider weight from the profile plus an 8 kg bike.
  - **Drag area (CdA):** derived from height and weight, about 0.32 m² as a fallback.
  - **Rolling resistance (Crr):** 0.004 on tarmac.
  - **Air density:** 1.225 kg/m³.
  - **Drivetrain loss:** 2%.
- **Constant location:** keep all constants in one settings file. They are calibration knobs.
- **SIM mode:** the grade sent to the bike is the road grade × *trainer difficulty* (default 50%, adjustable 0–100%), clamped to the bike's range. Send it when it changes by ≥0.1% and at most about 2× per second. The grade is a smoothed look-ahead of ~10 m so real-world LiDAR noise isn't felt.
- **ERG mode:** send the target watts. Targets below the bike's 40 W floor are sent as 40 W.
- **No drafting in v1.** Ghosts never give draft. Drafting arrives with computer riders (Blocken-style ~25–27% saving behind one rider).

### 6.3 London road network
- **Data:** roads are taken from OSM and snapped to their real geometry. Elevation is sampled from the EA 1 m DTM and smoothed. Coordinates are British National Grid (EPSG:27700) metres, with WGS84 lat/lon stored per point for exports.
- **Graph:** edges are real road segments and nodes are junctions. **Turns are possible only at nodes where two OpenBike roads meet.** Every other side street is visible but closed with barriers. All roads can be ridden in both directions.
- **Map:**
```
 Swain's Lane loop (Highgate) ── Highgate Rd ── Regent's Park Outer Circle
                                                     │ Baker St / Gloucester Pl
 Ealing loop ═ Uxbridge Rd ═ Shepherd's Bush ═ Bayswater Rd ═ Marble Arch ═╦═ Hyde Park loop
                                                          Park Lane ║ Hyde Park Corner
   ┌─ Constitution Hill ─ Buckingham Palace ─ The Mall ─ Admiralty Arch ─ Charing Cross ─ Strand ─ Fleet St ─┐
   │                                                                                                  St Paul's ═ Tower Hill ═ CS3 ═ Limehouse ═ Isle of Dogs loop
   └─ Birdcage Walk ─ Westminster ─ Victoria Embankment ─ Blackfriars ────────────────────────────────┘
 Ealing ── South Ealing Rd ── Kew Bridge ── Richmond ── Richmond Park loop
```
- **Exact streets:** the street-level line of each connector (for example Ealing → Kew Bridge, and Tower Hill → Canary Wharf along CS3) is chosen by the builder from the real roads, preferring the real cycle routes (CS3/East–West Cycleway, the Uxbridge Road cycleway).
- **Preset routes** (all loops; lengths are approximate until built):

| Route | ~km | Notes |
|---|---|---|
| Regent's Park Outer Circle | 4.4 | flat; **first route (M1)** |
| Hyde Park loop | 4.5 | Carriage Drives / Serpentine Rd |
| Westminster loop | 7 | Palace → Mall → Strand → St Paul's → Embankment → Westminster |
| Isle of Dogs loop | 8 | Docklands, Canary Wharf |
| Richmond Park loop | 10.7 | rolling, Broomfield Hill |
| Highgate Climb | 12 | Regent's Park + Swain's Lane |
| Ealing ⇄ St Paul's | 32 | the east–west spine and back |
| London Grand Tour | ~65 | everything |

- **Riding the network:**
  - **Free ride and workouts:** at a junction, the choices appear 200 m ahead. Pick with the ←/↑/→ keys or by tapping/clicking. With no input, you stay on the current route.
  - **Ghost races:** turns are locked to the route.
  - **Leaving a route (*my call*):** once you turn off your chosen route, you are "off route":
    - **Junction default:** at each junction you go to the exit closest to straight ahead.
    - **Elevation strip:** shows the next 2 km along that default path.
    - **Laps:** not counted.
    - **Rejoining:** you're back on the route as soon as you rejoin it at the point where you left it.
  - **What every ride stores:** the **actual path taken**, as a list of road segment, direction and the time you entered it. A preset route ID and lap splits are stored only for the stretches spent on that route.
  - **Ghosts and best times** come only from complete laps of a preset route, so an off-route ride never becomes a ghost by accident. Because the path is stored from M1, the ride format doesn't change when junctions arrive in M5.

### 6.4 World look and content
- **Style (the owner's standing requirement):** the whole 3D world is in **game-style**. That means bright, saturated colours, simple clean materials, soft sunny daytime lighting, stylised trees and buildings, and a clean cartoon-ish rider. Not photoreal.
  - **Generated content too:** this applies to the generated buildings, the facade kits, the trees and the restyled landmark models alike.
  - **What to compare against:** Commercial indoor-cycling apps' worlds are a reference for look and feel only. Never copy their assets.
- **Pipeline (`tools/worldbuild`, Python + Blender):** the road graph and road meshes use real widths. Terrain comes from the DTM. Generic buildings are extruded from OSM footprints, with heights from DSM−DTM or OSM tags and a small set of stylised facade kits. Trees come from OSM and the DSM. Everything is exported as glTF chunks with LODs, streamed by distance.
- **"Hand-polished" (*my call*)** means three layers, so hand edits survive regenerating the city:
  1. **Generated base:** terrain, roads and generic buildings from the pipeline, rebuilt at will.
  2. **Per-route dressing:** Godot scenes placed by hand on top of the base and never overwritten. They hold railings, gates, street furniture, signs, notable local buildings and cycle-lane details.
  3. **Landmarks.**
- **M1's bar:** Regent's Park should feel like the real Outer Circle: the Nash terraces (Park Crescent, Cumberland Terrace), the London Central Mosque dome, the zoo's Snowdon Aviary, park railings and gates, and the BT Tower on the skyline.
- **Landmarks:** St Paul's, Tower Bridge, the Tower of London, One Canada Square, Elizabeth Tower and Parliament, Buckingham Palace, the Victoria Memorial, Admiralty Arch, Nelson's Column, the Royal Courts of Justice, Marble Arch and the London Eye (visible across the river).
  - **Reuse first:** search for an existing downloadable model (Sketchfab, Poly Pizza, Poly Haven) and use it if the licence fits:
    - **Allowed:** CC0, or CC BY with credit in the credits screen.
    - **Never:** CC BY-NC (OpenBike is open source, and NC would make the repo not fully free), models flagged "NoAI" (the builder is an AI agent), or paid models without the owner's OK.
  - **Then fit it to the world:** restyle to the bright palette, decimate, and add LODs. Hand-model a landmark only when nothing suitable exists.
  - **Keep a record:** list each landmark's source and licence in `content/landmarks/SOURCES.md`.
- **Whole-city models (owner asked, 2026-12-02):** ready-made "London 3D map" models (for example Sketchfab "London 3D Map – Real Scale – 2025 GIS Data", sold on Fab, 10.2 M triangles, NoAI clause) are **not** used for the city fabric. They are paid or unclear on licence, often carry NoAI terms, come as one huge mesh rather than streamable chunks, and are usually derived from the same OSM data. They also wouldn't line up exactly with our rideable road geometry. Our own OSM + LiDAR generator stays free, chunked, and exactly aligned to the roads.
- **Roads are empty:** no traffic or lights.
- **Credits screen:** OSM and EA attributions.

### 6.5 Modes
- **Free ride:** pick a route, ride in SIM mode, turn freely.
- **Workout:** pick a workout and a route. The bike runs in ERG mode. Turns follow the route unless you choose otherwise.
- **Ghost race:** pick a route and a number of laps. The default opponent is your best time for that route, direction and lap count, or any past ride of the same route. Start and finish are at the route's start line. Turns are locked.
- **Ramp test:** a built-in workout that starts at 100 W and adds 20 W/min until you stop. FTP is set to 75% of your best 1-minute power, and you confirm before it's saved.

### 6.6 In-ride screen (layout A)
The mockup is at [`assets/ride-hud-mockup.html`](assets/ride-hud-mockup.html).
- **Top centre:** power (large) and W/kg, HR, cadence; then speed, distance, elapsed time and metres climbed.
- **Top left:** the ghost gap (`+4.2 s`) and sensor status dots.
- **Top right:** the current grade, then route and lap.
- **Right:** rider list (ghost, and later the computer riders, and you).
- **Bottom:** elevation profile with you and the ghost marked, plus a minimap.
- **Centre:** the junction prompt.
- **Workout variant:** the top panel shows *target vs actual* watts and the time left in the block. The bottom strip shows the workout's blocks instead of elevation, with the next block and coaching text.
- **Rider:** a 3D cyclist whose pedalling follows your real cadence.

### 6.7 Workouts
- **Format:** `.zwo` workout XML. Power is a fraction of FTP. Supported elements: warm-up, cooldown, steady, ramp, intervals, free ride, and text events.
- **Library:** **15–20 original built-in workouts** (ramp test, endurance, tempo, sweet spot, threshold, VO2max, sprints, recovery), plus importing `.zwo` files from intervals.icu, TrainerRoad and similar.
- **Pausing and stopping:** pause automatically when cadence is 0 for more than 3 s and resume when pedalling restarts. Hotkeys skip a block or nudge intensity ±5%.

### 6.8 Rides, ghosts, export
- **Recording:** each 1 Hz sample holds time, power, cadence, HR, speed, distance, altitude, lat/lon, L/R balance, and the route position (edge plus offset). The recording is appended to disk continuously so a crash loses at most a few seconds.
- **Saving:** on finish, write a FIT activity (sport = cycling, sub_sport = virtual_activity) to `Documents\OpenBike\Rides\`, plus a small JSON sidecar (route ID, direction, lap split times) that the ghost index uses.
- **Ghosts:** a ghost is a past ride's distance-versus-time curve on the same route and direction, interpolated each frame. It is drawn as a translucent rider.
- **Strava:**
  - **Account:** the owner has a Strava account. Whether Strava will grant a developer app without a paid subscription is checked when M4 starts. If it won't, Strava stays as manual FIT upload and intervals.icu is the automatic target.
  - **Setup:** in Settings, the owner enters their own Strava API client ID and secret. Sign-in uses OAuth through a `127.0.0.1` loopback redirect. Tokens are encrypted with Windows DPAPI.
  - **Upload:** `POST /uploads` with `data_type=fit`, `sport_type=VirtualRide`, `trainer=1` and a unique `external_id`.
  - **Offline queue:** if the PC is offline, the upload waits in a queue and retries.
- **intervals.icu:** upload with an API key.
- **Route export:** GPX of any preset route (`trk` with real coordinates and elevation).
- **GPS in FIT files (*my call*):** include real London lat/lon so Strava shows the ride on the map, marked as VirtualRide. The builder must check whether Strava matches VirtualRide activities to outdoor segments. If it does, default to leaving GPS out (a setting).

### 6.9 Profile and settings
Weight, height, FTP, trainer difficulty, devices, Strava/intervals.icu credentials, and the physics constants file. Units are metric.

### 6.10 Installer
WiX Toolset v5+ MSI containing the Godot .NET export (which bundles its runtime) and the world data. It adds a Start-menu shortcut and a clean uninstall, and leaves user data (`Documents\OpenBike`) in place. Unsigned for now; SmartScreen warnings are acceptable.

## 7. Milestones

Each milestone is something the owner can ride.
1. **Regent's Park on Windows:** BLE (bike and HR) plus SimulatedBike, physics plus SIM grade, the Outer Circle built end-to-end through the world pipeline, HUD layout A, crash-safe recording to FIT, and the MSI.
2. **Workouts:** ERG, the `.zwo` player, the built-in library, the ramp test, the workout HUD.
3. **Ghosts:** the ghost index, ghost races, locked-turn mode, PB tracking.
4. **Sync and export:** Strava, intervals.icu, GPX route export.
5. **Full London network:** all roads, junction UI, minimap, all preset routes, landmarks.
6. **Computer riders** with drafting.

Later: the Android tablet (v2), and Box Hill via the real RideLondon roads.

## 8. Left to the builder
- Project and folder layout details.
- The FIT encoder: the Garmin SDK, or our own minimal encoder.
- The exact smoothing and look-ahead for elevation and grade.
- Chunk size and LOD distances.
- Facade kits and tree models: CC0 sources such as Poly Haven, Kenney and Quaternius are fine.
- The rider model and pedalling animation.
- Menu screens: style them to match HUD A.
- Reconnect backoff values.
- The street-by-street line of connectors, within §6.3.
- How to obtain the EA LiDAR tiles and OSM extract (Defra Data Services Platform, Geofabrik).
- Test strategy: Core is unit-tested against real Atom bytes and the physics/ERG logic; the game is checked by riding.
