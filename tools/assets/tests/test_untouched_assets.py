"""M7's one "untouched assets" guard: every GLB under game/assets/models at M7's common base, against what is here now. A GLB
keeps every mesh, vertex count and vertex (1e-4 m) unless the table below allows the change; the table is the only place an M7
task may widen it. Compared with the base commit, not HEAD, so committing cannot hide a change."""
import subprocess
from pathlib import Path

import numpy as np
import pytest

import glb_inspect as gi
from test_memorial import CENTRE_X, CENTRE_Z, UE, UN, core

ROOT = Path(__file__).resolve().parents[3]
BASE = "496523c"   # M7's branch point, before any M7 task touched an asset
MODELS = "game/assets/models/"

# The allowed-change table, keyed by path under game/assets/models without ".glb".
REBUILT = {   # rebuilt whole: their own tests check them
    "landmarks/victoria-memorial": "Task 1, test_memorial.py",
    "landmarks/nelson-column": "Task 2, test_nelson.py",
    "landmarks/apsley-gate": "M10 Hyde Park Corner: QA fit, park_landmarks.verify",
    "landmarks/apsley-house": "M10 Hyde Park Corner: OSM/LiDAR fit, test_hpc.py",
    "landmarks/memorial-gates": "M10 Hyde Park Corner: piers on OSM, test_hpc.py",
    "landmarks/wellington-arch": "M10 Hyde Park Corner, test_hpc.py",
}
RETIRED = {f"urban/{n}" for n in ("plane-tree-1", "plane-tree-2", "plane-tree-3", "lime-tree", "oak-tree", "silver-birch",
                                  "copper-beech", "horse-chestnut", "poplar-tree")} \
    | {f"polypizza/tree_{c}" for c in "abc"}   # Task 3: trees.py replaces them, so they must be gone
DROPPED = {"landmarks/palace-furniture": ("leafdark", "leaf", "leaflight", "bark")}   # Task 3: baked crowns, now Tree_ markers
MOVED = {"landmarks/palace-furniture": ("paving", "pavinglight")}   # Task 1: MemorialGround, within MemorialGroundRadius only
# Parts taken out of meshes: what is left keeps its vertices, in order, and every vertex that went stood within the radius of a site
# (the GLB's Godot x, z). The asset pipeline's crowned lamp (mall_lamp.py) replaced palace.py's lamps on The Mall (u +-11.6 m, every
# 35 m from v 160 m) and on the forecourt (v 48 m); palace.py lamp's farthest part was 1.1 m from its post.
_PALACE_LAMPS = [(u, v) for v in range(160, 441, 35) for u in (-11.6, 11.6)] + [(u, 48) for u in (-61, -31, 31, 61)]
REMOVED = {"landmarks/palace-furniture": (("iron", "white", "gold"),
                                          [(u * UE - v * UN, -(u * UN + v * UE)) for u, v in _PALACE_LAMPS], 1.2)}


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


BASE_GLBS = [p for p in _git("ls-tree", "-r", "--name-only", BASE, MODELS).decode().split()
             if p.endswith(".glb") and p[len(MODELS):-4] not in REBUILT]


def removed_rows(after, before):
    """Which of before's vertices are gone, if after is before with some taken out (its rows in order, within 1e-4 m); else None."""
    gone, j = np.ones(len(before), bool), 0
    for row in after:
        while j < len(before) and np.abs(before[j] - row).max() > 1e-4:
            j += 1
        if j == len(before):
            return None
        gone[j], j = False, j + 1
    return gone


def meshes(path):
    found = gi.load(path)
    by_name = {m.name: m for m in found}
    assert len(by_name) == len(found), f"{path}: mesh names repeat, so they cannot be matched"
    return by_name


@pytest.mark.parametrize("rel", BASE_GLBS, ids=lambda rel: rel[len(MODELS):-4])
def test_untouched_assets_unchanged(rel, tmp_path):
    key, now = rel[len(MODELS):-4], ROOT / rel
    if key in RETIRED:
        assert not now.exists(), f"{key} is retired but still there"
        return
    base = tmp_path / "base.glb"
    base.write_bytes(_git("show", f"{BASE}:{rel}"))
    before, after = meshes(base), meshes(now)
    dropped = {n for n in before if n.rsplit("_", 1)[-1] in DROPPED.get(key, ())}
    parts, sites, radius = REMOVED.get(key, ((), [], 0))
    emptied = {n for n in before if n.rsplit("_", 1)[-1] in parts and n not in after}
    assert sorted(after) == sorted(set(before) - dropped - emptied)
    for name in emptied | {n for n in after if n.rsplit("_", 1)[-1] in parts and len(after[n].vertices) != len(before[n].vertices)}:
        b = before[name].vertices
        gone = removed_rows(after[name].vertices if name in after else b[:0], b)
        assert gone is not None, f"{name}: changed, not only parts taken out"
        near = np.min([np.hypot(b[gone, 0] - x, b[gone, 2] - z) for x, z in sites], axis=0)
        assert near.max() <= radius, f"{name}: a vertex {near.max():.1f} m from every removed site went"
    for name, a in after.items():
        if name.rsplit("_", 1)[-1] in parts and len(a.vertices) != len(before[name].vertices):
            continue
        assert len(a.vertices) == len(before[name].vertices), name
        moved = a.vertices[np.abs(a.vertices - before[name].vertices).max(1) > 1e-4]
        if len(moved):
            assert name.rsplit("_", 1)[-1] in MOVED.get(key, ()), f"{name}: {len(moved)} vertices moved"
            far = np.hypot(moved[:, 0] - CENTRE_X, moved[:, 2] - CENTRE_Z).max()
            assert far <= core("MemorialGroundRadius") + 1e-3, f"{name}: a vertex moved {far:.1f} m from the memorial"
