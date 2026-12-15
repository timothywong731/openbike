"""Mansion House, City of London (George Dance the Elder, 1739-52; Historic England 1064604, Grade I).

A Portland stone Palladian block: a rusticated basement, giant Corinthian pilasters over the piano nobile and second floor, windows
with alternating triangular and segmental pediments over aprons, a full entablature and cornice, an attic storey with a balustrade,
and slate slopes round a lead flat. On the entrance front (the outline's first edge, facing Bank junction) a hexastyle Corinthian
portico with a sculpted pediment stands on a rusticated podium reached by flights of steps at either side. The front wall steps back
DEPTH metres inside the surveyed outline, so the portico, podium and steps all stay inside the footprint, clear of the road.
Heights from the EA LiDAR DSM (main roofs 35-37 m OD, ground 12.4 m OD), the outline from OSM way 33695114 (districts.json).
Built in civic.wall coordinates: X along an edge, negative Y towards the pavement, heights in metres OD.
"""
import math

from city_landmarks import lathe, prism, scaled, slab_y
from civic import bars, cornice, edges, opening, wall
from urban import COLORS, linear

# Art bible section 2 albedos: Portland stone, slate, lead; a shaded Portland for rustication and carving.
TONES = {"mh-portland": "ebddc4", "mh-shade": "d6c7ab", "mh-slate": "897f80", "mh-lead": "b0aeb7"}
DEPTH = 4.6   # the portico zone between the outline's front edge and the house's front wall


def window(m, x, y, z, w, h, reveal, color="glass", arch=0):
    """A stone surround with the pane recessed behind it; the pane takes the glazing material."""
    opening(m, x, y, z, w, h, color, arch, "mh-portland", reveal)
    m.finishes[-1] = (color, color == "glass")


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def meet(p, d, q, e):
    t = cross((q[0] - p[0], q[1] - p[1]), e) / cross(d, e)
    return (p[0] + t * d[0], p[1] + t * d[1])


def core_ring(ring):
    """The outline with its front edge moved DEPTH inwards along the two side edges."""
    p0, p1, p2, p3 = ring
    d = (p1[0] - p0[0], p1[1] - p0[1])
    w = math.hypot(*d)
    inner = (p0[0] - d[1] / w * DEPTH, p0[1] + d[0] / w * DEPTH)
    a = meet(inner, d, p3, (p0[0] - p3[0], p0[1] - p3[1]))
    b = meet(inner, d, p1, (p2[0] - p1[0], p2[1] - p1[1]))
    return [a, b, p2, p3]


def elevation(m, i, w, g, zf, t):
    e = i * 0.013   # each edge's horizontal faces a little apart, so the corners never share a plane
    front = i == 0
    n = max(1, round((w - 1.6) / 4.3))
    p = (w - 1.6) / n
    span = w - 0.3
    if not front:
        for k in range(9):   # channelled rustication; the core wall shows in the joints
            m.box(0, -0.05, g - 1.8 + k * 0.6 + e, span, 0.14, 0.53, "mh-shade")
    m.box(0, -0.11, zf - 0.12 + e, span + 0.06, 0.4, 0.45, "mh-portland")              # string course at the piano nobile
    m.box(0, -0.05, t - 2.62 + e, span, 0.18, 1.82, "mh-portland")                # frieze
    cornice(m, span, t + e)
    m.box(0, -0.08, t + 2.9 + e, span + 0.06, 0.42, 0.28, "mh-portland")              # attic cornice
    m.box(0, 0.02, t + 3.15 + e, span, 0.44, 0.25, "mh-portland")               # balustrade plinth
    m.box(0, 0.0, t + 4.05 + e, span, 0.48, 0.25, "mh-portland")                # balustrade rail
    for k in range(n + 1):   # giant Corinthian pilasters and the attic pedestals over them
        x = (k - n / 2) * p
        m.box(x, -0.2, zf + 0.3 + e, 1.15, 0.64, 0.53, "mh-portland")
        m.box(x, -0.15, zf + 0.78 + e, 0.95, 0.6, t - 3.45 - zf - 0.78, "mh-portland")
        m.box(x, -0.24, t - 3.5 + e, 1.25, 0.76, 0.9, "mh-shade")
        m.box(x, 0.0, t + 3.17 + e, 0.62, 0.56, 1.22, "mh-shade")
    for k in range(n):
        x = (k + 0.5 - n / 2) * p
        if not front:
            window(m, x, -0.12, g + 0.5, 1.6, 2.2, 0.3)
            m.box(x, -0.3, g + 2.45 + e, 0.5, 0.36, 0.55, "mh-shade")            # keystone
        if front and k == n // 2:
            window(m, x, 0, zf + 0.02, 2.5, 4.9, 0.32, "umber", 6)               # the entrance under the portico
        else:
            z = zf + 0.9
            window(m, x, 0, z, 1.9, 4.4, 0.28)
            bars(m, x, 0, z, 1.9, 4.4, "white")
            m.box(x, -0.16, z - 0.16 + e, 2.4, 0.42, 0.16, "mh-portland")        # sill
            m.box(x, -0.06, zf + 0.36 + e, 2.0, 0.24, 0.4, "mh-shade")          # apron
            head = z + 4.4 + 0.15
            if k % 2 == 0:
                slab_y(m, [(x - 1.45, head), (x + 1.45, head), (x, head + 0.8)], -0.42, 0.02, "mh-portland")
            else:
                slab_y(m, [(x + 1.4 * math.cos(math.pi * j / 6), head + 0.6 * math.sin(math.pi * j / 6)) for j in range(7)],
                       -0.4, 0.02, "mh-portland")
        z = zf + 6.9
        window(m, x, 0, z, 1.8, 2.9, 0.24)
        bars(m, x, 0, z, 1.8, 2.9, "white")
        m.box(x, -0.14, z - 0.14 + e, 2.2, 0.38, 0.14, "mh-portland")
        window(m, x, 0, t + 0.7, 1.4, 1.5, 0.2)                                    # attic
        for u in range(4):   # ponytail: four balusters a bay keeps the house inside the 15 000-triangle landmark budget
            m.box(x + (u - 1.5) * 0.5, 0.0, t + 3.38 + e, 0.17, 0.2, 0.7, "mh-portland")


def portico(m, w, g, zf, t):
    """Six Corinthian columns, entablature and sculpted pediment on a rusticated podium, with flights up either side."""
    c = 3.7                       # intercolumniation
    xp = 2.5 * c + 1.05           # podium half-width
    xo = w / 2 - 0.6              # the flights' foot, inside the side edges
    m.box(0, -2.14, g - 1.82, 2 * xp, 4.32, zf - g + 1.82, "mh-portland")
    for k in range(8):
        m.box(0, -4.33, g - 1.8 + k * 0.6, 2 * xp - 0.1, 0.1, 0.52, "mh-shade")
    m.box(0, -2.2, zf - 0.28, 2 * xp + 0.12, 4.42, 0.31, "mh-portland")           # portico floor
    for k in range(6):
        x = (k - 2.5) * c
        m.box(x, -3.1, zf + 0.03, 1.75, 1.75, 0.5, "mh-portland")
        top = t - 2.9
        lathe(m, x, -3.1, [(zf + 0.48, 0.78), (zf + 0.62, 0.8), (zf + 0.8, 0.62), (top - 1.25, 0.53),
                           (top - 1.15, 0.58), (top - 0.35, 0.74), (top, 0.8)], "mh-portland", 12)
        m.box(x, -3.1, t - 2.95, 1.75, 1.75, 0.32, "mh-shade")                    # abacus
    m.box(0, -2.09, t - 2.65, 2 * xp + 0.2, 4.22, 2.15, "mh-portland")
    m.box(0, -2.2, t - 0.5, 2 * xp + 0.9, 4.44, 0.65, "mh-shade")
    half = xp + 0.45
    z0 = t + 0.13
    apex = z0 + half * math.tan(math.radians(20))
    rake = [(-half, z0), (-half + 1.1, z0), (-0.002, apex - 0.55), (-0.002, apex)]   # raking cornices, a hair apart at the apex
    slab_y(m, rake, -4.36, 0.03, "mh-portland")
    slab_y(m, [(-x, z) for x, z in reversed(rake)], -4.36, 0.03, "mh-portland")
    a = half - 0.8
    slab_y(m, [(-a, t + 0.14), (a, t + 0.14), (0, apex - 0.4)], -3.95, 0.06, "mh-portland")   # tympanum
    # Robert Taylor's group, London triumphing over Envy and bringing in Plenty, as low relief.
    lathe(m, 0, -3.95, [(t + 0.12, 0.45), (t + 1.5, 0.38), (t + 2.3, 0.3), (t + 2.45, 0.16), (t + 2.8, 0.2), (t + 3.0, 0.05)],
          "mh-shade", 8)
    for s in (-1, 1):
        m.beam((s * 1.2, -3.95, t + 0.5), (s * 4.0, -3.95, t + 0.38), 0.3, "mh-shade", 6)
        m.beam((s * 3.9, -3.95, t + 0.38), (s * 4.5, -3.95, t + 0.95), 0.22, "mh-shade", 6)
        lathe(m, s * 4.6, -3.95, [(t + 0.9, 0.12), (t + 1.05, 0.18), (t + 1.3, 0.05)], "mh-shade", 6)
        m.beam((s * 1.9, -3.95, t + 0.8), (s * 2.7, -3.95, t + 1.8), 0.18, "mh-shade", 6, 0.32)   # cornucopia
        m.beam((s * 5.5, -3.95, t + 0.42), (s * 8.0, -3.95, t + 0.32), 0.26, "mh-shade", 6)
        # A flight of seventeen steps from the pavement up to the portico floor, with its sloping balustrade.
        steps = 17
        rise, tread = (zf - 0.02 - g) / steps, (xo - xp) / steps
        for j in range(steps):   # one block a step, so no long ear-clipped section with collinear nosings
            x0 = xp - 0.05 if j == steps - 1 else xo - (j + 1) * tread
            m.box(s * (x0 + xo - j * tread) / 2, -2.105, g - 1.75, xo - j * tread - x0 - 0.003, 4.29, (j + 1) * rise + 1.75, "mh-portland")
        m.box(s * (xo - 0.2), -4.1, g - 0.1, 0.36, 0.34, 1.25, "mh-shade")
        m.box(s * (xp + 0.2), -4.1, zf - 0.2, 0.36, 0.34, 1.3, "mh-shade")
        m.beam((s * (xo - 0.2), -4.1, g + 1.0), (s * (xp + 0.2), -4.1, zf + 0.95), 0.11, "mh-portland", 4)
        for j in range(1, 7):
            f = j / 7
            x = xo - 0.2 + f * (xp - xo + 0.4)
            base = g + (xo - x) / tread * rise - rise
            m.box(s * x, -4.1, base, 0.14, 0.14, (g + 1.0 + f * (zf - 0.05 - g)) - base, "mh-portland")


def mansion_house(m, p):
    for key, value in TONES.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    del m.verts[:], m.faces[:], m.finishes[:]   # replace the generic massing with the stepped-back house
    g, t = p["ground"], p["eaves"]
    zf = g + 3.4
    core = core_ring(p["outline"])
    prism(m, core, g - 1.8, t + 3.2, "mh-portland")
    out = p["outline"]
    prism(m, [out[0], out[1], core[1], core[0]], g - 1.85, g + 0.1, "mh-portland")   # forecourt plinth to the surveyed front corners
    for i, (a, b) in edges(core):
        with wall(m, a, b) as w:
            elevation(m, i, w, g, zf, t)
            if i == 0:
                portico(m, w, g, zf, t)
    roof = [[(x, y, t + 3.18) for x, y in scaled(core, 0.975)], [(x, y, t + 5.0) for x, y in scaled(core, 0.8)]]
    m.profile(roof, ["mh-lead"] + ["mh-slate"] * 4 + ["mh-lead"])
