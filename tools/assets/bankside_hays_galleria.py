"""Hay's Galleria, the former Hay's Wharf and dock (W Snooke and H Stock, 1851-57, rebuilt 1861; the dock filled and roofed as a
glazed galleria in the 1980s; OSM way 27051948). Historic England list entry 1385450, "Hays Galleria", grade II.

python tools/assets/build_assets.py bankside_hays_galleria

Survey (lm163_bankside_survey.json "hays-galleria", bearing 213.0: +y faces south-south-west, to Counter Street and Tooley Street and
the tower-bridge ride; -y is the river). The OSM way is the whole U of warehouses round the former dock. The EA LiDAR DSM (3 m grid, m
OD; the ground at 3.1-4.6) gives the parts: the west and east ranges (x < -10, x > 10) and the Counter Street range (y > 45) with
their roofs at 28-32; between the ranges, over x -10..10 from the river to Counter Street, the barrel vault, springing at about 27.3
and rising to 33.4 at x 0 (the DSM top, 33.9, is its crown); the atrium opens to the river under the vault's end, where the way's
edge runs from (-1.0, -51.2) to (13.2, -46.3) and the DSM falls to the ground. The list entry gives the rest: a U-plan of stock brick
warehouses with artificial stone dressings round the filled dock, the river ends rebuilt; round-headed ground-floor arches,
segmental-headed first-floor windows, round-headed second-floor windows under stone archivolts; the Counter Street block with a
stone entablature and a pediment over its centre. The storey heights, the window pitch, the vault's rib pitch and colours are
stylised; the C20 roof extensions are kept as flat roofs behind a parapet. No lettering.

Lane rule: everything stands inside the OSM way but the parapet copings, 0.12 m out at the roofs (over 29 m).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bankside import GLASS, feat, grow, plinth, run, section, window   # noqa: E402
from city_landmarks import clip, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "hays-galleria"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"hg-brick": "d6ad6c", "hg-stone": "e3d8c2", "hg-vault": "a9bcc4", "hg-rib": "dedcd5", "hg-roof": "8d8582"}
BRICK, STONE, VAULT, RIB, ROOF = FINISH
VX, SPRING, APEX = 10.3, 27.3, 33.5     # the vault's half span, springing and crown (m OD)
Y0, Y1 = -47.0, 45.0                    # the vault's river end (inside the way at x 10.3) and the Counter Street range's wall
TOP, S_TOP = 30.2, 30.8                 # the side ranges' parapet and the Counter Street range's
MOUTH = ((-1.024, -51.243), (13.223, -46.267))   # the way's edge under the vault's river end: the atrium's glazed mouth
# the storeys: (kind, width, sill, head) from the ground-floor arches to the top floor
STOREYS = [("round", 2.4, 4.9, 9.6), ("square", 1.5, 11.0, 14.6), ("round", 1.5, 16.0, 20.4), ("square", 1.4, 21.8, 25.6)]


def clean(ring):
    """A clipped ring without repeated points."""
    out = []
    for p in ring:
        if not out or math.dist(p, out[-1]) > .02:
            out.append(p)
    return out if math.dist(out[0], out[-1]) > .02 else out[:-1]


def arc(r, dz, n=10, z0=SPRING):
    """The vault's section from x -r to r: a half ellipse rising dz over z0."""
    return [(-r * math.cos(math.pi * i / n), z0 + dz * math.sin(math.pi * i / n)) for i in range(n + 1)]


def fronts(m, ring):
    """Windows along every wall of the way but the atrium's mouth, a bay every 5.6 m (6.4 m on the long side walls)."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        if L < 4 or {a, b} == set(MOUTH):
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        ang = math.atan2(-d[0], d[1])
        n = max(1, int(L / (6.4 if abs(d[1]) > abs(d[0]) else 5.6)))
        for j in range(n):
            t = L * (j + .5) / n
            o = (a[0] + d[0] * t, a[1] + d[1] * t)
            for k, (kind, w, z0, z1) in enumerate(STOREYS):
                window(m, o, ang, w, z0, z1, kind, STONE, fw=.18 if k else .22, proud=.1, depth=.12, n=2, sill=k == 1)


def build(p):
    m = KitMesh()
    ring = [tuple(q) for q in p["outline"]]
    # the U of warehouses: brick to the vault's springing over the whole way, a stone base course and a stone cornice
    plinth(m, ring, p["ground_min"] - .3, SPRING, BRICK)
    plinth(m, grow(ring, .06), p["ground_min"] - .25, p["ground"] + .5, STONE)
    plinth(m, grow(ring, .2), 26.9, 27.5, STONE)
    fronts(m, ring)
    # the ranges over the springing: west, east and Counter Street, each with its parapet coping
    west = clean(clip(ring, lambda q: -VX - q[0]))
    east = clean(clip(ring, lambda q: q[0] - VX))
    south = clean(clip(clip(clip(ring, lambda q: q[1] - 45.0), lambda q: q[0] + VX), lambda q: VX - q[0]))
    for part, top in ((west, TOP), (east, TOP), (south, S_TOP)):
        plinth(m, grow(part, -.03), SPRING - .2, top, BRICK)
        plinth(m, grow(part, .12), top - .3, top + .15, ROOF)
    # the Counter Street front's stone entablature and the pediment over its centre (the wall runs (36.6, 59.3)-(-29.7, 60.0))
    a, b = (36.557, 59.348), (-29.713, 59.98)
    ang = math.atan2(-(b[0] - a[0]), b[1] - a[1])
    yw = lambda x: a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    feat(m, (0.0, yw(0.0)), ang, [(-8.5, 28.4), (8.5, 28.4), (8.5, 29.6), (-8.5, 29.6)], -.4, .3, STONE)
    feat(m, (0.0, yw(0.0)), ang, [(-8.0, 29.55), (8.0, 29.55), (0.0, 33.0)], -.5, .2, STONE)
    # the glazed barrel vault over the former dock, its ribs every 4.6 m, and the glazed screen in the atrium's mouth
    sec = arc(VX, APEX - SPRING)
    solid(m, [[(x, Y0, z) for x, z in sec], [(x, Y1, z) for x, z in sec]], VAULT, True)
    outer, inner = arc(VX + .18, APEX - SPRING + .13, 10, SPRING + .05), arc(VX - .02, APEX - SPRING - .11, 10, SPRING + .05)
    rib = outer + inner[::-1]
    n = int((Y1 - Y0) / 4.6)
    for k in range(n + 1):
        y = Y0 + .25 + (Y1 - Y0 - .5) * k / n
        section(m, rib, y - .15, y + .15, lambda u, z, v: (u, v, z), RIB)
    (ax, ay), (bx, by) = MOUTH
    window(m, ((ax + bx) / 2, (ay + by) / 2), math.atan2(-(bx - ax), by - ay), 13.0, p["ground"] + .3, 25.8, "square", STONE,
           fw=.35, proud=.15, depth=.6, lights=5, sill=False)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
