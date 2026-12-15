"""One tree style (tools/assets/trees.py), eight species: a connected, tapering skeleton, a branch tip in every leaf cluster, sway from
the root, the leaf mask (UV), each species' silhouette and the triangle budget; test_untouched_assets.py retires the old trees and keeps
every other GLB as it was, and the plane and lime are checked against release 0.11.0 here. Metric checks scale the unit-height GLBs by
their nominal height (node extras).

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
SPECIES = ("london-plane", "lime", "horse-chestnut", "oak", "lombardy-poplar", "cherry", "copper-beech", "silver-birch")
TREES = [f"tree-{species}-{i}" for species in SPECIES for i in range(3)]
# Each tree's far LOD, as the game loads it (trees.json): its own -lod1, or the one its species shares (trees.py far_variant).
FAR = {a["name"]: a.get("far") or a["name"] + "-lod1"
       for a in json.loads((ROOT / "game/assets/manifest/trees.json").read_text(encoding="utf-8"))["assets"]}
EVERY_LOD = TREES + sorted(set(FAR.values()))


def tree(name):
    """The tree's single primitive in metres: positions, RGBA per vertex, triangles, its node and skeleton (Blender z-up)."""
    gltf, binary = raw.read(URBAN / f"{name}.glb")
    node, = [n for n in gltf["nodes"] if "mesh" in n]
    primitive, = gltf["meshes"][node["mesh"]]["primitives"]
    height = node["extras"]["nominal_height_m"]
    return SimpleNamespace(
        positions=raw.accessor(gltf, binary, primitive["attributes"]["POSITION"]) * height,
        rgba=raw.accessor(gltf, binary, primitive["attributes"]["COLOR_0"]),
        uv=raw.accessor(gltf, binary, primitive["attributes"]["TEXCOORD_0"]),
        triangles=raw.accessor(gltf, binary, primitive["indices"]).reshape(-1, 3),
        skeleton=[dict(b, points=np.array(b["points"]) * height, radii=np.array(b["radii"]) * height)
                  for b in json.loads(node["extras"]["skeleton"])],
        node=node, height=height, gltf=gltf)


def part(t, leaves):
    """Bark or leaves as a compact glb_inspect.Mesh, by the leaf mask (UV u = 1 on leaf faces)."""
    used, faces = np.unique(t.triangles[(t.uv[t.triangles[:, 0], 0] > .5) == leaves], return_inverse=True)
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


def test_far_lods_one_per_look():
    """The manifest lists every tree; a species' variants share variant 0's far LOD, but for the blossoming cherry, which keeps its
    own; and the far LODs on disk are exactly those (no orphan GLB)."""
    assert sorted(FAR) == sorted(TREES)
    for name, far in FAR.items():
        species = name.rsplit("-", 1)[0]
        assert far == (f"{name}-lod1" if name == "tree-cherry-2" else f"{species}-0-lod1"), name
    assert sorted(p.stem for p in URBAN.glob("tree-*-lod1.glb")) == sorted(set(FAR.values()))


@pytest.mark.parametrize("name", TREES)
def test_tree_lod0_triangle_budget(name):
    near, far = tree(name), tree(FAR[name])
    assert len(near.triangles) <= 3500
    assert len(far.triangles) <= min(1200, len(near.triangles) / 2), "the far LOD must cost under half"
    for t in (near, far):   # unit height, origin at the trunk base
        assert abs(t.positions[:, 1].min()) < 1e-4 and abs(t.positions[:, 1].max() / t.height - 1) < .02
        base = t.positions[t.positions[:, 1] < 0.05]
        assert np.abs(base[:, [0, 2]]).max() < 1.2, "the trunk base is at the origin"


@pytest.mark.parametrize("name", EVERY_LOD)
def test_leaf_mask(name):
    """u = 1 on whole leaf clusters (each with one phase v), 0 on bark; bark is brown (R above G), whatever the leaves' colour (a
    copper beech, a blossoming cherry). glTF flips Blender's v, so bark reads v = 1 and a phase p reads 1 - p."""
    t = tree(name)
    u, v = t.uv[:, 0], t.uv[:, 1]
    assert set(np.unique(u)) <= {0.0, 1.0}, "the mask is 0 or 1"
    tri_u = u[t.triangles]
    assert np.all(tri_u.min(1) == tri_u.max(1)), "no face mixes leaf and bark corners"
    bark = t.triangles[tri_u[:, 0] == 0]
    rgb = t.rgba[bark[:, 0], :3]
    assert np.all(rgb[:, 0] >= rgb[:, 1] * .95), "bark faces are brown or grey, never leaf-coloured"
    assert np.all(v[u == 0] == 1) and np.all((v[u == 1] > 0) & (v[u == 1] <= 1))
    for soup in glb_inspect.components(part(t, leaves=True), touching=False):
        corners = soup.reshape(-1, 3)
        at = np.isin(t.positions.round(4).view([("", float)] * 3), corners.round(4).view([("", float)] * 3)).ravel() & (u == 1)
        assert np.ptp(v[at]) < 1e-3, "one leaf cluster, one phase"


# Crown width over height (leaves, metres): the columnar poplar is narrow, the domes and spreads are wide.
SILHOUETTE = {"london-plane": (.55, 1.0), "lime": (.4, .8), "horse-chestnut": (.6, 1.1), "oak": (.7, 1.25),
              "lombardy-poplar": (.12, .35), "cherry": (.75, 1.4), "copper-beech": (.6, 1.15), "silver-birch": (.3, .6)}


@pytest.mark.parametrize("name", TREES)
def test_species_silhouette(name):
    t = tree(name)
    leaves = part(t, leaves=True).vertices
    width = np.ptp(leaves[:, [0, 2]], axis=0).mean()
    lo, hi = SILHOUETTE[name.rsplit("-", 1)[0][len("tree-"):]]
    assert lo <= width / t.height <= hi, f"crown {width:.1f} m wide on a {t.height:.1f} m tree"


@pytest.mark.parametrize("name", [n for n in EVERY_LOD if "plane" in n or "lime" in n])
def test_plane_and_lime_as_released(name, tmp_path):
    """Adding species and the leaf mask left the 0.11.0 plane and lime as they were: the far LOD exactly (vertices, colours,
    triangles), the near LOD's leaves exactly, and its bark but for the union's slivers (welded within 0.1 mm, dissolved within 1 mm)."""
    path = tmp_path / "base.glb"
    # 0.11.0 is e2c535c since the 0.16 history rewrite (e0c54f4 before it; the same game/assets/models/urban tree, ca8a6cb)
    path.write_bytes(subprocess.run(["git", "show", f"e2c535c:game/assets/models/urban/{name}.glb"], cwd=ROOT, capture_output=True,
                                    check=True).stdout)
    now, (gltf, binary) = tree(name), raw.read(path)
    primitive, = gltf["meshes"][0]["primitives"]
    positions, colours = (raw.accessor(gltf, binary, primitive["attributes"][k]) for k in ("POSITION", "COLOR_0"))
    positions, triangles = positions * now.height, raw.accessor(gltf, binary, primitive["indices"]).reshape(-1, 3)
    if name.endswith("-lod1"):
        assert np.abs(positions - now.positions).max() < 1e-4 and np.abs(colours - now.rgba).max() < 1e-6
        assert np.array_equal(triangles, now.triangles)
        return
    leaf = now.uv[:, 0] == 1
    tail = len(positions) - leaf.sum()   # the leaves follow the bark in both
    assert np.abs(positions[tail:] - now.positions[leaf]).max() < 1e-4 and np.abs(colours[tail:] - now.rgba[leaf]).max() < 1e-6
    bark = now.positions[~leaf]
    assert np.abs(positions[:tail].min(0) - bark.min(0)).max() < 1e-3 and np.abs(positions[:tail].max(0) - bark.max(0)).max() < 1e-3
    assert 0 <= tail - len(bark) <= .05 * tail, "only slivers went"
