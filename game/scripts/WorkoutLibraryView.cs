using Godot;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Full-screen workout library, laid out as the genre lays out its own: categories on the left, duration filters along the top,
/// and the workouts as a grid of cards (the category, the name in the heavy face, the zone-coloured block chart, the duration and the
/// effort). Tapping a card opens its detail view: a back arrow and the name, the stats with icons (duration, effort 1-5, stress,
/// category), the description, a big orange [Start ride] (pick it and ride now) beside [Select] (pick it for the start screen), the
/// block graph against a dashed line at your FTP (labelled, the top target at the right), the time in each zone as six discs and the
/// intervals. Esc goes from the detail back to the grid, and from the grid closes. Imports .zwo files into App.WorkoutsDir.</summary>
public partial class WorkoutLibraryView : Control {
  static readonly string[] Categories = ["All", "Tests", "Recovery", "Endurance", "Tempo", "Sweet Spot", "Threshold", "VO2 Max", "Anaerobic", "Sprint", "Mixed", "Custom"];
  static readonly string[] Durations = ["All", "< 30 min", "30–60 min", "60–90 min", "90 min +"];
  const int CardW = 240, CardH = 236;

  /// <summary>[Select workout] was pressed; the overlay has closed.</summary>
  public event Action<WorkoutEntry>? Selected;
  /// <summary>[Start ride] was pressed: ride this workout now. The overlay has closed.</summary>
  public event Action<WorkoutEntry>? Start;
  /// <summary>Text for the start screen's toasts (text, error).</summary>
  public event Action<string, bool>? Message;

  string _cat = "All"; int _dur; string? _selId; int _ftpW = 200;
  readonly Dictionary<string, Button> _catBtns = new(), _cards = new();
  readonly List<Button> _durBtns = new();
  GridContainer _grid = null!; VBoxContainer _detail = null!;
  ScrollContainer _gridScroll = null!, _detailScroll = null!;
  Control _gridPage = null!, _detailPage = null!;
  Label _count = null!, _none = null!, _dName = null!, _dDesc = null!;
  HBoxContainer _dMeta = null!;
  Button _importBtn = null!, _selectBtn = null!, _startBtn = null!;
  WorkoutGraph _dGraph = null!; Control _dPlot = null!, _dFtpLine = null!; ZoneStrip _dZones = null!; int _dTopW;
  FileDialog _dialog = null!;

  public static string Minutes(Workout w) => (w.IsRampTest ? "Up to " : "") + $"{(int)Math.Round(w.DurationS / 60)} min";
  static string Clock(double s) { var n = (int)Math.Round(s); return $"{n / 60}:{n % 60:00}"; }
  static ScrollContainer Scroll(Control c) { var s = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled }; s.AddChild(c); return s; }
  static string Kind(Workout w) => w.IsRampTest ? "Test" : w.Category ?? "Custom";

  static bool InCategory(WorkoutEntry e, string c) => c switch {
    "All" => true,
    "Tests" => e.Workout.IsRampTest,
    "Custom" => !e.Workout.IsRampTest && (!e.BuiltIn || e.Workout.Category is null),
    _ => string.Equals(e.Workout.Category, c, StringComparison.OrdinalIgnoreCase),
  };

  static bool InDuration(Workout w, int d) {
    var m = Math.Round(w.DurationS / 60);
    return d switch { 1 => m < 30, 2 => m is >= 30 and <= 60, 3 => m is > 60 and < 90, 4 => m >= 90, _ => true };
  }

  static WorkoutEntry? Find(string? id) => App.I.Workouts.FirstOrDefault(e => e.Id == id);

  /// <summary>True while the detail view is showing (dev harness and Esc).</summary>
  public bool InDetail => _detailPage.Visible;

  public override void _Ready() {
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect); // in the tree already: plain SetAnchorsPreset would keep the zero size
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 14), ("bottom", 16) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var stack = new Control(); margin.AddChild(stack);
    _gridPage = BuildGrid(); _detailPage = BuildDetail(); _detailPage.Visible = false;
    foreach (var p in new[] { _gridPage, _detailPage }) { p.SetAnchorsPreset(LayoutPreset.FullRect); stack.AddChild(p); }

    _dialog = new FileDialog {
      FileMode = FileDialog.FileModeEnum.OpenFile, Access = FileDialog.AccessEnum.Filesystem, UseNativeDialog = true,
      Filters = ["*.zwo ; Workout file"], Title = "Import a .zwo workout",
    };
    _dialog.FileSelected += Import;
    AddChild(_dialog);
  }

  Control BuildGrid() {
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 12);
    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(Ui.Title("Workouts", 38));
    top.AddChild(new Control { CustomMinimumSize = new Vector2(16, 0) });
    for (var i = 0; i < Durations.Length; i++) { var d = i; var b = Ui.Button(Durations[i], () => { _dur = d; Refresh(); }, minW: 80); b.SizeFlagsVertical = SizeFlags.ShrinkCenter; _durBtns.Add(b); top.AddChild(b); }
    top.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    var close = Ui.Button("Close", Close, minW: 140); close.SizeFlagsVertical = SizeFlags.ShrinkCenter; top.AddChild(close);

    var body = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; body.AddThemeConstantOverride("separation", 14); page.AddChild(body);
    var cats = new VBoxContainer { CustomMinimumSize = new Vector2(170, 0), SizeFlagsHorizontal = SizeFlags.ExpandFill }; cats.AddThemeConstantOverride("separation", 4);
    foreach (var c in Categories) { var b = Ui.Button(c, () => { _cat = c; Refresh(); }, minH: 44); b.Alignment = HorizontalAlignment.Left; _catBtns[c] = b; cats.AddChild(b); }
    body.AddChild(Ui.Card(Scroll(cats)));

    var mid = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; mid.AddThemeConstantOverride("separation", 8);
    var head = new HBoxContainer { CustomMinimumSize = new Vector2(0, Ui.MinTap) }; mid.AddChild(head);
    _count = Ui.Label("", "Heavy"); _count.AddThemeFontSizeOverride("font_size", 18); _count.SizeFlagsHorizontal = SizeFlags.ExpandFill; _count.SizeFlagsVertical = SizeFlags.ShrinkCenter; head.AddChild(_count);
    _importBtn = Ui.Button("Import .zwo…", () => _dialog.PopupCentered(new Vector2I(900, 600)), minW: 180); head.AddChild(_importBtn);
    _grid = new GridContainer { Columns = 4, SizeFlagsHorizontal = SizeFlags.ExpandFill }; _grid.AddThemeConstantOverride("h_separation", 16); _grid.AddThemeConstantOverride("v_separation", 16);
    // the empty message sits above the grid, not in it: a grid splits its width over every column, so it would get a card's width
    _none = Ui.Label("", "Num", wrap: true); _none.Visible = false; mid.AddChild(_none);
    _gridScroll = Scroll(_grid); _gridScroll.SizeFlagsVertical = SizeFlags.ExpandFill; mid.AddChild(_gridScroll);
    _gridScroll.Resized += () => _grid.Columns = Math.Max(1, (int)((_gridScroll.Size.X - 12) / (CardW + 16))); // as many cards a row as fit
    body.AddChild(mid);
    return page;
  }

  Control BuildDetail() {
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 10);
    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 16); page.AddChild(top);
    var back = Ui.Button("", ShowGrid, minW: 64, minH: 56, sfx: "ui_close"); back.TooltipText = "Back to the workouts (Esc)"; back.Name = "Back";
    var arrow = new Glyph { Icon = Glyph.Kind.Back }; arrow.SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect); arrow.OffsetLeft = arrow.OffsetRight = 0;
    arrow.OffsetTop = 12; arrow.OffsetBottom = -12; back.AddChild(arrow); back.SizeFlagsVertical = SizeFlags.ShrinkCenter; top.AddChild(back);
    _dName = Ui.Title("", 42); _dName.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; _dName.SizeFlagsHorizontal = SizeFlags.ExpandFill; _dName.CustomMinimumSize = new Vector2(10, 0);
    top.AddChild(_dName);
    var closeD = Ui.Button("Close", Close, minW: 140); closeD.SizeFlagsVertical = SizeFlags.ShrinkCenter; top.AddChild(closeD);

    var body = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; body.AddThemeConstantOverride("separation", 16); page.AddChild(body);
    var left = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsStretchRatio = 1.7f }; left.AddThemeConstantOverride("separation", 12); body.AddChild(left);
    _dMeta = new HBoxContainer(); _dMeta.AddThemeConstantOverride("separation", 28); left.AddChild(_dMeta);
    _dDesc = Ui.Label("", "Num", wrap: true); _dDesc.MaxLinesVisible = 3; _dDesc.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; left.AddChild(_dDesc);
    var act = new HBoxContainer(); act.AddThemeConstantOverride("separation", 14); left.AddChild(act);
    _startBtn = Ui.Hero("Start ride", StartNow, minW: 300, minH: 68); act.AddChild(_startBtn);
    _selectBtn = Ui.Button("Select", Select, minW: 170, minH: 68); _selectBtn.TooltipText = "Pick it for the start screen's Ride button"; act.AddChild(_selectBtn);
    // the graph between its labels: your FTP at the left, level with the dashed FTP line drawn over the blocks; the top target at the right
    var chart = new VBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; chart.AddThemeConstantOverride("separation", 8);
    _dPlot = new Control { CustomMinimumSize = new Vector2(0, 150), SizeFlagsVertical = SizeFlags.ExpandFill }; chart.AddChild(_dPlot);
    _dGraph = new WorkoutGraph(); _dFtpLine = new Control { MouseFilter = MouseFilterEnum.Ignore };
    foreach (var c in new[] { _dGraph, _dFtpLine }) { c.SetAnchorsPreset(LayoutPreset.FullRect); c.OffsetLeft = 90; c.OffsetRight = -76; c.OffsetTop = 14; _dPlot.AddChild(c); }
    _dFtpLine.Draw += () => _dFtpLine.DrawDashedLine(new Vector2(0, _dGraph.YAt(1)), new Vector2(_dFtpLine.Size.X, _dGraph.YAt(1)), new Color(1, 1, 1, 0.85f), 2, 8);
    _dPlot.Draw += DrawPlotLabels;
    var zc = new CenterContainer(); _dZones = new ZoneStrip { CustomMinimumSize = new Vector2(620, 50) }; zc.AddChild(_dZones); chart.AddChild(zc);
    var chartCard = Ui.Card(chart); chartCard.SizeFlagsVertical = SizeFlags.ExpandFill; left.AddChild(chartCard);

    var ints = new VBoxContainer(); ints.AddThemeConstantOverride("separation", 6);
    ints.AddChild(Ui.Label("INTERVALS", "Cap"));
    _detail = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _detail.AddThemeConstantOverride("separation", 4);
    _detailScroll = Scroll(_detail); _detailScroll.SizeFlagsVertical = SizeFlags.ExpandFill; ints.AddChild(_detailScroll);
    var intsCard = Ui.Card(ints); intsCard.SizeFlagsHorizontal = SizeFlags.ExpandFill; body.AddChild(intsCard);
    return page;
  }

  /// <summary>Shows the library at the rider's current FTP: the grid with <paramref name="selectId"/> marked (filters reset if it is
  /// hidden), or with <paramref name="detail"/> that workout's detail view.</summary>
  public void Open(string? selectId = null, bool detail = false) {
    _ftpW = App.I.Settings.Profile.FtpW;
    if (selectId is not null) {
      _selId = selectId;
      if (Find(selectId) is { } e && !(InCategory(e, _cat) && InDuration(e.Workout, _dur))) { _cat = "All"; _dur = 0; }
    }
    Visible = true; Refresh();
    if (detail && Find(_selId) is not null) ShowDetail(); else { ShowGrid(); ScrollToSelected(); }
  }

  async void ScrollToSelected() {
    await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); // after the grid has been laid out
    if (_selId is not null && _cards.GetValueOrDefault(_selId) is { } c && IsInstanceValid(c)) _gridScroll.EnsureControlVisible(c);
  }

  public void Close() => Visible = false;

  public override void _UnhandledInput(InputEvent e) {
    if (!Visible || e is not InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) return;
    if (InDetail) { ShowGrid(); Ui.Sfx("ui_close"); } else Close();
    GetViewport().SetInputAsHandled();
  }

  void Select() { if (Find(_selId) is { } e) { Close(); Selected?.Invoke(e); } }
  void StartNow() { if (Find(_selId) is { } e) { Close(); Start?.Invoke(e); } }

  void DrawPlotLabels() {
    if (!_dGraph.Visible) return;
    var y = _dGraph.Position.Y + _dGraph.YAt(1); var dim = new Color(1, 1, 1, 0.75f);
    _dPlot.DrawString(GetThemeDefaultFont(), new Vector2(0, y - 6), "My FTP", HorizontalAlignment.Left, -1, 16, dim);
    _dPlot.DrawString(Ui.Heavy, new Vector2(0, y + 20), $"{_ftpW}w", HorizontalAlignment.Left, -1, 24, Colors.White);
    if (_dTopW > 0) _dPlot.DrawString(Ui.Heavy, new Vector2(_dGraph.Position.X + _dGraph.Size.X + 8, _dGraph.Position.Y + _dGraph.YAt(_dTopW / (double)_ftpW) + 8),
      $"{_dTopW}w", HorizontalAlignment.Left, -1, 24, Colors.White);
  }

  void Refresh() {
    foreach (var (c, b) in _catBtns) Ui.Mark(b, c == _cat);
    for (var i = 0; i < _durBtns.Count; i++) Ui.Mark(_durBtns[i], i == _dur);
    _importBtn.Visible = _cat == "Custom";
    foreach (var c in _grid.GetChildren()) { _grid.RemoveChild(c); c.QueueFree(); }
    _cards.Clear();
    var shown = App.I.Workouts.Where(e => InCategory(e, _cat) && InDuration(e.Workout, _dur)).ToList();
    _count.Text = $"{shown.Count} WORKOUT{(shown.Count == 1 ? "" : "S")}" + (_cat == "All" ? "" : " · " + _cat.ToUpperInvariant());
    foreach (var e in shown) _grid.AddChild(_cards[e.Id] = Card(e));
    _none.Visible = shown.Count == 0;
    _none.Text = _cat == "Custom" ? "No custom workouts yet. Import a .zwo file to add one." : "No workouts match this filter.";
    if (shown.All(e => e.Id != _selId)) _selId = shown.FirstOrDefault()?.Id;
    MarkCards();
  }

  StyleBoxFlat? _face, _faceOn, _faceHover;
  /// <summary>The current workout's card outlined in orange.</summary>
  void MarkCards() {
    if (_face is null) { _face = Ui.Flat(Ui.Panel, 16); _faceHover = Ui.Flat(Ui.Second, 16); _faceOn = Ui.Flat(Ui.Panel, 16); _faceOn.SetBorderWidthAll(3); _faceOn.BorderColor = Ui.Orange; }
    foreach (var (id, b) in _cards) {
      var on = id == _selId;
      b.AddThemeStyleboxOverride("normal", on ? _faceOn : _face); b.AddThemeStyleboxOverride("hover", _faceHover); b.AddThemeStyleboxOverride("pressed", _faceHover);
    }
  }

  /// <summary>A workout card: its category, the name, the block chart on a dark well, the duration and the effort.</summary>
  Button Card(WorkoutEntry e) {
    var b = new Button { CustomMinimumSize = new Vector2(CardW, CardH), SizeFlagsHorizontal = SizeFlags.ExpandFill, FocusMode = FocusModeEnum.None, MouseFilter = MouseFilterEnum.Pass, Name = "Card" }; // Pass: the grid still drag-scrolls; ExpandFill: the row fills the width
    b.Pressed += () => { _selId = e.Id; Ui.Sfx("ui_click"); ShowDetail(); };
    var m = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore }; m.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, px) in new[] { ("left", 14), ("right", 14), ("top", 10), ("bottom", 12) }) m.AddThemeConstantOverride("margin_" + side, px);
    var v = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; v.AddThemeConstantOverride("separation", 6); m.AddChild(v);
    var kind = Ui.Label(Kind(e.Workout), "Small", new Color(1, 1, 1, 0.65f)); kind.HorizontalAlignment = HorizontalAlignment.Right; v.AddChild(kind);
    var name = Ui.Label(e.Workout.Name, "Heavy", wrap: true); name.AddThemeFontSizeOverride("font_size", 21); name.MaxLinesVisible = 2;
    name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; name.CustomMinimumSize = new Vector2(10, 54); v.AddChild(name);
    var well = new PanelContainer { SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore }; well.AddThemeStyleboxOverride("panel", Ui.Flat(new Color(0, 0, 0, 0.3f), 10, 8, 8));
    var g = new WorkoutGraph(); g.SetWorkout(e.Workout, _ftpW); well.AddChild(g); v.AddChild(well);
    var foot = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; foot.AddThemeConstantOverride("separation", 6); v.AddChild(foot);
    foot.AddChild(Small(Glyph.Kind.Stopwatch, Minutes(e.Workout)));
    foot.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore });
    foot.AddChild(Small(Glyph.Kind.Flame, $"{WorkoutStats.Effort(e.Workout, _ftpW)}/5"));
    b.AddChild(m);
    return b;
  }

  static HBoxContainer Small(Glyph.Kind icon, string text) {
    var h = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; h.AddThemeConstantOverride("separation", 5);
    h.AddChild(new Glyph { Icon = icon, CustomMinimumSize = new Vector2(18, 18), SizeFlagsVertical = SizeFlags.ShrinkCenter });
    h.AddChild(Ui.Label(text, "Small"));
    return h;
  }

  void ShowGrid() { _detailPage.Visible = false; _gridPage.Visible = true; MarkCards(); }

  void ShowDetail() {
    var e = Find(_selId);
    if (e is null) { ShowGrid(); return; }
    _gridPage.Visible = false; _detailPage.Visible = true;
    foreach (var c in _detail.GetChildren()) { _detail.RemoveChild(c); c.QueueFree(); }
    foreach (var c in _dMeta.GetChildren()) { _dMeta.RemoveChild(c); c.QueueFree(); }
    _startBtn.Disabled = !App.I.CanRide;
    _startBtn.TooltipText = App.I.CanRide ? "" : "Pair a trainer (or turn on Simulated bike) first";
    _dPlot.QueueRedraw(); _dFtpLine.QueueRedraw();
    var w = e.Workout;
    _dName.Text = w.Name;
    _dMeta.AddChild(Ui.Stat(Glyph.Kind.Stopwatch, Minutes(w).Replace(" min", ""), "min", 30));
    _dMeta.AddChild(Ui.Stat(Glyph.Kind.Flame, $"{WorkoutStats.Effort(w, _ftpW)}/5", "effort", 30));
    if (WorkoutStats.Tss(w) is { } t) _dMeta.AddChild(Ui.Stat(Glyph.Kind.Gauge, $"{t}", "stress", 30));
    var kind = Ui.Label(Kind(w).ToUpperInvariant(), "Small", Ui.Navy); kind.SizeFlagsVertical = SizeFlags.ShrinkCenter;
    kind.AddThemeStyleboxOverride("normal", Ui.Flat(Ui.Blue.Lightened(0.35f), 10, 10, 2)); _dMeta.AddChild(kind);
    _dDesc.Text = w.Description; _dDesc.TooltipText = w.Description;
    _dGraph.SetWorkout(w, _ftpW);
    double Watts(double v, TargetUnit u) => u == TargetUnit.Watts ? v : v * _ftpW;
    _dTopW = (int)Math.Round(w.Segments.Where(s => s.Kind == SegmentKind.Erg).Select(s => Math.Max(Watts(s.StartTarget, s.Unit), Watts(s.EndTarget, s.Unit))).DefaultIfEmpty(0).Max());
    _dZones.Set(WorkoutStats.ZoneSeconds(w, _ftpW));
    foreach (var s in w.Segments) {
      var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 10);
      var f = (s.StartTarget + s.EndTarget) / 2 / (s.Unit == TargetUnit.Watts ? _ftpW : 1);
      row.AddChild(new ColorRect { Color = s.Kind == SegmentKind.Free ? Ui.Idle : Ui.ZoneColor(PowerZones.Of(f)), CustomMinimumSize = new Vector2(6, 20), SizeFlagsVertical = SizeFlags.ShrinkCenter });
      row.AddChild(Ui.Label($"{Clock(s.DurationS)} · {Target(s)}" + (s.CadenceRpm is { } c ? $" · {c} rpm" : ""), "Num"));
      _detail.AddChild(row);
    }
    _detailScroll.ScrollVertical = 0;
  }

  string Target(WorkoutSegment s) {
    if (s.Kind == SegmentKind.Free) return "Free ride";
    int W(double v) => (int)Math.Round(s.Unit == TargetUnit.Watts ? v : v * _ftpW, MidpointRounding.AwayFromZero);
    int a = W(s.StartTarget), b = W(s.EndTarget);
    return a == b ? $"{a} W" : $"{a}–{b} W";
  }

  /// <summary>Validates with ZwoParser first, then copies into App.WorkoutsDir (stem-2, -3… on a name clash),
  /// reloads the library and selects the workout under Custom. Nothing is copied when it doesn't parse.</summary>
  public void Import(string path) {
    var file = System.IO.Path.GetFileName(path);
    try {
      ZwoParser.Parse(System.IO.File.ReadAllText(path), out var skipped);
      var dir = App.I.WorkoutsDir; System.IO.Directory.CreateDirectory(dir);
      var stem = System.IO.Path.GetFileNameWithoutExtension(path);
      var dest = System.IO.Path.Combine(dir, stem + ".zwo");
      if (!string.Equals(System.IO.Path.GetFullPath(path), System.IO.Path.GetFullPath(dest), StringComparison.OrdinalIgnoreCase)) { // already in the folder: just reload
        for (var n = 2; System.IO.File.Exists(dest); n++) dest = System.IO.Path.Combine(dir, $"{stem}-{n}.zwo");
        System.IO.File.Copy(path, dest);
      }
      App.I.LoadWorkouts();
      _cat = "Custom"; _dur = 0; _selId = "custom/" + System.IO.Path.GetFileNameWithoutExtension(dest);
      Refresh(); ShowGrid(); ScrollToSelected();
      Message?.Invoke($"Imported {file}" + (skipped > 0 ? $" ({skipped} unsupported parts skipped)" : ""), false);
    } catch (Exception e) { // UI signal handler: never crash (bad paths throw Argument/NotSupported/Security too)
      Message?.Invoke($"Couldn't import {file}: {e.Message}", true);
    }
  }
}
