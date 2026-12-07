using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Loads imported GLBs as one merged multi-surface ArrayMesh (node transforms baked) so a model can be a single MultiMesh.</summary>
public static class AssetLibrary {
  const string Dir = "res://assets/models/polypizza/", ManifestDir = "res://assets/manifest/";
  /// <summary>Specular levels by material name, which glTF cannot carry (Godot reads no specular extension): black paint's iron at the
  /// default 0.5 mirrors the golden sun and reads brown (art bible section 2).</summary>
  static readonly Dictionary<string, float> Specular = new() { ["London Iron"] = .2f };

  static readonly Lazy<AssetManifest> manifest = new(() => AssetManifest.Parse(DirAccess.GetFilesAt(ManifestDir)
    .Where(f => f.EndsWith(".json", StringComparison.Ordinal)).Select(f => (f, Godot.FileAccess.GetFileAsString(ManifestDir + f)))));

  /// <summary>Every asset family's list (game/assets/manifest/*.json, art bible section 6): what the kit loads, its groups and kit-view rows.</summary>
  public static AssetManifest Manifest => manifest.Value;

  /// <summary>The manifests' London kit, by name (far LODs as name-lod1), for a ride, or with <paramref name="all"/> the kit-only pieces
  /// too (the kit view). Kept origin, vertex colour as albedo; an asset whose GLB is missing is left out.</summary>
  public static Dictionary<string, ArrayMesh> LoadKit(bool all) {
    var meshes = new Dictionary<string, ArrayMesh>();
    foreach (var (name, dir) in Manifest.LoadNames(all))
      if (ResourceLoader.Exists(dir + name + ".glb")) meshes[name] = Load(name, centreXZ: false, urban: true, dir: dir);
    return meshes;
  }

  /// <summary>Feet on y=0, centred on XZ. height > 0 rescales uniformly to that height; width > 0 (alone) rescales so the X extent is that wide.</summary>
  public static ArrayMesh Load(string name, float height = 0, float width = 0, bool centreXZ = true, Color? tint = null, bool urban = false, string? dir = null) {
    using var packed = GD.Load<PackedScene>((dir ?? (urban ? UrbanDressing.Dir : Dir)) + name + ".glb");
    var scene = packed.Instantiate<Node3D>();
    var parts = new List<(Mesh mesh, Transform3D xf)>();
    void Walk(Node n, Transform3D parent) {
      var xf = parent;
      if (n is Node3D n3) xf = parent * n3.Transform;
      if (n is MeshInstance3D mi && mi.Mesh is not null) parts.Add((mi.Mesh, xf));
      foreach (var c in n.GetChildren()) Walk(c, xf);
    }
    Walk(scene, Transform3D.Identity);

    Aabb box = default; var first = true;
    foreach (var (m, xf) in parts) { var b = xf * m.GetAabb(); box = first ? b : box.Merge(b); first = false; }
    var s = height > 0 ? height / box.Size.Y : width > 0 ? width / box.Size.X : 1f;
    var shift = new Vector3(centreXZ ? -(box.Position.X + box.Size.X / 2) : 0, -box.Position.Y, centreXZ ? -(box.Position.Z + box.Size.Z / 2) : 0);
    var fix = new Transform3D(Basis.FromScale(Vector3.One * s), shift * s);

    var outMesh = new ArrayMesh { ResourceName = name }; // named: the lane check reports kit meshes by it
    foreach (var (m, xf) in parts) {
      var t = fix * xf; var nb = t.Basis.Inverse().Transposed();
      for (var si = 0; si < m.GetSurfaceCount(); si++) {
        var a = m.SurfaceGetArrays(si);
        var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
        for (var i = 0; i < v.Length; i++) v[i] = t * v[i];
        a[(int)Mesh.ArrayType.Vertex] = v;
        if (a[(int)Mesh.ArrayType.Normal].VariantType != Variant.Type.Nil) {
          var nm = a[(int)Mesh.ArrayType.Normal].AsVector3Array();
          for (var i = 0; i < nm.Length; i++) nm[i] = (nb * nm[i]).Normalized();
          a[(int)Mesh.ArrayType.Normal] = nm;
        }
        a[(int)Mesh.ArrayType.Tangent] = default;   // not used by the mobile unshaded-ish materials; avoids transforming them
        outMesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, a);
        var mat = m.SurfaceGetMaterial(si);
        if (mat is BaseMaterial3D bm) { bm = (BaseMaterial3D)bm.Duplicate(); bm.NormalEnabled = false; bm.AlbedoColor *= tint ?? Colors.White;   // per-channel modulate: brightens/greens foliage
          if (urban) { bm.VertexColorUseAsAlbedo = true; bm.VertexColorIsSrgb = false; if (Specular.TryGetValue(bm.ResourceName, out var spec)) bm.MetallicSpecular = spec; }
          else { bm.Roughness = 1f; bm.Metallic = 0f; }
          bm.TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmaps;
        if (bm.Transparency != BaseMaterial3D.TransparencyEnum.Disabled) { bm.Transparency = BaseMaterial3D.TransparencyEnum.AlphaScissor; bm.AlphaScissorThreshold = 0.5f; bm.CullMode = BaseMaterial3D.CullModeEnum.Disabled; }   // cutout, no blending sort
          outMesh.SurfaceSetMaterial(outMesh.GetSurfaceCount() - 1, bm);
          bm.Dispose();
        } else outMesh.SurfaceSetMaterial(outMesh.GetSurfaceCount() - 1, mat);
      }
    }
    scene.Free();
    GD.Print($"[assets] {name}: src {box.Size.X:0.##}x{box.Size.Y:0.##}x{box.Size.Z:0.##} scale {s:0.###} surfaces {outMesh.GetSurfaceCount()}");
    return outMesh;
  }
}
