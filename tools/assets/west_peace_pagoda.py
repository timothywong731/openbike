"""The Peace Pagoda, Battersea Park (Nipponzan Myohoji, 1984-85), on the riverside walk. Not listed. No lettering.

python tools/assets/build_assets.py west_peace_pagoda

Survey (lm163_west_survey.json "peace-pagoda", OSM way 33887712, a 20-sided ring about 10 m in radius, run with
--route chelsea-bridge-palace). OSM maps it as a building way, as the Great Pagoda at Kew is (nine_landmarks.py), so it is sited the
same way: a heritage.json site and a NearbySite arm on the way. The EA LiDAR DSM on a 1.5-2 m grid gives the forms, over the 5.5 m
OD ground: a raised platform 2.2 m high (it runs a few metres past the OSM ring; only the ring is built), a body about 8.5 m in
radius standing to about 13.5 m, a dome over it whose crown is about 22.5 m, and a slender spire to the DSM top, 30.7 m (36.25 m
OD). From general knowledge of the pagoda (no photograph, Street View or 3D Tiles was used): white throughout, with a gilded
Buddha figure in a niche on each of the four faces and a gilded spire and finial. The figures are stylised: a lotus base, a seated
body, a head and a halo, built from lathed rings. Lane rule: everything stands inside the OSM ring.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west_kit import main, ring_solid   # noqa: E402

NAME = "peace-pagoda"
AZ = 0.0
G = 5.53                                   # survey ground_min, m OD
WH, SH, GILT, NICHE = "w-white", "c-portland-shade", "c-gilt", "w-niche"
DECK = G + 2.2                             # the platform
BODY_A = 8.2                               # the octagonal body's apothem
BODY_TOP, DOME_R, CROWN, TOP = G + 13.4, 8.0, G + 22.5, G + 30.7


def octagon(apothem):
    r = apothem / math.cos(math.pi / 8)
    return [(r * math.cos(math.pi / 8 + k * math.pi / 4), r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


def buddha(m, ang):
    """A niche on the body's face whose outward normal points at ang, and a seated gilt figure in it."""
    from civic import opening
    from city_landmarks import lathe
    c, s = math.cos(ang), math.sin(ang)
    start = len(m.verts)
    # the niche: a round-headed surround 1 m deep, its back a pale shade (built in civic.wall's frame: y negative is out)
    opening(m, 0, 0, DECK + 1.2, 3.4, 5.4, NICHE, 8, WH, 1.0)
    # the figure, in front of the niche's back (y -0.055), within its reveal: lotus base, crossed legs, body, head, halo
    y = -.6
    # (a seated figure is wider than deep: each lathed part is stretched along the face, the lap most, the head least)
    for levels, sides, wide in (([(DECK + 1.15, .5), (DECK + 1.5, .58), (DECK + 1.75, .45)], 12, 2.3),
                                ([(DECK + 1.7, .5), (DECK + 2.25, .55), (DECK + 2.45, .36)], 12, 2.1),
                                ([(DECK + 2.4, .32), (DECK + 2.9, .36), (DECK + 3.7, .28), (DECK + 3.95, .16)], 10, 1.9),
                                ([(DECK + 3.9, .1), (DECK + 4.05, .21), (DECK + 4.4, .23), (DECK + 4.65, .15), (DECK + 4.9, .04)], 10, 1.2)):
        fig = len(m.verts)
        lathe(m, 0, y, levels, GILT, sides)
        m.verts[fig:] = [(x * wide, y_, z) for x, y_, z in m.verts[fig:]]
    m.beam((0, -.03, DECK + 4.2), (0, -.11, DECK + 4.2), .75, GILT, 14)                                        # halo
    # into the plan: x along the face (left to right seen from outside), y negative out from the face at the apothem
    m.verts[start:] = [((BODY_A - y_) * c - x * s, (BODY_A - y_) * s + x * c, z) for x, y_, z in m.verts[start:]]


def build(m, p, ring):
    from city_landmarks import box, lathe
    base = p["ground_min"] - .3
    ring_solid(m, ring, base, DECK, WH, -.02)                                  # the platform, on the OSM ring
    ring_solid(m, ring, DECK - .3, DECK + .05, SH, -.12)                       # its coping, inset (no shared planes)
    # a low parapet round the platform's edge, open to the four points of the compass
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        bearing = math.degrees(math.atan2(mx, my)) % 90
        if bearing < 14 or bearing > 76:
            continue
        L = math.dist(a, b)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        r = math.hypot(mx, my)
        cx, cy = mx * (r - .35) / r, my * (r - .35) / r
        from city_landmarks import obox
        e = .01 * (k % 2)                                                     # neighbours' tops and feet 1 cm apart
        obox(m, cx, cy, L / 2 + .05, .12, DECK - .05 - e, DECK + .85 + e, ang, WH)
    # the body: an octagon whose four cardinal faces carry the niches
    from city_landmarks import prism
    prism(m, octagon(BODY_A), DECK - .1, BODY_TOP, WH)
    prism(m, octagon(BODY_A + .2), DECK - .2, DECK + .45, SH)                 # its plinth course
    prism(m, octagon(BODY_A + .35), BODY_TOP - .5, BODY_TOP + .25, SH)        # the cornice
    for k in range(4):
        buddha(m, k * math.pi / 2)
    # the dome, a little flattened, on a drum course; the square harmika; the gilt spire of rings and the finial
    lathe(m, 0, 0, [(BODY_TOP + .2, DOME_R + .2), (BODY_TOP + .65, DOME_R + .2), (BODY_TOP + .65, DOME_R)], SH, 16)
    dome = [(BODY_TOP + .6 + (CROWN - BODY_TOP - .6) * math.sin(math.radians(a)), DOME_R * math.cos(math.radians(a)))
            for a in (0, 15, 30, 45, 60, 72, 84)]
    lathe(m, 0, 0, dome + [(CROWN, .5)], WH, 16)
    box(m, -1.3, 1.3, -1.3, 1.3, CROWN - .5, CROWN + 1.1, WH)
    box(m, -1.55, 1.55, -1.55, 1.55, CROWN + 1.05, CROWN + 1.35, SH)
    levels = [(CROWN + 1.3, .75)]
    z, r = CROWN + 1.3, .75
    for k in range(7):                                                         # the spire's rings, narrowing
        levels += [(z + .12, r + .22), (z + .42, r + .22), (z + .52, r * .9)]
        z, r = z + .62, r * .9
    levels += [(z + .2, r * .6), (z + .9, r * .55), (TOP - 1.3, .55), (TOP - .85, .62), (TOP - .4, .35), (TOP, .04)]
    lathe(m, 0, 0, levels, GILT, 12)


if __name__ == "__main__":
    main(NAME, build, AZ)
