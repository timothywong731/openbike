using System.Globalization;
using System.Text.Json;
using Godot;
using OpenBike.Core.Camera;
using OpenBike.Core.Devices;
using OpenBike.Core.Export;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Rides;
using OpenBike.Core.Session;
using OpenBike.Core.Sync;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;
using OpenBike.World;

namespace OpenBike;

// Start screen: a tab bar (Home, Routes, Workouts, Race; devices and profile chips) over the Home page's next-ride card; owns the ride flow
// (ride -> pause -> summary -> back).
// Dev flag: -- --e2e <evidence-dir>  scripted simulated run with screenshots (also --settings-path <f> --rides-dir <d> --workouts-dir <d> --sim, see App).
//   --workout <id> preselects a workout; --workout-xml <file.zwo> preselects one from a file without importing it.
//   Flags that save rides (--e2e, --e2e-workout, --e2e-race, --ride, --seed-ghost-rides) refuse to run without a --rides-dir under the temp folder.
//   --menu-shot <png> [--library [<id>]] [--library-cat <category>] [--import-zwo <file>]: screenshot of the menu or library (--library-cat:
//     that category's grid, e.g. Custom), then quit. --audio-world: with the
//     Audio & world card open (with --ride: opened from the ride menu); --audio-world mute then turns Music off and Effects to 0 with the
//     card's own controls and prints the bus levels before and after.
//     --race [laps]: the ghost race picker instead; --race-row <i> then taps opponent row i (0 = Personal best) and [Select] (shot: the menu);
//     --race-field <n> taps Race the bots with n riders and [Select]. --sim-watts <w>: the simulated bike's power (0: wait on the line).
//     --ride <s> --summary <General|Timeline|Power curve|all>: rides s seconds at a varied simulated power, ends the ride and shoots that tab of the
//     report (all: each tab as <png>-<tab>.png too). --ride <s> --clean-shot: the ride's frame with the HUD hidden (the menu backdrop's source).
//     --ride-shots <n>: presses F12 every 2 s of the ride, n times (screenshots).
//     --lap-ghosts: the menu with the Lap ghosts dropdown open. --routes: the route picker open, printing how long it took (--route-row <i>: then taps route i: the shot is the map with it picked;
//     --route-map-input: then drives the map with input events, see RouteMapInput). --ride <s>: then presses the ride button, prints the ghosts after s seconds (shot: the ride).
//   --seed-ghost-rides: writes a few rides on the route into --rides-dir (required: never the real Rides folder) for the race picker.
//   --e2e-workout <evidence-dir>: scripted workout + ramp-test run (see E2EWorkout).
//   --e2e-race <evidence-dir>: scripted ghost race + free-ride lap run (see E2ERace).
//   --menu-shot <png> --pairing: the pairing page (with --sim: live simulated readings). --profile: the profile card. --tab <Home|Routes|Workouts|Race>:
//     that tab of the start screen (--library, --routes and --race open their tab too).
//   --connections-shot <png>: screenshot of the Connections panel, then quit. With --sync-base <loopback url> (needs a --settings-path under
//     the temp folder; secrets and uploads live beside it) it first connects Strava and intervals.icu to that stub with dummy credentials.
//   --e2e-sync <evidence-dir>: scripted connect + upload + offline + GPX run against a built-in stub (see E2ESync). --allow-sim-uploads
//     (App; only with --sync-base) lets simulated rides upload.
//   --e2e-bots <evidence-dir>: scripted pace group + Race the bots run (see MainBots.cs).
//   --lane-check <report.json>: the lane-clear release gate (see LaneCheck); exits 1 when anything static stands in a route's lane.
//   --rich-materials / --no-rich-materials (any scene): rich materials (scanned surfaces, relief, light weathering; world/RichMaterials.cs,
//     docs/art/rich-materials-pilot.md) on or off whatever the Graphics preset (they come with Ultra); for comparison shots and perf runs.
//   --roam <destination-id>: selects Roam from that destination (destinations.json) once the ranking is built (exits 1 if it can't be).
//     With --ride <s> (and no --menu-shot) it rides it on the simulated bike for s seconds, then ends the ride and quits; RideScene prints
//     a [roam] line each time the goal changes, and its --hud-shot, --hud-at-m and --hud-turn work (see RideScene).
//     With --menu-shot: --roam-map-zoom <destination-id> wheels the roam map in 8 notches over that pin; --roam-map-pick <destination-id>
//     then clicks that pin (the shot shows it picked, and the [menu-shot] line the saved start and the list's text). --roam-map-keys <LR…>
//     then presses Left (L) and Right (R) in turn as ui_left/ui_right actions; --roam-map-group taps the first numbered pin (it zooms in).
public partial class Main : Control {
  public const string NotFoundText = "Not found — it may be connected to another app or phone (Wattbike Hub, Garmin Connect…). Close that app or turn off the phone's Bluetooth.";

  Control _menu = null!, _toasts = null!, _picker = null!;
  Button _rideBtn = null!;
  CheckButton _simToggle = null!;
  SpinBox _weight = null!, _height = null!, _ftp = null!;
  HSlider _diff = null!; Label _diffVal = null!;
  OptionButton _lapGhosts = null!;

  // picker
  Label _pickTitle = null!, _pickStatus = null!; VBoxContainer _pickList = null!; CheckButton _showAll = null!;
  CancellationTokenSource? _scanCts; bool _pickingBike;
  readonly Dictionary<ulong, DiscoveredDevice> _found = new();

  // workouts
  WorkoutLibraryView _library = null!; WorkoutEntry? _workout;
  Button _freeBtn = null!, _workoutsBtn = null!, _raceBtn = null!; Control _chip = null!; WorkoutGraph _chipGraph = null!; Label _chipName = null!, _chipMeta = null!;

  // ghost race (excludes a workout)
  RacePicker _racePicker = null!; RaceSetup? _race;
  BotPicker _rideWith = null!; // free rides and workouts: none, a pace group or company

  // the route every ride type rides
  RoutePicker _routePicker = null!;

  // roam: no route, from a destination (excludes a workout and a race)
  string? _roamDevId; string? RoamFromId => _roamDevId ?? App.I.Settings.RoamFromId; // dev --roam: this run only, never saved
  bool _roam; Button _roamBtn = null!; OptionButton _roamFrom = null!; Control _roamBox = null!, _changeRoute = null!, _exportGpx = null!;
  RoamMap _roamMap = null!; Control _roamMapFrame = null!, _rideWithBox = null!; bool _roamMapLoading;

  ConnectionsView _connections = null!;
  PairingView _pairing = null!;

  // ride flow
  RideScene? _ride; PauseMenu? _pause; RideSummary? _summary; RampResultDialog? _rampDialog; RaceResultDialog? _raceDialog;

  public override void _Ready() {
    if (App.I.Relaunching) { SetProcess(false); return; } // App is restarting on the Graphics preset's renderer
    Theme = Ui.Theme;
    BuildMenu(); AudioDirector.I?.SetMusicContext(MusicContext.Menu);
    AddChild(new MenuFlyover()); // the drone flight behind every menu background; it lets go when a RideScene comes in (h-drone)
    _library = new WorkoutLibraryView(); _library.Selected += SetWorkout; _library.Start += e => { SetWorkout(e); StartRide(); }; _library.Message += Toast;
    AddChild(_library); AsTab(_library, "Workouts");
    _racePicker = new RacePicker(); _racePicker.Selected += SetRace; _racePicker.Message += Toast; AddChild(_racePicker); AsTab(_racePicker, "Race");
    _routePicker = new RoutePicker(); _routePicker.Selected += RouteChanged; AddChild(_routePicker); AsTab(_routePicker, "Routes");
    BuildProfile();
    _pairing = new PairingView(); _pairing.Search += OpenPicker; _pairing.Ride += () => { _pairing.Close(); StartRide(); }; AddChild(_pairing);
    _simToggle = _pairing.SimToggle;
    BuildPicker(); // the scan list opens over the pairing page
    var connLayer = new CanvasLayer { Layer = 25 }; AddChild(connLayer); // above the ride summary (20): its rows open it too
    _connections = new ConnectionsView { Theme = Ui.Theme }; _connections.Message += Toast; connLayer.AddChild(_connections);
    var toastLayer = new CanvasLayer { Layer = 30 }; AddChild(toastLayer); // above the HUD, the summary and Connections, so every toast is readable
    _toasts = new VBoxContainer { Theme = Ui.Theme, MouseFilter = MouseFilterEnum.Ignore, CustomMinimumSize = new Vector2(700, 0) };
    _toasts.SetAnchorsPreset(LayoutPreset.CenterTop); _toasts.Position = new Vector2(-350, 12);
    toastLayer.AddChild(_toasts);
    foreach (var (text, err) in App.I.Startup) Toast(text, err);
    var args = OS.GetCmdlineUserArgs();
    if (args.Contains("--seed-ghost-rides")) SeedGhostRides(args, App.I.Settings.UseSimulatedBike);
    if (App.Arg(args, "--workout") is { } wid) { if (App.I.Workouts.FirstOrDefault(e => e.Id == wid) is { } we) SetWorkout(we); else Toast($"No workout '{wid}'", true); }
    if (App.Arg(args, "--workout-xml") is { } xml)
      try { SetWorkout(new WorkoutEntry("xml", ZwoParser.Parse(System.IO.File.ReadAllText(xml)), false)); }
      catch (Exception e) { Toast($"Couldn't read {xml}: {e.Message}", true); }
    if (Array.IndexOf(args, "--menu-shot") is var j and >= 0 && j + 1 < args.Length) _ = MenuShot(args[j + 1], args);
    if (Array.IndexOf(args, "--credits-shot") is var k and >= 0 && k + 1 < args.Length) _ = CreditsShot(args[k + 1]);
    if (App.Arg(args, "--connections-shot") is { } cs) _ = ConnectionsShot(cs);
    if (Array.IndexOf(args, "--e2e") is var i and >= 0 && i + 1 < args.Length) _ = E2E(args[i + 1]);
    if (App.Arg(args, "--e2e-workout") is { } ew) _ = E2EWorkout(ew, args);
    if (App.Arg(args, "--e2e-race") is { } er) _ = E2ERace(er, args);
    if (App.Arg(args, "--e2e-sync") is { } es) _ = E2ESync(es, args);
    if (App.Arg(args, "--e2e-bots") is { } eb) _ = E2EBots(eb, args);
    if (App.Arg(args, "--lane-check") is { } lc) _ = LaneCheck.Run(this, lc);
    if (App.Arg(args, "--roam") is { } roamId) _ = RoamDev(roamId, args);
    if (args.Length == 0 && !OS.HasFeature("editor")) _ = CheckForUpdate();
  }

  // ---------- layout ----------
  public const float BarH = 64;
  /// <summary>The start screen's tabs: Home, and the route, workout and race pickers as pages under the bar.</summary>
  public TabState Tabs { get; } = new("Home", "Routes", "Workouts", "Race");
  Ui.StatusDot _bikeDot = null!, _hrDot = null!; Button _profileChip = null!, _pairBtn = null!; Label _routeName = null!, _routeKind = null!;
  RouteThumb _thumb = null!; Control _profilePanel = null!, _heroCard = null!; Label _routeEta = null!, _modeInfo = null!; HBoxContainer _routeStats = null!;
  static readonly string[] GhostNames = ["Personal best", "Most recent", "Both", "Off"]; // GhostReplay order

  /// <summary>The start screen, laid out as the genre's best-known app lays out its home: a translucent top bar (the app icon and
  /// wordmark, the tabs in capitals with the open one a white pill, and status chips on the right: the trainer's and heart-rate sensor's
  /// link dots, and FTP and weight) over the Home page: one hero card for the next ride (the route's shape and elevation, its name in the
  /// heavy face, distance, climb and lap time with icons, the ride type, Ride with, the workout chip and the big orange Ride pill) and the
  /// Audio &amp; world, Connections and Credits buttons. All on the blurred London backdrop. The profile fields sit behind the FTP chip.</summary>
  void BuildMenu() {
    _menu = new Control(); _menu.SetAnchorsPreset(LayoutPreset.FullRect); AddChild(_menu);
    _menu.AddChild(Ui.Background());
    var col = new VBoxContainer(); col.SetAnchorsPreset(LayoutPreset.FullRect); col.AddThemeConstantOverride("separation", 0); _menu.AddChild(col);

    var bar = new PanelContainer { CustomMinimumSize = new Vector2(0, BarH) };
    bar.AddThemeStyleboxOverride("panel", Ui.Flat(new Color(0.047f, 0.086f, 0.149f, 0.78f), 0, 16, 0));
    var bh = new HBoxContainer(); bh.AddThemeConstantOverride("separation", 10); bar.AddChild(bh);
    var icon = new TextureRect { Texture = GD.Load<Texture2D>("res://assets/brand/icon-256.png"), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
      StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered, CustomMinimumSize = new Vector2(42, 42), SizeFlagsVertical = SizeFlags.ShrinkCenter };
    bh.AddChild(icon);
    var mark = Ui.Label("OpenBike", "Heavy"); mark.AddThemeFontSizeOverride("font_size", 28); mark.VerticalAlignment = VerticalAlignment.Center; bh.AddChild(mark);
    bh.AddChild(new Control { CustomMinimumSize = new Vector2(14, 0) });
    var tabs = Ui.TabButtons(Tabs, pill: true, minW: 116); tabs.SizeFlagsVertical = SizeFlags.ShrinkCenter; bh.AddChild(tabs);
    bh.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    var dev = Chip("Devices", () => _pairing.Open(), 214);
    var dh = (HBoxContainer)dev.GetChild(0);
    _bikeDot = new Ui.StatusDot(); dh.AddChild(_bikeDot); dh.AddChild(Ui.Label("Trainer"));
    dh.AddChild(new Control { CustomMinimumSize = new Vector2(4, 0) });
    _hrDot = new Ui.StatusDot(); dh.AddChild(_hrDot); dh.AddChild(Ui.Label("HR"));
    bh.AddChild(dev);
    _profileChip = Chip("Profile", ShowProfile, 0); bh.AddChild(_profileChip);
    col.AddChild(bar);
    Tabs.Changed += TabChanged;

    var margin = new MarginContainer { SizeFlagsVertical = SizeFlags.ExpandFill };
    foreach (var (side, v) in new[] { ("left", 32), ("right", 32), ("top", 24), ("bottom", 20) }) margin.AddThemeConstantOverride("margin_" + side, v);
    col.AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 16); margin.AddChild(page);

    // the hero card: the next ride
    var hero = new HBoxContainer(); hero.AddThemeConstantOverride("separation", 28);
    _thumb = new RouteThumb { CustomMinimumSize = new Vector2(340, 0) }; hero.AddChild(_thumb);
    hero.AddChild(_roamMapFrame = RoamMapFrame());
    var info = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; info.AddThemeConstantOverride("separation", 10); hero.AddChild(info);
    info.AddChild(Ui.Label("NEXT RIDE", "Cap"));
    _routeName = Ui.Title("", 40); _routeName.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; _routeName.CustomMinimumSize = new Vector2(10, 0); info.AddChild(_routeName);
    _roamBox = new VBoxContainer { Visible = false }; _roamBox.AddThemeConstantOverride("separation", 6); info.AddChild(_roamBox);
    _roamBox.AddChild(Ui.Label("ROAM FROM", "Cap"));
    _roamFrom = new OptionButton { CustomMinimumSize = new Vector2(460, Ui.MinTap), FocusMode = FocusModeEnum.None, SizeFlagsHorizontal = SizeFlags.ShrinkBegin };
    _roamFrom.ItemSelected += i => PickRoam(_roamFrom.GetItemMetadata((int)i).AsString());
    _roamBox.AddChild(_roamFrom);
    _routeStats = new HBoxContainer(); _routeStats.AddThemeConstantOverride("separation", 26); info.AddChild(_routeStats);
    var er = new HBoxContainer(); er.AddThemeConstantOverride("separation", 10); info.AddChild(er);
    _routeKind = Ui.Label("", "Small", Ui.Navy); _routeKind.SizeFlagsVertical = SizeFlags.ShrinkCenter;
    _routeKind.AddThemeStyleboxOverride("normal", Ui.Flat(Ui.Blue.Lightened(0.35f), 10, 10, 1)); er.AddChild(_routeKind);
    _routeEta = Ui.Label("", "Unit"); _routeEta.SizeFlagsVertical = SizeFlags.ShrinkCenter; _routeEta.SizeFlagsHorizontal = SizeFlags.ExpandFill; er.AddChild(_routeEta);
    er.AddChild(_changeRoute = Ui.Button("Change route", () => Tabs.Select("Routes"), minW: 170));
    er.AddChild(_exportGpx = Ui.Button("Export GPX", ExportGpx, minW: 150));
    info.AddChild(new Control { CustomMinimumSize = new Vector2(0, 4) });
    info.AddChild(Ui.Label("RIDE TYPE", "Cap"));

    // ride type (pick the workout first, then ride)
    var type = new HBoxContainer(); type.AddThemeConstantOverride("separation", 10);
    _freeBtn = Ui.Button("Free ride", () => SetWorkout(null), minW: 120, minH: 52); _freeBtn.SizeFlagsVertical = SizeFlags.ShrinkEnd; type.AddChild(_freeBtn);
    _workoutsBtn = Ui.Button("Workout", () => Tabs.Select("Workouts"), minW: 120, minH: 52); _workoutsBtn.SizeFlagsVertical = SizeFlags.ShrinkEnd; type.AddChild(_workoutsBtn);
    _raceBtn = Ui.Button("Race", () => Tabs.Select("Race"), minW: 120, minH: 52); _raceBtn.SizeFlagsVertical = SizeFlags.ShrinkEnd; type.AddChild(_raceBtn);
    _roamBtn = Ui.Button("Roam", () => SetRide(null, null, roam: true), minW: 120, minH: 52); _roamBtn.SizeFlagsVertical = SizeFlags.ShrinkEnd; type.AddChild(_roamBtn);
    _roamBtn.Disabled = true; _roamBtn.TooltipText = "Roam needs the London map's destinations (they load just after start-up)"; // FillRoam enables it
    type.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    var rw = _rideWithBox = new VBoxContainer { SizeFlagsVertical = SizeFlags.ShrinkEnd }; rw.AddThemeConstantOverride("separation", 2);
    rw.AddChild(Ui.Label("RIDE WITH", "Cap")); rw.AddChild(_rideWith = new BotPicker()); type.AddChild(rw);
    info.AddChild(type);
    var chip = new HBoxContainer(); chip.AddThemeConstantOverride("separation", 14);
    _chipGraph = new WorkoutGraph { CustomMinimumSize = new Vector2(150, 44), SizeFlagsVertical = SizeFlags.ShrinkCenter }; chip.AddChild(_chipGraph);
    var cv = new VBoxContainer { SizeFlagsVertical = SizeFlags.ShrinkCenter, SizeFlagsHorizontal = SizeFlags.ExpandFill }; chip.AddChild(cv);
    _chipName = Ui.Label("", "Heavy"); _chipName.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; _chipName.CustomMinimumSize = new Vector2(10, 0); cv.AddChild(_chipName);
    _chipMeta = Ui.Label("", "Unit"); cv.AddChild(_chipMeta);
    var clear = Ui.Button("×", () => SetWorkout(null), minW: Ui.MinTap); clear.TooltipText = "Clear workout (free ride)"; chip.AddChild(clear);
    _chip = new PanelContainer(); _chip.AddThemeStyleboxOverride("panel", Ui.Flat(new Color(1, 1, 1, 0.06f), 14, 14, 6)); _chip.AddChild(chip); _chip.Visible = false; info.AddChild(_chip);
    _modeInfo = Ui.Label("", "Num", new Color(1, 1, 1, 0.8f), wrap: true); _modeInfo.MaxLinesVisible = 3; _modeInfo.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; info.AddChild(_modeInfo);
    info.AddChild(new Control { SizeFlagsVertical = SizeFlags.ExpandFill });
    var go = new HBoxContainer(); go.AddThemeConstantOverride("separation", 12); info.AddChild(go);
    _rideBtn = Ui.Hero(RideText(), StartRide, minW: 0, minH: 76); _rideBtn.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    _rideBtn.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; _rideBtn.ClipText = true; go.AddChild(_rideBtn);
    _pairBtn = Ui.Button("Pair devices", () => _pairing.Open(), minW: 190, minH: 76, sfx: ""); go.AddChild(_pairBtn);
    _heroCard = Ui.Card(hero);
    var heroBox = new CenterContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; heroBox.AddChild(_heroCard); page.AddChild(heroBox);
    Resized += FitHero; FitHero();

    var foot = new HBoxContainer(); foot.AddThemeConstantOverride("separation", 12);
    var tag = Ui.Label("Indoor cycling in London for your Wattbike Atom", "Heavy", new Color(1, 1, 1, 0.9f)); tag.AddThemeFontSizeOverride("font_size", 20);
    tag.SizeFlagsHorizontal = SizeFlags.ExpandFill; tag.VerticalAlignment = VerticalAlignment.Center;
    tag.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; foot.AddChild(tag);
    var version = typeof(Main).Assembly.GetName().Version!.ToString(3);
    var about = Ui.Button($"v{version}", () => {
      var content = new VBoxContainer();
      content.AddThemeConstantOverride("separation", 16);
      content.AddChild(Ui.Label($"Version {version}  ·  Windows x64", "Heavy"));
      content.AddChild(Ui.Label($"Godot {Engine.GetVersionInfo()["string"]}", "Unit"));
      var dialog = Ui.Dimmed(Ui.Modal(Ui.Title("OpenBike"), content));
      content.AddChild(Ui.Button("Close", dialog.QueueFree, minW: 200));
      AddChild(dialog);
    }, minW: 110);
    about.TooltipText = "About OpenBike";
    foot.AddChild(about);
    foot.AddChild(Ui.Button("Audio & world", ShowAudioWorld, minW: 180, sfx: "")); // these open cards: ui_open alone
    foot.AddChild(Ui.Button("Connections", () => _connections.Open(), minW: 160, sfx: ""));
    foot.AddChild(Ui.Button("Credits", ShowCredits, minW: 120, sfx: ""));
    page.AddChild(foot);
    Ui.Mark(_freeBtn, true);
    ShowRoute(); ShowProfileChip(); ShowMode();
    UpdateRideButton();
  }

  /// <summary>The next-ride card fills the page at 1280x720 and stops growing at 1440x640, centred, on a bigger screen.</summary>
  void FitHero() => _heroCard.CustomMinimumSize = new Vector2(Math.Min(Size.X - 64, 1440), Math.Min(Size.Y - BarH - 44 - 16 - 48, 640));

  /// <summary>A rounded chip in the top bar (the devices and profile buttons): an HBox inside for its content, or plain text.</summary>
  static Button Chip(string text, Action onPress, int minW) {
    var b = Ui.Button(minW > 0 ? "" : text, onPress, minW: minW, minH: 44, sfx: ""); b.SizeFlagsVertical = SizeFlags.ShrinkCenter; // both open a card: its ui_open is the sound
    var st = Ui.Flat(new Color(1, 1, 1, 0.1f), 22, 16, 4); var hv = Ui.Flat(new Color(1, 1, 1, 0.2f), 22, 16, 4);
    b.AddThemeStyleboxOverride("normal", st); b.AddThemeStyleboxOverride("hover", hv); b.AddThemeStyleboxOverride("pressed", hv);
    if (minW > 0) {
      var h = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore, Alignment = BoxContainer.AlignmentMode.Center }; h.AddThemeConstantOverride("separation", 6);
      h.SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect); b.AddChild(h);
    }
    return b;
  }

  /// <summary>Picks up the selected route: the hero card's shape, name, numbers (distance, climb, lap time at the endurance pace) and kind.</summary>
  void ShowRoute() {
    var t = App.I.Route();
    _routeName.Text = t.Name; _thumb.Set(t);
    var p = App.I.Settings.Profile; var watts = p.FtpW * RoutePicker.PacePct / 100;
    _pc ??= Core.Physics.PhysicsConstants.Parse(Godot.FileAccess.GetFileAsString("res://physics.json"));
    var eta = RouteMapModel.EstimateTimeS(t, p.WeightKg, watts, _pc);
    foreach (var c in _routeStats.GetChildren()) { _routeStats.RemoveChild(c); c.QueueFree(); }
    var inv = CultureInfo.InvariantCulture;
    _routeStats.AddChild(Ui.Stat(Glyph.Kind.Road, (t.LengthM / 1000).ToString("0.0", inv), "km", 34));
    _routeStats.AddChild(Ui.Stat(Glyph.Kind.Climb, t.TotalClimbM.ToString("0", inv), "m climb", 34));
    if (double.IsFinite(eta)) _routeStats.AddChild(Ui.Stat(Glyph.Kind.Clock, Math.Round(eta / 60).ToString("0", inv), t.Plan.Loop ? "min a lap" : "min", 34));
    _routeEta.Text = double.IsFinite(eta) ? string.Create(inv, $"Estimated time at {watts:0} W, {RoutePicker.PacePct:0}% of FTP") : "";
    ShowRoam();
  }

  /// <summary>Roam has no route: the card shows ROAM FROM and its destination in place of the route's shape, name, numbers and buttons.</summary>
  void ShowRoam() {
    _thumb.Visible = _routeName.Visible = _routeStats.Visible = _routeEta.Visible = _changeRoute.Visible = _exportGpx.Visible = !_roam;
    _roamBox.Visible = _roamMapFrame.Visible = _roam;
    _rideWithBox.Visible = !_roam; // roam rides alone: its room goes to the map
    _routeKind.GetParent<Control>().Visible = !_roam; // roam: the map and cameo row say it, and 720 p has no room for the chip
    _routeKind.Text = _roam ? "ROAM" : !App.I.Route().Plan.Loop ? "POINT TO POINT" : RouteMapModel.UTurns(App.I.Route()).Length > 0 ? "OUT AND BACK" : "LOOP";
  }

  /// <summary>The ranking is ready: ROAM FROM lists every reachable destination by name, with the saved one picked, and Roam can be chosen.</summary>
  void FillRoam() {
    var from = App.I.Roam(RoamFromId)?.From; _roamFrom.Clear();
    foreach (var d in App.I.Ranking!.Reachable.OrderBy(d => d.Name)) {
      _roamFrom.AddItem(d.Name); _roamFrom.SetItemMetadata(_roamFrom.ItemCount - 1, d.Id);
      if (d == from) _roamFrom.Selected = _roamFrom.ItemCount - 1;
    }
    _roamBtn.Disabled = false; _roamBtn.TooltipText = "";
    if (!_roamMapLoading) _ = LoadRoamMap(); else _roamMap.SelectPin(from?.Id);
    FillRoamCards(); // MainRoamCards.cs
  }

  /// <summary>The roam start map in a rounded frame, where the route's shape is for a route (shown in roam only).</summary>
  Control RoamMapFrame() {
    _roamMap = new RoamMap();
    _roamMap.PinPicked += PickRoam;
    var frame = new PanelContainer { CustomMinimumSize = new Vector2(340, 0), SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsStretchRatio = 1.4f, Visible = false, ClipChildren = ClipChildrenMode.AndDraw }; // the shape's room, and most of the spare
    frame.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = RouteMap.Land, CornerRadiusTopLeft = 10, CornerRadiusTopRight = 10, CornerRadiusBottomLeft = 10, CornerRadiusBottomRight = 10 });
    frame.AddChild(_roamMap);
    return frame;
  }

  /// <summary>The map's data (the route picker's, read off the main thread at startup) and the reachable destinations as its pins, once.</summary>
  async Task LoadRoamMap() {
    _roamMapLoading = true;
    try {
      var (model, ctx) = await _routePicker.MapData;
      var layers = await Task.Run(() => {
        try { return (RouteMap.Prepare(model, ctx), ctx); }
        catch (Exception e) { GD.PushError($"The roam map's context failed, drawing the roads alone: {e}"); return (RouteMap.Prepare(model, MapOverview.Empty), MapOverview.Empty); }
      });
      _roamMap.SetData(layers.Item1, layers.Item2, App.I.Ranking!.Reachable);
      _roamMap.SelectPin(App.I.Roam(RoamFromId)?.From.Id);
    } catch (Exception e) { GD.PushError($"The roam map failed to load: {e}"); _roamMapLoading = false; }
  }

  /// <summary>A roam start picked in the list or on the map: saved, and the other of the two shows it.</summary>
  void PickRoam(string id) {
    _roamDevId = null; App.I.SetRoamFrom(id);
    for (var i = 0; i < _roamFrom.ItemCount; i++) if (_roamFrom.GetItemMetadata(i).AsString() == id) _roamFrom.Selected = i;
    _roamMap.SelectPin(id);
    if (_ride is null) _rideBtn.Text = RideText();
    MarkRoamCards();
  }
  Core.Physics.PhysicsConstants? _pc;

  /// <summary>One line on what the chosen ride type will do: a free ride's lap ghosts, the workout's description, the race.</summary>
  void ShowMode() {
    _modeInfo.Text = _roam ? "No laps or ghosts: pick a way at each junction and ride to its destination." // one line, so the map and cameo row fit 720 p
      : _race is { } r ? (r.Bots > 0 ? $"A mass start against {r.Bots - 1} computer riders over {RacePicker.Laps(r.Laps)}." : r.Opponent is null
        ? $"No ghost yet over {RacePicker.Laps(r.Laps)}: this ride sets your PB." : $"Ridden alone against your ghost over {RacePicker.Laps(r.Laps)}.")
      : _workout is { Workout: var w } ? w.Description
      : !App.I.Route().Plan.Loop ? "Point to point. The ride saves when you reach the finish."
      : $"Ride at your own pace. Lap ghosts: {GhostNames[(int)GhostReplays.Parse(App.I.Settings.GhostReplay)]} (change it in your profile).";
  }

  void ShowProfileChip() { var p = App.I.Settings.Profile; _profileChip.Text = string.Create(CultureInfo.InvariantCulture, $"FTP {p.FtpW} W · {p.WeightKg:0.#} kg"); }

  /// <summary>A tab was opened: its picker shows as a page under the bar (Home closes them). A picker that closes itself (Close, Esc,
  /// a pick) takes the bar back to Home, and one opened directly selects its tab (SyncTab).</summary>
  void TabChanged(string tab) {
    foreach (var (page, t) in TabPages()) if (t != tab && page.Visible) CloseTab(t);
    if (tab == "Routes" && !_routePicker.Visible) _routePicker.Open();
    if (tab == "Workouts" && !_library.Visible) _library.Open(_workout?.Id);
    if (tab == "Race" && !_racePicker.Visible) _racePicker.Open(_race);
  }

  IEnumerable<(Control Page, string Tab)> TabPages() => [(_routePicker, "Routes"), (_library, "Workouts"), (_racePicker, "Race")];

  void CloseTab(string tab) { if (tab == "Routes") _routePicker.Close(); else if (tab == "Workouts") _library.Close(); else if (tab == "Race") _racePicker.Close(); }

  /// <summary>The picker sits under the tab bar and keeps the bar's tab in step with it.</summary>
  void AsTab(Control page, string tab) {
    page.OffsetTop = BarH;
    page.VisibilityChanged += () => { if (page.Visible) Tabs.Select(tab); else if (Tabs.Current == tab) Tabs.Select("Home"); };
  }

  public override void _UnhandledInput(InputEvent e) { // Ctrl+Tab / Ctrl+Shift+Tab step through the start screen's tabs
    // Roam on Home: Left/Right (keys or D-pad) step the start through the map's pins that way.
    if (_roam && _ride is null && (e.IsActionPressed("ui_left", true) || e.IsActionPressed("ui_right", true)) && _menu.Visible && Tabs.Current == "Home"
        && !_picker.Visible && !_pairing.Visible && !_profilePanel.Visible) {
      if (_roamMap.Step(e.IsActionPressed("ui_left", true) ? -1 : 1) is { } id) PickRoam(id);
      GetViewport().SetInputAsHandled(); return;
    }
    if (e is not InputEventKey { Pressed: true, Keycode: Key.Tab, CtrlPressed: true } k || !_menu.Visible || _picker.Visible || _pairing.Visible || _profilePanel.Visible) return;
    if (k.ShiftPressed) Tabs.Prev(); else Tabs.Next();
    GetViewport().SetInputAsHandled();
  }

  /// <summary>The profile card behind the top bar's chip: weight, height, FTP, trainer difficulty and lap ghosts, saved as they change.</summary>
  void BuildProfile() {
    var prof = new VBoxContainer { CustomMinimumSize = new Vector2(620, 0) }; prof.AddThemeConstantOverride("separation", 14);
    var p = App.I.Settings.Profile;
    _weight = Spin(prof, "Weight (kg)", 30, 200, 0.5, p.WeightKg);
    _height = Spin(prof, "Height (cm)", 100, 230, 1, p.HeightCm);
    _ftp = Spin(prof, "FTP (W)", 50, 600, 1, p.FtpW);
    var dr = new HBoxContainer(); dr.AddThemeConstantOverride("separation", 12);
    dr.AddChild(Ui_Label("Trainer difficulty", 180));
    _diff = new HSlider { MinValue = 0, MaxValue = 100, Step = 1, Value = p.TrainerDifficultyPct, SizeFlagsHorizontal = SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, Ui.MinTap) };
    _diffVal = Ui.Label($"{p.TrainerDifficultyPct:0}%"); _diffVal.CustomMinimumSize = new Vector2(52, 0); _diffVal.HorizontalAlignment = HorizontalAlignment.Right;
    _diff.ValueChanged += _ => ProfileChanged();
    dr.AddChild(_diff); dr.AddChild(_diffVal);
    prof.AddChild(dr);
    prof.AddChild(Ui.Label("0 = flat feel everywhere, 100 = full resistance on climbs.", "Unit", wrap: true));
    var lg = new HBoxContainer(); lg.AddThemeConstantOverride("separation", 12);
    lg.AddChild(Ui_Label("Lap ghosts", 180));
    _lapGhosts = new OptionButton { SizeFlagsHorizontal = SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, Ui.MinTap), FocusMode = FocusModeEnum.None };
    foreach (var name in GhostNames) _lapGhosts.AddItem(name);
    _lapGhosts.Selected = (int)GhostReplays.Parse(App.I.Settings.GhostReplay);
    _lapGhosts.ItemSelected += i => { App.I.SetGhostReplay((GhostReplay)(int)i); ShowMode(); };
    lg.AddChild(_lapGhosts);
    prof.AddChild(lg);
    var close = new CenterContainer(); close.AddChild(Ui.Button("Close", () => _profilePanel.Visible = false, minW: 200)); prof.AddChild(close);
    _profilePanel = Ui.Dimmed(Ui.Modal(Ui.Title("Profile"), prof)); _profilePanel.Visible = false; AddChild(_profilePanel);
  }

  void ShowProfile() { _profilePanel.Visible = true; Ui.Sfx("ui_open"); }

  string RideText() => _roam ? $"Roam from {App.I.Roam(RoamFromId)?.From.Name}" : _race is { } r ? RaceText(r) : _workout is not { Workout: var w } ? $"Ride {App.I.Route().Name}" : w.IsRampTest ? "Start ramp test" : $"Ride workout: {w.Name}";

  /// <summary>A route was picked: the buttons follow, and a ghost race is re-resolved against the new route's rides.</summary>
  void RouteChanged() {
    if (_roam) SetRide(null, null); // a route picked on the Routes tab leaves roam
    ShowRoute();
    if (_ride is null) _rideBtn.Text = RideText();
    if (_race is not null) RefreshRace();
  }
  static string RaceText(RaceSetup r) => r.Bots > 0 ? RacePicker.BotsText(r) : r.Opponent is not { } o ? $"Ride {RacePicker.Laps(r.Laps)} to set a PB"
    : r.Label == "PB" ? $"Race your PB · {RacePicker.Laps(r.Laps)}" : $"Race {RacePicker.Day(o.StartUtc)} ride · {RacePicker.Laps(r.Laps)}";

  /// <summary>Chooses the workout for the next ride (null = free ride) and updates the chip and ride button. Clears a ghost race.</summary>
  void SetWorkout(WorkoutEntry? e) => SetRide(e, null);
  /// <summary>Chooses a ghost race for the next ride (null = free ride). Clears a workout.</summary>
  void SetRace(RaceSetup? r) => SetRide(null, r);

  /// <param name="roam">Roam (with no workout or race): clears both.</param>
  void SetRide(WorkoutEntry? e, RaceSetup? race, bool roam = false) {
    _workout = e; _race = e is null ? race : null; _roam = roam && e is null && race is null;
    Ui.Mark(_freeBtn, e is null && _race is null && !_roam); Ui.Mark(_workoutsBtn, e is not null); Ui.Mark(_raceBtn, _race is not null); Ui.Mark(_roamBtn, _roam);
    _chip.Visible = e is not null;
    _rideWith.Disabled = _race is not null || _roam; // a ghost race is ridden alone; Race the bots brings its own field; roam rides alone
    _rideWith.TooltipText = _roam ? "Roam rides alone" : _race is null ? "" : "Races ride without it: a ghost race alone, Race the bots with its own field";
    ShowRoam();
    if (e is not null) { _chipGraph.SetWorkout(e.Workout, App.I.Settings.Profile.FtpW); _chipName.Text = e.Workout.Name; _chipMeta.Text = WorkoutLibraryView.Minutes(e.Workout); }
    if (_ride is null) _rideBtn.Text = RideText();
    ShowMode();
  }

  static Label Ui_Label(string t, int minW) { var l = Ui.Label(t); l.CustomMinimumSize = new Vector2(minW, 0); return l; }

  SpinBox Spin(Control parent, string label, double min, double max, double step, double val) {
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
    row.AddChild(Ui_Label(label, 180));
    var s = new SpinBox { MinValue = min, MaxValue = max, Step = step, Value = val, SizeFlagsHorizontal = SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, Ui.MinTap) };
    s.ValueChanged += _ => ProfileChanged();
    row.AddChild(s); parent.AddChild(row); return s;
  }

  void ProfileChanged() {
    _diffVal.Text = $"{_diff.Value:0}%";
    App.I.SetProfile(new Profile(_weight.Value, _height.Value, (int)_ftp.Value, _diff.Value));
    ShowProfileChip(); ShowRoute(); // the lap estimate follows FTP and weight
  }

  void BuildPicker() {
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(680, 0) }; col.AddThemeConstantOverride("separation", 10);
    var sr = new HBoxContainer(); sr.AddThemeConstantOverride("separation", 12); col.AddChild(sr);
    _pickStatus = Ui.Label("", "Unit", wrap: true); _pickStatus.SizeFlagsHorizontal = SizeFlags.ExpandFill; _pickStatus.VerticalAlignment = VerticalAlignment.Center; sr.AddChild(_pickStatus);
    _showAll = new CheckButton { Text = "Show all devices", CustomMinimumSize = new Vector2(0, Ui.MinTap), FocusMode = FocusModeEnum.None, TooltipText = "Also list devices that don't advertise the service: for a trainer or strap that hides it" };
    _showAll.Toggled += _ => { RebuildPickList(); AudioDirector.I?.PlaySting("ui_toggle", Ui.UiDb); }; sr.AddChild(_showAll);
    var sc = new ScrollContainer { CustomMinimumSize = new Vector2(0, 340), HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled };
    _pickList = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _pickList.AddThemeConstantOverride("separation", 8);
    sc.AddChild(_pickList); col.AddChild(sc);
    var close = new CenterContainer(); close.AddChild(Ui.Button("Close", ClosePicker, minW: 200)); col.AddChild(close);
    _picker = Ui.Dimmed(Ui.Modal(_pickTitle = Ui.Title(""), col)); _picker.Visible = false; AddChild(_picker);
  }

  // ---------- device picker ----------
  async void OpenPicker(bool bike) {
    _scanCts?.Cancel(); _scanCts?.Dispose();
    var cts = _scanCts = new CancellationTokenSource();
    _pickingBike = bike; _found.Clear(); RebuildPickList();
    _pickTitle.Text = bike ? "Choose your trainer" : "Choose your heart-rate sensor";
    _pickStatus.Text = "Scanning for 8 seconds… tap a device to use it."; _picker.Visible = true;
    try {
      await foreach (var d in App.I.Scanner.ScanAsync(TimeSpan.FromSeconds(8), cts.Token)) { _found[d.Address] = d; RebuildPickList(); }
      if (!cts.IsCancellationRequested) _pickStatus.Text = _found.Count == 0 ? "Scan finished: nothing found. Is the device awake and not connected elsewhere?" : "Scan finished. Tap a device to use it.";
    } catch (OperationCanceledException) { }
    catch (Exception e) when (!cts.IsCancellationRequested) { _pickStatus.Text = "Scan failed: " + e.Message; }
  }

  void RebuildPickList() {
    foreach (var c in _pickList.GetChildren()) { _pickList.RemoveChild(c); c.QueueFree(); }
    foreach (var d in DeviceFilter.Visible(_found.Values, _pickingBike, _showAll.ButtonPressed)) {
      var tags = (d.AdvertisesFtms ? " · FTMS trainer" : "") + (d.AdvertisesHeartRate ? " · Heart rate" : "");
      var b = Ui.Button($"{d.Name}{tags}    {d.Rssi} dBm", () => Choose(d), minH: 52);
      b.Alignment = HorizontalAlignment.Left; _pickList.AddChild(b);
    }
    var hidden = _showAll.ButtonPressed ? 0 : DeviceFilter.Hidden(_found.Values, _pickingBike);
    if (hidden > 0) _pickList.AddChild(Ui.Label($"{hidden} other device{(hidden == 1 ? "" : "s")} hidden: not {(_pickingBike ? "a trainer (no FTMS)" : "a heart-rate sensor")}. Show all devices lists {(hidden == 1 ? "it" : "them")}.", "Unit", wrap: true));
  }

  void Choose(DiscoveredDevice d) { // explicit pick only
    if (_pickingBike) App.I.SetBike(d.Address, d.Name); else App.I.SetHr(d.Address, d.Name);
    ClosePicker(); UpdateRideButton();
  }

  void ClosePicker() { _scanCts?.Cancel(); _picker.Visible = false; }

  // ---------- per-frame status ----------
  public override void _Process(double delta) {
    while (App.I.Notices.TryDequeue(out var n)) Toast(n.Text, n.Error);
    var sim = App.I.Settings.UseSimulatedBike;
    while (App.I.Bike?.ReadButton() is { } button)
      if (!sim && _pause is null && _raceDialog is null && _rampDialog is null) _ride?.HandleBikeButton(button);
    _bikeDot.Set(sim ? Ui.Ok : App.I.BikeSlot is { } b ? Ui.LinkColor(b.State) : Ui.Idle);
    _hrDot.Set(sim ? Ui.Ok : App.I.HrSlot is { } h ? Ui.LinkColor(h.State) : Ui.Idle);
    if (_roamBtn.Disabled && App.I.Ranking is { Reachable.Count: > 0 }) FillRoam();
    UpdateRideButton();
  }

  void UpdateRideButton() {
    if (_ride is not null || _rideBtn.Text == "Loading…") return;
    _rideBtn.Disabled = !App.I.CanRide; _pairBtn.Visible = !App.I.CanRide;
    _rideBtn.TooltipText = App.I.CanRide ? "" : "Choose a bike or turn on Simulated bike";
  }

  // ---------- toasts ----------
  void Toast(string text, bool error = false) {
    var l = Ui.Label(text, "Num", Colors.White, wrap: true);
    var p = new PanelContainer { ThemeTypeVariation = "Card", MouseFilter = MouseFilterEnum.Ignore };
    p.AddThemeStyleboxOverride("panel", Ui.Flat(error ? new Color(0.6f, 0.12f, 0.16f, 0.95f) : new Color(0.047f, 0.086f, 0.149f, 0.94f), 16, 18, 8));
    p.AddChild(l); _toasts.AddChild(p); AudioDirector.I?.PlaySting("notify", -4);
    var tw = CreateTween(); tw.TweenInterval(7); tw.TweenProperty(p, "modulate:a", 0f, 0.6); tw.TweenCallback(Callable.From(p.QueueFree));
  }

  // ---------- audio & world ----------
  CanvasLayer? _audioWorld;

  /// <summary>The Audio & world card, over the start screen or the ride menu. Music on/off and the three volumes apply at once
  /// (AudioDirector.ApplySettings); World detail applies when the next ride builds its world. Every change is saved.</summary>
  void ShowAudioWorld() {
    if (_audioWorld is not null) return;
    Ui.Sfx("ui_open");
    var layer = _audioWorld = new CanvasLayer { Layer = 22 }; // above the ride menu (20)
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(660, 0) }; col.AddThemeConstantOverride("separation", 6); // 6: the Graphics, Time of day and Camera rows still fit 720p under the title bar
    var s = App.I.Settings;
    var music = new CheckButton { Text = "Music", ButtonPressed = s.MusicOn, CustomMinimumSize = new Vector2(0, Ui.MinTap), FocusMode = FocusModeEnum.None };
    col.AddChild(MenuFlyover.ToggleRow(music)); // "Menu flyover" on Music's row (h-drone)
    HSlider Volume(string label, double v) {
      var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
      row.AddChild(Ui_Label(label, 180));
      var sl = new HSlider { MinValue = 0, MaxValue = 1, Step = 0.05, Value = v, SizeFlagsHorizontal = SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, Ui.MinTap) };
      var val = Ui.Label(""); val.CustomMinimumSize = new Vector2(52, 0); val.HorizontalAlignment = HorizontalAlignment.Right;
      void Show(double x) => val.Text = x <= 0.001 ? "Off" : $"{x * 100:0}%"; // 0 mutes the bus (AudioLevels)
      Show(v); sl.ValueChanged += Show;
      row.AddChild(sl); row.AddChild(val); col.AddChild(row);
      return sl;
    }
    var mv = Volume("Music volume", s.MusicVolume);
    var fx = Volume("Effects", s.EffectsVolume);
    var amb = Volume("Ambience", s.AmbienceVolume);
    OptionButton Choice(string label, string[] items, int selected) {
      var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
      row.AddChild(Ui_Label(label, 180));
      var ob = new OptionButton { SizeFlagsHorizontal = SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, Ui.MinTap), FocusMode = FocusModeEnum.None };
      foreach (var n in items) ob.AddItem(n);
      ob.Selected = selected; row.AddChild(ob); col.AddChild(row);
      return ob;
    }
    var det = Choice("Graphics", WorldDetailLevel.Names, WorldDetailLevel.IndexOf(s.WorldDetail));
    var tod = Choice("Time of day", LightRig.Labels, LightRig.IndexOf(s.TimeOfDay));
    var weather = Choice("Weather", LightRig.WeatherLabels, LightRig.WeatherIndexOf(s.Weather, s.TimeOfDay));
    var gfxNote = Ui.Label("", "Unit", wrap: true); col.AddChild(gfxNote);
    void GfxNote() { // Low runs the Mobile renderer: Godot picks it at start-up (App.RelaunchForRenderer)
      var running = RenderingServer.GetCurrentRenderingMethod();
      var restart = running is GraphicsPreset.Mobile or GraphicsPreset.ForwardPlus && running != GraphicsPreset.For(WorldDetailLevel.Names[det.Selected]).Renderer;
      gfxNote.Text = (restart ? "Restart OpenBike to switch renderer. " : "")
        + "Low uses the lighter renderer and draws fewer people, cars and clouds, for slower PCs; Ultra adds the sharpest shadows and smoothing. (restart ride to apply)";
    }
    GfxNote();
    var cam = Choice("Camera", ["Behind the rider", "First person"], (int)CameraViews.Parse(s.CameraView)); // CameraView order; applies at once, mid-ride too
    cam.ItemSelected += i => App.I.SetCameraView((CameraView)(int)i);
    col.AddChild(Ui.Label("First person: your view over the handlebars. Press C in a ride to switch.", "Unit", wrap: true));
    var feel = Volume("Draft feel on trainer", s.DraftFeelPct / 100);
    col.AddChild(Ui.Label("In a draft the trainer gets easier, like the road (SIM mode; ERG never changes). 0 = speed only.", "Unit", wrap: true));
    void Dim() { mv.Editable = music.ButtonPressed; mv.Modulate = new Color(1, 1, 1, music.ButtonPressed ? 1 : 0.45f); } // music off: its volume rests
    void Changed() {
      Dim();
      App.I.SetAudioWorld(App.I.Settings with { MusicOn = music.ButtonPressed, MusicVolume = mv.Value, EffectsVolume = fx.Value, AmbienceVolume = amb.Value,
        WorldDetail = WorldDetailLevel.Names[det.Selected], TimeOfDay = LightRig.Names[tod.Selected], Weather = LightRig.WeatherNames[weather.Selected], DraftFeelPct = Math.Round(feel.Value * 100) });
      GfxNote();
    }
    music.Toggled += _ => { Changed(); AudioDirector.I?.PlaySting("ui_toggle", Ui.UiDb); };
    mv.ValueChanged += _ => Changed(); fx.ValueChanged += _ => Changed(); amb.ValueChanged += _ => Changed(); det.ItemSelected += _ => Changed(); tod.ItemSelected += _ => Changed(); weather.ItemSelected += _ => Changed();
    feel.ValueChanged += _ => Changed();
    fx.DragEnded += _ => AudioDirector.I?.PlaySting("notify", -4); // hear the new effects level, as a toast plays it
    Dim();
    var close = new CenterContainer(); close.AddChild(Ui.Button("Close", CloseAudioWorld, minW: 200)); col.AddChild(close);
    layer.AddChild(Ui.Dimmed(Ui.Modal(Ui.Title("Audio & world", 30), col)));
    AddChild(layer);
  }

  void CloseAudioWorld() { _audioWorld?.QueueFree(); _audioWorld = null; }

  // ---------- credits ----------
  static string GodotCopyrights() {
    var sb = new System.Text.StringBuilder();
    try {
      foreach (var comp in Engine.GetCopyrightInfo()) {
        sb.Append('\n').Append((string)comp["name"]).Append('\n');
        foreach (var part in (Godot.Collections.Array)comp["parts"]) {
          var d = (Godot.Collections.Dictionary)part;
          foreach (var c in (Godot.Collections.Array)d["copyright"]) sb.Append("  (c) ").Append((string)c).Append('\n');
          sb.Append("  Licence: ").Append((string)d["license"]).Append('\n');
        }
      }
    } catch (Exception e) { sb.Append("(unavailable: ").Append(e.Message).Append(')'); }
    return sb.ToString();
  }

  static string GodotLicenses() {
    var sb = new System.Text.StringBuilder();
    try { foreach (var kv in Engine.GetLicenseInfo()) sb.Append("\n== ").Append(kv.Key.AsString()).Append(" ==\n").Append(kv.Value.AsString()).Append('\n'); }
    catch (Exception e) { sb.Append("(unavailable: ").Append(e.Message).Append(')'); }
    return sb.ToString();
  }

  public override void _Notification(int what) {
    if (what != NotificationWMCloseRequest) return;
    _summary?.ReleaseUploads(); // quitting from the summary: its title is kept, and the uploads are due at the next launch
    if (_ride is null) return;
    _closing = true; // OnRideFinished must not await a frame now: App (an autoload, so told first) has already disposed the devices and Sync, so the
                     // ride is saved and queued here at once (an upload Sync no longer runs stays Pending for the next launch); the tree itself still
                     // runs two frames and 100 ms before it quits (App.QuitQuietly)
    try { _ride.FinishRide(); } catch (Exception e) { GD.PushError($"Saving ride on close failed: {e}"); }
  }

  string _creditsText = ""; ScrollContainer? _creditsScroll;
  void ShowCredits() {
    var lines = WorldLoader.Attribution(); // every shipped area's (Regent's Park and the London network), not only the ride world's
    var text = "WORLD DATA\n" + string.Join("\n", lines)
      + "\n\n3D MODELS\nOpenBike's own models, textures and statues: CC BY-SA 4.0, (c) OpenBike contributors (LICENSE-ASSETS, beside OpenBike.exe).\n"
      + "Third-party models (none CC BY), each CC0 1.0 (public domain), credited with thanks:\n"
      + "Kenney (kenney.nl): Animated Characters (walkers and the crowd) and Car Kit (traffic)\n"
      + "Quaternius, via Poly Pizza: bushes, street lights, benches, bins and traffic barriers\n"
      + "Kay Lousberg, via Poly Pizza: iron fences\n"
      + "\nSTATUES\nStatue shapes made with Microsoft TRELLIS.2 (MIT) from concept images made with FLUX.2 [klein] 4B by Black Forest Labs "
      + "(Apache-2.0); BiRefNet (MIT) cut-outs; Built with DINOv3.\n"
      + "\nSOUND EFFECTS\nGenerated with ElevenLabs Sound Effects for OpenBike on the owner's ElevenLabs account: the 2026-12-03 set and the "
      + "2026-12-07 set (Sound Effects v3: pass-bys, London ambience, tyres on each surface, interface sounds). Used inside the game under "
      + "ElevenLabs' sound-effects terms, not as standalone files; every file and prompt is listed under ASSET SOURCES below.\n"
      + "\nMUSIC\nSupplied by the OpenBike owner\n"
      + "\nASSET SOURCES IN FULL (game/assets/SOURCES.md)\n" + Godot.FileAccess.GetFileAsString("res://assets/SOURCES.md")
      + "\n\nFONTS: Nunito (HUD), Cinzel and Fira Sans (landmark lettering), SIL Open Font License 1.1\n" + Godot.FileAccess.GetFileAsString("res://assets/fonts/OFL.txt")
      + "\n" + Godot.FileAccess.GetFileAsString("res://assets/fonts/Cinzel-OFL.txt") + "\n" + Godot.FileAccess.GetFileAsString("res://assets/fonts/FiraSans-OFL.txt")
      + "\n\nGODOT ENGINE\n" + Engine.GetLicenseText() + "\n\nTHIRD-PARTY COPYRIGHT NOTICES\n" + GodotCopyrights() + "\n\nTHIRD-PARTY LICENCE TEXTS\n" + GodotLicenses();
    _creditsText = text; Ui.Sfx("ui_open");
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(860, 0) }; col.AddThemeConstantOverride("separation", 10);
    var sc = _creditsScroll = new ScrollContainer { CustomMinimumSize = new Vector2(0, 470), HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled }; // the summary, music included, on the first page
    var lab = Ui.Label(text, "", wrap: true); lab.SizeFlagsHorizontal = SizeFlags.ExpandFill; sc.AddChild(lab); col.AddChild(sc);
    var close = new CenterContainer(); col.AddChild(close);
    var layer = Ui.Dimmed(Ui.Modal(Ui.Title("Credits"), col));
    close.AddChild(Ui.Button("Close", layer.QueueFree, minW: 200));
    AddChild(layer);
  }

  // ---------- ride flow ----------
  async void StartRide() {
    if (_updateOpen || _ride is not null || !App.I.CanRide) return;
    _rideRequested = true;
    var roam = _roam ? App.I.Roam(RoamFromId) : null;
    if (_roam && roam is null) return; // never: Roam is chosen only once the ranking is ready
    _rideBtn.Disabled = true; _rideBtn.Text = "Loading…";
    var (workout, cur) = (_workout?.Workout, _race);
    var ghosts = workout is null && roam is null ? App.I.GhostIndexAsync() : null; // R3: rebuilt for every ride, off the main thread while the world loads
    await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
    try {
      var rs = GD.Load<PackedScene>("res://scenes/Ride.tscn").Instantiate<RideScene>();
      rs.ManualStart = true; rs.Roam = roam; // before _Ready: the world loads round the roam start
      rs.RouteFinished += EndRide; rs.PauseRequested += ShowPause; rs.RideFinished += OnRideFinished; rs.RampTestFinished += ShowRampResult; rs.RaceFinished += ShowRaceResult;
      AddChild(rs); // _Ready builds the world
      _ride = rs;
      _menu.Visible = false; // not clickable while the ghost index finishes
      var (bike, hr) = App.I.RideDevices();
      GhostIndex? ix = null;
      if (ghosts is not null)
        try { ix = await ghosts; }
        catch (Exception e) { // ride anyway, without ghosts (a free ride: there is nothing to race)
          GD.PushError($"Ghost index failed: {e}");
          ix = GhostIndex.Empty(); if (cur is not { Bots: > 0 }) cur = null; // Race the bots needs no past rides
          Toast("Past rides couldn't be loaded — no ghosts this ride", true);
        }
      var lost = false; var race = ix is not null && cur is not null ? RacePicker.AtStart(ix, cur, out lost) : null;
      if (roam is not null) rs.StartRoam(bike, hr, App.I.Settings.Profile);
      else rs.StartRide(bike, hr, App.I.Settings.Profile, workout, race, ix);
      AudioDirector.I?.SetMusicContext(MusicContext.Ride);
      if (race is not null) GD.Print($"[ride] race {race}");
      if (lost) Toast("That ride is no longer available — racing as a time trial", true);
      if (race is null && ix is not null && App.GhostErrorText(ix.Errors) is { } ge) Toast(ge, true); // a race already reported them in the picker
    } catch (Exception e) {
      GD.PushError($"Ride failed to start: {e}");
      AudioDirector.I?.SetMusicContext(MusicContext.Menu); _ride?.QueueFree(); _ride = null; _menu.Visible = true; Toast("Could not start the ride: " + e.Message, true);
    }
    _rideBtn.Text = RideText(); UpdateRideButton();
  }

  void ShowPause() {
    if (_pause is not null || _ride is null || _raceDialog is not null || _rampDialog is not null) return; // not hidden under a result dialog
    _pause = GD.Load<PackedScene>("res://scenes/PauseMenu.tscn").Instantiate<PauseMenu>();
    _pause.Resume += ClosePause; _pause.EndRide += EndRide; _pause.AudioWorld += ShowAudioWorld;
    AddChild(_pause);
  }

  void EndRide() {
    ClosePause();
    try { _ride?.FinishRide(); }
    catch (Exception e) {
      GD.PushError($"End ride failed: {e}");
      AudioDirector.I?.SetMusicContext(MusicContext.Menu); _ride?.QueueFree(); _ride = null; _menu.Visible = true; UpdateRideButton();
      Toast("Could not save the ride: " + e.Message, true);
    }
  }

  void ClosePause() { if (_pause is not null) { _pause.Visible = false; _pause.QueueFree(); } _pause = null; CloseAudioWorld(); }

  void ShowRampResult(RampResult r) {
    var d = _rampDialog = new RampResultDialog(r, App.I.Settings.Profile.FtpW);
    d.Save += ftp => {
      App.I.SetProfile(App.I.Settings.Profile with { FtpW = ftp });
      _ftp.SetValueNoSignal(ftp); SetWorkout(_workout); ShowProfileChip(); // the profile's FTP field, the chips and the workout graph follow
    };
    d.TreeExited += () => { if (_rampDialog == d) _rampDialog = null; };
    AddChild(d);
  }

  void ShowRaceResult(RaceResult r, string ghostLabel, IReadOnlyList<RideScene.LapRow> laps) {
    var d = _raceDialog = new RaceResultDialog(r, ghostLabel, laps, _ride?.Snapshot?.RaceStandings is null ? null : () => _ride?.Snapshot?.RaceStandings); // the bots: live
    d.EndRide += EndRide;
    d.TreeExited += () => { if (_raceDialog == d) _raceDialog = null; };
    AddChild(d);
  }

  bool _closing; // set when the window closes mid-ride (see _Notification)

  async void OnRideFinished(FinishedRide fin) {
    var rs = _ride; _ride = null;
    _raceDialog?.QueueFree(); _raceDialog = null; // the summary shows the race too
    var stats = rs?.LastStats;
    if (rs is not null && !_closing) { // hide the HUD, the pause card and the handlebars, wait a frame: the blurred backdrop is just the world
      foreach (var c in rs.GetChildren()) {
        if (c is CanvasLayer cl) cl.Visible = false;
        else if (c is ChaseCamera cam) foreach (var k in cam.GetChildren()) if (k is Node3D n) n.Visible = false;
      }
      await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
    }
    var frame = GetViewport().GetTexture().GetImage(); // the ride's last frame, blurred behind the report
    rs?.QueueFree(); // frees the world, rider, HUD; the connectors stay with App
    _summary = GD.Load<PackedScene>("res://scenes/RideSummary.tscn").Instantiate<RideSummary>();
    _summary.Setup(fin, stats, frame);
    // queued at save with the default title, held until the summary closes with the final title (crash-recovered rides are queued by App at launch, with no hold)
    if (fin.Samples > 0 && stats is not null)
      App.I.RideSaved(_summary.RideId, fin.FitPath, RideSummary.DefaultTitle(stats), stats.Elapsed.TotalSeconds, stats.DistanceM, stats.Simulated,
        hold: RideSummary.UploadHold);
    _summary.BackToMenu += () => { _summary?.QueueFree(); AudioDirector.I?.SetMusicContext(MusicContext.Menu); _summary = null; _menu.Visible = true; UpdateRideButton(); if (_race is not null) RefreshRace(); };
    _summary.OpenConnections += _connections.Open;
    AddChild(_summary);
  }

  // ---------- route export ----------
  /// <summary>[Export GPX]: a native save dialog (default "&lt;route name&gt;.gpx" in Documents), then SaveGpx.</summary>
  async void ExportGpx() {
    RouteTrack t;
    try { t = await Task.Run(App.I.Route); } // the first call parses world.json
    catch (Exception e) { Toast("Couldn't load the route: " + e.Message, true); return; }
    if (_gpxDialog is null) { // one dialog, reused: a cancelled native dialog leaves nothing behind
      _gpxDialog = new FileDialog { FileMode = FileDialog.FileModeEnum.SaveFile, Access = FileDialog.AccessEnum.Filesystem, UseNativeDialog = true, Title = "Export route GPX",
        CurrentDir = System.Environment.GetFolderPath(System.Environment.SpecialFolder.MyDocuments), Filters = ["*.gpx;GPX route"] };
      _gpxDialog.FileSelected += p => _ = SaveGpx(p);
      AddChild(_gpxDialog);
    }
    _gpxDialog.CurrentFile = string.Join('_', t.Name.Split(System.IO.Path.GetInvalidFileNameChars())) + ".gpx";
    _gpxDialog.PopupCentered(new Vector2I(900, 560)); // the size only applies to Godot's own dialog, where there is no native one
  }
  FileDialog? _gpxDialog;

  /// <summary>Writes the route as a GPX 1.1 track (a point every 5 m) and toasts where it went.</summary>
  async Task SaveGpx(string path) {
    try {
      path = System.IO.Path.GetFullPath(path); // Godot's dialog gives C:/…; show the Windows form
      if (!path.EndsWith(".gpx", StringComparison.OrdinalIgnoreCase)) path += ".gpx";
      await Task.Run(() => {
        var t = App.I.Route(); var pts = new List<(double Lat, double Lon, double EleM)>();
        void Add(double d) { var s = t.Sample(d); pts.Add((s.Lat, s.Lon, s.H)); }
        for (double d = 0; d < t.LengthM; d += 5) Add(d);
        Add(t.LengthM); // the loop's end (GpxExporter drops it when it repeats the first point)
        using var fs = System.IO.File.Create(path);
        GpxExporter.Write(fs, t.Name, pts);
      });
      Toast("Route saved: " + path);
    } catch (Exception e) { Toast("Couldn't save the route: " + e.Message, true); }
  }

  /// <summary>Back at the menu after a ride, or the route changed: the PB or most recent may have changed, so re-resolve the race. Only
  /// the latest call applies its result (_raceGen): picks in quick succession build indexes that can finish out of order.</summary>
  async void RefreshRace() {
    var gen = ++_raceGen;
    try {
      var ix = await App.I.GhostIndexAsync();
      if (gen == _raceGen && _race is { } r && _ride is null) SetRace(RacePicker.Resolve(ix, App.I.Route().Plan.Loop ? r.Laps : 1, r.Label, r.Opponent, r.Bots));
    } catch (Exception e) { GD.PushError($"Ghost index failed: {e}"); } // the ride start rebuilds it anyway
  }
  int _raceGen;

  // ---------- scripted run ----------
  async Task RoamDev(string id, string[] args) { // dev: --roam <destination-id> [--ride <s>] (see the header)
    try {
      if (App.I.RoamLoad is not { } load) throw new InvalidOperationException("roam needs the London network");
      if ((await load).Ranking.Reachable.All(d => d.Id != id)) throw new ArgumentException($"no reachable destination '{id}'");
    } catch (Exception e) { GD.PushError($"--roam {id}: {e.Message}"); App.QuitQuietly(GetTree(), 1); return; }
    _roamDevId = id; FillRoam(); SetRide(null, null, roam: true);
    if (App.Arg(args, "--ride") is not { } rideS || args.Contains("--menu-shot")) return; // a menu shot rides it itself
    if (App.DevRidesDirError(args, "--roam --ride") is { } err) { GD.PushError(err); App.QuitQuietly(GetTree(), 1); return; }
    StartRide();
    await Wait(double.Parse(rideS, CultureInfo.InvariantCulture)); // a --hud-shot quits sooner (RideScene)
    if (_ride?.FinishRide() is { } fin) GD.Print($"[roam] saved {fin.FitPath}");
    await Frames(2); App.QuitQuietly(GetTree());
  }

  void Shot(string dir, string name) {
    System.IO.Directory.CreateDirectory(dir);
    GetViewport().GetTexture().GetImage().SavePng(System.IO.Path.Combine(dir, name));
    GD.Print("[e2e] screenshot " + name);
  }

  async Task Wait(double s) => await ToSignal(GetTree().CreateTimer(s), SceneTreeTimer.SignalName.Timeout);

  async Task CreditsShot(string png) { // dev: --credits-shot <png> opens Credits, saves a screenshot and quits
    await Wait(1.5); ShowCredits(); await Wait(1);
    GD.Print($"[credits] chars={_creditsText.Length} godot={_creditsText.Contains("GODOT ENGINE")} ofl={_creditsText.Contains("SIL OPEN FONT LICENSE")} thirdparty={_creditsText.Contains("THIRD-PARTY LICENCE TEXTS")}"
      + $" osm={_creditsText.Contains("OpenStreetMap")} ea={_creditsText.Contains("Environment Agency")} kenney={_creditsText.Contains("Kenney")}"
      + $" elevenlabs={_creditsText.Contains("ElevenLabs Sound Effects")} music={_creditsText.Contains("Supplied by the OpenBike owner")}"
      + $" tsrgd={_creditsText.Contains("Traffic Signs Regulations and General Directions 2016") && _creditsText.Contains("Open Government Licence v3.0")}");
    var dir = System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(png))!;
    Shot(dir, System.IO.Path.GetFileName(png));
    _creditsScroll!.ScrollVertical = 1_000_000; await Wait(0.5); // clamps to the end
    Shot(dir, "finalfix-credits-end.png"); App.QuitQuietly(GetTree());
  }

  async Task ConnectionsShot(string png) {
    await Wait(1); _connections.Open();
    if (App.I.SyncBase is not null) { using var http = new System.Net.Http.HttpClient { Timeout = TimeSpan.FromSeconds(10) }; await _connections.DevConnect(http); }
    await Wait(1.5);
    GD.Print("[connections] " + Texts(_connections));
    Shot(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(png))!, System.IO.Path.GetFileName(png)); App.QuitQuietly(GetTree());
  }

  async Task MenuShot(string png, string[] args) { // dev: saves the menu after 13 s (device-not-found hint), or the library / race picker after 2 s, and quits
    var lib = Array.IndexOf(args, "--library");
    if (lib >= 0) { var id = lib + 1 < args.Length && !args[lib + 1].StartsWith("--") ? args[lib + 1] : null; _library.Open(id, detail: id is not null); } // an id: its detail view
    if (App.Arg(args, "--import-zwo") is { } zwo) _library.Import(zwo);
    if (App.Arg(args, "--library-cat") is { } cat) Press(_library, cat);
    var race = Array.IndexOf(args, "--race");
    if (race >= 0) _racePicker.Open(new RaceSetup(race + 1 < args.Length && int.TryParse(args[race + 1], out var n) ? n : 1, null, "PB"));
    if (args.Contains("--lap-ghosts")) { await Wait(1); ShowProfile(); _lapGhosts.ShowPopup(); }
    if (args.Contains("--profile")) { await Wait(1); ShowProfile(); }
    if (App.Arg(args, "--tab") is { } tabArg) { await Wait(1); Tabs.Select(tabArg); }
    if (args.Contains("--routes")) { // the open time, to the first frame drawn with the picker up (after startup has settled)
      await Wait(1); var open = System.Diagnostics.Stopwatch.StartNew(); _routePicker.Open();
      await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
      GD.Print($"[menu-shot] route picker: Open {_routePicker.OpenMs:0.0} ms, drawn {open.Elapsed.TotalMilliseconds:0.0} ms after (map layers {_routePicker.Map.CacheDrawMs:0.0} ms)");
    }
    if (args.Contains("--pairing")) { await Wait(1); _pairing.Open(); }
    var aw = args.Contains("--audio-world");
    if (aw && !args.Contains("--ride")) { await Wait(1); ShowAudioWorld(); }
    if (aw && App.Arg(args, "--audio-world") == "mute") {
      GD.Print($"[menu-shot] buses before: {AudioDirector.I?.BusLevels()}");
      _audioWorld!.FindChildren("*", "CheckButton", true, false).OfType<CheckButton>().First().ButtonPressed = false;
      _audioWorld.FindChildren("*", "HSlider", true, false).OfType<HSlider>().ElementAt(1).Value = 0; // Effects
      GD.Print($"[menu-shot] buses after: {AudioDirector.I?.BusLevels()}; saved: {System.IO.File.ReadAllText(App.I.SettingsPath).ReplaceLineEndings(" ")}");
    }
    await Wait(lib >= 0 || race >= 0 || aw || args.Contains("--workout") || args.Contains("--lap-ghosts") || args.Contains("--routes") || args.Contains("--pairing") || args.Contains("--profile") || args.Contains("--tab") ? 2 : 13);
    GD.Print($"[menu-shot] start screen needs {_menu.GetChild<Control>(1).GetCombinedMinimumSize()} of {GetViewportRect().Size}; tab {Tabs.Current}");
    if (App.Arg(args, "--roam-map-zoom") is { } rz) { for (var n = 0; n < 8; n++) { _roamMap._GuiInput(new InputEventMouseButton { ButtonIndex = MouseButton.WheelUp, Pressed = true, Factor = 1, Position = _roamMap.DevPinPoint(rz) }); } await Wait(0.5); }
    if (App.Arg(args, "--roam-map-pick") is { } rp) {
      var at = _roamMap.DevPinPoint(rp);
      _roamMap._GuiInput(new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = true, Position = at });
      _roamMap._GuiInput(new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = false, Position = at });
      _roamMap._GuiInput(new InputEventMouseMotion { Position = at + new Vector2(0, 40) }); // the pointer moves off: the pick's own look
      await Wait(0.6);
      GD.Print($"[menu-shot] roam map pick: settings.json RoamFromId {SettingsStore.Load(App.I.SettingsPath).RoamFromId}; list [{_roamFrom.Text}]; [{_rideBtn.Text}]");
    }
    if (args.Contains("--roam-map-group")) { _roamMap.DevTapGroup(); await Wait(0.6); }
    if (App.Arg(args, "--roam-map-keys") is { } keys) foreach (var key in keys) {
      Input.ParseInputEvent(new InputEventAction { Action = key == 'L' ? "ui_left" : "ui_right", Pressed = true }); await Frames(2);
      Input.ParseInputEvent(new InputEventAction { Action = key == 'L' ? "ui_left" : "ui_right", Pressed = false }); await Wait(0.4);
      GD.Print($"[menu-shot] key {key}: list [{_roamFrom.Text}]");
    }
    if (args.Any(a => a.StartsWith("--roam-map"))) GD.Print($"[menu-shot] roam map: {_roamMap.DevRoamState()}");
    if (App.Arg(args, "--race-row") is { } row) { _racePicker.PickRow(int.Parse(row, CultureInfo.InvariantCulture)); Press(_racePicker, "Select"); await Wait(0.5); }
    if (App.Arg(args, "--race-field") is { } field) { _racePicker.PickField(int.Parse(field, CultureInfo.InvariantCulture)); await Frames(2); Press(_racePicker, "Select"); await Wait(0.5); } // Race the bots
    if (App.Arg(args, "--sim-watts") is { } sw && App.I.RideDevices().Bike is SimulatedBike sb) sb.Watts = int.Parse(sw, CultureInfo.InvariantCulture); // 0: wait on the line
    if (race >= 0) GD.Print($"[menu-shot] picker: {Texts(_racePicker)}\n[menu-shot] ride button: [{_rideBtn.Text}]");
    if (args.Contains("--routes")) GD.Print($"[menu-shot] routes: {Texts(_routePicker)}");
    if (App.Arg(args, "--route-row") is { } rr) {
      _routePicker.PickRow(int.Parse(rr, CultureInfo.InvariantCulture)); await Wait(0.5);
      GD.Print($"[menu-shot] picked: settings.json RouteId {SettingsStore.Load(App.I.SettingsPath).RouteId}; route {_routeName.Text} [{_rideBtn.Text}]");
    }
    if (args.Contains("--route-map-input")) await RouteMapInput();
    var rideS = App.Arg(args, "--ride");
    if (rideS is not null && App.DevRidesDirError(args, "--ride") is { } err) GD.PushError(err);
    else if (rideS is not null) {
      StartRide();
      var secs = double.Parse(rideS, CultureInfo.InvariantCulture); var summaryTab = App.Arg(args, "--summary");
      var shotKeys = App.Arg(args, "--ride-shots") is { } rsk ? int.Parse(rsk, CultureInfo.InvariantCulture) : 0; // F12 every 2 s from the 2nd, that many times
      if (summaryTab is not null && App.I.RideDevices().Bike is SimulatedBike vb) // a varied effort (a surge every 45 s), so the report's charts have shape
        for (var t = 0; t < secs; t++) { vb.Watts = t % 45 < 6 ? 480 : 170 + (int)(50 * Math.Sin(t / 6.0)); await Wait(1); await ShotKey(t); }
      else if (shotKeys > 0) for (var t = 0; t < secs; t++) { await Wait(1); await ShotKey(t); }
      else await Wait(secs);
      async Task ShotKey(int t) {
        if (shotKeys <= 0 || t % 2 != 1) return;
        shotKeys--; foreach (var down in new[] { true, false }) { Input.ParseInputEvent(new InputEventKey { Keycode = Key.F12, Pressed = down }); await Frames(1); }
      }
      var sn = _ride?.Snapshot;
      GD.Print($"[menu-shot] ride: running={sn is not null} race={sn?.Race} ghosts=[{string.Join(", ", sn?.Ghosts ?? [])}] lapElapsed={sn?.LapElapsedS:0.0}");
      if (aw) { ShowPause(); await Frames(2); GD.Print($"[menu-shot] ride menu Audio & world pressed={_pause is not null && Press(_pause, "Audio & world")}"); await Wait(0.5); }
      if (args.Contains("--clean-shot") && _ride is { } cr) { // the world alone, no HUD (the menu backdrop's source frame)
        foreach (var c in cr.GetChildren()) if (c is CanvasLayer cl) cl.Visible = false;
        _toasts.Visible = false; await Frames(3);
      }
      if (summaryTab is not null) { // --summary <General|Timeline|Power curve>: end the ride, shoot that tab of the report
        EndRide(); await Frames(2);
        if (_summary is null) GD.PushError("[menu-shot] no ride report");
        else if (summaryTab != "all") { _summary.Tabs.Select(summaryTab); await Wait(1.5); GD.Print($"[menu-shot] report ({summaryTab}): {Texts(_summary)}"); }
        else foreach (var tab in _summary.Tabs.Tabs) { // all: one shot per tab, <png>-<tab>.png
          _summary.Tabs.Select(tab); await Wait(1.5);
          if (_summary.CurveChart is { } ch && ch.IsVisibleInTree()) { // the pointer over the chart moves its cursor
            var at = GetViewport().GetFinalTransform() * (ch.GetGlobalRect().Position + new Vector2(ch.Size.X * 0.55f, ch.Size.Y / 2)); // window pixels, as the OS sends
            Input.ParseInputEvent(new InputEventMouseMotion { Position = at, GlobalPosition = at }); await Frames(3);
            GD.Print($"[menu-shot] power curve: pointer at x {at.X:0} puts the cursor on {ch.CursorS} s");
          }
          Shot(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(png))!, $"{System.IO.Path.GetFileNameWithoutExtension(png)}-{tab.Replace(' ', '-').ToLowerInvariant()}.png");
        }
      }
    }
    Shot(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(png))!, System.IO.Path.GetFileName(png)); App.QuitQuietly(GetTree());
  }

  /// <summary>Dev --route-map-input (with --routes): drives the open route map with input events as the OS would send them (hover, three
  /// taps on route 1's first road, a double tap there, the wheel, a drag, a two-finger pinch, a part wheel notch and its rest, a double
  /// click, a finger lifted while the picker is hidden, then Down and Enter), printing the map's state after each, and times a second Open.
  /// Positions are window pixels, as the OS sends them: the UI's canvas is stretched (1.5x at 1080p), so map points go through the
  /// viewport's final transform; the drag and pinch distances are canvas pixels.</summary>
  async Task RouteMapInput() {
    var m = _routePicker.Map; var pc = m.DevPoint(Math.Min(1, App.I.World.Routes.Count - 1));
    var k = GetViewport().GetFinalTransform(); Vector2 W(Vector2 off) => k * (pc + off); var p = W(Vector2.Zero);
    void Log(string what) => GD.Print($"[route-map] {what}: {m.DevState()} card lit={_routePicker.DevHoverCard} list scroll={_routePicker.DevScroll} route={App.I.Route().RouteId}");
    async Task Send(params InputEvent[] es) { foreach (var e in es) { Input.ParseInputEvent(e); await Frames(2); } }
    InputEventMouseButton Btn(Vector2 at, bool down, MouseButton b = MouseButton.Left, bool dbl = false) =>
      new() { ButtonIndex = b, Pressed = down, Position = at, GlobalPosition = at, DoubleClick = dbl, Factor = 1, ButtonMask = down && b == MouseButton.Left ? MouseButtonMask.Left : 0 };
    Log("start");
    await Send(new InputEventMouseMotion { Position = p, GlobalPosition = p }); Log("hover");
    for (var i = 1; i <= 3; i++) { await Send(Btn(p, true), Btn(p, false)); await Wait(0.6); Log($"tap {i}"); }
    await Send(Btn(p, true), Btn(p, false), Btn(p, true, dbl: true), Btn(p, false)); await Wait(0.5); Log("double tap on the shared road (route kept)");
    for (var i = 0; i < 3; i++) await Send(Btn(p, true, MouseButton.WheelUp), Btn(p, false, MouseButton.WheelUp));
    Log("wheel up x3");
    var to = W(new Vector2(60, 40));
    await Send(Btn(p, true), new InputEventMouseMotion { Position = to, GlobalPosition = to, Relative = to - p, ButtonMask = MouseButtonMask.Left }, Btn(to, false)); Log("drag 60,40");
    var (f80, f120) = (W(new Vector2(80, 0)), W(new Vector2(120, 0)));
    await Send(new InputEventScreenTouch { Index = 0, Pressed = true, Position = p }, new InputEventScreenTouch { Index = 1, Pressed = true, Position = f80 },
      new InputEventScreenDrag { Index = 1, Position = f120, Relative = f120 - f80 },
      new InputEventScreenTouch { Index = 1, Pressed = false, Position = f120 }, new InputEventScreenTouch { Index = 0, Pressed = false, Position = p });
    Log("pinch 80 to 120 px");
    var smooth = Btn(p, true, MouseButton.WheelUp); smooth.Factor = 0.4f; // a smooth-scrolling wheel's part notch: 1.2^0.4, about x1.075
    await Send(smooth); Log("part wheel notch (layer stretched)");
    await Wait(0.4); Log("at rest (redrawn true)");
    await Send(Btn(p, true), Btn(p, false), Btn(p, true, dbl: true), Btn(p, false)); await Wait(0.5); Log("double click");
    await Send(new InputEventScreenTouch { Index = 0, Pressed = true, Position = p }); _routePicker.Close(); // a finger down as it hides
    await Send(new InputEventScreenTouch { Index = 0, Pressed = false, Position = p }); Log("finger lifted while hidden");
    _routePicker.Open(); await Frames(2); Log("reopened");
    await Send(new InputEventKey { Keycode = Key.Down, Pressed = true }, new InputEventKey { Keycode = Key.Down, Pressed = false }); await Wait(0.5); Log("key Down");
    await Send(new InputEventKey { Keycode = Key.Enter, Pressed = true }, new InputEventKey { Keycode = Key.Enter, Pressed = false });
    GD.Print($"[route-map] key Enter: picker open={_routePicker.Visible}; tab {Tabs.Current}; route {_routeName.Text}");
    _routePicker.Open(); GD.Print($"[route-map] reopened in {_routePicker.OpenMs:0.0} ms");
  }

  /// <summary>Dev: --seed-ghost-rides writes four rides on the route (1 Hz, constant speed within each lap) as FIT + camelCase sidecar,
  /// the shape RideRecorder writes, or the given <paramref name="rides"/> (stem, lap times). Only into an explicit --rides-dir.</summary>
  /// <param name="simulated">The sidecar's flag: a ride is a ghost only for rides of the same mode, so it must match the run's bike.</param>
  void SeedGhostRides(string[] args, bool simulated, (string Stem, double[] Laps)[]? rides = null) {
    if (App.DevRidesDirError(args, "--seed-ghost-rides") is { } err) { Toast(err, true); GD.PushError(err); return; }
    var t = App.I.Route(); var dir = App.I.RidesDir; System.IO.Directory.CreateDirectory(dir);
    var json = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, WriteIndented = true };
    rides ??= [
      ("20261128-171500", [401.3, 396.8, 405.1]), ("20261201-074000", [388.2, 391.5]),
      ("20261202-181000", [372.4, 380.9, 384.2]), ("20261203-141500", [401.0, 390.1])];
    foreach (var (stem, laps) in rides) {
      var start = DateTime.SpecifyKind(DateTime.ParseExact(stem, "yyyyMMdd-HHmmss", CultureInfo.InvariantCulture), DateTimeKind.Utc);
      double DistAt(double s) { // constant speed within each lap, then 20 s more at the last lap's pace (a part lap, as a real ride ends)
        double t0 = 0; var k = 0;
        for (; k < laps.Length - 1 && s >= t0 + laps[k]; k++) t0 += laps[k];
        return 3 + (k + (s - t0) / laps[k]) * t.LengthM; // already moving at the first record (3 m), as M1/M2 rides were saved
      }
      var samples = new List<RideSample>();
      for (var s = 0; s <= (int)laps.Sum() + 20; s++) {
        var d = DistAt(s); var p = t.Sample(d);
        samples.Add(new RideSample(start.AddSeconds(s), 220, 88, 142, (DistAt(s + 1) - d), d, p.H, p.Lat, p.Lon, null, p.RoadId, p.RoadOffsetM, p.Dir));
      }
      var splits = new List<LapSplit>(); double at = 0;
      foreach (var l in laps) { splits.Add(new LapSplit(at, at + l)); at += l; }
      var path = System.IO.Path.Combine(dir, stem);
      using (var fs = System.IO.File.Create(path + ".fit")) FitActivityWriter.Write(fs, samples, splits);
      System.IO.File.WriteAllBytes(path + ".json", JsonSerializer.SerializeToUtf8Bytes(
        new RideSidecar(t.RouteId, samples[0].Dir, splits, [new PathEntry(samples[0].RoadId, samples[0].Dir, 0)], false, simulated), json));
    }
    GD.Print($"[seed] {rides.Length} {(simulated ? "simulated" : "real")} ghost rides on {t.RouteId} ({t.LengthM:0} m) in {dir}");
  }

  async Task E2E(string dir) {
    if (App.DevRidesDirError(OS.GetCmdlineUserArgs(), "--e2e") is { } err) { GD.Print("[e2e] FAIL " + err); App.QuitQuietly(GetTree(), 1); return; }
    dir = System.IO.Path.GetFullPath(dir);
    GD.Print($"[e2e] start; settings={App.I.SettingsPath} rides={App.I.RidesDir} sim={App.I.Settings.UseSimulatedBike}");
    await Wait(1.5); Shot(dir, "task15-start.png");
    _pairing.Open(); await Wait(0.5); _pairing.BikeTile.EmitSignal(BaseButton.SignalName.Pressed); await Wait(9.5); Shot(dir, "task15-scan.png"); // the trainer tile scans
    GD.Print($"[e2e] scan found {_found.Count} named devices; saved bike after scan = {App.I.Settings.BikeAddress?.ToString() ?? "none"} (must be none)");
    ClosePicker(); _simToggle.ButtonPressed = true; await Wait(1);
    Shot(dir, "task15-pairing.png"); GD.Print($"[e2e] pairing: {Texts(_pairing)}"); _pairing.Close();
    var devices = (App.I.Bike, App.I.Hr);
    for (var n = 1; n <= 2; n++) {
      GD.Print($"[e2e] ride {n}: nodes before = {GetTree().GetNodeCount()} objs={Performance.GetMonitor(Performance.Monitor.ObjectCount)}");
      StartRide(); await Wait(6);
      if (_ride is null) { GD.Print("[e2e] FAIL ride did not start"); App.QuitQuietly(GetTree(), 1); return; }
      await Wait(n == 1 ? 6 : 2);
      Input.ParseInputEvent(new InputEventKey { Keycode = Key.Escape, Pressed = true }); await Wait(0.6);
      if (n == 1) Shot(dir, "task15-pause.png");
      if (n == 2) { ClosePause(); await Wait(0.3); Shot(dir, "task15-ride-pause-button.png");
        _ride?.FindChild("PauseButton", true, false)?.EmitSignal(BaseButton.SignalName.Pressed); await Wait(0.5); GD.Print("[e2e] pause via on-screen button open=" + (_pause is not null)); }
      await Wait(n == 1 ? 8 : 0); // first ride ~20 s in total
      GD.Print($"[e2e] pause open={_pause is not null}");
      _pause?.FindChildren("*", "Button", true, false).OfType<Button>().First(b => b.Text == "End ride").EmitSignal(BaseButton.SignalName.Pressed);
      await Wait(1.0);
      if (_summary is null) { GD.Print("[e2e] FAIL no summary"); App.QuitQuietly(GetTree(), 1); return; }
      var texts = string.Join(" | ", _summary.FindChildren("*", "Label", true, false).OfType<Label>().Select(l => l.Text));
      GD.Print($"[e2e] summary: {texts}");
      if (n == 1) Shot(dir, "task15-summary.png");
      _summary.FindChildren("*", "Button", true, false).OfType<Button>().First(b => b.Text == "OK").EmitSignal(BaseButton.SignalName.Pressed);
      await Wait(1.0);
      var objs = Performance.GetMonitor(Performance.Monitor.ObjectCount);
      CollectForCounts(); await Frames(3);
      GD.Print($"[e2e] ride {n} done: menu visible={_menu.Visible} connectors unchanged={ReferenceEquals(devices.Bike, App.I.Bike) && ReferenceEquals(devices.Hr, App.I.Hr)} nodes after = {GetTree().GetNodeCount()} objs={objs} objs after a GC={Performance.GetMonitor(Performance.Monitor.ObjectCount)} orphans={Performance.GetMonitor(Performance.Monitor.ObjectOrphanNodeCount)}");
    }
    GD.Print("[e2e] OK"); App.QuitQuietly(GetTree());
  }

  async Task Frames(int n) { for (var i = 0; i < n; i++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); }
  /// <summary>Harness counts (the e2e, --flyover-cycle): wrappers the GC had yet to release are freed now, so what is left is real.</summary>
  internal static void CollectForCounts() { GC.Collect(); GC.WaitForPendingFinalizers(); }

  /// <summary>Waits until done() (true) or timeoutS of game time (false), emitting a sim reading every frame before the ride ticks.</summary>
  async Task<bool> Until(Func<bool> done, double timeoutS, SimulatedBike sim) {
    for (double t = 0; t <= timeoutS; t += GetProcessDeltaTime()) {
      sim.Emit(); // ponytail: the sim's own 500 ms wall-clock timer lags whole seconds of ride time under --time-scale
      if (done()) return true;
      await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
    }
    return done();
  }

  static bool Press(Node root, string text) {
    var b = root.FindChildren("*", "Button", true, false).OfType<Button>().FirstOrDefault(b => b.Text == text);
    b?.EmitSignal(BaseButton.SignalName.Pressed);
    return b is not null;
  }

  static string Texts(Node root) => string.Join(" | ", root.FindChildren("*", "Control", true, false).Select(n => n switch {
    Button b => $"[{b.Text}]", Label l => l.Text, RichTextLabel r => r.GetParsedText(), _ => null }).OfType<string>());

  /// <summary>Esc menu → End ride; the summary's texts, or null if it didn't open.</summary>
  async Task<string?> EndRideToSummary(SimulatedBike sim) {
    ShowPause(); await Frames(2);
    if (_pause is null || !Press(_pause, "End ride") || !await Until(() => _summary is not null, 10, sim)) return null;
    await Frames(4); // rendered before a screenshot
    return Texts(_summary!);
  }

  // --e2e-workout <evidence-dir> --workout-xml <tiny.zwo> --settings-path <scratch> --rides-dir <scratch> [--time-scale 6]:
  // 1. rides the tiny workout to completion (sim power follows the ERG target) and checks the summary;
  // 2. ramp test: Tab skips the warm-up, the rider stops 4 min into the steps (100/120/140/160 W) → best minute 160, FTP 120;
  //    checks the dialog, presses [Save new FTP] and checks settings.json, the ride carrying on in free ride;
  // 3. the "Not enough data" variant. Screenshots go to the evidence dir.
  async Task E2EWorkout(string dir, string[] args) {
    dir = System.IO.Path.GetFullPath(dir);
    static void Log(string s) => GD.Print("[e2e-workout] " + s);
    void Fail(string why) { Log("FAIL " + why); App.QuitQuietly(GetTree(), 1); }
    void ShotW(string name) { Shot(dir, name); Log("screenshot " + name); }
    if (App.Arg(args, "--settings-path") is null || App.DevRidesDirError(args, "--e2e-workout") is not null) { Fail("pass scratch --settings-path and a --rides-dir under the temp folder: it saves an FTP and rides"); return; }
    if (_workout is not { } tinyEntry) { Fail("pass --workout-xml <tiny .zwo>"); return; }
    Log($"start; settings={App.I.SettingsPath} rides={App.I.RidesDir}");
    await Wait(1.5);
    _simToggle.ButtonPressed = true; await Wait(0.3);
    var sim = (SimulatedBike)App.I.RideDevices().Bike;
    var ftp0 = SettingsStore.Load(App.I.SettingsPath).Profile.FtpW;
    WorkoutState? W() => _ride?.Snapshot?.Workout;
    static string Res(WorkoutState w) => string.Join(" ", w.Results.Where(r => r.RiddenS > 0).Select(r => $"#{r.Index + 1}:{r.TargetW?.ToString() ?? "Free"}/{r.AvgPowerW}W/{r.Stars}*"));

    // 1. tiny workout
    var tiny = tinyEntry.Workout;
    sim.FollowTarget = true;
    StartRide();
    if (!await Until(() => _ride is not null, 10, sim)) { Fail("ride 1 did not start"); return; }
    Log($"ride 1: '{tiny.Name}', {tiny.Segments.Count} blocks, {tiny.DurationS:0} s, FTP {ftp0} W, time scale {Engine.TimeScale}");
    if (!await Until(() => W() is { Complete: true }, tiny.DurationS * 3 + 60, sim)) { Fail($"tiny workout did not complete (elapsed {W()?.ElapsedS:0.0} s)"); return; }
    var ws = W()!;
    Log($"tiny workout completed: elapsed {ws.ElapsedS:0.0} / {ws.TotalS:0} s; results {Res(ws)}");
    await Until(() => false, 4, sim); // free ride after the workout
    Log($"after completion: ERG target {_ride!.Snapshot!.ErgTargetW?.ToString() ?? "none"} (SIM free ride)");
    if (await EndRideToSummary(sim) is not { } sum1) { Fail("no summary after ride 1"); return; }
    Log("summary 1: " + sum1);
    if (!sum1.Contains(tiny.Name) || !sum1.Contains("Workout completed") || !sum1.Contains("| Free |") || !sum1.Contains("TSS")) { Fail("summary 1 lacks the name, 'Workout completed', a Free row or TSS"); return; }
    ShotW("m2-summary-workout.png");
    Press(_summary!, "OK"); await Frames(3);

    // 2. ramp test
    var rampW = App.I.Workouts.First(e => e.Workout.IsRampTest);
    SetWorkout(rampW);
    sim.FollowTarget = true;
    StartRide();
    if (!await Until(() => W() is { Paused: false, ElapsedS: > 6 }, 60, sim)) { Fail("ramp test did not start"); return; }
    foreach (var down in new[] { true, false }) Input.ParseInputEvent(new InputEventKey { Keycode = Key.Tab, Pressed = down });
    if (!await Until(() => W() is { SegmentIndex: 1 }, 5, sim)) { Fail($"Tab did not skip the warm-up (segment {W()?.SegmentIndex})"); return; }
    var stepsAt = rampW.Workout.Segments[1].StartS;
    Log($"ramp: Tab skipped the warm-up; steps from {stepsAt:0} s, target {W()!.TargetW} W");
    if (!await Until(() => W()?.ElapsedS >= stepsAt + 240, 900, sim)) { Fail($"ramp steps stalled at {W()?.ElapsedS:0.0} s"); return; }
    sim.FollowTarget = false; sim.Watts = 0;
    Log($"ramp: stopped pedalling at {W()!.ElapsedS:0.0} s, 4 min into the steps (last ERG {sim.LastTargetPowerW} W)");
    if (!await Until(() => _rampDialog is not null, 30, sim)) { Fail("no ramp dialog"); return; }
    var ramp = W()!.Ramp!;
    Log($"ramp result: best minute {ramp.BestMinuteW} W, FTP {ramp.FtpW} W; results {Res(W()!)}");
    await Frames(4);
    ShotW("m2-ramp-dialog.png");
    var dlg = Texts(_rampDialog!);
    Log("dialog: " + dlg);
    if (!dlg.Contains("Ramp test complete") || !dlg.Contains($"Best minute 160 W · New FTP 120 W (was {ftp0} W)") || !dlg.Contains("[Save new FTP]") || !dlg.Contains($"[Keep {ftp0} W]")) { Fail("dialog wording/values"); return; }
    if (ftp0 == 120) { Fail("scratch settings already have FTP 120 W; can't prove Save"); return; }
    Press(_rampDialog!, "Save new FTP"); await Frames(3);
    var ftp1 = SettingsStore.Load(App.I.SettingsPath).Profile.FtpW;
    Log($"Save: settings.json FtpW {ftp0} -> {ftp1}; menu FTP field {_ftp.Value}; dialog closed={_rampDialog is null}");
    if (ftp1 != 120 || _ftp.Value != 120 || _rampDialog is not null) { Fail("FTP not saved"); return; }
    sim.Watts = 180;
    await Until(() => false, 5, sim);
    var snap = _ride?.Snapshot;
    Log($"ride continues: running={_ride is not null} power {snap?.PowerW} W speed {snap?.SpeedKmh:0.0} km/h ERG target {snap?.ErgTargetW?.ToString() ?? "none"} (SIM free ride)");
    if (snap is null || snap.ErgTargetW is not null || snap.SpeedKmh <= 0) { Fail("not back in SIM free ride"); return; }
    if (await EndRideToSummary(sim) is not { } sum2) { Fail("no summary after the ramp test"); return; }
    Log("summary 2: " + sum2);
    ShotW("m2-summary-ramp.png");
    Press(_summary!, "OK"); await Frames(3);

    // 3. no step samples (e.g. End during the warm-up)
    ShowRampResult(new RampResult(0, 0)); await Frames(4);
    ShotW("m2-ramp-nodata.png");
    var nd = Texts(_rampDialog!);
    Log("no-data dialog: " + nd);
    if (!nd.Contains("Not enough data to estimate FTP") || !nd.Contains("[OK]") || nd.Contains("Save")) { Fail("no-data dialog wording"); return; }
    Press(_rampDialog!, "OK"); await Frames(3);
    Log($"OK closes it={_rampDialog is null}; settings.json FtpW still {SettingsStore.Load(App.I.SettingsPath).Profile.FtpW}");

    // 4. a result over the 600 W settings cap: the dialog shows the number Save would store
    ShowRampResult(new RampResult(880, 660)); await Frames(4);
    ShotW("m2-ramp-capped.png");
    var cap = Texts(_rampDialog!);
    Log("capped dialog: " + cap);
    if (!cap.Contains("New FTP 600 W (was 120 W)") || !cap.Contains("Capped at 600 W") || cap.Contains("New FTP 660")) { Fail("capped dialog shows a value Save wouldn't store"); return; }
    Press(_rampDialog!, "Keep 120 W"); await Frames(3);
    Log($"Keep closes it={_rampDialog is null}; settings.json FtpW still {SettingsStore.Load(App.I.SettingsPath).Profile.FtpW}");
    Log("OK"); App.QuitQuietly(GetTree());
  }

  // --e2e-race <evidence-dir> --settings-path <scratch> --rides-dir <empty, under temp> --workouts-dir <scratch> [--time-scale 6]:
  // 1. seeds one 1-lap ride at 8:00, picks "Race your PB · 1 lap" in the race picker and races it from a standstill at distance 0 at 400 W:
  //    the results panel says "You win" and "New personal best!"; [Keep riding] carries on in free ride; [End ride] gives the summary's
  //    race line and lap table;
  // 2. the rebuilt index has the new ride as Best(1);
  // 3. a free ride with Lap ghosts on Both shows the lap banner after lap 1, and its summary has the lap table.
  async Task E2ERace(string dir, string[] args) {
    dir = System.IO.Path.GetFullPath(dir);
    static void Log(string s) => GD.Print("[e2e-race] " + s);
    void Fail(string why) { Log("FAIL " + why); App.QuitQuietly(GetTree(), 1); }
    if (App.Arg(args, "--settings-path") is null || App.Arg(args, "--workouts-dir") is null || App.DevRidesDirError(args, "--e2e-race") is not null) {
      Fail("pass scratch --settings-path and --workouts-dir and a --rides-dir under the temp folder: it saves settings and rides"); return;
    }
    if (System.IO.Directory.Exists(App.I.RidesDir) && System.IO.Directory.GetFiles(App.I.RidesDir, "*.fit").Length > 0) { Fail("pass an empty --rides-dir: the race is against the one seeded ride"); return; }
    const string seed = "20261101-090000"; const double seedLapS = 480; const int watts = 400; // 400 W laps in about 6:15
    SeedGhostRides(args, simulated: true, [(seed, [seedLapS])]); // raced on the simulated bike below
    Log($"start; settings={App.I.SettingsPath} rides={App.I.RidesDir}; seeded {seed}: 1 lap in {RacePicker.LapTime(seedLapS)}");
    await Wait(1.5);
    _simToggle.ButtonPressed = true; await Wait(0.3);
    var sim = (SimulatedBike)App.I.RideDevices().Bike;
    sim.Watts = 0; // standing at the start line
    RideSnapshot? S() => _ride?.Snapshot;

    // 1. race the seeded ride through the picker
    _raceBtn.EmitSignal(BaseButton.SignalName.Pressed);
    if (!await Until(() => Texts(_racePicker).Contains("Personal best · "), 10, sim)) { Fail("race picker didn't list the seeded ride: " + Texts(_racePicker)); return; }
    _racePicker.PickRow(0); Press(_racePicker, "Select"); await Frames(2);
    Log($"picked: {_race}; ride button [{_rideBtn.Text}]");
    if (_race is not { Laps: 1, Label: "PB", Opponent.RideId: seed } || _rideBtn.Text != "Race your PB · 1 lap") { Fail("race setup"); return; }
    StartRide();
    if (!await Until(() => S()?.Race is not null, 15, sim)) { Fail("race ride did not start"); return; }
    RaceResult? res = null; string label = ""; IReadOnlyList<RideScene.LapRow> laps = [];
    _ride!.RaceFinished += (r, l, ls) => (res, label, laps) = (r, l, ls); // to re-open the panel below
    await Until(() => false, 3, sim);
    var w = S()!;
    Log($"before pedalling: phase {w.Race!.Phase}, clock {w.Race.ElapsedS:0.0} s, distance {w.DistanceM:0.00} m, speed {w.SpeedKmh:0.0} km/h, ghosts {w.Ghosts?.Count}");
    if (w.Race is not { Phase: RacePhase.Waiting, ElapsedS: 0 } || w.DistanceM != 0 || w.SpeedKmh != 0) { Fail("the race must wait at the line (distance 0, standing) for the first pedal stroke"); return; }
    sim.Watts = watts;
    if (!await Until(() => S()?.Race?.Phase == RacePhase.Racing, 5, sim)) { Fail("pedalling did not start the race"); return; }
    Log($"GO at distance {S()!.DistanceM:0.00} m, {watts} W; ghosts [{string.Join(", ", S()!.Ghosts ?? [])}]");
    if (!await Until(() => _raceDialog is not null, 1500, sim)) { Fail($"no results panel ({S()?.Race})"); return; }
    if (res is null) { Fail("no RaceFinished"); return; }
    var gt = res.GhostTimeS ?? double.NaN;
    Log($"race result: {RacePicker.LapTime(res.TimeS)} vs ghost {RacePicker.LapTime(gt)}, NewPb {res.NewPb}, rank {res.Rank}, laps [{string.Join(", ", laps)}]");
    if (!(gt > res.TimeS) || !res.NewPb) { Fail("expected a win and a new PB"); return; }
    await Frames(4);
    Shot(dir, "m3-race-results.png");
    var lapRow = $"1 | {RacePicker.LapTime(res.TimeS)} | {RacePicker.LapTime(gt)} | {Hud.Signed(res.TimeS - gt)} | PB";
    var panel = Texts(_raceDialog!);
    Log("results panel: " + panel);
    if (!panel.StartsWith("Race complete") || !panel.Contains($"You win by {Hud.Mag(gt - res.TimeS)}!") || !panel.Contains("New personal best!")
      || !panel.Contains("LAP | TIME | GHOST | Δ | RANK | " + lapRow) || !panel.Contains("[Keep riding]") || !panel.Contains("[End ride]")) { Fail("results panel wording/values"); return; }
    foreach (var down in new[] { true, false }) Input.ParseInputEvent(new InputEventKey { Keycode = Key.Escape, Pressed = down });
    await Frames(2);
    Log($"Esc over the panel: ride menu open={_pause is not null}");
    if (_pause is not null) { Fail("Esc opened the ride menu under the results panel"); return; }
    Press(_raceDialog!, "Keep riding");
    var d0 = S()!.DistanceM;
    await Until(() => false, 5, sim);
    var k = S();
    Log($"Keep riding: panel closed={_raceDialog is null}, running={k is not null}, phase {k?.Race?.Phase}, ghosts {k?.Ghosts?.Count}, +{k?.DistanceM - d0:0} m");
    if (_raceDialog is not null || k is not { Race.Phase: RacePhase.Finished, Ghosts.Count: 0 } || k.DistanceM <= d0) { Fail("not carrying on in free ride after Keep riding"); return; }
    ShowRaceResult(res, label, laps); await Frames(2); // the same panel again, for [End ride]
    Press(_raceDialog!, "End ride");
    if (!await Until(() => _summary is not null, 10, sim)) { Fail("no summary after End ride"); return; }
    await Frames(4);
    var sum = Texts(_summary!);
    Log("race summary: " + sum);
    if (!sum.Contains($"Race: 1 lap · {RacePicker.LapTime(res.TimeS)} · won by {Hud.Mag(gt - res.TimeS)} | New personal best!") || !sum.Contains("LAP | TIME | GHOST | Δ | RANK | " + lapRow)
      || _raceDialog is not null) { Fail("race summary"); return; }
    Shot(dir, "m3-summary-laps.png");
    Press(_summary!, "OK"); await Frames(3);

    // 2. the new ride is now the PB in a fresh index
    var newRides = System.IO.Directory.GetFiles(App.I.RidesDir, "*.fit").Select(System.IO.Path.GetFileNameWithoutExtension).Where(f => f != seed).ToArray();
    var t = App.I.Route();
    var ix = GhostIndex.Build(App.I.RidesDir, t.RouteId, t.Sample(0).Dir, t.LengthM, App.I.Settings.UseSimulatedBike);
    var best = ix.Best(1);
    Log($"index: {ix.Efforts(1).Count} single-lap efforts, {ix.Errors.Count} errors; Best(1) {best?.RideId} {(best is null ? "" : RacePicker.LapTime(best.TimeS))}; new ride [{string.Join(", ", newRides)}];"
      + $" race {RacePicker.LapTime(res.TimeS)}, read back {best?.TimeS - res.TimeS:+0.00;-0.00} s");
    if (newRides.Length != 1 || best?.RideId != newRides[0]) { Fail("the new ride is not Best(1)"); return; }
    if (!(Math.Abs(best!.TimeS - res.TimeS) < 1.5)) { Fail("the race time differs from the lap read back from the saved FIT"); return; } // both wall clock, at any --time-scale

    // 3. free ride, Lap ghosts on Both, one lap
    _freeBtn.EmitSignal(BaseButton.SignalName.Pressed);
    _lapGhosts.Select((int)GhostReplay.Both); _lapGhosts.EmitSignal(OptionButton.SignalName.ItemSelected, (int)GhostReplay.Both);
    var saved = SettingsStore.Load(App.I.SettingsPath).GhostReplay;
    Log($"free ride: ride button [{_rideBtn.Text}], settings.json GhostReplay {saved}");
    if (_race is not null || saved != nameof(GhostReplay.Both)) { Fail("free ride with Lap ghosts on Both"); return; }
    StartRide();
    if (!await Until(() => S() is not null, 15, sim)) { Fail("free ride did not start"); return; }
    await Until(() => false, 3, sim);
    var tags = string.Join(",", (S()?.Ghosts ?? []).Select(g => g.Label));
    Log($"free ride ghosts [{tags}]");
    if (tags != "PB,PREV") { Fail("expected the PB and PREV lap ghosts"); return; }
    LapEvent? lap = null;
    if (!await Until(() => (lap ??= S()?.LapCompleted) is not null, 1500, sim)) { Fail("lap 1 did not complete"); return; }
    Label? banner = null;
    if (!await Until(() => (banner = _ride!.FindChildren("*", "Label", true, false).OfType<Label>().FirstOrDefault(l => l.Text.StartsWith("Lap 1 · ") && l.IsVisibleInTree())) is not null, 3, sim)) {
      Fail("no lap banner"); return;
    }
    Log($"LapCompleted {lap}; banner: {Texts(banner!.GetParent().GetParent())}");
    if (await EndRideToSummary(sim) is not { } sum2) { Fail("no summary after the free ride"); return; }
    Log("free ride summary: " + sum2);
    if (!sum2.Contains("Free ride") || !sum2.Contains($"LAP | TIME | PB | Δ | RANK | 1 | {RacePicker.LapTime(lap!.TimeS)} | ")) { Fail("free ride summary lacks the lap table"); return; }
    Shot(dir, "m3-summary-laps-free.png");
    Press(_summary!, "OK"); await Frames(3);
    Log("OK"); App.QuitQuietly(GetTree());
  }

  // --e2e-sync <evidence-dir> --sync-base http://127.0.0.1:<port>/ --allow-sim-uploads --settings-path <temp> --rides-dir <temp> --workouts-dir <temp>:
  // a SyncStub on the --sync-base port stands in for Strava and intervals.icu.
  // 1. connects Strava through the real loopback callback (a rejected token exchange first: the readable message), and the intervals.icu key;
  // 2. rides 90 s on the simulated bike: the uploads wait while the summary is open ("Uploads when you leave this screen"); the title is
  //    edited and OK starts them: both reach Done with the edited title, VirtualRide, no trainer field, the external_id, Basic
  //    API_KEY auth and the type-guard PUT; 3. a second queue pass uploads nothing;
  // 4. auto-upload off and the server down: the next ride's [Upload now] leaves both Pending with a backoff and a [Retry]; a rejected key
  //    (401 on Retry) gives the NeedsAuth row, whose [Connections] opens the panel above the summary (Strava's row there has [Retry] too),
  //    where [Save & test] recovers it and the summary's [Retry] sends Strava; with the server back both rows read Uploaded ✓;
  //    5. exports the route GPX to temp and validates it.
  async Task E2ESync(string dir, string[] args) {
    dir = System.IO.Path.GetFullPath(dir);
    static void Log(string s) => GD.Print("[e2e-sync] " + s);
    void Fail(string why) { Log("FAIL " + why); App.QuitQuietly(GetTree(), 1); }
    if (App.I.SyncBase is not { } sb || !App.I.AllowSimUploads || App.Arg(args, "--workouts-dir") is null || App.DevRidesDirError(args, "--e2e-sync") is not null) {
      Fail("pass --sync-base <loopback url>, --allow-sim-uploads, and --settings-path, --rides-dir and --workouts-dir under the temp folder"); return;
    }
    using var stub = new SyncStub(sb);
    using var http = new System.Net.Http.HttpClient { Timeout = TimeSpan.FromSeconds(10) };
    Log($"start; stub {sb}; settings={App.I.SettingsPath} rides={App.I.RidesDir}");
    await Wait(1.5);
    _simToggle.ButtonPressed = true; await Wait(0.3);
    var sim = (SimulatedBike)App.I.RideDevices().Bike;
    string Q(string stem) => string.Join("; ", App.I.Uploads.Entries.Where(e => e.RideId == stem).Select(e =>
      $"{e.Target} {e.State} attempts={e.Attempts} next={e.NextAttemptUtc:HH:mm:ss} remote={e.RemoteId} title='{e.Title}' error='{e.LastError}'"));
    List<SyncStub.Req> Seen(string method, string path) => stub.Requests.Where(r => r.Method == method && r.Path == path).ToList();

    // 1. connect
    _connections.Open();
    stub.TokenStatus = 401;
    await _connections.DevConnect(http);
    var rejected = Texts(_connections);
    Log($"token exchange 401: {rejected}");
    if (!rejected.Contains("Strava rejected the Client ID or Secret") || App.I.Strava?.Tokens is not null) { Fail("a 401 token exchange must show the readable message and connect nothing"); return; }
    stub.TokenStatus = 200;
    await _connections.DevConnect(http);
    var cb = Seen("POST", "/oauth/token").LastOrDefault();
    Log($"connected: {Texts(_connections)}; token exchange body '{cb?.Body}'");
    if (App.I.Strava?.Tokens?.AthleteName != "Sam Rider" || !App.I.Settings.StravaEnabled || !App.I.Settings.IntervalsEnabled || cb?.Body.Contains("code=stubcode") != true) {
      Fail("Strava and intervals.icu not both connected"); return;
    }
    _connections.Close();

    // 2. a 90 s ride: held while the summary is open, then uploaded to both with the edited title
    sim.Watts = 200;
    StartRide();
    if (!await Until(() => _ride?.Snapshot is not null, 15, sim)) { Fail("ride 1 did not start"); return; }
    if (!await Until(() => _ride?.Snapshot?.Elapsed.TotalSeconds >= 90, 150, sim)) { Fail("ride 1 stalled"); return; }
    if (await EndRideToSummary(sim) is null) { Fail("no summary after ride 1"); return; }
    var stem = _summary!.RideId;
    bool All(string id, Func<UploadEntry, bool> f) => App.I.Uploads.Entries.Where(e => e.RideId == id).ToList() is { Count: 2 } l && l.All(f);
    await Until(() => false, 3, sim); // the summary stays open: nothing goes up
    var held = DateTime.UtcNow.AddMinutes(9);
    var sum = Texts(_summary!);
    Log($"summary 1 (open 3 s): {sum}; queue {Q(stem)}; stub saw {Seen("POST", "/api/v3/uploads").Count + Seen("POST", "/api/v1/athlete/0/activities").Count} uploads");
    if (!All(stem, e => e is { State: UploadState.Pending, Attempts: 0 } && e.NextAttemptUtc > held) || stub.Requests.Any(r => r.Path.Contains("uploads") || r.Path.EndsWith("/activities"))
      || !sum.Contains("Strava: Uploads when you leave this screen") || !sum.Contains("intervals.icu: Uploads when you leave this screen") || !sum.Contains("[Upload to Strava manually]")) {
      Fail("uploads must wait for the summary to close"); return;
    }
    const string title = "Rainy lunch loop";
    _summary!.FindChildren("*", "LineEdit", true, false).OfType<LineEdit>().Single().Text = title;
    await Frames(2);
    Shot(dir, "m4-summary-held.png"); Log("screenshot m4-summary-held.png");
    Press(_summary!, "OK"); await Frames(3);
    if (!await Until(() => All(stem, e => e.State == UploadState.Done), 30, sim)) { Fail("uploads not Done after OK: " + Q(stem)); return; }
    Log("ride 1 queue after OK: " + Q(stem));
    var up = Seen("POST", "/api/v3/uploads"); var iv = Seen("POST", "/api/v1/athlete/0/activities");
    var strava = App.I.Uploads.Entries.First(e => e.RideId == stem && e.Target == SyncTarget.Strava);
    var put = Seen("PUT", $"/api/v3/activities/{strava.RemoteId}");
    var basic = "Basic " + Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes("API_KEY:stub-key"));
    var f = up.FirstOrDefault()?.Fields ?? new Dictionary<string, string>();
    Log($"Strava upload: {up.Count} POST, fields [{string.Join(", ", f.Where(kv => kv.Key != "file").Select(kv => $"{kv.Key}={kv.Value}"))}], file {f.GetValueOrDefault("file")?.Length ?? 0} chars, auth '{up.FirstOrDefault()?.Auth}'");
    Log($"type guard: {put.Count} PUT /api/v3/activities/{strava.RemoteId} {put.FirstOrDefault()?.Body}");
    Log($"intervals.icu upload: {iv.Count} POST{iv.FirstOrDefault()?.Query}, auth '{iv.FirstOrDefault()?.Auth}', file part {iv.FirstOrDefault()?.Fields.ContainsKey("file")}");
    if (up.Count != 1 || f.GetValueOrDefault("sport_type") != "VirtualRide" || f.ContainsKey("trainer") || f.GetValueOrDefault("external_id") != "openbike-" + stem
      || f.GetValueOrDefault("data_type") != "fit" || f.GetValueOrDefault("name") != title || up[0].Auth != "Bearer stub-access") { Fail("Strava upload fields"); return; }
    if (put.Count != 1 || !put[0].Body.Contains("\"sport_type\":\"VirtualRide\"") || !put[0].Body.Contains($"\"name\":\"{title}\"")) { Fail("no type-guard PUT"); return; }
    if (iv.Count != 1 || iv[0].Auth != basic || iv[0].Fields.ContainsKey("file") != true || !iv[0].Query.Contains("name=" + Uri.EscapeDataString(title))) { Fail("intervals.icu upload"); return; }

    // 3. another pass: nothing to do
    var n0 = stub.Requests.Count;
    await Task.Run(() => App.I.Sync.RunOnceAsync(CancellationToken.None));
    App.I.Sync.Kick(); await Until(() => false, 2, sim);
    Log($"second pass: {stub.Requests.Count - n0} requests; queue {Q(stem)}");
    if (stub.Requests.Count != n0 || !All(stem, e => e.State == UploadState.Done)) { Fail("a second pass uploaded again"); return; }

    // 4. auto-upload off, server down: [Upload now] → Pending with a backoff; a rejected key → NeedsAuth, [Connections], [Save & test]
    App.I.SetAutoUpload(false); stub.Status = 503;
    StartRide();
    if (!await Until(() => _ride?.Snapshot is not null, 15, sim)) { Fail("ride 2 did not start"); return; }
    if (!await Until(() => _ride?.Snapshot?.Elapsed.TotalSeconds >= 65, 120, sim)) { Fail("ride 2 stalled"); return; }
    if (await EndRideToSummary(sim) is not { } off) { Fail("no summary after ride 2"); return; }
    var stem2 = _summary!.RideId;
    Log("summary 2, auto-upload off: " + off);
    if (!off.Contains("Auto-upload is off — upload from Connections | [Upload now]") || App.I.Uploads.Entries.Any(e => e.RideId == stem2)) { Fail("auto-upload off row"); return; }
    Press(_summary!, "Upload now");
    if (!await Until(() => All(stem2, e => e.Attempts >= 1), 30, sim)) { Fail("no attempt against the 503 stub: " + Q(stem2)); return; }
    var now = DateTime.UtcNow;
    Log($"ride 2 queue (503): {Q(stem2)}; now {now:HH:mm:ss}");
    if (!All(stem2, e => e.State == UploadState.Pending && e.NextAttemptUtc > now)) { Fail("expected Pending with a future NextAttemptUtc"); return; }
    await Until(() => false, 1.2, sim); // the once-a-second refresh
    var sum2 = Texts(_summary!);
    Log("summary 2: " + sum2);
    if (!sum2.Contains("Strava: Queued — will upload when online | [Retry]") || !sum2.Contains("intervals.icu: Queued — will upload when online | [Retry]")) { Fail("summary 2 rows"); return; }
    Shot(dir, "m4-summary-queued.png"); Log("screenshot m4-summary-queued.png");
    stub.Status = 401; App.I.RetryUpload(stem2, SyncTarget.Intervals); // the key is rejected now
    UploadEntry E(string id, SyncTarget t) => App.I.Uploads.Entries.First(e => e.RideId == id && e.Target == t);
    if (!await Until(() => E(stem2, SyncTarget.Intervals).State == UploadState.NeedsAuth, 30, sim)) { Fail("no NeedsAuth after a 401: " + Q(stem2)); return; }
    await Frames(4);
    var sum3 = Texts(_summary!);
    Log("summary 2, key rejected: " + sum3);
    if (!sum3.Contains("intervals.icu: Check your intervals.icu API key | [Connections]") || !sum3.Contains("Strava: Queued — will upload when online")) { Fail("NeedsAuth row"); return; }
    Shot(dir, "m4-summary-needsauth.png"); Log("screenshot m4-summary-needsauth.png");
    Press(_summary!, "Connections"); await Frames(3);
    var conn = Texts(_connections);
    Log($"[Connections] from the summary: panel open={_connections.Visible} above the summary={_connections.GetParent<CanvasLayer>().Layer > _summary!.Layer}; {conn}");
    if (!_connections.Visible || _connections.GetParent<CanvasLayer>().Layer <= _summary!.Layer) { Fail("Connections didn't open above the summary"); return; }
    if (!conn.Contains("Strava | Pending | [Retry]")) { Fail("no [Retry] on the Connections row of a pending retry"); return; }
    stub.Status = 0; // back up: the key tests fine again; the summary's [Retry] skips Strava's backoff
    if (!Press(_summary!, "Retry")) { Fail("no [Retry] on the summary's queued Strava row"); return; }
    Press(_connections, "Save & test");
    if (!await Until(() => All(stem2, e => e.State == UploadState.Done), 30, sim)) { Fail("not recovered: " + Q(stem2)); return; }
    _connections.Close(); await Until(() => false, 1.2, sim);
    var sum4 = Texts(_summary!);
    Log($"recovered: {Q(stem2)}; summary: {sum4}");
    if (!sum4.Contains("Strava: Uploaded ✓ | [View]") || !sum4.Contains("intervals.icu: Uploaded ✓ | [View]")) { Fail("summary Uploaded rows"); return; }
    Shot(dir, "m4-summary-uploads.png"); Log("screenshot m4-summary-uploads.png");
    Press(_summary!, "OK"); await Frames(3);
    App.I.SetAutoUpload(true);

    // 5. GPX
    var gpx = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(App.I.SettingsPath)!, App.I.Route().Name + ".gpx");
    await SaveGpx(gpx);
    if (!System.IO.File.Exists(gpx)) { Fail("no GPX written"); return; }
    var doc = System.Xml.Linq.XDocument.Load(gpx);
    System.Xml.Linq.XNamespace ns = "http://www.topografix.com/GPX/1/1";
    var pts = doc.Descendants(ns + "trkpt").ToList();
    var p0 = pts.FirstOrDefault();
    Log($"GPX {gpx}: root {doc.Root?.Name}, version {doc.Root?.Attribute("version")?.Value}, name '{doc.Root?.Element(ns + "trk")?.Element(ns + "name")?.Value}', {pts.Count} points,"
      + $" first {p0?.Attribute("lat")?.Value},{p0?.Attribute("lon")?.Value} ele {p0?.Element(ns + "ele")?.Value}, {new System.IO.FileInfo(gpx).Length} bytes");
    if (doc.Root?.Name != ns + "gpx" || pts.Count < 2 || doc.Root.Element(ns + "trk")?.Element(ns + "name")?.Value != App.I.Route().Name) { Fail("GPX shape"); return; }
    await Wait(0.5);
    Shot(dir, "m4-gpx-saved.png"); Log("screenshot m4-gpx-saved.png");
    Log("OK"); App.QuitQuietly(GetTree());
  }
}
