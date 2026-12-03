using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public static class MeshConvert {
  public static ArrayMesh ToArrayMesh(MeshData m, Material? material) {
    var v = new Vector3[m.Positions.Length / 3];
    var n = new Vector3[v.Length];
    var c = new Color[v.Length];
    var uv = new Vector2[v.Length];
    for (var i = 0; i < v.Length; i++) {
      v[i] = new Vector3(m.Positions[i * 3], m.Positions[i * 3 + 1], m.Positions[i * 3 + 2]);
      n[i] = new Vector3(m.Normals[i * 3], m.Normals[i * 3 + 1], m.Normals[i * 3 + 2]);
      c[i] = new Color(m.Colors[i * 4], m.Colors[i * 4 + 1], m.Colors[i * 4 + 2], m.Colors[i * 4 + 3]);
      uv[i] = new Vector2(m.Uvs[i * 2], m.Uvs[i * 2 + 1]);
    }
    var arrays = new Godot.Collections.Array();
    arrays.Resize((int)Mesh.ArrayType.Max);
    arrays[(int)Mesh.ArrayType.Vertex] = v;
    arrays[(int)Mesh.ArrayType.Normal] = n;
    arrays[(int)Mesh.ArrayType.Color] = c;
    arrays[(int)Mesh.ArrayType.TexUV] = uv;
    arrays[(int)Mesh.ArrayType.Index] = m.Indices;
    var mesh = new ArrayMesh();
    mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
    if (material is not null) mesh.SurfaceSetMaterial(0, material);
    return mesh;
  }
}
