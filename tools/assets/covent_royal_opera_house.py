"""The Royal Opera House, Covent Garden (E. M. Barry's theatre of 1857-58 and Floral Hall of 1858-60, rebuilt round them by Dixon
Jones and BDP in 1996-2000; Historic England 1066392, grade I, and 1357231, grade II, for the Floral Hall; OSM way 33721672).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/covent_royal_opera_house.py

The two faces a Londoner knows: on Bow Street, Barry's painted classical front of seven bays, a rusticated ground floor carrying
a hexastyle Corinthian portico on pedestals linked by balustrades, its pediment with a plain tympanum, the arched windows of the
crush room behind the columns, and end bays with statue niches, relief panels, paired pilasters and urns on the parapet; and beside
it the Floral Hall's iron-and-glass front, five arched bays under a great glazed lunette, with its barrel vault running back over
the hall. Round them: the fly tower over 50 m tall, the auditorium's roof, the stucco ranges on James Street with double-height
windows, the arcaded range on the piazza's north side and the stone-faced south range on Russell Street with its arcade to the
piazza's corner.

Built in the block's frame: u along the piazza's north side (36.3 degrees anticlockwise of the survey's x: +u north-east, to Bow
Street; +v north-west, to Floral Street), z metres OD; Barry's front in a frame of its own along its OSM edge (Bow Street is 9
degrees off the block's grid); then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_covent_survey.json
and DSM probes in this frame): the streets at 21-23 m OD; the fly tower 26 by 33 m at 66-70 m OD (the DSM top, 70.12, is plant on
it); the auditorium's roof at 47-49; the James Street ranges at 51-52; the piazza range at 41; the south range at 41-46 round a
higher middle at 52; the Floral Hall's vault springing at about 35.5 and its ridge at 45, 20 m wide. The order's and the stages'
heights, the bay widths and the Floral Hall front's arches are from the list entry and the look-only Wikimedia Commons photographs
"Royal Opera House, Bow Street (geograph 5360290).jpg", "London - Bow Street - View SW & Up on Royal Opera House Covent Garden.jpg"
and "Royal Opera House - Floral Hall - Bow Street - London - 240404.jpg". No lettering, no company name, no banners.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _covent_kit import (box, feat, guard, lathe, plinth, rect, rect_ring, ringband, run, section, spots, strips, to_uv, turn,   # noqa: E402
                         window, GLASS, PANE)
from _tower import giant, place   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "royal-opera-house"
FINISH = {"ro-cream": "e8dec8", "ro-stone": "d6ccb8", "ro-band": "c9bda6", "ro-shadow": "6b6257", "ro-iron": "efe9dc",
          "ro-base": "6e6863", "ro-fly": "dbd2c1", "ro-lead": "a9a6ae"}
CREAM, STONE, BAND, SHADOW, IRON, BASE, FLY, LEAD = FINISH
TH = math.radians(36.3)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 22.0
G = 22.4                                        # the ground floor's level
P0, P1 = (47.4, 21.0), (43.3, 46.7)             # Barry's front along Bow Street (OSM), south to north
FH = (16.0, 46.8, -8.0, 11.6)                   # the Floral Hall: u0, u1 (its front), v0, v1
FH_VC, FH_ZS, FH_R = 1.8, 35.5, 9.8             # its vault: axis, springing, radius
S_RING = [(-2.6, -60.3), (54.4, -59.4), (52.9, -35.7), (51.7, -12.9), (-2.6, -12.9)]


def bands(m, ring, zs, dz, d=.12, h=.9):
    for z in zs:
        ringband(m, ring, d, z + dz, z + h + dz, BAND)


def top(m, ring, z, dz, d=.4):
    ringband(m, ring, .15, z - .95 + dz, z - .5 + dz, BAND)
    ringband(m, ring, d, z - .5 + dz, z + dz, CREAM)


def arcade(m, a, b, ang, pitch, w, z1, frame):
    for o in spots(a, b, pitch, pitch / 2):
        window(m, o, ang, w, G + .03, z1, "round", frame, fw=.32, proud=.1, depth=.9, pane=SHADOW, n=5, sill=False, foot=.02)


def barry_front():
    """Barry's Bow Street front in its own frame: x along the front from its south end, y into the building, z metres OD."""
    m = KitMesh()
    L = math.dist(P0, P1)
    x0, x1, D = .35, L - .25, 8.0
    portico = (4.6, L - 4.6)
    # the rusticated ground floor (the old porte-cochere) and its cornice
    box(m, x0, x1, .15, D, G - .05, 29.0, CREAM)
    for z in (24.0, 25.4, 26.8):
        box(m, x0 - .03, x1 + .03, .1, D - .1, z, z + .12, BAND)
    for o in spots((x0, .15), (x1, .15), 3.3, 1.8):
        window(m, o, S, 1.8, G + .03, 27.0, "square", CREAM, fw=.22, proud=.08, depth=.35, pane="bk-door" if portico[0] < o[0] < portico[1]
               else GLASS, sill=False, foot=.02)
    box(m, x0 - .12, x1 + .12, -.12, D - .2, 28.6, 29.25, STONE)
    # the end bays: niches with statues' shadows, relief panels, paired pilasters, the cornice and the parapet with urns
    for a, b in ((x0, portico[0]), (portico[1], x1)):
        box(m, a, b, .15, D - .3, 29.2, 44.2, CREAM)
        c = (a + b) / 2
        window(m, (c, .15), S, 1.6, 31.2, 36.4, "round", STONE, fw=.3, proud=.12, depth=.6, pane=BAND, n=5, sill=True)
        feat(m, (c, .15), S, rect(-1.2, 1.2, 37.6, 39.4), -.05, .08, STONE)
        for xx in (a + .45, b - .45):
            feat(m, (xx, .15), S, rect(-.3, .3, 29.3, 42.6), -.05, .16, CREAM)
        box(m, a - .05, b + .05, -.25, D - .45, 42.6, 44.25, STONE)
        box(m, a + .04, b - .04, -.05, D - .55, 44.22, 45.3, CREAM)
        for xx in (a + .6, b - .6):
            lathe(m, xx, .5, [(45.25, .26), (45.5, .3), (45.6, .18), (46.0, .38), (46.45, .22), (46.75, .05)], CREAM, 8)
    # the wall behind the portico: the crush room's arched windows and the frieze panel over them
    box(m, portico[0] - .1, portico[1] + .1, 3.6, D - .35, 29.2, 44.15, CREAM)
    for o in spots((portico[0], 3.6), (portico[1], 3.6), 3.2, 1.6):
        window(m, o, S, 2.2, 30.4, 36.8, "round", CREAM, fw=.25, proud=.1, depth=.2, lights=3)
    feat(m, ((portico[0] + portico[1]) / 2, 3.6), S, rect(-(portico[1] - portico[0]) / 2 + .8, (portico[1] - portico[0]) / 2 - .8, 37.8,
                                                            39.6), -.05, .1, STONE)
    # the portico: pedestals and balustrades, six Corinthian columns, the entablature and the pediment
    cols = [portico[0] + .55 + (portico[1] - portico[0] - 1.1) * k / 5 for k in range(6)]
    for k, x in enumerate(cols):
        box(m, x - .75, x + .75, .2, 1.7, 29.23, 30.9, STONE)
        giant(m, x, .95, 30.85, 42.0, .62, CREAM, STONE, sides=12)
        if k:
            box(m, cols[k - 1] + .7, x - .7, .5, 1.4, 29.22, 29.95, CREAM)
            box(m, cols[k - 1] + .72, x - .72, .4, 1.5, 29.9, 30.2, STONE)
    box(m, portico[0] - .2, portico[1] + .2, .05, 3.7, 41.98, 43.4, CREAM)                 # the architrave and frieze
    box(m, portico[0] - .4, portico[1] + .4, -.2, 3.7, 43.35, 44.2, STONE)                 # the dentilled cornice
    c, h = (portico[0] + portico[1]) / 2, (portico[1] - portico[0]) / 2 + .4
    feat(m, (c, -.2), S, [(-h, 44.15), (h, 44.15), (0, 48.3)], -3.85, 0.0, STONE)
    box(m, x0, x1, 3.5, D, 44.15, 46.2, CREAM)                                            # the attic behind
    return m


def floral_hall(m):
    u0, u1, v0, v1 = FH
    box(m, u0 - .1, u1 - .52, v0, v1, G - .05, FH_ZS + .05, CREAM)                             # the hall's walls under the vault
    box(m, u1 - .53, u1 + .03, v0 - .05, v1 + .05, G - .07, 27.2, BASE)                                    # the dark base to Bow Street
    feat(m, (u1, FH_VC), E, rect(v0 - FH_VC, v1 - FH_VC, 27.15, FH_ZS + .05), -.5, 0.0, IRON)   # the iron front
    for o in spots((u1, v0), (u1, v1), 3.9, 1.95):
        window(m, o, E, 3.0, 27.8, 34.8, "round", IRON, fw=.28, proud=.1, depth=.3, n=6, lights=3, sill=False)
    box(m, u1 - .6, u1 + .2, v0 - .1, v1 + .1, FH_ZS - .1, FH_ZS + .4, IRON)              # the cornice at the springing
    # the barrel vault: glass, iron ribs, the lunette's frame and bars at the front
    sec = ([(FH_R - .1, FH_ZS - .06)] + [(FH_R * math.cos(math.pi * k / 12), FH_ZS + FH_R * math.sin(math.pi * k / 12)) for k in range(13)]
           + [(-FH_R + .1, FH_ZS - .06)])
    feat(m, (u1 - .5, FH_VC), E, sec, -(u1 - .5 - u0), 0.0, GLASS, True)
    arch = lambda r0, r1, n=12: ([(r1 * math.cos(math.pi * k / n), FH_ZS + r1 * math.sin(math.pi * k / n)) for k in range(n + 1)]
                                 + [(r0 * math.cos(math.pi * k / n), FH_ZS + r0 * math.sin(math.pi * k / n)) for k in range(n, -1, -1)])
    for k in range(10):
        uu = u0 + 1.5 + (u1 - u0 - 3.5) * k / 9
        section(m, arch(FH_R - .3, FH_R + .18), -.12, .12, lambda a, z, n, uu=uu: (uu + n, FH_VC + a, z), IRON)
    to = lambda a, z, n: (u1 - .5 + n, FH_VC + a, z)
    section(m, arch(FH_R - .55, FH_R + .2), -.05, .3, to, IRON)
    for k in range(10):                                   # the lunette's inner ring, bar by bar
        t0, t1 = math.pi * k / 10, math.pi * (k + 1) / 10
        section(m, [(4.6 * math.cos(t0), FH_ZS + 4.6 * math.sin(t0)), (5.1 * math.cos(t0), FH_ZS + 5.1 * math.sin(t0)),
                    (5.1 * math.cos(t1), FH_ZS + 5.1 * math.sin(t1)), (4.6 * math.cos(t1), FH_ZS + 4.6 * math.sin(t1))],
                -.06 - .01 * (k % 2), .22 - .01 * (k % 2), to, IRON)
    for k in range(1, 12):
        t = math.pi * k / 12
        ca, sa = math.cos(t), math.sin(t)
        section(m, [(5.05 * ca - .07 * sa, FH_ZS + 5.05 * sa + .07 * ca), (5.05 * ca + .07 * sa, FH_ZS + 5.05 * sa - .07 * ca),
                    ((FH_R - .5) * ca + .07 * sa, FH_ZS + (FH_R - .5) * sa - .07 * ca), ((FH_R - .5) * ca - .07 * sa, FH_ZS + (FH_R - .5) * sa + .07 * ca)],
                -.07, .16, to, IRON)
    for k in range(1, 6):
        t = math.pi * k / 6
        section(m, [(.3 * math.cos(t) - .05 * math.sin(t), FH_ZS + .3 * math.sin(t) + .05 * math.cos(t)),
                    (.3 * math.cos(t) + .05 * math.sin(t), FH_ZS + .3 * math.sin(t) - .05 * math.cos(t)),
                    (4.65 * math.cos(t) + .05 * math.sin(t), FH_ZS + 4.65 * math.sin(t) - .05 * math.cos(t)),
                    (4.65 * math.cos(t) - .05 * math.sin(t), FH_ZS + 4.65 * math.sin(t) + .05 * math.cos(t))], -.08, .12, to, IRON)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, G, BAND)                   # the base meets the lowest ground
    # ---- the piazza range: an arcade under two storeys, to 41 m OD ----
    P = rect_ring(-63.2, -2.5, -22.6, -12.4)
    box(m, -63.2, -2.5, -22.6, -12.4, G - .05, 40.95, CREAM)
    arcade(m, (-63.2, -22.6), (-3.0, -22.6), S, 3.6, 2.4, 28.2, STONE)
    strips(m, (-63.2, -22.6), (-3.0, -22.6), 3.6, 1.4, 29.6, 39.4, 1.8)
    bands(m, P, [28.6, 34.0], 0.0)
    top(m, P, 41.0, 0.0)
    # ---- the James Street and Floral Street ranges, double-height windows, to 51.5 ----
    WR = rect_ring(-63.15, -28.2, -12.4, 42.2)
    box(m, -63.15, -28.2, -12.4, 42.2, G - .06, 51.45, CREAM)
    for a, b in (((-63.15, 42.2), (-63.15, 3.2)), ((-63.15, -.8), (-63.15, -12.4)), (WR[2], WR[3])):   # round the notch at v 0-2.7
        strips(m, a, b, 3.8, 1.7, 23.2, 50.2, 1.9)
    bands(m, WR, [28.4, 37.4, 46.4], .02, h=1.0)
    top(m, WR, 51.5, .02)
    # ---- the backstage, the fly tower and the auditorium ----
    box(m, -28.25, 16.0, -12.95, 14.0, G - .07, 52.8, FLY)
    ringband(m, rect_ring(-28.25, 16.0, -12.95, 14.0), .3, 52.3, 52.95, CREAM)
    box(m, -28.3, -1.4, 11.0, 44.5, G - .08, 66.5, FLY)
    ringband(m, rect_ring(-28.3, -1.4, 11.0, 44.5), .3, 65.9, 66.6, CREAM)
    A = rect_ring(-1.5, 41.6, 11.5, 45.6)
    box(m, -1.5, 41.6, 11.5, 45.6, G - .09, 48.45, CREAM)
    strips(m, A[2], A[3], 3.4, 1.4, 27.8, 44.6, 2.5)
    bands(m, A, [28.0, 33.0, 38.0], .04, h=.8)
    top(m, A, 48.5, .04)
    # ---- the Floral Hall and the link to the south range ----
    floral_hall(m)
    box(m, 15.95, 44.2, -12.95, -7.9, G - .1, 36.0, CREAM)
    # ---- the south range on Russell Street, its arcade to the piazza's corner, the higher middle ----
    plinth(m, S_RING, G - .11, 45.45, STONE)
    arcade(m, (-2.6, -23.0), S_RING[0], W, 3.6, 2.4, 28.2, STONE)
    strips(m, (-2.6, -23.0), S_RING[0], 3.6, 1.4, 29.6, 44.2, 1.8)
    strips(m, S_RING[0], S_RING[1], 3.4, 1.5, 24.0, 44.2, 1.7)
    strips(m, S_RING[1], S_RING[2], 3.4, 1.5, 24.0, 44.2, 1.7)
    strips(m, S_RING[2], S_RING[3], 3.4, 1.5, 24.0, 44.2, 1.7)
    bands(m, S_RING, [28.6, 32.6, 36.6, 40.6], .06, h=.8)
    top(m, S_RING, 45.5, .06)
    box(m, 6.0, 46.0, -54.0, -18.0, 45.3, 52.3, STONE)
    ringband(m, rect_ring(6.0, 46.0, -54.0, -18.0), .3, 51.8, 52.4, BAND)
    # ---- Barry's front on Bow Street ----
    place(m, barry_front(), math.atan2(P1[1] - P0[1], P1[0] - P0[0]), *P0)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
