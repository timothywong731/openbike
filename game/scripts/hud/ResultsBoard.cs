using Godot;
using OpenBike.Core.Display;
using OpenBike.Core.Riders;

namespace OpenBike;

/// <summary>Race the bots, left under the power card: the live results board. A header with my place ("3rd / 6"), then a row per rider in
/// place order: place, name, the gap (RaceBoard: metres behind the leader while racing, time behind the winner once across the line); my
/// row in the accent colour, the leader's in gold, the rest zebra. Refreshed four times a second; text is set only when it changes.</summary>
public partial class ResultsBoard : PanelContainer {
  const double EveryS = 0.25;
  static readonly Color MeBg = Ui.Blue with { A = 0.95f }, LeadBg = new(1, 0.76f, 0.24f, 0.4f), ZebraA = new(0.047f, 0.086f, 0.149f, 0.0f), ZebraB = new(1, 1, 1, 0.07f);
  readonly Label _place = Hud.H(Hud.Lbl("--", "", Ui.Orange), 30), _field = Hud.H(Hud.Lbl("", ""), 15);
  readonly VBoxContainer _rows = new();
  readonly List<(PanelContainer Box, StyleBoxFlat Bg, Label Rank, Label Name, Label Gap)> _pool = new();
  readonly List<BoardRow> _data = new(), _shown = new();
  double _wait;

  public ResultsBoard() {
    ThemeTypeVariation = "HudPanel"; CustomMinimumSize = new Vector2(236, 0); MouseFilter = MouseFilterEnum.Ignore; AddThemeStyleboxOverride("panel", Hud.Card(12, 8));
    var head = Hud.Row(6); var title = Hud.H(Hud.Lbl("LIVE RESULTS", "", new Color(1, 1, 1, 0.85f)), 13); title.SizeFlagsHorizontal = SizeFlags.ExpandFill; title.SizeFlagsVertical = SizeFlags.ShrinkCenter;
    _field.SizeFlagsVertical = SizeFlags.ShrinkEnd;
    head.AddChild(title); head.AddChild(_place); head.AddChild(_field);
    Label C(string t, int minW = 0) => Hud.H(Hud.Lbl(t, "", new Color(1, 1, 1, 0.6f), minW), 11);
    var cols = Hud.Row(6); cols.AddChild(C("#", 22)); var n = C("NAME"); n.SizeFlagsHorizontal = SizeFlags.ExpandFill; cols.AddChild(n); cols.AddChild(C("GAP"));
    _rows.AddThemeConstantOverride("separation", 0);
    var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 2);
    v.AddChild(head); v.AddChild(cols); v.AddChild(_rows); AddChild(v);
  }

  public void Set(IReadOnlyList<RaceEntry> standings, double lineM, double dt) {
    if ((_wait -= dt) > 0) return;
    _wait = EveryS;
    RaceBoard.Fill(_data, standings, lineM);
    while (_pool.Count < _data.Count) _pool.Add(NewRow());
    for (var i = 0; i < _pool.Count; i++) {
      var on = i < _data.Count; var p = _pool[i];
      if (p.Box.Visible != on) p.Box.Visible = on;
      if (!on || (i < _shown.Count && _shown[i] == _data[i])) continue;
      var d = _data[i];
      p.Rank.Text = d.Rank.ToString(System.Globalization.CultureInfo.InvariantCulture); p.Name.Text = d.Name; p.Gap.Text = d.Gap;
      p.Bg.BgColor = d.IsHuman ? MeBg : d.IsLeader ? LeadBg : i % 2 == 0 ? ZebraA : ZebraB;
    }
    _shown.Clear(); _shown.AddRange(_data);
    var me = _data.FindIndex(r => r.IsHuman);
    var place = me >= 0 ? RiderList.Ordinal(me + 1) : "--"; var field = $"/ {_data.Count}";
    if (_place.Text != place) _place.Text = place;
    if (_field.Text != field) _field.Text = field;
  }

  (PanelContainer, StyleBoxFlat, Label, Label, Label) NewRow() {
    var bg = Hud.Rounded(Colors.Transparent, 4, 6, 1);
    var box = new PanelContainer { MouseFilter = MouseFilterEnum.Ignore }; box.AddThemeStyleboxOverride("panel", bg);
    var rank = Hud.H(Hud.Lbl("", "", minW: 22), 15); var name = Hud.H(Hud.Lbl("", ""), 15); var gap = Hud.H(Hud.Lbl("", "", minW: 64, al: HorizontalAlignment.Right), 15);
    name.SizeFlagsHorizontal = SizeFlags.ExpandFill; name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
    var h = Hud.Row(6); h.MouseFilter = MouseFilterEnum.Ignore; h.AddChild(rank); h.AddChild(name); h.AddChild(gap); box.AddChild(h);
    _rows.AddChild(box);
    return (box, bg, rank, name, gap);
  }
}
