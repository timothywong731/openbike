# M5a "Living world and audio" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Regent's Park should feel alive and sound good. It gets:
- walking pedestrians, cheering spectators at a start/finish gantry, and cars in the oncoming lane;
- drifting clouds, circling birds, swaying trees, waving flags and moving water;
- the owner's background music;
- ambient world sound, gameplay stings and UI clicks, all generated with ElevenLabs and controlled by volume sliders.

**Architecture:**
- **Audio:** an `AudioDirector` autoload manages the buses (Music / Effects / Ambience), the music playlist, ducking, a pooled set of 3D ambient emitters, and the speed- and cadence-driven bike and wind loops.
- **Game events:** stings come from events that already exist: `LapCompleted`, race phase changes, workout block changes, the ramp result and toasts. UI clicks come from `Ui.Button`.
- **World life:** a `WorldLife` node adds the clouds, birds, flags, gantry, spectators, walkers and traffic, fed by new world data.
  - **New world data:** footpaths and lanes, exported by the Python pipeline.
  - **Rendering:** shaders handle the animation (flag, foliage sway, water, wing flap, crowd bob). Walkers use CC0 animated models. Everything goes through visibility ranges and pools, inside a measured frame budget.
- **Sound effects:** `tools/sfx/generate.py` generates them once into `game/assets/sfx/`. It reads the key from `.env` at runtime and never logs it.

**Tech Stack:** Godot 4.7.2 .NET (Mobile renderer), C# .NET 10 and Python 3 (worldbuild, sfx tool). It uses the ElevenLabs Sound Effects API and CC0 models (Quaternius, Kenney, Poly Pizza).

**Spec:**
- `docs/superpowers/specs/2026-12-02-openbike-design.md`: §6.4 world look ("bright, saturated, game-style") and the prebuilt-assets rule (CC0 / CC BY only, never NC/NoAI, credited).
- **Owner decisions (2026-12-03):**
  - The step 5 scope is this plan plus M5b London network.
  - Traffic, pedestrians and crowds are wanted. This overrides §6.4 "Roads are empty".
  - Use the owner's music in `game/assets/music`.
  - Generate sound effects with ElevenLabs.

**Research:** kept outside the repo in `D:/Repositories/openbike-research/reports/Living world and audio.md` and its notes. They cover the reference app's footage and sound design, CC0 assets and Godot techniques.

## Global Constraints

- **Trademark (owner's hard rule):** the reference app's trademarked name must never appear in any project file, comment, string, file name or commit message. `RepoHygieneTests` enforces this.
- **Secrets:** `ELEVENLABS_API_KEY` is read from the process environment, or from a `.env` file whose path is passed on the command line (default `D:/Repositories/openbike/.env`).
  - It is never printed, logged, written to another file or committed.
  - `.env` is git-ignored.
- **Assets:**
  - **Licences:** models are CC0 or CC BY only, never NC or "NoAI".
  - **Records:** every model is recorded in `game/assets/SOURCES.md`, as title, author, licence and URL. CC BY models are also credited on the Credits screen.
  - **Generated sound effects:** recorded as "Generated with ElevenLabs Sound Effects for OpenBike (owner's account), <date>, prompt: …".
  - **Music:** recorded as "Supplied by the OpenBike owner".
- **Look:** keep OpenBike's bright, stylised, low-poly look. Imitate the reference app's ideas (gantries with countdowns, soaring birds, big soft clouds, haze, dense near-road props) but never copy its art.
- **Performance budget:**
  - On the owner's PC at 1280×720 or 1080p with the Mobile renderer: **≥ 60 fps median and ≥ 45 fps at the 1st percentile** during a sim ride with "World detail: High".
  - "Low" must stay at or above the M1 baseline.
  - Every task that adds draw load runs the existing `--perf` harness before and after, and records both numbers in its report.
- **Rider space:** world life never blocks the rider's lane or path. Cars use only the oncoming lane or parked bays. Walkers stay on footpaths and pavements.
- **Unchanged from M1–M4:** physics, recording, FIT, ghosts, workouts and sync. Only `Platform.cs` touches Windows types. TreatWarningsAsErrors. The UI works by mouse and touch, with buttons ≥ 44 px.
- **Audio defaults:**
  - Music on at 60 %, Effects at 80 %, Ambience at 60 %.
  - Ducking lowers music by 6 dB under stings.
  - Nothing is so loud or repetitive that it annoys. The research found that riders complain about loud road noise and UI dings.

## Review Focus

1. **Long rides.** A 90-minute workout must not make music or ambience repetitive or jarring.
   - **Music:** shuffle without an immediate repeat, crossfade between tracks, and keep the effects and stings varied.
   - **Ambient one-shots** (horn, dog, bells) get a minimum gap of 45 s or more, plus random jitter.
   - **Test:** Task 1 `Playlist_NoImmediateRepeat_Crossfades`, and Task 4 `OneShotCooldowns`.
2. **Missing or unreadable audio files.** A deleted mp3, or a new owner-supplied track with an odd name, never crashes the game. Missing sounds are simply silent, with one log line. **Test:** Task 1 `MissingFiles_Silent`.
3. **Frame rate on the owner's PC.** "High" meets the budget. If it doesn't, the defaults drop to "Medium", which halves densities and shortens ranges. **Evidence:** the `--perf` numbers in each world task.
4. **World data from an older pipeline run.** If `footpaths.json` or `lanes.json` is absent, the walkers and traffic are skipped and everything else works. **Test:** Task 6/7 `MissingWorldData_Skips`.
5. **Audio follows riding state.** Gameplay stings and bike or wind loops follow the real ride state, with no wind while stopped. Music and stings play in menus and summaries only where intended. Pausing via the Esc menu ducks the ambience. **Test:** Task 4 `BikeLoops_FollowSpeedCadence`.

---

### Task 1: AudioDirector (buses, music playlist, settings)

**Files:**
- Create: `game/scripts/audio/AudioDirector.cs` (autoload) and `game/scripts/audio/Playlist.cs`. `Playlist` is pure C# with no Godot types, so it can be tested.
- Test: `tests/OpenBike.Core.Tests/Audio/PlaylistTests.cs`. The test project links `game/scripts/audio/Playlist.cs` as a source file. Alternatively, put `Playlist` in Core under `src/OpenBike.Core/Audio/`; that choice is the implementer's, and it should be the simpler one.
- Modify: `game/project.godot` (autoload and bus layout `default_bus_layout.tres` with Music, Effects and Ambience buses; a compressor on Music, sidechained from Effects). Also modify `AppSettings` (Core: `MusicOn = true`, `MusicVolume = 0.6`, `EffectsVolume = 0.8`, `AmbienceVolume = 0.6`, `WorldDetail = "High"`) and `game/export_presets.cfg` (make sure `assets/music/*` and `assets/sfx/*` are exported).

**Interfaces:**
```csharp
public sealed class Playlist { public Playlist(IReadOnlyList<string> tracks, Random rng); public string? Next(); }  // shuffle-bag, never the same track twice in a row (when ≥ 2 tracks)
public partial class AudioDirector : Node {
  public static AudioDirector I { get; }
  public void PlaySting(string id, float volumeDb = 0);   // Effects bus; looks up res://assets/sfx/<id>.mp3; missing → silent + one log line
  public void SetMusicContext(MusicContext c);            // Menu (−6 dB), Ride (0 dB), Summary (−3 dB)
  public void ApplySettings(AppSettings s);               // bus volumes (linear→dB), mute when 0, MusicOn
}
public enum MusicContext { Menu, Ride, Summary }
```

**Music behaviour:**
- **Track list:** read `res://assets/music/*.mp3` at runtime through `DirAccess` (also accept `.ogg`).
- **Playback:** crossfade 3 s between tracks. Loop the playlist.
- **Ducking:** stings duck the music through the sidechain compressor on the Music bus (threshold about −24 dB, ratio about 6).

- [ ] **Step 1:** Write the failing tests:
  - `Playlist_NoImmediateRepeat_Crossfades`: 1,000 `Next()` calls never repeat a track back to back, and every track appears.
  - `Playlist_SingleTrack_Repeats`.
  - `MissingFiles_Silent`: `AudioDirector`'s loader returns null for a missing file. Pull it out as a pure helper so it can be tested.
  - `Settings_AudioDefaults_AndOldFilesLoad`.
- [ ] **Step 2:** Run red, implement, then run green and the full suite.
- [ ] **Step 3:** Run the game with `--menu-shot` and check the log shows music playing (track name and bus levels). Save the log as evidence.
- [ ] **Step 4:** Commit `git commit -m "feat(audio): audio director, music playlist with crossfade, buses and settings"`.

---

### Task 2: Sound-effect generation (ElevenLabs)

**Files:**
- Create: `tools/sfx/generate.py`, `tools/sfx/sfx.toml`, `tools/sfx/README.md`, `tools/sfx/tests/test_generate.py`.
- Output: `game/assets/sfx/*.mp3` (committed) and an `SFX` section in `game/assets/SOURCES.md`.

**How `generate.py` works:**
- **Usage:** `python tools/sfx/generate.py [--env D:/Repositories/openbike/.env] [--only id,…] [--force]`.
- **Key:** read from the environment or from `--env`, by parsing `KEY=VALUE` lines.
- **Request:** for each entry, `POST https://api.elevenlabs.io/v1/sound-generation` with header `xi-api-key`, JSON `{text, duration_seconds, prompt_influence}`, and `output_format=mp3_44100_128`.
- **Skipping:** an existing file is skipped unless `--force` is given.
- **Errors:** retry with backoff on 429/5xx. Never print the key, headers or response bodies that echo it.
- **Loops:** for entries marked `loop = true`, also write the Godot import setting `loop=true` (or let `AudioDirector` set `Loop` at runtime).
- **Tests:** they mock HTTP. They cover env parsing, the request shape, skip-existing, and that the key never appears in stdout or stderr.

**The list (`sfx.toml`, ~30 entries):** id, prompt, seconds and loop flag. Prompts are written fresh: concise, specific and "clean, no music".
- **UI:**
  - `ui_click` (0.3 s)
  - `ui_back` (0.4)
  - `ui_toggle` (0.3)
  - `notify` (0.8)
- **Gameplay:**
  - `lap` (1.2)
  - `pb_fanfare` (2.5)
  - `medal` (1.2)
  - `countdown_beep` (0.4)
  - `go` (0.8)
  - `finish_win` (3)
  - `finish_lose` (2)
  - `interval_tone` (0.6)
  - `workout_complete` (2.5)
  - `ramp_result` (2)
- **Crowd:**
  - `crowd_cheer` (4)
  - `crowd_clap_loop` (8, loop)
  - `crowd_murmur_loop` (10, loop)
- **Nature:**
  - `birds_loop` (15, loop)
  - `leaves_loop` (10, loop)
  - `water_loop` (10, loop)
  - `ducks` (2)
  - `dog_bark` (1.5)
  - `church_bells_far` (6)
- **Traffic:**
  - `traffic_far_loop` (12, loop)
  - `car_pass` (3)
  - `car_horn` (1)
  - `bus_pass` (4)
- **People:**
  - `chatter_loop` (10, loop)
  - `footsteps_loop` (6, loop)
- **Bike:**
  - `wind_loop` (8, loop)
  - `chain_loop` (4, loop)
  - `freewheel_loop` (4, loop)
- **Flag:** `flag_flap_loop` (6, loop)

- [ ] **Step 1:** Write the pytest tests with mocked HTTP. Run red.
- [ ] **Step 2:** Implement, then run green.
- [ ] **Step 3:** Run it for real (the owner authorised the spend), then:
  - spot-check every file: duration and non-silence, via an RMS check in a tiny script;
  - regenerate any that are silent or wrong once, using `--only`;
  - list the outcomes in the report.
- [ ] **Step 4:** Update `SOURCES.md`. Commit `git commit -m "feat(audio): generated sound effects and the generator tool"`.

---

### Task 3: World data — footpaths, lanes, gantry and points of interest

**Files:**
- Modify: `tools/worldbuild/worldbuild/build_area.py` and add a small module, `tools/worldbuild/worldbuild/life.py`. Add tests under `tools/worldbuild/tests/`.
- Output, added to `game/world_data/regents_park/` (gitignored, built locally):
  - **`footpaths.json`:** OSM `highway=footway|path|pedestrian` inside the area, plus pavement offsets along the route ±5.5 m. Each path is a polyline in local metres with heights from the DTM, densified at 2 m, and with paths under 20 m dropped.
  - **`lanes.json`:** the route's oncoming lane (lateral offset of −2.5 m from the centreline, relative to the ride direction), parked-car bays (stretches with OSM `parking:lane` tags, or every Nth straight ≥ 60 m as a fallback), and an ambient road (Marylebone Road / Park Road when in the bbox, as a polyline for distant traffic).
  - **`poi.json`:** the start-line position and heading, for the gantry; the lake centroids, for water sound and ducks; and the tree-cluster centroids, for bird and leaves emitters.
- Modify the game `WorldLoader` so it parses these files when present (optional files).

- [ ] **Step 1:** Write the pytest tests:
  - paths are densified and stay inside the bbox;
  - the oncoming lane lies on the correct side relative to the route direction;
  - the POI file holds the start-line heading;
  - missing OSM tags fall back sensibly.

  Run red, implement, then run green.
- [ ] **Step 2:** Rebuild Regent's Park locally (`python -m worldbuild ...`, as in the README). Confirm the new files, and plot an overview PNG of paths, lanes and POIs as evidence.
- [ ] **Step 3:** Commit `git commit -m "feat(worldbuild): footpaths, lanes and points of interest for world life"`.

---

### Task 4: Ambient audio and bike sounds

**Files:**
- Create: `game/scripts/audio/AmbientField.cs` (a pool of `AudioStreamPlayer3D` emitters) and `game/scripts/audio/BikeAudio.cs`.
- Modify: `RideScene.cs` (create both, using `poi.json`), plus the hooks for gameplay stings in `Hud`/`RideScene`, `Ui.cs` (click on press) and the toast code (notify).

**Behaviour:**
- **Emitters:**
  - **Pool size:** at most 12 active 3D emitters. The nearest are active; the rest stop. Re-evaluate at 2 Hz.
  - **Placement:**
    - birds and leaves loops at tree clusters;
    - water at the lakes;
    - traffic far loop along the ambient road;
    - crowd murmur and clap at the gantry.
  - **Attenuation:** `ATTENUATION_INVERSE_DISTANCE`, unit size about 8, max distance about 120 m.
- **One-shots:**
  - **Rate:** randomised horn, dog, ducks near lakes, distant bells, and `car_pass` when an oncoming car passes within 15 m (Task 7). Each has a cooldown of at least 45 s plus jitter.
  - **Volume:** horn no more than once every 3 min, at −8 dB.
- **Bike and wind loops:**
  - **Wind (2D, Ambience bus):** volume follows speed, silent below 8 km/h and loudest at 50 km/h, with pitch between 0.9 and 1.1.
  - **Chain:** volume when cadence is above 0.
  - **Freewheel:** plays when cadence is 0 and speed is above 6 km/h.
  - **Paused:** all three are silent while paused.
- **Stings:**
  - **Laps:** `LapCompleted` plays `lap`, or `pb_fanfare` when the rank is 1 and not the first lap ever, or `medal` when the rank is 2 or 3.
  - **Race:**
    - Waiting to GO: three `countdown_beep`s at 3, 2 and 1 s before GO when a countdown exists. Otherwise `go` on start.
    - Finish: `finish_win` or `finish_lose`.
    - Crowd: `crowd_cheer` when crossing the gantry on a lap or at the finish.
  - **Workout:**
    - Last 3 s of each block: `countdown_beep` ×3, then `interval_tone` at the block change. The research says this is the reference app's behaviour.
    - `workout_complete` at the end.
  - **Ramp result:** `ramp_result`.
  - **Toasts:** `notify`.
  - **UI:** `ui_click` on every `Ui.Button`. Close and back buttons play `ui_back`; toggles play `ui_toggle`.
- **Esc pause menu:** ducks the ambience by −12 dB and pauses the bike loops.

- [ ] **Step 1:** Pure-logic tests, for logic extracted as testable helpers:
  - `BikeLoops_FollowSpeedCadence`: the volume curves.
  - `OneShotCooldowns`: a deterministic RNG and time.
  - `StingFor_LapEvent`: lap, PB, medal, and first-ever lap.

  Run red, implement, then run green.
- [ ] **Step 2:** Run a sim ride with `--hud-shot` and an audio log line per second (active emitters, loop volumes, stings fired). Save the log. Run `--perf` before and after, and record the numbers.
- [ ] **Step 3:** Commit `git commit -m "feat(audio): ambient emitters, bike and wind loops, gameplay stings, UI clicks"`.

---

### Task 5: Sky and nature — clouds, birds, tree sway, water, flags and the start/finish gantry

**Files:**
- Create:
  - `game/scripts/world/SkyLife.cs` (clouds and birds)
  - `game/scripts/world/Gantry.cs`
  - `game/shaders/foliage_sway.gdshader`
  - `game/shaders/flag_wave.gdshader`
  - `game/shaders/water.gdshader`
  - `game/shaders/wing_flap.gdshader`
- Modify: `game/scripts/world/SceneryBuilder.cs` (apply the sway to tree materials and the water shader to lakes) and `RideScene.cs`.

**Behaviour:**
- **Clouds:** 25–40 low-poly cloud meshes, generated procedurally from merged icospheres with a soft white unshaded-ish material. They sit at 120–220 m altitude in a MultiMesh and drift at about 2 m/s with the wind direction, wrapping at the edges of a 3 km box. No shadows.
- **Birds:** 3–5 flocks of 6–12 small low-poly birds, as a procedural mesh or a CC0 model. They circle tree clusters at 25–60 m using a Lissajous orbit plus jitter, with a wing-flap vertex shader. Flocks occasionally glide across the park.
- **Trees:** the sway shader displaces vertices by height. Amplitude grows with height and varies with a per-instance phase. It applies to the existing tree models through a material override that keeps their albedo.
- **Water:** the lakes use a stylised moving water shader (scrolling normal noise, Fresnel tint, gentle sparkle), set to work on the Mobile renderer.
- **Gantry:** an arch over the route at the start line from `poi.json`.
  - It has OpenBike-branded banners, with a `flag_wave` shader on two flags.
  - A digital board shows "LAP n", the race countdown or "FINISH". It mirrors the HUD state through a `SetText` method that `RideScene` drives.
  - Its `flag_flap_loop` emitter is part of Task 4's pool.
- **Lamp-post banners:** along the route every 120 m on the straights, using `flag_wave`.
- **World detail setting:** Low/Medium/High scales the counts (clouds 15/25/40, flocks 1/3/5, banners on or off).

- [ ] **Step 1:** Implement. Capture screenshots with `--hud-shot`: gantry with the crowd area (`m5a-gantry.png`), sky with clouds and birds (`m5a-sky.png`), lake (`m5a-lake.png`).
- [ ] **Step 2:** Run `--perf` before and after. The result must stay within budget.
- [ ] **Step 3:** Commit `git commit -m "feat(world): drifting clouds, bird flocks, tree sway, animated water, flags and start gantry"`.

---

### Task 6: Pedestrians and spectators

**Files:**
- Create: `game/scripts/world/Walkers.cs` and `game/scripts/world/Crowd.cs`.
- Add CC0 character assets under `game/assets/models/people/`:
  - a Quaternius character with the Universal Animation Library walk and idle clips, or Kenney animated characters;
  - convert FBX to GLB with Blender CLI if needed (a script goes in `tools/assets/`);
  - decimate to about 1.5–3 k triangles;
  - provide 4–6 colour and outfit variants;
  - record them in `SOURCES.md`.
- Modify `RideScene.cs`.

**Behaviour:**
- **Walkers:**
  - **Routes:** 40, 25 or 12 walkers (High, Medium or Low) follow `footpaths.json` polylines at 1.2–1.6 m/s, each walking both directions. At a path end they turn round or switch to a connected path.
  - **Animation:** walk is driven by speed. Some pause idle at benches or viewpoints for 5–20 s, chatting in pairs. Pairs give the `chatter_loop` emitter its position.
  - **Range:** visible within 180 m and culled beyond. Only walkers within 60 m run a full AnimationPlayer; farther ones use a cheap pose swap or a frozen walk frame. A shared AnimationLibrary keeps memory low.
- **Spectators:**
  - **Crowd:** 40, 24 or 12 posed people (Quaternius posed humans, or the same characters in idle/cheer poses) behind barriers either side of the gantry.
  - **Motion:** a vertex "bob/clap" shader on a MultiMesh, with no AnimationPlayer per person.
  - **Rider passes:** when the rider passes the gantry, raise the bob amplitude for 4 s and fire `crowd_cheer`.
- **Missing data:** if `footpaths.json` is missing, walkers are skipped (`MissingWorldData_Skips`).

- [ ] **Step 1:** Tests for the path follower, which is pure logic:
  - `Walker_FollowsPolyline_TurnsAtEnd`
  - `Walker_PausesThenResumes`
  - `MissingWorldData_Skips`

  Run red, implement, then run green.
- [ ] **Step 2:** Screenshots: walkers on park paths (`m5a-walkers.png`) and the cheering crowd at the gantry (`m5a-crowd.png`). Run `--perf` before and after.
- [ ] **Step 3:** Commit `git commit -m "feat(world): walking pedestrians and cheering spectators"`.

---

### Task 7: Traffic

**Files:**
- Create: `game/scripts/world/Traffic.cs`.
- Add CC0 car models under `game/assets/models/cars/`: Kenney Car Kit or Quaternius Cars, converted to GLB if needed, in 5–8 variants including a London-bus-like double-decker if a CC0 one exists. Record them in `SOURCES.md`.

**Behaviour:**
- **Oncoming lane:** 8, 5 or 3 cars drive the `lanes.json` oncoming lane at 25–32 km/h (the park limit is 20 mph). They keep at least 35 m apart and brake smoothly to hold that gap. They never enter the rider's lane.
- **Passing:** wheels spin. When a car passes within 15 m, play `car_pass` through Task 4.
- **Parked cars:** 6–12 static cars in the parked bays.
- **Distant traffic:** 10–20 cars on the ambient road, plus `traffic_far_loop` emitters.
- **Range:** visible within 250 m. Uses a few MultiMesh instances or simple pooled nodes.
- **Missing data:** if `lanes.json` is missing, traffic is skipped.

- [ ] **Step 1:** Tests:
  - `Traffic_KeepsGap_NeverInRiderLane` (pure lane-follow logic)
  - `MissingWorldData_Skips`

  Run red, implement, then run green.
- [ ] **Step 2:** Screenshot `m5a-traffic.png`. Run `--perf` before and after.
- [ ] **Step 3:** Commit `git commit -m "feat(world): oncoming and parked traffic, distant road traffic"`.

---

### Task 8: Settings UI, credits and the performance pass

**Files:**
- Modify `Main.cs`: add an "Audio & world" card, or extend the Profile card. It holds:
  - Music on/off and Music volume;
  - Effects volume;
  - Ambience volume;
  - World detail (Low/Medium/High), with a "(restart ride to apply)" hint where needed.
- Modify the Credits screen to list the new CC BY credits, the ElevenLabs note and the music note.

**Performance pass:** run `--perf` on High, Medium and Low on the owner's PC. If High misses the budget, tune the counts and ranges, or make Medium the default (rule on it).

- [ ] **Step 1:** Implement.
- [ ] **Step 2:** Screenshots: `m5a-settings.png` and the credits.
- [ ] **Step 3:** Run the e2e runs: M1 `--e2e`, `--e2e-workout`, `--e2e-race` and M4 `--e2e-sync` if present on the branch. They must print OK.
- [ ] **Step 4:** Commit `git commit -m "feat(game): audio and world-detail settings, credits, performance pass"`.

---

### Task 9: Merge readiness

- [ ] Run the final whole-branch review and its fix wave. M5a merges with M5b and the M4 work, and step 5 ships together as MSI `0.5.0`, via the standing merge-and-push authorization.
