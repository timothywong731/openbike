using Godot;
using OpenBike.Core.Riders;

namespace OpenBike.World;

/// <summary>The rider model (RiderAvatar) baked into one mesh per crank pose, for the instanced computer riders (BotRiders): pose k is the
/// rig posed at PackRender.PoseAngle(k), the angles the rig itself turns through when pedalling, so stepping the poses up pedals forward.
/// Vertex colour = the part's colour (linear); alpha 1 marks the jersey, which BotRiders' shader paints in the instance's colour, 0.5 the
/// helmet (white, the jersey's colour or black by the instance's alpha), 0.25 the other parts the rig lifts (skin and clothes: RiderAvatar.Paint)
/// and 0 the bike, which it never lifts. The wheels are not turned; the parts are the rig's own, faceted.</summary>
public static class RiderPoses {
  public static ArrayMesh[] Bake() {
    var rig = new RiderAvatar { PackPose = true }; rig._Ready(); // built, not added to the tree
    var parts = rig.FindChildren("*", "MeshInstance3D", true, false).Cast<MeshInstance3D>().ToArray();
    var poses = new ArrayMesh[PackRender.Poses];
    for (var k = 0; k < poses.Length; k++) {
      rig.Pose(PackRender.PoseAngle(k), 0, 0);
      List<Vector3> v = [], nrm = []; List<Color> col = []; List<int> idx = [];
      foreach (var mi in parts) {
        var xf = Transform3D.Identity;
        for (Node n = mi; n != rig; n = n.GetParent()) xf = ((Node3D)n).Transform * xf;
        var nb = xf.Basis.Inverse().Transposed();
        var albedo = ((StandardMaterial3D)mi.Mesh.SurfaceGetMaterial(0)).AlbedoColor;
        var c = albedo.SrgbToLinear();
        c.A = albedo == RiderAvatar.Albedo(RiderAvatar.Jersey) ? 1 : albedo == RiderAvatar.Albedo(RiderAvatar.Helmet) ? .5f : RiderAvatar.Bike(albedo) ? 0 : .25f;
        var a = mi.Mesh.SurfaceGetArrays(0); var b = v.Count;
        foreach (var p in a[(int)Mesh.ArrayType.Vertex].AsVector3Array()) { v.Add(xf * p); col.Add(c); }
        foreach (var q in a[(int)Mesh.ArrayType.Normal].AsVector3Array()) nrm.Add((nb * q).Normalized());
        if (a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil) for (var i = b; i < v.Count; i++) idx.Add(i);
        else foreach (var i in a[(int)Mesh.ArrayType.Index].AsInt32Array()) idx.Add(b + i);
      }
      var arrays = new Godot.Collections.Array(); arrays.Resize((int)Mesh.ArrayType.Max);
      arrays[(int)Mesh.ArrayType.Vertex] = v.ToArray(); arrays[(int)Mesh.ArrayType.Normal] = nrm.ToArray();
      arrays[(int)Mesh.ArrayType.Color] = col.ToArray(); arrays[(int)Mesh.ArrayType.Index] = idx.ToArray();
      poses[k] = new ArrayMesh(); poses[k].AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
      if (k == 0) GD.Print($"[bots] rider pose: {v.Count} vertices ({col.Count(x => x.A == 0)} on the unlifted bike), {idx.Count / 3} triangles from {parts.Length} parts");
    }
    rig.Free();
    return poses;
  }
}
