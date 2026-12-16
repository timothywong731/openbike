"""The department store on the corner of Knightsbridge and Sloane Street (C. W. Stephens, 1889-94; not listed). No shop name,
monogram or logo is modelled: the store is drawn by its shape, materials and colours only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/chelsea_harvey_nichols.py

Look-only Wikimedia Commons photographs ("2017 Harvey Nichols, Knightsbridge store 01.jpg", "Harvey Nichols - Knightsbridge.jpg")
give the composition: red brick banded with pale stone over a stone ground floor of shop windows and a stone-faced first floor of
arched windows; two more banded brick floors under the main cornice, a brick attic and a mansard with dormers; tall square domes
with lucarnes on pavilions at the two Knightsbridge corners, and a gabled centrepiece in the middle of the Knightsbridge front.

Survey (lm162_chelsea_survey.json "harvey-nichols", OSM way 146130119; x east, y north): the Knightsbridge front is the outline's
first edge (vertex 0, the Sloane Street corner, to vertex 1), the Sloane Street front the last (vertex 9 to 0); vertices 1-3 round
the Seville Street corner. Heights from the EA LiDAR: Knightsbridge at 10.2 m OD, the mansard's top about 35 m OD, the domes'
tops 40 m (Sloane Street corner) and 41.6 m (Seville Street corner), the centrepiece about 39 m. Storeys are scaled from the
photographs to those heights.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _chelsea_kit import arc, corner_quad, edges, hip, main, oculus, ring_solid, row, scaled_solid, section_slab, simplify, window

NAME = "harvey-nichols"
G = 10.2                    # Knightsbridge, m OD
EAVES = G + 21.5            # the attic's top
BR, ST, SH = "c-red-brick", "c-portland", "c-portland-shade"


def elevation(m, L, street, keep=lambda x: True):
    """One front in civic.wall's frame (x along the edge from its midpoint, negative y outward)."""
    if street:
        for c in row(L, 4.6, 1.2):          # shop windows between the stone piers, set back with the ground storey
            window(m, c, G + .5, 3.4, 3.9, trim=SH, reveal=.1, y=.2)
    for c in row(L, 3.2, 1.5):
        window(m, c, G + 6.0, 1.7, 3.4, arch=6, trim=SH, reveal=.18)
        window(m, c, G + 10.9, 1.4, 2.5, reveal=.16)
        window(m, c, G + 14.3, 1.4, 2.5, reveal=.16)
        window(m, c, G + 18.6, 1.2, 1.8, reveal=.12)
        if street and c % 6.4 < 3.2 and keep(c):   # dormers in the mansard, every other bay
            m.box(c, 1.55, G + 21.3, 1.7, 1.9, 2.5, "c-slate")
            window(m, c, G + 21.9, 1.0, 1.5, arch=6, reveal=.1, y=.6)


def pavilion(m, quad, top):
    """A corner pavilion over the attic: a brick stage, a stone cornice, a square lead dome with a lucarne on each face."""
    from civic import wall
    k = (top - G - 24.6) / 5.4
    scaled_solid(m, quad, [(G + 20.8, 1.0), (G + 24.25, 1.0)], BR)
    scaled_solid(m, quad, [(G + 24.2, 1.05), (G + 24.62, 1.05)], ST)
    scaled_solid(m, quad, [(G + 24.58, 1.0), (G + 24.6 + 1.6 * k, .97), (G + 24.6 + 3.7 * k, .8), (G + 24.6 + 4.9 * k, .48),
                           (top, .12)], "c-lead-dark")
    scaled_solid(m, quad, [(top - .05, .07), (top + .9, .02)], "c-iron")                 # finial
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        with wall(m, a, b) as w:
            m.box(0, 1.1, G + 24.5, 1.9, 1.9, 2.6 * k + .4, ST)
            window(m, 0, G + 25.0, 1.1, 1.7 * k, arch=6, reveal=.08, y=.15)


def centrepiece(m, x0):
    """The Knightsbridge front's gabled centre over the attic: brick with a stone coping and paired arched lights."""
    sec = [(x0 - 4.5, G + 21.3), (x0 + 4.5, G + 21.3), (x0 + 4.5, G + 24.6)] + arc(x0, G + 22.4, 4.9, 0.47, 2.67, 8)[1:-1] + \
          [(x0 - 4.5, G + 24.6)]
    section_slab(m, sec, -.05, 2.5, BR)
    cop = [(x0 - 4.8, G + 24.4), (x0 + 4.8, G + 24.4), (x0 + 4.8, G + 24.85)] + arc(x0, G + 22.4, 5.25, 0.47, 2.67, 8)[1:-1] + \
          [(x0 - 4.8, G + 24.85)]
    section_slab(m, cop, -.12, .5, ST)
    for c in (x0 - .85, x0 + .85):
        window(m, c, G + 22.0, 1.2, 2.4, arch=6, reveal=.14)
    oculus(m, x0, G + 25.6, 1.3, 1.0, y=0.0)


def build(m, p):
    from civic import wall
    o = [tuple(v) for v in p["outline"]]
    assert len(o) == 10, len(o)
    base = p["ground_min"] - .3
    ring = o
    ring_solid(m, ring, base, G + 5.0, ST, -.2)                   # the stone ground storey, 0.2 m inside the outline
    ring_solid(m, ring, G + 4.9, EAVES, BR)
    ring_solid(m, ring, G + 5.0, G + 9.95, ST, .04)               # the stone-faced first floor
    ring_solid(m, ring, G + 4.85, G + 5.35, SH, .25)              # fascia cornice over the shops
    ring_solid(m, ring, G + 9.9, G + 10.35, ST, .2)
    for k in range(6):                                            # the stone stripes in the brick
        z = G + 11.1 + 1.12 * k
        ring_solid(m, ring, z, z + .26, ST, .03)
    ring_solid(m, ring, G + 17.55, G + 18.15, ST, .35)            # main cornice
    ring_solid(m, ring, G + 21.15, G + 21.62, ST, .22)            # attic cornice
    hip(m, simplify(ring, 1.0), EAVES - .08, G + 25.2, 2.4, "c-slate")
    ne = corner_quad(o[1], o[0], o[9], 10.0, 10.0)               # the Sloane Street corner
    nw = corner_quad(o[4], o[2], o[0], 9.6, 9.6)                  # the Seville Street corner, round the rounded end
    pavilion(m, ne, 40.0)
    pavilion(m, nw, 41.5)
    for i, a, b in edges(ring):
        with wall(m, a, b) as L:
            if i == 0:
                elevation(m, L, True, lambda x: abs(x + 1.7) > 6 and abs(x) < L / 2 - 11)
                centrepiece(m, -1.7)
            elif i == 9:
                elevation(m, L, True, lambda x: abs(x) < L / 2 - 11)
            elif L > 8:
                elevation(m, L, False)


if __name__ == "__main__":
    main(NAME, build)
