# Track "look": renderer and light (delivery plan B1 + B2)

Base: `main` 2ff9e29, branch `track-look`, worktree `openbike-look`. Spec: delivery plan §2 row 1, §3 "Renderer and look", §4 B1 and B2.
Goal: the biggest single step from the flat midday Mobile render towards the concept art's golden-hour light.

Rules: pure logic in `src/OpenBike.Core` with xUnit first (red, then green); 0 warnings; full `dotnet test` green; `--e2e` green in network
mode and with `--legacy-world`; settings card works at 1280x720 and 1920x1080 with 44 px targets; perf gate on High (median 60, 1% low >= 45).
No edits to GLBs, `tools/assets/*.py` or the foliage shader (M7 owns them). Shared files (RideScene, Main settings card, WorldLoader,
SceneryBuilder) get minimal, additive changes.

## Task 1: measure the concept palette

- `tools/art/sample_concepts.py <concept dir>`: PIL only. Per image, classify pixels by HSV and band (sky top, sky at the horizon, foliage,
  road, stone; arms and bars cut off), split each class into sunlit (top luminance quartile) and shade (bottom quartile), and print medians
  plus the 99.5th-percentile highlight colour, then the median over all 18 images.
- `docs/art/light-and-palette.md`: the measured table, what it implies (key:fill ratio, shadow tint, sky gradient), and the chosen light rig.
- Proof: the script runs on the 18 images and its numbers are in the doc.

## Task 2: graphics presets Low / Medium / High / Ultra (Core)

- `WorldDetailLevel.Names` gains "Ultra" (life counts as High, a few more clouds); the saved field stays `WorldDetail`, default "High".
- `GraphicsPreset.For(setting)`: renderer (Low = mobile, rest = forward_plus), SSAO/SSIL on and quality, glow, volumetric fog, shadow
  distance/splits/soft quality/atlas, MSAA/screen-space AA/TAA, mesh LOD threshold, bush density.
- Tests (`GraphicsPresetTests`): Low is the only Mobile preset and turns off every Forward+-only effect; effects never switch off going up a
  level; shadow distance and AA never go down going up; High (the default and the perf gate) keeps SSAO, SSIL, glow and volumetric fog;
  unknown setting = High. `WorldLifeTests.DetailSelection_MenuIndex` updated for four names.

## Task 3: the renderer switch (Core + App)

- Mechanism: a launch argument. Godot picks the renderer at start-up; `project.godot` says forward_plus. When the saved preset wants
  another renderer than the running one and the command line has no `--rendering-method`, App relaunches itself once with
  `--rendering-method <wanted>` (same engine and user arguments) and quits. State lives only in settings.json, so dev runs with a scratch
  `--settings-path` never touch the owner's set-up, and an explicit `--rendering-method` always wins (and stops any loop).
- `RendererSwitch.RelaunchArgs(running, wanted, engineArgs, userArgs)` in Core.
- Tests: same renderer = null; `--rendering-method` already given = null; otherwise engine args + the flag + `--` + user args, in order.

## Task 4: time of day and the light rig (Core)

- `AppSettings.TimeOfDay` ("GoldenHour" default, "Midday", "Overcast"); `LightRig.For(setting)`: sun elevation/azimuth/colour/energy,
  ambient, sky zenith/horizon/sun-side colours, cloud colours, fog colour/density, exposure, glow; `LightRig.SunDirection`.
- Tests (`LightRigTests`): golden-hour sun 25-32 deg, warm key (r > b) and cool fill (b > r); midday sun higher than golden hour; overcast
  sun weaker with brighter fill and no sun disc; unknown = golden hour; the sun direction points down at the elevation and toward the
  azimuth's opposite; settings written before the field load as golden hour and the field round-trips.

## Task 5: colour grade LUT (Core)

- `ColorGrade.Apply(rgb)` (split tone: cool shadows, warm highlights; vibrance; gentle S-curve) and `ColorGrade.Lut(n)` (RGB8 bytes,
  slice = blue, texel centres at (i + 0.5) / n as Godot samples the 3D LUT).
- Tests: strength 0 is identity; shadows lean blue, highlights lean warm; grey stays near grey; output stays in [0, 1]; luminance never
  falls as input luminance rises along the grey axis; the LUT's size and one known texel.

## Task 6: renderer and look in the game

- `project.godot`: forward_plus; feature tag "Forward Plus".
- `game/style/shaders/sky.gdshader`: zenith-to-horizon gradient with a warm band toward the sun, a sun disc with an HDR glow halo, and a
  faceted cloud layer (a triangulated noise height field, flat-shaded per facet, lit by the sun). No TIME, so the radiance map is static.
- `game/scripts/world/Look.cs`: builds the WorldEnvironment (from `GameStyle.tres`), the sun and the viewport settings from
  `GraphicsPreset` + `LightRig`, the 3D LUT from `ColorGrade`. `RideScene` calls it in place of its inline light and environment.
- `WorldKit.Detail` clamps Ultra to High's dressing rules; bush spacing follows the preset's density.
- Settings card: "World detail" becomes "Graphics" (Low/Medium/High/Ultra) with a restart note when the renderer changes, and a new
  "Time of day" row. App relaunch from Task 3 at start-up.
- Proof: build with 0 warnings; `dotnet test`; `--e2e` network and `--legacy-world`; `--menu-shot --audio-world` at 1280x720 and
  1920x1080; a High and a Low (`--rendering-method mobile`) ride frame.

## Task 7: evidence, iteration, perf, report

- Re-capture the 10 concept viewpoints (notes.md cameras), build concept | before | after sheets in
  `.superpowers/sdd/track-look/evidence/`, look at every sheet, tune the rig and post at least twice, re-capture.
- Perf gate run on High (`--sim --sim-watts 300 --perf --perf-lap --route regents-hyde-park --time-scale 6`), plus Low and Ultra.
- Report in `.superpowers/sdd/track-look/report.md`.
