"""Regent's Park (tools/assets/regents.py, mosque.py): each GLB stands on its OSM footprint at the LiDAR's heights, within budget, in the
art bible's palette; the survey they are built from re-measures the same from the raw data where a checkout has it.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests/test_regents.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/assets"))
import _regents as spec  # noqa: E402

SURVEY = json.loads((ROOT / "tools/assets/regents_survey.json").read_text(encoding="utf-8"))
MODELS = ROOT / "game/assets/models/landmarks"
NAMES = [t["name"] for t in spec.TERRACES]
PALETTE = ["eadcc1", "e2d3b6", "cbbc9f", "897f80", "1c1b20", "3a4046", "f1ece0", "b0aeb7", "a8664a", "f2d9a0", "d9d0bd"]


def linear(hexcode):
    c = np.array([int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def load(name):
    """{material: (east-north-height vertices about the GLB's origin, rgba, triangles)}."""
    gltf, binary = raw.read(MODELS / f"{name}.glb")
    out = {}
    for mesh in gltf["meshes"]:
        for p in mesh["primitives"]:
            a = p["attributes"]
            g = raw.accessor(gltf, binary, a["POSITION"])
            out[gltf["materials"][p["material"]]["name"]] = (np.column_stack([g[:, 0], -g[:, 2], g[:, 1]]),
                                                            raw.accessor(gltf, binary, a["COLOR_0"]),
                                                            len(raw.accessor(gltf, binary, p["indices"])) // 3)
    return out


def near_ring(points, ring):
    """Each point's distance to the ring's outline (0 inside it)."""
    r = np.asarray(ring)
    a, b = r, np.roll(r, -1, axis=0)
    p = points[:, None, :]
    ab = b - a
    t = np.clip(((p - a) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1)
    d = np.linalg.norm(p - (a + t[..., None] * ab), axis=-1).min(1)
    x, y = points[:, 0:1], points[:, 1:2]
    crosses = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-12) + a[:, 0])
    return np.where(crosses.sum(1) % 2 == 1, 0.0, d)


def near_segment(points, a, b):
    a, b = np.asarray(a), np.asarray(b)
    t = np.clip(((points - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(points - (a + t[:, None] * (b - a)), axis=1) - 1.5   # the screen and its columns: 1.5 m either side


@pytest.mark.parametrize("name", NAMES)
def test_terrace_on_its_footprint_and_heights(name):
    data = SURVEY["terraces"][name]
    ((verts, rgba, tris),) = load(name).values()
    assert tris <= 50000, f"{name}: {tris} triangles > the hero landmark LOD0 budget"
    # Every vertex stands on one of its parts' footprints, within 3.2 m: porticoes, loggias and colonnades stand proud of the front,
    # cornices 0.45 m, door steps 1.85 m; nothing reaches further into the street. Arch screens stand between the blocks they join.
    d = np.min([near_ring(verts[:, :2], p["footprint"]) for p in data["parts"]]
               + [near_segment(verts[:, :2], a["a"], a["b"]) for a in data["arches"] + data["links"]], axis=0)
    assert d.max() <= 3.2, f"{name}: a vertex {d.max():.2f} m off its footprint"
    for p in data["parts"]:
        ring = np.asarray(p["footprint"])
        on = near_ring(verts[:, :2], p["footprint"]) < .05
        roofline = np.percentile(verts[on, 2], 99.5)
        # its roof (mansard or attic parapet) meets the LiDAR's roof band behind the front; chimneys and domes rise above it
        assert p["top"] - 1.0 <= roofline <= p["top"] + 3.5, (name, roofline, p["top"])
        assert verts[on, 2].min() <= p["base"], f"{name}: walls start above the lowest ground"
        assert ring.shape[0] >= 4


@pytest.mark.parametrize("name", NAMES + [lg["name"] for lg in spec.LODGES] + ["regents-gate-pier"])
def test_palette_and_one_material(name):
    meshes = load(name)
    assert list(meshes) == ["Stucco and finish"], f"{name}: one material, not {list(meshes)}"
    (_, rgba, _), = meshes.values()
    allowed = np.array([linear(c) for c in PALETTE])
    dist = np.abs(rgba[:, None, :3] - allowed[None]).max(-1).min(1)
    assert dist.max() < 2.5 / 255, f"{name}: a colour outside the palette"
    assert set(np.round(rgba[:, 3], 2)) <= {0.0, .5, .75, 1.0}, f"{name}: finish classes are alpha 0, 0.5, 0.75, 1"


@pytest.mark.parametrize("lg", spec.LODGES, ids=lambda lg: lg["name"])
def test_lodge_on_its_footprints_and_heights(lg):
    d = SURVEY["lodges"][lg["name"]]
    ((verts, rgba, _),) = load(lg["name"]).values()
    # every vertex on one of its outlines: the eaves band stands 0.3 m proud, sills 0.13 m
    near = np.min([near_ring(verts[:, :2], fp) for fp in d["footprints"]], axis=0)
    assert near.max() <= .5, f"{lg['name']}: a vertex {near.max():.2f} m off its outlines"
    for fp in d["footprints"]:   # each outline is built, from below the lowest ground
        on = near_ring(verts[:, :2], fp) < .05
        assert on.any() and verts[on, 2].min() <= d["base"]
    glass = np.all(np.abs(rgba[:, :3] - linear("3a4046")) < 2 / 255, axis=1)
    if lg.get("storeys") == 2:
        two_storey_lodge(lg, d, verts, rgba, glass)
        return
    # the garden office's parapet is its top (no stack)
    top = d["eaves"] - d["ground"] + .55 if lg.get("under_canopy") else d["top"] - d["ground"]
    assert top <= verts[:, 2].max() - d["ground"] <= top + 2.0, (lg["name"], verts[:, 2].max() - d["ground"], top)
    # one tall sash a bay, from 0.9 m over the ground to 0.7 m under the eaves (the list entries' lofty single storeys), with a
    # round head where arched
    eaves = d["eaves"] - d["ground"]
    z = verts[glass, 2] - d["ground"]
    assert abs(z.min() - .9) < .05 and abs(z.max() - (eaves - .7)) < .05, (lg["name"], z.min(), z.max(), eaves)
    heads = glass & (verts[:, 2] - d["ground"] > eaves - 1.2) & (verts[:, 2] - d["ground"] < eaves - .75)   # a round head's fan
    assert heads.any() == lg.get("arched", False), f"{lg['name']}: round heads only where the list entry has them"


def two_storey_lodge(lg, d, verts, rgba, glass):
    """Hanover Gate Lodge (list entry 1066689): two storeys, "a doorway and one window to each face (2 blind)", a leaded pyramidal
    roof to a central stack. Its LiDAR is canopy: the chosen heights (eaves 7.5 m, the stack's pots 10.6 m)."""
    h = verts[:, 2] - d["ground"]
    assert 10.2 <= h.max() <= 11.0, h.max()
    (fp,) = d["footprints"]
    ring = fp if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(fp, fp[1:] + fp[:1])) > 0 else fp[::-1]
    sides = list(zip(ring, ring[1:] + ring[:1]))

    def faces(mask):   # which sides of the outline the points stand at
        p = verts[mask, :2]
        return set(np.argmin(np.stack([near_segment(p, a, b) for a, b in sides], 1), 1).tolist())

    iron = np.all(np.abs(rgba[:, :3] - linear("1c1b20")) < 2 / 255, axis=1)
    assert faces(iron & (h < 3.0)) == {0, 1, 2, 3}, "a door in each face"
    assert faces(glass & (h > 2.6) & (h < 3.3)) == {0, 1, 2, 3}, "its fanlight"
    # the first storey: one window to each face, two of them blind (no glass); the blind pair the two turned most nearly to "blind"
    glazed = faces(glass & (h > 4.6))
    bearing = [math.degrees(math.atan2(b[1] - a[1], a[0] - b[0])) % 360 for a, b in sides]   # each side's outward bearing
    shut = sorted(range(4), key=lambda i: abs((bearing[i] - lg["blind"] + 180) % 360 - 180))[:2]
    assert glazed == {0, 1, 2, 3} - set(shut), (glazed, shut)
    shade = np.all(np.abs(rgba[:, :3] - linear("cbbc9f")) < 2 / 255, axis=1)
    assert set(shut) <= faces(shade & (h > 5.0) & (h < 6.8)), "the blind windows' panels"
    # a leaded pyramid rising over the eaves to the stack
    lead = np.all(np.abs(rgba[:, :3] - linear("b0aeb7")) < 2 / 255, axis=1)
    assert abs(h[lead].min() - 7.48) < .05 and abs(h[lead].max() - 8.8) < .05
    # the built-out corners (rustic, standing out from the chamfers) stop at the blocking course's foot, 4.0 m: none of them rises
    # into the course's face (0.16: a 1 cm coplanar strip)
    ring = np.asarray(ring)
    chamfered = [p + .75 * (q - p) / np.linalg.norm(q - p) for i, p in enumerate(ring) for q in (ring[i - 1], ring[(i + 1) % 4])]
    rustic = np.all(np.abs(rgba[:, :3] - linear("e2d3b6")) < 2 / 255, axis=1)
    out = rustic & (near_ring(verts[:, :2], chamfered) > .05)
    assert out.any() and h[out].max() <= 4.0 + 1e-3, h[out].max()


def tris_of(name):
    """(the GLB's triangles as (n, 3, 3) east-north-height corners about its origin, their rgba)."""
    gltf, binary = raw.read(MODELS / f"{name}.glb")
    ((p,),) = [m["primitives"] for m in gltf["meshes"]]
    g = raw.accessor(gltf, binary, p["attributes"]["POSITION"])
    v = np.column_stack([g[:, 0], -g[:, 2], g[:, 1]])
    i = raw.accessor(gltf, binary, p["indices"]).reshape(-1, 3)
    return v[i], raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[i[:, 0]]


def depth_inside(points, ring):
    """How far each point stands inside the ring (0 outside it)."""
    d = near_ring(points, ring)
    inside = near_ring(points, ring) == 0
    r = np.asarray(ring)
    a, b = r, np.roll(r, -1, axis=0)
    p = points[:, None, :]
    t = np.clip(((p - a) * (b - a)).sum(-1) / ((b - a) ** 2).sum(-1), 0, 1)
    edge = np.linalg.norm(p - (a + t[..., None] * (b - a)), axis=-1).min(1)
    return np.where(inside, edge, 0 * d)


@pytest.mark.parametrize("name", NAMES + [lg["name"] for lg in spec.LODGES])
def test_nothing_stands_in_a_neighbouring_building(name):
    """The terraces' and lodges' neighbours stay the network's generic buildings (GPS House beside Park Crescent East, the mews
    behind Park Square) or are another GLB (Clarence Terrace beside Clarence Gate Lodge): no cornice, window or railing of ours
    stands in one (each triangle's corners, edge midpoints and centre, 15 cm grace: the outlines are OSM's, and overlap by up to
    12 cm: Doric Villa's west wall). On a party wall the cornice stays in the wall's plane and there are no windows; balconies,
    courses and railings stop at the neighbour."""
    pts = samples(tris_of(name)[0])[:, :2]
    for nb in (SURVEY["terraces"].get(name) or SURVEY["lodges"][name])["neighbours"]:
        worst = depth_inside(pts, nb["footprint"]).max()
        assert worst <= .15, f"{name}: {worst:.2f} m inside {nb['id']}"


LEAD, GLASS = linear("b0aeb7"), linear("3a4046")


BAR = linear("f1ece0")


@pytest.mark.parametrize("name", NAMES)
def test_side_windows_on_every_free_wall(name):
    """Every side or rear wall clear of the buildings beside it (nothing within 0.6 m of it, every metre) keeps a sash at each
    2.55 m slot: only a wall against a neighbour loses its windows (0.16: a slot list keyed by a dead edge's id once took a
    window from a free wall). Each has a painted frame wider than its glass and a vertical glazing bar on it."""
    tris, rgba = tris_of(name)
    glass = tris[np.all(np.abs(rgba[:, :3] - GLASS) < 2 / 255, axis=1)].reshape(-1, 3)[:, :2]
    bars = tris[np.all(np.abs(rgba[:, :3] - BAR) < 2 / 255, axis=1)][:, :, :2]
    data = SURVEY["terraces"][name]
    for part in data["parts"]:
        others = [n["footprint"] for n in data["neighbours"]] + [q["footprint"] for q in data["parts"] if q is not part]
        fronts = {tuple(map(tuple, e)) for e in part["front"]}
        ring = [tuple(p) for p in part["footprint"]]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            a, b = np.array(a), np.array(b)
            length = np.linalg.norm(b - a)
            if (tuple(a), tuple(b)) in fronts or length < 2.55:
                continue
            t, nrm = (b - a) / length, np.array([(b - a)[1], -(b - a)[0]]) / length
            probes = a + np.outer(np.r_[np.arange(.5, length, 1.0), 0.0, length], t) + .6 * nrm
            if any((near_ring(probes, o) == 0).any() for o in others):
                continue
            along, off = (glass - a) @ t, (glass - a) @ nrm
            b_along, b_off = (bars - a) @ t, (bars - a) @ nrm   # (n, 3) each
            flat = np.abs(b_off).max(1) < .02
            k = int(length / 2.55)
            for x in (np.arange(k) + .5) * length / k:
                pane = (np.abs(along - x) < .6) & (np.abs(off) < .1)
                assert pane.any(), (name, a.tolist(), b.tolist(), round(x, 2))
                g0, g1 = along[pane].min(), along[pane].max()
                near = flat & (np.abs(b_along - x).max(1) < 1.0)
                assert (b_along[near].min() < g0 - .08) and (b_along[near].max() > g1 + .08), (name, "frame", round(x, 2))
                assert (near & (np.ptp(b_along, axis=1) < .1) & (np.abs(b_along.mean(1) - x) < .05)).any(), (name, "bar", round(x, 2))


STUCCO = linear("eadcc1")


@pytest.mark.parametrize("t", spec.TERRACES, ids=lambda t: t["name"])
def test_party_edges_keep_their_cornice_where_free(t):
    """An edge only partly against a neighbour (clarence-terrace's edge 39, cornwall-terrace's 80) keeps its main cornice
    projecting 0.45 m along each free run longer than 1.5 m (probes 0.6 m out, every 0.25 m); at the neighbour it keeps to the
    wall's plane (test_nothing_stands_in_a_neighbouring_building)."""
    tris, rgba = tris_of(t["name"])
    data = SURVEY["terraces"][t["name"]]
    pts = samples(tris[np.all(np.abs(rgba[:, :3] - STUCCO) < 2 / 255, axis=1)])
    checked = 0
    for p, c in zip(data["parts"], t["parts"]):
        others = [n["footprint"] for n in data["neighbours"]] + [q["footprint"] for q in data["parts"] if q is not p]
        sc = scale(p, c)
        cornice = p["ground"] + sum(FLOORS[:c["storeys"]]) * sc
        band = pts[(pts[:, 2] > cornice + .55 * sc - .05) & (pts[:, 2] < cornice + ENTAB * sc + .05)]
        ring = [np.array(q) for q in p["footprint"]]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            length = np.linalg.norm(b - a)
            if length < 1.5:
                continue
            u = (b - a) / length
            nrm = np.array([u[1], -u[0]])
            xs = np.arange(.125, length, .25)
            party = np.any([near_ring(a + np.outer(xs, u) + .6 * nrm, o) == 0 for o in others], axis=0)
            if not party.any() or party.all():
                continue
            edges = np.flatnonzero(np.diff(np.r_[1, party.astype(int), 1]))   # the free runs' starts and ends
            for k0, k1 in zip(edges[::2], edges[1::2]):
                if xs[k1 - 1] - xs[k0] < 1.5:
                    continue
                mid = (xs[k0] + xs[k1 - 1]) / 2
                along, off = (band[:, :2] - a) @ u, (band[:, :2] - a) @ nrm
                assert ((np.abs(along - mid) < .5) & (np.abs(off - .45) < .05)).any(), (t["name"], a.tolist(), round(mid, 2))
                checked += 1
        gaps = corner_gaps(tris[np.all(np.abs(rgba[:, :3] - STUCCO) < 2 / 255, axis=1)], p["footprint"], others,
                           cornice + .55 * sc - .05, cornice + ENTAB * sc + .05)
        assert not gaps, (t["name"], gaps)
    if t["name"] in ("clarence-terrace", "cornwall-terrace"):
        assert checked, t["name"]


@pytest.mark.parametrize("lg", [lg for lg in spec.LODGES if lg.get("storeys") != 2], ids=lambda lg: lg["name"])
def test_lodge_party_edges_keep_their_cornice_round_free_corners(lg):
    """As the terraces': Clarence Gate Lodge's edge 8 (against Clarence Terrace) turns its free run's cornice round the corner."""
    tris, rgba = tris_of(lg["name"])
    d = SURVEY["lodges"][lg["name"]]
    stucco = tris[np.all(np.abs(rgba[:, :3] - STUCCO) < 2 / 255, axis=1)]
    for fp in d["footprints"]:
        ring = fp if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(fp, fp[1:] + fp[:1])) > 0 else fp[::-1]
        gaps = corner_gaps(stucco, ring, [n["footprint"] for n in d["neighbours"]], d["eaves"] - .5, d["eaves"] + .01)
        assert not gaps, (lg["name"], gaps)


def corner_gaps(tris, ring, others, z0, z1):
    """Where a free run along a party edge (regents.free_spans: a probe 0.6 m out every 0.25 m clear of the buildings beside it,
    longer than 1 m) reaches a convex corner (2.9-150 degrees: from offset()'s own mitre bound) whose next edge is free
    (regents.facade: no probe 0.6 m out, mid each metre and at its ends, in one), the points 0.25 m out, from 0.1 m short of the
    corner to 0.3 m past it along the run's line, that no flat face between z0 and z1 covers, looking down (wave G's first
    per-span cornices: a 0.45 m bite out of the cornice there, and up to 0.25 m more short of it where the run ended a probe
    early; at a shallow corner, a V-shaped notch where the next edge's band only tapers out: Cumberland part 3's edge 10)."""
    flat = tris[(np.ptp(tris[:, :, 2], axis=1) < 1e-3) & (tris[:, 0, 2] > z0) & (tris[:, 0, 2] < z1)][:, :, :2]
    ring = [np.array(q, float) for q in ring]
    n = len(ring)

    def edge(i):
        a, b = ring[i % n], ring[(i + 1) % n]
        length = np.linalg.norm(b - a)
        u = (b - a) / length
        return a, b, length, u, np.array([u[1], -u[0]])

    def hits(i, xs):
        a, _, _, u, nrm = edge(i)
        return np.any([near_ring(a + np.outer(xs, u) + .6 * nrm, o) == 0 for o in others], axis=0)

    def party(i):
        length = edge(i)[2]
        k = max(1, round(length))
        return hits(i, np.r_[(np.arange(k) + .5) * length / k, 0.0, length]).any()

    def covered(p):
        a, b, c = flat[:, 0], flat[:, 1], flat[:, 2]
        s = np.stack([(q[:, 0] - o[:, 0]) * (p[1] - o[:, 1]) - (q[:, 1] - o[:, 1]) * (p[0] - o[:, 0])
                      for o, q in ((a, b), (b, c), (c, a))], 1)
        return ((s >= 0).all(1) | (s <= 0).all(1)).any()

    gaps = []
    for i in range(n):
        a, b, length, u, nrm = edge(i)
        if length < 1e-6 or not party(i):
            continue
        xs = np.arange(int(length / .25) + 1) * .25
        h = hits(i, xs)
        for corner, run, j, v0, v1, sign in ((a, np.argmax(np.r_[h, True]), i - 1, edge(i - 1)[3], u, -1),   # (run: its probes)
                                            (b, np.argmax(np.r_[h[::-1], True]), i + 1, u, edge(i + 1)[3], 1)):
            turn = math.degrees(math.atan2(v0[0] * v1[1] - v0[1] * v1[0], v0 @ v1))
            if (run - 1) * .25 <= 1.0 or party(j) or not 2.9 < turn < 150:
                continue
            gaps += [(i, sign, s) for s in (-.1, .1, .2, .3) if not covered(corner + sign * s * u + .25 * nrm)]
    return gaps


PORCH = 2.85   # regents.PORCH: a free portico's porch face, out from the front


@pytest.mark.parametrize("t", [t for t in spec.TERRACES if any(f.get("free") for c in t["parts"] for f in c["features"])],
                         ids=lambda t: t["name"])
def test_porch_faces_have_windows(t):
    """Under a free portico the podium projects as a porch (Chester's A bays, Cornwall's and Clarence's porticoes, Cumberland's
    centre): its face carries the raised ground floor's sashes, two or more a porch, not a blank wall."""
    tris, rgba = tris_of(t["name"])
    data = SURVEY["terraces"][t["name"]]
    glass = tris[np.all(np.abs(rgba[:, :3] - GLASS) < 2 / 255, axis=1)].mean(1)
    porches = sum(1 for c in t["parts"] for f in c["features"] if f.get("free"))
    found = set()
    for p in data["parts"]:
        podium = p["ground"] + FLOORS[0] * scale(p, next(c for q, c in zip(data["parts"], t["parts"]) if q is p))
        for a, b in p["front"]:
            a, b = np.array(a), np.array(b)
            u = (b - a) / np.linalg.norm(b - a)
            along, off = (glass[:, :2] - a) @ u, (glass[:, :2] - a) @ np.array([u[1], -u[0]])
            on = (np.abs(off - PORCH - .03) < .05) & (along > 0) & (along < np.linalg.norm(b - a)) & (glass[:, 2] < podium)
            found |= {(round(float(x) / 2.55), tuple(a)) for x in along[on]}
    assert len(found) >= 2 * porches, (t["name"], len(found), porches)


@pytest.mark.parametrize("t", spec.TERRACES, ids=lambda t: t["name"])
def test_dormers_only_where_the_list_entry_has_them(t):
    """Dormers (lead-cheeked, glazed) stand in the mansard only on the terraces whose list entries describe them, over the front's
    windows behind the parapet: not on Cumberland, Park Crescent, York Terrace or Sussex Place."""
    tris, rgba = tris_of(t["name"])
    data = SURVEY["terraces"][t["name"]]
    lead = np.all(np.abs(rgba[:, :3] - LEAD) < 2 / 255, axis=1)
    z = tris[:, :, 2].mean(1)
    flat = np.ptp(tris[:, :, 2], axis=1) < 1e-3
    walls = [Part_wall(p, c, t) for p, c in zip(data["parts"], t["parts"])]
    # a dormer's lead top stands 1.5-2.05 m over the wall head: an attic's flat lead roof 0.45 m, a dome's drum 1.3 m
    tops = lead & flat & np.any([(z > w + 1.5) & (z < w + 2.05) for w in walls], axis=0)
    if t.get("dormers"):
        assert tops.sum() >= 2 * 8, f"{t['name']}: its list entry's dormers are missing"
    else:
        assert not tops.any(), f"{t['name']}: dormers its list entry does not have"


FLOORS, ENTAB = (4.4, 4.6, 3.6, 3.1), 1.2


def scale(p, c):
    """regents.Part's storey scale: Nash's proportions stretched to meet the LiDAR's roof line."""
    attic = {"mansard": 3.3, "storey": 3.95, "none": 1.6}[c["attic"]]
    return max(.75, min(1.35, (p["top"] - p["ground"] - attic) / (sum(FLOORS[:c["storeys"]]) + ENTAB)))


def Part_wall(p, c, t):
    """A part's wall head (regents.Part's arithmetic: the mansard rises from it)."""
    s = scale(p, c)
    return p["ground"] + (sum(FLOORS[:c["storeys"]]) + ENTAB) * s + (3.0 * s if c["attic"] == "storey" else 0)


def fans(tris):
    """Which triangles are a round head's segments: isosceles, 30 degrees at the apex (the kit's 6-segment half-discs; a box's or
    a pane's triangles are right-angled)."""
    e = np.sort(np.linalg.norm(tris - np.roll(tris, 1, axis=1), axis=2), axis=1)
    ok = e[:, 2] > 1e-6
    return ok & (np.abs(e[:, 1] - e[:, 2]) < 1e-3) & (np.abs(e[:, 0] - 2 * math.sin(math.pi / 12) * e[:, 2]) < 1e-3)


IRON = linear("1c1b20")


def door_leaves(tris, rgba):
    """The front doors' leaves: iron faces taller than 1.5 m (a railing's spike is 1.13 m, a balcony's bar 0.85 m), as (centre x,
    y, top z) one a door."""
    iron = np.all(np.abs(rgba[:, :3] - IRON) < 2 / 255, axis=1) & (np.ptp(tris[:, :, 2], axis=1) > 1.5)
    out = {}
    for t in tris[iron]:
        c = t[:, :2].mean(0)
        key = next((k for k in out if np.hypot(*(np.array(k) - c)) < .5), tuple(c))
        out[key] = max(out.get(key, -np.inf), t[:, 2].max())
    return np.array([(x, y, z) for (x, y), z in out.items()]).reshape(-1, 3)


def over_a_door(points, leaves):
    """Which points stand over a door's leaf: within 0.8 m of its centre across, at most 1 m above its top."""
    if not len(leaves):
        return np.zeros(len(points), bool)
    d = np.hypot(points[:, None, 0] - leaves[None, :, 0], points[:, None, 1] - leaves[None, :, 1])
    dz = points[:, None, 2] - leaves[None, :, 2]
    return ((d < .8) & (dz > -.1) & (dz < 1.0)).any(1)


@pytest.mark.parametrize("t", spec.TERRACES, ids=lambda t: t["name"])
def test_round_headed_ground_floor_windows_only_where_the_list_entry_has_them(t):
    """Nos 21-22 York Terrace East (list entry 1066045): "semicircular arched ground floor windows". Its front's ground-floor
    windows have round heads (a fan of glass in a painted rim, under the podium); no other terrace's ground floor has one (a round
    fanlight over a door is a doorway's: the next test)."""
    tris, rgba = tris_of(t["name"])
    data = SURVEY["terraces"][t["name"]]
    heads = tris[np.all(np.abs(rgba[:, :3] - GLASS) < 2 / 255, axis=1) & fans(tris)]
    heads = heads[~over_a_door(heads.mean(1), door_leaves(tris, rgba))]
    for p, c in zip(data["parts"], t["parts"]):
        podium = p["ground"] + FLOORS[0] * scale(p, c)
        front = np.array([near_segment(heads.mean(1)[:, :2], a, b) + 1.5 for a, b in p["front"]]).min(0)   # (near_segment: -1.5)
        ground = (front < .2) & (heads[:, :, 2].max(1) < podium)
        if c.get("ground_heads") == "arched":
            assert ground.sum() >= 6 * 4, f"{t['name']}: its ground floor's round-headed windows are missing ({ground.sum() // 6})"
        else:
            assert not ground.any(), f"{t['name']}: round heads its list entry does not give"


@pytest.mark.parametrize("t", [t for t in spec.TERRACES if t.get("doors")], ids=lambda t: t["name"])
def test_round_headed_doorways_only_where_the_list_entry_has_them(t):
    """Ulster Terrace (list entry 1357331): "semicircular arched doorways": a semicircular fanlight (a fan of glass) over every
    front door. The other terraces' doorways are square-headed (their fanlights square, under a cornice head or the order's
    entablature)."""
    tris, rgba = tris_of(t["name"])
    leaves = door_leaves(tris, rgba)
    assert len(leaves) >= 4, f"{t['name']}: its front doors are missing"
    glass = np.all(np.abs(rgba[:, :3] - GLASS) < 2 / 255, axis=1)
    fan = tris[glass & fans(tris)].mean(1)
    per_door = np.array([over_a_door(fan, leaf[None]).sum() for leaf in leaves])
    if any(c.get("door_heads") == "arched" for c in t["parts"]):
        assert (per_door >= 6).all(), f"{t['name']}: a doorway without its round fanlight ({per_door.tolist()})"
    else:
        assert not per_door.any(), f"{t['name']}: round fanlights its list entry does not give"


@pytest.mark.parametrize("t", [t for t in spec.TERRACES if t.get("doors")], ids=lambda t: t["name"])
def test_door_steps_are_a_flight_of_treads(t):
    """Each front door's steps are a flight (0.17: two plain cream boxes): stone treads at three or more levels within 2 m in
    front of the door, the highest at its sill, each a riser (shaded stone, upright) above the next."""
    tris, rgba = tris_of(t["name"])
    leaves = door_leaves(tris, rgba)
    stone = np.all(np.abs(rgba[:, :3] - linear("d9d0bd")) < 2 / 255, axis=1)
    shade = np.all(np.abs(rgba[:, :3] - linear("cbbc9f")) < 2 / 255, axis=1)
    up = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])[:, 2] > 0   # (glTF's counter-clockwise front faces)
    flat, upright = up & (np.ptp(tris[:, :, 2], axis=1) < 1e-3), np.ptp(tris[:, :, 2], axis=1) > .05
    centre = tris.mean(1)
    sill = tris[np.all(np.abs(rgba[:, :3] - IRON) < 2 / 255, axis=1)][:, :, 2]
    for x, y, top in leaves:
        near = np.hypot(centre[:, 0] - x, centre[:, 1] - y) < 2.0
        floor = sill[np.hypot(*(tris[np.all(np.abs(rgba[:, :3] - IRON) < 2 / 255, axis=1)][:, :, :2].mean(1) - [x, y]).T) < .6].min()
        levels = np.unique(np.round(centre[stone & flat & near & (centre[:, 2] < floor + .05), 2], 2))
        assert len(levels) >= 3 and abs(levels.max() - floor) < .03, (t["name"], (round(x, 1), round(y, 1)), levels.tolist(), floor)
        risers = shade & upright & near & (centre[:, 2] < floor)
        assert risers.sum() >= 2 * (len(levels) - 1), (t["name"], (round(x, 1), round(y, 1)), risers.sum(), len(levels))


def samples(tris):
    """Each triangle's corners, edge midpoints and centre."""
    return np.concatenate([tris, (tris + np.roll(tris, 1, axis=1)) / 2, tris.mean(1, keepdims=True)], axis=1).reshape(-1, 3)


def test_chester_terrace_arches_span_its_road():
    """Chester Terrace's two linking arches (list entry 1271885) stand across the road between each end pavilion and the main block,
    their attic at the LiDAR's top there, the carriageway under them open 5 m high and wide."""
    tris, _ = tris_of("chester-terrace")
    v = samples(tris)
    for a in SURVEY["terraces"]["chester-terrace"]["links"]:
        p0, p1 = np.array(a["a"]), np.array(a["b"])
        length = np.linalg.norm(p1 - p0)
        s = (v[:, :2] - p0) @ (p1 - p0) / length
        on = (near_segment(v[:, :2], p0, p1) < 0) & (s > 1.5) & (s < length - 1.5)   # within 1.5 m of it, clear of the blocks
        assert abs(v[on, 2].max() - a["top"]) < .6, (a, v[on, 2].max())
        way = on & (np.abs(s - length / 2) < 2.4)
        assert v[way, 2].min() > a["ground"] + 5.0, "the carriageway is open"
        # "round-arched vehicle entrance": the soffit rises from the springing at the jambs to a crown a radius (2.5 m) higher
        crown = v[on & (np.abs(s - length / 2) < .3), 2].min()
        jamb = v[on & (np.abs(np.abs(s - length / 2) - 2.1) < .2), 2].min()
        assert 1.0 < crown - jamb < 2.0, (a, crown, jamb)


BUDGET = {"cumberland-terrace": 29998, "chester-terrace": 36954, "cambridge-terrace": 8754, "gloucester-gate": 14418,
          "park-crescent-west": 30934, "park-crescent-east": 30038, "park-square-west": 10690, "park-square-east": 11998,
          "st-andrews-place": 6895, "ulster-terrace": 7712, "york-terrace-east": 21812, "york-terrace-west": 27107,
          "cornwall-terrace": 22447, "clarence-terrace": 13001, "sussex-place": 25517, "hanover-terrace": 18117}


@pytest.mark.parametrize("name", NAMES)
def test_within_its_triangle_budget(name):
    """0.16's dormers, doors, railings and arches cost no terrace more than 15% over its 0.15 count (the art bible: a hero landmark
    50k at most); the new pieces stay far under that."""
    ((_, _, tris),) = load(name).values()
    assert tris <= min(50000, BUDGET.get(name, 8000) * 1.15), (name, tris)


def test_gate_pier_fits_the_generic_pier():
    ((verts, _, _),) = load("regents-gate-pier").values()
    assert np.abs(verts[:, :2]).max() <= .58, "wider than the 1.2 m generic pier it replaces: it would reach into the lane"
    assert 4.0 <= verts[:, 2].max() <= 5.0


def test_sussex_place_domes_where_the_lidar_peaks():
    ((verts, rgba, _),) = load("sussex-place").values()
    lead = np.all(np.abs(rgba[:, :3] - linear("b0aeb7")) < 2 / 255, axis=1)
    for x, y, h in SURVEY["terraces"]["sussex-place"]["parts"][0]["peaks"]:
        near = lead & (np.hypot(verts[:, 0] - x, verts[:, 1] - y) < 2.5)
        assert near.any() and abs(verts[near, 2].max() - h) < .5, (x, y, h)


def test_mosque_from_open_data():
    m = SURVEY["mosque"]
    site = np.array([527382.0, 182715.23])
    meshes = load("london-central-mosque")
    assert sorted(meshes) == ["Dome gold", "Stone"]
    gold = meshes["Dome gold"][0] + [*site, 0]
    stone = meshes["Stone"][0] + [*site, 0]
    dome = gold[np.hypot(gold[:, 0] - m["dome"][0], gold[:, 1] - m["dome"][1]) < m["dome_radius"] + .5]
    # the dome's crown at the LiDAR's, its widest ring the LiDAR disc's radius about its centre
    crown = dome[dome[:, 2] < m["dome"][2] + .1]
    assert abs(crown[:, 2].max() - m["dome"][2]) < .5
    widest = dome[np.argmax(np.hypot(dome[:, 0] - m["dome"][0], dome[:, 1] - m["dome"][1]))]
    assert abs(math.hypot(widest[0] - m["dome"][0], widest[1] - m["dome"][1]) - m["dome_radius"]) < .6
    # the minaret's cap reaches the LiDAR's top there; its finial rises to the list entry's ~44 m
    r = np.hypot(gold[:, 0] - m["minaret"][0], gold[:, 1] - m["minaret"][1])
    assert np.linalg.norm(gold - m["minaret"], axis=1).min() < .3, "the gold cap's point is not at the LiDAR's top"
    assert 42.5 < gold[r < 2][:, 2].max() - m["ground"] < 45
    # the ranges stand on the OSM outline, their roof at the LiDAR's
    d = near_ring(stone[:, :2], m["footprint"])
    assert d.max() < 3.0
    ranges = stone[(np.hypot(stone[:, 0] - m["minaret"][0], stone[:, 1] - m["minaret"][1]) > 4)
                   & (np.hypot(stone[:, 0] - m["dome"][0], stone[:, 1] - m["dome"][1]) > m["dome_radius"] + 1.5)]
    assert abs(ranges[:, 2].max() - m["ranges"]) < 1.0


def test_manifest_lists_every_glb_with_its_replaced_buildings():
    doc = json.loads((ROOT / "game/assets/manifest/regents.json").read_text(encoding="utf-8"))
    sited = {a["name"]: a for a in doc["assets"] if "site" in a}
    assert set(sited) == set(NAMES) | {lg["name"] for lg in spec.LODGES}
    for t in spec.TERRACES:
        a = sited[t["name"]]
        assert a["site"]["e"] == SURVEY["terraces"][t["name"]]["origin"][0] and a["site"]["bearing"] == 180
        assert set(a["replaces"]) == {f"osm-{w}" for p in t["parts"] for w in p["ways"]}
        assert a["batch"] in ("west", "south", "east")
    for lg in spec.LODGES:
        assert set(sited[lg["name"]]["replaces"]) == {f"osm-{w}" for w in lg["ways"]}
    for a in doc["assets"]:
        assert (MODELS / f"{a['name']}.glb").exists()


def test_park_bounds_are_the_manifests_and_hold_every_site():
    """The park's one source is regents.json's "park" (RegentsSet.InPark reads it; _regents.PARK too): every terrace and lodge
    stands inside it, so its gates are inside it as well."""
    doc = json.loads((ROOT / "game/assets/manifest/regents.json").read_text(encoding="utf-8"))
    e0, n0, e1, n1 = spec.PARK
    assert doc["park"] == dict(e0=e0, n0=n0, e1=e1, n1=n1)
    for a in doc["assets"]:
        if "site" in a:
            assert e0 < a["site"]["e"] < e1 and n0 < a["site"]["n"] < n1, a["name"]


LIDAR = ROOT / "tools/worldbuild/data/raw/lidar"


@pytest.mark.skipif(not (LIDAR / "dsm").exists(), reason="needs the EA LiDAR tiles (./build.ps1 -World)")
def test_survey_matches_lidar():
    """Four roof lines re-measured straight from the DSM: the committed survey is the data's, not a hand edit."""
    rasterio = pytest.importorskip("rasterio")
    for name in ("chester-terrace", "york-terrace-west", "park-crescent-east", "park-square-west"):
        t = SURVEY["terraces"][name]
        o = np.array(t["origin"])
        for p in t["parts"]:
            (a, b) = max(p["front"], key=lambda e: math.dist(*e))
            a, b = np.array(a) + o, np.array(b) + o
            mid = (a + b) / 2
            tile = LIDAR / "dsm" / f"{int(mid[0] // 500 * 500)}_{int(mid[1] // 500 * 500)}.tif"
            with rasterio.open(tile) as src:
                dx, dy = (b - a) / np.linalg.norm(b - a)
                hs = [next(src.sample([tuple(mid - np.array([dy, -dx]) * k)]))[0] for k in np.arange(2, 11)]
            assert abs(np.percentile(hs, 90) - p["top"]) < 1.5, (name, np.percentile(hs, 90), p["top"])
