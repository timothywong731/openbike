"""Acton Town Hall, High Street / Winchester Street (Raymond Crawford, 1910-39; Historic England 1390770, Grade II), a district_landmarks
bespoke builder.

A neo-Georgian civic block in red brick with Portland stone dressings: a stone base course and first-floor string course, sash
windows in a regular rhythm (keystoned on the ground floor, corniced heads on the first), a stone cornice under a brick parapet with
stone coping, and slate slopes behind it. A tetrastyle Portland portico with a pediment and the lettered frieze marks the High Street front, a
stone doorcase the Winchester Street front, and a clock turret with an octagonal lantern and lead cupola stands on the roof over the portico.
The walls stand INSET metres inside the surveyed outline (OSM way 502767565, districts.json), so every dressing, the portico and its
steps stay inside the footprint; a stone apron keeps a vertex at every outline corner. Heights from the plot (EA LiDAR).
Built in civic.wall coordinates: X along an edge, negative Y towards the pavement, heights in metres OD.
"""
import math

from city_landmarks import lathe, prism, slab_y, solid
from _lettering import inscription
from civic import bars, edges, opening, wall
from urban import COLORS, linear

# Art bible section 2 albedos: red brick (kept lighter than the glass cut), Portland stone, slate, lead.
TONES = {"ath-brick": "8e4a3b", "ath-portland": "ebddc4", "ath-slate": "897f80", "ath-lead": "b0aeb7"}
BRICK, STONE, SLATE, LEAD = TONES
INSET = 1.2          # the walls' set-back inside the outline, room for the portico and the dressings
FRONTS = (0, 1, 2, 3)  # High Street, the corner and Winchester Street get the full dressings; the courtyard faces plain sashes
PORTICO = 0          # the High Street front, where the lettered frieze was
C = 3.4              # the portico's intercolumniation, and the window pitch on its front


def inset(ring, d):
    """The outline moved d inwards (it runs anticlockwise, so inwards is left of each edge), mitred at every corner."""
    lines = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        lines.append(((a[0] + nx * d, a[1] + ny * d), ((b[0] - a[0]) / L, (b[1] - a[1]) / L)))
    out = []
    for (p, u), (q, v) in zip(lines[-1:] + lines[:-1], lines):
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / (u[0] * v[1] - u[1] * v[0])
        out.append((p[0] + t * u[0], p[1] + t * u[1]))
    return out


def ob(m, x, y0, y1, z0, z1, w, color=STONE):
    """A box w wide at x, from y0 to y1 (negative is out) and z0 to z1."""
    m.box(x, (y0 + y1) / 2, z0, w, y1 - y0, z1 - z0, color)


def window(m, x, z, w, h, reveal, trim, color="glass", arch=0):
    """A surround with the pane recessed behind it; the pane takes the glazing material."""
    opening(m, x, 0, z, w, h, color, arch, trim, reveal)
    m.finishes[-1] = (color, color == "glass")


def elevation(m, i, w, g, zc, zp, portico):
    e = i * 0.013   # each edge's horizontal faces a little apart, so the corners never share a plane
    span = w - 0.3
    ob(m, 0, -0.1, 0.1, g - 0.2 + e, g + 0.9 + e, span)                        # base course
    ob(m, 0, -0.12, 0.1, g + 4.5 + e, g + 4.8 + e, span)                       # string course at the first-floor sills
    ob(m, 0, -0.16, 0.1, zc - 0.6 + e, zc + 0.01 + e, span - 0.04)             # frieze
    ob(m, 0, -0.3, 0.1, zc + e, zc + 0.45 + e, span + 0.04)                    # cornice
    ob(m, 0, -0.1, 0.25, zp - 0.12 + e, zp + 0.1 + e, span)                    # parapet coping
    front = i in FRONTS
    pitch = C if portico else 3.8
    n = max(1, int((w - 2.4) / pitch))
    n -= 1 - n % 2   # an odd count, so a bay sits on the centre line for the doors
    pitch = C if portico else (w - 2.4) / n
    xs = [(k - (n - 1) / 2) * pitch for k in range(n)]
    for x in xs:
        under = portico and abs(x) < 2 * C - 1
        if not front:
            for z, h in ((g + 1.0, 2.4), (g + 5.1, 2.6), (g + 9.0, 1.9)):
                window(m, x, z, 1.4, h, 0.08, BRICK)
            continue
        if (portico or i == 2) and abs(x) < 0.1:
            window(m, x, g + 0.95, 2.2, 3.0, 0.3, STONE, "umber", 6)                 # the entrance
            if not portico:   # the Winchester Street doorcase: pilasters, entablature and a segmental pediment
                for s in (-1, 1):
                    ob(m, s * 1.55, -0.34, 0.08, g + 0.3, g + 4.0, 0.45)
                ob(m, 0, -0.42, 0.08, g + 3.95, g + 4.35, 3.7)
                slab_y(m, [(1.85 * math.cos(math.pi * j / 6), g + 4.33 + 0.6 * math.sin(math.pi * j / 6)) for j in range(7)],
                       -0.4, 0.07, STONE)
        else:
            z = g + 1.0
            window(m, x, z, 1.5, 2.5, 0.12, BRICK)
            bars(m, x, 0, z, 1.5, 2.5, "white")
            ob(m, x, -0.2, 0.06, z - 0.16, z + 0.03, 1.8)                          # sill
            ob(m, x, -0.17, 0.05, z + 2.45, z + 2.95, 0.45)                        # keystone
        z = g + 5.1
        window(m, x, z, 1.6, 2.8, 0.18, STONE)
        bars(m, x, 0, z, 1.6, 2.8, "white")
        ob(m, x, -0.22, 0.06, z - 0.16, z + 0.03, 2.0)
        ob(m, x, -0.26, 0.06, z + 2.77, z + 3.1, 2.1)                              # corniced head
        if not under:
            z = g + 9.0
            window(m, x, z, 1.4, 1.9, 0.1, BRICK)
            ob(m, x, -0.18, 0.06, z - 0.15, z + 0.03, 1.7)


def portico(m, g):
    """Four Tuscan columns on a stepped podium under an entablature and pediment, all inside the set-back."""
    half = 1.5 * C + 0.7
    ob(m, 0, -1.18, 0.03, g - 0.5, g + 0.25, 2 * half + 1.2)                     # bottom step
    ob(m, 0, -1.12, 0.05, g - 0.45, g + 0.5, 2 * half + 0.6)                      # podium
    top = g + 8.6
    for k in range(4):
        x = (k - 1.5) * C
        ob(m, x, -1.08, -0.28, g + 0.48, g + 0.75, 0.8)                          # plinth
        lathe(m, x, -0.68, [(g + 0.73, 0.4), (g + 0.95, 0.4), (g + 1.05, 0.34), (top - 0.6, 0.29), (top - 0.45, 0.36),
                            (top + 0.02, 0.36)], STONE, 10)
    ob(m, 0, -1.08, 0.04, top, top + 1.1, 2 * half)                              # entablature
    ob(m, 0, -1.12, -1.0, top + 0.12, top + 0.96, 2 * half - 2.4, "navy")
    inscription(m, "ACTON TOWN HALL", 2 * half - 3.0, -1.14, top + 0.54, "gold", cap=.55)
    ob(m, 0, -1.19, 0.06, top + 1.08, top + 1.32, 2 * half + 0.3)                # its cornice
    slab_y(m, [(-half - 0.1, top + 1.3), (half + 0.1, top + 1.3), (0, top + 3.1)], -1.17, 0.07, STONE)   # pediment


def turret(m, z):
    """The clock turret on the roof: a brick stage with a dial each side, an octagonal stone lantern and a lead cupola."""
    ob(m, 0, -1.6, 1.6, z - 0.3, z + 2.4, 3.2, BRICK)
    ob(m, 0, -1.72, 1.72, z + 2.35, z + 2.65, 3.44)
    for a in range(4):
        ang = a * math.pi / 2
        c, s = math.cos(ang), math.sin(ang)
        m.beam((1.55 * c, 1.55 * s, z + 1.25), (1.7 * c, 1.7 * s, z + 1.25), 0.55, "white", 12)   # dial
        m.beam((1.69 * c, 1.69 * s, z + 1.25), (1.74 * c, 1.74 * s, z + 1.25), 0.06, "soot", 4)   # boss
    lathe(m, 0, 0, [(z + 2.6, 1.25), (z + 4.3, 1.25), (z + 4.35, 1.4), (z + 4.6, 1.4)], STONE, 8)
    for a in range(8):   # a dark arched light in each face of the lantern
        ang = math.pi / 8 + a * math.pi / 4
        c, s = math.cos(ang), math.sin(ang)
        m.beam((1.12 * c, 1.12 * s, z + 3.4), (1.22 * c, 1.22 * s, z + 3.4), 0.32, "glass", 4)
        m.finishes[-1] = ("glass", True)
    lathe(m, 0, 0, [(z + 4.55, 1.25), (z + 5.2, 1.1), (z + 5.7, 0.75), (z + 6.0, 0.3), (z + 6.1, 0.04)], LEAD, 8)
    m.beam((0, 0, z + 6.0), (0, 0, z + 7.0), 0.05, LEAD, 4)


def build(m, p):
    for key, value in TONES.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    del m.verts[:], m.faces[:], m.finishes[:]   # replace the generic massing with the set-back block
    g, t = p["ground"], p["eaves"]
    zp = t - 3.0         # parapet top; the slate slopes rise to t + 0.2
    zc = zp - 1.0        # cornice
    out = p["outline"]
    core = inset(out, INSET)
    prism(m, out, g - 1.85, g + 0.1, STONE)                                   # the stone apron to the surveyed corners
    prism(m, core, g - 1.8, zp, BRICK)
    solid(m, [[(x, y, zp - 0.3) for x, y in inset(out, INSET + 0.35)],
              [(x, y, t + 0.2) for x, y in inset(out, INSET + 4.5)]], SLATE)
    for i, (a, b) in edges(core):
        with wall(m, a, b) as w:
            elevation(m, i, w, g, zc, zp, i == PORTICO)
            if i == PORTICO:
                portico(m, g)
    a, b = core[PORTICO], core[PORTICO + 1]
    with wall(m, a, b):
        start = len(m.verts)
        turret(m, t + 0.2)
        m.verts[start:] = [(x, y + 7.0, z) for x, y, z in m.verts[start:]]
