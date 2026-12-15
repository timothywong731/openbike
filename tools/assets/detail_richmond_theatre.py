"""Richmond Theatre, Little Green (Frank Matcham, 1899; Grade II*, NHLE 1065384), on its OSM footprint (way 296360192).

The red-brick front with buff terracotta dressings faces Little Green on the footprint's north-west edge: two corner towers
with arched windows, terracotta bands and copper-green domes on octagonal drums; between them a great arched window under a
round-arched central gable; and the ground storey set back under a glazed canopy, so the canopy stays inside the footprint
and above 2.3 m. Arched windows run down the side walls, and the fly tower rises behind. See content/landmarks/SOURCES.md.
"""
import math

from city_landmarks import lathe, prism, slab_y
from civic import edges, opening, wall
from district_landmarks import dome
from _lettering import inscription
from urban import COLORS, linear

ART = {"rt-buff": "d6b07f"}   # buff terracotta; the brick, copper green and glass are the district palette's
T = 4.2      # tower width
R = 2.0      # the ground storey's set-back under the canopy
U = .6       # the upper front's face between the towers


def window(m, x, y, z, w, h, arch=0, trim="rt-buff", reveal=.22):
    """A terracotta surround with its glass recessed in the reveal, on the glazing material."""
    opening(m, x, y, z, w, h, "glass", arch, trim, reveal)
    m.finishes[-1] = ("glass", True)


def build(m, p):
    m.verts.clear(), m.faces.clear(), m.finishes.clear()   # the plain massing goes: the ground storey is set back
    for key, value in ART.items():
        COLORS.setdefault(key, tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4)))
    g, t, ring = p["ground"], p["eaves"], p["outline"]
    A, B, C, D = ring
    mid = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    w = math.dist(A, B)
    c, s = (B[0] - A[0]) / w, (B[1] - A[1]) / w

    def loc(q):
        u, v = q[0] - mid[0], q[1] - mid[1]
        return (u * c + v * s, -u * s + v * c)

    x0, x1 = -w / 2, w / 2
    inner = w - 2 * T          # the front between the towers
    with wall(m, A, B):
        # Massing: the towers at the plot's corners, the ground storey set back between them, the auditorium behind.
        prism(m, [(x0, 0), (x0 + T, 0), (x0 + T, R), (x1 - T, R), (x1 - T, 0), (x1, 0), loc(C), loc(D)], g - 1.8, t, "brick")
        m.box(0, (U + R + .1) / 2, g + 4.2, inner + .6, R + .1 - U, t + .45 - g - 4.2, "brick")      # the upper front
        # The ground storey: glazed doors on the set-back wall, the canopy and its fascia with the name.
        for k in (-2, -1, 0, 1, 2):
            window(m, k * 2.35, R, g + .1, 1.5, 2.7, trim="umber", reveal=.16)
        m.box(0, 1.15, g + 3.1, inner + .4, 1.9, .2, "copper")
        m.box(0, .25, g + 2.95, inner + .5, .3, .6, "rt-buff")
        inscription(m, "RICHMOND THEATRE", inner - 1.5, .1, g + 3.25, "red", font="sans")
        # The upper front: string course, the great arched window, paired arched windows, cornice.
        m.box(0, U - .08, g + 4.1, inner + .7, .3, .35, "rt-buff")
        window(m, 0, U, g + 5.2, 5.2, 7.2, arch=10, reveal=.3)
        for k in (-1, 1):
            for j in (-1, 1):
                window(m, k * 4 + j * .7, U, g + 5.4, 1.05, 3.1, arch=6)
            window(m, k * 4, U, g + 9.6, 1.6, 1.6, arch=6)
        m.box(0, U - .15, t - .55, inner + .8, .5, .4, "rt-buff")
        # The round-arched central gable with its lunette.
        arc = [(5.6 * math.cos(i * math.pi / 12), t + .5 + 3.6 * math.sin(i * math.pi / 12)) for i in range(13)]
        slab_y(m, [(-5.6, t - .3), (5.6, t - .3)] + arc, U - .1, U + .7, "brick")
        arc = [(5.9 * math.cos(i * math.pi / 12), t + .5 + 3.85 * math.sin(i * math.pi / 12)) for i in range(13)]
        slab_y(m, [(-5.9, t + .2), (5.9, t + .2)] + arc, U - .2, U + .4, "rt-buff")                   # its coping
        window(m, 0, U - .1, t + .6, 2.4, 2.4, arch=8)
        # The towers: terracotta bands, arched windows, the open upper stage, octagonal drums and copper domes.
        for tx in (x0 + T / 2, x1 - T / 2):
            for z in (g + 4.1, g + 8.6, t - .55):
                m.box(tx, .02, z, T - .1, .2, .35, "rt-buff")
            for z, h in ((g + .3, 2.8), (g + 5, 3), (g + 9.4, 2.6)):
                window(m, tx, 0, z, 1.3, h, arch=6)
            ty = T / 2
            m.box(tx, ty, t - .3, T - .6, T - .6, 3.4, "brick")
            for k in (-1, 1):
                m.box(tx + k * (T - .6) / 2, ty - (T - .6) / 2 + .05, t - .25, .4, .3, 3.45, "rt-buff")     # quoins
            window(m, tx, .3, t + .2, 1.1, 2.2, arch=6)
            m.box(tx, ty, t + 3.05, T - .3, T - .3, .3, "rt-buff")
            lathe(m, tx, ty, [(t + 3.3, 1.65), (t + 4.6, 1.65), (t + 4.7, 1.85), (t + 4.9, 1.85)], "rt-buff", 8)
            dome(m, tx, ty, t + 4.9, 1.75, 2.8, "copper", 8)
            lathe(m, tx, ty, [(t + 7.55, .14), (t + 8.4, .1), (t + 8.5, .2), (t + 8.7, .03)], "copper", 6)

    # The side walls: arched windows over a terracotta band.
    for i, (a, b) in edges(ring):
        if i not in (1, 3):
            continue
        with wall(m, a, b) as span:
            n = 7
            for j in range(n):
                x = (j + .5 - n / 2) * (span - 12) / n + (3 if i == 1 else -3)
                window(m, x, 0, g + 5, 1.1, 2.6, arch=6)
            m.box(0, .02, g + 4.2, span - 2, .2, .3, "rt-buff")

    # The fly tower over the stage and the auditorium's low roof.
    with wall(m, A, B):
        prism(m, [(-9, 20), (8.6, 20), (8.4, 33), (-9.6, 33)], t - .3, t + 5.5, "brick")
        slab_y(m, [(-9.5, t - .2), (8.8, t - .2), (-.35, t + 2.2)], 3, 19.8, "slate")
