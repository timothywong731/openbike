"""Pure-Python GLB reader for the asset tests (numpy only): each mesh in Godot axes, and its connected parts.

ponytail: Task 3's minimal copy of the M7 Task 1 interface; Task 1's version replaces it at merge.
"""
import json
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np

COMPONENT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


@dataclass
class Mesh:
    name: str
    vertices: np.ndarray   # (N, 3) metres, glTF/Godot axes (+Y up), node transforms applied
    faces: np.ndarray      # (M, 3) indices into vertices


def read(path):
    """(gltf json, binary chunk) of a .glb."""
    data = Path(path).read_bytes()
    magic, _, _, json_length, kind = struct.unpack_from("<4sIII4s", data)
    assert magic == b"glTF" and kind == b"JSON", path
    binary_at = 20 + json_length
    return json.loads(data[20:binary_at]), data[binary_at + 8:]


def accessor(gltf, binary, index):
    """An accessor as an (count, width) float or int array; normalized integers come back as 0..1 floats."""
    a = gltf["accessors"][index]
    view = gltf["bufferViews"][a["bufferView"]]
    dtype, width = np.dtype(COMPONENT[a["componentType"]]), WIDTH[a["type"]]
    stride = view.get("byteStride") or dtype.itemsize * width
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    rows = np.ndarray((a["count"], width), dtype, binary, start, (stride, dtype.itemsize))
    if a.get("normalized"):
        return rows.astype(float) / np.iinfo(dtype).max
    return rows.astype(float if dtype.kind == "f" else np.int64)


def _local(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    rotation = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    m = np.eye(4)
    m[:3, :3] = rotation * np.array(node.get("scale", (1, 1, 1)))
    m[:3, 3] = node.get("translation", (0, 0, 0))
    return m


def load(path):
    """Every mesh node of the default scene as one Mesh (its primitives joined), in world space."""
    gltf, binary = read(path)
    out = []

    def walk(index, parent):
        node = gltf["nodes"][index]
        world = parent @ _local(node)
        if "mesh" in node:
            verts, faces = [], []
            for p in gltf["meshes"][node["mesh"]]["primitives"]:
                v = accessor(gltf, binary, p["attributes"]["POSITION"])
                i = accessor(gltf, binary, p["indices"]).reshape(-1, 3) if "indices" in p else np.arange(len(v)).reshape(-1, 3)
                faces.append(i + sum(len(x) for x in verts))
                verts.append(v @ world[:3, :3].T + world[:3, 3])
            out.append(Mesh(gltf["meshes"][node["mesh"]].get("name", node.get("name", "")), np.vstack(verts), np.vstack(faces)))
        for child in node.get("children", []):
            walk(child, world)

    for root in gltf["scenes"][gltf.get("scene", 0)]["nodes"]:
        walk(root, np.eye(4))
    return out


def components(mesh, weld=1e-5):
    """The mesh's connected parts as vertex position arrays (K, 3). Vertices at the same place count as one (flat-shaded meshes
    split every corner), so a part is what is joined by shared geometry, not by index."""
    keys = np.round(mesh.vertices / weld).astype(np.int64)
    _, ids = np.unique(keys, axis=0, return_inverse=True)
    ids = ids.ravel()
    parent = np.arange(ids.max() + 1)

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b, c in ids[mesh.faces]:
        ra, rb, rc = root(a), root(b), root(c)
        parent[rb] = ra
        parent[root(rc)] = ra
    used = np.unique(mesh.faces)
    labels = np.array([root(ids[v]) for v in used])
    return [mesh.vertices[used[labels == label]] for label in np.unique(labels)]


def lowest_gap(component, others):
    """How far the part's lowest vertex is above the nearest triangle of `others` (Meshes) straight below it (inf if none)."""
    p = component[np.argmin(component[:, 1])]
    best = np.inf
    for mesh in others:
        a, b, c = (mesh.vertices[mesh.faces[:, k]] for k in range(3))
        # barycentric test in the horizontal (x, z) plane, then the triangle's height at p
        v0, v1 = (b - a)[:, [0, 2]], (c - a)[:, [0, 2]]
        v2 = p[[0, 2]] - a[:, [0, 2]]
        det = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
        ok = np.abs(det) > 1e-12
        u = np.where(ok, (v2[:, 0] * v1[:, 1] - v2[:, 1] * v1[:, 0]) / np.where(ok, det, 1), -1)
        w = np.where(ok, (v0[:, 0] * v2[:, 1] - v0[:, 1] * v2[:, 0]) / np.where(ok, det, 1), -1)
        inside = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
        heights = (a[:, 1] + u * (b - a)[:, 1] + w * (c - a)[:, 1])[inside]
        gaps = p[1] - heights[heights <= p[1] + 1e-6]
        if gaps.size:
            best = min(best, gaps.min())
    return best
