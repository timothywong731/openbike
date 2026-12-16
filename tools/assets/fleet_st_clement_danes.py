"""St Clement Danes, the island church in the Strand (Wren, 1680-82; the steeple by James Gibbs, 1719; Historic England 1237099,
grade I; OSM way 25904232).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/fleet_st_clement_danes.py

Wren's white Portland stone church on its island in the Strand: two tiers of windows (small round-headed ones below, tall
round-headed ones above) between a plinth, a string course and the cornice under a plain parapet; the east end canted into an apse
under a low lead roof; the low hipped lead roof over the nave. At the west end the square tower, its clock faces and round-headed
belfry openings under a balustrade with corner urns, and on it Gibbs' white steeple of diminishing stages: a square stage with
corner columns and urns, an octagonal stage, a small square stage with oculi, a little dome and lantern, and the obelisk spire with
its vane.

Built in the church's frame: u along its axis (16 degrees clockwise of the survey's x, +u west, the tower end), v across, z metres
OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm163_fleet_survey.json and DSM probes in this
frame): the ground 13.4-13.9 m OD; the body's parapet at about 26 m OD and the roof's ridge 31.7 along the axis; the tower's 6.4 m
square (the outline's west bump); the steeple's bulk at 43-45 m OD, 52 m within 2 m of its axis and its tip 57.9 (the DSM top).
The stage heights between, the columns, the window sizes and the bay count are guessed from look-only Wikimedia Commons photographs
("St Clement Danes, Strand, London.jpg", "St Clement Danes Church, London - geograph.org.uk.jpg"). The statues outside the church
are not modelled. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _fleet_kit import feat, guard, plinth, rect, run, turn, window   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-clement-danes"
FINISH = {"cd-stone": "e2d8c3", "cd-shade": "c9bda5", "cd-lead": "8c8a93", "cd-louvre": "5a524a", "cd-door": "4a3a30",
          "cd-dial": "2f3a5a", "cd-gilt": "d9a52a"}
STONE, SHADE, LEAD, LOUVRE, DOOR, DIAL, GILT = FINISH
TH = math.radians(-16.0)
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 13.6
# the body: the OSM outline without the tower's bump, 0.25 m inside it (shapely, simplified 0.2 m)
BODY = [(13.40, 9.89), (-6.84, 10.19), (-6.82, 9.75), (-9.66, 9.40), (-11.61, 8.38), (-14.26, 5.64), (-17.25, 4.82), (-18.68, 3.46),
        (-19.49, 1.65), (-19.17, -1.53), (-17.86, -3.29), (-14.66, -4.60), (-12.12, -7.86), (-9.28, -9.36), (-7.27, -9.78),
        (-7.27, -10.36), (13.27, -10.20)]
PARAPET = 26.4
TU0, TU1, TV = 13.1, 19.8, 3.0          # the tower: u from inside the body to 0.3 m inside the outline, half-width
TC = ((13.75 + TU1) / 2, 0.0)            # the steeple's axis over the tower's free square


def ring_band(m, ring, z0, z1, d):
    r = offset(ring, -d)
    assert simple(r), ("band folds", d)
    plinth(m, r, z0, z1, SHADE)


def body_windows(m):
    """Two tiers on every long side, the upper tier alone on the canted east walls and the apse."""
    for a, b in zip(BODY, BODY[1:] + BODY[:1]):
        L = math.dist(a, b)
        if L < 2.4:
            continue
        nu, nv = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
        ang, d = math.atan2(nv, nu), ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        if nu > .9:
            continue                                                         # the west wall: the tower and its flanks
        pts = [L / 2 + (k - 2) * 3.9 for k in range(5)] if L > 15 else [L / 2]
        for t in pts:
            o = (a[0] + d[0] * t, a[1] + d[1] * t)
            window(m, o, ang, 2.0 if L > 15 else 1.5, 20.7, 24.4, "round", SHADE, fw=.2, proud=.1, depth=.15, n=4, sill=True)
            if L > 15:
                window(m, o, ang, 1.4, 15.4, 18.4, "round", SHADE, fw=.18, proud=.08, depth=.12, n=3, sill=False)


def urn(m, x, y, z, s=1.0):
    lathe(m, x, y, [(z, .26 * s), (z + .25 * s, .26 * s), (z + .3 * s, .12 * s), (z + .7 * s, .32 * s), (z + 1.0 * s, .2 * s),
                    (z + 1.25 * s, .03)], STONE, 6)


def steeple(m):
    cu, cv = TC
    # the tower: plinth, string courses, a west door, round windows, the clock faces, belfry openings, cornice and balustrade
    box(m, TU0, TU1, -TV, TV, STREET - .25, 31.0, STONE)
    for z0, z1 in ((19.3, 19.7), (25.0, 25.5)):
        box(m, TU0 + .1, TU1 + .08, -TV - .08, TV + .08, z0, z1, SHADE)
    window(m, (TU1, 0), E, 1.6, STREET + .02, 17.6, "round", SHADE, fw=.28, proud=.12, depth=.25, pane=DOOR, n=4, sill=False, foot=.03)
    for ang, o in ((E, (TU1, 0)), (N, (cu, TV)), (S, (cu, -TV))):
        window(m, o, ang, 1.3, 21.0, 24.0, "round", SHADE, fw=.18, proud=.08, depth=.15, n=4)
        feat(m, o, ang, [(1.05 * math.cos(t), 27.5 + 1.05 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.05, .12,
             GILT)
        feat(m, o, ang, [(.92 * math.cos(t), 27.5 + .92 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.04, .15,
             DIAL)
        window(m, o, ang, 1.3, 28.9, 30.6, "round", SHADE, fw=.16, proud=.08, depth=.2, pane=LOUVRE, n=3, sill=False)
    box(m, TU0 + .5 - .25, TU1 + .25, -TV - .25, TV + .25, 30.95, 31.5, SHADE)            # cornice
    box(m, 13.6, TU1 + .05, -TV - .05, TV + .05, 31.45, 31.65, STONE)                     # balustrade plinth
    box(m, 13.68, TU1 - .02, -TV + .02, TV - .02, 32.25, 32.45, STONE)                                     # its rail
    for k in range(10):
        a = 13.9 + (TU1 - 14.2) * (k + .5) / 10
        for y in (-TV + .15, TV - .15):
            box(m, a - .1, a + .1, y - .1, y + .1, 31.6, 32.3, STONE)
    for k in range(9):
        b = -TV + .5 + (2 * TV - 1.0) * (k + .5) / 9
        for x in (13.8, TU1 - .15):
            box(m, x - .1, x + .1, b - .1, b + .1, 31.6, 32.3, STONE)
    for x in (13.9, TU1 - .2):
        for y in (-TV + .2, TV - .2):
            box(m, x - .25, x + .25, y - .25, y + .25, 31.62, 32.55, STONE)
            urn(m, x, y, 32.5)
    # Gibbs' first stage: square with a column at each corner, round openings, its cornice and urns
    h = 2.25
    box(m, cu - h, cu + h, cv - h, cv + h, 31.48, 37.7, STONE)
    for su in (-1, 1):
        for sv in (-1, 1):
            lathe(m, cu + su * (h + .05), cv + sv * (h + .05), [(31.7, .36), (32.0, .3), (36.9, .26), (37.25, .36)], STONE, 8)
    for ang in (E, W, N, S):
        o = (cu + h * math.cos(ang), cv + h * math.sin(ang))
        window(m, o, ang, 1.5, 32.6, 36.6, "round", SHADE, fw=.16, proud=.1, depth=.3, pane=LOUVRE, n=4, sill=False)
    box(m, cu - h - .45, cu + h + .45, cv - h - .45, cv + h + .45, 37.65, 38.2, SHADE)
    for su in (-1, 1):
        for sv in (-1, 1):
            urn(m, cu + su * (h + .1), cv + sv * (h + .1), 38.15, .9)
    # the octagonal stage, its openings and cornice
    r = 1.75 / math.cos(math.pi / 8)
    lathe(m, cu, cv, [(38.1, r + .2), (38.5, r + .2), (38.5, r), (42.6, r), (42.6, r + .3), (43.0, r + .3)], STONE, 8)
    for ang in (E, W, N, S):
        o = (cu + 1.75 * math.cos(ang), cv + 1.75 * math.sin(ang))
        window(m, o, ang, .9, 39.0, 42.0, "round", SHADE, fw=.14, proud=.08, depth=.25, pane=LOUVRE, n=3, sill=False)
    # the small square stage with oculi, the dome, the lantern, the obelisk spire and the vane
    q = 1.2
    box(m, cu - q, cu + q, cv - q, cv + q, 42.95, 46.0, STONE)
    box(m, cu - q - .2, cu + q + .2, cv - q - .2, cv + q + .2, 45.95, 46.3, SHADE)
    for ang in (E, W, N, S):
        o = (cu + q * math.cos(ang), cv + q * math.sin(ang))
        feat(m, o, ang, [(.45 * math.cos(t), 44.5 + .55 * math.sin(t)) for t in (math.tau * i / 8 for i in range(8))], -.05, .06,
             LOUVRE)
    lathe(m, cu, cv, [(46.25, 1.25), (46.9, 1.15), (47.6, .85), (48.0, .45)], LEAD, 8)
    lathe(m, cu, cv, [(47.95, .5), (49.6, .5), (49.6, .62), (49.9, .62)], STONE, 8)
    lathe(m, cu, cv, [(49.85, .45), (50.4, .4), (56.6, .07)], STONE, 4)
    lathe(m, cu, cv, [(56.5, .1), (56.75, .22), (57.0, .06)], GILT, 6)
    m.beam((cu, cv, 56.9), (cu, cv, 57.9), .04, GILT, 4)
    m.beam((cu - .1, cv, 57.55), (cu + .6, cv, 57.55), .03, GILT, 4)


def build(p):
    m = KitMesh()
    plinth(m, [(x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)) for x, y in p["outline"]],
           p["ground_min"] - .3, 14.05, SHADE)                                      # the base meets the lowest ground
    plinth(m, BODY, STREET - .2, PARAPET, STONE)
    ring_band(m, BODY, 19.3, 19.7, .07)                                              # string course
    ring_band(m, BODY, 24.9, 25.5, .14)                                              # cornice
    ring_band(m, BODY, PARAPET - .05, PARAPET + .12, .06)                            # parapet coping
    body_windows(m)
    # the low hipped lead roof over the nave, and the apse's
    eave = [(13.0, -9.8), (13.0, 9.5), (-6.6, 9.5), (-11.6, 5.0), (-11.6, -5.0), (-6.8, -9.4)]
    ridge = [(10.6, -.3), (10.6, .3), (-5.6, .3), (-7.4, .2), (-7.4, -.2), (-5.6, -.3)]
    mid = [(a[0] * .45 + b[0] * .55, a[1] * .45 + b[1] * .55) for a, b in zip(eave, ridge)]
    solid(m, [[(x, y, PARAPET - .2) for x, y in eave], [(x, y, 29.8) for x, y in mid], [(x, y, 31.7) for x, y in ridge]], LEAD)
    lathe(m, -14.9, .1, [(PARAPET - .25, 4.2), (27.4, 3.2), (28.4, 1.4), (28.6, .4)], LEAD, 10)
    # doors in the west wall either side of the tower
    for v in (-6.5, 6.3):
        u = 13.27 + (v + 10.2) / 20.09 * .13                                         # on the west wall
        window(m, (u, v), E, 1.5, STREET + .02, 17.4, "round", SHADE, fw=.24, proud=.1, depth=.2, pane=DOOR,
               n=4, sill=False, foot=.03)
        window(m, (u, v), E, 1.5, 20.7, 24.4, "round", SHADE, fw=.2, proud=.1, depth=.15, n=4)
    steeple(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
