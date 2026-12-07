"""Build the rideable Wellington Arch (Decimus Burton, 1826-30; NHLE 1278092) from open references.

Plan: OSM way 24923117 and the EA 1 m LiDAR DSM (cornice about 16 x 18 m at 15.0 m above the pavement, attic about
10 x 14 m at 18.6-18.9 m, the quadriga plinth 7 m wide at 19.6-19.9 m). Elevations: Wikimedia Commons and Geograph photos,
look-only (content/landmarks/SOURCES.md). The west and east faces carry coupled fluted Corinthian columns standing proud of
the piers, with set-back end bays and a corner column; the entablature breaks forward over the columns; roundels sit at
capital height; a plain attic carries a two-step plinth. The side faces are plain ashlar with a door, a window, a relief
panel and three roundels. The bronze quadriga is a separate statue GLB (game/assets/manifest/statues-hpc.json) standing on
PLINTH_TOP and facing west down the passage.

Local axes (Landmark azimuth -90.44): x runs north to south across the faces, y west to east along the passage.
"""
import math
import sys
from pathlib import Path

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_landmarks import GRAPH, Landmark, bvh, check_ribbon, cornice, write

GROUND = 14.28
ORIGIN = (528445.05, 179799.05)
AZIMUTH = -90.44
HALF_OPEN, SPRING = 2.45, 6.1           # a 4.9 m passage; crown 8.55 m
PIER_X, PIER_Y = 7.6, 6.55              # the projecting piers that carry the coupled columns
END_X, END_Y = 9.2, 5.1                 # the set-back end bays (side walls at x = +-END_X)
COLUMNS, COL_Y, CORNER = (3.75, 6.45), 7.25, (8.65, 5.8)
R = .5                                  # column radius
CAPITAL, CORNICE, ATTIC = 12.2, 13.6, 15.0
PLINTH_TOP = GROUND + 19.6              # the quadriga stands here (statues-hpc.json)
# tones: Portland stone, its lit and shaded faces, bronze plaques, gate green, dark openings
PALETTE = "b9ab92 c3b59b a39580 59504e 2f4a3c 30302e"   # Portland stone, a step darker than Apsley Gate's: the sunlit east face stays under bloom
LAYERS = [(0, .16, .01, 2), (.16, .23, .12, 0), (.39, .13, .22, 1), (.52, .065, .28, 2), (.585, .095, .25, 1)]


def ledge(m, x0, x1, y0, y1, z, s, grow):
    """park_landmarks.cornice with lips only on the sides that show (grow: -x, +x, -y, +y), so neighbouring breaks never overlap."""
    for dz, h, lip, tone in LAYERS:
        p = lip*s
        m.box(x0-p*grow[0], x1+p*grow[1], y0-p*grow[2], y1+p*grow[3], z+dz*s, z+(dz+h)*s, tone)


def disc(m, centre, axis, r, depth, tone, sides=12):
    """A round boss on a wall facing axis ("+x", "-y", ...): the back face on the wall, `depth` proud of it."""
    sign = 1 if axis[0] == "+" else -1
    ring = [(r*math.cos(math.tau*i/sides), r*math.sin(math.tau*i/sides)) for i in range(sides)]
    cx, cy, cz = centre
    verts = [(cx+sign*d, cy+u, cz+v) if axis[1] == "x" else (cx+u, cy+sign*d, cz+v) for d in (0, depth) for u, v in ring]
    faces = [tuple(range(sides)), tuple(reversed(range(sides, 2*sides)))]
    faces += [(i, (i+1) % sides, (i+1) % sides+sides, i+sides) for i in range(sides)]
    m.add(verts, faces, tone)           # prepare_mesh turns every closed part's normals outward


def podium(m, x0, x1, wall, front, lip_x):
    """Base course, die and cap from the wall face to the front, the mouldings lipped on the front and lip_x (-x, +x)."""
    g = GROUND
    y0, y1 = sorted((wall, front))
    ly0, ly1 = (.1, 0) if front < wall else (0, .1)
    m.box(x0-lip_x[0], x1+lip_x[1], y0-ly0, y1+ly1, g-.3, g+.35, 2)
    m.box(x0, x1, y0, y1, g+.35, g+1.95, 0)
    m.box(x0-lip_x[0], x1+lip_x[1], y0-ly0, y1+ly1, g+1.95, g+2.2, 1)


def column(m, x, y):
    base, top = GROUND+2.2, GROUND+CAPITAL
    m.box(x-.68, x+.68, y-.68, y+.68, base, base+.2, 1)
    m.rings(x, y, [(base+.2, .64, .64), (base+.34, .64, .64), (base+.42, .56, .56), (base+.55, .56, .56)], 16, 1)
    shaft = top-1.25
    m.rings(x, y, [(base+.55, R, R), (shaft, R*.86, R*.86)], 24, 0, fluted=True)
    m.rings(x, y, [(shaft-.02, R*.92, R*.92), (shaft+.08, R*.92, R*.92), (top-.3, R*1.3, R*1.3)], 12, 1)
    for i in range(8):                  # two tiers of acanthus and the corner volutes
        a = math.tau*(i+.5)/8
        dx, dy = math.cos(a), math.sin(a)
        m.oval(x+R*.95*dx, y+R*.95*dy, shaft+.32, .2, .2, .28, 1)
        m.oval(x+R*1.12*dx, y+R*1.12*dy, shaft+.68, .2, .2, .26, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.oval(x+sx*.62, y+sy*.62, top-.42, .15, .15, .17, 1)
    m.box(x-.7, x+.7, y-.7, y+.7, top-.3, top, 1)    # just meets the wall behind: no coplanar overlap


def side_face(m, s):
    """North (s=-1) or south (s=+1) face: base course, door, window, relief panel, three roundels."""
    g, w = GROUND, s*END_X

    def slab(depth, y0, y1, z0, z1, tone):
        a, b = sorted((w, w+s*depth))
        m.box(a, b, y0, y1, z0, z1, tone)
    slab(.1, -(END_Y-.02), END_Y-.02, g-.3, g+.35, 2)
    slab(.05, -3.9, -2.7, g+.35, g+3.29, 5)
    for y0, y1 in ((-4.15, -3.9), (-2.7, -2.45)):
        slab(.12, y0, y1, g+.35, g+3.55, 1)
    slab(.14, -4.2, -2.4, g+3.55, g+3.8, 1)
    slab(.05, -1.25, -.65, g+3.4, g+6.2, 5)
    slab(.1, -2.4, 2.4, g+9.2, g+10.3, 2)
    for i in range(5):                  # the relief's figures
        m.oval(w+s*.1, -1.8+.9*i, g+9.75, .07, .2, .4, 1)
    for y in (-2.6, 0, 2.6):
        disc(m, (w, y, g+11.2), ("+" if s > 0 else "-")+"x", .42, .1, 1)
        m.oval(w+s*.1, y, g+11.2, .06, .16, .16, 2)


def west_east_face(m, f):
    """The west (f=-1) or east (f=+1) face: podiums, columns, plaques, roundels, imposts, archivolt and keystone."""
    g, axis = GROUND, ("+" if f > 0 else "-")+"y"
    for s in (-1, 1):
        a, b = sorted((s*HALF_OPEN, s*PIER_X))
        podium(m, a, b, f*PIER_Y, f*(COL_Y+.7), (.1, .1))
        a, b = sorted((s*PIER_X, s*END_X))
        podium(m, a, b, f*END_Y, f*(CORNER[1]+.65), (.1, 0) if s < 0 else (0, .1))
        for cx in COLUMNS:
            column(m, s*cx, f*COL_Y)
        column(m, s*CORNER[0], f*CORNER[1])
        a, b = sorted((s*4.5, s*5.7))   # bronze plaque between the coupled columns
        m.box(a, b, *sorted((f*PIER_Y, f*(PIER_Y+.05))), g+2.9, g+3.5, 3)
        for x in (1.75, 5.1):
            disc(m, (s*x, f*PIER_Y, g+11.2), axis, .42, .1, 1)
            m.oval(s*x, f*(PIER_Y+.1), g+11.2, .16, .06, .16, 2)
        a, b = sorted((s*HALF_OPEN, s*3.15))
        m.box(a, b, *sorted((f*PIER_Y, f*(PIER_Y+.18))), g+5.85, g+SPRING, 1)
    disc(m, (0, f*PIER_Y, g+11.2), axis, .42, .1, 1)
    m.oval(0, f*(PIER_Y+.1), g+11.2, .16, .06, .16, 2)
    inner = [((HALF_OPEN+.01)*math.cos(a), g+SPRING+(HALF_OPEN+.01)*math.sin(a)) for a in (math.pi*(1-i/24) for i in range(25))]
    outer = [(2.95*math.cos(a), g+SPRING+2.95*math.sin(a)) for a in (math.pi*i/24 for i in range(25))]
    m.profile(inner + outer, *sorted((f*PIER_Y, f*(PIER_Y+.12))), 1)
    m.profile([(-.28, g+SPRING+2.3), (.28, g+SPRING+2.3), (.38, g+SPRING+3.15), (-.38, g+SPRING+3.15)],
              *sorted((f*(PIER_Y+.02), f*(PIER_Y+.2))), 1)
    k, face = (ATTIC-CORNICE)/.68, COL_Y+R-.05   # ledge scale; the frieze face
    for i in range(26):                 # modillions: from the bed moulding's face to just short of the corona's, under its soffit
        x = -PIER_X+.3+i*(2*PIER_X-.6)/25
        m.box(x-.09, x+.09, *sorted((f*(face+.12*k), f*(face+.22*k-.03))), g+CORNICE+.6, g+CORNICE+.39*k, 2)


def architecture(m):
    g = GROUND
    # The core: the central piers with the passage cut through, then the set-back end bays.
    arc = [(HALF_OPEN*math.cos(a), g+SPRING+HALF_OPEN*math.sin(a)) for a in (math.pi*(1-i/24) for i in range(25))]
    m.profile([(-PIER_X, g-.5), (-HALF_OPEN, g-.5)] + arc + [(HALF_OPEN, g-.5), (PIER_X, g-.5), (PIER_X, g+CAPITAL), (-PIER_X, g+CAPITAL)],
              -PIER_Y, PIER_Y, 0)
    for s in (-1, 1):
        a, b = sorted((s*PIER_X, s*END_X))
        m.box(a, b, -END_Y, END_Y, g-.5, g+CAPITAL, 0)
        side_face(m, s)
    for f in (-1, 1):
        west_east_face(m, f)
    # The entablature breaks forward over the coupled columns; the end bays' runs back to the corner columns.
    front, end = COL_Y+R, CORNER[1]+R
    m.box(-PIER_X, PIER_X, -front, front, g+CAPITAL, g+CAPITAL+.7, 1)
    m.box(-PIER_X, PIER_X, -(front-.05), front-.05, g+CAPITAL+.7, g+CORNICE, 0)
    ledge(m, -PIER_X, PIER_X, -(front-.05), front-.05, g+CORNICE, (ATTIC-CORNICE)/.68, (0, 0, 1, 1))
    for s in (-1, 1):
        a, b = sorted((s*PIER_X, s*(END_X+.05)))
        m.box(a, b, -end, end, g+CAPITAL, g+CAPITAL+.7, 1)
        a, b = sorted((s*PIER_X, s*END_X))
        m.box(a, b, -(end-.05), end-.05, g+CAPITAL+.7, g+CORNICE, 0)
        ledge(m, a, b, -(end-.05), end-.05, g+CORNICE, (ATTIC-CORNICE)/.68, (1, 0, 1, 1) if s < 0 else (0, 1, 1, 1))
    # The attic and the quadriga's two-step plinth.
    m.box(-7.4, 7.4, -4.9, 4.9, g+ATTIC, g+ATTIC+.6, 2)
    m.box(-7.0, 7.0, -4.5, 4.5, g+ATTIC+.6, g+18.6, 0)
    cornice(m, -7.0, 7.0, -4.5, 4.5, g+18.6, .3/.68)
    m.box(-3.5, 3.5, -4.2, 4.2, g+18.9, g+19.25, 2)
    m.box(-3.3, 3.3, -3.95, 3.95, g+19.25, PLINTH_TOP, 1)


def passage(m):
    g = GROUND
    for s in (-1, 1):                   # impost band along the passage walls
        a, b = sorted((s*(HALF_OPEN-.12), s*HALF_OPEN))
        m.box(a, b, -(PIER_Y-.02), PIER_Y-.02, g+5.9, g+SPRING, 1)
    # Coffers follow the curve through the vault and leave the full cycling envelope open.
    for k in range(9):
        y = -5.4+1.35*k
        for i in range(9):
            c = math.pi*(i+.5)/9
            a, b = c-.13, c+.13
            poly = [(r*math.cos(t), g+SPRING+r*math.sin(t))
                    for r, t in ((HALF_OPEN-.05, a), (HALF_OPEN+.02, a), (HALF_OPEN+.02, b), (HALF_OPEN-.05, b))]
            m.profile(poly, y-.5, y+.5, 2)
    # The green gates stand open, folded back against the passage walls at both ends.
    for f in (-1, 1):
        for s in (-1, 1):
            x0, x1 = sorted((s*(HALF_OPEN-.08), s*HALF_OPEN))
            y0, y1 = sorted((f*(PIER_Y-.15), f*(PIER_Y-2.55)))
            top = g+5.4
            for ya, yb in ((y0, y0+.1), (y1-.1, y1)):
                m.box(x0, x1, ya, yb, g, top, 4, "Iron")
            for za, zb in ((g, g+.12), (g+2.4, g+2.5), (top-.12, top)):
                m.box(x0+.01, x1-.01, y0+.1, y1-.1, za, zb, 4, "Iron")   # inset: no edge shared with the stiles
            b0, b1 = sorted((s*(HALF_OPEN-.06), s*(HALF_OPEN-.02)))
            for j in range(1, 12):
                y = y0+(y1-y0)*j/12
                m.box(b0, b1, y-.02, y+.02, g+.12, top-.12, 4, "Iron")


def prepare_mesh(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv = mesh.uv_layers.new(name="Stone coordinates")
    for p in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(p.normal[i]))
        for li in p.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((v.y, v.z), (v.x, v.z), (v.x, v.y))[axis]


def main():
    m = Landmark("wellington-arch", ORIGIN, AZIMUTH, "1056_359", PALETTE)
    architecture(m)
    passage(m)
    tree, verts, triangles = bvh(m)
    path = next(e for e in GRAPH["edges"] if e["id"] == "wellington-arch")
    points = [(p["e"], p["n"], p["h"]) for p in path["points"]]
    check_ribbon(m, tree, points, path["widthM"], 6, (-8.4, 8.4, -3.3, 3.3))
    assert 5000 < triangles <= 50000, triangles      # art bible: hero landmark LOD0
    top = max(p[2] for p in verts)
    assert abs(top-PLINTH_TOP) < 1e-6, top           # only the statue stands above the plinth
    print(f"Wellington Arch: {triangles} triangles; plinth top {PLINTH_TOP-GROUND:.2f} m above the pavement ({PLINTH_TOP:.2f})")
    write(m, prepare_mesh)


if __name__ == "__main__":
    main()
