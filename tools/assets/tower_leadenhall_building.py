"""The Leadenhall Building, 122 Leadenhall Street, the "Cheesegrater" (Rogers Stirk Harbour + Partners, 2010-14; not listed; OSM way
309413981), from open data and published descriptions.

python tools/assets/build_assets.py tower_leadenhall_building

Survey (lm163_tower_survey.json "leadenhall-building", bearing 174.5: +y faces Leadenhall Street and the royal-exchange ride, to the
south). The OSM outline is square to a frame turned 3.77 degrees from the survey's, so the model is built in that frame (u across,
+u west; v north to south) and turned back: the floor plate's footprint is u -24.3..24.3 by v -17.7..27.6, and the service core,
a separate slim tower on the north side, u -21.5..21.4 by v -30.2..-21.0, joined to the plate by a bridge u -8.5..7.8. The EA LiDAR
was flown while the tower was being built: its DSM holds the north half of the frame topped out at 238.7 m OD (the DSM top, 224 m
over the 14.8-16.4 m street, as OSM's height of 224.5 m) and the rest at partial heights, so it gives the top and the ground (DTM)
but not the section. The section is from published descriptions: a 28 m high public space at the base under the office floors, a
sloping south face that leans back about 10 degrees so the floors grow shallower to the top (here from 44 m deep to 6 m), a
vertical north face, and the perimeter megaframe of braces and ties every seven storeys (28 m), with the lifts and stairs in the
separate north core. The brace pattern (chevrons on the sides, X-braces on the north and south faces), the floor bands every 4 m,
the mullion pitch, the glazed lobby enclosure and the core's lift shafts and plant are stylised. Colours: blue-grey glass, white
steel, grey core. No lettering.

Lane rule: the glass stands 0.6 m inside the outline and the megaframe on it; everything at street level stands inside the outline.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _tower import face, run, turn   # noqa: E402
from city_landmarks import box, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "leadenhall-building"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"lh-glass": "6f8796", "lh-band": "c6c9cd", "lh-frame": "e4e4e0", "lh-core": "9ea2a6", "lh-soffit": "b9bcbf",
          "lh-pave": "cfc3ab", "lh-lift": "7c94a3"}
GLASS, BAND, FRAME, CORE, SOFFIT, PAVE, LIFT = FINISH
TH = math.radians(-3.77)
U = 23.7                         # the glass's half width (the outline's 24.3, less 0.6 for the megaframe)
VN, VS0, VS1 = -17.1, 27.0, -11.0   # the north glass, and the south glass at the plate's foot and at the top
Z0, ZT = 43.0, 238.4             # the plate's underside (28 m over the street) and its roof
TIERS = [Z0 + 28 * k for k in range(7)] + [ZT]   # the megaframe's ties: every seven storeys, and the roof
FLOOR = 4.0
CORE_TOP = 232.0
# the street at the plate's corners (DTM, m OD): north-east, north-west, south-west, south-east
GROUND = {(-24.3, -17.7): 15.05, (24.3, -17.7): 14.99, (24.3, 27.6): 14.82, (-24.3, 27.6): 16.41}


def vs(z):
    """The south glass's v at height z."""
    return VS0 + (VS1 - VS0) * (z - Z0) / (ZT - Z0)


def south_normal():
    a = (VS0 - VS1) / (ZT - Z0)
    k = math.hypot(1, a)
    return (0.0, 1 / k, a / k)


def floors(m):
    """The office floors: a band at each slab and glass between, on all four faces; the underside and the roof."""
    zs = [Z0] + [Z0 + FLOOR * k for k in range(1, int((ZT - Z0) / FLOOR) + 1)]
    if ZT - zs[-1] > .5:
        zs.append(ZT)
    sn = south_normal()
    for za, zb in zip(zs, zs[1:]):
        zm = min(za + .7, zb)
        for lo, hi, color, sheen in ((za, zm, BAND, False), (zm, zb, GLASS, True)):
            if hi - lo < 1e-3:
                continue
            for s in (-1, 1):                                                          # east and west: trapezoids
                face(m, [(s * U, VN, lo), (s * U, vs(lo), lo), (s * U, vs(hi), hi), (s * U, VN, hi)], (s, 0, 0), color, sheen)
            face(m, [(-U, VN, lo), (U, VN, lo), (U, VN, hi), (-U, VN, hi)], (0, -1, 0), color, sheen)
            face(m, [(-U, vs(lo), lo), (U, vs(lo), lo), (U, vs(hi), hi), (-U, vs(hi), hi)], sn, color, sheen)
    face(m, [(-U, VN, Z0), (U, VN, Z0), (U, VS0, Z0), (-U, VS0, Z0)], (0, 0, -1), SOFFIT)
    face(m, [(-U, VN, ZT), (U, VN, ZT), (U, VS1, ZT), (-U, VS1, ZT)], (0, 0, 1), BAND)


def member(m, a, b, r, color=FRAME):
    m.beam(a, b, r, color, 4)


def megaframe(m, g):
    """The perimeter megaframe: corner columns, ties every 28 m, chevron braces on the sides and X-braces on the north and south
    faces, standing 0.3 m off the glass; and its legs through the 28 m public space down to the street."""
    sn = south_normal()
    off = lambda u, z, d=.3: (u, vs(z) + sn[1] * d, z + sn[2] * d)        # a point on the south face, d off the glass
    us = U + .15
    for s in (-1, 1):
        u = s * us
        member(m, (u, VN - .15, g - .4), (u, VN - .15, ZT + .1), .45)                    # the north corner column, to the street
        member(m, (u, VS0 + .15, g - .4), (u, VS0 + .15, Z0 + .3), .45)                  # the south leg through the public space
        member(m, off(u, Z0 - .2), off(u, ZT + .1), .45)                               # the raking south corner
        # the lobby's chevron, and one chevron in each tier above it
        member(m, (u, VN - .15, g + .2), (u, (VN + VS0) / 2, Z0 - .1), .4)
        member(m, (u, VS0 + .15, g + .2), (u, (VN + VS0) / 2 + .03, Z0 - .14), .4)
        for za, zb in zip(TIERS, TIERS[1:]):
            member(m, (u, VN - .15, za), (u, vs(za) + .15, za), .38)                    # the tie
            mid = (VN + vs(zb)) / 2
            member(m, (u, VN - .15, za + .2), (u, mid, zb - .2), .32)
            member(m, (u, vs(za) + .1, za + .2), (u, mid + .03, zb - .24), .32)   # not quite meeting its pair: no shared cap
        member(m, (u, VN - .15, ZT), (u, vs(ZT) + .15, ZT), .38)
    for za, zb in zip(TIERS, TIERS[1:]):                                               # the north and south faces
        member(m, (-us, VN - .15, za), (us, VN - .15, za), .38)
        member(m, off(-us, za), off(us, za), .32)
        for u0, u1 in ((-us, -.03), (.03, us)):                                         # the halves part 6 cm at the middle
            member(m, (u0, VN - .15, za + .2), (u1, VN - .15, zb - .2), .3)
            member(m, (u1, VN - .15, za + .2), (u0, VN - .15, zb - .2), .3)
            member(m, off(u0, za + .2), off(u1, zb - .2), .26)
            member(m, off(u1, za + .2), off(u0, zb - .2), .26)
    member(m, (-us, VN - .15, ZT), (us, VN - .15, ZT), .38)
    member(m, off(-us, ZT), off(us, ZT), .32)
    for k in range(1, 16):                                                             # the mullions: the south face's,
        u = -U + 2 * U * k / 16
        member(m, off(u, Z0, .12), off(u, ZT, .12), .08, BAND)
        member(m, (u, VN - .12, Z0), (u, VN - .12, ZT), .08, BAND)                      # the north face's
    for k in range(1, 12):                                                             # and the sides', up to the slope
        v = VN + (VS0 - VN) * k / 12
        top = min(Z0 + (VS0 - v) / (VS0 - VS1) * (ZT - Z0), ZT) - .3
        for s in (-1, 1):
            member(m, (s * (U + .12), v, Z0), (s * (U + .12), v, top), .08, BAND)


def base(m, p):
    """The street under the plate (paved to the DTM at each corner), the glazed lobby in its north half, the core and the bridge."""
    lo = p["ground_min"] - .3
    ring = list(GROUND)
    solid(m, [[(u, v, lo) for u, v in ring], [(u, v, GROUND[(u, v)] + .04) for u, v in ring]], PAVE)
    g = min(GROUND.values())
    box(m, -U + .4, U - .4, VN + .1, 1.0, g - .1, Z0 + .02, GLASS, sheen=True)        # the lobby's glass enclosure
    box(m, -U + .45, U - .45, VN + .15, .95, Z0 - 1.2, Z0 + .01, SOFFIT)                # its roof edge
    # the service core: a grey tower with glazed lift shafts on its north face, ties every 28 m, plant on top
    box(m, -21.35, 21.3, -29.6, -21.05, lo + .02, CORE_TOP, CORE)
    for u in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
        box(m, u - 1.2, u + 1.2, -30.08, -29.5, g, CORE_TOP - 1.0, LIFT, sheen=True)
    for z in TIERS[:-1] + [CORE_TOP - .6]:
        box(m, -21.42, 21.37, -30.12, -21.0, z - .5, z + .5, FRAME)
    box(m, -16.0, 16.0, -28.0, -22.5, CORE_TOP - .05, CORE_TOP + 3.5, CORE)
    # the bridge between the core and the plate (the floors' lift lobbies)
    box(m, -8.45, 7.7, -21.1, VN + .05, lo + .04, ZT - 4.0, GLASS, sheen=True)
    for z in range(int(Z0), int(ZT - 4), 4):
        box(m, -8.5, 7.75, -21.15, VN + .02, z - .3, z + .3, BAND)


def build(p):
    m = KitMesh()
    base(m, p)
    floors(m)
    megaframe(m, min(GROUND.values()))
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
