"""St Dunstan-in-the-East, St Dunstan's Hill and Idol Lane (Wren's tower and steeple 1695-1701; the body rebuilt by David Laing with
William Tite 1817-21, gutted in 1941 and laid out as a public garden in 1971; Historic England 1359173, Grade I; OSM way 142173262).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_dunstan_in_the_east.py

Wren's Gothic tower with its needle spire carried on four open flying arches, standing over the roofless shell of Laing's church.
The list entry (read on britishlistedbuildings.co.uk, which mirrors it) gives the composition: a large Portland stone tower in three
stages, diagonal buttresses climbing to octagonal corner turrets with large finials and smaller finials between, the stone spire on
open diagonal arches, rich west and south doorways, the north side partly hidden by a low building, the east side once inside the
church; Laing's body had buttresses, traceried windows and pinnacles, faced with Portland stone, and only its walls survive, the east
wall lowered to sill level in its central section. Wikipedia ("St Dunstan-in-the-East") gives the body as 115 by 65 feet and says only
the north and south walls remained after 1941.

Frame: the survey's (x east, y north, z metres OD; lm164_citychurches_survey.json), about the OSM tower outline's centroid.
- The tower stands where the EA 1 m LiDAR DSM shows it, a 6.6 m square at x -5.6..1.0, y -6.3..0.3, with its parapet at about 41-42
  m OD and the turret finials to about 48; the OSM outline (way 142173262, the block this model replaces) is skewed some 12 degrees
  and runs about 1 m east of it. The DSM's 53 m OD is the spire part-way up; the tip (58.5 m OD) is a guess.
- The low building north of the tower is the outline's north part, 22 m OD on the DSM.
- The shell is not a building in OSM: it stands in the church garden, OSM way 237519508 (leisure=garden), whose outline (GARDEN) is
  hard-coded below in this frame. Its north wall shows on the DSM at y about 7 (8-11 m high), the west wall of its south aisle near
  x 0.5 down to y about -13.5; with Wikipedia's 65 ft that fixes the walls' lines at y 6.8 and -13.3. The east wall (x 29) is 115 ft
  from the tower's west face, inside the garden and clear of the OSM trees by it. The south aisle's west wall stands at x 2.6, not
  the DSM's 0.5, to stay inside the garden's outline. Window count (five bays), sizes and heights (sills 15.2, heads 21.2, wall tops
  22.4 m OD), the buttresses and the stage heights of the tower are guessed from the composition above.
- Ground: the DTM falls from about 13 m OD inside the garden to 11.1 at its south-east and 11.3 at the tower's foot; every wall
  starts at 10.7-10.8 m OD.

No OSM tree trunk stands in a wall (the nearest, 1.6 m inside the north wall at x 16.3, and 1.9 m east of the east wall at y -6.1).
No lettering.

Lane rule: no rideable graph edge passes within 60 m. GUARD asserts every vertex below 2.3 m over the street stands inside the OSM
tower outline, the garden or the LiDAR tower square (with its corner buttresses), and that no graph edge comes within 3 m of one.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import door, run, window   # noqa: E402
from city_landmarks import box, lathe, obox, pointed, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-dunstan-in-the-east"
FINISH = {"dn-stone": "d6cab2", "dn-tower": "e2d7c1", "dn-dress": "cbbfa8", "dn-louvre": "4f4840", "dn-gilt": "d9a52a"}
STONE, TOWER, DRESS, LOUVRE, GILT = FINISH
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
SITE = (533150.6, 180721.1)
STREET = 11.1                         # the lowest ground under the walls (the garden's south-east)
Z0 = 10.8                             # the walls' foot
TX0, TX1, TY0, TY1 = -5.6, 1.0, -6.3, 0.3   # the tower (LiDAR)
TC = ((TX0 + TX1) / 2, (TY0 + TY1) / 2)
PARAPET, TIP = 41.9, 58.5
G = 12.6                              # the body's ground datum
SILL, SPRING, HEAD, TOP = G + 2.6, G + 7.0, G + 8.6, G + 9.8
BAYS = (5.0, 10.4, 15.8, 21.2, 26.6)  # window centres along the north and south walls
# OSM way 237519508 (the church garden), metres from SITE
GARDEN = [(-6.5, 2.5), (-6.4, 8.8), (-6.4, 9.9), (-5.9, 17.2), (-1.8, 20.2), (40.8, 8.7), (41.4, 6.8), (39.8, 3.9), (38.3, 0.7),
          (32.5, -12.8), (28.1, -19.4), (27.5, -20.7), (24.7, -24.4), (22.3, -27.1), (20.4, -28.9), (18.2, -30.5), (16.0, -31.6),
          (12.8, -32.7), (8.2, -32.9), (-1.2, -32.2), (0.8, -14.0), (0.9, -13.2), (2.1, -7.8), (-2.6, -6.6), (-2.8, -6.1),
          (-3.3, -6.0), (-4.5, -4.8), (-3.3, 0.6), (-2.3, 1.6)]
TOWER_SQ = [(TX0 - 1.3, TY0 - 1.3), (TX1 + 1.3, TY0 - 1.3), (TX1 + 1.3, TY1 + 1.3), (TX0 - 1.3, TY1 + 1.3)]


def at(axis, c):
    """A wall's point maker: along a, n off the wall's centre line c (axis 'x': the wall runs along x at y = c)."""
    return (lambda a, n, z: (a, c + n, z)) if axis == "x" else (lambda a, n, z: (c + n, a, z))


def sect(m, P, sec, n0, n1, color):
    solid(m, [[P(a, n0, z) for a, z in sec], [P(a, n1, z) for a, z in sec]], color)


def rect(a0, a1, z0, z1):
    return [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]


def arch_z(a, b, x):
    """The pointed head's height over the springing at x (the circle the soffit's facets are cut in)."""
    w, h = (b - a) / 2, HEAD - SPRING
    r = (w * w + h * h) / (2 * w)
    c = a + r if x <= (a + b) / 2 else b - r
    return math.sqrt(max(r * r - (x - c) ** 2, 0))


def wall(m, axis, c, t, a0, a1, k, windows, low=(), out=1, buttresses=()):
    """A shell wall from a0 to a1: the base course to the sill, piers, the open pointed windows (w wide at centre ac) with their
    Perpendicular mullions and transom and the spandrels over them, a coping; low: (b0, b1) stretches that stop at the sill. k
    staggers every level and thickness by a couple of centimetres, so no two walls share a plane where they meet."""
    P, d = at(axis, c), .017 * k
    h = t / 2
    sect(m, P, rect(a0, a1, Z0 - d, SILL + d), -h - .02, h + .02, STONE)
    holes = sorted([(ac - w / 2, ac + w / 2, w) for ac, w in windows] + [(b0, b1, None) for b0, b1 in low])
    edges = [a0 + .01] + [x for a, b, _ in holes for x in (a, b)] + [a1 - .01]
    runs, run0 = [], a0 - .03
    for (p0, p1), hole in zip(zip(edges[::2], edges[1::2]), holes + [None]):
        sect(m, P, rect(p0, p1, SILL - .05 + d, TOP + d), -h, h, STONE)
        if hole is None:
            continue
        a, b, w = hole
        if w is None:                 # the lowered stretch: the coping stops either side
            runs.append((run0, a + .03))
            run0 = b - .03
            continue
        zs, za = SPRING + d, HEAD + d
        sec = [(a - .02, zs), (a - .02, TOP - .03 + d), (b + .02, TOP - .03 + d), (b + .02, zs), (b, zs)]
        sec += list(reversed(pointed(a, b, zs, za, 4))) + [(a, zs)]
        sect(m, P, sec, -h + .02, h - .02, STONE)
        lights = 3 if w > 2.3 else 2
        for i in range(1, lights):
            x = a + w * i / lights
            sect(m, P, rect(x - .07, x + .07, SILL - .03 + d, zs + arch_z(a, b, x) + .04), -.12, .12, DRESS)
        sect(m, P, rect(a - .015, b + .015, zs - .07, zs + .05), -.11, .11, DRESS)
        for j in range(lights):       # each light's pointed head over the transom, a bar of tracery
            x0, x1 = a + w * j / lights, a + w * (j + 1) / lights
            arc = [(x0, zs + .03)] + pointed(x0, x1, zs + .03, zs + .03 + .75 * (x1 - x0), 3) + [(x1, zs + .03)]
            for (u0, z0), (u1, z1) in zip(arc, arc[1:]):
                m.beam(P(u0, 0, z0), P(u1, 0, z1), .05, DRESS, 4)
    runs.append((run0, a1 + .03))
    for r0, r1 in runs:
        sect(m, P, rect(r0, r1, TOP - .12 + d, TOP + .3 + d), -h - .06, h + .06, DRESS)
    for ab in buttresses:            # two stages, on the outer face
        sect(m, P, rect(ab - .4, ab + .4, Z0 - .01 - d, G + 4.4 + d), out * (h - .05), out * (h + .62), STONE)
        sect(m, P, rect(ab - .32, ab + .32, G + 4.2 + d, TOP - .7 + d), out * (h - .04), out * (h + .4), STONE)
        sect(m, P, rect(ab - .37, ab + .37, G + 4.3 + d, G + 4.55 + d), out * (h - .03), out * (h + .68), DRESS)


def pinnacle(m, x, y, z0, half, shaft, spire, color=DRESS):
    box(m, x - half, x + half, y - half, y + half, z0, z0 + shaft, color)
    lathe(m, x, y, [(z0 + shaft - .02, half * 1.3 * math.sqrt(2)), (z0 + shaft + spire, .03)], color, 4)


def body(m):
    """Laing's shell: the north and south walls, the east wall lowered in its middle, the aisles' west ends, angle buttresses and
    pinnacles at the east corners and the corner pinnacles over the west ends."""
    piers = [(a + b) / 2 for a, b in zip(BAYS, BAYS[1:])]
    wall(m, "x", 6.8, .70, 1.55, 29.3, 0, [(x, 2.6) for x in BAYS], out=1, buttresses=piers)
    wall(m, "x", -13.3, .72, 2.45, 29.3, 1, [(x, 2.6) for x in BAYS], out=-1, buttresses=piers)
    wall(m, "y", 29.0, .74, -13.5, 7.0, 2, [(-9.9, 2.4), (3.2, 2.4)], low=[(-6.4, -.4)])
    wall(m, "y", 2.6, .66, -13.45, -6.0, 3, [(-9.8, 1.8)])
    wall(m, "y", 1.75, .68, .05, 7.0, 4, [])
    for x, y, ang in ((29.0, 6.8, math.pi / 4), (29.0, -13.3, -math.pi / 4)):   # the east corners' angle buttresses
        c, s = math.cos(ang), math.sin(ang)
        obox(m, x + .55 * c, y + .55 * s, .6, .42, Z0 - .09, G + 4.6, ang, STONE)
        obox(m, x + .45 * c, y + .45 * s, .48, .34, G + 4.4, TOP - .4, ang, STONE)
    for x, y in ((29.0, 6.8), (29.0, -13.3), (2.6, -13.3), (1.75, 6.8)):
        pinnacle(m, x, y, TOP - .5, .47, 2.1, 1.9)


def tower(m):
    """Wren's tower: three stages with heavy string courses, diagonal buttresses to octagonal corner turrets with large finials,
    small finials between, the west and south doorways, belfry openings, and the needle spire on four open flying arches."""
    cx, cy = TC
    box(m, TX0, TX1, TY0, TY1, Z0 - .02, PARAPET - 1.3, TOWER)
    for z0, z1, p in ((G + 9.2, G + 9.65, .16), (G + 18.4, G + 18.95, .2), (PARAPET - 1.5, PARAPET - 1.05, .26)):
        box(m, TX0 - p, TX1 + p, TY0 - p, TY1 + p, z0, z1, DRESS)
    for x0, x1, y0, y1, k in ((TX0 - .02, TX1 + .02, TY0 - .02, TY0 + .3, 0), (TX0 - .02, TX1 + .02, TY1 - .3, TY1 + .02, 0),
                              (TX0 - .03, TX0 + .31, TY0 + .29, TY1 - .29, 1), (TX1 - .31, TX1 + .03, TY0 + .29, TY1 - .29, 1)):
        box(m, x0, x1, y0, y1, PARAPET - 1.1 - .02 * k, PARAPET - .02 * k, TOWER)          # the parapet
    corners = [(TX0, TY0, -3), (TX1, TY0, -1), (TX1, TY1, 1), (TX0, TY1, 3)]
    for x, y, q in corners:
        ang = q * math.pi / 4
        c, s = math.cos(ang), math.sin(ang)
        for off, along, across, z0, z1 in ((.5, .75, .52, Z0 - .04, G + 9.9), (.42, .6, .44, G + 9.6, G + 18.7),
                                           (.34, .47, .36, G + 18.47, PARAPET - 4.8)):
            obox(m, x + off * c, y + off * s, along, across, z0, z1, ang, TOWER)
        lathe(m, x, y, [(PARAPET - 5.0, .9), (PARAPET + 1.3, .9)], TOWER, 8)            # the turret
        lathe(m, x, y, [(PARAPET + 1.25, 1.05), (PARAPET + 1.55, 1.05)], DRESS, 8)
        lathe(m, x, y, [(PARAPET + 1.5, .72), (PARAPET + 6.1, .04)], DRESS, 8)          # its finial
        lathe(m, x, y, [(PARAPET + 4.6, .16), (PARAPET + 4.9, .2), (PARAPET + 5.2, .05)], DRESS, 6)
        # the flying arch, from the turret to the spire's stage
        p0 = (x - .3 * (x - cx) / 3.3, y - .3 * (y - cy) / 3.3, PARAPET + 1.0)
        p2 = (cx + .75 * (x - cx) / 3.3, cy + .75 * (y - cy) / 3.3, PARAPET + 5.0)
        p1 = (x + .5 * (cx - x), y + .5 * (cy - y), PARAPET + 3.8)
        m.beam(p0, p1, .18, DRESS, 4)
        m.beam(p1, p2, .18, DRESS, 4)
    for x, y in ((cx, TY0 + .15), (cx, TY1 - .15), (TX0 + .15, cy), (TX1 - .15, cy)):     # the small finials between
        pinnacle(m, x, y, PARAPET - .1, .28, .9, 1.9)
    # the spire's stage where the arches meet, the needle, its ball and vane
    lathe(m, cx, cy, [(PARAPET + 4.4, 1.2), (PARAPET + 6.0, 1.1)], TOWER, 8)
    lathe(m, cx, cy, [(PARAPET + 5.95, 1.32), (PARAPET + 6.25, 1.32)], DRESS, 8)
    lathe(m, cx, cy, [(PARAPET + 6.2, .95), (TIP, .03)], TOWER, 8)
    lathe(m, cx, cy, [(TIP - .25, .02), (TIP - .1, .2), (TIP + .2, .2), (TIP + .3, .02)], GILT, 6)
    m.beam((cx, cy, TIP + .25), (cx, cy, TIP + 1.3), .035, GILT, 4)
    m.beam((cx - .12, cy, TIP + 1.0), (cx + .6, cy, TIP + 1.0), .03, GILT, 4)
    # the doorways (west to Idol Lane, south to the garden), windows and the belfry openings
    door(m, (TX0, cy), W, 1.8, 11.5, 15.2, "pointed", DRESS)
    door(m, (cx, TY0), S, 1.8, 11.5, 15.2, "pointed", DRESS)
    faces = ((TX0, cy, W), (cx, TY0, S), (TX1, cy, E), (cx, TY1, N))
    for x, y, ang in faces[:3]:
        window(m, (x, y), ang, 1.1, G + 11.3, G + 15.8, "pointed", DRESS, fw=.18, proud=.1, depth=.15)
    for x, y, ang in faces:
        window(m, (x, y), ang, 1.7, G + 20.2, G + 26.4, "pointed", DRESS, fw=.2, proud=.12, depth=.25, pane=LOUVRE, lights=2)


def porch(m):
    """The low building on the tower's north side (the outline's north part)."""
    box(m, -1.2, 1.6, .25, 6.0, Z0 + .03, 22.2, TOWER)
    box(m, -1.32, 1.72, .27, 6.12, 21.9, 22.42, DRESS)
    window(m, (.2, 6.0), N, 1.2, 15.6, 19.6, "pointed", DRESS, fw=.18, proud=.1, depth=.15)


def inside(p, ring):
    x, y, hit = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def guard(m, p):
    """The lane rule: below 2.3 m over the street every vertex stands inside the tower's outline, the garden or the LiDAR tower
    square, and no rideable graph edge passes within 3 m of one."""
    rings = [[tuple(q) for q in p["outline"]], GARDEN, TOWER_SQ]
    low = [v for v in m.verts if v[2] < STREET + 2.3]
    bad = [v for v in low if not any(inside(v, r) for r in rings)]
    assert not bad, ("outside the outline and the garden below 2.3 m", len(bad), bad[:4])
    graph = json.loads((Path(__file__).resolve().parents[2] / "game/world_data/london_p1/graph.json").read_text(encoding="utf-8"))
    near = [[(q["e"] - SITE[0], q["n"] - SITE[1]) for q in e["points"]] for e in graph["edges"]
            if any(abs(q["e"] - SITE[0]) < 300 and abs(q["n"] - SITE[1]) < 300 for q in e["points"])]
    d = min((seg_dist(v, a, b) for line in near for a, b in zip(line, line[1:]) for v in low), default=math.inf)
    assert d > 3, ("a rideable road within 3 m", d)


def build(p):
    m = KitMesh()
    body(m)
    tower(m)
    porch(m)
    guard(m, p)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
