using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public partial class HeritageDressing : Node3D {
  /// <summary>A hero with a far LOD shows LOD0 to NearM and its -lod1 from there out to FarM (StatueDressing's pattern, further out:
  /// a hero is a building).</summary>
  const float NearM = 400, FadeM = 20, FarM = 1500;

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
      var far = lod1 && ResourceLoader.Exists(dir + model + "-lod1.glb");
      Place(dir + model + ".glb", new Vector3(p.X, p.Y, p.Z), 0, far ? NearM : FarM);
      if (far) Place(dir + model + "-lod1.glb", new Vector3(p.X, p.Y, p.Z), NearM, FarM);
      GD.Print($"[heritage] {model}");
    }
  }

  void Place(string path, Vector3 at, float begin, float end) {
    var node = GD.Load<PackedScene>(path).Instantiate<Node3D>();
    AddChild(node);
    SetWorldPosition(node, at);
    foreach (var mesh in node.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>()) {
      mesh.VisibilityRangeBegin = begin;
      mesh.VisibilityRangeBeginMargin = begin > 0 ? FadeM : 0;
      mesh.VisibilityRangeEnd = end;
      mesh.VisibilityRangeEndMargin = end < FarM ? FadeM : 50;
      StoneFinish(mesh);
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
