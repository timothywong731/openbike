"""St Mary-le-Strand, the island church in the Strand (James Gibbs, 1714-17; Historic England 1236753, grade I; OSM way 25904245).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/fleet_st_mary_le_strand.py

Gibbs' baroque church on its island in the Strand, all Portland stone: a two-storey body of seven bays a side, the lower storey
windowless (round-headed niches between Ionic pilasters, so the Strand's noise stayed out), the upper with tall windows under
alternating triangular and segmental pediments between Corinthian pilasters; a balustrade with urns all round; the semicircular
west porch of Ionic columns under its half-dome; a pediment over the west front; the small apse at the east end; and the steeple of
diminishing square stages with corner columns and urns, an oculus stage, a lead cupola, a lantern and a slim spire with its vane.

Built in the church's frame: u along its axis (9 degrees anticlockwise of the survey's x, +u east), v across, z metres OD, then
turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_fleet_survey.json and DSM probes in this frame): the
ground 14.4-14.6 m OD; the body 26 by 13.6 m with its balustrade at 30-31 m OD and the low roof behind at 32; the porch and the apse
the outline's two round ends (radii about 3 m); the steeple's bulk at 42-51 m OD over the west end and its tip at 55.05 (the DSM
top). The stage heights, the bay count, the pilasters and the openings are guessed from look-only Wikimedia Commons photographs
("St Mary-le-Strand, London.jpg", "St Mary le Strand church - geograph.org.uk.jpg"). No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fleet_kit import feat, guard, plinth, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-mary-le-strand"
FINISH = {"ms-stone": "dfd4bd", "ms-shade": "c6b9a1", "ms-niche": "b9ac94", "ms-lead": "8c8a93", "ms-louvre": "5a524a",
          "ms-door": "4a3a30", "ms-gilt": "d9a52a"}
STONE, SHADE, NICHE, LEAD, LOUVRE, DOOR, GILT = FINISH
TH = math.radians(9.0)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 14.5
U0, U1, V0, V1 = -12.75, 12.9, -6.45, 6.45         # the body, inside the outline by more than its pilasters stand out
ENT, TOP = 29.6, 30.3                              # the cornice's top, the body's top (the balustrade stands on it)
PORCH = (-13.1, -.1)                               # the west porch's centre and the apse's
APSE = (13.3, 0.0)
SC = (-10.3, .2)                                   # the steeple's axis


def bays(a, b, n):
    return [a + (b - a) * (k + .5) / n for k in range(n)]


def pediment(m, o, ang, w, z, seg):
    """A triangular or segmental pediment over a window, 0.25 m proud."""
    if seg:
        sec = [(-w, z), (w, z)] + [(w * math.cos(t), z + .55 * math.sin(t)) for t in (math.pi * k / 6 for k in range(1, 6))]
    else:
        sec = [(-w, z), (w, z), (0, z + .7)]
    feat(m, o, ang, sec, -.05, .25, STONE)


def front(m, o, d, L, ang, nb, lower=True):
    """One face's bays: pilasters, the lower storey's niches, the upper windows and their pediments."""
    at = lambda t: (o[0] + d[0] * t, o[1] + d[1] * t)
    step = L / nb
    for k in range(nb + 1):
        t = min(max(k * step, .33), L - .33)
        feat(m, at(t), ang, rect(-.3, .3, 14.95, 21.35), -.05, .16, STONE)                    # Ionic pilasters
        feat(m, at(t), ang, rect(-.26, .26, 22.45, 28.6), -.05, .14, STONE)                   # Corinthian pilasters
    for k, t in enumerate(bays(0, L, nb)):
        if lower:
            window(m, at(t), ang, 1.25, 16.2, 20.0, "round", SHADE, fw=.18, proud=.08, depth=.35, pane=NICHE, n=4)
        window(m, at(t), ang, 1.35, 23.4, 26.9, "square", SHADE, fw=.18, proud=.1, depth=.15, sill=True)
        pediment(m, at(t), ang, 1.05, 27.15, k % 2)


def balustrade(m, u0, u1, v0, v1):
    """The balustrade round the roof: plinth, balusters, rail, and dies with urns over the pilasters."""
    box(m, u0 - .05, u1 + .05, v0 - .05, v1 + .05, TOP - .05, TOP + .2, STONE)
    box(m, u0 - .02, u1 + .02, v0 - .02, v1 + .02, TOP + .95, TOP + 1.15, SHADE)
    for a, b, fixed, along_u in ((u0, u1, v0 + .12, True), (u0, u1, v1 - .12, True), (v0, v1, u1 - .12, False)):   # none at the west end: the pediment and the steeple
        n = int((b - a - .6) / .42)
        for k in range(n):
            c = a + .3 + (b - a - .6) * (k + .5) / n
            x, y = (c, fixed) if along_u else (fixed, c)
            box(m, x - .08, x + .08, y - .08, y + .08, TOP + .19, TOP + .96, STONE)
    for k in range(8):
        u = U0 + (U1 - U0) * k / 7
        for v in (v0 + .2, v1 - .2):
            box(m, u - .27, u + .27, v - .27, v + .27, TOP + .18, TOP + 1.25, STONE)
            lathe(m, u, v, [(TOP + 1.2, .2), (TOP + 1.4, .2), (TOP + 1.45, .1), (TOP + 1.8, .28), (TOP + 2.05, .17), (TOP + 2.3, .03)],
                  STONE, 6)


def column(m, x, y, z0, z1, r):
    box(m, x - r * 1.25, x + r * 1.25, y - r * 1.25, y + r * 1.25, z0, z0 + .25, STONE)
    lathe(m, x, y, [(z0 + .24, r * 1.12), (z0 + .45, r), (z1 - .45, r * .88), (z1 - .3, r * 1.15), (z1, r * 1.2)], STONE, 8)


def stage(m, h, z0, z1, cornice, opening, urns):
    """A square steeple stage about SC: half-width h, corner columns, an opening on each face, its cornice and corner urns."""
    cu, cv = SC
    box(m, cu - h, cu + h, cv - h, cv + h, z0, z1, STONE)
    for su in (-1, 1):
        for sv in (-1, 1):
            lathe(m, cu + su * (h + .02), cv + sv * (h + .02), [(z0 + .1, .3), (z0 + .35, .26), (z1 - .5, .23), (z1 - .1, .32)], STONE, 8)
    for ang in (E, W, N, S):
        o = (cu + h * math.cos(ang), cv + h * math.sin(ang))
        if opening == "oculus":
            feat(m, o, ang, [(.5 * math.cos(t), (z0 + z1) / 2 + .55 * math.sin(t)) for t in (math.tau * i / 10 for i in range(10))], -.05,
                 .06, LOUVRE)
        else:
            window(m, o, ang, opening, z0 + .5, z1 - .6, "round", SHADE, fw=.15, proud=.1, depth=.3, pane=LOUVRE, n=4, sill=False)
    c = h + cornice
    box(m, cu - c, cu + c, cv - c, cv + c, z1 - .02, z1 + .5, SHADE)
    if urns:
        for su in (-1, 1):
            for sv in (-1, 1):
                x, y = cu + su * (c - .25), cv + sv * (c - .25)
                lathe(m, x, y, [(z1 + .48, .18), (z1 + .65, .1), (z1 + 1.0, .26), (z1 + 1.25, .15), (z1 + 1.5, .03)], STONE, 6)


def build(p):
    m = KitMesh()
    plinth(m, [(x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)) for x, y in p["outline"]],
           p["ground_min"] - .3, 14.85, SHADE)                                    # the base meets the lowest ground
    # ---- the body: two storeys, entablatures, the balustrade and the low roof behind it ----
    box(m, U0, U1, V0, V1, STREET - .1, TOP, STONE)
    box(m, U0 - .2, U1 + .2, V0 - .2, V1 + .2, 21.35, 22.45, SHADE)               # the Ionic entablature
    box(m, U0 - .3, U1 + .3, V0 - .3, V1 + .3, 28.6, ENT, SHADE)                  # the Corinthian entablature and cornice
    for o, d, L, ang in (((U0, V0), (1, 0), U1 - U0, S), ((U1, V1), (-1, 0), U1 - U0, N)):
        front(m, o, d, L, ang, 7)
    for v in (-4.6, 4.6):                                                         # the ends' outer bays
        for u, ang in ((U0, W), (U1, E)):
            window(m, (u, v), ang, 1.35, 23.4, 26.9, "square", SHADE, fw=.18, proud=.1, depth=.15, sill=True)
            pediment(m, (u, v), ang, 1.05, 27.15, 1)
            window(m, (u, v), ang, 1.25, 16.2, 20.0, "round", SHADE, fw=.18, proud=.08, depth=.35, pane=NICHE, n=4)
    balustrade(m, U0, U1, V0, V1)
    solid(m, [[(x, y, TOP - .1) for x, y in ((U0 + .4, V0 + .4), (U1 - .4, V0 + .4), (U1 - .4, V1 - .4), (U0 + .4, V1 - .4))],
              [(x, y, 32.1) for x, y in ((U0 + 5.0, -.2), (U1 - 5.0, -.2), (U1 - 5.0, .2), (U0 + 5.0, .2))]], LEAD)
    feat(m, (U0, 0), W, [(-4.6, ENT - .05), (4.6, ENT - .05), (0, ENT + 2.6)], -.3, .3, STONE)    # the west pediment
    window(m, (U0, 0), W, 1.4, 24.0, 27.6, "round", SHADE, fw=.2, proud=.12, depth=.2, n=4)
    # ---- the apse at the east end ----
    lathe(m, *APSE, [(STREET - .12, 2.55), (ENT - .4, 2.55)], STONE, 12)
    lathe(m, *APSE, [(21.3, 2.75), (22.5, 2.75)], SHADE, 12)
    lathe(m, *APSE, [(ENT - .45, 2.85), (ENT - .05, 2.85)], SHADE, 12)
    lathe(m, *APSE, [(ENT - .1, 2.4), (ENT + .9, 1.9), (ENT + 1.6, .9), (ENT + 1.8, .2)], LEAD, 12)
    window(m, (APSE[0] + 2.5, 0), E, 1.3, 23.4, 26.8, "round", SHADE, fw=.18, proud=.08, depth=.15, n=4)
    # ---- the semicircular west porch: Ionic columns, entablature, half-dome; the west door ----
    pu, pv = PORCH
    for k in range(7):
        a = math.pi / 2 + math.pi * k / 6
        column(m, pu + 2.25 * math.cos(a), pv + 2.25 * math.sin(a), 14.82, 21.0, .28)
    lathe(m, pu, pv, [(20.98, 2.95), (22.1, 2.95), (22.1, 3.1), (22.4, 3.1)], SHADE, 16)
    lathe(m, pu, pv, [(22.35, 2.8), (23.4, 2.4), (24.2, 1.5), (24.6, .3)], LEAD, 16)
    window(m, (U0, 0), W, 1.6, STREET + .37, 19.2, "round", SHADE, fw=.25, proud=.12, depth=.25, pane=DOOR, n=4, sill=False, foot=.03)
    # ---- the steeple: two columned stages with urns, the oculus stage, the cupola, the lantern, the spire and the vane ----
    cu, cv = SC
    box(m, cu - 2.4, cu + 2.4, cv - 2.4, cv + 2.4, TOP - .2, 32.3, STONE)                   # its base over the balustrade
    stage(m, 2.3, 32.25, 37.4, .4, 1.4, True)
    stage(m, 1.75, 37.85, 42.4, .35, 1.0, True)
    stage(m, 1.25, 42.85, 46.0, .3, "oculus", False)
    lathe(m, cu, cv, [(46.45, 1.45), (47.2, 1.3), (48.1, .85), (48.5, .45)], LEAD, 8)
    lathe(m, cu, cv, [(48.45, .5), (49.9, .5), (49.9, .62), (50.2, .62)], STONE, 8)
    lathe(m, cu, cv, [(50.15, .5), (50.6, .35), (54.3, .06)], LEAD, 8)
    lathe(m, cu, cv, [(54.2, .1), (54.4, .2), (54.6, .05)], GILT, 6)
    m.beam((cu, cv, 54.5), (cu, cv, 55.05), .04, GILT, 4)
    m.beam((cu - .1, cv, 54.85), (cu + .55, cv, 54.85), .03, GILT, 4)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
