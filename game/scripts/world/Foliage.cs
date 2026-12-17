using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

internal static class Foliage {
  // Add curved grass blades to the existing tuft batch. Each ribbon bends from a fixed root.
  internal static void Grass(Godot.Collections.Array a) {
    var uv = a[(int)Mesh.ArrayType.TexUV].AsVector2Array();
    var n = a[(int)Mesh.ArrayType.Normal].AsVector3Array();
    var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
    var c = a[(int)Mesh.ArrayType.Color].AsColorArray();
    if (uv.Length != v.Length || c.Length != v.Length || n.Length != v.Length) return;
    for (int i = 0; i < uv.Length; i++) uv[i].X = 2;
    a[(int)Mesh.ArrayType.TexUV] = uv;
    int count = WorldDetailLevel.IndexOf(App.I.Settings.WorldDetail) switch { 3 => 42, 2 => 20, _ => 0 };
    if (count == 0) return;
    var tris = a[(int)Mesh.ArrayType.Index].AsInt32Array();
    if (tris.Length == 0) tris = [.. Enumerable.Range(0, v.Length)];
    int j = v.Length, k = tris.Length, total = j + 5 * count;
    Array.Resize(ref v, total); Array.Resize(ref n, total); Array.Resize(ref uv, total); Array.Resize(ref c, total);
    Array.Resize(ref tris, k + 18 * count);
    var rng = new Random(j);
    for (int b = 0; b < count; b++) {
      var dir = Vector3.Right.Rotated(Vector3.Up, b * 2.4f);
      var root = dir * (.08f + .30f * rng.NextSingle());
      var bend = dir.Rotated(Vector3.Up, rng.NextSingle() * 2 - 1);
      var width = bend.Cross(Vector3.Up) * (.009f + .009f * rng.NextSingle());
      var stem = Vector3.Up * (.17f + .17f * rng.NextSingle());
      var mid = root + stem * .64f + bend * .027f;
      float tint = .65f + .46f * rng.NextSingle();
      void Blade(Vector3 point, float t) {
        v[j] = point; n[j] = (Vector3.Up + bend * (.75f - t)).Normalized();
        uv[j] = new Vector2(2, b / (float)count);
        c[j++] = new Color(.15f * tint * (.32f + t), .30f * tint * (.46f + t), .043f * tint, t * t);
      }
      int start = j;
      Blade(root - width, 0); Blade(root + width, 0);
      Blade(mid - width * .62f, .55f); Blade(mid + width * .62f, .55f);
      Blade(root + stem + bend * .12f, 1);
      foreach (var i in new int[] {0,1,2, 1,3,2, 2,3,4, 2,1,0, 2,3,1, 4,3,2}) tris[k++] = start + i;
    }
    System.Diagnostics.Debug.Assert(j == total && k == tris.Length);
    a[(int)Mesh.ArrayType.Vertex] = v; a[(int)Mesh.ArrayType.Normal] = n;
    a[(int)Mesh.ArrayType.Color] = c; a[(int)Mesh.ArrayType.TexUV] = uv; a[(int)Mesh.ArrayType.Index] = tris;
  }

  // Soften the split normals within a leaf mass. Never weld different clusters or change trunk clearance.
  internal static void Shape(Godot.Collections.Array a, bool tree, bool far) {
    var points = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
    var normals = a[(int)Mesh.ArrayType.Normal].AsVector3Array();
    var colours = a[(int)Mesh.ArrayType.Color].AsColorArray();
    if (colours.Length != points.Length || normals.Length != points.Length) return;
    var uv = a[(int)Mesh.ArrayType.TexUV].VariantType == Variant.Type.Nil ? [] : a[(int)Mesh.ArrayType.TexUV].AsVector2Array();
    bool shrub = !tree && (uv.Length == 0 || !uv.Any(p => p.X > .9f));
    if (shrub) uv = new Vector2[points.Length];
    if (uv.Length != points.Length) return;
    var groups = new Dictionary<(Vector3, float, bool), (Vector3 N, Color C, int Count)>();
    for (var i = 0; i < points.Length; i++) {
      if (shrub) {
        var c = colours[i];
        if (c.G < Math.Max(c.R, c.B)) continue;
        uv[i] = new Vector2(1, .41f);
        colours[i] = c with { A = Mathf.Clamp(points[i].Y * .23f, 0, .35f) };
      }
      var key = (points[i], uv[i].Y, uv[i].X > .5f);
      var g = groups.GetValueOrDefault(key);
      groups[key] = (g.N + normals[i], g.C + colours[i], g.Count + 1);
    }
    for (var i = 0; i < points.Length; i++) {
      if (!groups.TryGetValue((points[i], uv[i].Y, uv[i].X > .5f), out var g) || g.N.LengthSquared() < .001f) continue;
      bool leaf = uv[i].X > .5f;
      normals[i] = normals[i].Lerp(g.N.Normalized(), leaf ? .88f : .52f).Normalized();
      if (leaf) colours[i] = colours[i].Lerp(g.C / g.Count, .84f);
    }
    a[(int)Mesh.ArrayType.Normal] = normals;
    a[(int)Mesh.ArrayType.Color] = colours;
    a[(int)Mesh.ArrayType.TexUV] = uv;
    int quality = WorldDetailLevel.IndexOf(App.I.Settings.WorldDetail);
    if (far || quality < WorldDetailLevel.High || !tree) return;

    // Folded sprays sprout from the near crown. Reuse its phase, weight and surface so the tree stays one draw.
    var indices = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
    if (indices.Length == 0) indices = [.. Enumerable.Range(0, points.Length)];
    var verts = new List<Vector3>(points); var norms = new List<Vector3>(normals);
    var paint = new List<Color>(colours); var mask = new List<Vector2>(uv);
    var tris = new List<int>(indices);
    int step = quality == WorldDetailLevel.High ? 7 : 4, k = 0;
    var rng = new Random(1701);
    foreach (var ((pos, phase, leaf), g) in groups) {
      if (!leaf || pos.Y < .30f || g.C.A <= 0 || g.N.LengthSquared() < .01f || ++k % step != 0) continue;
      var n = g.N.Normalized();
      var side = n.Cross(Math.Abs(n.Y) > .9f ? Vector3.Right : Vector3.Up).Normalized().Rotated(n, rng.NextSingle() * Mathf.Tau);
      var tip = n * (.017f + .025f * rng.NextSingle()) + side * .017f;
      var mid = pos + tip * .44f;
      var c = g.C / g.Count;
      var i = verts.Count;
      void Add(Vector3 point, Vector3 normal, float gain) {
        verts.Add(point); norms.Add(normal.Normalized()); mask.Add(new Vector2(1, phase));
        paint.Add(new Color(c.R * gain, c.G * gain, c.B * gain, c.A));
      }
      var w = side * .013f;
      Add(pos - tip * .14f, n, .76f);
      Add(mid + w, n + side, 1.08f);
      Add(pos + tip, n, 1.28f);
      Add(mid - w, n - side, 1.08f);
      Add(mid + n.Cross(w) * .53f, n, 1.18f);
      tris.AddRange([i, i+1, i+4, i+1, i+2, i+4, i+2, i+3, i+4, i+3, i, i+4]);
    }
    a[(int)Mesh.ArrayType.Vertex] = verts.ToArray(); a[(int)Mesh.ArrayType.Normal] = norms.ToArray();
    a[(int)Mesh.ArrayType.Color] = paint.ToArray(); a[(int)Mesh.ArrayType.TexUV] = mask.ToArray();
    a[(int)Mesh.ArrayType.Index] = tris.ToArray();
  }

  // A seamless canopy tile. Each stroke has two differently lit halves and a narrow midrib.
  internal static readonly Lazy<ImageTexture> Leaves = new(() => {
    const int size = 512;
    var pixels = new byte[size * size * 2];
    var rng = new Random(727);
    for (var i = 0; i < 1040; i++) {
      int x = rng.Next(size), y = rng.Next(size);
      float angle = rng.NextSingle() * Mathf.Tau, cs = Mathf.Cos(angle), sn = Mathf.Sin(angle);
      int r = rng.Next(8, 21);
      float tint = .22f + rng.NextSingle() * .52f;
      for (int j = -r; j <= r; j++) for (int k = -r; k <= r; k++) {
        float u = (j * cs + k * sn) / r, v = (k * cs - j * sn) / r;
        if (Math.Abs(v) > .48f * (1 - u * u)) continue;
        int offset = 2 * (((y + k + size) % size) * size + (x + j + size) % size);
        pixels[offset] = (byte)(255 * (tint + (v > 0 ? .09f : -.06f) + (Math.Abs(v) < .04f ? .09f : 0)));
        pixels[offset + 1] = 255;
      }
    }
    using var image = Image.CreateFromData(size, size, false, Image.Format.Rg8, pixels);
    image.GenerateMipmaps();
    return ImageTexture.CreateFromImage(image);
  });
}
