"""Cadogan Hall, Sloane Terrace: the former First Church of Christ, Scientist (Robert Fellowes Chisholm, 1904-07; Historic England
1226700, Grade II), a concert hall since 2004. No hall name, lettering or clock numerals are modelled.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/sloane_cadogan_hall.py

From the list entry: Portland stone ashlar in a Byzantine style; a five-bay granite arcade on the ground storey with seven round-headed
two-light windows over it, the entrance central, and a dome-capped campanile at the south-east corner. (The brief called it red-brick
Romanesque; the list entry and the photographs show pale Portland stone, which is what is built.) The look-only Wikimedia Commons and
Geograph photographs "Cadogan Hall in Sloane Terrace - geograph.org.uk - 1675357.jpg", "Cadogan Hall, Sloane Terrace, SW1 -
geograph.org.uk - 1804955.jpg" and "Cadogan Hall, London 01.jpg" give the rest: the arcade's round arches on short granite columns
with carved capitals, the windows' central colonnettes, the plain east bay with grouped narrow windows under the campanile, the
campanile's clock, its three-light arched belfry, the corbelled balcony and the round lantern drum under a lead dome.

Survey (lm162_sloane_survey.json "cadogan-hall", OSM way 95437784, run with --route chelsea-bridge-knightsbridge: +y faces Sloane
Street to the west, +x is north). The Sloane Terrace front is the outline's 42.5 m south edge (edge 5); the east edge is the party
wall with the flats at 5 Sloane Terrace, and the west and north edges back onto Sloane Street's buildings and Wilbraham Place. The EA
LiDAR over the 6.8 m OD survey ground gives the hall's walls about 16 m and its roof's ridge 21 m high along the plan's long axis, the
east bay at 15-18 m, and the campanile (x -13 to -9, y -19 to -15) with the DSM top at 42.4 m OD. The campanile's stages are scaled
from the photographs to that height. The ground storey stands 0.45 m inside the outline, so the arcade's columns stay within it; above
2.3 m the cornices and the campanile's balcony stand at most 0.35 m proud.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sloane_kit import arc, edges, hip, main, ring_solid, row, section_slab, window

NAME = "cadogan-hall"
G = 6.8                                    # Sloane Terrace, m OD
PS, SH, GR, SL, LD, GL = "c-portland", "c-portland-shade", "c-ragstone", "c-slate", "c-lead", "c-glass"
PARAPET = G + 15.6
TW = (-12.3, -7.6, -19.4, -14.6)           # the campanile's plan: x0, x1, y0, y1


def front(m, L):
    """The Sloane Terrace front in civic.wall's frame: x from the west end (-L/2) to the east (+L/2), negative y out to the street."""
    from city_landmarks import lathe
    h = L / 2
    # the arcade: five round arches on granite columns, the ground storey's face 0.45 m back
    x0, bay = -h + 2.2, 5.0
    for k in range(5):
        window(m, x0 + bay * (k + .5), G - .1, 3.9, 5.9, arch=8, trim=PS, reveal=.25, y=.45)
        m.finishes[-1] = ("c-door", False)
    for k in range(6):
        x = x0 + bay * k
        lathe(m, x, .45, [(G - .3, .34), (G + .25, .34), (G + .25, .27), (G + 3.6, .24)], GR, 10)
        m.box(x, .4, G + 3.6, .78, .78, .5, PS)                                   # the carved capital, as a block
    m.box(x0 + bay * 2.5, -.08, G + 6.25, bay * 5 + .8, .3, .5, SH)               # string course over the arcade
    # seven round-headed two-light windows over it
    for x in [x0 + .7 + (bay * 5 - 1.4) * (k + .5) / 7 for k in range(7)]:
        window(m, x, G + 8.0, 2.0, 5.2, arch=8, reveal=.18)
        m.box(x, -.05, G + 8.05, .16, .16, 3.6, PS)                               # the colonnette between the lights
    # the east bay under the campanile: a doorway and grouped narrow windows
    xe = (x0 + bay * 5 + h) / 2
    window(m, xe - 1.5, G - .1, 2.0, 3.6, trim=PS, reveal=.15, y=.45)
    m.finishes[-1] = ("c-door", False)
    for z, hgt in ((G + 7.6, 2.8), (G + 11.6, 2.6)):
        for dx in (-.95, 0, .95):
            window(m, xe + dx, z, .7, hgt, reveal=.12)
        m.box(xe, -.08, z - .35, 3.2, .24, .3, SH)
    # cresting along the parapet
    for x in row(L - 1.0, 1.7, .4):
        m.box(x, .1, PARAPET, .3, .3, .55, PS)


def campanile(m, p):
    """The campanile over the plain east bay, in the survey frame: a square stone shaft, the clock, a three-light belfry, a cornice
    and corbelled balcony, a round lantern drum and its lead dome."""
    from city_landmarks import box, lathe, obox
    from civic import wall
    x0, x1, y0, y1 = TW
    cx, cy, _w = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0
    top = p["top"]
    box(m, x0, x1, y0, y1, G + 14.5, G + 30.4, PS)
    box(m, x0 - .22, x1 + .22, y0 - .22, y1 + .22, PARAPET - .3, PARAPET + .14, SH)        # string at the parapet line
    box(m, x0 - .2, x1 + .2, y0 - .2, y1 + .2, G + 30.3, G + 31.0, SH)                      # cornice
    box(m, x0 - .35, x1 + .35, y0 - .35, y1 + .35, G + 30.95, G + 31.25, PS)                # the corbelled balcony
    lathe(m, cx, cy, [(G + 31.2, 1.75), (G + 33.6, 1.75), (G + 33.6, 2.0), (G + 33.9, 2.0)], PS, 12)   # the lantern drum
    lathe(m, cx, cy, [(G + 33.85, 1.85), (G + 34.6, 1.6), (G + 35.1, 1.1), (top - .6, .35), (top - .6, .12), (top, .06)], LD, 12)
    for k in range(6):                                                                       # the drum's arched openings
        a = k * math.tau / 6 + math.pi / 12
        n = len(m.finishes)
        obox(m, cx + 1.72 * math.cos(a), cy + 1.72 * math.sin(a), .3, .08, G + 31.8, G + 33.2, a + math.pi / 2, GL)
        m.finishes[n:] = [(GL, True)] * (len(m.finishes) - n)
    # the four faces, each in civic.wall's frame (CCW: outward is negative y)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i, a, b in edges(ring):
        with wall(m, a, b) as L:
            for dx in (-1.3, 0, 1.3):                                                        # the belfry's three lights
                window(m, dx, G + 24.6, .95, 3.8, arch=6, reveal=.18)
            m.box(0, -.1, G + 24.25, L - .2, .3, .3, SH)                                    # its sill course
            section_slab(m, arc(0, G + 22.4, .95, 0, math.tau, 12)[:-1], -.06, .08, SH)        # the clock's stone ring
            section_slab(m, arc(0, G + 22.4, .8, 0, math.tau, 12)[:-1], -.12, .02, "s-white")  # and its plain face
            for dx in (-.6, .6):
                window(m, dx, G + 16.4, .7, 3.8, arch=6, reveal=.12)                         # the shaft's paired lights


def build(m, p):
    from civic import wall
    ring = [tuple(v) for v in p["outline"]]
    base = p["ground_min"] - .3
    ring_solid(m, ring, base, G + 6.4, PS, -.45)                    # the ground storey, 0.45 m inside the outline (the arcade's line)
    ring_solid(m, ring, G + 6.3, PARAPET, PS)                       # the stone body
    ring_solid(m, ring, base - .05, G + .3, GR, -.38)               # granite plinth
    ring_solid(m, ring, G + 14.4, G + 14.95, SH, .3)                # main cornice
    ring_solid(m, ring, PARAPET - .05, PARAPET + .05, SH, .12)      # the parapet's coping
    # the hall's roof: hipped slate over the parapet, its ridge along the plan's long axis
    hip(m, [(-11.6, -12.0), (11.9, -12.0), (11.9, 16.5), (-11.6, 16.5)], PARAPET - .2, G + 21.0, 11.5, SL)
    campanile(m, p)
    for i, a, b in edges(ring):
        with wall(m, a, b) as L:
            if i == 5:
                front(m, L)
            elif i == 9:                                            # the north side to Wilbraham Place: round-headed windows
                for x in row(L, 4.2, 2.0):
                    window(m, x, G + 8.5, 1.5, 4.4, arch=8, reveal=.15)


if __name__ == "__main__":
    main(NAME, build)
