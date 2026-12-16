"""The Science Museum, Exhibition Road (the East Block by Richard Allison, 1919-28, with the 1960s Centre Block and the Wellcome Wing
of 2000 behind it). OSM way 27765411. No Historic England list entry was found for it.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensington_science_museum.py

The model, in the building's frame (x along AZ 8.5 degrees, the outline's dominant edges: east to Exhibition Road; y north; z metres
OD): the Portland stone Exhibition Road front, 68 m long, with its rusticated ground floor of arched windows and the three
entrance arches, a loggia of ten giant columns across the middle 44 m with three storeys of glazing behind them, solid end bays, a
deep entablature and cornice and the attic; behind it the East Block's ranges round the top-lit central hall; the Centre Block's
long ranges with banded windows; and the Wellcome Wing at the west end with its blue glass wall.

Heights from the EA 1 m LiDAR (lm162_kensington_survey.json and the DSM over the plan): Exhibition Road at 9.7-9.8 m OD, the
ground falling to 6.5 at the south-west; the front's attic parapet 34.5; the central hall's roof 42.1 and its plant to 48;
the south range 38.3; the Centre Block's ranges 34.5 and its raised middle 38.2; the Wellcome Wing 40.0 and its core 44.5. The
column screen's order, the storey heights, the window rhythm and the Wellcome Wing's glass are stylised from the building's
well-known composition, not measured or traced from any photograph. No lettering. Sources: content/landmarks/SOURCES.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensington import outline, run, window  # noqa: E402

NAME = "science-museum"
AZ = 8.5
INSCRIPTIONS = []
PALETTE = {"sm-portland": "e3dccb", "sm-band": "d2c9b5", "sm-concrete": "c9c4ba", "sm-roof": "a7a9ab", "sm-door": "7a6a55"}
PT, BD, CO, RF = "sm-portland", "sm-band", "sm-concrete", "sm-roof"
TOP_FRONT = 34.5
STREET = 9.7                     # Exhibition Road's pavement
LOGGIA, RECESS = 22.0, 1.45      # the column screen's half length and depth
# raised blocks over the main mass: x0, x1, y0, y1, top, colour
BLOCKS = (
    (-153.7, -92.4, -18.6, 23.9, 40.0, CO),     # the Wellcome Wing
    (-122.0, -93.0, -12.0, 12.0, 44.5, RF),     # its core
    (-80.0, -5.0, -17.0, -1.0, 38.2, CO),       # the Centre Block's raised middle
    (73.0, 120.0, -16.0, -1.0, 38.3, PT),       # the East Block's south range
    (79.0, 119.8, 4.0, 27.0, 42.1, PT),         # the central hall
    (85.0, 91.0, 11.0, 20.0, 48.0, RF),         # its plant
)


def front_edge(ring):
    """The outline's Exhibition Road edge: the one furthest east."""
    i = max(range(len(ring)), key=lambda k: ring[k][0] + ring[(k + 1) % len(ring)][0])
    return i, ring[i], ring[(i + 1) % len(ring)]


def build(p):
    from city_landmarks import box, lathe, prism
    from civic import wall
    from urban import KitMesh

    m = KitMesh()
    ring = outline(p, AZ)
    i, a, b = front_edge(ring)
    w = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5
    ux, uy = (b[0] - a[0]) / w, (b[1] - a[1]) / w
    at = lambda lx, d=0.0: (a[0] + ux * (w / 2 + lx) - uy * d, a[1] + uy * (w / 2 + lx) + ux * d)   # d inward
    notch = [at(-LOGGIA), at(-LOGGIA, RECESS), at(LOGGIA, RECESS), at(LOGGIA)]
    prism(m, ring[:i + 1] + notch + ring[i + 1:], p["ground_min"] - .3, TOP_FRONT, PT)

    k = [0]
    for x0, x1, y0, y1, top, colour in BLOCKS:
        k[0] += 1
        box(m, x0, x1, y0, y1, TOP_FRONT - .5 + .011 * k[0], top + .006 * k[0], colour)
        box(m, x0 - .1, x1 + .1, y0 - .1, y1 + .1, top + .006 * k[0] - .01, top + .006 * k[0] + .25, BD)   # the coping

    # the Exhibition Road front, in its own frame: x along the front, -y out to the street
    with wall(m, a, b):
        box(m, -LOGGIA, LOGGIA, -.001, RECESS + .2, p["ground_min"] - .25, 15.5, PT)        # the ground floor under the loggia
        box(m, -LOGGIA, LOGGIA, -.001, RECESS + .2, 29.5, TOP_FRONT - .002, PT)             # the entablature and attic over it
        box(m, -w / 2 - .02, w / 2 + .02, -.3, .5, 15.3, 15.85, BD)                         # the ground floor's cornice
        box(m, -w / 2 - .05, w / 2 + .05, -.38, .6, 31.3, 31.95, BD)                        # the main cornice
        box(m, -w / 2 - .03, w / 2 + .03, -.12, .6, TOP_FRONT - .05, TOP_FRONT + .3, BD)    # the parapet's coping
        for x0, x1 in ((-w / 2 - .01, -5.4), (5.4, w / 2 + .01)):                          # the plinth course
            box(m, x0, x1, -.06, .3, STREET + .6, STREET + .9, BD)
        for j in range(-2, 12):                                 # the bays follow the columns' rhythm
            x = -LOGGIA + 2.2 + 4.4 * j
            if abs(x) < 5:
                continue
            window(m, x, -.01, 10.8, 2.0, 3.9, BD, arch=4)
            window(m, x, -.01, 32.3, 1.5, 1.4, BD)
            if abs(x) > LOGGIA + .5:                                                        # the end bays
                for z, h in ((16.6, 3.0), (21.1, 3.0), (25.6, 2.6)):
                    window(m, x, -.01, z, 1.8, h, BD)
        for x in (-3.6, 0.0, 3.6):                                                          # the entrance arches
            window(m, x, -.01, STREET + .1, 2.8, 4.9, PT, arch=6, reveal=.3)
        # the loggia: glazing on its back wall between ten giant columns
        for j in range(11):
            x = -LOGGIA + 4.4 * j
            if j < 10:
                for z, h in ((16.2, 3.7), (20.7, 3.7), (25.2, 3.6)):
                    window(m, x + 2.2, RECESS - .01, z, 3.1, h, BD, reveal=.12)
            if j in (0, 10):                                                                # the antae
                xs = x + (.35 if j == 0 else -.35)
                box(m, xs - .35, xs + .35, -.002, RECESS + .1, 15.84, 29.51, PT)
            else:                                                                           # the giant columns
                cy = RECESS / 2
                box(m, x - .75, x + .75, cy - .75, cy + .75, 15.84, 16.35, BD)
                lathe(m, x, cy, [(16.34, .62), (16.7, .6), (27.9, .52), (28.2, .6), (28.75, .72)], PT, 10)
                box(m, x - .8, x + .8, cy - .8, cy + .8, 28.7, 29.51, BD)
        box(m, -LOGGIA, LOGGIA, .2, RECESS + .15, 15.45, 15.86, BD)                          # the loggia's floor

    # banded windows on the other long faces, and the Wellcome Wing's glass wall
    for (x0, y0), (x1, y1), z0, rows in (
            ((-82.1, -22.2), (-6.7, -22.1), 8.0, 5), ((5.1, -19.0), (25.9, -19.2), 8.3, 5), ((25.9, -22.7), (61.9, -22.8), 8.4, 5),
            ((61.9, -24.6), (90.8, -24.7), 8.6, 5), ((90.8, -23.1), (133.8, -23.2), 9.3, 5),
            ((-6.7, -27.9), (-1.9, -28.0), 7.5, 5), ((120.3, 35.8), (71.0, 36.0), 10.6, 5), ((63.6, 3.5), (18.8, 3.7), 8.6, 5),
            ((-1.9, 9.3), (-76.4, 9.5), 8.3, 5), ((-153.9, -18.8), (-118.9, -18.7), 7.0, 6),
            ((-118.8, -21.3), (-91.9, -21.2), 7.0, 6)):
        with wall(m, (x0, y0), (x1, y1)) as ww:
            n = max(1, int(ww // 9.0))
            for j in range(n):
                xc = -ww / 2 + (j + .5) * ww / n
                for r in range(rows):
                    window(m, xc, -.01, z0 + 2.0 + 4.3 * r, min(7.4, ww / n - 1.4), 2.2, CO, reveal=.1)
    with wall(m, (-154.1, 24.1), (-153.9, -18.8)) as ww:
        window(m, 0, -.01, 9.0, ww - 3.0, 24.5, CO, reveal=.12)                               # the blue glass wall
    return m


if __name__ == "__main__":
    run(sys.modules[__name__])
