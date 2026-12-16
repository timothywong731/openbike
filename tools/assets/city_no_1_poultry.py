"""No 1 Poultry (James Stirling, Michael Wilford and Associates, 1994-98; Historic England 1428881, Grade II*), from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_no_1_poultry.py

The plan is the OSM outline (way 143412191, lm162_city_survey.json), used as it is: the wedge between Queen Victoria Street (south-east)
and Poultry (north), its prow pointing east-north-east at Bank junction. Built square to the Queen Victoria Street side (37 degrees
round from the survey frame: +u runs east-north-east, +v north-north-west). The heights are the EA LiDAR DSM over it, above the ground
at 12.9 m OD: the main mass 29-33 m, the upper storey at the west end to 36 m. The list entry gives the composition: walls in broad
horizontal bands of pink and yellow sandstone, square windows set in them, a recessed ground floor of shopfronts between piers, and
the round turret over the prow at Bank. The turret's height, the band rhythm and the window grid are stylised from look-only Commons
photographs; the turret stops at the main roof's height, as the DSM shows. The open drum court inside the block is left out: it
cannot be seen from the street. No lettering, no clock face. Bands and windows stand at most 0.12 m proud of the outline, and only
above the ground floor, which is set 0.3 m inside it.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lm162_city import run, turn, turn_mesh

NAME = "no-1-poultry"
FINISH = {"np-pink": "c07a6a", "np-yellow": "dcc38a", "np-dark": "3a3d44", "np-roof": "8b8a8f", "lm-pane": "3b4a55"}
INSCRIPTIONS = {}
THETA = 37.0

TOP, UPPER = 29.0, 32.8
TURRET = (46.0, -13.6, 5.0)
SETBACK = [(-38.0, -16.0), (-12.0, -16.0), (-12.0, 10.0), (-24.0, 14.0), (-30.0, 4.0)]


def offset(pts, d):
    """A CCW polygon moved d outward (negative: inward), mitred, the mitre held to 3 d at sharp corners."""
    out = []
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
        n1 = (by - ay, ax - bx)
        n2 = (cy - by, bx - cx)
        l1, l2 = math.hypot(*n1), math.hypot(*n2)
        n1, n2 = (n1[0] / l1, n1[1] / l1), (n2[0] / l2, n2[1] / l2)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        lm = math.hypot(mx, my) or 1.0
        mx, my = mx / lm, my / lm
        k = min(abs(d) * 3, abs(d) / max(.2, mx * n1[0] + my * n1[1]))
        out.append((bx + mx * k * (1 if d > 0 else -1), by + my * k * (1 if d > 0 else -1)))
    return out


def build(p):
    from city_landmarks import ccw, lathe, prism
    from urban import KitMesh
    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .3
    P, Y, K = "np-pink", "np-yellow", "np-dark"
    plan = ccw(turn([tuple(q) for q in p["outline"]], -THETA))

    # the recessed ground floor and the piers between its shopfronts
    prism(m, offset(plan, -.3), base, g + 4.3, K)
    edges = [(a, b) for a, b in zip(plan, plan[1:] + plan[:1]) if math.dist(a, b) >= 4.0]
    for j, (a, b) in enumerate(edges):
        L = math.dist(a, b)
        ex, ey = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = ey, -ex                                                       # outward, the plan running CCW
        bays = max(1, int((L - .8) / 3.2))
        for i in range(bays + 1):
            t = .4 + (L - .8) * i / bays
            cx, cy = a[0] + ex * t, a[1] + ey * t
            pier = [(cx + ex * s - nx * dn, cy + ey * s - ny * dn) for s, dn in ((-.4, .32), (.4, .32), (.4, .01), (-.4, .01))]
            prism(m, pier, base - .02 - .006 * (j % 2), g + 4.35 + .006 * (j % 2), P)   # neighbours' corner piers stagger
        # the windows: a 3.2 m grid on six floors, standing in front of the bands
        for i in range(bays):
            t = .4 + (L - .8) * (i + .5) / bays
            cx, cy = a[0] + ex * t, a[1] + ey * t
            for k in range(6):
                z0 = g + 5.45 + 3.8 * k
                pane = [(cx + ex * s + nx * dn, cy + ey * s + ny * dn) for s, dn in ((-.75, -.03), (.75, -.03), (.75, .12), (-.75, .12))]
                prism(m, pane, z0, z0 + 1.95, "lm-pane", True)

    # the main mass in pink, yellow bands standing 0.08 proud, a yellow cornice
    prism(m, plan, g + 4.2, g + TOP, P)
    band = offset(plan, .08)
    z = g + 4.4
    while z + .65 < g + TOP - .6:
        prism(m, band, z, z + .65, Y)
        z += 1.3
    prism(m, offset(plan, .15), g + TOP - .55, g + TOP + .5, Y)
    prism(m, offset(plan, -.6), g + TOP + .45, g + TOP + .62, "np-roof")   # the roof, inside the parapet

    # the upper storey at the west end
    prism(m, SETBACK, g + TOP + .4, g + UPPER, P)
    prism(m, offset(ccw(SETBACK), .12), g + UPPER - .02, g + UPPER + .5, Y)
    for a, b in zip(SETBACK, SETBACK[1:] + SETBACK[:1]):
        L = math.dist(a, b)
        ex, ey = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for i in range(int(L / 3.2)):
            t = (i + .5) / int(L / 3.2) * L
            cx, cy = a[0] + ex * t, a[1] + ey * t
            pane = [(cx + ex * s + ey * dn, cy + ey * s - ex * dn) for s, dn in ((-.75, -.03), (.75, -.03), (.75, .12), (-.75, .12))]
            prism(m, pane, g + TOP + 1.0, g + TOP + 2.9, "lm-pane", True)
    # the round turret over the prow, banded the same way, its flat crown
    tx, ty, tr = TURRET
    lathe(m, tx, ty, [(g + 4.25, tr), (g + TOP + 3.0, tr)], P, 24)
    z = g + 4.43
    while z + .65 < g + TOP + 2.4:
        lathe(m, tx, ty, [(z, tr + .08), (z + .65, tr + .08)], Y, 24)
        z += 1.3
    for k in range(8):                                                          # its windows, ringed round it
        a = math.tau * (k + .5) / 8
        for j in range(6):
            z0 = g + 5.45 + 3.8 * j
            cx, cy = tx + (tr - .03) * math.cos(a), ty + (tr - .03) * math.sin(a)
            ex, ey = -math.sin(a), math.cos(a)
            nx, ny = math.cos(a), math.sin(a)
            pane = [(cx + ex * s + nx * dn, cy + ey * s + ny * dn) for s, dn in ((-.7, -.05), (.7, -.05), (.7, .2), (-.7, .2))]
            prism(m, pane, z0, z0 + 1.95, "lm-pane", True)
    lathe(m, tx, ty, [(g + TOP + 2.95, tr + .35), (g + TOP + 3.7, tr + .35)], Y, 24)
    lathe(m, tx, ty, [(g + TOP + 3.65, 2.2), (g + TOP + 5.2, 2.2), (g + TOP + 5.2, 2.5), (g + TOP + 5.6, 2.5)], K, 12)
    return turn_mesh(m, THETA)


if __name__ == "__main__":
    run(NAME, build, FINISH)
