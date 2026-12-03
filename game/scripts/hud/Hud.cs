using Godot;
using OpenBike.Core.Devices;
using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>In-ride HUD, layout A (docs/superpowers/specs/assets/ride-hud-mockup.html). Designed at 1280x720 and scaled to the viewport height.
/// Init(track) once, then Update(snapshot) every frame.</summary>
public partial class Hud : Control {
  const float DesignH = 720;
  static readonly Color Pwr = new("ff8a2a"), HrC = new("ff4d5e"), HrHeld = new("8a93a3"), Cad = new("3fd6c6"), Ok = new("3ddc84"), Bad = new("ff4d5e");
  static readonly Color PanelBg = new(0.047f, 0.086f, 0.149f, 0.72f);

  Label _pw = null!, _wkg = null!, _hr = null!, _cad = null!, _spd = null!, _km = null!, _time = null!, _climb = null!, _grade = null!, _route = null!, _you = null!;
  Dot _bikeDot = null!, _hrDot = null!, _gradeIcon = null!;
  ElevationStrip _elev = null!; MiniMap _map = null!;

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

  static Label Lbl(string text, string variation = "", Color? color = null, int minW = 0, HorizontalAlignment al = HorizontalAlignment.Left) {
    var l = new Label { Text = text, HorizontalAlignment = al, CustomMinimumSize = new Vector2(minW, 0) };
    if (variation != "") l.ThemeTypeVariation = variation;
    if (color is { } c) l.AddThemeColorOverride("font_color", c);
    return l;
  }
  static HBoxContainer Row(int sep = 6, BoxContainer.AlignmentMode a = BoxContainer.AlignmentMode.Begin) { var h = new HBoxContainer { Alignment = a }; h.AddThemeConstantOverride("separation", sep); return h; }
  static PanelContainer Panel(Control child) { var p = new PanelContainer { ThemeTypeVariation = "HudPanel", MouseFilter = MouseFilterEnum.Ignore }; p.AddChild(child); return p; }
  static Label UnitLbl(string unit, int minW = 0) { var u = Lbl(unit, "Unit", minW: minW); u.SizeFlagsVertical = SizeFlags.ShrinkEnd; return u; }
  static HBoxContainer Val(Label v, string unit, int unitW = 0) { var h = Row(4); h.AddChild(v); h.AddChild(UnitLbl(unit, unitW)); return h; }
  static VBoxContainer Col(params Control[] c) { var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", -2); foreach (var x in c) v.AddChild(x); return v; }

  // Corner-anchored placement on the 1280x720 design canvas (the root is resized to the scaled viewport).
  static T Place<T>(T c, float x, float y, bool right = false, bool bottom = false) where T : Control {
    c.AnchorLeft = c.AnchorRight = right ? 1 : 0; c.AnchorTop = c.AnchorBottom = bottom ? 1 : 0;
    c.OffsetLeft = right ? -x : x; c.OffsetTop = bottom ? -y : y; c.OffsetRight = c.OffsetLeft; c.OffsetBottom = c.OffsetTop;
    c.GrowHorizontal = right ? GrowDirection.Begin : GrowDirection.End; c.GrowVertical = bottom ? GrowDirection.Begin : GrowDirection.End;
    return c;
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

    // top left: sensors (the ghost chip is hidden in M1)
    _bikeDot = new Dot(12); _hrDot = new Dot(12);
    var sens = Row(16);
    var bk = Row(6); bk.AddChild(_bikeDot); bk.AddChild(Lbl("Atom", "Small"));
    var hk = Row(6); hk.AddChild(_hrDot); hk.AddChild(Lbl("HR", "Small"));
    sens.AddChild(bk); sens.AddChild(hk);
    AddChild(Place(Panel(sens), 24, 16));

    // top right: grade chip, then route and lap
    _gradeIcon = new Dot(16) { Dir = 1 }; _grade = Lbl("0.0%", "Chip", minW: 62);
    var gr = Row(8); gr.AddChild(_gradeIcon); gr.AddChild(_grade);
    AddChild(Place(Panel(gr), 24, 16, right: true));
    _route = Lbl("", "Small", al: HorizontalAlignment.Right);
    AddChild(Place(Panel(_route), 24, 72, right: true));

    // right: rider list (M1: only you)
    _you = Lbl("0.0 w/kg", "Small", al: HorizontalAlignment.Right);
    var name = Lbl("You", "Small"); name.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    var me = Row(12); me.AddChild(name); me.AddChild(_you);
    var meBox = new PanelContainer { CustomMinimumSize = new Vector2(220, 0) };
    meBox.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = new Color(1, 0.541f, 0.165f, 0.25f), ContentMarginLeft = 12, ContentMarginRight = 12, ContentMarginTop = 6, ContentMarginBottom = 6 });
    meBox.AddChild(me);
    var riders = Panel(meBox);
    riders.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = PanelBg, CornerRadiusTopLeft = 10, CornerRadiusTopRight = 10, CornerRadiusBottomLeft = 10, CornerRadiusBottomRight = 10, ContentMarginTop = 4, ContentMarginBottom = 4 });
    AddChild(Place(riders, 24, 130, right: true));

    // bottom: elevation strip (left) and minimap (right)
    _elev = new ElevationStrip { CustomMinimumSize = new Vector2(0, 56) };
    var ep = Panel(_elev);
    ep.AnchorLeft = 0; ep.AnchorRight = 1; ep.AnchorTop = ep.AnchorBottom = 1;
    ep.OffsetLeft = 24; ep.OffsetRight = -24 - 192 - 12; ep.OffsetBottom = -22; ep.OffsetTop = -22 - 80; ep.GrowVertical = GrowDirection.Begin;
    AddChild(ep);
    _map = new MiniMap { CustomMinimumSize = new Vector2(164, 164) };
    AddChild(Place(Panel(_map), 24, 22, right: true, bottom: true));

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

  public void Init(RouteTrack track) { _elev.Init(track); _map.Init(track); }

  // Last shown values: text is only rebuilt when the displayed value changes.
  bool _lHrHeld;
  int _lPw = -1, _lHr = -2, _lCad = -1, _lSpd = -1, _lKm = -1, _lSec = -1, _lClimb = -1, _lWkg = -1, _lGrade = int.MinValue, _lLap = -1, _lDir;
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
    if (s.Lap != _lLap) { _lLap = s.Lap; _route.Text = $"{s.RouteName} · lap {s.Lap}"; }
    SetDot(_bikeDot, s.BikeLink); SetDot(_hrDot, s.HrLink);
    _elev.SetFraction(s.LapFraction); _map.SetPosition(s.Position.E, s.Position.N);
  }

  static void SetDot(Dot d, LinkState l) { var c = l == LinkState.Connected ? Ok : Bad; if (d.Color != c) { d.Color = c; d.QueueRedraw(); } }
}
