"""Lancaster House, Stable Yard (Benjamin Dean Wyatt and others, c. 1825-40; Historic England 1236546, grade I; OSM way 4266524).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pallmall_lancaster_house.py

The free-standing Bath-stone town mansion beside Green Park: two tall storeys over a basement, a continuous entablature, an attic
storey over it and a balustraded parapet, round a large top-lit stair hall whose raised clerestory and roof stand over the middle.
Giant Corinthian porticoes rise through both storeys: engaged, of five bays, on the south front towards The Mall and the west front
towards Green Park; on the north front a rusticated, arcaded porte cochere carries a pedimented portico; the east front has a
pilastered three-bay centrepiece. The ground floor is rusticated and arcaded on the south and west, the piano nobile's windows carry
pediments, and the attic's are small and square (the list entry).

Built in the house's axis frame (u along the south front, 33 degrees north of east; v across it, +v north; z metres OD), then turned
into the survey frame. Heights from the EA 1 m LiDAR: the ground 7.5-8 m OD and the basement area round the house to 4.0; the
balustrade 26-28; the stair hall's roof 31-32 over the middle; the porte cochere's portico 23. Bay counts follow the list entry
(nine windows a front, the west front stylised at nine), window sizes and the order's proportions are stylised, after look-only
Wikimedia Commons photographs. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _pallmall_kit import (at, balustrade, band, box, cornice, door, feat, order, pediment, pilasters, plinth, rect, ring, run,  # noqa: E402
                           to_uv, turn, window)
from city_landmarks import solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "lancaster-house"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"lh-stone": "dccaa0", "lh-trim": "e7d7b2", "lh-shade": "c9b48c", "lh-roof": "897f80", "lh-lead": "b0aeb7"}
STONE, TRIM, SHADE, ROOF, LEAD = FINISH
TH = math.radians(33.0)
Z0 = 7.6
U0, U1, V0, V1 = -22.5, 22.4, -19.8, 18.6
ENT, ATTIC = 20.4, 25.6                    # the entablature's foot, the attic's top (the balustrade stands on it)
S, W, N, E = -math.pi / 2, math.pi, math.pi / 2, 0.0
R = .55                                    # the giant order's radius
RUST = .06


def hood(m, o, ang, z):
    """A piano-nobile window's pediment on its cornice."""
    feat(m, o, ang, rect(-1.2, 1.2, z, z + .2), -.05, .3, TRIM)
    pediment(m, o, ang, 2.3, z + .19, .55, -.05, .26, TRIM)


def front(m, o0, ang, spots_, arcade, porch=()):
    """Windows at the positions spots_ along a wall (o0(a) gives the wall point): the ground floor round-headed where arcaded,
    the piano nobile tall under pediments, the attic small and square. porch: positions whose ground floor is left to a porch."""
    for a in spots_:
        o = o0(a)
        if a not in porch:
            window(m, at(o, ang, 0, RUST), ang, 1.5, 8.7, 12.6, "round" if arcade else "square", TRIM, fw=.15, proud=.1, depth=.2)
        window(m, o, ang, 1.6, 15.0, 19.2, "square", TRIM, fw=.18, proud=.12, depth=.14, sill=False)
        hood(m, o, ang, 19.25)
        window(m, o, ang, 1.1, 22.85, 24.5, "square", TRIM, fw=.12, proud=.08, depth=.12)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, SHADE)
    r = ring(U0, U1, V0, V1)
    box(m, U0, U1, V0, V1, Z0 - .05, ATTIC, STONE)
    # the rusticated ground floor (a darker skin standing RUST proud), the sill course, the entablature, the attic's cornice
    box(m, U0 - RUST, U1 + RUST, V0 - RUST, V1 + RUST, Z0 - .03, 13.9, SHADE)
    for i, (p0, p1) in enumerate(zip(r, r[1:] + r[:1])):
        j = i % 2
        band(m, p0, p1, 13.85 + .01 * j, 14.3 + .01 * j, -.1, .2 + .01 * j, TRIM, .18 + .01 * j)          # the sill course
        band(m, p0, p1, ENT - .02 + .01 * j, ENT + 1.3 + .01 * j, -.1, .12 + .01 * j, TRIM, .1 + .01 * j)  # architrave, frieze
    cornice(m, r, ENT + 2.0, TRIM, SHADE, 0, deep=.55)
    cornice(m, r, ATTIC, TRIM, SHADE, 1, deep=.3)
    for k, (p0, p1) in enumerate(zip(r, r[1:] + r[:1])):
        balustrade(m, p0, p1, ATTIC + .02, TRIM, k)
    box(m, U0 + 1.2, U1 - 1.2, V0 + 1.2, V1 - 1.2, ATTIC - .2, 27.0, ROOF)
    # the stair hall's clerestory over the middle, and its lead roof
    cu0, cu1, cv0, cv1 = -12.0, 0.0, -8.0, 1.5
    box(m, cu0, cu1, cv0, cv1, 26.9, 30.3, STONE)
    cornice(m, ring(cu0, cu1, cv0, cv1), 30.3, TRIM, SHADE, 2, deep=.3)
    solid(m, [[(x, y, 30.3) for x, y in ring(cu0 + .1, cu1 - .1, cv0 + .1, cv1 - .1)],
              [(x, y, 31.6) for x, y in ring(cu0 + 3.5, cu1 - 3.5, cv0 + 3.0, cv1 - 3.0)]], LEAD)
    for o, ang, n in (((cu0 + cu1) / 2, cv0), S, 3), (((cu0 + cu1) / 2, cv1), N, 3), ((cu0, (cv0 + cv1) / 2), W, 2), \
            ((cu1, (cv0 + cv1) / 2), E, 2):
        for i in range(n):
            a = (i - (n - 1) / 2) * 3.2
            window(m, at(o, ang, a, 0), ang, 1.6, 27.4, 29.3, "round", TRIM, fw=.14, proud=.08, depth=.12, sill=False)
    # the south front: a five-bay engaged portico of six giant Corinthian columns, nine windows
    for k in range(6):
        u = -11.5 + 4.6 * k
        order(m, u, V0 - .35, Z0 - .02, ENT + .02, R, TRIM)
    band(m, (-12.6, V0), (12.6, V0), ENT - .03, ENT + 2.05, -.16, 1.15, TRIM)
    front(m, lambda a: (a, V0), S, [-19.8, -15.6, -9.2, -4.6, 0.0, 4.6, 9.2, 15.6, 19.8], True)
    # the west front towards Green Park: the same portico, centred on the stair hall
    for k in range(6):
        order(m, U0 - .35, -10.6 + 4.0 * k, Z0 - .02, ENT + .02, R, TRIM)
    band(m, (U0, 10.7), (U0, -11.7), ENT - .03, ENT + 2.05, -.16, 1.15, TRIM)
    front(m, lambda a: (U0, a), W, [-17.0, -13.4, -8.6, -4.6, -0.6, 3.4, 7.4, 12.3, 15.8], True)
    # the east front: a pilastered three-bay centrepiece
    pilasters(m, (U1, -6.4), (U1, 6.4), 4, Z0 - .02, ENT + .02, .9, .35, TRIM, margin=.45)
    front(m, lambda a: (U1, a), E, [-16.4, -12.6, -8.6, -2.1, 2.1, 8.6, 12.4, 15.6], False)
    # the north front: the rusticated, arcaded porte cochere and the pedimented portico over it
    pu0, pu1, pv1 = -5.3, 6.1, 25.4
    box(m, pu0, pu1, V1 - .1, pv1, Z0 - .08, 14.2, SHADE)
    for k, z in enumerate((9.4, 11.4)):
        box(m, pu0 - .05, pu1 + .05, V1 - .05, pv1 + .05, z + .01 * k, z + .14 + .01 * k, STONE)
    box(m, pu0 - .1, pu1 + .1, V1 - .08, pv1 + .1, 14.15, 14.5, TRIM)
    for a in (-3.6, .4, 4.4):
        door(m, (a, pv1), N, 2.6, Z0 + .05, 12.9, "round", TRIM)
    for ang, uu in ((W, pu0), (E, pu1)):
        door(m, (uu, 22.0), ang, 2.6, Z0 + .05, 12.9, "round", TRIM)
    for k in range(4):
        order(m, -4.4 + 3.2 * k, pv1 - .85, 14.48, ENT + .02, .45, TRIM)
    box(m, pu0 - .05, pu1 + .05, V1 - .13, pv1 - .1, ENT, ENT + 1.6, TRIM)
    box(m, pu0 - .25, pu1 + .25, V1 - .16, pv1 + .1, ENT + 1.58, ENT + 1.95, SHADE)
    pediment(m, ((pu0 + pu1) / 2, pv1 - .2), N, pu1 - pu0 + .4, ENT + 1.93, 2.0, -6.6, .28, TRIM)
    front(m, lambda a: (a, V1), N, [-19.8, -15.4, -11.0, -2.5, 3.5, 11.0, 15.4, 19.8], False, porch=(-2.5, 3.5))
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
