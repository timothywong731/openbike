"""Minimal GLB reader (numpy only): per-mesh vertices in Godot axes (x=east, y=up, z=-north).

Interim copy of the Task 1 interface (load, components); Task 1's version wins at merge.
"""
import json
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Mesh:
    name: str
    vertices: np.ndarray  # (N,3)
    faces: np.ndarray     # (M,3)


def load(path):
    raw = Path(path).read_bytes()
    json_size = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20+json_size])
    bin_start = 20 + json_size + 8
    blob = raw[bin_start:]

    def read(index):
        acc = gltf["accessors"][index]
        view = gltf["bufferViews"][acc["bufferView"]]
        count = acc["count"]
        dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[acc["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3}[acc["type"]]
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = view.get("byteStride")
        if stride and stride != width*np.dtype(dtype).itemsize:
            raw_arr = np.frombuffer(blob, np.uint8, count=count*stride, offset=start).reshape(count, stride)
            return raw_arr[:, :width*np.dtype(dtype).itemsize].copy().view(dtype).reshape(count, width)
        return np.frombuffer(blob, dtype, count=count*width, offset=start).reshape(count, width)

    meshes = []
    for mesh in gltf["meshes"]:
        verts, faces, base = [], [], 0
        for prim in mesh["primitives"]:
            v = read(prim["attributes"]["POSITION"]).astype(float)
            verts.append(v)
            idx = read(prim["indices"]).reshape(-1, 3).astype(int)
            faces.append(idx + base)
            base += len(v)
        meshes.append(Mesh(mesh.get("name", ""), np.vstack(verts), np.vstack(faces)))
    return meshes


def components(mesh):
    """Vertex arrays of the connected components of the face graph."""
    parent = list(range(len(mesh.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c in mesh.faces:
        parent[find(b)] = find(a)
        parent[find(c)] = find(a)
    groups = {}
    for i in range(len(parent)):
        groups.setdefault(find(i), []).append(i)
    return [mesh.vertices[g] for g in groups.values()]
