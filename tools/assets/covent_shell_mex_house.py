"""Shell Mex House, 80 Strand, on the Victoria Embankment (Messrs Joseph, F. Milton Cashmore, 1931-32; Historic England 1236752, grade
II; OSM way 78595).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/covent_shell_mex_house.py

The 1930s Portland stone block on the river: a symmetrical river front of 17 bays over an open round-arched arcade, ten storeys of
plain windows to the first cornice, then two set-back stages stepping up to the short central tower with its great clock, an
arched window under the clock and on its returns, and corner buttresses. Giant relieving arches mark the fourth and fourteenth bays
under the setbacks. Behind, the long side ranges run back to the Strand, where two ranges flank the archway into the forecourt.
The clock is kept plain (a face, hour batons and two hands); no lettering, no sculpture.

Built in the building's frame: u along the river front (8.05 degrees clockwise of the survey's x, +v facing the river), z metres
OD; then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_covent_survey.json and DSM probes in this
frame): the Embankment at 5 m OD and the Strand side's forecourt at about 14; the river front's first cornice at 44.5 m OD, the
first setback to 51, the second (u -19 to +20, 10 m back) to 58, the tower (18 m wide, its front 8 m behind the river front) to
63.6 with its stepped top at 66.42 (the DSM top); the side ranges at 47 and the roof plant over the middle at 53.5. The storey
heights, the bay widths, the arcade and the clock's size (7.6 m faces) are from the list entry, Wikipedia's "Shell Mex House" and the
look-only Commons photograph "Shell Mex House from the South Bank - geograph.org.uk - 3927365.jpg".
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _covent_kit import (box, feat, guard, lathe, normal, plinth, rect, rect_ring, ringband, run, spots, strips, to_uv, turn,   # noqa: E402
                         window, GLASS, PANE)
from urban import KitMesh   # noqa: E402

NAME = "shell-mex-house"
FINISH = {"sm-stone": "ddd3bf", "sm-band": "cdc2ac", "sm-shadow": "6b6257", "sm-face": "efe7d2", "sm-hand": "5c5650"}
STONE, BAND, SHADOW, FACE, HAND = FINISH
TH = math.radians(-8.05)
G = 5.0                                         # the Embankment
STREET = 5.0
R = [(-29.4, 25.4), (29.7, 25.4), (29.7, 47.9), (22.0, 47.9), (22.0, 48.6), (-22.0, 48.6), (-22.0, 47.9), (-29.4, 47.9)]
M = [(-28.2, -47.5), (-9.5, -47.5), (-9.5, -29.0), (9.0, -29.0), (9.0, -47.5), (28.0, -47.5), (28.0, 25.6), (-28.2, 25.6)]
FLOORS = [10.0 + 3.2 * k for k in range(11)]    # the spandrel bands' feet: the arcade, then ten storeys to the cornice
CU = .5                                         # the front's axis


def spandrels(m, ring, floors, dz, d=.12):
    for z in floors:
        ringband(m, ring, d, z + dz, z + .95 + dz, BAND)


def cornice(m, ring, top, dz):
    ringband(m, ring, .2, top - 1.0 + dz, top - .55 + dz, BAND)
    ringband(m, ring, .45, top - .55 + dz, top + dz, STONE)


def ring_strips(m, ring, pitch, w, z0, z1, margin=1.6, min_len=4.0):
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if math.dist(a, b) >= min_len:
            strips(m, a, b, pitch, w, z0, z1, margin)


def stage(m, u0, u1, v0, v1, z0, z1, floors, dz, front=True, sides=True, margin=1.6, skip=lambda o: False):
    """A set-back stage: its block, its windows (front and returns), the spandrels between its storeys and its cornice."""
    ring = rect_ring(u0, u1, v0, v1)
    box(m, u0, u1, v0, v1, z0, z1 - .05, STONE)
    if front:
        strips(m, (u1, v1), (u0, v1), 3.45, 1.5, z0 + .8, z1 - 1.2, margin, skip)
    if sides:
        strips(m, (u0, v1), (u0, v0), 3.45, 1.5, z0 + .8, z1 - 1.2, margin)
        strips(m, (u1, v0), (u1, v1), 3.45, 1.5, z0 + .8, z1 - 1.2, margin)
    spandrels(m, ring, floors, dz)
    cornice(m, ring, z1, dz)
    return ring


def disc(m, o, ang, cz, r, n0, n1, color, sides=24):
    feat(m, o, ang, [(r * math.cos(math.tau * k / sides), cz + r * math.sin(math.tau * k / sides)) for k in range(sides)], n0, n1, color)


def clock(m, o, ang, cz, r):
    """A plain clock face: a stone surround, the face, twelve batons and two hands (ten past ten)."""
    disc(m, o, ang, cz, r + .35, -.05, .18, BAND)
    disc(m, o, ang, cz, r, .1, .26, FACE)
    for k in range(12):
        t = math.tau * k / 12
        a, z = (r - .55) * math.cos(t), cz + (r - .55) * math.sin(t)
        feat(m, o, ang, [(a - .14, z - .14), (a + .14, z - .14), (a + .14, z + .14), (a - .14, z + .14)], .2, .33, HAND)
    for t, L, w in ((math.radians(90 - 300), r * .55, .22), (math.radians(90 - 60), r * .8, .14)):   # hour hand at ten, minute at ten past
        ca, sa = math.cos(t), math.sin(t)
        pts = [(-w * sa - .3 * ca, cz + w * ca - .3 * sa), (w * sa - .3 * ca, cz - w * ca - .3 * sa), (L * ca + w * .5 * sa, cz + L * sa - w * .5 * ca),
               (L * ca - w * .5 * sa, cz + L * sa + w * .5 * ca)]
        feat(m, o, ang, pts, .21 if L > r * .6 else .2, .36 if L > r * .6 else .34, HAND)


def build(p):
    m = KitMesh()
    outline = to_uv(p["outline"], TH)
    plinth(m, outline, p["ground_min"] - .3, G + .2, BAND)                       # the base meets the lowest ground
    # ---- the river block: the arcade, ten storeys, the first cornice ----
    plinth(m, R, G + .1, 44.45, STONE)
    for a, b in ((R[4], R[5]), (R[2], R[3]), (R[6], R[7])):                       # the open arcade along the river front
        for o in spots(a, b, 3.4, 1.7):
            window(m, o, normal(a, b), 2.3, G + .22, 9.4, "round", STONE, fw=.3, proud=.12, depth=.9, pane=SHADOW, n=5, sill=False,
                   foot=.02)
    for a, b in ((R[4], R[5]), (R[2], R[3]), (R[6], R[7]), (R[7], R[0]), (R[1], R[2])):
        strips(m, a, b, 3.4, 1.55, 10.6, 43.0, 1.7)
    spandrels(m, R, FLOORS, 0)
    cornice(m, R, 44.5, 0)
    # ---- the setbacks, the giant relieving arches, the tower and its clock ----
    stage(m, -26.5, 27.0, 25.6, 43.0, 44.4, 51.0, [47.3], .03, skip=lambda o: abs(abs(o[0] - CU) - 17.5) < 2.6)
    for u in (CU - 17.5, CU + 17.5):
        window(m, (u, 43.0), math.pi / 2, 2.6, 44.9, 50.5, "round", BAND, fw=.45, proud=.25, depth=.3, n=5, sill=False)
    stage(m, -19.0, 20.0, 27.0, 38.5, 50.9, 58.0, [54.0], .06)
    tu0, tu1, tv0, tv1 = CU - 9.0, CU + 9.0, 29.0, 39.6
    box(m, tu0, tu1, tv0, tv1, 50.95, 63.55, STONE)
    cornice(m, rect_ring(tu0, tu1, tv0, tv1), 63.6, .09)
    for su in (-1, 1):                                                             # the corner buttresses
        x = CU + su * 8.4
        box(m, x - .62, x + .62, tv1 - .5, tv1 + .45, 50.98, 62.4, STONE)
        box(m, x - .5, x + .5, tv1 - .4, tv1 + .33, 62.35, 63.1, BAND)
    window(m, (CU, tv1), math.pi / 2, 2.4, 51.4, 55.2, "round", BAND, fw=.35, proud=.14, depth=.25, n=5, lights=3)
    for u, ang in ((tu0, math.pi), (tu1, 0.0)):
        window(m, (u, (tv0 + tv1) / 2 + 1.0), ang, 2.4, 52.0, 61.5, "round", BAND, fw=.35, proud=.14, depth=.25, n=5, lights=3)
    clock(m, (CU, tv1), math.pi / 2, 59.35, 3.8)
    box(m, tu0 + .8, tu1 - .8, tv0 + .8, tv1 - .8, 63.5, 64.6, STONE)               # the stepped top
    box(m, tu0 + 2.2, tu1 - 2.2, tv0 + 2.2, tv1 - 2.2, 64.55, 65.6, BAND)
    lathe(m, CU, (tv0 + tv1) / 2, [(65.55, 3.2), (66.0, 2.4), (66.42, .9)], STONE, 4)
    # ---- the side ranges back to the Strand, the roof plant, the Strand ranges and the forecourt ----
    plinth(m, M, G + .1, 46.95, STONE)
    sides = [(M[k], M[(k + 1) % len(M)]) for k in range(len(M))]
    for a, b in sides:
        if math.dist(a, b) > 8 and not (a[1] > 25 and b[1] > 25):
            strips(m, a, b, 3.4, 1.5, 10.6, 45.4, 1.7)
    spandrels(m, M, FLOORS, .015)
    ringband(m, M, .2, 45.95 + .015, 46.4 + .015, BAND)
    ringband(m, M, .4, 46.4 + .015, 47.0 + .015, STONE)
    box(m, -10.0, 12.0, -20.0, 4.0, 46.9, 53.5, BAND)                            # the roof plant over the middle
    for u0, u1 in ((-17.7, -9.6), (9.1, 17.3)):
        ring = rect_ring(u0, u1, -51.2, -47.3)
        box(m, u0, u1, -51.2, -47.3, G + .12, 46.95, STONE)
        strips(m, (u0, -51.2), (u1, -51.2), 3.4, 1.5, 16.0, 45.4, 1.4)
        spandrels(m, ring, [z for z in FLOORS if z > 15], .03)
        ringband(m, ring, .4, 46.4 + .03, 47.0 + .03, STONE)
    box(m, -9.45, 8.95, -51.15, -29.05, G + .14, 14.0, BAND)                     # the forecourt, at the Strand's level
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
