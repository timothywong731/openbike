"""The Machine Gun Corps Memorial ("The Boy David"), Hyde Park Corner (Francis Derwent Wood, unveiled 1925, moved here 1962;
Historic England list entry 1226874, grade II*): a tall square pedestal of pale grey Italian marble with lower wings either side,
Wood's bronze nude David, 9 ft (2.7 m) tall, standing in contrapposto, one hand on his hip and the other on Goliath's great sword,
and on each wing a bronze Vickers machine gun with two laurel wreaths round its barrel jacket, a steel helmet and a tool bag
beneath it. OSM maps it as an area (way 185555774, historic=monument, not a building), so it is sited by its survey site and
replaces nothing; the survey outline is that way.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memwest_machine_gun_corps_memorial.py

Built in the survey frame (x east along the OSM outline's long side, y north). The memorial is taken to face south, into the
island toward the Wellington Arch (the list entry does not say which way it faces). The pedestal's and wings' heights and the
gun's size are estimated from the 2.7 m figure; the EA 1 m DSM catches only the wings (about 19.2 m OD) under its thin bronze.
The dedication and the verse on the pedestal's front are suggested by incised rules, not lettered (about 90 glyphs, under 0.1 m
high). Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "machine-gun-corps-memorial"
OSM = "way 185555774"
WALL = "limestone"
OUTLINE_BNG = [(528445.9, 179873.4), (528445.87, 179870.15), (528452.63, 179870.1), (528452.65, 179873.35)]
INSCRIPTIONS = {}
TOPS = {"machine-gun-corps-memorial": (22.95, "the David, 9 ft (2.7 m; Wikipedia, Machine Gun Corps Memorial), on a pedestal "
                                             "proportioned to him (4.2 m over the island at 16.0 m OD); the 1 m DSM catches only "
                                             "the wings, 19.2 m OD")}
BUDGET = 15000
FINISH = {"mg-marble": "d9d6cf", "mg-marble-shade": "c4c0b8", "mg-line": "9c978f", "mg-bronze": "4a4440", "mg-step": "bdb8ae"}
MARBLE, SHADE, LINE, BRONZE, STEP = "mg-marble", "mg-marble-shade", "mg-line", "mg-bronze", "mg-step"


def build(p):
    from _memwest_kit import KitMesh, figure, grade, lathe, local, obox, prism, put, solid

    ring = [local(p, *q) for q in OUTLINE_BNG]
    cx, cy = sum(x for x, _ in ring) / 4, sum(y for _, y in ring) / 4
    hu = (max(x for x, _ in ring) - min(x for x, _ in ring)) / 2
    hv = (max(y for _, y in ring) - min(y for _, y in ring)) / 2
    G = round(max(grade(p, x, y) for x, y in ring), 2)
    base = p["ground_min"] - .1
    m = KitMesh()

    def box(x0, x1, y0, y1, z0, z1, color):
        prism(m, [(cx + x0, cy + y0), (cx + x1, cy + y0), (cx + x1, cy + y1), (cx + x0, cy + y1)], z0, z1, color)

    def capped(a, b, z0, z1, d, color):
        """A cap course: out d all round with a chamfered underside."""
        r = lambda k, z: [(cx + x, cy + y, z) for x, y in ((-a - k, -b - k), (a + k, -b - k), (a + k, b + k), (-a - k, b + k))]
        solid(m, [r(0, z0), r(d, z0 + (z1 - z0) * .45), r(d, z1)], color)

    # the steps on the OSM outline
    box(-hu, hu, -hv, hv, base, G + .22, STEP)
    box(-hu + .25, hu - .25, -hv + .25, hv - .25, G + .2, G + .42, STEP)
    # the wings, their cap courses and the guns' bronze bases
    for s in (-1, 1):
        x0, x1 = sorted((s * .9, s * (hu - .45)))
        box(x0, x1, -1.0, 1.0, G + .4, G + 1.55, MARBLE)
        xm = (x0 + x1) / 2
        r = lambda k, z, xm=xm, w=(x1 - x0) / 2: [(cx + xm + x, cy + y, z) for x, y in ((-w - k, -1 - k), (w + k, -1 - k), (w + k, 1 + k),
                                                                                    (-w - k, 1 + k))]
        solid(m, [r(-.01, G + 1.53), r(.07, G + 1.62), r(.07, G + 1.72)], SHADE)
        box(xm - .6, xm + .6, -.55, .55, G + 1.7, G + 1.78, BRONZE)
        gun(m, cx + xm, cy, G + 1.78, s, BRONZE)
    # the central pedestal: a moulded base, the die, the cornice and the figure's block
    capped(.95, .95, G + .4, G + .8, .12, SHADE)
    box(-.88, .88, -.88, .88, G + .78, G + 3.7, MARBLE)
    for k in range(7):                                                         # the dedication and the verse, as incised rules
        w = (1.25, 1.0, 1.3, .8, 1.35, 1.1, 1.2)[k]
        box(-w / 2, w / 2, -.9, -.86, G + 3.15 - k * .26, G + 3.2 - k * .26, LINE)
    capped(.88, .88, G + 3.68, G + 3.92, .14, SHADE)
    box(-.8, .8, -.8, .8, G + 3.9, G + 4.18, MARBLE)

    # the David, facing south: weight on the right leg, the left hand on the hip, the right resting on the sword's pommel
    d = KitMesh()
    for x, tilt in ((-.11, .0), (.12, .06)):
        d.beam((x + tilt, 0, .02), (x * .9, 0, .86), .075, BRONZE, 6, tip=.065)
        d.box(x + tilt, .05, -.01, .1, .24, .08, BRONZE)
    lathe(d, 0, 0, [(.82, .16), (.98, .18)], BRONZE, 8)
    d.rectangular(0, 0, [(.95, .32, .2), (1.3, .4, .23), (1.47, .38, .2)], BRONZE)
    lathe(d, 0, .01, [(1.44, .05), (1.53, .055)], BRONZE, 6)
    lathe(d, 0, .02, [(1.52, .08), (1.58, .095), (1.68, .095), (1.75, .07)], BRONZE, 8)   # the head, curls
    for a, b in (((.22, 0, 1.42), (.3, .03, 1.15)), ((.3, .03, 1.15), (.24, .05, .93))):   # his right arm down to the pommel
        d.beam(a, b, .05, BRONZE, 5)
    for a, b in (((-.22, 0, 1.42), (-.36, -.02, 1.18)), ((-.36, -.02, 1.18), (-.18, .02, .98))):   # the left on the hip
        d.beam(a, b, .05, BRONZE, 5)
    d.beam((.3, .1, .02), (.27, .07, .88), .035, BRONZE, 4)                    # Goliath's sword, point down, the blade
    d.beam((.18, .07, .88), (.38, .07, .88), .03, BRONZE, 4)                  # its cross guard
    lathe(d, .27, .07, [(.87, .03), (.95, .04), (.98, .012)], BRONZE, 6)        # the grip and pommel
    put(m, d, math.pi, cx, cy, G + 4.16, 1.5)
    return m


def gun(m, x, y, z, side, c):
    """A Vickers machine gun on its tripod on a wing, its barrel toward the front (-y), two laurel wreaths round the water jacket, a
    steel helmet and a tool bag on the base under it; life size and a little over."""
    from city_landmarks import lathe
    k = 1.15
    for dx, dy in ((-.32, .35), (.32, .35), (0, -.38)):                       # the tripod's legs
        m.beam((x + dx * k, y + dy * k, z), (x, y, z + .42 * k), .03, c, 4)
    m.box(x, y + .1 * k, z + .38 * k, .2 * k, .55 * k, .22 * k, c)             # the receiver, the grips behind
    m.beam((x, y + .38 * k, z + .5 * k), (x, y + .46 * k, z + .44 * k), .03, c, 4)
    m.beam((x, y - .15 * k, z + .52 * k), (x, y - .95 * k, z + .52 * k), .075 * k, c, 8)   # the water jacket
    m.beam((x, y - .94 * k, z + .52 * k), (x, y - 1.1 * k, z + .52 * k), .025, c, 4)       # the muzzle
    for t in (.35, .72):                                                       # the laurel wreaths
        m.beam((x, y - t * k - .05, z + .52 * k), (x, y - t * k + .05, z + .52 * k), .15 * k, c, 10)
    lathe(m, x + .3 * side * k, y + .05, [(z, .17), (z + .1, .16), (z + .16, .05)], c, 8)  # the helmet
    m.box(x - .3 * side * k, y + .05, z, .28, .16, .16, c)                     # the tool bag


if __name__ == "__main__":
    import _memwest_kit
    _memwest_kit.run(NAME, build, FINISH, BUDGET)
