# Puts tools/assets on sys.path so tests can `import glb_inspect` from any cwd.
import json
import os
import subprocess
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


ASSETS = Path(__file__).resolve().parents[1]
ROOT = ASSETS.parents[1]


@pytest.fixture
def blender_run(tmp_path):
    """run(code): the snippet in headless Blender with tools/assets on sys.path; returns stdout. Skips without Blender."""
    import build_assets
    exe = os.environ.get("BLENDER", build_assets.BLENDER)
    if not Path(exe).exists():
        pytest.skip(f"Blender not found at {exe}")
    script = tmp_path / "lettering_snippet.py"

    def run(code):
        script.write_text(f"import sys\nsys.path.insert(0, {str(ASSETS)!r})\n{code}\n", encoding="utf-8")
        done = subprocess.run([exe, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)],
                              cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace")
        assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout

    yield run
    (ROOT / "build/lettering" / f"{script.stem}.jsonl").unlink(missing_ok=True)   # a snippet that letters writes a log


import _glb_helpers  # noqa: E402

Point = namedtuple("Point", "x y z")


@pytest.fixture
def glb_bounds():
    """name -> (lo, hi): the world-space AABB of game/assets/models/landmarks/<name>.glb placed at its heritage.json site, x = e,
    y = n, z = metres OD (glTF +Y; the landmark scripts bake OD heights and the bearing into the vertices)."""
    def bounds(name):
        world = np.concatenate([t.reshape(-1, 3) for t in _landmark_world(name)])
        return Point(*world.min(axis=0)), Point(*world.max(axis=0))
    return bounds


@pytest.fixture
def glb_triangles():
    """name -> float array [count, 3 corners, (x, y, z)]: the triangles of the landmark GLB in glb_bounds' world space."""
    return lambda name: np.concatenate(_landmark_world(name))


def _landmark_world(name):
    """Each primitive's triangles of game/assets/models/landmarks/<name>.glb at its heritage.json site: x = e, y = n, z = metres OD."""
    site = next(a["site"] for a in json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))["assets"]
                if a["name"] == name)
    gltf, binary = _glb_helpers.read(ROOT / "game/assets/models/landmarks" / (name + ".glb"))
    assert not any(k in n for n in gltf["nodes"] for k in ("matrix", "translation", "rotation", "scale")), name
    out = []
    for m in gltf["meshes"]:
        for p in m["primitives"]:
            v = _glb_helpers.accessor(gltf, binary, p["attributes"]["POSITION"])
            world = np.column_stack([site["e"] + v[:, 0], site["n"] - v[:, 2], v[:, 1]])
            out.append(world[_glb_helpers.accessor(gltf, binary, p["indices"]).reshape(-1, 3)])
    return out
