"""The Queen's Tower, Imperial College (Thomas Edward Collcutt, 1887-93, the Imperial Institute's campanile, left standing alone when
the Institute was demolished in the 1950s-60s; Historic England list entry 1231643, grade II). OSM way 788526940.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensington_queens_tower.py

The model, in the tower's frame (x along AZ 8.0 degrees, the outline's edges; y north; z metres OD): the rusticated Portland stone
base on the whole 15 m outline with its blind arches and cornice; the red brick shaft with stone quoins, string courses and paired
arched lights; the stone belfry stage with three tall louvred arches on each face; the balustraded cornice; four corner turrets
with copper cupolas; and the octagonal drum, copper dome, lantern and finial.

Heights from the EA 1 m LiDAR (lm162_kensington_survey.json and the DSM over the plan): the ground 9.5-9.9 m OD; the base 21.8; the
belfry's cornice and the drum's foot at about 81-83 (the DSM's plateau); the corner cupolas to about 86; the lantern to 90.5 (the
survey's top) and the finial a little over it. The DSM places the shaft about 1 m north-east of the outline's centre; the model
keeps it central. The shaft's width, the stages, string courses, lights, louvres, turrets and the dome's profile are stylised from
the tower's well-known composition, not measured or traced from any photograph. No lettering. Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensington import outline, run, window  # noqa: E402

NAME = "queens-tower"
AZ = 8.0
INSCRIPTIONS = []
PALETTE = {"qt-portland": "e2dbc9", "qt-brick": "b8644a", "qt-copper": "7fb39c", "qt-louvre": "6a625c", "qt-gilt": "d8a830"}
PT, BR, CU = "qt-portland", "qt-brick", "qt-copper"
BASE, SHAFT, BELFRY, CORNICE = 21.8, 68.0, 80.0, 81.2
H = 4.6          # the shaft's half side


def build(p):
    from city_landmarks import box, lathe, prism
    from civic import opening, wall
    from urban import KitMesh

    m = KitMesh()
    ring = outline(p, AZ)
    g = p["ground"]
    prism(m, ring, p["ground_min"] - .3, BASE, PT)
    xs, ys = [q[0] for q in ring], [q[1] for q in ring]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    box(m, bx0 - .2, bx1 + .2, by0 - .2, by1 + .2, BASE - .6, BASE + .15, PT)                    # the base's cornice
    box(m, bx0 - .05, bx1 + .05, by0 - .05, by1 + .05, g + .6, g + .95, PT)                      # its plinth course
    for k in range(4):                                                                          # blind arches on its faces
        with wall(m, ring[k], ring[(k + 1) % 4]):
            for x in (-4.2, 0.0, 4.2):
                opening(m, x, -.01, g + 1.6, 2.8 if x else 3.4, 8.6 if x else 9.6, BR, 6, PT, .25)

    # the shaft: red brick, stone quoins and string courses, paired lights
    box(m, -H, H, -H, H, BASE - .2, SHAFT, BR)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(m, *sorted((sx * (H - .6), sx * (H + .05))), *sorted((sy * (H - .6), sy * (H + .05))), BASE + .1, SHAFT - .1, PT)
    for j, z in enumerate((30.5, 40.5, 50.5, 60.5)):
        box(m, -H - .15, H + .15, -H - .15, H + .15, z, z + .5 + .01 * j, PT)
    for a, b in (((-H, -H), (H, -H)), ((H, -H), (H, H)), ((H, H), (-H, H)), ((-H, H), (-H, -H))):
        with wall(m, a, b):
            for z in (25.0, 34.0, 44.0, 54.0, 63.0):
                for x in (-.85, .85):
                    window(m, x, -.01, z, .9, 3.4, PT, arch=4, reveal=.12)

    # the belfry stage: three tall louvred arches on each face
    B = H + .3
    box(m, -B, B, -B, B, SHAFT - .3, BELFRY, PT)
    box(m, -B - .25, B + .25, -B - .25, B + .25, SHAFT - .35, SHAFT + .6, PT)
    for a, b in (((-B, -B), (B, -B)), ((B, -B), (B, B)), ((B, B), (-B, B)), ((-B, B), (-B, -B))):
        with wall(m, a, b):
            for x in (-2.9, 0.0, 2.9):
                opening(m, x, -.01, 70.0, 2.0, 8.2, "qt-louvre", 6, PT, .25)
    box(m, -B - .4, B + .4, -B - .4, B + .4, BELFRY - .05, CORNICE, PT)                          # the cornice
    box(m, -B - .2, B + .2, -B - .2, B + .2, CORNICE - .01, CORNICE + .9, PT)                     # the balustrade
    # the corner turrets with copper cupolas
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx, ty = sx * (B - .8), sy * (B - .8)
            lathe(m, tx, ty, [(CORNICE + .85, .95), (84.4, .95), (84.4, 1.1), (84.7, 1.1)], PT, 8)
            lathe(m, tx, ty, [(84.68, 1.0), (85.4, .85), (86.0, .45), (86.3, .08)], CU, 8)
            lathe(m, tx, ty, [(86.25, .06), (86.8, .03)], "qt-gilt", 4)
    # the drum, the dome, the lantern and the finial
    lathe(m, 0, 0, [(CORNICE + .8, 3.3), (83.4, 3.3), (83.4, 3.55), (83.7, 3.55)], PT, 8)
    for k in range(8):                                                                          # the drum's lights
        t = (k + .5) * math.tau / 8
        lathe(m, 3.12 * math.cos(t), 3.12 * math.sin(t), [(82.3, .32), (83.1, .32)], "qt-louvre", 4)
    lathe(m, 0, 0, [(83.65, 3.45), (85.0, 3.3), (86.6, 2.55), (87.6, 1.5), (88.1, .7)], CU, 12)
    lathe(m, 0, 0, [(88.05, .72), (89.6, .72), (89.6, .85), (89.85, .85)], PT, 8)
    lathe(m, 0, 0, [(89.8, .8), (90.3, .45), (90.55, .12)], CU, 8)
    lathe(m, 0, 0, [(90.5, .1), (90.75, .18), (91.0, .1), (91.7, .03)], "qt-gilt", 6)
    return m


if __name__ == "__main__":
    run(sys.modules[__name__])
