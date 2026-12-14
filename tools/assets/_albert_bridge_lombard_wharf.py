"""Lombard Wharf, Lombard Road, Battersea (Patel Taylor, 2010s; not listed), OSM way 535163549: a 28-storey residential tower
beside the Battersea railway bridge whose rounded plan is wrapped, floor by floor, in continuous pale balcony slabs over recessed
dark glazing. The slabs bulge out over the lower floors and draw in towards the top, under a grey canopy brim and a roof plant
enclosure. Original geometry from albert_bridge_survey.json (OSM outline, EA LiDAR heights) and look-only CC photographs
(content/landmarks/SOURCES.md). The DSM puts the roof (over 90 m OD) in an oval about (1.2, -0.8) in the survey frame, 26.6 by
24 m with its long axis at 68 degrees, the plant to 96 m OD in a 16 m oval inside it, and the bands' reach shrinking upward from
the OSM outline (the whole footprint below 30 m OD) to the roof oval.
"""
import math

from urban import KitMesh

FINISH = {"lw-band": "e9e4d8", "lw-soffit": "cdc8be", "lw-glass": "3d4954", "lw-lobby": "2c363e", "lw-terrace": "bdb2a3",
          "lw-brim": "7f7e80", "lw-roof": "8a8584", "lw-plant": "b8b6b2"}
INSCRIPTIONS = {}

CX, CY = 1.2, -0.8                  # the roof oval's centre (DSM)
TOP_A, TOP_B, TOP_PHI = 13.3, 12.0, math.radians(67.7)   # the top band's half-axes and the long axis (DSM over 90 m OD)
SIDES = 56                          # rings: the outline's 19 vertices and the widest gaps split
LOBBY, LAST, SLABS, T = 10.6, 89.6, 26, .9   # first and last slab bottoms (m OD), slab count, fascia depth (photos)
BRIM, ROOF, PLANT = 93.0, 93.4, 95.85        # canopy underside, roof deck, plant enclosure top (DSM eaves 93.22, top 95.97)
# how far each band reaches from the roof oval out to the OSM outline, by height up the tower (DSM extents over 40, 60, 80 m)
REACH = [(0, 1.0), (.08, .82), (.37, .7), (.62, .57), (.87, .36), (1, .12)]   # photos: the lowest bands bulge most


def reach(t):
    for (t0, g0), (t1, g1) in zip(REACH, REACH[1:]):
        if t <= t1:
            return g0 + (g1 - g0) * (t - t0) / (t1 - t0)
    return REACH[-1][1]


def ray(poly, a):
    """Distance from (CX, CY) along angle a to the polygon's edge."""
    dx, dy = math.cos(a), math.sin(a)
    best = math.inf
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        ex, ey = x1 - x0, y1 - y0
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        s = ((x0 - CX) * ey - (y0 - CY) * ex) / den
        u = ((x0 - CX) * dy - (y0 - CY) * dx) / den
        if s > 0 and -1e-9 <= u <= 1 + 1e-9:
            best = min(best, s)
    return best


def angles(outline):
    """The outline's vertex angles about the centre, then the widest gaps halved until there are SIDES."""
    out = sorted(math.atan2(y - CY, x - CX) % math.tau for x, y in outline)
    while len(out) < SIDES:
        gaps = [((out[(i + 1) % len(out)] - a) % math.tau, i) for i, a in enumerate(out)]
        gap, i = max(gaps)
        out.insert(i + 1, out[i] + gap / 2)
        out = sorted(a % math.tau for a in out)
    return out


def lombard_wharf(p):
    m = KitMesh()
    outline = [tuple(v) for v in p["outline"]]
    th = angles(outline)
    out = [ray(outline, a) for a in th]
    top = [TOP_A * TOP_B / math.hypot(TOP_B * math.cos(a - TOP_PHI), TOP_A * math.sin(a - TOP_PHI)) for a in th]
    ring = lambda radii, z: [(CX + r * math.cos(a), CY + r * math.sin(a), z) for r, a in zip(radii, th)]
    slab = lambda g: [t + (o - t) * g for o, t in zip(out, top)]
    glass = lambda s: [r - 1.4 - .3 * (r - t) for r, t in zip(s, top)]   # balconies deepest where the bands bulge

    foot, terrace = p["ground_min"] - .2, 5.25
    floor = (LAST - LOBBY) / (SLABS - 1)
    bands = [slab(reach(k / (SLABS - 1))) for k in range(SLABS)]
    panes = [glass(s) for s in bands]
    # the terrace round the lobby (its foot drawn in 0.3 m so the base cap has no collinear points), then the double-height
    # lobby glazing under the first band
    rings = [ring([r - .3 for r in out], foot), ring(out, terrace), ring(panes[0], terrace), ring(panes[0], LOBBY)]
    faces = ["lw-terrace", "lw-terrace", "lw-lobby"]
    for k in range(SLABS):
        z = LOBBY + k * floor
        nxt = LOBBY + (k + 1) * floor if k < SLABS - 1 else BRIM
        rings += [ring(bands[k], z), ring(bands[k], z + T), ring(panes[k], z + T), ring(panes[k], nxt)]
        faces += ["lw-soffit", "lw-band", "lw-band", "lw-glass"]
    # the canopy brim over the top floor's glazing, its roof deck and the plant enclosure
    brim = [r + .3 for r in bands[-1]]
    plant = [.62 * t for t in top]
    rings += [ring(brim, BRIM), ring(brim, ROOF), ring(plant, ROOF), ring(plant, PLANT)]
    faces += ["lw-brim", "lw-brim", "lw-roof", "lw-plant"]
    colors = ["lw-terrace"] + [c for c in faces for _ in range(SIDES)] + ["lw-roof"]
    base = len(m.finishes)
    m.profile(rings, colors)
    for i, c in enumerate(colors):     # glazing takes the glass material (KitMesh.profile takes one sheen flag per call)
        if c in ("lw-glass", "lw-lobby"):
            m.finishes[base + i] = (c, True)
    return m


MODELS = {"lombard-wharf": lombard_wharf}
