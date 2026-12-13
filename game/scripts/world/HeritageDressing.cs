using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public partial class HeritageDressing : Node3D {
  /// <summary>The hero landmarks' sites (game/assets/manifest/heritage.json, art bible section 6); none with --nearby-off.</summary>
  static readonly Lazy<(string Dir, HeritageSite[] Sites)> shipped = new(() =>
    HeritageSite.Parse(Godot.FileAccess.GetFileAsString("res://assets/manifest/heritage.json")));
  static readonly Lazy<(string Dir, HeritageSite[] Sites)> manifest = new(() => OS.GetCmdlineUserArgs().Contains("--nearby-off") ? ("", []) : shipped.Value);

  /// <summary>A hero's site in the shipped manifest, whatever --nearby-off says (the legacy world's mosque and the kit's keep-outs read it).</summary>
  internal static HeritageSite Site(string name) => shipped.Value.Sites.Single(s => s.Name == name);

  [Export] public bool Mall { get; set; }

  internal static HashSet<string> Available() {
    var (dir, sites) = manifest.Value;
    return sites.Select(site => site.Name).Where(model => ResourceLoader.Exists(dir + model + ".glb")).ToHashSet();
  }

  bool _made;
  public override void _Ready() => Make();

  /// <summary>Places the heroes, once: in _Ready, or before, out of the tree and off the main thread (the menu flyover makes its
  /// hand-placed scenes on a worker so only their entering the tree is left for a frame).</summary>
  internal void Make() {
    if (_made) return;
    _made = true;
    var available = Available();
    var origin = App.I.World.World.Origin;
    var (dir, sites) = manifest.Value;
    foreach (var (model, e, n, mall, lod1) in sites) {
      if (mall != Mall || !available.Contains(model)) continue;
      AssetLibrary.CheckAbandon();
      var p = WorldFrame.ToLocal(e, n, 0, origin.E, origin.N);
      var at = new Vector3(p.X, p.Y, p.Z);
      var meshes = Place(dir + model + ".glb", at);
      // A tall hero shows from further off (St Paul's, the Shard: 20 m of range a metre of height, to the camera's far plane); one with
      // an authored far LOD swaps to it once its near side is NearM off. The LOD0s stay within the art bible's 15 000-triangle middle
      // LOD (section 5), so they hold to its 600 m and the far LOD (at most 4 000) takes over there; fades as StatueDressing's
      var box = meshes.Select(m => m.GetAabb()).Aggregate((a, b) => a.Merge(b));
      var far = Math.Clamp(20 * box.Size.Y, FarM, SkylineM);
      var near = lod1 && ResourceLoader.Exists(dir + model + "-lod1.glb") ? NearM + Math.Max(box.Size.X, box.Size.Z) / 2 : far;
      Range(meshes, 0, near, far);
      if (near < far) Range(Place(dir + model + "-lod1.glb", at), near, far, far);
      GD.Print($"[heritage] {model}");
    }
  }

  const float NearM = 600, FadeM = 10, FarM = 1500, SkylineM = 6000;

  List<MeshInstance3D> Place(string path, Vector3 at) {
    var node = GD.Load<PackedScene>(path).Instantiate<Node3D>();
    AddChild(node);
    SetWorldPosition(node, at);
    var meshes = node.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>().ToList();
    foreach (var mesh in meshes) StoneFinish(mesh);
    return meshes;
  }

  static void Range(List<MeshInstance3D> meshes, float begin, float end, float far) {
    foreach (var mesh in meshes) {
      mesh.VisibilityRangeBegin = begin;
      mesh.VisibilityRangeBeginMargin = begin > 0 ? FadeM : 0;
      mesh.VisibilityRangeEnd = end;
      mesh.VisibilityRangeEndMargin = end < far ? FadeM : 50;
    }
  }

  /// <summary>A node's world transform in or out of the tree (GlobalTransform needs the tree): its Node3D parents' transforms composed.</summary>
  internal static Transform3D WorldXf(Node3D n) => n.GetParent() is Node3D p ? WorldXf(p) * n.Transform : n.Transform;
  /// <summary>Sets a node's world transform, in or out of the tree.</summary>
  internal static void SetWorldXf(Node3D n, Transform3D xf) => n.Transform = n.GetParent() is Node3D p ? WorldXf(p).AffineInverse() * xf : xf;
  /// <summary>As GlobalPosition's setter, in or out of the tree.</summary>
  internal static void SetWorldPosition(Node3D n, Vector3 at) { var xf = WorldXf(n); xf.Origin = at; SetWorldXf(n, xf); }

  internal static void StoneFinish(MeshInstance3D mesh) {
    if (mesh.Mesh is not ArrayMesh array) return;
    for (var i = 0; i < array.GetSurfaceCount(); i++) {
      if (array.SurfaceGetMaterial(i) is not BaseMaterial3D source) continue;
      var name = source.ResourceName.ToLowerInvariant();
      var paving = name.Contains("paving") || name.Contains("slab");
      var brick = name == "brick";
      if (name is "wharf glass" or "quay glass") {
        mesh.SetSurfaceOverrideMaterial(i, GD.Load<ShaderMaterial>("res://style/materials/wharf_glass.tres"));
        continue;
      }
      if (name == "water") {
        var water = GD.Load<ShaderMaterial>("res://style/materials/water.tres");
        mesh.SetSurfaceOverrideMaterial(i, water);
        continue;
      }
      if (!brick && !paving && !name.Contains("stone") && !name.Contains("marble") && !name.Contains("soffit")) {
        if ((array.SurfaceGetFormat(i) & Mesh.ArrayFormat.FormatColor) != 0 && !source.VertexColorUseAsAlbedo) {
          using var coloured = (BaseMaterial3D)source.Duplicate();
          coloured.VertexColorUseAsAlbedo = true;
          coloured.VertexColorIsSrgb = false;
          mesh.SetSurfaceOverrideMaterial(i, coloured);
        }
        continue;
      }
      using var material = new ShaderMaterial {
        Shader = GD.Load<Shader>("res://style/shaders/landmark_stone.gdshader")
      };
      material.SetShaderParameter("stone", source.AlbedoColor);
      material.SetShaderParameter("paving", paving);
      material.SetShaderParameter("brick", brick);
      material.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
      mesh.SetSurfaceOverrideMaterial(i, material);
    }
  }
}
