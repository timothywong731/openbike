# Puts tools/assets on sys.path so tests can `import glb_inspect` from any cwd.
import json
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _glb_helpers  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
Point = namedtuple("Point", "x y z")


@pytest.fixture
def glb_bounds():
    """name -> (lo, hi): the world-space AABB of game/assets/models/landmarks/<name>.glb placed at its heritage.json site, x = e,
    y = n, z = metres OD (glTF +Y; the landmark scripts bake OD heights and the bearing into the vertices)."""
    sites = {a["name"]: a.get("site") for a in json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))["assets"]}

    def bounds(name):
        gltf, binary = _glb_helpers.read(ROOT / "game/assets/models/landmarks" / (name + ".glb"))
        assert not any(k in n for n in gltf["nodes"] for k in ("matrix", "translation", "rotation", "scale")), name
        v = np.concatenate([_glb_helpers.accessor(gltf, binary, p["attributes"]["POSITION"])
                            for m in gltf["meshes"] for p in m["primitives"]])
        e, n = sites[name]["e"], sites[name]["n"]
        world = np.column_stack([e + v[:, 0], n - v[:, 2], v[:, 1]])
        return Point(*world.min(axis=0)), Point(*world.max(axis=0))
    return bounds
