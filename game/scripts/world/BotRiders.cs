using Godot;
using OpenBike.Core.Riders;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The computer riders on the road, drawn from a BotView list each ride frame (Show), after the camera has moved. The nearest
/// WorldDetailLevel.BotRigs within PackRender.FadeStartM get the full rider rig (RiderAvatar, built up front and pooled: a rig takes
/// ~25 ms to build) in their jersey, pedalling at their own crank angle. Every other bot within PackRender.DrawM of the camera is an
/// instance of the rider baked at one of PackRender.Poses crank angles (RiderPoses; one MultiMesh per pose, the jersey painted per
/// instance), shrinking to nothing from FadeStartM to DrawM (PackRender.FadeScale) so none pops; beyond DrawM a bot is not drawn. Bots
/// cast no real shadow (only the human does): each has a blob, so a swap between rig and instance (PickNearest's hysteresis) changes
/// nothing under it. The crank snaps by up to half a pose (22.5 degrees) at a swap. Bots stand where the human would (RideScene.At) at
/// their route progress and lane, the lane eased in (PackRender.Smooth) with a slight yaw into the change; one riding the rider's way the
/// other way (an out-and-back, a U-turn) is drawn between the centreline and the oncoming cars (PackRender.Oncoming). Name tags (a 2D overlay
/// under the HUD) float over the PackRender.Tags nearest within PackRender.TagM, hidden behind the camera. A full rig nearer the camera than the rider fades
/// (PackRender.NearTransparency) when it is near the camera-to-rider line, so a bot on the rider's wheel doesn't hide the rider from the
/// chase camera; a faded rig has no tag. Sits at the scene origin.</summary>
public partial class BotRiders : Node3D {
  static readonly Color[] Jerseys = [new("e63946"), new("3a86ff"), new("2ec27e"), new("ffd23f"), new("b23fd6"), new("f2f2f2"), new("1d2b4f"), new("ff5fa2")];
  /// <summary>A BotView.Jersey's colour: 8 kits, none the human's orange or a ghost's cyan or lilac.</summary>
  public static Color Jersey(int i) => Jerseys[(i % Jerseys.Length + Jerseys.Length) % Jerseys.Length];
  /// <summary>A BotView.Jersey's helmet, one in three each: white, the jersey's colour, black (RiderShader's INSTANCE_CUSTOM.a 0, 0.5, 1).</summary>
  static int HelmetKind(int i) => (i % 3 + 3) % 3;
  static readonly Color Black = new("1d1b1f");
  static Color Helmet(int i) => HelmetKind(i) switch { 0 => RiderAvatar.Helmet, 1 => Jersey(i), _ => Black };

  const int Capacity = 32; // bots drawn (the nearest): instances per pose, and blobs; ponytail: the director keeps at most 24 alive
  const float TagW = 240, HeadM = 2.05f;
  // The fade toward the camera applies only to a rig near the camera-to-rider line, full within LineM of it, none from LineOffM out.
  const double LineM = 0.9, LineOffM = 1.2;
  // between the wheels, 3-5 cm over the road surface (lifted off the track's height: WorldLoader.RideableLift, network edges up to 1.5 cm more)
  static readonly Transform3D BlobAt = new(Basis.Identity, new Vector3(0, WorldLoader.RideableLift + 0.05f, -0.09f));

  const string RiderShader = """
    shader_type spatial;
    // A baked rider (RiderPoses): COLOR.rgb = the part's colour (linear), COLOR.a = 1 on the jersey, painted INSTANCE_CUSTOM.rgb, 0.5 on
    // the helmet, white, the jersey's colour or black by INSTANCE_CUSTOM.a (0, 0.5, 1), 0.25 on the skin and other clothes, 0 on the
    // bike, all as RiderAvatar.Paint: black is the ride's Albedo of 1d1b1f, lift its RiderLift (emission) on all but the bike, as the
    // full rigs'.
    // Flat-shaded: each face lit by its own normal, turned to the side the vertex normals face (the derivatives' handedness is the API's),
    // so the low-poly rider reads faceted.
    uniform vec3 black;
    uniform float lift;
    varying vec3 col;
    varying float lit;
    void vertex() {
      vec3 helmet = INSTANCE_CUSTOM.a < 0.25 ? COLOR.rgb : INSTANCE_CUSTOM.a < 0.75 ? INSTANCE_CUSTOM.rgb : black;
      col = COLOR.a > 0.75 ? INSTANCE_CUSTOM.rgb : COLOR.a > 0.375 ? helmet : COLOR.rgb;
      lit = COLOR.a > 0.125 ? 1.0 : 0.0;
    }
    void fragment() {
      vec3 face = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
      NORMAL = dot(face, NORMAL) < 0.0 ? -face : face;
      ALBEDO = col; ROUGHNESS = 0.7; EMISSION = col * lift * lit;
    }
    """;
  const string BlobShader = """
    shader_type spatial;
    render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
    void fragment() { ALBEDO = vec3(0.0); ALPHA = 0.6 * (1.0 - smoothstep(0.45, 1.0, length(UV * 2.0 - 1.0))); }
    """;

  sealed class Bot {
    public double Lateral, Yaw, Crank; public RiderAvatar? Rig; public float SeenThrough = -1; public bool Drawn, Full, Tagged, TagShown; public int Seen; public Transform3D At;
    public BotView View = null!;
    public string? TagName; public float TagW; // the name as last measured for its tag
  }

  readonly RouteTrack _track; readonly Origin _o;
  readonly Stack<RiderAvatar> _free = new();
  readonly MultiMesh[] _poses = new MultiMesh[PackRender.Poses]; readonly MultiMesh _blobs;
  readonly int[] _count = new int[PackRender.Poses];
  readonly Dictionary<int, Bot> _bots = [];
  Bot[] _order = []; double[] _dist = [], _tagDist = []; bool[] _pick = [];
  RiderAvatar? _warm; int _warmFrames; // one extra rig, see-through for a frame at the start: the first real fade doesn't compile a shader
  readonly Label[] _tags = new Label[PackRender.Tags]; readonly string[] _tagText = new string[PackRender.Tags];
  readonly int[] _near = new int[PackRender.Tags]; readonly Rect2[] _placed = new Rect2[PackRender.Tags];
  readonly int _rigs; int _frame, _fontPx = 17;
  readonly Color[] _kits; // each jersey's Albedo in linear light (the instances' INSTANCE_CUSTOM.rgb)

  /// <param name="rigs">Full rigs (WorldDetailLevel.BotRigs).</param>
  public BotRiders(RouteTrack track, Origin o, int rigs) {
    Name = "BotRiders"; _track = track; _o = o; _rigs = rigs;
    var sw = System.Diagnostics.Stopwatch.StartNew();
    for (var i = 0; i < rigs; i++) { var r = new RiderAvatar { Visible = false }; AddChild(r); _free.Push(r); }
    if (rigs > 0) AddChild(_warm = new RiderAvatar { Visible = false });
    var mat = new ShaderMaterial { Shader = new Shader { Code = RiderShader } };
    mat.SetShaderParameter("black", RiderAvatar.Albedo(Black).SrgbToLinear()); mat.SetShaderParameter("lift", RiderAvatar.Light.RiderLift);
    _kits = [.. Jerseys.Select(c => RiderAvatar.Albedo(c).SrgbToLinear())]; // the ride's light is fixed: once, not per bot per frame
    var baked = RiderPoses.Bake();
    for (var k = 0; k < _poses.Length; k++) {
      _poses[k] = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseCustomData = true, Mesh = baked[k], InstanceCount = Capacity, VisibleInstanceCount = 0 };
      AddChild(new MultiMeshInstance3D { Name = $"Pose{k}", Multimesh = _poses[k], MaterialOverride = mat, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
    }
    _blobs = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = new PlaneMesh { Size = new Vector2(0.7f, 2.0f) }, InstanceCount = Capacity, VisibleInstanceCount = 0 };
    AddChild(new MultiMeshInstance3D { Name = "Blobs", Multimesh = _blobs, MaterialOverride = new ShaderMaterial { Shader = new Shader { Code = BlobShader } },
      CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
    var layer = new CanvasLayer { Layer = 0 }; AddChild(layer); // under the HUD's
    for (var i = 0; i < _tags.Length; i++) {
      var l = _tags[i] = new Label { Theme = Ui.Theme, Visible = false, HorizontalAlignment = HorizontalAlignment.Center, CustomMinimumSize = new Vector2(TagW, 0), MouseFilter = Control.MouseFilterEnum.Ignore };
      l.AddThemeColorOverride("font_outline_color", Ui.Navy);
      layer.AddChild(l);
    }
    GD.Print($"[bots] {rigs} full rigs pooled, {PackRender.Poses} poses baked in {sw.ElapsedMilliseconds} ms");
  }

  public override void _Ready() {
    foreach (var r in _free) foreach (var n in r.FindChildren("*", "MeshInstance3D", true, false)) ((MeshInstance3D)n).CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
    // the tags scale with the viewport, as the HUD does
    var s = GetViewport().GetVisibleRect().Size.Y / 720f; _fontPx = (int)Math.Round(17 * s);
    foreach (var l in _tags) { l.AddThemeFontSizeOverride("font_size", _fontPx); l.AddThemeConstantOverride("outline_size", (int)Math.Round(6 * s)); }
  }

  /// <summary>Draws these bots this frame (dt: the ride frame's seconds). A bot missing from the list is gone (its rig goes back to the pool).</summary>
  /// <param name="rider">Where the rider is: a rig nearer the camera than them fades (PackRender.NearTransparency); null fades none.</param>
  /// <param name="cursor">The rider on the roads: a bot riding their way the other way is drawn clear of the oncoming cars
  /// (PackRender.Oncoming); null: none is.</param>
  public void Show(IReadOnlyList<BotView> views, double dt, Vector3? rider = null, NetworkCursor? cursor = null) {
    if (GetViewport().GetCamera3D() is not { } cam) return;
    var c = cam.GlobalPosition; var n = views.Count; _frame++;
    if (cursor is null) _way.Clear(); else Way(cursor);
    var look = -cam.GlobalBasis.Z; var riderDepth = rider is { } rp ? (rp - c).Dot(look) : double.NegativeInfinity;
    var line = rider is { } rl ? new Vector2(rl.X - c.X, rl.Z - c.Z).Normalized() : Vector2.Zero; // the camera-to-rider line, across the ground
    Prewarm(c, look);
    if (_dist.Length < n) { _order = new Bot[n]; _dist = new double[n]; _tagDist = new double[n]; _pick = new bool[n]; }
    for (var i = 0; i < n; i++) {
      var v = views[i]; var at = _track.Sample(v.ProgressM);
      var y = _way.Count > 0 && PackRender.Oncoming(at.RoadId, at.Dir, _way) ? PackRender.OncomingLeftM(v.LateralM) : v.LateralM;
      if (!_bots.TryGetValue(v.Id, out var b)) _bots[v.Id] = b = new Bot { Lateral = y, Crank = PackRender.PhaseFor(v.Id) };
      var lat = PackRender.Smooth(b.Lateral, y, PackRender.LateralK, dt);
      b.Yaw = PackRender.Smooth(b.Yaw, PackRender.YawInto(dt > 0 ? (lat - b.Lateral) / dt : 0, v.SpeedMps), PackRender.LateralK, dt);
      b.Lateral = lat; b.Crank = PackRender.Advance(b.Crank, v.CadenceRpm, dt); b.View = v; b.Seen = _frame;
      b.At = RideScene.At(at, _track.GradeAheadPct(v.ProgressM), lat, _o, b.Yaw);
      _order[i] = b; _dist[i] = b.At.Origin.DistanceTo(c); _pick[i] = b.Drawn;
    }
    foreach (var (id, b) in _bots) if (b.Seen != _frame) { Release(b); _bots.Remove(id); }

    var dist = _dist.AsSpan(0, n); var pick = _pick.AsSpan(0, n);
    PackRender.PickNearest(dist, pick, Capacity); // drawn: the nearest within DrawM, as many as fit
    for (var i = 0; i < n; i++) { _order[i].Drawn = pick[i]; pick[i] = _order[i].Full; }
    PackRender.PickNearest(dist, pick, _rigs, maxM: PackRender.FadeStartM); // full rigs: the nearest, short of the fade
    for (var i = 0; i < n; i++) if (!(_order[i].Full = pick[i] && _order[i].Drawn)) Release(_order[i]); // free the rigs first, then hand them out
    Array.Clear(_count); var blobs = 0;
    for (var i = 0; i < n; i++) {
      var b = _order[i];
      if (!b.Drawn) continue;
      var s = (float)PackRender.FadeScale(_dist[i]); var at = s < 1 ? b.At.ScaledLocal(new Vector3(s, s, s)) : b.At;
      if (b.Full) {
        if (b.Rig is null) { b.Rig = _free.Pop(); b.Rig.SetJersey(Jersey(b.View.Jersey)); b.Rig.SetHelmet(Helmet(b.View.Jersey)); b.Rig.Visible = true; b.SeenThrough = -1; }
        b.Rig.Transform = at; b.Rig.Pose(b.Crank, b.View.SpeedMps, dt);
        // On the rider's wheel it sits between the camera and the rider: see through it (nearer the camera, and near the line to the rider).
        var o = b.At.Origin; var side = Math.Abs((o.X - c.X) * line.Y - (o.Z - c.Z) * line.X);
        var see = (float)(Math.Round(PackRender.NearTransparency(riderDepth - (o - c).Dot(look)) * Math.Clamp((LineOffM - side) / (LineOffM - LineM), 0, 1) * 20) / 20);
        if (see != b.SeenThrough) { b.SeenThrough = see; b.Rig.SeeThrough(see); }
      } else {
        var p = PackRender.PoseFor(b.Crank);
        _poses[p].SetInstanceTransform(_count[p], at);
        _poses[p].SetInstanceCustomData(_count[p]++, _kits[(b.View.Jersey % _kits.Length + _kits.Length) % _kits.Length] with { A = HelmetKind(b.View.Jersey) * .5f });
      }
      _blobs.SetInstanceTransform(blobs++, at * BlobAt);
    }
    for (var k = 0; k < _poses.Length; k++) _poses[k].VisibleInstanceCount = _count[k];
    _blobs.VisibleInstanceCount = blobs;
    Tags(cam, n);
  }

  // The nearest few get their name over their head, nearest first, fading out toward TagM; one that would overlap a nearer one's is left
  // out. Both with hysteresis, so tags don't flicker: a shown tag counts as SwapHysteresisM nearer, and a hidden one needs half a tag's
  // height clear all round to come back.
  void Tags(Camera3D cam, int n) {
    for (var i = 0; i < n; i++) { _pick[i] = _order[i].Tagged; _tagDist[i] = _order[i].SeenThrough > 0 ? double.NaN : _dist[i]; } // a faded rig: no tag
    PackRender.PickNearest(_tagDist.AsSpan(0, n), _pick.AsSpan(0, n), PackRender.Tags, maxM: PackRender.TagM);
    var m = 0;
    for (var i = 0; i < n; i++) { // the tagged, nearest first
      if (!(_order[i].Tagged = _pick[i])) { _order[i].TagShown = false; continue; }
      var j = m++;
      for (; j > 0 && TagKey(_near[j - 1]) > TagKey(i); j--) _near[j] = _near[j - 1];
      _near[j] = i;
    }
    var t = 0; var h = _tags[0].Size.Y;
    for (var q = 0; q < m; q++) {
      var b = _order[_near[q]]; var shown = b.TagShown; b.TagShown = false;
      var head = b.At * new Vector3(0, HeadM, 0);
      if (cam.IsPositionBehind(head)) continue;
      if (b.TagName != b.View.Name) { b.TagName = b.View.Name; b.TagW = Ui.Theme.DefaultFont.GetStringSize(b.TagName, fontSize: _fontPx).X; }
      var at = cam.UnprojectPosition(head); var box = new Rect2(at.X - b.TagW / 2, at.Y - h, b.TagW, h); var test = shown ? box : box.Grow(h / 2);
      var clear = true; for (var k = 0; k < t && clear; k++) clear = !_placed[k].Intersects(test);
      if (!clear) continue;
      var l = _tags[t]; _placed[t] = box; b.TagShown = true;
      if (_tagText[t] != b.TagName) l.Text = _tagText[t] = b.TagName;
      l.Position = new Vector2(at.X - TagW / 2, at.Y - h);
      l.Modulate = new Color(1, 1, 1, (float)Math.Clamp((PackRender.TagM - _dist[_near[q]]) / 20, 0, 1));
      l.Visible = true; t++;
    }
    for (; t < _tags.Length; t++) _tags[t].Visible = false;
  }

  double TagKey(int i) => _dist[i] - (_order[i].TagShown ? PackRender.SwapHysteresisM : 0);

  // The rider's way ahead, over the draw distance from anywhere on their edge: worked out again only when their edge, direction or pick
  // at the next junction changes (as RiderTraffic's), so steady riding allocates nothing.
  readonly List<(GraphEdge Edge, int Dir)> _way = []; string? _wayEdge; int _wayDir; (TurnChoice, string)? _wayPick;
  void Way(NetworkCursor cursor) {
    if (_way.Count > 0 && cursor.EdgeId == _wayEdge && cursor.Dir == _wayDir && cursor.Chosen == _wayPick) return;
    (_wayEdge, _wayDir, _wayPick) = (cursor.EdgeId, cursor.Dir, cursor.Chosen);
    cursor.EdgesAhead(PackRender.DrawM + _track.Graph.Edges[cursor.EdgeId].LengthM, _way);
  }

  void Release(Bot b) {
    b.SeenThrough = -1; // an instance is never faded
    if (b.Rig is not { } r) return;
    r.Visible = false; _free.Push(r); b.Rig = null;
  }

  // The first frame: a tiny see-through rider 3 m in front of the camera, so the see-through shader is compiled now (during the start's
  // loading hitch) rather than when the first bot comes onto the rider's wheel; the next frame it goes.
  void Prewarm(Vector3 c, Vector3 look) {
    if (_warm is null) return;
    if (_warmFrames++ == 0) { _warm.SeeThrough(0.5f); _warm.Visible = true; _warm.Transform = new Transform3D(Basis.Identity.Scaled(Vector3.One * 0.01f), c + look * 3); }
    else { _warm.QueueFree(); _warm = null; }
  }

  /// <summary>Dev (--bots-shot n): n made-up bots round the rider at route progress riderM, for shots and --perf. Past 18, up to six ride
  /// in pairs beside and just ahead of the rider, in the two lanes right of the rider's (the third ahead on the inside swings over to the
  /// rider's lane now and then); then three ride behind, and the rest in a line every 40 m ahead (the 15th of them in and out of DrawM).
  /// Each surges back and forth a little.</summary>
  public static void Fake(List<BotView> into, int n, double riderM, double riderMps, double t) {
    into.Clear();
    var g = Math.Clamp(n - 18, 0, 6);
    for (var i = 0; i < n; i++) {
      double off, lane, amp = i < g ? 0.4 : 6, w = 0.25 + 0.05 * (i % 5);
      if (i < g) { off = -1 + 2.8 * (i / 2); lane = i % 2 == 0 ? 0.75 : 0; if (i == 4 && (int)(t / 6) % 2 == 1) lane = 1.5; }
      else if (i < g + 3) { off = -14 - 16 * (i - g); lane = i % 2 == 0 ? 1.5 : 0.75; }
      else { off = 30 + 40 * (i - g - 3); lane = 1.5; }
      into.Add(new BotView(i, FakeNames[i % FakeNames.Length], i, riderM + off + amp * Math.Sin(w * t + i), lane,
        Math.Max(0, riderMps + amp * w * Math.Cos(w * t + i)), 82 + 4 * (i % 4), 2.5 + 0.1 * (i % 8), "ride"));
    }
  }
  static readonly string[] FakeNames = Enumerable.Range(0, 32).Select(i => $"{"Ada Bea Cal Dev Eli Fen Gus Hal Ivy Jo Kit Lou".Split(' ')[i % 12]} {(char)('A' + i * 7 % 26)}.").ToArray();
}
