using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>W4's multi-level structures (levels.json, worldbuild/levels.py), as scenery nobody rides: raised decks (a concrete slab
/// Levels.DeckDepthM deep under the deck top, a parapet each side, steel piers clear of the carriageways), flights of steps (the kit's
/// stair-flight units, ruling R23, with a swept handrail each side, R26) and sunken squares' retaining walls (Floor - 0.3 up to Street,
/// coped or balustraded). The kit is tools/assets/levels_kit.py's (game/assets/manifest/levels-kit.json: its "frame" says how to place
/// it). A chunk builds the deck and ring segments whose midpoints it holds (Levels.Segments), a deck's piers with their segment and a
/// stair with its first segment, so seams are neither doubled nor gapped. A 250 m tile's slabs, walls, stairs, rails and piers are merged
/// into one mesh (and its LOD1s into another), a draw call per material, as ParkKitDressing's; its parapets, balustrades and copings (a
/// unit a metre, kilometres of them on the South Bank) are a MultiMesh per part (SceneryBuilder.LodPropSteps), casting no shadow. All out
/// to 350 m. A road deck (1.4: a flyover, Deck.IsRoad) is concrete and asphalt drawn here, not kit units: the slab RoadDeckDepthM deep
/// with its fascia rising into a solid parapet each side, edge lines and dashed lane lines, a lighting column every RoadLampM on its
/// right-hand parapet, and concrete piers (Levels.RoadPiers: one or two columns under a crosshead, clear of every carriageway). Its
/// tiles are one mesh each, casting shadows, out to RoadRangeM (a flyover is seen across a roundabout and down the road).</summary>
internal static class LevelsDressing {
  const float TileM = 250, FadeM = 20, RangeM = 350, RoadRangeM = 1200, RoadLampM = 36, RoadParapetM = 1.0f, RoadParapetT = .35f,
    EdgeLineM = 1.0f, RoadLineW = .2f, CrossheadM = 1.2f, CrossheadAlongM = 1.6f;
  static readonly float LodM = BatchLod.SwitchM(TileM, FadeM);
  const float ParapetHalfM = .17f, WallM = .5f, StairUnitM = .6f, SoffitM = .2f, StringM = .13f, RailM = .9f, BarM = .05f, MinPierM = .5f;
  const string Box = "box"; // a unit box (x 0..1, y 0..1, z +-0.5) for the handrails and their posts

  /// <summary>The kit's parts merged into the tiles' meshes (without their -lod1s): AssetLibrary keeps their arrays.</summary>
  internal static readonly string[] Merged = ["deck-pier", "stair-flight"];
  /// <summary>The kit's run parts, instanced along the runs.</summary>
  static readonly string[] RunNames = ["parapet-glass", "parapet-steel", "balustrade-stone", "wall-coping"];

  /// <summary>A model's triangles by material (null where it has none of that material).</summary>
  internal sealed record Part(Sub?[] ByMat);
  internal sealed record Sub(Vector3[] V, Vector3[] N, Color[] C, int[] I);
  /// <summary>The kit as plain data for chunk workers, its materials (London Finish, London Glazing) and which is the finish.</summary>
  internal sealed record Models(Dictionary<string, Part> Parts, Material[] Mats, int Finish, Dictionary<string, Run> Runs);
  /// <summary>A run part's meshes, and (read at load, for the log) its triangles and surfaces.</summary>
  internal sealed record Run(ArrayMesh Near, ArrayMesh Far, int NearTris, int FarTris, int Draws);

  // linear vertex colours (the kit's materials read them so): the art bible's concrete and stone, the kit's paint
  static readonly Color Concrete = Color.FromHtml("bdb4a5").SrgbToLinear(), Paving = Color.FromHtml("c9c0b1").SrgbToLinear(),
    Stone = Color.FromHtml("dacbb1").SrgbToLinear(), Paint = Color.FromHtml("45424a").SrgbToLinear(),
    Asphalt = Color.FromHtml("4a4752").SrgbToLinear(), Lines = Color.FromHtml("e9e7e1").SrgbToLinear();

  /// <summary>The kit out of the loaded urban kit (main thread, at load); null without it (--nearby-off).</summary>
  internal static Models? Load(Dictionary<string, ArrayMesh> urban) {
    var mats = new List<Material>();
    var parts = new Dictionary<string, Part>();
    foreach (var name in Merged.SelectMany(n => new[] { n, n + "-lod1" })) {
      if (!urban.TryGetValue(name, out var mesh)) continue;
      var subs = new List<(int Mat, Sub S)>();
      var surfaces = AssetLibrary.Surfaces(mesh);
      for (var s = 0; s < surfaces.Count; s++) {
        var a = surfaces[s];
        var mat = mesh.SurfaceGetMaterial(s) ?? SceneryBuilder.KitMat;
        var k = mats.FindIndex(m => m.ResourceName == mat.ResourceName); // Load duplicates each mesh's materials: share them by name
        if (k < 0) { mats.Add(mat); k = mats.Count - 1; }
        var sv = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
        var sc = a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil ? [.. Enumerable.Repeat(Colors.White, sv.Length)] : a[(int)Mesh.ArrayType.Color].AsColorArray();
        var si = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [.. Enumerable.Range(0, sv.Length)] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
        subs.Add((k, new(sv, a[(int)Mesh.ArrayType.Normal].AsVector3Array(), sc, si)));
      }
      parts[name] = Join(subs);
    }
    if (parts.Count == 0) return null;
    var finish = Math.Max(0, mats.FindIndex(m => m.ResourceName == "London Finish"));
    parts[Box] = BoxPart(mats.Count, finish);
    var all = mats.ToArray();
    RichMaterials.Structure(all, finish); // the decks', piers' and walls' concrete and stone (Ultra)
    var runs = RunNames.Where(urban.ContainsKey).ToDictionary(n => n, n => MakeRun(urban[n], urban.GetValueOrDefault(n + "-lod1") ?? urban[n]));
    return new(parts, all, finish, runs);
  }

  /// <summary>Surfaces of one material joined (a part has two or three at most).</summary>
  static Part Join(List<(int Mat, Sub S)> subs) {
    var by = new Sub?[subs.Max(s => s.Mat) + 1];
    foreach (var g in subs.GroupBy(s => s.Mat)) {
      List<Vector3> v = [], n = []; List<Color> c = []; List<int> idx = [];
      foreach (var (_, s) in g) { idx.AddRange(s.I.Select(i => i + v.Count)); v.AddRange(s.V); n.AddRange(s.N); c.AddRange(s.C); }
      by[g.Key] = new([.. v], [.. n], [.. c], [.. idx]);
    }
    return new(by);
  }

  static Part BoxPart(int mats, int finish) {
    var acc = new Acc();
    Vector3 P(int x, int y, int z) => new(x, y, z - .5f);
    acc.Quad(P(0, 0, 0), P(1, 0, 0), P(1, 1, 0), P(0, 1, 0), -Vector3.Back, Colors.White);
    acc.Quad(P(0, 0, 1), P(1, 0, 1), P(1, 1, 1), P(0, 1, 1), Vector3.Back, Colors.White);
    acc.Quad(P(0, 1, 0), P(1, 1, 0), P(1, 1, 1), P(0, 1, 1), Vector3.Up, Colors.White);
    acc.Quad(P(0, 0, 0), P(1, 0, 0), P(1, 0, 1), P(0, 0, 1), Vector3.Down, Colors.White);
    acc.Quad(P(0, 0, 0), P(0, 1, 0), P(0, 1, 1), P(0, 0, 1), Vector3.Left, Colors.White);
    acc.Quad(P(1, 0, 0), P(1, 1, 0), P(1, 1, 1), P(1, 0, 1), Vector3.Right, Colors.White);
    var by = new Sub?[Math.Max(mats, finish + 1)];
    by[finish] = new([.. acc.V], [.. acc.N], [.. acc.C], [.. acc.I]);
    return new(by);
  }

  /// <summary>Triangles being merged for one material.</summary>
  sealed class Acc {
    public readonly List<Vector3> V = [], N = []; public readonly List<Color> C = []; public readonly List<int> I = [];
    /// <summary>A flat quad a-b-c-d (round its edge), its front towards <paramref name="want"/>.</summary>
    public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 want, Color col) {
      var n = (b - a).Cross(d - a);
      if (n.LengthSquared() < 1e-12f) n = (c - b).Cross(a - b);
      n = n.Normalized(); if (n.Dot(want) < 0) n = -n;
      var k = V.Count;
      V.AddRange([a, b, c, d]); N.AddRange([n, n, n, n]); C.AddRange([col, col, col, col]);
      // Godot's front face is clockwise: (a, b, c) faces n when (c - a) x (b - a) does
      var flip = (c - a).Cross(b - a).Dot(n) < 0;
      I.AddRange(flip ? [k, k + 2, k + 1, k, k + 3, k + 2] : [k, k + 1, k + 2, k, k + 2, k + 3]);
    }
    public void Add(Sub s, Transform3D xf, Color tint) {
      var normal = xf.Basis.Inverse().Transposed();
      I.AddRange(s.I.Select(i => i + V.Count));
      V.AddRange(s.V.Select(p => xf * p));
      N.AddRange(s.N.Select(q => (normal * q).Normalized()));
      C.AddRange(tint == Colors.White ? s.C : s.C.Select(c => c * tint));
    }
  }

  sealed class Tile(int mats) { public readonly Acc[] Near = [.. Enumerable.Range(0, mats).Select(_ => new Acc())], Far = [.. Enumerable.Range(0, mats).Select(_ => new Acc())]; }

  /// <summary>One chunk's decks, stairs and sunken-square walls. <paramref name="carriageways"/>: the network's roads and the chunk's
  /// side streets inside their kerbs, which no pier stands on (Levels.Piers).</summary>
  internal static void Chunk(Steps steps, WorldData chunk, Heightmap hm, ChunkInfo c, WorldKit kit, LineIndex carriageways) {
    if (kit.LevelModels is not { } models || chunk.Area != WorldLoader.NetworkArea) return;
    var worker = System.Diagnostics.Stopwatch.StartNew();
    var levels = kit.Levels;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    Vector3 At(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    bool OwnsSegment(double[][] line, int i) => Inside((line[i][0] + line[i + 1][0]) / 2, (line[i][1] + line[i + 1][1]) / 2);
    var mats = models.Mats.Length; var fin = models.Finish;
    var tiles = new Dictionary<(int, int), Tile>();
    static (int, int) Key(Vector3 p) => ((int)MathF.Floor(p.X / TileM), (int)MathF.Floor(p.Z / TileM));
    Tile TileAt(Vector3 p) => tiles.TryGetValue(Key(p), out var t) ? t : tiles[Key(p)] = new(mats);
    var instances = new Dictionary<((int, int) Tile, string Model), List<Transform3D>>(); // the run parts' instances
    void Put(string model, Transform3D xf, Color? tint = null) {
      if (!models.Parts.TryGetValue(model, out var near)) return;
      var far = models.Parts.GetValueOrDefault(model + "-lod1") ?? near;
      var t = TileAt(xf.Origin);
      for (var m = 0; m < near.ByMat.Length; m++) if (near.ByMat[m] is { } s) t.Near[m].Add(s, xf, tint ?? Colors.White);
      for (var m = 0; m < far.ByMat.Length; m++) if (far.ByMat[m] is { } s) t.Far[m].Add(s, xf, tint ?? Colors.White);
    }
    void Quad(Vector3 a, Vector3 b, Vector3 cc, Vector3 d, Vector3 want, Color col) { // in both LODs: a plain quad has no fewer faces
      var t = TileAt(a);
      t.Near[fin].Quad(a, b, cc, d, want, col); t.Far[fin].Quad(a, b, cc, d, want, col);
    }
    // a run of kit units along pts[from..to] (game frame, y the run's foot), n = max(1, round(L)) units joined end to end, each scaled
    // along its chord (so it follows the run's slope) and standing upright
    void Units(List<Vector3> pts, int from, int to, string model) {
      double len = 0;
      for (var i = from; i < to; i++) len += Flat(pts[i + 1] - pts[i]);
      var n = Math.Max(1, (int)Math.Round(len));
      var a = pts[from];
      for (var k = 1; k <= n; k++) {
        var b = Along(pts, from, to, len * k / n);
        var h = b - a; h.Y = 0;
        if (h.LengthSquared() > 1e-8f && models.Runs.ContainsKey(model)) {
          var key = (Key(a), model);
          if (!instances.TryGetValue(key, out var l)) instances[key] = l = [];
          l.Add(new Transform3D(new Basis(b - a, Vector3.Up, Side(h)), a));
        }
        a = b;
      }
    }

    var decks = 0; var piers = 0; var stairs = 0; var rings = 0; var roadDecks = 0;
    var roadTiles = new Dictionary<(int, int), Acc>(); var roadLamps = new List<Transform3D>();
    void RoadQuad(Vector3 a, Vector3 b, Vector3 cc, Vector3 d, Vector3 want, Color col) {
      if (!roadTiles.TryGetValue(Key(a), out var t)) roadTiles[Key(a)] = t = new();
      t.Quad(a, b, cc, d, want, col);
    }
    // a box from its foot centre (game frame) up h, w across (along x) and l along (along z), its bottom face too where asked
    void RoadBox(Vector3 foot, Vector3 x, Vector3 z, float w, float l, float h, bool bottom) {
      x = x.Normalized() * (w / 2); z = z.Normalized() * (l / 2); var up = Vector3.Up * h;
      Vector3[] k = [foot - x - z, foot + x - z, foot + x + z, foot - x + z];
      for (var i = 0; i < 4; i++) { var j = (i + 1) % 4; RoadQuad(k[i], k[j], k[j] + up, k[i] + up, (k[i] + k[j]) / 2 - foot, Concrete); }
      if (bottom) RoadQuad(k[0], k[1], k[2], k[3], Vector3.Down, Concrete);
    }
    // Decks: the slab (mitred at each point, capped at the deck's own ends), parapets each side, and the piers.
    foreach (var d in levels.Decks) {
      List<(int From, int To)> runs = [.. Levels.Segments(d.Line, c.E0, c.N0, c.E1, c.N1)];
      if (d.IsRoad) {
        if (RoadDeck(d, runs)) roadDecks++;
        continue;
      }
      if (runs.Count == 0) continue;
      decks++;
      var line = d.Line.Select((p, i) => At(p[0], p[1], d.Top[i])).ToList();
      float half = (float)d.Width / 2, depth = (float)Levels.DeckDepthM;
      List<Vector3> left = Offset(line, half, false), right = Offset(line, -half, false);
      var parapet = d.Parapet switch { "glass" => "parapet-glass", "stone" => "balustrade-stone", _ => "parapet-steel" };
      List<Vector3> pl = Offset(line, half - ParapetHalfM, false), pr = Offset(line, -(half - ParapetHalfM), false);
      var down = Vector3.Down * depth;
      foreach (var (from, to) in runs) {
        for (var i = from; i < to; i++) {
          Vector3 l0 = left[i], l1 = left[i + 1], r0 = right[i], r1 = right[i + 1];
          var outL = Side(line[i + 1] - line[i]);
          Quad(l0, l1, r1, r0, Vector3.Up, Paving);
          Quad(l0 + down, l1 + down, r1 + down, r0 + down, Vector3.Down, Concrete);
          Quad(l0, l1, l1 + down, l0 + down, outL, Concrete);
          Quad(r0, r1, r1 + down, r0 + down, -outL, Concrete);
          if (i == 0) Quad(l0, r0, r0 + down, l0 + down, line[0] - line[1], Concrete);
          if (i + 2 == line.Count) Quad(l1, r1, r1 + down, l1 + down, line[i + 1] - line[i], Concrete);
        }
        Units(pl, from, to, parapet);
        Units(pr, from, to, parapet);
      }
      foreach (var (e, n, top) in Levels.Piers(d, (pe, pn) => carriageways.Near(pe, pn, 0))) {
        var seg = Enumerable.Range(0, d.Line.Length - 1).MinBy(i => SegmentDistance(d.Line[i], d.Line[i + 1], e, n)); // the segment it stands under
        if (!OwnsSegment(d.Line, seg)) continue;
        var ground = hm.HeightAt(e, n);
        var tall = (float)(top - Levels.DeckDepthM - ground);
        if (tall < MinPierM) continue; // the deck is at grade here
        var dir = line[seg + 1] - line[seg]; dir.Y = 0;
        Put("deck-pier", new Transform3D(new Basis(dir.Normalized(), Vector3.Up * tall, Side(dir)), At(e, n, ground)));
        piers++;
      }
    }

    // A road deck: asphalt between solid parapets on a slab RoadDeckDepthM deep, its lines, lamps and piers. -> whether the chunk holds
    // any of it.
    bool RoadDeck(Deck d, List<(int From, int To)> runs) {
      var line = d.Line.Select((p, i) => At(p[0], p[1], d.Top[i])).ToList();
      float half = (float)d.Width / 2, depth = (float)Levels.RoadDeckDepthM;
      List<Vector3> left = Offset(line, half, false), right = Offset(line, -half, false);
      List<Vector3> li = Offset(line, half - RoadParapetT, false), ri = Offset(line, -(half - RoadParapetT), false);
      var lanes = Math.Max(1, d.Lanes);
      var distance = new float[line.Count];
      for (int j = 1; j < line.Count; j++) distance[j] = distance[j - 1] + line[j - 1].DistanceTo(line[j]);
      var marks = new List<(List<Vector3> L, List<Vector3> R, bool Dashed)>();
      for (var k = 0; k <= lanes; k++) { // the edge lines (k = 0, lanes) and the lane lines between
        var o = -(half - EdgeLineM) + k * 2f * (half - EdgeLineM) / lanes;
        marks.Add((Offset(line, o + RoadLineW / 2, false), Offset(line, o - RoadLineW / 2, false), k > 0 && k < lanes));
      }
      var down = Vector3.Down * depth; var rise = Vector3.Up * RoadParapetM; var paint = Vector3.Up * .02f;
      var any = false;
      foreach (var (from, to) in runs) {
        any = true;
        for (var i = from; i < to; i++) {
          var outL = Side(line[i + 1] - line[i]);
          RoadQuad(li[i], li[i + 1], ri[i + 1], ri[i], Vector3.Up, Asphalt);
          RoadQuad(left[i] + down, left[i + 1] + down, right[i + 1] + down, right[i] + down, Vector3.Down, Concrete);
          RoadQuad(left[i] + rise, left[i + 1] + rise, left[i + 1] + down, left[i] + down, outL, Concrete);   // fascia and parapet's back
          RoadQuad(right[i] + rise, right[i + 1] + rise, right[i + 1] + down, right[i] + down, -outL, Concrete);
          RoadQuad(li[i], li[i + 1], li[i + 1] + rise, li[i] + rise, -outL, Concrete);                        // the parapets' faces
          RoadQuad(ri[i], ri[i + 1], ri[i + 1] + rise, ri[i] + rise, outL, Concrete);
          RoadQuad(left[i] + rise, left[i + 1] + rise, li[i + 1] + rise, li[i] + rise, Vector3.Up, Concrete);  // and tops
          RoadQuad(right[i] + rise, right[i + 1] + rise, ri[i + 1] + rise, ri[i] + rise, Vector3.Up, Concrete);
          // Space broken lines by metres along the whole flyover, including where a chunk clips the run.
          var length = distance[i + 1] - distance[i];
          if (length > .001f)
            foreach (var (ml, mr, dashed) in marks) {
              if (!dashed) {
                RoadQuad(ml[i] + paint, ml[i + 1] + paint, mr[i + 1] + paint, mr[i] + paint, Vector3.Up, Lines);
                continue;
              }
              const float period = (float)(RoadMarkings.CentreDashM + RoadMarkings.CentreGapM);
              for (var start = Mathf.Floor(distance[i] / period) * period; start < distance[i + 1]; start += period) {
                float a = Math.Max(0, (start - distance[i]) / length);
                float b = Math.Min(1, (start + (float)RoadMarkings.CentreDashM - distance[i]) / length);
                if (b <= a) continue;
                RoadQuad(ml[i].Lerp(ml[i + 1], a) + paint, ml[i].Lerp(ml[i + 1], b) + paint,
                         mr[i].Lerp(mr[i + 1], b) + paint, mr[i].Lerp(mr[i + 1], a) + paint, Vector3.Up, Lines);
              }
            }
          if (i == 0) RoadQuad(left[0] + rise, right[0] + rise, right[0] + down, left[0] + down, line[0] - line[1], Concrete);
          if (i + 2 == line.Count) RoadQuad(left[i + 1] + rise, right[i + 1] + rise, right[i + 1] + down, left[i + 1] + down, line[i + 1] - line[i], Concrete);
        }
      }
      // lamps on the right-hand parapet, every RoadLampM of arc length from the deck's start, their arms over the carriageway
      double run = 0, next = RoadLampM / 2;
      for (var i = 0; i + 1 < d.Line.Length; i++) {
        var len = double.Hypot(d.Line[i + 1][0] - d.Line[i][0], d.Line[i + 1][1] - d.Line[i][1]);
        for (; next <= run + len; next += RoadLampM) {
          if (!OwnsSegment(d.Line, i)) continue;
          var t = (float)((next - run) / Math.Max(len, 1e-9));
          var foot = right[i].Lerp(right[i + 1], t).Lerp(ri[i].Lerp(ri[i + 1], t), .5f) + rise;
          var z = Side(line[i + 1] - line[i]); // towards the left: across the carriageway from the right parapet
          roadLamps.Add(new Transform3D(new Basis(Vector3.Up.Cross(z), Vector3.Up, z).Scaled(Vector3.One * 1.6f), foot)); // a 9 m column
        }
        run += len;
      }
      foreach (var (e, n, top, ue, un, cols) in Levels.RoadPiers(d, (pe, pn) => carriageways.Near(pe, pn, 0))) {
        if (!Inside(e, n)) continue;
        var soffit = (float)(top - Levels.RoadDeckDepthM);
        var along = new Vector3((float)ue, 0, (float)-un); var across = Side(along);
        var stood = false;
        foreach (var (ce, cn) in cols) {
          var ground = (float)hm.HeightAt(ce, cn);
          if (soffit - CrossheadM - ground < MinPierM) continue; // the deck is at grade here
          var foot = At(ce, cn, ground - .3);
          RoadBox(foot, across, along, (float)Levels.ColumnHalfM * 2, (float)Levels.ColumnHalfM * 2, soffit - CrossheadM - foot.Y + .05f, false);
          stood = true;
        }
        if (!stood) continue;
        RoadBox(At(e, n, soffit - CrossheadM), across, along, (float)d.Width - 1, CrossheadAlongM, CrossheadM, true);
        piers++; any = true;
      }
      return any;
    }

    // Stairs (R23): rising along the line, n = max(1, round(rise / 0.6)) units of X scale min(run / n, 4), each unit's foot at the last's
    // top; or, where run / n > 4, the n units spread along the line on the terrain, landings between. A handrail each side (R26).
    foreach (var s in levels.Stairs) {
      var raw = s.Line[0][2] <= s.Line[^1][2] ? s.Line : [.. s.Line.Reverse()];
      if (!OwnsSegment(s.Line, 0)) continue;
      stairs++;
      var pts = raw.Select(p => At(p[0], p[1], 0)).ToList();
      double run = 0;
      for (var i = 0; i + 1 < pts.Count; i++) run += Flat(pts[i + 1] - pts[i]);
      var rise = raw[^1][2] - raw[0][2];
      var n = Math.Max(1, (int)Math.Round(rise / StairUnitM));
      var spread = run / n > 4;
      var sx = Math.Min(run / n, 4);
      float sy = (float)(rise / (StairUnitM * n)), sz = (float)s.Width / 3, rail = (float)s.Width / 2 - StringM / 2 * sz;
      var gap = n > 1 ? (run - sx) / (n - 1) : 0;
      for (var k = 0; k < n; k++) {
        var s0 = !spread ? k * sx : n > 1 ? k * gap : (run - sx) / 2;
        var a = Along(pts, 0, pts.Count - 1, s0); var b = Along(pts, 0, pts.Count - 1, s0 + sx);
        var x = b - a;
        if (x.LengthSquared() < 1e-8f) continue;
        var (ae, an) = (a.X + oe, on - a.Z);
        var foot = a with { Y = spread ? (float)hm.HeightAt(ae, an) : (float)(raw[0][2] + k * StairUnitM * sy) };
        var z = Side(x);
        Put("stair-flight", new Transform3D(new Basis(x, Vector3.Up * sy, z * sz), foot + Vector3.Down * (SoffitM * sy)));
        var climb = x + Vector3.Up * (StairUnitM * sy);
        var post = .15f * sy + RailM; // the nosing line is 0.15 sy over the unit's foot at its start, the rail 0.9 m over that
        var u = x.Normalized();
        foreach (var side in new[] { -1f, 1f }) {
          var o = z * (rail * side);
          Put(Box, new Transform3D(new Basis(climb, Vector3.Up * BarM, z * BarM), foot + o + Vector3.Up * (post - BarM / 2)), Paint);
          Put(Box, new Transform3D(new Basis(u * BarM, Vector3.Up * post, z * BarM), foot + o - u * (BarM / 2)), Paint);
          if (spread || k == n - 1) Put(Box, new Transform3D(new Basis(u * BarM, Vector3.Up * post, z * BarM), foot + climb + o - u * (BarM / 2)), Paint);
        }
      }
    }

    // Sunken squares: a retaining wall WallM thick behind the ring (its face on the ring, facing in), Floor - 0.3 up to Street, coped
    // or balustraded along its centre.
    foreach (var sq in levels.Sunken) {
      var closed = sq.Ring.Append(sq.Ring[0]).ToArray();
      List<(int From, int To)> runs = [.. Levels.Segments(closed, c.E0, c.N0, c.E1, c.N1)];
      if (runs.Count == 0) continue;
      rings++;
      var ring = sq.Ring.Select(p => At(p[0], p[1], sq.Street)).ToList();
      double area = 0;
      for (var i = 0; i < ring.Count; i++) { var (p, q) = (ring[i], ring[(i + 1) % ring.Count]); area += p.X * q.Z - q.X * p.Z; }
      var outward = area > 0 ? -1f : 1f; // Side turns a tangent anticlockwise in (x, z): inward on an anticlockwise ring
      List<Vector3> face = [.. ring, ring[0]], back = Offset(ring, outward * WallM, true), mid = Offset(ring, outward * WallM / 2, true);
      back.Add(back[0]); mid.Add(mid[0]);
      var drop = Vector3.Down * (float)(sq.Street - sq.Floor + .3);
      var top = sq.Edge == "balustrade" ? "balustrade-stone" : "wall-coping";
      foreach (var (from, to) in runs) {
        for (var i = from; i < to; i++) {
          var outN = Side(face[i + 1] - face[i]) * outward;
          Quad(face[i], face[i + 1], face[i + 1] + drop, face[i] + drop, -outN, Stone);
          Quad(back[i], back[i + 1], back[i + 1] + drop, back[i] + drop, outN, Stone);
          Quad(face[i], face[i + 1], back[i + 1], back[i], Vector3.Up, Stone);
          Units(mid, i, i + 1, top); // a ring edge is a run
        }
      }
    }

    foreach (var (k, acc) in roadTiles) {
      var centre = Centre(k);
      var byMat = new Acc[mats]; for (var m = 0; m < mats; m++) byMat[m] = m == fin ? acc : new();
      var arrays = Arrays(byMat, centre);
      var name = $"Levels_{c.Id}_{k.Item1}_{k.Item2}_road";
      steps.Add(p => Node(p, name, arrays, models.Mats, centre, 0, RoadRangeM, 0, FadeM, true));
    }
    if (roadLamps.Count > 0) {
      var centre = roadLamps.Aggregate(Vector3.Zero, (s, t) => s + t.Origin) / roadLamps.Count;
      steps.Add(p => SceneryBuilder.Multi(p, $"Levels_{c.Id}_road_lamps", kit.Light, roadLamps, centre, RangeM * 2, kit.Detail == 2));
    }
    if (roadDecks > 0) steps.Add(_ => ChunkStreamer.Log.Post($"[levels] chunk {c.Id}: {roadDecks} road decks, {roadTiles.Values.Sum(a => a.I.Count) / 3} tris, {roadLamps.Count} lamps"));
    if (tiles.Count == 0 && instances.Count == 0) return;
    // A tile's merged mesh: LOD0 to LodM, cross-fading to the LOD1 there, out to RangeM; its run parts' MultiMeshes (as SceneryBuilder's
    // props: the same switch and range), casting no shadow (thin bars, many of them). Each step's main-thread time goes to the log line,
    // which the chunk's last step posts (ChunkStreamer.Log): a slow upload shows there without --perf.
    var shadow = kit.Detail == 2;
    var report = new Dictionary<(int, int), (int Near, int Far, int Draws, int Units, double Ms)>();
    void Note((int, int) k, int near, int far, int draws, int units) {
      var r = report.GetValueOrDefault(k);
      report[k] = (r.Near + near, r.Far + far, r.Draws + draws, r.Units + units, r.Ms);
    }
    void Timed((int, int) k, Action<Node3D> step) => steps.Add(p => {
      var t = System.Diagnostics.Stopwatch.GetTimestamp();
      step(p);
      var r = report[k]; report[k] = r with { Ms = r.Ms + System.Diagnostics.Stopwatch.GetElapsedTime(t).TotalMilliseconds };
    });
    Vector3 Centre((int X, int Z) k) => new((k.X + .5f) * TileM, 0, (k.Z + .5f) * TileM);
    foreach (var (k, t) in tiles) {
      var centre = Centre(k);
      var near = Arrays(t.Near, centre); var far = Arrays(t.Far, centre);
      Note(k, t.Near.Sum(a => a.I.Count) / 3, t.Far.Sum(a => a.I.Count) / 3, near.Count(a => a is not null), 0);
      var name = $"Levels_{c.Id}_{k.Item1}_{k.Item2}";
      Timed(k, p => Node(p, name, near, models.Mats, centre, 0, LodM, 0, FadeM, shadow));
      Timed(k, p => Node(p, name + "_far", far, models.Mats, centre, LodM, RangeM, FadeM, 0, shadow));
    }
    foreach (var ((k, model), xf) in instances) {
      var run = models.Runs[model];
      Note(k, xf.Count * run.NearTris, xf.Count * run.FarTris, run.Draws, xf.Count);
      foreach (var step in SceneryBuilder.LodPropSteps($"Levels_{c.Id}_{k.Item1}_{k.Item2}_{model}", run.Near, run.Far, xf, Centre(k), shadow: false))
        Timed(k, step);
    }
    var buildMs = worker.Elapsed.TotalMilliseconds;
    steps.Add(_ => ChunkStreamer.Log.Post($"[levels] chunk {c.Id}: {decks} decks ({piers} piers), {stairs} stairs, {rings} sunken; built {buildMs:0.0} ms; tiles "
      + "LOD0/LOD1 tris, near-node draw calls, run units, main-thread ms: "
      + string.Join("; ", report.Select(r => $"({r.Key.Item1},{r.Key.Item2}) {r.Value.Near}/{r.Value.Far} tris {r.Value.Draws} draws {r.Value.Units} units {r.Value.Ms:0.00} ms"))));
  }

  static Run MakeRun(ArrayMesh near, ArrayMesh far) => new(near, far, Tris(near), Tris(far), near.GetSurfaceCount());

  /// <summary>A kit mesh's triangles (its LOD's, as the GPU draws them).</summary>
  static int Tris(ArrayMesh m) => Enumerable.Range(0, m.GetSurfaceCount()).Sum(s => m.SurfaceGetArrayIndexLen(s) / 3);

  /// <summary>Horizontal length.</summary>
  static double Flat(Vector3 v) => Math.Sqrt(v.X * v.X + v.Z * v.Z);

  /// <summary>The horizontal unit normal to <paramref name="v"/>, a quarter turn anticlockwise in (x, z): Basis(v, Up, Side(v)) is right-handed.</summary>
  static Vector3 Side(Vector3 v) { var s = new Vector3(-v.Z, 0, v.X); return s.LengthSquared() < 1e-12f ? Vector3.Back : s.Normalized(); }

  /// <summary>The point <paramref name="s"/> m (horizontally) along pts[from..to], clamped to its ends.</summary>
  static Vector3 Along(List<Vector3> pts, int from, int to, double s) {
    for (var i = from; i < to; i++) {
      var len = Flat(pts[i + 1] - pts[i]);
      if (s <= len || i + 1 == to) return pts[i].Lerp(pts[i + 1], len < 1e-9 ? 1 : (float)Math.Clamp(s / len, 0, 1));
      s -= len;
    }
    return pts[to];
  }

  /// <summary>The polyline offset <paramref name="d"/> m to Side (mitred, the mitre held to twice the offset), heights kept.</summary>
  static List<Vector3> Offset(List<Vector3> pts, float d, bool closed) {
    var n = pts.Count; var o = new List<Vector3>(n);
    for (var i = 0; i < n; i++) {
      var prev = closed ? pts[(i + n - 1) % n] : pts[Math.Max(i - 1, 0)];
      var next = closed ? pts[(i + 1) % n] : pts[Math.Min(i + 1, n - 1)];
      Vector3 s1 = Side(pts[i] - prev), s2 = Side(next - pts[i]);
      if (!closed && i == 0) s1 = s2;
      if (!closed && i == n - 1) s2 = s1;
      var m = s1 + s2;
      var miter = m.LengthSquared() < 1e-6f ? s2 : m.Normalized() / Math.Max(.5f, m.Normalized().Dot(s2));
      o.Add(pts[i] + miter * d);
    }
    return o;
  }

  static double SegmentDistance(double[] a, double[] b, double e, double n) {
    double de = b[0] - a[0], dn = b[1] - a[1], len2 = de * de + dn * dn;
    var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - a[0]) * de + (n - a[1]) * dn) / len2, 0, 1);
    return double.Hypot(e - a[0] - de * t, n - a[1] - dn * t);
  }

  /// <summary>Each material's merged arrays round <paramref name="centre"/>; null where the tile has none of it.</summary>
  static Godot.Collections.Array?[] Arrays(Acc[] accs, Vector3 centre) => [.. accs.Select(a => {
    if (a.I.Count == 0) return null;
    var arrays = new Godot.Collections.Array();
    arrays.Resize((int)Mesh.ArrayType.Max);
    arrays[(int)Mesh.ArrayType.Vertex] = a.V.Select(p => p - centre).ToArray();
    arrays[(int)Mesh.ArrayType.Normal] = a.N.ToArray();
    arrays[(int)Mesh.ArrayType.Color] = a.C.ToArray();
    arrays[(int)Mesh.ArrayType.Index] = a.I.ToArray();
    return arrays;
  })];

  /// <summary>A merged tile as a node, a surface per material, seen from <paramref name="begin"/> to <paramref name="end"/> m (as
  /// ParkKitDressing.Node).</summary>
  static void Node(Node parent, string name, Godot.Collections.Array?[] arrays, Material[] mats, Vector3 centre, float begin, float end,
      float beginFade, float endFade, bool shadow) {
    using var mesh = new ArrayMesh { ResourceName = "levels" }; // the lane check names it
    for (var m = 0; m < arrays.Length; m++) {
      if (arrays[m] is not { } a) continue;
      mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, a);
      mesh.SurfaceSetMaterial(mesh.GetSurfaceCount() - 1, mats[m]);
      a.Dispose();
    }
    parent.AddChild(new MeshInstance3D { Name = name, Mesh = mesh, Position = centre, VisibilityRangeBegin = begin, VisibilityRangeEnd = end,
      VisibilityRangeBeginMargin = beginFade, VisibilityRangeEndMargin = endFade,
      VisibilityRangeFadeMode = RenderingServer.GetCurrentRenderingMethod() == "forward_plus" ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off });
  }
}
