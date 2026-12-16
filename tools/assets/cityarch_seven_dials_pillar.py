"""The Seven Dials sundial pillar, in the middle of the Seven Dials junction (a replica, 1988-89, by A. D. Mason after Edward Pierce's
column of 1693-94; OSM node 344093927).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityarch_seven_dials_pillar.py

Wikipedia ("Seven Dials") gives the dimensions: a plinth of 8 ft (2.4 m), a Doric column of 20 ft (6.1 m) and a dial block of 10 ft
(3.0 m) carrying its pinnacle; the block has six dials, the column itself being the seventh. The round steps it stands on, the square
pedestal with its cornice, the plain shaft, the abacus, the hexagonal block with a round blue dial and a gilt gnomon on each face, and
the tapering pinnacle with its gilt ball are from the look-only Wikimedia Commons photographs "Seven Dials (Geograph-5808655-by-John-
Sutton).jpg" and "Seven Dials north west facing 2963.jpg".

OSM maps it as a node (the centre of the junction's ring of road), so nothing is replaced: heritage.json sites it on the node. Built
in the survey frame (lm164_cityarch_survey.json: x across, y along the bearing, z metres OD). The ground (23.74-23.85 m OD) is the
DTM; the DSM catches the pedestal 2.3-2.4 m high, about 2.3 m west of the node (the model keeps OSM's node, which the game's roads
follow). The step's 2.2 m radius, the column's and block's widths and the dials' orientation are estimated. The round island's roads
are not rideable graph edges (the nearest, Shaftesbury Avenue, is 79 m away); below 2.3 m everything stands inside the survey's
2.6 m circle all the same. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityarch_kit import guard, lathe, run, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "seven-dials-pillar"
FINISH = {"sd-stone": "d6cab2", "sd-shade": "c2b59c", "sd-step": "b9b2a5", "sd-dial": "5f7fb4", "sd-gilt": "d9a52a"}
STONE, SHADE, STEP, DIAL, GILT = FINISH
R2 = math.sqrt(2)
HEX = 1 / math.cos(math.pi / 6)        # a hexagon's corner radius over its flat's


def build(p):
    g = p["ground_min"]
    m = KitMesh()
    # ---- the three round steps; the square pedestal (8 ft with its steps), its base and cornice ----
    lathe(m, 0, 0, [(g - .3, 2.2), (g + .16, 2.2)], STEP, 20)
    lathe(m, 0, 0, [(g + .15, 1.82), (g + .31, 1.82)], STEP, 20)
    lathe(m, 0, 0, [(g + .3, 1.44), (g + .46, 1.44)], STEP, 20)
    lathe(m, 0, 0, [(z, h * R2) for z, h in ((g + .44, .74), (g + .58, .74), (g + .66, .66), (g + .7, .62), (g + 2.06, .62),
                                             (g + 2.12, .67), (g + 2.26, .74), (g + 2.4, .74))], STONE, 4)
    # ---- the Doric column: its base, the shaft with a slight taper, the echinus and the square abacus ----
    lathe(m, 0, 0, [(g + 2.38, .46), (g + 2.5, .46), (g + 2.56, .41), (g + 2.62, .37)], SHADE, 16)
    lathe(m, 0, 0, [(g + 2.6, .36), (g + 5.0, .355), (g + 7.72, .31), (g + 7.8, .34), (g + 7.84, .31)], STONE, 16)
    lathe(m, 0, 0, [(g + 7.82, .31), (g + 7.98, .4), (g + 8.06, .43)], STONE, 16)
    lathe(m, 0, 0, [(g + 8.04, .47 * R2), (g + 8.3, .47 * R2)], SHADE, 4)
    # ---- the hexagonal dial block (10 ft with its pinnacle): a dial and a gnomon on each face, its cornice, the pinnacle and ball ----
    lathe(m, 0, 0, [(g + 8.28, .36 * HEX), (g + 8.42, .36 * HEX), (g + 8.48, .44 * HEX), (g + 8.52, .5 * HEX)], STONE, 6)
    lathe(m, 0, 0, [(g + 8.5, .5 * HEX), (g + 9.66, .5 * HEX), (g + 9.74, .56 * HEX), (g + 9.86, .56 * HEX)], STONE, 6)
    zc = g + 9.08
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3          # the flats' normals (lathe's hexagon has its corners at 0, 60, ...)
        c, s = math.cos(a), math.sin(a)
        f = lambda w, t, z: (c * w - s * t, s * w + c * t, z)      # w out from the axis, t along the face
        disc = [(.36 * math.cos(i * math.tau / 14), .36 * math.sin(i * math.tau / 14)) for i in range(14)]
        solid(m, [[f(w, t, zc + z) for t, z in disc] for w in (.49, .52)], DIAL)
        solid(m, [[f(w, t, zc + z) for t, z in ((-.012, -.02), (.012, -.02), (.012, .3), (-.012, .3))] for w in (.515, .53)], GILT)
        solid(m, [[f(w, t, zc + z) for w, z in ((.52, .26), (.52, -.02), (.72, .26))] for t in (-.01, .01)], GILT)
    lathe(m, 0, 0, [(g + 9.84, .5 * HEX), (g + 9.98, .44 * HEX), (g + 10.5, .3 * HEX), (g + 11.0, .16 * HEX), (g + 11.2, .1 * HEX)],
          STONE, 6)
    lathe(m, 0, 0, [(g + 11.18, .06), (g + 11.24, .11), (g + 11.32, .14), (g + 11.4, .11), (g + 11.46, .05), (g + 11.5, .015)],
          GILT, 8)
    guard(m, p, g)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
