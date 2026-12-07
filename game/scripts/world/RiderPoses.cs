using Godot;
using OpenBike.Core.Riders;

namespace OpenBike.World;

/// <summary>The rider model (RiderAvatar) baked into one mesh per crank pose, for the instanced computer riders (BotRiders): pose k is the
/// rig posed at PackRender.PoseAngle(k), the angles the rig itself turns through when pedalling, so stepping the poses up pedals forward.
/// Vertex colour = the part's colour (linear); alpha 1 marks the jersey, which BotRiders' shader paints in the instance's colour, 0.5 the
/// helmet (white, the jersey's colour or black by the instance's alpha). The
/// wheels are not turned, and the round parts have fewer sides.</summary>
public static class RiderPoses {
  public static ArrayMesh[] Bake() {
    var rig = new RiderAvatar(); rig._Ready(); // built, not added to the tree
    var parts = rig.FindChildren("*", "MeshInstance3D", true, false).Cast<MeshInstance3D>().ToArray();
    foreach (var mi in parts) switch (mi.Mesh) { // instances are mostly far off: about a tenth of the rig's triangles
      case CapsuleMesh m: m.RadialSegments = 8; m.Rings = 2; break;
      case SphereMesh m: m.RadialSegments = 10; m.Rings = 5; break;
      case CylinderMesh m: m.RadialSegments = 6; m.Rings = 0; break;
      case TorusMesh m: m.Rings = 16; m.RingSegments = 6; break;
    }
    var poses = new ArrayMesh[PackRender.Poses];
    for (var k = 0; k < poses.Length; k++) {
      rig.Pose(PackRender.PoseAngle(k), 0, 0);
      List<Vector3> v = [], nrm = []; List<Color> col = []; List<int> idx = [];
      foreach (var mi in parts) {
        var xf = Transform3D.Identity;
        for (Node n = mi; n != rig; n = n.GetParent()) xf = ((Node3D)n).Transform * xf;
        var nb = xf.Basis.Inverse().Transposed();
        var albedo = ((StandardMaterial3D)((PrimitiveMesh)mi.Mesh).Material).AlbedoColor;
        var c = albedo.SrgbToLinear(); c.A = albedo == RiderAvatar.Jersey ? 1 : albedo == RiderAvatar.Helmet ? .5f : 0;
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
      if (k == 0) GD.Print($"[bots] rider pose: {v.Count} vertices, {idx.Count / 3} triangles from {parts.Length} parts");
    }
    rig.Free();
    return poses;
  }
}
