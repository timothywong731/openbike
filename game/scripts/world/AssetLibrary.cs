using System.Runtime.CompilerServices;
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

  /// <summary>The families with a loader of their own, in both worlds (WorldKit.Trees, Planting.Load): not part of the street kit.</summary>
  internal static bool OwnLoader(string family) => family is "trees" or "understorey";

  /// <summary>The manifests' London kit, by name (far LODs as name-lod1), for a ride, or with <paramref name="all"/> the kit-only pieces
  /// too (the kit view); only the families <paramref name="family"/> passes, when given. Kept origin, vertex colour as albedo; an asset
  /// whose GLB is missing is left out.</summary>
  public static Dictionary<string, ArrayMesh> LoadKit(bool all, Func<string, bool>? family = null) {
    var meshes = new Dictionary<string, ArrayMesh>();
    foreach (var (name, dir) in Manifest.LoadNames(all, family))
      if (ResourceLoader.Exists(dir + name + ".glb")) meshes[name] = Load(name, centreXZ: false, urban: true, dir: dir);
    return meshes;
  }

  /// <summary>A family's assets by name (not the kit-only ones: a ride never places them), each with its far LOD (its own -lod1 or the
  /// one it shares: the manifest's far). A shared far mesh loads once, so its users can batch together.</summary>
  public static Dictionary<string, (ArrayMesh Near, ArrayMesh Far)> LoadLods(string family) {
    var far = new Dictionary<string, ArrayMesh>();
    ArrayMesh Far(AssetEntry a) => far.TryGetValue(a.FarName!, out var m) ? m : far[a.FarName!] = Load(a.FarName!, centreXZ: false, urban: true, dir: a.Dir);
    return Manifest.Assets.Where(a => a.Family == family && !a.KitOnly && a.FarName is not null)
      .ToDictionary(a => a.Name, a => (Load(a.Name, centreXZ: false, urban: true, dir: a.Dir), Far(a)));
  }

  /// <summary>Set on a worker making a kit it may no longer want (the menu flyover, when a ride starts): the next Load throws
  /// OperationCanceledException, so the worker stops reading surfaces back (each read stalls a frame) instead of finishing the kit.</summary>
  [ThreadStatic] internal static Func<bool>? Abandon;
  /// <summary>Throws as Load does once Abandon says so: the dressings' Make checks it at each site too.</summary>
  internal static void CheckAbandon() { if (Abandon?.Invoke() == true) throw new OperationCanceledException(); }

  /// <summary>The kit models StreetKit, ParkKitDressing and LevelsDressing merge into tiles: Load keeps their arrays (Surfaces), so none is read back.</summary>
  static readonly Lazy<HashSet<string>> Merged = new(() => [.. StreetFurniture.Models.Concat(ParkKitDressing.Names).Concat(LevelsDressing.Merged).Concat(RoadStructuresDressing.Names).Concat(RailwayDressing.Names).SelectMany(n => new[] { n, n + "-lod1" })]);
  static readonly ConditionalWeakTable<ArrayMesh, List<Godot.Collections.Array>> Kept = new();
  static readonly ConditionalWeakTable<ArrayMesh, ArrayMesh> MaskedMeshes = new();

  /// <summary>Whether Load baked a default look into the mesh (it has paint or state slots and keeps its raw arrays for the tints).</summary>
  internal static bool Masked(ArrayMesh m) => MaskedMeshes.TryGetValue(m, out _);

  /// <summary>A mesh's surfaces' arrays: those Load kept (Merged), else read back from the RenderingServer (a stall of about a frame).</summary>
  public static List<Godot.Collections.Array> Surfaces(ArrayMesh m) =>
    Kept.TryGetValue(m, out var a) ? a : [.. Enumerable.Range(0, m.GetSurfaceCount()).Select(m.SurfaceGetArrays)];

  /// <summary>Surfaces read back from the RenderingServer, kept on disk beside settings.json (cache/models/<paramref name="name"/>.bin)
  /// for as long as <paramref name="stamp"/> and the engine build hold. Each read back stalls the GPU for about a frame and a kit reads
  /// hundreds (the menu flyover's while the menu shows): only the first launch after an install, an update or a reimport reads them.</summary>
  internal static List<Godot.Collections.Array> OnDisk(string name, string stamp, int count, Func<List<Godot.Collections.Array>> read) {
    if (App.I?.SettingsPath is not { } settings) return read();
    var file = Path.Combine(Path.GetDirectoryName(settings)!, "cache", "models", name + ".bin");
    stamp = $"1 {Engine.GetVersionInfo()["hash"]} {stamp}"; // the 1: this file's layout
    try {
      var kept = GD.BytesToVar(File.ReadAllBytes(file)).AsGodotArray();
      if (kept.Count == count + 1 && kept[0].AsString() == stamp) return [.. kept.Skip(1).Select(v => v.AsGodotArray())];
    } catch (Exception) { } // none kept yet, or a damaged file (any exception): read it again and keep it afresh
    var surfaces = read();
    try {
      var all = new Godot.Collections.Array { stamp };
      foreach (var a in surfaces) all.Add(a);
      Directory.CreateDirectory(Path.GetDirectoryName(file)!);
      var tmp = $"{file}.{System.Environment.ProcessId}.tmp"; // whole or not at all
      File.WriteAllBytes(tmp, GD.VarToBytes(all));
      File.Move(tmp, file, overwrite: true);
    } catch (Exception e) when (e is IOException or UnauthorizedAccessException) { GD.Print($"[assets] {name}: surfaces not kept ({e.Message})"); }
    return surfaces;
  }

  /// <summary>The surfaces of a GLB's meshes, in Load's walk order: kept on disk by the imported file's name and md5.</summary>
  static List<Godot.Collections.Array> SourceSurfaces(string glb, List<Mesh> meshes) {
    List<Godot.Collections.Array> Read() => [.. meshes.SelectMany(m => Enumerable.Range(0, m.GetSurfaceCount()).Select(m.SurfaceGetArrays))];
    using var import = new ConfigFile();
    return import.Load(glb + ".import") == Error.Ok && import.GetValue("remap", "path", "").AsString() is { Length: > 0 } imported
      ? OnDisk(imported.GetFile(), Godot.FileAccess.GetMd5(imported), meshes.Sum(m => m.GetSurfaceCount()), Read) : Read();
  }

  /// <summary>Feet on y=0, centred on XZ. height > 0 rescales uniformly to that height; width > 0 (alone) rescales so the X extent is that wide.</summary>
  public static ArrayMesh Load(string name, float height = 0, float width = 0, bool centreXZ = true, Color? tint = null, bool urban = false, string? dir = null) {
    CheckAbandon();
    var glb = (dir ?? (urban ? UrbanDressing.Dir : Dir)) + name + ".glb";
    var packed = GD.Load<PackedScene>(glb);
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
    // a wall or column piece (its manifest's mount: a name plate, a wall lantern, a supplementary plate) stays at its authored height
    // and a prop built on the ground that mounts higher (mount_z: a lamp-post bin, a wall billboard) is lifted to it
    var entry = urban ? Manifest.Find(name.EndsWith("-lod1") ? name[..^5] : name) : null;
    var y = entry?.Mount is not null ? 0 : -box.Position.Y + (float)(entry?.MountZ ?? 0) / s;
    var shift = new Vector3(centreXZ ? -(box.Position.X + box.Size.X / 2) : 0, y, centreXZ ? -(box.Position.Z + box.Size.Z / 2) : 0);
    var fix = new Transform3D(Basis.FromScale(Vector3.One * s), shift * s);

    var outMesh = new ArrayMesh { ResourceName = name }; // named: the lane check reports kit meshes by it
    var src = SourceSurfaces(glb, [.. parts.Select(p => p.mesh)]); var k = 0;
    // a masked model (paint and state slots, furniture 1.4) draws its family's default look and keeps its own arrays for the tints
    var look = urban && src.Any(StreetKit.Masked) ? StreetKit.DefaultLook(name) : null;   // ponytail: every masked model's arrays kept twice (CPU), a few MB
    var kept = Merged.Value.Contains(name) || look is not null ? new List<Godot.Collections.Array>() : null;
    foreach (var (m, xf) in parts) {
      var t = fix * xf; var nb = t.Basis.Inverse().Transposed();
      for (var si = 0; si < m.GetSurfaceCount(); si++) {
        var a = src[k++]; kept?.Add(a);
        var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
        for (var i = 0; i < v.Length; i++) v[i] = t * v[i];
        a[(int)Mesh.ArrayType.Vertex] = v;
        if (a[(int)Mesh.ArrayType.Normal].VariantType != Variant.Type.Nil) {
          var nm = a[(int)Mesh.ArrayType.Normal].AsVector3Array();
          for (var i = 0; i < nm.Length; i++) nm[i] = (nb * nm[i]).Normalized();
          a[(int)Mesh.ArrayType.Normal] = nm;
        }
        if (name.StartsWith("grass-tuft")) Foliage.Grass(a);
        else if (entry?.Family == "trees" || name.EndsWith("-shrub") || name.StartsWith("hedge-"))
          Foliage.Shape(a, entry?.Family == "trees", name.EndsWith("-lod1"));
        a[(int)Mesh.ArrayType.Tangent] = default;   // not used by the mobile unshaded-ish materials; avoids transforming them
        outMesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, look is null ? a : StreetKit.Baked(a, look));
        var mat = m.SurfaceGetMaterial(si);
        if (mat is BaseMaterial3D bm) { bm = (BaseMaterial3D)bm.Duplicate(); bm.NormalEnabled = false; bm.AlbedoColor *= tint ?? Colors.White;   // per-channel modulate: brightens/greens foliage
          if (urban) { bm.VertexColorUseAsAlbedo = true; bm.VertexColorIsSrgb = false; if (Specular.TryGetValue(bm.ResourceName, out var spec)) bm.MetallicSpecular = spec; }
          else { bm.Roughness = 1f; bm.Metallic = 0f; }
          bm.TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmaps;
        if (bm.Transparency != BaseMaterial3D.TransparencyEnum.Disabled) { bm.Transparency = BaseMaterial3D.TransparencyEnum.AlphaScissor; bm.AlphaScissorThreshold = 0.5f; bm.CullMode = BaseMaterial3D.CullModeEnum.Disabled; }   // cutout, no blending sort
          NightLights.Backlit(bm, name); // a poster or a lantern's glazing lit from within at night
          outMesh.SurfaceSetMaterial(outMesh.GetSurfaceCount() - 1, bm);
          if (bm.EmissionEnabled) NightLights.Glow(outMesh.SurfaceGetMaterial(outMesh.GetSurfaceCount() - 1), bm); // brighter at night: Glow holds this wrapper, so it stays
          else bm.Dispose();
        } else outMesh.SurfaceSetMaterial(outMesh.GetSurfaceCount() - 1, mat);
      }
    }
    scene.Free();
    if (kept is not null) Kept.Add(outMesh, kept);
    if (look is not null) MaskedMeshes.Add(outMesh, outMesh);
    GD.Print($"[assets] {name}: src {box.Size.X:0.##}x{box.Size.Y:0.##}x{box.Size.Z:0.##} scale {s:0.###} surfaces {outMesh.GetSurfaceCount()}");
    return outMesh;
  }
}
