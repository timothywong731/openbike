using Godot;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;

namespace OpenBike;

/// <summary>Over the ride when a ghost race finishes: your time against the ghost's, who won, "New personal best!" and the lap table
/// with rank badges. [Keep riding] closes it (the ride carries on in free ride underneath); [End ride] ends and saves the ride.
/// The race also shows in the ride summary, so nothing is lost when it closes. Racing the bots it shows your place and the standings
/// instead of a ghost, kept up to date as the field crosses the line behind you.</summary>
public partial class RaceResultDialog : CanvasLayer {
  public event Action? EndRide;
  readonly RaceResult _r; readonly string _label; readonly IReadOnlyList<RideScene.LapRow> _laps;
  readonly Func<IReadOnlyList<RaceEntry>?>? _standings; Control? _table; int _finished = -1;

  /// <param name="standings">Racing the bots: the live standings (null when the ride has ended); null for a ghost race.</param>
  public RaceResultDialog(RaceResult r, string ghostLabel, IReadOnlyList<RideScene.LapRow> laps, Func<IReadOnlyList<RaceEntry>?>? standings = null) {
    _r = r; _label = ghostLabel; _laps = laps; _standings = standings;
  }

  public override void _Ready() {
    Layer = 25; // as RampResultDialog: above the HUD, the toasts and the ride menu
    var root = new Control { Theme = Ui.Theme, MouseFilter = Control.MouseFilterEnum.Stop };
    root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    root.AddChild(new ColorRect { Color = new Color(0.02f, 0.05f, 0.1f, 0.55f), AnchorRight = 1, AnchorBottom = 1, MouseFilter = Control.MouseFilterEnum.Ignore });
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(600, 0) };
    col.AddThemeConstantOverride("separation", 14);
    col.AddChild(Ui.Label("Race complete", "Mid"));
    var times = new HBoxContainer(); times.AddThemeConstantOverride("separation", 48);
    void Stat(string cap, string val) { var v = new VBoxContainer(); v.AddChild(Ui.Label(cap, "Cap")); v.AddChild(Ui.Label(val, "Big")); times.AddChild(v); }
    Stat("YOUR TIME", RacePicker.LapTime(_r.TimeS));
    if (_r.GhostTimeS is { } g) Stat("GHOST · " + _label.ToUpperInvariant(), RacePicker.LapTime(g));
    var st = _standings?.Invoke();
    if (st is not null) Stat("PLACE", $"{RiderList.Ordinal(RiderList.Place(st))} of {st.Count}"); // final: the field behind can't pass a finished rider
    col.AddChild(times);
    var head = new HBoxContainer(); head.AddThemeConstantOverride("separation", 16);
    if (st is null) head.AddChild(Ui.Label(Hud.FinishText(_r), "Num", Hud.Won(_r) ? Ui.Ok : null));
    if (_r.NewPb) head.AddChild(Ui.Label("New personal best!", "Num", Ui.Ok));
    if (head.GetChildCount() > 0) col.AddChild(head);
    if (st is not null) { col.AddChild(_table = RideSummary.Standings(st)); _finished = Finished(st); }
    if (_laps.Count > (st is null ? 0 : 1)) col.AddChild(RideSummary.Laps(_laps, race: true, st is null ? 6 : 3)); // the bots over one lap: the standings say it
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
    row.AddChild(Ui.Button("Keep riding", QueueFree, primary: true, minW: 200, minH: 56)); // as the ride menu's Resume
    row.AddChild(Ui.Button("End ride", () => { EndRide?.Invoke(); QueueFree(); }, minW: 200, minH: 56));
    col.AddChild(row);
    var card = Ui.Card(col);
    var opaque = (StyleBoxFlat)Ui.Theme.GetStylebox("panel", "Card").Duplicate(); opaque.BgColor = opaque.BgColor with { A = 1 }; // no HUD text showing through
    card.AddThemeStyleboxOverride("panel", opaque);
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    center.AddChild(card); root.AddChild(center); AddChild(root);
  }

  public override void _Process(double delta) { if (_standings?.Invoke() is { } st) Refresh(st); }

  // The standings table, rebuilt when another rider crosses the line (read in the frame: the session refills the list every tick).
  void Refresh(IReadOnlyList<RaceEntry> st) {
    var n = Finished(st);
    if (_table is null || n == _finished) return;
    _finished = n;
    var t = RideSummary.Standings(st); _table.AddSibling(t); _table.QueueFree(); _table = t;
  }

  static int Finished(IReadOnlyList<RaceEntry> st) { var n = 0; for (var i = 0; i < st.Count; i++) if (st[i].FinishS is not null) n++; return n; }
}
