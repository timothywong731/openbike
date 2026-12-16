"""Peter Jones, the department store on the west side of Sloane Square at the King's Road corner (William Crabtree with Slater and
Moberly, C H Reilly consulting, 1932-39; Historic England 1226626, Grade II*).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/sloane_peter_jones.py

What a rider knows it by: Britain's first glass curtain wall, hung in front of the frame and swept round the corner from the King's
Road into Sloane Square in one long curve. Slim bronze mullions at a close pitch run up five storeys of alternating clear glazing and
pale green-grey spandrel glass over a dark fascia and the shop windows; the top storey is set back behind the wall's head under a
thin white canopy slab, with a further set-back roof storey above. Look-only Wikimedia Commons photographs ("Peter Jones corner
curve (14445523175).jpg", "Peter Jones on Sloane Square - geograph.org.uk - 5811850.jpg") give the rhythm: six curtain-wall storeys
over the shops, the set-back storey and canopy. No store name or lettering is modelled.

Survey (lm162_sloane_survey.json "peter-jones", OSM way 28682626, run with --route chelsea-bridge-knightsbridge so +y faces the
square): the King's Road front is the outline's 83 m edge facing +x, the Sloane Square front the 23 m edge facing +y. The OSM corner
between them is a short chamfer; it is drawn here as a sweep (a quadratic curve kept inside the outline). The DTM is flat at 7.0 m
OD; the DSM puts the curtain wall's head and canopy at about 27-31 m over it and the roof storey at about 34 m, which fix the storeys
(5.6 m for the shops and fascia, 3.57 m for each curtain-wall storey). Edges facing away from the square and the King's Road (the
rear against the neighbours) get the wall's panels but no glazing bands. The ground storey stands 0.25 m inside the outline; only
the canopy over the shops (from 4.4 m) and the canopy slab at the top stand proud, by 0.3 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sloane_kit import edges, facing, main, offset, ring_solid, row, simple, simplify

NAME = "peter-jones"
G = 7.0                                    # the square and the King's Road, m OD
SHOP, HEAD, STOREY = G + 5.6, G + 27.0, 3.57
GL, PANEL, BRONZE, WHITE, FASCIA = "c-glass", "s-panel", "s-bronze", "s-white", "s-fascia"


def swept(ring):
    """The ring with its King's Road / Sloane Square corner (the vertices between the long +x edge and the +y edge) replaced by a
    quadratic curve from 12 m back along the King's Road to 8 m along the square. Its control point is the OSM corner vertex farthest
    out from the chord, so the curve stays inside the outline."""
    n = len(ring)
    i = max(range(n), key=lambda k: math.dist(ring[k], ring[(k + 1) % n]))                          # the King's Road front
    j = next(k % n for k in range(i + 1, i + n) if facing(ring[k % n], ring[(k + 1) % n]) < 15)    # the Sloane Square front
    a, b, c, d = ring[i], ring[(i + 1) % n], ring[j], ring[(j + 1) % n]
    p1 = [b[q] + (a[q] - b[q]) * 12 / math.dist(a, b) for q in (0, 1)]
    p2 = [c[q] + (d[q] - c[q]) * 8 / math.dist(c, d) for q in (0, 1)]
    corner = [ring[(i + 1 + t) % n] for t in range((j - i) % n)]                                    # b .. c
    k = min(corner, key=lambda v: (p2[0] - p1[0]) * (v[1] - p1[1]) - (p2[1] - p1[1]) * (v[0] - p1[0]))
    curve = [tuple((1 - t) ** 2 * p1[q] + 2 * t * (1 - t) * k[q] + t * t * p2[q] for q in (0, 1)) for t in (s / 10 for s in range(11))]
    out = [ring[(j + 1 + t) % n] for t in range((i - j - 1) % n + 1)] + curve                       # d .. a, then the sweep
    assert simple(out), "swept corner folds"
    return out


def curtain(m, L, glazed):
    """One edge of the curtain wall in civic.wall's frame (negative y outward): the wall's panels are the body 0.15 m behind the
    outline; each storey's glazing band stands 0.1 m proud of them, the bronze mullions 0.07 m proud of the glazing."""
    if L < 1.2:
        return
    if glazed:
        for k in range(6):
            z = SHOP + k * STOREY
            n = len(m.finishes)
            m.box(0, .1, z + .85, L - .52, .3, 2.15, GL)
            m.finishes[n:] = [(GL, True)] * (len(m.finishes) - n)
    pitch = 1.35 if glazed else 2.7
    for x in row(L, pitch, .45) or [0]:
        m.box(x, -.05, SHOP + .05, .13, .16, HEAD - SHOP + .1, BRONZE)


def shops(m, L):
    """The ground storey: dark piers at about 6.5 m between the shop windows (the glazed body behind), all inside the outline."""
    for x in row(L, 6.5, .6):
        m.box(x, .18, G - .6, .7, .3, 4.9, FASCIA)


def build(m, p):
    from civic import wall
    from city_landmarks import prism
    ring = swept(simplify(p["outline"], .6))
    base = p["ground_min"] - .3
    n = len(m.finishes)
    ring_solid(m, ring, base, G + 4.55, GL, -.25)                     # the shop windows, 0.25 m inside the outline
    m.finishes[n:] = [(GL, True)] * (len(m.finishes) - n)
    ring_solid(m, ring, base - .05, G + .25, FASCIA, -.2)             # the stall risers
    ring_solid(m, ring, G + 4.4, G + 4.62, WHITE, .3)                 # the canopy over the shops
    ring_solid(m, ring, G + 4.5, SHOP + .1, FASCIA)                   # the dark fascia
    ring_solid(m, ring, SHOP, HEAD, PANEL, -.15)                      # the curtain wall's panels
    ring_solid(m, ring, HEAD - .05, HEAD + .55, WHITE, .05)           # the wall's head
    top = offset(ring, 1.6)
    n = len(m.finishes)
    prism(m, top, HEAD + .5, HEAD + 3.6, GL)                          # the set-back top storey, glazed
    m.finishes[n:] = [(GL, True)] * (len(m.finishes) - n)
    ring_solid(m, ring, HEAD + 3.55, HEAD + 4.0, WHITE, .3)           # the canopy slab, 0.3 m proud
    roof = offset(ring, 7.5)
    assert simple(roof), "roof storey folds"
    prism(m, roof, HEAD + 3.95, G + 34.6, WHITE)                      # the roof storey
    for i, a, b in edges(ring):
        with wall(m, a, b) as L:
            front = facing(a, b) < 120
            curtain(m, L, front)
            if front:
                shops(m, L)
    for i, a, b in edges(roof):
        with wall(m, a, b) as L:
            if L > 4:
                n = len(m.finishes)
                m.box(0, -.06, HEAD + 5.3, L - 1.2, .2, 1.4, GL)      # the roof storey's ribbon window
                m.finishes[n:] = [(GL, True)] * (len(m.finishes) - n)


if __name__ == "__main__":
    main(NAME, build)
