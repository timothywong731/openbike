"""Kew Bridge Court, the white nine-storey block of flats over Kew Bridge Road at Kew Bridge (OSM way 23729672; not listed).

A long white-rendered slab, 52 m by 12.5 m, with segmental rounded ends: the north end, on Kew Bridge Road, bows out 3.3 m and the
south end, by the railway, 1.5 m. Built here: the body on OSM's outline with each end facet halved on the fitted arc (radius 7.6 m
north, 12.1 m south) so the ends read round; a grey plinth; nine storeys of green-framed windows punched in the long sides on a
regular bay and wide three- to four-light windows on every facet of the ends; a thin projecting roof edge and a low plant room
on the flat roof. Storeys and window rhythm from two look-only photographs (geograph.org.uk 5725482 and 5863340, David Howard,
CC BY-SA 2.0); heights from the survey (eaves 36.7, top 37.4 m OD). The boundary wall and gate on the road are not modelled.

Survey frame: x across, y along the bearing (+y is Kew Bridge Road), z metres OD.
"""
import math

from city_landmarks import obox, prism
from urban import KitMesh

FINISH = {"kbc-render": "ebe9e2", "kbc-coping": "d3d1cb", "kbc-plinth": "a29e97", "kbc-frame": "2e6a4c"}
GLASS = {"kew-bridge-court"}
INSCRIPTIONS = {}

RENDER, COPING, PLINTH, FRAME = "kbc-render", "kbc-coping", "kbc-plinth", "kbc-frame"
ROOF = 36.75       # the body's top, inside the roof edge
STOREY = 3.2       # nine storeys from the ground (7.6) to the eaves (36.7)
ARCS = {1: (4.38, -15.74, 12.08), 2: (4.38, -15.74, 12.08), 3: (4.38, -15.74, 12.08),          # fitted to the outline's end
        5: (-5.80, 20.48, 7.61), 6: (-5.80, 20.48, 7.61), 7: (-5.80, 20.48, 7.61), 8: (-5.80, 20.48, 7.61)}


def grow(poly, d):
    """A counter-clockwise polygon offset outward by d (mitred corners)."""
    out = []
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        n1, n2 = (by - ay, -(bx - ax)), (cy - by, -(cx - bx))
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((bx + (n1[0] + n2[0]) * k, by + (n1[1] + n2[1]) * k))
    return out


def rounded(o):
    """The outline with every end edge split at its midpoint pushed out onto the end's fitted arc (all OSM vertices kept)."""
    out = []
    for i, a in enumerate(o):
        out.append(a)
        if i in ARCS:
            b = o[(i + 1) % len(o)]
            cx, cy, r = ARCS[i]
            mx, my = (a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy
            out.append((cx + mx * r / math.hypot(mx, my), cy + my * r / math.hypot(mx, my)))
    return out


def window(m, a, b, t, half, z0, z1, lights=1):
    """A green-framed window centred t along the wall a->b (counter-clockwise, outward to the right): frame, glass, mullions."""
    length = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    nx, ny, ang = dy, -dx, math.atan2(dy, dx)
    at = lambda u, proud: (a[0] + dx * (t + u) + nx * proud, a[1] + dy * (t + u) + ny * proud)
    obox(m, *at(0, -.05), half + .09, .1, z0 - .09, z1 + .09, ang, FRAME)        # the frame, 5 cm proud of the render
    u0, u1 = at(-half, -.12), at(half, -.12)                                      # the glass, 8 cm proud
    prism(m, [u0, u1, (u1[0] + nx * .2, u1[1] + ny * .2), (u0[0] + nx * .2, u0[1] + ny * .2)], z0, z1, "window-dark", True)
    for j in range(1, lights):                                                    # mullions, 10 cm proud
        obox(m, *at(-half + 2 * half * j / lights, .0), .04, .1, z0 + .02, z1 - .02, ang, FRAME)
    if lights > 1:                                                                # a transom, 9 cm proud
        obox(m, *at(0, -.01), half - .02, .1, z1 - .55, z1 - .48, ang, FRAME)


def kew_bridge_court(p):
    m = KitMesh()
    base = p["ground_min"] - .4
    ground = p["ground"]
    o = rounded([tuple(v) for v in p["outline"]])
    prism(m, o, base, ROOF, RENDER)
    prism(m, grow(o, .06), base - .05, ground + .45, PLINTH)
    # The thin projecting roof edge, then the plant room set back on the flat roof
    prism(m, grow(o, .3), ROOF - .2, ROOF + .2, COPING)
    obox(m, 0, 0, 3.5, 1.8, ROOF + .1, 37.42, math.radians(105.9), COPING)   # turned to the long sides
    for i, a in enumerate(o):
        b = o[(i + 1) % len(o)]
        length = math.dist(a, b)
        for s in range(9):
            z0 = ground + 1.0 + s * STOREY
            if length > 20:                       # the long sides: tall windows, wide and narrow by turns, 2.6 m apart
                bays = int((length - 2.0) // 2.6)
                for k in range(bays):
                    window(m, a, b, 1.0 + (length - 2.0) * (k + .5) / bays, (.6, .32)[k % 2], z0, z0 + 1.7)
            else:                                 # the round ends: a wide window on every facet, white piers between
                half = max(.3, length / 2 - .45)
                window(m, a, b, length / 2, half, z0 - .1, z0 + 1.75, max(1, round(2 * half / .8)))
    return m


MODELS = {"kew-bridge-court": kew_bridge_court}
