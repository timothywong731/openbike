using Godot;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;

namespace OpenBike;

// The HUD's rider list (you, the ghosts and the nearest bots) and, with computer riders, the draft bar and the pace group's panel.
public partial class Hud {
  // ---------- rider list: you, the ghosts and the nearest bots, leader on top ----------
  const int WkgW = 64; const double WkgEaseS = 3; // a bot's W/kg as a power meter's 3 s average: holding a wheel its power comes in bursts
  // A bot keeps its row while it stays among the nearest (rows are reordered, not rebound), so its name isn't rebuilt and its W/kg eases.
  sealed class BotRow { public PanelContainer Row = null!; public StyleBoxFlat Bg = null!; public Dot Dot = null!; public Label Name = null!, Gap = null!, Wkg = null!;
    public int Id = -1, K, W; public double Shown; public bool Used; }
  BotRow[] _botRows = [];
  readonly List<RiderRow> _rows = new();
  double _loopM;
  DraftBar? _draft; PaceGroupPanel? _group;

  /// <summary>A ride with computer riders: call after Init. Adds the draft bar, the pace group panel (shown with a group) and the bot rows.</summary>
  public void InitBots() {
    // Under the power figure, in the space above the speed row, taking no room: the top panel stays the size the workout box, the
    // junction prompt and the banners below it are placed for (the column's -2 separation and the holder's 2 px cancel out).
    var holder = new Control { CustomMinimumSize = new Vector2(0, 2) }; _pwrCol.AddChild(holder);
    holder.AddChild(_draft = new DraftBar { Position = new Vector2(0, -6) }); // below the W and w/kg units, above the speed row
    AddChild(_group = Place(new PaceGroupPanel(), 24, 130)); _group.Visible = false;
    _botRows = new BotRow[RiderList.NearestBots];
    for (var i = 0; i < _botRows.Length; i++) _botRows[i] = NewBotRow();
    IgnoreMouse(_pwrCol); IgnoreMouse(_group);
  }

  BotRow NewBotRow() {
    var bg = new StyleBoxFlat { BgColor = Colors.Transparent, ContentMarginLeft = 12, ContentMarginRight = 12, ContentMarginTop = 6, ContentMarginBottom = 6 };
    var r = new BotRow { Row = new PanelContainer { Visible = false, MouseFilter = MouseFilterEnum.Ignore }, Bg = bg, Dot = new Dot(10),
      Name = Lbl("", "Small", minW: 104), Gap = Lbl("", "Small", minW: 60, al: HorizontalAlignment.Right), Wkg = Lbl("", "Small", minW: WkgW, al: HorizontalAlignment.Right) };
    r.Row.AddThemeStyleboxOverride("panel", bg);
    r.Name.SizeFlagsHorizontal = SizeFlags.ExpandFill; r.Name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
    var h = Row(8); h.AddChild(r.Dot); h.AddChild(r.Name); h.AddChild(r.Gap); h.AddChild(r.Wkg); r.Row.AddChild(h);
    IgnoreMouse(r.Row); _riders.AddChild(r.Row);
    return r;
  }

  void UpdateRiders(RideSnapshot s, IReadOnlyList<GhostView> gs) {
    foreach (var x in gs) if (!_ghostRows.ContainsKey(x.Label)) _ghostRows[x.Label] = NewGhostRow(x.Label);
    if (_ghostRows.Count != gs.Count) // labels are unique, so some row's ghost has gone
      foreach (var tag in _ghostRows.Keys.ToList()) {
        var found = false; foreach (var x in gs) found |= x.Label == tag;
        if (!found) { var row = _ghostRows[tag].Row; _riders.RemoveChild(row); row.QueueFree(); _ghostRows.Remove(tag); }
      }
    var bots = _botRows.Length > 0 ? s.Bots : null; Color? group = s.PaceGroup is { } pg ? PaceGroupPanel.Band(pg.LevelWkg) : null; // a group's riders: its colour
    RiderList.Fill(_rows, s.RouteProgressM, gs, bots, _loopM); // ghosts ride route progress (on the single loop it is the ride distance)
    foreach (var br in _botRows) br.Used = false;
    foreach (var r in _rows) if (r.Kind == RiderKind.Bot) foreach (var br in _botRows) br.Used |= br.Id == bots![r.Index].Id;
    var dt = GetProcessDeltaTime();
    for (var i = 0; i < _rows.Count; i++) {
      var r = _rows[i];
      var row = r.Kind == RiderKind.You ? _meRow : r.Kind == RiderKind.Ghost ? GhostGap(_ghostRows[gs[r.Index].Label], gs[r.Index].GapS)
        : BindBot(RowFor(bots![r.Index].Id), bots[r.Index], r.GapS!.Value, group, dt);
      if (row.GetIndex() != i) _riders.MoveChild(row, i);
    }
    foreach (var br in _botRows) if (!br.Used && br.Row.Visible) { br.Row.Visible = false; br.Id = -1; }
  }

  // The bot's own row, else one no bot shown this frame has.
  BotRow RowFor(int id) {
    BotRow? free = null;
    foreach (var br in _botRows) { if (br.Id == id) return br; if (free is null && !br.Used) free = br; }
    free!.Used = true; return free;
  }

  static Control GhostGap(GhostRow r, double? gap) {
    var k = gap is { } v ? Tenths(v) : int.MinValue + 1;
    if (k != r.K) { r.K = k; r.Gap.Text = gap is { } w ? Signed(w) : ""; r.Gap.AddThemeColorOverride("font_color", gap is { } c ? GapColor(c) : Colors.White); }
    return r.Row;
  }

  static Control BindBot(BotRow r, BotView v, double gap, Color? group, double dt) {
    if (r.Id != v.Id) {
      r.Id = v.Id; r.Name.Text = RiderList.ShortName(v.Name); r.Dot.Color = OpenBike.World.BotRiders.Jersey(v.Jersey); r.Dot.QueueRedraw();
      r.K = int.MinValue; r.W = -1; r.Shown = v.WattsPerKg;
    } else r.Shown += (v.WattsPerKg - r.Shown) * (1 - Math.Exp(-dt / WkgEaseS));
    var k = Tenths(gap);
    if (k != r.K) { r.K = k; r.Gap.Text = Signed(gap); r.Gap.AddThemeColorOverride("font_color", GapColor(gap)); }
    var w = (int)Math.Round(r.Shown * 10);
    if (w != r.W) { r.W = w; r.Wkg.Text = (w / 10.0).ToString("0.0", Inv) + " w/kg"; }
    var bg = group is { } c ? c with { A = 0.3f } : Colors.Transparent;
    if (r.Bg.BgColor != bg) r.Bg.BgColor = bg;
    if (!r.Row.Visible) r.Row.Visible = true;
    return r.Row;
  }

  // The draft bar, and the pace group's panel under the ghost gap (or a workout's interval list).
  void UpdateBots(RideSnapshot s) {
    _draft!.Set(s.DraftSaving, GetProcessDeltaTime());
    var on = s.PaceGroup is not null;
    if (_group!.Visible != on) _group.Visible = on;
    if (s.PaceGroup is not { } g) return;
    _group.Set(g);
    var y = _wkMode && _list.Visible ? 130 + _list.Size.Y + 10 : _gapPanel.Visible ? 130 + _gapPanel.Size.Y + 10 : 130;
    if (_group.OffsetTop != y) _group.OffsetTop = _group.OffsetBottom = y;
  }
}
