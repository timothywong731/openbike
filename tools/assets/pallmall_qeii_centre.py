"""The Queen Elizabeth II Centre, Broad Sanctuary (Powell Moya and Partners, built 1981-86; not listed; OSM way 8244903).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pallmall_qeii_centre.py

The government conference centre opposite Westminster Abbey: a grey concrete frame that steps back storey by storey towards Broad
Sanctuary and Storey's Gate, every floor a projecting slab edge over a glazed strip under a band of grey louvres, the bays between
square concrete piers, plant rooms and a lattice mast on the roof.

Built in the survey frame (u east, v north, -v facing Broad Sanctuary; the outline is square to the grid within 2 degrees; z metres
OD). The tiers are read off the EA 1 m DSM: the podium and lower floors over the whole outline to 17 m OD, then roofs at 24, 31.5,
36 and 39.6 stepping in from the south and east, plant rooms to 42.6 and the mast to the survey's 45.7. The ground is 2.7-3.8.
The west front keeps the outline's recess. The light well in the middle of the roof (25-28 on the DSM) is left out, since it can't
be seen from the street. Storey heights, bays and louvres are stylised, after the look-only Wikimedia Commons photographs "Queen
Elizabeth II Conference Centre 2008-11-19.jpg" and "2017 Queen Elizabeth II Centre.jpg". The name over the entrance is left off.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _pallmall_kit import band, box, edges, feat, normal, plinth, rect, run, to_uv, window   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "qeii-centre"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"qe-concrete": "c9c4b9", "qe-slab": "d8d3c8", "qe-louvre": "8e8d8a", "qe-roof": "7b7a7b", "qe-plant": "a19e98",
          "qe-dark": "3a3b3e"}
CONCRETE, SLAB, LOUVRE, ROOF, PLANT, DARK = FINISH
W0 = -28.3                                    # the west front, with the recess at -4.9..2.3
G = 3.8
PITCH = 7.2
# the tiers: east and south and north faces, the floor levels from the foot to the roof
TIERS = ((27.4, -29.6, 29.6, (G, 7.1, 10.4, 13.7, 17.0)),
         (24.5, -29.0, 29.6, (17.0, 20.5, 24.0)),
         (21.0, -25.5, 29.6, (24.0, 27.75, 31.5)),
         (15.0, -19.5, 29.3, (31.5, 36.0)),
         (12.0, -10.5, 28.0, (36.0, 39.6)))


def tier(u1, v0, v1):
    return [(W0, v0), (u1, v0), (u1, v1), (W0, v1), (W0, 2.3), (-24.8, 2.3), (-24.8, -4.9), (W0, -4.9)]


def along(p0, p1, t):
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], 0.0), p["ground_min"] - .3, G + .1, SLAB)
    for t, (u1, v0, v1, floors) in enumerate(TIERS):
        r = tier(u1, v0, v1)
        plinth(m, r, p["ground_min"] - .1 if t == 0 else floors[0] + .01, floors[-1], CONCRETE)
        for i, (p0, p1) in enumerate(edges(r)):
            j, ang = (i + t) % 2, normal(p0, p1)
            length = math.dist(p0, p1)
            n = max(1, round(length / PITCH))
            for f0, f1 in zip(floors, floors[1:]):
                if t or f0 > G:
                    band(m, p0, p1, f0 - .02 + .01 * j, f0 + .45 + .01 * j, -.1, .42 + .01 * j, SLAB, .4 + .01 * j)
                g1 = f0 + .45 + .5 * (f1 - f0 - .45)
                band(m, p0, p1, g1 + .01 * j, f1 - .02 + .01 * j, -.12, .2 + .01 * j, LOUVRE, .18 + .01 * j)
                if length > 3.0:
                    for k in range(n):
                        window(m, along(p0, p1, (k + .5) / n), ang, length / n - 1.1, f0 + .5, g1 - .05, "square", LOUVRE,
                               fw=.08, proud=.04, depth=.2, sill=False)
            for k in range(1, n):
                feat(m, along(p0, p1, k / n), ang, rect(-.35, .35, floors[0] + .02, floors[-1] + .3), -.15, .6, CONCRETE)
    # the roof, the plant rooms and the mast
    u1, v0, v1, floors = TIERS[-1]
    box(m, W0 + 1.0, u1 - 1.0, v0 + 1.0, v1 - 1.0, floors[-1] - .1, floors[-1] + .25, ROOF)
    box(m, -22.0, -6.0, 6.0, 18.0, floors[-1] + .2, 42.6, PLANT)
    box(m, -3.0, 8.0, 10.0, 22.0, floors[-1] + .2, 41.8, PLANT)
    for du, dv in ((-.55, -.55), (.55, -.55), (.55, .55), (-.55, .55)):
        box(m, -14.5 + du - .12, -14.5 + du + .12, -7.5 + dv - .12, -7.5 + dv + .12, floors[-1] + .2, 45.4, LOUVRE)
    for z in (41.5, 43.3, 45.0):
        box(m, -15.2, -13.8, -8.2, -6.8, z, z + .2, LOUVRE)
    # the entrance canopy on Broad Sanctuary
    band(m, (-12.0, -29.6), (12.0, -29.6), 7.62, 8.0, -.13, .9, DARK)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
