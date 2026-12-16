"""The Darwin Building of the Royal College of Art, Kensington Gore (H. T. Cadbury-Brown with Sir Hugh Casson and Robert Goodden,
1960-63; Historic England 1389259, grade II; OSM way 438951124).

python tools/assets/build_assets.py west2_darwin_building

The list entry (read through its britishlistedbuildings.co.uk copy): the first of the college's three linked blocks, facing Kensington
Gore beside the Royal Albert Hall; a rectangular block of "flatted factories" of eight storeys in reinforced concrete clad in dark
red-brown brick, with projecting staircases on the north and south elevations, metal windows between concrete mullions, paired on the
long elevations, and the seventh and eighth floors set back as paired square penthouses, the top floor with rooflights.

Built in the survey frame (lm164_west2_survey.json "darwin-building", --route albert-hall: +y faces north, Kensington Gore and the
park), z metres OD. From OSM and the EA 1 m LiDAR: the ground at 15-17 m OD (16.6 on Kensington Gore); the main block's roof at
45-46 m; the penthouses at 52-53 m over most of its length; the low east block at the Royal Albert Hall end at 22-24 m. The storey
heights (six equal storeys in the main block), the mullion pitch, the penthouses' split and the stair towers' widths are estimated.
Brick no darker than the art bible's limit, so it does not read as glass. No lettering, no college name.

Lane rule: everything below 2.3 m over the street stands inside the OSM outline (guard()).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import along_edges   # noqa: E402
from _west2_kit import (box, glass, guard, plinth, rect_ring, ring_strips, ringband, run, strips,   # noqa: E402
                        to_uv)
from urban import KitMesh   # noqa: E402

NAME = "darwin-building"
INSCRIPTIONS = {}
FINISH = {"dw-brick": "634034", "dw-concrete": "c7c0b1", "dw-shade": "9d968a", "dw-roof": "8c8a88", "dw-base": "aaa294"}
BRICK, CONCRETE, SHADE, ROOF, BASE = FINISH
G = 16.6                                        # Kensington Gore, m OD
FLOOR = 4.8                                     # six storeys to the main roof (guessed equal)
X0, X1, Y0, Y1 = -33.7, 26.0, -8.0, 9.4         # the main block, inside the outline
ROOF_Z, PENT_Z = 45.4, 52.6
PENTS = ((-32.2, -3.4), (-1.6, 24.6))           # the paired penthouses along the block
PY0, PY1 = -6.6, 8.0


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], 0.0), p["ground_min"] - .3, G - .4, BASE)       # the base meets the lowest ground
    main = rect_ring(X0, X1, Y0, Y1)
    box(m, X0, X1, Y0, Y1, G - .45, ROOF_Z, BRICK)
    # the storeys: glass strips in pairs between concrete mullions, cut by the brick spandrels and the concrete floor bands
    ring_strips(m, main, 1.55, 1.2, G + .5, ROOF_Z - .9, margin=1.0)
    for k in range(6):
        z = G + k * FLOOR
        if k:
            ringband(m, main, .1, z - .25, z + .25, CONCRETE)                     # the floor band
        ringband(m, main, .05, z + .27 if k else G + .02, z + (1.3 if k else .55), BRICK)   # the brick spandrel under the windows
    along_edges(m, main, 3.1, .14, .4, .22, G + 2.35, ROOF_Z - .8, CONCRETE, margin=1.0)  # the paired windows' concrete mullions
    ringband(m, main, .25, ROOF_Z - .9, ROOF_Z - .1, CONCRETE)                     # the roof's concrete edge
    ringband(m, main, .12, ROOF_Z - .1, ROOF_Z + .35, SHADE)                       # its coping
    # the stair towers: brick, a slot of glass up the middle, rising to the penthouses
    box(m, -17.5, -13.2, -9.95, Y0 + .1, G - .38, 49.0, BRICK)
    strips(m, (-17.5, -9.95), (-13.2, -9.95), 10.0, 1.0, G + 3.0, 47.5, margin=.5)
    box(m, -17.7, -13.0, -10.15, Y0 + .05, 48.95, 49.4, CONCRETE)
    box(m, -6.0, -1.5, Y1 - .1, 9.7, G - .3, 49.2, BRICK)
    strips(m, (-1.5, 9.7), (-6.0, 9.7), 10.0, 1.0, G + 3.0, 47.6, margin=.5)
    box(m, -6.2, -1.3, Y1 - .05, 9.85, 49.15, 49.6, CONCRETE)
    # the penthouses: the seventh and eighth floors set back, big glazing, concrete frames and rooflights
    for u0, u1 in PENTS:
        ring = rect_ring(u0, u1, PY0, PY1)
        box(m, u0, u1, PY0, PY1, ROOF_Z + .3, PENT_Z, BRICK)
        ring_strips(m, ring, 3.2, 2.6, ROOF_Z + 1.2, PENT_Z - 1.2, margin=1.2)
        ringband(m, ring, .08, ROOF_Z + 3.7, ROOF_Z + 4.2, CONCRETE)
        ringband(m, ring, .2, PENT_Z - 1.0, PENT_Z - .3, CONCRETE)
        ringband(m, ring, .1, PENT_Z - .3, PENT_Z + .25, SHADE)
        for k in range(4):                                                         # the rooflights
            x = u0 + (u1 - u0) * (k + .5) / 4
            glass(m, rect_ring(x - 2.2, x + 2.2, PY0 + 3.0, PY1 - 3.0), PENT_Z + .2, PENT_Z + 1.0)
    # the low east block at the Albert Hall end
    east = rect_ring(X1 - .15, 36.0, -8.5, 3.0)
    box(m, X1 - .15, 36.0, -8.5, 3.0, G - .42, 23.3, CONCRETE)
    ring_strips(m, east, 2.4, 2.0, G + .4, 22.0, margin=.8, min_len=3.0)
    ringband(m, east, .08, G + 3.3, G + 3.8, CONCRETE)
    ringband(m, east, .15, 22.6, 23.5, SHADE)
    guard(m, p, G)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
