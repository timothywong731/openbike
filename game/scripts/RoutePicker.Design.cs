using Godot;
using OpenBike.Core.World;

namespace OpenBike;

public partial class RoutePicker {
  RouteDesigner? _draft;
  Control _catalog = null!, _editor = null!;
  Button _design = null!, _delete = null!, _save = null!, _undo = null!;
  VBoxContainer _choices = null!;
  Label _hint = null!, _ends = null!;
  LineEdit _title = null!;
  RoadGraph Graph => App.I.World.Routes[0].Graph;

  void BuildDesigner(HBoxContainer body) {
    var col = new VBoxContainer();
    col.AddThemeConstantOverride("separation", 10);
    col.AddChild(Ui.Label("ROUTE DESIGNER", "Cap"));
    _title = new LineEdit { PlaceholderText = "Name your route", MaxLength = 36, CustomMinimumSize = new(0, 45) };
    col.AddChild(_title);
    col.AddChild(_hint = Ui.Label("", "Unit", wrap: true));
    col.AddChild(_ends = Ui.Label("", "Heavy", wrap: true));
    _ends.MaxLinesVisible = 3;
    var scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, SizeFlagsVertical = SizeFlags.ExpandFill };
    _choices = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill };
    scroll.AddChild(_choices); col.AddChild(scroll);
    var row = new HBoxContainer();
    row.AddChild(_undo = Ui.Button("Undo", () => { _draft!.Undo(); Preview(); }, minW: 132));
    var reset = Ui.Button("Clear", () => { _draft = new(Graph); Preview(); });
    reset.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    row.AddChild(reset); col.AddChild(row);
    col.AddChild(_save = Ui.Button("Save and select", SaveDesign, true));
    _editor = Ui.Card(col); _editor.CustomMinimumSize = new(390, 0); _editor.Visible = false;
    body.AddChild(_editor);
  }

  void Design(bool open) {
    _editor.Visible = open; _catalog.Visible = !open;
    _design.Text = open ? "Cancel design" : "Design route";
    _delete.Visible = false;
    _draft = open ? new(Graph) : null;
    _map.ResetInput();
    if (open) { _title.Clear(); Preview(); }
    else { _map.Preview(null); Select(_sel, fit: false, save: false); }
  }

  void Connect(string node) {
    if (_draft!.Connect(node)) Preview();
    else _hint.Text = "Choose a different junction. The next available roads are shown in blue.";
  }

  string Junction(string node) => string.Join(" / ", Graph.Edges.Values.Where(e => e.From == node || e.To == node)
    .Select(e => e.RoadName).Distinct().Take(2));

  void Preview() {
    var draft = _draft!;
    _map.Preview(draft);
    _save.Disabled = draft.Steps.Count == 0;
    _undo.Disabled = draft.Start is null;
    _hint.Text = draft.Start is null ? "Tap a dot to start. Zoom in for nearby junctions."
      : "Tap a finish or waypoint for the shortest path, or pick the next road below.";
    _ends.Text = draft.Start is null ? "" : "From " + Junction(draft.Start);
    if (draft.Steps.Count > 0) {
      _ends.Text += "\nTo " + Junction(draft.End!);
      var plan = Graph.Plan(draft.Route("preview", draft.End == draft.Start ? "Return to start" : "Point to point"));
      ShowTrack(RouteTrack.Build(Graph, plan), $"{draft.Steps.Count} segments" + (plan.Loop ? " · loop" : ""));
    } else {
      _profile = []; _profileView.QueueRedraw();
      _name.Text = draft.Start is null ? "Choose a start" : "Choose a finish";
      _stats.Text = _eta.Text = _start.Text = "";
    }
    foreach (var child in _choices.GetChildren()) { _choices.RemoveChild(child); child.QueueFree(); }
    foreach (var (edge, dir) in draft.Choices) {
      var start = Graph.Nodes[draft.End!]; var end = Graph.Nodes[dir == 1 ? edge.To : edge.From];
      var heading = Math.Atan2(end.E - start.E, end.N - start.N);
      var compass = new[] { "N", "NE", "E", "SE", "S", "SW", "W", "NW" }[((int)Math.Round(heading * 4 / Math.PI) + 8) % 8];
      var b = Ui.Button($"{edge.RoadName} · {compass} · {edge.LengthM:0} m",
        () => { draft.Add(new(edge.Id, dir)); Preview(); }, minH: 52);
      b.AddThemeFontSizeOverride("font_size", 17); b.ClipText = true;
      _choices.AddChild(b);
    }
  }

  void SaveDesign() {
    var name = _title.Text.Trim();
    if (name.Length == 0) name = $"My route {(App.I.Settings.CustomRoutes?.Length ?? 0) + 1}";
    App.I.SaveRoute(_draft!.Route("custom-" + Guid.NewGuid().ToString("N"), name));
    Design(false); Build(); Select(App.I.World.Routes.Count - 1, fit: true, save: false);
    Selected?.Invoke();
  }

  void ConfirmDelete() {
    var track = App.I.Route();
    var dialog = new ConfirmationDialog { Title = "Delete route", DialogText = $"Delete {track.Name} from your routes?", OkButtonText = "Delete" };
    dialog.Confirmed += () => {
      App.I.RemoveRoute(track.RouteId);
      Build(); Select(0, fit: true, save: false); Selected?.Invoke();
    };
    dialog.VisibilityChanged += () => { if (!dialog.Visible) dialog.QueueFree(); };
    AddChild(dialog); dialog.PopupCentered();
  }
}
