using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Regent's Park's Nash terraces, Park Crescent and lodges (tools/assets/regents.py, game/assets/manifest/regents.json): each
/// GLB stands at its site with its heights in metres OD, as the landmarks do, and the GLBs of a batch merge into one mesh under the
/// stucco shader, one draw a batch instead of one a terrace. SceneryBuilder leaves out the buildings they replace (RegentsSet).</summary>
public partial class RegentsDressing : Node3D {
  const string ManifestPath = "res://assets/manifest/regents.json";
  const float RangeM = 2000; // a batch spans ~800 m: measured from its centre, every terrace in it stays in view to its landmark range

  /// <summary>The origin the sites are placed against: the legacy world's when SceneryBuilder builds it (M1's loop, its screenshots,
  /// the lane check), else the ride's world (london_p1's chunks, game/world/london_p1/regents.tscn).</summary>
  internal (double E, double N)? Origin { get; init; }

  internal static RegentsSet Load() => OS.GetCmdlineUserArgs().Contains("--nearby-off") || !Godot.FileAccess.FileExists(ManifestPath)
    ? RegentsSet.Empty : RegentsSet.Parse(Godot.FileAccess.GetFileAsString(ManifestPath), path => ResourceLoader.Exists(path));

  public override void _Ready() {
    var set = Load();
    if (set.Sites.Count == 0) return;
    var origin = Origin ?? (App.I.World.World.Origin.E, App.I.World.World.Origin.N);
    var material = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/regents_stucco.gdshader") };
    material.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
    foreach (var batch in set.Sites.GroupBy(s => s.Batch)) {
      var centre = WorldFrame.ToLocal(batch.Average(s => s.E), batch.Average(s => s.N), 0, origin.E, origin.N);
      var st = new SurfaceTool();
      foreach (var s in batch) {
        var at = WorldFrame.ToLocal(s.E, s.N, 0, origin.E, origin.N);
        var shift = new Transform3D(Basis.Identity, new Vector3(at.X - centre.X, 0, at.Z - centre.Z));
        using var packed = GD.Load<PackedScene>(set.Dir + s.Name + ".glb");
        var root = packed.Instantiate<Node3D>();
        void Walk(Node n, Transform3D parent) {
          var xf = n is Node3D n3 && n != root ? parent * n3.Transform : parent;
          if (n is MeshInstance3D { Mesh: { } mesh })
            for (var i = 0; i < mesh.GetSurfaceCount(); i++) st.AppendFrom(mesh, i, xf);
          foreach (var c in n.GetChildren()) Walk(c, xf);
        }
        Walk(root, shift);
        root.Free();
      }
      var merged = st.Commit();
      merged.SurfaceSetMaterial(0, material);
      var node = new MeshInstance3D { Name = "Regents_" + batch.Key, Mesh = merged, VisibilityRangeEnd = RangeM, VisibilityRangeEndMargin = 50 };
      AddChild(node);
      node.GlobalPosition = new Vector3(centre.X, 0, centre.Z);
      GD.Print($"[regents] {batch.Key}: {string.Join(", ", batch.Select(s => s.Name))}");
    }
  }
}
