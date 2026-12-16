"""York Water Gate, Victoria Embankment Gardens (c. 1626, for George Villiers's York House, attributed to Nicholas Stone; Historic
England 1237938, grade I; OSM way 1184091184, a chunk building: the gate replaces it).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_york_water_gate.py

The list entry: a tripartite monumental gateway of Portland stone. Its south front, once on the river: rusticated, a central archway
between smaller arched loggias, banded engaged Doric columns carrying a deep entablature, a large broken segmental pediment over the
raised centre, flanked by lions couchant; a flight of river steps in the central archway. Its north front: three arches with carved
cartouche keystones between pilasters carrying the entablature, and spiked ball finials on pedestals above. Wikipedia ("York
Watergate"): the pediment carries the Villiers arms. Here: the paved platform on the OSM outline, the four piers with their round
arch heads, the rusticated south face and its four banded columns, the entablature, the raised centre with the broken pediment and
a plain cartouche of arms, the two lions, and on the north front the pilasters, keystones and the finials. Nothing is lettered or
painted; the arms are a plain cartouche, and the arches' and piers' widths are proportioned to the LiDAR's masonry, not measured.

Heights from the EA 1 m LiDAR: the gardens at 2.5-3.2 m OD in front of the gate (the street behind it stands higher); the DSM over
the masonry 7.5-8.5 m OD, rising to 10.1 m OD over the raised centre (its cells lie about 2 m west of the OSM way, as along the
Embankment); the trees round it reach 24-26 m OD, so the top is cited (TOPS). Built in the gate's frame (u along the front, bearing
209 degrees; v toward the old river front, bearing 119 degrees), then turned into the survey frame.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import guard, plinth, run, to_uv, turn   # noqa: E402
from city_landmarks import box, lathe, pointed, slab_x, slab_y, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "york-water-gate"
INSCRIPTIONS = {}
TOPS = {"york-water-gate": (10.1, "EA LiDAR 1 m DSM over the gate's raised centre (10.1 m OD; its masonry 7.5-8.5 m OD); the "
                                  "survey's 24.0 m OD top is the trees round it")}
FINISH = {"yw-portland": "e3d6be", "yw-shade": "cdc0a8", "yw-paving": "b8ae9f"}
STONE, SHADE, PAVE = FINISH
STREET = 3.2               # the gardens' paths round it
TH = math.radians(-119)    # u along the front (bearing 209), v toward the river front (bearing 119)
F = 2.75                   # the platform
D = 1.5                    # the gate's half depth
ENT, CORN = 7.15, 8.3      # the entablature's foot and the cornice's top
PIERS = ((-4.25, -3.55), (-2.45, -1.1), (1.1, 2.45), (3.55, 4.25))
OPENINGS = ((-3.55, -2.45, 4.6), (-1.1, 1.1, 5.2), (2.45, 3.55, 4.6))     # u from, u to, springing


def head(a, b, zs, top):
    """An arch head in u-z, its round soffit from a to b, run .05 into the piers either side."""
    return [(a - .05, zs), (a, zs)] + pointed(a, b, zs, zs + (b - a) / 2, 6) + [(b, zs), (b + .05, zs), (b + .05, top), (a - .05, top)]


def lion(m, u, s):
    """A lion couchant on the cornice at u, lying along the front, its head toward the centre (s: the side, -1 or 1)."""
    z = CORN
    m.beam((u + s * .6, D - .45, z + .02), (u - s * .45, D - .45, z + .02), .24, STONE, 6, tip=.2)           # the body
    m.beam((u - s * .45, D - .45, z + .1), (u - s * .7, D - .38, z + .55), .17, STONE, 6, tip=.15)         # the head and mane
    for k in (-.08, .1):
        m.beam((u - s * .4, D - .45 + k, z + .03), (u - s * .85, D - .45 + k, z + .03), .06, STONE, 4)   # the forepaws
    m.beam((u + s * .58, D - .45, z + .1), (u + s * .95, D - .3, z + .05), .04, STONE, 4)                 # the tail


def york_water_gate(p):
    m = KitMesh()
    out = to_uv(p["outline"], TH)
    plinth(m, out, p["ground_min"] - .1, F, PAVE)                                       # the platform, on the OSM outline
    for a, b in PIERS:
        box(m, a, b, -D, D, F - .03, ENT, STONE)
    for a, b, zs in OPENINGS:
        slab_y(m, head(a, b, zs, ENT + .02), -D + .01, D - .01, STONE)
    # the river steps in the central archway, falling toward the old river
    slab_x(m, [(-.4, F - .02), (D + .3, F - .02), (D + .3, F + .15), (1.0, F + .15), (1.0, F + .3), (.3, F + .3), (.3, F + .45),
               (-.4, F + .45)], -1.05, 1.05, PAVE)
    # the south front: rusticated piers, banded Doric columns
    for a, b in PIERS:
        z = F + .1
        while z + .38 < ENT - .1:
            box(m, a + .03, b - .03, D - .01, D + .04, z, z + .38, SHADE)
            z += .5
    for u in (-3.9, -1.78, 1.78, 3.9):
        lathe(m, u, D + .05, [(F - .05, .3), (ENT + .03, .26)], STONE)
        for z in (F + .9, F + 1.9, F + 2.9, F + 3.9):
            lathe(m, u, D + .05, [(z, .34), (z + .28, .34)], STONE)
        box(m, u - .38, u + .38, D - .25, D + .45, ENT - .22, ENT + .06, SHADE)        # the capital
    # the entablature and cornice
    box(m, -4.35, 4.35, -D - .05, D + .48, ENT, CORN - .3, STONE)
    box(m, -4.5, 4.5, -D - .2, D + .62, CORN - .32, CORN, SHADE)
    # the raised centre, the broken segmental pediment and the arms in its gap
    box(m, -1.75, 1.75, -D + .1, D + .42, CORN - .02, 8.95, STONE)
    zc, r0, r1 = 7.81, 1.94, 2.19
    for s in (-1, 1):
        a0, a1 = math.acos(1.9 / r1), math.acos(.45 / r1)
        arc = [a0 + (a1 - a0) * i / 4 for i in range(5)]
        sec = [(s * r1 * math.cos(t), zc + r1 * math.sin(t)) for t in arc] + \
              [(s * r0 * math.cos(t), max(zc + r0 * math.sin(t), 8.93)) for t in reversed(arc)]
        slab_y(m, sec, D - .1, D + .5, SHADE)
    solid(m, [[(x, v, z) for x, z in ((0, 8.93), (.42, 9.2), (.46, 9.6), (.3, 9.95), (0, 10.1), (-.3, 9.95), (-.46, 9.6),
                                       (-.42, 9.2))] for v in (D + .2, D + .48)], STONE)  # the cartouche of arms
    for s in (-1, 1):
        lion(m, s * 3.0, s)
    # the north front: pilasters, keystones, and the ball finials on their pedestals
    for a, b in PIERS:
        c = (a + b) / 2
        box(m, c - .25, c + .25, -D - .07, -D + .02, F + .05, ENT + .02, SHADE)
        box(m, c - .25, c + .25, -D + .05, -D + .55, CORN - .04, CORN + .55, STONE)
        lathe(m, c, -D + .3, [(CORN + .53, .08), (CORN + .62, .2), (CORN + .8, .22), (CORN + .98, .2), (CORN + 1.06, .08)], STONE)
        m.beam((c, -D + .3, CORN + 1.02), (c, -D + .3, CORN + 1.35), .05, STONE, 4, tip=.005)            # the spike
    for a, b, zs in OPENINGS:
        c, top = (a + b) / 2, zs + (b - a) / 2
        box(m, c - .16, c + .16, -D - .08, -D + .02, top - .2, top + .25, SHADE)          # the keystone
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, york_water_gate, FINISH)
