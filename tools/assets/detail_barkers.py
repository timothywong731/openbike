"""Barkers, Kensington High Street (Bernard George, 1937-8; Historic England 1222712, Grade II), a district_landmarks bespoke builder.

An Art Deco department store: a Portland stone front of tall vertical bays between slender piers, each bay one strip of
bronze-framed glazing crossed by decorative bronze spandrel panels at every floor, shopfronts under a continuous fascia, a
cornice, then two set-back storeys. Glazed stair towers rise over the long fronts, and their bays run unbroken up the face.
Built per edge in civic.wall coordinates (X along the edge, -Y out to the pavement). Outline from OSM way 128290566 and
heights (ground 12 m, roofline 46 m OD) from districts.json. No shop lettering. Sources: content/landmarks/SOURCES.md.
"""
from city_landmarks import prism, scaled
from civic import edges, opening, wall
from urban import COLORS, linear

TONES = {"bk-portland": "ebddc4", "bk-shade": "d6c7ab", "bk-bronze": "565e4a"}   # dark olive bronze classes as metal
BAY = 4.8


def pane(m, x, y, z, w, h, reveal, trim="bk-bronze"):
    """A framed opening with its glass recessed behind the frame, on the heritage window glazing."""
    opening(m, x, y, z, w, h, "glass", 0, trim, reveal)
    m.finishes[-1] = ("glass", True)


def front(m, i, w, g, top, tower_xs):
    e = i * 0.013   # each edge's horizontal faces a little apart, so corners never share a plane
    span = w - 0.3
    n = max(1, round(span / BAY))
    p = span / n
    zs, zc = g + 5.15, top - 0.6   # the bays' glazing runs from the fascia to the cornice
    for k in range(n + 1):   # slender piers
        m.box((k - n / 2) * p, -0.2, g - 0.3 + e, 0.7, 0.5, zc - g + 0.5, "bk-portland")
    m.box(0, -0.28, g + 4.3 + e, span + 0.04, 0.64, 0.92, "bk-shade")                 # fascia over the shopfronts
    m.box(0, -0.3, zc - 0.05 + e, span + 0.06, 0.8, 0.75, "bk-portland")              # cornice
    m.box(0, -0.12, zc + 0.68 + e, span, 0.4, 0.5, "bk-shade")                         # blocking course
    floors = max(1, round((zc - zs) / 3.6))
    fh = (zc - zs) / floors
    for k in range(n):
        x = (k + 0.5 - n / 2) * p
        r = (p - 0.68) / 2
        pane(m, x, 0, g + 0.4, 2 * r, 3.95, 0.12)                                       # shopfront
        pane(m, x, 0, zs, 2 * r, zc - zs, 0.3)                                          # the bay's glazing strip
        m.box(x, -0.12, zs + 0.2 + e, 0.09, 0.14, zc - zs - 0.4, "bk-bronze")         # centre mullion
        if any(abs(x - t) < p / 2 for t in tower_xs):
            continue   # a stair tower bay: glazing unbroken from fascia to cornice
        for f in range(1, floors):   # bronze spandrel panels at each floor
            # ponytail: plain panels, no relief ribs; ribs cost ~4k triangles, over the 15 000 budget
            m.box(x, -0.12, zs + f * fh - 0.45 + e, 2 * r - 0.42, 0.15, 0.9, "bk-bronze")


def setback(m, ring, z0, z1, i0):
    """A set-back storey: Portland wall with a row of bronze-framed windows."""
    prism(m, ring, z0, z1, "bk-portland")
    for i, (a, b) in edges(ring):
        with wall(m, a, b) as w:
            if w < 4:
                continue
            n = max(1, round((w - 1) / 3.2))
            p = (w - 1) / n
            for k in range(n):
                pane(m, (k + 0.5 - n / 2) * p, 0, z0 + 0.8 + (i0 + i) * 0.007, p - 0.9, z1 - z0 - 1.6, 0.14)


def build(m, p):
    for key, value in TONES.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    del m.verts[:], m.faces[:], m.finishes[:]   # replace the generic prism with the store
    ring = [tuple(q) for q in p["outline"]]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) < 0:
        ring.reverse()   # civic.wall wants the pavement on the right, so anticlockwise
    g, t = p["ground"], p["eaves"]
    top = t - 7.5
    prism(m, ring, g - 1.8, top + 0.4, "bk-portland")
    for i, (a, b) in edges(ring):
        with wall(m, a, b) as w:
            if w < 4:
                continue
            towers = [s * (w / 2 - 8.5) for s in (-1, 1)] if w > 60 else []
            front(m, i, w, g, top, towers)
            for x in towers:   # stair towers set back over the cornice, glazed in a tall vertical strip
                m.box(x, 2.3, top - 0.2, 5.2, 4.2, t + 4.5 + i * 0.05 - top, "bk-portland")
                m.box(x, 2.3, t + 4.27 + i * 0.05, 5.6, 4.6, 0.5, "bk-shade")
                pane(m, x, 0.2, top + 1.3, 2.0, t + 2.8 - top - 1.3, 0.2)
                for s in (-1, 1):
                    m.box(x + s * 1.6, 0.0, top + 1.0, 0.5, 0.42, t + 3.2 - top - 1.0, "bk-shade")   # fins either side
    setback(m, scaled(ring, 0.94), top + 0.38, t - 3.4, 0)
    setback(m, scaled(ring, 0.88), t - 3.42, t, 10)
