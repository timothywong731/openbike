"""St Mary Woolnoth, Lombard Street at Bank (Nicholas Hawksmoor, 1716-27; Historic England 1064620, Grade I), a district_landmarks bespoke builder.

Heavily rusticated Portland stone throughout. The broad west tower (on the outline's first edge, A-B) has a channelled lower stage
with a deep arched doorway, a set-back belfry stage screened by paired Corinthian columns under an entablature, and two small square
turrets joined by a balustrade. The oblong body carries a heavy cornice and a raised clerestory with lunette windows under a lead flat;
the north front (edge E-F, on Lombard Street) has three deep rusticated blind niches, the other fronts arched windows.
The walls stand INSET inside the surveyed outline (OSM way 384032820) on a plinth that keeps every outline corner, so all
projections stay inside the footprint. Built in civic.wall coordinates: X along an edge, negative Y towards the pavement.
"""
import math

from city_landmarks import lathe, prism, scaled, slab_y
from civic import edges, opening, wall
from urban import COLORS, linear

TONES = {"smw-portland": "ebddc4", "smw-shade": "d6c7ab", "smw-slate": "897f80", "smw-lead": "b0aeb7"}
P, S = "smw-portland", "smw-shade"
INSET = 0.6   # the walls' set-back from the surveyed outline; every projection is less than this


def offset(ring, d):
    """The convex CCW outline with every edge moved d inwards."""
    lines = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        w = math.dist(a, b)
        c, s = (b[0] - a[0]) / w, (b[1] - a[1]) / w
        lines.append(((a[0] - s * d, a[1] + c * d), (c, s)))
    out = []
    for (p, u), (q, v) in zip(lines[-1:] + lines[:-1], lines):
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / (u[0] * v[1] - u[1] * v[0])
        out.append((p[0] + t * u[0], p[1] + t * u[1]))
    return out


def window(m, x, y, z, w, h, reveal, color="glass", arch=0):
    """A stone surround with the pane recessed behind it; a glass pane takes the Heritage Window material."""
    opening(m, x, y, z, w, h, color, arch, P, reveal)
    m.finishes[-1] = (color, color == "glass")


def rustication(m, x, w, z0, z1, e, y=0.0):
    """Channelled courses 0.55 m high across a face; the wall shows in the joints."""
    k = 0
    while z0 + k * 0.62 + 0.55 <= z1:
        m.box(x, y - 0.06, z0 + k * 0.62 + e, w, 0.17, 0.55, S)
        k += 1


def cornice(m, w, z, e, y=0.0):
    m.box(0, y - 0.1, z - 0.9 + e, w, 0.3, 0.6, P)       # frieze
    m.box(0, y - 0.2, z - 0.3 + e, w + 0.02, 0.5, 0.32, S)
    m.box(0, y - 0.25, z + e, w + 0.04, 0.6, 0.22, P)      # corona


def niche(m, x, z, w, h, e):
    """A deep blind niche: rusticated piers and voussoirs standing 0.5 m proud of a recessed arched panel."""
    r = w / 2
    slab_y(m, [(x - r, z), (x + r, z)] + [(x + r * math.cos(math.pi * j / 8), z + h - r + r * math.sin(math.pi * j / 8))
                                          for j in range(9)], -0.12, 0.01, S)
    for s in (-1, 1):
        for k in range(int((h - r) / 0.7)):
            m.box(x + s * (r + 0.42 + (0.12 if k % 2 else 0)), -0.25, z + k * 0.7 + e, 0.9 + (0.24 if k % 2 else 0), 0.56, 0.62, P)
    for j in range(7):   # voussoirs fanned round the arch
        a = math.pi * (j + 0.5) / 7
        cx, cz = x + (r + 0.45) * math.cos(a), z + h - r + (r + 0.45) * math.sin(a)
        m.beam((cx - 0.45 * math.cos(a), -0.25, cz - 0.45 * math.sin(a)), (cx + 0.45 * math.cos(a), -0.25, cz + 0.45 * math.sin(a)),
               0.27, P, 4)
    m.box(x, -0.28, z + h + 0.25 + e, 0.8, 0.6, 0.8, S)   # keystone


def body_front(m, i, w, g, t):
    e = i * 0.013
    span = w - 0.3
    rustication(m, 0, span, g + 0.1, t - 1.0, e)
    cornice(m, span, t, e)
    m.box(0, 0.05, t + 0.2 + e, span - 0.1, 0.5, 1.1, P)   # parapet
    if i == 4:   # the north front: three deep rusticated blind niches
        n = 3
        for k in range(n):
            niche(m, (k + 0.5 - n / 2) * span / n, g + 1.2, 2.2, 7.4, e + 0.003)
    else:
        n = max(1, round(span / 6))
        for k in range(n):
            x = (k + 0.5 - n / 2) * span / n
            window(m, x, -0.1, g + 5.0, 2.0, 5.2, 0.32, arch=8)
            m.box(x, -0.3, g + 4.75 + e, 2.6, 0.5, 0.25, P)   # sill
            m.box(x, -0.25, g + 9.85 + e, 0.7, 0.6, 0.9, P)  # keystone


def tower(m, w, g, t):
    """The broad west tower, in the A-B edge's frame; y runs inward from the outline's edge."""
    hw, y0, y1 = w / 2 - 0.5, 0.45, 7.6
    mid = (y0 + y1) / 2
    top1 = t + 1.8
    m.box(0, mid, g - 1.75, 2 * hw, y1 - y0, top1 - g + 1.75, P)
    # Rustication and cornice on the front and both sides.
    for sx, sy, run in ((0, y0, 2 * hw), (-hw, mid, y1 - y0), (hw, mid, y1 - y0)):
        if sx == 0:
            for k in range(int((top1 - 1.0 - g) / 0.62)):
                m.box(0, y0 - 0.06, g + 0.1 + k * 0.62 + 0.007, 2 * hw - 0.25, 0.17, 0.55, S)
            m.box(0, y0 - 0.1, top1 - 0.35, 2 * hw + 0.3, 0.44, 0.4, P)
        else:
            for k in range(int((top1 - 1.0 - g) / 0.62)):
                m.box(sx + math.copysign(0.06, sx), sy, g + 0.1 + k * 0.62 + 0.004, 0.17, run - 0.36, 0.55, S)
            m.box(sx + math.copysign(0.2, sx), sy, top1 - 0.34, 0.5, run - 0.02, 0.4, P)
    # The deep arched west doorway under a heavy keystone; Bank station's way in is beneath the church.
    window(m, 0, y0 + 0.1, g, 3.0, 5.6, 0.3, S, 8)
    m.box(0, y0 + 0.1, g + 5.55, 1.0, 0.5, 1.1, S)
    window(m, 0, y0 + 0.1, g + 7.6, 1.6, 3.2, 0.3, arch=8)

    # Belfry stage, set back, screened by paired Corinthian columns under an entablature.
    sw, b0, b1 = hw - 0.9, y0 + 0.75, y1 - 0.6
    top2 = top1 + 6.4
    m.box(0, (b0 + b1) / 2, top1 - 0.05, 2 * sw, b1 - b0, top2 - top1 + 0.05, P)
    for xs in (-1, 1):
        for dx in (0.0, 0.85):
            x = xs * (sw - 0.45 - dx)
            lathe(m, x, b0 - 0.42, [(top1 - 0.02, 0.4), (top1 + 0.4, 0.4), (top1 + 0.5, 0.3), (top2 - 1.6, 0.26),
                                        (top2 - 1.15, 0.38)], S, 8)
    for x in (0,):
        window(m, x, b0 - 0.02, top1 + 1.0, 1.6, 3.6, 0.25, arch=8)
    m.box(0, b0 - 0.4, top2 - 1.16, 2 * sw + 0.2, 0.95, 1.2, P)    # entablature over the columns
    m.box(0, (b0 + b1) / 2 - 0.15, top2 - 0.01, 2 * sw + 0.4, b1 - b0 + 0.9, 0.35, S)   # cornice

    # Two small square turrets joined by a balustrade.
    tw, ty, D = 2.3, (b0 + b1) / 2, b1 - b0 - 0.2
    top3 = top2 + 3.6
    for xs in (-1, 1):
        x = xs * (sw - tw / 2 - 0.1)
        m.box(x, ty, top2 + 0.3, tw, D, top3 - top2 - 0.3, P)
        window(m, x, ty - D / 2 + 0.02, top2 + 0.9, 0.8, 1.8, 0.18, arch=6)
        m.box(x, ty, top3 - 0.02, tw + 0.4, D + 0.4, 0.4, S)
        m.box(x, ty, top3 + 0.36, tw - 0.3, D - 0.3, 0.55, P)
        m.box(x, ty, top3 + 0.89, tw - 0.9, D - 0.9, 0.2, "smw-lead")
    gap = sw - tw - 0.1
    for yy in (b0 + 0.25, b1 - 0.25):   # the balustrade on the front and back between the turrets
        m.box(0, yy, top2 + 0.32, 2 * gap + 0.04, 0.42, 0.22, P)
        for u in range(int(2 * gap / 0.36)):
            m.box(-gap + 0.18 + u * 0.36, yy, top2 + 0.52, 0.16, 0.2, 0.62, P)
        m.box(0, yy + 0.01, top2 + 1.12, 2 * gap + 0.06, 0.46, 0.2, P)
    m.box(0, ty, top2 + 0.28, 2 * gap + 0.03, D - 0.5, 0.09, "smw-lead")


def build(m, p):
    for key, value in TONES.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    del m.verts[:], m.faces[:], m.finishes[:]   # replace the generic massing
    ring = p["outline"]
    g, t = p["ground"], p["eaves"]
    core = offset(ring, INSET)
    prism(m, ring, g - 1.8, g + 0.12, S)                 # plinth to the surveyed corners
    prism(m, core, g + 0.05, t + 1.3, P)
    for i, (a, b) in edges(core):
        if i in (0, 1, 5):   # the west front is the tower; the short splays stay plain
            continue
        with wall(m, a, b) as w:
            body_front(m, i, w, g, t)
    # Raised clerestory with lunettes, under a lead flat.
    clere = scaled(core, 0.6)
    prism(m, clere, t + 1.25, t + 4.2, P)
    for i, (a, b) in edges(clere):
        with wall(m, a, b) as w:
            if i in (2, 3, 4) and w > 4:
                window(m, 0, 0, t + 1.5, 2.6, 1.6, 0.2, arch=8)
            m.box(0, -0.12, t + 4.0 + i * 0.013, w - 0.1, 0.4, 0.3, S)
    prism(m, scaled(clere, 0.97), t + 4.15, t + 4.6, "smw-lead")
    a, b = ring[0], ring[1]
    with wall(m, a, b) as w:
        tower(m, w, g, t)
