using Godot;

namespace OpenBike.World;

/// <summary>London at night (1.5): the shaders' night_darkness global (lit office and home windows in building_london, frontages'
/// flats and shop windows, the landmarks' floodlit wash in landmark_stone and rich_finish), the lamps' glass glowing, warm ground
/// floodlights on the landmarks and lamp pools on the road near the camera (pools of real lights handed to the nearest), a halo round
/// every lamp further off, Harrods' bulbs outlining its facade, Big Ben's dials and a share of the Palace's rooms lit, the signals'
/// lit lenses. Darkness 0 (day): the global is 0, no light or bulb is made and nothing runs.
/// Hooks: RideScene adds one; AssetLibrary.Load (Backlit: posters, lantern glazing) and StreetKit.TintedMat register glows (Glow); HeritageDressing and
/// PalaceDressing register the landmarks (Landmark); SceneryBuilder.Furniture registers lamp heads (Lamp).</summary>
public partial class NightLights : Node3D {

  /// <summary>dev --night: Darkness 1 whatever the setting (try with --look-tweak's dark sky).</summary>
  static readonly bool Forced = OS.GetCmdlineUserArgs().Contains("--night");
  static float Current() => Forced ? 1f : App.I is { } app ? LightsOn(OpenBike.Core.World.LightRig.Of(app.Settings).Darkness) : 0f;

  /// <summary>The lights' share of the sky's darkness (LightRig.Darkness): off up to 0.3, so golden hour (0.15) and grey days (up to 0.1
  /// plus) keep 1.4's day look and cost; sunrise 0.29, sunset 0.36, night 1.</summary>
  internal static float LightsOn(float darkness) => darkness <= 0.3f ? 0f : Math.Min(1f, (darkness - 0.3f) / 0.7f);

  const int Spots = 24, Pools = 24;             // the real lights: landmark floodlights and lamp pools near the camera
  const float SpotNearM = 380, PoolNearM = 140; // how far from the camera they are handed out
  static readonly Color Warm = new(1f, 0.74f, 0.46f), Sodium = new(1f, 0.80f, 0.56f);

  static readonly object Gate = new();
  static readonly List<(GodotObject Mat, float Day, float Night)> Glows = []; // energy: Day + Night x darkness
  static readonly List<(string Name, Aabb Box, Node3D Node)> Landmarks = [];
  static readonly Dictionary<(int, int), List<Vector3>> LampCells = [];
  static readonly HashSet<(int, int, int)> LampKeys = [];
  const float LampCellM = 100;

  /// <summary>An emissive material (<paramref name="m"/>: a BaseMaterial3D, or street_prop's ShaderMaterial, made from
  /// <paramref name="source"/>): brighter at night, by its name (Boost) or as Backlit set it. Any thread.</summary>
  internal static void Glow(Material? m, BaseMaterial3D source) {
    var day = source.EmissionEnabled ? source.EmissionEnergyMultiplier : 0;
    var night = source.HasMeta(NightMeta) ? (float)source.GetMeta(NightMeta) : day * Boost(source.ResourceName);
    if (m is null || night <= 0 || source.EmissionTexture is not null && m is not BaseMaterial3D) return; // street_prop has no emission texture
    lock (Gate) Glows.Add((m, day, night));
  }

  const string NightMeta = "night_glow";

  /// <summary>Lit from within at night, dark by day (emission on at energy 0; NightLights drives the energy as the darkness changes):
  /// a backlit poster (the bus shelters' and the street's Street Poster, its picture as its emission), and a lamp or lantern model's
  /// plain glazing (the Mall's and Whitehall's lanterns, the Westminster columns), warm. Call before the material is set.</summary>
  internal static void Backlit(BaseMaterial3D m, string model) {
    if (m.ResourceName == "Street Poster" && m.AlbedoTexture is not null) {
      m.EmissionEnabled = true; m.EmissionTexture = m.AlbedoTexture; m.Emission = Colors.White; m.EmissionEnergyMultiplier = 0;
      m.SetMeta(NightMeta, 0.55f);
    } else if ((model.Contains("lamp") || model.Contains("lantern")) && !m.EmissionEnabled && m.ResourceName.Contains("Glazing")) {
      m.EmissionEnabled = true; m.Emission = new Color(1f, 0.78f, 0.5f); m.EmissionEnergyMultiplier = 0;
      m.SetMeta(NightMeta, 4.5f);
    }
  }

  /// <summary>How much brighter an emissive material glows at night, by its name: a lamp's glass (the kit's Lamp Glass, a lantern, a
  /// globe or bulb) 1 + 12 times its day glow, a Belisha beacon 1 + 4, an advertising screen (bus shelters, street screens) 1 + 1.5;
  /// 0: left alone.</summary>
  internal static float Boost(string? name) => name?.ToLowerInvariant() is not { } n ? 0
    : n.Contains("lamp") || n.Contains("lantern") || n.Contains("bulb") || n.Contains("globe") ? 12 : n.Contains("beacon") ? 4 : n.Contains("screen") ? 1.5f : 0;

  /// <summary>A landmark model, placed (its world box from its meshes): floodlit at night. Any thread.</summary>
  internal static void Landmark(string name, Node3D node, IEnumerable<MeshInstance3D> meshes) {
    Aabb? box = null;
    foreach (var m in meshes) { var b = HeritageDressing.WorldXf(m) * m.GetAabb(); box = box is { } a ? a.Merge(b) : b; }
    if (box is { } w) lock (Gate) { Landmarks.RemoveAll(l => !IsInstanceValid(l.Node)); Landmarks.Add((name, w, node)); } // a past ride's go
  }

  /// <summary>A lamp's head (world position, the light under the lantern): a pool of light at night when near. Any thread.</summary>
  internal static void Lamp(Vector3 head) {
    lock (Gate) {
      if (!LampKeys.Add(((int)MathF.Round(head.X * 2), (int)MathF.Round(head.Y * 2), (int)MathF.Round(head.Z * 2)))) return;
      var c = ((int)MathF.Floor(head.X / LampCellM), (int)MathF.Floor(head.Z / LampCellM));
      if (!LampCells.TryGetValue(c, out var l)) LampCells[c] = l = [];
      l.Add(head);
    }
  }

  static readonly Dictionary<(int, int, int), (ArrayMesh Mesh, Transform3D Xf)> Signals = [];

  /// <summary>A traffic signal pole or mast placed (its kit mesh and transform, local): its lit lenses glow at night. Any thread.</summary>
  internal static void Signal(ArrayMesh mesh, Transform3D xf) {
    lock (Gate) Signals[((int)MathF.Round(xf.Origin.X * 4), (int)MathF.Round(xf.Origin.Y * 4), (int)MathF.Round(xf.Origin.Z * 4))] = (mesh, xf);
  }

  // A signal model's lit lenses in its own frame (the green aspect, the Puffin's red figure): faces whose vertex colours are the lit
  // swatches (street_signals.py), clustered into discs. Read once per model from the arrays the kit keeps (no read back).
  static readonly Dictionary<ArrayMesh, List<(Vector3 P, Vector3 N, bool Red)>> LensCache = [];
  static List<(Vector3 P, Vector3 N, bool Red)> Lenses(ArrayMesh mesh) {
    if (LensCache.TryGetValue(mesh, out var known)) return known;
    var found = new List<(Vector3 Sum, Vector3 N, int K, bool Red)>();
    foreach (var a in AssetLibrary.Surfaces(mesh)) {
      if (a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil) continue;
      var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array(); var c = a[(int)Mesh.ArrayType.Color].AsColorArray();
      var idx = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [.. Enumerable.Range(0, v.Length)] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
      static int Kind(Color x) => x.G > 0.35f && x.G > 2.5f * x.R && x.G > 2f * x.B ? 1 : x.R > 0.45f && x.R > 5 * x.G ? 2 : 0;
      for (var t = 0; t + 2 < idx.Length; t += 3) {
        var k = Kind(c[idx[t]]); if (k == 0 || Kind(c[idx[t + 1]]) != k || Kind(c[idx[t + 2]]) != k) continue;
        var (p0, p1, p2) = (v[idx[t]], v[idx[t + 1]], v[idx[t + 2]]);
        var n = (p2 - p0).Cross(p1 - p0); if (n.LengthSquared() < 1e-10f) continue; n = n.Normalized(); // outward (clockwise front faces)
        var ctr = (p0 + p1 + p2) / 3;
        var j = found.FindIndex(f => f.Red == (k == 2) && f.N.Dot(n) > 0.9f && (f.Sum / f.K).DistanceTo(ctr) < 0.16f);
        if (j < 0) found.Add((ctr, n, 1, k == 2)); else found[j] = (found[j].Sum + ctr, found[j].N, found[j].K + 1, found[j].Red);
      }
    }
    return LensCache[mesh] = [.. found.Select(f => (f.Sum / f.K, f.N, f.Red))];
  }

  float _dark = -1, _wait; int _glowsDone, _handouts;
  Vector3? _signalsAt; MultiMeshInstance3D? _green, _red; int _signalSays;
  readonly List<SpotLight3D> _spots = []; readonly List<OmniLight3D> _pools = [];
  readonly Dictionary<Node3D, GeometryInstance3D> _bulbs = []; // a landmark's night extras (Harrods' bulbs, Big Ben's dials, the Palace's rooms)

  static int _alive; // the menu flyover's and a ride's can overlap: the last to leave puts the day back

  /// <summary>The darkness now (0 by day): a vehicle's lamps are made only when it is above 0.</summary>
  internal static float Dark => _alive > 0 ? _now : Current();
  static float _now;

  // A vehicle's lamps: two headlamps and two tail lamps, emissive (no light), shared meshes and materials.
  static readonly Lazy<(SphereMesh Mesh, StandardMaterial3D Head, StandardMaterial3D Tail)> lamp = new(() => (
    new SphereMesh { Radius = 0.5f, Height = 1f, RadialSegments = 8, Rings = 4 },
    new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, AlbedoColor = new Color(1f, 0.97f, 0.88f), EmissionEnabled = true, Emission = new Color(1f, 0.93f, 0.78f), EmissionEnergyMultiplier = 6 },
    new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, AlbedoColor = new Color(0.9f, 0.05f, 0.03f), EmissionEnabled = true, Emission = new Color(1f, 0.04f, 0.02f), EmissionEnergyMultiplier = 4 }));

  /// <summary>A vehicle's head and tail lamps, a node under it: <paramref name="box"/> is its parts' box in its own frame (+Z forward).
  /// Call only at night (Dark > 0).</summary>
  internal static Node3D CarLamps(Aabb box) {
    var (mesh, head, tail) = lamp.Value;
    var n = new Node3D { Name = "Lamps" };
    var r = box.Size.X * 0.06f; var y = box.Position.Y + box.Size.Y * 0.32f; var cx = box.GetCenter().X; var sx = box.Size.X * 0.34f;
    foreach (var (z, mat, flat) in new[] { (box.End.Z, head, 0.45f), (box.Position.Z, tail, 0.35f) })
      foreach (var s in new[] { -1, 1 })
        n.AddChild(new MeshInstance3D { Mesh = mesh, MaterialOverride = mat, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
          Position = new Vector3(cx + s * sx, y, z), Scale = new Vector3(r * 2.2f, r * 1.3f, r * flat * 2) });
    return n;
  }

  /// <summary>Headlight beams for the few vehicles nearest <paramref name="cam"/>: (its transform, its box) each; the pool's lights
  /// are made under <paramref name="parent"/> as needed and reused.</summary>
  internal static void Headlights(Node parent, List<SpotLight3D> pool, List<(Transform3D Xf, Aabb Box)> cars, Vector3 cam, int most = 6) {
    var d = Dark;
    cars.Sort((a, b) => a.Xf.Origin.DistanceSquaredTo(cam).CompareTo(b.Xf.Origin.DistanceSquaredTo(cam)));
    for (var i = 0; i < most; i++) {
      if (i >= cars.Count) { if (i < pool.Count) { pool[i].Visible = false; } continue; }
      if (i >= pool.Count) { var s = new SpotLight3D { ShadowEnabled = false, LightColor = new Color(1f, 0.94f, 0.82f), SpotAngle = 28, SpotRange = 32, SpotAttenuation = 0.8f, LightSpecular = 0.4f }; parent.AddChild(s); pool.Add(s); }
      var (xf, box) = cars[i]; var spot = pool[i];
      var front = xf * new Vector3(box.GetCenter().X, box.Position.Y + box.Size.Y * 0.32f, box.End.Z);
      var fwd = xf.Basis.Z.Normalized();
      spot.Visible = true;
      spot.GlobalTransform = new Transform3D(Basis.LookingAt(fwd + Vector3.Down * 0.12f, Vector3.Up), front);
      spot.LightEnergy = 5f * d * (1 - Mathf.SmoothStep(120f, 180f, xf.Origin.DistanceTo(cam)));
    }
  }

  public override void _Ready() { Name = "NightLights"; _alive++; Apply(Current()); }

  public override void _ExitTree() {
    if (--_alive > 0) return;
    RenderingServer.GlobalShaderParameterSet("night_darkness", 0f);
    lock (Gate) foreach (var (m, e, _) in Glows) SetGlow(m, e);
    _glowsDone = 0;
  }

  public override void _Process(double delta) {
    if ((_wait -= (float)delta) > 0) return;
    _wait = 0.4f;
    var d = Current();
    if (!d.Equals(_dark)) Apply(d);
    if (d <= 0) return;
    RenderingServer.GlobalShaderParameterSet("night_darkness", d); // again: the menu flyover's, leaving as a ride starts, zeroes it
    lock (Gate) for (; _glowsDone < Glows.Count; _glowsDone++) SetGlow(Glows[_glowsDone].Mat, Glows[_glowsDone].Day + Glows[_glowsDone].Night * d);
    if (GetViewport().GetCamera3D() is not { } cam) return;
    var at = cam.GlobalPosition;
    HandOut(at, d);
    if (_signalsAt is not { } s || s.DistanceTo(at) > 60) { SignalGlow(at); Halos(at); }
    ((StandardMaterial3D)_halos!.MaterialOverride).AlbedoColor = Sodium * (1.1f * d);
  }

  // Every lamp's glow within HaloM: a soft warm halo round its lantern (an additive billboard, one MultiMesh), fading in from 25 m out
  // where the pools stop carrying it, so a row of lamps reads on down a street (The Mall's, and the far LOD's small glass); remade as
  // the camera moves on 60 m, with the signals.
  const float HaloM = 700;
  void Halos(Vector3 at) {
    var xfs = new List<Transform3D>();
    lock (Gate) {
      var c0 = ((int)MathF.Floor(at.X / LampCellM), (int)MathF.Floor(at.Z / LampCellM)); var r = (int)(HaloM / LampCellM) + 1;
      for (var i = -r; i <= r; i++) for (var j = -r; j <= r; j++)
        if (LampCells.TryGetValue((c0.Item1 + i, c0.Item2 + j), out var l))
          foreach (var p in l) if (p.DistanceTo(at) < HaloM) xfs.Add(new Transform3D(Basis.Identity, p + Vector3.Down * 0.8f));
    }
    _halos ??= MakeHalos();
    _halos.Visible = true;
    _halos.Multimesh.InstanceCount = xfs.Count;
    for (var i = 0; i < xfs.Count; i++) _halos.Multimesh.SetInstanceTransform(i, xfs[i]);
  }

  MultiMeshInstance3D? _halos;
  MultiMeshInstance3D MakeHalos() {
    var glow = new GradientTexture2D { Width = 64, Height = 64, Fill = GradientTexture2D.FillEnum.Radial, FillFrom = new Vector2(0.5f, 0.5f), FillTo = new Vector2(0.5f, 0f),
      Gradient = new Gradient { Offsets = [0f, 0.4f, 1f], Colors = [Colors.White, new Color(1, 1, 1, 0.55f), new Color(0, 0, 0, 0)] } };
    var node = new MultiMeshInstance3D { Name = "LampHalos", CastShadow = GeometryInstance3D.ShadowCastingSetting.Off, VisibilityRangeEnd = HaloM,
      Multimesh = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = new QuadMesh { Size = new Vector2(3.2f, 3.2f) } },
      MaterialOverride = new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, BillboardMode = BaseMaterial3D.BillboardModeEnum.Enabled,
        Transparency = BaseMaterial3D.TransparencyEnum.Alpha, BlendMode = BaseMaterial3D.BlendModeEnum.Add, AlbedoTexture = glow, AlbedoColor = Sodium * 1.1f,
        DistanceFadeMode = BaseMaterial3D.DistanceFadeModeEnum.PixelAlpha, DistanceFadeMinDistance = 12, DistanceFadeMaxDistance = 25, DisableFog = true } };
    AddChild(node);
    return node;
  }

  // The signals' lit lenses within 350 m: two MultiMeshes of thin emissive discs (green aspects, red Puffin figures), remade as the
  // camera moves on 60 m.
  void SignalGlow(Vector3 at) {
    _signalsAt = at;
    var green = new List<Transform3D>(); var red = new List<Transform3D>();
    List<(ArrayMesh Mesh, Transform3D Xf)> near;
    lock (Gate) near = [.. Signals.Values.Where(x => x.Xf.Origin.DistanceTo(at) < 350)];
    foreach (var (mesh, xf) in near)
      foreach (var (p, n, isRed) in Lenses(mesh)) {
        var wn = (xf.Basis * n).Normalized();
        var b = Basis.LookingAt(wn, Math.Abs(wn.Y) > 0.95f ? Vector3.Forward : Vector3.Up).Scaled(new Vector3(0.2f, 0.2f, 0.02f));
        (isRed ? red : green).Add(new Transform3D(b, xf * p + wn * 0.012f));
      }
    if (near.Count > 0 && _signalSays++ < 3) GD.Print($"[night] signals: {near.Count} near, {green.Count} green and {red.Count} red lenses");
    _green = Discs(_green, green, new Color(0.35f, 1f, 0.5f), "SignalGreen");
    _red = Discs(_red, red, new Color(1f, 0.2f, 0.1f), "SignalRed");
  }

  MultiMeshInstance3D Discs(MultiMeshInstance3D? node, List<Transform3D> xfs, Color glow, string name) {
    if (node is null) {
      node = new MultiMeshInstance3D { Name = name, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off, VisibilityRangeEnd = 400,
        Multimesh = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = lamp.Value.Mesh },
        MaterialOverride = new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, AlbedoColor = glow, EmissionEnabled = true, Emission = glow, EmissionEnergyMultiplier = 3 } };
      AddChild(node);
    }
    node.Visible = true;
    node.Multimesh.InstanceCount = xfs.Count;
    for (var i = 0; i < xfs.Count; i++) node.Multimesh.SetInstanceTransform(i, xfs[i]);
    return node;
  }

  void Apply(float d) {
    _dark = _now = d;
    RenderingServer.GlobalShaderParameterSet("night_darkness", d);
    lock (Gate) foreach (var (m, e, n) in Glows) SetGlow(m, e + n * d);
    lock (Gate) _glowsDone = Glows.Count;
    if (lamp.IsValueCreated) { lamp.Value.Head.EmissionEnergyMultiplier = 6 * d; lamp.Value.Tail.EmissionEnergyMultiplier = 4 * d; }
    if (d <= 0) {
      foreach (var s in _spots) s.Visible = false;
      foreach (var p in _pools) p.Visible = false;
      foreach (var b in _bulbs.Values) b.Visible = false;
      if (_green is not null) _green.Visible = false;
      if (_red is not null) _red.Visible = false;
      if (_halos is not null) _halos.Visible = false;
      _signalsAt = null;
    }
  }

  static void SetGlow(GodotObject m, float e) {
    if (!IsInstanceValid(m)) return;
    if (m is BaseMaterial3D b) b.EmissionEnergyMultiplier = e;
    else if (m is ShaderMaterial s) s.SetShaderParameter("emission_energy", e);
  }

  // The floodlights round a landmark: on the ground a few metres out from its box, every ~14 m round it (at most 12), each aimed up
  // at the facade. ponytail: the box is axis-aligned, so a skewed footprint's lights stand off its corners; a per-model rig if one reads wrong.
  static IEnumerable<(Vector3 From, Vector3 To)> Floods(Aabb box) {
    var h = box.Size.Y; var y = box.Position.Y + 0.25f;
    var lo = box.Position; var hi = box.End;
    var per = 2 * (box.Size.X + box.Size.Z);
    var n = Math.Clamp((int)(per / 14), 4, 12);
    for (var i = 0; i < n; i++) {
      var t = (i + 0.5f) / n * per; Vector3 p, inward;
      if (t < box.Size.X) { p = new(lo.X + t, y, lo.Z); inward = Vector3.Back; }
      else if ((t -= box.Size.X) < box.Size.Z) { p = new(hi.X, y, lo.Z + t); inward = Vector3.Left; }
      else if ((t -= box.Size.Z) < box.Size.X) { p = new(hi.X - t, y, hi.Z); inward = Vector3.Forward; }
      else { t -= box.Size.X; p = new(lo.X, y, hi.Z - t); inward = Vector3.Right; }
      var from = p - inward * 3.5f;
      yield return (from, p + inward * 2f + Vector3.Up * Math.Min(h * 0.55f, 24f));
    }
  }

  void HandOut(Vector3 at, float d) {
    List<(float D, Vector3 From, Vector3 To, float H)> floods = [];
    List<(float D, Vector3 P)> lamps = [];
    List<(string, Node3D)> extras = [];
    lock (Gate) {
      Landmarks.RemoveAll(l => !IsInstanceValid(l.Node)); // a past ride's
      foreach (var (name, box, node) in Landmarks) {
        if (!node.IsInsideTree() || !node.IsVisibleInTree()) continue;
        if (name is "harrods" or "palace-of-westminster" or "buckingham-palace") extras.Add((name, node));
        var c = box.GetCenter(); var r = box.Size.Length() / 2;
        if (new Vector2(c.X - at.X, c.Z - at.Z).Length() - r > SpotNearM) continue;
        foreach (var (from, to) in Floods(box)) floods.Add((new Vector2(from.X - at.X, from.Z - at.Z).Length(), from, to, box.Size.Y));
      }
      var c0 = ((int)MathF.Floor(at.X / LampCellM), (int)MathF.Floor(at.Z / LampCellM));
      for (var i = -2; i <= 2; i++) for (var j = -2; j <= 2; j++)
        if (LampCells.TryGetValue((c0.Item1 + i, c0.Item2 + j), out var l))
          foreach (var p in l) { var dd = p.DistanceTo(at); if (dd < PoolNearM) lamps.Add((dd, p)); }
    }
    // each built the first time it is near: Harrods' bulbs, Big Ben's dials, the Palace's lit rooms
    foreach (var (name, h) in extras)
      if (!_bulbs.ContainsKey(h) && h.GlobalPosition.DistanceTo(at) < (name == "harrods" ? 1400 : 4000))
        _bulbs[h] = name == "harrods" ? Bulbs(h) : name == "buckingham-palace" ? Panes(h) : Dials(h);
    foreach (var b in _bulbs) {
      if (!IsInstanceValid(b.Key)) { b.Value.QueueFree(); _bulbs.Remove(b.Key); break; }
      b.Value.Visible = true;
      if (b.Value is MultiMeshInstance3D bulbs) ((StandardMaterial3D)bulbs.MaterialOverride).EmissionEnergyMultiplier = 3.2f * d;
    }

    if (++_handouts is 1 or 3 or 8) { lock (Gate) GD.Print($"[night] darkness {d}: {Glows.Count} lamp glasses, {Landmarks.Count} landmarks, {LampCells.Values.Sum(l => l.Count)} lamps; near: {floods.Count} floodlights, {lamps.Count} lamps"); }
    floods.Sort((a, b) => a.D.CompareTo(b.D));
    for (var i = 0; i < Spots; i++) {
      if (i >= floods.Count) { if (i < _spots.Count) { _spots[i].Visible = false; } continue; }
      if (i >= _spots.Count) { var s = new SpotLight3D { ShadowEnabled = false, LightColor = Warm, SpotAngle = 38, SpotAttenuation = 0.6f, LightSpecular = 0.2f, DistanceFadeEnabled = true, DistanceFadeBegin = SpotNearM * 0.8f, DistanceFadeLength = SpotNearM * 0.2f }; AddChild(s); _spots.Add(s); }
      var (dist, from, to, h) = floods[i]; var spot = _spots[i];
      spot.Visible = true;
      spot.GlobalPosition = from;
      if (!from.IsEqualApprox(to)) spot.LookAt(to, Vector3.Up.Cross(to - from).LengthSquared() < 1e-4f ? Vector3.Forward : Vector3.Up);
      spot.SpotRange = from.DistanceTo(to) * 1.4f + h * 0.5f + 6;
      spot.LightEnergy = 4.5f * d * (1 - Mathf.SmoothStep(SpotNearM * 0.75f, SpotNearM, dist));
    }

    lamps.Sort((a, b) => a.D.CompareTo(b.D));
    for (var i = 0; i < Pools; i++) {
      if (i >= lamps.Count) { if (i < _pools.Count) { _pools[i].Visible = false; } continue; }
      if (i >= _pools.Count) { var o = new OmniLight3D { ShadowEnabled = false, LightColor = Sodium, OmniRange = 19, OmniAttenuation = 1.1f, LightSpecular = 0.3f }; AddChild(o); _pools.Add(o); }
      var (dist, p) = lamps[i]; var pool = _pools[i];
      pool.Visible = true;
      pool.GlobalPosition = p;
      pool.LightEnergy = 8f * d * (1 - Mathf.SmoothStep(PoolNearM * 0.7f, PoolNearM, dist));
    }
  }

  // Harrods' festive bulbs: small emissive bulbs every ~0.55 m along the model's creases (cornices, window heads and jambs, the
  // roofline and the dome's ribs) above the shopfronts, one MultiMesh, no lights. Built once, the first night it is near.
  MultiMeshInstance3D Bulbs(Node3D model) {
    var foot = model.GlobalPosition.Y;
    var edges = new Dictionary<(Vector3I, Vector3I), (Vector3 A, Vector3 B, List<Vector3> N)>();
    static Vector3I Q(Vector3 v) => new((int)MathF.Round(v.X * 50), (int)MathF.Round(v.Y * 50), (int)MathF.Round(v.Z * 50));
    foreach (var (p0, p1, p2, n, _, mat) in Tris(model)) {
      if (mat.Contains("glass") || mat.Contains("glazing") || mat.Contains("window")) continue;
      foreach (var (x, y) in new[] { (p0, p1), (p1, p2), (p2, p0) }) {
        var (qa, qb) = (Q(x), Q(y)); var key = qa.X < qb.X || qa.X == qb.X && (qa.Y < qb.Y || qa.Y == qb.Y && qa.Z <= qb.Z) ? (qa, qb) : (qb, qa);
        if (!edges.TryGetValue(key, out var e)) edges[key] = e = (x, y, []);
        e.N.Add(n);
      }
    }
    var spots = new HashSet<Vector3I>(); var xfs = new List<Transform3D>();
    foreach (var (a, b, ns) in edges.Values) {
      var len = a.DistanceTo(b); if (len < 0.5f) continue;
      if (Math.Min(a.Y, b.Y) < foot + 4.2f) continue; // above the shopfronts' awnings
      var dir = (b - a) / len;
      if (Math.Abs(dir.Y) > 0.08f && Math.Abs(dir.Y) < 0.97f) continue; // level runs and uprights only
      var crease = ns.Count == 1 || ns.Any(x => ns.Any(y => x.Dot(y) < 0.6f)); if (!crease) continue;
      var wall = ns.Where(x => Math.Abs(x.Y) < 0.4f).ToList(); if (wall.Count == 0) continue;
      var outward = wall.Aggregate(Vector3.Zero, (s, x) => s + x).Normalized() * 0.07f;
      for (var f = 0.25f; f < len; f += 0.55f) {
        var p = a + dir * f + outward;
        if (!spots.Add(new Vector3I((int)MathF.Round(p.X / 0.35f), (int)MathF.Round(p.Y / 0.35f), (int)MathF.Round(p.Z / 0.35f)))) continue;
        xfs.Add(new Transform3D(Basis.Identity, p));
      }
    }
    if (xfs.Count > 30000) xfs = [.. xfs.Where((_, i) => i % (xfs.Count / 30000 + 1) == 0)];
    var mm = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = new SphereMesh { Radius = 0.085f, Height = 0.17f, RadialSegments = 6, Rings = 3 }, InstanceCount = xfs.Count };
    for (var i = 0; i < xfs.Count; i++) mm.SetInstanceTransform(i, xfs[i]);
    var node = new MultiMeshInstance3D {
      Name = "HarrodsBulbs", Multimesh = mm, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off, VisibilityRangeEnd = 1500,
      MaterialOverride = new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, AlbedoColor = new Color(1f, 0.86f, 0.58f), EmissionEnabled = true, Emission = new Color(1f, 0.72f, 0.38f), EmissionEnergyMultiplier = 3.2f },
    };
    AddChild(node);
    GD.Print($"[night] harrods: {xfs.Count} bulbs on {edges.Count} edges, foot {model.GlobalPosition}");
    return node;
  }

  // A landmark's triangles in world space (its meshes' arrays, read once): each one's unit normal, its colour (its corners' vertex
  // colour when they agree, white without, clear when they differ) and its surface's material name.
  static IEnumerable<(Vector3 A, Vector3 B, Vector3 C, Vector3 N, Color K, string Mat)> Tris(Node3D model) {
    foreach (var mi in model.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>()) {
      if (mi.Mesh is not ArrayMesh mesh) continue;
      var xf = mi.GlobalTransform;
      var arrays = AssetLibrary.Surfaces(mesh); // the arrays the kit keeps: no GPU read back mid-ride
        for (var s = 0; s < arrays.Count; s++) {
        var name = mesh.SurfaceGetMaterial(s)?.ResourceName.ToLowerInvariant() ?? "";
        var a = arrays[s];
        var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
        var c = a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil ? null : a[(int)Mesh.ArrayType.Color].AsColorArray();
        var nm = a[(int)Mesh.ArrayType.Normal].VariantType == Variant.Type.Nil ? null : a[(int)Mesh.ArrayType.Normal].AsVector3Array();
        var idx = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [.. Enumerable.Range(0, v.Length)] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
        for (var t = 0; t + 2 < idx.Length; t += 3) {
          Vector3 p0 = xf * v[idx[t]], p1 = xf * v[idx[t + 1]], p2 = xf * v[idx[t + 2]];
          var n = (p2 - p0).Cross(p1 - p0); if (n.LengthSquared() < 1e-8f) continue; // outward: Godot's front faces wind clockwise
          if (nm is not null && n.Dot(xf.Basis * nm[idx[t]]) < 0) n = -n; // as the model's own normals say, where it has them
          var k = c is null ? Colors.White : c[idx[t]].IsEqualApprox(c[idx[t + 1]]) && c[idx[t]].IsEqualApprox(c[idx[t + 2]]) ? c[idx[t]] : default;
          yield return (p0, p1, p2, n.Normalized(), k, name);
        }
      }
    }
  }

  // Night extras over a landmark, drawn by night_pane.gdshader (added over the model, by the global night_darkness: nothing to drive).
  static Shader? _pane;
  MeshInstance3D Extra(string name, float range, params (List<Vector3> V, List<Vector2>? Uv, List<Vector2>? Id, Material Mat)[] parts) {
    var mesh = new ArrayMesh();
    foreach (var (v, uv, id, mat) in parts) {
      if (v.Count == 0) continue;
      var a = new Godot.Collections.Array(); a.Resize((int)Mesh.ArrayType.Max);
      a[(int)Mesh.ArrayType.Vertex] = v.ToArray();
      if (uv is not null) a[(int)Mesh.ArrayType.TexUV] = uv.ToArray();
      if (id is not null) a[(int)Mesh.ArrayType.TexUV2] = id.ToArray();
      mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, a);
      mesh.SurfaceSetMaterial(mesh.GetSurfaceCount() - 1, mat);
    }
    var node = new MeshInstance3D { Name = name, Mesh = mesh, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off, VisibilityRangeEnd = range };
    AddChild(node);
    GD.Print($"[night] {name}: {parts.Sum(p => p.V.Count) / 3} triangles");
    return node;
  }

  static ShaderMaterial PaneMat(bool pane, Color glow) {
    var m = new ShaderMaterial { Shader = _pane ??= GD.Load<Shader>("res://style/shaders/night_pane.gdshader") };
    m.SetShaderParameter("pane", pane); m.SetShaderParameter("glow", glow);
    return m;
  }

  // Big Ben's four dials lit warm (the dial's vertex colour, westminster.py's ece6d6), their hands and numerals kept dark in front:
  // copies of their faces lifted off the tower.
  MeshInstance3D Dials(Node3D model) {
    static bool Is(Color k, Color c) => k.A > 0 && Mathf.Abs(k.R - c.R) + Mathf.Abs(k.G - c.G) + Mathf.Abs(k.B - c.B) < 0.03f;
    Color dial = new(0.839f, 0.791f, 0.672f), ink = new(0.016f, 0.02f, 0.026f);
    List<Vector3> face = [], hands = [];
    foreach (var (a, b, c, n, k, _) in Tris(model)) {
      if (Is(k, dial)) face.AddRange([a + n * 0.015f, b + n * 0.015f, c + n * 0.015f]);
      else if (Is(k, ink)) hands.AddRange([a + n * 0.03f, b + n * 0.03f, c + n * 0.03f]);
    }
    var dark = new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, AlbedoColor = new Color(0.02f, 0.02f, 0.025f) };
    return Extra("BigBenDials", SkylineM, (face, null, null, PaneMat(false, new Color(1.9f, 1.3f, 0.55f))), (hands, null, null, dark));
  }
  const float SkylineM = 6000;

  // The Palace's rooms, about a quarter lit (night_window: warm or cool, now and then a figure): a copy of each pane's upright face (the
  // glass surfaces' faces a window's size; each triangle, half its rectangle, spans the whole of it) lifted off the glass, with the
  // pane's own -1..1 coordinates and an id from its centre.
  MeshInstance3D Panes(Node3D model) {
    List<Vector3> v = []; List<Vector2> uv = [], id = [];
    foreach (var (a, b, c, n, _, mat) in Tris(model)) {
      if (!mat.StartsWith("glass") || Math.Abs(n.Y) > 0.3f) continue;
      var u = Vector3.Up.Cross(n).Normalized();
      Vector2 P(Vector3 p) => new(p.Dot(u), p.Y);
      var (pa, pb, pc) = (P(a), P(b), P(c));
      var lo = pa.Min(pb).Min(pc); var size = pa.Max(pb).Max(pc) - lo;
      if (size.X < 0.5f || size.Y < 1f) continue;
      var mid = (a.Min(b).Min(c) + a.Max(b).Max(c)) / 2;
      var key = new Vector2(MathF.Round(mid.X * 2) + MathF.Round(mid.Z * 2) * 0.37f, MathF.Round(mid.Y * 2));
      foreach (var (p, q) in new[] { (a, pa), (b, pb), (c, pc) }) { v.Add(p + n * 0.02f); uv.Add((q - lo) / size * 2 - Vector2.One); id.Add(key); }
    }
    var rooms = PaneMat(true, Colors.Black); rooms.SetShaderParameter("share", 0.24f); // a quiet palace: fewer rooms lit than an office
    return Extra("PalaceRooms", 2500, (v, uv, id, rooms));
  }
}
