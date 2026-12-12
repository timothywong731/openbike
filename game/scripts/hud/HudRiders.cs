using Godot;
using OpenBike.Core.Display;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;

namespace OpenBike;

// The HUD's rider list (you, the ghosts and the nearest bots) and, with computer riders, the draft chip, the pace group's panel and the
// live results board.
public partial class Hud {
  // ---------- rider list: two-line rows (name / gap, W/kg, km), leader on top, up to ListRows lines centred on you, the last "+N more" ----------
  // As the reference's: the name heavy and right-aligned, the gap, W/kg and km under it; "You" on OpenBike's blue, the rest zebra navy.
  const int ListRows = 10, ListBots = 11; const double WkgEaseS = 3; // a bot's W/kg as a power meter's 3 s average: holding a wheel its power comes in bursts
  static readonly Color MeBg = Ui.Blue with { A = 0.95f }, ZebraA = new(0.047f, 0.086f, 0.149f, 0.8f), ZebraB = new(0.1f, 0.15f, 0.23f, 0.8f), Line2 = new(1, 1, 1, 0.82f);

  /// <summary>One row's controls and the values they show (text is set only when a value changes).</summary>
  sealed class ListRow {
    public PanelContainer Box = null!; public StyleBoxFlat Bg = null!; public Dot Dot = null!; public Label Name = null!, Gap = null!, Wkg = null!, Km = null!;
    public int GapK = int.MinValue, WkgK = -1, KmK = -1; public Color? Tint; public bool Me;
  }
  // A bot keeps its row while it stays among the nearest (rows are reordered, not rebound), so its name isn't rebuilt and its W/kg eases.
  sealed class BotRow { public ListRow R = null!; public int Id = -1; public double Shown; public bool Used; }

  VBoxContainer _riders = null!; Label _more = null!; ListRow _me = null!; int _lMore;
  readonly Dictionary<string, ListRow> _ghostRows = new();
  BotRow[] _botRows = [];
  readonly List<RiderRow> _rows = new(); readonly List<ListRow> _order = new();
  DraftBar? _draft; PaceGroupPanel? _group; ResultsBoard? _board;

  void BuildRiders() {
    _riders = new VBoxContainer { CustomMinimumSize = new Vector2(224, 0) }; _riders.AddThemeConstantOverride("separation", 0);
    var head = H(Lbl("RIDERS NEARBY", color: new Color(1, 1, 1, 0.85f), al: HorizontalAlignment.Center), 13); head.CustomMinimumSize = new Vector2(0, 24);
    head.VerticalAlignment = VerticalAlignment.Center;
    _riders.AddChild(head);
    _me = NewRow(); _me.Me = true; _me.Name.Text = "You"; _me.Dot.Color = Colors.White;
    _more = H(Lbl("", color: new Color(1, 1, 1, 0.85f), al: HorizontalAlignment.Center), 13); _more.CustomMinimumSize = new Vector2(0, 22); _more.Visible = false;
    _riders.AddChild(_more);
  }

  ListRow NewRow() {
    var r = new ListRow { Bg = Rounded(Colors.Transparent, 0, 10, 3), Dot = new Dot(9),
      Name = H(Lbl("", al: HorizontalAlignment.Right), 17), Gap = H(Lbl("", minW: 58), 14),
      Wkg = H(Lbl("", "", Line2, 60, HorizontalAlignment.Right), 14), Km = H(Lbl("", "", Line2, 60, HorizontalAlignment.Right), 14) };
    r.Box = new PanelContainer { MouseFilter = MouseFilterEnum.Ignore }; r.Box.AddThemeStyleboxOverride("panel", r.Bg);
    r.Name.SizeFlagsHorizontal = SizeFlags.ExpandFill; r.Name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; r.Name.CustomMinimumSize = new Vector2(60, 0);
    r.Wkg.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    var l1 = Row(6); l1.AddChild(r.Dot); l1.AddChild(r.Name);
    var l2 = Row(4); l2.AddChild(r.Gap); l2.AddChild(r.Wkg); l2.AddChild(r.Km); // label order name, gap, W/kg: --e2e-bots reads a row this way
    var v = Col(l1, l2); v.AddThemeConstantOverride("separation", -6);
    r.Box.AddChild(v); IgnoreMouse(r.Box);
    _riders.AddChild(r.Box);
    return r;
  }

  /// <summary>A ride with computer riders: call after Init. Adds the draft chip, the pace group panel (shown with a group) and the bot rows.</summary>
  public void InitBots() {
    _chips.AddChild(_draft = new DraftBar()); _chips.MoveChild(_draft, 0);
    AddChild(_group = Place(new PaceGroupPanel(), Edge, CardBottom + 10)); _group.Visible = false;
    _botRows = new BotRow[ListBots];
    for (var i = 0; i < _botRows.Length; i++) { _botRows[i] = new BotRow { R = NewRow() }; _botRows[i].R.Box.Visible = false; }
    IgnoreMouse(this);
  }

  void UpdateRiders(RideSnapshot s, IReadOnlyList<GhostView> gs) {
    foreach (var x in gs) if (!_ghostRows.ContainsKey(x.Label)) {
      var r = _ghostRows[x.Label] = NewRow(); r.Name.Text = x.Label; r.Name.AddThemeColorOverride("font_color", GhostRider.TintFor(x.Label)); r.Dot.Color = GhostRider.TintFor(x.Label);
    }
    if (_ghostRows.Count != gs.Count) // labels are unique, so some row's ghost has gone
      foreach (var tag in _ghostRows.Keys.ToList()) {
        var found = false; foreach (var x in gs) found |= x.Label == tag;
        if (!found) { var box = _ghostRows[tag].Box; _riders.RemoveChild(box); box.QueueFree(); _ghostRows.Remove(tag); }
      }
    var bots = _botRows.Length > 0 ? s.Bots : null; Color? group = s.PaceGroup is { } pg ? PaceGroupPanel.Band(pg.LevelWkg) : null; // a group's riders: its colour
    RiderList.Fill(_rows, s.RouteProgressM, gs, bots, _loopM, ListBots); // ghosts ride route progress (on the single loop it is the ride distance)
    foreach (var br in _botRows) br.Used = false;
    foreach (var r in _rows) if (r.Kind == RiderKind.Bot) foreach (var br in _botRows) br.Used |= br.Id == bots![r.Index].Id;
    var dt = GetProcessDeltaTime(); var me = 0;
    _order.Clear();
    for (var i = 0; i < _rows.Count; i++) {
      var r = _rows[i];
      if (r.Kind == RiderKind.You) { me = i; _order.Add(BindMe(s)); }
      else if (r.Kind == RiderKind.Ghost) _order.Add(BindGhost(_ghostRows[gs[r.Index].Label], gs[r.Index]));
      else _order.Add(BindBot(RowFor(bots![r.Index].Id), bots[r.Index], r.GapS!.Value, group, dt));
    }
    foreach (var br in _botRows) if (!br.Used && br.Id >= 0) { br.R.Box.Visible = false; br.Id = -1; }

    var (start, count, more) = ListWindow.Riders(_order.Count, me, 1 + gs.Count + (bots?.Count ?? 0), ListRows); // everyone riding
    for (var i = 0; i < _order.Count; i++) {
      var row = _order[i]; var on = i >= start && i < start + count;
      if (row.Box.Visible != on) row.Box.Visible = on;
      if (row.Box.GetIndex() != i + 1) _riders.MoveChild(row.Box, i + 1); // after the header
      var bg = row.Me ? MeBg : (i - start) % 2 == 0 ? ZebraA : ZebraB;
      if (row.Bg.BgColor != bg) row.Bg.BgColor = bg;
      var band = row.Tint is not null ? 4 : 0; // a pace group's riders: a stripe in its colour down the row's left edge
      if (row.Bg.BorderWidthLeft != band) { row.Bg.BorderWidthLeft = band; row.Bg.BorderColor = row.Tint ?? Colors.Transparent; }
    }
    if (more != _lMore) { _lMore = more; _more.Visible = more > 0; _more.Text = more > 0 ? $"+{more} more" : ""; }
    if (_more.GetIndex() != _riders.GetChildCount() - 1) _riders.MoveChild(_more, -1);
  }

  static void SetKm(ListRow r, double m) { var k = (int)Math.Round(Math.Max(0, m) / 100); if (k != r.KmK) { r.KmK = k; r.Km.Text = (k / 10.0).ToString("0.0", Inv) + " km"; } }
  static void SetGap(ListRow r, double? gap) {
    var k = gap is { } v ? Tenths(v) : int.MinValue + 1;
    if (k == r.GapK) return;
    r.GapK = k; r.Gap.Text = gap is { } w ? Signed(w) : ""; r.Gap.AddThemeColorOverride("font_color", gap is { } c ? GapColor(c) : Colors.White);
  }
  static void SetWkg(ListRow r, double wkg) { var w = (int)Math.Round(wkg * 10); if (w != r.WkgK) { r.WkgK = w; r.Wkg.Text = (w / 10.0).ToString("0.0", Inv) + " w/kg"; } }

  ListRow BindMe(RideSnapshot s) { SetWkg(_me, s.WattsPerKg); SetKm(_me, s.DistanceM); return _me; }
  static ListRow BindGhost(ListRow r, GhostView g) { SetGap(r, g.GapS); SetKm(r, g.DistanceM); return r; }

  // The bot's own row, else one no bot shown this frame has.
  BotRow RowFor(int id) {
    BotRow? free = null;
    foreach (var br in _botRows) { if (br.Id == id) return br; if (free is null && !br.Used) free = br; }
    free!.Used = true; return free;
  }

  static ListRow BindBot(BotRow b, BotView v, double gap, Color? group, double dt) {
    var r = b.R;
    if (b.Id != v.Id) {
      b.Id = v.Id; r.Name.Text = RiderList.ShortName(v.Name); r.Dot.Color = OpenBike.World.BotRiders.Jersey(v.Jersey); r.Dot.QueueRedraw();
      r.GapK = int.MinValue; r.WkgK = -1; r.KmK = -1; b.Shown = v.WattsPerKg;
    } else b.Shown += (v.WattsPerKg - b.Shown) * (1 - Math.Exp(-dt / WkgEaseS));
    SetGap(r, gap); SetWkg(r, b.Shown); SetKm(r, v.ProgressM);
    r.Tint = group;
    return r;
  }

  // The draft chip; on the left, under the power card (or a workout's interval list), the results board in Race the bots and the pace
  // group's panel.
  void UpdateBots(RideSnapshot s) {
    if (_draft is null) return;
    var dt = GetProcessDeltaTime();
    _draft.Set(s.DraftSaving, dt);
    var y = (_wkMode && _list.Visible ? Top + _list.Size.Y : CardBottom) + 10;
    if (s.RaceStandings is { } st && s.Race is { } race) {
      if (_board is null) { AddChild(_board = Place(new ResultsBoard(), Edge, y)); IgnoreMouse(_board); }
      SetY(_board, y); _board.Set(st, race.Laps * _loopM, dt);
      y += _board.Size.Y + 10;
    }
    var on = s.PaceGroup is not null;
    if (_group!.Visible != on) _group.Visible = on;
    if (s.PaceGroup is not { } g) return;
    _group.Set(g); SetY(_group, y);
  }
}
