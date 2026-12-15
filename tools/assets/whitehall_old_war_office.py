"""The Old War Office, Whitehall (William Young, 1898-1906; Historic England 1224143, Grade II*).

Portland stone on the mapped trapezoid (districts.json, OSM 78616), its four corners bowed into pavilions under two-tier domed
cupolas. A rusticated ground floor and mezzanine on a basement plinth; two main storeys under a giant order (engaged Ionic columns
on the centre blocks, pilasters elsewhere) with alternating triangular and segmental pediments; a full entablature, an attic, a
balustrade and segmental pediments carrying figure groups; slate mansards with dormers and lead flats. The Whitehall entrance has a
portico of four rusticated Doric columns with the royal arms on its parapet. Every window is a recessed opening whose glass is the
Heritage Window finish, so it takes the rich glass class and the night lights. Built by district_landmarks.py (the bespoke dict).
"""
import math

from civic import bars, opening, wall
from city_landmarks import prism, rod, slab_y
from urban import COLORS, linear

# Art bible section 2: Portland stone (with a shade and a plinth tone), slate, lead (domes), gilt. Glass is the shared "glass".
OWN = {"wo-stone": "e3d5bb", "wo-shade": "cdbfa5", "wo-base": "c4b69c", "wo-slate": "897f80", "wo-lead": "b0aeb7",
       "wo-gilt": "d9a52a"}
STONE, SHADE, BASE, SLATE, LEAD, GILT = OWN
BOW = (6.8, 6.8, 6.8, 7.2)        # corner pavilion radii: NW, SW, SE, NE
CENTRE = {0: 9, 1: 7, 3: 7}       # bays under the giant columns on Whitehall, Horse Guards Avenue and Whitehall Place


def _meet(p, d, q, e):
    """Where the line p + s d meets q + u e."""
    s = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / (d[0] * e[1] - d[1] * e[0])
    return (p[0] + s * d[0], p[1] + s * d[1])


def _unit(a, b):
    w = math.dist(a, b)
    return ((b[0] - a[0]) / w, (b[1] - a[1]) / w)


def quad(outline):
    """The site as four sides: the short north-east chamfer is replaced by the corner its neighbours meet at (the bow rounds it)."""
    a, b, c, d, e = outline
    return [a, b, c, _meet(c, _unit(c, d), a, _unit(a, e))]


def rounded(q):
    """The wall line: the quad with each corner bowed. Returns ring, segments (a, b, side or None, corner) and the bows' centres."""
    ring, segs, centres = [], [], []
    n = len(q)
    for i, v in enumerate(q):
        din, dout = _unit(q[i - 1], v), _unit(v, q[(i + 1) % n])
        theta = math.acos(max(-1, min(1, -(din[0] * dout[0] + din[1] * dout[1]))))
        r = BOW[i]
        t = r / math.tan(theta / 2)
        bis = _unit((0, 0), (dout[0] - din[0], dout[1] - din[1]))
        c = (v[0] + bis[0] * r / math.sin(theta / 2), v[1] + bis[1] * r / math.sin(theta / 2))
        a = (v[0] - din[0] * t, v[1] - din[1] * t)
        a0 = math.atan2(a[1] - c[1], a[0] - c[0])
        sweep = math.pi - theta
        k = max(2, round(r * sweep / 3.0))
        pts = [(c[0] + r * math.cos(a0 + sweep * j / k), c[1] + r * math.sin(a0 + sweep * j / k)) for j in range(k + 1)]
        centres.append(c)
        ring.extend(pts)
        segs.extend((pts[s], pts[s + 1], None, i) for s in range(k))
        segs.append((pts[-1], None, i, i))  # the straight side from this bow to the next; its end is the next bow's start
    segs = [(a, b or ring[(ring.index(a) + 1) % len(ring)], side, i) for a, b, side, i in segs]
    return ring, segs, centres


def offset(ring, d):
    """A convex anticlockwise ring moved out by d (mitred)."""
    out = []
    for i, v in enumerate(ring):
        p, q = ring[i - 1], ring[(i + 1) % len(ring)]
        a, b = _unit(p, v), _unit(v, q)
        n1, n2 = (a[1], -a[0]), (b[1], -b[0])
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((v[0] + k * (n1[0] + n2[0]), v[1] + k * (n1[1] + n2[1])))
    return out


def inset(q, d):
    """A convex anticlockwise quad moved in by d, side by side."""
    lines = []
    for i, a in enumerate(q):
        u = _unit(a, q[(i + 1) % len(q)])
        lines.append(((a[0] - u[1] * d, a[1] + u[0] * d), u))
    return [_meet(*lines[i - 1], *lines[i]) for i in range(len(q))]


def inside(pt, poly, tol=0.05):
    """True if pt is within poly (anticlockwise) or within tol of it."""
    return all((b[0] - a[0]) * (pt[1] - a[1]) - (b[1] - a[1]) * (pt[0] - a[0]) >= -tol * math.dist(a, b)
               for a, b in zip(poly, poly[1:] + poly[:1]))


def band(m, ring, d, z0, z1, color, hollow=0.0):
    """A course run round the whole building, one closed solid, so bows and corners meet without seams. Below the roof its caps
    lie inside the walls; a hollow one (a ring reaching `hollow` metres into the wall) is for the parapet, over the lead flats and the mansards."""
    r = offset(ring, d)
    if not hollow:
        m.profile([[(x, y, z0) for x, y in r], [(x, y, z1) for x, y in r]], color)
        return
    s = offset(ring, -hollow)
    n = len(r)
    verts = [(x, y, z) for z in (z0, z1) for x, y in r] + [(x, y, z) for z in (z0, z1) for x, y in s]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, n + j, n + i),                       # outside
                  (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j),   # inside
                  (n + i, n + j, 3 * n + j, 3 * n + i),       # top
                  (i, 2 * n + i, 2 * n + j, j)]               # bottom
    m.add(verts, faces, color)


def window(m, x, y, z, w, h, arch=0, trim=STONE, reveal=0.3):
    """A stone surround with the glass set back in its reveal; the glass is the Heritage Window finish (glazing, night lights)."""
    opening(m, x, y, z, w, h, "glass", arch, trim, reveal)
    m.finishes[-1] = ("glass", True)


def segmental(x, z, w, rise, n=6):
    """An x-z section: a level base and a shallow arc over it, anticlockwise."""
    r = (w * w / 4 + rise * rise) / (2 * rise)
    half = math.asin(w / 2 / r)
    top = [(x + r * math.sin(half - 2 * half * i / n), z + rise - r + r * math.cos(half - 2 * half * i / n)) for i in range(n + 1)]
    return [(x - w / 2, z - 0.01), (x + w / 2, z - 0.01)] + top


def balusters(m, x, w, z, y=-0.12, step=1.45):
    n = max(1, int(w / step))
    for j in range(n):
        m.box(x + (j + 0.5 - n / 2) * w / n, y, z + 0.25, 0.2, 0.2, 0.8, STONE)


def group(m, x, z):
    """A figure group on a pediment (Alfred Drury's sculpture): two seated figures and a standing one, angular drapery."""
    m.box(x, -0.12, z - 0.2, 3.4, 1.5, 0.75, SHADE)
    for s in (-1, 1):
        m.lathe(x + s * 0.95, -0.15, [(z + 0.4, 0.62), (z + 1.0, 0.56), (z + 1.55, 0.38), (z + 2.0, 0.27)], STONE, 7)
        m.lathe(x + s * 0.95, -0.17, [(z + 1.92, 0.14), (z + 2.15, 0.2), (z + 2.42, 0.08)], STONE, 6)
        rod(m, (x + s * 1.2, -0.2, z + 1.75), (x + s * 1.5, -0.5, z + 1.05), 0.13, STONE, 4)
        m.box(x + s * 0.95, -0.55, z + 0.5, 0.85, 0.7, 0.36, SHADE)
    m.lathe(x, -0.05, [(z + 0.4, 0.42), (z + 2.2, 0.36), (z + 2.9, 0.24), (z + 3.1, 0.17)], STONE, 7)
    m.lathe(x, -0.06, [(z + 3.0, 0.13), (z + 3.25, 0.19), (z + 3.5, 0.07)], STONE, 6)
    rod(m, (x + 0.15, -0.05, z + 2.75), (x + 0.35, -0.15, z + 4.1), 0.07, STONE, 4)


def column(m, x, y, z0, z1, r, rusticated=False):
    if rusticated:
        n = 7
        lv = [(z0, r * 1.3), (z0 + 0.4, r * 1.3)]
        for i in range(n):
            a = z0 + 0.4 + (z1 - z0 - 0.75) * i / n
            b = z0 + 0.4 + (z1 - z0 - 0.75) * (i + 1) / n
            lv += [(a + 0.06, r * 1.12), (b - 0.06, r * 1.12), (b, r)]
        lv += [(z1 - 0.3, r * 1.25), (z1, r * 1.25)]
    else:
        lv = [(z0, r * 1.35), (z0 + 0.32, r * 1.35), (z0 + 0.5, r), (z1 - 0.62, r * 0.86), (z1 - 0.5, r * 1.05),
              (z1 - 0.28, r * 1.05)]
    m.lathe(x, y, lv, STONE, 10)
    m.box(x, y, z1 - 0.32, r * 2.9, r * 2.3, 0.36, STONE)   # Ionic volutes / Doric abacus


def facade(m, w, side, p):
    """One straight elevation in wall coordinates (outward is -Y)."""
    g, t = p["ground"], p["eaves"]
    rich = side != 2   # the east side faces the narrow Whitehall Court: no glazing bars or alternating pediments
    n = max(1, round(w / 4.45))
    if side in CENTRE and n % 2 == 0:
        n += 1
    pitch = w / n
    lo = n // 2 - CENTRE.get(side, 0) // 2
    hi = lo + CENTRE.get(side, 0)
    for k in range(n):
        x = (k - (n - 1) / 2) * pitch
        door = side in (0, 1) and k == n // 2
        portico = side == 0 and abs(x) < 6.6
        if door:
            top = g + 0.96 + (4.9 if side == 0 else 4.4)
            opening(m, x, 0, g + 0.96, 2.6, top - g - 0.96, "black", 4, STONE, 0.36)
            if side:
                m.box(x, -0.55, g - 0.36, 3.4, 1.3, 1.28, BASE)    # the step up to the door
        else:
            top = g + 5.45
            window(m, x, 0, g + 1.45, 2.0, 4.0, 3)
        m.box(x, -0.32, top - 0.5, 0.55, 0.62, 0.78, SHADE)   # keystone
        if not portico:
            window(m, x, 0, g + 6.3, 1.7, 1.75, 0, SHADE, 0.2)
        # First floor: sill, window, entablature slab and a pediment, triangular and segmental by turns.
        z = g + 10.05
        m.box(x, -0.2, z - 0.24, 2.7, 0.56, 0.26, STONE)
        window(m, x, 0, z, 2.0, 3.45)
        if rich:
            bars(m, x, 0, z, 2.0, 3.45, STONE)
        m.box(x, -0.17, z + 3.52, 2.75, 0.5, 0.3, STONE)
        if rich and k % 2:
            slab_y(m, segmental(x, z + 3.82, 2.95, 0.62), -0.38, 0.07, STONE)
        elif rich:
            slab_y(m, [(x - 1.48, z + 3.81), (x + 1.48, z + 3.81), (x, z + 4.55)], -0.38, 0.07, STONE)
        # Second floor and attic.
        z = g + 15.1
        m.box(x, -0.2, z - 0.22, 2.5, 0.5, 0.24, STONE)
        window(m, x, 0, z, 1.9, 2.75)
        m.box(x, -0.28, z + 2.45, 0.45, 0.6, 0.62, SHADE)
        window(m, x, 0, g + 21.55, 1.55, 2.0, 0, STONE, 0.22)
        balusters(m, x, pitch - 0.7, t + 0.01, -0.12, 1.4)
    # Piers on the bay lines: engaged giant columns on the centre blocks, pilasters elsewhere; dies on the balustrade above.
    for k in range(n + 1):
        x = max(-w / 2 + 0.75, min(w / 2 - 0.75, (k - n / 2) * pitch))
        if lo < k < hi or (side in CENTRE and k in (lo, hi)):
            column(m, x, -0.44, g + 8.95, g + 18.55, 0.52)
            m.box(x, -0.5, g + 18.4, 1.55, 1.2, 1.95, STONE)        # entablature broken forward over the column
        else:
            m.box(x, -0.13, g + 8.95, 0.95, 0.38, 9.55, STONE)
            m.box(x, -0.21, g + 18.05, 1.25, 0.6, 0.52, SHADE)
        m.box(x, -0.12, g + 20.65, 0.8, 0.34, 4.22, STONE)          # attic pilaster
        m.box(x, -0.12, t - 0.12, 0.6, 0.64, 1.42, STONE)            # balustrade die
        if rich and k % 2 == 0:
            m.lathe(x, -0.12, [(t + 1.28, 0.2), (t + 1.62, 0.22), (t + 1.9, 0.06)], STONE, 6)   # finial urn
    if side in CENTRE:
        # Segmental pediments over the attic at each end of the centre block, carrying the figure groups.
        for s in (-1, 1):
            x = s * (hi - lo) * pitch / 2
            slab_y(m, segmental(x, t - 0.2, 6.6, 1.35, 8), -0.58, 0.45, STONE)
            m.box(x, -0.22, t - 0.15, 6.9, 0.9, 0.4, SHADE)
            group(m, x, t + 1.0)
    if side == 0:
        portico_front(m, g)


def portico_front(m, g):
    """Four rusticated Doric columns, the entablature, a balustraded parapet and the royal arms."""
    for j, top in enumerate((0.32, 0.62, 0.92)):
        d = 4.5 - j * 0.6
        m.box(0, 0.2 + j * 0.03 - d / 2, g - 0.36 - j * 0.03, 13.6 - j * 0.6, d, top + 0.36 + j * 0.03, BASE)
    for x in (-4.85, -1.62, 1.62, 4.85):
        column(m, x, -2.3, g + 0.9, g + 7.75, 0.6, True)
    m.box(0, -1.5, g + 7.62, 12.4, 3.5, 1.2, STONE)
    m.box(0, -1.58, g + 8.72, 12.9, 3.82, 0.3, SHADE)
    m.box(0, -2.95, g + 9.0, 12.2, 0.46, 0.28, STONE)
    m.box(0, -2.95, g + 9.95, 12.2, 0.5, 0.22, STONE)
    for j in range(16):
        m.box((j - 7.5) * 0.76, -2.95, g + 9.1, 0.2, 0.2, 0.92, STONE)
    for x in (-6.0, 0.0, 6.0):
        m.box(x, -2.95, g + 8.95, 0.62, 0.6, 1.3, STONE)
    # The royal arms: shield, crown, lion and unicorn, in Portland and gilt.
    m.box(0, -3.25, g + 10.15, 1.35, 0.32, 1.6, STONE)
    m.box(0, -3.35, g + 10.4, 1.0, 0.2, 1.15, GILT)
    m.lathe(0, -3.2, [(g + 11.7, 0.35), (g + 12.15, 0.42), (g + 12.4, 0.12)], GILT, 8)
    for s in (-1, 1):
        m.box(s * 1.05, -3.1, g + 10.15, 0.62, 0.7, 1.15, STONE)
        m.lathe(s * 1.08, -3.15, [(g + 11.25, 0.2), (g + 11.5, 0.24), (g + 11.75, 0.1)], STONE, 6)


def bow(m, w, p):
    """One facet of a bowed corner pavilion: a window to each storey."""
    g, t = p["ground"], p["eaves"]
    window(m, 0, 0, g + 1.45, 1.45, 3.7, 2)
    window(m, 0, 0, g + 6.3, 1.3, 1.75, 0, SHADE, 0.2)
    m.box(0, -0.2, g + 9.8, 1.9, 0.56, 0.24, STONE)
    window(m, 0, 0, g + 10.05, 1.45, 3.45)
    slab_y(m, segmental(0, g + 13.85, 2.2, 0.45, 4), -0.36, 0.08, STONE)
    window(m, 0, 0, g + 15.1, 1.4, 2.75)
    window(m, 0, 0, g + 21.55, 1.2, 2.0, 0, STONE, 0.22)
    balusters(m, 0, w - 0.7, t + 0.01, -0.12, 1.4)


def cupola(m, c, t, rd):
    """A two-tier domed cupola on a corner: windowed drum, lead dome, colonnaded lantern, lead cap and gilt finial."""
    x, y = c
    sides = 16
    m.lathe(x, y, [(t - 0.4, rd), (t + 5.9, rd)], STONE, sides)
    m.lathe(x, y, [(t - 0.33, rd + 0.32), (t + 0.5, rd + 0.32)], SHADE, sides)
    m.lathe(x, y, [(t + 5.6, rd + 0.45), (t + 6.25, rd + 0.62)], STONE, sides)
    for k in range(0, sides, 2):
        a0, a1 = k * math.tau / sides, (k + 1) * math.tau / sides
        with wall(m, (x + rd * math.cos(a0), y + rd * math.sin(a0)), (x + rd * math.cos(a1), y + rd * math.sin(a1))):
            window(m, 0, 0, t + 1.6, 1.15, 2.9, 2, STONE, 0.24)
    for k in range(1, sides, 2):
        a = (k + 0.5) * math.tau / sides
        m.lathe(x + (rd + 0.12) * math.cos(a), y + (rd + 0.12) * math.sin(a), [(t + 0.4, 0.38), (t + 5.7, 0.33)], STONE, 6)
    m.lathe(x, y, [(t + 6.1, rd - 0.1), (t + 7.3, rd - 0.35), (t + 8.6, rd * 0.78), (t + 9.7, rd * 0.55),
                   (t + 10.4, rd * 0.36), (t + 10.7, rd * 0.3)], LEAD, sides)
    lr = rd * 0.36
    m.lathe(x, y, [(t + 10.5, lr - 0.25), (t + 13.0, lr - 0.25)], STONE, 12)
    for k in range(8):
        a = k * math.tau / 8
        m.lathe(x + lr * math.cos(a), y + lr * math.sin(a), [(t + 10.45, 0.2), (t + 12.8, 0.17)], STONE, 5)
    m.lathe(x, y, [(t + 12.75, lr + 0.25), (t + 13.15, lr + 0.32)], STONE, 12)
    m.lathe(x, y, [(t + 13.1, lr), (t + 13.9, lr * 0.85), (t + 14.7, lr * 0.5), (t + 15.2, 0.3)], LEAD, 12)
    m.lathe(x, y, [(t + 15.1, 0.22), (t + 15.7, 0.34), (t + 16.1, 0.12), (t + 17.9, 0.05)], GILT, 6)


def build(m, p):
    for key, value in OWN.items():
        COLORS.setdefault(key, tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4)))
    g, t = p["ground"], p["eaves"]
    outline = p["outline"]
    # district_landmarks.build laid the generic prism first: replace it with the stone plinth on the survey outline.
    assert len(m.faces) == len(outline) + 2, "expected only the generic prism"
    del m.verts[:], m.faces[:], m.finishes[:]
    prism(m, [tuple(v) for v in outline], g - 1.8, g + 0.2, BASE)
    q = quad([tuple(v) for v in outline])
    ring, segs, centres = rounded(q)
    assert all(inside(v, [tuple(v) for v in outline]) for v in ring), "a bow leaves the footprint"
    body = [[(x, y, z) for x, y in ring] for z in (g + 0.21, t - 0.05)]
    m.profile(body, [STONE] * (len(ring) + 1) + [LEAD])
    # Continuous courses: the plinth, the channelled rustication of the ground floor and mezzanine, the string course, the
    # entablature (architrave, frieze, bed mould, corona), the attic sill, the top cornice, the balustrade's plinth and rail.
    band(m, ring, 0.2, g - 0.3, g + 0.95, BASE)
    for j in range(12):
        band(m, ring, 0.04, g + 1.02 + j * 0.62, g + 1.52 + j * 0.62, SHADE)
    band(m, ring, 0.5, g + 8.55, g + 9.0, STONE)
    band(m, ring, 0.34, g + 8.4, g + 8.62, SHADE)
    band(m, ring, 0.33, g + 18.55, g + 19.15, STONE)
    band(m, ring, 0.58, g + 19.85, g + 20.27, SHADE)
    band(m, ring, 0.92, g + 20.22, g + 20.7, STONE)
    band(m, ring, 0.18, g + 20.6, g + 21.25, SHADE)
    band(m, ring, 0.65, t - 0.5, t + 0.0, STONE, 0.15)
    band(m, ring, 0.37, t - 0.1, t + 0.3, STONE, 0.21)
    band(m, ring, 0.40, t + 1.0, t + 1.24, STONE, 0.27)
    for a, b, side, _ in segs:
        with wall(m, a, b) as w:
            if side is None:
                bow(m, w, p)
            else:
                facade(m, w, side, p)
    # Slate mansards with lead flats, dormers and chimney stacks.
    base, top = inset(q, 4.6), inset(q, 9.6)
    m.profile([[(x, y, t - 0.3) for x, y in base], [(x, y, t + 4.4) for x, y in top]], [LEAD] + [SLATE] * 4 + [LEAD])
    for i in range(4):
        a, b = base[i], base[(i + 1) % 4]
        with wall(m, a, b) as w:
            n = int((w - 16) / 8.5)
            for k in range(n):
                x = (k - (n - 1) / 2) * (w - 16) / max(1, n - 1) if n > 1 else 0
                m.box(x, 1.7, t - 0.36, 1.7, 2.4, 2.81, STONE)
                m.rectangular(x, 1.7, [(t + 2.4, 1.95, 2.6), (t + 3.0, 0.4, 2.6)], LEAD)
                window(m, x, 0.5, t + 0.55, 0.95, 1.55, 0, STONE, 0.12)
            for x in (-w * 0.3, w * 0.3):
                m.box(x, 7.2, t + 2.5, 3.6, 1.3, 5.2, STONE)
                m.box(x, 7.2, t + 7.6, 3.9, 1.55, 0.35, SHADE)
    for c, r in zip(centres, BOW):
        cupola(m, c, t, r - 0.95)
