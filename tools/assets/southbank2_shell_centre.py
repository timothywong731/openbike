"""The Shell Centre tower, Belvedere Road, South Bank (Sir Howard Robertson of Easton & Robertson, 1957-62; not listed as far as
found): a 27-storey, 107 m slab faced in Portland stone, pierced by a close grid of upright bronze-framed windows.

python tools/assets/build_assets.py southbank2_shell_centre

Survey (lm164_southbank2_survey.json, OSM way 46250966). The plan is built in the tower's own grid, turned 17.4 degrees clockwise
from east (u across the slab, v along it), where every OSM edge runs. EA LiDAR DSM on a 1.5 m grid in that frame (the ground round
it 4.1 m OD):
- the slab (u -14.5..8.9, v -18.5..21, with a service bay out to u 11.3 between v -18.5 and -1.5) to its parapet at 106.5;
- its two end bays (north v 21..25.7, south v -25.8..-18.5 over u -14.5..3) lower, at 99.4;
- a stone plant storey set in about 2 m from the parapet at 108.5-109.5, and a top plant room over the middle at 111.2 (DSM 111.4);
- a low link on the east side (u 8.9..16.5) at 13.6; the outline's south-east corner (u 3..11.2, v -25.8..-18.5) is open ground,
  so only the stone plinth stands there.
Storey heights (3.6 m), the window pitch (1.75 m), the stone tones and the bronze-dark glass are stylised
(content/landmarks/SOURCES.md). The windows are recessed panes between flush stone piers and slightly proud floor bands. No
lettering, no logo.

Lane rule: everything stands on or inside the OSM outline; only the floor bands and copings, from 11 m OD (7 m over the ground),
stand 0.06 m proud of the walls.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import area, at, offset, run, stack, turn

NAME = "shell-centre"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"sc-stone": "d6c9b0", "sc-pier": "e0d4bc", "sc-band": "cbbda4", "sc-roof": "a39c92", "sc-plant": "c9bca4",
           "sc-glass": "3a3c42"}
SURVEY = json.loads((Path(__file__).resolve().parent / "lm164_southbank2_survey.json").read_text(encoding="utf-8"))
UV = turn(-17.4)
STONE, PIER, BAND, ROOF, GLASS = ("sc-stone", False), ("sc-pier", False), ("sc-band", False), ("sc-roof", False), ("sc-glass", True)
STOREY, FIRST = 3.6, 11.0     # floor to floor; the first floor band's top, m OD
PITCH, WIDTH, DEPTH = 1.75, .62, .5   # the window piers: centre to centre, wide, deep
# (u, v) polygons, CCW, and their parapet tops (m OD)
LOWER = [(-14.5, -25.8), (3.0, -25.8), (3.0, -18.5), (11.3, -18.5), (11.3, -1.5), (8.9, -1.5), (8.9, 25.65), (-14.5, 25.65)]
UPPER = [(-14.5, -18.5), (11.3, -18.5), (11.3, -1.5), (8.9, -1.5), (8.9, 21.0), (-14.5, 21.0)]
LINK = [(8.7, -18.535), (16.42, -18.535), (16.42, .36), (13.98, .36), (13.98, 21.0), (8.7, 21.0)]
END, PARAPET, LINK_TOP = 99.4, 106.5, 13.6
PLANT = ([(-12.5, -16.3), (6.6, -16.3), (6.6, 18.8), (-12.5, 18.8)], 109.2)
CROWN = ([(-8.5, -9.0), (2.5, -9.0), (2.5, 10.0), (-8.5, 10.0)], 111.2)


def box(m, pts, z0, z1, finish, cap=None):
    stack(m, [at(pts, z0), at(pts, z1)], [finish], cap or finish, cap or finish)


def piers(m, ring, z0, z1):
    """Flush stone piers every PITCH along each wall, none within 0.9 m of a corner; a stone block closes each convex corner."""
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        inward = (-d[1], d[0])
        usable = length - 1.8 - WIDTH
        if usable < PITCH * .5:
            continue
        n = int(usable // PITCH) + 1
        p = lambda u, w: (a[0] + d[0] * u + inward[0] * w, a[1] + d[1] * u + inward[1] * w)
        for k in range(n):
            c = .9 + WIDTH / 2 + (usable - (n - 1) * PITCH) / 2 + k * PITCH
            box(m, [p(c - WIDTH / 2, 0), p(c + WIDTH / 2, 0), p(c + WIDTH / 2, DEPTH), p(c - WIDTH / 2, DEPTH)], z0, z1, PIER)
    for i, q in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        if (q[0] - a[0]) * (b[1] - q[1]) - (q[1] - a[1]) * (b[0] - q[0]) <= 0:
            continue
        da, db = math.dist(a, q), math.dist(q, b)
        back = (q[0] - (q[0] - a[0]) / da * .9, q[1] - (q[1] - a[1]) / da * .9)
        on = (q[0] + (b[0] - q[0]) / db * .9, q[1] + (b[1] - q[1]) / db * .9)
        box(m, [back, q, on, offset([a, q, b], .8)[1]], z0 + .011, z1 - .013, STONE)


def block(m, ring, z0, z1, first=FIRST):
    """A stone-faced block: a glazed core set 0.4 m in, piers on the ring, a proud band under each floor, a coping and a roof."""
    box(m, offset(ring, .4), z0, z1 - .2, GLASS, ROOF)
    piers(m, ring, z0 + .007, z1 - .9)
    proud = offset(ring, -.06)
    z = first
    while z < z1 - 2.0:
        box(m, proud, z - 1.4, z, BAND)
        z += STOREY
    stack(m, [at(proud, z1 - 1.0), at(proud, z1)], [STONE], BAND, ROOF)


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    uv = lambda poly: [UV(u, v) for u, v in poly]
    outline = [tuple(q) for q in p["outline"]]
    assert area(outline) > 0
    box(m, offset(outline, .08), foot - .02, p["ground_min"] + .4, STONE, ("sc-band", False))   # the stone plinth
    block(m, uv(LINK), foot + .013, LINK_TOP, first=8.4)
    block(m, uv(LOWER), foot, END)
    block(m, offset(uv(UPPER), .02), END - .6, PARAPET, first=END + 3.6)
    for (poly, top), z0 in zip((PLANT, CROWN), (PARAPET - .5, PLANT[1] - .7)):
        ring = uv(poly)
        box(m, ring, z0, top - .5, ("sc-plant", False), ROOF)
        stack(m, [at(offset(ring, -.06), top - .5), at(offset(ring, -.06), top)], [STONE], BAND, ROOF)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE, survey=SURVEY)
