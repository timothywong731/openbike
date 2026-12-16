"""Whitehall Court and the National Liberal Club on the Victoria Embankment (Archer and Green, 1884, and Alfred Waterhouse, 1887;
Historic England 1266894, grade II*; OSM ways 5485985 and 369231406).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/covent_whitehall_court.py

The French-chateau skyline on the Embankment: one contiguous Portland stone pile of nine storeys under a slate mansard with two
tiers of dormers and many chimney stacks, broken by tall pavilions with steep pyramid roofs and spired fleches (two on the river
front, one at the south end, three smaller ones on the Whitehall Court side), a lead cone and a small dome between the river
pavilions, stone gables rising through the roof, and at the north end the National Liberal Club's lower range ending in its round
corner tower with a tall conical spire at Whitehall Place.

Built in the building's frame: u along the river front (1.1 degrees clockwise of the survey's x, +u south-south-west, so the river
front faces +v), z metres OD; then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_covent_survey.json
and DSM probes in this frame): the river front stands 7-9 m behind the outline's Embankment edge (the strip in front is the
garden terrace, a plinth here); the main roofs 39-43 m OD; the river pavilions' peaks about u -25 and u +27 (53-56.45 m OD, the
DSM top), the south pavilion's about u +70 (50); the street-side towers about u +5 (54), +37 and +64 (46-49); the lead cone near
u +5 on the river side (50); the club's flat roofs 39-41 with the corner tower's top at 49 (its spire is too thin for the 1 m
grid). The cornice heights, the storey bands, the dormer rhythm and the pavilion stages are estimated from look-only Wikimedia
Commons photographs ("Whitehall Court and National Liberal Club, Victoria Embankment - geograph.org.uk - 4771399.jpg", "Whitehall
Court Mars 2014.jpg", "Whitehall Court and The National Liberal Club - geograph.org.uk - 3376120.jpg", "Whitehall Court, Whitehall
Court - geograph.org.uk - 4771403.jpg"). No lettering.

Budget: 22 000 triangles, for the reason the brief gives: the roofline is what makes this building, and it is 170 m long with six
pavilions, a club tower, a cone, a dome, some thirty gables and dormers a side and twenty stacks; the walls are kept cheap (one
glass strip per bay) so the triangles go to the skyline.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _covent_kit import (grow, box, chimney, dormer, feat, guard, hip, lathe, mansard, normal, plinth, rect, rect_ring, ring_strips,   # noqa: E402
                         ringband, run, strips, to_uv, turn, turret, GLASS, PANE)
from urban import KitMesh   # noqa: E402

NAME = "whitehall-court"
FINISH = {"wc-stone": "dcd0b8", "wc-band": "cfc2a9", "wc-slate": "897f80", "wc-lead": "a9a6ae", "wc-iron": "3a3634"}
STONE, BAND, SLATE, LEAD, IRON = FINISH
TH = math.radians(-1.1)
STREET = 4.5                                   # Whitehall Court's carriageway (the Embankment side is lower, 2-3 m OD)
Z0, PL = 2.95, 3.0                             # the walls' foot (inside the plinth) and the plinth's top
C = 33.55                                      # the main cornice's top
BANDS = [(7.0, .8, .22)] + [(7.3 + 3.25 * k, .95, .12) for k in range(1, 8)]   # (z0, height, proud): the floor bands and spandrels
WC = rect_ring(-33.0, 78.0, -22.2, 15.0)       # Whitehall Court's body
NLC = [(-32.5, -21.7), (-32.5, 13.9), (-85.6, 13.9), (-83.7, 10.9), (-83.4, 9.0), (-81.8, 8.3), (-80.2, 5.4), (-80.4, 3.8),
       (-78.8, 1.6), (-77.0, 1.3), (-71.0, -6.7), (-71.3, -8.8), (-69.7, -11.0), (-67.5, -11.4), (-61.4, -19.4), (-57.0, -22.0)]
NLC_UP = [(-32.5, -21.7), (-32.5, 13.9), (-85.6, 13.9), (-80.3, 6.0), (-80.3, 3.8), (-71.2, -7.7), (-61.4, -19.4), (-57.0, -22.0)]
NC = 32.4                                      # the club's cornice
TOWER = (-80.4, 9.6, 2.4)                      # the club's round corner tower
BAY = 3.4
U_BAY = [-31.3 + BAY * k for k in range(33)]   # the bay centres along the front
PAV = [(-32.6, -19.4, 42.0, 53.6, 56.4), (19.7, 32.9, 42.0, 53.4, 56.0), (62.5, 77.6, 40.8, 50.0, 52.0)]   # u0, u1, walls, roof, tip
STREET_TOWERS = [(-0.5, 9.7, 41.5, 51.5, 53.5), (33.6, 40.4, 40.0, 46.0, 47.5), (59.1, 65.9, 40.0, 46.5, 48.0)]
GABLES = [-10.9, 12.9, 40.1, 53.7]             # stone gables rising through the river front's roof (bay centres)
STREET_GABLES = [-21.1, -10.9, 22.7, 50.3, 71.0]


def in_pav(u, pavs, pad=0.0):
    return any(a - pad <= u <= b + pad for a, b, *_ in pavs)


def bands(m, ring, dz=0.0, top=C, cornice=True):
    """The floor bands and the cornice round a ring; dz keeps each block's caps off its neighbours'."""
    for z, h, d in BANDS:
        if z + h < top - 1.0:
            ringband(m, ring, d, z + dz, z + h + dz, BAND)
    if cornice:
        ringband(m, ring, .2, top - 1.05 + dz, top - .65 + dz, BAND)
        ringband(m, ring, .55, top - .65 + dz, top + dz, STONE)


def pilasters(m, p0, p1, us, z0, z1):
    """Shallow pilaster strips on the wall p0 -> p1 at the given distances along it."""
    ang = normal(p0, p1)
    L = math.dist(p0, p1)
    for t in us:
        o = (p0[0] + (p1[0] - p0[0]) * t / L, p0[1] + (p1[1] - p0[1]) * t / L)
        feat(m, o, ang, rect(-.3, .3, z0, z1), -.05, .18, STONE)


def wall_gable(m, u, v, ang, w, z0, z1, peak, n0, n1):
    """A stone gable rising through the roof from the wall's face: two tiers of windows, a pointed head and corner pinnacles."""
    o = (u, v)
    feat(m, o, ang, [(-w / 2, z0), (w / 2, z0), (w / 2, z1), (0, peak), (-w / 2, z1)], n0, n1, STONE)
    for z in (z0 + .5, z0 + (z1 - z0) / 2 + .35):
        feat(m, o, ang, rect(-w / 2 + .55, w / 2 - .55, z, z + (z1 - z0) / 2 - 1.0), n1 - .1, n1 + PANE, GLASS, True)
    c, s = math.cos(ang), math.sin(ang)
    for a in (-w / 2, w / 2):
        x, y = u + (n1 - .25) * c - a * s, v + (n1 - .25) * s + a * c
        lathe(m, x, y, [(z1 - .3, .3), (z1 + .5, .3), (z1 + .55, .16), (z1 + 2.0, .02)], STONE, 4)
    x, y = u + (n1 - .25) * c, v + (n1 - .25) * s
    lathe(m, x, y, [(peak - .3, .22), (peak + 1.3, .02)], STONE, 4)


def pavilion(m, u0, u1, v0, v1, top, roof, tip, front, dz):
    """A pavilion rising above the main cornice: its block, bands and cornice, its windows on the front, the steep pyramid roof with
    its fleche, corner turrets on the front and a stone gable in front of the roof."""
    ring = rect_ring(u0, u1, v0, v1)
    box(m, u0, u1, v0, v1, Z0 + .02, top, STONE)
    bands(m, ring, dz, top=C, cornice=True)
    for z in (C + 2.4, C + 5.65):
        ringband(m, ring, .12, z + dz, z + .9 + dz, BAND)
    ringband(m, ring, .45, top - .7 + dz, top + .03 + dz, STONE)
    ang = math.pi / 2 if front > 0 else -math.pi / 2
    fv = v1 if front > 0 else v0
    p0, p1 = ((u1, fv), (u0, fv)) if front > 0 else ((u0, fv), (u1, fv))
    strips(m, p0, p1, BAY, 1.5, 4.0, top - 1.2, margin=1.7)
    pilasters(m, p0, p1, [.36, abs(u1 - u0) - .36], 7.1, top - .7)   # over the lane-rule height on the street side
    hip(m, u0 - .3, u1 + .3, v0 - .3, v1 + .3, top - .05, roof, SLATE, ridge=.3)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    lathe(m, cu, cv, [(roof - .6, .75), (roof + .3, .7), (roof + .5, .45), (tip, .03)], LEAD, 8)
    for u in (u0 + .85, u1 - .85):
        turret(m, u, fv - .8 * front, .85, C - 1.5, top + 1.2, top + 4.6, STONE, LEAD, finial=LEAD)
    wall_gable(m, cu, fv, ang, min(8.0, (u1 - u0) * .55), top - .4, top + 2.8, top + 5.6, -1.6, .2)
    return ring


def build(p):
    m = KitMesh()
    outline = to_uv(p["outline"], TH)
    plinth(m, outline, p["ground_min"] - .3, PL, BAND)        # the base meets the lowest ground; the garden terrace on the river side
    # ---- Whitehall Court: the body, its bands, windows and pilasters ----
    box(m, -33.0, 78.0, -22.2, 15.0, Z0, C - .1, STONE)
    bands(m, WC)
    river = ((78.0, 15.0), (-33.0, 15.0))
    street = ((-33.0, -22.2), (78.0, -22.2))
    strips(m, *river, BAY, 1.5, 4.0, 32.4, margin=1.7, skip=lambda o: in_pav(o[0], PAV, .4))
    strips(m, *street, BAY, 1.5, 4.0, 32.4, margin=1.7, skip=lambda o: in_pav(o[0], STREET_TOWERS, .4))
    strips(m, (78.0, -22.2), (78.0, 15.0), BAY, 1.5, 4.0, 32.4, margin=1.7)
    pilasters(m, *river, [t for t in (78.0 - u - BAY / 2 for u in U_BAY[1::2]) if not in_pav(78.0 - t, PAV, 1.0)], PL, C - 1.05)
    pilasters(m, *street, [u + 33.0 + BAY / 2 for u in U_BAY[1::2] if not in_pav(u + BAY / 2, STREET_TOWERS, 1.0)], 7.1, C - 1.05)
    # ---- the mansard: two tiers of dormers, the stone gables, the stacks ----
    mansard(m, WC, C - .15, 40.6, 3.0, SLATE)
    for u in U_BAY:
        for v, ang, sgn, pavs, gables in ((15.0, math.pi / 2, 1, PAV, GABLES), (-22.2, -math.pi / 2, -1, STREET_TOWERS, STREET_GABLES)):
            if in_pav(u, pavs, 1.0) or any(abs(u - g) < 2.5 for g in gables):
                continue
            k = round((u + 31.3) / BAY)
            if k % 2 == 0:
                dormer(m, (u, v), ang, 1.8, C - .05, 36.5, -3.2, -.4, STONE, SLATE)
            else:
                dormer(m, (u, v), ang, 1.2, 37.3, 39.1, -3.4, -1.75, STONE, SLATE, gable=False)
    for u in GABLES:
        wall_gable(m, u, 15.0, math.pi / 2, 3.4, C - .7, 39.6, 42.0, -3.4, .14)
    for u in STREET_GABLES:
        wall_gable(m, u, -22.2, -math.pi / 2, 3.4, C - .7, 39.6, 42.0, -3.4, .14)
    for u in (-14.3, -4.1, 16.3, 43.5, 57.1):
        for v in (-18.6, 11.4):
            chimney(m, u, v, 1.1, .45, 40.0, 44.2, STONE, BAND)
    # ---- the pavilions on the river front and the towers on the street side ----
    for u0, u1, top, roof, tip in PAV:
        pavilion(m, u0, u1, 1.4, 15.8, top, roof, tip, 1, .03)
    for u0, u1, top, roof, tip in STREET_TOWERS:
        pavilion(m, u0, u1, -22.35, -11.0, top, roof, tip, -1, .03)
    # ---- the lead cone and the small dome between the river pavilions ----
    turret(m, 4.4, 9.6, 2.3, 37.5, 44.2, 51.0, STONE, LEAD, finial=LEAD, band=BAND)
    lathe(m, -.5, 6.5, [(40.4, 2.2), (41.6, 2.2), (41.6, 2.35), (42.0, 2.35), (42.0, 2.1), (43.4, 1.9), (44.6, 1.45), (45.5, .8),
                        (45.9, .3)], LEAD, 12)
    lathe(m, -.5, 6.5, [(45.7, .4), (46.9, .4), (47.0, .55), (47.3, .05)], LEAD, 6)
    # ---- the National Liberal Club: its body, bands, windows, mansard and dormers ----
    plinth(m, NLC, Z0, 7.4, STONE)
    plinth(m, grow(NLC_UP, -.01), 7.4, NC - .1, STONE)          # 1 cm in: no edge shared with the storey below
    for z, h, d in BANDS:
        ringband(m, NLC_UP, d, z + .015, z + h + .015, BAND)
    ringband(m, NLC_UP, .2, NC - 1.05 + .015, NC - .65 + .015, BAND)
    ringband(m, NLC_UP, .55, NC - .65 + .015, NC + .015, STONE)
    clear = lambda o: math.dist(o, TOWER[:2]) < TOWER[2] + 1.6 or o[0] > -33.5
    ring_strips(m, NLC, 3.3, 1.4, 4.0, 6.6, margin=1.0, min_len=3.5, skip=clear)
    ring_strips(m, NLC_UP, 3.3, 1.4, 7.9, NC - 1.3, margin=1.6, min_len=5.0, skip=clear)
    mansard(m, NLC_UP, NC - .1, 39.4, 2.8, SLATE)
    for a, b in zip(NLC_UP, NLC_UP[1:] + NLC_UP[:1]):
        if math.dist(a, b) < 8 or min(a[0], b[0]) > -33.0:   # short walls, and the east wall inside Whitehall Court
            continue
        ang = normal(a, b)
        L = math.dist(a, b)
        for k in range(1, int(L / 5.0)):
            o = (a[0] + (b[0] - a[0]) * k * 5.0 / L, a[1] + (b[1] - a[1]) * k * 5.0 / L)
            if math.dist(o, TOWER[:2]) < 5.5 or o[0] > -35.0:
                continue
            if k % 3 == 0:
                wall_gable(m, o[0], o[1], ang, 3.0, NC - .7, 38.0, 40.2, -3.0, .14)
            else:
                dormer(m, o, ang, 1.7, NC - .05, 35.3, -3.0, -.4, STONE, SLATE)
    for u, v in ((-45.0, 10.8), (-58.0, 10.8), (-70.0, 10.8), (-45.0, -18.6), (-60.0, -14.0)):
        chimney(m, u, v, 1.0, .45, 38.8, 42.6, STONE, BAND)
    # ---- the club's round corner tower and its conical spire ----
    tx, ty, tr = TOWER
    lathe(m, tx, ty, [(Z0 - .03, tr), (43.0, tr)], STONE, 12)
    for z, h, d in BANDS + [(NC - .65, .65, .45)]:
        lathe(m, tx, ty, [(z + .04, tr + d), (z + h + .04, tr + d)], BAND, 12)
    for a in (math.radians(d) for d in (90, 120, 150, 180, 210, 240)):
        o = (tx + tr * .966 * math.cos(a), ty + tr * .966 * math.sin(a))
        feat(m, o, a, rect(-.45, .45, 4.0, 41.8), -.08, PANE, GLASS, True)
    lathe(m, tx, ty, [(42.95, tr + .35), (43.6, tr + .35)], STONE, 12)
    lathe(m, tx, ty, [(43.55, tr + .2), (46.5, tr * .62), (53.0, .04)], LEAD, 12)
    m.beam((tx, ty, 52.7), (tx, ty, 54.4), .05, IRON, 4)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, budget=22000)
