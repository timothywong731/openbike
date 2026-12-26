using System.Diagnostics;
using System.Globalization;
using Godot;
using OpenBike.Core.Physics;
using OpenBike.Core.World;
using OpenBike.World;

namespace OpenBike;

/// <summary>Full-screen route picker: the world's routes as cards on the left (lap length, climb, loop or out and back, the route's shape),
/// a map of the area on the right with every route on it and the selected one highlighted, and under the map the selected route's
/// profile, numbers, start and estimated lap time. Tapping a card or a route on the map picks it for every ride type (free ride,
/// workouts, ghost races) and saves it (a card also eases the map to it); Up/Down step through the routes (one a press: each pick saves and
/// re-resolves a race); Close, Enter or Esc go back.
/// Hovering a card brightens its route on the map, and hovering a route on the map lights its card.</summary>
public partial class RoutePicker : Control {
  /// <summary>A route was picked (and saved).</summary>
  public event Action? Selected;
  /// <summary>How long the last Open took (ms): the map's data on the first, the cards and the selection.</summary>
  public double OpenMs { get; private set; }
  /// <summary>The estimate's power, as a share of the rider's FTP: a steady endurance pace.</summary>
  public const double PacePct = 75;

  VBoxContainer _list = null!; RouteMap _map = null!; Control _profileView = null!;
  Label _name = null!, _stats = null!, _start = null!, _eta = null!;
  readonly List<(Button B, Control Swatch)> _cards = new();
  RouteMapModel? _model; MapOverview _ctx = MapOverview.Empty; bool[] _oab = [];
  BackgroundLoad<(RouteMapModel Model, MapOverview Ctx)> _prep = null!; // the map's data, read off the main thread from startup (the open stays quick)
  ScrollContainer _scroll = null!;
  PhysicsConstants _pc = new();
  IReadOnlyList<(double DistanceM, double H)> _profile = [];
  int _sel = -1, _hover = -1;

  public RouteMap Map => _map;
  /// <summary>The map's data, read off the main thread from startup (the roam map shares it).</summary>
  public Task<(RouteMapModel Model, MapOverview Ctx)> MapData => _prep.Get();

  public override void _Ready() {
    var w = App.I.World;
    _prep = new(() => (new RouteMapModel(w.Routes), w.Area == WorldLoader.NetworkArea ? WorldLoader.LondonOverview : WorldLoader.ReadOverview(w.Area)));
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 16), ("bottom", 16) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 12); margin.AddChild(page);
    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(Ui.Title("Routes", 38));
    top.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    if (w.Chunks is not null) {
      top.AddChild(_design = Ui.Button("Design route", () => Design(_draft is null), minW: 190));
      top.AddChild(_delete = Ui.Button("Delete", ConfirmDelete, minW: 124));
    }
    top.AddChild(Ui.Button("All routes", () => _map.ShowAll(), minW: 160));
    top.AddChild(Ui.Button("Close", Close, minW: 140));

    var body = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; body.AddThemeConstantOverride("separation", 12); page.AddChild(body);
    var col = new VBoxContainer(); col.AddThemeConstantOverride("separation", 8);
    col.AddChild(Ui.Label("ROUTES", "Cap"));
    _list = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _list.AddThemeConstantOverride("separation", 8);
    _scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, SizeFlagsVertical = SizeFlags.ExpandFill };
    _scroll.AddChild(_list); col.AddChild(_scroll);
    _catalog = Ui.Card(col); _catalog.CustomMinimumSize = new Vector2(390, 0); body.AddChild(_catalog);

    var right = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; right.AddThemeConstantOverride("separation", 12); body.AddChild(right);
    if (w.Chunks is not null) BuildDesigner(body);
    _map = new RouteMap();
    _map.NodePicked += Connect;
    _map.Picked += i => Select(i, fit: false); // the map stays put under the finger: taps on a shared road take turns there
    _map.Hovered += i => { _hover = i; Looks(); };
    // The map in a rounded frame, clipped to it like the cards around it.
    var frame = new PanelContainer { SizeFlagsVertical = SizeFlags.ExpandFill, ClipChildren = ClipChildrenMode.AndDraw };
    frame.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = RouteMap.Land, CornerRadiusTopLeft = 10, CornerRadiusTopRight = 10, CornerRadiusBottomLeft = 10, CornerRadiusBottomRight = 10 });
    frame.AddChild(_map); right.AddChild(frame);
    var strip = new HBoxContainer(); strip.AddThemeConstantOverride("separation", 20);
    _profileView = new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, 96), MouseFilter = MouseFilterEnum.Ignore };
    _profileView.Draw += DrawProfile; strip.AddChild(_profileView);
    var stats = new VBoxContainer { CustomMinimumSize = new Vector2(330, 0), Alignment = BoxContainer.AlignmentMode.Center }; stats.AddThemeConstantOverride("separation", 2);
    _name = Ui.Label("", "Heavy"); _name.AddThemeFontSizeOverride("font_size", 24); _name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
    _stats = Ui.Label("", "Num"); _start = Ui.Label("", "Unit"); _eta = Ui.Label("", "Unit");
    foreach (var l in new[] { _name, _stats, _start, _eta }) stats.AddChild(l);
    strip.AddChild(stats);
    right.AddChild(Ui.Card(strip));
  }

  public void Open() {
    var sw = Stopwatch.StartNew();
    if (_model is null) Build();
    var current = App.I.Route();
    _sel = -1; _hover = -1; _map.ResetInput();
    Select(Math.Max(0, _model!.Routes.ToList().FindIndex(t => t.RouteId == current.RouteId)), fit: false, save: false);
    _map.ShowAll(ease: false); // the whole network first: every option at a glance
    Visible = true;
    OpenMs = sw.Elapsed.TotalMilliseconds;
  }

  /// <summary>The map and the cards, once: the world doesn't change while the app runs. _model is set last, so a Build that fails is
  /// tried afresh on the next Open; a context the map can't draw is dropped (the roads alone) rather than leaving the picker empty.
  /// The data comes from _prep (waited for if the picker opens before it is read).</summary>
  void Build() {
    var w = App.I.World; (var model, _ctx) = _prep.Get().Result;
    if (!ReferenceEquals(model.Routes, w.Routes)) model = new RouteMapModel(w.Routes);
    _pc = PhysicsConstants.Parse(Godot.FileAccess.GetFileAsString("res://physics.json"));
    _model = model;
    _oab = [.. w.Routes.Select(RouteMapModel.IsOutAndBack)]; // a loop with a spur ridden up and back is still a loop
    try { _map.SetData(model, _ctx); }
    catch (Exception e) { GD.PushError($"The route map's context failed, drawing the roads alone: {e}"); _ctx = MapOverview.Empty; _map.SetData(model, _ctx); }
    foreach (var c in _list.GetChildren()) { _list.RemoveChild(c); c.QueueFree(); }
    _cards.Clear();
    for (var i = 0; i < w.Routes.Count; i++) {
      var (t, k) = (w.Routes[i], i);
      var b = Ui.Button("", () => Select(k, fit: true), minH: 96);
      b.MouseFilter = MouseFilterEnum.Pass; // Pass: the list still drag-scrolls
      b.MouseEntered += () => _map.SetHover(k); b.MouseExited += () => _map.SetHover(-1);
      var row = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; row.AddThemeConstantOverride("separation", 12);
      row.SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect); row.OffsetLeft = 12; row.OffsetRight = -12;
      var swatch = new Control { CustomMinimumSize = new Vector2(72, 72), SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore };
      swatch.Draw += () => DrawSwatch(swatch, k);
      var text = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, Alignment = BoxContainer.AlignmentMode.Center, MouseFilter = MouseFilterEnum.Ignore };
      text.AddThemeConstantOverride("separation", 0);
      var name = Ui.Label(t.Name, "Heavy", wrap: true); name.AddThemeFontSizeOverride("font_size", 20); name.MaxLinesVisible = 2; name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
      text.AddChild(name); text.AddChild(Ui.Label($"{RouteList.Stats(t.LengthM, t.TotalClimbM)} · {Kind(k)}", "Unit"));
      row.AddChild(swatch); row.AddChild(text); b.AddChild(row);
      _list.AddChild(b); _cards.Add((b, swatch));
    }
  }

  string Kind(int i) => !_model!.Routes[i].Plan.Loop ? "point to point" : _oab[i] ? "out and back" : "loop";

  /// <summary>Shows route <paramref name="i"/> as the selected one and, when <paramref name="save"/> (a tap, a key), picks and saves it as
  /// the old list did; <paramref name="fit"/>: the map eases to it.</summary>
  void Select(int i, bool fit, bool save = true) {
    if (_model is null || i < 0 || i >= _model.Routes.Count) return;
    if (_delete is not null) _delete.Visible = _model.Routes[i].RouteId.StartsWith("custom-", StringComparison.Ordinal);
    _sel = i; Looks(); _map.Select(i, fit);
    var card = _cards[i].B; Callable.From(() => { if (IsInstanceValid(card) && card.IsInsideTree()) _scroll.EnsureControlVisible(card); }).CallDeferred(); // Up/Down, a tap on the map: once the list scrolls
    var t = _model.Routes[i];
    ShowTrack(t, $"{Kind(i)} · {_model.StartName(i, _ctx.Labels)}");
    if (save) { App.I.SetRoute(t.RouteId); Selected?.Invoke(); }
  }

  void ShowTrack(RouteTrack t, string description) {
    _profile = RouteMapModel.Profile(t); _profileView.QueueRedraw();
    var p = App.I.Settings.Profile; var watts = p.FtpW * PacePct / 100;
    var s = RouteMapModel.EstimateTimeS(t, p.WeightKg, watts, _pc);
    _name.Text = t.Name;
    // Let a long route title borrow space from the elevation chart, keeping both readable.
    var titleWidth = _name.GetThemeFont("font").GetStringSize(t.Name, fontSize: 24).X;
    _name.CustomMinimumSize = new Vector2(Math.Min(440, Mathf.Ceil(titleWidth) + 2), 0);
    _stats.Text = RouteList.Stats(t.LengthM, t.TotalClimbM);
    _start.Text = description;
    _eta.Text = double.IsFinite(s) ? string.Create(CultureInfo.InvariantCulture, $"≈ {Duration(s)} at {watts:0} W ({PacePct:0}% FTP)") : "";
  }

  /// <summary>"9 min", "1 h 05 min".</summary>
  static string Duration(double s) { var m = (int)Math.Round(s / 60); return m < 60 ? $"{m} min" : $"{m / 60} h {m % 60:00} min"; }

  /// <summary>The selected card outlined in orange; the card of the route under the pointer on the map lit as if hovered.</summary>
  void Looks() {
    for (var i = 0; i < _cards.Count; i++) {
      var b = _cards[i].B;
      Ui.Mark(b, i == _sel);
      if (i != _sel && i == _hover) b.AddThemeStyleboxOverride("normal", b.GetThemeStylebox("hover"));
      _cards[i].Swatch.QueueRedraw();
    }
  }

  /// <summary>The route's shape (the card's icon: a ring for a loop, a line for an out and back), orange when it is the selected one.</summary>
  void DrawSwatch(Control c, int i) {
    if (_model is null) return;
    c.DrawStyleBox(Ui.Flat(Ui.TitleBar, 12), new Rect2(Vector2.Zero, c.Size));
    var v = MapView.Fit(_model.RouteBounds(i), c.Size.X, c.Size.Y, 7);
    foreach (var id in _model.RouteRoads[i])
      c.DrawPolyline([.. _model.Roads[id].Select(p => { var (x, y) = v.ToScreen(p.E, p.N); return new Vector2((float)x, (float)y); })],
        i == _sel ? Ui.Orange : new Color(1, 1, 1, 0.8f), 2.5f, true);
  }

  void DrawProfile() {
    var c = _profileView; var sz = c.Size;
    if (_profile.Count < 2 || sz.X < 10) return;
    double lo = _profile.Min(p => p.H), hi = _profile.Max(p => p.H), span = Math.Max(hi - lo, 10), len = _profile[^1].DistanceM;
    var line = _profile.Select(p => new Vector2((float)(p.DistanceM / len * sz.X), (float)(sz.Y - 4 - (p.H - lo) / span * (sz.Y - 26)))).ToArray();
    c.DrawColoredPolygon([.. line, new Vector2(sz.X, sz.Y), new Vector2(0, sz.Y)], new Color(1, 0.541f, 0.165f, 0.35f));
    c.DrawPolyline(line, Ui.Orange, 2.5f, true);
    var font = GetThemeDefaultFont(); var dim = new Color(1, 1, 1, 0.75f);
    c.DrawString(font, new Vector2(0, 13), string.Create(CultureInfo.InvariantCulture, $"ELEVATION {lo:0}–{hi:0} m"), HorizontalAlignment.Left, -1, 12, dim);
    c.DrawString(font, new Vector2(sz.X - 200, 13), string.Create(CultureInfo.InvariantCulture, $"{len / 1000:0.0} km"), HorizontalAlignment.Right, 200, 12, dim);
  }

  public void Close() {
    if (_draft is not null) Design(false);
    Visible = false;
  }

  internal int DevHoverCard => _hover;
  internal int DevScroll => _scroll.ScrollVertical;

  /// <summary>Dev harness: taps route card <paramref name="i"/>.</summary>
  internal void PickRow(int i) { if (i >= 0 && i < _cards.Count) _cards[i].B.EmitSignal(BaseButton.SignalName.Pressed); }

  public override void _UnhandledInput(InputEvent e) {
    if (!Visible || e is not InputEventKey { Pressed: true } k) return;
    if (_draft is not null) {
      if (k.Keycode == Key.Escape) Design(false); else return;
    }
    else if (k.Keycode is Key.Escape or Key.Enter or Key.KpEnter && !k.Echo) Close();
    else if (k.Keycode is Key.Up or Key.Down && !k.Echo && _model is not null) Select((_sel + (k.Keycode == Key.Down ? 1 : -1) + _model.Routes.Count) % _model.Routes.Count, fit: true);
    else return;
    GetViewport().SetInputAsHandled();
  }
}
