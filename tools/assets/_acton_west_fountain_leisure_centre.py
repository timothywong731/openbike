"""The leisure centre on Chiswick High Road, Brentford, by Kew Bridge (Hounslow Council, opened 1987; not listed). OSM way 23729643,
4284 m2; heights from the EA 1 m LiDAR (acton_west_survey.json).

What the DSM reads over the footprint, and what is built on it:
  - the pool hall (the eastern two thirds, 50 by 52 m): a long metal roof rising from 14-15 m OD at the road front to 20 m, a flat
    6 m strip at 20 m and a shorter back slope to 16 m; along the flat strip a 3 m ridge of glazing rises to 23.6 m, the DSM top:
    built as a glazed barrel vault on a kerb, ribbed. Its walls are cream render on a brown brick plinth; on the road front three
    big round-arched windows rise through the eaves as barrel dormers;
  - the sports hall (the west end, 31 by 36 m): a plain flat-topped brown brick box at 20 m with a light coping, the generic words
    LEISURE CENTRE in blue letters under the coping on its west end and on its road-facing upper wall, as the photograph shows;
  - in front of the sports hall a cream-rendered lean-to block (16-17 m, DSM 16-17) with a ribbon of windows, the glazed entrance on
    its chamfered corner and a short flight of steps up to it (the DTM terrace there is 10.9 m, the pavement 10.0);
  - behind, the brick service wing (18-19 m) over the sunken yard on the rear: the DTM falls to 7.3 m (ground_min) at its
    south-east corner, so the brick plinth under the whole outline runs down to 7.0 m.
Look-only photograph: Commons "Brentford Fountain Leisure Centre - geograph.org.uk - 7436297.jpg" (N Chadwick, 2023, CC BY-SA 2.0),
taken from the far side of Chiswick High Road at the west end. The operator's name on the building is not lettered (the test
rejects the OSM name); only the generic trade words.

Survey frame: x across (+x is the west end), y along the bearing (+y is Chiswick High Road, centreline at y 37-39), z metres OD.
The pool hall is built on its own axes (u along the road front, v towards the road; the front is 1.9 degrees off the frame) and
turned into the survey frame.
"""
import math

from city_landmarks import box, clip, obox, prism, solid
from urban import KitMesh
from _lettering import inscription

INSCRIPTIONS = {"fountain-leisure-centre": [("LEISURE CENTRE", "generic trade word (owner direction 2026-12-14)")]}
FINISH = {
    "flc-brick": "6a3c32",     # the dark brown-red brick of the sports hall, the plinth and the service wing (photograph)
    "flc-render": "e6dfcb",    # cream render
    "flc-coping": "cdc6b6",    # pre-cast copings and sills
    "flc-roof": "7f8189",      # the pool hall's grey metal roof
    "flc-blue": "2f6db5",      # the sign letters
    "flc-felt": "5d5f64",      # the flat roofs' membrane
}
BRICK, RENDER, COPING, ROOF, BLUE, FELT = "flc-brick", "flc-render", "flc-coping", "flc-roof", "flc-blue", "flc-felt"

BASE = 7.0         # under the sunken yard's low corner (ground_min 7.29)
PLINTH = 11.2      # the brick plinth's top (pavement 10.0-10.3 at the front, terrace 10.9 at the entrance)
XW = 12.0          # the pool hall's west end, where the sports hall and the lean-to begin
HALL = 20.0        # the sports hall's flat roof (DSM 20.0-20.3)
C = (-37.348, 30.592)                               # the road front's east corner (OSM)
T = (0.999464, -0.032749)                           # along the road front, east to west
N = (-T[1], T[0])                                   # out of the road front, to the road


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


def turn(m, start, origin, normal):
    """Verts from start, built with u along the face and v out of it, turned so v is normal and moved to origin."""
    tx, ty = normal[1], -normal[0]
    m.verts[start:] = [(origin[0] + u * tx + v * normal[0], origin[1] + u * ty + v * normal[1], z) for u, v, z in m.verts[start:]]


def sign(m, words, width, origin, normal, z, cap):
    """Blue raised letters on a wall through origin facing normal (in plan), centred on origin."""
    start = len(m.verts)
    inscription(m, words, width, 0, z, BLUE, font="sans", cap=cap)
    m.verts[start:] = [(-x, -y, z) for x, y, z in m.verts[start:]]   # the letters face -y: turned to face +v
    turn(m, start, origin, normal)


def arch(c, w, z0, spring, n=10):
    """A round-headed outline in u-z: from (c - w, z0) up, over the semicircle, down to (c + w, z0)."""
    return ([(c + w, z0), (c + w, spring)] + [(c + w * math.cos(math.pi * i / n), spring + w * math.sin(math.pi * i / n))
                                              for i in range(1, n)] + [(c - w, spring), (c - w, z0)])


def pool_hall(m):
    """Roof, gables, rooflight and the road front's arched windows, on the hall's axes (u from the east corner, v out to the road)."""
    start = len(m.verts)
    u1 = 49.65                                   # x 12.3
    back = -51.9                                 # the back eaves (OSM back wall at v -51.7 to -50.8)
    ridge0, ridge1 = -31.3, -37.5                # the flat strip at 20.3 m (DSM y -2 to -8)

    def east(v):                                 # the east wall's u at v (the outline's east side, 89.8 degrees off the front)
        return .00364 * v

    def run(section, color, overhang=0.0, end=u1):
        """A section in v-z run along u from the east wall (less overhang) to end."""
        solid(m, [[(east(v) - overhang, v, z) for v, z in section], [(end, v, z) for v, z in section]], color)

    # The gables' body under the roof skin, cream like the walls
    run([(-.05, 14.0), (-.05, 14.32), (ridge0, 20.12), (ridge1, 20.12), (back + .3, 16.0), (back + .3, 14.0)], RENDER, end=u1 - .05)
    # The roof skin, 0.35 m thick, overhanging 0.3 m at the eaves and the east gable
    top = [(.35, 14.3), (ridge0, 20.32), (ridge1, 20.32), (back, 16.08)]
    run(top + [(v, z - .35) for v, z in top[::-1]], ROOF, overhang=.3)
    # The glazed barrel vault along the flat strip: kerb, glass, ribs
    vc, r, spring = (ridge0 + ridge1) / 2, 3.15, 20.5
    ua, ub = 3.2, u1 - .2
    solid(m, [[(ua, v, z) for v, z in ((vc + r + .25, 20.2), (vc + r + .25, 20.6), (vc - r - .25, 20.6), (vc - r - .25, 20.2))],
              [(ub, v, z) for v, z in ((vc + r + .25, 20.2), (vc + r + .25, 20.6), (vc - r - .25, 20.6), (vc - r - .25, 20.2))]],
          COPING)
    vault = [(vc + r * math.cos(math.pi * i / 10), spring + r * math.sin(math.pi * i / 10)) for i in range(11)]
    solid(m, [[(ua + .1, v, z) for v, z in vault], [(ub - .1, v, z) for v, z in vault]], "window-light", True)
    k = 12
    for j in range(k + 1):
        u = ua + .1 + (ub - ua - .2) * j / k
        rib = [(vc + q * math.cos(math.pi * i / 10), spring - .05 + q * math.sin(math.pi * i / 10))
               for q, steps in ((r - .06, range(11)), (r + .1, range(10, -1, -1))) for i in steps]
        solid(m, [[(u - .09, v, z) for v, z in rib], [(u + .09, v, z) for v, z in rib]], "lead")
    # Three big round-arched windows on the road front, rising through the eaves as barrel dormers (their faces 0.6 m proud, ahead
    # of the eaves fascia)
    for c in (12.5, 24.8, 37.1):
        w, sp = 3.0, 13.6
        out = arch(c, w, 11.15, sp)
        solid(m, [[(u, -3.6, z) for u, z in out], [(u, .6, z) for u, z in out]], RENDER)
        hood = ([(c + (w + .25) * math.cos(math.pi * i / 10), sp + (w + .25) * math.sin(math.pi * i / 10)) for i in range(11)]
                + [(c + (w - .02) * math.cos(math.pi * i / 10), sp + (w - .02) * math.sin(math.pi * i / 10)) for i in range(10, -1, -1)])
        solid(m, [[(u, -3.8, z) for u, z in hood], [(u, .68, z) for u, z in hood]], ROOF)
        g = w - .5
        solid(m, [[(u, .5, z) for u, z in arch(c, g, 11.6, sp)], [(u, .67, z) for u, z in arch(c, g, 11.6, sp)]], "window-dark", True)
        for du in (-g / 3, g / 3):
            box(m, c + du - .07, c + du + .07, .61, .74, 11.62, sp + math.sqrt(g * g - du * du) - .02, "white")
        box(m, c - g + .02, c + g - .02, .6, .73, sp - .07, sp + .07, "white")
        box(m, c - g + .02, c + g - .02, .6, .73, 12.9, 13.0, "white")
        box(m, c - w - .1, c + w + .1, .45, .82, 11.05, 11.35, COPING)            # the sill on the plinth
        box(m, c - w - .04, c + w + .04, -.2, .64, 9.9, 11.25, BRICK)                # the plinth brought forward under it
    # The east end's windows under the gable
    for v in (-8.0, -16.0, -24.0, -32.0, -40.0):
        box(m, east(v) - .1, east(v) + .2, v - 1.6, v + 1.6, 12.2, 13.6, "window-dark", True)
    turn(m, start, C, N)


def fountain_leisure_centre(p):
    m = KitMesh()
    o = [tuple(v) for v in p["outline"]]
    # The brick plinth under the whole outline, down to the sunken yard
    prism(m, grow(o, .12), BASE, PLINTH, BRICK)
    # The pool hall's cream walls (its roof on its own axes)
    hall = clip(clip(o, lambda q: XW + .3 - q[0]), lambda q: q[1] + 21.3)
    prism(m, hall, 11.0, 14.3, RENDER)
    pool_hall(m)
    # The sports hall: brown brick box, coping, and the strip behind the pool hall's back slope
    sports = clip(clip(o, lambda q: q[0] - XW + .3), lambda q: 10.6 - q[1])
    prism(m, sports, 10.95, HALL, BRICK)
    prism(m, grow(sports, .15), HALL - .25, HALL + .12, COPING)
    prism(m, grow(sports, -.3), HALL + .05, HALL + .17, FELT)                  # the flat roof inside the coping
    box(m, -7.0, XW + .1, -21.5, -8.8, 10.8, HALL + .45, BRICK)
    box(m, -7.12, XW + .22, -21.62, -8.68, HALL + .3, HALL + .55, COPING)
    box(m, -6.7, XW - .2, -21.2, -9.1, HALL + .5, HALL + .6, FELT)
    # The service wing over the sunken yard (inset 5 cm so its walls never share a plane with the halls')
    wing = grow(clip(clip(o, lambda q: XW - q[0]), lambda q: -21.1 - q[1]), -.05)
    prism(m, wing, BASE + .1, 18.6, BRICK)
    prism(m, grow(wing, .12), 18.4, 18.75, COPING)
    prism(m, grow(wing, -.3), 18.7, 18.8, FELT)
    (ra, rb), (rx, ry) = (-20.374, -31.179), (30.424, -2.201)                  # the rear wall, east to west
    rl = math.hypot(rx, ry)
    for t in (.1, .27, .44):                                                     # loading doors to the yard (DTM 7.3-7.6 there)
        obox(m, ra + rx * t + ry / rl * .15, rb + ry * t - rx / rl * .15, 1.6, .08, 7.25, 10.6, math.atan2(ry, rx), "ink")
    # The cream lean-to in front of the sports hall, rising from 15.7 m at the road to 17.3 m against the brick
    lean = grow(clip(clip(o, lambda q: q[0] - XW + .3), lambda q: q[1] - 10.3), -.05)
    slope = lambda y: 17.3 - .09 * (y - 10.3)
    solid(m, [[(x, y, 10.9) for x, y in lean], [(x, y, slope(y)) for x, y in lean]], RENDER)
    solid(m, [[(x, y, slope(y) - .25) for x, y in grow(lean, .15)], [(x, y, slope(y) + .1) for x, y in grow(lean, .15)]], COPING)
    solid(m, [[(x, y, slope(y) + .05) for x, y in grow(lean, -.3)], [(x, y, slope(y) + .15) for x, y in grow(lean, -.3)]], FELT)
    # its ribbon windows on the faces to the road and the west, not on the entrance chamfer
    for (ax, ay), (bx, by) in zip(lean, lean[1:] + lean[:1]):
        length = math.hypot(bx - ax, by - ay)
        nx, ny = (by - ay) / length, -(bx - ax) / length
        if length < 2.5 or (nx < .3 and ny < .3) or abs(nx - .663) + abs(ny - .748) < .05:
            continue
        k = max(1, int((length - 1.2) // 2.6))
        for j in range(k):
            t = .6 + (length - 1.2) * (j + .5) / k
            cx, cy = ax + (bx - ax) * t / length + nx * .04, ay + (by - ay) * t / length + ny * .04
            obox(m, cx, cy, min(1.0, (length - 1.2) / k / 2 - .15), .08, 12.3, 14.4, math.atan2(by - ay, bx - ax), "window-dark")
    # The glazed entrance on the chamfered corner and its steps up from the pavement (the lane is 8 m further out)
    a, b = (26.466, 20.643), (17.265, 28.802)
    mid, ang = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.atan2(b[1] - a[1], b[0] - a[0])
    out = (.663, .748)
    obox(m, mid[0] + out[0] * .02, mid[1] + out[1] * .02, 4.2, .1, 11.0, 14.65, ang, "window-dark")
    for i, reach in enumerate((.6, 1.0, 1.4, 1.8)):
        inner = -.3 - .05 * i
        obox(m, mid[0] + out[0] * (reach + inner) / 2, mid[1] + out[1] * (reach + inner) / 2, 4.4 + .1 * i, (reach - inner) / 2,
             9.7 - .05 * i, 11.05 - .28 * i, ang, COPING)
    obox(m, mid[0] + out[0] * .4, mid[1] + out[1] * .4, 4.6, .45, 14.6, 14.85, ang, COPING)   # the canopy slab over the doors
    # The sign: LEISURE CENTRE under the coping on the west end and on the road-facing wall over the lean-to
    (wx0, wy0), (wx1, wy1) = (39.979, -21.778), (42.754, 9.24)
    wl = math.hypot(wx1 - wx0, wy1 - wy0)
    sign(m, "LEISURE CENTRE", 22.0, ((wx0 + wx1) / 2, (wy0 + wy1) / 2), ((wy1 - wy0) / wl, -(wx1 - wx0) / wl), 18.6, 1.25)
    sign(m, "LEISURE CENTRE", 18.0, (26.5, 10.6), (0.0, 1.0), 18.75, 1.1)
    # Doors at the foot of the west end
    for t in (.2, .55):
        x, y = wx0 + (wx1 - wx0) * t, wy0 + (wy1 - wy0) * t
        obox(m, x + .06, y, 1.4, .1, 10.0, 12.9, math.atan2(wy1 - wy0, wx1 - wx0), "ink")
    return m


MODELS = {"fountain-leisure-centre": fountain_leisure_centre}
