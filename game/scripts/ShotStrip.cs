using Godot;
using OpenBike.Core.Rides;

namespace OpenBike;

/// <summary>The ride report's screenshots (RideShots): "SCREENSHOTS · n" and [Open folder] (Explorer with them selected) over a row of
/// thumbnails in the order taken; a tap opens the picture, × sends it to the Recycle Bin. Under them, why they don't go up with the ride
/// and how they can; with none, how to take them. Thumbnails load off the main thread.</summary>
public partial class ShotStrip : VBoxContainer {
  const int ThumbW = 192, ThumbH = 108; // canvas px (16:9); loaded at 2x, sharp on a 1440p screen
  const string UploadNote = "Strava and intervals.icu don't take photos from apps: add these on the activity's page once the ride is up (View), "
    + "using Open folder. Not connected? Upload to Strava manually opens Strava's upload page and this folder with the ride file and the shots selected.";
  const string NoneNote = "No screenshots this ride: press F12, or the camera button on the ride's action bar, to keep the view with the HUD.";
  readonly List<string> _shots;
  readonly List<Button> _thumbs = new();
  Label _head = null!, _note = null!; Button _open = null!; ScrollContainer _scroll = null!;
  Task<Image?[]>? _loading;

  /// <param name="fitPath">The saved ride's FIT: its shots share its name (RideShotFiles).</param>
  public ShotStrip(string fitPath) => _shots = RideShotFiles.Of(RideShotFiles.StemOf(fitPath)).ToList();

  public override void _Ready() {
    AddThemeConstantOverride("separation", 6);
    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 12);
    _head = Ui.Label("", "Cap"); _head.SizeFlagsHorizontal = SizeFlags.ExpandFill; _head.VerticalAlignment = VerticalAlignment.Center; top.AddChild(_head);
    _open = Ui.Button("Open folder", () => Platform.RevealFiles(_shots), minW: 150); _open.Name = "OpenShots"; top.AddChild(_open);
    AddChild(top);
    _scroll = new ScrollContainer { VerticalScrollMode = ScrollContainer.ScrollMode.Disabled, CustomMinimumSize = new Vector2(0, ThumbH + 14) }; // + the bar
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 10); _scroll.AddChild(row); AddChild(_scroll);
    foreach (var p in _shots) row.AddChild(Thumb(p));
    AddChild(_note = Ui.Label("", "Unit", new Color(1, 1, 1, 0.7f), wrap: true));
    Refresh();
    var paths = _shots.ToArray();
    if (paths.Length > 0 && !Platform.Quitting) _loading = Task.Run(() => paths.Select(Load).ToArray()); // the window closed mid-ride: no decodes into the shutdown
  }

  void Refresh() {
    var n = _shots.Count;
    _head.Text = n > 0 ? $"SCREENSHOTS · {n}" : "SCREENSHOTS";
    _open.Visible = _scroll.Visible = n > 0;
    _note.Text = n > 0 ? UploadNote : NoneNote;
  }

  public override void _Process(double delta) {
    if (_loading is not { IsCompleted: true } t) return;
    _loading = null; SetProcess(false);
    if (!t.IsCompletedSuccessfully) return; // Load doesn't throw; a thumbnail that failed stays blank
    for (var i = 0; i < t.Result.Length && i < _thumbs.Count; i++)
      if (t.Result[i] is { } img && IsInstanceValid(_thumbs[i])) _thumbs[i].Icon = ImageTexture.CreateFromImage(img);
  }

  static Image? Load(string path) {
    try { var img = Image.LoadFromFile(path); img.Resize(ThumbW * 2, ThumbH * 2, Image.Interpolation.Bilinear); return img; }
    catch (Exception e) { GD.PushWarning($"Screenshot {path} couldn't be read: {e.Message}"); return null; }
  }

  // A 16:9 picture button (lit orange under the pointer) with a round × in its corner; both at least Ui.MinTap for a finger.
  Control Thumb(string path) {
    var cell = new Control { CustomMinimumSize = new Vector2(ThumbW, ThumbH) };
    var b = new Button { ExpandIcon = true, IconAlignment = HorizontalAlignment.Center, FocusMode = FocusModeEnum.None, TooltipText = path,
      MouseDefaultCursorShape = CursorShape.PointingHand, Name = "Shot" };
    b.SetAnchorsPreset(LayoutPreset.FullRect);
    var box = Ui.Flat(new Color(1, 1, 1, 0.08f), 8); var lit = Ui.Flat(new Color(1, 1, 1, 0.08f), 8); lit.SetBorderWidthAll(3); lit.BorderColor = Ui.Orange;
    b.AddThemeStyleboxOverride("normal", box); b.AddThemeStyleboxOverride("hover", lit); b.AddThemeStyleboxOverride("pressed", lit);
    b.Pressed += () => { Ui.Sfx("ui_open"); OS.ShellOpen(path); }; // the picture in the system's viewer
    cell.AddChild(b); _thumbs.Add(b);
    var del = Ui.Button("×", () => Delete(path, cell, b), minW: Ui.MinTap); del.Name = "DeleteShot"; del.TooltipText = "Delete (to the Recycle Bin)";
    foreach (var (state, c) in new[] { ("normal", new Color(Ui.Navy, 0.8f)), ("hover", Ui.Bad), ("pressed", Ui.Bad) }) del.AddThemeStyleboxOverride(state, Ui.Flat(c, Ui.MinTap / 2));
    del.AddThemeFontSizeOverride("font_size", 26); del.Position = new Vector2(ThumbW - Ui.MinTap - 4, 4);
    cell.AddChild(del);
    return cell;
  }

  void Delete(string path, Control cell, Button thumb) {
    if (OS.MoveToTrash(path) is var err && err != Error.Ok) { GD.PushWarning($"Screenshot {path} not deleted: {err}"); return; }
    _shots.Remove(path); _thumbs.Remove(thumb); cell.QueueFree(); Refresh();
  }
}
