using Godot;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Full-screen workout library (pick-then-ride pattern): categories on the left, a duration filter on top,
/// workout cards in the centre and the selected workout's detail on the right: its name, a meta row (duration, effort 1–5, stress,
/// category), the description, a big [Start ride] (pick it and ride now) beside [Select] (pick it for the start screen), the block graph
/// with a dashed line at your FTP (labelled, the top target at the right), the time in each zone as six discs and the intervals.
/// Imports .zwo files into App.WorkoutsDir.</summary>
public partial class WorkoutLibraryView : Control {
  static readonly string[] Categories = ["All", "Tests", "Recovery", "Endurance", "Tempo", "Sweet Spot", "Threshold", "VO2 Max", "Anaerobic", "Sprint", "Mixed", "Custom"];
  static readonly string[] Durations = ["All", "< 30 min", "30–60 min", "60–90 min", "90 min +"];

  /// <summary>[Select workout] was pressed; the overlay has closed.</summary>
  public event Action<WorkoutEntry>? Selected;
  /// <summary>[Start ride] was pressed: ride this workout now. The overlay has closed.</summary>
  public event Action<WorkoutEntry>? Start;
  /// <summary>Text for the start screen's toasts (text, error).</summary>
  public event Action<string, bool>? Message;

  string _cat = "All"; int _dur; string? _selId; int _ftpW = 200;
  readonly Dictionary<string, Button> _catBtns = new(), _cards = new();
  readonly List<Button> _durBtns = new();
  VBoxContainer _list = null!, _detail = null!;
  ScrollContainer _listScroll = null!, _detailScroll = null!;
  Label _count = null!, _dName = null!, _dMeta = null!, _dDesc = null!;
  Button _importBtn = null!, _selectBtn = null!, _startBtn = null!;
  WorkoutGraph _dGraph = null!; Control _dPlot = null!, _dFtpLine = null!; ZoneStrip _dZones = null!; int _dTopW;
  FileDialog _dialog = null!;

  public static string Minutes(Workout w) => (w.IsRampTest ? "Up to " : "") + $"{(int)Math.Round(w.DurationS / 60)} min";
  static string Clock(double s) { var n = (int)Math.Round(s); return $"{n / 60}:{n % 60:00}"; }
  static ScrollContainer Scroll(Control c) { var s = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled }; s.AddChild(c); return s; }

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

  public override void _Ready() {
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect); // in the tree already: plain SetAnchorsPreset would keep the zero size
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 16), ("bottom", 16) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 12); margin.AddChild(page);

    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(Ui.Label("Workouts", "Mid", Ui.Navy));
    top.AddChild(new Control { CustomMinimumSize = new Vector2(16, 0) });
    for (var i = 0; i < Durations.Length; i++) { var d = i; var b = Ui.Button(Durations[i], () => { _dur = d; Refresh(); }, minW: 80); _durBtns.Add(b); top.AddChild(b); }
    top.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    top.AddChild(Ui.Button("Close", Close, minW: 140));

    var body = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; body.AddThemeConstantOverride("separation", 12); page.AddChild(body);

    var cats = new VBoxContainer { CustomMinimumSize = new Vector2(180, 0), SizeFlagsHorizontal = SizeFlags.ExpandFill }; cats.AddThemeConstantOverride("separation", 2);
    foreach (var c in Categories) { var b = Ui.Button(c, () => { _cat = c; Refresh(); }, minH: 44); b.Alignment = HorizontalAlignment.Left; _catBtns[c] = b; cats.AddChild(b); }
    body.AddChild(Ui.Card(Scroll(cats)));

    var mid = new VBoxContainer(); mid.AddThemeConstantOverride("separation", 8);
    var head = new HBoxContainer { CustomMinimumSize = new Vector2(0, Ui.MinTap) }; mid.AddChild(head);
    _count = Ui.Label("", "Cap"); _count.SizeFlagsHorizontal = SizeFlags.ExpandFill; _count.SizeFlagsVertical = SizeFlags.ShrinkCenter; head.AddChild(_count);
    _importBtn = Ui.Button("Import .zwo…", () => _dialog.PopupCentered(new Vector2I(900, 600)), minW: 180); head.AddChild(_importBtn);
    _list = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _list.AddThemeConstantOverride("separation", 8);
    _listScroll = Scroll(_list); _listScroll.SizeFlagsVertical = SizeFlags.ExpandFill; mid.AddChild(_listScroll);
    var midCard = Ui.Card(mid); midCard.SizeFlagsHorizontal = SizeFlags.ExpandFill; midCard.SizeFlagsStretchRatio = 0.8f; body.AddChild(midCard);

    var det = new VBoxContainer(); det.AddThemeConstantOverride("separation", 10);
    _dName = Ui.Label("", "Mid", wrap: true); _dName.AddThemeFontSizeOverride("font_size", 28); _dName.MaxLinesVisible = 2; _dName.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; det.AddChild(_dName);
    _dMeta = Ui.Label("", "Num", new Color(1, 1, 1, 0.85f)); det.AddChild(_dMeta);
    _dDesc = Ui.Label("", wrap: true); _dDesc.MaxLinesVisible = 2; _dDesc.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; det.AddChild(_dDesc);
    var act = new HBoxContainer(); act.AddThemeConstantOverride("separation", 12); det.AddChild(act);
    _startBtn = Ui.Hero("Start ride", StartNow, minW: 240, minH: 60); act.AddChild(_startBtn);
    _selectBtn = Ui.Button("Select", Select, minW: 150, minH: 60); _selectBtn.TooltipText = "Pick it for the start screen's Ride button"; act.AddChild(_selectBtn);
    // the graph between its labels: your FTP at the left, level with the dashed FTP line drawn over the blocks; the top target at the right
    _dPlot = new Control { CustomMinimumSize = new Vector2(0, 150) }; det.AddChild(_dPlot);
    _dGraph = new WorkoutGraph(); _dFtpLine = new Control { MouseFilter = MouseFilterEnum.Ignore };
    foreach (var c in new[] { _dGraph, _dFtpLine }) { c.SetAnchorsPreset(LayoutPreset.FullRect); c.OffsetLeft = 78; c.OffsetRight = -66; c.OffsetTop = 12; _dPlot.AddChild(c); }
    _dFtpLine.Draw += () => _dFtpLine.DrawDashedLine(new Vector2(0, _dGraph.YAt(1)), new Vector2(_dFtpLine.Size.X, _dGraph.YAt(1)), new Color(1, 1, 1, 0.85f), 2, 8);
    _dPlot.Draw += DrawPlotLabels;
    _dZones = new ZoneStrip(); det.AddChild(_dZones);
    _detail = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _detail.AddThemeConstantOverride("separation", 4);
    _detailScroll = Scroll(_detail); _detailScroll.SizeFlagsVertical = SizeFlags.ExpandFill; det.AddChild(_detailScroll);
    var detCard = Ui.Card(det); detCard.SizeFlagsHorizontal = SizeFlags.ExpandFill; body.AddChild(detCard);

    _dialog = new FileDialog {
      FileMode = FileDialog.FileModeEnum.OpenFile, Access = FileDialog.AccessEnum.Filesystem, UseNativeDialog = true,
      Filters = ["*.zwo ; Workout file"], Title = "Import a .zwo workout",
    };
    _dialog.FileSelected += Import;
    AddChild(_dialog);
  }

  /// <summary>Shows the library at the rider's current FTP, with <paramref name="selectId"/> selected (filters reset if it is hidden).</summary>
  public void Open(string? selectId = null) {
    _ftpW = App.I.Settings.Profile.FtpW;
    if (selectId is not null) {
      _selId = selectId;
      if (Find(selectId) is { } e && !(InCategory(e, _cat) && InDuration(e.Workout, _dur))) { _cat = "All"; _dur = 0; }
    }
    Visible = true; Refresh(); ScrollToSelected();
  }

  async void ScrollToSelected() {
    await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); // after the list has been laid out
    if (_selId is not null && _cards.GetValueOrDefault(_selId) is { } c && IsInstanceValid(c)) _listScroll.EnsureControlVisible(c);
  }

  public void Close() => Visible = false;

  public override void _UnhandledInput(InputEvent e) {
    if (Visible && e is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) { Close(); GetViewport().SetInputAsHandled(); }
  }

  void Select() { if (Find(_selId) is { } e) { Close(); Selected?.Invoke(e); } }
  void StartNow() { if (Find(_selId) is { } e) { Close(); Start?.Invoke(e); } }

  void DrawPlotLabels() {
    if (!_dGraph.Visible) return;
    var f = GetThemeDefaultFont(); var y = _dGraph.Position.Y + _dGraph.YAt(1); var dim = new Color(1, 1, 1, 0.7f);
    _dPlot.DrawString(f, new Vector2(0, y - 4), "My FTP", HorizontalAlignment.Left, -1, 13, dim);
    _dPlot.DrawString(f, new Vector2(0, y + 18), $"{_ftpW} W", HorizontalAlignment.Left, -1, 18, Colors.White);
    if (_dTopW > 0) _dPlot.DrawString(f, new Vector2(_dGraph.Position.X + _dGraph.Size.X + 8, _dGraph.Position.Y + _dGraph.YAt(_dTopW / (double)_ftpW) + 6),
      $"{_dTopW} W", HorizontalAlignment.Left, -1, 18, Colors.White);
  }

  void Refresh() {
    foreach (var (c, b) in _catBtns) Ui.Mark(b, c == _cat);
    for (var i = 0; i < _durBtns.Count; i++) Ui.Mark(_durBtns[i], i == _dur);
    _importBtn.Visible = _cat == "Custom";
    foreach (var c in _list.GetChildren()) { _list.RemoveChild(c); c.QueueFree(); }
    _cards.Clear();
    var shown = App.I.Workouts.Where(e => InCategory(e, _cat) && InDuration(e.Workout, _dur)).ToList();
    _count.Text = $"{shown.Count} WORKOUT{(shown.Count == 1 ? "" : "S")}";
    foreach (var e in shown) _list.AddChild(_cards[e.Id] = Card(e));
    if (shown.Count == 0) _list.AddChild(Ui.Label(_cat == "Custom" ? "No custom workouts yet. Import a .zwo file to add one." : "No workouts match this filter.", "Unit", wrap: true));
    if (shown.All(e => e.Id != _selId)) _selId = shown.FirstOrDefault()?.Id;
    ShowDetail();
  }

  Button Card(WorkoutEntry e) {
    var b = new Button { CustomMinimumSize = new Vector2(0, 76), FocusMode = FocusModeEnum.None, MouseFilter = MouseFilterEnum.Pass }; // Pass: the list still drag-scrolls
    b.Pressed += () => { _selId = e.Id; ShowDetail(); };
    var m = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore }; m.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, px) in new[] { ("left", 14), ("right", 12), ("top", 8), ("bottom", 8) }) m.AddThemeConstantOverride("margin_" + side, px);
    var h = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; h.AddThemeConstantOverride("separation", 12); m.AddChild(h);
    var v = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore }; h.AddChild(v);
    var name = Ui.Label(e.Workout.Name); name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; v.AddChild(name);
    v.AddChild(Ui.Label(Minutes(e.Workout) + $" · {WorkoutStats.Effort(e.Workout, _ftpW)}/5 effort" + (WorkoutStats.Tss(e.Workout) is { } t ? $" · Stress {t}" : ""), "Unit"));
    var g = new WorkoutGraph { CustomMinimumSize = new Vector2(130, 0) }; g.SetWorkout(e.Workout, _ftpW); h.AddChild(g);
    b.AddChild(m);
    return b;
  }

  void ShowDetail() {
    foreach (var (id, b) in _cards) Ui.Mark(b, id == _selId);
    foreach (var c in _detail.GetChildren()) { _detail.RemoveChild(c); c.QueueFree(); }
    var e = Find(_selId);
    _selectBtn.Disabled = e is null; _startBtn.Disabled = e is null || !App.I.CanRide; _dGraph.Visible = _dZones.Visible = e is not null;
    _startBtn.TooltipText = App.I.CanRide ? "" : "Pair a trainer (or turn on Simulated bike) first";
    _dPlot.QueueRedraw(); _dFtpLine.QueueRedraw();
    if (e is null) { _dName.Text = _dMeta.Text = _dDesc.Text = ""; return; }
    var w = e.Workout;
    _dName.Text = w.Name;
    _dMeta.Text = string.Join("  ·  ", new[] { Minutes(w), $"{WorkoutStats.Effort(w, _ftpW)}/5 effort", WorkoutStats.Tss(w) is { } t ? $"Stress {t}" : null,
      w.IsRampTest ? "Test" : w.Category ?? "Custom" }.OfType<string>());
    _dDesc.Text = w.Description; _dDesc.TooltipText = w.Description;
    _dGraph.SetWorkout(w, _ftpW);
    double Watts(double v, TargetUnit u) => u == TargetUnit.Watts ? v : v * _ftpW;
    _dTopW = (int)Math.Round(w.Segments.Where(s => s.Kind == SegmentKind.Erg).Select(s => Math.Max(Watts(s.StartTarget, s.Unit), Watts(s.EndTarget, s.Unit))).DefaultIfEmpty(0).Max());
    _dZones.Set(WorkoutStats.ZoneSeconds(w, _ftpW));

    _detail.AddChild(Ui.Label("INTERVALS", "Cap"));
    foreach (var s in w.Segments) {
      var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 10);
      var f = (s.StartTarget + s.EndTarget) / 2 / (s.Unit == TargetUnit.Watts ? _ftpW : 1);
      row.AddChild(new ColorRect { Color = s.Kind == SegmentKind.Free ? Ui.Idle : Ui.ZoneColor(PowerZones.Of(f)), CustomMinimumSize = new Vector2(6, 18), SizeFlagsVertical = SizeFlags.ShrinkCenter });
      row.AddChild(Ui.Label($"{Clock(s.DurationS)} · {Target(s)}" + (s.CadenceRpm is { } c ? $" · {c} rpm" : ""), "Small"));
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
      Refresh(); ScrollToSelected();
      Message?.Invoke($"Imported {file}" + (skipped > 0 ? $" ({skipped} unsupported parts skipped)" : ""), false);
    } catch (Exception e) { // UI signal handler: never crash (bad paths throw Argument/NotSupported/Security too)
      Message?.Invoke($"Couldn't import {file}: {e.Message}", true);
    }
  }
}
