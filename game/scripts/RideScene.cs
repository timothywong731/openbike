using Godot;
using OpenBike.Core.Audio;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Physics;
using OpenBike.Core.Riders;
using OpenBike.Core.Rides;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;
using OpenBike.World;

namespace OpenBike;

/// <summary>A ghost race chosen on the start screen.</summary>
/// <param name="Opponent">The past effort to race; null when there is none yet (ride the laps to set a PB).</param>
/// <param name="Label">The ghost's tag: "PB", "PREV" (most recent) or the effort's short date, e.g. "4 Dec"; "BOTS" racing the bots.</param>
/// <param name="Bots">Race the bots: the field's size (BotRace.FieldSizes), with no ghost; 0 = a ghost race (ridden alone, no bots).</param>
public sealed record RaceSetup(int Laps, LapEffort? Opponent, string Label, int Bots = 0);

// Ride loop + chase camera. With --screenshot/--shot it is a free-fly debug camera instead (WASD/QE, right-mouse look, Shift = fast).
// Dev harness (Ride.tscn run directly): -- [--sim|--real] [--sim-watts W] [--time-scale k] [--auto-lap] --rides-dir d
//   (required, under the temp folder: ride mode saves the ride)
//   sim: Up/Down = +/-10 W, Shift = +/-50 W (on the network, plain Down is the U-turn: Shift+Down lowers the watts). Esc finishes the ride and prints the FIT path. F12 (any ride): a screenshot beside the ride (RideShots).
//   --real: uses the App's connectors (saved devices, or --bike-addr/--hr-addr hex overrides).
//   --no-hr: no heart-rate strap (HUD shows --). --hud-shot <png>: save a frame of the HUD at --hud-frac <f> of the first lap (default 0.3;
//   0.0001 = at the start line, as 0 fires on the first, unrendered frame) and quit; with --hud-lap, --hud-wait <s> after the first lap
//   completes instead. --race <laps>: race the PB from --rides-dir (Main's --seed-ghost-rides writes some); with --race-bots <5|7|9>, Race the bots.
//   Lap ghosts follow the settings (--settings-path).
//   --workout <id>: ride that workout (App's library id, e.g. vo2-5x3, ramp-test). With it, --hud-shot fires --hud-wait <s> (default 1.5,
//   for fades) after workout time --hud-at <s> (default 0); --hud-pause stops pedalling there first and shoots the paused banner.
//   --input-check: presses the bike's right red twice and left red once, clicks the ERG tile (ramp: End), then sends Tab, Tab, Enter, Space, Page Down, -, Page Up, = (x2),
//   then clicks the screenshot tile; prints the state after each, saves the --hud-shot if given, quits.
//   Workout hotkeys: Tab = skip block (ramp test: warm-up only), Page Up/Down or +/- = intensity +/-5 %. Ignored once complete.
//   Network (App's --route <id>, --legacy-world): Left/Up/Right (Down: U-turn) pick the way at a junction while its prompt shows (then Up
//   doesn't add watts); Down otherwise turns the rider round where they are (the U-turn tile; Shift+Down still takes 50 W off the sim).
//   --hud-at-m <m>: the --hud-shot fires at that ride distance; --hud-turn Left|Straight|Right picks at every junction; --hud-uturn-at-m <m>
//   turns round once at that ride distance (as the U-turn tile does).
//   Roam (Main's --roam <destination-id> --ride <s>, the main scene): prints [roam] from <id> goal <id|-> arrived <id|-> at the start and
//   each time the goal changes; with no lap, --hud-shot fires --hud-wait <s> after ride time --hud-at <s>, as in a workout (or at --hud-at-m).
//   Action bar keys: Down U-turn, C camera view, G power graph, R rider list; in a workout E ERG (and Tab, -/+ as below). --hud-bar keeps
//   the auto-hiding action bar up for the --hud-shot.
//   --shots-at-m <m,m,...> --shots-dir <dir>: at each ride distance drops to real time, waits 3 s for the chunks, saves <dir>/<m>.png
//   (the rider's view), goes back to --time-scale; after the last, finishes the ride. --shots-cam "e,n,h,bearing,pitch;..." (BNG metres,
//   degrees; one per shot, an empty one keeps the rider's view) stands the camera there for that shot, HUD hidden; keep it within a few
//   hundred metres of the shot's ride distance (the world streams round the rider).
//   --perf [--perf-lap]: frame times over seconds 4-12 (--perf-lap: until lap 1 ends), wall clock, so --time-scale runs measure real frames.
//   --junction-check: at the first junction prompt, presses Left, taps the straight-on button, taps Left's button and presses Up, all
//   through the input pipeline, prints the prompt and the cursor's way after each (and --hud-shot if given), quits. In roam it also
//   taps a way's first card and prints the goal it set.
//   --bots-shot <n>: n made-up computer riders round the rider (BotRiders.Fake), drawn by BotRiders; with --hud-shot or --perf.
//   Computer riders follow the settings' Ride with (--settings-path; RideSceneBots.cs).
//   --cameo-shot <dir> [--cameo-only id,id]: destination cameo renders (RideSceneCameos.cs).
// Screenshots (M1's single-loop world): -- --screenshot <png> --shot overview|york-gate|sky|lake|crowd|walkers|traffic|east-side|verge|north|park-crescent|skyline|rider-close
public partial class RideScene : Node3D {
  ChaseCamera _cam = null!;
  WorldEnvironment _env = null!;
  string? _shotPath, _shot, _palaceView;
  int _frames;
  float _yaw, _pitch;

  /// <summary>Set before adding to the tree when a menu calls StartRide itself; disables the dev harness.</summary>
  public bool ManualStart;
  /// <summary>Set before adding to the tree for a roam ride (then call StartRoam): the world loads round its start, with no route, gantry or crowd.</summary>
  public RoamStart? Roam;
  const string Evidence = "res://../.superpowers/sdd/2026-12-02-m1-regents-park/evidence";
  WorldData _world = null!; RouteTrack? _track; // null roaming
  RideSession? _session; RiderAvatar? _rider; Hud? _hud; CanvasLayer? _hudLayer;
  readonly Dictionary<string, GhostRider> _ghostRiders = new();
  SimulatedBike? _sim; readonly List<IAsyncDisposable> _owned = new();
  double _sumPW, _sumHrS, _sumT, _sumHrT, _lastDist; TimeSpan _lastElapsed;
  string _ridesDir = "";
  bool _autoLap, _noHr, _hudBar; double _simTime; int _lapShots; string? _hudShot;
  double _hudAt, _hudWait, _shotWait; bool _hudPause, _inputCheck, _hudLap, _lapSeen; RideSnapshot? _snap;
  readonly List<int> _power1Hz = new(); double _secAcc; int _ftpW; string? _workoutName; bool _rampRaised; // summary: TSS, workout
  GhostRace? _race; bool _hadLap, _raceRaised; readonly List<LapRow> _freeLaps = new(); // results panel and summary: laps and ranks
  AmbientField? _ambient; BikeAudio? _bikeAudio; // the ride's sound: world emitters and one-shots; bike loops and gameplay stings
  ChunkStreamer? _streamer; double? _hudAtM, _hudUTurnAtM; TurnChoice? _hudTurn; // network mode; dev shots
  LifeData _life = LifeData.Empty; Gantry? _gantry; double _hudFrac; // world-life data, read once per ride; the start/finish gantry
  Walkers? _walkers; Crowd? _crowd; Traffic? _traffic; // people on the footpaths; the crowd at the gantry; cars
  NetworkLife? _netLife; // network mode: walkers, traffic and heights from the streamed chunks

  static string? Arg(string[] a, string k) { var i = Array.IndexOf(a, k); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }

  public override void _Ready() {
    var args = OS.GetCmdlineUserArgs();
    _shotPath = Arg(args, "--screenshot");
    _shot = Arg(args, "--shot") ?? "overview";
    _palaceView = Arg(args, "--palace-view"); // fixed network cameras; --screenshot or --perf, no saved ride
    _perf = args.Contains("--perf"); _perfLap = args.Contains("--perf-lap");
    if (_perf) RenderingServer.ViewportSetMeasureRenderTime(GetViewport().GetViewportRid(), true); // the GPU's share of a frame (Perf)

    (_env, _) = RideLook.Build(this, App.I.Settings); // the environment, the sun and the viewport's AA from the Graphics and Time of day settings
    AddChild(new NightLights()); // lit windows, floodlit landmarks, lamp pools: from the time of day's darkness (nothing by day)
    _cam = new ChaseCamera { Near = 0.2f, Far = 6000f, Fov = 70f };
    AddChild(_cam);

    if (_palaceView?.StartsWith("kit:") == true && int.TryParse(_palaceView[4..], out var row)) {
      var (from, at) = UrbanDressing.KitView(this, row);
      Look(from, at);
      return;
    }

    var shots = _palaceView is null && (_shotPath is not null || Arg(args, "--shot") is not null); // M1's views
    var detail = WorldDetailLevel.For(App.I.Settings.WorldDetail);
    Heightmap hm = null!; WorldData world; List<Vector3> benches = [];
    if (shots || App.I.World.Chunks is null) (world, hm, benches) = WorldLoader.Load(this, WorldLoader.LegacyArea, detail.Banners);
    else world = LoadNetwork();
    _world = world;
    var track = _track = Roam is not null ? null : shots ? WorldLoader.RideRoute(world) : App.I.Route();
    // Once per ride: the sky, the gantry, the people and the ambient field share it. In a network area the start line is the chosen
    // route's (poi.json's is the first route's), and the walkers, traffic and ground heights come from the streamed chunks (NetworkLife).
    _life = WorldLoader.ReadLife(_netLife is null ? WorldLoader.LegacyArea : App.I.World.Area);
    Func<double, double, double> heightAt = _netLife is null ? hm.HeightAt : _netLife.HeightAt;
    GantryPlacement.Arch? arch = null;
    if (_netLife is not null) { // the arch across the road the rider comes in on, clear of every road; the crowd and its sounds stand there
      arch = track is null ? null : GantryPlacement.For(track); // roam: no start line
      // the ambient roads (distant cars, the far traffic hum and the horn) come from the chunks: the area has no lanes.json of its own
      _life = _life with { Pois = _life.Pois with { Start = arch is { } a ? new StartLine(a.E, a.N, a.H, a.HeadingRad) : null },
        Lanes = _life.Lanes with { AmbientRoads = WorldLoader.NetworkAmbientRoads(App.I.World.Chunks!) } };
      if (track is not null) GD.Print(arch is { } g ? $"[gantry] {g.BackM:0} m back from the line, pillars {g.HalfSpanM:0.0} m out across a {g.RoadWidthM:0} m road"
        : "[gantry] no place near the line keeps both pillars off the roads: no gantry");
    }
    {
      var s0 = track?.Sample(0) ?? RoamPoint(); var h = WorldFrame.ToLocal(s0.E, s0.N, s0.H, world.Origin.E, world.Origin.N); var home = new Vector3(h.X, h.Y, h.Z);
      AddChild(new SkyLife(_life, world, home, detail));
      if ((_walkers = _netLife is null ? Walkers.Build(_life, world, hm, benches, detail.Walkers, home) : _netLife.MakeWalkers(detail.Walkers, home, _life.Pois.Lakes)) is not null) AddChild(_walkers);
    }
    if ((_traffic = _netLife is null ? Traffic.Build(_life, world, track!, detail) : _netLife.MakeTraffic(detail, _life.Lanes.AmbientRoads)) is not null) AddChild(_traffic);
    if ((_gantry = arch is { } ga ? Gantry.Build(ga, world) : _netLife is null ? Gantry.Build(_life, world) : null) is not null) {
      AddChild(_gantry);
      if ((_crowd = Crowd.Build(_life, world, track!, heightAt, detail.Spectators, arch, _netLife is null ? null : _netLife.Standable)) is not null) AddChild(_crowd);
    }
    if (_netLife is not null) AddChild(new RoadsideCheer(() => _ambient)); // the roadside crowds (built with the chunks) cheer the rider past
    _ridesDir = Arg(args, "--rides-dir") ?? App.I.RidesDir;
    if (Arg(args, "--time-scale") is { } ts) Engine.TimeScale = double.Parse(ts, System.Globalization.CultureInfo.InvariantCulture);
    _autoLap = args.Contains("--auto-lap"); _noHr = args.Contains("--no-hr"); _hudShot = Arg(args, "--hud-shot");
    _hudAt = double.Parse(Arg(args, "--hud-at") ?? "0", System.Globalization.CultureInfo.InvariantCulture);
    _hudWait = double.Parse(Arg(args, "--hud-wait") ?? "1.5", System.Globalization.CultureInfo.InvariantCulture);
    _hudFrac = double.Parse(Arg(args, "--hud-frac") ?? "0.3", System.Globalization.CultureInfo.InvariantCulture);
    _hudPause = args.Contains("--hud-pause"); _inputCheck = args.Contains("--input-check"); _hudLap = args.Contains("--hud-lap");
    _junctionCheck = args.Contains("--junction-check"); _hudBar = args.Contains("--hud-bar");
    if (Arg(args, "--hud-at-m") is { } am) _hudAtM = double.Parse(am, System.Globalization.CultureInfo.InvariantCulture);
    if (Arg(args, "--hud-turn") is { } ht) _hudTurn = Enum.Parse<TurnChoice>(ht);
    if (Arg(args, "--hud-uturn-at-m") is { } um) _hudUTurnAtM = double.Parse(um, System.Globalization.CultureInfo.InvariantCulture);
    if (Arg(args, "--cameo-shot") is { } cameoDir) { StartCameos(cameoDir, args); return; } // RideSceneCameos.cs
    if (_palaceView is null && _shotPath is null && Arg(args, "--shot") is null) { // ride mode
      if (!ManualStart) Harness(args);
      return;
    }
    if (track is null) return; // the views below are of a route
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, world.Origin.E, world.Origin.N); return new Vector3(v.X, v.Y, v.Z); }

    if (_palaceView is not null) {
      if (_streamer is null) { GD.PushError("--palace-view requires the London network"); App.QuitQuietly(GetTree(), 1); return; }
      if (_palaceView.StartsWith("route:") && double.TryParse(_palaceView[6..], System.Globalization.CultureInfo.InvariantCulture, out var dist)) {
        var s = track.Sample(dist);
        var to = track.Sample(dist + 20);
        _streamer.LoadAround(s.E, s.N);
        Look(L(s.E, s.N, s.H + 2.45), L(to.E, to.N, to.H + 2.25));
        return;
      }
      // at:e,n,h,te,tn,th: a camera at BNG (e, n), h m OD, looking at (te, tn, th) (dev captures anywhere in the network)
      if (_palaceView.StartsWith("at:") && _palaceView[3..].Split(',') is { Length: 6 } spot
          && spot.Select(x => double.TryParse(x, System.Globalization.CultureInfo.InvariantCulture, out var d) ? d : double.NaN).ToArray() is var q && !q.Any(double.IsNaN)) {
        _streamer.LoadAround(q[0], q[1]);
        Look(L(q[0], q[1], q[2]), L(q[3], q[4], q[5]));
        return;
      }
      var nearby = _palaceView switch {
        "admiralty" => (529911d, 180267d, 10d, 529971d, 180300d, 15d),
        "admiralty-east" => (530002d, 180352d, 11d, 529984d, 180303d, 15d),
        "apsley" => (528352d, 179838d, 18.5d, 528338d, 179873d, 19.5d),
        "marble" => (527857d, 180936d, 30d, 527852d, 180968d, 33d),
        "wellington" => (528489d, 179806d, 17.4d, 528445d, 179799d, 23.8d),
        "wellington-west" => (528407d, 179807d, 17.5d, 528445d, 179799d, 23.6d),
        "apsley-house" => (528394d, 179853d, 19.8d, 528385d, 179896d, 24.3d),
        "serpentine-south" => (526776d, 179954d, 24.7d, 526759d, 179993d, 27d),
        "serpentine-bridge" => (526981d, 180162d, 21.3d, 526920d, 180173d, 17.5d),
        "regents-terrace" => (528039d, 182149d, 31.7d, 528053d, 182115d, 35.4d),
        "green-park" => (528881d, 179796d, 10.1d, 528827d, 179804d, 15.1d),
        "hyde-park" => (527294d, 180833d, 25.9d, 527366d, 180843d, 27.1d),
        "serpentine-north" => (526972d, 180243d, 22.9d, 527000d, 180273d, 23.5d),
        "memorial-gates" => (528527d, 179810d, 16.9d, 528568d, 179802d, 17.7d),
        "trafalgar" => (530041d, 180390d, 11.7d, 530022d, 180441d, 32d),
        "trafalgar-terrace" => (530016d, 180428d, 15.6d, 529989d, 180503d, 18.6d),
        "horse-guards" => (530019d, 180104d, 6.7d, 530081d, 180090d, 17d),
        "st-martin" => (530049d, 180488d, 14.4d, 530092d, 180541d, 37d),
        "mosque" => (527443d, 182745d, 36d, 527383d, 182715d, 49d),
        "park-lane-zebra" => (528156.9d, 180430.4d, 27d, 528165.6d, 180419.4d, 26d),   // the Belisha beacons on the footway
        "park-lane-zebra-low" => (528162.7d, 180424.7d, 26.3d, 528163.6d, 180417.8d, 25.6d),
        _ => default,
      };
      if (nearby != default) {
        var (e, n, h, te, tn, th) = nearby;
        _streamer.LoadAround(e, n);
        Look(L(e, n, h), L(te, tn, th));
        return;
      }
      Vector3 Site(double u, double v, double h) { var b = PalaceSite.Bng(u, v); return L(b.E, b.N, h); }
      _streamer.LoadAround(529154, 179739);
      var (from, at) = _palaceView switch {
        "mall" => (Site(0, 285, 8.0), Site(0, 60, 12)),
        "turn" => (Site(-47, 120, 7.5), Site(5, 65, 12)),
        "overview" => (Site(-160, 210, 170), Site(0, 60, 5)),
        "facade" => (Site(0, 55, 8), Site(0, 0, 15)),
        "memorial" => (Site(-36, 133, 7.5), Site(0, 96, 14)),
        "memorial-mall" => (Site(-3, 172, 7.7), Site(0, 60, 16)),   // the "Buckingham Palace" concept's view, on The Mall's red road
        "memorial-top" => (Site(0.5, 96, 175), Site(0.5, 97, 0)),   // the plaza from above: forecourt, Memorial, roundabout, gardens
        "memorial-oblique" => (Site(-70, 175, 60), Site(0, 85, 4)),
        "canada-gate" => (Site(-66, 92, 7.2), Site(-93, 98, 8.5)),
        "australia-gate" => (Site(55, 92, 7.5), Site(91, 85, 9)),
        _ => (Site(-115, 24, 8), Site(0, 15, 12)),
      };
      Look(from, at); return;
    }

    switch (_shot) {
      case "york-gate": {
        var s = track.Sample(0);
        Look(L(s.E, s.N, s.H + 1.6), L(s.E + Math.Sin(s.HeadingRad) * 50, s.N + Math.Cos(s.HeadingRad) * 50, s.H + 6));
        break;
      }
      case "sky": { // from the start line, up into the sky ahead (clouds, the flocks round the nearby tree clusters)
        var s = track.Sample(0);
        Look(L(s.E, s.N, s.H + 1.6), L(s.E + Math.Sin(s.HeadingRad) * 100, s.N + Math.Cos(s.HeadingRad) * 100, s.H + 45));
        break;
      }
      case "crowd": { // the gantry and its crowd from the rider's line 25 m out, the crowd cheering (as when the rider crosses the line)
        var s = track.Sample(-28); var a = track.Sample(-3);
        Look(L(s.E - Math.Cos(s.HeadingRad) * 1.5, s.N + Math.Sin(s.HeadingRad) * 1.5, s.H + 1.7), L(a.E, a.N, a.H + 2.2));
        _crowd?.Cheer();
        break;
      }
      case "walkers": { // the pair nearest the start that is on a park path (over 20 m from the road), from 12 m away and 2.5 m up
        var road = Enumerable.Range(0, (int)(track.LengthM / 5)).Select(i => { var q = track.Sample(i * 5.0); return L(q.E, q.N, q.H); }).ToArray();
        var s0 = road[0];
        var pair = _walkers?.Figures.Where(f => road.Min(r => new Vector2(r.X - f.Position.X, r.Z - f.Position.Y).Length()) > 20)
          .GroupBy(f => f.Walker).Where(g => g.Count() == 2).MinBy(g => new Vector2(g.First().Position.X - s0.X, g.First().Position.Y - s0.Z).Length());
        if (pair is null) { Look(s0 + Vector3.Up * 3, s0 + new Vector3(30, 0, 30)); break; }
        var at = new Vector3((pair.First().Position.X + pair.Last().Position.X) / 2, 0, (pair.First().Position.Y + pair.Last().Position.Y) / 2);
        at.Y = (float)hm.HeightAt(at.X + world.Origin.E, world.Origin.N - at.Z);
        var front = new Vector3(pair.First().Facing.X, 0, pair.First().Facing.Y).Rotated(Vector3.Up, 0.6f) * 12; // a little to one side
        Look(at + front + Vector3.Up * 2.5f, at + Vector3.Up * 1.0f);
        break;
      }
      case "traffic": { // the parked car with most others just ahead of it, from 14 m behind it on the rider's line: oncoming cars come up on the right
        var parked = _traffic?.Parked ?? [];
        if (parked.Count == 0) { var s = track.Sample(0); Look(L(s.E, s.N, s.H + 2), L(s.E + Math.Sin(s.HeadingRad) * 50, s.N + Math.Cos(s.HeadingRad) * 50, s.H + 1)); break; }
        var (p, f) = parked.MaxBy(a => parked.Count(b => System.Numerics.Vector2.Dot(new(b.Pos.X - a.Pos.X, b.Pos.Z - a.Pos.Z), a.Fwd) is > 0 and < 60));
        var fwd = new Vector3(f.X, 0, f.Y); var left = new Vector3(f.Y, 0, -f.X);
        var rider = new Vector3(p.X, p.Y, p.Z) - left * (TrafficPlan.ParkM - TrafficPlan.RiderLeftM);
        Look(rider - fwd * 14 + Vector3.Up * 2.2f, rider + fwd * 40 - left * 1.5f + Vector3.Up * 1.2f);
        break;
      }
      case "lake": { // the biggest lake (the water shader) from 6 m above its shore point nearest the route start, looking in and down
        var w = world.Water.MaxBy(x => Math.Abs(x.Polygon.Select((p, i) => p[0] * x.Polygon[(i + 1) % x.Polygon.Length][1] - x.Polygon[(i + 1) % x.Polygon.Length][0] * p[1]).Sum()))!;
        var s0 = track.Sample(0); var shore = w.Polygon.MinBy(p => Math.Pow(p[0] - s0.E, 2) + Math.Pow(p[1] - s0.N, 2))!;
        double ce = w.Polygon.Average(p => p[0]), cn = w.Polygon.Average(p => p[1]), dl = Math.Sqrt(Math.Pow(ce - shore[0], 2) + Math.Pow(cn - shore[1], 2));
        double ue = (ce - shore[0]) / dl, un = (cn - shore[1]) / dl; // into the lake
        Look(L(shore[0] + ue * 5, shore[1] + un * 5, w.H + 6), L(shore[0] + ue * 80, shore[1] + un * 80, w.H));
        break;
      }
      case "east-side": {
        TrackSample best = track.Sample(0);
        for (double d = 0; d < track.LengthM; d += 5) { var s = track.Sample(d); if (s.E > best.E) best = s; }
        var p = L(best.E, best.N, best.H + 1.6);
        Look(p, p + new Vector3(0, 8, -50));
        break;
      }
      case "verge": { // westernmost point of the loop; clockwise travel heads north there, park on the right
        TrackSample best = track.Sample(0);
        for (double d = 0; d < track.LengthM; d += 5) { var s = track.Sample(d); if (s.E < best.E) best = s; }
        var p = L(best.E, best.N, best.H + 1.6);
        var m = world.Buildings.First(b => b.Name == "London Central Mosque").Footprint;
        Look(p, L(m.Average(q => q[0]), m.Average(q => q[1]), best.H + 14));
        break;
      }
      case "north": { // aviary inside London Zoo, seen from the north-east
        var a = L(527985, 183645, 0); var h = (float)hm.HeightAt(527985, 183645);
        Look(new Vector3(a.X + 50, h + 9, a.Z - 14), new Vector3(a.X, h + 6, a.Z));
        break;
      }
      case "park-crescent": { // Park Crescent (~BNG 528760,182315): aim at the nearest nash_stucco building from the closest loop point
        var c = L(528760, 182315, 0);
        var bld = world.Buildings.Where(x => x.Style == "nash_stucco").OrderBy(x => { var q = L(x.Footprint.Average(f => f[0]), x.Footprint.Average(f => f[1]), 0); return new Vector2(q.X - c.X, q.Z - c.Z).Length(); }).First();
        var t = L(bld.Footprint.Average(f => f[0]), bld.Footprint.Average(f => f[1]), bld.BaseH + bld.HeightM * 0.5);
        TrackSample best = track.Sample(0); var bd = double.MaxValue;
        for (double d = 0; d < track.LengthM; d += 5) { var s = track.Sample(d); var q = L(s.E, s.N, 0); var dd = new Vector2(q.X - t.X, q.Z - t.Z).Length(); if (dd < bd) { bd = dd; best = s; } }
        Look(L(best.E, best.N, best.H + 1.6), t);
        break;
      }
      case "skyline": { // BT Tower from the loop's southern side, fog pushed back
        _cam.Far = 8000f;
        _env.Environment = (Godot.Environment)_env.Environment.Duplicate();
        _env.Environment.FogDepthBegin = 1500; _env.Environment.FogDepthEnd = 5000;
        var tw = world.Buildings.First(b => b.Name == "BT Tower");
        var t = L(tw.Footprint[0][0], tw.Footprint[0][1], 0);
        TrackSample best = track.Sample(0);
        var bd = double.MaxValue;
        for (double d = 0; d < track.LengthM; d += 5) { var s = track.Sample(d); var q = L(s.E, s.N, 0); var dd = new Vector2(q.X - t.X, q.Z - t.Z).Length(); if (dd < bd) { bd = dd; best = s; } }
        var p = L(best.E, best.N, best.H + 9);
        Look(p, new Vector3(t.X, 100, t.Z));
        break;
      }
      case "rider-close": { // static rider at the start line, mid pedal stroke, 3/4 front view
        var s = track.Sample(0);
        _rider = GD.Load<PackedScene>("res://scenes/Rider.tscn").Instantiate<RiderAvatar>();
        AddChild(_rider);
        for (var i = 0; i < 8; i++) _rider.Apply(90, 8, 0.05); // 0.4 s of pedalling
        PlaceRider(s, track.GradeAheadPct(0));
        Look(_rider.GlobalPosition + _rider.GlobalTransform.Basis * new Vector3(-1.9f, 1.2f, -2.3f), _rider.GlobalPosition + Vector3.Up * 0.85f);
        break;
      }
      default: {
        _cam.Near = 5f; _cam.Far = 20000f;
        _env.Environment = (Godot.Environment)_env.Environment.Duplicate();
        _env.Environment.FogDepthBegin = 2500; _env.Environment.FogDepthEnd = 9000;
        var c = L(528000, 183200, 30);
        Look(c + new Vector3(0, 1100, 1300), c);
        break;
      }
    }
  }

  // The London network: its roads, the chunks around the route's start now (behind "Loading…"), the rest streamed in as the rider goes.
  WorldData LoadNetwork() {
    var sw = System.Diagnostics.Stopwatch.StartNew();
    var rw = App.I.World; var g = Roam?.Graph ?? App.I.Route().Graph; var kit = new WorldKit(rw.Area);
    StreetKit.Warm(kit); // every street model read now: one first met down the road would merge its whole tile in a main-thread step
    var root = new Node3D { Name = "World" }; AddChild(root);
    WorldLoader.NetworkRoads(root, g, rw.World.Origin, kit);
    root.AddChild(WorldLoader.Beyond(g.Nodes.Values.Min(n => n.H) - 30)); // below every pit and pond: past the chunks the haze shows, not a floor over the ground
    root.AddChild(_streamer = new ChunkStreamer(rw.Chunks!, g, kit));
    AddChild(_netLife = new NetworkLife(_streamer, rw.Chunks!, rw.World, g)); // before LoadAround: the start's chunks' life comes through it too
    var s = Roam is null ? App.I.Route().Sample(0) : RoamPoint(); _streamer.LoadAround(s.E, s.N);
    if (ResourceLoader.Exists("res://world/regents_park/Dressing.tscn")) root.AddChild(GD.Load<PackedScene>("res://world/regents_park/Dressing.tscn").Instantiate()); // same frame as M1
    GD.Print($"[world] network {rw.Area} ready in {sw.ElapsedMilliseconds} ms ({g.Edges.Count} roads, {rw.Chunks!.Chunks.Length} chunks)");
    return rw.World;
  }

  /// <summary>Where a roam ride starts (RoamStart.Place), as the cursor samples it.</summary>
  TrackSample RoamPoint() { var (e, dir, s) = RoamStart.Place(Roam!.Graph, Roam.Ranking, Roam.From); return new NetworkCursor(Roam.Graph, e, dir, s, Roam.Ranking).Position; }

  // Heading is clockwise from north; Godot -Z is north, so yaw = -heading. The rider rides 1.5 m left of the centreline (UK).
  // parked cars keep clear of that line (TrafficPlan).
  // With computer riders the pack steers the rider across the road (RideSceneBots: _humanLeftM, _humanYaw).
  void PlaceRider(TrackSample s, double gradePct) => _rider!.Transform = At(s, gradePct, _humanLeftM, _world.Origin, _humanYaw);
  void Place(Node3D r, TrackSample s, double gradePct, double leftM) => r.Transform = At(s, gradePct, leftM, _world.Origin);
  /// <summary>A rider leftM left of the centreline at s, facing along the road (turned yawRad left of it), pitched to the grade.</summary>
  public static Transform3D At(TrackSample s, double gradePct, double leftM, Origin o, double yawRad = 0) {
    var e = s.E - Math.Cos(s.HeadingRad) * leftM; var n = s.N + Math.Sin(s.HeadingRad) * leftM;
    var v = WorldFrame.ToLocal(e, n, s.H, o.E, o.N);
    return new Transform3D(Basis.FromEuler(new Vector3((float)Math.Atan(gradePct / 100), (float)(yawRad - s.HeadingRad), 0)), new Vector3(v.X, v.Y, v.Z));
  }

  // One GhostRider per GhostView label, placed by its distance like the rider; hidden while its view is out of the snapshot. The riders a
  // ride can show are built at its start (a ghost rider takes ~25 ms to build: not on the lap line, where the first lap ghost appears).
  // Ghosts ride on the rider's right, towards the centreline (TrafficPlan.GhostLeftM, PREV a rider's width further right; ruling R9), so
  // they never pass through parked cars at the kerb: a level ghost doesn't sit inside the rider or the other ghost, and a ghost ~10 m ahead
  // isn't hidden behind the rider in the chase camera.
  void SyncGhosts(IReadOnlyList<GhostView>? views, double dt) {
    views ??= [];
    foreach (var g in views) {
      var gr = GhostFor(g.Label); gr.Visible = true;
      Place(gr, _track!.Sample(g.DistanceM), _track.GradeAheadPct(g.DistanceM), g.Label == "PREV" ? TrafficPlan.PrevGhostLeftM : TrafficPlan.GhostLeftM);
      gr.Advance(g.DistanceM, dt); gr.FadeTo(RidesThrough(g) ? GhostThroughK : 1, dt); // never with bots off (RideSceneBots)
    }
    foreach (var (tag, gr) in _ghostRiders) if (gr.Visible && !views.Any(g => g.Label == tag)) gr.Visible = false;
  }

  GhostRider GhostFor(string tag) {
    if (_ghosts is null) AddChild(_ghosts = new Node3D { Name = "Ghosts" }); // one moving group: LaneCorridor.IsDynamic skips it by name
    if (!_ghostRiders.TryGetValue(tag, out var gr)) { _ghosts.AddChild(gr = new GhostRider { Name = "Ghost_" + tag, Tag = tag, Visible = false }); _ghostRiders[tag] = gr; }
    return gr;
  }
  Node3D? _ghosts;

  void Harness(string[] args) {
    if (App.DevRidesDirError(args, "Ride.tscn ride mode") is { } err) { GD.PushError(err); App.QuitQuietly(GetTree(), 1); return; } // it saves the ride
    var time = TimeProvider.System;
    IBikeConnector bike; IHeartRateConnector? hr;
    if (args.Contains("--real")) {
      bike = App.I.Bike ?? throw new InvalidOperationException("--real needs a saved bike or --bike-addr");
      hr = App.I.Hr;
    } else {
      var sim = _sim = new SimulatedBike(time);
      sim.Watts = int.Parse(Arg(args, "--sim-watts") ?? "150");
      var shr = new SimulatedHeartRate(sim, time);
      sim.ConnectAsync(default).GetAwaiter().GetResult(); shr.ConnectAsync(default).GetAwaiter().GetResult();
      _owned.Add(sim); _owned.Add(shr);
      bike = sim; hr = shr;
    }
    var id = Arg(args, "--workout");
    var wk = id is null ? null : App.I.Workouts.FirstOrDefault(e => e.Id == id)?.Workout ?? throw new ArgumentException($"No workout '{id}'");
    if (wk is null && Arg(args, "--race") is { } laps) { // race the PB over that many laps (a time trial when there is none)
      var ix = App.BuildGhostIndex(_ridesDir, _track!, bike is SimulatedBike); // the harness never roams
      var field = Arg(args, "--race-bots") is { } nb ? int.Parse(nb) : 0; // --race-bots <5|7|9>: Race the bots instead of the PB
      StartRide(bike, _noHr ? null : hr, new Profile(), null, field > 0 ? new RaceSetup(int.Parse(laps), null, RacePicker.BotsLabel, field) : RacePicker.Resolve(ix, int.Parse(laps), "PB", null), ix);
    } else StartRide(bike, _noHr ? null : hr, new Profile(), wk);
  }

  /// <summary>Raised by FinishRide with the saved ride (LastStats is already set).</summary>
  public event Action<FinishedRide>? RideFinished;
  /// <summary>ManualStart only: Esc was pressed during a ride.</summary>
  public event Action? PauseRequested;
  /// <summary>A ramp test produced its result (once per ride: mid-ride, or at FinishRide if the ride ended first). The ride carries on in free ride.</summary>
  public event Action<RampResult>? RampTestFinished;
  public event Action? RouteFinished;
  /// <summary>The ghost race finished: its result, the ghost's tag and its laps. The ride carries on in free ride.</summary>
  public event Action<RaceResult, string, IReadOnlyList<LapRow>>? RaceFinished;
  /// <param name="Tss">From the ride's per-second power at the profile's FTP; null under 30 s.</param>
  /// <param name="Workout">The workout's final state (ended with the ride), null for a free ride.</param>
  /// <param name="Laps">Completed laps: the race's, or a free ride's lap events; empty in a workout.</param>
  /// <param name="Race">The race's final state, null when the ride wasn't a race.</param>
  /// <param name="RouteName">The route ridden (the upload title).</param>
  /// <param name="Simulated">Ridden on the simulated bike (never uploaded).</param>
  /// <param name="Standings">Racing the bots: everyone in place order when the ride ended; null otherwise.</param>
  public sealed record RideStats(double DistanceM, TimeSpan Elapsed, double AvgPowerW, double? AvgHr, int? Tss = null, string? WorkoutName = null, WorkoutState? Workout = null,
    IReadOnlyList<LapRow>? Laps = null, RaceState? Race = null, string RouteName = "", bool Simulated = false, IReadOnlyList<RaceEntry>? Standings = null);
  /// <summary>One completed lap for the results panel and the summary.</summary>
  /// <param name="VsS">What the lap was up against: the race ghost's lap, or in a free ride the PB lap that stood before it; null when none.</param>
  /// <param name="Rank">Among all single laps on the route: 1 = PB, 2nd, 3rd…; 0 = no badge (the very first lap, as the HUD banner).</param>
  public sealed record LapRow(int Lap, double TimeS, double? VsS, int Rank);
  public RideStats? LastStats { get; private set; }
  /// <summary>The latest frame's snapshot (null before the first frame).</summary>
  public RideSnapshot? Snapshot => _snap;

  /// <summary>Starts riding. Call after _Ready (node in the tree). A second call while a ride is running is ignored (warning logged).
  /// Does not take ownership of the connectors. With a workout, the session plays it at the profile's FTP and there are no ghosts;
  /// with a race, the rider races its opponent; a free ride gets the lap ghosts from the settings.</summary>
  /// <param name="race">Resolved against <paramref name="ghosts"/> (RacePicker.AtStart): its opponent must be in that index.</param>
  /// <param name="ghosts">The ghost index built for this ride (Main builds it off the main thread); null builds it here (dev harness).</param>
  public void StartRide(IBikeConnector bike, IHeartRateConnector? hr, Profile p, Workout? workout = null, RaceSetup? race = null, GhostIndex? ghosts = null) {
    if (_track is null || _cam is null) throw new InvalidOperationException("StartRide called before RideScene._Ready; add the node to the tree first.");
    if (_session is not null) { GD.PushWarning("StartRide ignored: a ride is already running."); return; }
    var pc = Begin(bike, p, workout);
    GhostRace? gr = null; LapGhosts? lg = null;
    if (workout is null) { // ruling R3: the index is rebuilt for every ride, so a ride saved since the picker opened counts
      var ix = ghosts ?? App.BuildGhostIndex(_ridesDir, _track, bike is SimulatedBike);
      _hadLap = ix.Best(1) is not null;
      if (race is not null) gr = new GhostRace(race.Laps, _track.LengthM, race.Opponent is { } o ? ix.Curve(o) : null, ix, race.Label);
      else lg = new LapGhosts(GhostReplays.Parse(App.I.Settings.GhostReplay), _track.LengthM, ix);
    }
    _race = gr;
    if (gr is not null && race!.Bots == 0) GhostFor(race.Label); else if (lg is not null) { GhostFor("PB"); GhostFor("PREV"); } // built now (see SyncGhosts)
    var bots = Director(workout is null ? race : null);
    _session = new RideSession(bike, hr, _track, p, pc, _ridesDir, TimeProvider.System, workout is null ? null : new WorkoutPlayer(workout, p.FtpW), gr, lg,
      simulated: bike is SimulatedBike, bots: bots, ranking: App.I.RoamLoad?.GetAwaiter().GetResult().Ranking) { DraftFeelPct = App.I.Settings.DraftFeelPct }; // ruling R8: a simulated ride is a ghost only for simulated rides
    var hud = Attach(workout);
    hud.Init(_track, _streamer is not null, workout, p.FtpW); // after entering the tree so the HUD's children exist
    if (_streamer is not null) hud.InitNetwork(_session.Cursor);
    if (bots is not null) hud.InitBots();
    StartBots(bots); // after the HUD and the ambient field
  }

  /// <summary>Starts a roam ride from Roam (set before _Ready): no laps, ghosts, bots, race or workout. As StartRide otherwise.</summary>
  public void StartRoam(IBikeConnector bike, IHeartRateConnector? hr, Profile p) {
    if (Roam is null || _cam is null) throw new InvalidOperationException("StartRoam needs Roam set and RideScene._Ready run; set it, then add the node to the tree.");
    if (_session is not null) { GD.PushWarning("StartRoam ignored: a ride is already running."); return; }
    var pc = Begin(bike, p, null);
    _session = new RideSession(bike, hr, Roam, p, pc, _ridesDir, TimeProvider.System, simulated: bike is SimulatedBike);
    Attach(null).InitRoam(_session.Cursor, WorldLoader.LondonOverview, p.FtpW); // InitRoam brings the junction prompt (InitNetwork) too
  }

  // A ride's start, either kind: the totals reset and the physics read.
  PhysicsConstants Begin(IBikeConnector bike, Profile p, Workout? workout) {
    _sim = bike as SimulatedBike; // Up/Down adjusts it
    _sumPW = _sumHrS = _sumT = _sumHrT = _lastDist = _secAcc = 0; _lastElapsed = TimeSpan.Zero;
    _power1Hz.Clear(); _ftpW = p.FtpW; _workoutName = workout?.Name; _rampRaised = false; _snap = null;
    _race = null; _raceRaised = _hadLap = false; _freeLaps.Clear();
    return PhysicsConstants.Parse(Godot.FileAccess.GetFileAsString("res://physics.json"));
  }

  // The new session's rider, camera, HUD (its caller then inits it for the ride's kind) and sound.
  Hud Attach(Workout? workout) {
    RideShots.Begin(_session!.FilesStem); // F12 and the camera button save into this ride from now on
    _rider = GD.Load<PackedScene>("res://scenes/Rider.tscn").Instantiate<RiderAvatar>();
    AddChild(_rider);
    _cam.Target = _rider;
    _hudLayer = new CanvasLayer();
    var hud = _hud = GD.Load<PackedScene>("res://scenes/Hud.tscn").Instantiate<Hud>();
    _hudLayer.AddChild(hud); AddChild(_hudLayer);
    hud.Skip += () => _session?.SkipBlock(); hud.Nudge += d => _session?.NudgeIntensity(d); hud.EndWorkout += () => _session?.EndWorkout();
    hud.ToggleErg += () => { if (_session is { } s) s.ErgEnabled = !s.ErgEnabled; };
    hud.UTurn += () => DoUTurn(); hud.View += ToggleCamera; // the action bar's U-turn and camera view tiles
    // the HUD's Menu pill ("PauseButton"), the touch path to the ride menu; the dev harness shows it too (it finishes the ride)
    hud.Menu += () => { if (ManualStart) PauseRequested?.Invoke(); else DevFinish(); };
    AddChild(_ambient = AmbientField.Build(_life, _world)); AddChild(_bikeAudio = new BikeAudio(workout, _ambient));
    if (_gantry is not null) _ambient.AddEmitter("flag_flap_loop", _gantry.FlagSound, -6);
    _walkers?.Chatter(_ambient);
    if (_traffic is not null) _traffic.Ambient = _ambient;
    _bikeAudio.Cheered += () => _crowd?.Cheer();
    return hud;
  }

  /// <summary>Finishes and saves the current ride (null if none), raises RideFinished. Does not quit.</summary>
  public FinishedRide? FinishRide() {
    if (_session is null) return null;
    var wp = _session.Workout; wp?.End(); var ws = wp?.Tick(0, 0, 0); // the workout ends with the ride: closes the current interval
    RideShots.End(); // the shots still being written land first: the summary lists them, and a ride too short to save deletes them
    var fin = _session.Finish(); _session.Dispose(); _session = null;
    LastStats = new RideStats(_lastDist, _lastElapsed, _sumT > 0 ? _sumPW / _sumT : 0, _sumHrT > 0 ? _sumHrS / _sumHrT : null,
      TrainingStress.Tss(_power1Hz, _ftpW), _workoutName, ws, LapRows(), _snap?.Race, _track?.Name ?? "Roam from " + Roam!.From.Name, _sim is not null, // StartRide set _sim from this ride's bike
      _snap?.RaceStandings?.ToArray());
    if (ws?.Ramp is { } r) RaiseRamp(r); // ended the ride mid-test: the result must not be lost
    if (_cam.Target == _rider) _cam.Target = null;
    _rider?.QueueFree(); _rider = null; EndBots();
    SyncGhosts(null, 0);
    _hudLayer?.QueueFree(); _hudLayer = null; _hud = null;
    _ambient?.QueueFree(); _ambient = null; _bikeAudio?.QueueFree(); _bikeAudio = null;
    RideFinished?.Invoke(fin);
    return fin;
  }

  void RaiseRamp(RampResult r) { if (!_rampRaised) { _rampRaised = true; RampTestFinished?.Invoke(r); } }

  // A race's laps come from the race itself (exact, every lap); a free ride's from the lap events it produced.
  IReadOnlyList<LapRow> LapRows() => _race is { } r
    ? r.CompletedLaps.Select(l => new LapRow(l.Lap, l.TimeS, l.GhostTimeS, l.Lap == 1 && !_hadLap ? 0 : l.Rank)).ToArray()
    : _freeLaps.ToArray();

  void DevFinish() { // dev harness only: print the FIT path and quit
    if (FinishRide() is { } fin) GD.Print($"FIT: {fin.FitPath}");
    App.QuitQuietly(GetTree());
  }

  public override void _ExitTree() {
    if (_session is not null) RideShots.End(); // unfinished (quit): the shots stay with the partial
    try { _session?.Dispose(); } catch { }
    App.DisposeAll(_owned);
  }

  void RideFrame(double delta) {
    delta = Math.Min(delta, 0.1); // a hitch must not teleport the rider
    // Physics and distance use this capped, scaled delta; the race / lap clocks and the FIT use the wall clock (RideSession), so lap times
    // always match the saved ride. ponytail: with --time-scale (dev only) the rider covers distance k times faster than the clocks run.
    var t0 = Time.GetTicksUsec(); // the --perf log splits the ride frame: session, chunks, scene, HUD, audio
    var snap = _snap = _session!.Tick(delta);
    var t1 = Time.GetTicksUsec();
    _simTime += delta;
    _sumPW += snap.PowerW * delta; _sumT += delta; _lastDist = snap.DistanceM; _lastElapsed = snap.Elapsed;
    for (_secAcc += delta; _secAcc >= 1; _secAcc -= 1) _power1Hz.Add(snap.PowerW); // ride seconds, as the workout clock counts them
    if (snap.HeartRate is { } bpm) { _sumHrS += bpm * delta; _sumHrT += delta; }
    var t2 = Time.GetTicksUsec(); _streamer?.Update(snap.Position.E, snap.Position.N); var t3 = Time.GetTicksUsec();
    if (_netLife is not null) _traffic?.Ride(_session!.Cursor, snap.DistanceM); // the cars are placed against the rider's way in Traffic's frame
    if (_hudTurn is { } turn) _session!.Cursor.Choose(turn);
    if (Roam is not null && _session!.Cursor is { } rc && (rc.Goal?.Id, rc.Arrived?.Id) is var ga && ga != _roamLogged) { // each time the goal changes (and at the start)
      _roamLogged = ga; GD.Print($"[roam] from {Roam.From.Id} goal {ga.Item1 ?? "-"} arrived {ga.Item2 ?? "-"}");
    }
    if (_hudUTurnAtM is { } ut && snap.DistanceM >= ut) { _hudUTurnAtM = null; GD.Print($"[uturn] at {snap.DistanceM:0} m on {_session!.Cursor.EdgeId} dir {_session.Cursor.Dir}: {DoUTurn()} -> dir {_session.Cursor.Dir}, on route {_session.Cursor.OnRoute}"); }
    SteerRider(delta);
    PlaceRider(RiderPose(snap, delta), snap.GradePct); // RideSceneCamera.cs: the heading eased round corners
    _rider!.Apply(snap.CadenceRpm, snap.SpeedKmh / 3.6, delta);
    SyncGhosts(snap.Ghosts, delta);
    CameraFrame(snap, delta);
    ShowBots(snap, delta);
    var t4 = Time.GetTicksUsec();
    if (_hudBar) _hud!.ShowBar();
    _hud!.Update(snap);
    _gantry?.SetText(GantryBoard.Text(snap));
    var t5 = Time.GetTicksUsec();
    _bikeAudio!.Surface = RoadSurfaces.ForRoad((_track?.Graph ?? Roam!.Graph).Edges[_session!.Cursor.EdgeId].RoadName); // the tyres' sound follows the road
    _bikeAudio.Tick(snap, delta);
    AudioDirector.I?.RideArea(snap.Position.E, snap.Position.N, snap.DistanceM, delta); // the music follows the rider's London area
    if (_perf) _split = $"session {(t1 - t0) / 1000.0:0.0}, chunks {(t3 - t2) / 1000.0:0.0}, scene {(t2 - t1 + t4 - t3) / 1000.0:0.0}, HUD {(t5 - t4) / 1000.0:0.0}, audio {(Time.GetTicksUsec() - t5) / 1000.0:0.0}";
    if (snap.Workout?.Ramp is { } ramp) RaiseRamp(ramp);
    if (snap.LapCompleted is { } e && _race is null) _freeLaps.Add(new LapRow(e.Lap, e.TimeS, e.TimeS - e.DeltaVsPbS, e.DeltaVsPbS is null ? 0 : e.Rank));
    if (snap.Race is null && _session.Cursor.Finished) {
      if (ManualStart) RouteFinished?.Invoke(); else DevFinish();
      return;
    }
    if (snap.Race?.Result is { } res && !_raceRaised) { _raceRaised = true; RaceFinished?.Invoke(res, _race!.GhostLabel, LapRows()); }
    if (_junctionCheck && _session!.Cursor.Prompt is { Options.Count: > 1 } && _hud.Junction is { Visible: true }) { _junctionCheck = false; JunctionCheck(); }
    if (_inputCheck) { if (snap.Workout is { ElapsedS: > 2 }) { _inputCheck = false; InputCheck(); } }
    else if (_hudShot is not null && HudShotDue(snap, delta)) { SaveShot(_hudShot); DevFinish(); return; } // dev: --hud-shot <png> (see the header)
    if (Strip(snap, delta)) return; // dev --cam-strip (RideSceneCamera.cs)
    if (Shots(snap)) return; // dev --shots-at-m (RideSceneCamera.cs)
    if (!_autoLap) return;
    if (snap.Lap == 1 && snap.LapFraction >= _lapShots * 0.2) {
      var dir = ProjectSettings.GlobalizePath(Evidence);
      System.IO.Directory.CreateDirectory(dir);
      GetViewport().GetTexture().GetImage().SavePng(System.IO.Path.Combine(dir, $"task13-lap-{++_lapShots}.png"));
    }
    if (snap.Lap > 1 && _track is not null) { // never roaming: no laps
      GD.Print($"LAP1 sim time {_simTime:0.0} s ({_simTime / 60:0.00} min), length {_track.LengthM:0} m, avg {_track.LengthM / _simTime * 3.6:0.0} km/h, power {snap.PowerW} W");
      DevFinish();
    }
  }

  void SaveShot(string png) {
    System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(png))!);
    GetViewport().GetTexture().GetImage().SavePng(png);
    if (_streamer is { } st) GD.Print($"[world-check] chunks {st.Loads} loaded/{st.Unloads} unloaded, holes {st.Holes}; Palace scene children {st.GetNodeOrNull<PalaceDressing>("TheMall")?.GetChildCount() ?? 0}");
  }

  bool HudShotDue(RideSnapshot s, double dt) {
    if (_hudAtM is { } m) return s.DistanceM >= m && (_shotWait += dt) >= 0.3; // a moment for the HUD to catch up
    if (s.Workout is not { } w) {
      if (s.Roam is not null) return s.Elapsed.TotalSeconds >= _hudAt && (_shotWait += dt) >= _hudWait; // no lap: as a workout's
      if (!_hudLap) return s.LapFraction >= _hudFrac;
      _lapSeen |= s.LapCompleted is not null;
      return _lapSeen && (_shotWait += dt) >= _hudWait;
    }
    if (w.ElapsedS < _hudAt) return false;
    if (_hudPause) { if (_sim is not null) _sim.Watts = 0; if (!w.Paused) return false; }
    return (_shotWait += dt) >= _hudWait;
  }

  bool _junctionCheck; (string?, string?) _roamLogged = ("", ""); // roam: the goal and arrival last printed (unset: printed at the start)
  async void JunctionCheck() { // dev: --junction-check (see the header)
    async Task Frames(int n) { for (var i = 0; i < n; i++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); }
    async Task Key(Key k) { foreach (var down in new[] { true, false }) { Input.ParseInputEvent(new InputEventKey { Keycode = k, Pressed = down }); await Frames(2); } }
    async Task Tap(TurnChoice c) { // a real click at the button's centre, as a touch arrives (emulated as a mouse)
      var b = _hud!.Junction!.ButtonFor(c); var at = GetViewport().GetFinalTransform() * b.GetGlobalRect().GetCenter(); // window pixels (the UI is stretched)
      foreach (var down in new[] { true, false }) { Input.ParseInputEvent(new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = down, Position = at, GlobalPosition = at }); await Frames(2); }
    }
    string State() {
      var p = _session!.Cursor.Prompt;
      var shown = string.Join(", ", Enum.GetValues<TurnChoice>().Select(c => _hud!.Junction!.ButtonFor(c)).Where(b => b.Visible)
        .Select(b => $"[{b.Text}{(b.GetThemeStylebox("normal") is StyleBoxFlat f && f.BgColor == JunctionPrompt.Picked ? " *" : "")}]"));
      return $"at {p?.DistanceM:0} m from {p?.NodeId}: cursor takes {p?.Default}; buttons {shown} (* = filled: the rider's way)";
    }
    var shot = _hudShot; _hudShot = null;
    GD.Print("[junction-check] prompt: " + State());
    foreach (var button in new[] { BikeButton.Up, BikeButton.Down, BikeButton.Action }) {
      HandleBikeButton(button);
      GD.Print($"[junction-check] bike {button} goal {_session!.Cursor.Goal?.Id ?? "-"} -> " + State());
    }
    await Key(Godot.Key.Left); GD.Print("[junction-check] key Left -> " + State());
    await Tap(TurnChoice.Straight); GD.Print("[junction-check] tap straight-on -> " + State());
    await Tap(TurnChoice.Left); GD.Print("[junction-check] tap left (the same pooled button as before) -> " + State());
    await Key(Godot.Key.Up); GD.Print("[junction-check] key Up -> " + State());
    if (_session!.Cursor.Roaming) { // roam: tap a card (the first way with one), which sets the goal
      foreach (var c in Enum.GetValues<TurnChoice>()) {
        var k = _hud!.Junction!.CardFor(c, 0);
        if (!k.Visible || _session.Cursor.Prompt!.Options.First(o => o.Choice == c).Cards.FirstOrDefault() is not { } card) continue;
        var id = card.Destination.Id;
        var at = GetViewport().GetFinalTransform() * k.GetGlobalRect().GetCenter();
        foreach (var down in new[] { true, false }) { Input.ParseInputEvent(new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = down, Position = at, GlobalPosition = at }); await Frames(2); }
        GD.Print($"[junction-check] card {id} -> goal {_session.Cursor.Goal?.Id}"); break;
      }
    }
    if (shot is not null) SaveShot(shot);
    DevFinish();
  }

  async void InputCheck() {
    async Task Send(InputEvent e) { Input.ParseInputEvent(e); for (var i = 0; i < 3; i++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); }
    var shot = _hudShot; _hudShot = null;
    string State() => _snap?.Workout is { } w ? $"seg={w.SegmentIndex} intensity={w.IntensityPct} erg={_snap.ErgEnabled} complete={w.Complete} focus={GetViewport().GuiGetFocusOwner()?.Name ?? "none"}" : "no workout";
    GD.Print("[input] start: " + State());
    foreach (var button in new[] { BikeButton.Mode, BikeButton.Mode, BikeButton.Action }) {
      HandleBikeButton(button);
      for (int i = 0; i < 3; i++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
      GD.Print($"[input] bike {button}: {State()}");
    }
    // click first: a button that took focus would make Godot eat Tab (ui_focus_next) and re-press on Enter/Space
    async Task Click(Func<Button, bool> which) {
      var btn = _hud!.FindChildren("*", "Button", true, false).OfType<Button>().First(which);
      var at = GetViewport().GetFinalTransform() * btn.GetGlobalRect().GetCenter(); // window pixels (the UI is stretched)
      foreach (var down in new[] { true, false }) await Send(new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = down, Position = at, GlobalPosition = at });
      GD.Print($"[input] click {btn.Name} at {at} ({btn.Size.X}x{btn.Size.Y}): {State()}");
    }
    await Click(b => b.Name == "Tile_ERG" || b.Name == "Tile_End"); // ramp test: End only
    foreach (var k in new[] { Key.Tab, Key.Tab, Key.Enter, Key.Space, Key.Pagedown, Key.Minus, Key.Pageup, Key.Equal, Key.Pageup, Key.Equal }) {
      await Send(new InputEventKey { Keycode = k, Pressed = true }); await Send(new InputEventKey { Keycode = k, Pressed = false });
      GD.Print($"[input] {k}: {State()}");
    }
    await Click(b => b.Name == "Tile_Shot"); // the screenshot tile: its flash and toast (in the shot)
    if (shot is not null) SaveShot(shot);
    DevFinish();
  }

  void Look(Vector3 from, Vector3 at) {
    _cam.Position = from;
    _cam.LookAt(at, Vector3.Up);
    _yaw = _cam.Rotation.Y; _pitch = _cam.Rotation.X;
  }

  internal void HandleBikeButton(BikeButton button) {
    if (_hud is null || _session is null) return;
    if (button == BikeButton.Mode) {
      if (!WorkoutKey(Key.E)) _hud.BikeFeedback(_session.Workout?.Workout.IsRampTest == true ? "ERG locked for ramp test" : "ERG available in workouts");
    } else if (_hud.Junction?.Press(button) == true) {
      if (button == BikeButton.Action) _hud.BikeFeedback($"Goal · {_session.Cursor.Goal?.Name}");
    } else if (button == BikeButton.Action) _hud.Screenshot();
    else _hud.BikeFeedback(_session.Cursor.TurnsLocked ? "Turns locked" : "No junction ahead");
  }

  public override void _UnhandledInput(InputEvent e) {
    // Screenshot: F12, or Print Screen when Windows passes it on (only its release arrives, if anything does)
    if (_session is not null && e is InputEventKey { Echo: false } sk && (sk.Pressed ? sk.Keycode == Key.F12 : sk.Keycode == Key.Print)) {
      if (_hud is { } hud) hud.Screenshot(); else RideShots.Capture(GetViewport()); // the tile's path: the same toast
      GetViewport().SetInputAsHandled(); return;
    }
    if (_session is not null && e is InputEventKey { Pressed: true, Echo: false } k) {
      var step = k.ShiftPressed ? 50 : 10;
      if (k.Keycode == Key.Escape) { if (ManualStart) PauseRequested?.Invoke(); else DevFinish(); }
      else if (k.Keycode == Key.C) { ToggleCamera(); GetViewport().SetInputAsHandled(); } // RideSceneCamera.cs
      else if (k.Keycode == Key.G) { _hud?.ToggleGraph(); GetViewport().SetInputAsHandled(); }
      else if (k.Keycode == Key.R) { _hud?.ToggleRiders(); GetViewport().SetInputAsHandled(); }
      // ponytail: while a prompt shows, Up picks straight on rather than +10 sim watts (plan-mandated arrows; sim watts are a dev tool,
      // workout and ERG keys are untouched). Give the sim other keys if riders on the simulated bike miss it.
      else if (_hud?.JunctionKey(k.Keycode) == true) GetViewport().SetInputAsHandled(); // a junction prompt is showing
      else if (k.Keycode == Key.Down && !k.ShiftPressed && DoUTurn()) GetViewport().SetInputAsHandled(); // turn round where the rider is
      else if (_sim is not null && k.Keycode == Key.Up) _sim.Watts += step;
      else if (_sim is not null && k.Keycode == Key.Down) _sim.Watts = Math.Max(0, _sim.Watts - step);
      else if (_session.Workout is not null && WorkoutKey(k.Keycode)) GetViewport().SetInputAsHandled();
    }
    if (e is InputEventMouseMotion m && Input.IsMouseButtonPressed(MouseButton.Right)) { // window pixels: the stretched canvas's Relative shrinks with the window
      _yaw -= m.ScreenRelative.X * 0.003f;
      _pitch = Mathf.Clamp(_pitch - m.ScreenRelative.Y * 0.003f, -1.5f, 1.5f);
      _cam.Rotation = new Vector3(_pitch, _yaw, 0);
    }
  }

  // dev: --perf prints mean, median, 1 % low, the longest frame, GPU time and draw calls over seconds 4-12 of a ride (--perf-lap: to the
  // end of lap 1), then quits. Wall-clock frame times; the engine delta's 1 % low (smoothed to whole VSync intervals) is printed beside it.
  void Perf(double delta) {
    var now = Time.GetTicksUsec(); var dt = _perfLast == 0 ? 0 : (now - _perfLast) / 1e6; _perfLast = now;
    var gc = GC.CollectionCount(0); var gcs = gc - _perfGc; _perfGc = gc; // collections of any generation since the last frame
    var gc2 = GC.CollectionCount(2); var gcs2 = gc2 - _perfGc2; _perfGc2 = gc2;
    var pause = GC.GetTotalPauseDuration().TotalMilliseconds; var paused = pause - _perfPause; _perfPause = pause; // ms the GC stopped every managed thread
    _perfT += dt;
    var gpu = RenderingServer.ViewportGetMeasuredRenderTimeGpu(GetViewport().GetViewportRid()); // ms, a frame or two late
    if (_perfT > 4) { _perfN++; _perfDraw += RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalDrawCallsInFrame); _perfPrimitives += RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalPrimitivesInFrame); _perfCanvas += GetViewport().GetRenderInfo(Viewport.RenderInfoType.Canvas, Viewport.RenderInfo.DrawCallsInFrame); _perfDt.Add(dt); _perfEd.Add(delta / Engine.TimeScale); _perfGpu += gpu; _perfGpuMax = Math.Max(_perfGpuMax, gpu); }
    // A frame's dt runs from the previous frame's ride code through its render (and the frees and uploads it queued) to this frame's ride
    // code: so a slow one is logged with both frames' chunk work, the ride code's split (ms), the GCs between them and the wall clock.
    var chunks = _streamer?.FrameLog ?? "";
    if (_perfT > 4 && dt > 1 / 30.0) // kept and printed at the end: a print here would land in the next frame's time
      _perfLines.Add($"[perf] slow frame {dt * 1000:0.0} ms at {_perfT:0.0} s, {DateTime.Now:HH:mm:ss.fff}: ride frame {_rideMs:0.0} ms ({_split})"
        + $"{(chunks == "" ? "" : "; this frame " + chunks)}{(_prevChunks == "" ? "" : "; previous frame " + _prevChunks)}"
        + $"; all _Process {Performance.GetMonitor(Performance.Monitor.TimeProcess) * 1000:0.0} ms, physics {Performance.GetMonitor(Performance.Monitor.TimePhysicsProcess) * 1000:0.0} ms"
        + $", render CPU {RenderingServer.ViewportGetMeasuredRenderTimeCpu(GetViewport().GetViewportRid()):0.0} ms; GPU {gpu:0.0} ms; GCs {gcs} ({gcs2} full, paused {paused:0.0} ms, heap {GC.GetGCMemoryInfo().HeapSizeBytes >> 20} MB)");
    _prevChunks = chunks;
    if (_perfLap ? (_snap?.Lap ?? 1) <= 1 : _perfT <= 12) return;
    _perf = false; // once: the quit lands at the frame's end
    foreach (var l in _perfLines) GD.Print(l);
    if (_streamer is { } s) foreach (var e in s.Events) GD.Print("[chunks] " + e);
    GD.Print($"[perf] {_perfN / (_perfT - 4):0.0} fps, {_perfDraw / _perfN:0} draw calls/frame ({_perfCanvas / _perfN:0} of them 2D: the HUD), GPU {_perfGpu / _perfN:0.0} ms/frame (longest {_perfGpuMax:0.0}), {_perfT - 4:0} s, ride {_snap?.DistanceM:0} m on {_track?.RouteId ?? "roam"}");
    GD.Print($"[perf] {_perfPrimitives / _perfN:0} rendered primitives/frame (includes render passes)");
    _perfDt.Sort(); _perfEd.Sort(); // 1 % low = the frame rate 99 % of frames beat (the 99th-percentile frame time)
    GD.Print($"[perf] median {1 / _perfDt[_perfDt.Count / 2]:0.0} fps, 1% low {1 / _perfDt[(int)(_perfDt.Count * 0.99)]:0.0} fps (engine delta {1 / _perfEd[(int)(_perfEd.Count * 0.99)]:0.0} fps), max frame {_perfDt[^1] * 1000:0.0} ms,"
      + $" frames over 50 ms {_perfDt.Count(d => d > 0.05)}, over 33 ms {_perfDt.Count(d => d > 1 / 30.0)}, over {_perfDt.Count} frames");
    GD.Print($"[perf] GC: {GC.CollectionCount(0)} collections ({GC.CollectionCount(2)} full), {GC.GetTotalPauseDuration().TotalMilliseconds:0} ms paused in all, heap {GC.GetGCMemoryInfo().HeapSizeBytes >> 20} MB, {(System.Runtime.GCSettings.IsServerGC ? "server" : "workstation")} GC"
      + $" ({GC.GetConfigurationVariables().GetValueOrDefault("HeapCount")} heaps), peak working set {System.Diagnostics.Process.GetCurrentProcess().PeakWorkingSet64 >> 20} MB"
      + $" (now: GC committed {GC.GetGCMemoryInfo().TotalCommittedBytes >> 20} MB, Godot {(long)Performance.GetMonitor(Performance.Monitor.MemoryStatic) >> 20} MB, video {RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.VideoMemUsed) >> 20} MB)");
    if (_botsFrames > 0) GD.Print($"[perf] bots: {_botsSum / _botsFrames:0.0} alive on average, at most {_botsMax}");
    if (_streamer is { } st) GD.Print($"[perf] chunks: {st.Loads} loaded, {st.Unloads} unloaded, {st.GetChildCount()} nodes under the streamer, longest step {st.MaxStepMs:0.0} ms, most chunk work in a frame {st.MaxFrameMs:0.0} ms, longest free {st.MaxFreeMs:0.0} ms, frames on an unbuilt chunk {st.Holes}; objects {Performance.GetMonitor(Performance.Monitor.ObjectCount)}");
    App.QuitQuietly(GetTree());
  }

  bool WorkoutKey(Key k) {
    if (_snap?.Workout is not { Complete: false } ws) return false;
    switch (k) {
      case Key.Tab: // ramp test: only the free warm-up; one stray keypress must not end the test ([End test] takes two taps)
        if (!_session!.Workout!.Workout.IsRampTest || ws.Kind == SegmentKind.Free) _session.SkipBlock();
        return true;
      case Key.Pageup or Key.Plus or Key.Equal or Key.KpAdd: _session!.NudgeIntensity(5); return true; // "+" is Shift+= on UK/US keyboards
      case Key.Pagedown or Key.Minus or Key.KpSubtract: _session!.NudgeIntensity(-5); return true;
      case Key.E when !_session!.Workout!.Workout.IsRampTest: _session.ErgEnabled = !_session.ErgEnabled; return true; // the ERG tile's key
      default: return false;
    }
  }

  /// <summary>The U-turn tile and the Down key: turns the rider round on the road they are on (a road network, turns not locked).</summary>
  bool DoUTurn() => _streamer is not null && _session?.UTurn() == true;

  double _perfT, _perfDraw, _perfCanvas, _perfPrimitives, _rideMs, _perfGpu, _perfGpuMax, _perfPause; int _perfN, _perfGc, _perfGc2; bool _perf, _perfLap; ulong _perfLast; readonly List<double> _perfDt = new(), _perfEd = new();
  string _split = "", _prevChunks = ""; readonly List<string> _perfLines = new();

  public override void _Process(double delta) {
    if (_palaceView is not null && _perf) { Perf(delta); return; }
    if (_cameos is not null) { CameoFrame(); return; }
    if (_session is not null) {
      var t0 = Time.GetTicksUsec(); RideFrame(delta); _rideMs = (Time.GetTicksUsec() - t0) / 1000.0;
      if (_perf) Perf(delta);
      return;
    }
    var v = Vector3.Zero;
    if (Input.IsKeyPressed(Key.W)) v.Z -= 1;
    if (Input.IsKeyPressed(Key.S)) v.Z += 1;
    if (Input.IsKeyPressed(Key.A)) v.X -= 1;
    if (Input.IsKeyPressed(Key.D)) v.X += 1;
    if (Input.IsKeyPressed(Key.E)) v.Y += 1;
    if (Input.IsKeyPressed(Key.Q)) v.Y -= 1;
    var speed = Input.IsKeyPressed(Key.Shift) ? 200f : 30f;
    _cam.Position += _cam.GlobalTransform.Basis * v * speed * (float)delta;

    if (_shotPath is not null && ++_frames > 20) {
      System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(_shotPath))!);
      GetViewport().GetTexture().GetImage().SavePng(_shotPath);
      _shotPath = null;
      App.QuitQuietly(GetTree());
    }
  }
}
