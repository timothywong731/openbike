"""Hyde Park west (M11, delivery plan E5 and E7): tools/assets/hyde_west.py's models against OSM and the EA 1 m LiDAR.

References: OSM ways 33849701, 633596100, 633596101, 379084043, 379084044, 633596102 (Hyde Park Barracks), the EA DSM (tiles
527000_179500 and 527500_179500: the tower's roof 106 m OD and its blades to 114.4 m; the blocks' roofs 30-31, 24, 23, 36, 40-41 and
25 m), the pediment gate in the DSM (527445-527463 E, its apex at 527454, 10-11 m off South Carriage Drive's centreline), the ways
that cross the boundary wall (OSM 447322474, 1561941733, 447322479, 19851861), content/landmarks/SOURCES.md.
"""
import json
import math
from pathlib import Path

import numpy as np
import pytest

import _glb_helpers as raw
import glb_inspect

ROOT = Path(__file__).resolve().parents[3]
LANDMARKS = ROOT / "game/assets/models/landmarks"


def heritage_site(model):
    doc = json.loads((ROOT / "game/assets/manifest/heritage.json").read_text(encoding="utf-8"))
    site = next(a["site"] for a in doc["assets"] if a["name"] == model)   # HeritageDressing's site
    return float(site["e"]), float(site["n"])


def model(name):
    meshes = glb_inspect.load(LANDMARKS / f"{name}.glb")
    e0, n0 = heritage_site(name)
    return meshes, glb_inspect.combine(meshes), (e0, n0)


def bng(mesh, origin):
    v = mesh.vertices
    return v[:, 0] + origin[0], -v[:, 2] + origin[1], v[:, 1]


def tops(mesh, origin, points):
    """The highest surface over each BNG point, as the DSM sees it."""
    tris = mesh.vertices[mesh.faces]
    p = np.array([(e - origin[0], 0, -(n - origin[1])) for e, n in points])
    return np.nanmax(glb_inspect._vertical_hits(p, tris)[0], axis=1)


@pytest.fixture(scope="module")
def barracks():
    return model("hyde-park-barracks")


def test_barracks_is_one_hero_asset_in_three_materials(barracks):
    meshes, whole, _ = barracks
    assert sorted(m.name for m in meshes) == ["Brick", "Slate", "Stone"]
    assert 8000 < len(whole.faces) <= 50000                  # art bible: hero landmark LOD0


def test_tower_stands_on_its_footprint_at_its_lidar_height(barracks):
    _, whole, origin = barracks
    e, n, up = bng(whole, origin)
    high = up > 60
    # OSM 33849701 spans 527331.3-527352.5 E and 179703.8-179725.8 N; fins and corner piers stand up to 0.45 m proud
    assert 527330.3 < e[high].min() < 527331.6 and 527352.2 < e[high].max() < 527353.5
    assert 179702.8 < n[high].min() < 179704.1 and 179725.5 < n[high].max() < 179726.8
    assert 113.9 < up.max() < 114.8                            # the crown's blades (DSM p99 114.4 m OD)
    roof = tops(whole, origin, [(527342, 179715), (527338, 179709), (527346, 179720)])
    assert np.all(np.abs(roof - 105.5) < 1.0), roof              # the roof inside the crown (DSM 105-106)


@pytest.mark.parametrize("where, points, dsm", [
    ("633596100", [(527250, 179710), (527262, 179715)], 31.0),
    ("633596101", [(527285, 179713), (527310, 179714)], 30.0),
    ("riding school", [(527370, 179720), (527395, 179722)], 24.0),
    ("379084043 east", [(527415, 179720), (527425, 179725)], 31.0),
    ("379084044 west range", [(527425, 179699), (527435, 179700)], 23.0),
    ("main range mansard", [(527465, 179703), (527495, 179706)], 39.8),   # DSM 39.5-39.8 (a plant strip 41 along it)
    ("north wing", [(527505, 179725), (527515, 179730)], 36.0),
    ("633596102 south-west", [(527550, 179715), (527560, 179725)], 31.0),
    ("stables", [(527580, 179715), (527585, 179740)], 25.5),
])
def test_blocks_reach_their_dsm_roofs(barracks, where, points, dsm):
    _, whole, origin = barracks
    roof = tops(whole, origin, points)
    assert np.all(np.abs(roof - dsm) < 1.0), (where, roof, dsm)


def test_park_gate_and_wall_stand_on_the_frontage(barracks):
    meshes, _, origin = barracks
    stone = next(m for m in meshes if m.name == "Stone")
    e, n, up = bng(stone, origin)
    pediment = (np.abs(e - 527457) < 10) & (up > 24)
    # the pediment: 18.9 m over its raking cornices, centred 527456.9 E on the crossing of the drive OSM 447322474 (the DSM's apex
    # at 527454 plus its 1.5 m shift west of OSM, within a metre), its apex 11 m over the pavement (DSM 11.2 m over the DTM), 10 m
    # off the centreline
    assert 527447.2 < e[pediment].min() < 527448.2 and 527465.8 < e[pediment].max() < 527466.8
    assert 28.5 < up[pediment].max() < 30.5
    assert 179733 < n[pediment].min() and n[pediment].max() < 179738
    brick = next(m for m in meshes if m.name == "Brick")
    e, n, up = bng(brick, origin)
    wall = (n > 179728) & (e > 527430) & (e < 527445)            # the wall west of the gate, along the drive
    assert wall.any() and 3.0 < up[wall].max() - up[wall].min() < 4.5



def colours(part):
    """The barracks part's vertex colours as sRGB hue (degrees), saturation and value, in glb_inspect.load's vertex order."""
    gltf, binary = raw.read(LANDMARKS / "hyde-park-barracks.glb")
    mesh = next(m for m in gltf["meshes"] if m["name"] == part)
    rgb = np.vstack([raw.accessor(gltf, binary, p["attributes"]["COLOR_0"])[:, :3] for p in mesh["primitives"]])
    srgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * np.clip(rgb, 0, 1) ** (1 / 2.4) - .055)
    v, lo = srgb.max(1), srgb.min(1)
    s = np.where(v > 0, (v - lo) / np.maximum(v, 1e-9), 0)
    r, g, b = srgb.T
    d = np.maximum(v - lo, 1e-9)
    h = np.where(v == r, (g - b) / d % 6, np.where(v == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, s, v


def test_brick_reads_dark_red_brown_not_orange():
    """Spence's brick in the photographs reads #603832-#6d3932 (hue 0-8 degrees, saturation 0.37-0.54): the most common Brick
    colour stays red-brown on the cool side (0.17's 6f3f35, hue 10, read orange #d66d4b in the golden-hour sun)."""
    h, s, v = colours("Brick")
    key, count = np.unique(np.round(np.c_[h, s, v], 3), axis=0, return_counts=True)
    h0, s0, v0 = key[count.argmax()]
    assert (h0 > 352 or h0 < 8) and .35 < s0 < .5 and .33 < v0 < .43, (h0, s0, v0)


@pytest.mark.needs("game/world_data/london_p1")
def test_gate_is_grey_concrete_under_a_pale_carved_tympanum(barracks):
    """The photographs: the gate's piers (each a pair of posts), beam and cornices grey board-marked concrete, only the carving
    pale; nothing of the gate near white (0.17's single Portland tone and white clock burnt out at golden hour)."""
    meshes, _, origin = barracks
    stone = next(m for m in meshes if m.name == "Stone")
    e, n, up = bng(stone, origin)
    h, s, v = colours("Stone")
    gate = (np.abs(e - 527456.9) < 9.5) & (n > 179733) & (n < 179738.5)
    line = wall_line()
    ground = line[np.abs(line[:, 0] - 527456.9).argmin(), 2] + .1
    posts = gate & (np.abs(np.abs(e - 527456.9) - 3.25) < 1.2) & (up < ground + 4.62)        # the piers and their plinths
    assert posts.sum() >= 16, posts.sum()
    assert s[posts].max() < .15 and .45 < v[posts].mean() < .65, (s[posts].max(), v[posts].mean())
    assert v[gate].max() < .86, v[gate].max()


def test_ground_storey_toward_the_park_is_arcaded(barracks):
    """The photographs' ground storey behind the wall: a segmental arch head in each bay between the brick piers, here on the main
    range's north wing (OSM 379084044, its north face 527497.9-527520.8 E): just behind the bays' line, the soffit rises over a
    metre from the jambs to the crown, well over the plinth."""
    _, whole, origin = barracks
    a, b = np.array([527497.9, 179738.0]), np.array([527520.8, 179740.0])
    length = np.linalg.norm(b - a)
    u = (b - a) / length
    inward = np.array([u[1], -u[0]])                      # south, into the footprint
    bay = length / round(length / 3.4)
    soffit = []
    for t in (3 * bay + .9, 3.5 * bay, 4 * bay - .9):     # the middle bay's jamb, crown, jamb
        e, n = a + u * t + inward * .15
        hits = np.sort(glb_inspect._vertical_hits(np.array([[e - origin[0], 0, -(n - origin[1])]]), whole.vertices[whole.faces])[0][0])
        hits = hits[~np.isnan(hits)]
        soffit.append(hits[2])                            # over the plinth's foot and top
        plinth = hits[1]
    assert soffit[1] - max(soffit[0], soffit[2]) > .45 and soffit[1] - plinth > 2.0, (soffit, plinth)

DATA = ROOT / "game/world_data/london_p1"


def wall_line():
    """South Carriage Drive's centreline moved 10 m to its south (hyde_west.wall_line): BNG e, n and the drive's graph height."""
    road = next(e for e in json.loads((DATA / "graph.json").read_bytes())["edges"] if e["id"] == "south-carriage-drive-1")
    pts = np.array([(p["e"], p["n"], p["h"]) for p in road["points"] if 527230 < p["e"] < 527615])
    du = np.gradient(pts[:, :2], axis=0)
    du /= np.linalg.norm(du, axis=1)[:, None]
    return np.column_stack([pts[:, :2] + 10 * np.stack([du[:, 1], -du[:, 0]], axis=1), pts[:, 2]])


def wall_crossings():
    """Where each mapped road (world.json) and footpath (footpaths.json) of the barracks' chunks crosses the wall's line:
    (way, e, n, the way's height, South Carriage Drive's height there, the line's direction, the way's half width)."""
    line = wall_line()
    out = []
    for key in ("1054_359", "1055_359"):
        folder = DATA / "chunks" / key
        ways = [(r["id"], r["points"], r["width_m"] / 2) for r in json.loads((folder / "world.json").read_bytes())["roads"]]
        ways += [(p["id"], p["points"], 1.0) for p in json.loads((folder / "footpaths.json").read_bytes())["paths"]]
        for way, points, half in ways:
            for a, b in zip(points, points[1:]):
                for p, q in zip(line, line[1:]):
                    d = (b[0] - a[0]) * (q[1] - p[1]) - (b[1] - a[1]) * (q[0] - p[0])
                    if abs(d) < 1e-12:
                        continue
                    t = ((p[0] - a[0]) * (q[1] - p[1]) - (p[1] - a[1]) * (q[0] - p[0])) / d
                    s = ((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / d
                    if 0 <= t <= 1 and 0 <= s <= 1:
                        u = (q[:2] - p[:2]) / np.linalg.norm(q[:2] - p[:2])
                        out.append((way, a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]),
                                    p[2] + s * (q[2] - p[2]), u, half))
    return out


@pytest.mark.needs("game/world_data/london_p1")
def test_wall_opens_wherever_a_mapped_way_crosses_it(barracks):
    """No brick or stone from 0.3 m over the way to 4 m over the higher of the way and South Carriage Drive (the wall's coping
    follows the drive), across the way's width (a footpath taken as 2 m): the drives (447322474 through the park gate, 1561941733
    between the west blocks, 447322479 past the east block) and the Park Close footway (19851861)."""
    meshes, _, origin = barracks
    solid = glb_inspect.combine([m for m in meshes if m.name in ("Brick", "Stone")])
    tris = solid.vertices[solid.faces]
    crossings = wall_crossings()
    assert {w.split("/")[-1] for w, *_ in crossings} >= {"osm-447322474", "osm-1561941733", "osm-447322479", "osm-19851861"}
    for way, e, n, h, road, u, half in crossings:
        k = np.linspace(-(half - .05), half - .05, 17)
        probes = np.array([(e + u[0] * j - origin[0], 0, -(n + u[1] * j - origin[1])) for j in k])
        hits = glb_inspect._vertical_hits(probes, tris)[0]
        assert not np.any((hits > h + .3) & (hits < max(h, road) + 4.0)), (way, e, n)


THROUGH = (.6, 1.5, 2.4)    # the through-rays' heights over the drive: between the wall's foot and its coping (2.85)


def solid_along_wall(barracks, step=.05):
    """(e, solid?) along the wall's line every `step` m: solid where, at each height in THROUGH over the drive's height, a
    horizontal ray through the line (across it, 0.6 m either side) meets a face, or the point lies inside a closed solid (one more
    top face than bottom faces above it: a block's core). The 0.17 test took any face 0.3-2.9 m over the drive for wall, so a
    coping, the gate's beam or a plinth's top over a slot read as closed; the through-rays see under them."""
    meshes, whole, origin = barracks
    tris = whole.vertices[whole.faces]
    line = wall_line()
    pts = []
    for p, q in zip(line, line[1:]):
        steps = max(1, int(np.ceil(np.hypot(*(q[:2] - p[:2])) / step)))
        pts += [p + (q - p) * i / steps for i in range(steps)]
    pts = np.array([p for p in pts if 527231 < p[0] < 527573])
    def godot(p, z):
        return np.column_stack([p[:, 0] - origin[0], np.broadcast_to(z, len(p)), -(p[:, 1] - origin[1])])
    inside = np.zeros((len(pts), len(THROUGH)), bool)
    for i in range(0, len(pts), 400):
        y, up = glb_inspect._vertical_hits(godot(pts[i:i + 400], 0), tris)
        for k, z in enumerate(THROUGH):
            inside[i:i + 400, k] = np.where(y > pts[i:i + 400, 2:3] + z, up, 0).sum(1) > 0
    d = np.gradient(pts[:, :2], axis=0)
    across = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None] * .6
    solid = np.ones(len(pts), bool)
    for k, z in enumerate(THROUGH):
        h = pts[:, 2] + z
        solid &= inside[:, k] | glb_inspect._segment_hits(godot(pts[:, :2] - across, h), godot(pts[:, :2] + across, h), tris, each=True)
    return pts[:, 0], solid


@pytest.mark.needs("game/world_data/london_p1")
def test_wall_meets_the_blocks_and_the_gate_without_slots(barracks):
    """The wall's line is closed (wall, gate or building) everywhere but at the mapped ways that cross it: no slot where the wall
    meets a block or the gate's side panels (0.15: 1-2 m slots from the 2 m sampling and the 0.4 m footprint offset)."""
    e, solid = solid_along_wall(barracks)
    edges = np.flatnonzero(np.diff(solid.astype(int)))
    starts = [0] if not solid[0] else []
    opens = []
    for i in edges:
        if solid[i]:
            starts.append(i + 1)
        elif starts:
            opens.append((e[starts.pop()], e[i]))
    if starts:
        opens.append((e[starts.pop()], e[-1]))
    ways = [(ce, half) for _, ce, _, _, _, _, half in wall_crossings()]
    for a, b in opens:
        # an opening is a way's: it lies within the way plus 0.5 m each side (and a sample) of a crossing; the through-rays see
        # between the gate leaves' bars, so the drive's opening at the gate comes in pieces
        assert any(ce - half - .65 <= a and b <= ce + half + .65 for ce, half in ways), (round(a, 2), round(b, 2))
    for ce, half in ways:                                      # and every way's crossing on the wall's run is open somewhere
        assert not e[0] < ce < e[-1] or any(a - .1 <= ce + half and ce - half <= b + .1 for a, b in opens), ce


def test_low_blocks_have_ribbon_windows_and_pale_spandrels_between_wide_brick_piers(barracks):
    """Spence's low blocks (the photographs): wide brick piers, and between them window strips with pale concrete spandrels, not a
    full-height glazed core. A horizontal probe into the park face of OSM 633596101 at mid-bay finds the pale panels and bands 0.28 m
    in (proud of the glazing) and nothing but glass, 0.4 m in, at the windows; at a pier it finds brick on the face, top to bottom
    (wave G: 0.8 m piers and brick spandrels, M12's, made a brick box; the piers are now as wide as the strips, 1.7 m)."""
    meshes, _, origin = barracks
    brick = next(m for m in meshes if m.name == "Brick")
    glass = next(m for m in meshes if m.name == "Slate")                 # the glazing is in the Slate surface
    stone = next(m for m in meshes if m.name == "Stone")                 # the pale panels and concrete floor bands
    bt, gt, st = brick.vertices[brick.faces], glass.vertices[glass.faces], stone.vertices[stone.faces]
    a, b = np.array((527319.7, 179720.4)), np.array((527274.2, 179718.0))   # the north (park) face, east to west
    u = (b - a) / np.linalg.norm(b - a)
    out = np.array((-u[1], u[0])) * -1                                      # outward: north
    out = out if out[1] > 0 else -out
    bay = np.linalg.norm(b - a) / round(np.linalg.norm(b - a) / 3.4)
    def probe(at, z, depth, tris):
        s = np.array([[at[0] + out[0] - origin[0], z, -(at[1] + out[1] - origin[1])]])
        t = np.array([[at[0] - out[0] * depth - origin[0], z, -(at[1] - out[1] * depth - origin[1])]])
        return glb_inspect._segment_hits(s, t, tris)
    zs = np.arange(19.5, 28.9, .05)
    p = a + u * bay * 2.5                                                   # mid-bay, between the second and third piers
    kind = np.array(["panel" if probe(p, z, .28, st) else "glass" if probe(p, z, .4, gt) else "other" for z in zs])
    windows, run = [], []
    for z, k in zip(zs, [*kind, "end"]):
        if k == "glass":
            run.append(z)
        elif run:
            if run[0] > zs[0] and k != "end":                                # only windows bounded above and below
                windows.append(run[-1] - run[0])
            run = []
    assert len(windows) >= 2 and all(1.2 < w < 1.7 for w in windows), windows          # ribbon windows about 1.45 m tall
    assert (kind == "panel").mean() > .35, (kind == "panel").mean()                     # pale spandrels between the windows
    assert (kind == "glass").mean() < .55, (kind == "glass").mean()
    for k in (2, 3):                                                                    # the piers either side, 0.75 m off centre
        for side in (-.75, .75):
            assert all(probe(a + u * (bay * k + side), z, .05, bt) for z in zs[::10]), (k, side)


def test_wall_ends_at_the_barracks_east_block(barracks):
    """Nothing stands on the Park Close footway (OSM 19851861, the DSM at ground level there): the wall ends at 633596102."""
    meshes, _, origin = barracks
    for mesh in meshes:
        if mesh.name in ("Brick", "Stone"):
            e, n, _ = bng(mesh, origin)
            assert not np.any((e > 527598) & (e < 527612) & (n > 179748) & (n < 179762)), mesh.name
            assert e.max() < 527597, mesh.name


# Marble Arch (M11 refit, park_landmarks.marble): Historic England 1239534, the EA DSM (tile 527500_180500), OSM way 41772567.
MARBLE_AZIMUTH = math.radians(12.77)


def marble_point(x, y):
    """park_landmarks' local frame (x along the arch, y through it) in BNG."""
    c, s = math.cos(MARBLE_AZIMUTH), math.sin(MARBLE_AZIMUTH)
    return 527852.0 + x * c - y * s, 180968.0 + x * s + y * c


@pytest.fixture(scope="module")
def marble():
    return model("marble-arch")


def test_marble_arch_attic_at_its_lidar_height(marble):
    meshes, whole, origin = marble
    assert len(whole.faces) <= 25000                            # the London design's ceiling
    assert 40.3 < whole.vertices[:, 1].max() < 40.6              # DSM attic 40.45 m OD
    assert {m.name for m in meshes} <= {"Stone", "Iron", "Lantern glass"}


@pytest.mark.parametrize("x, crown", [(2.12, 36.10), (-3.31, 32.65), (7.54, 32.65)])
def test_marble_arch_openings_rise_to_their_measured_crowns(marble, x, crown):
    """Through each archway the first surface over the pavement is its soffit (the lanterns hang at y -0.75)."""
    _, whole, origin = marble
    tris = whole.vertices[whole.faces]
    e, n = marble_point(x, 1.5)
    hits = glb_inspect._vertical_hits(np.array([(e - origin[0], 0, -(n - origin[1]))]), tris)[0][0]
    hits = np.sort(hits[~np.isnan(hits)])
    assert abs(hits[hits > 28.0][0] - crown) < .15, hits[:4]


# Serpentine Bridge (M11 rebuild, route_landmarks.serpentine_bridge): OSM's five bridge ways, the EA DSM, Historic England 1217600.
BRIDGE_AZIMUTH = math.radians(64.9)


def bridge_point(x, y):
    """route_landmarks' bridge frame (x along the bridge to the north-north-east, y across to the west) in BNG."""
    c, s = math.cos(BRIDGE_AZIMUTH), math.sin(BRIDGE_AZIMUTH)
    return 526919.5 + x * c - y * s, 180172.8 + x * s + y * c


@pytest.fixture(scope="module")
def bridge():
    return model("serpentine-bridge")


def first_hits(mesh, origin, points, above):
    tris = mesh.vertices[mesh.faces]
    p = np.array([(e - origin[0], 0, -(n - origin[1])) for e, n in points])
    hits = glb_inspect._vertical_hits(p, tris)[0]
    return [np.sort(h[~np.isnan(h) & (h > above)]) for h in hits]


def test_bridge_parts_and_budget(bridge):
    meshes, whole, _ = bridge
    assert sorted(m.name for m in meshes) == ["Slate", "Stone"]   # stone, and the asphalt of its footways, cycleway and bridleway
    assert len(whole.faces) <= 27000


# The arches' axes along the deck: five equal segmental arches spanning the lake between the LiDAR banks (centred 3 m south of
# the origin, 14.68 m spans on a 16.58 m pitch), the dry (footway) arches on the banks, symmetric about the lake's centre (-3 +/-
# 47.85) as Rennie's bridge is: OSM's tunnel footways pass under the deck at -49.1 (186647531, on the south arch's jamb, 1.7 m off
# its axis: kept symmetric by realism, as route_landmarks.py records) and +44.85 (161784850).
RIVER_ARCHES = (-36.16, -19.58, -3.0, 13.58, 30.16)
DRY_ARCHES = (-50.85, 44.85)


@pytest.mark.parametrize("x", RIVER_ARCHES)
def test_five_segmental_arches_rise_to_their_crowns(bridge, x):
    """Under each river arch the first surface over the lake is the vault's crown, 18.3 m OD; beside it the vault is lower."""
    _, whole, origin = bridge
    crown, side = first_hits(whole, origin, [bridge_point(x, -3), bridge_point(x + 4.5, -3)], 15.0)
    assert abs(crown[0] - 18.3) < .05, crown[:3]
    assert 16.0 < side[0] < 17.5, side[:3]                       # segmental: radius 10.74 m, centre 7.56 m OD


@pytest.mark.parametrize("x", DRY_ARCHES)
def test_dry_arches_at_each_end(bridge, x):
    """Semicircular, 3.4 m across, springing at 16.45: 2.0-2.5 m over the DTM under them (15.5-16.5 m OD), as g-terrain leaves
    the ground under the deck."""
    _, whole, origin = bridge
    (crown,) = first_hits(whole, origin, [bridge_point(x, -3)], 14.0)
    assert abs(crown[0] - 18.15) < .05, crown[:3]


def bridge_xy(vertices, origin):
    """Godot-frame vertices of the bridge GLB in route_landmarks' bridge frame: x along the deck, y across (west +), h."""
    c, s = math.cos(BRIDGE_AZIMUTH), math.sin(BRIDGE_AZIMUTH)
    e, n = vertices[:, 0] + origin[0] - 526919.5, -vertices[:, 2] + origin[1] - 180172.8
    return e * c + n * s, -e * s + n * c, vertices[:, 1]


@pytest.mark.parametrize("face, side", [(-11.9, -1), (5.6, 1)])
def test_pilasters_flank_each_footway_arch_evenly(bridge, face, side):
    """HE 1217600: the footways are 'separated from others by projecting pilaster-buttresses'. Along each face, 0.1-0.5 m proud of
    it at 17.5 m OD (over the cutwaters, under the consoles), the buttresses are the only solid: the two nearest each footway arch
    stand at the same distance from its axis, close beside it, and are as wide as each other."""
    _, whole, origin = bridge
    tris = whole.vertices[whole.faces]
    xs = np.arange(-66, 60, .05)
    def at(y):
        return np.array([(e - origin[0], 17.5, -(n - origin[1])) for e, n in (bridge_point(x, y) for x in xs)])
    hit = glb_inspect._segment_hits(at(face + side * .5), at(face + side * .1), tris, each=True)
    edges = np.flatnonzero(np.diff(hit.astype(int)))
    runs = [(xs[a + 1], xs[b]) for a, b in zip(edges[::2], edges[1::2])]
    assert len(runs) == 4, runs                                    # a pair round each footway arch, nothing else proud there
    for cx in DRY_ARCHES:
        left = max((r for r in runs if r[1] < cx), key=lambda r: r[1])
        right = min((r for r in runs if r[0] > cx), key=lambda r: r[0])
        near = cx - left[1], right[0] - cx
        assert abs(near[0] - near[1]) < .1 and max(near) < 1.7 + 1.5, (cx, left, right)
        assert abs((left[1] - left[0]) - (right[1] - right[0])) < .1, (cx, left, right)


# OSM's five bridge ways (data/raw/osm_london_p1.json: bridge=yes) end at these x along the deck, south and north.
OSM_BRIDGE_ENDS = {"161783490 carriageway": (-56.19, 49.77), "174625711 footway": (-55.59, 49.81),
                   "574792157 cycleway": (-55.84, 50.24), "419720394 bridleway": (-55.95, 50.01), "161783987 footway": (-55.49, 49.51)}


def test_deck_ends_within_a_metre_of_the_osm_bridge_ways(bridge):
    """The deck's ends (the console cornice, 0.3 m proud of the faces, runs 0.15 m past each) against each OSM bridge way's ends;
    the walled approaches beyond carry the ways on to the banks."""
    _, whole, origin = bridge
    x, y, h = bridge_xy(whole.vertices, origin)
    cornice = (h > 18.85) & (h < 19.17) & ((y > 5.78) | (y < -12.08))   # its box corners at 18.86 and 19.16
    ends = x[cornice].min() + .15, x[cornice].max() - .15
    for way, osm in OSM_BRIDGE_ENDS.items():
        assert abs(ends[0] - osm[0]) < 1 and abs(ends[1] - osm[1]) < 1, (way, ends, osm)


def water_rings(keys=("1053_360", "1053_359", "1054_360")):
    rings = []
    for key in keys:
        folder = DATA / "chunks" / key
        if folder.exists():
            rings += [np.array(w["polygon"]) for w in json.loads((folder / "world.json").read_bytes())["water"]]
    return rings


def in_ring(ring, e, n):
    x0, y0, x1, y1 = ring[:, 0], ring[:, 1], np.roll(ring[:, 0], -1), np.roll(ring[:, 1], -1)
    cross = (y0 > n) != (y1 > n)
    return bool(np.sum(cross & (e < x0 + (x1 - x0) * (n - y0) / np.where(y1 == y0, 1, y1 - y0))) % 2)


@pytest.mark.needs("game/world_data/london_p1")
@pytest.mark.parametrize("x", DRY_ARCHES)
def test_dry_arches_stand_on_the_banks(x):
    """No game water (the OSM lake, which the LiDAR's banks confirm) reaches under a footway arch, face to face."""
    rings = water_rings()
    assert rings
    for dx in np.linspace(-1.7, 1.7, 7):
        for y in np.linspace(-11.9, 5.6, 8):
            e, n = bridge_point(x + dx, y)
            assert not any(in_ring(r, e, n) for r in rings), (x + dx, y)


@pytest.mark.needs("game/world_data/london_p1")
@pytest.mark.parametrize("x", [RIVER_ARCHES[0] - 7.0, RIVER_ARCHES[-1] + 7.0])
def test_end_arches_span_the_water_to_the_banks(x):
    """The lake runs under the outer river arches up to their springings: the abutments meet the banks (0.15's arches stopped
    9 m short of the south bank)."""
    rings = water_rings()
    for y in (-11.5, -3.0, 5.2):
        assert any(in_ring(r, *bridge_point(x, y)) for r in rings), (x, y)


def test_deck_spans_the_mapped_ways(bridge):
    """The faces stand where the DSM ends the deck, outside the five OSM ways (west footway +3.9 ... east footway -11.4)."""
    _, whole, origin = bridge
    c, s = math.cos(BRIDGE_AZIMUTH), math.sin(BRIDGE_AZIMUTH)
    e, n = whole.vertices[:, 0], -whole.vertices[:, 2]
    y = -e * s + n * c + (origin[0] - 526919.5) * -s + (origin[1] - 180172.8) * c
    deck = whole.vertices[:, 1] > 19.4                            # the balustrade
    assert -12.0 < y[deck].min() < -11.8 and 5.5 < y[deck].max() < 5.7
    road = first_hits(whole, origin, [bridge_point(x, 0) for x in (-30, 0, 30)], 19.0)
    assert all(abs(h[0] - 19.33) < .01 for h in road)              # under the game's road ribbon (19.29 + its lift)


# The Serpentine Lido (hyde_west.lido): OSM way 27186053, the EA DSM (tile 527000_179500).
LIDO_P0, LIDO_U, LIDO_N = (527118.6, 180010.3), (0.98864, -0.15027), (0.15027, 0.98864)


def lido_point(s, t):
    """hyde_west's lido frame: s along the lake front from the OSM north-west corner, t north."""
    return LIDO_P0[0] + s * LIDO_U[0] + t * LIDO_N[0], LIDO_P0[1] + s * LIDO_U[1] + t * LIDO_N[1]


@pytest.fixture(scope="module")
def lido():
    return model("serpentine-lido")


def test_lido_is_one_asset_in_three_materials(lido):
    meshes, whole, _ = lido
    assert sorted(m.name for m in meshes) == ["Brick", "Slate", "Stone"]
    assert len(whole.faces) <= 50000
    assert 23.8 < whole.vertices[:, 1].max() < 24.8               # the clock cupola (DSM 23.9 m OD) and its vane


@pytest.mark.parametrize("where, s, t, dsm, tol", [
    ("pavilion ridge", 6.0, -4.6, 21.7, .4),       # DSM 21.5-22 along the ridge
    ("pavilion eaves over the loggia", 12.0, .2, 19.6, .3),
    ("low range", 10.0, -12.0, 18.85, .25),        # DSM 18.5-19.0
    ("west wing", -7.0, -11.0, 18.85, .25),
    ("east wing", 45.0, -17.0, 19.2, .2),          # DSM 18.6-19.2, level with the slope behind
])
def test_lido_roofs_at_their_dsm_heights(lido, where, s, t, dsm, tol):
    _, whole, origin = lido
    roof = tops(whole, origin, [lido_point(s, t)])[0]
    assert abs(roof - dsm) < tol, (where, roof)


def test_lido_brick_stands_on_its_osm_footprint(lido):
    meshes, _, origin = lido
    brick = next(m for m in meshes if m.name == "Brick")
    e, n, _ = bng(brick, origin)
    s = (e - LIDO_P0[0]) * LIDO_U[0] + (n - LIDO_P0[1]) * LIDO_U[1]
    t = (e - LIDO_P0[0]) * LIDO_N[0] + (n - LIDO_P0[1]) * LIDO_N[1]
    assert -12.0 < s.min() < -11.7 and 56.2 < s.max() < 56.5      # OSM: s -11.9 ... 56.38
    assert -23.6 < t.min() < -23.3 and t.max() < .05                # OSM: t -23.44 ... 0 (the lake front)


def test_lido_deck_stands_over_the_waters_edge(lido):
    _, whole, origin = lido
    deck = tops(whole, origin, [lido_point(s, 10.0) for s in (0, 20, 40)])
    assert np.all(np.abs(deck - 15.72) < .01), deck                 # 0.74 m over the lake (14.98)



def across(origin, s, t0, t1, h):
    """Horizontal segments at height h across the lido frame's t from t0 to t1 at each s, as Godot-frame (starts, ends)."""
    def godot(t):
        e, n = lido_point(np.asarray(s), t)
        return np.column_stack([e - origin[0], np.full(len(e), h), -(n - origin[1])])
    return godot(t0), godot(t1)


def test_cafe_front_is_a_colonnade_before_a_recessed_wall(lido):
    """The east wing's cafe front (photographs, look only): white Tuscan columns between brick end piers before a brick wall 1.5 m
    back with French doors and windows, under a white entablature (0.17 had pilasters on the brick's face, a workaround from before
    pads.py levelled the terrace)."""
    _, whole, origin = lido
    tris = whole.vertices[whole.faces]
    s = np.arange(38.0, 52.0, .05)
    hit = glb_inspect._segment_hits(*across(origin, s, -10.6, -11.5, 17.3), tris, each=True)
    assert hit[s < 38.9].all() and hit[s > 51.3].all()                        # the brick end piers
    inner = s[(s > 39.05) & (s < 51.15)]
    shafts = np.split(inner[hit[(s > 39.05) & (s < 51.15)]], np.flatnonzero(np.diff(inner[hit[(s > 39.05) & (s < 51.15)]]) > .06) + 1)
    assert len(shafts) == 5 and all(.15 < b[-1] - b[0] < .4 for b in shafts), [(b[0], b[-1]) for b in shafts]
    bays = np.array([39.0 + 12.2 * (k + .5) / 6 for k in range(6)])
    assert not glb_inspect._segment_hits(*across(origin, bays, -11.5, -12.25, 17.3), tris, each=True).any()   # open loggia
    assert glb_inspect._segment_hits(*across(origin, bays, -12.25, -12.7, 17.3), tris, each=True).all()        # the wall behind

# The Joy of Life Fountain (hyde_west.joy_of_life): OSM way 554688834, the EA DSM (tile 528000_180000).
JOY = (528076.5, 180452.6)


@pytest.fixture(scope="module")
def joy():
    return model("joy-of-life-fountain")


def test_joy_is_stone_water_and_plain_jets(joy):
    """The 1963 bronze group is in copyright (Huxley-Jones, d. 1968) and omitted: no bronze, the central jet is the top."""
    meshes, whole, _ = joy
    assert sorted(m.name for m in meshes) == ["Fountain spray", "Stone", "Water"]
    assert len(whole.faces) <= 20000
    assert 29.1 < whole.vertices[:, 1].max() < 29.3               # the central jet, 2 m over the bowl's water


@pytest.mark.parametrize("where, r, dsm, tol", [
    ("outer coping", 8.3, 26.86, .05),             # DSM 26.8-26.9
    ("inner bowl rim", 4.87, 27.3, .03),           # DSM 27.3
    ("inner bowl water", 3.5, 27.2, .01),          # 0.1 m under the rim
])
def test_joy_kerbs_at_their_dsm_heights(joy, where, r, dsm, tol):
    _, whole, origin = joy
    pts = [(JOY[0] + r * math.cos(a), JOY[1] + r * math.sin(a)) for a in (.3, 2.0, 3.4, 5.0)]   # between the jets
    assert np.all(np.abs(tops(whole, origin, pts) - dsm) < tol), where


# Cumberland Gate Lodge (hyde_west.lodge): OSM way 186635648, the EA DSM (tile 527500_180500).
LODGE_C, LODGE_U, LODGE_V = (527674.72, 180885.77), (0.9824, 0.1870), (-0.1887, 0.9820)


def lodge_point(s, t):
    return LODGE_C[0] + s * LODGE_U[0] + t * LODGE_V[0], LODGE_C[1] + s * LODGE_U[1] + t * LODGE_V[1]


@pytest.fixture(scope="module")
def lodge():
    return model("cumberland-gate-lodge")


def test_lodge_is_stucco_and_slate(lodge):
    meshes, whole, _ = lodge
    assert sorted(m.name for m in meshes) == ["Slate", "Stone"]
    assert len(whole.faces) <= 20000
    assert 31.9 < whole.vertices[:, 1].max() < 32.2               # the chimneys (DSM 31.9-32.1)


@pytest.mark.parametrize("where, s, t, dsm, tol", [
    ("centre parapet", 3.3, 0.0, 30.5, .05),       # DSM 30.5
    ("north end", 0.0, 5.0, 27.3, .05),            # DSM 27.3
    ("south end", 0.0, -5.0, 27.3, .05),
])
def test_lodge_roofs_at_their_dsm_heights(lodge, where, s, t, dsm, tol):
    _, whole, origin = lodge
    assert abs(tops(whole, origin, [lodge_point(s, t)])[0] - dsm) < tol, where


def test_lodge_walls_on_their_osm_footprint(lodge):
    meshes, _, origin = lodge
    e, n, _ = bng(next(m for m in meshes if m.name == "Stone"), origin)
    s = (e - LODGE_C[0]) * LODGE_U[0] + (n - LODGE_C[1]) * LODGE_U[1]
    t = (e - LODGE_C[0]) * LODGE_V[0] + (n - LODGE_C[1]) * LODGE_V[1]
    assert 3.4 < s.max() < 3.75 and -3.75 < s.min() < -3.4         # OSM 6.9 m across (plus the cornice)
    assert 6.2 < t.max() < 6.5 and -6.5 < t.min() < -6.2           # OSM 12.4 m long
