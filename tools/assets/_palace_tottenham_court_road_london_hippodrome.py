"""The London Hippodrome, the Crown public house and 7-10 Cranbourn Street (Historic England 1066287, II; OSM way 172645316 and the
Charing Cross Road range, way 349340734). Frank Matcham, 1895-1900: an island block of five storeys in red sandstone, "five bays wide
to Charing Cross Road, canted corner and eight-bay return to Cranbourn Street" (list entry), with shops, chambers, the Crown at
No. 43 Charing Cross Road and the theatre's corner entrance on the ground floor. One design all round, so one finish: the Cranbourn
Street range (Nos 7-10 among its shops) runs from a round bow at its Leicester Square end, with a drum and a lead dome over the
parapet, to the canted corner. The fronts: a ground storey of shopfronts between dark granite piers under a fascia, the Crown's
painted timber pub front at the Charing Cross Road range's north end, a first floor of windows under small pediments with
caryatid herms on the piers, two storeys with shallow canted bays on alternate bays and iron balconies on the others, a top
storey, the main cornice and a balustrade with urn piers, the shaped gable at the centre of Cranbourn Street (list entry) and slate
mansards behind. The corner: a big round-arched first-floor window, columns flanking the windows above, an oculus and a pediment, two
gladiatorial statues on the parapet beside it, and the tower over it: flush with the canted face, a tall attic stage over the
pediment (its name panel left plain), a balustrade and urns, carrying the open
metal cupola of ribs, arches and pierced roundels, its pedestal and the biga (a charioteer with a raised sword behind two rearing
horses). No signage and no lettering: the tower's carved name panel is left plain, the pub and the shops unnamed (brief).

Look from Wikimedia Commons photographs (look-only, never traced): "London Hippodrome 2011.jpg" (the corner from the junction: the
chamfer's arch, columns and pediment, the tower stage, the crown and the chariot), "London Hippodrome - From Charing Cross Road.jpg"
(2018: the tower over the corner, the statues, the Cranbourn Street front receding), "London Hippodrome - From Cranbourn Street.jpg"
and "London Hippodrome.jpg" (the bow and its domed drum, the herms, oriels and balconies, the shaped gable, the bay rhythm),
"London Hippodrome, Charing Cross Road - geograph.org.uk - 2656231.jpg" (the bow's lane side, two bays of sandstone), "Hippodrome
Casino, Charing Cross Road WC2 - geograph.org.uk - 6789888.jpg" (the Charing Cross Road range beside the tower) and "Chariot on top
of the Hippodrome 2025-04-01.jpg" (the crown's ribs, arches and roundels, the pedestal and the group close up). No photograph found
shows the Crown's pub front square on: its timber front is generic (dark painted pilasters, fascia and riser), no name.

Survey frame (palace_tottenham_court_road_survey.json "london-hippodrome"): x across (south), y along bearing 90.6 deg (east). OSM's
way 172645316: the Cranbourn Street front is its long south-east edge (nodes 5-6), the rounded corner at nodes 3-5 (the bow's arc
runs through all three, 1.8 m across, its drum and dome standing on the corner behind it), a lane on the west side,
Little Newport Street on the north. OSM maps the five-bay Charing Cross Road range (with the Crown at its north end) as its own way
349340734 (unnamed, 16 m); the list entry and the photographs make it part of the block (the DSM reads 38-40 m OD over it, the
Cranbourn range's height), so the model takes it in: the canted corner on OSM's chamfer (node 6 to that way's node at (8.3, 31.2)),
the Charing Cross Road front 27 m north to Little Newport Street. Those faces stand 0.3 m proud of way 349340734's walls, so nothing
is coplanar with a generic block the game might still build there (the wiring task should add 349340734 to the landmark's ways).
Heights from the EA LiDAR: the Cranbourn Street pavement 19.8 m OD (DTM along the front), the parapet near the DSM eaves (39.76),
the tower stage's roof at the DSM's 43.0 m over it, the bow's dome at the DSM top (44.19 survey, 44.5 raw). The 1 m DSM misses the open
crown and the group (TOPS cites the scaled top). Storeys and bays scaled from the photographs to those.
"""
import math

from city_landmarks import lathe, obox, prism, rod, solid
from urban import KitMesh

INSCRIPTIONS = {}
GLASS = {"london-hippodrome"}
FINISH = {"hippodrome-terracotta": "c4876a",   # the red terracotta and sandstone (photos: a pinkish red, salmon in sun)
          "hippodrome-shade": "a46a52",        # herms, recesses, the balusters, the name panel
          "hippodrome-brick": "a65b3f",        # the plain red brick of the lane, Little Newport Street and the roofs' stacks
          "hippodrome-pub": "4a2a26",          # the Crown's painted timber pub front
          "hippodrome-granite": "34302f",      # the shopfronts' polished granite piers and fascia
          "hippodrome-iron": "2a2624",         # the crown's iron
          "hippodrome-bronze": "3d3431"}       # the chariot group and the urns (photos: near-black, warm)
TOPS = {"london-hippodrome": (48.6, "the charioteer's sword: in Commons 'London Hippodrome 2011.jpg' the crown, pedestal and group rise "
                                    "5.6 m over the tower balustrade at the parapet's scale (42.8 px/m, parapet 39.9 m OD) and 4.6 m at "
                                    "the crown's own (5.2 m wide), 'Chariot on top of the Hippodrome 2025-04-01.jpg' agrees; over the "
                                    "coping at 43.72 m, on the stage roof at the LiDAR's 43.0 m OD (x 9-10, y 22-23), that is 48.3-49.3 m. "
                                    "The 1 m DSM misses the open iron crown and the group; its 44.19 m top is the bow's dome")}

TC, SH, BR, GR, PUB = "hippodrome-terracotta", "hippodrome-shade", "hippodrome-brick", "hippodrome-granite", "hippodrome-pub"
IR, BZ, WIN = "hippodrome-iron", "hippodrome-bronze", "window-dark"
Z0 = 19.8                    # the Cranbourn Street pavement (EA DTM along the front, 19.7-19.9)
ROOF = 39.4                  # the roofs behind the parapet, just under the DSM eaves (39.76 m OD, the 60th percentile)
BOW_R = 2.6                  # the bow's radius at the wall: its arc runs through OSM's corner nodes 3-5 (within 3 cm)
PUSH = .3                    # the corner's faces stand proud of OSM way 349340734's walls
CCR_POINT, CCR_DIR = (8.3, 31.2), (-.99962, .02756)   # way 349340734: the chamfer's north node and the Charing Cross Road wall
PITCH = 3.6                  # the bays' pitch
NORTH_END = (-19.05, 22.6)   # Little Newport Street, 0.3 m proud of both OSM ways' north walls
TOWER_RUN = 2.0              # the tower stage runs this far along each street wall from the chamfer, then back square to it
TOWER_DEPTH = 6.9            # the tower stage's depth behind the chamfer
TOWER_TOP = 42.6             # the tower stage's walls; its roof (the cornice) at 42.95, the DSM's 43.0
PROFILE = [(42.95, 2.4), (43.6, 2.55), (44.6, 2.6), (45.4, 2.3), (45.95, 1.75), (46.35, 1.0)]   # the crown's ribs (z, r)
GROUP = 47.35                # the pedestal's top


# ---- frames and lines ----------------------------------------------------------------------------------------------------------

def hip_unit(a, b):
    length = math.dist(a, b)
    return ((b[0] - a[0]) / length, (b[1] - a[1]) / length)


def hip_frame(a, b):
    tx, ty = hip_unit(a, b)
    return (a[0], a[1], tx, ty, -ty, tx, math.dist(a, b))     # inward normal: left of a counter-clockwise edge


def hip_pt(f, u, w):
    return (f[0] + u * f[2] + w * f[4], f[1] + u * f[3] + w * f[5])


def hip_box(m, f, u0, u1, w0, w1, z0, z1, color, sheen=False):
    prism(m, [hip_pt(f, u0, w0), hip_pt(f, u1, w0), hip_pt(f, u1, w1), hip_pt(f, u0, w1)], z0, z1, color, sheen)


def hip_slab(m, f, section, w0, w1, color, sheen=False):
    """A section in the frame's u-z run from w0 to w1 inward."""
    solid(m, [[(*hip_pt(f, u, w), z) for u, z in section] for w in (w0, w1)], color, sheen)


def hip_meet(p1, d1, p2, d2):
    cross = d1[0] * d2[1] - d1[1] * d2[0]
    s = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / cross
    return (p1[0] + s * d1[0], p1[1] + s * d1[1])


def hip_shift(line, d):
    """A wall line (point, unit direction) moved d outward (right of its counter-clockwise direction)."""
    (px, py), (tx, ty) = line
    return ((px + d * ty, py - d * tx), (tx, ty))


def hip_arch(c, hw, z0, zs, n=6):
    return [(c - hw, z0), (c + hw, z0)] + [(c + hw * math.cos(math.pi * i / n), zs + hw * math.sin(math.pi * i / n))
                                           for i in range(n + 1)]


def hip_disc(c, zc, r, n=8):
    return [(c + r * math.cos(math.tau * (i + .5) / n), zc + r * math.sin(math.tau * (i + .5) / n)) for i in range(n)]


class HipFront:
    """The street front as wall lines: the west lane side, the bow, Cranbourn Street, the corner's chamfer and its Charing Cross
    Road return (the last two PUSH proud of way 349340734)."""

    def __init__(self, p):
        o = p["outline"]
        self.west = (tuple(o[2]), hip_unit(o[2], o[3]))
        self.cran = (tuple(o[5]), hip_unit(o[5], o[6]))
        self.cham = hip_shift((tuple(o[6]), hip_unit(o[6], CCR_POINT)), PUSH)
        self.ccr = hip_shift((CCR_POINT, CCR_DIR), PUSH)
        (wtx, wty), (ctx, cty) = self.west[1], self.cran[1]
        # The bow: a circle of BOW_R through OSM's middle corner node, centred on the corner's bisector, standing out of both walls
        # (it meets them at OSM's nodes 3 and 5, so the walls are not tangent to it, as the photographs' turret projects)
        k = hip_meet(*self.west, *self.cran)
        bx, by = ctx - wtx, cty - wty
        bl = math.hypot(bx, by)
        bx, by = bx / bl, by / bl
        q = (k[0] - o[4][0], k[1] - o[4][1])
        dot = bx * q[0] + by * q[1]
        s = -dot + math.sqrt(dot * dot - (q[0] ** 2 + q[1] ** 2) + BOW_R ** 2)
        self.centre = (k[0] + s * bx, k[1] + s * by)
        self.corner = k
        qw = self.cut(self.west, BOW_R, 1)
        self.w0 = (qw[0] - 7.5 * wtx, qw[1] - 7.5 * wty)       # the terracotta's end on the lane side: two bays
        self.c2 = 27.0                                        # the Charing Cross Road front, to Little Newport Street

    def cut(self, line, r, sign):
        """Where a wall line meets the bow's circle of radius r: the meeting nearer the corner (sign 1 along the lane wall towards
        it, -1 along Cranbourn Street away from it)."""
        (px, py), (tx, ty) = line
        rx, ry = px - self.centre[0], py - self.centre[1]
        b = tx * rx + ty * ry
        t = -b + sign * math.sqrt(b * b - (rx * rx + ry * ry) + r * r)
        return (px + t * tx, py + t * ty)

    def arc(self, d):
        """The bow's facets at offset d: nine points from the lane wall to Cranbourn Street round the corner's side."""
        r = BOW_R + d
        qw, qc = self.cut(hip_shift(self.west, d), r, 1), self.cut(hip_shift(self.cran, d), r, -1)
        cx, cy = self.centre
        a0, a1 = math.atan2(qw[1] - cy, qw[0] - cx), math.atan2(qc[1] - cy, qc[0] - cx)
        ak = math.atan2(self.corner[1] - cy, self.corner[0] - cx)
        da = (a1 - a0 + math.pi) % math.tau - math.pi
        if abs((ak - a0 - da / 2 + math.pi) % math.tau - math.pi) > math.pi / 2:
            da -= math.copysign(math.tau, da)
        return [qw] + [(cx + r * math.cos(a0 + da * i / 8), cy + r * math.sin(a0 + da * i / 8)) for i in range(1, 8)] + [qc]

    def line(self, d, trim=0.0):
        """The front's polyline moved d outward: lane end, bow (8 facets), Cranbourn Street, chamfer, return end (both ends drawn
        in by trim)."""
        west, cran, cham, ccr = (hip_shift(x, d) for x in (self.west, self.cran, self.cham, self.ccr))
        bow = self.arc(d)
        d1 = hip_meet(*cran, *cham)
        d2 = hip_meet(*cham, *ccr)
        (wtx, wty), (rtx, rty) = self.west[1], ccr[1]
        start = (self.w0[0] + d * wty + trim * wtx, self.w0[1] - d * wtx + trim * wty)
        return [start] + bow + [d1, d2, (d2[0] + (self.c2 - trim) * rtx, d2[1] + (self.c2 - trim) * rty)]

    def band(self, m, steps, color, k):
        """A course along the whole front: (outward offset, z) steps, its back 0.3 m inside the wall. Each course k has its own
        back and ends (2 cm apart), so no two courses share a plane."""
        back = self.line(-.3 - .02 * k, .02 * k)[::-1]
        solid(m, [[(*q, z) for q in self.line(d, .02 * k) + back] for d, z in steps], color)

    def frames(self):
        pts = self.line(0)
        return {"west": hip_frame(pts[0], pts[1]), "cran": hip_frame(pts[9], pts[10]), "cham": hip_frame(pts[10], pts[11]),
                "ccr": hip_frame(pts[11], pts[12])}, pts[1:10]


# ---- details -------------------------------------------------------------------------------------------------------------------

def hip_window(m, f, c, hw, z0, z1, sill=True):
    hip_box(m, f, c - hw, c + hw, -.2, .1, z0, z1, WIN, True)
    if sill:
        hip_box(m, f, c - hw - .15, c + hw + .15, -.32, .05, z0 - .16, z0 + .02, TC)


def hip_bay(m, f, c, oriel):
    """One bay above the ground storey: the first-floor window under its pediment, two storeys (an oriel or windows with an iron
    balcony), the top storey."""
    hip_window(m, f, c, .75, Z0 + 6.3, Z0 + 9.2)
    hip_box(m, f, c - 1.05, c + 1.05, -.38, .05, Z0 + 9.2, Z0 + 9.38, TC)                     # the window's head
    hip_slab(m, f, [(c - 1.0, Z0 + 9.36), (c + 1.0, Z0 + 9.36), (c, Z0 + 10.05)], -.33, .05, TC)   # its pediment
    if oriel:
        bay = lambda w0, w1, s=0: [(c - 1.2 - s, w0), (c + 1.2 + s, w0), (c + .85 + s, w1), (c - .85 - s, w1)]
        prism(m, [hip_pt(f, u, w) for u, w in bay(-.08, -.5)], Z0 + 10.5, Z0 + 10.95, TC)    # the corbel
        prism(m, [hip_pt(f, u, w) for u, w in bay(-.1, -.85)], Z0 + 10.9, Z0 + 15.75, TC)
        prism(m, [hip_pt(f, u, w) for u, w in bay(-.12, -1.0, .12)], Z0 + 15.7, Z0 + 15.98, TC)   # its cap
        for z0, z1 in ((Z0 + 11.3, Z0 + 12.9), (Z0 + 13.7, Z0 + 15.3)):
            hip_box(m, f, c - .6, c + .6, -.9, -.7, z0, z1, WIN, True)
    else:
        hip_window(m, f, c, .62, Z0 + 10.9, Z0 + 12.9)
        hip_window(m, f, c, .62, Z0 + 13.7, Z0 + 15.5, sill=False)
        hip_box(m, f, c - 1.0, c + 1.0, -.75, -.1, Z0 + 13.42, Z0 + 13.56, TC)                # the balcony
        hip_box(m, f, c - 1.0, c + 1.0, -.77, -.7, Z0 + 13.52, Z0 + 14.3, "iron")             # its railing
    hip_window(m, f, c, .58, Z0 + 16.3, Z0 + 17.7)


def hip_pier(m, f, b):
    """A pier between bays: granite in the ground storey, a herm on the first floor, a console under the string course."""
    hip_box(m, f, b - .35, b + .35, -.32, .05, Z0 - .5, Z0 + 4.5, GR)
    hip_box(m, f, b - .28, b + .28, -.5, -.1, Z0 + 5.5, Z0 + 9.4, SH)                         # the herm's shaft and body
    hip_box(m, f, b - .17, b + .17, -.45, -.15, Z0 + 9.38, Z0 + 9.85, SH)                     # its head
    hip_box(m, f, b - .42, b + .42, -.62, -.1, Z0 + 9.82, Z0 + 10.3, TC)                      # the console


def hip_bays(m, f, m0, m1, oriels=True, n=None):
    """Bays along a straight front between margins m0 and m1 (n of them, or at PITCH): shopfronts, piers, the bays above. Returns
    the bays' centres and their width."""
    n = n or max(1, round((f[6] - m0 - m1) / PITCH))
    step = (f[6] - m0 - m1) / n
    centres = [m0 + step * (k + .5) for k in range(n)]
    for k, c in enumerate(centres):
        hip_box(m, f, c - step / 2 + .4, c + step / 2 - .4, -.2, .1, Z0 - .4, Z0 + 4.3, WIN, True)   # the shopfront
        hip_bay(m, f, c, oriels and k % 2 == 0)
    for k in range(n + 1):
        hip_pier(m, f, m0 + step * k)
    return centres, step


def hip_urn(m, x, y, z, color, s=1.0):
    lathe(m, x, y, [(z - .02, .16 * s), (z + .2 * s, .24 * s), (z + .45 * s, .14 * s), (z + .6 * s, .03 * s)], color, 6)


def hip_statue(m, x, y, out):
    """A warrior on a pedestal on the parapet: a figure, a helmeted head, a spear and a shield turned to the street."""
    z = ROOF + .4                                                                               # the pedestal's foot, in the parapet
    lathe(m, x, y, [(z, .42), (z + .8, .42)], TC, 4)
    lathe(m, x, y, [(z + .75, .22), (z + 1.5, .25), (z + 1.95, .27), (z + 2.15, .17)], TC, 6)
    lathe(m, x, y, [(z + 2.13, .1), (z + 2.25, .13), (z + 2.45, .02)], TC, 6)
    rod(m, (x - .3 * out[1], y + .3 * out[0], z + .78), (x - .3 * out[1], y + .3 * out[0], z + 2.9), .03, TC)
    sx, sy = x + .28 * out[0], y + .28 * out[1]
    solid(m, [[(sx + w * out[0] + .34 * math.cos(a) * -out[1], sy + w * out[1] + .34 * math.cos(a) * out[0],
                z + 1.45 + .34 * math.sin(a)) for a in (math.tau * (i + .5) / 8 for i in range(8))] for w in (-.04, .06)], TC)


def hip_crown(m, ct, ang):
    """The open iron crown on the tower: a base ring, eight ribs, a springing ring, arches and pierced roundels between the ribs,
    the pedestal, and the chariot group facing across the junction."""
    cx, cy = ct
    lathe(m, cx, cy, [(42.9, 2.5), (43.22, 2.5)], IR, 8)
    rad = lambda z: next(r0 + (r1 - r0) * (z - z0) / (z1 - z0) for (z0, r0), (z1, r1) in zip(PROFILE, PROFILE[1:]) if z <= z1)
    at = lambda a, z, dr=0.0: (cx + (rad(z) + dr) * math.cos(a), cy + (rad(z) + dr) * math.sin(a), z)
    ribs = [ang + k * math.pi / 4 for k in range(8)]
    for a in ribs:
        for (z0, _), (z1, _) in zip(PROFILE, PROFILE[1:]):
            rod(m, at(a, z0), at(a, z1), .14, IR)
    for a0 in ribs:
        a1 = a0 + math.pi / 4
        rod(m, at(a0, 44.6), at(a1, 44.6), .08, IR)                                              # the springing ring
        arch = [at(a0 + j * math.pi / 16, 44.6 + .85 * math.sin(math.pi * j / 4)) for j in range(5)]
        for p, q in zip(arch, arch[1:]):
            rod(m, p, q, .07, IR)
        am = a0 + math.pi / 8                                                                     # the roundel and its mullion
        r0 = rad(43.66)
        ring = [(cx + r0 * math.cos(am) - .42 * math.cos(t) * math.sin(am), cy + r0 * math.sin(am) + .42 * math.cos(t) * math.cos(am),
                 43.66 + .42 * math.sin(t)) for t in (math.tau * i / 6 - math.pi / 2 for i in range(6))]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            rod(m, p, q, .06, IR)
        rod(m, (*ring[3][:2], 44.04), at(am, 44.66), .06, IR)
    obox(m, cx, cy, 1.15, 1.15, 46.25, 47.05, ang, IR)                                            # the pedestal
    obox(m, cx, cy, 1.3, 1.3, 47.0, 47.22, ang, IR)
    hip_chariot(m, ct, ang)


def hip_chariot(m, ct, ang):
    """The group on the pedestal: two rearing horses side by side, the pole, the chariot on its wheels, the charioteer with a raised
    sword. They face along fa, seen from the junction three-quarters on."""
    fa = ang - math.pi + .44
    fx, fy = math.cos(fa), math.sin(fa)
    P = lambda a, b, z: (ct[0] + a * fx - b * fy, ct[1] + a * fy + b * fx, GROUP + z)
    obox(m, ct[0], ct[1], 1.3, .62, GROUP - .15, GROUP, fa, BZ)
    for b in (-.3, .3):
        rod(m, P(-.5, b, .5), P(.42, b, .76), .17, BZ, 6)                                         # body, rearing
        rod(m, P(.36, b, .76), P(.6, b, 1.02), .1, BZ)                                            # neck
        rod(m, P(.58, b, 1.05), P(.84, b, .92), .075, BZ)                                         # head
        for a0, a1 in ((-.45, -.56), (-.3, -.24)):                                               # hind legs
            rod(m, P(a0, b, .45), P(a1, b, -.05), .05, BZ)
        rod(m, P(.32, b, .66), P(.66, b, .62), .05, BZ)                                           # raised forelegs
        rod(m, P(.66, b, .62), P(.62, b, .38), .045, BZ)
        rod(m, P(-.52, b, .54), P(-.74, b, .28), .05, BZ)                                        # tail
    rod(m, P(-.77, 0, .4), P(-.2, 0, .5), .04, BZ)                                                # pole
    cx, cy, _ = P(-.98, 0, 0)
    obox(m, cx, cy, .23, .4, GROUP + .25, GROUP + .7, fa, BZ)                                      # the chariot
    for b0, b1 in ((-.5, -.38), (.38, .5)):
        solid(m, [[P(-.98 + .36 * math.cos(t), b, .32 + .36 * math.sin(t)) for t in (math.tau * (i + .5) / 8 for i in range(8))]
                  for b in (b0, b1)], BZ)
    rod(m, P(-1.0, 0, .6), P(-1.0, 0, 1.0), .13, BZ, 6)                                           # charioteer
    hx, hy, _ = P(-1.0, 0, 0)
    lathe(m, hx, hy, [(GROUP + .98, .07), (GROUP + 1.06, .09), (GROUP + 1.17, .03)], BZ, 6)
    rod(m, P(-1.0, .1, .95), P(-.95, .18, 1.12), .04, BZ)                                         # sword arm
    rod(m, P(-.95, .18, 1.12), P(-1.1, .22, 1.235), .025, BZ)                                      # sword
    rod(m, P(-1.0, -.08, .92), P(-.75, -.1, .85), .04, BZ)                                         # reins arm


def hip_tower(m, front):
    """The tower on the corner, flush with the canted face: it rises from the parapet as a tall attic over the pediment (the plain
    name panel to the junction), runs TOWER_RUN along each street wall, then back square to the chamfer; arched windows on its
    sides, cornice, balustrade with corner pedestals and urns, then the crown. Its roof is the DSM's 43.0 m over it."""
    walls = [hip_shift(x, .15) for x in (front.cran, front.cham, front.ccr)]      # flush with the terracotta skin
    d1, d2 = hip_meet(*walls[0], *walls[1]), hip_meet(*walls[1], *walls[2])
    tc, tr = walls[0][1], walls[2][1]
    f1 = (d1[0] - TOWER_RUN * tc[0], d1[1] - TOWER_RUN * tc[1])
    f2 = (d2[0] + TOWER_RUN * tr[0], d2[1] + TOWER_RUN * tr[1])
    fc = hip_frame(d1, d2)
    n = (fc[4], fc[5])
    b2 = hip_pt(fc, (f2[0] - d1[0]) * fc[2] + (f2[1] - d1[1]) * fc[3], TOWER_DEPTH)
    lines = [(f1, (-n[0], -n[1])), walls[0], walls[1], walls[2], (f2, n), (b2, (-fc[2], -fc[3]))]   # counter-clockwise
    poly = lambda d: [hip_meet(*hip_shift(a, d), *hip_shift(b, d)) for a, b in zip(lines[-1:] + lines[:-1], lines)]
    ang = math.atan2(fc[3], fc[2])
    prism(m, poly(0), ROOF - .1, TOWER_TOP + .02, TC)
    for u in (0, fc[6]):                                                                        # pilasters at the canted face
        hip_box(m, fc, u - .35, u + .35, -.12, .5, ROOF - .12, TOWER_TOP + .05, TC)
    hip_box(m, fc, .45, fc[6] - .45, -.06, .2, Z0 + 20.95, Z0 + 22.55, SH)                       # the name panel, left plain
    pts = poly(0)
    for a, b in (pts[0:2], pts[4:6]):                                                           # arched windows on the sides
        f = hip_frame(a, b)
        hip_slab(m, f, hip_arch(f[6] / 2, .55, Z0 + 20.4, Z0 + 21.8), -.06, .2, WIN, True)
    solid(m, [[(*q, z) for q in poly(d)] for d, z in ((0, TOWER_TOP), (.3, TOWER_TOP + .15), (.3, 42.95))], TC)   # cornice
    for d0, d1_, z0, z1, trim, color in ((.1, -.2, 42.9, 43.55, .3, SH), (.22, -.3, 43.5, 43.72, .25, TC)):   # balustrade, coping
        out, inn = poly(d0), poly(d1_)
        for i in range(6):
            a, b = i, (i + 1) % 6
            e = hip_unit(out[a], out[b])
            quad = [(p[0] + t * e[0], p[1] + t * e[1]) for p, t in ((out[a], trim), (out[b], -trim), (inn[b], -trim), (inn[a], trim))]
            prism(m, quad, z0, z1, color)
    for x, y in poly(-.05):
        obox(m, x, y, .36, .36, 42.88, 44.0, ang, TC)
        hip_urn(m, x, y, 44.0, BZ, 1.1)
    hip_crown(m, hip_pt(fc, fc[6] / 2, TOWER_DEPTH / 2), ang)
    return f1, f2


def london_hippodrome(p):
    m = KitMesh()
    front = HipFront(p)
    o = [tuple(v) for v in p["outline"]]
    base = p["ground_min"] - .3
    frames, bow = front.frames()

    # A thin footing on OSM's outline under the lowest ground; the brick body on the outline with the street front's bow and corner
    prism(m, o, base - .1, base + .015, GR)
    body = o[1:3] + front.line(0) + [NORTH_END]
    prism(m, body, base + .02, ROOF - .46, BR)
    prism(m, body, ROOF - .45, ROOF, "slate")                                                    # the roofs, a coping on the brick

    # The street front: granite ground storey, terracotta above, courses, the main cornice, balustrade and coping
    front.band(m, [(.15, base + .03), (.15, Z0 + 5.25)], GR, 1)
    front.band(m, [(.15, Z0 + 5.27), (.15, Z0 + 18.1)], TC, 2)
    front.band(m, [(.28, Z0 + 4.4), (.28, Z0 + 5.3)], GR, 3)                                        # fascia
    front.band(m, [(.36, Z0 + 5.28), (.36, Z0 + 5.6)], TC, 4)
    front.band(m, [(.3, Z0 + 10.2), (.3, Z0 + 10.5)], TC, 5)                                        # string course
    front.band(m, [(.22, Z0 + 18.05), (.8, Z0 + 18.6), (.8, Z0 + 18.9)], TC, 6)                     # main cornice
    front.band(m, [(.05, Z0 + 18.85), (.05, Z0 + 19.85)], SH, 7)                                    # balustrade
    front.band(m, [(.18, Z0 + 19.8), (.18, Z0 + 20.1)], TC, 8)

    # Bays: two on the lane side by the bow, Cranbourn Street, five to Charing Cross Road (list entry) with the Crown's pub front
    hip_bays(m, frames["west"], .6, .5, oriels=False)
    cran, step = hip_bays(m, frames["cran"], .6, 1.0)
    fq = frames["ccr"]
    ccr, wide = hip_bays(m, fq, 1.2, .3, n=5)
    c = ccr[-1]
    for u in (c - wide / 2 + .45, c + wide / 2 - .75):                                          # the pub front: pilasters, fascia, riser
        hip_box(m, fq, u, u + .3, -.42, -.1, base + .06, Z0 + 4.35, PUB)
    hip_box(m, fq, c - wide / 2 + .44, c + wide / 2 - .44, -.45, -.12, Z0 + 3.5, Z0 + 4.38, PUB)
    hip_box(m, fq, c - wide / 2 + .74, c + wide / 2 - .74, -.3, -.1, base + .08, Z0 + .9, PUB)
    fcr = frames["cran"]
    for c in cran[1::2]:                                                                        # urn piers on the balustrade
        b = c - step / 2
        hip_box(m, fcr, b - .3, b + .3, -.28, .25, Z0 + 18.82, Z0 + 20.2, TC)
        hip_urn(m, *hip_pt(fcr, b, 0), Z0 + 20.2, TC)

    # The bow: two windows on each storey, a dark shopfront; over the parapet a drum with windows, its cornice, the lead dome
    for i in (4,):                                                                              # OSM's bow is 1.8 m across: one window
        a, b = bow[i - 1], bow[i + 1]
        tx, ty = hip_unit(a, b)
        f = hip_frame((bow[i][0] - tx, bow[i][1] - ty), (bow[i][0] + tx, bow[i][1] + ty))
        hip_box(m, f, .55, 1.45, -.2, .1, Z0 - .4, Z0 + 4.3, WIN, True)
        hip_window(m, f, 1.0, .45, Z0 + 6.3, Z0 + 9.2)
        hip_window(m, f, 1.0, .45, Z0 + 10.9, Z0 + 12.9)
        hip_window(m, f, 1.0, .45, Z0 + 13.7, Z0 + 15.5)
        hip_window(m, f, 1.0, .42, Z0 + 16.3, Z0 + 17.7, sill=False)
    cx, cy = front.centre
    lathe(m, cx, cy, [(ROOF - .1, 2.1), (42.75, 2.1)], TC, 12)
    lathe(m, cx, cy, [(42.7, 2.18), (42.95, 2.45), (43.15, 2.45)], TC, 12)
    lathe(m, cx, cy, [(43.1, 2.2), (43.55, 2.02), (43.9, 1.62), (44.15, 1.02), (44.28, .5)], "lead", 12)
    lathe(m, cx, cy, [(44.24, .5), (44.4, .5), (44.5, .25)], "lead-dark", 8)
    mid = math.atan2(bow[4][1] - cy, bow[4][0] - cx)
    for a in (mid - .9, mid, mid + .9):
        ox, oy = math.cos(a), math.sin(a)
        f = hip_frame((cx + 2.1 * ox + .6 * oy, cy + 2.1 * oy - .6 * ox), (cx + 2.1 * ox - .6 * oy, cy + 2.1 * oy + .6 * ox))
        hip_slab(m, f, hip_arch(.6, .4, 40.4, 41.8), -.06, .15, WIN, True)

    # The corner pavilion on the chamfer: an arched entrance window, columns either side of the windows above, an oculus, the pediment
    fc = frames["cham"]
    L, c = fc[6], fc[6] / 2
    hip_box(m, fc, .5, L - .5, -.2, .1, Z0 - .4, Z0 + 4.3, WIN, True)
    hip_slab(m, fc, hip_arch(c, 1.3, Z0 + 5.6, Z0 + 8.3), -.18, .1, SH)
    hip_slab(m, fc, hip_arch(c, 1.05, Z0 + 5.7, Z0 + 8.3), -.22, .12, WIN, True)
    hip_box(m, fc, c - .7, c + .7, -.2, .1, Z0 + 11.0, Z0 + 15.1, WIN, True)
    hip_box(m, fc, c - 1.0, c + 1.0, -.7, -.1, Z0 + 10.6, Z0 + 10.9, TC)                          # balcony
    hip_box(m, fc, c - 1.0, c + 1.0, -.72, -.64, Z0 + 10.85, Z0 + 11.6, "iron")
    hip_slab(m, fc, hip_disc(c, Z0 + 16.55, .75), -.24, .08, SH)
    hip_slab(m, fc, hip_disc(c, Z0 + 16.55, .5), -.3, .1, WIN, True)
    for u in (.45, L - .45):
        x, y = hip_pt(fc, u, -.5)
        hip_box(m, fc, u - .45, u + .45, -.95, -.05, Z0 + 10.18, Z0 + 10.93, TC)                    # pedestal
        lathe(m, x, y, [(Z0 + 10.88, .33), (Z0 + 17.0, .28)], TC, 12)
        lathe(m, x, y, [(Z0 + 16.95, .3), (Z0 + 17.35, .44), (Z0 + 17.5, .44)], TC, 8)
    hip_slab(m, fc, [(-.3, Z0 + 18.78), (L + .3, Z0 + 18.78), (c, Z0 + 20.8)], -.6, .6, TC)        # pediment
    f1, f2 = hip_tower(m, front)
    for f, q, sgn in ((fcr, f1, -1), (frames["ccr"], f2, 1)):                                    # the warriors either side
        u = (q[0] - f[0]) * f[2] + (q[1] - f[1]) * f[3] + sgn * 1.4
        hip_statue(m, *hip_pt(f, u, .5), (-f[4], -f[5]))

    # Over Cranbourn Street: the shaped gable at its centre (list entry), the slate mansards, the chimney stacks (the list's
    # off-centre gable to Charing Cross Road is not built: no photograph found shows it)
    g = (cran[0] + cran[-1]) / 2
    hip_slab(m, fcr, [(g - 2.4, Z0 + 18.74), (g + 2.4, Z0 + 18.74), (g + 2.4, Z0 + 19.9), (g + 1.6, Z0 + 20.3), (g + 1.4, Z0 + 21.1),
                      (g + .7, Z0 + 21.4), (g + .5, Z0 + 22.0), (g - .5, Z0 + 22.0), (g - .7, Z0 + 21.4), (g - 1.4, Z0 + 21.1),
                      (g - 1.6, Z0 + 20.3), (g - 2.4, Z0 + 19.9)], -.4, .5, TC)
    hip_slab(m, fcr, hip_disc(g, Z0 + 20.5, .42), -.46, -.3, WIN, True)
    x, y = hip_pt(fcr, g, .05)
    lathe(m, x, y, [(Z0 + 21.98, .22), (Z0 + 23.3, .02)], TC, 4)
    solid(m, [[(*hip_pt(fcr, u, w), z) for w, z in ((.6, ROOF - .08), (5.0, ROOF - .08), (5.0, ROOF + 1.4), (1.8, ROOF + 1.4))]
              for u in (1.0, fcr[6] - 7.5)], "slate")
    solid(m, [[(*hip_pt(fq, u, w), z) for w, z in ((.6, ROOF - .08), (5.0, ROOF - .08), (5.0, ROOF + 1.4), (1.8, ROOF + 1.4))]
              for u in (6.0, fq[6] - .6)], "slate")
    # The lane side and Little Newport Street: plain windows in the brick
    north = hip_frame(NORTH_END, o[1])
    for f, m0, m1 in ((hip_frame(o[2], front.line(0)[0]), 1.5, 1.0), (north, 1.5, 1.5)):
        n = round((f[6] - m0 - m1) / 4.2)
        for k in range(n):
            c = m0 + (f[6] - m0 - m1) * (k + .5) / n
            for z0, z1 in ((Z0 + 5.8, Z0 + 8.1), (Z0 + 9.6, Z0 + 11.8), (Z0 + 13.2, Z0 + 15.2), (Z0 + 16.5, Z0 + 18.1)):
                hip_box(m, f, c - .6, c + .6, -.06, .1, z0, z1, WIN, True)
                hip_box(m, f, c - .72, c + .72, -.14, .02, z0 - .16, z0 + .02, TC)
    for u in (8.0, 19.0, 29.0):
        hip_box(m, fcr, u - .8, u + .8, 5.4, 6.2, ROOF - .1, ROOF + 2.4, BR)
        hip_box(m, fcr, u - .9, u + .9, 5.3, 6.3, ROOF + 2.35, ROOF + 2.55, BR)
    return m


MODELS = {"london-hippodrome": london_hippodrome}
