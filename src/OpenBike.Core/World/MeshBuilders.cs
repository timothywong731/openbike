using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>Plain arrays: Positions/Normals xyz, Colors rgba, Uvs xy per vertex. Triangles wound for Godot (clockwise = front).</summary>
public sealed record MeshData(float[] Positions, float[] Normals, float[] Colors, float[] Uvs, int[] Indices);

public static class MeshBuilders
{
    internal sealed class Builder(int verts = 0, int indices = 0) // sized up front where known: a streamed chunk's terrain is megabytes, built on a worker
    {
        public readonly List<float> P = new(verts * 3), N = new(verts * 3), C = new(verts * 4), U = new(verts * 2);
        public readonly List<int> I = new(indices);
        public int Vert(Vector3 p, Vector3 n, float r, float g, float b, float u, float v)
        {
            P.Add(p.X); P.Add(p.Y); P.Add(p.Z); N.Add(n.X); N.Add(n.Y); N.Add(n.Z);
            C.Add(r); C.Add(g); C.Add(b); C.Add(1); U.Add(u); U.Add(v);
            return P.Count / 3 - 1;
        }
        // Emit the triangle so its (Godot, clockwise-front) face points along 'want'.
        public void Tri(int a, int b, int c, Vector3 want)
        {
            Vector3 V(int i) => new(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]);
            var cross = Vector3.Cross(V(c) - V(a), V(b) - V(a));
            if (Vector3.Dot(cross, want) >= 0) { I.Add(a); I.Add(b); I.Add(c); } else { I.Add(a); I.Add(c); I.Add(b); }
        }
        public MeshData Build() => new(P.ToArray(), N.ToArray(), C.ToArray(), U.ToArray(), I.ToArray());
    }

    public static MeshData Merge(IEnumerable<MeshData> parts)
    {
        var b = new Builder();
        foreach (var m in parts)
        {
            int off = b.P.Count / 3;
            b.P.AddRange(m.Positions); b.N.AddRange(m.Normals); b.C.AddRange(m.Colors); b.U.AddRange(m.Uvs);
            foreach (var i in m.Indices) b.I.Add(i + off);
        }
        return b.Build();
    }

    public static MeshData RoadRibbon(IReadOnlyList<Vector3> centre, float width, bool closed, float lift = 0.05f, IReadOnlyList<float>? widths = null)
    {
        var b = new Builder();
        int n = centre.Count;
        float along = 0;
        for (int i = 0; i <= (closed ? n : n - 1); i++)
        {
            int k = i % n; // closed: emit a duplicate of point 0 at the end so v runs to the full length (no UV wrap)
            float half = (widths?[k] ?? width) / 2;
            var prev = centre[closed ? (k + n - 1) % n : Math.Max(i - 1, 0)];
            var next = centre[closed ? (k + 1) % n : Math.Min(i + 1, n - 1)];
            var t = new Vector2(next.X - prev.X, next.Z - prev.Z);
            t = t.LengthSquared() > 1e-12f ? Vector2.Normalize(t) : new Vector2(0, -1);
            var right = new Vector3(-t.Y, 0, t.X); // heading north (-Z) -> east (+X)
            if (i > 0) along += Vector3.Distance(centre[(i - 1) % n], centre[k]);
            var p = centre[k] + new Vector3(0, lift, 0);
            b.Vert(p - right * half, Vector3.UnitY, 1, 1, 1, 0, along);
            b.Vert(p + right * half, Vector3.UnitY, 1, 1, 1, 1, along);
        }
        int quads = closed ? n : n - 1;
        for (int i = 0; i < quads; i++)
        {
            int l = i * 2, r = l + 1, l2 = l + 2, r2 = l2 + 1;
            b.Tri(l, l2, r, Vector3.UnitY);
            b.Tri(r, l2, r2, Vector3.UnitY);
        }
        return b.Build();
    }

    public static MeshData PavementQuad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float left, float right, float from, float to)
    {
        var mesh = new Builder(4, 6);
        mesh.Vert(a, Vector3.UnitY, 1, 1, 1, left, from);
        mesh.Vert(b, Vector3.UnitY, 1, 1, 1, right, from);
        mesh.Vert(c, Vector3.UnitY, 1, 1, 1, left, to);
        mesh.Vert(d, Vector3.UnitY, 1, 1, 1, right, to);
        mesh.Tri(0, 2, 1, Vector3.UnitY);
        mesh.Tri(1, 2, 3, Vector3.UnitY);
        return mesh.Build();
    }

    public static MeshData TerrainTile(Heightmap hm, byte[] landcover, TerrainInfo info, int col0, int row0, int size, int stride,
        double originE, double originN, Func<byte, (float r, float g, float b)> palette, float skirt = 0f,
        Func<double, double, double, double>? ground = null) // (e, n, heightmap h) -> h to draw, e.g. PalaceSite.MemorialGround
    {
        int steps = (size + stride - 1) / stride;
        var b = new Builder((steps + 1) * (steps + 5), 6 * steps * (steps + 4)); // the grid plus a skirt row per edge
        int V(int k) => Math.Min(k * stride, size);
        double H(int c, int r)
        {
            double e = info.E0 + c * info.CellM, n = info.N0 + r * info.CellM, h = hm.HeightAt(e, n);
            return ground is null ? h : ground(e, n, h);
        }
        for (int j = 0; j <= steps; j++)
            for (int i = 0; i <= steps; i++)
            {
                int c = Math.Min(col0 + V(i), info.Cols - 1), r = Math.Min(row0 + V(j), info.Rows - 1);
                double e = info.E0 + c * info.CellM, nn = info.N0 + r * info.CellM;
                var pos = WorldFrame.ToLocal(e, nn, H(c, r), originE, originN);
                // central-difference normal over +-stride cells (north is -Z)
                int c1 = Math.Min(c + stride, info.Cols - 1), c0 = Math.Max(c - stride, 0);
                int r1 = Math.Min(r + stride, info.Rows - 1), r0 = Math.Max(r - stride, 0);
                double dx = (H(c1, r) - H(c0, r)) / Math.Max((c1 - c0) * info.CellM, 1e-6);
                double dn = (H(c, r1) - H(c, r0)) / Math.Max((r1 - r0) * info.CellM, 1e-6);
                var nrm = Vector3.Normalize(new Vector3((float)-dx, 1, (float)dn));
                var (cr, cg, cb) = palette(landcover[r * info.Cols + c]);
                b.Vert(pos, nrm, cr, cg, cb, (float)(e - originE), (float)-(nn - originN));
            }
        int w = steps + 1;
        for (int j = 0; j < steps; j++)
            for (int i = 0; i < steps; i++)
            {
                int a = j * w + i, bb = a + 1, c2 = a + w, d = c2 + 1;
                b.Tri(a, c2, bb, Vector3.UnitY);
                b.Tri(bb, c2, d, Vector3.UnitY);
            }
        if (skirt > 0)
        {
            // vertical strip dropping from every border edge hides LOD/tile cracks
            void Edge(IEnumerable<int> run, Vector3 outward)
            {
                int prev = -1, prevS = -1;
                foreach (int v in run)
                {
                    var p = new Vector3(b.P[v * 3], b.P[v * 3 + 1], b.P[v * 3 + 2]);
                    int sv = b.Vert(p - new Vector3(0, skirt, 0), outward, b.C[v * 4], b.C[v * 4 + 1], b.C[v * 4 + 2], b.U[v * 2], b.U[v * 2 + 1]);
                    if (prev >= 0) { b.Tri(prev, v, prevS, outward); b.Tri(v, sv, prevS, outward); }
                    prev = v; prevS = sv;
                }
            }
            var r = Enumerable.Range(0, w);
            Edge(r, Vector3.UnitZ);                                     // row0 = south
            Edge(r.Select(i => steps * w + i), -Vector3.UnitZ);         // north
            Edge(r.Select(j => j * w), -Vector3.UnitX);                 // west
            Edge(r.Select(j => j * w + steps), Vector3.UnitX);          // east
        }
        return b.Build();
    }

    /// <summary>Flat polygon facing up at height y (ear clipping; any winding).</summary>
    public static MeshData FlatPolygon(IReadOnlyList<Vector2> pts, float y)
    {
        var b = new Builder();
        foreach (var p in pts) b.Vert(new Vector3(p.X, y, p.Y), Vector3.UnitY, 1, 1, 1, p.X, p.Y);
        foreach (var (x, yy, z) in Triangulate(pts)) b.Tri(x, yy, z, Vector3.UnitY);
        return b.Build();
    }

    /// <param name="bottom">Also cap it below, facing down (a block over an opening).</param>
    public static MeshData Extrude(IReadOnlyList<Vector2> footprintLocal, float baseY, float height, bool bottom = false,
        IReadOnlySet<int>? omitWalls = null, LondonArchitecture? architecture = null)
    {
        var b = new Builder();
        int n = footprintLocal.Count;
        float top = baseY + height;
        float area = SignedArea(footprintLocal);
        float flip = area < 0 ? -1 : 1;
        var finish = architecture?.Finish(height) ?? Vector3.One;
        int Point(Vector3 position, Vector3 normal, float u, float v) =>
            b.Vert(position, normal, finish.X, finish.Y, finish.Z, u, v);
        for (int i = 0; i < n; i++)
        {
            if (omitWalls?.Contains(i) == true) continue;
            var p = footprintLocal[i]; var q = footprintLocal[(i + 1) % n];
            var d = q - p;
            if (d.LengthSquared() < 1e-12f) continue;
            var out2 = Vector2.Normalize(new Vector2(d.Y, -d.X)) * flip;
            var nrm = new Vector3(out2.X, 0, out2.Y);
            float len = d.Length();
            var u = architecture?.Bays(len) ?? len;
            int a = Point(new Vector3(p.X, baseY, p.Y), nrm, 0, 0);
            int c = Point(new Vector3(q.X, baseY, q.Y), nrm, u, 0);
            int e = Point(new Vector3(p.X, top, p.Y), nrm, 0, height);
            int f = Point(new Vector3(q.X, top, q.Y), nrm, u, height);
            b.Tri(a, c, e, nrm);
            b.Tri(c, f, e, nrm);
        }
        var tris = Triangulate(footprintLocal);
        var rise = architecture?.RoofRise(height) ?? 0;
        var canopy = rise > 0 ? HipRidge(footprintLocal, area) : null;
        var cap = canopy ?? footprintLocal;
        float capY = canopy is null ? top : top + rise;
        int r0 = b.P.Count / 3;
        foreach (var p in cap) Point(new Vector3(p.X, capY, p.Y), Vector3.UnitY, p.X, p.Y);
        foreach (var (x, y, z) in tris) b.Tri(r0 + x, r0 + y, r0 + z, Vector3.UnitY);
        if (canopy is not null)
        {
            for (int i = 0; i < n; i++)
            {
                var j = (i + 1) % n;
                var a = new Vector3(footprintLocal[i].X, top, footprintLocal[i].Y);
                var c = new Vector3(footprintLocal[j].X, top, footprintLocal[j].Y);
                var d = new Vector3(canopy[i].X, capY, canopy[i].Y);
                var e = new Vector3(canopy[j].X, capY, canopy[j].Y);
                var normal = Vector3.Normalize(Vector3.Cross(c - a, d - a));
                if (normal.Y < 0) normal = -normal;
                var first = Point(a, normal, a.X, a.Z);
                Point(c, normal, c.X, c.Z);
                Point(d, normal, d.X, d.Z);
                Point(e, normal, e.X, e.Z);
                b.Tri(first, first + 1, first + 2, normal);
                b.Tri(first + 1, first + 3, first + 2, normal);
            }
        }
        if (bottom)
        {
            int r1 = b.P.Count / 3;
            foreach (var p in footprintLocal) b.Vert(new Vector3(p.X, baseY, p.Y), -Vector3.UnitY, 1, 1, 1, p.X, p.Y);
            foreach (var (x, y, z) in tris) b.Tri(r1 + x, r1 + y, r1 + z, -Vector3.UnitY);
        }
        return b.Build();
    }

    static Vector2[]? HipRidge(IReadOnlyList<Vector2> ring, float area)
    {
        if (ring.Count != 4) return null;
        var a = ring[1] - ring[0];
        var b = ring[3] - ring[0];
        var length = a.Length();
        var depth = b.Length();
        // Keep the roof inside the surveyed footprint. Irregular outlines keep their original flat cap.
        if (Math.Min(length, depth) < 3 || Math.Max(length, depth) > 31 ||
            Math.Abs(area) < length * depth * .92f ||
            Vector2.DistanceSquared(ring[2], ring[0] + a + b) > .36f) return null;
        var centre = ring.Aggregate(Vector2.Zero, (sum, p) => sum + p) * .25f;
        var along = Vector2.Normalize(length >= depth ? a : b);
        return ring.Select(p =>
        {
            var offset = p - centre;
            var longitudinal = along * Vector2.Dot(offset, along);
            return centre + longitudinal * .69f + (offset - longitudinal) * .2f;
        }).ToArray();
    }

    static float SignedArea(IReadOnlyList<Vector2> p)
    {
        float a = 0;
        for (int i = 0; i < p.Count; i++) { var u = p[i]; var v = p[(i + 1) % p.Count]; a += u.X * v.Y - v.X * u.Y; }
        return a / 2;
    }

    // ponytail: O(n^2) ear clipping, simple polygons only (no holes). Inputs must be local (small) coordinates.
    // Duplicate and collinear points are dropped up front; if no ear is found the least significant vertex is dropped.
    static List<(int, int, int)> Triangulate(IReadOnlyList<Vector2> p)
    {
        const float Eps = 1e-3f; // m^2-ish; fine for local metres
        var res = new List<(int, int, int)>();
        var idx = new List<int>();
        for (int i = 0; i < p.Count; i++)
            if (idx.Count == 0 || Vector2.DistanceSquared(p[idx[^1]], p[i]) > 1e-8f) idx.Add(i);
        while (idx.Count > 1 && Vector2.DistanceSquared(p[idx[0]], p[idx[^1]]) <= 1e-8f) idx.RemoveAt(idx.Count - 1);
        if (idx.Count < 3) return res;
        float sign = SignedArea(idx.Select(i => p[i]).ToArray()) >= 0 ? 1 : -1;
        float Cr(Vector2 a, Vector2 b, Vector2 c) => ((b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X)) * sign;
        float CrAt(int k) => Cr(p[idx[(k + idx.Count - 1) % idx.Count]], p[idx[k]], p[idx[(k + 1) % idx.Count]]);
        for (bool dropped = true; dropped && idx.Count > 3;) // collinear points
        {
            dropped = false;
            for (int k = 0; k < idx.Count && idx.Count > 3; k++)
                if (Math.Abs(CrAt(k)) <= Eps) { idx.RemoveAt(k); dropped = true; k--; }
        }
        while (idx.Count > 3)
        {
            bool clipped = false;
            for (int k = 0; k < idx.Count && !clipped; k++)
            {
                int i0 = idx[(k + idx.Count - 1) % idx.Count], i1 = idx[k], i2 = idx[(k + 1) % idx.Count];
                Vector2 a = p[i0], b = p[i1], c = p[i2];
                if (Cr(a, b, c) <= Eps) continue; // reflex or degenerate
                bool inside = false;
                foreach (var j in idx)
                {
                    var q = p[j];
                    if (j == i0 || j == i1 || j == i2 || q == a || q == b || q == c) continue;
                    if (Cr(a, b, q) >= 0 && Cr(b, c, q) >= 0 && Cr(c, a, q) >= 0) { inside = true; break; }
                }
                if (inside) continue;
                res.Add((i0, i1, i2)); idx.RemoveAt(k); clipped = true;
            }
            if (clipped) continue;
            int worst = 0; // stuck (self-touching input): drop the vertex that contributes least
            for (int k = 1; k < idx.Count; k++) if (Math.Abs(CrAt(k)) < Math.Abs(CrAt(worst))) worst = k;
            idx.RemoveAt(worst);
        }
        if (idx.Count == 3 && CrAt(0) > 0) res.Add((idx[0], idx[1], idx[2]));
        return res;
    }

    /// <summary>Remove quads by centre from an intact road or footpath ribbon.</summary>
    public static MeshData CutRibbon(MeshData road, double originE, double originN, Func<double, double, bool> cut)
    {
        var kept = new List<int>(road.Indices.Length);
        for (var q = 0; q < road.Indices.Length; q += 6)
        {
            var row = q / 3;
            double x = 0, z = 0;
            for (var i = 0; i < 4; i++) { x += road.Positions[(row + i) * 3]; z += road.Positions[(row + i) * 3 + 2]; }
            double e = originE + x / 4, n = originN - z / 4;
            if (!cut(e, n))
                for (var i = 0; i < 6; i++) kept.Add(road.Indices[q + i]);
        }
        return kept.Count == road.Indices.Length ? road : road with { Indices = kept.ToArray() };
    }
}
