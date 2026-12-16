"""The Central Criminal Court, the Old Bailey (E. W. Mountford, 1900-07, with the 1968-72 south extension; Historic England 1359218,
Grade II*), from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_old_bailey.py

The plan is the OSM outline (way 19248252, lm162_city_survey.json): 120 m north to south along Old Bailey, Mountford's block in the
north half (Newgate Street to the north, Old Bailey to the east) and the 1970s extension in the south half. Built square to its walls
(12 degrees round from the survey frame: +u runs east, +v north). The heights are the EA LiDAR DSM over it, above the ground at 14.2 m
OD: the Edwardian ranges' cornice about 18 m with the roofs behind to 21-25 m, the dome over the central hall (centred 10 m west of the
plan's middle, 28 m north of the extension) rising to 60 m, the gilt figure's top 64 m (78.2 m OD); the extension 29-35 m, its
lower east range about 23 m. The list entry gives the composition: Edwardian Baroque in Portland stone, a rusticated ground floor with
arched openings, the upper floors' windows under a heavy cornice, the entrance bay on Old Bailey, the dome on a colonnaded drum with
its lantern and F. W. Pomeroy's gilt Justice, sword raised in her right hand, scales in her left, here a simple stylised figure facing
east. Bay widths and window sizes are stylised from look-only Commons photographs. No lettering. Everything stands inside the outline.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lm162_city import run, turn_mesh, window

NAME = "old-bailey"
FINISH = {"ob-stone": "e3d6bd", "ob-dress": "cdc0a8", "ob-modern": "c9c1b3", "ob-lead": "a8a6af", "ob-gilt": "d9a52a",
          "ob-dark": "4a4f55", "lm-pane": "3b4a55"}
INSCRIPTIONS = {}
THETA = 12.0

NU0, NU1, NV0, NV1 = -18.3, 17.0, -3.4, 57.6       # Mountford's block (east wall set 0.7 m in: the entrance bay stands out to it)
CORNICE, ATTIC = 18.0, 21.5
DOME = (-10.0, 28.5)
EXT = [(-18.3, 11.7, -59.3, -3.3, 33.0), (11.6, 18.6, -56.2, -3.25, 23.0)]   # the extension's blocks (u0, u1, v0, v1, top)


def figure(m, x, y, z):
    """Justice, stylised: a robed figure facing +u, sword raised in her right hand (-v), scales held out in her left (+v)."""
    from city_landmarks import box, lathe, rod
    G = "ob-gilt"
    lathe(m, x, y, [(z, .62), (z + .25, .62)], G, 8)                                     # the globe's cap she stands on
    lathe(m, x, y, [(z + .2, .55), (z + 1.4, .46), (z + 2.6, .34), (z + 3.4, .3), (z + 3.75, .2)], G, 8)   # robe and body
    lathe(m, x, y, [(z + 3.7, .12), (z + 3.9, .2), (z + 4.15, .2), (z + 4.4, .05)], G, 6)            # the head
    sh = z + 3.5
    rod(m, (x, y - .2, sh), (x + .1, y - .8, sh + .9), .07, G)                         # right arm, raised
    rod(m, (x + .1, y - .8, sh + .75), (x + .1, y - .85, sh + 2.2), .05, G)           # the sword
    rod(m, (x + .1, y - .65, sh + .8), (x + .1, y - 1.0, sh + .85), .05, G)            # its guard
    rod(m, (x, y + .2, sh), (x + .1, y + 1.25, sh + .05), .07, G)                     # left arm, held out
    rod(m, (x + .1, y + .85, sh - .02), (x + .1, y + 1.65, sh - .02), .03, G)          # the balance beam
    for yy in (y + .9, y + 1.6):
        rod(m, (x + .1, yy, sh - .02), (x + .1, yy, sh - .58), .015, G, 3)
        lathe(m, x + .1, yy, [(sh - .62, .16), (sh - .55, .2)], G, 6)
    box(m, x - .15, x + .15, y - .15, y + .15, z - .3, z + .21, G)


def bands(m, u0, u1, v0, v1, z0, z1, k):
    """The rusticated ground floor's channelled courses, standing proud round a block."""
    from city_landmarks import box
    z, i = z0, 0
    while z + .5 < z1:
        box(m, u0 - .08 - k * .007, u1 + .08 + k * .007, v0 - .08 - k * .007, v1 + .08 + k * .007, z, z + .5, "ob-dress")
        z += .65
        i += 1


def build(p):
    from city_landmarks import box, lathe
    from urban import KitMesh
    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .3
    S, D = "ob-stone", "ob-dress"

    # Mountford's block: the walls, the rusticated ground floor, the cornice, the attic and its roofs
    box(m, NU0, NU1, NV0, NV1, base, g + CORNICE, S)
    bands(m, NU0, NU1, NV0, NV1, g + .6, g + 6.0, 0)
    box(m, NU0 - .5, NU1 + .5, NV0 - .5, NV1 - .2, g + CORNICE - .03, g + CORNICE + .9, D)
    box(m, NU0 + 1.5, NU1 - 1.5, NV0 + 1.5, NV1 - 1.5, g + CORNICE + .8, g + ATTIC, S)
    box(m, NU0 + 1.4, NU1 - 1.4, NV0 + 1.4, NV1 - 1.4, g + ATTIC - .03, g + ATTIC + .4, D)
    box(m, 17.4, 22.7, 50.7, 57.0, base - .02, g + CORNICE - .2, S)                   # the corner range at Newgate Street
    box(m, 17.2, 22.9, 50.5, 57.2, g + CORNICE - .25, g + CORNICE + .6, D)
    # the east front on Old Bailey: arched ground-floor windows, two storeys of windows over them, the entrance bay standing out
    cv0, cv1 = 16.5, 29.5
    box(m, NU1 - .2, 17.7, cv0, cv1, base - .04, g + CORNICE + 2.6, S)
    box(m, NU1 - .1, 17.75, cv0 - .2, cv1 + .2, g + CORNICE - .01, g + CORNICE + 1.0, D)
    window(m, "u", 17.7, 1, (cv0 + cv1) / 2, 3.6, g - .3, g + 6.4, D, lights=1, transoms=0, rise=.5, pane="ob-dark", sheen=False)
    for c in (cv0 + 1.2, cv1 - 1.2, cv0 + 3.4, cv1 - 3.4):    # the paired columns either side of the entrance, up the upper floors
        lathe(m, 17.25, c, [(g + 6.0, .55), (g + 6.5, .55), (g + 6.5, .42), (g + 16.4, .36), (g + 16.4, .52), (g + 17.0, .52)], S, 8)
    box(m, 17.2, 17.85, cv0 + .2, cv1 - .2, g + 17.0, g + 18.0, D)                     # their entablature
    box(m, 16.6, 17.6, (cv0 + cv1) / 2 - 3.2, (cv0 + cv1) / 2 + 3.2, g + CORNICE + 2.55, g + CORNICE + 4.2, D)   # the sculpture's plinth
    for v in [NV0 + 2.2 + 3.9 * k for k in range(15)]:
        if cv0 - 1.4 < v < cv1 + 1.4 or v > 49.5:
            continue
        window(m, "u", NU1 + .09, 1, v, 1.8, g + 1.6, g + 4.8, D, lights=1, transoms=0, rise=.5)
        window(m, "u", NU1, 1, v, 1.6, g + 7.4, g + 11.0, D, lights=2, transoms=1, arch=False)
        window(m, "u", NU1, 1, v, 1.6, g + 12.6, g + 15.6, D, lights=2, transoms=0, arch=False)
    for c in (cv0 + 2.3, cv1 - 2.3):
        window(m, "u", 17.7, 1, c, 1.0, g + 7.6, g + 15.4, D, lights=1, transoms=2, arch=False)
    # the north front on Newgate Street
    for u in [NU0 + 2.4 + 3.9 * k for k in range(9)]:
        window(m, "v", NV1 + .09, 1, u, 1.8, g + 1.6, g + 4.8, D, lights=1, transoms=0, rise=.5)
        window(m, "v", NV1, 1, u, 1.6, g + 7.4, g + 11.0, D, lights=2, transoms=1, arch=False)
        window(m, "v", NV1, 1, u, 1.6, g + 12.6, g + 15.6, D, lights=2, transoms=0, arch=False)
    # the west side: plainer windows
    for v in [NV0 + 3.0 + 4.2 * k for k in range(14)]:
        window(m, "u", NU0, -1, v, 1.5, g + 7.4, g + 10.6, D, lights=1, transoms=1, arch=False)
        window(m, "u", NU0, -1, v, 1.5, g + 12.6, g + 15.4, D, lights=1, transoms=0, arch=False)

    # the dome: a square base on the roofs, the colonnaded drum, the lead dome, its lantern and Justice
    x, y = DOME
    box(m, x - 7.6, x + 7.6, y - 7.6, y + 7.6, g + ATTIC + .3, g + 25.0, S)
    lathe(m, x, y, [(g + 24.9, 7.0), (g + 35.6, 7.0)], S, 16)
    for k in range(12):
        a = math.tau * (k + .5) / 12
        lathe(m, x + 7.55 * math.cos(a), y + 7.55 * math.sin(a), [(g + 25.0, .62), (g + 25.6, .62), (g + 25.6, .45),
              (g + 33.6, .4), (g + 33.6, .58), (g + 34.2, .58)], S, 8)
    lathe(m, x, y, [(g + 34.15, 8.35), (g + 35.5, 8.35), (g + 35.5, 7.5), (g + 37.4, 7.3)], D, 16)
    prof = [(g + 37.3, 7.2)] + [(g + 37.3 + 12.4 * math.sin(t), 7.2 * math.cos(t) + .01)
                                for t in (math.radians(d) for d in (18, 36, 52, 66, 76))]
    lathe(m, x, y, prof + [(g + 49.9, 1.9)], "ob-lead", 16)
    lathe(m, x, y, [(g + 49.8, 1.75), (g + 54.2, 1.75), (g + 54.2, 2.0), (g + 54.8, 2.0)], S, 8)
    lathe(m, x, y, [(g + 54.7, 1.6), (g + 55.6, 1.1), (g + 56.4, .45), (g + 56.9, .3)], "ob-lead", 8)
    lathe(m, x, y, [(g + 56.85, .25), (g + 57.1, .55), (g + 57.6, .55), (g + 57.85, .3)], "ob-gilt", 8)
    figure(m, x, y, g + 57.8)

    # the 1970s extension: stone-faced floors with ribbon windows
    for k, (u0, u1, v0, v1, top) in enumerate(EXT):
        e = k * .013
        box(m, u0 + .45, u1 - .45, v0 + .45, v1 - .45, base - .06 - e, g + top, "ob-dark", True)
        z = g + 3.0 + k * .07
        box(m, u0 + e, u1 - e, v0 + e, v1 - e, base - .08 - e, z, "ob-modern")
        while z < g + top - 2:
            box(m, u0 + e, u1 - e, v0 + e, v1 - e, z + 1.6, min(z + 3.8, g + top) + .6, "ob-modern")
            z += 3.8
        box(m, u0 - .1 + e, u1 + .1 - e, v0 - .1 + e, v1 + .1 - e, g + top - .01, g + top + 1.0, "ob-modern")
    return turn_mesh(m, THETA)


if __name__ == "__main__":
    run(NAME, build, FINISH)
