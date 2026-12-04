using System.Globalization;
using Godot;
using OpenBike.Core.Ghosts;

namespace OpenBike;

/// <summary>Full-screen race picker (same pattern as WorkoutLibraryView): a lap count on the left, then the opponent: a field of computer
/// riders (Race the bots: 5, 7 or 9 from a mass start), or a ghost from your own past efforts over that many laps (PB by default, most
/// recent, or any effort, fastest first), ridden alone. The ghost index is built when it opens (ruling R3), off the main thread.</summary>
public partial class RacePicker : Control {
  public const int MaxLaps = 10;

  /// <summary>[Select] was pressed; the overlay has closed.</summary>
  public event Action<RaceSetup>? Selected;
  /// <summary>Text for the start screen's toasts (text, error).</summary>
  public event Action<string, bool>? Message;

  GhostIndex? _ix; int _laps = 1, _gen; RaceSetup? _sel;
  readonly List<(Button B, RaceSetup R)> _rows = new();
  readonly List<(Button B, int Field)> _fields = new(); // Race the bots
  public const string BotsLabel = "BOTS";
  Label _lapsVal = null!, _dist = null!;
  Button _minus = null!, _plus = null!, _selectBtn = null!;
  VBoxContainer _list = null!; ScrollContainer _scroll = null!;

  static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
  /// <summary>Lap/race time with tenths: "6:12.4", "1:02:03.5".</summary>
  public static string LapTime(double s) {
    var d = (long)Math.Round(s * 10); long h = d / 36000, m = d / 600 % 60, sec = d / 10 % 60, f = d % 10;
    return h > 0 ? $"{h}:{m:00}:{sec:00}.{f}" : $"{m}:{sec:00}.{f}";
  }
  /// <summary>Short local date, "4 Dec" (with the year when it isn't this year).</summary>
  public static string Day(DateTime utc) { var l = utc.ToLocalTime(); return l.ToString(l.Year == DateTime.Now.Year ? "d MMM" : "d MMM yyyy", Inv); }
  public static string Laps(int n) => $"{n} lap{(n == 1 ? "" : "s")}";
  /// <summary>"Race the bots · 7 riders · 2 laps".</summary>
  public static string BotsText(RaceSetup r) => $"Race the bots · {r.Bots} riders · {Laps(r.Laps)}";

  /// <summary>The race for <paramref name="laps"/> against this index: the bots when <paramref name="bots"/> is a field size, the most
  /// recent when <paramref name="label"/> is "PREV", the picked effort while it is still in the index, else the PB (no opponent when there
  /// is none yet).</summary>
  public static RaceSetup Resolve(GhostIndex ix, int laps, string label, LapEffort? pick, int bots = 0) {
    if (bots > 0) return new(laps, null, BotsLabel, bots);
    if (label == "PREV" && ix.MostRecent(laps) is { } m) return new(laps, m, "PREV");
    if (label is not ("PB" or "PREV") && pick is not null && ix.Efforts(laps).Contains(pick)) return new(laps, pick, label);
    return new(laps, ix.Best(laps), "PB");
  }

  /// <summary>The race to ride now, against the index built at ride start: PB and PREV follow it; a picked dated effort whose ride
  /// has gone is raced as a time trial (no opponent). <paramref name="lost"/>: there was an opponent and there is none now.</summary>
  public static RaceSetup AtStart(GhostIndex ix, RaceSetup r, out bool lost) {
    var f = Resolve(ix, r.Laps, r.Label, r.Opponent, r.Bots);
    if (r.Label is not ("PB" or "PREV") && f.Label != r.Label) f = r with { Opponent = null }; // the picked ride has gone: race the clock, not a PB the button didn't name
    lost = r.Opponent is not null && f.Opponent is null;
    return f;
  }

  public override void _Ready() {
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 16), ("bottom", 16) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 12); margin.AddChild(page);

    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(Ui.Label("Race", "Mid", Ui.Navy));
    top.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    top.AddChild(Ui.Button("Close", Close, minW: 140));

    var body = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; body.AddThemeConstantOverride("separation", 12); page.AddChild(body);

    var laps = new VBoxContainer { CustomMinimumSize = new Vector2(340, 0) }; laps.AddThemeConstantOverride("separation", 14);
    laps.AddChild(Ui.Label("LAPS", "Cap"));
    var step = new HBoxContainer(); step.AddThemeConstantOverride("separation", 12); laps.AddChild(step);
    _minus = Ui.Button("−", () => SetLaps(_laps - 1), minW: 72, minH: 72); _minus.SizeFlagsVertical = SizeFlags.ShrinkCenter; step.AddChild(_minus);
    _lapsVal = Ui.Label("", "Big"); _lapsVal.HorizontalAlignment = HorizontalAlignment.Center; _lapsVal.SizeFlagsHorizontal = SizeFlags.ExpandFill; step.AddChild(_lapsVal);
    _plus = Ui.Button("+", () => SetLaps(_laps + 1), minW: 72, minH: 72); _plus.SizeFlagsVertical = SizeFlags.ShrinkCenter; step.AddChild(_plus);
    foreach (var b in new[] { _minus, _plus }) b.AddThemeFontSizeOverride("font_size", 34);
    _dist = Ui.Label("", "Num"); _dist.HorizontalAlignment = HorizontalAlignment.Center; laps.AddChild(_dist);
    laps.AddChild(Ui.Label("Race the bots: a field of computer riders from a mass start, drafting allowed. Or race a ghost of one of your own rides"
      + " over the same laps, ridden alone (no computer riders). The clocks start when you start pedalling.", "Unit", wrap: true));
    body.AddChild(Ui.Card(laps));

    var opp = new VBoxContainer(); opp.AddThemeConstantOverride("separation", 8);
    opp.AddChild(Ui.Label("RACE THE BOTS", "Cap"));
    var field = new HBoxContainer(); field.AddThemeConstantOverride("separation", 8); opp.AddChild(field);
    foreach (var n in OpenBike.Core.Riders.BotRace.FieldSizes) {
      var b = Ui.Button($"{n} riders", () => { _sel = new(_laps, null, BotsLabel, n); Mark(); }, minW: 150, minH: 52);
      _fields.Add((b, n)); field.AddChild(b);
    }
    opp.AddChild(Ui.Label("OR A GHOST · RIDDEN ALONE, NO COMPUTER RIDERS", "Cap"));
    _list = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _list.AddThemeConstantOverride("separation", 8);
    _scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, SizeFlagsVertical = SizeFlags.ExpandFill }; _scroll.AddChild(_list); opp.AddChild(_scroll);
    var foot = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.End }; opp.AddChild(foot);
    _selectBtn = Ui.Button("Select", Select, primary: true, minW: 220, minH: 56); foot.AddChild(_selectBtn);
    var oppCard = Ui.Card(opp); oppCard.SizeFlagsHorizontal = SizeFlags.ExpandFill; body.AddChild(oppCard);
  }

  /// <summary>Shows the picker on <paramref name="current"/>'s lap count and opponent (the PB when null), loading the efforts.</summary>
  public async void Open(RaceSetup? current) {
    _laps = Math.Clamp(current?.Laps ?? _laps, 1, MaxLaps); _sel = current; _ix = null;
    Visible = true; Refresh();
    var gen = ++_gen;
    try {
      var ix = await App.I.GhostIndexAsync();
      if (gen != _gen) return; // reopened meanwhile
      _ix = ix; Refresh(); ScrollToSelected();
      if (App.GhostErrorText(ix.Errors) is { } m) Message?.Invoke(m, true);
    } catch (Exception e) { // UI handler: never crash
      GD.PushError($"Ghost index failed: {e}");
      if (gen == _gen) { Close(); Message?.Invoke("Couldn't load your past rides: " + e.Message, true); }
    }
  }

  async void ScrollToSelected() {
    await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); // after the list has been laid out
    if (_rows.FirstOrDefault(r => r.R == _sel).B is { } b && IsInstanceValid(b)) _scroll.EnsureControlVisible(b);
  }

  public void Close() { Visible = false; _gen++; } // a load still running is dropped

  public override void _UnhandledInput(InputEvent e) {
    if (Visible && e is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) { Close(); GetViewport().SetInputAsHandled(); }
  }

  void SetLaps(int n) { _laps = Math.Clamp(n, 1, MaxLaps); Refresh(); }

  void Select() { if (_ix is not null && _sel is { } s) { Close(); Selected?.Invoke(s); } }

  /// <summary>Dev harness: taps opponent row <paramref name="i"/> (0 = Personal best).</summary>
  internal void PickRow(int i) { if (i >= 0 && i < _rows.Count) _rows[i].B.EmitSignal(BaseButton.SignalName.Pressed); }

  void Refresh() {
    _lapsVal.Text = _laps.ToString(Inv); _minus.Disabled = _laps <= 1; _plus.Disabled = _laps >= MaxLaps;
    foreach (var c in _list.GetChildren()) { _list.RemoveChild(c); c.QueueFree(); }
    _rows.Clear();
    _selectBtn.Disabled = _ix is null;
    if (_ix is not { } ix) { _dist.Text = ""; _list.AddChild(Ui.Label("Loading…", "Unit")); return; }
    _dist.Text = $"{_laps * App.I.Route().LengthM / 1000:0.0} km";
    var all = ix.Efforts(_laps);
    if (all.Count == 0) _list.AddChild(Ui.Label($"No ghost for {Laps(_laps)} yet — ride {Laps(_laps)} to set your first PB", wrap: true));
    else {
      var recent = ix.MostRecent(_laps)!;
      Row($"Personal best · {LapTime(all[0].TimeS)} · {Day(all[0].StartUtc)}", new(_laps, all[0], "PB"));
      Row($"Most recent · {LapTime(recent.TimeS)} · {Day(recent.StartUtc)}", new(_laps, recent, "PREV"));
      _list.AddChild(Ui.Label("ALL EFFORTS · FASTEST FIRST", "Cap"));
      for (int i = 0, rank = 1; i < all.Count; i++) {
        var e = all[i];
        if (i > 0 && e.TimeS > all[i - 1].TimeS) rank = i + 1; // ties share a rank, as GhostIndex.Rank counts strictly faster
        Row($"{Day(e.StartUtc)} {e.StartUtc.ToLocalTime().ToString("HH:mm", Inv)} · {LapTime(e.TimeS)} · #{rank}", new(_laps, e, Day(e.StartUtc)));
      }
    }
    _sel = Resolve(ix, _laps, _sel?.Label ?? "PB", _sel?.Opponent, _sel?.Bots ?? 0);
    Mark();
  }

  void Row(string text, RaceSetup r) {
    var b = Ui.Button(text, () => { _sel = r; Mark(); }, minH: 52);
    b.Alignment = HorizontalAlignment.Left; b.MouseFilter = MouseFilterEnum.Pass; // Pass: the list still drag-scrolls
    _rows.Add((b, r)); _list.AddChild(b);
  }

  void Mark() {
    foreach (var (b, r) in _rows) Ui.Mark(b, r == _sel);
    foreach (var (b, n) in _fields) Ui.Mark(b, _sel?.Bots == n);
  }

  /// <summary>Dev harness: taps Race the bots with a field of <paramref name="n"/>.</summary>
  internal void PickField(int n) { foreach (var (b, f) in _fields) if (f == n) b.EmitSignal(BaseButton.SignalName.Pressed); }
}
