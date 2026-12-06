"""Raw GLB access for the asset tests, beside glb_inspect (which gives meshes and their parts): the JSON, the binary chunk and
any accessor, for attributes glb_inspect leaves out (vertex colour, node extras)."""
import json
import struct
from pathlib import Path

import numpy as np

_DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(path):
    """(gltf json, binary chunk) of a .glb."""
    data = Path(path).read_bytes()
    magic, _, _, json_length, kind = struct.unpack_from("<4sIII4s", data)
    assert magic == b"glTF" and kind == b"JSON", path
    binary_at = 20 + json_length
    return json.loads(data[20:binary_at]), data[binary_at + 8:]


def accessor(gltf, binary, index):
    """An accessor as a (count, width) array: floats as float, normalized integers as 0..1 floats, indices as int64."""
    a = gltf["accessors"][index]
    view = gltf["bufferViews"][a["bufferView"]]
    dtype, width = np.dtype(_DTYPES[a["componentType"]]), _WIDTHS[a["type"]]
    stride = view.get("byteStride") or dtype.itemsize * width
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    rows = np.ndarray((a["count"], width), dtype, binary, start, (stride, dtype.itemsize))
    if a.get("normalized"):
        return rows.astype(float) / np.iinfo(dtype).max
    return rows.astype(float if dtype.kind == "f" else np.int64)
