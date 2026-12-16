"""Liberty's Tudor Building, Great Marlborough Street (Edwin T. Hall and E. Stanley Hall, 1922-24; Grade II*, Historic England list
entry 1357064, "Premises of Messrs Liberty and Company Limited (Tudor Building)"): OSM way 48180840, from lm162_westend_survey.json,
the list entry and look-only photographs (Wikimedia Commons). Original geometry; sources in content/landmarks/SOURCES.md.

The composition (list entry): an Arts and Crafts Tudor timber frame of four storeys with gabled attics, under tiled roofs with
clustered brick chimneystacks; the upper floors close-studded round bands of "close set mullioned and transomed leaded casements";
overhanging gables with bargeboards; a stone-clad ground floor of display windows; the rear clad in white brick. Here the three
timber storeys step out 0.15 m each over the one below (the jetties of the photographs) on the Great Marlborough Street, Kingly
Street and east fronts, and their gables overhang the top storey: five on the main front, two on Kingly Street, one on the east end.
No lettering; the clock, the carved figures, the canted entrance bays, the bridges over Kingly Street and the Mayflower weathervane
are left out.

Heights: the storeys stand on a datum G of 24.5 m OD (the main front's ground; the back falls to 23.6). The DSM over the roofs is
16-22 m above the survey ground and the DSM top (48.5 m OD) is drawn as the chimneystacks'. Storey heights, gable widths and the
studding pitch are stylised from photographs, not measured.

Every wall stands on the OSM outline; the jetties and gables stand out at most 0.75 m, all over 4.4 m up, with the lanes beyond the
pavements.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westend import (KitMesh, along_edges, edges, gable, obox, offset, offset_edges, prism, ring_band, run,  # noqa: E402
                      simplify, solid)

FINISH = {"lib-black": "584a42", "lib-white": "e8dfcc", "lib-stone": "d3c6af", "lib-tile": "9c5f48", "lib-brick": "a35a40",
          "lib-back": "d9d3c5", "lib-glass": "33414e"}
INSCRIPTIONS = {}   # no lettering: the store's name is a brand
G = 24.5                      # the storeys' datum, m OD
GF, STOREY, EAVES = 4.4, 3.6, 15.5
APEX, RIDGE = 22.6, 21.8      # the gables' apex and the roofs' flat, over G
JETTY = .15                   # each timber storey steps out this far over the one below
FRONT, KINGLY, EAST = 335, 234, 64   # the timber fronts' outward bearings (degrees)
GABLES = {FRONT: 6, KINGLY: 2, EAST: 1}


def facing(n):
    """The timber front an edge belongs to (its outward bearing within 25 degrees), or None (the white brick back)."""
    b = math.degrees(math.atan2(n[0], n[1])) % 360
    return next((f for f in GABLES if abs((b - f + 180) % 360 - 180) < 25), None)


def bands(m, ring, z0, z1, ds, timber, back):
    """The ring moved ds[i] out on each edge, as a solid from z0 to z1: timber-front faces in one colour, the back's in another."""
    pts = offset_edges(ring, ds)
    tone = [timber if facing(n) else back for _, _, _, _, n in edges(ring)]
    solid(m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], [back] + tone + [back])


def liberty(p):
    m = KitMesh()
    raw = [tuple(v) for v in p["outline"]]
    ring = simplify(raw, .6)
    timber = [facing(n) is not None and L > 8 for _, _, L, _, n in edges(ring)]
    foot = p["ground_min"] - .3
    # the stone plinth on the OSM outline itself, the glass behind every opening, the stone ground floor's piers and fascia
    prism(m, offset(raw, .04), foot, G + .7, "lib-stone")
    ring_band(m, ring, foot + .05, G + EAVES - .1, -.3, "lib-glass", {"lib-glass"})
    along_edges(m, ring, 3.6, .45, .5, 0, G + .68, G + 3.92, "lib-stone", margin=1.0)
    ring_band(m, ring, G + 3.9, G + GF + .01, .02, "lib-stone")
    # three jettied storeys: a bressumer, a studded panel, the band of leaded casements, a head rail and a studded frieze
    for s in range(1, 4):
        z0 = G + GF + (s - 1) * STOREY
        d = [JETTY * s if t else 0.0 for t in timber]
        bands(m, ring, z0 - .01, z0 + .3, [x + .04 for x in d], "lib-black", "lib-back")
        bands(m, ring, z0 + .29, z0 + 1.15, d, "lib-white", "lib-back")
        bands(m, ring, z0 + 1.82, z0 + 1.9, [x - .12 for x in d], "lib-black", "lib-back")     # the casements' transom
        bands(m, ring, z0 + 2.55, z0 + 2.8, [x + .04 for x in d], "lib-black", "lib-back")
        bands(m, ring, z0 + 2.79, z0 + STOREY + .01, d, "lib-white", "lib-back")
        jettied = offset_edges(ring, d)
        along_edges(m, jettied, .62, .1, JETTY * s + .38, .03, z0 + .28, z0 + 3.62, "lib-black", margin=.95,
                    keep=lambda c, n: facing(n) is not None)   # close studding, the casements' mullions in the window band
        along_edges(m, ring, 3.0, .85, .4, 0, z0 + 1.13, z0 + 2.57, "lib-back", margin=1.2, keep=lambda c, n: facing(n) is None)
    # the wall plate, then the tiled roofs, their flat, and the overhanging gables on the timber fronts
    top = [JETTY * 3 if t else 0.0 for t in timber]
    bands(m, ring, G + EAVES - .32, G + EAVES, [x + .06 for x in top], "lib-black", "lib-back")
    roof = simplify(raw, 2.0)   # the roofs ride over the outline's short steps (a plain offset of them folds)
    lo, hi = offset(roof, .35), offset(roof, -5.0)
    solid(m, [[(x, y, G + EAVES) for x, y in lo], [(x, y, G + RIDGE) for x, y in hi]], "lib-tile")
    count = 0
    for (a, b, L, d, n), t, w in zip(edges(ring), timber, top):
        f = facing(n)
        if not t:
            continue
        k = GABLES[f]
        span = min(9.0, L / k - 1.0)
        for j in range(k):
            um = L * (j + .5) / k
            out = w + .3
            low = G + EAVES - .08 - .03 * list(GABLES).index(f)   # corner gables overlap behind the roof: not on one plane
            gable(m, a, d, n, um - span / 2, um + span / 2, low, G + APEX - low, out, 7.0, "lib-white", "lib-tile")
            P = lambda u, h, o=out + .06: (a[0] + d[0] * u + n[0] * o, a[1] + d[1] * u + n[1] * o, h)
            m.beam(P(um - span / 2 - .1, G + EAVES - .05), P(um, G + APEX + .05), .14, "lib-black", 4)   # bargeboards
            m.beam(P(um + span / 2 + .1, G + EAVES - .05), P(um, G + APEX + .05), .14, "lib-black", 4)
            m.beam(P(um, G + EAVES - .1), P(um, G + APEX - .3), .12, "lib-black", 4)                    # king post
            for o in (-.28, -.14, .14, .28):                                                            # studs
                m.beam(P(um + o * span, low + .05), P(um + o * span, low + (G + APEX - low) * (1 - 2 * abs(o)) - .15), .09, "lib-black", 4)
            m.beam(P(um - span * .3, G + EAVES + 1.6), P(um + span * .3, G + EAVES + 1.6), .1, "lib-black", 4)   # collar
            c = P(um, 0, out)
            first = len(m.finishes)
            obox(m, c[0], c[1], span * .22, .1, G + EAVES + .4, G + EAVES + 1.5, math.atan2(d[1], d[0]), "lib-glass")
            for i in range(first, len(m.finishes)):
                m.finishes[i] = ("lib-glass", True)
            count += 1
    # clustered brick chimneystacks on the roofs' flat, to the DSM top
    for a, b, L, d, n in edges(ring):
        if facing(n) == FRONT and L > 40:
            for u in (L * .2, L * .6):
                x, y = a[0] + d[0] * u - n[0] * 8.5, a[1] + d[1] * u - n[1] * 8.5
                for o in (-.9, .9):
                    obox(m, x + d[0] * o, y + d[1] * o, .5, .5, G + RIDGE - .1, p["top"] - .3, math.atan2(d[1], d[0]), "lib-brick")
                obox(m, x, y, 1.6, .72, p["top"] - .35, p["top"], math.atan2(d[1], d[0]), "lib-brick")
    print(f"liberty: {count} gables")
    return m


MODELS = {"liberty": liberty}

if __name__ == "__main__":
    run(MODELS, FINISH)
