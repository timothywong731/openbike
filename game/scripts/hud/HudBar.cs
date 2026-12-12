using Godot;

namespace OpenBike;

// The bottom of the HUD, as the reference lays it out: the Menu pill bottom-left and, bottom-centre, the action bar: square tiles with
// OpenBike's own drawn icons and a key hint each (U-turn Down, Screenshot F12, View C, Graph G, Riders R; a workout's −5% −, +5% +,
// ERG E, Skip Tab and End, two taps). It hides after a few idle seconds and comes back on a mouse move, a touch or a key; the junction
// prompt is not part of it and never hides with it. A screenshot flashes the screen white and says whether it was saved.
public partial class Hud {
  const double BarShowS = 4, BarFirstS = 8;
  const float TileS = 60, BarY = Edge + BottomRowH + 10, MsgY = BarY + TileS + 16 + 10; // the bar's foot; a message's, above the bar
  static readonly Color TileBg = new("1a3354"), TileHover = new("24456e"), TilePressed = Ui.OrangeDeep, TileDim = new(1, 1, 1, 0.35f);
  HBoxContainer _bar = null!; Tile _graphTile = null!, _ridersTile = null!, _uturnTile = null!;
  double _barS = BarFirstS; bool _graphOn = true, _ridersOn = true;
  PanelContainer _toast = null!; Label _toastText = null!; double _toastS; ColorRect _flash = null!;

  /// <summary>An action bar tile: a button drawn as a square with its icon (or a short caption), the key hint in its corner and, for a
  /// toggle that is on, an orange bar along its foot. Armed (End's first tap) turns it red.</summary>
  internal sealed partial class Tile : Button {
    public HudIcon.Kind? Glyph; public string Caption = "", Hint = "";
    bool _on, _armed;
    public bool On { get => _on; set { if (_on != value) { _on = value; QueueRedraw(); } } }
    public bool Armed {
      get => _armed;
      set { if (_armed == value) return; _armed = value; foreach (var n in (string[])["normal", "hover"]) AddThemeStyleboxOverride(n, Box(value ? Ui.Bad : n == "hover" ? TileHover : TileBg)); }
    }
    public Tile() {
      CustomMinimumSize = new Vector2(TileS, TileS); FocusMode = FocusModeEnum.None;
      AddThemeStyleboxOverride("normal", Box(TileBg)); AddThemeStyleboxOverride("hover", Box(TileHover)); AddThemeStyleboxOverride("pressed", Box(TilePressed));
      AddThemeStyleboxOverride("disabled", Box(TileBg with { A = 0.5f })); AddThemeStyleboxOverride("focus", new StyleBoxEmpty());
    }
    static StyleBoxFlat Box(Color c) => Rounded(c, 10, 0, 0);
    public override void _Draw() {
      var col = Disabled ? TileDim : Colors.White;
      if (Glyph is { } g) HudIcon.Paint(this, g, new Rect2(Size.X * 0.27f, Size.Y * 0.16f, Size.X * 0.46f, Size.Y * 0.46f), col);
      else {
        var f = Heavy; var px = Caption.Length > 3 ? 17 : 20;
        DrawString(f, new Vector2(0, Size.Y * 0.47f + px * 0.36f), Caption, HorizontalAlignment.Center, Size.X, px, col);
      }
      var hint = col with { A = col.A * 0.7f };
      if (Hint == "Down") HudIcon.Paint(this, HudIcon.Kind.Down, new Rect2(Size.X - 17, Size.Y - 16, 11, 11), hint);
      else if (Hint != "") DrawString(Heavy, new Vector2(4, Size.Y - 6), Hint, HorizontalAlignment.Right, Size.X - 9, 11, hint);
      if (_on) DrawRect(new Rect2(10, Size.Y - 5, Size.X - 20, 3), Ui.Orange);
    }
  }

  Tile NewTile(string name, HudIcon.Kind? glyph, string caption, string hint, string tip, Action press, string sfx = "ui_click") {
    var t = new Tile { Name = name, Glyph = glyph, Caption = caption, Hint = hint, TooltipText = tip };
    t.Pressed += () => { if (sfx != "") Ui.Sfx(sfx); press(); _barS = Math.Max(_barS, BarShowS); };
    return t;
  }

  static Control Separator() => new ColorRect { Color = new Color(1, 1, 1, 0.18f), CustomMinimumSize = new Vector2(2, TileS - 16), SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore };

  void BuildMenuAndBar() {
    var menu = Ui.Button("MENU", () => Menu?.Invoke(), primary: true, minW: (int)MenuW, minH: 50, sfx: ""); // the ride menu plays ui_open
    menu.Name = "PauseButton"; menu.Theme = Ui.Theme; menu.AddThemeFontOverride("font", Heavy); menu.AddThemeFontSizeOverride("font_size", 24);
    foreach (var (n, c) in new[] { ("normal", Ui.Orange), ("hover", new Color("ff8a3a")), ("pressed", Ui.OrangeDeep) }) menu.AddThemeStyleboxOverride(n, Rounded(c, 12, 16, 4));
    menu.TooltipText = "Ride menu (Esc)";
    AddChild(Place(menu, Edge, Edge + (BottomRowH - 50) / 2, bottom: true)); // centred in the bottom row's band, beside the graph

    // Tiles are FocusMode.None: a clicked tile never takes focus, so Tab/Space/Enter can't move focus or re-press it.
    _bar = Row(8); _bar.MouseFilter = MouseFilterEnum.Ignore;
    _bar.AddChild(_uturnTile = NewTile("Tile_UTurn", HudIcon.Kind.UTurn, "", "Down", "U-turn (Down)", () => UTurn?.Invoke()));
    _bar.AddChild(NewTile("Tile_Shot", HudIcon.Kind.Camera, "", "F12", "Screenshot (F12)", Screenshot, ""));
    _bar.AddChild(NewTile("Tile_View", HudIcon.Kind.View, "", "C", "Camera view: chase or first person (C)", () => View?.Invoke()));
    _bar.AddChild(_graphTile = NewTile("Tile_Graph", HudIcon.Kind.Graph, "", "G", "Power graph on / off (G)", ToggleGraph));
    _bar.AddChild(_ridersTile = NewTile("Tile_Riders", HudIcon.Kind.Riders, "", "R", "Rider list on / off (R)", ToggleRiders));
    _graphTile.On = _ridersTile.On = true;
    SetUTurn(false, "U-turn: on the London road network only");
    var strip = new PanelContainer { MouseFilter = MouseFilterEnum.Ignore }; strip.AddThemeStyleboxOverride("panel", Rounded(PanelBg, 14, 8, 8)); strip.AddChild(_bar);
    AddChild(Centre(strip, BarY, bottom: true)); // over the road, above the bottom row: it never covers the graphs

    _toastText = H(Lbl("", al: HorizontalAlignment.Center), 20);
    AddChild(_toast = Centre(Panel(_toastText), MsgY, bottom: true)); _toast.Visible = false; _toast.MouseFilter = MouseFilterEnum.Ignore;
    _flash = new ColorRect { Color = Colors.White, MouseFilter = MouseFilterEnum.Ignore, Visible = false, ZIndex = 100 }; _flash.SetAnchorsPreset(LayoutPreset.FullRect); // over every panel
    AddChild(_flash);
  }

  /// <summary>The U-turn tile: on a road network without locked turns; otherwise greyed, its tooltip saying why.</summary>
  public void SetUTurn(bool on, string tip) { _uturnTile.Disabled = !on; _uturnTile.TooltipText = tip; _uturnTile.QueueRedraw(); }

  /// <summary>The Graph tile and the G key: the power graph (a workout's plan graph) on or off.</summary>
  public void ToggleGraph() { _graphOn = !_graphOn; ShowGraphs(); ShowBar(); }
  /// <summary>The Riders tile and the R key: the rider list on or off.</summary>
  public void ToggleRiders() { _ridersOn = !_ridersOn; _ridersPanel.Visible = _ridersOn; _ridersTile.On = _ridersOn; ShowBar(); }

  /// <summary>The camera tile (and the screenshot key): saves the frame (RideShots), flashes the screen and says whether it was saved.</summary>
  public void Screenshot() {
    var path = RideShots.Capture(GetViewport());
    Ui.Sfx(path is null ? "ui_close" : "ui_click");
    if (path is not null) { _flash.Visible = true; _flash.Modulate = new Color(1, 1, 1, 0.85f); }
    Toast(path is null ? "Screenshot failed" : "Screenshot saved", path is null ? Ui.Bad : Colors.White, 2);
  }

  /// <summary>A short message above the action bar (screenshots, End's first tap).</summary>
  void Toast(string text, Color c, double seconds) {
    _toastText.Text = text; _toastText.AddThemeColorOverride("font_color", c); _toastS = seconds;
    _toast.Visible = true; _toast.Modulate = Colors.White; _toast.OffsetLeft = _toast.OffsetRight = 0; // re-centre on the new text
  }

  /// <summary>Brings the action bar up for a few seconds (any ride key does).</summary>
  public void ShowBar() => _barS = Math.Max(_barS, BarShowS);

  // Pointer activity (a mouse move, click or touch anywhere) or a key brings the action bar up for a few seconds. A tap while it is hidden
  // only shows it (it turns visible on the next frame, after this event), so it never presses a tile the rider couldn't see.
  public override void _Input(InputEvent e) {
    if (e is InputEventMouseMotion or InputEventMouseButton or InputEventScreenTouch or InputEventScreenDrag or InputEventKey { Pressed: true }) ShowBar();
  }

  void UpdateBar(double dt) {
    _barS -= dt; Fade(_bar.GetParent<Control>(), _barS > 0 || _endArmS > 0, dt); // an armed End stays up until it times out
    if (_toastS > 0 && (_toastS -= dt) <= 0) _toastS = 0;
    if (_toast.Visible) Fade(_toast, _toastS > 0, dt);
    if (_flash.Visible) { var a = _flash.Modulate.A - (float)(dt / 0.3); _flash.Modulate = new Color(1, 1, 1, Math.Max(0, a)); if (a <= 0) _flash.Visible = false; }
  }
}
