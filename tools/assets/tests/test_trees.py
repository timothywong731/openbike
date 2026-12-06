"""One tree style (tools/assets/trees.py): a connected, tapering skeleton, a branch tip in every leaf cluster, sway from the root,
the triangle budget, and nothing else the kit scripts write changed. Metric checks scale the unit-height GLBs by their nominal
height (node extras).

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_trees.py
"""
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import _glb_helpers as raw
import glb_inspect

ROOT = Path(__file__).resolve().parents[3]
URBAN = ROOT / "game/assets/models/urban"
TREES = [f"tree-{species}-{i}" for species in ("london-plane", "lime") for i in range(3)]
EVERY_LOD = TREES + [t + "-lod1" for t in TREES]


def tree(name):
    """The tree's single primitive in metres: positions, RGBA per vertex, triangles, its node and skeleton (Blender z-up)."""
    gltf, binary = raw.read(URBAN / f"{name}.glb")
    node, = [n for n in gltf["nodes"] if "mesh" in n]
    primitive, = gltf["meshes"][node["mesh"]]["primitives"]
    height = node["extras"]["nominal_height_m"]
    return SimpleNamespace(
        positions=raw.accessor(gltf, binary, primitive["attributes"]["POSITION"]) * height,
        rgba=raw.accessor(gltf, binary, primitive["attributes"]["COLOR_0"]),
        triangles=raw.accessor(gltf, binary, primitive["indices"]).reshape(-1, 3),
        skeleton=[dict(b, points=np.array(b["points"]) * height, radii=np.array(b["radii"]) * height)
                  for b in json.loads(node["extras"]["skeleton"])],
        node=node, height=height, gltf=gltf)


def part(t, leaves):
    """Bark or leaves as a compact glb_inspect.Mesh: leaf faces are green (G clearly above R), bark faces brown."""
    rgb = t.rgba[t.triangles[:, 0], :3]
    used, faces = np.unique(t.triangles[(rgb[:, 1] > rgb[:, 0] * 1.12) == leaves], return_inverse=True)
    return glb_inspect.Mesh("leaves" if leaves else "bark", t.positions[used], faces.reshape(-1, 3))


@pytest.mark.parametrize("name", TREES)   # the far LOD's tubes simply overlap: no junction shows from 320 m
def test_trunk_single_connected_tapering(name):
    t = tree(name)
    assert len(glb_inspect.components(part(t, leaves=False), touching=False)) == 1, "trunk and branches must be one welded mesh"
    assert t.skeleton[0]["parent"] is None and abs(t.skeleton[0]["points"][:, 2].min()) < 1e-6, "the trunk stands on the ground"
    for i, branch in enumerate(t.skeleton):
        radii = branch["radii"]
        assert np.all(np.diff(radii) <= 1e-9), f"branch {i} thickens going outward: {radii}"
        if branch["parent"] is None:
            continue
        # Where it leaves its parent: the nearest point on the parent's axis, and the parent's radius there.
        parent = t.skeleton[branch["parent"]]
        a, b, root = parent["points"][:-1], parent["points"][1:], branch["points"][0]
        s = np.clip(np.einsum("ij,ij->i", root - a, b - a) / np.einsum("ij,ij->i", b - a, b - a), 0, 1)
        k = np.argmin(np.linalg.norm(a + (b - a) * s[:, None] - root, axis=1))
        there = parent["radii"][k] + (parent["radii"][k + 1] - parent["radii"][k]) * s[k]
        assert radii[0] <= there + 1e-9, f"branch {i} starts thicker than its parent"
        assert np.linalg.norm(a[k] + (b[k] - a[k]) * s[k] - root) <= there, f"branch {i} starts outside its parent"


@pytest.mark.parametrize("name", EVERY_LOD)
def test_leaf_clusters_attached(name):
    """Every cluster holds a branch tip (a skeleton branch's terminal end), not just some bark nearby: a clump resting on the
    trunk or a limb's side fails. The tips are real geometry: each has bark within 1.5 tip radii plus 5 cm."""
    t = tree(name)
    tips = np.array([b["points"][-1] for b in t.skeleton])
    tips = np.column_stack([tips[:, 0], tips[:, 2], -tips[:, 1]])   # Blender (x, y, z) -> glTF (x, z, -y)
    bark = part(t, leaves=False).vertices
    reach_bark = np.linalg.norm(bark[None] - tips[:, None], axis=2).min(1)
    assert np.all(reach_bark <= np.array([b["radii"][-1] for b in t.skeleton]) * 1.5 + .05), "a skeleton tip has no bark"
    clusters = glb_inspect.components(part(t, leaves=True), touching=False)
    assert len(clusters) >= 20, "the canopy is many leaf clusters, not a few blobs"
    for soup in clusters:
        cluster = soup.reshape(-1, 3)
        centre = cluster.mean(axis=0)
        reach = np.linalg.norm(cluster - centre, axis=1).mean()
        gap = np.linalg.norm(tips - centre, axis=1).min() - reach   # <= 0: a branch ends inside the cluster
        assert gap <= 0.3, f"the leaf cluster at {np.round(centre, 1)} is {gap:.2f} m from the nearest branch tip"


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


# Nothing else changed: every GLB the kit scripts had written at M7's common base, against what is here now.
BASE = "496523c"   # the M7 base, before any M7 task touched an asset
RETIRED = {"plane-tree-1", "plane-tree-2", "plane-tree-3", "lime-tree", "oak-tree", "silver-birch", "copper-beech",
           "horse-chestnut", "poplar-tree"}   # replaced by trees.py: they must be gone
ALLOWED = {"palace-furniture": ("leafdark", "leaf", "leaflight", "bark")}   # meshes that may go: the baked crowns, now markers
OTHER_TASKS = {"victoria-memorial": "M7 Task 1 rebuilds the memorial; its own guard covers it"}


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


BASE_GLBS = [p for p in _git("ls-tree", "--name-only", BASE, "game/assets/models/urban/").decode().split() if p.endswith(".glb")] \
    + [f"game/assets/models/landmarks/{n}.glb" for n in ("buckingham-palace", "victoria-memorial", "palace-furniture")]


def changed_since_base(rel, tmp_path):
    """None if the GLB at `rel` keeps the base's meshes and vertex counts (less its ALLOWED meshes), else what differs."""
    stem = Path(rel).stem
    if stem in RETIRED:
        return "a retired tree is still there" if (ROOT / rel).exists() else None
    base = tmp_path / Path(rel).name
    base.write_bytes(_git("show", f"{BASE}:{rel}"))
    counts = lambda path: {m.name: len(m.vertices) for m in glb_inspect.load(path)}
    before = {k: v for k, v in counts(base).items() if k.rsplit("_", 1)[-1] not in ALLOWED.get(stem, ())}
    now = counts(ROOT / rel)
    return None if now == before else {"base": before, "now": now}


@pytest.mark.parametrize("rel", BASE_GLBS, ids=lambda r: Path(r).stem)
def test_untouched_assets_unchanged(rel, tmp_path):
    if Path(rel).stem in OTHER_TASKS:
        pytest.skip(OTHER_TASKS[Path(rel).stem])
    assert changed_since_base(rel, tmp_path) is None
