"""The Design Museum, Kensington High Street: the former Commonwealth Institute (Robert Matthew, Johnson-Marshall and Partners,
1960-62; Historic England 1227441, Grade II*), converted for the Design Museum in 2012-16. No lettering.

python tools/assets/build_assets.py west_design_museum

The list entry describes the roof as a central hyperbolic paraboloid flanked by four warps, the first major swept roof in Britain;
that roof is the model. Survey (lm163_west_survey.json "design-museum", OSM way 640554759, run with --route albert-hall): a square
plan about 54 m a side, turned 19.7 degrees clockwise of grid east (AZ). The EA LiDAR DSM, read on a 3 m grid in that frame, gives
the roof's corners: the outer edge rises and falls round the square (NW 13.4, NE 19.2, SE 14.1, SW 18.5 m over the 11.1 m OD
ground) and the central square, about 27 m across, peaks at its NW and SE corners (25.6 m) and dips at its NE and SW corners (12.5 m).
So the centre is one hypar over that inner square, and each warp is ruled straight from an inner edge to the outer edge, the
radiating ribs of the list entry; the four warps meet along the diagonals. The roof is the 2016 re-roofing's copper, weathered
brown (not the original green), its seams drawn as alternating facet strips. The walls stand 1.4 m inside the roof's edge: a glazed
ground storey under grey-blue opaque panels. Details beyond the list entry and the LiDAR are from general knowledge of the building:
no photograph, Street View or 3D Tiles was used. Lane rule: everything stands inside the OSM outline.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west_kit import main, glass, section_slab   # noqa: E402

NAME = "design-museum"
AZ = -19.7
G = 11.12                                  # the ground (survey ground_min), m OD
OUTER = {(-1, 1): 13.4, (1, 1): 19.2, (1, -1): 14.1, (-1, -1): 18.5}    # the roof's outer corners over G, by (sign u, sign v)
INNER = {(-1, 1): 25.6, (1, 1): 12.5, (1, -1): 25.6, (-1, -1): 12.5}    # the central hypar's corners
U0, U1, V0, V1 = -27.05, 26.95, -26.75, 26.65  # the outline, 5 cm inside
HI = 13.5                                  # half the inner square
INSET, THICK, N, K = 1.4, .55, 10, 5        # wall inset, roof thickness, facets per inner side, rings across a warp
COPPER, DARK, UNDER = "w-copper", "w-copper-dark", "w-concrete"


def roof_points():
    """The roof's top surface as an inner (N+1)^2 grid and K+1 square rings of 4N points from the inner square to the outline."""
    def corner(tab, su, sv, u0, u1, v0, v1):
        return ((u0 if su < 0 else u1), (v0 if sv < 0 else v1), G + tab[(su, sv)])

    inner = {k: corner(INNER, *k, -HI, HI, -HI, HI) for k in INNER}
    outer = {k: corner(OUTER, *k, U0, U1, V0, V1) for k in OUTER}

    def bilinear(c, s, t):
        """The point at s along u (0..1) and t along v over corners c."""
        a = [c[(-1, -1)][i] * (1 - s) + c[(1, -1)][i] * s for i in range(3)]
        b = [c[(-1, 1)][i] * (1 - s) + c[(1, 1)][i] * s for i in range(3)]
        return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))

    grid = [[bilinear(inner, i / N, j / N) for i in range(N + 1)] for j in range(N + 1)]
    order = [(-1, -1), (1, -1), (1, 1), (-1, 1)]        # anticlockwise from SW

    def perimeter(c):
        pts = []
        for e in range(4):
            a, b = c[order[e]], c[order[(e + 1) % 4]]
            pts += [tuple(a[i] + (b[i] - a[i]) * k / N for i in range(3)) for k in range(N)]
        return pts
    pi, po = perimeter(inner), perimeter(outer)
    rings = [[tuple(pi[k][i] + (po[k][i] - pi[k][i]) * r / K for i in range(3)) for k in range(4 * N)] for r in range(K + 1)]
    return grid, rings


def head_z(u, v):
    """The roof's top over a point of the wall square. The walls stand on the ring of the warps' rulings at t (about 0.9 of the way
    out), so their heads run straight between that ring's corners."""
    t = (max(abs(u), abs(v)) - HI) / ((U1 - U0 + V1 - V0) / 4 - HI)
    corner = {k: G + INNER[k] + (OUTER[k] - INNER[k]) * t for k in INNER}
    r = max(abs(u), abs(v))
    su, sv = (u / r + 1) / 2, (v / r + 1) / 2          # 0..1 along the square's sides
    return (corner[(-1, -1)] * (1 - su) * (1 - sv) + corner[(1, -1)] * su * (1 - sv) + corner[(-1, 1)] * (1 - su) * sv
            + corner[(1, 1)] * su * sv)


def roof(m):
    grid, rings = roof_points()
    verts, faces, colors = [], [], []
    index = {}

    def vid(p):
        key = (round(p[0], 4), round(p[1], 4))
        if key not in index:
            index[key] = len(verts)
            verts.append(p)
        return index[key]

    def quad(a, b, c, d, color):            # anticlockwise from above; split on the a-c diagonal
        ia, ib, ic, id_ = vid(a), vid(b), vid(c), vid(d)
        faces.extend([(ia, ib, ic), (ia, ic, id_)])
        colors.extend([color, color])
    for j in range(N):
        for i in range(N):
            quad(grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i], COPPER if i % 2 else DARK)
    for r in range(K):
        for k in range(4 * N):
            k1 = (k + 1) % (4 * N)
            quad(rings[r][k], rings[r + 1][k], rings[r + 1][k1], rings[r][k1], COPPER if k % 2 else DARK)
    top = len(verts)
    # the underside: the same surface THICK lower, faces reversed; then the edge band round the outline
    verts += [(x, y, z - THICK) for x, y, z in verts]
    faces += [tuple(i + top for i in reversed(f)) for f in faces]
    colors += [UNDER] * (len(colors))
    edge = [index[(round(p[0], 4), round(p[1], 4))] for p in rings[K]]
    for k in range(4 * N):
        a, b = edge[k], edge[(k + 1) % (4 * N)]
        faces.append((a + top, b + top, b, a))
        colors.append(DARK)
    m.add(verts, faces, colors)
    return grid, rings


def walls(m, grid, rings):
    """The four walls, INSET inside the roof's edge, each a slab in its own plane whose head runs 0.3 m up into the roof's
    underside; a glazed ground storey and grey-blue panels above."""
    import math
    base = G - .35
    for i in range(4):
        # the walls along u stand 2 cm further in and stop 0.2 m short, inside the walls along v: no shared planes at the corners
        d, trim = (INSET + .02, .2) if i % 2 == 0 else (INSET, 0)
        a0, a1, b0, b1 = U0 + d, U1 - d, V0 + d, V1 - d
        pa, pb = [((a0, b0), (a1, b0)), ((a1, b0), (a1, b1)), ((a1, b1), (a0, b1)), ((a0, b1), (a0, b0))][i]
        L0 = math.dist(pa, pb)
        ux, uy = (pb[0] - pa[0]) / L0, (pb[1] - pa[1]) / L0
        pa, pb = (pa[0] + ux * trim, pa[1] + uy * trim), (pb[0] - ux * trim, pb[1] - uy * trim)
        L = math.dist(pa, pb)
        ux, uy = (pb[0] - pa[0]) / L, (pb[1] - pa[1]) / L
        nx, ny = uy, -ux                                       # outward (the ring runs anticlockwise)
        pts = [0, 1]
        head = [(L * s, head_z(pa[0] + ux * L * s, pa[1] + uy * L * s) - THICK + .3) for s in pts]
        sec = [(0, base), (L, base)] + list(reversed(head))
        start = len(m.verts)
        section_slab(m, sec, 0, .45, "w-panel")             # wall plane: y 0 at the face, inward positive
        # the glazed ground storey and two bands of panes above, each a pane standing 2 cm proud of the face
        for z0, z1 in ((G + .4, G + 4.2), (G + 5.6, G + 8.4)):
            n = int((L - 2) // 3.2)
            for j in range(n):
                x = 1 + (L - 2) * (j + .5) / n
                glass(m, [(x - 1.35, z0), (x + 1.35, z0), (x + 1.35, z1), (x - 1.35, z1)], -.02, .05)
        m.box(L / 2, -.04, G + 4.25, L - .4, .12, .5, "w-concrete")   # the band over the ground storey
        # into the plan: x along the side from pa, y inward
        m.verts[start:] = [(pa[0] + ux * x - nx * y, pa[1] + uy * x - ny * y, z) for x, y, z in m.verts[start:]]


def build(m, p, ring):
    grid, rings = roof(m)
    walls(m, grid, rings)
    # the ground-floor slab, filling the plan to the lowest ground under the walls
    from city_landmarks import box
    box(m, U0 + INSET + .3, U1 - INSET - .3, V0 + INSET + .3, V1 - INSET - .3, p["ground_min"] - .4, G + .2, "w-concrete")


if __name__ == "__main__":
    main(NAME, build, AZ)
