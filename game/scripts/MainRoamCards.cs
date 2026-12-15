using Godot;
using OpenBike.Core.World;

namespace OpenBike;

// The roam start picker's cards: under ROAM FROM's list, a row (scrolling sideways) of the destinations that have a cameo, plus
// the owner's picks, in the junction cards' style (CameoCard). A tap picks that start, as the list does; the picked card has the thicker
// orange frame and the orange pill.
public partial class Main {
  readonly List<(Destination D, CameoCard.Square Card, Button Pill)> _roamCards = [];
  GridContainer? _roamGrid;

  void FillRoamCards() {
    if (_roamGrid is null) {
      var scroll = new ScrollContainer { CustomMinimumSize = new Vector2(0, 124), VerticalScrollMode = ScrollContainer.ScrollMode.Disabled };
      scroll.AddChild(_roamGrid = new GridContainer()); _roamGrid.AddThemeConstantOverride("h_separation", 12); _roamGrid.AddThemeConstantOverride("v_separation", 8);
      _roamBox.AddChild(scroll);
    }
    foreach (var c in _roamGrid.GetChildren()) c.QueueFree();
    _roamCards.Clear();
    var picks = App.I.Ranking!.Reachable.Where(d => CameoCard.Texture(d) is not null || Destinations.OwnerPicks.Contains(d.Id))
      .OrderByDescending(d => Destinations.OwnerPicks.Contains(d.Id)).ThenByDescending(d => d.Importance).ThenBy(d => d.Name).ToList();
    _roamGrid.Columns = Math.Max(1, picks.Count); // one row: the start screen keeps its height
    foreach (var d in picks) {
      var col = new VBoxContainer { Alignment = BoxContainer.AlignmentMode.End }; col.AddThemeConstantOverride("separation", 4);
      var card = new CameoCard.Square(() => PickRoamCard(d)); card.Button.SizeFlagsHorizontal = SizeFlags.ShrinkCenter; col.AddChild(card.Button);
      var pill = Ui.Button(Destinations.ShortName(d.Name), () => PickRoamCard(d), minW: 0, minH: 26); pill.SizeFlagsHorizontal = SizeFlags.ShrinkCenter;
      pill.AddThemeFontOverride("font", Hud.Heavy); pill.AddThemeFontSizeOverride("font_size", 13);
      pill.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; pill.CustomMinimumSize = new Vector2(96, 26); pill.ClipText = true;
      col.AddChild(pill); _roamGrid.AddChild(col); _roamCards.Add((d, card, pill));
    }
    MarkRoamCards();
  }

  void PickRoamCard(Destination d) {
    for (var i = 0; i < _roamFrom.ItemCount; i++) if (_roamFrom.GetItemMetadata(i).AsString() == d.Id) { _roamFrom.Selected = i; break; }
    _roamDevId = null; App.I.SetRoamFrom(d.Id); if (_ride is null) _rideBtn.Text = RideText();
    MarkRoamCards();
  }

  void MarkRoamCards() {
    var from = App.I.Roam(RoamFromId)?.From.Id;
    foreach (var (d, card, pill) in _roamCards) {
      var on = d.Id == from;
      card.Show(d, d.Name, on, false, 76);
      CameoCard.Style(pill, CameoCard.Pill(on));
      foreach (var n in (string[])["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]) pill.AddThemeColorOverride(n, on ? Colors.White : CameoCard.Navy);
    }
  }
}
