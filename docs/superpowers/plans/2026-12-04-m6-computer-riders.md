# M6 "Computer riders with drafting" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ride with computer riders on any route.

There are three ways to ride with them:
- **Pace groups:** join a group riding a fixed W/kg.
- **Company:** small groups of bots out on the road around you during free rides and workouts.
- **Race the bots:** a mass-start race against a field matched to your FTP.

Drafting is real. It saves watts or adds speed in the game, and in SIM mode the trainer feels it too.

**Architecture:** All rider logic lives in **Core**, is pure C#, and is deterministic for a given seed. Five pieces:
- `DraftModel` gives each rider's drag saving from the riders ahead.
- `BotRider` is one bot: its physics, W′ balance, pace noise and a move state machine.
- `BotPack` holds all bots, their lanes and their spacing.
- `BotDirector` runs the modes: pace group, company, race.
- `RideSession` steps the bots with the human each tick and feeds the human's draft into the physics and the trainer.

The **game** side has three pieces:
- `BotRiders` draws the pack: full rigs near the camera, instanced crank poses further away.
- `Hud` gains bot rows, a draft bar and a pace-group panel.
- `Main` gains the group picker, a Company toggle and "Race the bots".

**Tech Stack:**
- Godot 4.7.2 .NET, Mobile renderer.
- C# .NET 10.
- xUnit.

**Owner decisions requested at plan review** (defaults shown, marked in the plan as rulings until answered): (1) draft feel on the trainer in SIM: **on at 100%** (realistic) vs off (the reference app's convention); (2) bots during workouts: **allowed** (company and pace groups; ERG unaffected) vs not; (3) "Race the bots" with attacks and sprints **in M6** vs deferred.

**Owner decisions (2026-12-04, all as proposed).**
1. Draft feel on the trainer in SIM: **on at 100%** (realistic), or off (the reference app's convention).
2. Bots during workouts: **allowed** (company and pace groups; ERG unaffected), or not.
3. "Race the bots" with attacks and sprints: **in M6**, or deferred.

**Spec:** `docs/superpowers/specs/2026-12-02-openbike-design.md`:
- §6.2: "Drafting arrives with computer riders (Blocken-style ~25–27% saving behind one rider)".
- §6.6: the rider list ("later the computer riders").
- §7: milestone 6.

**Research:** outside the repo, in `D:/Repositories/openbike-research/reports/Computer riders and drafting.md` and its notes, including `openradlr_deep_dive.md`.

**Licence note:** OpenBike's licence is undecided (owner, 2026-12-04). OpenRadlr (AGPL-3.0) is followed closely **as a design**: its cast, moves, W′ pacing, spawning, spacing, lanes and rendering split. All code here is written fresh in C#. Do not translate or copy its source.

## Global Constraints

- **Hard rule:** the reference app's trademark must never appear in any project file, comment, string, file name or commit, and neither must its product names for bots. `RepoHygieneTests` enforces this.
- **Rider space.**
  - Every rider, human or bot, rides only on the rider's half of the road.
  - Rider lanes are offsets left of the centreline: **+1.5 m (main line, the human's default), +0.75 m and 0.0 m**.
  - Rider bodies (half-width 0.3 m) never overlap parked-car bodies (inner edge +2.1 m) or oncoming car bodies (−1.6 m).
  - Nothing ever blocks the human. Bots never stop the human: there are no collisions and no speed caps on the human. If boxed in, the human passes through.
  - Ghosts are unchanged (+0.4 / −0.4 m). They neither give nor take draft.
- **Draft model** (research-based; tunable constants in one place):
  - **Saving behind a single rider:** `s1(d) = 0.33 · exp(−d / 10 m)` for gap `d` (wheel to wheel) between 0.3 m and 20 m, and 0 beyond 20 m.
  - **Lateral offset:** multiply by `exp(−(Δy/0.5 m)² / 2)`. That is a gameplay width; the physics width is narrower.
  - **Groups:** with `n` riders ahead in line within 20 m, the saving is `s(n) = 0.46 − (0.46 − s1)·0.6^(n−1)`, capped at 0.46.
  - **Where it applies:** as `CdA·(1 − s)` inside the existing Martin model, and nowhere else. No speed or gradient fudge.
- **Trainer feel.**
  - **SIM mode:** the grade sent to the trainer is `grade·difficulty − draftFeel · s·½ρ·CdA·v²/(m·g)·100`. That is roughly −0.5% at 30 km/h and −0.9% at 40 km/h with s = 0.3. It is clamped and rate-limited exactly like today's grade.
  - **`DraftFeelPct` setting:** default 100%, range 0–100%.
  - **ERG mode:** trainer resistance is unchanged. Draft only raises the virtual speed.
- **Bots follow the chosen route.**
  - They use the same `RoutePlan` as the human and never take a junction off the route.
  - When the human goes off route, bots carry on along the route. They stay visible if near, but give no draft unless the human is on the same edge, travelling the same direction.
  - When the human rejoins, spawning resumes.
  - Turns are locked in "Race the bots", the same as ghost races.
- **Bots never appear or vanish in view.**
  - Spawns happen at least 350 m from the human **and** beyond the draw distance, or behind the camera.
  - Despawns happen only beyond the draw distance. This fixes a flaw seen in OpenRadlr.
- **Recording.**
  - The FIT, partial and sidecar formats are unchanged, except the sidecar gains `bots: "off"|"group"|"company"|"race"`. Old sidecars read as "off".
  - Ghosts and PBs come from rides as today, whatever the bot mode. The flag is stored so a later version can filter on it.
- **Fairness.**
  - Ghost races run without bots.
  - "Race the bots" is its own mode.
  - Workouts allow the company and pace-group modes. In ERG, draft only adds speed.
- **Performance budget:** at most 24 bots alive. High holds a median of at least 60 fps on the full regents-hyde-park lap.
  - Full rigs near the camera: High 6, Medium 4, Low 2. The rider avatar is about 34 meshes, so full rigs are expensive.
  - All other visible bots are instanced.
  - No per-frame allocation in the bot tick (allocation test).
- **Determinism.** A seed fixes the cast and every random choice. Core tests run headless and fast: a 60-minute simulated ride must finish in under 5 s in Debug (about 1.5 s measured).
  - Note (final review): the guard `Sim60Min_Under5s` was loosened from the first draft's 2 s so a loaded test machine doesn't fail it; the measured time is 1.2–1.5 s.
- **Unchanged.** M1–M5 behaviour with bots Off is byte-identical, pinned by the existing legacy session pin and the e2e runs. Only `Platform.cs` touches Windows types. TreatWarningsAsErrors applies. UI targets are at least 44 px.

## Review Focus

1. **Draft never makes the trainer jump.**
   - SIM grade changes from draft are smoothed, with a time constant of at least 1 s, and rate-limited like grade.
   - Entering or leaving a wheel never steps the resistance by more than 0.5% grade per second.
   - Test: Task 1 `DraftFeel_IsSmoothAndLimited`.
2. **Bots on climbs and descents behave believably.**
   - Weaker bots crack (W′ runs out) and drop back on long climbs.
   - Pace groups hold together using the dynamic pacing table: about +3%, +6% and +10% power at 1%, 2% and 6% climbs; −6%, −12% and −20% at −1%, −2% and −3%.
   - Nobody exceeds their move's power cap.
   - Tests: Task 2 `Climber_Outlasts_Sprinter_OnLongClimb`, `WBal_RecoversBelowCp`. Task 3 `PaceGroup_StaysTogether_OnHyde Park`.
3. **The human is never trapped or pushed.**
   - Bots slower than the human in the human's lane move aside, or the human auto-steers out.
   - The human's speed is never capped.
   - Test: Task 2 `Human_NeverCapped_PassesThrough_WhenBoxed`.
4. **Off route, U-turns and junctions.**
   - Bots stay on the route.
   - A U-turn or an off-route choice removes the draft at once and never strands bots in view.
   - Rejoining resumes the company.
   - Test: Task 3 `OffRoute_NoDraft_BotsStayOnRoute`.
5. **Long rides stay fresh.**
   - Over a 90-minute company ride the human is alone (no bot within 200 m) less than 10% of the time.
   - Bots don't stack on one spot, and the cast varies.
   - Test: Task 3 `Company_TimeAlone_Under10Pct` (seeded simulation).

---

### Task 1: Draft model, physics hook and trainer feel (Core)

**Files:**
- Create:
  - `src/OpenBike.Core/Riders/DraftModel.cs`
  - `src/OpenBike.Core/Riders/RiderState.cs`
- Modify:
  - `src/OpenBike.Core/Physics/RiderPhysics.cs`: add `Step(power, grade, dt, cdaFactor = 1)`.
  - `src/OpenBike.Core/Physics/TrainerController.cs`: add a draft-feel grade offset.
  - `src/OpenBike.Core/Session/AppSettings.cs`: add `DraftFeelPct = 100` and `BotMode = "Off"`.
- Test: `tests/OpenBike.Core.Tests/Riders/DraftModelTests.cs`

**Interfaces:**
```csharp
public readonly record struct RiderState(int Id, double ProgressM, double LateralM, double SpeedMps, int Dir); // Dir: +1 along the route, -1 against (U-turn/off-route), 0 = not on the route
public static class DraftModel {
  public static double Saving(double gapM, double lateralM);                         // s1 with lateral factor
  public static double Saving(ReadOnlySpan<RiderState> ahead, in RiderState me, double loopLengthM); // group formula; wraps the loop
  public static double FeltGradePct(double saving, double speedMps, double massKg, PhysicsConstants c); // the SIM grade reduction (positive number)
}
```
`RideSession` takes an optional draft provider (`Func<double>`, the human's current saving) and passes `1 - saving` to physics. With no provider, behaviour is byte-identical to today.

- [ ] **Step 1: Write the failing tests.**
  - `Saving_OneRider_MatchesCurve`: 0.33 at 0 m, about 0.12 at 10 m, 0 at 20 m. Lateral 0.5 m gives ×0.61.
  - `Saving_Group_CapsAt46`.
  - `Saving_WrapsLoop`: a rider just past the lap line still counts.
  - `Physics_CdaFactor_RaisesSpeed`: 250 W flat, 30% saving gives +4 to +5 km/h at steady state.
  - `DraftFeel_IsSmoothAndLimited`.
  - `NoDraft_ByteIdentical`: the legacy session pin is unchanged.
  - `Settings_OldFilesLoad`.

  Run them red, implement, then run them green.
- [ ] **Step 2: Commit.**
  ```bash
  git commit -m "feat(core): draft model, drag-area hook and SIM draft feel"
  ```

---

### Task 2: Bot rider, pacing, moves, lanes and spacing (Core)

**Files:**
- Create:
  - `src/OpenBike.Core/Riders/BotRider.cs`
  - `src/OpenBike.Core/Riders/BotCast.cs`
  - `src/OpenBike.Core/Riders/BotPack.cs`
  - `src/OpenBike.Core/Riders/WPrimeBalance.cs`
- Test: `tests/OpenBike.Core.Tests/Riders/BotTests.cs`

**Cast** (after OpenRadlr's design, re-implemented):

| Type | Share | Weight | W′ | Flat pace (× FTP) | Climb add |
|---|---|---|---|---|---|
| rouleur | 30% | 68–82 kg | 15 kJ | 0.72 | +0.10 |
| climber | 20% | 52–64 kg | 14 kJ | 0.66 | +0.22 |
| sprinter | 20% | 72–88 kg | 22 kJ | 0.68 | +0.06 |
| attacker | 15% | 60–74 kg | 18 kJ | 0.70 | +0.12 |
| tourer | 15% | 60–95 kg | 10 kJ | 0.58 | +0.06 |

- **Names:** original, generated as first name + surname from built-in lists. The type comes from a hash of the name.
- **FTP:** set from the mode, as a W/kg level or relative to the human's FTP.
- **Jersey:** one of 8 colours.

**Pacing per tick:**
- Target power comes from the move.
- Grade response is smooth: power × the dynamic pacing table interpolated over grade (this fixes OpenRadlr's step at ±2%), plus the type's climb add on climbs above 2%.
- Noise is an Ornstein–Uhlenbeck process with τ = 8 s and σ = 3–10% by type.
- Power is capped so that W′ never drops below 0. Above CP, W′ depletes as (P − CP)·dt. Below CP it recovers by Skiba 2012: `τ = 546·e^(−0.01·(CP−P)) + 316 s`. CP = FTP.

**Moves** (a state machine; tactical moves only within 80 m of the human):

| Move | Trigger | Power | Duration |
|---|---|---|---|
| ride | default | pace | — |
| pull | a wheel sat within 4 m behind for 10 s, with 15 m clear ahead | ≥ 0.85 FTP | 30–60 s, then swing off one lane at 0.60 FTP for 20 s |
| attack | W′ > 60% | 1.5 FTP | — |
| answer | human passes within 8 m, ≥ 0.8 m/s faster | 1.25 FTP | 25 s, or until within 5 m |
| sprint | within 300 m of a race finish | 1.9 FTP (sprinter) / 1.5 FTP | — |
| recover | after an effort | 0.55 FTP | until W′ > 70% or 30–60 s |

**Spacing (bots only):**
- Speed cap = leader speed + (gap − 2 m)/0.5 s, with braking at most 2 m/s².
- Pull out to pass when the clear-air surplus, averaged over 5 s, exceeds ~8 W.
- Lane change at 1 lane per second, with a 5 s cooldown.
- Lanes are as in Global Constraints. On car-free edges the lane set is the same.

**Human:**
- Auto-steers one lane out when a slower rider is within 6 m ahead in the same lane.
- Drifts back to the main line when clear.
- Is never capped.

**Interfaces:**
```csharp
public sealed class BotPack {
  public BotPack(RoutePlan route, double loopLengthM, int seed);
  public BotRider Add(BotSpec spec, double progressM, int lane);
  public void Remove(int id);
  public void Step(double dtS, in RiderState human, Func<double, double> gradeAt); // allocation-free
  public ReadOnlySpan<RiderState> States { get; }              // bots + human, sorted by progress (for DraftModel)
  public IReadOnlyList<BotView> Views { get; }                 // for the game: id, name, jersey, progress, lateral, speed, cadence, W/kg, move
  public double HumanSaving { get; }
  public double HumanLateralM { get; }
}
public sealed record BotView(int Id, string Name, int Jersey, double ProgressM, double LateralM, double SpeedMps, double CadenceRpm, double WattsPerKg, string Move);
```

- [ ] **Step 1: Write the failing tests.**
  - `WBal_DepletesAboveCp_RecoversBelowCp`, checked against the formula.
  - `Bot_NeverExceedsMoveCap`, and W′ never < 0.
  - `Climber_Outlasts_Sprinter_OnLongClimb`: a 2 km climb at 6%.
  - `Pack_NoOverlap_LanesValid`: bodies never overlap; lanes are only {1.5, 0.75, 0.0}.
  - `Human_NeverCapped_PassesThrough_WhenBoxed`.
  - `PullAndSwingOff_RotatesTheLine`.
  - `Bots_DraftEachOther`.
  - `Pack_Step_AllocatesNothing`: a warm-up ride first, then assert 0 bytes, using thread-local bytes.
  - `Deterministic_ForSeed`.
  - `Sim60Min_Under5s` (see Determinism in Global Constraints).

  Run them red, implement, then run them green.
- [ ] **Step 2: Commit.**
  ```bash
  git commit -m "feat(core): computer riders - cast, W-prime pacing, moves, lanes and spacing"
  ```

---

### Task 3: Bot director — pace groups, company, race the bots (Core + session)

**Files:**
- Create:
  - `src/OpenBike.Core/Riders/BotDirector.cs`
  - `src/OpenBike.Core/Riders/PaceGroup.cs`
  - `src/OpenBike.Core/Riders/BotRace.cs`
- Modify:
  - `RideSession`: an optional `BotDirector`; its snapshot gains `Bots` (`BotView` list), `DraftSaving` and `PaceGroup` (`PaceGroupState?`).
  - `RideSidecar`: the `bots` flag.
- Test: `tests/OpenBike.Core.Tests/Riders/BotDirectorTests.cs`

**Pace group** (the reference app's convention, with our own names):
- **Levels:** 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0 W/kg. Each group is a pacer plus 5 riders of the same level. All weigh 75 kg, so target watts = level × 75.
- **Pacing:** the pacer rides level × 75 W through the dynamic pacing table and ignores draft, so its label stays honest. The five followers hold the wheel. Nobody attacks.
- **Joining:** the human starts 10 m behind the group's last rider.
- **Range:** "in range" means within 50 m along the route of any group rider. The panel shows one of three states:
  - **"With the group"**, with a range bar;
  - **"Catch up"**, when more than 50 m behind;
  - **"Let them catch up"**, when more than 15 m ahead of the leader.
- **Time with the group:** counted in the panel. There's no currency.
- **Losing the group:** after 60 s out of range, the group waits by riding at 0.9× until the human is back in range. It never teleports.

**Company:**
- Keep 6 bots, in groups of 2–5 (20% singles), within 1,500 m ahead or 400 m behind.
- 70% are ahead at 0.85–0.95× the human's FTP-based level; 30% are behind at 1.05–1.15×.
- Spawn and despawn follow the rules in Global Constraints. Use the full move set.

**Race the bots:**
- **Setup:** pick a field size of 5, 7 or 9, and laps as in ghost races. The field's FTPs are spread over 0.85–1.15× the human's FTP, with mixed types.
- **Start:** a mass start at the start line, with the gantry board showing READY then GO.
- **During the race:** turns are locked, and full tactics are on (attack, answer, sprint).
- **Finish:** finishing order goes to the existing race results panel and summary, which gain bot rows. The sidecar gets `bots: "race"`.

**Routes:** all bots use the session's `RoutePlan` progress. The off-route and U-turn rules are in Global Constraints.

- [ ] **Step 1: Write the failing tests.**
  - `PaceGroup_HoldsLevel_Flat` (±3%).
  - `PaceGroup_StaysTogether_OnHydePark` (all 6 within 30 m for 95% of a lap).
  - `PaceGroup_Range_States`.
  - `PaceGroup_Waits_NeverTeleports`.
  - `Company_TimeAlone_Under10Pct` (a seeded 90-minute run).
  - `Spawn_NeverInView`, `Despawn_NeverInView`.
  - `OffRoute_NoDraft_BotsStayOnRoute`.
  - `Race_OrderSane_StrongerUsuallyWins` (a seeded batch).
  - `Race_TurnsLocked`.
  - `BotsOff_SessionByteIdentical`.

  Run them red, implement, then run them green.
- [ ] **Step 2: Commit.**
  ```bash
  git commit -m "feat(core): bot director - pace groups, company and race the bots"
  ```

---

### Task 4: Pack rendering (game) — runs in parallel with Tasks 1–3, against the `BotView` interface

**Files:**
- Create:
  - `game/scripts/world/BotRiders.cs`
  - `game/scripts/world/RiderPoses.cs`, for baking 8 crank poses
- Modify:
  - `GhostRider.cs`: extract the shared rider rig builder with per-instance jersey colour and pedal phase.
- Dev harness: `--bots-shot <n>` fakes `BotView`s (a test pack on the route) so this task doesn't wait for Core.

**Rendering:**
- **Full rigs:** the nearest N bots get full rigs (High 6, Medium 4, Low 2). Each pedals at its cadence with its own phase, using the same rider model and animation as the human with jersey colours.
- **Instanced bots:** the others are MultiMesh-instanced in 8 baked crank poses (every 45°), chosen by cadence phase. Check the poses advance in the **pedalling direction** (OpenRadlr's far riders appear to pedal backwards). Each instance gets a colour.
- **Swapping between the two:** use hysteresis (10 m), so riders don't flicker.
- **Movement:** lateral moves are smoothed with weight `1 − e^(−k·dt)`, with a slight yaw into lane changes.
- **Name tags:** a 2D overlay for the 5 nearest, hidden when behind the camera.
- **Shadows:** a blob shadow under each instanced rider.

- [ ] **Step 1:** Implement.
  - Screenshots: `m6-pack-near.png` (a group close up), `m6-pack-far.png` (a line on a straight), `m6-pack-climb.png`.
  - `--perf` with 24 fake bots on regents-hyde-park, High: median ≥ 60, 0 frames > 50 ms.
- [ ] **Step 2: Commit.**
  ```bash
  git commit -m "feat(game): computer rider pack rendering - near rigs, instanced far riders, name tags"
  ```

---

### Task 5: HUD, menus, audio and wiring (game)

**Files:**
- Modify: `Hud.cs` and the hud pieces, `Main.cs`, `RideScene.cs` (hooks only), `BikeAudio`/`AmbientField` (wind in draft).
- Create: `game/scripts/hud/PaceGroupPanel.cs`, `game/scripts/hud/DraftBar.cs`, `game/scripts/BotPicker.cs`.

**Rider list:**
- Show the nearest 6 bots plus ghosts and the human.
- Columns: name, gap (seconds when behind or ahead along the route), W/kg.
- Each bot gets a jersey-colour dot.
- Pace-group riders are marked with the group colour.

**Draft bar:** a small bar under the power figure that fills with the saving, with "DRAFT n%". It is hidden at 0.

**Pace group panel:** top left, under the ghost gap. It shows:
- the group name and level;
- the range bar and state text;
- the time spent with the group.

**Menus:**
- **Start screen:** a "Ride with" choice of None, a pace group (pick a level), or Company.
- **Race picker:** gains "Race the bots", with field size and laps.
- **Settings:** the Audio & world card gains "Draft feel on trainer" (0–100%).

**Audio:** the wind loop volume falls with the saving, by up to −8 dB at 40%. Pace-group riders chatter on the existing chatter loop at low volume.

**Behaviour:**
- **Ghost races:** bots are off.
- **Workouts:** company and pace groups are allowed.

**E2E:** a new `--e2e-bots` flow, run in both network and legacy modes:
- join the 2.5 W/kg group;
- ride 2 minutes in range;
- drop back and check "Catch up";
- race the bots for 1 lap;
- check the results panel and the sidecar `bots` flag.

All earlier e2e runs must still print OK in both modes.

- [ ] **Step 1:** Implement.
  - Screenshots: `m6-hud-group.png`, `m6-hud-draft.png`, `m6-picker.png`, `m6-race-results.png`.
  - The e2e runs above. If the display is asleep, use `--disable-vsync --max-fps 60 --audio-driver Dummy` and note it.
- [ ] **Step 2: Commit.**
  ```bash
  git commit -m "feat(game): ride with computer riders - pace groups, company, race the bots, draft HUD"
  ```

---

### Task 6: Release

- [ ] Run the final whole-branch review and its fix wave.
- [ ] Build MSI 0.6.0. `build.ps1` checks the data, which is copied into the build checkout.
- [ ] Install it and run a perf check on the installed build with no other jobs running.
- [ ] Merge to main, tag `v0.6.0-m6` and push, under the standing authorization.
- [ ] This is the last build step. Then comes the owner's single final test (the unverified list in memory), followed by the post-build backlog.

## Execution waves

- **Wave 1 (parallel):**
  - Task 1 in worktree `openbike-m6` (branch `m6-bots`).
  - Task 4 in its own worktree. It uses fake `BotView`s, so it has no Core dependency.
- **Wave 2:** Task 2, after Task 1.
- **Wave 3:** Task 3, after Task 2.
- **Wave 4:** Task 5, after Tasks 3 and 4 are merged.
- **Wave 5:** Task 6.
