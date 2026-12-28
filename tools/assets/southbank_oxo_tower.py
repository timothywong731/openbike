"""OXO Tower Wharf, Bargehouse Street (a power station's riverside wharf rebuilt as a cold store in 1928-29 by Albert Moore, the
tower added then; restored in 1996). No Historic England list entry was found for it, so none is cited.

python tools/assets/build_assets.py southbank_oxo_tower

Survey (lm162_southbank_survey.json, OSM way 25298098; the frame is x east, y north from the site). EA LiDAR DSM on a 3 m and a 1 m
grid: the wharf's flat roof at 33-35 m OD over the whole outline, 36-37 over its east and west end bays; the tower about 6 m square
(x -3.3..2.6, y -2.5..3.6) rising to 58 and a small top at 61.2, the DSM top. The ground is 4.4 m OD (1.96 at its lowest corner).
The wharf is brown brick: eight storeys of wide windows between narrow piers over brick spandrels, a glazed top storey, a shopfront
ground floor. The tower is brick with stone corner fins and a stepped top. Circular windows flank crossed glazing on each face. The rhythm, colours and details are
stylised (content/landmarks/SOURCES.md).

Lane rule: the walls and piers stand on the simplified outline (0.6 m); only the brick bands, from 6.5 m OD (2 m over the ground) up,
stand 0.08 m proud. Upper Ground's carriageway runs 7 m and more south of the outline.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import area, at, offset, run, stack

NAME = "oxo-tower"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"oxo-brick": "9a5a3e", "oxo-brick-dark": "84503a", "oxo-pier": "a3624a", "oxo-stone": "dcd2bf", "oxo-roof": "8d8580",
           "oxo-glass": "33414e"}
BRICK, DARK, PIER, STONE, GLASS = (("oxo-brick", False), ("oxo-brick-dark", False), ("oxo-pier", False), ("oxo-stone", False),
                                    ("oxo-glass", True))
SILLS = (7.8, 11.2, 14.6, 18.0, 21.4, 24.8, 28.2)   # storey sills over the ground floor, m OD (3.4 m storeys from 4.4)
SPANDREL = 1.1    # brick under each sill
TOP, PARAPET, ROOF = 31.6, 32.0, 34.4               # the glazed top storey's head, the parapet's foot, its top (DSM 33-35)
ENDS = (36.8, -35.5, 36.5)                          # the end bays' parapet (DSM 36-37), west of x -35.5 and east of x 36.5
TOWER = (-.35, .55, 2.95)                           # its centre (x, y) and half width
BODY, CORNICE, STAGE, CAP = 57.4, 58.0, 59.6, 61.1  # the tower's tops, m OD (DSM 58 and 61.2)


def simplify(ring, tol):
    def dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def box(m, pts, z0, z1, finish, cap=None):
    stack(m, [at(pts, z0), at(pts, z1)], [finish], cap or finish, cap or finish)


def piers(m, ring, z0, z1):
    """Narrow brick piers on the outline 3.2 m apart, none within 1.4 m of a corner, and corner blocks at the convex corners."""
    from city_landmarks import rod
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        inward = (-d[1], d[0])
        usable = length - 2.8 - .9
        if usable < 1.6:
            continue
        n = int(usable // 3.2) + 1
        for k in range(n):
            c = 1.4 + .45 + (usable - (n - 1) * 3.2) / 2 + k * 3.2
            p = lambda u, w: (a[0] + d[0] * u + inward[0] * w, a[1] + d[1] * u + inward[1] * w)
            box(m, [p(c - .45, 0), p(c + .45, 0), p(c + .45, .7), p(c - .45, .7)], z0, z1, PIER)
            if inward[1] < -.8 and k:
                # River elevation. Recessed steel casements and projecting terrace bays.
                def band(left, right, front, rear, lo, hi, finish):
                    box(m, [p(left, front), p(right, front), p(right, rear), p(left, rear)], lo, hi, finish)
                mid = c-1.6
                for shift in (-.43, .43):
                    band(mid+shift-.042,mid+shift+.042,.173,.399,4.74,31.72,STONE)
                for z in SILLS:
                    band(mid-1.19,mid+1.19,.166,.387,z+1.46,z+1.553,STONE)
                    band(mid-1.28,mid+1.28,-.146,.409,z-.14,z+.035,STONE)
                if k%4==2:
                    band(mid-1.37,mid+1.37,-1.34,.134,6.17,6.49,GLASS)
                    for shift in (-1.09,1.09):
                        u = mid+shift
                        rod(m,(*p(u,-1.27),6.37),(*p(u,.31),7.68),.054,"oxo-stone")
                band(mid-1.57,mid+1.57,-.934,.21,27.67,27.94,STONE)
                for shift in (-1.37,0,1.37):
                    u = mid+shift
                    rod(m,(*p(u,-.81),27.89),(*p(u,-.81),29.07),.053,"oxo-glass")
                for z in (28.39,29.03):
                    rod(m,(*p(mid-1.47,-.81),z),(*p(mid+1.47,-.81),z),.052,"oxo-glass")
    for i, q in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        if (q[0] - a[0]) * (b[1] - q[1]) - (q[1] - a[1]) * (b[0] - q[0]) <= 0:
            continue
        da, db = math.dist(a, q), math.dist(q, b)
        back = (q[0] - (q[0] - a[0]) / da * 1.2, q[1] - (q[1] - a[1]) / da * 1.2)
        on = (q[0] + (b[0] - q[0]) / db * 1.2, q[1] + (b[1] - q[1]) / db * 1.2)
        box(m, [back, q, on, offset([a, q, b], 1.0)[1]], z0 + .011, z1 - .013, BRICK)


def pane(m, face, outline, z0, depth):
    """A window shape on a tower face: outline is its (across, up) points, CCW seen from outside, about the face centre at height
    z0. The pane stands 0.05 m out of the wall and a stone frame 0.3 m wide stands depth out round it, so the glass reads recessed."""
    from city_landmarks import solid
    (cx, cy), (tx, ty), (nx, ny) = face
    pt = lambda a, z, w: (cx + tx * a + nx * w, cy + ty * a + ny * w, z0 + z)
    k = len(outline)
    ca, cz = sum(a for a, _ in outline) / k, sum(z for _, z in outline) / k
    grow = lambda a, z, d: (a + (a - ca) / math.hypot(a - ca, z - cz) * d, z + (z - cz) / math.hypot(a - ca, z - cz) * d)
    glass = [grow(a, z, .04) for a, z in outline]   # its edge sunk in the frame
    solid(m, [[pt(a, z, -.12) for a, z in glass], [pt(a, z, .05) for a, z in glass]], "oxo-glass", sheen=True)
    outer = [grow(a, z, .3) for a, z in outline]
    base = len(m.verts)
    for loop, w in ((outline, -.15), (outline, depth), (outer, -.15), (outer, depth)):
        m.verts.extend(pt(a, z, w) for a, z in loop)
    ib, i_f, ob, of = (base + n * k for n in range(4))
    for i in range(k):
        j = (i + 1) % k
        m.faces += [(of + i, of + j, i_f + j, i_f + i), (ob + j, ob + i, ib + i, ib + j),
                    (ob + i, ob + j, of + j, of + i), (ib + j, ib + i, i_f + i, i_f + j)]
        m.finishes += [("oxo-stone", False)] * 4


def tower(m, foot):
    x, y, h = TOWER
    sq = [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]
    zs = [foot] + [z for z in (36.0, 39.4, 42.8, 46.2) if z > foot] + [BODY]
    stack(m, [at(sq, z) for z in zs], [BRICK if k % 2 else DARK for k in range(len(zs) - 1)], BRICK, BRICK)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):        # stone corner fins
        cx, cy = x + sx * h, y + sy * h
        fin = [(cx - .45, cy - .45), (cx + .45, cy - .45), (cx + .45, cy + .45), (cx - .45, cy + .45)]
        box(m, fin, 34.2, BODY + .3, STONE)
    ring = [(math.cos(math.tau * i / 16) * 1.45, math.sin(math.tau * i / 16) * 1.45) for i in range(16)]   # CCW
    from city_landmarks import rod, solid
    slot = [(-1.41, -1.45), (1.41, -1.45), (1.41, 1.45), (-1.41, 1.45)]
    for nx, ny in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        face = ((x + nx * h, y + ny * h), (-ny, nx), (nx, ny))
        for shape, zc in ((ring, 54.0), (slot, 49.7), (ring, 45.4)):
            pane(m, face, shape, zc, .28)
        def pt(a, z, w):
            return x+nx*(h+w)-ny*a, y+ny*(h+w)+nx*a, z
        for sign in (-1, 1):
            # Crossed diagonal lights between stone spandrels.
            for u, v in ((1, 0), (0, 1)):
                wedge = [(0, .51), (-.92, 1.49), (.92, 1.49)]
                solid(m, [[pt(sign*(a*u+b*v), 49.7+sign*(b*u-a*v), depth) for a,b in wedge]
                          for depth in (-.13, .141 if u else .155)], "oxo-stone")
            for z in (45.4,54):
                rod(m, pt(.49*sign,z-1.42,.067), pt(.49*sign,z+1.42,.067), .051, "oxo-stone")
                rod(m, pt(-1.38,z+.49*sign,.072), pt(1.38,z+.49*sign,.072), .047, "oxo-stone")
            rod(m,pt(sign*1.41,48.26,.089),pt(-sign*1.41,51.14,.093),.048,"oxo-stone")
        for z in (38.1,42.96,47.51,51.87,56.35):
            rod(m, pt(-2.61,z,.12),pt(2.61,z,.12),.144,"oxo-stone",6)
        for i in range(-2,3):
            rod(m,pt(.659*i,38.52,0),pt(.659*i,42.39,0),.247,"oxo-glass")
        for i in range(6):
            rod(m,pt(-1.81,38.69+.67*i,.217),pt(1.81,38.69+.67*i,.217),.065,"oxo-stone")
    stack(m, [at(offset(sq, -.3), BODY), at(offset(sq, -.3), CORNICE)], [STONE], STONE, STONE)
    stage = offset(sq, .75)
    stack(m, [at(stage, CORNICE - .1), at(stage, STAGE)], [BRICK], BRICK, STONE)
    cap = offset(sq, 1.9)
    stack(m, [at(cap, STAGE - .1), at(cap, CAP)], [STONE], STONE, STONE)


def build(p):
    from city_landmarks import clip
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    ring = simplify([tuple(q) for q in p["outline"]], .6)
    assert area(ring) > 0
    stack(m, [at(offset(ring, .35), foot), at(offset(ring, .35), PARAPET + .1)], [GLASS], DARK, DARK)   # glazed body behind
    stack(m, [at(offset(ring, .2), foot - .02), at(offset(ring, .2), 4.9)], [DARK], DARK, DARK)        # the plinth
    piers(m, ring, foot + .03, PARAPET + .05)
    proud = offset(ring, -.08)
    for z in SILLS:
        stack(m, [at(proud, z - SPANDREL), at(proud, z)], [BRICK], BRICK, BRICK)
    stack(m, [at(proud, TOP), at(proud, PARAPET - .02)], [STONE], STONE, STONE)                        # the top storey's head
    stack(m, [at(proud, PARAPET), at(proud, ROOF)], [BRICK], BRICK, ("oxo-roof", False))            # the parapet
    zend, west, east = ENDS
    for side in (lambda q: west - q[0], lambda q: q[0] - east):
        bay = clip(ring, side)
        if len(bay) >= 3:
            bay = offset(bay, .02)
            stack(m, [at(bay, ROOF - .3), at(bay, zend - .5), at(offset(bay, -.12), zend - .5), at(offset(bay, -.12), zend)],
                  [BRICK, BRICK, STONE], BRICK, ("oxo-roof", False))
    from city_landmarks import rod
    # Rails on the two river-facing terraces, following the kink in the wharf.
    for a,b in (((-35,5.75),(14.91,12.58)), ((15.08,12.59),(36,13.39))):
        for z in (34.68,35.13,35.57):
            rod(m, (*a,z),(*b,z),.055,"oxo-stone",6)
        n = round(math.dist(a,b)/1.31)
        for i in range(n+1):
            pt = tuple(u+(v-u)*i/n for u,v in zip(a,b))
            rod(m, (*pt,34.21),(*pt,35.62),.068,"oxo-glass",6)
    for x in (-26,-14,12,24):
        roof = [(x-4,-3.3),(x+4,-3.3),(x+4,2.4),(x-4,2.4)]
        stack(m,[at(roof,34.2),at(offset(roof,1.52),35.86)],[GLASS],DARK,STONE)
        for i in range(-3,4):
            rod(m,(x+i,2.46,34.31),(x+i,.821,35.91),.067,"oxo-stone")
    tower(m, ROOF - .25)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE)
