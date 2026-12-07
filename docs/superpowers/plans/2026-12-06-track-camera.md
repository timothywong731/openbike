# Track camera: first-person view, smooth turns, group ahead (H1, H2, H3)

Branch `track-camera`, worktree `../openbike-camera`, base `main` 2ff9e29. Spec: delivery plan §4H (H1–H3), quality bar from §3.
Evidence goes to `.superpowers/sdd/track-camera/evidence/` (outside git).

Turns found on the real routes (a 10 m heading change over 50 degrees), used for the strips and the real-data test:
- Buckingham Palace into The Mall: `hyde-park-corner-charing-cross` m 953 (-77 degrees), and back at m 3079 (+80).
- Regent's Park gate (Clarence Gate, Outer Circle to Baker Street): `regents-hyde-park` m 4442 (-107).
- Hairpins and U-turns: Charing Cross m 2016 (-174), Wellington Arch m 0 / 4036 (180).

## Task 1. Strip capture (dev) and the "before" evidence
`--cam-strip <dir> --strip-from <m> --strip-to <m> [--strip-every <s>]`: rides at the given `--time-scale` up to `from`, then at real
time saves a frame every `strip-every` (0.25 s) seconds until `to`, prints the camera's yaw-rate and position-jump stats, and quits.
Lives in a new partial `RideSceneCamera.cs`; RideScene.cs only calls `CameraFrame(delta)` where it called `_cam.Follow(delta)`.
- Proof: the run writes the frames and prints `[cam-strip] max yaw rate … deg/s, max yaw accel …`; before-strips captured at the Palace
  turn and Clarence Gate on the unchanged camera.

## Task 2. Core: critically damped yaw with look-ahead (H2)
`src/OpenBike.Core/Camera/YawSpring.cs`: a yaw that follows a target heading as a critically damped spring (exact solution per
sub-step, the target interpolated across the frame), wraps at ±π, with a bounded yaw rate. `LookAhead.Bearing(from, ahead, fallback)`:
the chord bearing to the point `AheadM(speed)` ahead along the rider's way, holding the last bearing when the chord is too short (a
U-turn in place). `NetworkCursor.Ahead(m)`: that point, without moving the cursor or allocating a list.
Tests (`tests/OpenBike.Core.Tests/Camera/YawSpringTests.cs`, `World/NetworkCursorTests.cs`):
- `NinetyDegreeTurn_NoOvershoot_Monotone`, `HundredEightyDegreeTurn_ReachesNewHeading_WithinBoundedRate`
- `YawRate_NeverExceedsTheBound` (90 and 180 degrees, every frame), `FrameRateIndependent` (20, 30, 60, 144 fps and jittered dt,
  within 0.3 degrees at matching times), `WrapsTheShortWay`, `FirstStep_SnapsToTarget`, `SteadyArc_MatchesTheRoadHeading`
- `Ahead_IsTheCursorsWay_AndDoesNotMoveIt`
- Real data (`[LondonData]`): `EveryRoute_CameraYawRateBounded_NoOvershoot_AtSharpTurns`.

## Task 3. Game: smooth chase camera and rider heading (H2)
`ChaseCamera` orbits the rider at the spring's yaw (no position lerp sideways: the yaw is smooth, so the position is), height eased.
The rider's displayed heading (and so its lateral offset) follows its own faster spring toward a short look-ahead, so the avatar no
longer snaps 90 degrees (and 2 m sideways) on a polyline vertex.
- Proof: after-strips at both turns; the stats line shows the max yaw rate within the bound; `--e2e` and `--legacy-world --e2e` pass.

## Task 4. Group ahead (H3)
Core `GroupAhead.InLine(wasInLine, riderM, riderLateralM, bots)`: a rider 0–15 m ahead within 0.6 m of the rider's line (leaves at
18 m / 0.8 m: hysteresis). The camera eases up to 2.6 m and back to 5 m (and looks a little further ahead) while it holds.
Dev `--bots-line <n>`: n fake riders in single file 4 m apart straight ahead.
Tests (`Camera/GroupAheadTests.cs`): `RiderInLineWithin15m_IsInLine`, `BehindOrBeside_IsNot`, `Hysteresis_HoldsTo18m`.
- Proof: group-ahead shot before/after.

## Task 5. Setting and toggle key
`AppSettings.CameraView` ("Chase" | "FirstPerson", default Chase; unknown = Chase), `App.SetCameraView`, a "Camera" row in the
Audio & world card (applies at once, mid-ride too: the touch path), key C toggles it in a ride.
Tests (`Session/AppSettingsTests.cs`): `CameraView_DefaultsToChase_AndRoundTrips`, `CameraViews_Parse_UnknownIsChase`.

## Task 6. Handlebar model (Blender 5.3 headless)
`tools/assets/handlebars.py` builds `game/assets/models/rider/handlebars.glb`: a faceted drop bar with black ridged bar tape, stem
and cap, brake hoods, black fingerless gloves on the hoods, skin wrists, forearms in a `Jersey` material (recoloured at run time)
with a white cuff band. Flat shaded, a few thousand triangles. blender-asset-qa gate (non-manifold, normals, scale, floating parts)
and a review sheet render to the evidence folder.
- Proof: the script prints the QA report clean; the review sheet.

## Task 7. Core ride motion + first-person camera (H1)
Core `RideMotion`: `Bob(crank, cadence, power)`, `Rock(crank, power)`, `Lean(speed, yawRate)`.
Tests (`Camera/RideMotionTests.cs`): `NoPedalling_NoBobOrRock`, `Bob_TwiceAPedalRevolution_GrowsWithPower_Bounded`,
`Rock_FollowsTheCrank_Bounded`, `Lean_IntoTheTurn_Bounded_ZeroOnStraight`.
Game: first person puts the eye 1.5 m over the road at the rider, a wider FOV, the handlebars as a view model under the camera
(rocking and leaning with the bike), the rider's own body shadow-only.
- Proof: first-person shots at Wellington Arch and Constitution Hill beside the concepts; e2e passes with the setting on.

## Task 8. Verify and report
`dotnet build` 0 warnings, full `dotnet test`, `--e2e` (network and `--legacy-world`), the menu card at 1280x720 and 1920x1080,
perf gate (chase and first person), evidence sheets, `report.md`.
