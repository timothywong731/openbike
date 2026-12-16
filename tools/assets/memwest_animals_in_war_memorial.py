"""The Animals in War Memorial, Park Lane at Brook Gate (David Backhouse, sculptor; unveiled 24 November 2004): a curved Portland
stone wall carved in relief with the animals that served alongside the forces, a gap in it and steps up through the gap; two
heavily laden bronze mules climb the steps toward it, and beyond the wall a bronze horse and a dog walk away. OSM way 1482687218
(historic=monument, not a building: the curved band of the wall and its lower inner tier), so the model is sited on it and
replaces nothing; the survey outline is that way.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memwest_animals_in_war_memorial.py

Built in the survey frame on the OSM band: the main wall along its outer (north-west) edge, a low inner tier along its inner edge,
the concave face toward Park Lane. The wall's top is the EA 1 m LiDAR DSM's, about 30.3 m OD (the trees round it put the survey's
top higher); its thickness, the inner tier, the gap's place and width (1.9 m, just east of the wall's crown), the steps, the reliefs'
choice and places and the figures' poses are estimated. The west end of the band is drawn straight (within 0.3 m of the OSM
points) to carry the two inscriptions, ANIMALS IN WAR and THEY HAD NO CHOICE (Wikipedia). The longer dedication is left off. The
figures are simple faceted massing (no image pipeline). Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "animals-in-war-memorial"
OSM = "way 1482687218"
WALL = "limestone"
OUTLINE_BNG = [(527958.34, 180738.65), (527956.97, 180738.33), (527955.28, 180737.57), (527953.64, 180736.56), (527952.14, 180735.04),
               (527950.98, 180733.24), (527950.29, 180731.79), (527949.92, 180730.38), (527949.78, 180728.06), (527950.0, 180725.9),
               (527953.91, 180727.59), (527953.85, 180729.13), (527953.89, 180730.76), (527954.56, 180732.81), (527955.92, 180734.4),
               (527957.48, 180735.68), (527959.54, 180736.36), (527961.28, 180736.11), (527962.49, 180735.52), (527963.95, 180734.61),
               (527964.99, 180736.5), (527963.62, 180737.58), (527962.46, 180738.15), (527961.39, 180738.56), (527959.94, 180738.64)]
OUTER = OUTLINE_BNG[20:] + OUTLINE_BNG[:7] + OUTLINE_BNG[9:10]      # east end, the crown, the straight west end (points 7, 8 dropped)
INNER = OUTLINE_BNG[19:9:-1]                                          # the inner edge, run the same way
TOP = 30.3
INSCRIPTIONS = {"animals-in-war-memorial": [
    ("ANIMALS IN WAR", "Wikipedia, Animals in War Memorial: the memorial's title, carved on the wall"),
    ("THEY HAD NO CHOICE", "Wikipedia, Animals in War Memorial: the second, smaller inscription"),
]}
TOPS = {"animals-in-war-memorial": (30.3, "the wall's coping, about 30.3 m OD in the LiDAR DSM; the survey's top is the trees round it")}
BUDGET = 15000
FINISH = {"aw-portland": "ddd3bf", "aw-portland-shade": "c8bea9", "aw-relief": "e6ddca", "aw-bronze": "4a4440", "aw-step": "cfc6b3",
          "aw-letter": "8f877a"}
STONE, SHADE, RELIEF, BRONZE, STEP, LETTER = "aw-portland", "aw-portland-shade", "aw-relief", "aw-bronze", "aw-step", "aw-letter"
GAP = 1.9


def build(p):
    from _lettering import inscription
    from _memwest_kit import KitMesh, grade, horse, local, prism, put, ribbon, solid

    outer = [local(p, *q) for q in OUTER]
    inner = [local(p, *q) for q in INNER]
    m = KitMesh()
    lo = p["ground_min"] - .3

    # the gap: just east of the crown (outer point 5, the band's northmost), its centreline square to the wall there
    k = 5
    (ax, ay), (bx, by) = outer[k - 1], outer[k]
    L = math.dist(outer[k - 1], outer[k])
    t = ((bx - ax) / L, (by - ay) / L)                       # along the wall, east to west
    nrm = (t[1], -t[0])                                      # out of the band, north-west (the wall's back)
    g = (bx - t[0] * 1.3, by - t[1] * 1.3)                   # the gap's centre on the outer edge

    def cut(line):
        """The line's parts east and west of the gap: its points' along-wall distance from g, cut at +-GAP/2."""
        d = [(x - g[0]) * t[0] + (y - g[1]) * t[1] for x, y in line]
        east, west = [], []
        for i, q in enumerate(line):
            if i and (d[i - 1] + GAP / 2) * (d[i] + GAP / 2) < 0:
                f = (-GAP / 2 - d[i - 1]) / (d[i] - d[i - 1])
                east.append((line[i - 1][0] + (q[0] - line[i - 1][0]) * f, line[i - 1][1] + (q[1] - line[i - 1][1]) * f))
            if i and (d[i - 1] - GAP / 2) * (d[i] - GAP / 2) < 0:
                f = (GAP / 2 - d[i - 1]) / (d[i] - d[i - 1])
                west.append((line[i - 1][0] + (q[0] - line[i - 1][0]) * f, line[i - 1][1] + (q[1] - line[i - 1][1]) * f))
            (east if d[i] < -GAP / 2 else west if d[i] > GAP / 2 else []).append(q)
        return east, west

    def longer(line, d=.02):
        """line run on d past both ends (a coping's ends clear of the wall's)."""
        (a, b), (c, e) = line[:2], line[-2:]
        la, lb = math.dist(a, b), math.dist(c, e)
        return ([(a[0] + (a[0] - b[0]) * d / la, a[1] + (a[1] - b[1]) * d / la)] + line[1:-1]
                + [(e[0] + (e[0] - c[0]) * d / lb, e[1] + (e[1] - c[1]) * d / lb)])

    # ---- the main wall, 0.9 m thick inside the band's outer edge, in two lengths either side of the gap; a coping on each
    for part in cut(outer):
        ribbon(m, part, .02, .92, lo, TOP - .16, STONE)
        ribbon(m, longer(part), -.02, .96, TOP - .18, TOP, SHADE)
    # the inner tier: a low wall along the band's inner edge, 0.6 m thick, its top 0.5 m over the grass in front
    itop = max(grade(p, x, y) for x, y in inner) + .5
    for part in cut(inner):
        ribbon(m, part, -.6, 0, lo, itop - .06, STONE)
        ribbon(m, longer(part), -.63, .03, itop - .08, itop, SHADE)

    # ---- the steps up through the gap, from the grass in front of the inner tier to the higher ground behind the wall
    gi = min(inner, key=lambda q: abs((q[0] - g[0]) * t[0] + (q[1] - g[1]) * t[1]))
    s0 = (gi[0] - g[0]) * nrm[0] + (gi[1] - g[1]) * nrm[1] - .8     # where they start, measured along nrm from g
    s1 = 1.2
    z0 = grade(p, g[0] + nrm[0] * s0, g[1] + nrm[1] * s0)
    z1 = grade(p, g[0] + nrm[0] * s1, g[1] + nrm[1] * s1) + .05
    n = max(3, round((z1 - z0) / .16))
    rise, run = (z1 - z0) / n, (s1 - s0) / n
    for i in range(n):
        # each tread a block from its nosing to the top; the blocks nest (each 4 mm narrower, 3 mm longer, 1 cm deeper)
        a, b, w = s0 + run * i, s1 + .003 * i, GAP / 2 - .03 - .002 * i
        q = [(g[0] + nrm[0] * s + t[0] * u, g[1] + nrm[1] * s + t[1] * u) for s, u in ((a, -w), (b, -w), (b, w), (a, w))]
        prism(m, q, lo - .01 * i, z0 + rise * (i + 1), STEP)
    pitch = math.atan2(rise, run)

    def climbing(scale, laden=True):
        h = horse(BRONZE, gait="climb", neck_up=-.15)
        if laden:                                             # panniers and a load lashed on top
            for s in (-1, 1):
                h.box(s * .42, -.05, .95, .26, .8, .5, BRONZE)
            h.box(0, -.05, 1.5, .62, .7, .32, BRONZE)
        c, s_ = math.cos(pitch), math.sin(pitch)
        h.verts = [(x, y * c - z * s_, y * s_ + z * c) for x, y, z in h.verts]   # pitched up the flight
        return h, scale

    turn = math.atan2(nrm[1], nrm[0]) - math.pi / 2           # a figure's +y along nrm
    for along, side in ((.3, -.25), (.72, .3)):               # the two mules, the second a little behind and to one side
        s = s0 + (s1 - s0) * along
        h, k_ = climbing(.82)
        zf = z0 + (s - s0) / run * rise - .1
        put(m, h, turn, g[0] + nrm[0] * s + t[0] * side, g[1] + nrm[1] * s + t[1] * side, zf, k_)

    # ---- beyond the wall, on the higher ground: the horse walking away, the dog at its side looking back
    hx, hy = g[0] + nrm[0] * 4.2 + t[0] * .6, g[1] + nrm[1] * 4.2 + t[1] * .6
    put(m, horse(BRONZE), turn - .25, hx, hy, min(grade(p, hx + dx, hy + dy) for dx in (-1, 1) for dy in (-1, 1)) - .05)
    dx_, dy_ = hx - t[0] * 1.1 - nrm[0] * .3, hy - t[1] * 1.1 - nrm[1] * .3
    put(m, dog(BRONZE), turn - .25 + math.pi * .85, dx_, dy_, grade(p, dx_, dy_) - .04)

    # ---- the reliefs on the concave face: a frieze of animals, flattened to 6 cm, east of the gap and between the gap and the
    # straight west end
    def relief(i0, f, k_, height, flip=False):
        (ax, ay), (bx, by) = outer[i0], outer[i0 + 1]
        L = math.dist(outer[i0], outer[i0 + 1])
        tx, ty = (bx - ax) / L, (by - ay) / L
        nx, ny = -ty, tx                                      # into the band, toward the face's viewer
        cx, cy = ax + tx * L * f + nx * .92, ay + ty * L * f + ny * .92
        base = max(grade(p, cx + nx, cy + ny), itop) + height
        # A continuous carved silhouette keeps the shallow relief free of overlapping limb faces.
        profile = [(-1.12, .55), (-1, 1.4), (-.75, 1.59), (.36, 1.54), (.87, 2.03), (.92, 2.24),
                   (1.03, 2.05), (1.18, 2.19), (1.2, 1.96), (1.55, 1.63), (1.42, 1.5), (1.08, 1.64),
                   (.82, 1.08), (1.05, .64), (.85, .12), (.72, .12), (.87, .6), (.57, .9), (.48, .04),
                   (.3, .04), (.36, .96), (-.49, .96), (-.38, .52), (-.63, .05), (-.81, .05),
                   (-.57, .54), (-.76, .9), (-.93, .12), (-1.07, .12), (-.87, 1.21)]
        scale = -k_ if flip else k_
        solid(m, [[(cx + tx * y * scale + nx * d, cy + ty * y * scale + ny * d, base + z * k_)
                   for y, z in profile] for d in (-.04, .06)], RELIEF)
    for i0, k_, hgt, flip in ((1, .55, .3, False), (2, .38, .5, False), (5, .58, .25, True), (6, .42, .55, True),
                              (7, .6, .3, True), (8, .4, .6, False), (9, .58, .3, True), (10, .44, .5, False)):
        relief(i0, .5, k_, hgt, flip)

    # ---- the inscriptions on the straight west end (last outer segment), reading north along the face
    (ax, ay), (bx, by) = outer[-2], outer[-1]
    L = math.dist(outer[-2], outer[-1])
    tx, ty = (bx - ax) / L, (by - ay) / L
    nx, ny = -ty, tx
    fx, fy = ax + tx * L / 2 + nx * .92, ay + ty * L / 2 + ny * .92
    ang = math.atan2(nx, -ny)
    for words, z, cap in (("ANIMALS IN WAR", TOP - .62, .3), ("THEY HAD NO CHOICE", TOP - 1.25, .16)):
        lt = KitMesh()
        inscription(lt, words, L - .8, 0, 0, LETTER, cap=cap)
        put(m, lt, ang, fx, fy, z)
    return m


def dog(c):
    """A dog about 0.6 m at the shoulder, facing +y."""
    from _memwest_kit import KitMesh
    d = KitMesh()
    d.beam((0, -.38, .5), (0, .3, .54), .14, c, 6, tip=.12)                   # the body
    d.beam((0, .26, .56), (0, .42, .78), .08, c, 5)                          # the neck
    d.beam((0, .38, .8), (0, .62, .74), .08, c, 5, tip=.04)                  # the head
    for s in (-1, 1):
        d.beam((s * .03, .42, .8), (s * .06, .37, .95), .025, c, 4, tip=.01)  # the ears
        for y in (.22, -.3):
            d.beam((s * .07, y, .48), (s * .07, y + .02, .02), .035, c, 4)   # the legs
    d.beam((0, -.3, .55), (0, -.62, .7), .03, c, 4, tip=.015)                # the tail
    return d


if __name__ == "__main__":
    import _memwest_kit
    _memwest_kit.run(NAME, build, FINISH, BUDGET)
