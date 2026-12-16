"""Covent Garden Market (Charles Fowler's market hall of 1828-30, roofed over in iron and glass in 1874-75 and 1888-89; Historic
England 1066949, grade II*; OSM way 633369346).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/covent_covent_garden_market.py

Three long parallel ranges on the piazza: the two outer ranges with their colonnades of granite Doric columns under a balustraded
parapet, chimney stacks rising through it and slate roofs behind, each broken in the middle by a two-storey pedimented entrance
with a Venetian window; the central range of two storeys; and between them the two halls under their glazed iron roofs on
semicircular trusses, each with an open clerestory along the crown. At the corners the square two-storey lodges with lead pyramid
roofs and chimney finials; at the east end the two-storey block with its Doric portico carrying a balustraded terrace and a
pediment with urns; at the west end, facing St Paul's, the central range's colonnade of five bays under seven first-floor windows
and a pediment, flanked by the halls' glazed gables.

Built in the building's frame: the survey frame turned 1.3 degrees (u across the ranges, +v west, toward St Paul's), z metres OD.
From OSM and the EA 1 m LiDAR (lm163_covent_survey.json and DSM probes in this frame): the piazza at 21.5 m OD; the plan 65 m
across the colonnades and 87 m long with the lodges; the outer ranges' parapets about 27-28 and their roofs about 29; the halls 22 m
across with their crowns at 37; the central range's roof about 32; the east block and the lodges about 30. Storey heights, the
column count and pitch and the opening sizes are from the list entry and the look-only Wikimedia Commons photographs "Covent Garden
Market and Jubilee Hall - geograph.org.uk - 215174.jpg", "Covent Garden Market, west end - geograph.org.uk - 4748646.jpg" and "View
of the wreaths on the Apple Market roof from Covent Garden Piazza - geograph.org.uk - 4270327.jpg". No lettering, no shop names.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _covent_kit import (box, chimney, feat, guard, hip, lathe, plinth, rect, rect_ring, ringband, run, section, strips, spots,   # noqa: E402
                         to_uv, turn, window, GLASS)
from urban import KitMesh   # noqa: E402

NAME = "covent-garden-market"
FINISH = {"cg-stone": "ddd3bf", "cg-granite": "a9a49b", "cg-band": "c8bda8", "cg-slate": "5e636b", "cg-lead": "8e959a",
          "cg-iron": "4f7d74", "cg-shadow": "4a453f", "cg-brick": "b9a27a"}
STONE, GRANITE, BAND, SLATE, LEAD, IRON, SHADOW, BRICK = FINISH
TH = math.radians(1.3)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 21.5
G = 21.6
V0, V1 = -22.6, 34.95                  # the ranges' run, east to west
VW = 34.6                              # the halls' west gables, behind the piazza's edge
LODGES = {(1, -1): (23.85, 30.35), (-1, -1): (23.25, 29.75), (1, 1): (23.45, 29.95), (-1, 1): (23.35, 29.95)}   # |u| (OSM)
HC, HR, HZ, HS = 15.0, 11.22, 25.98, 28.2   # the halls: axis |u|, the trusses' radius and centre height, the springing


def lo(a, b):
    return (a, b) if a < b else (b, a)


def doric(m, x, y, z0, z1, r=.34):
    lathe(m, x, y, [(z0, r * 1.08), (z0 + .3, r), (z1 - .4, r * .88), (z1 - .25, r * 1.1)], GRANITE, 8)
    box(m, x - r * 1.3, x + r * 1.3, y - r * 1.3, y + r * 1.3, z1 - .25, z1, GRANITE)


def arc(r, n=10):
    a0 = math.asin((HS - HZ) / r)
    return [(r * math.cos(a0 + (math.pi - 2 * a0) * k / n), HZ + r * math.sin(a0 + (math.pi - 2 * a0) * k / n)) for k in range(n + 1)]


def truss(r0, r1, low):
    """A semicircular truss's (a, z) section from r0 to r1, its legs run down to low."""
    o, i = arc(r1), arc(r0)
    return [(o[0][0], low)] + o + [(o[-1][0], low), (i[-1][0], low)] + i[::-1] + [(i[0][0], low)]


def hall(m, s):
    c = s * HC
    to = lambda a, z, n: (c + a, n, z)
    section(m, arc(HR), V0, VW + .05, to, GLASS, True)                                     # the glazed roof
    for k, v in enumerate(spots((0, V0), (0, VW + .05), 4.4, .6)):                            # its trusses
        section(m, truss(HR - .22, HR + .12, HS - .2), v[1] - .1, v[1] + .1, to, IRON)
    for v0, v1 in ((V0 - .09, V0 + .25), (VW - .25, VW + .2)):                               # the frames of the gables
        section(m, truss(HR - .45, HR + .14, HS - .25), v0, v1, to, IRON)
    box(m, c - .9, c + .9, V0 + .3, VW - .3, HZ + HR - .25, HZ + HR + .55, IRON)               # the open clerestory along the crown
    for a in (-6.0, -2.0, 2.0, 6.0):                                                         # the west gable's mullions
        z1 = HZ + math.sqrt(HR * HR - a * a) - .3
        box(m, c + a - .08, c + a + .08, VW - .1, VW + .15, HS - .1, z1, IRON)
    u0, u1 = lo(s * 4.0, s * 25.5)                                                           # the west wall under the gable
    box(m, u0, u1, VW - .35, VW, G - .05, HS, STONE)
    window(m, (c, VW), N, 5.0, G + .03, 26.9, "round", STONE, fw=.4, proud=.12, depth=.6, pane=SHADOW, n=6, sill=False, foot=.02)
    for a in (-7.0, 7.0):
        window(m, (c + a, VW), N, 1.6, 23.4, 26.0, "round", STONE, fw=.22, proud=.1, depth=.2)
    u0, u1 = lo(s * 25.4, s * 26.2)                                                          # the wall the roof springs from
    box(m, u0, u1, V0 - .05, VW - .35, G - .06, HS + .05, BRICK)


def outer_range(m, s):
    face, back = s * 32.6, s * 30.0
    u0, u1 = lo(s * 25.9, back)
    box(m, u0, u1, V0, V1, G - .07, 27.0, STONE)                                               # the shops behind the colonnade
    hip(m, *lo(s * 26.1, s * 29.8), V0 + .2, V1 - .2, 27.0, 29.4, SLATE)
    for a, b in ((V0 + .2, -2.6), (6.9, V1)):
        u0, u1 = lo(back - s * .05, face)
        box(m, u0, u1, a, b, 26.0, 26.95, STONE)                                               # the entablature
        u0, u1 = lo(s * 31.9, face + s * .05)
        box(m, u0, u1, a, b, 26.95, 27.85, STONE)                                              # the balustraded parapet
        p0, p1 = ((back, a), (back, b)) if s > 0 else ((back, b), (back, a))
        strips(m, p0, p1, 3.0, 2.0, G + .35, 25.5, 1.5, pane=SHADOW)                            # the shopfronts
        for o in spots((s * 32.1, a), (s * 32.1, b), 3.0, .7):
            doric(m, o[0], o[1], G, 26.0)
        for o in spots((s * 31.0, a), (s * 31.0, b), 9.0, 3.0):
            chimney(m, o[0], o[1], .55, .85, 26.9, 29.9, BRICK, STONE)
    # the central entrance: two storeys, a Venetian window over an arched opening, a pediment
    u0, u1 = lo(s * 29.0, s * 33.55)
    box(m, u0, u1, -2.3, 6.65, G - .08, 30.0, STONE)
    ang = E if s > 0 else W
    o = (s * 33.55, 2.15)
    window(m, o, ang, 3.0, G + .03, 25.6, "round", STONE, fw=.3, proud=.1, depth=.6, pane=SHADOW, n=5, sill=False, foot=.02)
    window(m, o, ang, 1.8, 26.7, 29.0, "round", STONE, fw=.22, proud=.1, depth=.2)
    for a in (-1.8, 1.8):
        window(m, (o[0], o[1] + a), ang, .8, 26.7, 28.1, "square", STONE, fw=.15, proud=.1, depth=.2, sill=False)
    feat(m, o, ang, rect(-4.75, 4.75, 25.9, 26.3), -.1, .08, BAND)
    feat(m, o, ang, [(-4.9, 29.95), (4.9, 29.95), (0, 31.9)], -2.0, .1, STONE)
    hip(m, *lo(s * 29.2, s * 32.6), -2.3, 6.6, 30.0, 31.3, SLATE)


def lodge(m, u0, u1, v0, v1, faces):
    box(m, u0, u1, v0, v1, G - .09, 28.4, STONE)
    ring = rect_ring(u0, u1, v0, v1)
    ringband(m, ring, .08, 24.9, 25.2, BAND)
    ringband(m, ring, .25, 28.0, 28.45, STONE)
    hip(m, u0 - .2, u1 + .2, v0 - .2, v1 + .2, 28.45, 30.6, LEAD)
    chimney(m, (u0 + u1) / 2, (v0 + v1) / 2, .5, .5, 30.0, 31.4, BRICK, STONE)
    for o, ang in faces:
        window(m, o, ang, 1.1, 22.5, 24.4, "square", STONE, fw=.18, proud=.1, depth=.15, sill=False)
        window(m, o, ang, 1.1, 25.8, 27.6, "square", STONE, fw=.18, proud=.1, depth=.15)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G, BAND)                          # the base meets the lowest ground
    for s in (1, -1):
        hall(m, s)
        outer_range(m, s)
        u0, u1 = lo(s * 20.8, s * 32.55)                                                       # the west ends of the outer ranges
        box(m, u0, u1, V1 - .1, 42.3, G - .07, 27.05, STONE)
        hip(m, u0 + .2, u1 - .2, V1 + .1, 42.1, 27.05, 29.3, SLATE)
        a = s * 32.55
        strips(m, *(((a, 35.6), (a, 41.8)) if s > 0 else ((a, 41.8), (a, 35.6))), 3.0, 1.2, 23.0, 25.6, 1.4, pane=GLASS)
        for (a, b), (v0, v1), end in ((LODGES[s, -1], (-41.3, -34.4), S), (LODGES[s, 1], (38.6, 45.5), N)):   # the lodges
            u0, u1 = lo(s * a, s * b)
            ve = v0 if end == S else v1
            lodge(m, u0, u1, v0, v1, [(((u0 + u1) / 2, ve), end), ((u1 if s > 0 else u0, (v0 + v1) / 2), E if s > 0 else W)])
        u0, u1 = lo(s * 29.8, s * 32.5)                                                       # the east corners beside the lodges
        box(m, u0, u1, -38.2, -35.2, G - .1, 27.0, STONE)
    # ---- the central range ----
    box(m, -4.0, 4.0, V0, V1, G - .05, 29.0, STONE)
    hip(m, -3.8, 3.8, V0 + .2, V1 - .2, 29.0, 31.7, SLATE)
    box(m, -.8, .8, V0 + 2.0, V1 - 2.0, 31.2, 32.1, IRON)                                    # the glazed lantern on its ridge
    for o in spots((0, V0), (0, V1), 9.0, 4.0):
        for x in (-2.6, 2.6):
            chimney(m, x, o[1], .45, .7, 29.5, 32.6, BRICK, STONE)
    for p0, p1 in (((4.0, V0 + 1), (4.0, V1 - .5)), ((-4.0, V1 - .5), (-4.0, V0 + 1))):
        strips(m, p0, p1, 3.2, 2.2, G + .35, 24.9, 1.6, pane=SHADOW)
        strips(m, p0, p1, 3.2, 1.0, 25.9, 27.9, 1.6)
    # ---- the west front: five-bay colonnade, seven windows over it, the pediment ----
    box(m, -7.6, 7.4, V1 - .1, 35.4, G - .08, 30.4, STONE)
    for o in spots((7.4, 35.4), (-7.6, 35.4), 2.0, 1.5):
        window(m, o, N, .9, 27.4, 29.3, "square", STONE, fw=.15, proud=.1, depth=.15)
    for o in spots((7.4, 35.4), (-7.6, 35.4), 2.6, 2.2):
        window(m, o, N, 1.4, G + .03, 25.2, "round", STONE, fw=.15, proud=.06, depth=.4, pane=SHADOW, sill=False, foot=.02)
    box(m, -7.5, 7.3, 35.35, 36.45, 26.0, 26.9, STONE)
    box(m, -7.5, 7.3, 35.9, 36.5, 26.9, 27.6, STONE)
    for k in range(6):
        doric(m, -6.55 + 13.0 * k / 5, 36.0, G, 26.0)
    feat(m, (-.1, 35.4), N, [(-5.0, 30.35), (5.0, 30.35), (0, 32.0)], -1.5, .15, STONE)
    # ---- the east block: two storeys, the Doric portico carrying the terrace, the pediment with urns ----
    box(m, -32.55, 32.55, -35.3, V0 + .1, G - .06, 29.6, STONE)
    hip(m, -32.35, 32.35, -35.1, V0 - .1, 29.6, 31.2, SLATE)
    strips(m, (22.0, -35.3), (-22.0, -35.3), 3.4, 1.0, 27.9, 29.0, 1.2)
    strips(m, (22.0, -35.3), (-22.0, -35.3), 3.4, 1.8, G + .35, 25.2, 1.2, pane=SHADOW)
    box(m, -23.1, 23.5, -38.25, -35.25, 25.95, 26.85, STONE)
    box(m, -23.1, 23.5, -38.3, -37.7, 26.85, 27.75, STONE)
    for v in (-37.85, -36.45):
        for o in spots((-23.1, v), (23.5, v), 3.2, .9):
            doric(m, o[0], o[1], G, 25.95)
    feat(m, (.2, -35.3), S, [(-6.5, 29.55), (6.5, 29.55), (0, 31.7)], -1.5, .15, STONE)
    for x, z in ((-6.3, 29.6), (6.7, 29.6), (.2, 31.6)):
        lathe(m, x, -35.5, [(z, .25), (z + .3, .3), (z + .45, .16), (z + .85, .34), (z + 1.25, .18), (z + 1.5, .04)], STONE, 8)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
