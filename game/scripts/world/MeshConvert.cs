using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public static class MeshConvert {
  /// <summary>Vertices are re-centred on their bounding-box centre (returned) so the node can sit there:
  /// visibility ranges and culling then measure from the tile, not from the world origin.</summary>
  public static ArrayMesh ToArrayMesh(MeshData m, Material? material, out Vector3 centre) => Mesh(Arrays(m, out centre), material);

  /// <summary>The surface arrays only: plain data, so a chunk streaming in builds them off the main thread.</summary>
  public static Godot.Collections.Array Arrays(MeshData m, out Vector3 centre) {
    Vector3 lo = new(float.MaxValue, float.MaxValue, float.MaxValue), hi = -lo;
    for (var i = 0; i < m.Positions.Length; i += 3) {
      var p = new Vector3(m.Positions[i], m.Positions[i + 1], m.Positions[i + 2]);
      lo = lo.Min(p); hi = hi.Max(p);
    }
    centre = (lo + hi) / 2;
    var c0 = centre;
    var v = new Vector3[m.Positions.Length / 3];
    var n = new Vector3[v.Length];
    var c = new Color[v.Length];
    var uv = new Vector2[v.Length];
    for (var i = 0; i < v.Length; i++) {
      v[i] = new Vector3(m.Positions[i * 3], m.Positions[i * 3 + 1], m.Positions[i * 3 + 2]) - c0;
      n[i] = new Vector3(m.Normals[i * 3], m.Normals[i * 3 + 1], m.Normals[i * 3 + 2]);
      c[i] = new Color(m.Colors[i * 4], m.Colors[i * 4 + 1], m.Colors[i * 4 + 2], m.Colors[i * 4 + 3]);
      uv[i] = new Vector2(m.Uvs[i * 2], m.Uvs[i * 2 + 1]);
    }
    var arrays = new Godot.Collections.Array();
    arrays.Resize((int)Godot.Mesh.ArrayType.Max);
    arrays[(int)Godot.Mesh.ArrayType.Vertex] = v;
    arrays[(int)Godot.Mesh.ArrayType.Normal] = n;
    arrays[(int)Godot.Mesh.ArrayType.Color] = c;
    arrays[(int)Godot.Mesh.ArrayType.TexUV] = uv;
    arrays[(int)Godot.Mesh.ArrayType.Index] = m.Indices;
    return arrays;
  }

  /// <summary>The mesh from <see cref="Arrays"/> (on the main thread: it uploads to the GPU).</summary>
  public static ArrayMesh Mesh(Godot.Collections.Array arrays, Material? material) {
    var mesh = new ArrayMesh();
    mesh.AddSurfaceFromArrays(Godot.Mesh.PrimitiveType.Triangles, arrays);
    if (material is not null) mesh.SurfaceSetMaterial(0, material);
    return mesh;
  }
}
