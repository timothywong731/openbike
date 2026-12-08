"""The park and high-street kit (tools/assets/park_kit.py, delivery plan D P2): the art bible's rules, checked on the exported GLBs.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_park_kit.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
URBAN = ROOT / "game/assets/models/urban"
# name: (height m, footprint across the front x deep, small prop?) as built (park_kit.py's docstrings)
KIT = {
    "park-kiosk": (3.45, (3.38, 3.58), False), "park-pavilion": (6.42, (10.5, 8.5), False), "park-hut": (2.89, (3.95, 3.0), False),
    "cabmen-shelter": (3.72, (5.5, 2.64), False), "k2-kiosk": (2.74, (1.22, 1.22), False), "bandstand": (7.3, (11.5, 11.94), False),
    "park-fountain": (2.75, (4.16, 4.16), False), "shopfront-planter": (1.15, (.80, .80), True),
    "hanging-baskets": (.74, (1.80, .72), True), "drinking-fountain": (1.15, (.62, .62), True), "pay-and-display": (1.52, (.48, .35), True),
}
SWATCHES = {   # park_kit.SWATCHES
    "pk-green": "2b5236", "pk-green-dark": "1f3a28", "pk-green-light": "3c6b47", "pk-cream": "eadcc1", "pk-timber": "9e7856",
    "pk-timber-dark": "75553d", "pk-slate": "897f80", "pk-lead": "b0aeb7", "pk-iron": "1c1b20", "pk-gilt": "d9a52a", "pk-stone": "ebddc4",
    "pk-york": "e7c9ae", "pk-granite": "a99e8e", "pk-red": "b82424", "pk-red-edge": "d43e32", "pk-red-shadow": "7f2426",
    "pk-glass": "4d6876", "pk-glass-dark": "3b515c", "pk-water": "5f8ea0", "pk-leaf": "a5b721", "pk-leaf-under": "304f11",
    "pk-flower-red": "d8483a", "pk-flower-pink": "e47aa0", "pk-flower-white": "f2e8d8", "pk-flower-purple": "8a5fb0",
    "pk-flower-yellow": "eac536", "pk-basket-leaf": "4f8030", "pk-basket-under": "2f4f1a", "pk-planter": "2f3236", "pk-blue": "2463a5", "pk-screen": "9aa7a6", "pk-galv": "94968c",
    "pk-ink": "22272d", "pk-brass": "a28b52",
}
GLBS = [n + s for n in KIT for s in ("", "-lod1")]


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


LINEAR = {k: linear(v) for k, v in SWATCHES.items()}


def parts(name):
    gltf, binary = raw.read(URBAN / f"{name}.glb")
    mesh, = gltf["meshes"]
    out = []
    for p in mesh["primitives"]:
        a = p["attributes"]
        out.append(dict(material=gltf["materials"][p["material"]]["name"], positions=raw.accessor(gltf, binary, a["POSITION"]),
                        normals=raw.accessor(gltf, binary, a["NORMAL"]), rgba=raw.accessor(gltf, binary, a["COLOR_0"]),
                        triangles=raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)))
    return out


def tris(name):
    return sum(len(p["triangles"]) for p in parts(name))


def is_swatch(rgb):
    """Is a linear vertex colour one swatch x occlusion (contact 0.82-1 x cavity 0.88-1: 0.72-1.0)?"""
    for s in LINEAR.values():
        k = float(np.dot(rgb, s) / np.dot(s, s))
        if .70 <= k <= 1.01 and np.abs(rgb - s * k).max() < .006:
            return True
    return False


@pytest.mark.parametrize("name", GLBS)
def test_one_mesh_one_material_on_the_ground_round_its_pivot(name):
    ps = parts(name)
    assert [p["material"] for p in ps] == ["London Finish"], "one material: one draw call per batch"
    pos = np.concatenate([p["positions"] for p in ps])
    lo, hi = pos.min(0), pos.max(0)
    height, (across, deep), _ = KIT[name.removesuffix("-lod1")]
    assert abs(lo[1]) < 1e-6, "the lowest vertex at 0"
    assert abs(hi[1] - height) < .02 or name.endswith("-lod1") and hi[1] <= height + .02, (hi[1], height)
    grown = 1.1 if name.endswith("-lod1") else 1   # a LOD1 with fewer sides keeps the apothem, so its corners reach a little further
    assert hi[0] - lo[0] <= across * grown + .05 and hi[2] - lo[2] <= deep * grown + .05, (hi - lo)
    assert lo[0] < 0 < hi[0] and lo[2] < 0 < hi[2], "the pivot inside the footprint"
    if not name.startswith("hanging-baskets"):
        foot = pos[pos[:, 1] < .01]
        if name.startswith("bandstand"):
            foot = foot[foot[:, 2] > -5.6]   # the octagon (OSM's footprint), not its steps out in front
        assert np.abs((foot[:, [0, 2]].min(0) + foot[:, [0, 2]].max(0)) / 2).max() < .03, "the pivot is the footprint's centre"


@pytest.mark.parametrize("name", KIT)
def test_triangle_budgets(name):
    near, far = tris(name), tris(name + "-lod1")
    cap0, cap1 = (400, 150) if KIT[name][2] else (2500, 800)
    assert near <= cap0 and far <= min(cap1, .4 * near), (near, far)


@pytest.mark.parametrize("name", GLBS)
def test_flat_shaded_and_rigid(name):
    for p in parts(name):
        t, pos, n = p["triangles"], p["positions"], p["normals"]
        face = np.cross(pos[t[:, 1]] - pos[t[:, 0]], pos[t[:, 2]] - pos[t[:, 0]])
        face /= np.linalg.norm(face, axis=1, keepdims=True)
        for k in range(3):
            assert (np.einsum("ij,ij->i", n[t[:, k]], face) > .999).all(), "every corner carries its face's normal"
        assert np.allclose(p["rgba"][:, 3], 1), "rigid: alpha 1"


@pytest.mark.parametrize("name", GLBS)
def test_colours_are_the_swatches_with_occlusion(name):
    for p in parts(name):
        bad = [c for c in np.unique(p["rgba"][:, :3].round(5), axis=0) if not is_swatch(c)]
        assert not bad, f"colours that are no swatch: {bad[:3]}"


def test_the_front_is_plus_y_in_blender_minus_z_in_gltf():
    """The kiosk's awning, the planter's ... reach out toward glTF -Z: the side placement turns to the path or street."""
    kiosk = np.concatenate([p["positions"] for p in parts("park-kiosk")])
    assert -kiosk[:, 2].min() > kiosk[:, 2].max() + .3, "the awning stands out over the front"
    steps = np.concatenate([p["positions"] for p in parts("bandstand")])
    assert -steps[:, 2].min() > steps[:, 2].max() + .3, "the bandstand's steps lead up from the front"


def test_k2_has_no_crown_or_mark():
    """The K2 is drawn without the crown and the lettering (brand and royal marks rule): no gilt and nothing above its fascia but the
    roof's own reds."""
    for p in parts("k2-kiosk"):
        cols = np.unique(p["rgba"][:, :3].round(5), axis=0)
        assert not any(np.abs(c / LINEAR["pk-gilt"] - (c / LINEAR["pk-gilt"]).mean()).max() < .02 for c in cols)


def test_manifest_lists_every_asset_with_its_far_lod_and_k6_rides():
    doc = json.loads((ROOT / "game/assets/manifest/park-kit.json").read_text(encoding="utf-8"))
    assert doc["dir"] == "res://assets/models/urban/"
    entries = {a["name"]: a for a in doc["assets"]}
    assert set(entries) == set(KIT)
    assert all(a.get("lod1") is True and not a.get("kit_only") and a.get("kit_row") in (18, 19, 20) for a in entries.values())
    urban = json.loads((ROOT / "game/assets/manifest/urban-kit.json").read_text(encoding="utf-8"))
    k6, = [a for a in urban["assets"] if a["name"] == "k6-kiosk"]
    assert not k6.get("kit_only"), "OSM's K6 kiosks stand in the rides (ParkKit.Model)"


def which(rgb):
    """The swatch a linear vertex colour is (occlusion divided out)."""
    for name, s in LINEAR.items():
        k = float(np.dot(rgb, s) / np.dot(s, s))
        if .70 <= k <= 1.01 and np.abs(rgb - s * k).max() < .006:
            return name


BASKETS = ["hanging-baskets", "hanging-baskets-lod1"]
BLOOM = {"pk-flower-pink", "pk-flower-purple", "pk-flower-white"}   # trailing petunias in two colours and white bacopa


def basket_faces(name):
    """Per triangle: its corners' positions and its swatch."""
    p, = parts(name)
    names = [which(c) for c in p["rgba"][:, :3]]
    return p["positions"][p["triangles"]], [names[t[0]] for t in p["triangles"]]


@pytest.mark.parametrize("name", BASKETS)
def test_the_planting_drapes_a_little_below_each_bowl_which_hangs_where_it_did(name):
    """The draped underside hangs 0.06-0.13 m below the bowl's iron underside (0.16's 0.17-0.35 m pointed stems read as tentacles from
    the saddle); HangingBaskets.MountM drops by what it adds, so the bowl stays 2.75 m above the column's foot (where it hung before
    M12) and the planting stays above the lane corridor."""
    corners, swatches = basket_faces(name)
    iron = corners[[s == "pk-iron" for s in swatches]]
    bowl = iron[:, :, 1].min()
    assert .06 <= bowl - corners[:, :, 1].min() <= .13, bowl
    mount = float(re.search(r"MountM = ([\d.]+)", (ROOT / "src/OpenBike.Core/World/ParkKit.cs").read_text(encoding="utf-8"))[1])
    assert abs(mount + bowl - 2.75) < .01, (mount, bowl)


def inside(p, tris):
    """Is point p inside the closed triangles (n, 3, 3)? Parity of a ray's crossings (Moller-Trumbore), along a skew direction."""
    d = np.array([.137, .271, .953])
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    h = np.cross(d, e2)
    a = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(a) > 1e-12
    f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = p - tris[:, 0]
    u = f * np.einsum("ij,ij->i", s, h)
    q = np.cross(s, e1)
    v = f * (q @ d)
    t = f * np.einsum("ij,ij->i", e2, q)
    return int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)).sum()) % 2 == 1


def flower_groups(corners, faces):
    """The flower faces grouped by shared corners: [(face indices)]."""
    keys = [{tuple(v) for v in corners[i].round(4)} for i in faces]
    seen, groups = set(), []
    for i in range(len(faces)):
        if i in seen:
            continue
        todo, group = [i], []
        seen.add(i)
        while todo:
            j = todo.pop(); group.append(faces[j])
            for k in range(len(faces)):
                if k not in seen and keys[j] & keys[k]:
                    seen.add(k); todo.append(k)
        groups.append(group)
    return groups


def test_near_baskets_are_dotted_with_small_flowers():
    """Wave G (0.17 review: "dark faceted planter balls" at Trafalgar Square): the near basket's flowers are no longer whole facets of
    the leaf but small closed tufts standing out of it, as the concept's dotted baskets: each a group of four triangles at most 0.18 m
    across, set in the leaf and standing out of it, at least 12 a basket, in the three bedding colours, the two baskets unlike."""
    corners, swatches = basket_faces("hanging-baskets")
    flower = [i for i, s in enumerate(swatches) if s and s.startswith("pk-flower")]
    assert {swatches[i] for i in flower} == BLOOM
    groups = flower_groups(corners, flower)
    assert all(len(g) == 4 for g in groups), [len(g) for g in groups]
    leaf = corners[[s in ("pk-basket-leaf", "pk-basket-under") for s in swatches]]   # the two closed mounds
    sides = {-1: [], 1: []}
    for g in groups:
        pts = np.unique(corners[g].reshape(-1, 3).round(5), axis=0)
        assert np.ptp(pts, 0).max() <= .18, np.ptp(pts, 0)
        side = 1 if pts[:, 0].mean() > 0 else -1
        centre = np.array([side * .55, .38, 0])   # the mound's: 0.55 m out along the bar, 0.32 m over the bowl's foot + DRAPE
        tip = np.linalg.norm(pts - centre, axis=1).argmax()
        foot = np.delete(pts, tip, 0).mean(0)
        assert inside(foot, leaf) and not inside(pts[tip], leaf), "set in the leaf, its tip standing out of it"
        sides[side].append(tuple(pts.mean(0).round(2) * [-side, 1, 1]))
    assert len(sides[-1]) >= 12 and len(sides[1]) >= 12, {k: len(v) for k, v in sides.items()}
    assert set(sides[-1]) != set(sides[1]), "the two baskets bloom differently"


def test_far_basket_flowers_in_hashed_clusters_of_three_bedding_colours():
    """LOD1's flowers are pink, purple and white only, in clusters of different sizes (white single facets: bacopa, not grey blocks),
    and the two baskets are not one another's mirror."""
    corners, swatches = basket_faces("hanging-baskets-lod1")
    flower = [i for i, s in enumerate(swatches) if s and s.startswith("pk-flower")]
    assert {swatches[i] for i in flower} == BLOOM
    keys = [{tuple(v) for v in corners[i].round(4)} for i in flower]
    seen, sizes = set(), []
    for i in range(len(flower)):   # clusters: flower faces sharing a corner
        if i in seen:
            continue
        todo, size = [i], 0
        seen.add(i)
        while todo:
            j = todo.pop(); size += 1
            for k in range(len(flower)):
                if k not in seen and keys[j] & keys[k]:
                    seen.add(k); todo.append(k)
        sizes.append(size)
    assert len(set(sizes)) >= 2, sizes
    white = [keys[n] for n, i in enumerate(flower) if swatches[i] == "pk-flower-white"]
    assert not any(len(a & b) >= 2 for n, a in enumerate(white) for b in white[n + 1:]), "bacopa in single facets, no white block"
    centres = [corners[i].mean(0).round(3) for i in flower]
    left = {(-c[0], c[1], c[2]) for c in centres if c[0] < 0}
    right = {tuple(c) for c in centres if c[0] > 0}
    assert left and right and left != right, "the two baskets bloom differently"
