using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>1.4's road structures (road_structures.json, worldbuild/road_structures.py) along the ridden roads: a ridden bridge's or
/// viaduct's deck (its slab and soffit under the road ribbon, a footway each side, fascias, abutments with wing walls at its ends and
/// blade piers), the bridges over a ridden road (deck, soffit, parapets, abutment walls either side of the road), cutting retaining
/// walls, the shrub fringe along an embankment's toe, and the barriers: W-beam at verges, a concrete step barrier on a dual
/// carriageway's central reservation. Slabs and walls are flat-shaded quads in the art bible's concrete, brick and stone; parapets and
/// barriers are tools/assets/road_structures.py's rs- kit (game/assets/manifest/road-structures.json: x along the run from 0 to its
/// length, feet at y 0, the traffic face at z 0 and the piece in +z; the step barrier centred), each piece's weathering states rolled
/// per piece (PropVariation's seed) and its faces in the other states dropped. Everything is merged into one mesh per 250 m tile and
/// material, casting shadows, out to RangeM. A chunk builds the pieces whose midpoints it holds (RoadStructuresData.Holds).</summary>
internal static class RoadStructuresDressing {
  const float TileM = 250, RangeM = 900, FadeM = 20, FootwayM = .12f, SkinM = .03f, WingM = 6, AbutT = 1.5f, PierT = 1.0f,
    WallT = .5f, PortalT = 1.2f, ShrubStepM = 2.6f, ShrubRange = 320;
  /// <summary>The rs- kit (AssetLibrary keeps their arrays: they are merged on workers).</summary>
  internal static readonly string[] Names = ["rs-wbeam-2m", "rs-wbeam-2m-dent", "rs-wbeam-end", "rs-step-barrier-2m", "rs-step-barrier-end",
    "rs-parapet-concrete-2m", "rs-parapet-concrete-2m-old", "rs-parapet-brick-2m", "rs-parapet-brick-pier", "rs-parapet-steel-2m"];

  static readonly Color Steel = Color.FromHtml("455964").SrgbToLinear(), Bearing = Color.FromHtml("34393e").SrgbToLinear();
  static readonly Color Concrete = Color.FromHtml("bdb4a5").SrgbToLinear(), Soffit = Color.FromHtml("8f887d").SrgbToLinear(),
    Paving = Color.FromHtml("c9c0b1").SrgbToLinear(), Brick = Color.FromHtml("8a4e3a").SrgbToLinear(),
    Coping = Color.FromHtml("dacbb1").SrgbToLinear(), Earth = Color.FromHtml("6f6452").SrgbToLinear();

  /// <summary>A kit piece's triangles by material, with each vertex's UV2 state code (0: always shown).</summary>
  internal sealed record Part(Sub?[] ByMat, float Length, Aabb Box);
  /// <summary>A piece's faces of one material; Code: each vertex's state code, Slot: its paint slot (UV2.x 0.25, 0.5, 0.75: 1-3; 0 fixed).</summary>
  internal sealed record Sub(Vector3[] V, Vector3[] N, Color[] C, int[] Code, int[] I, int[]? Slot = null);
  internal sealed record Models(Dictionary<string, Part> Parts, Material[] Mats, int Finish);

  /// <summary>The kit out of the loaded urban kit (main thread, at load); null when it is missing.</summary>
  internal static Models? Load(Dictionary<string, ArrayMesh> urban) => Load(urban, Names);

  /// <summary>Kit pieces <paramref name="names"/> as data for merging on workers (RailwayDressing's too); null when none is there.</summary>
  internal static Models? Load(Dictionary<string, ArrayMesh> urban, IEnumerable<string> names) {
    var mats = new List<Material>();
    var parts = new Dictionary<string, Part>();
    foreach (var name in names) {
      if (!urban.TryGetValue(name, out var mesh)) continue;
      var by = new List<(int Mat, Sub S)>();
      var surfaces = AssetLibrary.Surfaces(mesh);
      for (var s = 0; s < surfaces.Count; s++) {
        var a = surfaces[s];
        var mat = mesh.SurfaceGetMaterial(s) ?? SceneryBuilder.KitMat;
        var k = mats.FindIndex(m => m.ResourceName == mat.ResourceName);
        if (k < 0) { mats.Add(mat); k = mats.Count - 1; }
        var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
        var c = a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil ? [.. Enumerable.Repeat(Colors.White, v.Length)] : a[(int)Mesh.ArrayType.Color].AsColorArray();
        var uv2 = a[(int)Mesh.ArrayType.TexUV2].VariantType == Variant.Type.Nil ? null : a[(int)Mesh.ArrayType.TexUV2].AsVector2Array();
        var code = uv2 is null ? new int[v.Length] : [.. uv2.Select(q => q.Y >= .25f ? 0 : (int)MathF.Round(q.Y * 256))];
        var slot = uv2 is null ? new int[v.Length] : [.. uv2.Select(q => (int)MathF.Round(q.X * 4) is var k and >= 1 and <= 3 ? k : 0)];
        var idx = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [.. Enumerable.Range(0, v.Length)] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
        by.Add((k, new(v, a[(int)Mesh.ArrayType.Normal].AsVector3Array(), c, code, idx, slot)));
      }
      var subs = new Sub?[by.Max(b => b.Mat) + 1];
      foreach (var g in by.GroupBy(b => b.Mat)) { // a piece's surfaces of one material joined
        List<Vector3> v = [], n = []; List<Color> c = []; List<int> code = [], i = [], slot = [];
        foreach (var (_, s) in g) {
          i.AddRange(s.I.Select(x => x + v.Count)); v.AddRange(s.V); n.AddRange(s.N); c.AddRange(s.C); code.AddRange(s.Code); slot.AddRange(s.Slot!);
        }
        subs[g.Key] = new([.. v], [.. n], [.. c], [.. code], [.. i], [.. slot]);
      }
      parts[name] = new(subs, mesh.GetAabb().End.X, mesh.GetAabb());
    }
    if (parts.Count == 0) return null;
    var finish = mats.FindIndex(m => m.ResourceName == "London Finish");
    if (finish < 0) { mats.Add(SceneryBuilder.KitMat); finish = mats.Count - 1; }
    var all = mats.ToArray();
    RichMaterials.Structure(all, finish); // brick, concrete and stone parapets, viaducts and walls (Ultra)
    return new(parts, all, finish);
  }

  internal sealed class Acc {
    public readonly List<Vector3> V = [], N = []; public readonly List<Color> C = []; public readonly List<int> I = [];
    /// <summary>A flat quad a-b-c-d (round its edge), its front towards <paramref name="want"/>.</summary>
    public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 want, Color col) {
      var n = (b - a).Cross(d - a);
      if (n.LengthSquared() < 1e-12f) n = (c - b).Cross(a - b);
      if (n.LengthSquared() < 1e-12f) return;
      n = n.Normalized(); if (n.Dot(want) < 0) n = -n;
      var k = V.Count;
      V.AddRange([a, b, c, d]); N.AddRange([n, n, n, n]); C.AddRange([col, col, col, col]);
      var flip = (c - a).Cross(b - a).Dot(n) < 0; // Godot's front face is clockwise
      I.AddRange(flip ? [k, k + 2, k + 1, k, k + 3, k + 2] : [k, k + 1, k + 2, k, k + 2, k + 3]);
    }
    /// <summary>A kit piece placed by <paramref name="xf"/> (a mirroring one has its winding swapped), its faces whose state code
    /// <paramref name="shows"/> refuses dropped, its painted faces (authored white) tinted by <paramref name="paint"/> (linear, a slot's
    /// colour: null keeps it), its colours darkened by <paramref name="wear"/>.</summary>
    public void Add(Sub s, Transform3D xf, Func<int, bool> shows, float wear, Color?[]? paint = null) {
      var normal = xf.Basis.Inverse().Transposed();
      var mirror = xf.Basis.Determinant() < 0;
      var k = V.Count;
      V.AddRange(s.V.Select(p => xf * p));
      N.AddRange(s.N.Select(q => (normal * q).Normalized()));
      C.AddRange(paint is null || s.Slot is null ? s.C.Select(c => c.Darkened(wear))
        : s.C.Select((c, j) => (s.Slot[j] > 0 && paint[s.Slot[j] - 1] is { } t ? c * t : c).Darkened(wear)));
      for (var t = 0; t + 2 < s.I.Length; t += 3) {
        int a = s.I[t], b = s.I[t + 1], c = s.I[t + 2];
        if (!shows(s.Code[a])) continue;
        I.AddRange(mirror ? [k + a, k + c, k + b] : [k + a, k + b, k + c]);
      }
    }
  }

  /// <summary>One chunk's road structures.</summary>
  internal static void Chunk(Steps steps, WorldData chunk, Heightmap hm, ChunkInfo c, WorldKit kit) {
    var rs = kit.RoadStructures;
    if (!rs.Any || chunk.Area != WorldLoader.NetworkArea) return;
    var models = kit.RoadStructureModels;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    Vector3 At(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
    Vector3 P(double[] p, double dh = 0) => At(p[0], p[1], p[2] + dh);
    bool Holds(double[][] line) => RoadStructuresData.Holds(line, c.E0, c.N0, c.E1, c.N1);
    double Ground(double e, double n) { var h = hm.HeightAt(e, n); return double.IsFinite(h) ? h : double.NaN; }
    var materials = models?.Mats ?? [SceneryBuilder.KitMat];
    if (rs.Spans.Any(s => s.Over == "tunnel" && Holds(s.Line)))
      materials = [.. materials, new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, AlbedoColor = new Color(1, .95f, .82f) }];
    var mats = Math.Max(1, materials.Length); var fin = models?.Finish ?? 0;
    var tiles = new Dictionary<(int, int), Acc[]>();
    static (int, int) Key(Vector3 p) => ((int)MathF.Floor(p.X / TileM), (int)MathF.Floor(p.Z / TileM));
    Acc[] TileAt(Vector3 p) => tiles.TryGetValue(Key(p), out var t) ? t : tiles[Key(p)] = [.. Enumerable.Range(0, mats).Select(_ => new Acc())];
    void Quad(Vector3 a, Vector3 b, Vector3 cc, Vector3 d, Vector3 want, Color col) => TileAt(a)[fin].Quad(a, b, cc, d, want, col);
    // a box (game frame) from its foot's four corners up to its top's (the same corners raised to their own heights)
    void Prism(Vector3[] foot, Vector3[] top, Color col, bool bottom = false) {
      var mid = (foot[0] + foot[2]) / 2;
      for (var i = 0; i < 4; i++) { var j = (i + 1) % 4; Quad(foot[i], foot[j], top[j], top[i], (foot[i] + foot[j]) / 2 - mid, col); }
      Quad(top[0], top[1], top[2], top[3], Vector3.Up, col);
      if (bottom) Quad(foot[0], foot[1], foot[2], foot[3], Vector3.Down, col);
    }
    var counts = new Dictionary<string, int>();
    void Count(string k, int n = 1) => counts[k] = counts.GetValueOrDefault(k) + n;
    // kit pieces end to end along a BNG line (at the line's heights), the piece's +z towards away (BNG, unit, per piece), rolled per piece
    void Run(double[][] line, string model, Func<double[], double[], (double E, double N)> away, string? end = null, string? alt = null, double dh = 0) {
      if (models is null || !models.Parts.TryGetValue(model, out var part)) return;
      var endPart = end is not null ? models.Parts.GetValueOrDefault(end) : null;
      var pieces = RoadStructuresData.Pieces(line, part.Length, endPart?.Length ?? 0);
      var ends = endPart is not null && pieces.Count >= 3 && Math.Abs(Dist(pieces[0]) - endPart.Length) < .01;
      for (var k = 0; k < pieces.Count; k++) {
        var (a, b) = pieces[k];
        var seed = PropVariation.Seed(model, a[0], a[1]);
        var name = alt is not null && models.Parts.ContainsKey(alt) && PropVariation.Pcg(seed) % 5 == 0 ? alt : model; // a dented or older piece one in five
        if (ends && (k == 0 || k == pieces.Count - 1)) name = end!;
        var p = models.Parts[name];
        var (ae, an) = away(a, b);
        Vector3 pa = P(a, dh), pb = P(b, dh);
        var along = pb - pa;
        if (new Vector2(along.X, along.Z).LengthSquared() < 1e-4f) continue;
        var z = At(a[0] + ae, a[1] + an, a[2]) - At(a[0], a[1], a[2]); z.Y = 0;
        var x = along / p.Length;
        if (ends && k == pieces.Count - 1) { pa = pb; x = -x; } // the far end piece mirrored along the run
        var xf = new Transform3D(new Basis(x, Vector3.Up, z.Normalized()), pa);
        var states = (int)(PropVariation.Pcg(seed ^ 0x9E3779B9u) & 0x3FFF);
        bool Shows(int code) => code == 0 || ((code - 1) & 7 & 1 << ((states >> (2 * ((code - 1) >> 3)) & 3) % 3)) != 0;
        var wear = (float)(PropVariation.Pcg(seed ^ 0x85EBCA6Bu) / 4294967296.0 * .25);
        var acc = TileAt(pa);
        for (var m = 0; m < p.ByMat.Length; m++) if (p.ByMat[m] is { } s) acc[m].Add(s, xf, Shows, wear);
        Count(name.StartsWith("rs-wbeam") ? "wbeam m" : name.StartsWith("rs-step") ? "step m" : "parapet m", (int)Math.Round(along.Length()));
      }
    }
    static double Dist((double[] A, double[] B) p) => Math.Sqrt((p.B[0] - p.A[0]) * (p.B[0] - p.A[0]) + (p.B[1] - p.A[1]) * (p.B[1] - p.A[1]));
    static (double E, double N) Left(double[] a, double[] b) {
      double de = b[0] - a[0], dn = b[1] - a[1], l = Math.Max(1e-9, Math.Sqrt(de * de + dn * dn));
      return (-dn / l, de / l);
    }
    static (double E, double N) Right(double[] a, double[] b) { var (e, n) = Left(a, b); return (-e, -n); }
    // the line offset d to its left (BNG, each point by its neighbours' chord), heights kept
    static double[][] Offset(double[][] line, double d) => [.. line.Select((p, i) => {
      var (e, n) = Left(line[Math.Max(0, i - 1)], line[Math.Min(line.Length - 1, i + 1)]);
      return new[] { p[0] + e * d, p[1] + n * d, p[2] };
    })];

    foreach (var deck in rs.Decks.Where(d => Holds(d.Line))) {
      AssetLibrary.CheckAbandon();
      Count("decks");
      var l = deck.Line; var n = l.Length; var half = deck.Half; var depth = (float)deck.Depth;
      double[][] left = Offset(l, half), right = Offset(l, -half);
      // The iron span includes its own footways, piers and balustrades.
      bool iron = deck.Edge == "holborn-viaduct" && kit.Heritage.Contains(deck.Edge);
      bool OnSpan(int i) => iron && Math.Abs(l[i][0] - 531580.5) < 20;
      var slight = deck.Parapet == "steel" && half < 4.5;
      var foot = slight ? 0 : 1.5;
      double[][] innerL = Offset(l, half - foot), innerR = Offset(l, -(half - foot));
      for (var i = 0; i + 1 < n; i++) {
        if (OnSpan(i) && OnSpan(i + 1)) continue;
        // the deck's top under the ribbon (a skin below it), the footways (a kerb up), the fascias and the soffit
        Quad(P(innerL[i], -SkinM), P(innerL[i + 1], -SkinM), P(innerR[i + 1], -SkinM), P(innerR[i], -SkinM), Vector3.Up, Concrete);
        if (foot > 0) {
          var fw = FootwayM;
          Quad(P(left[i], fw), P(left[i + 1], fw), P(innerL[i + 1], fw), P(innerL[i], fw), Vector3.Up, Paving);
          Quad(P(right[i], fw), P(right[i + 1], fw), P(innerR[i + 1], fw), P(innerR[i], fw), Vector3.Up, Paving);
          Quad(P(innerL[i], fw), P(innerL[i + 1], fw), P(innerL[i + 1], -SkinM), P(innerL[i], -SkinM), P(l[i]) - P(innerL[i]), Concrete);
          Quad(P(innerR[i], fw), P(innerR[i + 1], fw), P(innerR[i + 1], -SkinM), P(innerR[i], -SkinM), P(l[i]) - P(innerR[i]), Concrete);
        }
        if (foot > 0 && kit.Detail > 0) {
          // A dressed nosing and a recessed drainage joint run along each footway.
          foreach (var (kerb, edge) in new[] { (innerL, left), (innerR, right) }) {
            Vector3 Strip(int j, float x) => P(kerb[j], FootwayM + .006).Lerp(P(edge[j], FootwayM + .006), x);
            Quad(Strip(i, 0), Strip(i + 1, 0), Strip(i + 1, .14f), Strip(i, .14f), Vector3.Up, Coping);
            Quad(Strip(i, .14f), Strip(i + 1, .14f), Strip(i + 1, .17f), Strip(i, .17f), Vector3.Up, Soffit);
          }
        }
        var top = foot > 0 ? FootwayM : -SkinM;
        Quad(P(left[i], top), P(left[i + 1], top), P(left[i + 1], -depth), P(left[i], -depth), P(left[i]) - P(l[i]), Concrete);
        Quad(P(right[i], top), P(right[i + 1], top), P(right[i + 1], -depth), P(right[i], -depth), P(right[i]) - P(l[i]), Concrete);
        Quad(P(left[i], -depth), P(left[i + 1], -depth), P(right[i + 1], -depth), P(right[i], -depth), Vector3.Down, Soffit);
      }
      // the abutments: a wall across each end from the soffit down to the ground, wing walls back along the bank either side
      for (var k = 0; k < 2; k++) {
        if (!deck.Ends[k]) continue;
        int i0 = k == 0 ? 0 : n - 1, i1 = k == 0 ? 1 : n - 2;
        double de = l[i0][0] - l[i1][0], dn = l[i0][1] - l[i1][1], len = Math.Max(1e-9, Math.Sqrt(de * de + dn * dn));
        de /= len; dn /= len; // outward, off the deck's end
        var g = deck.Ground[i0] ?? Ground(l[i0][0], l[i0][1]);
        if (!double.IsFinite(g)) g = l[i0][2] - 4;
        var bottom = Math.Min(g, l[i0][2] - depth) - .5;
        double[] Pt(double[] p, double back, double across, double h) {
          var (le, ln) = Left(l[i1], l[i0]);
          return [p[0] + de * back + le * across, p[1] + dn * back + ln * across, h];
        }
        var top = l[i0][2] - depth;
        Vector3[] f = [P(Pt(l[i0], 0, half, bottom)), P(Pt(l[i0], 0, -half, bottom)), P(Pt(l[i0], AbutT, -half, bottom)), P(Pt(l[i0], AbutT, half, bottom))];
        Vector3[] t = [P(Pt(l[i0], 0, half, top)), P(Pt(l[i0], 0, -half, top)), P(Pt(l[i0], AbutT, -half, l[i0][2] - SkinM)), P(Pt(l[i0], AbutT, half, l[i0][2] - SkinM))];
        Prism(f, t, Concrete);
        foreach (var s in new[] { 1.0, -1.0 }) { // a wing wall: the deck's fascia carried WingM back, its top falling to the bank
          var o = s * half;
          var gw = Ground(Pt(l[i0], WingM, o, 0)[0], Pt(l[i0], WingM, o, 0)[1]);
          var endTop = double.IsFinite(gw) ? Math.Max(gw, l[i0][2] - 1.0) : l[i0][2] - 1.0;
          Vector3[] wf = [P(Pt(l[i0], 0, o, bottom)), P(Pt(l[i0], WingM, o, bottom)), P(Pt(l[i0], WingM, o + s * WallT, bottom)), P(Pt(l[i0], 0, o + s * WallT, bottom))];
          Vector3[] wt = [P(Pt(l[i0], 0, o, l[i0][2] - SkinM)), P(Pt(l[i0], WingM, o, endTop)), P(Pt(l[i0], WingM, o + s * WallT, endTop)), P(Pt(l[i0], 0, o + s * WallT, l[i0][2] - SkinM))];
          Prism(wf, wt, Concrete);
        }
        Count("abutments");
      }
      // the piers: a blade across the deck under its soffit, from below the ground
      foreach (var i in deck.Piers) {
        if (OnSpan(i)) continue;
        var g = deck.Ground[i] ?? Ground(l[i][0], l[i][1]);
        if (!double.IsFinite(g)) continue;
        var (te, tn) = Right(l[i - 1], l[i + 1]); (te, tn) = (tn, -te); // along the deck
        var (le, ln) = Left(l[i - 1], l[i + 1]);
        var w = Math.Max(1.0, half - 1.5);
        double[] C(double a, double s, double h) => [l[i][0] + te * a + le * s, l[i][1] + tn * a + ln * s, h];
        var low = g - .5; var high = l[i][2] - depth;
        if (high - low < .5) continue;
        Prism([P(C(-PierT / 2, w, low)), P(C(PierT / 2, w, low)), P(C(PierT / 2, -w, low)), P(C(-PierT / 2, -w, low))],
              [P(C(-PierT / 2, w, high)), P(C(PierT / 2, w, high)), P(C(PierT / 2, -w, high)), P(C(-PierT / 2, -w, high))], Concrete);
        if (kit.Detail > 0 && high - low > 1.6) {
          Vector3[] Cap(double h, double r, double reach) =>
            [P(C(-r, reach, h)), P(C(r, reach, h)), P(C(r, -reach, h)), P(C(-r, -reach, h))];
          Prism(Cap(high - .66, .52, w), Cap(high - .21, .87, w + .42), Concrete, bottom: true);
          Prism(Cap(high - .21, .74, w + .26), Cap(high - .025, .74, w + .26), Bearing);
        }
        Count("piers");
      }
      // the parapets, where the lane rule and the junctions let them stand
      var model = deck.Parapet switch { "brick" => "rs-parapet-brick-2m", "steel" => "rs-parapet-steel-2m", _ => "rs-parapet-concrete-2m" };
      var dh = foot > 0 ? FootwayM : 0;
      foreach (var (side, sgn) in new[] { (left, 1), (right, -1) })
        foreach (var run in Runs(iron ? deck.Rails.Select((on, i) => on && !OnSpan(i)).ToArray() : deck.Rails)) {
          var seg = side[run.A..run.B];
          if (seg.Length < 2) continue;
          // the parapet's inner face at the deck's edge, the piece outward: its +z away from the centreline
          Run(seg, model, sgn > 0 ? Left : Right, deck.Parapet == "brick" ? "rs-parapet-brick-pier" : null,
            deck.Parapet == "concrete" ? "rs-parapet-concrete-2m-old" : null, dh);
        }
    }

    foreach (var span in rs.Spans.Where(s => Holds(s.Line))) {
      AssetLibrary.CheckAbandon();
      Count("spans");
      var l = span.Line;
      double[] a = l[0], b = l[^1];
      double de = b[0] - a[0], dn = b[1] - a[1], len = Math.Sqrt(de * de + dn * dn);
      if (len < .5) { (de, dn, len) = (1, 0, 1); }
      de /= len; dn /= len;
      double le = -dn, ln = de; // across the road
      var road = l.Min(p => p[2]);
      // the deck across the road from reach to reach, its soffit SpanClear over the road at least
      double[] Q(double[] p, double across, double h, double back = 0) => [p[0] + le * across - de * back, p[1] + ln * across - dn * back, h];
      Vector3[] Box(double h) => [P(Q(a, span.Reach, h)), P(Q(b, span.Reach, h)), P(Q(b, -span.Reach, h)), P(Q(a, -span.Reach, h))];
      bool tunnel = span.Over == "tunnel";
      bool girders = !tunnel && kit.Detail > 0 && len > 2 && span.Top - span.Soffit > .7;
      var slab = span.Soffit + (girders ? .35 : 0);
      Prism(Box(slab), Box(span.Top), Concrete, bottom: true);
      // Cross-girders run perpendicular to the ridden road. Recess the underside to retain the surveyed clearance.
      if (girders) {
        var metal = span.Over == "railway" ? Steel : Soffit;
        Vector3[] Beam(double centre, double width, double reach, double h) =>
          [P(Q(a, -reach, h, -centre + width / 2)), P(Q(a, reach, h, -centre + width / 2)),
           P(Q(a, reach, h, -centre - width / 2)), P(Q(a, -reach, h, -centre - width / 2))];
        var bays = Math.Max(2, (int)Math.Ceiling(len / 2.4));
        for (int j = 0; j <= bays; j++) {
          var x = j * len / bays;
          Prism(Beam(x, .32, span.Walls + .1, span.Soffit), Beam(x, .32, span.Walls + .1, span.Soffit + .09), metal, bottom: true);
          Prism(Beam(x, .13, span.Walls + .1, span.Soffit + .09), Beam(x, .13, span.Walls + .1, span.Soffit + .35), metal);
          if (j != 0 && j != bays) continue;
          Prism(Beam(x, .22, span.Reach, span.Top - .25), Beam(x, .22, span.Reach, span.Top - .08), Coping, bottom: true);
        }
      }
      // the abutment (portal) walls either side of the road, the road's length along, from under the road to the soffit
      foreach (var s in new[] { 1.0, -1.0 }) {
        var o = s * span.Walls; var o2 = s * (span.Walls + PortalT);
        Vector3[] f = [P(Q(a, o, road - .5, 1)), P(Q(b, o, road - .5, -1)), P(Q(b, o2, road - .5, -1)), P(Q(a, o2, road - .5, 1))];
        Vector3[] t = [P(Q(a, o, span.Soffit, 1)), P(Q(b, o, span.Soffit, -1)), P(Q(b, o2, span.Soffit, -1)), P(Q(a, o2, span.Soffit, 1))];
        Prism(f, t, span.Over == "railway" ? Brick : Concrete);
        if (tunnel) {
          // A blue band on each wall and twin rows of strip lights along the soffit.
          Vector3 Wall(double[] p, double h) => P(Q(p, o - s * .02, span.Soffit - h));
          Quad(Wall(a, 1), Wall(b, 1), Wall(b, 1.4), Wall(a, 1.4), P(a) - f[0], Color.FromHtml("24648d").SrgbToLinear());
          for (double x = 2; x + 3 < len; x += 7) {
            Vector3 Lamp(double d, double w) => P(Q(a, s * w, span.Soffit - .05, -d));
            var p = Lamp(x, 2);
            TileAt(p)[^1].Quad(p, Lamp(x, 2.3), Lamp(x + 3, 2.3), Lamp(x + 3, 2), Vector3.Down, Colors.White);
          }
        }
        if (girders) {
          var cap = t.Select(v => v + Vector3.Up * (float)(slab - span.Soffit)).ToArray();
          Prism(t, cap, Coping);
        }
      }
      // a parapet along each of its sides (across the road), on top, facing in
      var model = span.Parapet == "brick" ? "rs-parapet-brick-2m" : "rs-parapet-concrete-2m";
      Run([Q(a, -span.Reach, span.Top), Q(a, span.Reach, span.Top)], model, (p, q) => (-de, -dn));
      Run([Q(b, span.Reach, span.Top), Q(b, -span.Reach, span.Top)], model, (p, q) => (de, dn));
    }

    foreach (var wall in rs.Walls.Where(w => Holds(w.Line))) {
      AssetLibrary.CheckAbandon();
      Count("walls");
      var l = wall.Line; var sgn = wall.Side == "left" ? 1.0 : -1.0;
      var back = Offset(l, sgn * WallT);
      var col = wall.Kind == "brick" ? Brick : Concrete;
      for (var i = 0; i + 1 < l.Length; i++) {
        double h0 = Math.Max(wall.Top[i], l[i][2] + .5), h1 = Math.Max(wall.Top[i + 1], l[i + 1][2] + .5);
        Vector3[] f = [P(l[i], -.3), P(l[i + 1], -.3), P(back[i + 1], -.3), P(back[i], -.3)];
        Vector3[] t = [At(l[i][0], l[i][1], h0), At(l[i + 1][0], l[i + 1][1], h1), At(back[i + 1][0], back[i + 1][1], h1), At(back[i][0], back[i][1], h0)];
        Prism(f, t, col);
        // Continuous projecting cap and stone plinth. Close the return onto the upper pavement.
        var out0 = (t[0] - t[3]).Normalized();
        var out1 = (t[1] - t[2]).Normalized();
        Vector3[] cap = [t[0] + out0 * .08f, t[1] + out1 * .08f, t[2] - out1 * .08f, t[3] - out0 * .08f];
        Prism(cap, [.. cap.Select(v => v + Vector3.Up * .17f)], Coping);
        var a = f[0] + out0 * .06f;
        var b = f[1] + out1 * .06f;
        Vector3[] baseRing = [a, b, f[1] - out1 * .08f, f[0] - out0 * .08f];
        Prism(baseRing, [.. baseRing.Select(v => v + Vector3.Up * .77f)], Concrete);
        if (wall.Id.Contains(":cut-")) {
          // Close the return at the ends too. The road grid was lowered underneath this ledge.
          var outerA = t[3] - out0 * 3.2f;
          var outerB = t[2] - out1 * 3.2f;
          Quad(t[3], t[2], outerB, outerA, Vector3.Up, Paving);
          if (i == 0) Quad(t[3], outerA, f[3] - out0 * 3.2f, f[3], f[0] - f[1], col);
          if (i == l.Length - 2) Quad(t[2], outerB, f[2] - out1 * 3.2f, f[2], f[1] - f[0], col);
        }
      }
    }

    foreach (var bar in rs.Barriers.Where(b => Holds(b.Line))) {
      AssetLibrary.CheckAbandon();
      if (bar.Kind == "step") Run(bar.Line, "rs-step-barrier-2m", Left, "rs-step-barrier-end");
      else Run(bar.Line, "rs-wbeam-2m", bar.Road == "left" ? Right : Left, "rs-wbeam-end", "rs-wbeam-2m-dent");
    }

    // the shrub fringe along an embankment's toe
    var shrubs = new Dictionary<((int, int), int), List<Transform3D>>();
    foreach (var bank in rs.Banks.Where(b => Holds(b.Toe))) {
      foreach (var (a, _) in RoadStructuresData.Pieces(bank.Toe, ShrubStepM)) {
        var seed = PropVariation.Seed("rs-shrub", a[0], a[1]);
        if (PropVariation.Pcg(seed) % 4 == 0) continue; // gaps
        var type = (int)(PropVariation.Pcg(seed ^ 1) % (uint)kit.Bushes.Length);
        var g = Ground(a[0], a[1]);
        var pos = At(a[0], a[1], double.IsFinite(g) ? g : a[2]);
        var s = .8f + PropVariation.Pcg(seed ^ 2) / 4294967296f * .5f;
        var xf = new Transform3D(Basis.FromEuler(new Vector3(0, PropVariation.Pcg(seed ^ 3) / 4294967296f * Mathf.Tau, 0)).Scaled(Vector3.One * s), pos);
        var key = (Key(pos), type);
        if (!shrubs.TryGetValue(key, out var list)) shrubs[key] = list = [];
        list.Add(xf); Count("shrubs");
      }
    }

    foreach (var (k, accs) in tiles) {
      var centre = new Vector3((k.Item1 + .5f) * TileM, 0, (k.Item2 + .5f) * TileM);
      var arrays = accs.Select(a => {
        if (a.I.Count == 0) return null;
        var arr = new Godot.Collections.Array();
        arr.Resize((int)Mesh.ArrayType.Max);
        arr[(int)Mesh.ArrayType.Vertex] = a.V.Select(p => p - centre).ToArray();
        arr[(int)Mesh.ArrayType.Normal] = a.N.ToArray();
        arr[(int)Mesh.ArrayType.Color] = a.C.ToArray();
        arr[(int)Mesh.ArrayType.Index] = a.I.ToArray();
        return arr;
      }).ToArray();
      var name = $"RoadStructures_{c.Id}_{k.Item1}_{k.Item2}";
      steps.Add(p => {
        using var mesh = new ArrayMesh { ResourceName = "road-structures" }; // the lane check names it
        for (var m = 0; m < arrays.Length; m++) {
          if (arrays[m] is not { } a) continue;
          mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, a);
          mesh.SurfaceSetMaterial(mesh.GetSurfaceCount() - 1, materials[m]);
          a.Dispose();
        }
        p.AddChild(new MeshInstance3D { Name = name, Mesh = mesh, Position = centre, VisibilityRangeEnd = RangeM, VisibilityRangeEndMargin = FadeM,
          VisibilityRangeFadeMode = RenderingServer.GetCurrentRenderingMethod() == "forward_plus" ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
          CastShadow = kit.Detail == 2 ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off });
      });
    }
    foreach (var ((k, type), l) in shrubs)
      steps.Add(p => SceneryBuilder.Multi(p, $"RoadStructures_{c.Id}_{k.Item1}_{k.Item2}_shrub{type}", kit.Bushes[type], l,
        new Vector3((k.Item1 + .5f) * TileM, 0, (k.Item2 + .5f) * TileM), ShrubRange));
    if (counts.Count > 0) steps.Add(_ => ChunkStreamer.Log.Post($"[road-structures] chunk {c.Id}: " + string.Join(", ", counts.Select(kv => $"{kv.Value} {kv.Key}"))));
  }

  /// <summary>The runs of trues (index ranges, end exclusive).</summary>
  static IEnumerable<(int A, int B)> Runs(bool[] on) {
    for (var i = 0; i < on.Length;) {
      if (!on[i]) { i++; continue; }
      var j = i; while (j < on.Length && on[j]) j++;
      yield return (i, j); i = j;
    }
  }
}
