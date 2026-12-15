"""St Anne's Church, Kew Green (1710-14, enlarged 1770, 1805 and 1837; Historic England 1194022, Grade II*).

A pale stuccoed Georgian church: a west front with a tetrastyle Tuscan portico and pediment, an octagonal bell turret with a
lead cupola over the west end, tall round-arched windows down the nave between plain pilasters, a cornice, and a low hipped
slate roof. The west wall steps back DEPTH metres inside the surveyed outline so the portico and its steps stay in the footprint.
Outline from OSM way 56046748 (districts.json); heights from the plot's EA LiDAR ground and eaves.
Built in civic.wall coordinates: X along an edge, negative Y out of the building, heights in metres OD.
"""
import math

from city_landmarks import lathe, prism, scaled, slab_y
from civic import cornice, edges, opening, wall
from detail_mansion_house import core_ring
import detail_mansion_house
from urban import COLORS, linear

# Art bible section 2 albedos: pale stucco, slate, lead; a shaded stucco for pilasters and mouldings.
TONES = {"sak-stucco": "ebddc4", "sak-shade": "d6c7ab", "sak-slate": "897f80", "sak-lead": "b0aeb7"}
DEPTH = 3.6   # the portico zone between the outline's west edge and the church's west wall


def window(m, x, y, z, w, h, reveal, color="glass", arch=0):
    """A stucco surround with the pane recessed behind it; the pane takes the glazing material."""
    opening(m, x, y, z, w, h, color, arch, "sak-stucco", reveal)
    m.finishes[-1] = (color, color == "glass")


def elevation(m, i, w, g, t):
    e = i * 0.013   # each edge's horizontal faces a little apart, so the corners never share a plane
    span = w - 0.3
    m.box(0, -0.06, g - 0.2 + e, span + 0.04, 0.22, 0.6, "sak-shade")      # plinth
    m.box(0, -0.05, t - 1.0 + e, span, 0.16, 0.5, "sak-stucco")            # frieze
    cornice(m, span, t + 0.35 + e)
    if i == 0:
        window(m, 0, 0, g + 0.32, 2.0, 3.6, 0.3, "umber", 6)                  # west door under the portico
        for s in (-1, 1):
            window(m, s * 4.2, 0, g + 2.2, 1.3, 2.6, 0.24, arch=6)
        return
    n = max(1, round((w - 2.0) / 3.6))
    p = (w - 2.0) / n
    for k in range(n + 1):   # plain pilasters between the bays
        m.box((k - n / 2) * p, -0.08, g + 0.35 + e, 0.7, 0.26, t - g - 1.4, "sak-shade")
    for k in range(n):
        x = (k + 0.5 - n / 2) * p
        z = g + 1.5
        window(m, x, 0, z, 1.6, 4.0, 0.28, arch=6)                          # tall round-arched nave windows
        m.box(x, -0.14, z - 0.14 + e, 2.0, 0.36, 0.14, "sak-stucco")       # sill
        m.box(x, -0.26, z + 4.0 + 0.7 + e, 0.42, 0.34, 0.5, "sak-shade")    # keystone


def portico(m, w, g, t):
    """Four Tuscan columns, entablature and pediment on a stepped stylobate."""
    c = 2.6
    xp = 1.5 * c + 0.9
    for k in range(3):   # steps up to the portico floor
        m.box(0, -DEPTH / 2 + 0.05 + k * 0.29, g - 1.8 - k * 0.013, 2 * xp + 0.6 - k * 0.3, DEPTH - 0.2 - k * 0.6, 1.8 + 0.16 * (k + 1) + k * 0.013, "sak-stucco")
    top = t - 1.05
    for k in range(4):
        x = (k - 1.5) * c
        m.box(x, -DEPTH + 0.85, g + 0.47, 0.95, 0.95, 0.3, "sak-shade")      # plinth
        lathe(m, x, -DEPTH + 0.85, [(g + 0.76, 0.42), (g + 0.95, 0.4), (top - 0.35, 0.33), (top - 0.2, 0.4), (top, 0.44)],
              "sak-stucco", 10)
        m.box(x, -DEPTH + 0.85, top - 0.02, 1.0, 1.0, 0.24, "sak-shade")     # abacus
    m.box(0, -DEPTH / 2 + 0.25, t - 0.8, 2 * xp, DEPTH + 0.38, 0.95, "sak-stucco")      # entablature
    m.box(0, -DEPTH / 2 + 0.2, t + 0.12, 2 * xp + 0.4, DEPTH + 0.36, 0.3, "sak-shade")  # cornice
    half = xp + 0.2
    z0 = t + 0.4
    apex = z0 + half * math.tan(math.radians(22))
    rake = [(-half, z0), (-half + 0.7, z0), (-0.002, apex - 0.4), (-0.002, apex)]
    slab_y(m, rake, -DEPTH + 0.02, 0.4, "sak-stucco")
    slab_y(m, [(-x, z) for x, z in reversed(rake)], -DEPTH + 0.02, 0.4, "sak-stucco")
    a = half - 0.5
    slab_y(m, [(-a, z0 + 0.01), (a, z0 + 0.01), (0, apex - 0.3)], -DEPTH + 0.3, 0.3, "sak-shade")   # tympanum
    slab_y(m, [(-half - 0.05, z0 - 0.02), (half + 0.05, z0 - 0.02), (0, apex + 0.04)], -DEPTH + 0.5, 0.5, "sak-slate")   # pediment roof


def turret(m, t):
    """The octagonal bell turret over the west end: a square base, an open-looking drum, a lead cupola and finial."""
    y = 3.2
    m.box(0, y, t + 0.3, 2.8, 2.8, 2.2, "sak-stucco")
    m.box(0, y, t + 2.45, 3.1, 3.1, 0.3, "sak-shade")
    lathe(m, 0, y, [(t + 2.7, 1.25), (t + 4.6, 1.25), (t + 4.61, 1.45), (t + 4.9, 1.45)], "sak-stucco", 8)
    for k in range(8):   # louvred belfry openings on each face of the octagon
        a = math.pi / 8 + k * math.tau / 8 + math.pi / 8
        r = 1.2
        m.beam((r * math.cos(a), y + r * math.sin(a), t + 3.0), (r * math.cos(a), y + r * math.sin(a), t + 4.3), 0.42, "sak-lead", 4)
    lathe(m, 0, y, [(t + 4.88, 1.3), (t + 5.4, 1.15), (t + 5.9, 0.8), (t + 6.2, 0.35), (t + 6.35, 0.12)], "sak-lead", 8)
    lathe(m, 0, y, [(t + 6.33, 0.14), (t + 6.6, 0.22), (t + 6.85, 0.05)], "sak-lead", 6)
    m.box(0, y, t + 6.8, 0.06, 0.06, 1.0, "sak-lead")


def build(m, p):
    for key, value in TONES.items():
        COLORS[key] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    del m.verts[:], m.faces[:], m.finishes[:]   # replace the generic massing with the stepped-back church
    g, t = p["ground"], p["eaves"]
    out = p["outline"]
    out = out[2:] + out[:2]   # start at the west edge, which takes the portico
    detail_mansion_house.DEPTH = DEPTH
    core = core_ring(out)
    detail_mansion_house.DEPTH = 4.6
    prism(m, core, g - 1.8, t, "sak-stucco")
    prism(m, [out[0], out[1], core[1], core[0]], g - 1.85, g + 0.1, "sak-stucco")   # portico forecourt to the surveyed corners
    for i, (a, b) in edges(core):
        with wall(m, a, b) as w:
            elevation(m, i, w, g, t)
            if i == 0:
                portico(m, w, g, t)
                turret(m, t)
    roof = [[(x, y, t + 0.4) for x, y in scaled(core, 0.985)], [(x, y, t + 3.0) for x, y in scaled(core, 0.55)]]
    m.profile(roof, ["sak-lead"] + ["sak-slate"] * 4 + ["sak-lead"])
