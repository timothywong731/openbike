using Godot;
using OpenBike.Core.Display;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>The workout block at the foot of the top banner, target and actual power in one place: the target in an orange tag (its watts
/// and the interval's length), the 3 s power large in the middle, coloured by how close it is to the target (PowerBands.Match), heart rate
/// and cadence on the right, each after its sensor link dot (HR strap, bike; the power card that carries them in free ride is hidden in a
/// workout), a held heart rate in grey, the cue under them; above them the interval countdown on a bar, the cadence target and the ERG and
/// intensity chips. Text is set only when the shown value changes.</summary>
public partial class WorkoutPanel : VBoxContainer {
  static readonly System.Globalization.CultureInfo Inv = System.Globalization.CultureInfo.InvariantCulture;
  static readonly Color Cad = new("3fd6c6"), BarFill = new(1, 1, 1, 0.38f);
  const double CueAfterS = 3;

  readonly Workout _w;
  readonly Label _target, _for, _actual, _hr, _cad, _left, _cadTarget, _cue, _erg, _int;
  readonly PanelContainer _intChip;
  readonly StyleBoxFlat _ergSb = Hud.Rounded(Colors.Transparent, 8, 10, 2);
  readonly Bar _bar;
  readonly Hud.Dot _hrDot = new(7), _bikeDot = new(7);
  readonly HudIcon _hrIcon;
  readonly Queue<(double T, int W)> _p3 = new(); double _t, _sum, _lowS, _highS;
  int _lTarget = int.MinValue, _lActual = -1, _lLeft = -1, _lCadT = -1, _lInt = -1, _lSeg = -1, _lHr = -2, _lCad = -1; TargetMatch? _lMatch; string? _lCue; bool? _lErg, _lHrHeld;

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

  public WorkoutPanel(Workout w) {
    _w = w; AddThemeConstantOverride("separation", 4);
    // the target tag: fixed size for both "250 W" and "FREE", so the block never jumps between intervals
    var cap = Hud.H(Hud.Lbl("TARGET", "", Colors.White, al: HorizontalAlignment.Center), 12);
    _target = Hud.H(Hud.Lbl("", "", Colors.White, al: HorizontalAlignment.Center), 32); _target.CustomMinimumSize = new Vector2(112, 0);
    _for = Hud.H(Hud.Lbl("", "", Colors.White, al: HorizontalAlignment.Center), 14);
    var tagCol = Hud.Col(cap, _target, _for); tagCol.AddThemeConstantOverride("separation", -6);
    var tag = new PanelContainer { SizeFlagsVertical = SizeFlags.ShrinkCenter }; tag.AddThemeStyleboxOverride("panel", Hud.Rounded(Ui.Orange, 10, 8, 4)); tag.AddChild(tagCol);
    _actual = Hud.H(Hud.Lbl("0", "", minW: 140, al: HorizontalAlignment.Right), 66);
    var unit = Hud.H(Hud.Lbl("W", ""), 28); unit.SizeFlagsVertical = SizeFlags.ShrinkEnd;
    var big = Hud.Row(4, BoxContainer.AlignmentMode.Center); big.SizeFlagsHorizontal = SizeFlags.ExpandFill; big.AddChild(_actual); big.AddChild(unit);
    _hr = Hud.H(Hud.Lbl("--", "", Colors.White, 44, HorizontalAlignment.Right), 24); _cad = Hud.H(Hud.Lbl("0", "", Colors.White, 44, HorizontalAlignment.Right), 24);
    _cue = Hud.H(Hud.Lbl("", "", Ui.Warn, al: HorizontalAlignment.Right), 15);
    // each reading after its sensor's link dot and its icon, as the power card's (hidden in a workout) carries them
    HBoxContainer Linked(Hud.Dot d, HudIcon icon, Label v, string unit) {
      var h = Hud.Row(5); h.AddChild(d); h.AddChild(icon); h.AddChild(v); h.AddChild(Hud.H(Hud.Lbl(unit, "", new Color(1, 1, 1, 0.8f)), 12)); return h;
    }
    var right = Hud.Col(Linked(_hrDot, _hrIcon = new HudIcon(HudIcon.Kind.Heart, Hud.HrC, 15), _hr, "BPM"), Linked(_bikeDot, new HudIcon(HudIcon.Kind.Cadence, Cad, 15), _cad, "RPM"), _cue);
    right.SizeFlagsVertical = SizeFlags.ShrinkCenter;
    var top = Hud.Row(12); top.AddChild(tag); top.AddChild(big); top.AddChild(right);

    _bar = new Bar { CustomMinimumSize = new Vector2(0, 24), SizeFlagsHorizontal = SizeFlags.ExpandFill };
    _left = Hud.H(Hud.Lbl("0:00", "", al: HorizontalAlignment.Center), 20); _left.VerticalAlignment = VerticalAlignment.Center; _left.SetAnchorsPreset(LayoutPreset.FullRect);
    _left.AddThemeConstantOverride("outline_size", 5); _left.AddThemeColorOverride("font_outline_color", new Color(0.02f, 0.05f, 0.1f, 0.7f));
    _bar.AddChild(_left);

    _erg = Hud.H(Hud.Lbl("ERG", ""), 14); _int = Hud.H(Hud.Lbl("", ""), 14);
    var ergChip = new PanelContainer(); ergChip.AddThemeStyleboxOverride("panel", _ergSb); ergChip.AddChild(_erg);
    _intChip = Hud.Chip(_int, Ui.Blue); _intChip.Visible = false;
    _cadTarget = Hud.H(Hud.Lbl("", "", Cad), 14);
    var count = Hud.Row(10); count.AddChild(_bar); count.AddChild(_cadTarget); count.AddChild(ergChip); count.AddChild(_intChip); // countdown, then the chips

    AddChild(count); AddChild(top);
  }

  public void Update(RideSnapshot s, WorkoutState ws, double dt) {
    int? tgt = ws.Complete ? null : s.ErgTargetW ?? ws.TargetW; // what the bike holds in ERG, else the block's target
    var tk = tgt ?? -1;
    if (tk != _lTarget) { _lTarget = tk; _target.Text = tgt is { } tt ? tt.ToString(Inv) + " W" : "FREE"; }
    var seg = Math.Clamp(ws.SegmentIndex, 0, _w.Segments.Count - 1); // Core keeps it in range; a bad index must not freeze the HUD
    var dur = _w.Segments[seg].DurationS;
    if (seg != _lSeg) { _lSeg = seg; _for.Text = "for " + HudText.Clock(dur); }

    // 3 s power: mean of the frames in the last 3 s, coloured by how close it is to the target
    _t += dt; _p3.Enqueue((_t, s.PowerW)); _sum += s.PowerW;
    while (_p3.Peek().T <= _t - 3) _sum -= _p3.Dequeue().W;
    var p3 = (int)Math.Round(_sum / _p3.Count);
    if (p3 != _lActual) { _lActual = p3; _actual.Text = p3.ToString(Inv); }
    var match = PowerBands.Match(p3, tgt);
    if (match != _lMatch) { _lMatch = match; _actual.AddThemeColorOverride("font_color", match switch { TargetMatch.On => Ui.Ok, TargetMatch.Near => Ui.Warn, TargetMatch.Off => Ui.Bad, _ => Colors.White }); }
    var hr = s.HeartRate ?? s.HeldHeartRate ?? -1; var held = s.HeartRate is null && s.HeldHeartRate is not null; // held: last value, grey, while HR reconnects
    if (hr != _lHr || held != _lHrHeld) {
      _lHr = hr; _lHrHeld = held; _hr.Text = hr >= 0 ? hr.ToString(Inv) : "--";
      _hr.AddThemeColorOverride("font_color", held ? Hud.HrHeld : Colors.White); _hrIcon.Color = held || hr < 0 ? Hud.HrHeld : Hud.HrC;
    }
    Hud.SetDot(_hrDot, s.HrLink); Hud.SetDot(_bikeDot, s.BikeLink);
    var cad = (int)Math.Round(s.CadenceRpm);
    if (cad != _lCad) { _lCad = cad; _cad.Text = cad.ToString(Inv); }

    // interval countdown on a bar that fills across the interval, amber in the last 10 s
    _bar.Set(dur > 0 ? (float)Math.Clamp(1 - ws.SegmentLeftS / dur, 0, 1) : 1, ws.SegmentLeftS <= 10 ? Ui.Warn : BarFill);
    var left = (int)Math.Ceiling(Math.Max(ws.SegmentLeftS, 0) - 1e-6);
    if (left != _lLeft) { _lLeft = left; _left.Text = HudText.Countdown(left); }

    var cadT = ws.TargetCadence ?? 0;
    if (cadT != _lCadT) { _lCadT = cadT; _cadTarget.Text = cadT > 0 ? cadT.ToString(Inv) + " rpm" : ""; }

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
