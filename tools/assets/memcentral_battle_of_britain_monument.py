"""The Battle of Britain Monument, Victoria Embankment (Paul Day's sculpture on Christopher Rule's adaptation of an old smoke outlet,
unveiled 2005; OSM node 25507034). A node, not a chunk building: sited by heritage.json alone, replacing no footprint. Not listed.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_battle_of_britain_monument.py

Wikipedia ("Battle of Britain Monument, London"): bronze and granite, about 25 m long; a panelled granite structure, once a smoke
outlet for the steam underground railway, with a walkway running obliquely through its middle; high-relief bronze panels of the
battle line the walkway, the centrepiece a roughly life-size group of airmen scrambling for their aircraft; bronze plaques on the
outside list the 2,937 airmen. Here: a low step on a 25 by 2.8 m plan about the node along the river wall (the LiDAR DSM's strip is
2.5-3 m wide), the two granite ranges either side of the oblique walkway, their panelled faces and coping, rows of bronze name
plaques outside, and bronze reliefs of figures and aircraft on the walkway's two walls, the scrambling airmen on the north wall. The
figures are stylised faceted forms (controller ruling R5, no image pipeline), not copied from any photograph; no names or lettering.

Heights from the EA 1 m LiDAR: the pavement at 4.5-4.7 m OD (DTM); the DSM's strip over the granite at 7.0-7.1 m OD (the survey's
top over the node-centred plan, 6.4 m OD: the DSM's strip lies 1.5 m west of the node, as the LiDAR does along this stretch). The
coping is set at 7.3 m OD. Built in the monument's frame (u along the river wall, bearing 7.5 degrees; v across, +v toward the
road), then turned into the survey frame.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import guard, plinth, run, to_uv, turn   # noqa: E402
from city_landmarks import box, prism   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "battle-of-britain-monument"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"bb-granite": "aaa39d", "bb-dark": "948d87", "bb-bronze": "59504e"}
GRANITE, DARK, BRONZE = FINISH
STREET = 4.75              # Victoria Embankment's carriageway beside it (the graph's road height)
TH = math.radians(82.5)    # u along the river wall, bearing 7.5
G = 4.6                    # the pavement (DTM median)
L, HV = 12.4, 1.3          # the ranges' half length and half width
CUT = ((-1.7, -HV), (-.3, HV))   # the south range's north end; the north range's south end is CUT moved 2.0 m along u
TOP = 7.3


def relief(m, p0, p1, figures, k, sgn):
    """Bronze relief on the walkway wall from p0 to p1 (u, v), standing proud of it into the walkway (toward sgn * u)."""
    du, dv = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(du, dv)
    tu, tv = du / length, dv / length
    nu, nv = tv, -tu                                                  # the wall's normal, into the walkway
    if nu * sgn < 0:
        nu, nv = -nu, -nv
    at = lambda t, d, z: (p0[0] + tu * t * length + nu * d, p0[1] + tv * t * length + nv * d, z)
    lo, hi = G + .5, TOP - .45
    prism(m, [at(.06, -.04, 0)[:2], at(.94, -.04, 0)[:2], at(.94, .03 + .004 * k, 0)[:2], at(.06, .03 + .004 * k, 0)[:2]],
          lo, hi, BRONZE)                                             # the panel's ground
    for t, lean, h in figures:
        foot, head = at(t, .03, lo + .05), at(t + lean, .03, lo + h)
        m.beam(foot, head, .13, BRONZE, 6, tip=.1)                    # a body, running or standing
        m.beam(at(t + lean, .04, lo + h - .02), at(t + lean, .04, lo + h + .18), .1, BRONZE, 6, tip=.07)   # the head
        m.beam(at(t + lean * .7, .04, lo + h * .72), at(t + lean * 1.6 + .06, .04, lo + h * .85), .05, BRONZE, 4)   # an arm
    if k == 0:                                                        # an aircraft overhead: fuselage, wing, tail
        m.beam(at(.25, .05, hi - .35), at(.75, .05, hi - .22), .1, BRONZE, 6, tip=.05)
        m.beam(at(.46, .05, hi - .32), at(.5, .14, hi - .26), .3, BRONZE, 4)


def grow(ring, su, sv):
    """The ring scaled about its centre, su along and sv across."""
    cu = sum(u for u, _ in ring) / len(ring)
    return [(cu + (u - cu) * su, v * sv) for u, v in ring]


def battle_of_britain(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .1, G + .2, DARK)            # the step, on the plan
    south = [(-L, -HV), CUT[0], CUT[1], (-L, HV)]
    north = [(CUT[0][0] + 2.0, CUT[0][1]), (L, -HV), (L, HV), (CUT[1][0] + 2.0, CUT[1][1])]
    for ring in (south, north):
        prism(m, ring, G + .18, G + .55, DARK)                                          # the plinth course
        prism(m, grow(ring, .995, .97), G + .53, TOP - .2, GRANITE)
        prism(m, grow(ring, 1.004, 1.03), TOP - .22, TOP - .08, DARK)                    # the coping
        prism(m, grow(ring, .99, .95), TOP - .1, TOP, GRANITE)
    # the panelled faces: piers between the panels, bronze name plaques in rows on both long faces
    for side in (-1, 1):
        v0 = side * HV * .97
        for u0, u1 in ((-L + .3, CUT[0][0] - .4), (CUT[1][0] + 2.4, L - .3)):
            n = max(1, int((u1 - u0) / 1.5))
            for i in range(n + 1):
                u = u0 + (u1 - u0) * i / n
                box(m, u - .12, u + .12, *sorted((v0 - side * .02, v0 + side * .06)), G + .54, TOP - .21, DARK)
            for i in range(n):
                u = u0 + (u1 - u0) * (i + .5) / n
                for z0 in (G + .9, G + 1.75):
                    box(m, u - .45, u + .45, *sorted((v0 - side * .02, v0 + side * .035)), z0, z0 + .65, BRONZE)
    # the walkway's two walls: the battle on the south one, the airmen scrambling on the north one
    relief(m, CUT[0], CUT[1], [(.2, .03, 1.3), (.5, -.02, 1.25), (.78, .02, 1.35)], 0, 1)
    n0, n1 = (CUT[1][0] + 2.0, CUT[1][1]), (CUT[0][0] + 2.0, CUT[0][1])
    relief(m, n0, n1, [(.16, .1, 1.55), (.34, .12, 1.5), (.55, .1, 1.6), (.74, .14, 1.45)], 1, -1)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, battle_of_britain, FINISH)
