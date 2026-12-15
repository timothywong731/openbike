"""The D P1 street kit (tools/assets/street_kit.py): the art bible's rules and the brief's, checked on the exported GLBs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_street_kit.py
"""
import json
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
STREET = ROOT / "game/assets/models/street"
MANIFEST = ROOT / "game/assets/manifest/street-kit.json"
# name: (height m, max footprint x, max footprint y in Blender axes, LOD1?)
ASSETS = {
    "belisha-beacon": (2.78, .3, .3, False), "bus-stop-flag": (3.0, .4, .6, False), "pillar-box": (1.63, .6, .65, False),
    "sign-20-mph": (2.7, .61, .15, False), "sign-30-mph": (2.7, .61, .15, False), "sign-no-entry": (2.7, .61, .15, False),
    "sign-one-way": (2.7, .61, .15, False), "sign-cycle-route": (2.7, .61, .15, False), "sign-parking": (2.7, .61, .15, False),
    "bus-shelter": (2.52, 3.9, 1.55, True), "cycle-hire-dock": (1.73, 6.0, 1.95, True), "westminster-lamp": (5.6, .75, .45, True),
}
SMALL, MEDIUM = 400, 2500


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def swatches():
    """street_kit.SWATCHES, read from the script (it imports bpy, so it is not imported here)."""
    src = (ROOT / "tools/assets/street_kit.py").read_text(encoding="utf-8")
    block = src[src.index("SWATCHES = {"):src.index("}", src.index("SWATCHES = {"))]
    return dict(__import__("re").findall(r'"([a-z-]+)": "([0-9a-f]{6})"', block))


def glb(name):
    gltf, binary = raw.read(STREET / f"{name}.glb")
    mesh, = gltf["meshes"]
    parts = []
    for p in mesh["primitives"]:
        a = p["attributes"]
        parts.append(dict(material=gltf["materials"][p["material"]], positions=raw.accessor(gltf, binary, a["POSITION"]),
                          normals=raw.accessor(gltf, binary, a["NORMAL"]), rgba=raw.accessor(gltf, binary, a["COLOR_0"]),
                          triangles=raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)))
    return parts


def names():
    return [n for n, spec in ASSETS.items() for n in ([n, n + "-lod1"] if spec[3] else [n])]


@pytest.mark.parametrize("name", names())
def test_size_pivot_ground_and_front(name):
    height, wx, wy, _ = ASSETS[name.removesuffix("-lod1")]
    p = np.concatenate([part["positions"] for part in glb(name)])   # glTF: x, y up, z = -Blender y
    lo, hi = p.min(0), p.max(0)
    assert abs(lo[1]) < 1e-6 and abs(hi[1] - height) < .01, (lo[1], hi[1])
    assert hi[0] - lo[0] <= wx and hi[2] - lo[2] <= wy, (hi - lo)
    assert lo[0] <= 0 <= hi[0] and lo[2] <= 0 <= hi[2], "the pivot is inside the footprint"


@pytest.mark.parametrize("name", [n for n in ASSETS if n.startswith("sign-")])
def test_a_sign_faces_blender_plus_y(name):
    """The plate's coloured face is toward Blender +Y (glTF -Z), the side placement turns to the traffic; its back is post grey."""
    s = swatches()
    grey = linear(s["post-grey"])
    for part in glb(name):
        n, rgb = part["normals"], part["rgba"][:, :3]
        face = (n[:, 2] < -.99) & (part["positions"][:, 1] > 2.0)
        assert face.any() and not np.isclose(rgb[face], grey, atol=.01).all(axis=1).all(), "a coloured face toward -Z"
        painted = np.ptp(rgb, axis=1) < .002   # the post, white x occlusion: tinted in game (1.4 paint masks)
        back = (n[:, 2] > .99) & (part["positions"][:, 1] > 2.2) & ~painted
        assert back.any() and np.isclose(rgb[back], grey, atol=.01).all(), "the plate's back is the post's grey"


def test_triangle_budgets_and_lods():
    for name, (_, _, _, lod) in ASSETS.items():
        tris = sum(len(p["triangles"]) for p in glb(name))
        assert tris <= (MEDIUM if lod else SMALL), (name, tris)
        if lod:
            far = sum(len(p["triangles"]) for p in glb(name + "-lod1"))
            assert far <= min(800, .4 * tris), (name, tris, far)


@pytest.mark.parametrize("name", names())
def test_flat_shaded_rigid_and_only_swatch_colours(name):
    s = {k: linear(v) for k, v in swatches().items()}
    for part in glb(name):
        t, p, n = part["triangles"], part["positions"], part["normals"]
        f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        f /= np.linalg.norm(f, axis=1, keepdims=True)
        for k in range(3):
            assert (np.einsum("ij,ij->i", n[t[:, k]], f) > .999).all(), "every corner carries its face's normal"
        assert np.allclose(part["rgba"][:, 3], 1)
        for c in np.unique(part["rgba"][:, :3].round(5), axis=0):
            # a swatch x the kit's contact occlusion (.82-1), and x the cavity (.88) where one is used: .72-1
            assert any(.71 <= (c / v).mean() <= 1.01 and np.abs(c - v * (c / v).mean()).max() < .006 for v in s.values()), (name, c)


def test_only_the_beacon_glows():
    for name in names():
        glows = [p for p in glb(name) if any(p["material"].get("emissiveFactor", [0, 0, 0]))]
        assert bool(glows) == (name == "belisha-beacon"), name
    amber = linear(swatches()["amber"])
    lit, = [p for p in glb("belisha-beacon") if any(p["material"].get("emissiveFactor", [0, 0, 0]))]
    assert (lit["positions"][:, 1] > 2.47).all(), "the globe alone, above the collar"
    assert np.allclose(lit["rgba"][:, :3], amber, atol=.006)


def test_no_brand_colours_or_names():
    """No operator livery: no roundel blue-red pairing on the flag beyond the generic red band, no logo text anywhere (names, materials)."""
    banned = ("tfl", "royal", "mail", "santander", "lloyds", "transport for london", "barclays")
    for name in names():
        doc = json.dumps(raw.read(STREET / f"{name}.glb")[0]).lower()
        assert not any(b in doc for b in banned), name
    s = swatches()
    flag = np.unique(np.concatenate([p["rgba"][:, :3] for p in glb("bus-stop-flag")]).round(4), axis=0)
    assert not any(np.allclose(c, linear(s["sign-blue"]), atol=.01) for c in flag), "no blue bar (a roundel's) on the flag"


def test_painted_posts_and_lamp_carry_paint_slot_1():
    """1.4 retrofit (art bible section 3): the sign posts and the Westminster lamp's iron are white x occlusion on paint slot 1."""
    import _variation as var
    gltf_names = [n for n in names() if n.startswith("sign-") or n.startswith("westminster-lamp")]
    for name in gltf_names:
        gltf, binary = raw.read(STREET / f"{name}.glb")
        slots = set()
        for p in gltf["meshes"][0]["primitives"]:
            rgb = raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3]
            for c, uv in zip(rgb, raw.accessor(gltf, binary, p["attributes"]["TEXCOORD_1"])):
                paint = var.decode(tuple(uv))[0]
                assert (paint == 1) == (np.ptp(c) < .002 and c.min() > .55), (name, c, paint)
                slots.add(paint)
        assert 1 in slots, name


def test_manifest_lists_every_asset_with_its_lods_and_kit_rows():
    doc = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert doc["dir"] == "res://assets/models/street/"
    entries = {a["name"]: a for a in doc["assets"]}
    assert set(entries) == set(ASSETS)
    for name, (_, _, _, lod) in ASSETS.items():
        assert entries[name].get("lod1", False) == lod and entries[name]["kit_row"] == (17 if lod else 16), name
        assert (STREET / f"{name}.glb").exists() and (not lod or (STREET / f"{name}-lod1.glb").exists())
