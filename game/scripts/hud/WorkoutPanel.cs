using Godot;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Top-centre workout box (below the M1 top bar): big target vs 3 s power, the interval countdown on a progress bar,
/// the cadence target, a cue line and the ERG / intensity chips. Text is set only when the shown value changes.</summary>
public partial class WorkoutPanel : PanelContainer {
  static readonly System.Globalization.CultureInfo Inv = System.Globalization.CultureInfo.InvariantCulture;
  static readonly Color Cad = new("3fd6c6"), BarFill = new(1, 1, 1, 0.38f);
  const double CueAfterS = 3;

  readonly Workout _w;
  readonly Label _target, _tUnit, _actual, _left, _cad, _cue, _erg, _int;
  readonly PanelContainer _intChip;
  readonly StyleBoxFlat _ergSb = new();
  readonly Bar _bar;
  readonly Queue<(double T, int W)> _p3 = new(); double _t, _sum, _lowS, _highS;
  int _lTarget = int.MinValue, _lActual = -1, _lTint = -1, _lLeft = -1, _lCad = -1, _lInt = -1; string? _lCue; bool? _lErg;

  /// <summary>Progress strip: fills left to right; colour switches with the phase.</summary>
  partial class Bar : Control {
    readonly StyleBoxFlat _bg = Box(new Color(1, 1, 1, 0.12f)), _fg = Box(BarFill);
    float _f = -1;
    static StyleBoxFlat Box(Color c) => new() { BgColor = c, CornerRadiusTopLeft = 6, CornerRadiusTopRight = 6, CornerRadiusBottomLeft = 6, CornerRadiusBottomRight = 6 };
    public void Set(float f, Color c) {
      if (c == _fg.BgColor && Math.Abs(f - _f) * Size.X < 1) return; // redraw only when the fill moved a pixel
      _f = f; _fg.BgColor = c; QueueRedraw();
    }
    public override void _Draw() {
      DrawStyleBox(_bg, new Rect2(Vector2.Zero, Size));
      if (_f > 0) DrawStyleBox(_fg, new Rect2(0, 0, Math.Max(Size.X * _f, 12), Size.Y)); // 12 px: room for the rounded corners
    }
  }

  static PanelContainer Chip(Label l, StyleBoxFlat sb) {
    var p = new PanelContainer { SizeFlagsHorizontal = SizeFlags.ShrinkEnd };
    sb.CornerRadiusTopLeft = sb.CornerRadiusTopRight = sb.CornerRadiusBottomLeft = sb.CornerRadiusBottomRight = 8;
    sb.ContentMarginLeft = sb.ContentMarginRight = 10; sb.ContentMarginTop = sb.ContentMarginBottom = 2;
    p.AddThemeStyleboxOverride("panel", sb); p.AddChild(l); return p;
  }

  public WorkoutPanel(Workout w) {
    _w = w;
    ThemeTypeVariation = "HudPanel"; CustomMinimumSize = new Vector2(480, 0);
    // fixed height for both "250" (Big) and "FREE RIDE" (Mid), so the box never jumps between blocks
    _target = Hud.Lbl("", "Big", al: HorizontalAlignment.Right); _target.CustomMinimumSize = new Vector2(110, 76); _target.VerticalAlignment = VerticalAlignment.Center;
    _tUnit = Hud.UnitLbl("W"); _tUnit.CustomMinimumSize = new Vector2(0, 30); _tUnit.VerticalAlignment = VerticalAlignment.Top; // ~on the digits' baseline, clear of the bar
    var tBox = Hud.Row(4); tBox.AddChild(_target); tBox.AddChild(_tUnit);
    _actual = Hud.Lbl("0", "Mid", minW: 70, al: HorizontalAlignment.Right);
    _erg = Hud.Lbl("ERG", "Small"); _int = Hud.Lbl("", "Small");
    var ergChip = Chip(_erg, _ergSb); _intChip = Chip(_int, new StyleBoxFlat { BgColor = new Color("24456e") }); _intChip.Visible = false;
    var chips = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; chips.AddThemeConstantOverride("separation", 6);
    chips.AddChild(ergChip); chips.AddChild(_intChip);
    // Tight: the caps and the bar tuck into the big digits' empty line space, so the box ends above the rider's helmet at 720p.
    VBoxContainer Tight(params Control[] c) { var col = Hud.Col(c); col.AddThemeConstantOverride("separation", -8); return col; }
    var top = Hud.Row(24);
    top.AddChild(Tight(Hud.Lbl("TARGET", "Cap"), tBox)); top.AddChild(Tight(Hud.Lbl("3 s POWER", "Cap"), Hud.Val(_actual, "W"))); top.AddChild(chips);

    _bar = new Bar { CustomMinimumSize = new Vector2(0, 26), SizeFlagsHorizontal = SizeFlags.ExpandFill };
    _left = Hud.Lbl("0:00", "Num", al: HorizontalAlignment.Center); _left.VerticalAlignment = VerticalAlignment.Center; _left.SetAnchorsPreset(LayoutPreset.FullRect);
    _left.AddThemeConstantOverride("outline_size", 5); _left.AddThemeColorOverride("font_outline_color", new Color(0.02f, 0.05f, 0.1f, 0.7f));
    _bar.AddChild(_left);
    _cad = Hud.Lbl("", "Small", Cad, 56, HorizontalAlignment.Right); _cad.SizeFlagsVertical = SizeFlags.ShrinkCenter;
    _cue = Hud.Lbl("", "Small", Ui.Warn, 76); _cue.SizeFlagsVertical = SizeFlags.ShrinkCenter;
    var low = Hud.Row(12); low.AddChild(_bar); low.AddChild(_cad); low.AddChild(_cue);

    var v = Tight(top, low);
    AddChild(v);
  }

  public void Update(RideSnapshot s, WorkoutState ws, double dt) {
    int? tgt = ws.Complete ? null : s.ErgTargetW ?? ws.TargetW; // what the bike holds in ERG, else the block's target
    var tk = tgt ?? -1;
    if (tk != _lTarget) {
      _lTarget = tk; _target.Text = tgt is { } tt ? tt.ToString(Inv) : "FREE RIDE";
      _target.ThemeTypeVariation = tgt is null ? "Mid" : "Big"; _tUnit.Visible = tgt is not null;
    }

    // 3 s power: mean of the frames in the last 3 s
    _t += dt; _p3.Enqueue((_t, s.PowerW)); _sum += s.PowerW;
    while (_p3.Peek().T <= _t - 3) _sum -= _p3.Dequeue().W;
    var p3 = (int)Math.Round(_sum / _p3.Count);
    if (p3 != _lActual) { _lActual = p3; _actual.Text = p3.ToString(Inv); }
    var off = tgt is { } t0 && t0 > 0 ? Math.Abs(p3 - t0) / (double)t0 : -1;
    var tint = off < 0 ? 0 : off <= 0.05 ? 1 : off <= 0.10 ? 2 : 3;
    if (tint != _lTint) { _lTint = tint; _actual.AddThemeColorOverride("font_color", tint switch { 1 => Ui.Ok, 2 => Ui.Warn, 3 => Ui.Bad, _ => Colors.White }); }

    // interval countdown on a bar that fills across the interval, amber in the last 10 s
    var dur = _w.Segments[Math.Clamp(ws.SegmentIndex, 0, _w.Segments.Count - 1)].DurationS; // Core keeps it in range; a bad index must not freeze the HUD
    _bar.Set(dur > 0 ? (float)Math.Clamp(1 - ws.SegmentLeftS / dur, 0, 1) : 1, ws.SegmentLeftS <= 10 ? Ui.Warn : BarFill);
    var left = (int)Math.Ceiling(Math.Max(ws.SegmentLeftS, 0) - 1e-6);
    if (left != _lLeft) { _lLeft = left; _left.Text = $"{left / 60}:{left % 60:00}"; }

    var cad = ws.TargetCadence ?? 0;
    if (cad != _lCad) { _lCad = cad; _cad.Text = cad > 0 ? cad.ToString(Inv) + " rpm" : ""; }

    // cue: power more than 10 % off target for 3 s
    if (tgt is { } t1 && !ws.Paused) {
      if (s.PowerW < t1 * 0.9) { _lowS += dt; _highS = 0; }
      else if (s.PowerW > t1 * 1.1) { _highS += dt; _lowS = 0; }
      else _lowS = _highS = 0;
    } else _lowS = _highS = 0;
    var cue = _lowS >= CueAfterS ? "Pick it up" : _highS >= CueAfterS ? "Ease off" : "";
    if (cue != _lCue) { _lCue = cue; _cue.Text = cue; }

    if (s.ErgEnabled != _lErg) {
      _lErg = s.ErgEnabled; _erg.Text = s.ErgEnabled ? "ERG" : "ERG off";
      _erg.AddThemeColorOverride("font_color", s.ErgEnabled ? Colors.White : Ui.Warn);
      _ergSb.BgColor = s.ErgEnabled ? new Color(0.24f, 0.86f, 0.52f, 0.3f) : new Color(1, 0.76f, 0.24f, 0.18f);
    }
    if (ws.IntensityPct != _lInt) { _lInt = ws.IntensityPct; _int.Text = ws.IntensityPct.ToString(Inv) + " %"; _intChip.Visible = ws.IntensityPct != 100; }
  }
}
