"""Battersea Power Station (J. Theo Halliday with Giles Gilbert Scott, 1929-55; Historic England list entry 1357620, grade II*;
OSM way 4965216), seen across the river from Grosvenor Road and Chelsea Bridge.

python tools/assets/build_assets.py millbank_battersea_power_station

Survey (lm162_millbank_survey.json "battersea-power-station", bearing 11.7: +y faces the river and the ride; the outline is square to
the frame within 0.6 degrees). EA LiDAR DSM on 10, 5 and 1 m grids (m OD):
- the central boiler house x -40..25 at 56-58, with strips at 64 along its west and east sides and stepped corner towers at
  61-66 round the chimneys' feet;
- the four chimneys, centred x -28 and 21.5, y -78.5 and 77.5, each a 6-7 m plateau at 103-108, the DSM top 110.1;
- either side, the lower halls next to the boiler house at 30-33 and the outer halls at 41-43, the full 170 m length.
The DTM inside the shell is the redevelopment's dug ground (0 m OD, its lowest -7.7); the streets round it are 3-8 m. The base
meets the lowest DTM point and the walls stand from 4 m.
From general knowledge of the building (no photograph, Street View or 3D Tiles was used): the brick "cathedral of power", its long
walls in brick with tall vertical windows between brick piers, stepped art deco corner towers, and the four white fluted
concrete chimneys on their corner towers. Bay rhythm and the steps are stylised. No lettering.

Lane rule: everything stands inside the outline; the roads round the site run outside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _millbank import at, prism, run, window   # noqa: E402
from city_landmarks import box   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "battersea-power-station"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"bp-brick": "8f5a46", "bp-pier": "9a634b", "bp-dark": "74493a", "bp-white": "e8e4dc", "bp-band": "cfc9bd",
          "bp-roof": "7d7a78", "bp-flue": "3a3634", "bp-glass": "33414e"}
BRICK, PIER, DARK, WHITE, BAND, ROOF, FLUE = (("bp-brick", False), ("bp-pier", False), ("bp-dark", False), ("bp-white", False),
                                              ("bp-band", False), ("bp-roof", False), ("bp-flue", False))
E, N, W, S = 0.0, math.pi / 2, math.pi, -math.pi / 2
F0 = 4.0                                    # the walls' foot (the streets round the site are 3-8 m OD)
# halls: CCW rings and roof (DSM)
WEST_OUT = ([(-81.4, -53.0), (-64.0, -53.0), (-64.0, 59.5), (-81.4, 59.5)], 41.5)
WEST_IN = ([(-66.8, -57.4), (-55.0, -57.4), (-55.0, -73.7), (-40.5, -73.7), (-40.5, 71.3), (-56.8, 71.3), (-56.8, 59.7),
            (-66.8, 59.7)], 31.5)
EAST_IN = ([(25.0, -73.4), (35.4, -73.4), (35.4, -79.4), (65.0, -79.4), (65.0, -61.2), (52.0, -61.2), (52.0, 72.2), (25.0, 72.2)],
           33.5)
EAST_OUT = ([(51.5, -61.0), (75.2, -61.0), (75.2, 72.2), (51.5, 72.2)], 43.0)
CORE = (-40.3, 25.5, -73.8, 71.4, 57.5)                       # the boiler house: x0 x1 y0 y1 top
STRIPS = ((-38.5, -22.0), (6.0, 22.5))                        # its raised side strips, to 64
STRIP_TOP = 64.0
TOWERS = ((-39.3, -15.7, 71.0, 82.9), (10.0, 33.5, 72.8, 84.0), (-38.2, -14.1, -85.3, -73.5), (11.3, 34.8, -84.9, -73.6))
TOWER_TOP = 63.5
END_N = (-15.9, 10.3, 71.0, 77.4, 53.0)
CHIMNEYS = ((-28.0, 77.3), (21.8, 77.8), (-27.3, -78.6), (22.6, -78.9))
CHIMNEY_TOP = 109.8


def walls(m, ring, top, k):
    """A hall: brick from the foot (staggered by k) to a dark band under the parapet, and a flat roof."""
    prism(m, [at(ring, F0 - .1 - .013 * k), at(ring, top - 1.6), at(ring, top - .5), at(ring, top)], [BRICK, DARK, BRICK], BRICK, ROOF)


def tall_windows(m, a, b, ang, z0, z1, pitch=6.0, w=1.7):
    """Tall vertical windows in brick frames along a face from a to b (its outward normal at ang)."""
    length = math.dist(a, b)
    n = int((length - 4) // pitch)
    for j in range(n):
        t = (2 + pitch / 2 + j * pitch + (length - 4 - n * pitch) / 2) / length
        o = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        window(m, o, ang, w, z0, z1, "square", "bp-pier", fw=.35, proud=.12, depth=.14, pane="bp-glass", lights=2, sill=False)


def fluted(r, n=24, depth=.16):
    return [((r - depth * (i % 2)) * math.cos(i * math.pi / n), (r - depth * (i % 2)) * math.sin(i * math.pi / n)) for i in range(2 * n)]


def chimney(m, cx, cy, foot):
    ring = lambda r, z, fl=True: [(cx + x, cy + y, z) for x, y in (fluted(r) if fl else fluted(r, depth=0))]
    prism(m, [ring(4.0, foot), ring(3.85, foot + 3.0), ring(3.25, CHIMNEY_TOP - 3.6), ring(3.4, CHIMNEY_TOP - 3.6, False),
              ring(3.4, CHIMNEY_TOP, False), ring(2.8, CHIMNEY_TOP, False), ring(2.8, CHIMNEY_TOP - 1.0, False)],
          [WHITE, WHITE, BAND, BAND, BAND, FLUE], WHITE, FLUE)


def stepped_tower(m, x0, x1, y0, y1, k):
    """A corner tower: brick to its top, two art deco set-backs, brick piers up its faces and the white chimney pedestal."""
    box(m, x0, x1, y0, y1, F0 - .2 - .011 * k, TOWER_TOP, "bp-brick")
    box(m, x0 + .9, x1 - .9, y0 + .9, y1 - .9, TOWER_TOP - .2, TOWER_TOP + 1.4, "bp-pier")
    box(m, x0 + 2.0, x1 - 2.0, y0 + 2.0, y1 - 2.0, TOWER_TOP + 1.2, TOWER_TOP + 2.6, "bp-brick")
    for x in (x0 + 2.2 + j * (x1 - x0 - 4.4) / 5 for j in range(6)):
        box(m, x - .35, x + .35, y0 - .25, y0 + .1, 30.0 + .01 * k, TOWER_TOP - .6, "bp-pier")
        box(m, x - .35, x + .35, y1 - .1, y1 + .25, 30.0 + .01 * k, TOWER_TOP - .6, "bp-pier")


def build(p):
    m = KitMesh()
    outline = [tuple(q) for q in p["outline"]]
    prism(m, [at(outline, p["ground_min"] - .3), at(outline, F0)], [DARK], DARK, DARK)          # the base meets the lowest DTM
    for k, (ring, top) in enumerate((WEST_OUT, WEST_IN, EAST_IN, EAST_OUT)):
        walls(m, ring, top, k)
    # tall windows along the outer halls' long faces and the halls' river and south ends
    tall_windows(m, (-81.4, 59.5), (-81.4, -53.0), W, 9.0, 34.0)
    tall_windows(m, (75.2, -61.0), (75.2, 72.2), E, 9.0, 35.5)
    tall_windows(m, (-81.4, -53.0), (-64.0, -53.0), S, 9.0, 34.0, pitch=4.4)
    tall_windows(m, (-64.0, 59.5), (-81.4, 59.5), N, 9.0, 34.0, pitch=4.4)
    tall_windows(m, (51.5, -61.0), (75.2, -61.0), S, 9.0, 35.5, pitch=4.4)
    tall_windows(m, (75.2, 72.2), (51.5, 72.2), N, 9.0, 35.5, pitch=4.4)
    tall_windows(m, (-40.5, 71.3), (-56.8, 71.3), N, 8.0, 26.0, pitch=4.4)
    tall_windows(m, (52.0, 72.2), (25.0, 72.2), N, 8.0, 27.0, pitch=4.4)
    # the boiler house's side walls over the inner halls' roofs
    tall_windows(m, (CORE[0], CORE[3]), (CORE[0], CORE[2]), W, 35.0, 53.5, pitch=6.4, w=1.5)
    tall_windows(m, (CORE[1], CORE[2]), (CORE[1], CORE[3]), E, 37.0, 53.5, pitch=6.4, w=1.5)
    # the boiler house, its raised side strips, the river end between the north towers
    x0, x1, y0, y1, top = CORE
    walls(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], top, 5)
    for k, (a, b) in enumerate(STRIPS):
        walls(m, [(a, y0 + .45), (b, y0 + .45), (b, y1 - .45), (a, y1 - .45)], STRIP_TOP, 6 + k)
    x0, x1, y0, y1, top = END_N
    walls(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], top, 8)
    tall_windows(m, (x1, y1), (x0, y1), N, 12.0, 46.0, pitch=4.2, w=1.5)
    # the corner towers and the four chimneys on them
    for k, t in enumerate(TOWERS):
        stepped_tower(m, *t, k)
    for cx, cy in CHIMNEYS:
        box(m, cx - 4.7, cx + 4.7, cy - 4.7, cy + 4.7, TOWER_TOP + 2.4, TOWER_TOP + 5.0, "bp-white")
        chimney(m, cx, cy, TOWER_TOP + 4.8)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
