using System.Text.Json;
using Godot;
using OpenBike.Core.World;

namespace OpenBike;

// Dev --cameo-shot <dir> [--cameo-only id,id] (Ride.tscn, the London network; <dir> under the temp folder): for every destination of
// the selected set (or all destinations and junction approaches), it stands the camera at a scripted viewpoint, waits for the chunks round it to stream in
// fully (plus 1.5 s for the landmarks and the fades), and saves <dir>/<id>.png, the frame's centre square, and <dir>/<id>.webp (352 px,
// lossy, quality 80: the card's file), then <dir>/sheet-<n>.jpg pages of 24, and quits. Walkers, traffic,
// the gantry and its crowd are hidden; there is no HUD or rider. The light is the settings' time of day: pass a --settings-path whose
// TimeOfDay is GoldenHour (the default). Copy the WebPs worth keeping to game/assets/cameos/.
// The default view: on the road, back along the destination's anchor edge (the longer way) 70 m plus half the destination's distance
// from the road, 18 m up, looking at the destination 15 m above its ground, FOV 50. game/assets/cameos/views.json overrides it per
// id: {"<id>": {"e","n","h","te","tn","th","fov"}}, BNG metres; h and th are metres above the ground there.
public partial class RideScene {
  sealed record CameoView(double E, double N, double H, double Te, double Tn, double Th, double Fov = 50);
  const int CameoPx = 352; // the shipped WebP's side
  List<(string Id, CameoView View)>? _cameos; string _cameoDir = ""; int _cameoNext = -1; ulong _cameoT0; bool _cameoPlaced;

  void StartCameos(string dir, string[] args) {
    var tmp = System.IO.Path.GetFullPath(System.IO.Path.GetTempPath());
    if (!System.IO.Path.GetFullPath(dir).StartsWith(tmp, StringComparison.OrdinalIgnoreCase) || _streamer is null || App.I.RoamLoad is not { } load) {
      GD.PushError($"--cameo-shot needs the London network and a folder under {tmp}"); App.QuitQuietly(GetTree(), 1); return;
    }
    var (g, ranking) = load.Result; // blocks a moment at start-up: a dev flag
    var only = Arg(args, "--cameo-only")?.Split(',').ToHashSet();
    var overrides = JsonSerializer.Deserialize<Dictionary<string, CameoView>>(Godot.FileAccess.GetFileAsString("res://assets/cameos/views.json"),
      new JsonSerializerOptions { PropertyNameCaseInsensitive = true }) ?? [];
    _cameos = [.. ranking.Reachable.Concat(ranking.RoadCards.Select(c => c.Destination)).Where(d => only is null || only.Contains(d.Id) || only.Contains("turns") && d.Id.StartsWith("turn-", StringComparison.Ordinal))
      .Select(d => (d.Id, overrides.TryGetValue(d.Id, out var v) ? v : DefaultView(g, ranking.AnchorOf(d.Id), d)))];
    // Keep successive views close so a batch can reuse the loaded streets.
    _cameos = [.. _cameos.OrderBy(x => (int)(x.View.E / 1000)).ThenBy(x => (int)(x.View.E / 1000) % 2 == 0 ? x.View.N : -x.View.N)];
    System.IO.Directory.CreateDirectory(_cameoDir = dir);
    foreach (var n in new Node?[] { _walkers, _traffic, _gantry, _crowd }) if (n is Node3D x) x.Visible = false;
    _streamer.CountHoles = false;
    GD.Print($"[cameo] {_cameos.Count} shots to {dir}");
  }

  static CameoView DefaultView(RoadGraph g, Anchor a, Destination d) {
    var e = g.Edges[a.EdgeId]; var off = double.Hypot(d.E - a.E, d.N - a.N);
    if (d.Id.StartsWith("turn-", StringComparison.Ordinal)) {
      int dir = d.Id.EndsWith("-f", StringComparison.Ordinal) ? 1 : -1;
      var camera = NetworkCursor.Sample(e, dir, Math.Min(12, e.LengthM * 0.15));
      var target = NetworkCursor.Sample(e, dir, Math.Min(70, e.LengthM));
      var span = double.Hypot(camera.E - target.E, camera.N - target.N);
      return new CameoView(camera.E, camera.N, 6 + span * 0.08, target.E, target.N, 3, 58);
    }
    var back = 70 + off / 2; var to = a.OffsetM < e.LengthM - a.OffsetM ? Math.Min(e.LengthM, a.OffsetM + back) : Math.Max(0, a.OffsetM - back);
    var (pe, pn) = At(e, to);
    if (double.Hypot(pe - d.E, pn - d.N) < 30) (pe, pn) = (d.E - 70, d.N - 70); // ponytail: a short dead-end edge; overrides fix the few
    return new CameoView(pe, pn, 18, d.E, d.N, 15);
  }

  static (double E, double N) At(GraphEdge e, double s) {
    for (var i = 1; i < e.Points.Count; i++) {
      var (p, q) = (e.Points[i - 1], e.Points[i]);
      if (s <= q.RoadOffsetM || i == e.Points.Count - 1) {
        var t = q.RoadOffsetM > p.RoadOffsetM ? Math.Clamp((s - p.RoadOffsetM) / (q.RoadOffsetM - p.RoadOffsetM), 0, 1) : 0;
        return (p.E + (q.E - p.E) * t, p.N + (q.N - p.N) * t);
      }
    }
    return (e.Points[0].E, e.Points[0].N);
  }

  /// <summary>Every frame in cameo mode: stream round the shot, place the camera once its ground is in, save, next; quits after the last.</summary>
  void CameoFrame() {
    if (_cameoNext < 0) { Next(); return; }
    if (_cameoNext >= _cameos!.Count) { if (_cameoNext++ == _cameos.Count) { Sheet(); GD.Print("[cameo] done"); App.QuitQuietly(GetTree()); } return; }
    var (id, v) = _cameos[_cameoNext];
    _streamer!.Update(v.E, v.N);
    if (!_streamer.ReadyAround(v.E, v.N)) { _cameoT0 = Time.GetTicksMsec(); return; }
    if (!_cameoPlaced) {
      Vector3 L(double e, double n, double up) { var h = _netLife!.HeightAt(e, n); var p = WorldFrame.ToLocal(e, n, h + up, _world.Origin.E, _world.Origin.N); return new Vector3(p.X, p.Y, p.Z); }
      _cam.Fov = (float)v.Fov; Look(L(v.E, v.N, v.H), L(v.Te, v.Tn, v.Th)); _cameoPlaced = true; _cameoT0 = Time.GetTicksMsec();
    }
    if (Time.GetTicksMsec() - _cameoT0 < 1500) return;
    var img = GetViewport().GetTexture().GetImage(); int w = img.GetWidth(), h = img.GetHeight(), s = Math.Min(w, h);
    var sq = img.GetRegion(new Rect2I((w - s) / 2, (h - s) / 2, s, s)); sq.Convert(Image.Format.Rgb8);
    sq.SavePng(System.IO.Path.Combine(_cameoDir, id + ".png"));
    sq.Resize(CameoPx, CameoPx, Image.Interpolation.Lanczos); sq.SaveWebp(System.IO.Path.Combine(_cameoDir, id + ".webp"), true, 0.8f);
    GD.Print($"[cameo] {id} from {v.E:0} {v.N:0} +{v.H:0} m at {v.Te:0} {v.Tn:0} +{v.Th:0} m");
    Next();

    void Sheet() { // dev review: the shots in order, 6 by 4 a page (sheet-0.jpg, ...)
      const int T = 240, Cols = 6, Rows = 4;
      for (var p = 0; p * Cols * Rows < _cameos.Count; p++) {
        var sheet = Image.CreateEmpty(T * Cols, T * Rows, false, Image.Format.Rgb8);
        for (var i = p * Cols * Rows; i < Math.Min(_cameos.Count, (p + 1) * Cols * Rows); i++) {
          var f = Image.LoadFromFile(System.IO.Path.Combine(_cameoDir, _cameos[i].Id + ".webp")); f.Convert(Image.Format.Rgb8); f.Resize(T - 4, T - 4);
          var k = i - p * Cols * Rows; sheet.BlitRect(f, new Rect2I(0, 0, T - 4, T - 4), new Vector2I(k % Cols * T + 2, k / Cols * T + 2));
        }
        sheet.SaveJpg(System.IO.Path.Combine(_cameoDir, $"sheet-{p}.jpg"), 0.85f);
      }
      GD.Print("[cameo] sheets: " + string.Join(", ", _cameos.Select((c, i) => $"{i}={c.Id}")));
    }

    void Next() {
      _cameoPlaced = false;
      if (++_cameoNext < _cameos!.Count) { var n = _cameos[_cameoNext].View; _streamer!.LoadAround(n.E, n.N); }
    }
  }
}
