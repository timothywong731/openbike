"""St Bartholomew's Gatehouse, West Smithfield: the 13th-century stone archway into the churchyard of St Bartholomew-the-Great, and the
half-timbered house of 1595 built over it (Historic England 1358892, grade II*; OSM way 146986837).

python tools/assets/build_assets.py cityeast_st_bartholomews_gatehouse

The church itself has no footprint in the world chunks, so only the gatehouse is modelled. Read from the West Smithfield side: the
deep pointed arch of three stepped orders in weathered stone, the passage dark behind it; over it two jettied storeys of close
studding (black timbers on white plaster) with long curved braces at the ends, the first floor's wide five-light window and the
second floor's pair of windows either side of a niche with the saint's figure; a deep moulded and dentilled cornice; a tiled hipped
roof with a gabled dormer facing the street. The proportions are from the look-only Wikimedia Commons photographs "Gatehouse to St
Bartholomew-the-Great, West Smithfield, City of London, England.jpg" and "London - St Bartholomew-the-Great gatehouse
20140806-01.JPG". No lettering; the shield under the first-floor window is left off.

Built in the gatehouse's frame: u along its West Smithfield front (the OSM outline's south-west edge), +v out towards the street,
z metres OD, then turned into the survey frame. Measured: the street at the front 16.7 m OD (EA DTM; the churchyard behind falls to
14.7, the survey's ground_min, which the base reaches); the ridge about 30.9-31.0 (EA DSM over the footprint). The storey heights
in between are estimated from the photographs.

Lane rule: below 2.3 m over the street the arch's orders stand behind the front edge of the outline; the jetties (15 and 30 cm) and
the cornice (50 cm) project only from 4.8 m up.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityeast_kit import feat, guard, plinth, rect, run, to_uv, turn, window   # noqa: E402
from _tower import grow, loft   # noqa: E402
from city_landmarks import box, clip, lathe, pointed, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-bartholomews-gatehouse"
FINISH = {"sb-stone": "7e766b", "sb-hood": "8e8578", "sb-timber": "40342c", "sb-plaster": "e8dcc6", "sb-tile": "8f5a44",
          "sb-brick": "9a7a62", "sb-passage": "4a4038", "sb-figure": "6e5c48"}
STONE, HOOD, TIMBER, PLASTER, TILE, BRICK, PASSAGE, FIGURE = FINISH
STREET = 16.7
Z1, Z2, Z3, Z4, RIDGE = STREET + 5.0, STREET + 8.35, STREET + 11.1, STREET + 12.2, STREET + 14.2


def arch(h, a, zs, za, z0, z1):
    """A wall's section in (a, z), 2h wide, with one pointed opening -a..a springing at zs to its apex za."""
    return [(-h, z0), (-a, z0), (-a, zs)] + pointed(-a, a, zs, za, 4) + [(a, zs), (a, z0), (h, z0), (h, z1), (-h, z1)]


def opening(a, b, zs, za, z0):
    return [(a, z0), (b, z0), (b, zs)] + list(reversed(pointed(a, b, zs, za, 4))) + [(a, zs)]


def storey(m, u0, u1, uc, face, back, z0, z1, wins, brace):
    """A jettied timber storey: plaster box with its front at face; corner posts, plates, a mid rail, close studs (cut short under
    the windows), the end braces and the windows (centre u, width, sill z, head z, lights)."""
    box(m, u0, u1, back, face, z0, z1, PLASTER)
    t = lambda a, b, za, zb, n, e=.02: box(m, a, b, face - e, face + n, za, zb, TIMBER)   # e: embedded, a different depth per part
    t(u0 - .01, u0 + .2, z0 - .01, z1 + .01, .055, .03)               # the corner posts
    t(u1 - .2, u1 + .01, z0 - .01, z1 + .01, .055, .03)
    t(u0 + .1, u1 - .1, z0 - .02, z0 + .16, .05, .025)                 # the sill and head plates
    t(u0 + .1, u1 - .1, z1 - .16, z1 + .02, .05, .025)
    spans = [(c - w / 2 - .1, c + w / 2 + .1) for c, w, *_ in wins]
    sill = min(s for _, _, s, _, _ in wins) - .17
    for a, b in [(u0 + .2, spans[0][0])] + [(spans[i][1], spans[i + 1][0]) for i in range(len(spans) - 1)] + [(spans[-1][1], u1 - .2)]:
        if b - a > .6:
            t(a - .01, b + .01, (z0 + z1) / 2 + .2, (z0 + z1) / 2 + .32, .035)   # the mid rail in each plaster panel
    u = u0 + .42
    while u < u1 - .35:
        under = any(a - .15 < u < b + .15 for a, b in spans)
        t(u - .06, u + .06, z0 + .15, (sill + .05) if under else z1 - .15, .045, .015)
        u += .34
    for s in (-1, 1):                                                  # the braces: from the outer foot up to the window's side
        x0 = u0 + .25 if s < 0 else u1 - .25
        x1 = spans[0][0] - .05 if s < 0 else spans[-1][1] + .05
        m.beam((x0, face + .06, z0 + .2), (x1, face + .06, z0 + brace), .08, TIMBER, 4)
    for c, w, za, zb, lights in wins:
        window(m, (c, face), math.pi / 2, w, za, zb, kind="square", frame=TIMBER, fw=.1, proud=.1, depth=.12, lights=lights)
        box(m, c - w / 2 - .03, c + w / 2 + .03, face - .035, face + .07, (za + zb) / 2 - .04, (za + zb) / 2 + .04, TIMBER)   # the transom


def build(p):
    m = KitMesh()
    (ex, ey), (fx, fy) = p["outline"][3], p["outline"][2]   # the front edge, (0.2, -3.4) to (-3.5, 0.5): +v points south-west
    th = math.atan2(fy - ey, fx - ex)
    ring = to_uv([tuple(q) for q in p["outline"]], th)
    (u0, vf), (u1, _) = sorted(ring, key=lambda q: -q[1])[:2]
    u0, u1 = min(u0, u1), max(u0, u1)
    h = (u1 - u0) / 2 - .04
    uc = (u0 + u1) / 2
    lo = p["ground_min"] - .3
    # the stone storey, set back 0.5 m behind the arch's orders, and the brick body above (the party walls)
    plinth(m, grow(clip(ring, lambda q: vf - .5 - q[1]), -.01), lo, Z1 + .05, STONE)
    plinth(m, ring, Z1 - .02, Z4 - .1, BRICK)
    # the arch: three stepped orders and a hood, the passage dark behind
    for a, zs, za, n0, n1, color in ((1.95, 2.5, 4.75, -.2, -.01, HOOD), (1.75, 2.55, 4.5, -.36, -.18, STONE),
                                     (1.55, 2.6, 4.3, -.52, -.34, HOOD)):
        feat(m, (uc, vf), math.pi / 2, arch(h, a, STREET + zs, STREET + za, STREET - .3, Z1 + .02), n0, n1, color)
    feat(m, (uc, vf), math.pi / 2, opening(-1.6, 1.6, STREET + 2.6, STREET + 4.36, STREET - .3), -.6, -.44, PASSAGE)
    # the jetties: the bressumers, then two timber storeys, each one further out
    box(m, u0 - .03, u1 + .03, vf - .45, vf + .22, Z1 - .2, Z1 + .04, TIMBER)
    storey(m, u0 + .02, u1 - .02, uc, vf + .15, vf - .4, Z1, Z2 - .05, [(uc, 2.7, Z1 + 1.15, Z1 + 2.85, 5)], 2.0)
    box(m, u0 - .05, u1 + .05, vf - .45, vf + .38, Z2 - .14, Z2 + .1, TIMBER)
    storey(m, u0 + .03, u1 - .03, uc, vf + .3, vf - .4, Z2 + .05, Z3, [(uc - .9, 1.1, Z2 + .9, Z2 + 2.35, 2),
                                                               (uc + .9, 1.1, Z2 + .9, Z2 + 2.35, 2)], 1.8)
    feat(m, (uc, vf + .3), math.pi / 2, rect(-.24, .24, Z2 + .8, Z2 + 2.45), -.1, .06, PASSAGE)          # the niche
    box(m, uc - .22, uc + .22, vf + .23, vf + .52, Z2 + .72, Z2 + .86, TIMBER)                             # its bracket
    lathe(m, uc, vf + .4, [(Z2 + .85, .17), (Z2 + 1.9, .15), (Z2 + 1.95, .08), (Z2 + 2.05, .09), (Z2 + 2.25, .02)], FIGURE, 6)
    # the cornice: a fascia, dentils, the moulded crown
    box(m, u0 - .06, u1 + .06, vf - .3, vf + .38, Z3 - .05, Z3 + .35, TIMBER)
    u = u0 + .1
    while u < u1 - .1:
        box(m, u - .05, u + .05, vf + .3, vf + .47, Z3 + .3, Z3 + .52, TIMBER)
        u += .25
    box(m, u0 - .08, u1 + .08, vf - .3, vf + .5, Z3 + .5, Z4, TIMBER)
    # the hipped tile roof, and the dormer's gable to the street
    eave = grow(ring, .1)
    edges = list(zip(ring, ring[1:] + ring[:1]))
    width = min(max(abs((q[0] - a[0]) * (b[1] - a[1]) - (q[1] - a[1]) * (b[0] - a[0])) / math.dist(a, b) for q in ring)
                for a, b in edges)
    w = width / 2 - .15
    loft(m, [[(x, y, Z4 - .15) for x, y in eave], [(x, y, RIDGE) for x, y in grow(ring, -w)]], TILE)
    box(m, uc - 1.0, uc + 1.0, vf - 1.9, vf + .05, Z4 - .05, Z4 + 1.15, PLASTER)
    window(m, (uc, vf + .05), math.pi / 2, 1.2, Z4 + .3, Z4 + .95, kind="square", frame=TIMBER, fw=.09, proud=.08, depth=.1, lights=3)
    slab_y(m, [(uc - 1.2, Z4 + 1.1), (uc + 1.2, Z4 + 1.1), (uc, RIDGE + .1)], vf - 1.95, vf + .2, TILE)
    slab_y(m, [(uc - .95, Z4 + 1.2), (uc + .95, Z4 + 1.2), (uc, RIDGE - .12)], vf + .15, vf + .25, PLASTER)
    for s in (-1, 1):                                                  # the gable's king post and bargeboard edge
        m.beam((uc + s * 1.15, vf + .24, Z4 + 1.13), (uc, vf + .24, RIDGE + .05), .06, TIMBER, 4)
    box(m, uc - .05, uc + .05, vf + .2, vf + .29, Z4 + 1.25, RIDGE - .1, TIMBER)
    # the passage's rear opening to the churchyard
    back = min(edges, key=lambda e: (e[0][1] + e[1][1]))
    (ax, ay), (bx, by) = back
    L = math.dist(back[0], back[1])
    feat(m, ((ax + bx) / 2, (ay + by) / 2), math.atan2(-(bx - ax) / L, (by - ay) / L),
         opening(-1.5, 1.5, STREET + 2.4, STREET + 4.1, lo + .05), -.04, .012, PASSAGE)
    turn(m, th)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
