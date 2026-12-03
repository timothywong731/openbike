using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Full-screen route picker (same pattern as RacePicker): the world's preset routes, each with its lap length and climb. A tap
/// picks one for every ride type (free ride, workouts, ghost races) and saves it.</summary>
public partial class RoutePicker : Control {
  /// <summary>A route was picked (already saved); the overlay has closed.</summary>
  public event Action? Selected;
  VBoxContainer _list = null!;

  public override void _Ready() {
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 16), ("bottom", 16) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 12); margin.AddChild(page);
    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(Ui.Label("Routes", "Mid", Ui.Navy));
    top.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    top.AddChild(Ui.Button("Close", Close, minW: 140));
    var col = new VBoxContainer(); col.AddThemeConstantOverride("separation", 8);
    col.AddChild(Ui.Label("ROUTE · ONE LAP", "Cap"));
    _list = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _list.AddThemeConstantOverride("separation", 8);
    var scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, SizeFlagsVertical = SizeFlags.ExpandFill };
    scroll.AddChild(_list); col.AddChild(scroll);
    var card = Ui.Card(col); card.SizeFlagsVertical = SizeFlags.ExpandFill; page.AddChild(card);
  }

  public void Open() {
    foreach (var c in _list.GetChildren()) { _list.RemoveChild(c); c.QueueFree(); }
    var current = App.I.Route();
    foreach (var t in App.I.World.Routes) {
      var b = Ui.Button(RouteList.Line(t.Name, t.LengthM, t.TotalClimbM), () => Pick(t), minH: 64);
      b.Alignment = HorizontalAlignment.Left; b.MouseFilter = MouseFilterEnum.Pass; // Pass: the list still drag-scrolls
      Ui.Mark(b, t == current); _list.AddChild(b);
    }
    Visible = true;
  }

  public void Close() => Visible = false;

  /// <summary>Dev harness: taps route row <paramref name="i"/>.</summary>
  internal void PickRow(int i) { if (_list.GetChildCount() > i && _list.GetChild(i) is Button b) b.EmitSignal(BaseButton.SignalName.Pressed); }

  public override void _UnhandledInput(InputEvent e) {
    if (Visible && e is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) { Close(); GetViewport().SetInputAsHandled(); }
  }

  void Pick(RouteTrack t) { App.I.SetRoute(t.RouteId); Close(); Selected?.Invoke(); }
}
