"""Wellington Barracks, the main centre block with its east and west wings, Birdcage Walk (Sir Frederick Smith with Philip
Hardwick, 1833-59, rebuilt behind the facades 1980-83; Historic England 1218567, grade II; OSM ways 25445915, 946492563 and
946492562).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pallmall_wellington_barracks.py

The long cream stucco front set back behind the parade ground on Birdcage Walk, in a plain military Grecian: the central range 27
windows wide and three storeys over a rusticated ground floor, giant Doric pilasters on the upper floors carrying an entablature and
a blocking course, the middle three bays slightly advanced under a pediment with a clock; a tetrastyle Greek Doric portico in the
middle and a prostyle portico either side; the two wings, three windows wide, each pedimented over its own portico (the list
entry). The Greek Doric column screens that link the wings to the range stand between the OSM ways and are left out.

Built in the barracks' axis frame (u along the front, 11 degrees north of east; v across it, +v facing the parade ground; z metres
OD), then turned into the survey frame (the site is the three ways' centroid). Heights from the EA 1 m LiDAR: the parade ground
3.2-4.5 m OD; the range's parapet 21-22.7 and the wings' 20.7-21.7. The DSM puts the front about a metre outside the OSM outline;
the model's front stands just inside it and the porticoes stand shallow in front of it, within the outline. The flanking porticoes'
places, the pilasters' rhythm and window sizes are stylised, after the look-only Wikimedia Commons photograph "London , Westminster
- Wellington Barracks - geograph.org.uk - 1739568.jpg". The clock carries plain hour marks, no numerals. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _pallmall_kit import (band, box, edges, feat, order, pediment, pilasters, plinth, rect, ring, run, to_uv, turn,  # noqa: E402
                           window)
from _stjames_kit import SURVEY, disc   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "wellington-barracks"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"wb-stucco": "ece4d2", "wb-trim": "f3ecdd", "wb-shade": "d9ccb3", "wb-roof": "897f80", "wb-door": "4a3a30",
          "wb-clock": "2e2b2c"}
STUCCO, TRIM, SHADE, ROOF, DOOR, CLOCK = FINISH
TH = math.radians(11.0)
Z0 = 4.4
N = math.pi / 2
RUST = .06
FLOORS = ((5.4, 8.2, 1.4), (10.0, 12.6, 1.4), (14.2, 16.6, 1.35))
ENT, TOP = 17.6, 21.4                     # the entablature's foot; the blocking course's top
MAIN = (-46.4, 48.7, -6.7, 6.0)           # the range's walls (the porticoes stand in front, inside the outline's 7.05)
WINGS = ((-73.5, -60.2, -7.6, 6.2, 3.86), (62.4, 75.4, -6.3, 6.0, 3.4))
UC, PITCH = 1.15, 3.5                     # the range's middle and its bays


def part(p, w):
    """A ways's outline turned into this frame about the main site."""
    s = SURVEY[w]
    dx, dy = s["site"][0] - p["site"][0], s["site"][1] - p["site"][1]
    return to_uv([(x + dx, y + dy) for x, y in s["outline"]], TH)


def block(m, u0, u1, v0, v1, k, gmin):
    """One stucco block: the rusticated ground floor, the entablature on the upper floors, the blocking course and the roof."""
    r = ring(u0, u1, v0, v1)
    box(m, u0, u1, v0, v1, gmin - .1, TOP - .02, STUCCO)
    box(m, u0 - RUST, u1 + RUST, v0 - RUST, v1 + RUST, gmin - .08, 9.0 + .01 * k, SHADE)
    for i, (p0, p1) in enumerate(edges(r)):
        j = (i + k) % 2
        band(m, p0, p1, 8.95 + .01 * j, 9.3 + .01 * j, -.1, .16 + .01 * j, TRIM, .14 + .01 * j)            # the first-floor course
        band(m, p0, p1, ENT + .01 * j, ENT + 1.2 + .01 * j, -.12, .1 + .01 * j, TRIM, .08 + .01 * j)        # architrave and frieze
        band(m, p0, p1, ENT + 1.15 + .01 * j, ENT + 1.65 + .01 * j, -.14, .42 + .01 * j, SHADE, .4 + .01 * j)  # the cornice
        band(m, p0, p1, TOP - .3 + .01 * j, TOP + .01 * j, -.16, .06 + .01 * j, TRIM, .04 + .01 * j)        # the blocking course
    box(m, u0 + 1.0, u1 - 1.0, v0 + 1.0, v1 - 1.0, TOP - .2, TOP + .9, ROOF)


def bays(m, us, v, ang, ground=lambda u: True):
    for u in us:
        o = (u, v)
        if ground(u):
            window(m, (u, v + RUST if ang == N else v - RUST), ang, *FLOORS[0][2:], *FLOORS[0][:2], "square", TRIM, fw=.12,
                   proud=.08, depth=.18, sill=False)
        for z0, z1, w in FLOORS[1:]:
            window(m, o, ang, w, z0, z1, "square", TRIM, fw=.14, proud=.1, depth=.12)


def portico(m, uc, n, pitch, vw, top):
    """A Greek Doric portico of n columns at pitch on the wall at v = vw: columns, an entablature and a blocking course."""
    w = (n - 1) * pitch / 2 + .6
    for k in range(n):
        order(m, uc - (n - 1) * pitch / 2 + k * pitch, vw + .5, Z0 + .04, top, .3, TRIM, "doric")
    box(m, uc - w, uc + w, vw - .23, vw + 1.0, top - .02, top + .75, TRIM)
    box(m, uc - w - .08, uc + w + .08, vw - .24, vw + 1.04, top + .73, top + 1.05, SHADE)
    box(m, uc - w + .1, uc + w - .1, vw - .25, vw + .92, top + 1.03, top + 1.4, TRIM)
    door(m, uc, vw)


def door(m, u, v):
    feat(m, (u, v + RUST), N, rect(-.85, .85, Z0 + .02, 7.9), -.1, .03, DOOR)
    feat(m, (u, v + RUST), N, rect(-1.1, 1.1, 7.88, 8.2), -.1, .1, TRIM)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, SHADE)
    for w in ("wellington-barracks-west-wing", "wellington-barracks-east-wing"):
        plinth(m, part(p, w), SURVEY[w]["ground_min"] - .3, Z0 + .12, SHADE)
    # the central range: 27 bays, the advanced centre under its pediment and clock, giant pilasters, three porticoes
    u0, u1, v0, v1 = MAIN
    block(m, u0, u1, v0, v1, 0, p["ground_min"])
    us = [UC + (k - 13) * PITCH for k in range(27)]
    cu0, cu1 = UC - 1.5 * PITCH, UC + 1.5 * PITCH
    box(m, cu0, cu1, v1 - .2, v1 + .15, Z0 - .04, TOP + .12, STUCCO)                    # the advanced centre
    box(m, cu0 - RUST, cu1 + RUST, v1 - .18, v1 + .15 + RUST, Z0 - .02, 9.02, SHADE)
    band(m, (cu1, v1 + .15), (cu0, v1 + .15), ENT + .03, ENT + 1.68, -.2, .45, SHADE, .3)
    pediment(m, (UC, v1 + .15), N, cu1 - cu0 + .8, ENT + 1.66, 2.9, -.6, .4, TRIM)
    disc(m, (UC, v1 + .15), N, ENT + 2.65, .62, .38, .5, SHADE)                            # the clock: its ring and face
    disc(m, (UC, v1 + .15), N, ENT + 2.65, .5, .44, .54, TRIM)
    for k in range(12):
        a = k * math.tau / 12
        feat(m, (UC, v1 + .15), N, rect(.38 * math.cos(a) - .03, .38 * math.cos(a) + .03, ENT + 2.65 + .38 * math.sin(a) - .05,
                                         ENT + 2.65 + .38 * math.sin(a) + .05), .5, .58, CLOCK)
    feat(m, (UC, v1 + .15), N, rect(-.025, .025, ENT + 2.6, ENT + 2.97), .5, .6, CLOCK)
    feat(m, (UC, v1 + .15), N, rect(-.04, .27, ENT + 2.63, ENT + 2.69), .52, .62, CLOCK)
    for k in range(3, 27, 3):
        if k in (12, 15):
            continue
        a = UC + (k - 13.5) * PITCH
        feat(m, (a, v1), N, rect(-.35, .35, 9.28, ENT + .02), -.13, .12, TRIM)
    for k in (12, 15):
        a = UC + (k - 13.5) * PITCH
        feat(m, (a, v1 + .15), N, rect(-.35, .35, 9.28, ENT + .05), -.13, .12, TRIM)
    bays(m, [u for u in us if not cu0 < u < cu1], v1, N, lambda u: all(abs(u - c) > 2.0 for c in (UC - 24.5, UC + 24.5)))
    bays(m, [u for u in us if cu0 < u < cu1], v1 + .15, N, lambda u: False)
    portico(m, UC, 4, 2.6, v1 + .15, 8.4)
    for c in (UC - 24.5, UC + 24.5):
        portico(m, c, 2, 2.8, v1, 8.4)
    for u in us[::2]:
        window(m, (u, v0), -N, 1.35, 10.0, 12.6, "square", TRIM, fw=.12, proud=.08, depth=.12, sill=False)
    # the wings: three bays each under a pediment, over a portico
    for k, (a, b, c, d, gmin) in enumerate(WINGS):
        block(m, a, b, c, d, k + 1, gmin)
        mid = (a + b) / 2
        pediment(m, (mid, d), N, b - a + .7, ENT + 1.64, 2.6, -.5, .42 + .01 * k, TRIM)
        bays(m, [mid - 3.6, mid, mid + 3.6], d, N, lambda u: abs(u - mid) > 1.0)
        portico(m, mid, 4, 1.8, d, 8.4)
        for v in (c + 3.5, (c + d) / 2, d - 3.5):
            ang = 0.0 if k else math.pi
            uu = b if k else a
            for z0, z1, w in FLOORS[1:]:
                window(m, (uu, v), ang, w, z0, z1, "square", TRIM, fw=.14, proud=.1, depth=.12)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
