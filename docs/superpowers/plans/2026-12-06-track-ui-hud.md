# Track ui-hud: in-ride HUD aligned to the reference app's layout (I1-I4, I9, I10)

Base: main 2ff9e29, branch `track-ui-hud`. Spec: delivery plan §4 I1-I4, I9, I10 and the UI gap analysis §2.1-2.3, §2.10.
Layout, information and flows only: OpenBike keeps its navy panels, orange accent, Nunito and its own glyphs.

## Layout (1280x720 design canvas, scaled to the viewport height as today)

| Region | Place | Contents |
|---|---|---|
| Power card | top-left | One hero number (watts, 72 px), "W", bike/HR link dots; one row: cadence rpm, HR bpm. Hidden in a workout (the banner carries power). |
| Top banner | top-centre, 500 wide | Row 1 speed / distance / elevation gained / elapsed. Row 2 lap-progress bar with ghost dots. Row 3 route name, lap chip, lap time, distance to go. Row 4 chips: draft, gap to the ghost. Workout block below in workouts. |
| Minimap | top-right | The map, the grade chip on its corner. |
| Rider list | right edge, under the map | Two-line rows: name / gap, W/kg, km; my row solid accent, zebra rows, "+N more"; window centred on me. |
| Left column | under the power card | Results board (Race the bots), pace-group panel; in workouts the interval list takes the top-left. |
| Bottom | left to right | Menu pill (orange, large); rolling power graph (zone bars + HR line); elevation strip. In a workout the plan graph with actual power + HR overlaid replaces both graphs. |
| Action bar | bottom-centre | Auto-hiding: Graph / Riders toggles, plus the workout controls in a workout. Shows for the first seconds and on pointer activity. |
| Lap/PB banner | under the top banner | Lap time, delta vs PB, "New PB!"; race GO / finish lines as before. |

## Tasks

Each Core task is test-first (`tests/OpenBike.Core.Tests/Hud/*`). Game tasks are proven with `--hud-shot` captures and the e2e runs.

1. **ListWindow + RiderList.Fill(nearestBots)** (Core). `ListWindow.Around(count, focus, max, lead)` gives the visible slice
   (riders centred on me, intervals with 3 done rows above the current one). Tests: `ListWindowTests` (fits whole list; centred;
   clamps at both ends; lead; empty / focus out of range), `RiderListTests.Fill_TakesMoreNearestBots`.
2. **PowerHistory** (Core): fixed ring of 1 s buckets, time-weighted mean power, last HR, no filler across clock jumps (a workout
   skip), paused clock adds nothing. Tests: `PowerHistoryTests` (weighted mean, split across a second boundary, pause, jump, wrap order,
   HR, zero allocation).
3. **HudText** (Core): elapsed clock (m:ss, h:mm:ss), km, distance to go, signed gaps (moved from `Hud`, which keeps thin wrappers for
   its callers), the lap/PB banner lines, "Finish in", the stars tally, intensity footer. Tests: `HudTextTests`.
4. **RaceBoard + zone/target colouring** (Core): `RaceBoard.Fill` (rank, name, gap to the leader in m or the winner in s, me, leader),
   `PowerZones.OfWatts`, `TargetMatch.Of` (on / near / off target, as the workout box's tint). Tests: `RaceBoardTests`, `PowerZoneTests`.
5. **I1 reflow** (`Hud.cs`, new `HudBanner.cs`, `MiniMap` placement): power card, top banner, minimap + grade chip, Menu pill (the HUD
   builds it as `PauseButton`; `RideScene` only subscribes). Proof: free-ride `--hud-shot` 1280x720 and 1920x1080; `--e2e` presses
   `PauseButton`.
6. **I2 rider list** (`HudRiders.cs`): window of 11 rows centred on me, two-line rows (label order name, gap, W/kg, km keeps the
   `--e2e-bots` row check), "+N more". Proof: pace-group `--hud-shot`; `--e2e-bots`.
7. **I3 workout HUD** (`WorkoutPanel.cs` as the banner's workout block, `IntervalList.cs`): tag "ride at N W" + countdown, giant 3 s
   power, HR + cadence; up to 14 interval rows with done ticks, "Finish in", progress bar, footer intensity and stars. Proof: workout
   `--hud-shot`, `--input-check`, `--e2e-workout`.
8. **I4 power graph** (new `PowerGraph.cs`, `WorkoutTrace.cs`): last 3 min as zone bars + HR line; in a workout the actual power and HR
   drawn over the plan. Proof: free-ride and workout shots.
9. **I9 results board** (new `ResultsBoard.cs`) + harness `--race-bots <n>` (with `--race <laps>`). Proof: race `--hud-shot`; `--e2e-bots`.
10. **I10 action bar + lap/PB banner** (`Hud.cs`): auto-hide, toggles, workout buttons moved in; the lap banner under the top banner
    (label still starts "Lap N · " for `--e2e-race`). Proof: `--input-check`, `--e2e-race`, `--hud-lap` shot.
11. **Verify**: 0-warning build, full `dotnet test`, `--e2e` (network and `--legacy-world`), `--e2e-bots`, `--e2e-race`,
    `--e2e-workout`, `--junction-check`, perf gate run; side-by-side sheets against the reference screenshots under
    `.superpowers/sdd/track-ui-hud/evidence/`; report.

## Skipped (online-only or out of scope)
XP, kudos, chat, power-ups, achievements, flags, name tags, followed rider, gear, avg W / kJ row, camera view button (camera track).
