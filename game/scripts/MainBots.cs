using System.Text.Json;
using System.Text.RegularExpressions;
using Godot;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike;

public partial class Main {
  // --e2e-bots <evidence-dir> --settings-path <scratch> --rides-dir <empty, under temp> --workouts-dir <scratch> [--time-scale 6]:
  // 1. Ride with → Pace group 2.5 W/kg on the start screen (saved). The group waits 10 m up the road; the sim's power holds the rider about
  //    5 m behind its last rider for 2 minutes in range (With the group, its riders in the rider list, drafting); then the rider stops
  //    pedalling and the panel says "Catch up". The saved ride's sidecar says "group".
  // 2. Ride with → None; Race → Race the bots, 5 riders, 1 lap: READY on the gantry board until the first pedal stroke, then GO; the
  //    results panel lists the field with places, filling in as they cross the line; [End ride]: the summary's standings; sidecar "race".
  // 3. Ride with → the pace group again, but a ghost race: no computer riders (ghost races are ridden alone); sidecar "off".
  // 4. Ride with → Company, a free ride: bots out on the road from the start (one group within 250 m), about a minute; sidecar "company".
  async Task E2EBots(string dir, string[] args) {
    dir = System.IO.Path.GetFullPath(dir);
    static void Log(string s) => GD.Print("[e2e-bots] " + s);
    void Fail(string why) { Log("FAIL " + why); App.QuitQuietly(GetTree(), 1); }
    void ShotB(string name) { Shot(dir, name); Log("screenshot " + name); }
    if (App.Arg(args, "--settings-path") is null || App.Arg(args, "--workouts-dir") is null || App.DevRidesDirError(args, "--e2e-bots") is not null) {
      Fail("pass scratch --settings-path and --workouts-dir and a --rides-dir under the temp folder: it saves settings and rides"); return;
    }
    if (System.IO.Directory.Exists(App.I.RidesDir) && System.IO.Directory.GetFiles(App.I.RidesDir, "*.fit").Length > 0) { Fail("pass an empty --rides-dir"); return; }
    Log($"start; settings={App.I.SettingsPath} rides={App.I.RidesDir}");
    await Wait(1.5);
    _simToggle.ButtonPressed = true; await Wait(0.3);
    var sim = (SimulatedBike)App.I.RideDevices().Bike;
    RideSnapshot? S() => _ride?.Snapshot;
    string Shown() => _ride is null ? "" : string.Join(" | ", _ride.FindChildren("*", "Label", true, false).OfType<Label>()
      .Where(l => l.IsVisibleInTree() && l.Text != "" && (l.GetParent() is not Control c || c.Modulate.A > 0)).Select(l => l.Text)); // the draft bar hides by alpha
    string? Sidecar() { var p = System.IO.Path.Combine(App.I.RidesDir, _summary!.RideId + ".json");
      return System.IO.File.Exists(p) ? JsonDocument.Parse(System.IO.File.ReadAllText(p)).RootElement.GetProperty("bots").GetString() : null; }
    bool Prompt() => _ride!.FindChildren("*", "", true, false).OfType<JunctionPrompt>().Any(j => j.Visible); // a junction's prompt hides the road ahead
    void RideWith(int item) { _rideWith.Select(item); _rideWith.EmitSignal(OptionButton.SignalName.ItemSelected, item); }

    // 1. the 2.5 W/kg pace group
    RideWith(1 + Array.IndexOf(PaceGroup.Levels, 2.5));
    var saved = SettingsStore.Load(App.I.SettingsPath);
    Log($"Ride with [{_rideWith.Text}]: settings.json BotMode {saved.BotMode}, GroupLevelWkg {saved.GroupLevelWkg}, DraftFeelPct {saved.DraftFeelPct}");
    if (saved is not { BotMode: "Group", GroupLevelWkg: 2.5 }) { Fail("Ride with not saved"); return; }
    sim.Watts = 0;
    StartRide();
    if (!await Until(() => S()?.PaceGroup is not null, 15, sim)) { Fail("no pace group in the ride"); return; }
    await Until(() => false, 1, sim);
    BotView Last() { var b = S()!.Bots!; var l = b[0]; for (var i = 1; i < b.Count; i++) if (b[i].ProgressM < l.ProgressM) l = b[i]; return l; }
    var g0 = S()!.PaceGroup!.Value;
    Log($"waiting at the line: {g0.Name}'s group, {g0.LevelWkg} W/kg, {S()!.Bots!.Count} riders, last rider {Last().ProgressM - S()!.RouteProgressM:0.0} m up the road;"
      + $" {g0.Range}, bar {g0.RangeFraction:0.00}, with the group {g0.TimeWithGroupS:0} s, speed {S()!.SpeedKmh:0}; time scale {Engine.TimeScale}");
    if (S()!.Bots!.Count != PaceGroup.Riders || g0 is not { LevelWkg: 2.5, Range: GroupRange.WithTheGroup, TimeWithGroupS: 0 } || S()!.SpeedKmh != 0) { Fail("the group must wait at the line"); return; }
    // About 5 m behind the last rider's progress (3 m wheel to wheel): power from the gap and the speed difference.
    int Pace() { var s = S()!; var l = Last(); return Math.Clamp((int)(150 + 30 * (l.ProgressM - s.RouteProgressM - 5) + 150 * (l.SpeedMps - s.SpeedKmh / 3.6)), 0, 600); }
    double draftMax = 0, draftSum = 0, outS = 0; int n = 0; var drafted = false;
    var ok = await Until(() => {
      sim.Watts = Pace();
      var s = S()!; var g = s.PaceGroup!.Value;
      draftMax = Math.Max(draftMax, s.DraftSaving); draftSum += s.DraftSaving; n++;
      if (g.Range != GroupRange.WithTheGroup) outS += GetProcessDeltaTime();
      if (!drafted && g.TimeWithGroupS > 30 && s.DraftSaving > 0.2 && !Prompt()) { drafted = true; Log($"drafting: {Shown()}"); ShotB("m6-hud-draft.png"); }
      return g.TimeWithGroupS >= 120;
    }, 900, sim);
    var s1 = S()!; var g1 = s1.PaceGroup!.Value;
    Log($"2 minutes: with the group {g1.TimeWithGroupS:0.0} s of {s1.Elapsed.TotalSeconds:0} s ridden, {g1.Range}, bar {g1.RangeFraction:0.00}, {s1.SpeedKmh:0.0} km/h at {s1.PowerW} W;"
      + $" draft mean {draftSum / Math.Max(1, n):0.00}, max {draftMax:0.00}; out of range for {outS:0.0} s of game time");
    if (!ok || g1.Range != GroupRange.WithTheGroup || draftMax < 0.2 || !drafted) { Fail("not 2 minutes with the group, drafting"); return; }
    var hud = Shown();
    Log("HUD: " + hud);
    var names = s1.Bots!.Select(b => RiderList.ShortName(b.Name)).ToList();
    if (!hud.Contains("PACE GROUP · 2.5 W/KG") || !hud.Contains("With the group") || !hud.Contains("DRAFT ") || names.Any(x => !hud.Contains(x))) {
      Fail("the HUD lacks the group panel, the draft bar or a group rider's row"); return;
    }
    // The pacer's row: its short name, the gap the HUD's rider list works out from this snapshot, and its W/kg near the level.
    var rows = new List<RiderRow>(); RiderList.Fill(rows, s1.RouteProgressM, s1.Ghosts ?? [], s1.Bots, App.I.Route().LengthM);
    var pacer = rows.First(r => r.Kind == RiderKind.Bot && s1.Bots![r.Index].Name == g1.Name);
    var rowText = Regex.Match(hud, Regex.Escape($"{RiderList.ShortName(g1.Name)} | {Hud.Signed(pacer.GapS!.Value)} | ") + @"(\d+\.\d) w/kg");
    Log($"pacer's row: [{rowText.Value}] (gap {pacer.GapS:0.00} s, {pacer.AheadM:0.0} m ahead)");
    if (!rowText.Success || Math.Abs(double.Parse(rowText.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture) - 2.5) > 0.4) {
      Fail("the pacer's row lacks its gap or a W/kg near its level"); return;
    }
    ShotB("m6-hud-group.png");
    sim.Watts = 0; // drop back
    if (!await Until(() => S()!.PaceGroup!.Value.Range == GroupRange.CatchUp && Shown().Contains("Catch up to "), 120, sim)) { Fail("no Catch up after dropping back"); return; }
    var g2 = S()!.PaceGroup!.Value;
    Log($"dropped back: {g2.Range}, last rider {Last().ProgressM - S()!.RouteProgressM:0} m ahead, draft {S()!.DraftSaving:0.00}; HUD: {Shown()}");
    await Frames(3); ShotB("m6-hud-catchup.png");
    if (await EndRideToSummary(sim) is not { } sum1) { Fail("no summary after the group ride"); return; }
    Log($"group ride summary: {sum1}; sidecar bots \"{Sidecar()}\"");
    if (Sidecar() != "group") { Fail("the sidecar's bots flag is not group"); return; }
    Press(_summary!, "Back to menu"); await Frames(3);

    // 2. Race the bots, 5 riders, 1 lap
    RideWith(0);
    _raceBtn.EmitSignal(BaseButton.SignalName.Pressed);
    if (!await Until(() => !Texts(_racePicker).Contains("Loading…"), 10, sim)) { Fail("race picker didn't load"); return; }
    _racePicker.PickField(5); await Frames(3);
    Log($"picker: {Texts(_racePicker)}");
    if (!Texts(_racePicker).Contains("RACE THE BOTS") || !Texts(_racePicker).Contains("RIDDEN ALONE, NO COMPUTER RIDERS")) { Fail("picker wording"); return; }
    ShotB("m6-picker.png");
    Press(_racePicker, "Select"); await Frames(2);
    Log($"picked: {_race}; ride button [{_rideBtn.Text}]; Ride with disabled={_rideWith.Disabled}; settings.json BotMode {SettingsStore.Load(App.I.SettingsPath).BotMode}");
    if (_race is not { Bots: 5, Laps: 1, Opponent: null } || _rideBtn.Text != "Race the bots · 5 riders · 1 lap" || !_rideWith.Disabled) { Fail("race setup"); return; }
    sim.Watts = 0;
    StartRide();
    if (!await Until(() => S()?.RaceStandings is not null, 15, sim)) { Fail("race the bots did not start"); return; }
    await Until(() => false, 2, sim);
    var w = S()!;
    Log($"at the line: board {GantryBoard.Text(w)}, phase {w.Race!.Phase}, {w.Bots!.Count} bots from {w.Bots.Min(b => b.ProgressM):0.0} to {w.Bots.Max(b => b.ProgressM):0.0} m, standings {w.RaceStandings!.Count}, ghosts {w.Ghosts?.Count}");
    // On the grid: behind the line, or (where the road behind it turns back, as on an out-and-back) ahead of it
    if (GantryBoard.Text(w) != "READY" || w.Race.Phase != RacePhase.Waiting || w.Bots.Count != 5 || !(w.Bots.All(b => b.ProgressM is >= -10 and <= 0) || w.Bots.All(b => b.ProgressM is >= 0 and <= 10))
      || w.Ghosts is not { Count: 0 }) { Fail("the field must wait on the grid"); return; }
    sim.Watts = 230;
    if (!await Until(() => S()?.Race?.Phase == RacePhase.Racing, 5, sim)) { Fail("pedalling did not start the race"); return; }
    Log($"GO: board {GantryBoard.Text(S()!)}; HUD {Shown()}");
    if (GantryBoard.Text(S()!) != "GO") { Fail("no GO on the board"); return; }
    if (!await Until(() => _raceDialog is not null, 1500, sim)) { Fail($"no results panel ({S()?.Race})"); return; }
    await Frames(4);
    var place = RiderList.Place(S()!.RaceStandings!);
    var panel = Texts(_raceDialog!);
    Log($"results panel at the line (place {place}): {panel}");
    var field = S()!.RaceStandings!.Where(e => !e.IsHuman).Select(e => e.Name).ToList();
    if (!panel.StartsWith("Race complete") || !panel.Contains($"PLACE | {RiderList.Ordinal(place)} of 6") || !panel.Contains("# | RIDER | TIME | GAP") || !panel.Contains("You")
      || field.Count != 5 || field.Any(x => !panel.Contains(x))) { Fail("results panel"); return; }
    if (!await Until(() => S()!.RaceStandings!.All(e => e.FinishS is not null), 900, sim)) { Fail("the field did not finish"); return; }
    await Frames(4);
    panel = Texts(_raceDialog!);
    Log($"results panel, all across the line: {panel}");
    if (panel.Contains("racing")) { Fail("the panel didn't fill in the field's times"); return; }
    ShotB("m6-race-results.png");
    Press(_raceDialog!, "End ride");
    if (!await Until(() => _summary is not null, 10, sim)) { Fail("no summary after End ride"); return; }
    await Frames(4);
    var sum2 = Texts(_summary!);
    Log($"race summary: {sum2}; sidecar bots \"{Sidecar()}\"");
    if (!sum2.Contains($"Race the bots: 1 lap · ") || !sum2.Contains($" · {RiderList.Ordinal(place)} of 6") || !sum2.Contains("# | RIDER | TIME | GAP") || field.Any(x => !sum2.Contains(x))) { Fail("race summary"); return; }
    if (Sidecar() != "race") { Fail("the sidecar's bots flag is not race"); return; }
    ShotB("m6-race-summary.png");
    Press(_summary!, "Back to menu"); await Frames(3);

    // 3. a ghost race is ridden alone, whatever Ride with says
    SetRace(null); RideWith(1 + Array.IndexOf(PaceGroup.Levels, 2.5));
    SetRace(new RaceSetup(1, null, "PB"));
    Log($"ghost race with Ride with [{_rideWith.Text}] (disabled={_rideWith.Disabled}): [{_rideBtn.Text}]");
    sim.Watts = 200;
    StartRide();
    if (!await Until(() => S()?.Race is not null, 15, sim)) { Fail("ghost race did not start"); return; }
    await Until(() => false, 5, sim);
    Log($"ghost race: bots {S()!.Bots?.Count.ToString() ?? "none"}, pace group {S()!.PaceGroup?.ToString() ?? "none"}, draft {S()!.DraftSaving}, ghosts [{string.Join(", ", S()!.Ghosts ?? [])}]");
    if (S()!.Bots is not null || S()!.PaceGroup is not null || S()!.DraftSaving != 0) { Fail("bots in a ghost race"); return; }
    if (await EndRideToSummary(sim) is null) { Fail("no summary after the ghost race"); return; }
    Log($"ghost race sidecar bots \"{Sidecar()}\"");
    if (Sidecar() != "off") { Fail("the ghost race's sidecar must say off"); return; }
    Press(_summary!, "Back to menu"); await Frames(3);

    // 4. company, a minute
    SetRace(null); RideWith(_rideWith.ItemCount - 1);
    Log($"company: Ride with [{_rideWith.Text}], settings.json BotMode {SettingsStore.Load(App.I.SettingsPath).BotMode}; [{_rideBtn.Text}]");
    sim.Watts = 150;
    StartRide();
    if (!await Until(() => S() is not null, 15, sim)) { Fail("company ride did not start"); return; }
    var most = 0; double near = double.MaxValue;
    await Until(() => {
      var s = S()!; most = Math.Max(most, s.Bots?.Count ?? 0);
      foreach (var b in s.Bots ?? []) near = Math.Min(near, Math.Abs(b.ProgressM - s.RouteProgressM));
      return false;
    }, 60, sim);
    var c = S()!;
    Log($"company after {c.DistanceM:0} m: {c.Bots?.Count.ToString() ?? "no"} bots alive (at most {most}), nearest {near:0} m along the route, draft {c.DraftSaving:0.00}, pace group {c.PaceGroup?.ToString() ?? "none"}");
    if (c.Bots is not { Count: > 0 } || c.PaceGroup is not null) { Fail("no company on the road"); return; }
    if (near > 250) { Fail("nobody in sight at the start: the first group rides 40-200 m up the road"); return; }
    if (await EndRideToSummary(sim) is null) { Fail("no summary after the company ride"); return; }
    Log($"company sidecar bots \"{Sidecar()}\"");
    if (Sidecar() != "company") { Fail("the company ride's sidecar must say company"); return; }
    Press(_summary!, "Back to menu"); await Frames(3);
    Log("OK"); App.QuitQuietly(GetTree());
  }
}
