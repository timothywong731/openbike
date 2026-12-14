using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>The junction prompt, centre-top from 200 m out (JunctionView): a button per way with its arrow and road name, a bar
/// counting down to the junction, and a status line: "Turns locked" in a race, "Off route — rejoin at …" off the route (shown between
/// junctions too). The route's way has an orange outline; the way the rider will take is filled orange. Left/Up/Right (Down: U-turn)
/// or a tap picks a way, with the ui_click sound. Above each arrow sit up to two destination cards (name and distance): in roam a tap
/// on one picks its way and sets the goal (the goal's card is orange); on a route ride they are display only. Each card has a hidden image slot. The four buttons (one per way, in key order) are made once and only updated: a junction
/// showing up costs no node, style or icon churn, and a tap never lands on a button that a rebuild has freed.</summary>
public partial class JunctionPrompt : PanelContainer {
  static readonly Color Blue = new("1a3354"), Orange = Ui.Orange, White = Colors.White;
  /// <summary>The fill of the way the rider will take (dev checks read it).</summary>
  internal static readonly Color Picked = Orange;
  readonly NetworkCursor _cursor;
  readonly Label _status, _dist;
  readonly HBoxContainer _ways;
  readonly Button[,] _cards = new Button[4, 2]; readonly Label[,] _names = new Label[4, 2], _kms = new Label[4, 2]; readonly TextureRect[,] _images = new TextureRect[4, 2];
  string? _goal; // the goal the cards show (a change rebuilds)
  readonly Countdown _bar;
  readonly Button[] _buttons = new Button[4]; readonly int[] _style = [-1, -1, -1, -1]; // by TurnChoice
  JunctionView? _shown;
  // [selected * 2 + route]: blue, blue with the route's orange outline, orange (the rider's way), orange outlined (both)
  static readonly StyleBoxFlat[] Styles = [Box(Blue, null), Box(Blue, Orange), Box(Orange, null), Box(Orange, Orange)];
  static readonly StyleBoxFlat[] CardStyles = [Box(Blue, null), Box(Orange, null)]; // the goal's card is orange
  static readonly Color CardDim = new(1, 1, 1, 0.85f);
  static readonly Color Dim = new(1, 1, 1, 0.55f);

  partial class Countdown : Control {
    public float Fraction = 1;
    public override void _Draw() {
      var r = Size.Y / 2;
      DrawRect(new Rect2(Vector2.Zero, Size), new Color(1, 1, 1, 0.18f));
      DrawRect(new Rect2(0, 0, Math.Max(Size.X * Fraction, r), Size.Y), White);
    }
  }

  public JunctionPrompt(NetworkCursor cursor) {
    _cursor = cursor; Name = "JunctionPrompt"; ThemeTypeVariation = "HudPanel"; MouseFilter = MouseFilterEnum.Ignore; Visible = false;
    AddThemeStyleboxOverride("panel", Hud.Card());
    var v = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; v.AddThemeConstantOverride("separation", 8); AddChild(v);
    v.AddChild(_status = Hud.H(Hud.Lbl("", "", Ui.Warn, al: HorizontalAlignment.Center), 20));
    v.AddChild(_ways = Hud.Row(10, BoxContainer.AlignmentMode.Center));
    var bar = Hud.Row(10);
    bar.AddChild(_bar = new Countdown { CustomMinimumSize = new Vector2(0, 8), SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore });
    bar.AddChild(_dist = Hud.H(Hud.Lbl("", "", minW: 56, al: HorizontalAlignment.Right), 16));
    v.AddChild(bar);
    foreach (var c in Enum.GetValues<TurnChoice>()) { // left to right, U-turn last: as the junction lists its ways
      var b = Ui.Button("", () => Pick(c), minW: 120, minH: 76); // Ui.Button plays ui_click
      b.Icon = Arrow(c); b.IconAlignment = HorizontalAlignment.Center; b.VerticalIconAlignment = VerticalAlignment.Top;
      b.AddThemeFontOverride("font", Hud.Heavy); b.AddThemeFontSizeOverride("font_size", 16); b.Visible = false;
      var col = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore, Visible = false, Name = "Way" + c }; col.AddThemeConstantOverride("separation", 6);
      for (var i = 0; i < 2; i++) col.AddChild(MakeCard(c, i));
      col.AddChild(b); _ways.AddChild(col); _buttons[(int)c] = b;
    }
  }

  Button MakeCard(TurnChoice c, int i) {
    var b = Ui.Button("", () => PickCard(c, i), minW: 150, minH: 64); b.Visible = false;
    var v = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore, Alignment = BoxContainer.AlignmentMode.Center }; v.SetAnchorsPreset(LayoutPreset.FullRect);
    v.AddThemeConstantOverride("separation", 0); b.AddChild(v);
    v.AddChild(_images[(int)c, i] = new TextureRect { CustomMinimumSize = new Vector2(150, 84), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered, MouseFilter = MouseFilterEnum.Ignore, Visible = false }); // Task 10 fills it
    v.AddChild(_names[(int)c, i] = Hud.H(Hud.Lbl("", al: HorizontalAlignment.Center), 16));
    v.AddChild(_kms[(int)c, i] = Hud.Sized(Hud.Lbl("", al: HorizontalAlignment.Center), 14));
    return _cards[(int)c, i] = b;
  }

  /// <summary>Call every ride frame: follows the cursor's next junction.</summary>
  public void Refresh() {
    var v = JunctionView.For(_cursor.Prompt, _cursor.OnRoute, _cursor.RejoinRoadName);
    if (Visible != v is not null) { Visible = v is not null; if (Visible) Ui.Sfx("banner_pop"); } // a junction coming up: heard as well as seen
    if (v is null) { _shown = null; return; }
    if (_shown is null || _shown.Status != v.Status || _shown.Locked != v.Locked || !_shown.Options.SequenceEqual(v.Options) || _goal != _cursor.Goal?.Id) Rebuild(v);
    _shown = v;
    if (Math.Abs(_bar.Fraction - v.Fraction) * _bar.Size.X >= 1) { _bar.Fraction = (float)v.Fraction; _bar.QueueRedraw(); }
    if (_dist.Text != v.Distance) _dist.Text = v.Distance;
  }

  /// <summary>A key press: true when it picked a way (Left/Up/Right, Down for a U-turn) at the junction showing.</summary>
  public bool Press(Key k) {
    TurnChoice? c = k switch { Key.Left => TurnChoice.Left, Key.Up => TurnChoice.Straight, Key.Right => TurnChoice.Right, Key.Down => TurnChoice.UTurn, _ => null };
    if (c is not { } choice || _shown?.Accepts(choice) != true) return false;
    AudioDirector.I?.PlaySting("ui_click", Ui.UiDb);
    Pick(choice);
    return true;
  }

  void Pick(TurnChoice c) { _cursor.Choose(c); Refresh(); }

  void PickCard(TurnChoice c, int i) {
    var card = _shown?.Options.FirstOrDefault(o => o.Choice == c)?.Cards.ElementAtOrDefault(i);
    if (card is not null) _cursor.Choose(c, card.Destination.Id);
    Refresh();
  }

  /// <summary>Dev: the card button i (0 or 1) above the way <paramref name="c"/> (the junction check taps it through the input pipeline).</summary>
  internal Button CardFor(TurnChoice c, int i) => _cards[(int)c, i];

  /// <summary>Dev: the button for <paramref name="c"/> (the junction check taps it through the input pipeline).</summary>
  internal Button ButtonFor(TurnChoice c) => _buttons[(int)c];

  void Rebuild(JunctionView v) {
    _status.Text = v.Status ?? ""; _status.Visible = v.Status is not null;
    _status.AddThemeColorOverride("font_color", v.Locked ? White : Ui.Warn);
    foreach (var c in Enum.GetValues<TurnChoice>()) {
      var b = _buttons[(int)c]; var o = v.Options.FirstOrDefault(x => x.Choice == c);
      if (b.Visible != o is not null) { b.Visible = o is not null; b.GetParent<Control>().Visible = o is not null; }
      for (var i = 0; i < 2; i++) {
        var k = _cards[(int)c, i]; var card = o?.Cards.ElementAtOrDefault(i);
        if (k.Visible != card is not null) k.Visible = card is not null;
        if (card is null) continue;
        _names[(int)c, i].Text = card.Destination.Name; _kms[(int)c, i].Text = $"{card.DistanceM / 1000:0.0} km";
        var live = _cursor.Roaming && !v.Locked; // a route ride or a locked race shows the cards, dimmed
        var cs = CardStyles[card.Destination.Id == _cursor.Goal?.Id && _cursor.Roaming ? 1 : 0];
        foreach (var name in (string[])["normal", "hover", "pressed", "disabled"]) k.AddThemeStyleboxOverride(name, cs);
        k.MouseFilter = live ? MouseFilterEnum.Stop : MouseFilterEnum.Ignore; k.Modulate = live ? Colors.White : CardDim;
      }
      if (o is null) continue;
      if (b.Text != o.RoadName) b.Text = o.RoadName; // shaped again only when the road changes
      var st = (o.Selected ? 2 : 0) + (o.IsRoute ? 1 : 0);
      if (st != _style[(int)c]) { foreach (var name in (string[])["normal", "hover", "pressed", "disabled"]) b.AddThemeStyleboxOverride(name, Styles[st]); _style[(int)c] = st; }
      b.MouseFilter = v.Locked ? MouseFilterEnum.Ignore : MouseFilterEnum.Stop;
      b.Modulate = v.Locked && !o.IsRoute ? Dim : Colors.White;
    }
    _goal = _cursor.Goal?.Id;
    var ways = v.Options.Count > 0;
    _ways.Visible = ways; _bar.GetParent<Control>().Visible = ways;
    OffsetLeft = OffsetRight = 0; OffsetBottom = OffsetTop; // shrink to the new contents, still centred (it grows both ways)
  }

  static StyleBoxFlat Box(Color bg, Color? border) {
    var s = new StyleBoxFlat { BgColor = bg, CornerRadiusTopLeft = 12, CornerRadiusTopRight = 12, CornerRadiusBottomLeft = 12, CornerRadiusBottomRight = 12,
      ContentMarginLeft = 14, ContentMarginRight = 14, ContentMarginTop = 8, ContentMarginBottom = 8 };
    if (border is { } c) { s.SetBorderWidthAll(3); s.BorderColor = c; }
    return s;
  }

  // ---------- arrow icons (the font has no arrows): white strokes drawn into a texture once ----------
  static readonly Dictionary<TurnChoice, Texture2D> Arrows = new();
  const int Px = 40;

  static Texture2D Arrow(TurnChoice c) {
    if (Arrows.TryGetValue(c, out var t)) return t;
    // Stroke path and arrowhead (tip, base, base) in a 40 px box, y down.
    var (path, head) = c switch {
      TurnChoice.Left => (new Vector2[] { new(26, 37), new(26, 20), new(15, 20) }, new Vector2[] { new(3, 20), new(16, 9), new(16, 31) }),
      TurnChoice.Right => (new Vector2[] { new(14, 37), new(14, 20), new(25, 20) }, new Vector2[] { new(37, 20), new(24, 9), new(24, 31) }),
      TurnChoice.UTurn => (UPath(), new Vector2[] { new(12, 38), new(3, 25), new(21, 25) }),
      _ => (new Vector2[] { new(20, 37), new(20, 16) }, new Vector2[] { new(20, 3), new(8, 17), new(32, 17) }),
    };
    var px = new byte[Px * Px * 4];
    for (var y = 0; y < Px; y++)
      for (var x = 0; x < Px; x++) {
        var hit = 0; // 4x4 samples per pixel: smooth edges
        for (var sy = 0; sy < 4; sy++) for (var sx = 0; sx < 4; sx++) {
          var p = new Vector2(x + (sx + 0.5f) / 4, y + (sy + 0.5f) / 4);
          var on = InTriangle(p, head[0], head[1], head[2]); // plain math: tens of thousands of samples, no engine calls
          for (var i = 0; !on && i + 1 < path.Length; i++) on = SegmentDistance(p, path[i], path[i + 1]) <= 3.5f;
          if (on) hit++;
        }
        var o = (y * Px + x) * 4; px[o] = px[o + 1] = px[o + 2] = 255; px[o + 3] = (byte)(hit * 255 / 16);
      }
    return Arrows[c] = ImageTexture.CreateFromImage(Image.CreateFromData(Px, Px, false, Image.Format.Rgba8, px));
  }

  static bool InTriangle(Vector2 p, Vector2 a, Vector2 b, Vector2 c) {
    float d1 = (p - b).Cross(a - b), d2 = (p - c).Cross(b - c), d3 = (p - a).Cross(c - a);
    return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0));
  }
  static float SegmentDistance(Vector2 p, Vector2 a, Vector2 b) {
    var ab = b - a; var t = Math.Clamp((p - a).Dot(ab) / ab.LengthSquared(), 0, 1);
    return p.DistanceTo(a + ab * t);
  }

  // Up the right, over the top in a half circle, down the left to the head.
  static Vector2[] UPath() {
    var l = new List<Vector2> { new(28, 37) };
    for (var i = 0; i <= 12; i++) { var a = Mathf.Pi * i / 12; l.Add(new Vector2(20 + 8 * MathF.Cos(a), 16 - 8 * MathF.Sin(a))); }
    l.Add(new Vector2(12, 26));
    return [.. l];
  }
}
