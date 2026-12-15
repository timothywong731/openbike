"""The 1.4 street lighting (tools/assets/street_lighting.py), checked on the exported GLBs; the checks below are shared with
test_street_signals.py and test_street_signs.py.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_street_lighting.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw
import _variation as var

ROOT = Path(__file__).resolve().parents[3]
STREET = ROOT / "game/assets/models/street"
OVERHANG_Z = 2.4   # furniture plan 4.4
SMALL, MEDIUM = 400, 2500
BANNED = ("tfl", "transport for london", "royal mail", "santander", "lloyds", "barclays", "council", "borough")


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def swatches(script):
    """A script's SWATCHES dict, read from its source (the scripts import bpy, so they are not imported here)."""
    src = (ROOT / "tools/assets" / script).read_text(encoding="utf-8")
    start = src.index("SWATCHES = {")
    return dict(re.findall(r'"([a-z0-9-]+)": "([0-9a-f]{6})"', src[start:src.index("}", start)]))


def manifest(name):
    doc = json.loads((ROOT / "game/assets/manifest" / name).read_text(encoding="utf-8"))
    assert doc["dir"] == "res://assets/models/street/"
    return {a["name"]: a for a in doc["assets"]}


def glb(name):
    gltf, binary = raw.read(STREET / f"{name}.glb")
    mesh, = gltf["meshes"]
    parts = []
    for p in mesh["primitives"]:
        a = p["attributes"]
        parts.append(dict(material=gltf["materials"][p["material"]], positions=raw.accessor(gltf, binary, a["POSITION"]),
                          normals=raw.accessor(gltf, binary, a["NORMAL"]), rgba=raw.accessor(gltf, binary, a["COLOR_0"]),
                          mask=raw.accessor(gltf, binary, a["TEXCOORD_1"]) if "TEXCOORD_1" in a else None,
                          triangles=raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)))
    return parts


def with_lods(entries):
    return [n for n, e in entries.items() for n in ([n, n + "-lod1"] if e.get("lod1") else [n])]


# ---------------------------------------------------------------- shared checks ----------------------------------------------------

def check_size_and_pivot(name, entry, height):
    """Height within 1 cm; a ground item's lowest vertex at 0 and its pivot inside its footprint; a wall item in front of the wall
    face (Blender y >= 0, glTF z <= 0); a column item (mount "column") off the ground about the pivot's axis."""
    p = np.concatenate([part["positions"] for part in glb(name)])   # glTF: x, y up, z = -Blender y
    lo, hi = p.min(0), p.max(0)
    assert abs(hi[1] - height) < (.05 if name.endswith("-lod1") else .01), (name, hi[1], height)   # LOD1 keeps the outline
    if entry.get("mount") == "wall":
        assert hi[2] <= 1e-6 and lo[1] > .5, (name, lo, hi)
    elif entry.get("mount") == "column":
        assert lo[1] > .5 and lo[0] <= 0 <= hi[0] and lo[2] <= 0 <= hi[2], (name, lo, hi)
    else:
        assert abs(lo[1]) < 1e-6, (name, lo[1])
        assert lo[0] <= 0 <= hi[0] and lo[2] <= 0 <= hi[2], "the pivot is inside the footprint"


def check_overhang(name, entry):
    """Plan 4.4: every vertex further than the entry's foot radius from its posts (a wall item: from the wall face) is at least 2.4 m
    up, so the lane guard only has to keep the posts out of the corridor."""
    p = np.concatenate([part["positions"] for part in glb(name)])
    x, z, y = p[:, 0], p[:, 1], -p[:, 2]   # Blender axes
    if entry.get("mount") == "wall":
        out = y
    else:
        out = np.min([np.hypot(x - px, y - py) for px, py in entry.get("posts", [[0, 0]])], axis=0)
    beyond = out > entry["foot"] + 1e-6
    assert beyond.any() or entry.get("mount") != "wall", name
    low = z[beyond].min() if beyond.any() else np.inf
    assert low >= OVERHANG_Z - 1e-4, f"{name}: a part {out[beyond][z[beyond].argmin()]:.2f} m out is only {low:.2f} m up"


def check_budget(name, entry, budget):
    tris = sum(len(p["triangles"]) for p in glb(name))
    assert 4 <= tris <= budget[0], (name, tris, budget)
    if entry.get("lod1"):
        far = sum(len(p["triangles"]) for p in glb(name + "-lod1"))
        assert far <= min(budget[1], .4 * tris), (name, tris, far)


def check_finish(name, sw, lit=("lamp-glass",)):
    """Flat shaded, rigid (alpha 1), every colour a swatch x the contact (.82-1) and cavity (.88) occlusion; the emissive material
    (Lamp Glass) carries only the lit swatches."""
    s = {k: linear(v) for k, v in sw.items()}
    glows = [linear(sw[k]) for k in lit if k in sw]
    for part in glb(name):
        t, p, n = part["triangles"], part["positions"], part["normals"]
        f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        f /= np.linalg.norm(f, axis=1, keepdims=True)
        for k in range(3):
            assert (np.einsum("ij,ij->i", n[t[:, k]], f) > .999).all(), "every corner carries its face's normal"
        assert np.allclose(part["rgba"][:, 3], 1)
        for c in np.unique(part["rgba"][:, :3].round(5), axis=0):
            assert any(.71 <= (c / v).mean() <= 1.01 and np.abs(c - v * (c / v).mean()).max() < .006 for v in s.values()), (name, c)
        if any(part["material"].get("emissiveFactor", [0, 0, 0])):
            assert all(any(np.allclose(c, g, atol=.006) for g in glows) for c in np.unique(part["rgba"][:, :3].round(5), axis=0)), name


def check_masks(name, sw, states):
    """Art bible section 3: Mask (TEXCOORD_1) on every primitive; a face is painted (slot 1-3) exactly when its colour is white x
    occlusion; state codes only on the swatches given (states: swatch -> (state slot, mask)), and those always carry theirs."""
    st = {k: var.state_code(*v) for k, v in states.items()}
    for part in glb(name):
        assert part["mask"] is not None, name
        rgb, codes = part["rgba"][:, :3], [var.decode(tuple(uv)) for uv in part["mask"]]
        for c, (paint, code) in zip(rgb, codes):
            white = np.ptp(c) < .002 and c.min() > .55
            assert (paint > 0) == white, (name, c, paint)
            swatch = [k for k in st if np.abs(c - linear(sw[k]) * (c / linear(sw[k])).mean()).max() < .006
                      and .71 <= (c / linear(sw[k])).mean() <= 1.01]
            if swatch:
                assert code == st[swatch[0]], (name, swatch, code)
            else:
                assert code == 0, (name, c, code)


def check_no_brands(name):
    doc = json.dumps(raw.read(STREET / f"{name}.glb")[0]).lower()
    assert not any(b in doc for b in BANNED), name


def check_manifest(entries, rows):
    for name, e in entries.items():
        assert e["kit_row"] in rows and isinstance(e["foot"], (int, float)), name
        assert (STREET / f"{name}.glb").exists() and (not e.get("lod1") or (STREET / f"{name}-lod1.glb").exists()), name


# ---------------------------------------------------------------- street lighting --------------------------------------------------

LIGHTING = manifest("street-lighting.json")
SW = swatches("street_lighting.py")
STATES = {"socket": (0, 0b010), "socket-face": (0, 0b010), "socket-led": (0, 0b010), "banner": (2, 0b010), "banner-2": (2, 0b010)} | \
    {f"sticker-{c}": (1, 0b010) for c in "abcd"}
# name: (height m, (LOD0, LOD1) budget): the plan's 3.1 table
SPEC = {
    "lamp-column-5": (5.16, (600, 250)), "lamp-column-5-posttop": (5.07, (600, 250)), "lamp-column-5-sleeve": (5.16, (600, 250)),
    "lamp-column-8": (8.16, (900, 350)), "lamp-column-8-cobra": (8.16, (900, 350)), "lamp-column-8-banner": (8.16, (900, 350)),
    "lamp-column-10": (10.16, (900, 350)), "lamp-column-10-twin": (10.16, (900, 350)), "lamp-column-12": (12.16, (900, 350)),
    "heritage-bishops-crook": (4.88, (1500, 600)), "heritage-bishops-crook-double": (4.92, (1500, 600)),
    "heritage-windsor": (5.32, (1400, 550)), "heritage-windsor-wall": (5.23, (1400, 550)),
    "embankment-dolphin-lamp": (4.7, (2500, 800)), "wall-lantern": (5.42, (400, 150)), "wall-bracket-led": (5.62, (400, 150)),
}


def test_manifest_is_the_frozen_row_23():
    assert set(LIGHTING) == set(SPEC)
    check_manifest(LIGHTING, {23})


@pytest.mark.parametrize("name", with_lods(LIGHTING))
def test_size_pivot_overhang(name):
    base = name.removesuffix("-lod1")
    check_size_and_pivot(name, LIGHTING[base], SPEC[base][0])
    check_overhang(name, LIGHTING[base])


@pytest.mark.parametrize("name", list(LIGHTING))
def test_budgets(name):
    check_budget(name, LIGHTING[name], SPEC[name][1])


@pytest.mark.parametrize("name", with_lods(LIGHTING))
def test_finish_masks_and_names(name):
    check_finish(name, SW)
    check_masks(name, SW, STATES)
    check_no_brands(name)


def test_the_banner_and_the_dolphin():
    """The banner is optional (lamp state slot 2); the Embankment standard is a landmark: never tinted, so no painted face."""
    codes = {var.decode(tuple(uv))[1] for part in glb("lamp-column-8-banner") for uv in part["mask"]}
    assert var.state_code(2, 0b010) in codes
    for name in ("embankment-dolphin-lamp", "embankment-dolphin-lamp-lod1"):
        assert all(var.decode(tuple(uv))[0] == 0 for part in glb(name) for uv in part["mask"]), name


def test_every_column_has_its_states():
    """Variation: each column carries the sticker band and (but for a sleeved or twin column) the EV socket box."""
    for name in LIGHTING:
        if not name.startswith("lamp-column"):
            continue
        codes = {var.decode(tuple(uv))[1] for part in glb(name) for uv in part["mask"]}
        assert var.state_code(1, 0b010) in codes, name
        if not name.endswith(("-sleeve", "-twin")):
            assert var.state_code(0, 0b010) in codes, name
