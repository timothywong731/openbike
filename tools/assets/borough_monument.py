"""The Monument to the Great Fire of London, Fish Street Hill (Wren and Hooke, 1671-77; Historic England 1193901, grade I; OSM
way 3374550, mapped as a building: its pedestal's 8.2 m square).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/borough_monument.py

A fluted Doric column of Portland stone, 202 ft (61.6 m) to the top of the gilt flaming urn (Wikipedia, "Monument to the Great Fire
of London"), on a square pedestal: a stepped base, the die with its moulded base and cornice, Cibber's relief panel on the west face
and the inscription panels on the other three (left blank: no lettering). Over the capital's abacus, the viewing gallery inside its
19th-century iron cage, the drum and its small dome, and the gilt urn of flames. Proportions after the usual description of the
column (a 40 ft pedestal, the 120 ft column with its base and capital, 15 ft across, and 42 ft of drum and urn), stylised.

Built in the pedestal's frame: u and v along the OSM square's sides (22.2 degrees south of east), z metres OD, then turned into the
survey frame. The EA 1 m DTM puts the ground at 10.3-11.1 m OD (the street falls south towards the river); the top is the ground
by Fish Street Hill (10.7) plus 61.6 m, 72.3 m OD, against the DSM's 72.1. Everything stands inside the OSM square.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import feat, plinth, rect, run, to_uv, turn   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "monument"
FINISH = {"mo-stone": "d8ccb4", "mo-shade": "bcae95", "mo-dark": "a89a82", "mo-iron": "57565c", "mo-gilt": "d9a52a"}
STONE, SHADE, DARK, IRON, GILT = FINISH
TH = math.radians(-22.2)
GROUND = 10.72
TOP = GROUND + 61.6
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2


def fluted(m, z0, z1, r0, r1, flutes=20):
    """The shaft: flutes meeting in sharp arrises, as rings of 3 points a flute, tapering from r0 to r1 with a slight entasis."""
    levels = [(z0, r0), (z0 + (z1 - z0) * .35, r0 * .995), (z1, r1)]
    rings = []
    for z, r in levels:
        ring = []
        for i in range(flutes):
            a = math.tau * i / flutes
            for t, k in ((0, 1.0), (1 / 3, .955), (2 / 3, .955)):
                b = a + t * math.tau / flutes
                ring.append((r * k * math.cos(b), r * k * math.sin(b), z))
        rings.append(ring)
    solid(m, rings, STONE)


def flame(m, a, lean, z0, h, r):
    """A gilt tongue of flame rising from the urn's mouth, leaning out at angle a."""
    x, y = .35 * math.cos(a), .35 * math.sin(a)
    m.beam((x, y, z0), (x + lean * math.cos(a), y + lean * math.sin(a), z0 + h), r, GILT, 5, tip=.03)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    plinth(m, to_uv(p["outline"], TH), G - .3, 11.35, SHADE)            # the base meets the lowest ground (10.3 m OD)
    box(m, -3.75, 3.75, -3.75, 3.75, 11.3, 11.7, STONE)                  # a step
    box(m, -3.5, 3.5, -3.5, 3.5, 11.65, 12.4, SHADE)                     # the die's moulded base
    box(m, -3.3, 3.3, -3.3, 3.3, 12.35, 21.9, STONE)                     # the die
    box(m, -3.5, 3.5, -3.5, 3.5, 21.85, 22.4, SHADE)                     # its cornice, in two steps
    box(m, -3.62, 3.62, -3.62, 3.62, 22.35, 22.75, STONE)
    for ang, o in ((W, (-3.3, 0)), (E, (3.3, 0)), (N, (0, 3.3)), (S, (0, -3.3))):
        feat(m, o, ang, rect(-2.55, 2.55, 13.3, 21.0), -.05, .14, SHADE)  # the panel's frame
        feat(m, o, ang, rect(-2.3, 2.3, 13.55, 20.75), -.06, .07, STONE if ang != W else DARK)
    # Cibber's relief on the west face: figures in high relief as stepped blocks (the destruction and the restoration)
    for k, (a0, a1, z0, z1, d) in enumerate(((-2.1, -1.3, 13.7, 16.4, .32), (-1.2, -.2, 13.7, 17.8, .4), (-.1, .6, 13.7, 15.9, .28),
                              (.7, 2.1, 13.7, 17.2, .36), (-1.9, -.6, 17.6, 19.9, .25), (.2, 1.6, 17.4, 20.5, .3),
                              (-.4, .5, 18.4, 20.4, .22))):
        feat(m, (-3.3, 0), W, rect(a0, a1, z0, z1), -.01 - .006 * k, d, STONE)     # no two backs in one plane
    # the four winged dragons at the cornice's corners, as seated masses
    for su in (-1, 1):
        for sv in (-1, 1):
            box(m, su * 2.85 - .45, su * 2.85 + .45, sv * 2.85 - .45, sv * 2.85 + .45, 22.68, 23.6, SHADE)
            lathe(m, su * 3.0, sv * 3.0, [(23.55, .32), (24.3, .2), (24.6, .05)], SHADE, 6)
    # the column: plinth block, torus, the fluted shaft, the echinus and the abacus that carries the gallery
    box(m, -2.75, 2.75, -2.75, 2.75, 22.7, 23.9, STONE)
    lathe(m, 0, 0, [(23.85, 2.55), (24.25, 2.62), (24.55, 2.48), (24.7, 2.36)], STONE, 16)
    fluted(m, 24.65, 57.4, 2.3, 1.98)
    lathe(m, 0, 0, [(57.35, 2.05), (57.55, 2.1), (57.6, 2.15), (58.1, 2.6), (58.25, 2.65)], STONE, 16)
    box(m, -3.0, 3.0, -3.0, 3.0, 58.2, 58.85, STONE)                     # the abacus: the gallery's floor
    # the gallery's railing and the iron cage curving in over it to the drum
    for k in range(4):
        ang = k * math.pi / 2
        c, s = math.cos(ang), math.sin(ang)
        P = lambda a, n, z: (n * c - a * s, n * s + a * c, z)
        for j in range(7):
            a = -2.75 + j * 5.5 / 6
            m.beam(P(a, 2.85, 58.8), P(a, 2.85, 60.9), .045, IRON, 4)
            m.beam(P(a, 2.85, 60.85), P(a * .4, 1.25, 62.6), .045, IRON, 4)
        for z, n in ((59.85, 2.88), (60.9, 2.88)):
            m.beam(P(-2.95, n, z), P(2.95, n, z), .05, IRON, 4)
        m.beam(P(-1.85, 1.94, 61.85), P(1.85, 1.94, 61.85), .045, IRON, 4)
    # the drum with its oval lights, the little dome, and the gilt urn of flames
    lathe(m, 0, 0, [(58.8, 1.55), (64.1, 1.55), (64.1, 1.75), (64.5, 1.75)], STONE, 12)
    for k in range(4):
        ang = k * math.pi / 2                                            # on the drum's flats
        o = (1.5 * math.cos(ang), 1.5 * math.sin(ang))
        feat(m, o, ang, [(.32 * math.cos(t), 61.7 + .62 * math.sin(t)) for t in (math.tau * i / 8 for i in range(8))], -.1, .08,
             IRON)
    lathe(m, 0, 0, [(64.45, 1.5), (65.1, 1.25), (65.6, .8), (65.85, .45)], STONE, 12)
    lathe(m, 0, 0, [(65.8, .38), (66.3, .3), (66.5, .55), (67.4, 1.0), (68.3, 1.05), (68.9, .75), (69.2, .62), (69.45, .7)],
          GILT, 10)
    for k in range(9):                                                   # the burst of flames: an outer ring and an inner one
        a = k * math.tau / 9
        flame(m, a, .85 + .2 * (k % 3), 69.2, 1.2 + .35 * ((k * 5) % 3), .22)
        flame(m, a + .35, .35, 69.3, 1.9 + .3 * (k % 2), .2)
    m.beam((0, 0, 69.3), (.1, -.05, TOP), .32, GILT, 6, tip=.02)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
