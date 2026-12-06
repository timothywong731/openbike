"""One tree style (tools/assets/trees.py): a connected, tapering skeleton, every leaf cluster on a branch, sway from the root, the
triangle budget, and nothing else the kit scripts write changed. Metric checks scale the unit-height GLBs by their nominal height.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_trees.py
"""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/assets"))
import glb_inspect  # noqa: E402

URBAN = ROOT / "game/assets/models/urban"
LANDMARKS = ROOT / "game/assets/models/landmarks"
TREES = [f"tree-{species}-{i}" for species in ("london-plane", "lime") for i in range(3)]
EVERY_LOD = TREES + [t + "-lod1" for t in TREES]


def tree(name):
    """The tree's single primitive in metres: positions, RGBA per vertex, triangles, and its node."""
    gltf, binary = glb_inspect.read(URBAN / f"{name}.glb")
    node, = [n for n in gltf["nodes"] if "mesh" in n]
    primitive, = gltf["meshes"][node["mesh"]]["primitives"]
    height = node["extras"]["nominal_height_m"]
    positions = glb_inspect.accessor(gltf, binary, primitive["attributes"]["POSITION"]) * height
    rgba = glb_inspect.accessor(gltf, binary, primitive["attributes"]["COLOR_0"])
    triangles = glb_inspect.accessor(gltf, binary, primitive["indices"]).reshape(-1, 3)
    return SimpleNamespace(positions=positions, rgba=rgba, triangles=triangles, node=node, height=height, gltf=gltf)


def part(t, leaves):
    """Bark or leaves as a compact mesh: leaf faces are green (G clearly above R), bark faces brown."""
    rgb = t.rgba[t.triangles[:, 0], :3]
    faces = t.triangles[(rgb[:, 1] > rgb[:, 0] * 1.12) == leaves]
    used, faces = np.unique(faces, return_inverse=True)
    return SimpleNamespace(name="leaves" if leaves else "bark", vertices=t.positions[used], faces=faces.reshape(-1, 3))


@pytest.mark.parametrize("name", TREES)   # the far LOD's tubes simply overlap: no junction shows from 320 m
def test_trunk_single_connected_tapering(name):
    t = tree(name)
    assert len(glb_inspect.components(part(t, leaves=False))) == 1, "trunk and branches must be one joined mesh"
    skeleton = json.loads(t.node["extras"]["skeleton"])
    assert skeleton[0]["parent"] is None and abs(min(p[2] for p in skeleton[0]["points"])) < 1e-6, "the trunk stands on the ground"
    for i, branch in enumerate(skeleton):
        radii = np.array(branch["radii"])
        assert np.all(np.diff(radii) <= 1e-9), f"branch {i} thickens going outward: {radii}"
        if branch["parent"] is None:
            continue
        # Where it leaves its parent: the nearest point on the parent's axis, and the parent's radius there.
        parent = skeleton[branch["parent"]]
        a, b = np.array(parent["points"][:-1]), np.array(parent["points"][1:])
        root = np.array(branch["points"][0])
        s = np.clip(np.einsum("ij,ij->i", root - a, b - a) / np.einsum("ij,ij->i", b - a, b - a), 0, 1)
        k = np.argmin(np.linalg.norm(a + (b - a) * s[:, None] - root, axis=1))
        there = parent["radii"][k] + (parent["radii"][k + 1] - parent["radii"][k]) * s[k]
        assert radii[0] <= there + 1e-9, f"branch {i} starts thicker than its parent"
        assert np.linalg.norm(a[k] + (b[k] - a[k]) * s[k] - root) <= there, f"branch {i} starts outside its parent"


@pytest.mark.parametrize("name", EVERY_LOD)
def test_leaf_clusters_attached(name):
    t = tree(name)
    bark = part(t, leaves=False).vertices
    clusters = glb_inspect.components(part(t, leaves=True))
    assert len(clusters) >= 20, "the canopy is many leaf clusters, not a few blobs"
    for cluster in clusters:
        centre = cluster.mean(axis=0)
        reach = np.linalg.norm(cluster - centre, axis=1).mean()
        gap = np.linalg.norm(bark - centre, axis=1).min() - reach   # <= 0: a branch runs into the cluster
        assert gap <= 0.3, f"a leaf cluster at {np.round(centre, 1)} floats {gap:.2f} m from the nearest branch"


@pytest.mark.parametrize("name", EVERY_LOD)
def test_no_nonuniform_scale(name):
    for node in tree(name).gltf["nodes"]:
        scale = node.get("scale", [1, 1, 1])
        assert max(scale) - min(scale) < 1e-6, node
        assert "matrix" not in node, node


@pytest.mark.parametrize("name", EVERY_LOD)
def test_sway_weight_zero_at_base(name):
    t = tree(name)
    y, alpha = t.positions[:, 1], t.rgba[:, 3]
    assert np.all(alpha[y < 2.0] < 1e-3), "nothing below 2 m may sway"
    order = np.argsort(y, kind="stable")
    assert np.all(np.diff(alpha[order]) >= -1e-6), "the sway weight must rise with height and only with height"
    assert alpha.max() > 0.9, "the crown top sways fully"


@pytest.mark.parametrize("name", TREES)
def test_tree_lod0_triangle_budget(name):
    near, far = tree(name), tree(name + "-lod1")
    assert len(near.triangles) <= 3500
    assert len(far.triangles) <= min(1200, len(near.triangles) / 2), "the far LOD must cost under half"
    for t in (near, far):   # unit height, origin at the trunk base
        assert abs(t.positions[:, 1].min()) < 1e-4 and abs(t.positions[:, 1].max() / t.height - 1) < .02
        base = t.positions[t.positions[:, 1] < 0.05]
        assert np.abs(base[:, [0, 2]]).max() < 1.2, "the trunk base is at the origin"


def vertex_counts(path):
    return {m.name: len(m.vertices) for m in glb_inspect.load(path)}


def committed(path, tmp_path):
    blob = subprocess.run(["git", "show", f"HEAD:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT, capture_output=True, check=True)
    copy = tmp_path / path.name
    copy.write_bytes(blob.stdout)
    return copy


KIT = sorted(p for p in URBAN.glob("*.glb") if not p.name.startswith("tree-"))
PALACE = [LANDMARKS / f"{n}.glb" for n in ("buckingham-palace", "victoria-memorial", "palace-furniture")]


@pytest.mark.parametrize("path", KIT + PALACE, ids=lambda p: p.stem)
def test_untouched_assets_unchanged(path, tmp_path):
    """Run after regenerating urban.py, london_streets.py or palace.py, before committing: only the trees may change. The Palace
    furniture loses its baked crowns and trunks (now tree markers) and keeps every other mesh as committed."""
    before = vertex_counts(committed(path, tmp_path))
    if path.stem == "palace-furniture":
        before = {k: v for k, v in before.items() if k.rsplit("_", 1)[-1] not in ("leafdark", "leaf", "leaflight", "bark")}
    assert vertex_counts(path) == before
