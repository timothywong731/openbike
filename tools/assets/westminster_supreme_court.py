"""The Supreme Court, the former Middlesex Guildhall, Parliament Square (J. S. Gibson, 1912-13; Grade II*, Historic England 1226369).

district_landmarks builds the plot's prism (districts.json: OSM way 39811548, ground 4, eaves 23 m OD) and hands it here. Each
elevation is modelled in its wall frame (civic.wall: x along the surveyed edge, -y out to the pavement, z m OD). Edge 0 is the
Parliament Square front: nine bays, the deep-set segmental portal between canted bay-turrets under the figured frieze, the big
segmental window over it, and the tower behind with its segmental belfry windows, pierced parapet and corner turrets (EA LiDAR DSM:
tower crown 38.5 m OD, 8 m square, 6 m behind the front). Flanking ranges and returns: buttress piers with set-offs and pinnacles,
recessed mullioned and transomed windows (glazing on the Heritage Window material, so rich materials and the night windows see glass),
a granite plinth, a frieze and cornice, an attic of blind panel tracery with flamboyant gabled dormers and a steep slate roof
behind (DSM ridge 25-26.5 m OD). One full-detail model, no LOD. Sources: content/landmarks/SOURCES.md.
"""
import math

from civic import edges, wall
from city_landmarks import lathe, slab_y, solid
from urban import COLORS, linear

# Art bible section 2: Portland stone scaled in linear light as on Admiralty Arch (0.78), its reveal at the cavity's 0.88, the
# bible's slate and lead, and the district glass.
SWATCHES = {
    "court-stone": "d3c6af", "court-reveal": "c6b9a3", "court-granite": "8c8783", "court-slate": "897f80",
    "court-lead": "b0aeb7", "court-glass": "324b60", "court-door": "3a2e2a",
}
STONE, REVEAL, GRANITE, SLATE, LEAD, GLASS, DOOR = SWATCHES

# Storeys (m OD): glass bottom and top of each floor, and whether it has a transom.
FLOORS = [(6.35, 9.75, True), (10.85, 14.75, True), (15.75, 18.95, False)]
PITCH = 4.4


def seg(x, a, spring, rise, n):
    """A segmental arc of half-chord a and the given rise over (x, spring), right springing to left."""
    if rise <= 1e-3:
        return [(x + a, spring), (x - a, spring)]
    r = (a * a + rise * rise) / (2 * rise)
    zc, th = spring + rise - r, math.asin(min(1, a / r))
    return [(x + r * math.sin(th - 2 * th * i / n), zc + r * math.cos(th - 2 * th * i / n)) for i in range(n + 1)]


def outline(x, z, w, spring, top, d, n):
    a = w / 2 - d
    if spring >= top:   # square-headed
        return [(x - a, z + d), (x + a, z + d), (x + a, top - d), (x - a, top - d)]
    return [(x - a, z + d), (x + a, z + d)] + seg(x, a, spring, top - d - spring, n)


def opening(m, x, z, w, spring, top, inner=REVEAL, glazed=True, reveal=0.42, t=0.3, n=6):
    """A segmental (or square-headed, spring == top) opening in the wall plane y=0: a stone frame proud by `reveal`, its reveal
    returning to a recessed face, and the glass set back in it."""
    ring = lambda d, y: [(u, y, v) for u, v in outline(x, z, w, spring, top, d, n)]
    k = len(ring(0, 0))
    solid(m, [ring(0, 0.09), ring(0, -reveal), ring(t, -reveal), ring(t, -0.04)], [STONE] * (1 + 3 * k) + [inner])
    if glazed:
        solid(m, [ring(t + 0.01, -0.1), ring(t + 0.01, 0.0)], GLASS, True)


def arc_z(x, a, spring, rise):
    r = (a * a + rise * rise) / (2 * rise)
    return spring + rise - r + math.sqrt(max(0, r * r - x * x))


def lights(m, x, z, w, spring, top, mullions, transoms, t=0.3):
    """Stone mullions and transoms inside an opening's reveal."""
    a, rise = w / 2 - t, top - t - spring
    for j in range(mullions):
        u = x + (j + 1 - (mullions + 1) / 2) * 2 * a / (mullions + 1)
        h = (top - t if spring >= top else arc_z(u - x, a, spring, rise)) + 0.05
        m.box(u, -0.17, z + t - 0.04, 0.15, 0.25, h - z - t + 0.04, STONE)
    for j in range(transoms):
        m.box(x, -0.15, z + t + (spring - z - t) * (j + 1) / (transoms + 1), 2 * a + 0.08, 0.2, 0.14, STONE)


def inset(pts, d):
    """A convex counter-clockwise outline moved d inward."""
    lines = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L
        lines.append(((x1 + nx * d, y1 + ny * d), ((x2 - x1) / L, (y2 - y1) / L)))
    out = []
    for (p, u), (q, v) in zip(lines[-1:] + lines[:-1], lines):
        den = u[0] * v[1] - u[1] * v[0]
        s = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
        out.append((p[0] + u[0] * s, p[1] + u[1] * s))
    return out


def window(m, x, gw, dz, hood):
    """A three-light mullioned window per floor between two piers, the glass recessed behind the piers and string courses."""
    for i, (b, t, transom) in enumerate(FLOORS):
        b, t = b + dz, t + dz
        m.box(x, -0.005, b, gw, 0.11, t - b, GLASS, sheen=True)
        for s in (-1, 1):
            m.box(x + s * gw / 6, -0.11, b + 0.03, 0.15, 0.18, t - b - 0.06, STONE)
        if transom:
            m.box(x, -0.1, b + (t - b) * 0.64, gw + 0.36, 0.17, 0.13, STONE)
        if hood and i == 1:
            m.box(x, -0.36, t - 0.04, gw + 0.42, 0.14, 0.19, STONE)


def dormer(m, x, dw, dz):
    """A flamboyant gabled dormer on the attic: stone frame, two-light window, gable, finial and a slate saddle into the roof."""
    gw = dw - 1.0
    z0, z1 = 20.45 + dz, 24.95 + dz
    for s in (-1, 1):
        m.box(x + s * (gw / 2 + 0.22), 0.49, z0 + 0.75, 0.52, 2.18, z1 - z0 - 1.4, STONE)
    m.box(x, 0.49, z0, dw, 2.22, 0.8, STONE)
    m.box(x, 0.49, z1 - 0.7, dw, 2.22, 0.7, STONE)
    m.box(x, -0.28, z0 + 0.7, gw + 0.1, 0.16, z1 - z0 - 1.3, GLASS, sheen=True)
    m.box(x, -0.38, z0 + 0.72, 0.14, 0.18, z1 - z0 - 1.34, STONE)
    apex = z1 + 0.7 * dw
    slab_y(m, [(x - dw / 2 - 0.12, z1 - 0.06), (x + dw / 2 + 0.12, z1 - 0.06), (x, apex)], -0.66, -0.18, STONE)
    slab_y(m, [(x - dw / 2 + 0.1, z1 - 0.1), (x + dw / 2 - 0.1, z1 - 0.1), (x, apex - 0.17)], -0.25, 3.8, SLATE)
    lathe(m, x, -0.3, [(apex - 0.35, 0.2), (apex + 0.45, 0.15), (apex + 1.15, 0.03)], STONE, 4)
    for s in (-1, 1):
        lathe(m, x + s * (dw / 2 - 0.05), -0.38, [(z1 - 0.2, 0.2), (z1 + 0.5, 0.19), (z1 + 1.25, 0.03)], STONE, 4)


def elevation(m, i, w, front):
    """Bands, buttress piers, windows, attic tracery and dormers along one wall; front is the Parliament Square elevation."""
    dz = 0.011 * i
    rear = i == 2
    # Long courses, each closed to 3 cm of the corner: granite plinth, string courses, frieze, cornice, attic, coping.
    for k, (z0, z1, y, color) in enumerate([(2.3, 6.05, -0.42, GRANITE), (9.65, 10.95, -0.3, STONE),
                                            (14.65, 15.85, -0.3, STONE), (18.85, 20.05, -0.34, STONE),
                                            (20.0, 20.55, -0.66, STONE), (20.5, 23.65, -0.3, STONE),
                                            (23.6, 23.85, -0.4, STONE)]):
        back = 0.6 + 0.03 * k   # no two courses share a hidden back face
        m.box(0, (y + back) / 2, z0 + dz, w + 2 * (-y) - 0.06, back - y, z1 - z0, color)
    m.box(0, -0.5, 5.95 + dz, w - 0.06, 0.2, 0.22, GRANITE)   # the plinth's weathered top
    half = w / 2 - 0.8
    ranges = [(-half, -7.1), (7.1, half)] if front else [(-half, half)]
    for x0, x1 in ranges:
        n = max(1, round((x1 - x0) / PITCH))
        pitch = (x1 - x0) / n
        for j in range(n + 1):
            x = x0 + j * pitch
            m.box(x, -0.2, 6.0 + dz, 0.95, 0.84, 4.9, STONE)          # buttress, set off above the ground floor
            m.box(x, -0.15, 10.8 + dz, 0.8, 0.7, 13.4, STONE)
            if not rear:
                m.box(x, -0.42, 15.2 + dz, 0.3, 0.2, 0.9, STONE)       # gableted weathering on the face
            lathe(m, x, -0.15, [(24.15 + dz, 0.33), (24.6 + dz, 0.33), (24.75 + dz, 0.4), (25.0 + dz, 0.4),
                                (26.6 + dz, 0.04)], STONE, 4)
        for j in range(n):
            x = x0 + (j + 0.5) * pitch
            gw = pitch - 1.1
            window(m, x, gw, dz, not rear)
            if rear:
                continue
            if j % 2 == 1:
                dormer(m, x, min(3.3, pitch - 1.1), dz)
                continue
            for u in (-1, 0, 1):                                        # blind panel tracery on the attic
                m.box(x + u * gw / 3, -0.36, 20.6 + dz, 0.12, 0.14, 2.8, STONE)
            m.box(x, -0.34, 22.85 + dz, gw, 0.14, 0.12, STONE)


def portal_front(m):
    """The centrepiece in the front's frame: portal, frieze, bay-turrets with statues, the big window and the openwork parapet."""
    m.box(0, 0.65, 2.35, 11.2, 3.7, 19.8, STONE)                       # front face at y -1.2, top 22.15
    m.box(0, -1.32, 2.4, 11.4, 0.3, 2.3, GRANITE)                      # plinth
    start = len(m.verts)
    opening(m, 0, 4.6, 4.6, 8.1, 9.45, DOOR, False, 0.55, 0.36)          # the deep-set portal
    m.box(0, -0.2, 4.65, 3.5, 0.3, 3.35, DOOR)                           # its doors
    opening(m, 0, 12.0, 5.2, 16.9, 18.25, reveal=0.4)                   # the big segmental window
    lights(m, 0, 12.0, 5.2, 16.9, 18.25, 3, 2)
    m.verts[start:] = [(x, y - 1.2, z) for x, y, z in m.verts[start:]]
    # The figured frieze over the entrance and round the turrets: a band of figures in relief.
    m.box(0, -1.35, 10.0, 11.2, 0.4, 1.75, STONE)
    for k in range(23):
        x = -5.06 + k * 0.46
        m.box(x, -1.6, 10.12, 0.26, 0.14, 1.05 + 0.3 * ((k * 7) % 5) / 4, REVEAL if k % 2 else STONE)
        m.box(x, -1.62, 11.12 + 0.3 * ((k * 7) % 5) / 4, 0.16, 0.12, 0.2, STONE)   # heads
    m.box(0, -1.4, 22.1, 11.4, 0.5, 0.25, STONE)                       # openwork parapet on the centre
    for k in range(20):
        m.box(-5.23 + k * 0.55, -1.4, 22.3, 0.16, 0.3, 1.35, STONE)
    m.box(0, -1.4, 23.6, 11.6, 0.42, 0.24, STONE)
    for s in (-1, 1):
        xt, yt = s * 5.6, -0.3
        lathe(m, xt, yt, [(2.38, 1.52), (5.9, 1.52), (6.1, 1.4), (23.9, 1.4)], STONE, 8)
        lathe(m, xt, yt, [(2.42, 1.6), (5.85, 1.6)], GRANITE, 8)
        lathe(m, xt, yt, [(9.98, 1.55), (11.77, 1.55)], STONE, 8)        # the frieze carried round
        lathe(m, xt, yt, [(23.85, 1.6), (24.3, 1.75), (24.5, 1.75)], STONE, 8)
        lathe(m, xt, yt, [(24.45, 1.15), (26.2, 1.15), (26.35, 1.3)], STONE, 8)
        lathe(m, xt, yt, [(26.3, 1.3), (29.0, 0.06)], LEAD, 8)
        fy = yt - 1.4 * math.cos(math.pi / 8)                           # the turret's front flat
        for b, t in ((6.6, 9.6), (12.3, 14.9), (20.1, 22.9)):
            m.box(xt, fy - 0.03, b, 0.5, 0.2, t - b, GLASS, sheen=True)
            for u in (-1, 1):
                m.box(xt + u * 0.34, fy - 0.14, b - 0.05, 0.18, 0.4, t - b + 0.1, STONE)
        # a statue under a canopy, on a corbel
        m.box(xt, fy + 0.02, 15.75, 0.82, 0.3, 3.05, DOOR)
        m.box(xt, fy - 0.17, 15.7, 0.6, 0.45, 0.32, STONE)
        lathe(m, xt, fy - 0.2, [(16.0, 0.2), (17.2, 0.17), (17.45, 0.12)], STONE, 6)
        lathe(m, xt, fy - 0.2, [(17.42, 0.1), (17.55, 0.12), (17.75, 0.08)], STONE, 6)
        lathe(m, xt, fy - 0.27, [(18.55, 0.48), (18.85, 0.48), (20.1, 0.04)], STONE, 4)
        for k in (-1, 1):
            m.box(xt + k * 0.2, fy - 0.16, 10.12, 0.26, 0.14, 1.3, REVEAL)


def tower(m):
    """The tower behind the entrance, in the front's frame: 8.6 m square, segmental belfry windows, pierced parapet, corner turrets."""
    cx, cy, h = 0.0, 6.4, 4.3
    m.box(cx, cy, 20.3, 2 * h, 2 * h, 15.8, STONE)
    corners = [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
    for k, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        dz = 0.013 * k   # the faces' courses overlap at the corners
        with wall(m, a, b):
            opening(m, 0, 27.2, 3.7, 32.0, 33.4, reveal=0.45)
            lights(m, 0, 27.2, 3.7, 32.0, 33.4, 1, 1)
            opening(m, 0, 23.4, 1.7, 25.7, 25.7, reveal=0.3, t=0.22)
            lights(m, 0, 23.4, 1.7, 25.7, 25.7, 1, 0, 0.22)
            m.box(0, -0.22, 35.6 + dz, 2 * h + 0.7, 1.1, 0.65, STONE)     # cornice
            m.box(0, -0.2, 26.5 + dz, 2 * h - 0.2, 0.5, 0.35, STONE)
            m.box(0, 0.12, 37.45 + dz, 2 * h - 0.6, 0.5, 0.25, STONE)     # pierced parapet: rail on posts
            for j in range(13):
                m.box((j - 6) * 0.6, 0.12, 36.2 + dz, 0.16, 0.34, 1.3, STONE)
    for x, y in corners:
        m.box(x, y, 21.9, 1.3, 1.3, 12.0, STONE)
        lathe(m, x, y, [(33.8, 0.95), (37.85, 0.95), (38.05, 1.12), (38.3, 1.12)], STONE, 8)
        lathe(m, x, y, [(38.25, 0.9), (40.6, 0.06)], LEAD, 8)
    m.rectangular(cx, cy, [(36.05, 7.6, 7.6), (37.6, 3.6, 3.6)], LEAD)


def supreme_court(m, p):
    for name, hexcode in SWATCHES.items():
        COLORS[name] = tuple(linear(int(hexcode[i:i + 2], 16) / 255) for i in (0, 2, 4))
    # district_landmarks' prism is all that is here: its walls show only in the window reveals.
    m.finishes[:] = [(REVEAL, False)] * len(m.finishes)
    pts = p["outline"]
    for i, (a, b) in edges(pts):
        with wall(m, a, b) as w:
            elevation(m, i, w, i == 0)
            if i == 0:
                portal_front(m)
                tower(m)
    solid(m, [[(x, y, 22.95) for x, y in inset(pts, 0.75)], [(x, y, 26.4) for x, y in inset(pts, 3.9)]], SLATE)
