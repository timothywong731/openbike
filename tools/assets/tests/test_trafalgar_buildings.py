"""The buildings round Trafalgar Square (trafalgar_buildings.py) stand on their OSM footprints at the EA LiDAR's heights.

Heights: the EA LiDAR DSM over each building (m OD): the National Gallery's dome 40.2, its east cupola 36.0 and its front's
balustrade 28.5-30; St Martin's spire 68 (the DSM's top: the LiDAR misses the thin tip), ridge 31-32, eaves 28-29; Canada House's
square front 28-30, the attic over its centre 33, the block behind 43-46; South Africa House's front 29-30, its attic storeys 36;
Grand Buildings' mansard 42-44.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "assets"))
import glb_inspect  # noqa: E402
import _glb_helpers as raw  # noqa: E402

MODELS = ROOT / "game/assets/models/landmarks"
DATA = ROOT / "game/world_data/london_p1"
# name: (OSM building, chunk, frame origin and angle the script lays it out in)
BUILDINGS = {
    "national-gallery": ("osm-1387097848", "1059_361", (530018.74, 180419.57, 16.7)),
    "st-martin-in-the-fields": ("osm-30734422", "1060_361", (530093.98, 180540.79, 1.9)),
    "canada-house": ("osm-20346396", "1059_360", (529919.7, 180433.01, 106.7)),
    "south-africa-house": ("osm-30734455", "1060_360", (530094.86, 180466.32, 91.5)),
    "grand-buildings": ("osm-179717015", "1060_360", (530142.23, 180389.0, -15.1)),
}


def site(model):
    doc = json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))
    site = next(a["site"] for a in doc["assets"] if a["name"] == model)   # HeritageDressing's site
    return float(site["e"]), float(site["n"])


def mesh(model):
    """The model's vertices in BNG metres (east, north, metres OD) as HeritageDressing places it, and its triangles."""
    e0, n0 = site(model)
    m = glb_inspect.combine(glb_inspect.load(MODELS / f"{model}.glb"))
    v = m.vertices
    return np.column_stack([v[:, 0] + e0, -v[:, 2] + n0, v[:, 1]]), np.asarray(m.faces)


def footprint(model):
    osm, chunk, _ = BUILDINGS[model]
    world = json.loads((DATA / f"chunks/{chunk}/world.json").read_text(encoding="utf-8"))
    return np.array(next(b for b in world["buildings"] if b["id"] == osm)["footprint"])[:, :2]


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def tone_faces(model):
    """Each triangle's centroid in BNG metres (as mesh()) and its tone's linear colour (the kit's Finish attribute, one per face)."""
    e0, n0 = site(model)
    gltf, binary = raw.read(MODELS / f"{model}.glb")
    cents, cols = [], []
    for m, mesh_doc in zip(glb_inspect.load(MODELS / f"{model}.glb"), gltf["meshes"]):
        prim, = mesh_doc["primitives"]
        rgb = raw.accessor(gltf, binary, prim["attributes"]["COLOR_0"])[:, :3]
        v = np.column_stack([m.vertices[:, 0] + e0, -m.vertices[:, 2] + n0, m.vertices[:, 1]])
        cents.append(v[m.faces].mean(1))
        cols.append(rgb[m.faces[:, 0]])
    return np.vstack(cents), np.vstack(cols)


def is_tone(cols, hexcode):
    return np.abs(cols - linear(hexcode)).max(1) < .01


def sah_front():
    """South Africa House's frame (x along its square front, as the script lays it out) and its front's OSM edge: a point of it and
    its unit normal out toward the square."""
    e, n, a = BUILDINGS["south-africa-house"][2]
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))

    def frame(p):
        return np.column_stack([(p[:, 0] - e) * c + (p[:, 1] - n) * s, -(p[:, 0] - e) * s + (p[:, 1] - n) * c])
    fp = frame(footprint("south-africa-house"))
    p, q = max(((p, q) for p, q in zip(fp, np.roll(fp, -1, 0)) if (p[0] - 18) * (q[0] - 18) < 0), key=lambda e: e[0][1] + e[1][1])
    d = (q - p) / np.linalg.norm(q - p)
    normal = np.array([-d[1], d[0]])
    return frame, p, normal if normal[1] > 0 else -normal


def top_at(model, x, y):
    """The highest surface of the model over a point of its script's frame (metres OD)."""
    e, n, a = BUILDINGS[model][2]
    t = math.radians(a)
    v, f = mesh(model)
    pe, pn = e + x * math.cos(t) - y * math.sin(t), n + x * math.sin(t) + y * math.cos(t)
    a_, b_, c_ = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    d = (b_[:, 1] - c_[:, 1]) * (a_[:, 0] - c_[:, 0]) + (c_[:, 0] - b_[:, 0]) * (a_[:, 1] - c_[:, 1])
    ok = np.abs(d) > 1e-9
    d = np.where(ok, d, 1)
    l1 = ((b_[:, 1] - c_[:, 1]) * (pe - c_[:, 0]) + (c_[:, 0] - b_[:, 0]) * (pn - c_[:, 1])) / d
    l2 = ((c_[:, 1] - a_[:, 1]) * (pe - c_[:, 0]) + (a_[:, 0] - c_[:, 0]) * (pn - c_[:, 1])) / d
    l3 = 1 - l1 - l2
    hit = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
    assert hit.any(), (model, x, y)
    return (l1 * a_[:, 2] + l2 * b_[:, 2] + l3 * c_[:, 2])[hit].max()


ENTRANCE_OUT = 2.34   # South Africa House's entrance base (and its granite foot) out of the square front, along the front's normal


@pytest.mark.needs("game/world_data/london_p1")
@pytest.mark.parametrize("model", BUILDINGS)
def test_stands_on_its_osm_footprint(model):
    """Out to its footprint's edges and 1 m past them at most (cornices, courses; the porticoes stand inside them). South Africa House's
    entrance base stands ENTRANCE_OUT out of its square front (the DSM's front stands 3 m west of the OSM outline): measured along the
    front's normal (the front is not on a grid axis), and the rest of the house as the others."""
    v, fp = mesh(model)[0], footprint(model)
    if model == "south-africa-house":
        frame, p, normal = sah_front()
        out = (frame(v[:, :2]) - p) @ normal
        assert 2.2 < out.max() <= ENTRANCE_OUT + .05, out.max()   # 2.34 from the modelled front, 2.37 from the OSM edge
        v = v[out <= 1.0]
    for k in (0, 1):
        assert fp[:, k].min() - 1.0 < v[:, k].min() < fp[:, k].min() + 1.0, (model, "min", k)
        assert fp[:, k].max() - 1.0 < v[:, k].max() < fp[:, k].max() + 1.0, (model, "max", k)


def test_national_gallery_heights():
    assert abs(top_at("national-gallery", .8, 105.05) - 40.2) < 1.2         # the dome and its lantern
    assert abs(top_at("national-gallery", 52.6, 107.75) - 36.0) < 1.2       # the east cupola
    assert 28.3 < top_at("national-gallery", -20, 105.15) < 30.0             # the front's balustrade


def test_st_martin_heights():
    assert 68 < top_at("st-martin-in-the-fields", -6.2, .3) < 75             # the spire above the DSM's top
    assert abs(top_at("st-martin-in-the-fields", 15, 0) - 31.7) < .8         # the ridge
    assert abs(top_at("st-martin-in-the-fields", 15, 12.7) - 29.0) < 1.0     # the balustrade over the eaves


def test_canada_house_heights():
    assert abs(top_at("canada-house", -18, -12) - 28.6) < 1.2                # the square front's range
    assert abs(top_at("canada-house", 1, -12) - 33.3) < 1.0                  # the attic over its centre (the street 9.9)
    assert abs(top_at("canada-house", 5, 20) - 44.5) < 1.5                   # the block behind


def test_south_africa_house_heights():
    assert abs(top_at("south-africa-house", 0, 6.0) - 29.8) < 1.0            # the front's balustrade
    assert abs(top_at("south-africa-house", 28, -6) - 36.3) < 1.0            # the attic storeys


@pytest.mark.needs("game/world_data/london_p1")
def test_south_africa_house_columns_stand_on_its_entrance_base():
    """HE 1066238: the four Corinthian columns at the centre of the square front rest on a projecting base, the main entrance, and
    carry a projecting balcony; the DSM's projection is 12 m wide about frame x 18. None of it is a column on the pavement."""
    frame, p, normal = sah_front()                                              # the front's OSM edge, the square to its +y side
    v = mesh("south-africa-house")[0]
    f = frame(v[:, :2])
    x, out, z = f[:, 0], (f - p) @ normal, v[:, 2]
    base = (out > 2.0) & (z < 13.0) & (abs(x - 18) < 8)                         # the street (10.7 m OD) to the base's top (15.2)
    assert base.any() and x[base].min() < 12.8 and x[base].max() > 23.2         # a solid front, the projection's width
    street = (out > .5) & (z < 14.0) & (abs(x - 18) < 12)
    assert (abs(x[street] - 18) < 5.7).all()                                    # nothing else stands out on the pavement
    shafts = (out > .7) & (out < 1.9) & (z > 25) & (z < 27)                     # up to the main entablature (27.4)
    for col in (13.8, 16.6, 19.4, 22.2):
        assert (abs(x[shafts] - col) < .6).any(), col


@pytest.mark.needs("game/world_data/london_p1")
def test_south_africa_house_main_entrance_is_a_doorway():
    """HE 1066238: the projecting base at the centre of the square front is the main entrance: a round-headed doorway, its doors
    down to the street (10.7 m OD) and a fanlight in its head, not a glazed window. On the base's face, within 0.9 m of its centre
    line and 11.0-13.2 m OD: door leaves, no glass."""
    frame, p, normal = sah_front()
    cents, cols = tone_faces("south-africa-house")
    f = frame(cents[:, :2])
    zone = (np.abs(f[:, 0] - 18) < .9) & ((f - p) @ normal > 2.0) & (cents[:, 2] > 11.0) & (cents[:, 2] < 13.2)
    assert is_tone(cols[zone], "3a302c").sum() >= 4, "door leaves"
    assert not is_tone(cols[zone], "4a5f70").any(), "no glass below the fanlight"
    head = (np.abs(f[:, 0] - 18) < .9) & ((f - p) @ normal > 2.0) & (cents[:, 2] > 14.0) & (cents[:, 2] < 15.3)
    assert is_tone(cols[head], "4a5f70").any(), "the fanlight"


def test_grand_buildings_heights():
    assert abs(top_at("grand-buildings", -10, 0) - 43.0) < 1.5               # the mansard


def linear(hex_):
    c = np.array([int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


@pytest.mark.needs("game/world_data/london_p1")
def test_grand_buildings_shopfronts_are_framed():
    """wave G (Northumberland Street): each shopfront was one dark pane of some 3 by 4 m, read as a flat blue panel. Now its display
    light shows the lit shop (_square_kit "Shop Window") and in front of it stand a painted stallriser and fascia ("Door") and two
    glazing bars and a transom ("Bronze")."""
    import _glb_helpers as raw
    gltf, binary = raw.read(MODELS / "grand-buildings.glb")
    pos, col = [], []
    for m in gltf["meshes"]:
        for p in m["primitives"]:
            v = raw.accessor(gltf, binary, p["attributes"]["POSITION"])
            c = raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3]
            t = raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)
            pos.append(v[t])
            col.append(c[t[:, 0]])
    tri, col = np.concatenate(pos), np.concatenate(col)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    n /= np.maximum(2 * area, 1e-12)[:, None]
    centre = tri.mean(1)
    tone = {k: (np.abs(col - linear(h)) < .01).all(1) for k, h in (("shop", "a47463"), ("door", "3a302c"), ("bronze", "59504e"))}
    e0, n0 = site("grand-buildings")
    out = centre + n                                    # a metre out of the face: in the street for a pane's outer face
    street = ~inside(footprint("grand-buildings"), np.column_stack([out[:, 0] + e0, n0 - out[:, 2]]))
    panes = np.flatnonzero(tone["shop"] & (area > 1.5) & (np.abs(n[:, 1]) < .01) & street)
    assert len(panes) >= 40, len(panes)
    for i in panes:
        side = np.cross([0, 1, 0], n[i])
        s, z = tri[i] @ side, tri[i][:, 1]
        ahead = ((centre - tri[i, 0]) @ n[i])
        cs, cz = centre @ side, centre[:, 1]
        front = (n @ n[i] > .99) & (ahead > .01) & (ahead < .2) & (cs > s.min()) & (cs < s.max()) & (cz > z.min() - .7) & (cz < z.min() + 7.5)
        assert (front & tone["door"]).sum() >= 4 and (front & tone["bronze"]).sum() >= 6, (i, centre[i])


def neighbours(model):
    """Every other OSM building footprint of the square's four chunks (the game draws them, or another landmark stands on them), with
    the top the game draws it to (base_h + height_m, m OD)."""
    own = BUILDINGS[model][0]
    for chunk in ("1059_360", "1060_360", "1059_361", "1060_361"):
        for b in json.loads((DATA / f"chunks/{chunk}/world.json").read_text(encoding="utf-8"))["buildings"]:
            if b["id"] != own and len(b["footprint"]) > 2:
                yield b["id"], np.array(b["footprint"])[:, :2], b["base_h"] + b["height_m"]


def inside(poly, pts):
    """Even-odd point in polygon, for many points."""
    x, y = pts[:, :1], pts[:, 1:2]
    a, b = poly[None], np.roll(poly, -1, 0)[None]
    crosses = (a[..., 1] > y) != (b[..., 1] > y)
    dy = np.where(b[..., 1] == a[..., 1], 1e-12, b[..., 1] - a[..., 1])
    return ((crosses & (x < a[..., 0] + (y - a[..., 1]) * (b[..., 0] - a[..., 0]) / dy)).sum(1) % 2) == 1


def depth(poly, pts):
    """Each point's distance to the polygon's outline."""
    a, d = poly[None], (np.roll(poly, -1, 0) - poly)[None]
    p = pts[:, None, :]
    t = np.clip(((p - a) * d).sum(2) / np.maximum((d ** 2).sum(2), 1e-12), 0, 1)
    return np.hypot(*(a + t[..., None] * d - p).transpose(2, 0, 1)).min(1)


def along(a, b, step):
    """Points along each segment a[i]-b[i], its ends included, step apart at most."""
    k = np.maximum(1, np.ceil(np.hypot(*(b - a).T) / step)).astype(int)
    i = np.repeat(np.arange(len(a)), k + 1)
    t = (np.arange(len(i)) - np.repeat(np.cumsum(k + 1) - (k + 1), k + 1)) / np.repeat(k, k + 1)
    return a[i] + t[:, None] * (b[i] - a[i])


@pytest.mark.needs("game/world_data/london_p1")
@pytest.mark.parametrize("model", BUILDINGS)
def test_keeps_out_of_its_neighbours(model):
    """No part of the model below a neighbour's drawn top reaches, in plan, more than 0.1 m into that building's OSM footprint: every
    triangle edge sampled every 0.2 m (a long face whose ends stand clear can still cross a neighbour's corner), so a party wall carries
    no windows, pilasters or courses standing out of it, and a cornice stops at the neighbour's face (the neighbour is drawn there: the
    National Gallery against the National Portrait Gallery osm-59161723 and the Sainsbury Wing osm-1387097847, Canada House against
    Oceanic House osm-369234481, South Africa House against osm-2034084). Above a lower neighbour's top (the Sainsbury Wing's link,
    drawn to 19.8 m OD) the wall is open air, and its windows stand out of it as anywhere."""
    v, f = mesh(model)
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0)
    a, b = v[e[:, 0]], v[e[:, 1]]
    for osm, poly, top in neighbours(model):
        meets = (np.minimum(a, b)[:, :2] <= poly.max(0)).all(1) & (np.maximum(a, b)[:, :2] >= poly.min(0)).all(1)
        if not meets.any():
            continue
        pts = along(a[meets], b[meets], .2)
        pts = pts[pts[:, 2] < top, :2]
        d = depth(poly, pts[inside(poly, pts)])
        assert not (d > .1).any(), (model, osm, int((d > .1).sum()), round(float(d.max()), 2))


@pytest.mark.needs("game/world_data/london_p1")
def test_national_gallery_west_end_keeps_its_upper_window_over_the_sainsbury_link():
    """Where the Sainsbury Wing (osm-1387097847, drawn to base_h + height_m, 19.8 m OD) meets the National Gallery's west end, only the
    storeys below its top are left out: the window above it comes back (0.17 left the whole bay blank), and none stands below it."""
    poly, top = next((poly, top) for osm, poly, top in neighbours("national-gallery") if osm == "osm-1387097847")
    cents, cols = tone_faces("national-gallery")
    glass = cents[is_tone(cols, "526b7e")]
    near = glass[depth(poly, glass[:, :2]) < 1.0]
    assert (near[:, 2] > top).any(), "the upper window over the link"
    assert not (near[:, 2] < top).any(), "no window below the link's top"


@pytest.mark.parametrize("model", BUILDINGS)
def test_scripted_geometry_in_few_draws(model):
    meshes = glb_inspect.load(MODELS / f"{model}.glb")
    names = sorted(m.name.split("_", 1)[1] for m in meshes)
    assert names in (["London Finish", "Portland Stone"], ["London Finish", "London Glazing", "Portland Stone"]), names
    assert sum(len(m.faces) for m in meshes) < 45000
