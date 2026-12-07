using Godot;
using OpenBike.Core.Devices;
using OpenBike.Core.Display;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>In-ride HUD, laid out like the reference app's (layout and information only; OpenBike's own colours, font and glyphs):
/// power card top-left (one hero number), a top-centre banner (speed, distance, elevation gained, elapsed; the lap's progress bar; route,
/// lap and distance to go; draft and ghost-gap chips), the minimap top-right with the grade chip on it, the rider list down the right
/// edge, a large Menu pill bottom-left, the rolling power graph and the elevation strip along the bottom, an auto-hiding action bar and
/// a lap / PB banner under the top banner. Designed at 1280x720 and scaled to the viewport height.
/// Init(track[, workout]) once, then Update(snapshot) every frame. With a workout the banner carries the workout block (target, 3 s
/// power, HR, cadence), the interval list takes the top-left in place of the power card (the workout block carries the sensor link dots) and the plan graph (actual power drawn over it)
/// takes the bottom; 5 s after the workout completes it reverts to the free-ride HUD.
/// Free rides and races add the ghosts: the gap chip, ghost rows in the rider list, ghost dots on the progress bar and the elevation
/// strip, the lap timer and the lap / race banners. With computer riders (InitBots) the rider list adds the nearest bots, the banner a
/// draft chip, a pace group its panel and Race the bots the live results board.</summary>
public partial class Hud : Control {
  const float DesignH = 720, Edge = 16, Top = 12, BottomRowH = 84;
  internal static readonly Color Pwr = new("ff8a2a"), HrC = new("ff4d5e"), HrHeld = new("8a93a3"), Cad = new("3fd6c6"), Ok = new("3ddc84"), Bad = new("ff4d5e");
  static readonly Color Air = new("8fd3ff"); // speed and elevation in the banner: the reference's alternate colour role, OpenBike's own blue
  static readonly Color PanelBg = new(0.047f, 0.086f, 0.149f, 0.72f);

  // power card
  PanelContainer _card = null!; Label _pw = null!, _hr = null!, _cad = null!; Dot _bikeDot = null!, _hrDot = null!;
  // top banner
  PanelContainer _top = null!; VBoxContainer _topV = null!; HBoxContainer _chips = null!;
  Label _spd = null!, _km = null!, _climb = null!, _time = null!, _route = null!, _lapChip = null!, _lapTime = null!, _toGo = null!;
  LapBar _lapBar = null!;
  // minimap, rider list, bottom row
  MiniMap _map = null!; Label _grade = null!; Dot _gradeIcon = null!;
  PanelContainer _ridersPanel = null!;
  ElevationStrip _elev = null!; PanelContainer _elevPanel = null!; PowerGraph _pgraph = null!; PanelContainer _pgPanel = null!;
  double _loopM;

  /// <summary>Action bar buttons (the hotkeys are handled by RideScene).</summary>
  public event Action? Skip, ToggleErg, EndWorkout;
  public event Action<int>? Nudge;
  /// <summary>The Menu pill (Esc has no touch equivalent): RideScene opens the ride menu.</summary>
  public event Action? Menu;

  /// <summary>Round dot or triangle drawn as geometry (the font has no such glyphs).</summary>
  internal partial class Dot : Control {
    public Color Color = Colors.White; public int Dir; // 0 = circle, +1 up, -1 down
    public Dot(float size) { CustomMinimumSize = new Vector2(size, size); SizeFlagsVertical = SizeFlags.ShrinkCenter; }
    public override void _Draw() {
      var s = Size; var c = s / 2;
      if (Dir == 0) DrawCircle(c, s.X / 2, Color);
      else { var y = Dir; DrawColoredPolygon([c + new Vector2(0, -y * s.Y / 2), c + new Vector2(s.X / 2, y * s.Y / 2), c + new Vector2(-s.X / 2, y * s.Y / 2)], Color); }
    }
  }

  /// <summary>The banner's lap progress: an orange fill on a grey track, a dot per ghost in its colour. Redrawn when something moved a pixel.</summary>
  sealed partial class LapBar : Control {
    float _f, _drawn = -10; readonly List<(float F, Color C)> _ghosts = new(), _ghostsDrawn = new();
    public void Set(double f) { _f = (float)Math.Clamp(f, 0, 1); if (Math.Abs(_f * Size.X - _drawn) >= 1) QueueRedraw(); }
    public void SetGhosts(IReadOnlyList<GhostView> gs, double lapM) {
      var dirty = gs.Count != _ghostsDrawn.Count; _ghosts.Clear();
      for (var i = 0; i < gs.Count; i++) {
        var g = ((float)(gs[i].DistanceM % lapM / lapM), GhostRider.TintFor(gs[i].Label)); _ghosts.Add(g);
        dirty |= !dirty && Math.Abs((g.Item1 - _ghostsDrawn[i].F) * Size.X) >= 1;
      }
      if (dirty) QueueRedraw();
    }
    public override void _Draw() {
      var r = Size.Y / 2;
      DrawRect(new Rect2(Vector2.Zero, Size), new Color(1, 1, 1, 0.2f));
      _drawn = _f * Size.X;
      if (_drawn > 0) DrawRect(new Rect2(0, 0, _drawn, Size.Y), Pwr);
      _ghostsDrawn.Clear(); _ghostsDrawn.AddRange(_ghosts);
      foreach (var (f, c) in _ghosts) { var p = new Vector2(f * Size.X, r); DrawCircle(p, r + 3, PanelBg with { A = 1 }); DrawCircle(p, r + 1.5f, c); }
    }
  }

  internal static Label Lbl(string text, string variation = "", Color? color = null, int minW = 0, HorizontalAlignment al = HorizontalAlignment.Left) {
    var l = new Label { Text = text, HorizontalAlignment = al, CustomMinimumSize = new Vector2(minW, 0) };
    if (variation != "") l.ThemeTypeVariation = variation;
    if (color is { } c) l.AddThemeColorOverride("font_color", c);
    return l;
  }
  internal static Label Sized(Label l, int px) { l.AddThemeFontSizeOverride("font_size", px); return l; }
  internal static HBoxContainer Row(int sep = 6, BoxContainer.AlignmentMode a = BoxContainer.AlignmentMode.Begin) { var h = new HBoxContainer { Alignment = a }; h.AddThemeConstantOverride("separation", sep); return h; }
  internal static PanelContainer Panel(Control child) { var p = new PanelContainer { ThemeTypeVariation = "HudPanel", MouseFilter = MouseFilterEnum.Ignore }; p.AddChild(child); return p; }
  internal static Label UnitLbl(string unit, int minW = 0) { var u = Lbl(unit, "Unit", minW: minW); u.SizeFlagsVertical = SizeFlags.ShrinkEnd; return u; }
  internal static HBoxContainer Val(Label v, string unit, int unitW = 0) { var h = Row(4); h.AddChild(v); h.AddChild(UnitLbl(unit, unitW)); return h; }
  internal static VBoxContainer Col(params Control[] c) { var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", -2); foreach (var x in c) v.AddChild(x); return v; }
  internal static StyleBoxFlat Rounded(Color bg, int r = 6, int mx = 8, int my = 2) => new() { BgColor = bg, CornerRadiusTopLeft = r, CornerRadiusTopRight = r,
    CornerRadiusBottomLeft = r, CornerRadiusBottomRight = r, ContentMarginLeft = mx, ContentMarginRight = mx, ContentMarginTop = my, ContentMarginBottom = my };
  internal static PanelContainer Chip(Control c, Color bg) { var p = new PanelContainer(); p.AddThemeStyleboxOverride("panel", Rounded(bg)); p.AddChild(c); return p; }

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
  static void SetY(Control c, float y) { if (c.OffsetTop != y) c.OffsetTop = c.OffsetBottom = y; }
  // A panel in the bottom row between two anchors (fractions of the width), offset by left / right.
  static PanelContainer BottomPanel(Control c, float from, float to, float left, float right) {
    var p = Panel(c);
    p.AnchorLeft = from; p.AnchorRight = to; p.AnchorTop = p.AnchorBottom = 1;
    p.OffsetLeft = left; p.OffsetRight = right; p.OffsetBottom = -Edge; p.OffsetTop = -Edge - BottomRowH; p.GrowVertical = GrowDirection.Begin;
    return p;
  }
  const float MenuW = 132, GraphLeft = Edge + MenuW + 12, Split = 0.55f;

  public override void _Ready() {
    MouseFilter = MouseFilterEnum.Ignore;

    // top left: the power card, one hero number, cadence and heart rate under it, the sensor links in its corner
    _pw = Sized(Lbl("0", "Big", Pwr, 140, HorizontalAlignment.Right), 64);
    _bikeDot = new Dot(10); _hrDot = new Dot(10);
    var bike = Row(5); bike.AddChild(_bikeDot); bike.AddChild(Lbl("Atom", "Cap"));
    var hrl = Row(5); hrl.AddChild(_hrDot); hrl.AddChild(Lbl("HR", "Cap"));
    var w = Lbl("W", "Mid"); w.SizeFlagsVertical = SizeFlags.ShrinkEnd;
    var side = new VBoxContainer(); side.AddThemeConstantOverride("separation", -2);
    side.AddChild(bike); side.AddChild(hrl); side.AddChild(new Control { SizeFlagsVertical = SizeFlags.ExpandFill }); side.AddChild(w);
    var hero = Row(6); hero.AddChild(_pw); hero.AddChild(side);
    _cad = Lbl("0", "Num", Cad, 44, HorizontalAlignment.Right); _hr = Lbl("--", "Num", HrC, 44, HorizontalAlignment.Right);
    var sub = Row(4); sub.AddChild(_cad); sub.AddChild(UnitLbl("rpm")); sub.AddChild(new Control { CustomMinimumSize = new Vector2(14, 0) }); sub.AddChild(_hr); sub.AddChild(UnitLbl("bpm"));
    var cv = Col(hero, sub); cv.AddThemeConstantOverride("separation", -10);
    AddChild(_card = Place(Panel(cv), Edge, Top));

    // top centre: the banner
    _spd = Lbl("0.0", "Mid", Air, 66, HorizontalAlignment.Right); _km = Lbl("0.00", "Mid", minW: 76, al: HorizontalAlignment.Right);
    _climb = Lbl("0", "Mid", Air, 50, HorizontalAlignment.Right); _time = Lbl("0:00", "Mid", minW: 96, al: HorizontalAlignment.Right);
    var nums = Row(0);
    foreach (var c in new[] { Val(_spd, "km/h"), Val(_km, "km"), Val(_climb, "m"), Val(_time, "") }) { c.SizeFlagsHorizontal = SizeFlags.ExpandFill; c.Alignment = BoxContainer.AlignmentMode.Center; nums.AddChild(c); }
    _lapBar = new LapBar { CustomMinimumSize = new Vector2(0, 8) };
    _route = Lbl("", "Small"); _route.SizeFlagsHorizontal = SizeFlags.ExpandFill; _route.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; _route.CustomMinimumSize = new Vector2(40, 0);
    _lapChip = Lbl("", "Cap", Colors.White); _lapTime = Lbl("", "Small", minW: 44, al: HorizontalAlignment.Right); _toGo = Lbl("", "Small", Pwr, 70, HorizontalAlignment.Right);
    var info = Row(10); info.AddChild(_route); info.AddChild(Chip(_lapChip, new Color(1, 1, 1, 0.16f))); info.AddChild(_lapTime); info.AddChild(_toGo);
    _gapCap = Lbl("", "Cap"); _gapVal = Lbl("", "Small", minW: 64, al: HorizontalAlignment.Right); _gapWord = Lbl("", "Cap");
    var gr = Row(6); gr.AddChild(_gapCap); gr.AddChild(_gapVal); gr.AddChild(_gapWord);
    _chips = Row(12, BoxContainer.AlignmentMode.Center); _chips.AddChild(_gapChip = Chip(gr, new Color(1, 1, 1, 0.1f))); _gapChip.Visible = _chips.Visible = false;
    _topV = new VBoxContainer(); _topV.AddThemeConstantOverride("separation", 5);
    foreach (var c in new Control[] { nums, _lapBar, info, _chips }) _topV.AddChild(c);
    _top = Centre(Panel(_topV), Top); _top.CustomMinimumSize = new Vector2(520, 0);
    AddChild(_top);

    // top right: the minimap with the grade chip on its corner, the rider list under it
    _map = new MiniMap { CustomMinimumSize = new Vector2(208, 140) };
    _gradeIcon = new Dot(12) { Dir = 1 }; _grade = Lbl("0.0%", "Num", minW: 52, al: HorizontalAlignment.Right);
    var gc = Row(6); gc.AddChild(_gradeIcon); gc.AddChild(_grade);
    var gradeChip = Chip(gc, PanelBg with { A = 0.85f });
    gradeChip.AnchorLeft = gradeChip.AnchorRight = 1; gradeChip.OffsetLeft = gradeChip.OffsetRight = -4; gradeChip.OffsetTop = gradeChip.OffsetBottom = 4; gradeChip.GrowHorizontal = GrowDirection.Begin;
    _map.AddChild(gradeChip);
    var mapPanel = Panel(_map); mapPanel.AddThemeStyleboxOverride("panel", Rounded(PanelBg, 10, 4, 4));
    AddChild(Place(mapPanel, Edge, Top, right: true));
    BuildRiders();
    AddChild(_ridersPanel = Place(Panel(_riders), Edge, Top + 148 + 10, right: true));
    _ridersPanel.AddThemeStyleboxOverride("panel", Rounded(PanelBg with { A = 0.5f }, 8, 0, 4));

    // bottom: the power graph and the elevation strip (the Menu pill and the action bar are added last: they take taps)
    _pgraph = new PowerGraph();
    AddChild(_pgPanel = BottomPanel(_pgraph, 0, Split, GraphLeft, -6));
    _pgPanel.AddThemeStyleboxOverride("panel", Rounded(PanelBg with { A = 0.45f }, 10, 8, 6));
    _elev = new ElevationStrip { CustomMinimumSize = new Vector2(0, 56) };
    AddChild(_elevPanel = BottomPanel(_elev, Split, 1, 6, -Edge));

    // under the top banner: lap and race banners (a workout's box is part of the banner; workouts have no ghosts)
    _bTitle = Lbl("", "Mid", al: HorizontalAlignment.Center); _bText = Lbl("", "Num"); _bDelta = Lbl("", "Num");
    var line = Row(0, BoxContainer.AlignmentMode.Center); line.AddChild(_bText); line.AddChild(_bDelta);
    var bc = Col(_bTitle, line); bc.AddThemeConstantOverride("separation", 2);
    AddChild(_gBanner = Centre(Panel(bc), 172)); Fade(_gBanner, false, FadeS);

    IgnoreMouse(this);
    BuildMenuAndBar();
    GetViewport().SizeChanged += Fit; Fit();
  }

  // Every control ignores the mouse (taps go through to the world) except buttons: the Menu pill, the action bar, the junction prompt.
  static void IgnoreMouse(Node n) { foreach (var c in n.GetChildren()) { if (c is BaseButton) continue; if (c is Control ctl) ctl.MouseFilter = MouseFilterEnum.Ignore; IgnoreMouse(c); } }

  // Scale the 720p design to the viewport height. The project's canvas_items stretch already scales the 2D canvas with the window (1280x720
  // at 16:9, so k = 1 there); a taller window (16:10, 4:3) gets a taller canvas, and this keeps the HUD's height fit.
  void Fit() {
    var vp = GetViewportRect().Size; var k = vp.Y / DesignH;
    Scale = new Vector2(k, k); Position = Vector2.Zero; Size = vp / k;
  }

  public override void _ExitTree() { GetViewport().SizeChanged -= Fit; }

  float TopBottom => _top.OffsetTop + _top.Size.Y;
  float CardBottom => _card.Visible ? Top + _card.Size.Y : Top - 10;

  // ---------- Menu pill and the auto-hiding action bar ----------
  const double BarShowS = 4, BarFirstS = 8;
  HBoxContainer _bar = null!; Button _graphBtn = null!, _ridersBtn = null!; double _barS = BarFirstS; bool _graphOn = true, _ridersOn = true;

  void BuildMenuAndBar() {
    var menu = Ui.Button("Menu", () => Menu?.Invoke(), primary: true, minW: (int)MenuW, minH: 52, sfx: ""); // the ride menu plays ui_open
    menu.Name = "PauseButton"; menu.Theme = Ui.Theme; menu.AddThemeFontSizeOverride("font_size", 22);
    AddChild(Place(menu, Edge, Edge + (BottomRowH - 52) / 2, bottom: true)); // centred in the bottom row's band, beside the graph
    // Ui.Button is FocusMode.None: a clicked button never takes focus, so Tab/Space/Enter can't move focus or re-press it.
    _bar = Row(10); _bar.Theme = Ui.Theme; _bar.MouseFilter = MouseFilterEnum.Ignore;
    _bar.AddChild(_graphBtn = Ui.Button("Graph", () => { _graphOn = !_graphOn; ShowGraphs(); }, minW: 96, minH: Ui.MinTap));
    _bar.AddChild(_ridersBtn = Ui.Button("Riders", () => { _ridersOn = !_ridersOn; _ridersPanel.Visible = _ridersOn; Ui.Mark(_ridersBtn, _ridersOn); }, minW: 96, minH: Ui.MinTap));
    Ui.Mark(_graphBtn, true); Ui.Mark(_ridersBtn, true);
    AddChild(Centre(_bar, Edge + BottomRowH + 12, bottom: true));
  }

  // Pointer activity (a mouse move, click or touch anywhere) brings the action bar up for a few seconds. A tap while it is hidden only
  // shows it (it turns visible on the next frame, after this event), so it never presses a button the rider couldn't see.
  public override void _Input(InputEvent e) {
    if (e is InputEventMouseMotion or InputEventMouseButton or InputEventScreenTouch or InputEventScreenDrag) _barS = Math.Max(_barS, BarShowS);
  }

  void ShowGraphs() {
    Ui.Mark(_graphBtn, _graphOn);
    _pgPanel.Visible = _graphOn && !_wkMode; _elevPanel.Visible = !_wkMode;
    if (_graphPanel is not null) _graphPanel.Visible = _graphOn && _wkMode;
  }

  // ---------- workout mode ----------
  const double FadeS = 0.4, CompleteS = 5;
  bool _wkMode;
  WorkoutPanel _box = null!; IntervalList _list = null!; WorkoutGraph _graph = null!; WorkoutTrace _trace = null!; Control? _graphPanel; readonly List<Control> _wkButtons = new();
  PanelContainer _msgPanel = null!, _banner = null!; Label _msg = null!, _bannerTitle = null!, _bannerSub = null!;
  Button? _ergBtn; Button _endBtn = null!; string _endText = "";
  double _doneS, _endArmS; int _lBanner; bool? _lErgBtn;

  // ---------- road network: the junction prompt (centre, under the banner), the network minimap, the strip off route ----------
  JunctionPrompt? _junction; NetworkCursor? _cursor; double _aheadS;

  /// <summary>A ride on a road network: call after Init. The prompt's buttons take taps.</summary>
  public void InitNetwork(NetworkCursor cursor, RouteTrack track) {
    _cursor = cursor; _map.InitNetwork(track.Graph, track.Plan);
    AddChild(_junction = Centre(new JunctionPrompt(cursor) { Theme = Ui.Theme }, 172));
  }

  /// <summary>Left/Up/Right/Down while a junction prompt shows: true when it picked a way.</summary>
  public bool JunctionKey(Key k) => _junction?.Press(k) == true;
  /// <summary>Dev: the junction prompt (null off a road network).</summary>
  internal JunctionPrompt? Junction => _junction;

  void UpdateNetwork(NetworkCursor c) {
    _junction!.Refresh();
    if (c.OnRoute) { if (_elev.Ahead) _elev.ShowLap(); }
    else if ((_aheadS -= GetProcessDeltaTime()) <= 0) { _aheadS = 0.5; _elev.ShowAhead(c.AheadProfile(2000)); } // off route: the next 2 km
  }

  // Under the banner: the junction prompt, then the lap banner (under the prompt when one shows).
  void Stack() {
    var y = TopBottom + 10;
    if (_junction is not null) { SetY(_junction, y); if (_junction.Visible) y += _junction.Size.Y + 10; }
    SetY(_gBanner, y);
  }

  public void Init(RouteTrack track, Workout? workout = null, int ftpW = 200) {
    _elev.Init(track); _map.Init(track); _loopM = track.LengthM; _pgraph.FtpW = ftpW;
    if (workout is null) return;
    _wkMode = true; _card.Visible = false;
    _graph = new WorkoutGraph { CustomMinimumSize = new Vector2(0, 56) }; _graph.SetWorkout(workout, ftpW);
    _graph.AddChild(_trace = new WorkoutTrace(workout, ftpW));
    AddChild(_graphPanel = BottomPanel(_graph, 0, 1, GraphLeft, -Edge));
    _topV.AddChild(_box = new WorkoutPanel(workout));
    AddChild(_list = Place(new IntervalList(workout, ftpW), Edge, Top));
    // mid-screen: coaching message (above the action bar) and the paused / complete banner (over the rider)
    _msg = Lbl("", "Num", al: HorizontalAlignment.Center); _msg.AutowrapMode = TextServer.AutowrapMode.WordSmart;
    AddChild(_msgPanel = Centre(Panel(_msg), Edge + BottomRowH + 12 + Ui.MinTap + 14, bottom: true)); Fade(_msgPanel, false, FadeS);
    _bannerTitle = Lbl("", "Mid", al: HorizontalAlignment.Center); _bannerSub = Lbl("Resistance released", "Small", al: HorizontalAlignment.Center);
    var bv = Col(_bannerTitle, _bannerSub); bv.AddThemeConstantOverride("separation", 2);
    AddChild(_banner = Centre(Panel(bv), 330)); Fade(_banner, false, FadeS);
    IgnoreMouse(this);

    // the workout's buttons join the action bar, ahead of its toggles
    _endText = workout.IsRampTest ? "End test" : "End workout";
    void Add(Button b) { _bar.AddChild(b); _bar.MoveChild(b, _wkButtons.Count); _wkButtons.Add(b); }
    if (!workout.IsRampTest) {
      Add(Ui.Button("−5 %", () => Nudge?.Invoke(-5), minW: 80, minH: Ui.MinTap)); Add(Ui.Button("+5 %", () => Nudge?.Invoke(5), minW: 80, minH: Ui.MinTap));
      Add(_ergBtn = Ui.Button("ERG", () => ToggleErg?.Invoke(), minW: 80, minH: Ui.MinTap)); Add(Ui.Button("Skip ▶", () => Skip?.Invoke(), minW: 96, minH: Ui.MinTap));
    }
    Add(_endBtn = Ui.Button(_endText, OnEnd, minW: 190, minH: Ui.MinTap)); // 190: "Tap again to end" fits, so the button doesn't move under the finger
    ShowGraphs();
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
    _trace.Push(ws.ElapsedS, s.PowerW, s.HeartRate);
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
      if (banner != 2) Ui.Sfx("banner_pop"); // complete has its own sting (workout_complete)
    }
    Fade(_banner, banner != 0, dt);
    if (_doneS >= CompleteS) { // back to the free-ride HUD
      _wkMode = false;
      foreach (var c in new Control[] { _box, _list, _msgPanel, _banner }) c.Visible = false;
      foreach (var b in _wkButtons) b.Visible = false;
      _card.Visible = true; ShowGraphs();
    }
  }

  static void Fade(Control c, bool on, double dt) {
    var a = Mathf.MoveToward(c.Modulate.A, on ? 1f : 0f, (float)(dt / FadeS));
    if (a != c.Modulate.A) c.Modulate = new Color(1, 1, 1, a);
    if (c.Visible != a > 0) c.Visible = a > 0;
  }

  // Last shown values: text is only rebuilt when the displayed value changes.
  bool _lHrHeld;
  int _lPw = -1, _lHr = -2, _lCad = -1, _lSpd = -1, _lKm = -1, _lSec = -1, _lClimb = -1, _lGrade = int.MinValue, _lLap = -1, _lLapSec = -2, _lDir, _lToGo = -1;
  string? _lRoute;
  static readonly System.Globalization.CultureInfo Inv = System.Globalization.CultureInfo.InvariantCulture;

  public void Update(RideSnapshot s) {
    var dt = GetProcessDeltaTime();
    if (s.PowerW != _lPw) { _lPw = s.PowerW; _pw.Text = s.PowerW.ToString(Inv); }
    var hr = s.HeartRate ?? s.HeldHeartRate ?? -1; var held = s.HeartRate is null && s.HeldHeartRate is not null; // held: last value, grey, while HR reconnects
    if (hr != _lHr || held != _lHrHeld) { _lHr = hr; _lHrHeld = held; _hr.Text = hr >= 0 ? hr.ToString(Inv) : "--"; _hr.AddThemeColorOverride("font_color", held ? HrHeld : HrC); }
    var cad = (int)Math.Round(s.CadenceRpm);
    if (cad != _lCad) { _lCad = cad; _cad.Text = cad.ToString(Inv); }
    var spd = (int)Math.Round(s.SpeedKmh * 10);
    if (spd != _lSpd) { _lSpd = spd; _spd.Text = s.SpeedKmh.ToString("0.0", Inv); }
    var km = (int)Math.Round(s.DistanceM / 10);
    if (km != _lKm) { _lKm = km; _km.Text = HudText.Km(s.DistanceM); }
    var sec = (int)s.Elapsed.TotalSeconds;
    if (sec != _lSec) { _lSec = sec; _time.Text = HudText.Clock(sec); }
    var cl = (int)Math.Round(s.ClimbedM);
    if (cl != _lClimb) { _lClimb = cl; _climb.Text = cl.ToString(Inv); }
    var g = (int)Math.Round(s.GradePct * 10);
    if (g != _lGrade) { _lGrade = g; _grade.Text = Math.Abs(s.GradePct).ToString("0.0", Inv) + "%"; }
    var dir = s.GradePct < 0 ? -1 : 1; // from the unrounded grade; _lDir 0 = not yet set, so the first Update always sets it
    if (dir != _lDir) { _lDir = dir; _gradeIcon.Dir = dir; _gradeIcon.QueueRedraw(); }

    // route, lap chip ("LAP 2", a race "LAP 1/3"), the lap timer (not in a workout or after a race), distance to go (a race: to its line)
    if (s.RouteName != _lRoute) { _lRoute = s.RouteName; _route.Text = s.RouteName; }
    var timed = s.Workout is null && s.Race?.Phase != RacePhase.Finished;
    var lap = timed ? s.Race?.Lap ?? s.Lap : s.Lap; var lapSec = timed ? (int)s.LapElapsedS : -1;
    if (lap != _lLap || lapSec != _lLapSec) {
      _lLap = lap; _lLapSec = lapSec;
      _lapChip.Text = $"LAP {lap.ToString(Inv)}{(s.Race is { } r && timed ? "/" + r.Laps.ToString(Inv) : "")}"; _lapTime.Text = timed ? HudText.Clock(lapSec) : "";
    }
    var toGo = s.Race is { } race && timed ? race.Laps * _loopM - s.RouteProgressM : (1 - s.LapFraction) * _loopM;
    var tg = (int)Math.Round(toGo / 10);
    if (tg != _lToGo) { _lToGo = tg; _toGo.Text = HudText.ToGo(toGo) + " to go"; }
    _lapBar.Set(s.LapFraction);

    SetDot(_bikeDot, s.BikeLink); SetDot(_hrDot, s.HrLink);
    _elev.SetFraction(s.LapFraction); _map.SetPosition(s.Position.E, s.Position.N);
    _pgraph.Push(s.Elapsed.TotalSeconds, s.PowerW, s.HeartRate);
    if (_cursor is { } c) UpdateNetwork(c);
    if (_wkMode && s.Workout is { } ws) UpdateWorkout(s, ws);
    else if (s.Workout is null) UpdateGhosts(s);
    UpdateRiders(s, s.Workout is null ? s.Ghosts ?? [] : []);
    UpdateBots(s);
    _barS -= dt; Fade(_bar, _barS > 0 || _endArmS > 0, dt); // an armed End stays up until it times out
    var chips = _gapChip.Visible || _draft is not null; // not the draft's alpha: the row must not jump when it fades in and out
    if (_chips.Visible != chips) _chips.Visible = chips;
    Stack();
  }

  // ---------- ghosts (free ride and race) ----------
  internal static readonly Color Behind = new("ff6b6b");
  PanelContainer _gapChip = null!, _gBanner = null!; Label _gapCap = null!, _gapVal = null!, _gapWord = null!, _bTitle = null!, _bText = null!, _bDelta = null!;
  double _bannerS; RacePhase? _lPhase; int _lGapK = int.MinValue; string? _lGapTag;

  /// <summary>"4.2 s" (tenths) under a minute, then "1:05" (HudText.Mag).</summary>
  internal static string Mag(double s) => HudText.Mag(s);
  /// <summary>"+4.2 s" behind or slower, "−3.1 s" ahead or faster (a real minus sign), "0.0 s" even (HudText.Signed).</summary>
  internal static string Signed(double s) => HudText.Signed(s);
  /// <summary>"You win by 12.3 s!", "Ghost wins by 4.1 s", or "Finished in 6:12.4" without an opponent (a tie is a win).</summary>
  internal static string FinishText(RaceResult r) => r.GhostTimeS is not { } gt ? $"Finished in {HudText.LapTime(r.TimeS)}"
    : Won(r) ? $"You win by {Mag(gt - r.TimeS)}!" : $"Ghost wins by {Mag(r.TimeS - gt)}";
  internal static bool Won(RaceResult r) => r.GhostTimeS is { } gt && gt >= r.TimeS;
  static Color GapColor(double s) => Math.Abs(s) <= 0.5 ? Colors.White : s > 0 ? Behind : Ok;
  static int Tenths(double s) => (int)Math.Round(s * 10, MidpointRounding.AwayFromZero);

  void Banner(string title, Color titleColor, string text = "", string delta = "", Color deltaColor = default, double seconds = 5, bool big = false) {
    _bTitle.Text = title; _bTitle.Visible = title != ""; _bTitle.ThemeTypeVariation = big ? "Big" : "Mid"; _bTitle.AddThemeColorOverride("font_color", titleColor);
    _bText.Text = text; _bText.Visible = text != ""; _bDelta.Text = delta; _bDelta.Visible = delta != ""; _bDelta.AddThemeColorOverride("font_color", deltaColor);
    _bannerS = seconds;
  }

  void UpdateGhosts(RideSnapshot s) {
    var dt = GetProcessDeltaTime();
    var gs = s.Ghosts ?? [];

    // the gap chip: the race ghost, else the PB ghost, else the only one; hidden without one
    GhostView? g = null;
    foreach (var x in gs) if (g is null || x.Label == "PB") g = x;
    var on = g?.GapS is not null;
    if (_gapChip.Visible != on) _gapChip.Visible = on;
    if (on) {
      var v = g!.GapS!.Value; var k = Tenths(v);
      if (k != _lGapK) {
        _lGapK = k; var m = Signed(v); var c = GapColor(v);
        _gapVal.Text = m; _gapWord.Text = m[0] == '+' ? "BEHIND" : m[0] == '−' ? "AHEAD" : "EVEN";
        _gapVal.AddThemeColorOverride("font_color", c); _gapWord.AddThemeColorOverride("font_color", c);
      }
      if (g.Label != _lGapTag) { _lGapTag = g.Label; _gapCap.Text = g.Label.ToUpperInvariant(); _gapCap.AddThemeColorOverride("font_color", GhostRider.TintFor(g.Label)); }
    }

    _elev.SetGhosts(gs); _lapBar.SetGhosts(gs, _loopM);

    // lap and race banners; a race's last lap and its finish arrive on the same frame, and the finish wins
    if (s.LapCompleted is { } e) {
      var (title, text, delta, faster) = HudText.LapBanner(e);
      Banner(title, Ok, text, delta, faster == true ? Ok : Behind);
    }
    var ph = s.Race?.Phase;
    if (ph != _lPhase) {
      _lPhase = ph;
      if (ph == RacePhase.Waiting) { Banner("Pedal to start the race", Colors.White, seconds: double.PositiveInfinity); Ui.Sfx("banner_pop"); } // GO, laps and the finish have stings
      else if (ph == RacePhase.Racing) Banner("GO!", Ok, seconds: 1.5, big: true);
      else if (ph == RacePhase.Finished && s.Race!.Result is { } res && s.RaceStandings is { } st) { // the bots: the place
        var place = RiderList.Place(st);
        Banner($"You finished {RiderList.Ordinal(place)} of {st.Count}", place == 1 ? Ok : Colors.White, "", res.NewPb ? "New personal best!" : "", Ok);
      } else if (ph == RacePhase.Finished && s.Race!.Result is { } r) Banner(FinishText(r), Won(r) ? Ok : Colors.White, "", r.NewPb ? "New personal best!" : "", Ok);
    }
    Fade(_gBanner, (_bannerS -= dt) > 0, dt);
  }

  internal static void SetDot(Dot d, LinkState l) { var c = l == LinkState.Connected ? Ok : Bad; if (d.Color != c) { d.Color = c; d.QueueRedraw(); } }
}
