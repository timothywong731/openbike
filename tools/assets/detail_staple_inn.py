"""Staple Inn, High Holborn: the 1586 timber-framed front (HE list 1246103, Grade I), a district_landmarks bespoke builder.

Black-and-white close studding over two jettied upper storeys, an oriel window per bay on each, a row of steep gables with
bargeboards and finials over a tiled roof, tall brick stacks with octagonal shafts, shops and a carriage arch to the court.
Built in the front edge's frame (civic.wall): x along High Holborn, -Y out to the pavement. The ground storey stands back
0.9 m and each storey above jetties 0.45 m, so every overhang is over the building's own footprint and 3.1 m or more up.
The gable count follows the front's width (three on this 10 m site, seven on a 31 m one). Sources: content/landmarks/SOURCES.md.
"""
import math

from city_landmarks import slab_x, slab_y, solid
from civic import wall

TIMBER, RENDER, TILE, BRICK, WALL = "soot", "white", "umber", "brick", "stock"   # soot stays above the shader's glass cut (sRGB 0.34)


def ob(m, x, o0, o1, z0, z1, w, color=TIMBER, sheen=False):
    """A box w wide at x, from o0 to o1 out from the front line (y = -o) and z0 to z1."""
    m.box(x, -(o0 + o1) / 2, z0, w, o1 - o0, z1 - z0, color, sheen=sheen)


def lights(m, x, of, z, w, h, cols, rows, frame=TIMBER):
    """A leaded window on a face at of: glazing set back in a timber frame, with mullions and transoms."""
    ob(m, x, of - .06, of + .015, z, z + h, w, sheen=True)
    ob(m, x, of - .03, of + .11, z + h - .02, z + h + .1, w + .16, frame)
    ob(m, x, of - .025, of + .14, z - .09, z + .005, w + .24, frame)
    for s in (-1, 1):
        ob(m, x + s * w / 2, of - .035, of + .1, z - .02, z + h + .02, .08, frame)
    for j in range(1, cols):
        ob(m, x + w * (j / cols - .5), of - .02, of + .055, z - .01, z + h + .01, .05, frame)
    for j in range(1, rows):
        ob(m, x, of - .015, of + .05, z + h * j / rows - .025, z + h * j / rows + .025, w - .04, frame)


def oriel(m, x, of, zb, zt, w, p):
    """A box oriel p proud of the face at of: apron on brackets, glazed front and cheeks, cornice."""
    ob(m, x, of - .06, of + p - .04, zb, zt, w, sheen=True)
    ob(m, x, of - .05, of + p + .03, zb - .4, zb + .01, w + .12, RENDER)
    ob(m, x, of - .05, of + p + .07, zt - .01, zt + .16, w + .18)
    for s in (-1, 1):
        ob(m, x + s * (w / 2 - .03), of + p - .12, of + p, zb - .008, zt + .008, .1)
        ob(m, x + s * w / 2, of + p / 2 - .025, of + p / 2 + .025, zb - .006, zt + .006, .035)
        m.beam((x + s * (w / 2 - .12), -(of - .02), zb - .6), (x + s * (w / 2 - .12), -(of + p - .06), zb - .3), .05, TIMBER, 4)
    cols = max(4, round(w / .42))
    for j in range(1, cols):
        ob(m, x + w * (j / cols - .5), of + p - .08, of + p - .015, zb - .005, zt + .005, .05)
    zm = zb + (zt - zb) * .62
    ob(m, x, of + p - .075, of + p - .02, zm - .025, zm + .025, w - .1)


def studs(m, of, z0, z1, x0, x1, step=.2):
    """Close studding from x0 to x1 on the face at of."""
    n = max(1, round((x1 - x0) / step))
    for k in range(n + 1):
        ob(m, x0 + (x1 - x0) * k / n, of - .055, of + .05, z0, z1, .12)


def stack(m, x, y, z0, z1):
    m.box(x, y, z0, 1.2, .75, z1 - z0, BRICK)
    m.box(x, y, z1 - .15, 1.36, .9, .25, BRICK)
    for s in (-1, 1):
        m.lathe(x + s * .3, y, [(z1 + .05, .2), (z1 + 1.0, .2), (z1 + 1.05, .27), (z1 + 1.22, .27)], BRICK, 8)


def staple_inn(m, p):
    # The generic massing's flat-topped prism would stand through the gables; this builder makes the whole building.
    m.verts.clear(), m.faces.clear(), m.finishes.clear()
    ring = p["outline"]
    g, t = p["ground"], p["eaves"]
    a, b = ring[0], ring[1]
    with wall(m, a, b) as w:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        c, s = (b[0] - a[0]) / w, (b[1] - a[1]) / w
        back = [(c * (x - mx) + s * (y - my), -s * (x - mx) + c * (y - my)) for x, y in ring[2:]]
        depth = max(y for _, y in back)
        n = max(3, round(w / 4.4))
        gw, hw = w / n, w / n / 2
        bays = [-w / 2 + gw * (i + .5) for i in range(n)]
        posts = [-w / 2 + .12] + [-w / 2 + gw * i for i in range(1, n)] + [w / 2 - .12]
        f1, f2, wp = g + 3.2, g + 6.0, g + 8.85   # first and second floors, wall plate
        sides = [WALL] * len(back)

        # Storeys: ground stood back 0.9 m with the carriage arch's passage, then two jettied floors.
        ax0, ax1 = bays[0] - 1.3, bays[0] + 1.3
        ground = [(-w / 2, .9), (ax0, .9), (ax0, 4.0), (ax1, 4.0), (ax1, .9), (w / 2, .9)] + back
        m.profile([[(x, y, z) for x, y in ground] for z in (g - 1.8, f1 + .1)],
                  [WALL, TIMBER, RENDER, TIMBER, RENDER, TIMBER] + sides + [WALL, RENDER])
        # Each floor overlaps the one below; its party and back walls step in 12 mm so no two walls are coplanar.
        for front, z0, z1, d in ((.45, f1, f2 + .1, .012), (0, f2, wp, .024)):
            pts = [(-w / 2 + d, front), (w / 2 - d, front)] + [(x - math.copysign(d, x), y - d) for x, y in back]
            m.profile([[(x, y, z) for x, y in pts] for z in (z0, z1)], [TIMBER, RENDER] + sides + [WALL, RENDER])

        # Tiled main roof along the street over a rendered attic with brick party-wall ends.
        ze, run = wp - .15, depth / 2 + .3
        k = (t - .22 - ze) / run
        under = lambda y: ze + k * (min(y, depth - y) + .3) - .02
        solid(m, [[(x, y, z) for y, z in ((0, wp), (depth, wp), (depth, under(depth)), (depth / 2, t - .24),
                                         (0, under(0)))] for x in (-w / 2, w / 2)], [WALL] + [RENDER] * 5 + [WALL])
        slab_x(m, [(-.3, ze), (depth / 2, t - .22), (depth + .3, ze), (depth + .3, ze + .22), (depth / 2, t), (-.3, ze + .22)],
               -w / 2 - .05, w / 2 + .05, TILE)

        # Jetty bressummers on brackets, and the gables' sill beam.
        ob(m, 0, -.5, -.32, f1 - .1, f1 + .18, w + .02)
        ob(m, 0, -.05, .13, f2 - .15, f2 + .08, w + .03)
        ob(m, 0, -.02, .27, wp - .2, wp + .06, w + .02)
        for x in posts:
            ob(m, x, -.96, -.81, g - .2, f1 + .13, .22)
            ob(m, x, -.51, -.375, f1 + .1, f2 + .05, .2)
            ob(m, x, -.06, .075, f2 + .05, wp + .03, .2)
            for of, z in ((-.9, f1), (-.45, f2)):
                m.beam((x, -(of - .02), z - .65), (x, -(of + .5), z - .05), .06, TIMBER, 4)

        for i, x in enumerate(bays):
            # Ground storey: the carriage arch in the first bay, shopfronts in the rest.
            if i == 0:
                zs = g + 2.0
                arc = [(ax0, zs), (ax0 + .15, zs + .42), (ax0 + .5, zs + .68), (x, zs + .85),
                       (ax1 - .5, zs + .68), (ax1 - .15, zs + .42), (ax1, zs)]
                slab_y(m, [(ax0, f1 + .05)] + arc + [(ax1, f1 + .05)], .83, .95, TIMBER)
                for u in (ax0, ax1):
                    ob(m, u, -.96, -.8, g - .1, f1 + .08, .24)
            else:
                lights(m, x, -.9, g + .75, gw - .75, 1.85, 4, 2)
                ob(m, x, -.95, -.78, g - .1, g + .68, gw - .3)
                ob(m, x, -.95, -.74, g + 2.72, g + 3.15, gw - .25)
            # Close-studded upper floors either side of an oriel per bay.
            ow = min(1.6, gw - 1.6)
            for of, zb, zt, bot, top in ((-.45, f1 + .6, f2 - .35, f1 + .05, f2 + .04), (0, f2 + .5, wp - .4, f2 + .04, wp + .02)):
                oriel(m, x, of, zb, zt, ow, .42)
                for side in (-1, 1):
                    u0, u1 = x + side * (ow / 2 + .25), x + side * (hw - .22)
                    studs(m, of, bot, top, min(u0, u1), max(u0, u1))
                ob(m, x, of - .05, of + .065, (zb + zt) / 2 - .07, (zb + zt) / 2 + .07, gw - .22)

            # Gable: rendered and studded, a leaded window, bargeboards, a finial and a pendant.
            za = min(wp + 2.3 * hw, t - 1.2)
            sl = (za - wp) / hw
            meet = depth / 2 - (t - za - .22) / k
            slab_y(m, [(x - hw + .01, wp - .08), (x + hw - .01, wp - .08), (x, za - .03)], -.15, meet + .3, RENDER)
            for side, lip in ((-1, .45), (1, .44)):
                e = .04 if (i == 0 and side < 0) or (i == n - 1 and side > 0) else .25
                lo = (x + side * (hw + e), za + .04 - sl * (hw + e))
                hi = (x - side * .05, za + .04 + sl * .05)
                slab_y(m, [lo, hi, (hi[0], hi[1] + .2), (lo[0], lo[1] + .2)], -lip, meet + .6 + lip - .44, TILE)
                blo = (x + side * (hw + e - .05), za + .04 - sl * (hw + e - .05))
                bhi = (x - side * .03, za + .04 + sl * .03)
                slab_y(m, [(blo[0], blo[1] + .02), (blo[0], blo[1] - .32), (bhi[0], bhi[1] - .32), (bhi[0], bhi[1] + .02)],
                       -(lip - .03), -(lip - .15), TIMBER)
            m.beam((x, -.36, za + .05), (x, -.36, za + .95), .06, TIMBER, 4)
            m.beam((x, -.36, za - .2), (x, -.36, za - .85), .05, TIMBER, 4)
            gz, gh = wp + .55, 1.2
            lights(m, x, .15, gz, 1.1, gh, 3, 2)
            ob(m, x, .15 - .06, .15 + .065, wp + .1, wp + .24, gw - .3)
            for kx in range(-6, 7):
                dx = kx * .32
                if abs(dx) > hw - .2:
                    continue
                top = za - .03 - (za - .03 - wp + .08) / (hw - .01) * (abs(dx) + .06) - .02
                spans = [(wp, top)] if abs(dx) > .72 else [(wp, gz - .12), (gz + gh + .14, top)]
                for z0, z1 in spans:
                    if z1 - z0 > .15:
                        ob(m, x + dx, .15 - .055, .15 + .05, z0, z1, .12)

        # Tall brick stacks with paired octagonal shafts.
        stack(m, -.2 * w, depth / 2 + .9, t - 2.5, t + 1.4)
        stack(m, .3 * w, depth / 2 + .9, t - 2.5, t + 1.4)
        stack(m, w / 2 - .7, depth * .3, t - 4.5, t + 1.0)
