# Track ui-menus: ride report, pairing page, home tabs, workout detail (I5–I8)

Branch `track-ui-menus` from main 2ff9e29. Spec: delivery plan §4 I5–I8 and the UI gap analysis §2.4–2.9. Layout and flow only: OpenBike keeps
its colours, Nunito, glyphs and wording. Shared files (Ui.cs, WorkoutGraph.cs, RideScene.cs, the Audio & world card) get additive changes only.

## Task 1 — Core ride metrics (TDD)
`src/OpenBike.Core/Rides/RideMetrics.cs`: `NormalizedPower` (4th root of the mean of the 4th power of the 30 s rolling average, null under
30 s), `Kilojoules` (Σ W·dt / 1000), `Kcal` (≈ kJ: 24 % gross efficiency and 4.184 kJ/kcal cancel out), `AveragePower`, `BestAverage(s)`.
`TrainingStress.Tss` reuses `NormalizedPower`.
Tests (`tests/.../Rides/RideMetricsTests.cs`): steady 200 W → NP 200; 30 s at 400 + 30 s at 0 → NP from the rolling mean; NP null under
30 samples; kJ of 1 h at 250 W = 900; kcal = kJ; best 5 s inside a ride; best null when the ride is shorter; existing TSS test stays green.

## Task 2 — Core power curve + FIT series (TDD)
`FitRecordReader.ReadRecords` (timestamp, distance, power, cadence, HR; invalid values null; `ReadDistance` built on it).
`RideSeries.FromRecords`: 1 Hz arrays, a gap filled with zero power (capped), duplicate seconds dropped.
`PowerCurve`: `Of(power, durations)`, `Best(curves)` (per-duration max), `Headline` = 5 s / 1 min / 5 min / 20 min,
`Load(ridesDir, simulated)` reads every ride whose sidecar matches the mode (a simulated ride is never a real best, as ghosts).
Tests: FIT round trip of power/cadence/HR; gap fill; curve values; best across rides; loader skips the other mode and unreadable files.

## Task 3 — Core UI state (TDD)
`TabState` (named tabs, `Select` returns changed + event, `Next`/`Prev` wrap, unknown tab throws). `SensorStatus.Of(chosen, link, notFound)`
→ Search / Connecting / Connected / Retrying / NotFound, plus `Fresh(age)` for live readings. `WorkoutStats.Effort` 1–5 from TSS per hour
(5 for an open-ended ramp test). Tests for each.

## Task 4 — I5 ride report sheet
`RideSummary.cs` rebuilt as one centred sheet over the blurred last ride frame: title bar "Ride report", the ride line (+ completed /
new PB), a stat strip (avg W, km, time, kcal, TSS), segmented tabs General / Timeline / Power curve (TabState), one big orange
[Back to menu] under the sheet. General: NP, kJ, max W, avg HR, avg cadence; interval / standings / lap tables; uploads column (title,
rows, [Upload to Strava manually]); FIT path as a tooltip on [Open folder]. Timeline: zone-coloured power bars + cadence and HR lines
with a peak tag (`ui/RideCharts.cs`). Power curve: this ride vs all-time best on a log time axis with a drag cursor and a headline table;
the best loads off the main thread. Dev: `--menu-shot <png> --ride <s> --summary <General|Timeline|Power curve>` ends the ride and
shoots that tab (the sim power varies so the charts have shape).
Proof: e2e, e2e-workout, e2e-race, e2e-sync, e2e-bots summary assertions still pass (same texts and buttons); captures at 1280x720 and
1920x1080 next to R4/R10.

## Task 5 — I6 pairing page
`PairingView.cs`: one tile per sensor (Trainer: power + cadence; Heart rate: bpm), live readings at ~4 Hz from the connectors'
`Reading` events (stale after 3 s → "--"), device name, a status strip (Connected / Connecting / Retrying / Search) and the not-found
hint; tap a tile → the existing scan modal (`OpenPicker`, unchanged logic); the Simulated bike toggle; a big orange [Ride].
Dev: `--pairing`. Proof: `--e2e` opens it and scans from the trainer tile; capture next to R2.

## Task 6 — I7 home tab bar
Top bar: wordmark, tabs Home / Routes / Workouts / Race (TabState; the active one a white pill), a device chip (status dot → pairing
page) and a profile chip (FTP · weight → profile card with the old profile fields). The pickers open as pages under the bar; closing
or picking returns to Home. Home page: a hero card (route shape, name, numbers, mode chips, Ride with, workout chip, big Ride,
Change route, Export GPX) and Audio & world / Connections / Credits. Dev: `--tab <name>`, `--profile`; `--library`, `--routes`,
`--race` select their tab. Proof: e2e-race/e2e-bots press the Race tab path; captures next to R8.

## Task 7 — I8 workout detail
Detail pane: name, meta row (duration · effort n/5 · Stress · category), description, hero orange [Start ride] (select + ride now) and
[Select], graph with a dashed FTP line and labels (FTP left, top target right; `WorkoutGraph.YAt`), a Z1–Z6 disc strip with
percentages, then the interval list. Proof: capture next to R13; `--library ramp-test` and an endurance workout.

## Task 8 — verification
`dotnet build` 0 warnings, `dotnet test` green, `--e2e` (network and `--legacy-world`), the other e2e runs, perf gate run, captures of
every changed screen at both sizes in `.superpowers/sdd/track-ui-menus/evidence/` sheets, report.
