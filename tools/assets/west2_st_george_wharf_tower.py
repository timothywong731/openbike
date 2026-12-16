"""St George Wharf Tower, Vauxhall (Broadway Malyan, 2010-14; 181 m, 50 storeys of flats; not listed; OSM way 184057015), from open
data.

python tools/assets/build_assets.py west2_st_george_wharf_tower

Survey (lm164_west2_survey.json "st-george-wharf-tower", --route chelsea-bridge-westminster: +y faces north-west, across the river to
Millbank). The plan is the OSM outline, a near-round faceted ring about 34 m across. From the EA LiDAR DSM on a 1 m grid: the riverside
ground at 4.3-5 m OD, the outer edge of the crown at 151 m OD, the crown stepping up towards its centre (157, 163, 170, 175 m) and
the top at 184.6 m OD over the turbine. So the shaft stops at 151 m and four of its five glass petals rise on as blades to staggered
heights (155-167 m), spiralling up round a central drum that carries the wind turbine crown: the drum's open sheath of fins and a
five-bladed rotor on a short nacelle. The petals' order round the spiral, the drum's radius and the rotor's size are guessed to fit
the DSM's steps.

Facade (from general knowledge of the building, no photograph used): blue-green glass on the Heritage Window glazing (it lights at
night), a pale spandrel band at every 3.2 m storey, a light fin up each joint between petals and a darker double-height lobby at
the foot. No lettering, no logo.

Lane rule: everything stands on or inside the OSM outline (the spandrels stand 3 cm proud from 14 m OD up); no rideable road passes
(guard()).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west2_kit import glass, guard, lathe, plinth, ringband, run   # noqa: E402
from _tower import ccw, grow   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-george-wharf-tower"
INSCRIPTIONS = {}
FINISH = {"sg-band": "d9dcd8", "sg-fin": "c4c8c6", "sg-lobby": "3f4a50", "sg-roof": "9a9ea0", "sg-steel": "b8bcbc",
          "sg-base": "b9b2a2"}
BAND, FIN, LOBBY, ROOF, STEEL, BASE = FINISH
G = 4.9                                       # the riverside walk's level, m OD
LOBBY_TOP = 11.3                              # the double-height entrance storey (guessed)
FLOOR = 3.2
PETALS = (151.0, 155.0, 159.0, 163.0, 167.0)  # the five petals' tops, spiralling round (DSM 151-170)
PHASE = math.radians(18.0)                    # where the first joint between petals falls (guessed)
DRUM_R, DRUM_TOP = 7.5, 172.0                 # the central drum
SHEATH_TOP, HUB_Z, BLADE = 179.0, 180.4, 4.1  # the turbine crown: its sheath of fins, the rotor's hub and blade length


def hit(ring, a):
    """How far the ray from the origin at bearing a runs to the ring's edge."""
    d = (math.cos(a), math.sin(a))
    best = 0.0
    for p, q in zip(ring, ring[1:] + ring[:1]):
        ex, ey = q[0] - p[0], q[1] - p[1]
        den = d[0] * ey - d[1] * ex
        if abs(den) > 1e-9:
            t, s = (p[0] * d[1] - p[1] * d[0]) / den, (p[0] * ey - p[1] * ex) / den
            if 0 <= t <= 1 and s > 0:
                best = max(best, s)
    return best


def wedge(ring, a0, a1, shrink, r_in):
    """The part of the ring between bearings a0 and a1 (each pulled in by shrink radians), from r_in out to the ring's edge."""
    a0, a1 = a0 + shrink, a1 - shrink
    span = (a1 - a0) % math.tau
    ang = lambda p: (math.atan2(p[1], p[0]) - a0) % math.tau
    outer = sorted([p for p in ring if 1e-6 < ang(p) < span - 1e-6]
                   + [(hit(ring, a) * math.cos(a), hit(ring, a) * math.sin(a)) for a in (a0, a1)], key=ang)
    return ccw(outer + [(r_in * math.cos(a1), r_in * math.sin(a1)), (r_in * math.cos(a0), r_in * math.sin(a0))])


def rotor(m, z):
    """The turbine: a nacelle across the crown, a hub and five blades in the vertical plane facing +y."""
    lathe(m, 0, 0, [(z - 1.6, .5), (z - .4, .5)], STEEL, 6)                      # the mast from the drum's cap
    m.beam((0, -1.6, z), (0, 1.0, z), .55, STEEL, 8)                            # the nacelle
    m.beam((0, .97, z), (0, 1.7, z), .5, STEEL, 8, tip=.12)                     # the hub's nose
    for k in range(5):
        a = math.tau * k / 5 + math.pi / 2
        m.beam((.3 * math.cos(a), 1.15, z + .3 * math.sin(a)), (BLADE * math.cos(a), 1.15, z + BLADE * math.sin(a)), .26, FIN, 4, tip=.05)


def build(p):
    m = KitMesh()
    ring = ccw([tuple(q) for q in p["outline"]])
    plinth(m, ring, p["ground_min"] - .3, G, BASE)                               # the base meets the lowest ground
    glass(m, grow(ring, -.5), G - .02, LOBBY_TOP)                                # the lobby, set back under the first floor
    ringband(m, ring, .02, LOBBY_TOP - .6, LOBBY_TOP + .2, LOBBY)                # its dark fascia
    joints = [PHASE + math.tau * k / 5 for k in range(5)]
    # the shaft: glass, a spandrel band at every storey, a coping where the first petal stops
    glass(m, ring, LOBBY_TOP + .15, PETALS[0])
    z = LOBBY_TOP + FLOOR
    while z < PETALS[0] - 1.2:
        ringband(m, ring, .03, z - .25, z + .25, BAND)
        z += FLOOR
    ringband(m, ring, .08, PETALS[0] - .35, PETALS[0] + .2, ROOF)
    # the other four petals rise on as glass blades round the drum, each to its own top with a coping
    for k in range(1, 5):
        w = wedge(ring, joints[k], joints[(k + 1) % 5] + (math.tau if k == 4 else 0), .004, DRUM_R - 1.0)
        glass(m, w, PETALS[0] + .1, PETALS[k])
        ringband(m, w, .08, PETALS[k] - .35, PETALS[k] + .25, ROOF)
    # a light fin up each joint, standing out of the face
    for k, a in enumerate(joints):
        r = hit(ring, a) - .1
        top = min(PETALS[k], PETALS[k - 1]) + .6
        m.beam((r * math.cos(a), r * math.sin(a), LOBBY_TOP), (r * math.cos(a), r * math.sin(a), top), .22, FIN, 4)
    # the drum and the turbine crown
    lathe(m, 0, 0, [(PETALS[0] - 1.0, DRUM_R), (DRUM_TOP, DRUM_R)], ROOF, 12)
    lathe(m, 0, 0, [(DRUM_TOP - .05, DRUM_R + .25), (DRUM_TOP + .5, DRUM_R + .25)], BAND, 12)
    for k in range(10):                                                         # the sheath's fins
        a = math.tau * k / 10
        x, y = (DRUM_R - .4) * math.cos(a), (DRUM_R - .4) * math.sin(a)
        m.beam((x, y, DRUM_TOP + .4), (.35 * x, .35 * y, SHEATH_TOP), .2, FIN, 4)
    lathe(m, 0, 0, [(DRUM_TOP + .45, 2.0), (SHEATH_TOP - .5, 1.2)], STEEL, 8)   # the turbine's column
    rotor(m, HUB_Z)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
