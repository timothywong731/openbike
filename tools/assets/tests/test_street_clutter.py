"""Furniture 1.4 WP-C street clutter (tools/assets/street_clutter.py): the art bible's rules, the variation contract and the brief's,
checked on the exported GLBs. test_shop_props.py runs the same checks on the shop props through `check_*` here.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_street_clutter.py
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
ATLAS = ROOT / "game/assets/textures/street/poster-atlas.png"
SCRIPTS = {"urban": "PALETTE", "street_kit": "SWATCHES", "street_clutter": "SWATCHES", "shop_props": "SWATCHES"}
BANNED = r"\b(tfl|royal mail|jcdecaux|clear channel|global|outfront|bt|openreach|virgin|sky|amazon|inpost|tesco|sainsbury'?s?|waitrose|" \
         r"asda|lidl|aldi|morrisons|ocado|pod ?point|ubitricity|source ?london|shell|bp|evening standard|metro|santander|lloyds|barclays)\b"
# the paint slots (UV2.x) and state codes (UV2.y) each asset must carry: frozen in docs/art/street-furniture-names.md
S = var.state_code
EXPECT = {
    "litter-bin-westminster": ({1, 2}, {S(0, 2), S(1, 2)}), "litter-bin-dual": ({1, 2}, {S(0, 2), S(1, 2)}),
    "litter-bin-square": ({1}, {S(0, 2), S(1, 2)}), "litter-bin-city": ({1}, {S(0, 2), S(1, 2)}), "litter-bin-lamp": ({1}, {S(0, 2), S(1, 2)}),
    "wheelie-bin-240": ({1, 2}, {S(0, 1), S(0, 2)}), "eurobin-1100": ({1, 2}, {S(0, 1), S(0, 2), S(1, 2)}),
    "recycling-bank-glass": ({1}, {S(0, 2)}), "recycling-bank-paper": ({1}, {S(0, 2)}), "grit-bin": ({1}, {S(0, 1), S(0, 2)}),
    "telecom-cabinet-pcp": ({1}, {S(0, 2), S(1, 2)}), "ev-charger-bollard": ({1}, {S(0, 2)}), "cycle-hangar": ({1}, {S(0, 2)}),
    "planter-trough": ({1}, {S(0, 1), S(0, 2)}), "bus-shelter-2bay": ({1}, {S(0, 2)}),
    "hydrant-plate-wall": (set(), set()), "phone-hub": (set(), set()), "telecom-mast": (set(), set()), "post-box-lamp": (set(), set()),
}
# beside the carriageway: whatever reaches beyond the ground footprint is above 2.4 m (the lane rule's overhang, AGENTS.md)
OVERHANGS = ("utility-pole", "utility-pole-crossarm", "cctv-pole", "cctv-pole-ptz", "bus-shelter-2bay", "bus-shelter-cantilever",
             "bus-shelter-countdown", "billboard-48sheet")


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def swatches():
    """The colour tables of the kit scripts, read from their source (they import bpy)."""
    out = {}
    for script, table in SCRIPTS.items():
        src = (ROOT / f"tools/assets/{script}.py").read_text(encoding="utf-8")
        at = src.index(f"\n{table} = {{")
        out.update(re.findall(r'"([a-z0-9-]+)": "([0-9a-f]{6})"', src[at:src.index("\n}", at)]))
    return {k: linear(v) for k, v in out.items()}


def manifest(name):
    return json.loads((ROOT / f"game/assets/manifest/{name}.json").read_text(encoding="utf-8"))


def names(family):
    return [n for a in manifest(family)["assets"] for n in ([a["name"], a["name"] + "-lod1"] if a.get("lod1") else [a["name"]])]


def glb(name):
    gltf, binary = raw.read(STREET / f"{name}.glb")
    mesh, = gltf["meshes"]
    parts = []
    for p in mesh["primitives"]:
        a = p["attributes"]
        parts.append(dict(material=gltf["materials"][p["material"]], positions=raw.accessor(gltf, binary, a["POSITION"]),
                          normals=raw.accessor(gltf, binary, a["NORMAL"]), rgba=raw.accessor(gltf, binary, a["COLOR_0"]),
                          uv2=raw.accessor(gltf, binary, a["TEXCOORD_1"]), triangles=raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)))
    return gltf, parts


def check_shape(name, budget):
    """One node, the pivot on the ground inside the footprint, flat shaded, swatch colours only, within the budget."""
    gltf, parts = glb(name)
    assert len(gltf["nodes"]) == 1, name
    p = np.concatenate([q["positions"] for q in parts])
    lo, hi = p.min(0), p.max(0)
    assert abs(lo[1]) < 1e-5, (name, lo[1])
    assert lo[0] <= 1e-3 and hi[0] >= -1e-3 and lo[2] <= 1e-3 and hi[2] >= -1e-3, (name, lo, hi)
    tris = sum(len(q["triangles"]) for q in parts)
    assert tris <= budget, (name, tris, budget)
    s = swatches()
    for q in parts:
        t, v, n = q["triangles"], q["positions"], q["normals"]
        f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        f /= np.linalg.norm(f, axis=1, keepdims=True)
        for k in range(3):
            assert (np.einsum("ij,ij->i", n[t[:, k]], f) > .999).all(), (name, "every corner carries its face's normal")
        assert np.allclose(q["rgba"][:, 3], 1)
        for c in np.unique(q["rgba"][:, :3].round(5), axis=0):
            # a swatch x contact occlusion (.82-1), x the cavity (.88) where one is used
            assert any(.71 <= (c / np.maximum(w, 1e-6)).mean() <= 1.01 and np.abs(c - w * (c / np.maximum(w, 1e-6)).mean()).max() < .006
                       for w in s.values()), (name, c)
    return tris


def check_family(family, budgets):
    for a in manifest(family)["assets"]:
        n = a["name"]
        near = check_shape(n, budgets(n)[0])
        assert (STREET / f"{n}-lod1.glb").exists() == bool(a.get("lod1")), n
        if a.get("lod1"):
            far = check_shape(n + "-lod1", budgets(n)[1])
            assert far <= .4 * near or far <= 150, (n, near, far)


def check_uv2(name):
    """(paint slots, state codes) on the faces of a GLB, from TEXCOORD_1 (furniture plan §4.3)."""
    codes = {var.decode(tuple(uv)) for _, parts in [glb(name)] for q in parts for uv in q["uv2"]}
    return {p for p, _ in codes} - {0}, {c for _, c in codes} - {0}


def check_posters(family):
    """Poster faces sample the shared atlas, by URI next to the GLB (no copy embedded), and only assets the manifest marks."""
    for a in manifest(family)["assets"]:
        for n in [a["name"]] + ([a["name"] + "-lod1"] if a.get("lod1") else []):
            gltf, _ = raw.read(STREET / f"{n}.glb")
            images = gltf.get("images", [])
            assert bool(images) == ("poster" in a), n
            for im in images:
                assert "bufferView" not in im and (STREET / im["uri"]).resolve() == ATLAS.resolve(), (n, im)


def check_no_brands(family):
    for n in names(family):
        doc = json.dumps(raw.read(STREET / f"{n}.glb")[0]).lower()
        assert not re.search(BANNED, doc), (n, re.search(BANNED, doc))


def budgets(name):
    big = name.startswith(("bus-shelter", "billboard", "utility-pole", "eurobin", "recycling", "telecom-cabinet", "parcel"))
    return (2500, 800) if big else (400, 150)


def test_shapes_budgets_and_lods():
    check_family("street-clutter", budgets)


def test_every_id_of_the_names_doc_is_built():
    doc = (ROOT / "docs/art/street-furniture-names.md").read_text(encoding="utf-8")
    section = doc[doc.index("## WP-C"):doc.index("## State slots")]
    rows = [line.split("|")[2] for line in section.splitlines() if re.match(r"\| 3\d ", line)]
    ids = {i for row in rows for i in re.findall(r"`([a-z0-9-]+)`", row)}
    built = {a["name"] for f in ("street-clutter", "shop-props") for a in manifest(f)["assets"]}
    assert ids == built, (ids - built, built - ids)


@pytest.mark.parametrize("name", EXPECT)
def test_paint_slots_and_states(name):
    paints, states = check_uv2(name)
    assert (paints, states) == EXPECT[name], (name, paints, states)


@pytest.mark.parametrize("name", OVERHANGS)
def test_overhangs_clear_the_lane(name):
    p = np.concatenate([q["positions"] for q in glb(name)[1]])
    base = p[p[:, 1] < .15]
    lo, hi = base.min(0) - .05, base.max(0) + .05
    out = (p[:, 0] < lo[0]) | (p[:, 0] > hi[0]) | (p[:, 2] < lo[2]) | (p[:, 2] > hi[2])
    assert out.any() and (p[out, 1] >= 2.4).all(), (name, p[out, 1].min() if out.any() else None)


def test_mounted_props_carry_their_height():
    mounts = {a["name"]: a.get("mount_z") for a in manifest("street-clutter")["assets"] if "mount_z" in a}
    assert mounts == {"litter-bin-lamp": .85, "hydrant-plate-wall": .9, "post-box-lamp": 1.0, "billboard-48sheet-wall": 3.0}


def test_posters_use_the_atlas():
    check_posters("street-clutter")


def test_only_screens_glow():
    for n in names("street-clutter"):
        glow = {m["name"] for m in raw.read(STREET / f"{n}.glb")[0]["materials"] if any(m.get("emissiveFactor", [0, 0, 0]))}
        assert glow <= {"Street Screen"}, (n, glow)
    assert any("Street Screen" in {m["name"] for m in raw.read(STREET / f"{n}.glb")[0]["materials"]} for n in ("ad-panel-6sheet-digital",))


def test_no_brand_names():
    check_no_brands("street-clutter")
