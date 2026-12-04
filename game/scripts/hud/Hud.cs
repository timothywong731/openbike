using Godot;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>In-ride HUD, layout A (docs/superpowers/specs/assets/ride-hud-mockup.html). Designed at 1280x720 and scaled to the viewport height.
/// Init(track[, workout]) once, then Update(snapshot) every frame. With a workout it adds the workout box, interval list, workout graph
/// (in place of the elevation strip), coaching messages, banners and the action bar; 5 s after the workout completes it reverts to the free-ride HUD.
/// Free rides and races add the ghosts: the gap readout, ghost rows in the rider list, elevation-strip markers, the lap timer and lap / race banners.</summary>
public partial class Hud : Control {
  const float DesignH = 720;
  static readonly Color Pwr = new("ff8a2a"), HrC = new("ff4d5e"), HrHeld = new("8a93a3"), Cad = new("3fd6c6"), Ok = new("3ddc84"), Bad = new("ff4d5e");
  static readonly Color PanelBg = new(0.047f, 0.086f, 0.149f, 0.72f);

  Label _pw = null!, _wkg = null!, _hr = null!, _cad = null!, _spd = null!, _km = null!, _time = null!, _climb = null!, _grade = null!, _route = null!, _you = null!;
  Dot _bikeDot = null!, _hrDot = null!, _gradeIcon = null!;
  ElevationStrip _elev = null!; MiniMap _map = null!; PanelContainer _elevPanel = null!;

  /// <summary>Action bar buttons (the hotkeys are handled by RideScene).</summary>
  public event Action? Skip, ToggleErg, EndWorkout;
  public event Action<int>? Nudge;

  /// <summary>Round dot or triangle drawn as geometry (the font has no such glyphs).</summary>
  partial class Dot : Control {
    public Color Color = Colors.White; public int Dir; // 0 = circle, +1 up, -1 down
    public Dot(float size) { CustomMinimumSize = new Vector2(size, size); SizeFlagsVertical = SizeFlags.ShrinkCenter; }
    public override void _Draw() {
      var s = Size; var c = s / 2;
      if (Dir == 0) DrawCircle(c, s.X / 2, Color);
      else { var y = Dir; DrawColoredPolygon([c + new Vector2(0, -y * s.Y / 2), c + new Vector2(s.X / 2, y * s.Y / 2), c + new Vector2(-s.X / 2, y * s.Y / 2)], Color); }
    }
  }

  internal static Label Lbl(string text, string variation = "", Color? color = null, int minW = 0, HorizontalAlignment al = HorizontalAlignment.Left) {
    var l = new Label { Text = text, HorizontalAlignment = al, CustomMinimumSize = new Vector2(minW, 0) };
    if (variation != "") l.ThemeTypeVariation = variation;
    if (color is { } c) l.AddThemeColorOverride("font_color", c);
    return l;
  }
  internal static HBoxContainer Row(int sep = 6, BoxContainer.AlignmentMode a = BoxContainer.AlignmentMode.Begin) { var h = new HBoxContainer { Alignment = a }; h.AddThemeConstantOverride("separation", sep); return h; }
  internal static PanelContainer Panel(Control child) { var p = new PanelContainer { ThemeTypeVariation = "HudPanel", MouseFilter = MouseFilterEnum.Ignore }; p.AddChild(child); return p; }
  internal static Label UnitLbl(string unit, int minW = 0) { var u = Lbl(unit, "Unit", minW: minW); u.SizeFlagsVertical = SizeFlags.ShrinkEnd; return u; }
  internal static HBoxContainer Val(Label v, string unit, int unitW = 0) { var h = Row(4); h.AddChild(v); h.AddChild(UnitLbl(unit, unitW)); return h; }
  internal static VBoxContainer Col(params Control[] c) { var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", -2); foreach (var x in c) v.AddChild(x); return v; }

  // Corner-anchored placement on the 1280x720 design canvas (the root is resized to the scaled viewport).
  static T Place<T>(T c, float x, float y, bool right = false, bool bottom = false) where T : Control {
    c.AnchorLeft = c.AnchorRight = right ? 1 : 0; c.AnchorTop = c.AnchorBottom = bottom ? 1 : 0;
    c.OffsetLeft = right ? -x : x; c.OffsetTop = bottom ? -y : y; c.OffsetRight = c.OffsetLeft; c.OffsetBottom = c.OffsetTop;
    c.GrowHorizontal = right ? GrowDirection.Begin : GrowDirection.End; c.GrowVertical = bottom ? GrowDirection.Begin : GrowDirection.End;
    return c;
  }
  static T Centre<T>(T c, float y, bool bottom = false) where T : Control {
    c.AnchorLeft = c.AnchorRight = 0.5f; c.AnchorTop = c.AnchorBottom = bottom ? 1 : 0;
    c.OffsetLeft = c.OffsetRight = 0; c.OffsetTop = c.OffsetBottom = bottom ? -y : y;
    c.GrowHorizontal = GrowDirection.Both; c.GrowVertical = bottom ? GrowDirection.Begin : GrowDirection.End;
    return c;
  }
  // The bottom strip left of the minimap: the elevation strip, or the workout graph in its place.
  static PanelContainer BottomStrip(Control c) {
    var p = Panel(c);
    p.AnchorLeft = 0; p.AnchorRight = 1; p.AnchorTop = p.AnchorBottom = 1;
    p.OffsetLeft = 24; p.OffsetRight = -24 - 192 - 12; p.OffsetBottom = -22; p.OffsetTop = -22 - 80; p.GrowVertical = GrowDirection.Begin;
    return p;
  }

  public override void _Ready() {
    MouseFilter = MouseFilterEnum.Ignore;
    // top centre: power / HR / cadence, then speed row
    _pw = Lbl("0", "Big", Pwr, 100, HorizontalAlignment.Right); _wkg = Lbl("0.0", "Num", minW: 40, al: HorizontalAlignment.Right);
    _hr = Lbl("--", "Mid", HrC, 62, HorizontalAlignment.Right); _cad = Lbl("0", "Mid", Cad, 62, HorizontalAlignment.Right);
    var pwrBox = Row(4); pwrBox.AddChild(_pw); pwrBox.AddChild(UnitLbl("W")); pwrBox.AddChild(_wkg); pwrBox.AddChild(UnitLbl("w/kg"));
    var top = Row(28, BoxContainer.AlignmentMode.Center);
    top.AddChild(Col(Lbl("POWER", "Cap"), pwrBox)); top.AddChild(Col(Lbl("HEART", "Cap"), Val(_hr, "bpm", 28))); top.AddChild(Col(Lbl("CADENCE", "Cap"), Val(_cad, "rpm", 28)));
    _spd = Lbl("0.0", "Num", minW: 56, al: HorizontalAlignment.Right); _km = Lbl("0.00", "Num", minW: 56, al: HorizontalAlignment.Right);
    _time = Lbl("0:00:00", "Num", minW: 90, al: HorizontalAlignment.Right); _climb = Lbl("0", "Num", minW: 40, al: HorizontalAlignment.Right);
    var sub = Row(22, BoxContainer.AlignmentMode.Center);
    sub.AddChild(Val(_spd, "km/h")); sub.AddChild(Val(_km, "km")); sub.AddChild(_time); sub.AddChild(Val(_climb, "m climbed"));
    var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 6); v.AddChild(top); v.AddChild(sub);
    var topPanel = Panel(v);
    topPanel.AnchorLeft = topPanel.AnchorRight = 0.5f; topPanel.OffsetLeft = topPanel.OffsetRight = 0; topPanel.OffsetTop = 16; topPanel.GrowHorizontal = GrowDirection.Both;
    AddChild(topPanel);

    // top left: sensors; under them (and RideScene's Menu button at y 72) the gap to the race ghost or the PB ghost
    _bikeDot = new Dot(12); _hrDot = new Dot(12);
    var sens = Row(16);
    var bk = Row(6); bk.AddChild(_bikeDot); bk.AddChild(Lbl("Atom", "Small"));
    var hk = Row(6); hk.AddChild(_hrDot); hk.AddChild(Lbl("HR", "Small"));
    sens.AddChild(bk); sens.AddChild(hk);
    AddChild(Place(Panel(sens), 24, 16));
    _gapCap = Lbl("", "Cap"); _gapVal = Lbl("", "Mid", minW: 116, al: HorizontalAlignment.Right); _gapWord = Lbl("", "Small"); _gapWord.SizeFlagsVertical = SizeFlags.ShrinkEnd;
    var gv = Row(4); gv.AddChild(_gapVal); gv.AddChild(_gapWord);
    AddChild(_gapPanel = Place(Panel(Col(_gapCap, gv)), 24, 130)); _gapPanel.Visible = false;

    // top right: grade chip, then route and lap
    _gradeIcon = new Dot(16) { Dir = 1 }; _grade = Lbl("0.0%", "Chip", minW: 62);
    var gr = Row(8); gr.AddChild(_gradeIcon); gr.AddChild(_grade);
    AddChild(Place(Panel(gr), 24, 16, right: true));
    _route = Lbl("", "Small", al: HorizontalAlignment.Right);
    AddChild(Place(Panel(_route), 24, 72, right: true));

    // right: rider list, you (highlighted) and a row per ghost, leader on top
    _you = Lbl("0.0 w/kg", "Small", al: HorizontalAlignment.Right);
    var name = Lbl("You", "Small"); name.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    var me = Row(12); me.AddChild(name); me.AddChild(_you);
    var meBox = _meRow = RiderRow(new Color(1, 0.541f, 0.165f, 0.25f));
    meBox.AddChild(me);
    _riders = new VBoxContainer(); _riders.AddThemeConstantOverride("separation", 0); _riders.AddChild(meBox);
    var riders = Panel(_riders);
    riders.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = PanelBg, CornerRadiusTopLeft = 10, CornerRadiusTopRight = 10, CornerRadiusBottomLeft = 10, CornerRadiusBottomRight = 10, ContentMarginTop = 4, ContentMarginBottom = 4 });
    AddChild(Place(riders, 24, 130, right: true));

    // bottom: elevation strip (left) and minimap (right)
    _elev = new ElevationStrip { CustomMinimumSize = new Vector2(0, 56) };
    AddChild(_elevPanel = BottomStrip(_elev));
    _map = new MiniMap { CustomMinimumSize = new Vector2(164, 164) };
    AddChild(Place(Panel(_map), 24, 22, right: true, bottom: true));

    // centre, under the top panel: lap and race banners (a workout's box sits here, but workouts have no ghosts)
    _bTitle = Lbl("", "Mid", al: HorizontalAlignment.Center); _bText = Lbl("", "Num"); _bDelta = Lbl("", "Num");
    var line = Row(0, BoxContainer.AlignmentMode.Center); line.AddChild(_bText); line.AddChild(_bDelta);
    var bc = Col(_bTitle, line); bc.AddThemeConstantOverride("separation", 2);
    AddChild(_gBanner = Centre(Panel(bc), 172)); Fade(_gBanner, false, FadeS);

    IgnoreMouse(this);
    GetViewport().SizeChanged += Fit; Fit();
  }

  static void IgnoreMouse(Node n) { foreach (var c in n.GetChildren()) { if (c is Control ctl) ctl.MouseFilter = MouseFilterEnum.Ignore; IgnoreMouse(c); } }

  // Scale the 720p design to the viewport height so panels and fonts grow on 1080p and Android.
  void Fit() {
    var vp = GetViewportRect().Size; var k = vp.Y / DesignH;
    Scale = new Vector2(k, k); Position = Vector2.Zero; Size = vp / k;
  }

  public override void _ExitTree() { GetViewport().SizeChanged -= Fit; }

  // ---------- workout mode ----------
  const double FadeS = 0.4, CompleteS = 5;
  bool _wkMode;
  WorkoutPanel _box = null!; IntervalList _list = null!; WorkoutGraph _graph = null!; Control _graphPanel = null!, _bar = null!;
  PanelContainer _msgPanel = null!, _banner = null!; Label _msg = null!, _bannerTitle = null!, _bannerSub = null!;
  Button? _ergBtn; Button _endBtn = null!; string _endText = "";
  double _doneS, _endArmS; int _lBanner; bool? _lErgBtn;

  // ---------- road network: the junction prompt (centre-top, under the top panel), the network minimap, the strip off route ----------
  const float PromptY = 176;
  JunctionPrompt? _junction; NetworkCursor? _cursor; double _aheadS;

  /// <summary>A ride on a road network: call after Init. The prompt's buttons take taps (added after every IgnoreMouse).</summary>
  public void InitNetwork(NetworkCursor cursor, RouteTrack track) {
    _cursor = cursor; _map.InitNetwork(track.Graph, track.Plan);
    AddChild(_junction = Centre(new JunctionPrompt(cursor) { Theme = Ui.Theme }, PromptY));
  }

  /// <summary>Left/Up/Right/Down while a junction prompt shows: true when it picked a way.</summary>
  public bool JunctionKey(Key k) => _junction?.Press(k) == true;
  /// <summary>Dev: the junction prompt (null off a road network).</summary>
  internal JunctionPrompt? Junction => _junction;

  void UpdateNetwork(NetworkCursor c) {
    _junction!.Refresh();
    var y = _wkMode ? 172 + _box.Size.Y + 10 : PromptY; // under the workout box in a workout
    if (_junction.OffsetTop != y) _junction.OffsetTop = _junction.OffsetBottom = y;
    _gBanner.OffsetTop = _gBanner.OffsetBottom = _junction.Visible ? y + _junction.Size.Y + 10 : 172; // lap banners below a prompt
    if (c.OnRoute) { if (_elev.Ahead) _elev.ShowLap(); }
    else if ((_aheadS -= GetProcessDeltaTime()) <= 0) { _aheadS = 0.5; _elev.ShowAhead(c.AheadProfile(2000)); } // off route: the next 2 km
  }

  public void Init(RouteTrack track, Workout? workout = null, int ftpW = 200) {
    _elev.Init(track); _map.Init(track);
    if (workout is null) return;
    _wkMode = true;
    _graph = new WorkoutGraph { CustomMinimumSize = new Vector2(0, 56) }; _graph.SetWorkout(workout, ftpW);
    AddChild(_graphPanel = BottomStrip(_graph)); _elevPanel.Visible = false;
    AddChild(_box = Centre(new WorkoutPanel(workout), 172));
    AddChild(_list = Place(new IntervalList(workout, ftpW), 24, 130));
    // mid-screen: coaching message (above the action bar) and the paused / complete banner (over the rider)
    _msg = Lbl("", "Num", al: HorizontalAlignment.Center); _msg.AutowrapMode = TextServer.AutowrapMode.WordSmart;
    AddChild(_msgPanel = Centre(Panel(_msg), 22 + 80 + 12 + 48 + 14, bottom: true)); Fade(_msgPanel, false, FadeS);
    _bannerTitle = Lbl("", "Mid", al: HorizontalAlignment.Center); _bannerSub = Lbl("Resistance released", "Small", al: HorizontalAlignment.Center);
    var bv = Col(_bannerTitle, _bannerSub); bv.AddThemeConstantOverride("separation", 2);
    AddChild(_banner = Centre(Panel(bv), 330)); Fade(_banner, false, FadeS);
    IgnoreMouse(this);

    // bottom-centre action bar, above the graph; added after IgnoreMouse so its buttons take clicks and touches.
    // Ui.Button is FocusMode.None: a clicked button never takes focus, so Tab/Space/Enter can't move focus or re-press it.
    var bar = Row(10); bar.Theme = Ui.Theme; bar.MouseFilter = MouseFilterEnum.Ignore;
    _endText = workout.IsRampTest ? "End test" : "End workout";
    if (!workout.IsRampTest) {
      bar.AddChild(Ui.Button("−5 %", () => Nudge?.Invoke(-5), minW: 80, minH: Ui.MinTap)); bar.AddChild(Ui.Button("+5 %", () => Nudge?.Invoke(5), minW: 80, minH: Ui.MinTap));
      bar.AddChild(_ergBtn = Ui.Button("ERG", () => ToggleErg?.Invoke(), minW: 80, minH: Ui.MinTap)); bar.AddChild(Ui.Button("Skip ▶", () => Skip?.Invoke(), minW: 96, minH: Ui.MinTap));
    }
    bar.AddChild(_endBtn = Ui.Button(_endText, OnEnd, minW: 190, minH: Ui.MinTap)); // 190: "Tap again to end" fits, so the button doesn't move under the finger
    AddChild(_bar = Centre(bar, 22 + 80 + 12, bottom: true));
  }

  // End needs a second tap within 3 s: a stray tap must not throw away the workout.
  void OnEnd() {
    if (_endArmS > 0) { _endArmS = 0; _endBtn.Text = _endText; EndWorkout?.Invoke(); }
    else { _endArmS = 3; _endBtn.Text = "Tap again to end"; }
  }

  void UpdateWorkout(RideSnapshot s, WorkoutState ws) {
    var dt = GetProcessDeltaTime();
    _box.Update(s, ws, dt); _list.Update(ws);
    _graph.Progress = ws.TotalS > 0 ? Math.Clamp(ws.ElapsedS / ws.TotalS, 0, 1) : 0; // gapped workouts can run past TotalS
    if (_ergBtn is not null && s.ErgEnabled != _lErgBtn) { _lErgBtn = s.ErgEnabled; Ui.Mark(_ergBtn, s.ErgEnabled); }
    if (_endArmS > 0 && (_endArmS -= dt) <= 0) _endBtn.Text = _endText;

    // coaching message: fades in, stays for its 10 s window, fades out (keeping its text); hidden while paused
    if (ws.Message is { } m && m != _msg.Text) {
      _msg.Text = m;
      var w = _msg.GetThemeFont("font").GetStringSize(m, HorizontalAlignment.Left, -1, _msg.GetThemeFontSize("font_size")).X;
      _msg.CustomMinimumSize = new Vector2(Math.Min(w + 2, 720), 0); // one line up to 720 px, then wrap
    }
    Fade(_msgPanel, ws.Message is not null && !ws.Paused, dt);

    if (ws.Complete) _doneS += dt;
    var banner = ws.Complete ? 2 : ws.Paused ? (ws.ElapsedS == 0 ? 3 : 1) : 0; // 3 = not started yet
    if (banner != 0 && banner != _lBanner) {
      _lBanner = banner; _bannerTitle.Text = banner == 3 ? "Pedal to start" : banner == 1 ? "Workout paused — pedal to resume" : "Workout complete!"; _bannerSub.Visible = banner != 2;
    }
    Fade(_banner, banner != 0, dt);
    if (_doneS >= CompleteS) { // back to the free-ride HUD
      _wkMode = false;
      foreach (var c in new[] { _box, _list, _graphPanel, _bar, _msgPanel, _banner }) c.Visible = false;
      _elevPanel.Visible = true;
    }
  }

  static void Fade(Control c, bool on, double dt) {
    var a = Mathf.MoveToward(c.Modulate.A, on ? 1f : 0f, (float)(dt / FadeS));
    if (a != c.Modulate.A) c.Modulate = new Color(1, 1, 1, a);
    if (c.Visible != a > 0) c.Visible = a > 0;
  }

  // Last shown values: text is only rebuilt when the displayed value changes.
  bool _lHrHeld;
  int _lPw = -1, _lHr = -2, _lCad = -1, _lSpd = -1, _lKm = -1, _lSec = -1, _lClimb = -1, _lWkg = -1, _lGrade = int.MinValue, _lLap = -1, _lLapSec = -2, _lDir;
  static readonly System.Globalization.CultureInfo Inv = System.Globalization.CultureInfo.InvariantCulture;

  public void Update(RideSnapshot s) {
    if (s.PowerW != _lPw) { _lPw = s.PowerW; _pw.Text = s.PowerW.ToString(Inv); }
    var wkg = (int)Math.Round(s.WattsPerKg * 10);
    if (wkg != _lWkg) { _lWkg = wkg; var t = s.WattsPerKg.ToString("0.0", Inv); _wkg.Text = t; _you.Text = t + " w/kg"; }
    var hr = s.HeartRate ?? s.HeldHeartRate ?? -1; var held = s.HeartRate is null && s.HeldHeartRate is not null; // held: last value, grey, while HR reconnects
    if (hr != _lHr || held != _lHrHeld) { _lHr = hr; _lHrHeld = held; _hr.Text = hr >= 0 ? hr.ToString(Inv) : "--"; _hr.AddThemeColorOverride("font_color", held ? HrHeld : HrC); }
    var cad = (int)Math.Round(s.CadenceRpm);
    if (cad != _lCad) { _lCad = cad; _cad.Text = cad.ToString(Inv); }
    var spd = (int)Math.Round(s.SpeedKmh * 10);
    if (spd != _lSpd) { _lSpd = spd; _spd.Text = s.SpeedKmh.ToString("0.0", Inv); }
    var km = (int)Math.Round(s.DistanceM / 10);
    if (km != _lKm) { _lKm = km; _km.Text = (s.DistanceM / 1000).ToString("0.00", Inv); }
    var sec = (int)s.Elapsed.TotalSeconds;
    if (sec != _lSec) { _lSec = sec; _time.Text = $"{sec / 3600}:{sec / 60 % 60:00}:{sec % 60:00}"; }
    var cl = (int)Math.Round(s.ClimbedM);
    if (cl != _lClimb) { _lClimb = cl; _climb.Text = cl.ToString(Inv); }
    var g = (int)Math.Round(s.GradePct * 10);
    if (g != _lGrade) {
      _lGrade = g; _grade.Text = Math.Abs(s.GradePct).ToString("0.0", Inv) + "%";
    }
    var dir = s.GradePct < 0 ? -1 : 1; // from the unrounded grade; _lDir 0 = not yet set, so the first Update always sets it
    if (dir != _lDir) { _lDir = dir; _gradeIcon.Dir = dir; _gradeIcon.QueueRedraw(); }
    var timed = s.Workout is null && s.Race?.Phase != RacePhase.Finished; // the lap timer; a workout (and a finished race) keeps "lap N"
    var lap = timed ? s.Race?.Lap ?? s.Lap : s.Lap; var lapSec = timed ? (int)s.LapElapsedS : -1;
    if (lap != _lLap || lapSec != _lLapSec) {
      _lLap = lap; _lLapSec = lapSec;
      _route.Text = !timed ? $"{s.RouteName} · lap {lap}" : $"{s.RouteName} · Lap {lap}{(s.Race is { } r ? "/" + r.Laps.ToString(Inv) : "")} · {lapSec / 60}:{lapSec % 60:00}";
    }
    SetDot(_bikeDot, s.BikeLink); SetDot(_hrDot, s.HrLink);
    _elev.SetFraction(s.LapFraction); _map.SetPosition(s.Position.E, s.Position.N);
    if (_cursor is { } c) UpdateNetwork(c);
    if (_wkMode && s.Workout is { } ws) UpdateWorkout(s, ws);
    else if (s.Workout is null) UpdateGhosts(s);
  }

  // ---------- ghosts (free ride and race) ----------
  internal static readonly Color Behind = new("ff6b6b");
  static readonly Color ChipBg = new(0.541f, 0.576f, 0.639f, 0.3f);
  PanelContainer _gapPanel = null!, _gBanner = null!; Label _gapCap = null!, _gapVal = null!, _gapWord = null!, _bTitle = null!, _bText = null!, _bDelta = null!;
  VBoxContainer _riders = null!; Control _meRow = null!;
  sealed class GhostRow { public Control Row = null!; public Label Gap = null!; public int K = int.MinValue; }
  readonly Dictionary<string, GhostRow> _ghostRows = new();
  readonly List<(double D, Control Row)> _order = new();
  double _bannerS; RacePhase? _lPhase; int _lGapK = int.MinValue; string? _lGapTag;

  /// <summary>"4.2 s" (tenths) under a minute, then "1:05".</summary>
  internal static string Mag(double s) {
    var a = Math.Round(Math.Abs(s), 1, MidpointRounding.AwayFromZero);
    if (a < 60) return a.ToString("0.0", Inv) + " s";
    var t = (int)Math.Round(a, MidpointRounding.AwayFromZero); return $"{t / 60}:{t % 60:00}";
  }
  /// <summary>"+4.2 s" behind or slower, "−3.1 s" ahead or faster (a real minus sign), "0.0 s" even.</summary>
  internal static string Signed(double s) { var m = Mag(s); return (m == "0.0 s" ? "" : s > 0 ? "+" : "−") + m; }
  /// <summary>"You win by 12.3 s!", "Ghost wins by 4.1 s", or "Finished in 6:12.4" without an opponent (a tie is a win).</summary>
  internal static string FinishText(RaceResult r) => r.GhostTimeS is not { } gt ? $"Finished in {RacePicker.LapTime(r.TimeS)}"
    : Won(r) ? $"You win by {Mag(gt - r.TimeS)}!" : $"Ghost wins by {Mag(r.TimeS - gt)}";
  internal static bool Won(RaceResult r) => r.GhostTimeS is { } gt && gt >= r.TimeS;
  static Color GapColor(double s) => Math.Abs(s) <= 0.5 ? Colors.White : s > 0 ? Behind : Ok;
  static int Tenths(double s) => (int)Math.Round(s * 10, MidpointRounding.AwayFromZero);

  static PanelContainer RiderRow(Color bg) {
    var p = new PanelContainer { CustomMinimumSize = new Vector2(220, 0) };
    p.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = bg, ContentMarginLeft = 12, ContentMarginRight = 12, ContentMarginTop = 6, ContentMarginBottom = 6 });
    return p;
  }

  GhostRow NewGhostRow(string tag) {
    var chip = new PanelContainer();
    chip.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = ChipBg, CornerRadiusTopLeft = 6, CornerRadiusTopRight = 6, CornerRadiusBottomLeft = 6, CornerRadiusBottomRight = 6, ContentMarginLeft = 8, ContentMarginRight = 8 });
    chip.AddChild(Lbl(tag, "Small", GhostRider.TintFor(tag)));
    var gap = Lbl("", "Small", al: HorizontalAlignment.Right); gap.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    var r = Row(12); r.AddChild(chip); r.AddChild(gap);
    var box = RiderRow(Colors.Transparent); box.AddChild(r);
    box.MouseFilter = MouseFilterEnum.Ignore; IgnoreMouse(box);
    _riders.AddChild(box);
    return new GhostRow { Row = box, Gap = gap };
  }

  void Banner(string title, Color titleColor, string text = "", string delta = "", Color deltaColor = default, double seconds = 5, bool big = false) {
    _bTitle.Text = title; _bTitle.Visible = title != ""; _bTitle.ThemeTypeVariation = big ? "Big" : "Mid"; _bTitle.AddThemeColorOverride("font_color", titleColor);
    _bText.Text = text; _bText.Visible = text != ""; _bDelta.Text = delta; _bDelta.Visible = delta != ""; _bDelta.AddThemeColorOverride("font_color", deltaColor);
    _bannerS = seconds;
  }

  void UpdateGhosts(RideSnapshot s) {
    var dt = GetProcessDeltaTime();
    var gs = s.Ghosts ?? [];

    // gap readout: the race ghost, else the PB ghost, else the only one; hidden without one
    GhostView? g = null;
    foreach (var x in gs) if (g is null || x.Label == "PB") g = x;
    var on = g?.GapS is not null;
    if (_gapPanel.Visible != on) _gapPanel.Visible = on;
    if (on) {
      var v = g!.GapS!.Value; var k = Tenths(v);
      if (k != _lGapK) {
        _lGapK = k; var m = Signed(v); var c = GapColor(v);
        _gapVal.Text = m; _gapWord.Text = m[0] == '+' ? "behind" : m[0] == '−' ? "ahead" : "even";
        _gapVal.AddThemeColorOverride("font_color", c); _gapWord.AddThemeColorOverride("font_color", c);
      }
      if (g.Label != _lGapTag) { _lGapTag = g.Label; _gapCap.Text = "GAP TO " + g.Label.ToUpperInvariant(); _gapCap.AddThemeColorOverride("font_color", GhostRider.TintFor(g.Label)); }
    }

    // rider list: a row per ghost, with you, ordered by distance
    foreach (var x in gs) if (!_ghostRows.ContainsKey(x.Label)) _ghostRows[x.Label] = NewGhostRow(x.Label);
    if (_ghostRows.Count != gs.Count) // labels are unique, so some row's ghost has gone
      foreach (var tag in _ghostRows.Keys.ToList()) {
        var found = false; foreach (var x in gs) found |= x.Label == tag;
        if (!found) { var row = _ghostRows[tag].Row; _riders.RemoveChild(row); row.QueueFree(); _ghostRows.Remove(tag); }
      }
    _order.Clear(); _order.Add((s.RouteProgressM, _meRow)); // ghosts ride route progress (on the single loop it is the ride distance)
    foreach (var x in gs) {
      var r = _ghostRows[x.Label]; _order.Add((x.DistanceM, r.Row));
      var k = x.GapS is { } v ? Tenths(v) : int.MinValue + 1;
      if (k != r.K) { r.K = k; r.Gap.Text = x.GapS is { } w ? Signed(w) : ""; r.Gap.AddThemeColorOverride("font_color", x.GapS is { } c ? GapColor(c) : Colors.White); }
    }
    _order.Sort((a, b) => b.D.CompareTo(a.D));
    for (var i = 0; i < _order.Count; i++) if (_order[i].Row.GetIndex() != i) _riders.MoveChild(_order[i].Row, i);

    _elev.SetGhosts(gs);

    // lap and race banners; a race's last lap and its finish arrive on the same frame, and the finish wins
    if (s.LapCompleted is { } e) {
      var rank = e.DeltaVsPbS is null ? "" : e.Rank switch { 1 => "New PB!", 2 => "2nd best", 3 => "3rd best", _ => "" }; // no rank on the very first lap
      var lapText = $"Lap {e.Lap.ToString(Inv)} · {RacePicker.LapTime(e.TimeS)}";
      if (e.DeltaVsPbS is { } d) Banner(rank, Ok, lapText + " · ", $"{Signed(d)} vs PB", d <= 0 ? Ok : Behind);
      else Banner(rank, Ok, lapText);
    }
    var ph = s.Race?.Phase;
    if (ph != _lPhase) {
      _lPhase = ph;
      if (ph == RacePhase.Waiting) Banner("Pedal to start the race", Colors.White, seconds: double.PositiveInfinity);
      else if (ph == RacePhase.Racing) Banner("GO!", Ok, seconds: 1.5, big: true);
      else if (ph == RacePhase.Finished && s.Race!.Result is { } res) Banner(FinishText(res), Won(res) ? Ok : Colors.White, "", res.NewPb ? "New personal best!" : "", Ok);
    }
    Fade(_gBanner, (_bannerS -= dt) > 0, dt);
  }

  static void SetDot(Dot d, LinkState l) { var c = l == LinkState.Connected ? Ok : Bad; if (d.Color != c) { d.Color = c; d.QueueRedraw(); } }
}
