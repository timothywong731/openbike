"""Methodist Central Hall, Storey's Gate, Westminster (Lanchester & Rickards, 1905-11; Grade II*, Historic England list entry 1264457;
OSM way 185101970). A free-standing Portland block over a granite base, a giant Corinthian order, tall arched windows and roundels,
Corinthian corner pavilions with small domes, tall tetrastyle porticoes in antis on the set-back hall attics, and the square French
dome: ribbed lead with oeil-de-boeuf dormers, a balustrade and an aediculed cupola. The main (east) front faces Westminster Abbey
across Storey's Gate, with the grand stair up to its portal.

Built by district_landmarks.py (the bespoke dict) on districts.json's methodist-hall plot: BNG metres about the site, +X east, +Y north,
heights in metres OD. The masses and heights are the EA 1 m LiDAR DSM over the OSM footprint: main parapet 23-24 m, the four attics
about 35 m, the dome's square base 27 m across centred 3 m west and 2 m north of the site, rising from about 40 m to the cupola, whose
finial tops out at 67.8 m. The surveyed outline is the granite forecourt; the block stands inside it, and the stair lies between the
east wall and the outline. Sources: content/landmarks/SOURCES.md.
"""
import math

from city_landmarks import lathe, prism, rod, slab_y, solid
from civic import edges, wall
from urban import COLORS, linear

# Art bible section 2: Portland (scaled for a sunlit landmark face), lead (domes), gilt; the window glass is the district glass.
SWATCHES = {
    "mch-stone": "dccfb6", "mch-trim": "ebddc4", "mch-shade": "b9ad97", "mch-granite": "a39486",
    "mch-lead": "b0aeb7", "mch-roll": "8f8d97", "mch-glass": "324b60", "mch-door": "4a3b33", "mch-gilt": "d9a52a",
    "mch-iron": "1c1b20",
}
DOME = (-3.0, 2.0)   # the dome's centre from the DSM's crown
PROFILE = [(38.7, 13.3), (41.2, 13.1), (43.6, 12.3), (45.8, 11.0), (47.7, 9.4), (49.4, 7.5), (50.8, 5.5), (51.9, 3.6), (52.4, 3.0)]
BEVEL = 1.8


def outline(x, z, w, h, arch, d):
    r = w / 2
    a = r - d
    if arch:
        return [(x - a, z + d), (x + a, z + d)] + [
            (x + a * math.cos(i * math.pi / arch), z + h - r + a * math.sin(i * math.pi / arch)) for i in range(arch + 1)]
    return [(x - a, z + d), (x + a, z + d), (x + a, z + h - d), (x - a, z + h - d)]


def pane_face(m, rings, pane, lit):
    """A surround whose reveal splays back from its proud face to the pane, the solid's inner cap, 5 cm proud of the wall."""
    n = len(rings[0])
    solid(m, rings, ["mch-trim"] * (1 + n * (len(rings) - 1)) + [pane])
    m.finishes[-1] = (pane, lit)


def window(m, x, y, z, w, h, arch=0, reveal=0.3, pane="mch-glass", lit=True):
    """A stone surround standing proud of the wall face at y, with its pane set back in the reveal (Heritage Window when lit)."""
    d = min(0.18, w * 0.1)
    ring = lambda inset, depth: [(u, y - depth, v) for u, v in outline(x, z, w, h, arch, inset)]
    pane_face(m, [ring(0, -0.09), ring(0, reveal), ring(d, 0.05)], pane, lit)
    if lit and h > 3:
        m.box(x, y - 0.09, z + h * 0.58, w - 2 * d + 0.1, 0.1, 0.08, "mch-trim")   # a transom, through the pane into the reveal


def roundel(m, x, y, z, r, reveal=0.24, sides=8):
    """An oeil-de-boeuf: a round stone frame with its glass set back."""
    ring = lambda rr, depth: [(x + rr * math.cos(math.tau * k / sides), y - depth, z + rr * math.sin(math.tau * k / sides))
                              for k in range(sides)]
    d = r * 0.22
    pane_face(m, [ring(r, -0.09), ring(r, reveal), ring(r - d, 0.05)], "mch-glass", True)


def column(m, x, y, z0, z1, r, sides=8):
    lathe(m, x, y, [(z0, r * 1.36), (z0 + 0.42, r * 1.36), (z0 + 0.58, r), (z1 - 0.85, r * 0.87), (z1, r * 1.34)], "mch-trim", sides)


def elevation(m, w, i, g, t, front):
    """One face of the block in wall coordinates (outward -Y): pavilions at the ends, bays of tall arched windows between giant
    pilasters, and a centrepiece of four engaged columns (the portal and its side doors on the east front)."""
    par, dz = i % 2, 0.012 * i   # adjacent faces' bands differ by a centimetre or more (6 cm at the corners, which are not all square)

    bands = iter(range(10))

    def band(z, h, proj, color):
        pr, ext, back = proj + 0.01 * par, proj - 0.06, 0.52 + 0.013 * next(bands)   # each band's hidden back in its own plane
        m.box(0, (back - pr) / 2, g + z + dz, w + 2 * ext, pr + back, h, color)

    band(-0.35, 1.65, 0.95, "mch-granite")
    band(6.0, 0.5, 0.85, "mch-trim")
    band(16.35, 1.15, 0.78, "mch-stone")
    band(17.4, 0.3, 1.0, "mch-trim")
    band(17.65, 0.6, 1.25, "mch-trim")
    band(18.2, t + 0.4 - g - 18.2, 0.3, "mch-stone")
    band(t + 0.33 - g, 0.22, 0.42, "mch-trim")
    pw, cw = 7.6, 13.0
    for k in range(4):   # banded rustication of the ground storey
        m.box(0, -0.02, g + 1.7 + k * 1.05, w - 2 * pw + 0.4, 0.28, 0.5, "mch-stone")

    for s in (-1, 1):   # corner pavilions
        pr, ext = 0.7 + 0.01 * par, 0.64
        x0, x1 = w / 2 - pw, w / 2 + ext
        m.box(s * (x0 + x1) / 2, (0.47 - pr) / 2, g - 0.3 + dz, x1 - x0, pr + 0.47, 16.8, "mch-stone")
        px = s * (w / 2 - pw / 2)
        window(m, px, -pr, g + 2.1, 1.8, 2.8, 0, 0.2)
        window(m, px, -pr, g + 7.4, 2.2, 6.6, 4, 0.3)
        m.box(px, -pr - 0.2, g + 13.4, 0.45, 0.6, 0.6, "mch-trim")
        m.box(px, -pr - 0.25, g + 6.95, 2.9, 0.9, 0.3, "mch-trim")
        roundel(m, px, -pr, g + 15.15, 0.62)
        for u in (-2.35, 2.35):
            m.box(px + u, -pr - 0.15, g + 6.45, 0.95, 0.5, 9.25, "mch-trim")
            m.box(px + u, -pr - 0.22, g + 15.7, 1.25, 0.64, 0.66, "mch-trim")

    span = w / 2 - pw - cw / 2
    n = max(1, round(span / 4.2))
    pitch = span / n
    for s in (-1, 1):
        for k in range(n):
            x = s * (cw / 2 + (k + 0.5) * pitch)
            window(m, x, 0, g + 2.1, 1.9, 2.8, 0, 0.2)
            m.box(x, -0.15, g + 4.6, 0.5, 0.5, 0.65, "mch-trim")
            window(m, x, 0, g + 7.3, 2.3, 7.0, 4, 0.32)
            m.box(x, -0.2, g + 13.98, 0.45, 0.6, 0.62, "mch-trim")
            m.box(x, -0.08, g + 14.9, 2.0, 0.36, 1.1, "mch-trim")
            if k:   # giant pilasters between the bays, with dies on the parapet over them
                xp = s * (cw / 2 + k * pitch)
                m.box(xp, -0.05, g + 6.45, 0.85, 0.5, 9.8, "mch-trim")
                m.box(xp, -0.11, g + 15.7, 1.2, 0.66, 0.7, "mch-trim")
                m.box(xp, -0.05, g + 18.21, 1.0, 0.8, 2.05, "mch-stone")

    # The centrepiece.
    m.box(0, -0.01, g - 0.3, cw, 0.88, 16.8, "mch-stone")
    for x in (-6.0, -2.1, 2.1, 6.0):
        column(m, x, -0.75, g + 6.45, g + 16.4, 0.55, 10 if front else 8)
        m.box(x, -0.55, g + 16.36, 1.7, 2.0, 1.06, "mch-stone")
    window(m, 0, -0.45, g + 7.2, 2.8, 8.0, 4, 0.32)
    m.box(0, -0.6, g + 15.52, 2.4, 0.5, 0.78, "mch-trim")
    for x in (-4.05, 4.05):
        window(m, x, -0.45, g + 7.4, 2.0, 6.2, 4, 0.3)
    if front:
        window(m, 0, -0.45, g + 1.45, 3.4, 4.4, 4, 0.42, "mch-door", False)
        for x in (-4.05, 4.05):
            window(m, x, -0.45, g + 1.45, 1.7, 3.2, 4, 0.3, "mch-door", False)
    else:
        for x in (-4.05, 0, 4.05):
            window(m, x, -0.45, g + 2.1, 1.8, 2.8, 0, 0.2)
    m.box(0, -0.1, g + 18.21, cw - 1.0, 1.0, 3.6, "mch-stone")
    m.box(0, -0.15, g + 21.77, cw - 0.6, 1.2, 0.3, "mch-trim")
    roundel(m, 0, -0.6, g + 20.0, 0.95, 0.26, 10)


def attic(m, a, b, back, t, top):
    """A set-back hall attic: its tetrastyle portico in antis, a loggia 1.8 m deep, windows in the back wall."""
    with wall(m, a, b) as w:
        m.box(0, (1.8 + back) / 2, t - 0.45, w - 0.1, back - 1.8, top - t + 0.4, "mch-shade")
        for s in (-1, 1):
            m.box(s * (w / 2 - 0.9), 0.9, t - 0.4, 1.8, 2.0, top - t + 0.4, "mch-stone")
        m.box(0, 0.9, t - 0.35, w - 3.4, 1.7, 1.25, "mch-stone")
        inner = w / 2 - 1.8
        for k in range(4):
            column(m, -inner + 0.9 + k * (2 * inner - 1.8) / 3, 0.75, t + 0.85, top - 1.6, 0.42)
        for k in range(3):
            window(m, (k - 1) * (2 * inner - 1.8) / 3, 1.8, t + 1.6, 1.7, 5.0, 4, 0.25)
        m.box(0, 0.75, top - 1.6, w + 0.3, 2.2, 1.2, "mch-stone")
        m.box(0, 1.2, top - 0.41, w + 0.8, 3.8, 0.6, "mch-trim")
        slab_y(m, [(-w / 2 + 0.6, top + 0.15), (w / 2 - 0.6, top + 0.15), (0, top + 1.5)], -0.5, 2.6, "mch-stone")


def turn(cx, cy, k, x, y):
    """A point given for the dome's south face, turned k quarter turns about the dome's centre."""
    for _ in range(k):
        x, y = -y, x
    return cx + x, cy + y


def dome(m, g, t):
    cx, cy = DOME
    h = 13.6
    m.rectangular(cx, cy, [(t - 0.5, 2 * h, 2 * h), (37.4, 2 * h, 2 * h)], "mch-stone", BEVEL)
    m.rectangular(cx, cy, [(37.2, 2 * h + 1.0, 2 * h + 1.0), (37.9, 2 * h + 1.0, 2 * h + 1.0)], "mch-trim", BEVEL + 0.3)
    m.rectangular(cx, cy, [(37.85, 2 * h + 0.3, 2 * h + 0.3), (39.0, 2 * h + 0.3, 2 * h + 0.3)], "mch-stone", BEVEL + 0.1)
    for k in range(4):   # urns on the balustrade's chamfered corners
        x, y = turn(cx, cy, k, h - 1.0, -(h - 1.0))
        lathe(m, x, y, [(38.95, 0.4), (39.3, 0.4), (39.5, 0.22), (40.1, 0.55), (40.7, 0.35), (41.0, 0.08)], "mch-trim", 8)
    m.rectangular(cx, cy, [(z, 2 * r, 2 * r) for z, r in PROFILE], "mch-lead", BEVEL)
    # Ribs: a lead roll at the hips and down each face's middle, lighter rolls between.
    for k in range(4):
        for u, r, rolls in ((0, 0.24, len(PROFILE)), (-0.5, 0.11, len(PROFILE) - 2), (0.5, 0.11, len(PROFILE) - 2), (None, 0.3, len(PROFILE))):
            pts = []
            for z, hw in PROFILE[:rolls]:
                c = min(BEVEL, hw * 0.48)
                if u is None:
                    q = hw - c / 2 + r * 0.25
                    pts.append((*turn(cx, cy, k, q, -q), z))
                else:
                    pts.append((*turn(cx, cy, k, u * (hw - c), -hw - r * 0.35), z))
            for p, q in zip(pts, pts[1:]):
                rod(m, p, q, r, "mch-roll", 6 if u is None else 4)
    # An oeil-de-boeuf dormer on each face.
    for k in range(4):
        a, b = turn(cx, cy, k, -1, -12.6), turn(cx, cy, k, 1, -12.6)
        with wall(m, a, b):
            m.box(0, 1.0, 41.4, 3.2, 3.4, 4.0, "mch-trim")
            roundel(m, 0, -0.7, 43.3, 1.05, 0.22, 10)
            slab_y(m, [(-1.9, 45.3), (1.9, 45.3), (0, 46.5)], -0.95, 2.7, "mch-lead")
    # The aediculed cupola and its finial.
    m.rectangular(cx, cy, [(51.7, 7.6, 7.6), (53.3, 7.6, 7.6)], "mch-trim", 0.7)
    m.rectangular(cx, cy, [(53.2, 5.0, 5.0), (58.6, 5.0, 5.0)], "mch-stone", 0.55)
    for k in range(4):
        a, b = turn(cx, cy, k, -1, -2.5), turn(cx, cy, k, 1, -2.5)
        with wall(m, a, b):
            window(m, 0, 0, 54.0, 1.3, 3.3, 4, 0.18)
            for s in (-1, 1):
                lathe(m, s * 1.25, -0.25, [(53.25, 0.27), (57.7, 0.21), (58.6, 0.31)], "mch-trim", 6)
            slab_y(m, [(-1.6, 58.55), (1.6, 58.55), (0, 59.5)], -0.5, 0.4, "mch-trim")
    m.rectangular(cx, cy, [(58.5, 5.8, 5.8), (59.1, 5.8, 5.8)], "mch-trim", 0.6)
    m.rectangular(cx, cy, [(59.0, 5.4, 5.4), (60.4, 5.0, 5.0), (61.6, 3.8, 3.8), (62.5, 2.2, 2.2), (63.0, 0.8, 0.8)], "mch-lead", 0.5)
    lathe(m, cx, cy, [(62.85, 0.42), (63.7, 0.3), (63.9, 0.55), (64.4, 0.55), (64.6, 0.3)], "mch-trim", 8)
    lathe(m, cx, cy, [(64.5, 0.2), (64.75, 0.5), (65.2, 0.62), (65.65, 0.5), (65.9, 0.2)], "mch-gilt", 10)
    rod(m, (cx, cy, 65.8), (cx, cy, 67.7), 0.07, "mch-gilt", 6)


def corner(m, x, y, sx, sy, t):
    """A corner pavilion's attic and its small lead dome."""
    cx, cy = x + sx * 3.4, y + sy * 3.4
    m.box(cx, cy, t - 0.4, 8.26, 8.26, 3.6, "mch-stone")
    m.box(cx, cy, t + 3.0, 8.9, 8.9, 0.6, "mch-trim")
    m.rectangular(cx, cy, [(t + 3.5, 6.4, 6.4), (t + 4.6, 6.0, 6.0), (t + 5.6, 4.6, 4.6), (t + 6.3, 2.8, 2.8), (t + 6.7, 1.0, 1.0)],
                  "mch-lead", 0.8)
    lathe(m, cx, cy, [(t + 6.6, 0.3), (t + 7.1, 0.38), (t + 7.5, 0.2), (t + 7.8, 0.04)], "mch-gilt", 8)


def stair(m, g):
    """The grand stair from Storey's Gate to the east portal, between the wall and the surveyed outline, with cheek walls."""
    y0, y1 = -6.5, 9.4
    for k in range(8):   # each step a block back to the wall, its hidden faces a few millimetres off its neighbours'
        x0, e = 28.2 - 0.3 * k, 0.004 * k
        m.box((x0 + 23.4 - 0.02 * k) / 2, (y0 + y1) / 2, g - 0.32 - e, x0 - 23.4 + 0.02 * k, y1 - y0 - 2 * e, 0.18 * (k + 1) + 0.32 + e,
              "mch-granite")
    for y in (y0 - 0.4, y1 + 0.4):
        m.box(26.25, y, g - 0.28, 3.7, 0.9, 2.18, "mch-granite")
        m.box(26.3, y, g + 1.89, 3.8, 1.1, 0.22, "mch-trim")
        rod(m, (27.7, y, g + 2.0), (27.7, y, g + 4.2), 0.07, "mch-iron", 6)
        m.box(27.7, y, g + 4.1, 0.42, 0.42, 0.55, "mch-gilt")


def methodist_hall(m, p):
    COLORS.update({k: tuple(linear(int(v[i:i + 2], 16) / 255) for i in (0, 2, 4)) for k, v in SWATCHES.items()})
    del m.verts[:], m.faces[:], m.finishes[:]   # the generic prism; the block stands inside the surveyed outline
    g, t = p["ground"], p["eaves"]
    prism(m, p["outline"], g - 1.8, g + 0.15, "mch-granite")
    body = [(-25.4, -24.4), (23.7, -23.46), (23.7, 26.4), (-24.4, 26.4)]   # south (Tothill Street), east (Storey's Gate), north, west
    prism(m, body, g - 0.6, t, "mch-stone")
    for i, (a, b) in edges(body):
        with wall(m, a, b) as w:
            elevation(m, w, i, g, t, i == 1)
    mx, my = sum(x for x, _ in body) / 4, sum(y for _, y in body) / 4
    for x, y in body:
        corner(m, x, y, 1 if x < mx else -1, 1 if y < my else -1, t)
    attic(m, (-14, -17), (8, -17), 8, t, 34.0)
    attic(m, (22.5, -8), (22.5, 12), 14.5, t, 34.0)
    attic(m, (8, 23.5), (-14, 23.5), 10.5, t, 34.0)
    attic(m, (-24, 9), (-24, -5), 10, t, 32.6)
    dome(m, g, t)
    stair(m, g)
