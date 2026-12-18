using Godot;
using OpenBike.Core.Devices;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>The junction prompt, bottom centre above the elevation strip from 200 m out (JunctionView): one square card per way in a row,
/// with a black disc and the way's arrow on its top edge, and a rounded name pill under it; a countdown bar to the junction under the row,
/// and a status line over it: "Turns locked" in a race, "Off route — rejoin at …" off the route (shown between junctions too).
/// A card shows the way's best destination (DestinationRanking.Cards): its cameo, or the way's road name as text when it has none, with
/// the destination's short name on the pill (the road name when the way has no destination). The way the rider will take has a thicker orange frame, is a little larger and its pill is orange;
/// a route ride's way has an orange frame. Left/Up/Right (Down: U-turn) or a tap picks a way, with the ui_click sound: the pill picks the
/// way (its text is the name); in roam the card picks it and makes its destination the goal (on a route ride the card picks the way only). The four ways' cards
/// (one per way, in key order) are made once and only updated: a junction showing up costs no node churn, and a tap never lands on a
/// control that a rebuild has freed.</summary>
public partial class JunctionPrompt : PanelContainer {
  static readonly Color White = Colors.White;
  /// <summary>The pill fill of the way the rider will take (dev checks read it).</summary>
  internal static readonly Color Picked = Ui.Orange;
  const float CardPx = 104;
  readonly NetworkCursor _cursor;
  readonly Label _status, _dist; readonly PanelContainer _statusBox;
  readonly HBoxContainer _ways;
  readonly CameoCard.Square[] _cards = new CameoCard.Square[4];
  readonly Button[] _buttons = new Button[4]; readonly Label[] _kms = new Label[4]; readonly int[] _style = [-1, -1, -1, -1]; // by TurnChoice
  string? _goal; // the goal the cards show (a change rebuilds)
  readonly Countdown _bar;
  JunctionView? _shown;
  static readonly StyleBoxFlat[] Pills = [CameoCard.Pill(false), CameoCard.Pill(true)];
  static readonly Color Dim = new(1, 1, 1, 0.55f);

  partial class Countdown : Control {
    public float Fraction = 1;
    public override void _Draw() {
      var r = Size.Y / 2;
      DrawRect(new Rect2(Vector2.Zero, Size), new Color(1, 1, 1, 0.25f));
      DrawRect(new Rect2(0, 0, Math.Max(Size.X * Fraction, r), Size.Y), Ui.Orange);
    }
  }

  // The black disc with the way's arrow, on the card's top edge.
  partial class Badge : Control {
    readonly Texture2D _arrow;
    public Badge(Texture2D arrow) { _arrow = arrow; MouseFilter = MouseFilterEnum.Ignore; CustomMinimumSize = new Vector2(36, 36); }
    public override void _Draw() {
      var c = Size / 2; DrawCircle(c, 18, Colors.Black); DrawArc(c, 18, 0, Mathf.Tau, 32, White, 2, true);
      DrawTextureRect(_arrow, new Rect2(c - new Vector2(13, 13), new Vector2(26, 26)), false);
    }
  }

  public JunctionPrompt(NetworkCursor cursor) {
    _cursor = cursor; Name = "JunctionPrompt"; ThemeTypeVariation = "HudPanel"; MouseFilter = MouseFilterEnum.Ignore; Visible = false;
    AddThemeStyleboxOverride("panel", new StyleBoxEmpty());
    var v = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; v.AddThemeConstantOverride("separation", 8); AddChild(v);
    _statusBox = new PanelContainer { MouseFilter = MouseFilterEnum.Ignore, SizeFlagsHorizontal = SizeFlags.ShrinkCenter }; _statusBox.AddThemeStyleboxOverride("panel", Hud.Card(14, 4));
    _statusBox.AddChild(_status = Hud.H(Hud.Lbl("", "", Ui.Warn, al: HorizontalAlignment.Center), 18)); v.AddChild(_statusBox);
    v.AddChild(_ways = Hud.Row(18, BoxContainer.AlignmentMode.Center)); _ways.MouseFilter = MouseFilterEnum.Ignore;
    var bar = Hud.Row(10);
    bar.AddChild(_bar = new Countdown { CustomMinimumSize = new Vector2(0, 6), SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore });
    bar.AddChild(_dist = Hud.H(Hud.Lbl("", "", minW: 56, al: HorizontalAlignment.Right), 16));
    _dist.AddThemeColorOverride("font_outline_color", new Color(0, 0, 0, 0.6f)); _dist.AddThemeConstantOverride("outline_size", 4);
    v.AddChild(bar);
    foreach (var c in Enum.GetValues<TurnChoice>()) { // left to right, U-turn last: as the junction lists its ways
      var col = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore, Visible = false, Name = "Way" + c, Alignment = BoxContainer.AlignmentMode.End };
      col.AddThemeConstantOverride("separation", 6);
      var card = _cards[(int)c] = new CameoCard.Square(() => PickCard(c)); card.Button.SizeFlagsHorizontal = SizeFlags.ShrinkCenter;
      var badge = new Badge(Arrow(c)); badge.SetAnchorsPreset(LayoutPreset.CenterTop); badge.OffsetLeft = -18; badge.OffsetRight = 18; badge.OffsetTop = -20; badge.OffsetBottom = 16;
      card.Button.AddChild(badge);
      col.AddChild(new Control { CustomMinimumSize = new Vector2(0, 14), MouseFilter = MouseFilterEnum.Ignore }); // room for the disc
      col.AddChild(card.Button);
      var km = _kms[(int)c] = Hud.H(Hud.Lbl("", al: HorizontalAlignment.Center), 12); // the distance, on the card's foot
      var kmBox = new StyleBoxFlat { BgColor = new Color(0, 0, 0, 0.55f), CornerRadiusTopLeft = 8, CornerRadiusTopRight = 8, CornerRadiusBottomLeft = 8, CornerRadiusBottomRight = 8, ContentMarginLeft = 6, ContentMarginRight = 6 };
      km.AddThemeStyleboxOverride("normal", kmBox); km.MouseFilter = MouseFilterEnum.Ignore;
      km.SetAnchorsPreset(LayoutPreset.CenterBottom); km.GrowHorizontal = GrowDirection.Both; km.GrowVertical = GrowDirection.Begin; km.OffsetBottom = km.OffsetTop = -8;
      card.Button.AddChild(km);
      var b = Ui.Button("", () => Pick(c), minW: 0, minH: 30); b.SizeFlagsHorizontal = SizeFlags.ShrinkCenter; // Ui.Button plays ui_click
      b.AddThemeFontOverride("font", Hud.Heavy); b.AddThemeFontSizeOverride("font_size", 15);
      col.AddChild(b); _ways.AddChild(col); _buttons[(int)c] = b;
    }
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

  internal void Press(BikeButton button) {
    if (_shown is not { Locked: false, Options.Count: > 0 } view) return;
    if (button == BikeButton.Action) {
      if (!_cursor.Roaming) return;
      PickCard(view.Options.First(o => o.Selected).Choice);
    } else if (_cursor.StepTurn(next: button == BikeButton.Up)) Refresh();
    else return;
    Ui.Sfx("ui_click");
  }

  void Pick(TurnChoice c) { _cursor.Choose(c); Refresh(); }

  // The card: in roam its destination becomes the goal; otherwise (or with none) it picks the way, as the pill does.
  void PickCard(TurnChoice c) {
    var card = _shown?.Options.FirstOrDefault(o => o.Choice == c)?.Cards.FirstOrDefault();
    if (card is not null && _cursor.Roaming) _cursor.Choose(c, card.Destination.Id); else _cursor.Choose(c);
    Refresh();
  }

  /// <summary>Dev: the card above the way <paramref name="c"/> (one per way; <paramref name="i"/> is kept for the junction check).</summary>
  internal Button CardFor(TurnChoice c, int i) => _cards[(int)c].Button;

  /// <summary>Dev: the name pill for <paramref name="c"/>, which picks the way (the junction check taps it through the input pipeline).</summary>
  internal Button ButtonFor(TurnChoice c) => _buttons[(int)c];

  void Rebuild(JunctionView v) {
    _status.Text = v.Status ?? ""; _statusBox.Visible = v.Status is not null;
    _status.AddThemeColorOverride("font_color", v.Locked ? White : Ui.Warn);
    foreach (var c in Enum.GetValues<TurnChoice>()) {
      var b = _buttons[(int)c]; var o = v.Options.FirstOrDefault(x => x.Choice == c);
      var col = b.GetParent<Control>(); if (col.Visible != o is not null) col.Visible = o is not null;
      if (b.Visible != o is not null) b.Visible = _cards[(int)c].Button.Visible = o is not null; // the dev checks read these
      if (o is null) continue;
      var card = o.Cards.FirstOrDefault(); var d = card?.Destination;
      var goal = d is not null && d.Id == _cursor.Goal?.Id && _cursor.Roaming;
      _cards[(int)c].Show(d, o.RoadName, o.Selected || goal, o.IsRoute, CardPx);
      var name = d is null ? o.RoadName : Destinations.ShortName(d.Name);
      if (b.Text != name) b.Text = name; // shaped again only when the name changes
      _kms[(int)c].Text = card is null ? "" : $"{card.DistanceM / 1000:0.0} km"; _kms[(int)c].Visible = card is not null;
      var st = o.Selected ? 1 : 0;
      if (st != _style[(int)c]) {
        CameoCard.Style(b, Pills[st]);
        foreach (var n in (string[])["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_disabled_color"]) b.AddThemeColorOverride(n, st == 1 ? White : CameoCard.Navy);
        _style[(int)c] = st;
      }
      var live = !v.Locked;
      b.MouseFilter = _cards[(int)c].Button.MouseFilter = live ? MouseFilterEnum.Stop : MouseFilterEnum.Ignore;
      col.Modulate = v.Locked && !o.IsRoute ? Dim : Colors.White;
    }
    _goal = _cursor.Goal?.Id;
    var ways = v.Options.Count > 0;
    _ways.Visible = ways; _bar.GetParent<Control>().Visible = ways;
    OffsetLeft = OffsetRight = 0; OffsetTop = OffsetBottom; // shrink to the new contents, still centred (it grows up and both ways)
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
