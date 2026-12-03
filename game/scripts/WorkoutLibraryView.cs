using Godot;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Full-screen workout library (the reference app's pick-then-ride pattern): categories on the left, a duration filter on top,
/// workout cards in the centre and the selected workout's detail on the right. Imports .zwo files into App.WorkoutsDir.</summary>
public partial class WorkoutLibraryView : Control {
  static readonly string[] Categories = ["All", "Tests", "Recovery", "Endurance", "Tempo", "Sweet Spot", "Threshold", "VO2 Max", "Anaerobic", "Sprint", "Mixed", "Custom"];
  static readonly string[] Durations = ["All", "< 30 min", "30–60 min", "60–90 min", "90 min +"];

  /// <summary>[Select workout] was pressed; the overlay has closed.</summary>
  public event Action<WorkoutEntry>? Selected;
  /// <summary>Text for the start screen's toasts (text, error).</summary>
  public event Action<string, bool>? Message;

  string _cat = "All"; int _dur; string? _selId; int _ftpW = 200;
  readonly Dictionary<string, Button> _catBtns = new(), _cards = new();
  readonly List<Button> _durBtns = new();
  VBoxContainer _list = null!, _detail = null!;
  ScrollContainer _listScroll = null!, _detailScroll = null!;
  Label _count = null!, _dName = null!, _dMeta = null!, _dFtp = null!;
  Button _importBtn = null!, _selectBtn = null!;
  WorkoutGraph _dGraph = null!;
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

    var det = new VBoxContainer(); det.AddThemeConstantOverride("separation", 8);
    _dName = Ui.Label("", "Num", wrap: true); det.AddChild(_dName);
    _dMeta = Ui.Label("", "Unit"); det.AddChild(_dMeta);
    _dGraph = new WorkoutGraph { CustomMinimumSize = new Vector2(0, 130) }; det.AddChild(_dGraph);
    _detail = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _detail.AddThemeConstantOverride("separation", 4);
    _detailScroll = Scroll(_detail); _detailScroll.SizeFlagsVertical = SizeFlags.ExpandFill; det.AddChild(_detailScroll);
    var foot = new HBoxContainer(); foot.AddThemeConstantOverride("separation", 12); det.AddChild(foot);
    var ftp = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsVertical = SizeFlags.ShrinkCenter }; foot.AddChild(ftp);
    _dFtp = Ui.Label("", "Num"); ftp.AddChild(_dFtp);
    ftp.AddChild(Ui.Label("Change FTP in Profile", "Unit"));
    _selectBtn = Ui.Button("Select workout", Select, primary: true, minW: 220, minH: 56); foot.AddChild(_selectBtn);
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
    v.AddChild(Ui.Label(Minutes(e.Workout) + (WorkoutStats.Tss(e.Workout) is { } t ? $" · Stress {t}" : ""), "Unit"));
    var g = new WorkoutGraph { CustomMinimumSize = new Vector2(130, 0) }; g.SetWorkout(e.Workout, _ftpW); h.AddChild(g);
    b.AddChild(m);
    return b;
  }

  void ShowDetail() {
    foreach (var (id, b) in _cards) Ui.Mark(b, id == _selId);
    foreach (var c in _detail.GetChildren()) { _detail.RemoveChild(c); c.QueueFree(); }
    _dFtp.Text = $"FTP {_ftpW} W";
    var e = Find(_selId);
    _selectBtn.Disabled = e is null; _dGraph.Visible = e is not null;
    if (e is null) { _dName.Text = _dMeta.Text = ""; return; }
    var w = e.Workout;
    _dName.Text = w.Name;
    _dMeta.Text = string.Join(" · ", new[] { Minutes(w), WorkoutStats.Tss(w) is { } t ? $"Stress {t}" : null, w.IsRampTest ? "Test" : w.Category ?? "Custom" }.OfType<string>());
    _dGraph.SetWorkout(w, _ftpW);
    if (w.Description.Length > 0) _detail.AddChild(Ui.Label(w.Description, wrap: true));

    _detail.AddChild(Gap()); _detail.AddChild(Ui.Label("TIME IN ZONE", "Cap"));
    var zs = WorkoutStats.ZoneSeconds(w, _ftpW); var total = zs.Sum();
    for (var z = 1; z <= 6; z++) {
      var pct = total > 0 ? zs[z - 1] / total : 0;
      var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 10);
      var zn = Ui.Label($"Z{z} {PowerZones.Name(z)}", "Small"); zn.CustomMinimumSize = new Vector2(130, 0); row.AddChild(zn);
      row.AddChild(new ColorRect { Color = Ui.ZoneColor(z), CustomMinimumSize = new Vector2(Math.Max(3, (float)pct * 240), 14), SizeFlagsVertical = SizeFlags.ShrinkCenter });
      row.AddChild(Ui.Label($"{pct * 100:0}%", "Small"));
      _detail.AddChild(row);
    }

    _detail.AddChild(Gap()); _detail.AddChild(Ui.Label("INTERVALS", "Cap"));
    foreach (var s in w.Segments) {
      var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 10);
      var f = (s.StartTarget + s.EndTarget) / 2 / (s.Unit == TargetUnit.Watts ? _ftpW : 1);
      row.AddChild(new ColorRect { Color = s.Kind == SegmentKind.Free ? Ui.Idle : Ui.ZoneColor(PowerZones.Of(f)), CustomMinimumSize = new Vector2(6, 18), SizeFlagsVertical = SizeFlags.ShrinkCenter });
      row.AddChild(Ui.Label($"{Clock(s.DurationS)} · {Target(s)}" + (s.CadenceRpm is { } c ? $" · {c} rpm" : ""), "Small"));
      _detail.AddChild(row);
    }
    _detailScroll.ScrollVertical = 0;
  }

  static Control Gap() => new() { CustomMinimumSize = new Vector2(0, 6) };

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
