"""The Royal Air Force Memorial, Victoria Embankment (Sir Reginald Blomfield, the eagle by William Reid Dick, unveiled 1923; Historic
England 1066171, grade II*; OSM node 25507033). A node, not a chunk building: sited by heritage.json alone, replacing no footprint.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_raf_memorial.py

The list entry: a tall Portland stone pylon on a stepped base with a deep cornice, carrying an upswept two-tier pedestal, on it a
bronze globe with a gilded band of the zodiac's signs and a gilded bronze eagle with its wings raised, facing across the river; the
pedestal's faces carved with wreaths and garlands; on the east and west faces a slightly raised vertical panel with the RAF badge at
its top. Wikipedia ("Royal Air Force Memorial"): a tapering pylon; the eagle faces east, toward the Thames. Here: three steps on a
4.6 m square about the node (square to the river wall, OSM way 159663101), the base block, the tapering pylon with its raised panels
and badge roundels, the cornice, the two-tier pedestal, the globe and its gilt band, and the eagle, its wings raised in a V. No
lettering (PER ARDUA AD ASTRA and the dedications are not modelled).

Heights from the EA 1 m LiDAR: the pavement at 4.3-4.6 m OD (DTM); the DSM's top over the pylon 11.63 m OD (its 1 m cells lose the
globe and the eagle). No published height: the cornice is set at 10.4 m OD and the eagle's wing tips at 13.1 m OD, within 1.5 m of
the DSM's top. Built in the base's frame (u along the river wall, bearing 9.5 degrees; v across, -v toward the river), then turned
into the survey frame.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import guard, plinth, run, to_uv, turn   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "raf-memorial"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"raf-stone": "e3d6be", "raf-shade": "cdc0a8", "raf-bronze": "59504e", "raf-gilt": "d9a52a"}
STONE, SHADE, BRONZE, GILT = FINISH
STREET = 4.38              # Victoria Embankment's carriageway beside it (the graph's road height)
TH = math.radians(80.5)    # u along the river wall
G = 4.5                    # the pavement (DTM median)


def eagle(m, z):
    """The gilt eagle on the globe, facing the river (-v), its wings raised in a V."""
    m.beam((0, .25, z), (0, -.35, z + .55), .2, GILT, 6, tip=.14)                     # the body, rising toward its breast
    m.beam((0, -.3, z + .5), (0, -.55, z + .78), .09, GILT, 6, tip=.05)               # the neck and head
    m.beam((0, -.5, z + .76), (0, -.68, z + .7), .05, GILT, 4, tip=.015)              # the beak
    m.beam((0, .2, z + .05), (0, .6, z - .15), .1, GILT, 4, tip=.03)                  # the tail
    wing = [(.08, 0), (.55, .32), (.7, .74), (.52, .68), (.1, .28)]
    for s in (-1, 1):
        solid(m, [[(s * a, v, z + .3 + b) for a, b in wing] for v in (-.05, .03)], GILT)


def raf(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .1, G + .15, SHADE)         # the lowest step, on the plan
    box(m, -2.0, 2.0, -2.0, 2.0, G + .13, G + .3, STONE)
    box(m, -1.7, 1.7, -1.7, 1.7, G + .28, G + .45, SHADE)
    box(m, -1.4, 1.4, -1.4, 1.4, G + .43, G + 1.25, STONE)                            # the base block
    box(m, -1.5, 1.5, -1.5, 1.5, G + 1.23, G + 1.4, SHADE)                            # its cap
    # the pylon, tapering, its raised panels on the river and Embankment faces, the badge roundel at each panel's top
    solid(m, [[(x * 1.05, y * 1.05, G + 1.38) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
              [(x * .78, y * .78, 10.25) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], STONE)
    for s in (-1, 1):
        sec = [(-.3, G + 1.7), (.3, G + 1.7), (.25, 9.3), (-.25, 9.3)]
        lean = lambda z: 1.05 - .27 * (z - G - 1.38) / (10.25 - G - 1.38)
        solid(m, [[(x, s * (lean(z) - .02), z) for x, z in sec], [(x, s * (lean(z) + .04), z) for x, z in sec]], SHADE)
        m.beam((0, s * (lean(9.6) - .02), 9.6), (0, s * (lean(9.6) + .07), 9.6), .28, SHADE, 10)
    box(m, -.86, .86, -.86, .86, 10.2, 10.45, SHADE)                                  # the deep cornice
    box(m, -.96, .96, -.96, .96, 10.43, 10.62, STONE)
    # the upswept two-tier pedestal, carved with wreaths, and the globe with its gilt band
    solid(m, [[(x * .7, y * .7, 10.6) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
              [(x * .52, y * .52, 10.9) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
              [(x * .6, y * .6, 11.0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], STONE)
    solid(m, [[(x * .5, y * .5, 10.98) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
              [(x * .36, y * .36, 11.22) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
              [(x * .42, y * .42, 11.3) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], STONE)
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        m.beam((.56 * c, .56 * s, 10.78), (.6 * c, .6 * s, 10.78), .1, SHADE, 8)        # the wreaths
    lathe(m, 0, 0, [(11.27, .12), (11.35, .3), (11.5, .42), (11.7, .45), (11.9, .42), (12.05, .3), (12.13, .12)], BRONZE, 12)
    lathe(m, 0, 0, [(11.64, .465), (11.76, .465)], GILT, 12)                           # the zodiac band
    eagle(m, 12.05)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, raf, FINISH)
