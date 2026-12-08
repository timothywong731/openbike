"""Read a GLB's triangles with numpy alone, and measure how its parts rest on what is beneath them.

Axes are glTF's, which are Godot's: x east, y up, z south. A component is a triangle soup, an (K, 3, 3) array of corner
positions, so tests can pass any mix of meshes, components and ground as the surfaces beneath a part.
"""
import json
import struct
from dataclasses import dataclass

import numpy as np

_DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
_EPS = 1e-4


@dataclass
class Mesh:
    name: str
    vertices: np.ndarray  # (N, 3) float64, world space, Godot axes
    faces: np.ndarray     # (M, 3) int64 indices into vertices


def load(path):
    """Every mesh instance in the default scene, transformed to world space (one Mesh per node)."""
    data = open(path, "rb").read()
    magic, _, length = struct.unpack_from("<4sII", data)
    if magic != b"glTF":
        raise ValueError(f"{path} is not a GLB")
    doc, blob, offset = None, b"", 12
    while offset < length:
        size, kind = struct.unpack_from("<II", data, offset)
        chunk = data[offset + 8:offset + 8 + size]
        if kind == 0x4E4F534A:
            doc = json.loads(chunk)
        elif kind == 0x004E4942:
            blob = chunk
        offset += 8 + size

    def accessor(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        dtype, width = np.dtype(_DTYPES[a["componentType"]]), _WIDTHS[a["type"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = view.get("byteStride") or dtype.itemsize * width
        return np.ndarray((a["count"], width), dtype, blob, start, (stride, dtype.itemsize)).astype(np.float64)

    def local(node):
        if "matrix" in node:
            return np.array(node["matrix"], float).reshape(4, 4).T  # glTF stores column-major
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        rot = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m = np.eye(4)
        m[:3, :3] = rot * np.array(node.get("scale", (1, 1, 1)))
        m[:3, 3] = node.get("translation", (0, 0, 0))
        return m

    meshes = []

    def walk(i, parent):
        node = doc["nodes"][i]
        world = parent @ local(node)
        if "mesh" in node:
            gltf_mesh = doc["meshes"][node["mesh"]]
            verts, faces = [], []
            for prim in gltf_mesh["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                p = accessor(prim["attributes"]["POSITION"])
                idx = accessor(prim["indices"]).astype(np.int64).reshape(-1, 3) if "indices" in prim \
                    else np.arange(len(p)).reshape(-1, 3)
                faces.append(idx + sum(len(v) for v in verts))
                verts.append(p @ world[:3, :3].T + world[:3, 3])
            if verts:
                meshes.append(Mesh(gltf_mesh.get("name") or node.get("name", ""), np.vstack(verts), np.vstack(faces)))
        for child in node.get("children", ()):
            walk(child, world)

    scene = doc["scenes"][doc.get("scene", 0)]
    for root in scene["nodes"]:
        walk(root, np.eye(4))
    return meshes


def combine(meshes, name="combined"):
    """One Mesh from several, so parts of different materials can join one component."""
    offsets = np.cumsum([0] + [len(m.vertices) for m in meshes])
    return Mesh(name, np.vstack([m.vertices for m in meshes]), np.vstack([m.faces + o for m, o in zip(meshes, offsets)]))


def _pieces(mesh):
    """Triangles grouped by shared (welded) corners: exporters split corners by normal, so weld by position first."""
    _, ids = np.unique(np.round(mesh.vertices / 1e-5).astype(np.int64), axis=0, return_inverse=True)
    faces = ids.reshape(-1)[mesh.faces]
    parent = list(range(int(ids.max()) + 1))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b, c in faces:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[find(rc)] = ra
    roots = np.array([find(f[0]) for f in faces])
    tris = mesh.vertices[mesh.faces]
    return [tris[roots == r] for r in np.unique(roots)]


def _vertical_hits(points, tris):
    """Where each vertical line through `points` crosses `tris`: (P, T) heights (nan = miss) and the face normal's y sign."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    d, e = b - a, c - a
    det = d[:, 0] * e[:, 2] - d[:, 2] * e[:, 0]            # face normal y = -det
    ok = np.abs(det) > 1e-12                                # vertical faces never cross a vertical line
    det = np.where(ok, det, 1)
    px = points[:, None, 0] - a[None, :, 0]
    pz = points[:, None, 2] - a[None, :, 2]
    s = (px * e[None, :, 2] - pz * e[None, :, 0]) / det
    t = (d[None, :, 0] * pz - d[None, :, 2] * px) / det
    inside = ok & (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9)
    y = a[None, :, 1] + s * d[None, :, 1] + t * e[None, :, 1]
    return np.where(inside, y, np.nan), np.broadcast_to(-np.sign(det) * ok, y.shape)


def _gaps(points, tris, buried=True):
    """Per point: distance down to the nearest surface beneath; 0 inside a solid, and with `buried` also under an open
    top surface such as the ground."""
    if not len(tris):
        return np.full(len(points), np.inf)
    out = np.empty(len(points))
    step = max(1, 2_000_000 // len(tris))                   # bounded memory on big soups
    for i in range(0, len(points), step):
        p = points[i:i + step]
        y, up = _vertical_hits(p, tris)
        rel = y - p[:, 1:2]
        below = np.where(rel <= _EPS, rel, -np.inf)
        above = np.where(rel > _EPS, rel, np.inf)
        bi, ai = below.argmax(1), above.argmin(1)
        rows = np.arange(len(p))
        has_below, has_above = np.isfinite(below[rows, bi]), np.isfinite(above[rows, ai])
        inside = has_below & (up[rows, bi] < 0)                       # nearest face beneath is a solid's underside
        under = buried & ~has_below & has_above & (up[rows, ai] > 0)  # under ground or another top face
        gap = np.where(has_below, np.maximum(-below[rows, bi], 0), np.inf)
        out[i:i + step] = np.where(inside | under, 0, gap)
    return out


def _segment_hits(starts, ends, tris, each=False):
    """True if any segment crosses any triangle (Moller-Trumbore); each: one bool per segment."""
    step = max(1, 1_000_000 // len(tris))
    if len(starts) > step:
        parts = [_segment_hits(starts[i:i + step], ends[i:i + step], tris, each) for i in range(0, len(starts), step)]
        return np.concatenate(parts) if each else any(parts)
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    d = (ends - starts)[:, None, :]
    e1, e2 = (b - a)[None], (c - a)[None]
    h = np.cross(d, e2)
    det = np.einsum("ijk,ijk->ij", e1, h)
    ok = np.abs(det) > 1e-12
    inv = 1 / np.where(ok, det, 1)
    s = starts[:, None, :] - a[None]
    u = np.einsum("ijk,ijk->ij", s, h) * inv
    q = np.cross(s, e1)
    v = np.einsum("ijk,ijk->ij", d, q) * inv
    t = np.einsum("ijk,ijk->ij", e2, q) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)
    return hit.any(1) if each else bool(hit.any())


def _touch(p, q, tol):
    """Two pieces touch if one's corner lies in or within `tol` on top of the other, or an edge crosses a face."""
    for x, y in ((p, q), (q, p)):
        pts = np.unique(x.reshape(-1, 3), axis=0)
        if (_gaps(pts, y, buried=False) <= tol).any():
            return True
        edges = np.concatenate([x[:, [0, 1]], x[:, [1, 2]], x[:, [2, 0]]])
        if _segment_hits(edges[:, 0], edges[:, 1], y):
            return True
    return False


def components(mesh, touching=True, tol=0.01):
    """Parts of a mesh as triangle soups (K, 3, 3). With `touching`, parts that rest on, wrap or pierce each other join one
    component, so a figure's arm or a wing tip counts with its body.
    ponytail: pairwise contact on bounding-box neighbours, fine for a few hundred parts; add a BVH for whole districts."""
    parts = _pieces(mesh)
    if not touching:
        return parts
    lo = np.array([p.reshape(-1, 3).min(0) for p in parts]) - tol
    hi = np.array([p.reshape(-1, 3).max(0) for p in parts]) + tol
    parent = list(range(len(parts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(parts)):
        near = np.nonzero(np.all(lo[i + 1:] <= hi[i], 1) & np.all(hi[i + 1:] >= lo[i], 1))[0] + i + 1
        for j in near:
            if find(i) != find(j) and _touch(parts[i], parts[j], tol):
                parent[find(j)] = find(i)
    groups = {}
    for i, part in enumerate(parts):
        groups.setdefault(find(i), []).append(part)
    return [np.concatenate(g) for g in groups.values()]


def lowest_gap(component, others):
    """Vertical distance from the component's lowest corner(s) down to the nearest surface among `others` (one soup or a
    list of them). 0 when that corner is inside a solid or under the ground; inf over nothing. The best-supported of the
    corners within 1 mm of the lowest point counts, so a slab resting on one corner is seated."""
    soup = np.concatenate(others) if isinstance(others, (list, tuple)) else others
    pts = component.reshape(-1, 3)
    low = np.unique(pts[pts[:, 1] <= pts[:, 1].min() + 1e-3], axis=0)
    return float(_gaps(low, soup).min())
