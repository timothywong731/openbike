"""The Lloyd's building, Lime Street (Richard Rogers Partnership, 1978-86; Historic England 1405493, Grade I), from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_lloyds_building.py

The plan is the OSM outline (way 23988892, lm162_city_survey.json): the office block's rectangle with the service towers standing out
of it. Built square to its walls (64 degrees round from the survey frame: +u runs NNE, +v WNW). The heights are the EA LiDAR DSM over
it, above the ground at 15.6 m OD: the office floors step up from 40 m (the WNW half of the SSW end) and 53 m (its ESE half) to 67 m
over the rest; the atrium's glass barrel vault crests at 80 m along the block's long axis; the towers top out at 87 m with the cranes
to 92 m, the lowest (SSW) at 73 m. The list entry gives the composition: a glass-walled office block round a central atrium under a
barrel vault, six satellite towers of stainless-steel-clad lavatory pods, glass lifts and round stair towers, the services carried
outside in steel ducts, and blue gantry cranes on the towers. Five towers are in the OSM outline; the sixth is a short one within the
ENE corner. Floor heights, pod and column spacing are stylised from look-only Commons photographs. Everything stands inside the
outline; the cranes' jibs turn in over the roofs.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lm162_city import run, turn, turn_mesh

NAME = "lloyds-building"
FINISH = {"ll-steel": "bdbcc2", "ll-steel-dark": "6f6e77", "ll-concrete": "c9c1b4", "ll-glass": "a3b0b6", "ll-lift": "56656e",
          "ll-blue": "3e6cb4", "ll-shadow": "5a5a60"}
INSCRIPTIONS = {}
THETA = 64.0                      # the walls' bearing round from the survey frame

MAIN = (-34.4, 35.4, -22.6, 26.9)
# office tiers (u0, u1, v0, v1, top over the ground), each inside the one before
TIERS = [(-34.4, 35.4, -22.6, 26.9, 40.0), (-34.3, 35.3, -22.5, -1.5, 52.6), (-14.0, 35.2, -22.4, 26.8, 53.0),
         (-3.0, 35.1, -22.3, 26.7, 67.0), (-13.9, -2.9, -22.25, -1.6, 66.6)]
VAULT = (-15.0, 21.0, -2.0, 13.0, 67.0, 80.0)
# towers (u0, u1, v0, v1, shaft top, crane, foot over the ground or None for the street)
TOWERS = [(11.0, 18.6, 27.0, 37.3, 87.0, True, None), (2.5, 20.9, -33.5, -22.9, 87.0, True, None),
          (35.7, 48.3, -16.8, -2.9, 85.0, True, None), (-47.2, -34.9, -22.8, -9.0, 73.0, True, None),
          (-43.5, -34.9, -8.2, 6.9, 45.0, False, None), (28.0, 34.6, 18.0, 26.3, 76.0, False, 60.0)]
FLOOR = 3.9


def office(m, u0, u1, v0, v1, z0, z1, k):
    """A glass storey stack: proud floor-edge bands, the glass set back between them, a parapet."""
    from city_landmarks import box
    e = .012 * k
    z = z0
    while z < z1 - 1:
        box(m, u0 + e, u1 - e, v0 + e, v1 - e, z, z + .55, "ll-concrete")
        top = min(z + FLOOR, z1)
        box(m, u0 + .35, u1 - .35, v0 + .35, v1 - .35, z + .5, top + .03, "ll-glass", True)
        z = top
    box(m, u0 + e + .02, u1 - e - .02, v0 + e + .02, v1 - e - .02, z1 - .02, z1 + 1.1, "ll-steel-dark")


def columns(m, u0, u1, v0, v1, z0, z1):
    """The exposed concrete columns round the block's face, 7.2 m apart, standing 0.15 m proud of the floor bands."""
    from city_landmarks import box
    for a, b, fixed, along_u in ((u0, u1, v0, True), (u0, u1, v1, True), (v0, v1, u0, False), (v0, v1, u1, False)):
        n = max(1, round((b - a) / 7.2))
        for i in range(0 if along_u else 1, n + 1 if along_u else n):   # the corner columns stand on the u faces
            c = a + .5 + (b - a - 1) * i / n
            out = -1 if fixed in (v0, u0) else 1
            lo, hi = sorted((fixed - out * .443, fixed + out * .153))
            if along_u:
                box(m, c - .337, c + .337, lo, hi, z0, z1, "ll-concrete")
            else:
                box(m, lo, hi, c - .337, c + .337, z0, z1, "ll-concrete")


def tower(m, u0, u1, v0, v1, base, top, crane, centre):
    """A service tower: its dark shaft, a round concrete stair drum and a glass lift in a strip along the outer face, the rest
    stacked with stainless pods a floor apart, round steel ducts up its two sides, a plant room and a blue gantry crane."""
    from city_landmarks import box, lathe, rod
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    w, d = u1 - u0, v1 - v0
    box(m, u0 + .9, u1 - .9, v0 + .9, v1 - .9, base - .08, top + .2, "ll-steel-dark")          # the shaft behind the pods
    # the outward side: which face looks away from the block. Built in (s, t): s along the outer face, t from the inner face (0)
    # to the outer (depth); the pods face out beside the round stair drum, the glass lift stands at the back
    du, dv = cu - centre[0], cv - centre[1]
    along_u = abs(du) / w < abs(dv) / d      # the tower stands out along v: its outer face runs along u
    span, depth = (w, d) if along_u else (d, w)
    out = (dv if along_u else du) > 0

    def at(s0, s1, t0, t1):
        """The (s, t) rectangle as u0, u1, v0, v1."""
        a, b = sorted(((v0 + t0, v0 + t1) if out else (v1 - t1, v1 - t0)) if along_u else ((u0 + t0, u0 + t1) if out else (u1 - t1, u1 - t0)))
        c, e = ((u0 + s0, u0 + s1) if along_u else (v0 + s0, v0 + s1))
        return (c, e, a, b) if along_u else (a, b, c, e)

    def point(s, t):
        a, b, c, e = at(s, s, t, t)
        return a, c
    r = min(span * .22, depth * .3)
    x, y = point(r + .3, depth - r - .3)
    lathe(m, x, y, [(base - .1, r), (top + 3.4, r)], "ll-concrete", 12)                          # the stair drum
    box(m, *at(span * .3, span * .7, .3, 2.9), base - .12, top + 1.9, "ll-lift", True)             # the glass lift
    pods = at(2 * r + .9, span - .3, 3.1, depth - .3)
    z = base + 4.0
    while z + 3.2 < top:      # the stainless lavatory pods, one a floor
        box(m, *pods, z, z + 2.5, "ll-steel")
        z += 3.6
    for s in (2 * r + .5, span - .55):   # round ducts up the outer face, either side of the pods
        x, y = point(s, depth - .55)
        lathe(m, x, y, [(base - .14, .45), (top + 2.9, .45)], "ll-steel", 8)
    box(m, u0 + .5, u1 - .5, v0 + .5, v1 - .5, top + .15, top + 2.6, "ll-steel")         # the plant room
    if not crane:
        return
    # the blue gantry crane over the plant room: two legs, the beam across the tower's length, a raised jib and the cab
    half = (w if not along_u else d) / 2 - .8
    long_v = not along_u
    ends = [(cu, cv + s * half) if long_v else (cu + s * half, cv) for s in (-1, 1)]
    zb = top + 4.6
    for x, y in ends:
        rod(m, (x, y, top + 2.5), (x, y, zb), .26, "ll-blue", 4)
    rod(m, (*ends[0], zb), (*ends[1], zb), .36, "ll-blue", 4)
    tip = (cu + .45 * (ends[1][0] - cu), cv + .45 * (ends[1][1] - cv), zb + 1.8)
    rod(m, (ends[0][0] + .1 * (cu - ends[0][0]), ends[0][1] + .1 * (cv - ends[0][1]), zb + .2), tip, .2, "ll-blue", 4)
    x, y = ends[0]
    box(m, x - .7, x + .7, y - .7, y + .7, top + 3.0, top + 4.2, "ll-blue")


def ducts(m, base, g):
    """The services' round steel ducts climbing the block's faces beside the towers."""
    from city_landmarks import lathe
    u0, u1, v0, v1 = MAIN
    for u, v, top in ((9.6, v1, 67), (20.4, v1, 67), (u1, 1.0, 67), (u1, -19.5, 67), (1.0, v0, 67), (23.0, v0, 67),
                      (u0, 15.0, 40), (u0, 22.0, 40)):
        lathe(m, u, v, [(base - .06, .4), (g + top + .9, .4)], "ll-steel", 8)


def build(p):
    from city_landmarks import box, lathe, slab_x
    from urban import KitMesh
    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .3
    # check the plan: every part inside the OSM outline turned square
    from city_landmarks import inside
    plan = turn(p["outline"], -THETA)
    for u0, u1, v0, v1, *_ in TIERS + TOWERS:
        assert all(inside(q, plan) for q in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))), (u0, u1, v0, v1)
    for k, (u0, u1, v0, v1, top) in enumerate(TIERS):
        z0 = base if k == 0 else g + TIERS[0][4] - 1.0 + k * .07
        office(m, u0, u1, v0, v1, z0, g + top, k)
        columns(m, u0, u1, v0, v1, z0 - .02, g + top + .6 + k * .03)
    u0, u1, v0, v1 = MAIN
    for u in (2.0, 12.0, 21.0):   # plant and its ducts on the top roof
        box(m, u - 2.5, u + 2.5, 15.5, 22.5, g + 67.5, g + 70.2, "ll-steel")
        lathe(m, u + 3.4, 19.0, [(g + 67.4, .55), (g + 69.6, .55)], "ll-steel-dark", 8)
    box(m, u0 + .2, u1 - .2, v0 + .2, v1 - .2, base - .04, g + 4.2, "ll-shadow")                  # the dark street level behind the columns
    # the atrium's barrel vault over the office roof, glass, with its steel end arches
    a0, a1, b0, b1, zs, zc = VAULT
    half, mid = (b1 - b0) / 2, (b0 + b1) / 2
    arc = [(mid - half * math.cos(math.pi * i / 8), g + zs + (zc - zs) * math.sin(math.pi * i / 8)) for i in range(9)]
    slab_x(m, [(b0, g + zs - .5)] + arc + [(b1, g + zs - .5)], a0, a1, "ll-glass")
    for u in (a0 - .3, a1 - .05) + tuple(a0 + (a1 - a0) * i / 6 for i in range(1, 6)):
        outer = [(mid - (half + .25) * math.cos(math.pi * i / 8), g + zs + (zc - zs + .25) * math.sin(math.pi * i / 8)) for i in range(9)]
        slab_x(m, outer + list(reversed(arc[1:-1])), u, u + .35, "ll-steel")
    centre = ((u0 + u1) / 2, (v0 + v1) / 2)
    for u0_, u1_, v0_, v1_, top, crane, foot in TOWERS:
        tower(m, u0_, u1_, v0_, v1_, base if foot is None else g + foot, g + top, crane, centre)
    ducts(m, base, g)
    return turn_mesh(m, THETA)


if __name__ == "__main__":
    run(NAME, build, FINISH)
