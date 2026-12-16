"""St Vedast, Foster Lane (Wren, 1670-73 on the old walls; the tower 1695-98 and the steeple 1709-12, perhaps to Hawksmoor's design;
burnt in 1940 and rebuilt in near facsimile; Historic England 1064666, grade I; OSM way 356857428).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_vedast_foster_lane.py

A plain body behind Cheapside and the City's most baroque small steeple. The list entry gives the composition: a rectangular body with
a south aisle and a clerestory, the Portland stone west front to Foster Lane with its central doorway and two arched windows over it,
the rendered east end with three arched windows and a circular opening in its central attic, and the integral south-west tower of
Portland stone with arched and circular openings carrying a "particularly fine stone steeple". The steeple is stylised from the
Wikipedia article "St Vedast Foster Lane" (a small, lively three-tier baroque steeple): a stage whose faces curve in between paired
corner pilasters, a stage whose faces bow out, and an obelisk spire with a gilt ball and vane. Stage heights, window counts and
mouldings are stylised; the south side, rubble and brick in fact, is dressed like the rest here.

Built in the survey's frame (x east, y north), z metres OD. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey.json
and DSM probes): the ground 17.1-17.5 m OD; the south aisle's roof at about 27 m OD (y south of -3.5), the nave's walls 30-31 and its
ridge 33 running east-west; the tower's top about 42-44. The DSM puts the tower 2-3 m west of OSM's south-west corner (half of it
over Foster Lane's pavement), so the tower stands in the outline's south-west corner instead. The DSM loses the slender steeple: its
tip, 66.5 m OD (about 49 m over the lane), is a guess. No lettering.

Lane rule: every wall stands 0.3 m inside the outline (the plinth on it), so the doors, windows and bands (at most 0.2 m proud) stay
in.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import feat, guard, plinth, run, shape, window   # noqa: E402
from _chelsea_kit import offset, simple   # noqa: E402
from city_landmarks import box, clip, lathe, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-vedast-foster-lane"
FINISH = {"sv-stone": "e0d6c1", "sv-dress": "c7baa2", "sv-lead": "8c8a93", "sv-louvre": "4f4840", "sv-gilt": "d9a52a"}
STONE, DRESS, LEAD, LOUVRE, GILT = FINISH
DOOR = "bk-door"
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
STREET = 17.07                                  # the lowest ground
AISLE, NAVE, RIDGE = 26.4, 30.6, 33.2
NV0 = -3.6                                      # the nave's south wall (the aisle south of it)
TX0, TX1, TY0, TY1 = -12.22, -6.3, -7.65, -1.8    # the tower, in the outline's south-west corner
TC = ((TX0 + TX1) / 2, (TY0 + TY1) / 2)
TOWER = 41.2


def band(m, ring, z0, z1, d, c=DRESS):
    r = offset(ring, -d)
    assert simple(r), ("band folds", d)
    plinth(m, r, z0, z1, c)


def edges(ring):
    """Each edge as (start, unit direction, length, outward normal angle) of a CCW ring."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        yield a, d, L, math.atan2(-d[0], d[1])


def bowed(h, sag, n=4):
    """A square of half-side h about the origin whose sides bow out by sag (negative: curve in), CCW."""
    pts = []
    for k in range(4):
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        for i in range(n):
            t = -1 + 2 * i / n                                   # along the side from one corner towards the next
            out = h + sag * (1 - t * t)
            pts.append((out * c - h * t * s, out * s + h * t * c))
    return pts


def ring_at(pts, dx=0.0):
    return [(TC[0] + x * (1 + dx), TC[1] + y * (1 + dx)) for x, y in pts]


def body(m, BODY):
    plinth(m, BODY, STREET - .26, AISLE + .02, STONE)
    band(m, BODY, 20.6, 20.9, .08)
    band(m, BODY, AISLE - .3, AISLE + .25, .18)                                          # the aisle's cornice
    south = clip(BODY, lambda q: NV0 + .2 - q[1])
    plinth(m, offset(south, .25), AISLE + .2, AISLE + .55, LEAD)                         # its flat lead roof
    nave = clip(BODY, lambda q: q[1] - NV0)
    plinth(m, nave, AISLE + .1, NAVE + .02, STONE)
    band(m, nave, NAVE - .3, NAVE + .2, .15)
    xe = max(x for x, y in nave if abs(y - NV0) < .01)                                   # the east wall where it meets the nave
    vm = (NV0 + 8.1) / 2
    slab_x(m, [(NV0 - .1, NAVE + .15), (8.1, NAVE + .15), (vm, RIDGE)], TX0 + .2, xe - .5, LEAD)
    slab_x(m, [(NV0 - .02, NAVE + .1), (8.02, NAVE + .1), (vm, RIDGE + .35)], xe - .62, xe - .08, STONE)
    # the east end's attic over the gable, its circular opening
    feat(m, (xe - .35, vm), E, [(.8 * math.cos(t), NAVE + 1.25 + .8 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))],
         -.05, .4, DRESS)
    feat(m, (xe - .35, vm), E, [(.6 * math.cos(t), NAVE + 1.25 + .6 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))],
         -.04, .43, LOUVRE)
    # clerestory windows over the aisle roof
    for k in range(5):
        x = TX1 + 1.8 + k * 3.6
        window(m, (x, NV0), S, 1.2, AISLE + .9, NAVE - .5, "round", DRESS, fw=.15, proud=.08, depth=.12, n=4, sill=False)
    for a, d, L, ang in edges(BODY):
        if L < 15 and abs(ang) > 1:
            continue
        if abs(ang + math.pi / 2) < .3:                                                  # the south aisle's windows, east of the tower
            for k in range(4):
                t = 2.2 + k * (L - 4.4) / 3
                window(m, (a[0] + d[0] * t, a[1] + d[1] * t), ang, 1.7, 21.15, 25.4, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
        elif abs(ang - math.pi / 2) < .3:                                                # the north wall: four high windows
            for k in range(4):
                t = 4.5 + k * (L - 9.0) / 3
                window(m, (a[0] + d[0] * t, a[1] + d[1] * t), ang, 1.8, 22.6, 28.8, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
        elif abs(ang) < .3:                                                              # the east end: three arched windows
            for t, w, top in ((L * .2, 1.5, 25.8), (L * .5, 1.9, 28.6), (L * .8, 1.5, 28.0)):
                window(m, (a[0] + d[0] * t, a[1] + d[1] * t), ang, w, 21.0, top, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
    # the west front to Foster Lane: the doorway, two arched windows over it, a mullioned opening in the gable
    x0 = min(x for x, y in BODY)
    wc = (TY1 + 8.4) / 2
    window(m, (x0, wc), W, 1.8, STREET + .68, 21.0, "square", DRESS, fw=.32, proud=.14, depth=.25, pane=DOOR, sill=False, foot=.03)
    feat(m, (x0, wc), W, [(-1.5, 21.05), (1.5, 21.05), (1.5, 21.4), (-1.5, 21.4)], -.05, .2, DRESS)
    for dy in (-2.2, 2.2):
        window(m, (x0, wc + dy), W, 1.4, 22.2, 26.0, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
    window(m, (x0, wc), W, 1.8, 27.2, 29.8, "square", DRESS, fw=.16, proud=.1, depth=.15, lights=2, sill=False)


def tower(m):
    cu, cv = TC
    box(m, TX0, TX1, TY0, TY1, STREET - .24, TOWER + .02, STONE)
    for z0, z1 in ((20.64, 20.92), (AISLE - .26, AISLE + .22), (33.6, 33.95)):
        box(m, TX0 - .12, TX1 + .12, TY0 - .12, TY1 + .12, z0, z1, DRESS)
    window(m, (TX0, cv), W, 1.5, STREET + .68, 20.3, "round", DRESS, fw=.3, proud=.14, depth=.3, pane=DOOR, n=4, sill=False, foot=.03)
    for ang, o in ((W, (TX0, cv)), (S, (cu, TY0))):
        window(m, o, ang, 1.1, 22.0, 25.4, "round", DRESS, fw=.18, proud=.1, depth=.15, n=4)
        feat(m, o, ang, [(.75 * math.cos(t), 30.0 + .75 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.05, .14,
             DRESS)
        feat(m, o, ang, [(.55 * math.cos(t), 30.0 + .55 * math.sin(t)) for t in (math.tau * i / 12 for i in range(12))], -.04, .17,
             LOUVRE)
    for ang, o in ((W, (TX0, cv)), (E, (TX1, cv)), (N, (cu, TY1)), (S, (cu, TY0))):
        window(m, o, ang, 1.6, 35.0, 40.0, "round", DRESS, fw=.2, proud=.12, depth=.35, pane=LOUVRE, n=4, sill=True)
    box(m, TX0 - .25, TX1 + .25, TY0 - .25, TY1 + .25, TOWER - .02, TOWER + .6, DRESS)   # the cornice
    box(m, TX0 + .02, TX1 - .02, TY0 + .02, TY1 - .02, TOWER + .58, TOWER + 1.5, STONE)  # the parapet
    box(m, TX0 - .08, TX1 + .08, TY0 - .08, TY1 + .08, TOWER + 1.48, TOWER + 1.7, DRESS)
    for x in (TX0 + .4, TX1 - .4):                                                        # corner urns
        for y in (TY0 + .4, TY1 - .4):
            lathe(m, x, y, [(TOWER + 1.68, .22), (TOWER + 1.9, .14), (TOWER + 2.3, .32), (TOWER + 2.75, .22), (TOWER + 3.0, .04)],
                  STONE, 6)


def steeple(m):
    """The concave stage between paired pilasters, the convex stage, the obelisk spire, the ball and the vane."""
    cu, cv = TC
    z = TOWER + 1.68
    plinth(m, ring_at(bowed(2.15, 0)), z - .02, z + .6, DRESS)                            # the base
    z += .58
    plinth(m, ring_at(bowed(1.95, -.55, 6)), z, z + 6.2, STONE)                           # the concave stage
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for side in (-1, 1):                                                              # paired pilasters at each corner
            for off in (1.75, 1.1):
                x, y = 1.95 * c - side * off * s, 1.95 * s + side * off * c
                px, py = cu + (x if off == 1.75 else x - .25 * c), cv + (y if off == 1.75 else y - .25 * s)
                lift = .02 if side > 0 and off == 1.75 else 0                    # the corner pairs overlap: no shared top or foot
                box(m, px - .17, px + .17, py - .17, py + .17, z - .01 - lift, z + 6.15 + lift, DRESS)
        o = (cu + 1.42 * c, cv + 1.42 * s)                                                # the arched opening, in the hollow
        feat(m, o, a, shape("round", -.45, .45, z + 1.0, z + 4.9, .14), -.3, .1, DRESS)
        feat(m, o, a, shape("round", -.45, .45, z + 1.0, z + 4.9), -.27, .14, LOUVRE)
    plinth(m, ring_at(bowed(2.35, 0)), z + 6.15, z + 6.85, DRESS)                         # its entablature
    z += 6.8
    plinth(m, ring_at(bowed(1.55, 0)), z, z + .4, STONE)
    z += .38
    plinth(m, ring_at(bowed(1.3, .4, 6)), z, z + 4.2, STONE)                              # the convex stage
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for side in (-1, 1):
            x, y = 1.3 * c - side * 1.3 * s, 1.3 * s + side * 1.3 * c
            box(m, cu + x - .16, cu + x + .16, cv + y - .16, cv + y + .16, z - .01, z + 4.15, DRESS)
        o = (cu + 1.62 * c, cv + 1.62 * s)
        feat(m, o, a, shape("round", -.3, .3, z + .9, z + 3.3), -.4, .1, LOUVRE)
    plinth(m, ring_at(bowed(1.55, .35, 6)), z + 4.15, z + 4.75, DRESS)
    z += 4.7
    lathe(m, cu, cv, [(z, .95), (z + .5, .95), (z + .5, .78), (z + 9.6, .1)], STONE, 4)  # the obelisk spire
    tip = z + 9.5
    lathe(m, cu, cv, [(tip - .05, .06), (tip + .15, .26), (tip + .45, .06)], GILT, 6)
    m.beam((cu, cv, tip + .4), (cu, cv, tip + 1.6), .035, GILT, 4)
    m.beam((cu - .1, cv, tip + 1.25), (cu + .6, cv, tip + 1.25), .03, GILT, 4)


def build(p):
    m = KitMesh()
    plinth(m, p["outline"], p["ground_min"] - .3, STREET + .65, DRESS)                  # the base meets the lowest ground
    BODY = offset(p["outline"], .3)
    assert simple(BODY)
    body(m, BODY)
    tower(m)
    steeple(m)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
