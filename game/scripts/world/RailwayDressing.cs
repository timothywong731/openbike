using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>1.4's railways (railways.json, worldbuild/railways.py). Procedural: the ballast (a top strip a track, its shoulders, the
/// sleepers as stripes in ballast.gdshader for the far track), the running rails and conductor rails as extruded boxes, the platform
/// bodies, low decks, girder piers and cutting retaining walls, flat-shaded in the art bible's colours. Instanced: the sleepers and the
/// conductor rails' insulators (MultiMesh, near the camera only: the stripes carry them beyond). The rail kit
/// (game/assets/manifest/rail-kit.json: metres, origin at the base centre, along-track pieces along Blender's +Y, Godot's -Z): viaduct
/// bays, girders, OLE, signals, lineside cases, fences, platform edges, canopies and furniture, footbridges, each placed from
/// railways.json's items (scaled across to W, and between Ground and Top), its weathering states and wear rolled per piece from
/// PropVariation's seed. Kit pieces and procedural faces merge into one mesh a tile (TileM) and material, split at CapVerts: the
/// structures out to FarM (shadows), the small pieces and the rails to NearM. A chunk builds the segments, items and outlines whose
/// midpoints it holds. A piece the kit lacks draws as a placeholder box of its nominal size (Nominal).</summary>
internal static class RailwayDressing {
  const float TileM = 250, NearM = 700, FarM = 2200, FadeM = 30, SleeperRangeM = 220, InsulatorRangeM = 120, InsulatorM = 3.0f;
  const int CapVerts = 60000;
  /// <summary>The ballast: its top this far under the rail head (the sleepers' tops stand just over it), a track's top strip this wide
  /// either side of its centre, then a shoulder falling to the formation (at grade) or the deck (on a structure).</summary>
  const double BallastTopM = RailwaysData.HeadM + .05, TopHalfM = 1.5, ShoulderM = .8, ShoulderDeckM = .45, DeckBallastM = .3;
  const double RailHalfM = .035, RailDepthM = .16, ConductorHalfM = .035, ConductorDepthM = .07, LevelClearM = 8;
  /// <summary>The rail kit's frame (rail-kit.json's frame text): the sleepers' rail pads over their base; the platform edge's coping
  /// top over its base and its nosing's offset to -X (the track's side); the deck tops the structures scale between ground and top by.</summary>
  const double PaintCellM = 150, SleeperPadM = .21, TimberPadM = .145, EdgeCopingM = .12, EdgeNosingM = .75;
  static readonly Dictionary<string, double> DeckTop = new() {
    ["rail-viaduct-bay-brick"] = 7.0, ["rail-viaduct-bay-brick-infill"] = 7.0, ["rail-viaduct-pier-concrete"] = 7.6, ["rail-footbridge-stair"] = 6.0 };
  /// <summary>The pieces scaled across to an item's W (a structure carrying its tracks).</summary>
  static readonly HashSet<string> Widened = ["rail-viaduct-bay-brick", "rail-viaduct-bay-brick-infill", "rail-viaduct-pier-concrete", "rail-girder-span-15m"];

  /// <summary>The rail kit's ids (frozen with the kit agent), all merged on workers (AssetLibrary keeps their arrays).</summary>
  internal static readonly string[] Names = ["rail-sleeper-concrete", "rail-sleeper-timber", "rail-conductor-rail-insulator", "rail-buffer-stop",
    "rail-cable-trough-2m", "rail-location-case", "rail-reb", "rail-signal-led-3", "rail-signal-ground", "rail-signal-gantry-2track",
    "rail-mileage-post", "rail-ole-mast", "rail-ole-portal-2", "rail-ole-portal-4", "rail-ole-headspan", "rail-fence-palisade-3m",
    "rail-fence-mesh-3m", "rail-fence-post-concrete", "rail-viaduct-bay-brick", "rail-viaduct-bay-brick-infill", "rail-viaduct-pier-concrete",
    "rail-girder-span-15m", "rail-cutting-wall-10m", "rail-footbridge-span", "rail-footbridge-stair", "rail-platform-edge-10m",
    "rail-platform-canopy-bay", "rail-platform-canopy-modern", "rail-platform-shelter", "rail-platform-lamp", "rail-platform-bench",
    "rail-platform-sign-blank", "rail-help-point", "rail-ticket-gate-line"];

  /// <summary>A placeholder's size (across, up, along) and colour until the kit has the piece.</summary>
  static readonly Dictionary<string, (float W, float H, float L, string Col)> Nominal = new() {
    ["rail-sleeper-concrete"] = (2.5f, .2f, .28f, "a39e94"), ["rail-sleeper-timber"] = (2.6f, .15f, .25f, "4a3a2c"),
    ["rail-conductor-rail-insulator"] = (.18f, .12f, .18f, "d8d2c4"), ["rail-buffer-stop"] = (2.6f, 1.4f, 2.0f, "b83a2a"),
    ["rail-cable-trough-2m"] = (.4f, .3f, 2f, "9b968c"), ["rail-location-case"] = (1.2f, 1.6f, .6f, "8f9a8a"),
    ["rail-reb"] = (2.6f, 2.8f, 5f, "a7a196"), ["rail-signal-led-3"] = (.5f, 4.6f, .5f, "2a2a2a"), ["rail-signal-ground"] = (.5f, .6f, .4f, "2a2a2a"),
    ["rail-signal-gantry-2track"] = (8f, 6.5f, .8f, "6f7570"), ["rail-mileage-post"] = (.2f, 1.2f, .2f, "f0efe8"),
    ["rail-ole-mast"] = (.35f, 8f, .35f, "6c7470"), ["rail-ole-portal-2"] = (9f, 8f, .4f, "6c7470"), ["rail-ole-portal-4"] = (16f, 8f, .4f, "6c7470"),
    ["rail-ole-headspan"] = (20f, 10f, .4f, "6c7470"), ["rail-fence-palisade-3m"] = (.08f, 2.4f, 3f, "3d4a40"), ["rail-fence-mesh-3m"] = (.06f, 2.0f, 3f, "5d6a60"),
    ["rail-fence-post-concrete"] = (.15f, 2.2f, .15f, "a8a399"), ["rail-viaduct-bay-brick"] = (9f, 7f, 10f, "8a4e3a"),
    ["rail-viaduct-bay-brick-infill"] = (9f, 7f, 10f, "7e4a38"), ["rail-viaduct-pier-concrete"] = (8f, 7f, 25f, "bdb4a5"),
    ["rail-girder-span-15m"] = (8f, 1.5f, 15f, "5c6060"), ["rail-cutting-wall-10m"] = (.6f, 4f, 10f, "6e4434"),
    ["rail-footbridge-span"] = (2.6f, 2.6f, 12f, "4f6f7a"), ["rail-footbridge-stair"] = (2.2f, 5f, 8f, "4f6f7a"),
    ["rail-platform-edge-10m"] = (.9f, .3f, 10f, "d8d0be"), ["rail-platform-canopy-bay"] = (8f, 4.2f, 6f, "5a6e5c"),
    ["rail-platform-canopy-modern"] = (8f, 3.8f, 6f, "c8ccd0"), ["rail-platform-shelter"] = (3f, 2.5f, 1.5f, "7c8a90"),
    ["rail-platform-lamp"] = (.3f, 4.2f, .3f, "333836"), ["rail-platform-bench"] = (1.8f, .8f, .6f, "3a4a54"),
    ["rail-platform-sign-blank"] = (1.6f, 2.5f, .12f, "2d3c63"), ["rail-help-point"] = (.3f, 1.6f, .3f, "2d3c63"),
    ["rail-ticket-gate-line"] = (4f, 1.2f, 1f, "8a8f94"),
  };
  /// <summary>The pieces drawn out to FarM (and casting shadows); the rest to NearM.</summary>
  static readonly HashSet<string> Structures = ["rail-viaduct-bay-brick", "rail-viaduct-bay-brick-infill", "rail-viaduct-pier-concrete",
    "rail-girder-span-15m", "rail-cutting-wall-10m", "rail-footbridge-span", "rail-footbridge-stair", "rail-platform-canopy-bay",
    "rail-platform-canopy-modern", "rail-ole-portal-2", "rail-ole-portal-4", "rail-ole-headspan", "rail-ole-mast", "rail-reb",
    "rail-signal-gantry-2track"];

  static Color Lin(string hex) => Color.FromHtml(hex).SrgbToLinear();
  static readonly Color Ballast = Lin("7d7468"), BallastDeck = Lin("6f675c"), RailTop = Lin("b4b6b4"), RailSide = Lin("5a3c2c"),
    Conductor = Lin("8e8a84"), Paving = Lin("b9b2a5"), Brick = Lin("8a4e3a"), EngBrick = Lin("5a3b35"), Concrete = Lin("bdb4a5"),
    Soffit = Lin("8f887d"), Coping = Lin("dacbb1");

  internal sealed record Kit(RoadStructuresDressing.Models Models, ArrayMesh Sleeper, ArrayMesh Timber, ArrayMesh Insulator,
    ShaderMaterial BallastMat, ArrayMesh[] Own, float InsulatorH, Dictionary<string, Color[][]> Paint);

  /// <summary>The rail kit out of the loaded urban kit, placeholders for what it lacks (main thread, at load: reading the pieces' arrays
  /// here is the warm-up, so a chunk's first viaduct never reads one back).</summary>
  internal static Kit Load(Dictionary<string, ArrayMesh> urban) {
    var models = RoadStructuresDressing.Load(urban, Names);
    if (models is null) { // no rail kit yet: the road structures' finish for the placeholders and the procedural faces
      var rs = RoadStructuresDressing.Load(urban, RoadStructuresDressing.Names);
      models = new([], rs?.Mats ?? [SceneryBuilder.KitMat], rs?.Finish ?? 0);
    }
    var parts = new Dictionary<string, RoadStructuresDressing.Part>(models.Parts);
    var own = new List<ArrayMesh>();
    foreach (var (name, (w, h, l, col)) in Nominal) {
      if (parts.ContainsKey(name)) continue;
      var subs = new RoadStructuresDressing.Sub?[models.Mats.Length];
      subs[models.Finish] = BoxSub(w, h, l, Lin(col));
      parts[name] = new(subs, l, new Aabb(new Vector3(-w / 2, 0, -l / 2), new Vector3(w, h, l)));
    }
    models = models with { Parts = parts };
    ArrayMesh Mesh(string name) {
      if (urban.TryGetValue(name, out var m)) return m;
      var (w, h, l, col) = Nominal[name];
      var s = BoxSub(w, h, l, Lin(col));
      var a = new Godot.Collections.Array(); a.Resize((int)Godot.Mesh.ArrayType.Max);
      a[(int)Godot.Mesh.ArrayType.Vertex] = s.V; a[(int)Godot.Mesh.ArrayType.Normal] = s.N;
      a[(int)Godot.Mesh.ArrayType.Color] = s.C; a[(int)Godot.Mesh.ArrayType.Index] = s.I;
      var mesh = new ArrayMesh { ResourceName = name };
      mesh.AddSurfaceFromArrays(Godot.Mesh.PrimitiveType.Triangles, a);
      mesh.SurfaceSetMaterial(0, models.Mats[models.Finish]);
      own.Add(mesh);
      return mesh;
    }
    var ballast = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/ballast.gdshader"), ResourceName = "Rail Ballast" };
    ArrayMesh sleeper = Mesh("rail-sleeper-concrete"), timber = Mesh("rail-sleeper-timber"), insulator = Mesh("rail-conductor-rail-insulator");
    return new(models, sleeper, timber, insulator, ballast, [.. own], insulator.GetAabb().Size.Y, PaintHints());
  }

  /// <summary>rail-kit.json's paint_hint: per model, per paint slot 1-3, the tints (linear) its painted faces (authored white) take.</summary>
  static Dictionary<string, Color[][]> PaintHints() {
    var o = new Dictionary<string, Color[][]>();
    const string f = "res://assets/manifest/rail-kit.json";
    if (!Godot.FileAccess.FileExists(f)) return o;
    using var doc = System.Text.Json.JsonDocument.Parse(Godot.FileAccess.GetFileAsString(f));
    foreach (var a in doc.RootElement.GetProperty("assets").EnumerateArray())
      if (a.TryGetProperty("paint_hint", out var hint))
        o[a.GetProperty("name").GetString()!] = [.. Enumerable.Range(1, 3).Select(k => hint.TryGetProperty($"{k}", out var l)
          ? l.EnumerateArray().Select(c => Lin(c.GetString()!)).ToArray() : [])];
    return o;
  }

  /// <summary>A box w by h by l (feet at y 0, centred on x and z), its faces flat.</summary>
  static RoadStructuresDressing.Sub BoxSub(float w, float h, float l, Color col) {
    List<Vector3> v = [], n = []; List<int> i = [];
    void Face(Vector3 c, Vector3 u, Vector3 r) {
      var nrm = r.Cross(u).Normalized(); var k = v.Count;
      v.AddRange([c - u - r, c - u + r, c + u + r, c + u - r]); n.AddRange([nrm, nrm, nrm, nrm]);
      i.AddRange([k, k + 2, k + 1, k, k + 3, k + 2]);
    }
    float x = w / 2, y = h / 2, z = l / 2; var m = new Vector3(0, y, 0);
    Face(m + new Vector3(0, y, 0), new Vector3(0, 0, z), new Vector3(x, 0, 0));
    Face(m - new Vector3(0, y, 0), new Vector3(0, 0, z), new Vector3(-x, 0, 0));
    Face(m + new Vector3(x, 0, 0), new Vector3(0, y, 0), new Vector3(0, 0, z));
    Face(m - new Vector3(x, 0, 0), new Vector3(0, y, 0), new Vector3(0, 0, -z));
    Face(m + new Vector3(0, 0, z), new Vector3(0, y, 0), new Vector3(-x, 0, 0));
    Face(m - new Vector3(0, 0, z), new Vector3(0, y, 0), new Vector3(x, 0, 0));
    return new([.. v], [.. n], [.. Enumerable.Repeat(col, v.Count)], new int[v.Count], [.. i]);
  }

  /// <summary>Ballast triangles: vertex colour (alpha: the sleepers' shade), UV (metres along, metres across a track; 9 off any).</summary>
  sealed class Bed {
    public readonly List<Vector3> V = [], N = []; public readonly List<Color> C = []; public readonly List<Vector2> UV = []; public readonly List<int> I = [];
    public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud, Color col) {
      var n = (b - a).Cross(d - a);
      if (n.LengthSquared() < 1e-12f) n = (c - b).Cross(a - b);
      if (n.LengthSquared() < 1e-12f) return;
      n = n.Normalized(); if (n.Y < 0) n = -n;
      var k = V.Count;
      V.AddRange([a, b, c, d]); N.AddRange([n, n, n, n]); C.AddRange([col, col, col, col]); UV.AddRange([ua, ub, uc, ud]);
      var flip = (c - a).Cross(b - a).Dot(n) < 0;
      I.AddRange(flip ? [k, k + 2, k + 1, k, k + 3, k + 2] : [k, k + 1, k + 2, k, k + 2, k + 3]);
    }
  }

  /// <summary>One chunk's railways.</summary>
  internal static void Chunk(Steps steps, WorldData chunk, Heightmap hm, ChunkInfo c, WorldKit kit) {
    var rw = kit.Railways;
    if (!rw.Any || chunk.Area != WorldLoader.NetworkArea || kit.RailwayKit is not { } rk) return;
    var models = rk.Models; var fin = models.Finish; var mats = models.Mats.Length;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    Vector3 At(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
    Vector3 P(double[] p, double dh = 0) => At(p[0], p[1], p[2] + dh);
    bool In(double e, double n) => RailwaysData.In(e, n, c.E0, c.N0, c.E1, c.N1);
    double Ground(double e, double n, double fallback) { var h = hm.HeightAt(e, n); return double.IsFinite(h) ? h : fallback; }
    static (int, int) Key(Vector3 p) => ((int)MathF.Floor(p.X / TileM), (int)MathF.Floor(p.Z / TileM));
    // merged tiles: near and far sets, each a list of per-material accumulators (a new set once one passes CapVerts)
    var near = new Dictionary<(int, int), List<RoadStructuresDressing.Acc[]>>();
    var far = new Dictionary<(int, int), List<RoadStructuresDressing.Acc[]>>();
    RoadStructuresDressing.Acc[] Set(Dictionary<(int, int), List<RoadStructuresDressing.Acc[]>> d, Vector3 p) {
      if (!d.TryGetValue(Key(p), out var l)) d[Key(p)] = l = [];
      if (l.Count == 0 || l[^1].Sum(a => a.V.Count) > CapVerts) l.Add([.. Enumerable.Range(0, mats).Select(_ => new RoadStructuresDressing.Acc())]);
      return l[^1];
    }
    void Quad(bool isFar, Vector3 a, Vector3 b, Vector3 cc, Vector3 d, Vector3 want, Color col) => Set(isFar ? far : near, a)[fin].Quad(a, b, cc, d, want, col);
    void Prism(bool isFar, Vector3[] foot, Vector3[] top, Color col, bool bottom = false) {
      var mid = (foot[0] + foot[2]) / 2;
      for (var i = 0; i < 4; i++) { var j = (i + 1) % 4; Quad(isFar, foot[i], foot[j], top[j], top[i], (foot[i] + foot[j]) / 2 - mid, col); }
      Quad(isFar, top[0], top[1], top[2], top[3], Vector3.Up, col);
      if (bottom) Quad(isFar, foot[0], foot[1], foot[2], foot[3], Vector3.Down, col);
    }
    var beds = new Dictionary<(int, int), Bed>();
    Bed BedAt(Vector3 p) => beds.TryGetValue(Key(p), out var b) ? b : beds[Key(p)] = new Bed();
    var sleepers = new Dictionary<((int, int), bool), List<Transform3D>>();
    var insulators = new Dictionary<(int, int), List<Transform3D>>();
    var counts = new Dictionary<string, double>();
    void Count(string k, double n = 1) => counts[k] = counts.GetValueOrDefault(k) + n;

    // a kit piece by xf: its paint (paint_hint, a tint a slot), states and wear rolled from its seed (PropVariation's)
    void Piece(string model, Transform3D xf, double e, double n) {
      if (models.Parts.GetValueOrDefault(model) is not { } part) return;
      var seed = PropVariation.Seed(model, e, n);
      double R(uint i) => PropVariation.Pcg(seed ^ unchecked(i * 0x9E3779B9u)) / 4294967296.0;
      var states = State0(model, R(1)) | (R(2) < .5 ? 0 : R(3) < .6 ? 1 : 2) << 2 | (R(4) < .8 ? 0 : 2) << 4; // aspect; weathering; moss
      bool Shows(int code) => code == 0 || ((code - 1) & 7 & 1 << (states >> (2 * ((code - 1) >> 3)) & 3)) != 0;
      var wear = (float)(R(5) * .22);
      Color?[]? paint = null;
      if (rk.Paint.TryGetValue(model, out var hint)) {
        paint = new Color?[3];
        // one livery a 150 m cell (a viaduct's girders, a platform's canopies and benches): by the cell's seed, not the piece's
        var cell = PropVariation.Seed(model, Math.Round(e / PaintCellM) * PaintCellM, Math.Round(n / PaintCellM) * PaintCellM);
        for (var k = 0; k < 3; k++)
          paint[k] = hint[k].Length > 0 ? hint[k][(int)(PropVariation.Pcg(cell ^ (uint)(10 + k)) / 4294967296.0 * hint[k].Length)] : k > 0 ? paint[0] : null;
      }
      var acc = Set(Structures.Contains(model) ? far : near, xf.Origin);
      for (var m = 0; m < part.ByMat.Length && m < mats; m++) if (part.ByMat[m] is { } s) acc[m].Add(s, xf, Shows, wear, paint);
      Count(model);
    }
    // state slot 0: a signal's aspect (mostly green), a ground signal's (stop or proceed), a mileage post's quarter bars
    static int State0(string model, double u) => model switch {
      "rail-signal-led-3" or "rail-signal-gantry-2track" => u < .78 ? 0 : u < .93 ? 1 : 2,
      "rail-signal-ground" => u < .6 ? 0 : u < .8 ? 1 : 2,
      "rail-mileage-post" => (int)(u * 3),
      _ => 0 };
    // the basis putting a piece's -Z on the compass bearing (radians), scaled across, up and along
    static Basis Turn(double bearing, float sx = 1, float sy = 1, float sz = 1) =>
      new Basis(Vector3.Up, (float)-bearing) * Basis.FromScale(new Vector3(sx, sy, sz));
    // pieces end to end along a BNG line on its ground, each sheared to the slope (posts stay upright)
    void RunAlong(double[][] line, string model, double dh = 0, bool facePlusX = true, double inset = 0) {
      if (models.Parts.GetValueOrDefault(model) is not { } part) return;
      var len = Math.Max(.1, part.Box.Size.Z);
      foreach (var (a, b) in RoadStructuresData.Pieces(line, len)) {
        var mid = new[] { (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, Math.Min(a[2], b[2]) };
        if (!In(mid[0], mid[1])) continue;
        Vector3 pa = P(a, dh), pb = P(b, dh); var along = pb - pa;
        if (new Vector2(along.X, along.Z).LengthSquared() < 1e-4f) continue;
        var flat = new Vector3(along.X, 0, along.Z).Normalized();
        var x = new Vector3(-flat.Z, 0, flat.X); // the right of the run in the game frame
        var z = -along / (float)len;
        if (!facePlusX) { x = -x; z = -z; } // turned round (not mirrored): its -X to the run's right
        var xf = new Transform3D(new Basis(x, Vector3.Up, z), (pa + pb) / 2 + x * (float)inset);
        Piece(model, xf, mid[0], mid[1]);
      }
    }

    // ---------------------------------------------------------------- track: ballast, rails, conductor rails, sleepers
    foreach (var line in rw.Lines) {
      var keep = RailwaysData.Simplify(line.Line);
      var l = keep.Select(i => line.Line[i]).ToArray();
      if (l.Length < 2) continue;
      var s = new double[l.Length];
      for (var i = 1; i < l.Length; i++) s[i] = s[i - 1] + Math.Sqrt(Math.Pow(l[i][0] - l[i - 1][0], 2) + Math.Pow(l[i][1] - l[i - 1][1], 2));
      var held = new bool[l.Length - 1]; var any = false;
      for (var i = 0; i + 1 < l.Length; i++) any |= held[i] = In((l[i][0] + l[i + 1][0]) / 2, (l[i][1] + l[i + 1][1]) / 2);
      if (!any) continue;
      AssetLibrary.CheckAbandon();
      var level = line.Level ?? [];
      bool AtLevel(double at) => level.Any(x => Math.Abs(x - at) < LevelClearM);
      var offsets = line.TrackOffsets;
      var shoulder = line.Elevated || line.Span is not null ? ShoulderDeckM : ShoulderM;
      var drop = line.Elevated || line.Span is not null ? DeckBallastM : RailwaysData.FormationM;
      var col = line.Elevated ? BallastDeck : Ballast;
      var timber = PropVariation.Pcg(PropVariation.Seed(line.Id, line.Way, 0)) % 4 == 0;
      col.A = timber ? .55f : 1f;
      double lo = offsets[0] - TopHalfM, hi = offsets[^1] + TopHalfM;
      var cross = new List<(double Off, double Dh, double U)>();
      cross.Add((lo - shoulder, -BallastTopM - drop, 9));
      foreach (var o in offsets) {
        cross.Add((o - TopHalfM, -BallastTopM, -TopHalfM)); cross.Add((o + TopHalfM, -BallastTopM, TopHalfM));
      }
      cross.Add((hi + shoulder, -BallastTopM - drop, 9));
      var side = cross.Select(x => RailwaysData.Offset(l, x.Off)).ToArray();
      for (var i = 0; i + 1 < l.Length; i++) {
        if (!held[i] || AtLevel((s[i] + s[i + 1]) / 2)) continue;
        var bed = BedAt(P(l[i]));
        for (var k = 0; k + 1 < cross.Count; k++) {
          var (o0, d0, u0) = cross[k]; var (o1, d1, u1) = cross[k + 1];
          var strip = u0 is > -9 and < 9 && u1 is > -9 and < 9 && u1 > u0; // a track's own top strip
          float U(double u) => strip ? (float)u : 9f;
          bed.Quad(P(side[k][i], d0), P(side[k][i + 1], d0), P(side[k + 1][i + 1], d1), P(side[k + 1][i], d1),
            new((float)s[i], U(u0)), new((float)s[i + 1], U(u0)), new((float)s[i + 1], U(u1)), new((float)s[i], U(u1)), col);
        }
      }
      Count("ballast km", Enumerable.Range(0, l.Length - 1).Where(i => held[i]).Sum(i => s[i + 1] - s[i]) / 1000);
      // the rails and conductor rails: boxes along each, their tops at the rail head (a conductor's own height)
      void Bar(double off, double topDh, double half, double depth, Color top, Color sides, bool gapAtLevel = false) {
        double[][] a = RailwaysData.Offset(l, off - half), b = RailwaysData.Offset(l, off + half);
        for (var i = 0; i + 1 < l.Length; i++) {
          if (!held[i] || gapAtLevel && AtLevel((s[i] + s[i + 1]) / 2)) continue; // conductor rails stop short of a level crossing
          Quad(false, P(a[i], topDh), P(a[i + 1], topDh), P(b[i + 1], topDh), P(b[i], topDh), Vector3.Up, top);
          Quad(false, P(a[i], topDh), P(a[i + 1], topDh), P(a[i + 1], topDh - depth), P(a[i], topDh - depth), P(a[i]) - P(b[i]), sides);
          Quad(false, P(b[i], topDh), P(b[i + 1], topDh), P(b[i + 1], topDh - depth), P(b[i], topDh - depth), P(b[i]) - P(a[i]), sides);
        }
      }
      foreach (var o in offsets) {
        foreach (var sgn in new[] { -1.0, 1.0 }) Bar(o + sgn * (line.Gauge / 2 + RailHalfM), 0, RailHalfM, RailDepthM, RailTop, RailSide);
        foreach (var (co, up) in RailwaysData.Conductors(line.Elec, line.Gauge)) {
          Bar(o + co, up, ConductorHalfM, ConductorDepthM, Conductor, RailSide, true);
          var cl = RailwaysData.Offset(l, o + co);
          foreach (var (p, at, bearing) in RailwaysData.Every(cl, InsulatorM, InsulatorM / 2)) {
            if (!In(p[0], p[1]) || AtLevel(at)) continue;
            var pos = P(p, up - ConductorDepthM - rk.InsulatorH);
            var key = Key(pos);
            if (!insulators.TryGetValue(key, out var li)) insulators[key] = li = [];
            li.Add(new Transform3D(Turn(bearing), pos));
          }
        }
        // the sleepers, on the ballast's stripes (the same pitch and phase from the line's start)
        var cl0 = RailwaysData.Offset(l, o);
        var pad = timber ? TimberPadM : SleeperPadM; // the rail's foot on the sleeper's pads
        foreach (var (p, at, bearing) in RailwaysData.Every(cl0, RailwaysData.SleeperM, RailwaysData.SleeperM / 2)) {
          if (!In(p[0], p[1]) || AtLevel(at)) continue;
          var pos = P(p, -RailDepthM - pad);
          var key = (Key(pos), timber);
          if (!sleepers.TryGetValue(key, out var ls)) sleepers[key] = ls = [];
          ls.Add(new Transform3D(Turn(bearing), pos));
        }
      }
      Count("track km", Enumerable.Range(0, l.Length - 1).Where(i => held[i]).Sum(i => s[i + 1] - s[i]) / 1000 * offsets.Length);
    }

    // ---------------------------------------------------------------- platforms: bodies, copings
    foreach (var pl in rw.Platforms) {
      double ce = pl.Ring.Average(q => q[0]), cn = pl.Ring.Average(q => q[1]);
      if (!In(ce, cn)) continue;
      AssetLibrary.CheckAbandon();
      var ring = pl.Ring.Select(q => new Vector2((float)q[0], (float)q[1])).ToArray();
      var tri = Geometry2D.TriangulatePolygon(ring);
      var top = pl.Ring.Select(q => At(q[0], q[1], pl.H)).ToArray();
      for (var t = 0; t + 2 < tri.Length; t += 3) {
        var a = top[tri[t]]; var b = top[tri[t + 1]]; var cc = top[tri[t + 2]];
        Quad(true, a, b, cc, cc, Vector3.Up, Paving);
      }
      for (var i = 0; i < pl.Ring.Length; i++) {
        double[] a = pl.Ring[i], b = pl.Ring[(i + 1) % pl.Ring.Length];
        double ga = Math.Min(Ground(a[0], a[1], pl.H - 1.2), pl.H - .3) - .3, gb = Math.Min(Ground(b[0], b[1], pl.H - 1.2), pl.H - .3) - .3;
        var outward = At((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0) - At(ce, cn, 0); // away from the platform's middle
        Quad(true, At(a[0], a[1], pl.H), At(b[0], b[1], pl.H), At(b[0], b[1], gb), At(a[0], a[1], ga), new Vector3(outward.X, 0, outward.Z), Brick);
      }
      foreach (var edge in pl.Edges) {
        double[][] e3 = [.. edge.Select(q => new[] { q[0], q[1], pl.H })];
        // the coping's +X towards the track: the edge's side away from the platform's middle
        var (ae, an) = (edge[0][0], edge[0][1]); var (be, bn) = (edge[^1][0], edge[^1][1]);
        var rightE = bn - an; var rightN = -(be - ae); // the run's right in BNG
        var midE = (ae + be) / 2 - ce; var midN = (an + bn) / 2 - cn;
        var trackOnRight = rightE * midE + rightN * midN > 0;
        RunAlong(e3, "rail-platform-edge-10m", -EdgeCopingM, !trackOnRight, EdgeNosingM); // its -X (the nosing) over the edge, to the track
      }
      Count("platforms");
    }

    // ---------------------------------------------------------------- items
    foreach (var it in rw.Items) {
      if (!In(it.E, it.N)) continue;
      if (models.Parts.GetValueOrDefault(it.Model) is not { } part) continue;
      var box = part.Box;
      float sx = Widened.Contains(it.Model) && it.W is { } w && box.Size.X > .01f ? (float)Math.Clamp(w / box.Size.X, .5, 3.0) : 1f;
      float sy = 1f; var baseH = it.H;
      if (it.Top is { } top && it.Ground is { } g && DeckTop.TryGetValue(it.Model, out var deck)) { sy = (float)Math.Clamp((top - g) / deck, .3, 3.0); baseH = g; }
      Piece(it.Model, new Transform3D(Turn(it.Yaw, sx, sy), At(it.E, it.N, baseH)), it.E, it.N);
    }

    // ---------------------------------------------------------------- fences
    foreach (var f in rw.Fences) {
      AssetLibrary.CheckAbandon();
      RunAlong(f.Line, f.Kind == "palisade" ? "rail-fence-palisade-3m" : "rail-fence-mesh-3m");
    }

    // ---------------------------------------------------------------- low decks, girder piers, cutting walls
    foreach (var d in rw.Decks) {
      var m = d.Line[d.Line.Length / 2];
      if (!In(m[0], m[1])) continue;
      var l = d.Line; var top = -(BallastTopM + DeckBallastM); var depth = (float)d.Depth;
      double[][] left = RailwaysData.Offset(l, d.Half), right = RailwaysData.Offset(l, -d.Half);
      for (var i = 0; i + 1 < l.Length; i++) {
        Quad(true, P(left[i], top), P(left[i + 1], top), P(right[i + 1], top), P(right[i], top), Vector3.Up, Concrete);
        foreach (var (sd, o) in new[] { (left, 1.0), (right, -1.0) }) // the fascias, brick down to the ground (a low structure)
          Quad(true, P(sd[i], top), P(sd[i + 1], top), At(sd[i + 1][0], sd[i + 1][1], d.Ground[i + 1] - .3), At(sd[i][0], sd[i][1], d.Ground[i] - .3),
            P(sd[i]) - P(l[i]), Brick);
        Quad(true, P(left[i], top - depth), P(left[i + 1], top - depth), P(right[i + 1], top - depth), P(right[i], top - depth), Vector3.Down, Soffit);
      }
      Count("decks");
    }
    foreach (var pr in rw.Piers) {
      if (!In(pr.E, pr.N)) continue;
      double se = Math.Sin(pr.Yaw), cn = Math.Cos(pr.Yaw); // along
      double le = -cn, ln = se;                             // across (left)
      double[] C(double a, double x, double h) => [pr.E + se * a + le * x, pr.N + cn * a + ln * x, h];
      double hw = pr.W / 2, hl = pr.L / 2;
      Vector3[] Ring(double h) => [P(C(-hl, hw, h)), P(C(hl, hw, h)), P(C(hl, -hw, h)), P(C(-hl, -hw, h))];
      Prism(true, Ring(pr.Ground), Ring(pr.Top), pr.Kind == "brick" ? Brick : Concrete);
      Count("piers");
    }
    foreach (var wl in rw.Walls) {
      var m = wl.Line[wl.Line.Length / 2];
      if (!In(m[0], m[1])) continue;
      var l = wl.Line; var back = RailwaysData.Offset(l, wl.Side == "left" ? .5 : -.5);
      for (var i = 0; i + 1 < l.Length; i++) {
        double h0 = Math.Max(wl.Top[i], l[i][2] + .5), h1 = Math.Max(wl.Top[i + 1], l[i + 1][2] + .5);
        Vector3[] f = [P(l[i], -.3), P(l[i + 1], -.3), P(back[i + 1], -.3), P(back[i], -.3)];
        Vector3[] t = [At(l[i][0], l[i][1], h0), At(l[i + 1][0], l[i + 1][1], h1), At(back[i + 1][0], back[i + 1][1], h1), At(back[i][0], back[i][1], h0)];
        Prism(true, f, t, EngBrick);
        Quad(true, t[0] + Vector3.Up * .1f, t[1] + Vector3.Up * .1f, t[2] + Vector3.Up * .1f, t[3] + Vector3.Up * .1f, Vector3.Up, Coping);
      }
      Count("walls");
    }

    // ---------------------------------------------------------------- the steps: one mesh a tile and set, the MultiMeshes
    var materials = models.Mats;
    var forward = RenderingServer.GetCurrentRenderingMethod() == "forward_plus";
    var shadows = kit.Detail == 2;
    void Emit(Dictionary<(int, int), List<RoadStructuresDressing.Acc[]>> sets, string tag, float range, bool shadow) {
      foreach (var (k, list) in sets)
        for (var j = 0; j < list.Count; j++) {
          var centre = new Vector3((k.Item1 + .5f) * TileM, 0, (k.Item2 + .5f) * TileM);
          var arrays = list[j].Select(a => {
            if (a.I.Count == 0) return null;
            var arr = new Godot.Collections.Array(); arr.Resize((int)Mesh.ArrayType.Max);
            arr[(int)Mesh.ArrayType.Vertex] = a.V.Select(p => p - centre).ToArray();
            arr[(int)Mesh.ArrayType.Normal] = a.N.ToArray();
            arr[(int)Mesh.ArrayType.Color] = a.C.ToArray();
            arr[(int)Mesh.ArrayType.Index] = a.I.ToArray();
            return arr;
          }).ToArray();
          if (arrays.All(a => a is null)) continue;
          var name = $"Railways_{c.Id}_{k.Item1}_{k.Item2}_{tag}{j}";
          steps.Add(p => {
            using var mesh = new ArrayMesh { ResourceName = "railways" }; // the lane check names it
            for (var m = 0; m < arrays.Length; m++) {
              if (arrays[m] is not { } a) continue;
              mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, a);
              mesh.SurfaceSetMaterial(mesh.GetSurfaceCount() - 1, materials[m]);
              a.Dispose();
            }
            p.AddChild(new MeshInstance3D { Name = name, Mesh = mesh, Position = centre, VisibilityRangeEnd = range, VisibilityRangeEndMargin = FadeM,
              VisibilityRangeFadeMode = forward ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
              CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off });
          });
        }
    }
    Emit(far, "far", FarM, shadows);
    Emit(near, "near", NearM, shadows);
    foreach (var (k, bed) in beds) {
      if (bed.I.Count == 0) continue;
      var centre = new Vector3((k.Item1 + .5f) * TileM, 0, (k.Item2 + .5f) * TileM);
      var arr = new Godot.Collections.Array(); arr.Resize((int)Mesh.ArrayType.Max);
      arr[(int)Mesh.ArrayType.Vertex] = bed.V.Select(p => p - centre).ToArray();
      arr[(int)Mesh.ArrayType.Normal] = bed.N.ToArray();
      arr[(int)Mesh.ArrayType.Color] = bed.C.ToArray();
      arr[(int)Mesh.ArrayType.TexUV] = bed.UV.ToArray();
      arr[(int)Mesh.ArrayType.Index] = bed.I.ToArray();
      var name = $"Railways_{c.Id}_{k.Item1}_{k.Item2}_ballast";
      steps.Add(p => {
        using var mesh = new ArrayMesh { ResourceName = "railway-ballast" };
        mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arr);
        mesh.SurfaceSetMaterial(0, rk.BallastMat);
        arr.Dispose();
        p.AddChild(new MeshInstance3D { Name = name, Mesh = mesh, Position = centre, VisibilityRangeEnd = FarM, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
      });
    }
    foreach (var ((k, timber), l) in sleepers)
      steps.Add(p => SceneryBuilder.Multi(p, $"Railways_{c.Id}_{k.Item1}_{k.Item2}_sleepers{(timber ? "t" : "c")}", timber ? rk.Timber : rk.Sleeper, l,
        new Vector3((k.Item1 + .5f) * TileM, 0, (k.Item2 + .5f) * TileM), SleeperRangeM));
    foreach (var (k, l) in insulators)
      steps.Add(p => SceneryBuilder.Multi(p, $"Railways_{c.Id}_{k.Item1}_{k.Item2}_insulators", rk.Insulator, l,
        new Vector3((k.Item1 + .5f) * TileM, 0, (k.Item2 + .5f) * TileM), InsulatorRangeM));
    if (counts.Count > 0) steps.Add(_ => ChunkStreamer.Log.Post($"[railways] chunk {c.Id}: " + string.Join(", ", counts.Select(kv => $"{kv.Value:0.##} {kv.Key}"))));
  }
}
