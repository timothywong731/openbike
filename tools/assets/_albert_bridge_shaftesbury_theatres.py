"""The theatre run on the north side of Shaftesbury Avenue, west to east: the Lyric (Historic England 1264706, C.J. Phipps 1888), the
Apollo (1236173, Lewen Sharp 1901), the Gielgud (1236174, W.G.R. Sprague 1906, the corner to Rupert Street) and the Sondheim (1236175,
the former Queen's, Sprague 1907, its front rebuilt 1958-59 after war damage, the corner to Wardour Street); all grade II. Built by
albert_bridge_landmarks.py.

Survey frames (albert_bridge_survey.json, OSM ways 149173469, 149173453, 149173466, 149173477): x across, +y towards Shaftesbury
Avenue (centreline 7-9 m in front of each front), metres OD; +x points along the avenue towards Piccadilly Circus. Each model fills
its OSM outline, split into a front block (the street range) and the back (auditorium and stage), each at its DSM height; the base
runs under ground_min. Storeys and bay rhythms from the list entries and the photographs (look-only, Wikimedia Commons):
"Lyric Theatre and Apollo Theatre, Shaftesbury Avenue - geograph.org.uk - 7405934", "Lyric Theatre, Shaftesbury Avenue -
geograph.org.uk - 7746457", "Shaftesbury Avenue - Apollo Theatre and Rupert Street.jpg", "Gielgud.jpg", "London Gielgud Theatre
2008.jpg", "London-Sondheim Theatre in 2023.jpg".
- Lyric: red brick and stone, three storeys and an attic, five bays in the window rhythm 3:2:4:2:3, the centre and end bays gabled
  pavilions with arcaded attics and shaped (Flemish) gables, slate mansards with dormers and tall stacks between, a stone arcade on
  the ground floor and the canopy over the foyer entrance in the east pavilion; the fly tower is the DSM top.
- Apollo: Portland stone, three storeys and a tall attic, three bays, the outer two shallow canted pavilions whose attics are short
  round turrets with shallow domes and paired standing figures; the centre a balustraded first-floor loggia; the long iron and glass
  canopy across the ground floor. Its turrets are raised 0.9 m over the DSM top for legibility from the street.
- Gielgud: Portland stone, four storeys, two windows to the avenue, the bowed corner (recessed over the ground floor; arched windows
  with balconettes on the first floor, a giant order through the second and third), the stone return to Rupert Street, cornice and
  balustrade, slate mansard; over the bow the buttressed round tower with its colonnaded drum and stone dome (the DSM top).
- Sondheim: the 1959 rectilinear curtain wall curving round the Wardour Street corner, four storeys of glass and dark granite
  spandrels over the glazed foyer, the canopy round both faces and the thin projecting roof slab; grey brick on Wardour Street
  and brick sides and stage house behind.
The footprints follow OSM, which disagrees with the DSM by 3-4 m across this run (Rupert and Wardour Streets show as open DSM ground
inside the Apollo's and the Sondheim's outlines). No names are lettered (the Lyric's carved name panel is left blank) and no signs or posters are built; the canopies stand 4 m up and
reach at most 3 m over the pavement, 4 m and more clear of the avenue's lane corridor.
"""
import math

from city_landmarks import along_edges, clip, lathe, prism, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"lyric-theatre", "apollo-theatre", "gielgud-theatre", "sondheim-theatre"}
FINISH = {"shaft-red-brick": "c25536", "shaft-back-brick": "9a7a62", "shaft-grey-brick": "5d5a5e", "shaft-granite": "3a3538",
          "shaft-mullion": "2a282c", "shaft-slate": "897f80"}


# ---- geometry helpers ---------------------------------------------------------------------------------------------------------

_JIT = [0]


def _jit(t0):
    """Each part's back pushed a little deeper than the last one's, so no two hidden backs are coplanar."""
    _JIT[0] = _JIT[0] % 29 + 1
    return t0 - .0011 * _JIT[0]


def frame(a, b):
    """(u, t, z) -> (x, y, z): u along a->b from a, t to the right of it (outward on a counter-clockwise outline)."""
    L = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    return lambda u, t, z: (a[0] + dx * u + dy * t, a[1] + dy * u - dx * t, z)


class Face:
    """A wall along a polyline in outline order (outward to the right); s is the distance along it."""

    def __init__(self, pts):
        self.pts = [tuple(p) for p in pts]
        self.cum = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.dist(a, b))
        self.length = self.cum[-1]

    def seg(self, s):
        for i in range(len(self.pts) - 2):
            if s < self.cum[i + 1]:
                return i
        return len(self.pts) - 2

    def point(self, s):
        i = self.seg(s)
        a, b = self.pts[i], self.pts[i + 1]
        u = (s - self.cum[i]) / (self.cum[i + 1] - self.cum[i])
        return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)

    def local(self, s, half):
        """A frame on the wall at s, u along the chord from s - half to s + half (so it sits on a curve, not inside it)."""
        a, b = self.point(s - half), self.point(s + half)
        c = self.point(s)
        L = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        return lambda u, t, z: (c[0] + dx * u + dy * t, c[1] + dy * u - dx * t, z)

    def normal(self, i):
        a, b = self.pts[i], self.pts[i + 1]
        return _normal(a, b)

    def at(self, s, t):
        """The point t out from the wall at s, mitred at the polyline's joints."""
        for j, c in enumerate(self.cum):
            if abs(s - c) < 1e-9 and 0 < j < len(self.pts) - 1:
                n1, n2 = self.normal(j - 1), self.normal(j)
                k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
                p = self.pts[j]
                return (p[0] + t * (n1[0] + n2[0]) / k, p[1] + t * (n1[1] + n2[1]) / k)
        i = self.seg(s)
        x, y = self.point(s)
        n = self.normal(i)
        return (x + n[0] * t, y + n[1] * t)


def fbox(k, F, u0, u1, t0, t1, z0, z1, color, sheen=False):
    t0 = _jit(t0)
    solid(k, [[F(u, t, z) for u, t in ((u0, t0), (u1, t0), (u1, t1), (u0, t1))] for z in (z0, z1)], color, sheen)


def fslab(k, F, section, t0, t1, color, sheen=False):
    """A section in (u, z) on the face, from t0 to t1 out of it."""
    t0 = _jit(t0)
    solid(k, [[F(u, t, z) for u, z in section] for t in (t0, t1)], color, sheen)


def band(k, face, s0, s1, t0, t1, z0, z1, color, sheen=False):
    """A strip along the face from s0 to s1, t0 to t1 out of it: one piece per segment, mitred at the joints, where neighbours
    stand 1.6 mm or more apart (no shared corners, no overlap)."""
    t0 = _jit(t0)
    for i in range(len(face.pts) - 1):
        a, b = max(s0, face.cum[i]), min(s1, face.cum[i + 1])
        if b - a < 1e-6:
            continue
        p, q = face.pts[i], face.pts[i + 1]
        L = math.dist(p, q)
        g = 8e-4 + 1.2e-3 * (_JIT[0] % 7)          # bands sharing a joint keep their mitre faces apart
        d = ((q[0] - p[0]) / L * g, (q[1] - p[1]) / L * g)
        ia = (a == face.cum[i] and i > 0)
        ib = (b == face.cum[i + 1] and i + 2 < len(face.pts))
        mv = lambda pt, sgn: (pt[0] + d[0] * sgn, pt[1] + d[1] * sgn) if sgn else pt
        plan = [mv(face.at(a, t0), ia), mv(face.at(b, t0), -ib), mv(face.at(b, t1), -ib), mv(face.at(a, t1), ia)]
        solid(k, [[(x, y, zz) for x, y in plan] for zz in (z0, z1)], color, sheen)


def offset(pts, d):
    """A counter-clockwise polygon moved out by d (in, d < 0), mitred."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        n1, n2 = _normal(p0, p1), _normal(p1, p2)
        c = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        out.append((p1[0] + d * (n1[0] + n2[0]) / c, p1[1] + d * (n1[1] + n2[1]) / c))
    return out


def _normal(a, b):
    L = math.dist(a, b)
    return ((b[1] - a[1]) / L, -(b[0] - a[0]) / L)


def fillet(a, b, c, d, r, n):
    """The corner where line a->b meets line c->d rounded to radius r: (arc points from tangent to tangent, centre)."""
    u1 = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
    u2 = ((d[0] - c[0]) / math.dist(c, d), (d[1] - c[1]) / math.dist(c, d))
    den = u1[0] * u2[1] - u1[1] * u2[0]
    s = ((c[0] - a[0]) * u2[1] - (c[1] - a[1]) * u2[0]) / den
    P = (a[0] + u1[0] * s, a[1] + u1[1] * s)
    phi = math.acos(max(-1, min(1, u1[0] * u2[0] + u1[1] * u2[1])))
    reach = r * math.tan(phi / 2)
    T1 = (P[0] - u1[0] * reach, P[1] - u1[1] * reach)
    C = (T1[0] - u1[1] * r, T1[1] + u1[0] * r)
    a0 = math.atan2(T1[1] - C[1], T1[0] - C[0])
    return [(C[0] + r * math.cos(a0 + phi * i / n), C[1] + r * math.sin(a0 + phi * i / n)) for i in range(n + 1)], C


def arc(cu, z, ru, rz, a0, a1, n):
    return [(cu + ru * math.cos(a0 + (a1 - a0) * i / n), z + rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def arched(w, z0, zs, n=6):
    """An opening's section: w wide, from z0 up to the springing zs and a round head over it."""
    h = w / 2
    return [(-h, z0), (h, z0)] + arc(0, zs, h, h, 0, math.pi, n)


# ---- facade elements ----------------------------------------------------------------------------------------------------------

def window(k, face, s, z0, z1, w, tw=0.0, frame_color="portland", head=None, sill=True, bars=True, m=1.0):
    """A sash window on the wall at tw: dark glazing in a stone surround; head 'cornice', 'pediment' or 'segment';
    m scales the dressings' reach past the opening (slimmer on brick)."""
    h = w / 2
    F = face.local(s, h + .5)
    fbox(k, F, -h - .16 * m, h + .16 * m, tw - .05, tw + .06, z0 - .14 * m, z1 + .14 * m, frame_color)
    fbox(k, F, -h, h, tw - .05, tw + .1, z0, z1, "window-dark", True)
    if bars:
        fbox(k, F, -.035, .035, tw, tw + .13, z0 + .02, z1 - .02, "white")
        zm = z0 + (z1 - z0) * .55
        fbox(k, F, -h + .02, h - .02, tw, tw + .125, zm - .035, zm + .035, "white")
    if sill:
        fbox(k, F, -h - .26 * m, h + .26 * m, tw - .05, tw + .2, z0 - .3 * m, z0 - .12 * m, frame_color)
    if head in ("cornice", "pediment", "segment"):
        fbox(k, F, -h - .3 * m, h + .3 * m, tw - .05, tw + .24, z1 + .12 * m, z1 + .32 * m, frame_color)
    e, zb = h + .3 * m, z1 + .3 * m
    if head == "pediment":
        fslab(k, F, [(-e, zb), (e, zb), (0, zb + .32 * w)], tw - .05, tw + .2, frame_color)
    elif head == "segment":
        fslab(k, F, [(-e, zb), (e, zb)] + arc(0, zb, e, .22 * w, 0, math.pi, 6)[1:-1],
              tw - .05, tw + .2, frame_color)


def arch_window(k, face, s, z0, zs, w, tw=0.0, frame_color="portland", keystone=True, color="window-dark", sheen=True, m=1.0):
    """A round-headed opening: dark glazing (or a dark recess) in a stone archivolt (m scales its width) with a keystone."""
    h = w / 2
    F = face.local(s, h + .5)
    r = h + .22 * m
    out = [(-r, z0 - .1), (r, z0 - .1)] + arc(0, zs, r, r, 0, math.pi, 6)
    fslab(k, F, out, tw - .05, tw + .07, frame_color)
    fslab(k, F, arched(w, z0, zs), tw - .05, tw + .11, color, sheen)
    if keystone:
        fbox(k, F, -.16, .16, tw - .05, tw + .16, zs + h - .08, zs + h + .34, frame_color)


def oeil(k, face, s, zc, rx, rz, tw=0.0, frame_color="portland"):
    """An oeil-de-boeuf: an oval light in a moulded ring with a keystone."""
    F = face.local(s, rx + .6)
    fslab(k, F, arc(0, zc, rx + .26, rz + .26, 0, math.tau, 12)[:-1], tw - .05, tw + .1, frame_color)
    fslab(k, F, arc(0, zc, rx, rz, 0, math.tau, 12)[:-1], tw - .05, tw + .14, "window-dark", True)
    fbox(k, F, -.15, .15, tw - .05, tw + .18, zc + rz + .05, zc + rz + .42, frame_color)


def balustrade(k, face, s0, s1, t, z, color="portland", h=.95, pitch=.34):
    """A balustrade standing on z with its face at t: plinth, square balusters, a top rail and dies at the ends."""
    band(k, face, s0, s1, t - .3, t, z, z + .16, color)
    band(k, face, s0, s1, t - .32, t + .02, z + h - .14, z + h, color)
    n = max(1, int((s1 - s0) / pitch))
    for i in range(n):
        s = s0 + (s1 - s0) * (i + .5) / n
        F = face.local(s, .1)
        fbox(k, F, -.055, .055, t - .2, t - .09, z + .15, z + h - .13, color)
    for s in (s0 + .2, s1 - .2):
        F = face.local(s, .25)
        fbox(k, F, -.23, .23, t - .36, t + .04, z - .01, z + h + .06, color)


def canopy(k, face, s0, s1, z, reach, t0=0.0, glass="lead", fascia="iron", brackets=3.0):
    """A theatre canopy: a thin roof reaching out over the pavement, a dark fascia round its edge and iron brackets to the wall."""
    band(k, face, s0, s1, t0, reach, z, z + .16, glass, True)
    band(k, face, s0 - .03, s1 + .03, reach - .12, reach + .04, z - .2, z + .42, fascia)
    n = max(1, round((s1 - s0) / brackets))
    for i in range(n + 1):
        s = s0 + .3 + (s1 - s0 - .6) * i / n
        F = face.local(s, .1)
        fslab(k, F, [(-.04, z - .9), (.04, z - .9), (.04, z - .02), (-.04, z - .02)], t0, t0 + .12, fascia)
        fslab(k, F, [(-.035, z - .1), (.035, z - .1), (.035, z + .002), (-.035, z + .002)], t0, reach - .1, fascia)
        k.beam(F(0, t0 + .06, z - .85), F(0, reach * .7, z + .02), .04, fascia, 4)   # the strut up to the canopy's edge


def body(k, pts, z0, z1, wall, coping, windows=None, keep=None):
    """A plain block on a piece of the outline: walls, a coping, and rows of windows on the edges keep picks."""
    prism(k, pts, z0, z1, wall)
    prism(k, offset(pts, .12), z1 - .35, z1 + .12, coping)
    for wz0, wz1 in windows or ():
        along_edges(k, pts, 2.6, .55, .14, .04, wz0, wz1, "window-dark", min_edge=3.0, margin=1.2, keep=keep)


def stack(k, x, y, w, d, z0, z1, color="shaft-red-brick", cap="portland"):
    """A chimney stack with a stone cap and its pots."""
    k.box(x, y, z0, w, d, z1 - z0, color)
    k.box(x, y, z1 - .05, w + .24, d + .24, .25, cap)
    pots = max(2, int(w / .5))
    for i in range(pots):
        k.lathe(x - w / 2 + w * (i + .5) / pots, y, [(z1 + .18, .15), (z1 + .7, .12)], "shaft-back-brick", sides=6)


def figure(k, x, y, z, h, color="portland"):
    """A standing draped figure, faceted: plinth, robe, torso, shoulders, head, one raised arm."""
    k.box(x, y, z - .03, .7, .7, .28, color)
    lathe(k, x, y, [(z + .2, .34), (z + .55 * h, .24), (z + .78 * h, .27), (z + .86 * h, .16)], color, sides=6)
    lathe(k, x, y, [(z + .84 * h, .07), (z + .88 * h, .12), (z + .97 * h, .12), (z + h, .07)], color, sides=6)
    k.beam((x + .18, y, z + .8 * h), (x + .32, y + .05, z + 1.08 * h), .07, color, 4)


def keep_out(cut_y):
    """Edges for windows: every edge but the cut against the front block (an edge running along y = cut_y)."""
    return lambda mid, n: not (abs(mid[1] - cut_y) < .05 and n[1] > .9)


# ---- the Lyric ----------------------------------------------------------------------------------------------------------------

def lyric(p):
    k = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    G, BASE = 21.65, p["ground_min"] - .3
    CUT = 9.5
    front = clip(out, lambda q: q[1] - CUT - .001)   # 1 mm clear of the back: no shared corners
    back = clip(out, lambda q: CUT - q[1])
    z = lambda h: G + h

    body(k, back, BASE, 37.4, "shaft-red-brick", "portland-shade", [(z(5.6), z(7.6)), (z(9.2), z(11.0))], keep_out(CUT))
    k.box(13.0, -5.5, 37.0, 8.2, 6.2, 42.4 - 37.0, "shaft-red-brick")          # the fly tower (DSM 42 m)
    k.box(13.0, -5.5, 42.3, 8.6, 6.6, .22, "portland-shade")

    prism(k, front, BASE, z(12.3), "shaft-red-brick")
    prism(k, offset(front, .22), z(11.35), z(11.75), "portland")                # frieze
    prism(k, offset(front, .5), z(11.75), z(12.35), "portland-shade")           # cornice
    prism(k, offset(front, .1), z(4.55), z(5.05), "portland")                   # first-floor string course
    prism(k, offset(front, .08), z(8.45), z(8.75), "portland")
    solid(k, [[(x, y, z(12.28)) for x, y in offset(front, -.3)], [(x, y, z(16.4)) for x, y in offset(front, -2.4)]],
          "shaft-slate")                                                         # mansard

    face = Face([out[3], out[4], out[5]])
    L = face.length
    unit = L / 14
    bays = [("pav", 0, 3), ("link", 3, 5), ("centre", 5, 9), ("link", 9, 11), ("pav", 11, 14)]
    # ground floor: a stone arcade the length of the front
    band(k, face, 0, L, -.05, .1, BASE + .2, z(4.55), "portland-shade")
    for kind, a, b in bays:
        s0, s1 = a * unit, b * unit
        mid = (s0 + s1) / 2
        if kind == "centre":
            arch_window(k, face, mid, z(0), z(2.6), 2.4, .1, "portland", color="wood-dark", sheen=False)   # the tall exit arch
            for s in (s0 + 1.0, s1 - 1.0):
                arch_window(k, face, s, z(.4), z(2.4), 1.2, .1, "portland")
        else:
            for i in range(b - a):
                s = s0 + unit * (i + .5)
                arch_window(k, face, s, z(0), z(2.3), 1.25, .1, "portland", color="wood-dark", sheen=False)
        if kind == "link":
            for i in range(2):
                s = s0 + unit * (i + .5)
                window(k, face, s, z(5.7), z(7.8), .85, head="pediment", m=.55)
                window(k, face, s, z(9.1), z(10.9), .85, head="cornice", m=.55)
                # dormers in the mansard
                F = face.local(s, 1.2)
                fbox(k, F, -.75, .75, -1.9, -.45, z(12.4), z(14.3), "portland")
                fbox(k, F, -.5, .5, -.48, -.4, z(12.7), z(14.0), "window-dark", True)
                fslab(k, F, [(-.9, z(14.25)), (.9, z(14.25)), (0, z(15.05))], -1.95, -.35, "portland-shade")
            F = face.local((s0 + s1) / 2, 1)
            stack(k, *F(0, -4.0, 0)[:2], 1.5, .8, z(13.0), z(18.6))
            continue
        # pavilions: stepped forward, stone quoins, loggia, windows, arcaded attic, shaped gable, ridge roof behind
        W = s1 - s0
        P = face.local(mid, W / 2)
        fbox(k, P, -W / 2, W / 2, -.4, .3, z(4.6), z(15.0), "shaft-red-brick")
        for side in (-1, 1):
            for j in range(9):
                zz = z(5.05 + j * 1.1)
                wq = .42 if j % 2 else .3
                fbox(k, P, side * W / 2 - (wq if side > 0 else -.02), side * W / 2 + (.02 if side > 0 else wq), .25, .36,
                     zz, zz + .55, "portland")
        n = b - a
        pitch = 1.55 if kind == "centre" else 1.45
        for i in range(n):
            s = mid + (i - (n - 1) / 2) * pitch
            arch_window(k, face, s, z(5.6), z(7.4), .8, .3, "portland", m=.55)
            window(k, face, s, z(9.1), z(11.0), .8, .3, head="cornice", m=.55)
        balustrade(k, face, s0 + .1, s1 - .1, 1.05, z(5.05), "portland", .85)
        fbox(k, P, -W / 2 + .04, W / 2 - .04, .25, 1.1, z(4.95), z(5.08), "portland-shade")           # balcony slab
        # attic: an arcade of lights; the centre's big round-headed light under a blank panel
        fbox(k, P, -W / 2 - .05, W / 2 + .05, .2, .42, z(14.9), z(15.4), "portland-shade")
        if kind == "centre":
            arch_window(k, face, mid, z(12.7), z(13.5), 2.2, .3, "portland", m=.6)
            fbox(k, P, -1.6, 1.6, .25, .36, z(16.2), z(17.0), "portland")                            # the name panel, blank
        else:
            for i in range(3):
                arch_window(k, face, mid + (i - 1) * 1.35, z(12.7), z(13.9), .72, .3, "portland", keystone=False, m=.55)
        gw = W / 2 + .05
        gable = [(-gw, z(15.35)), (gw, z(15.35)), (gw, z(16.0)), (gw - .55, z(16.3)), (gw - .55, z(17.1)), (gw - 1.1, z(17.45)),
                 (1.05, z(18.4)), (1.05, z(18.75)), (0, z(19.4)), (-1.05, z(18.75)), (-1.05, z(18.4)), (-gw + 1.1, z(17.45)),
                 (-gw + .55, z(17.1)), (-gw + .55, z(16.3)), (-gw, z(16.0))]
        fslab(k, P, gable, -.45, .3, "shaft-red-brick")
        cope = [(x + (.12 if x > 1e-6 else -.12 if x < -1e-6 else 0), zz + .12) for x, zz in gable]
        fslab(k, P, cope, -.5, .2, "portland")
        if kind != "centre":
            fbox(k, P, -.9, .9, .25, .34, z(15.8), z(17.0), "portland")
            oeil(k, face, mid, z(16.5), .35, .45, .34)
        lathe(k, *P(0, -.1, 0)[:2], [(z(19.3), .2), (z(19.65), .2), (z(19.7), .12), (z(20.1), .03)], "portland", sides=6)
        for side in (-1, 1):
            lathe(k, *P(side * (gw - .3), -.1, 0)[:2], [(z(15.95), .14), (z(16.55), .06)], "portland", sides=6)
        fslab(k, P, [(-gw + .1, z(15.3)), (gw - .1, z(15.3)), (0, z(19.0))], -4.5, -.4, "shaft-slate")  # ridge roof behind
    canopy(k, face, 11 * unit + .2, L - .2, z(3.7), 2.6)
    return k


# ---- the Apollo ---------------------------------------------------------------------------------------------------------------

def apollo(p):
    k = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    G, BASE = 21.85, p["ground_min"] - .3
    CUT = 8.0
    front = clip(out, lambda q: q[1] - CUT - .001)
    back = clip(out, lambda q: CUT - q[1])
    hall = clip(back, lambda q: q[0] + 7.0)          # the auditorium
    yard = clip(back, lambda q: -7.001 - q[0])         # a low range toward Rupert Street (the DSM sees open ground here)
    z = lambda h: G + h

    body(k, hall, BASE, z(16.0), "shaft-back-brick", "portland-shade", [(z(6.0), z(7.8)), (z(10.0), z(11.6))], keep_out(CUT))
    body(k, yard, BASE, z(4.5), "shaft-back-brick", "portland-shade")

    prism(k, front, BASE, z(16.8), "shaft-back-brick")                           # plain brick to Rupert Street (list entry)
    for wz in ((5.8, 8.0), (9.0, 11.0), (11.7, 13.0)):
        along_edges(k, front, 2.6, .55, .14, .04, z(wz[0]), z(wz[1]), "window-dark", min_edge=3.0, keep=lambda m, n: n[0] < -.5)
    prism(k, offset(front, .55), z(13.75), z(14.35), "portland-shade")        # main entablature
    prism(k, offset(front, .2), z(13.35), z(13.75), "portland")
    prism(k, offset(front, .45), z(16.4), z(16.95), "portland-shade")         # crowning cornice
    prism(k, offset(front, .08), z(4.85), z(5.25), "portland-shade")
    prism(k, offset(front, -1.0), z(16.9), z(17.8), "shaft-slate")

    face = Face([out[3], out[4]])
    L = face.length
    band(k, face, 0, L, -.35, .04, BASE + .25, z(16.75), "portland")            # the stone front
    PW = 5.2
    pav = [PW / 2, L - PW / 2]
    for c in pav:                                     # canted pavilions, cornices round them
        P = face.local(c, PW / 2)
        cant = [(-PW / 2, -.3), (PW / 2, -.3), (PW / 2 - .45, .45), (-PW / 2 + .45, .45)]
        solid(k, [[P(u, t, zz) for u, t in cant] for zz in (BASE + .3, z(16.4))], "portland")
        solid(k, [[P(u * 1.06, t + (.4 if t > 0 else .05), zz) for u, t in cant] for zz in (z(13.72), z(14.42))], "portland-shade")
        solid(k, [[P(u * 1.05, t + (.3 if t > 0 else .1), zz) for u, t in cant] for zz in (z(16.33), z(16.98))], "portland-shade")
        for side in (-1, 1):
            window(k, face, c + side * .95, z(5.8), z(8.0), 1.0, .45, head="pediment")
            window(k, face, c + side * .95, z(9.0), z(11.0), 1.0, .45, head="cornice")
            window(k, face, c + side * .95, z(11.7), z(13.0), 1.0, .45)
        # turret: a short drum with small lights, cornice, shallow dome, finial; two standing figures of heroic scale before it
        tx, ty = P(0, -1.4, 0)[:2]
        nx, ny = (P(0, 1, 0)[i] - P(0, 0, 0)[i] for i in (0, 1))
        front_a = math.atan2(ny, nx)
        lathe(k, tx, ty, [(z(16.7), 2.05), (z(19.3), 2.05)], "portland", sides=16)
        for da in (-.75, 0, .75):
            wx, wy = tx + 2.0 * math.cos(front_a + da), ty + 2.0 * math.sin(front_a + da)
            k.beam((wx, wy, z(17.5)), (wx, wy, z(18.75)), .3, "window-dark", 4)
        lathe(k, tx, ty, [(z(19.25), 2.27), (z(19.6), 2.27)], "portland-shade", sides=16)
        lathe(k, tx, ty, [(z(19.55), 2.0), (z(20.0), 1.8), (z(20.35), 1.35), (z(20.6), .7), (z(20.68), .25)], "portland-shade",
              sides=16)
        lathe(k, tx, ty, [(z(20.62), .16), (z(20.9), .12), (z(21.05), .03)], "portland-shade", sides=6)
        TF = face.local(c, 1.0)
        for side in (-1, 1):
            fx, fy = TF(side * 2.0, .2, 0)[:2]
            figure(k, fx, fy, z(16.98), 2.6)
        oeil(k, face, c, z(15.4), .45, .55, .45)
    mid = L / 2
    # centre bay: arcaded ground floor, balustraded loggia, windows, oeils in the attic
    for i in range(4):
        arch_window(k, face, PW + .9 + i * (L - 2 * PW - 1.8) / 3, z(.2), z(2.7), 1.5, 0, "portland-shade", color="wood-dark",
                    sheen=False)
    for c in pav:
        arch_window(k, face, c, z(.2), z(2.7), 1.6, .45, "portland-shade", color="wood-dark", sheen=False)
    F = face.local(mid, (L - 2 * PW) / 2)
    CW = L - 2 * PW - .9
    fbox(k, F, -CW / 2, CW / 2, 0, 1.25, z(5.15), z(5.4), "portland-shade")
    balustrade(k, face, mid - CW / 2 + .1, mid + CW / 2 - .1, 1.2, z(5.4), "portland", .9)
    for i in range(3):
        s = mid + (i - 1) * 2.3
        arch_window(k, face, s, z(5.8), z(7.7), 1.4, 0, "portland-shade")
        window(k, face, s, z(8.9), z(10.8), 1.0, head="segment" if i == 1 else "cornice")
        window(k, face, s, z(11.7), z(13.0), 1.0)
        oeil(k, face, s, z(15.3), .42, .5)
    canopy(k, face, .6, L - .6, z(4.1), 3.0)
    return k


# ---- the Gielgud --------------------------------------------------------------------------------------------------------------

def gielgud(p):
    k = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    G, BASE = 22.4, p["ground_min"] - .3
    z = lambda h: G + h
    cut = lambda q: (q[1] - 16.6) + .5 * (q[0] - 1.0)          # the front block: a line from the avenue setback to Rupert Street
    bow, C = fillet(out[2], out[3], out[6], out[7], 5.5, 10)    # the bowed corner, recessed over the ground floor
    upper = out[:3] + bow + out[7:]
    front_g = clip(out, lambda q: cut(q) - .001)
    front_u = clip(upper, lambda q: cut(q) - .001)
    back = clip(out, lambda q: -cut(q))

    body(k, back, BASE, z(14.5), "shaft-back-brick", "portland-shade", [(z(5.8), z(7.6)), (z(9.4), z(11.2))], lambda m, n: n[0] > .5)
    k.box(-4.5, -15.0, z(14.0), 9.0, 10.0, 2.6, "shaft-back-brick")          # stage house

    prism(k, front_g, BASE, z(5.0), "portland")
    prism(k, front_u, z(5.001), z(15.7), "portland")
    prism(k, offset(front_u, .1), z(4.95), z(5.4), "portland-shade")         # string course
    prism(k, offset(front_u, .55), z(15.05), z(15.85), "portland-shade")     # main cornice
    prism(k, offset(front_u, .2), z(14.7), z(15.05), "portland")
    solid(k, [[(x, y, z(15.8)) for x, y in offset(front_u, -.5)], [(x, y, z(20.3)) for x, y in offset(front_u, -2.4)]],
          "shaft-slate")                                                     # mansard

    R = max((q for q in front_u if abs(cut(q) - .001) < 1e-6), key=lambda q: q[0])   # where the cut meets Rupert Street
    face = Face([R] + bow + [out[7]])
    ground = Face([R] + out[3:8])
    s_bow0, s_bow1 = face.cum[1], face.cum[len(bow)]
    L = face.length
    band(k, ground, 0, ground.length, -.05, .08, BASE + .3, z(.35), "portland-shade")
    # ground floor: doors on the avenue and round the corner, the canopy round both
    for s in [ground.length - 1.6 - 2.4 * i for i in range(3)] + [2.0, 4.6]:
        window(k, ground, s, z(.25), z(3.0), 1.5, 0, "portland-shade", sill=False, bars=False)
    canopy(k, ground, 3.2, ground.length - .4, z(4.2), 2.4)
    band(k, ground, 3.2, ground.length - .4, 2.25, 2.4, z(4.36), z(5.0), "warm-glass", True)   # the canopy's glass fascia

    piers = []
    # the bow: arched first-floor lights with balconettes, a giant order through the second and third, small top lights
    for i in range(3):
        s = s_bow0 + (s_bow1 - s_bow0) * (i + .5) / 3
        arch_window(k, face, s, z(5.9), z(7.6), 1.5, 0, "portland")
        band(k, face, s - 1.05, s + 1.05, 0, .65, z(5.3), z(5.42), "portland-shade")
        balustrade(k, face, s - .95, s + .95, .55, z(5.42), "portland", .75)
        window(k, face, s, z(9.4), z(11.6), 1.3, head="cornice")
        window(k, face, s, z(12.5), z(14.0), 1.2)
    for i in range(4):
        s = s_bow0 + (s_bow1 - s_bow0) * i / 3
        s = min(max(s, s_bow0 + .3), s_bow1 - .3)
        piers.append(s)
        F = face.local(s, .4)
        cx, cy = F(0, .3, 0)[:2]
        lathe(k, cx, cy, [(z(8.85), .4), (z(9.2), .4), (z(9.25), .32), (z(14.2), .28), (z(14.35), .42), (z(14.7), .42)],
              "portland", sides=10)
    # the avenue front and the Rupert Street return: windows with enriched architraves, oeils on the third floor
    av = [s_bow1 + (L - s_bow1) * f for f in (.3, .72)]
    ru = [s_bow0 * f for f in (.2, .5, .8)]
    for s in av + ru:
        window(k, face, s, z(5.9), z(8.1), 1.25, head="pediment" if s in av else "cornice")
        window(k, face, s, z(9.4), z(11.4), 1.25, head="cornice")
        oeil(k, face, s, z(13.3), .5, .55)
    for s in (s_bow1 + .25, L - .3, s_bow0 - .25, .3):                         # rusticated pilasters at the ends of each range
        F = face.local(s, .35)
        fbox(k, F, -.3, .3, -.05, .14, z(5.4), z(14.68), "portland-shade")
    balustrade(k, face, .2, L - .2, .2, z(15.85), "portland", 1.0)
    # the tower: a buttressed round base, balustrade, a drum ringed by paired columns, cornice, stone dome and finial
    cx, cy = C
    lathe(k, cx, cy, [(z(15.6), 4.1), (z(18.3), 4.1)], "portland", sides=20)
    lathe(k, cx, cy, [(z(18.25), 4.35), (z(18.6), 4.35)], "portland-shade", sides=20)
    mp = face.point((s_bow0 + s_bow1) / 2)
    for j in range(5):
        a = math.atan2(mp[1] - cy, mp[0] - cx) + (j - 2) * .62
        bx, by = cx + 4.25 * math.cos(a), cy + 4.25 * math.sin(a)
        k.beam((bx, by, z(15.85)), (cx + 3.5 * math.cos(a), cy + 3.5 * math.sin(a), z(18.3)), .22, "portland-shade", 4)
    lathe(k, cx, cy, [(z(18.55), 3.1), (z(22.7), 3.1)], "portland", sides=16)
    for j in range(8):
        a = j * math.tau / 8 + math.pi / 8
        for off in (-.16, .16):
            ax, ay = cx + 3.22 * math.cos(a + off), cy + 3.22 * math.sin(a + off)
            lathe(k, ax, ay, [(z(18.6), .19), (z(22.4), .16), (z(22.45), .24), (z(22.75), .24)], "portland", sides=6)
        wx, wy = cx + 3.12 * math.cos(a + math.pi / 8), cy + 3.12 * math.sin(a + math.pi / 8)
        k.beam((wx, wy, z(19.4)), (wx, wy, z(21.6)), .36, "window-dark", 4)
    # balustrade round the base stage
    ring = lambda r, j: (cx + r * math.cos(j * math.tau / 20), cy + r * math.sin(j * math.tau / 20))
    for j in range(20):
        a, b = j + .002, j + .998                                   # neighbouring rail pieces 1.5 mm apart
        solid(k, [[(*q, zz) for q in (ring(3.88, a), ring(3.88, b), ring(4.12, b), ring(4.12, a))] for zz in (z(19.35), z(19.5))],
              "portland")
        p0, p1 = ring(4.0, j), ring(4.0, j + 1)
        F = frame(p0, p1)
        Lj = math.dist(p0, p1)
        for f in (.25, .5, .75):
            fbox(k, F, Lj * f - .05, Lj * f + .05, -.06, .06, z(18.58), z(19.37), "portland")
    lathe(k, cx, cy, [(z(22.7), 3.55), (z(23.2), 3.55)], "portland-shade", sides=16)
    lathe(k, cx, cy, [(z(23.15), 3.15), (z(24.0), 3.0), (z(24.8), 2.62), (z(25.5), 2.0), (z(26.0), 1.2), (z(26.25), .5),
                      (z(26.3), .3)], "portland-shade", sides=16)
    lathe(k, cx, cy, [(z(26.25), .32), (z(26.7), .28), (z(26.8), .36), (z(26.9), .1), (z(27.2), .03)], "portland", sides=8)
    return k


# ---- the Sondheim -------------------------------------------------------------------------------------------------------------

def sondheim(p):
    k = KitMesh()
    out = [tuple(v) for v in p["outline"]]
    G, BASE = 22.85, p["ground_min"] - .3
    z = lambda h: G + h
    corner, _ = fillet(out[6], out[7], out[9], out[0], 3.04, 8)  # the curtain wall's curve round the Wardour Street corner,
    shape = out[:7] + corner + [out[9]]                           # from OSM's corner node on the avenue; Wardour's node kept
    CUT = 18.5
    front = clip(shape, lambda q: q[1] - CUT - .001)
    back = clip(shape, lambda q: CUT - q[1])

    body(k, back, BASE, z(13.5), "shaft-back-brick", "portland-shade", [(z(6.0), z(7.6)), (z(9.6), z(11.2))],
         lambda m, n: n[0] < -.5)
    k.box(1.0, -18.5, z(13.0), 11.5, 11.0, 4.0, "shaft-back-brick")               # stage house

    prism(k, front, BASE, z(17.8), "shaft-grey-brick")
    plant = [(-5.4, 20.0), (0.2, 20.0), (0.2, 25.2), (-5.4, 25.2)]                # set-back plant room (the DSM top)
    prism(k, plant, z(17.65), z(20.0), "shaft-grey-brick")
    prism(k, offset(plant, .15), z(19.9), z(20.05), "shaft-mullion")

    wq = [q for q in front if abs(q[1] - CUT - .001) < 1e-6]
    Q = min(wq, key=lambda q: q[0])
    face = Face([out[6]] + corner + [Q])
    s_c1 = face.cum[len(corner)]                         # end of the curve
    glass_end = s_c1 + 1.6
    L = face.length
    # glazed foyer, canopy round both faces
    band(k, face, .05, glass_end, -.05, .05, z(.15), z(4.1), "window-dark", True)
    n = int(glass_end / 1.6)
    for i in range(n + 1):
        s = min(.15 + glass_end * i / n, glass_end - .1)
        F = face.local(s, .06)
        fbox(k, F, -.05, .05, -.05, .12, z(.1), z(4.16), "shaft-mullion")
    band(k, face, .05, L - .4, -.05, .1, BASE + .3, z(.15), "shaft-granite")
    canopy(k, face, .1, L - 1.0, z(4.25), 2.2, glass="shaft-mullion", fascia="shaft-granite", brackets=4.0)
    # the curtain wall: four storeys of glass over dark granite spandrels, black mullions, on the front and round the corner
    for f in range(4):
        z0 = z(4.9 + f * 3.17)
        band(k, face, .05, glass_end + .02, -.05, .06, z0, z0 + .95, "shaft-granite")
        band(k, face, .05, glass_end, -.05, .03, z0 + .95, z0 + 3.17, "window-dark", True)
        band(k, face, .07, glass_end - .05, -.05, .09, z0 + 2.05, z0 + 2.12, "shaft-mullion")    # transom
    m = int(glass_end / 1.55)
    for i in range(m + 1):
        s = min(.12 + (glass_end - .2) * i / m, glass_end - .08)
        F = face.local(s, .08)
        fbox(k, F, -.06, .06, -.05, .17, z(4.85), z(17.62), "shaft-mullion")
    band(k, face, .05, glass_end, -.05, .12, z(17.62), z(17.72), "shaft-mullion")
    # Wardour Street: grey brick with a column of small windows; the thin roof slab projecting over the glazed faces
    for i, s in enumerate([glass_end + 2.2 + j * 2.4 for j in range(int((L - glass_end - 3.0) / 2.4))]):
        for f in range(4):
            window(k, face, s, z(6.3 + f * 3.17), z(7.6 + f * 3.17), .9, 0, "shaft-mullion", sill=False, bars=False)
    band(k, face, 0, glass_end + .3, -.2, 1.0, z(17.72), z(18.0), "shaft-mullion")
    band(k, face, .02, glass_end + .33, .85, 1.05, z(17.55), z(18.05), "shaft-granite")
    return k


MODELS = {"lyric-theatre": lyric, "apollo-theatre": apollo, "gielgud-theatre": gielgud, "sondheim-theatre": sondheim}
