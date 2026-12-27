using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public partial class HeritageDressing : Node3D {
  /// <summary>The hero landmarks' sites (game/assets/manifest/heritage.json, art bible section 6); none with --nearby-off.</summary>
  static readonly Lazy<(string Dir, HeritageSite[] Sites)> shipped = new(() =>
    HeritageSite.Parse(Godot.FileAccess.GetFileAsString("res://assets/manifest/heritage.json")));
  static readonly Lazy<(string Dir, HeritageSite[] Sites)> manifest = new(() => OS.GetCmdlineUserArgs().Contains("--nearby-off") ? ("", []) : shipped.Value);

  internal static IEnumerable<HeritageSite> Stairs(WorldKit kit, TerrainInfo? info = null) =>
    manifest.Value.Sites.Where(s => s.StairBearing.HasValue && kit.Heritage.Contains(s.Name)
      && (info is null || s.E >= info.E0 - 4 && s.N >= info.N0 - 4 && s.E <= info.E0 + info.Cols * info.CellM + 4 && s.N <= info.N0 + info.Rows * info.CellM + 4));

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
    foreach (var (model, e, n, mall) in sites) {
      if (mall != Mall || !available.Contains(model)) continue;
      AssetLibrary.CheckAbandon();
      var p = WorldFrame.ToLocal(e, n, 0, origin.E, origin.N);
      var at = new Vector3(p.X, p.Y, p.Z);
      var meshes = Place(dir + model + ".glb", at, model == "cenotaph");
      // Keep the full silhouette and facade at every distance. Taller buildings remain visible farther away.
      var box = meshes.Select(m => m.GetAabb()).Aggregate((a, b) => a.Merge(b));
      var far = Math.Clamp(20 * box.Size.Y, FarM, SkylineM);
      foreach (var mesh in meshes) {
        mesh.VisibilityRangeEnd = far;
        mesh.VisibilityRangeEndMargin = 50;
      }
      NightLights.Landmark(model, meshes[0].Owner as Node3D ?? this, meshes); // floodlit at night
      GD.Print($"[heritage] {model}");
    }
  }

  const float FarM = 1500, SkylineM = 6000;

  List<MeshInstance3D> Place(string path, Vector3 at, bool cenotaph) {
    var node = GD.Load<PackedScene>(path).Instantiate<Node3D>();
    AddChild(node);
    SetWorldPosition(node, at);
    var meshes = node.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>().ToList();
    foreach (var mesh in meshes) StoneFinish(mesh);
    if (cenotaph) {
      using var cloth = UrbanDressing.FlagCloth(flying: true);
      foreach (var side in new[] { -1, 1 }) {
        for (var i = -1; i <= 1; i++) {
          // Match the staff tips in district_landmarks.py. The shader slopes the hoist down the staff.
          node.AddChild(new MeshInstance3D {
            Name = $"UnionFlag_{side}_{i}", Mesh = cloth, Position = new Vector3(side * 3.47f, 11.86f, i * 1.33f),
            Rotation = new Vector3(0, side < 0 ? Mathf.Pi : 0, 0), ExtraCullMargin = 3, VisibilityRangeEnd = 250
          });
        }
      }
    }
    return meshes;
  }

  /// <summary>A node's world transform in or out of the tree (GlobalTransform needs the tree): its Node3D parents' transforms composed.</summary>
  internal static Transform3D WorldXf(Node3D n) => n.GetParent() is Node3D p ? WorldXf(p) * n.Transform : n.Transform;
  /// <summary>Sets a node's world transform, in or out of the tree.</summary>
  internal static void SetWorldXf(Node3D n, Transform3D xf) => n.Transform = n.GetParent() is Node3D p ? WorldXf(p).AffineInverse() * xf : xf;
  /// <summary>As GlobalPosition's setter, in or out of the tree.</summary>
  internal static void SetWorldPosition(Node3D n, Vector3 at) { var xf = WorldXf(n); xf.Origin = at; SetWorldXf(n, xf); }

  /// <summary>The landmark's finishes: the ashlar shader on its stone, brick and paving, the shared glass and water; with rich
  /// materials on (RichMaterials) its vertex-coloured surfaces take rich_finish.gdshader.</summary>
  internal static void StoneFinish(MeshInstance3D mesh) {
    if (mesh.Mesh is not ArrayMesh array) return;
    var rich = RichMaterials.On;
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
        if (rich && (array.SurfaceGetFormat(i) & Mesh.ArrayFormat.FormatColor) != 0 && RichMaterials.Finish(source) is { } finish) {
          finish.SetShaderParameter("flood", true); // a landmark's walls: floodlit at night (NightLights)
          mesh.SetSurfaceOverrideMaterial(i, finish);
          finish.Dispose();
          continue;
        }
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
      if (rich) RichMaterials.Bind(material);
      mesh.SetSurfaceOverrideMaterial(i, material);
    }
  }
}
