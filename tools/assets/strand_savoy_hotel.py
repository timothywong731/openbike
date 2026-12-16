"""The Savoy Hotel, Strand and Savoy Place (Historic England 1236709, grade II; T. E. Collcutt's Embankment block 1886-89, refaced in
artificial stone 1910; the Strand block and Savoy Court 1903-04; Howard Robertson's forecourt awning 1929). OSM way 95199889.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/strand_savoy_hotel.py

The list entry: the south (Embankment) front of eight storeys and an attic, nine bays wide, fully balconied with columned galleries, the
first- and second-floor terrace-balconies articulated by a giant order; green pantile roofs; the Savoy Court forecourt's latticework
awning of bolted steel beams filled with glass, over the hotel entrance with its coupled Doric columns.

Footprint: OSM way 95199889 only. The Strand-side block 161487162 east of the light slot is not the hotel (the hotel's Strand frontage is
the way's own north lobe, x -11..28, with Savoy Court opening off it to the west), so it stays a generic building. The way is split by
hand along its own vertices into pieces of one height each: the river block, the west, east and north ranges, the low block in the
light court, the south range, the block east of the slot and the Strand block; Savoy Court's forecourt is no building, the awning only.

Heights from the EA LiDAR 1 m DSM and DTM (lm162_strand_survey.json and probes): Savoy Place 4.6-5.7 m OD, the Strand 14.3-14.8, the
forecourt 10.4-10.8 under the awning at 21-23; the river block flat at 43.7 (its wall 1.6 m behind OSM's line, the balconies in front),
the west range 33, the north range 33-36, the east range 44-46, the light court 19-20, the south range and the Strand block 45-49 (the
green pantile roofs go there), the block east of the slot 28-31. Storey heights (a 5 m ground storey, 4 m floors), the bay and window
rhythm, the giant order's and gallery posts' positions, the pantile verge on the river block and the roofs' pitch are guessed, not
measured. No lettering anywhere (no name or sign over the forecourt), and no statue in the forecourt.

Frame: the survey's (x across, y along bearing 327.7 deg: +y toward the Strand, -y toward the river). Outside the river front only
window glass (0.03-0.09 m), spandrel bands (0.08 m) and cornices above 17 m (0.3-0.45 m) stand proud of the outline.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _strand_kit import DATA, Edge, KitMesh, area, build, offset, prism, solid  # noqa: E402

NAME = "savoy-hotel"
FINISH = {"sv-stone": "dccfb2", "sv-light": "e4d9c2", "sv-shade": "c6b89c", "sv-tile": "7e9373", "sv-steel": "6b6f6c"}

# The way's vertices (survey frame), grouped into pieces of one height; shared cut lines run along the way's own vertices.
FRONT = ((-35.5, -51.0), (22.9, -57.3))          # the river edge (vertices 40-43 lie on this line within 3 cm)
RIVER = [(-35.5, -51.0), (22.9, -57.3), (23.2, -36.5), (-35.2, -36.5)]
MID_W = [(-35.2, -36.5), (-22.0, -36.5), (-22.0, -1.9), (-31.9, -0.6), (-33.8, -1.0), (-34.7, -1.8), (-35.3, -2.9), (-35.7, -4.1),
         (-35.7, -7.5), (-34.8, -17.6)]
LIGHT = [(-21.95, -36.5), (7.0, -36.5), (7.0, -17.0), (-21.95, -17.0)]       # the low block in the light court
MID_E = [(7.05, -36.5), (23.2, -36.5), (23.4, -17.05), (7.05, -17.05)]
MID_N = [(-21.95, -16.95), (23.4, -16.95), (23.6, -7.8), (22.1, -5.6), (3.0, -3.8), (2.8, -0.5), (3.1, 3.0), (19.5, 2.5),
         (25.1, 2.3), (28.9, 6.2), (33.1, 7.5), (35.3, 8.0), (-22.1, 8.0), (-22.1, 0.8), (-22.0, -1.9)]
SOUTH = [(-22.1, 8.05), (35.3, 8.05), (37.0, 8.4), (41.3, 9.7), (41.27, 14.0), (22.6, 13.8), (20.2, 14.0), (17.9, 14.1),
         (18.11, 19.0), (-22.1, 19.0)]
EAST = [(22.6, 13.85), (41.27, 14.05), (41.2, 30.0), (22.8, 30.4)]
STRAND = [(-1.95, 19.05), (18.11, 19.05), (19.0, 39.2), (19.4, 47.7), (23.0, 47.7), (23.2, 58.9), (27.7, 58.9), (28.0, 65.3),
          (21.7, 65.6), (-5.9, 66.0), (-8.6, 66.2), (-10.0, 65.0), (-11.0, 63.4), (-11.1, 59.7), (-10.2, 38.7), (-10.4, 35.2),
          (-10.35, 32.0), (-1.95, 32.0)]
COURT = [(-21.9, 18.93), (-1.9, 18.93), (-1.9, 32.05), (-10.3, 32.05), (-10.35, 35.25), (-21.1, 35.6)]   # the awning, into the walls
SLOT = (17.8, 23.1, 13.7, 47.8)                   # the light slot east of the Strand block: no windows into it
PIECES = [(MID_W, 33.0), (LIGHT, 19.6), (MID_E, 45.0), (MID_N, 34.5), (SOUTH, 46.2), (EAST, 30.6), (STRAND, 45.6)]
ROOFED = (SOUTH, STRAND)                         # the green pantile roofs; the river block and the ranges are flat in the DSM
TOP_RIVER = 43.2
BAY = 9


def inside(p, poly):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def simple(ring):
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    n = len(ring)
    for i in range(n):
        for j in range(i + 2, n - (i == 0)):
            a, b, c, d = ring[i], ring[(i + 1) % n], ring[j], ring[(j + 1) % n]
            if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
                return False
    return True


def neighbours(site):
    """Every other OSM footprint within 120 m, in the frame, with its top (m OD): walls facing one get windows only above it."""
    out, seen = [], {"osm-95199889"}
    e0, n0 = site.e0, site.n0
    for i in range(int(e0 - 120) // 500, int(e0 + 120) // 500 + 1):
        for j in range(int(n0 - 120) // 500, int(n0 + 120) // 500 + 1):
            f = DATA / "chunks" / f"{i}_{j}" / "world.json"
            if not f.exists():
                continue
            for b in json.loads(f.read_text(encoding="utf-8"))["buildings"]:
                if b["id"] in seen:
                    continue
                seen.add(b["id"])
                ring = [site.local(e, n) for e, n in b["footprint"]]
                if min(math.hypot(x, y) for x, y in ring) < 120:
                    out.append((ring, b["base_h"] + b["height_m"]))
    return out


def strips(m, site, E, top, near, pitch=3.6, width=1.3):
    """A secondary wall's windows as glass strips through the storeys, crossed by spandrel bands: rows every 4 m (sills 6 + 4k m OD)
    that clear the ground in front by 2.3 m and whatever abuts the wall."""
    if E.L < 4:
        return
    x, y = E.at(E.L / 2, 1.2)
    if SLOT[0] < x < SLOT[1] and SLOT[2] < y < SLOT[3]:
        return
    floor = E.ground(site) + 2.5
    if inside((x, y), COURT):
        floor = 17.5                              # the entrance porch below the awning
    for ring, h in near:
        if inside((x, y), ring):
            floor = max(floor, h + .6)
    rows = [(6.0 + 4 * k, 8.5 + 4 * k) for k in range(12) if 6.0 + 4 * k >= floor and 8.5 + 4 * k <= top - 1.3]
    n = int((E.L - 1.6) // pitch)
    if not rows or n < 1:
        return
    for k in range(n):
        u = E.L / 2 + (k - (n - 1) / 2) * pitch
        E.box(m, u - width / 2, u + width / 2, -.2, .03, rows[0][0], rows[-1][1], "glass", True)
    a, b = E.L / 2 - (n - 1) / 2 * pitch - width / 2 - .4, E.L / 2 + (n - 1) / 2 * pitch + width / 2 + .4
    for (_, h0), (s1, _) in zip(rows, rows[1:]):
        E.box(m, a, b, -.1, .08, h0, s1, "sv-light")
    E.box(m, a, b, -.1, .1, rows[0][0] - .25, rows[0][0], "sv-shade")          # a sill course under the first row
    E.box(m, a, b, -.1, .1, rows[-1][1], rows[-1][1] + .3, "sv-shade")         # and a head course over the last


def green_roof(m, ring, z, rise, inset):
    """A green pantile roof: the ring's top drawn in to a hip line inset metres in, rise metres up (flat over the middle)."""
    lo = offset(ring, -.25)
    for d in (inset, inset * .6, inset * .35):    # narrow wings take a smaller hip
        hi = offset(ring, -d)
        if simple(hi) and area(hi) > 0:
            solid(m, [[(x, y, z - .05) for x, y in lo], [(x, y, z + rise * d / inset) for x, y in hi]], "sv-tile")
            return


def river_front(m, site, base):
    """The Embankment block: its wall 1.6 m behind the way's river edge, then the galleries, balconies, giant order and cornice."""
    (ax, ay), (bx, by) = FRONT
    L = math.hypot(bx - ax, by - ay)
    nin = (-(by - ay) / L, (bx - ax) / L)                  # into the building
    a, b = (ax + 1.6 * nin[0], ay + 1.6 * nin[1]), (bx + 1.6 * nin[0], by + 1.6 * nin[1])
    ring = [a, b] + RIVER[2:]
    prism(m, ring, base, TOP_RIVER, "sv-stone")
    F = Edge(a, b)
    g = F.ground(site)
    bay = F.L / BAY
    centres = [bay * (k + .5) for k in range(BAY)]
    # ground storey: a plinth, tall windows with heads, the central door
    F.box(m, .02, F.L - .02, -.1, .12, base + .3, g + .6, "sv-shade")
    for z in (g + 1.25, g + 2.45, g + 3.65):     # the ground storey's rustication
        F.box(m, .04, F.L - .04, -.1, .06, z, z + .14, "sv-shade")
    for k, c in enumerate(centres):
        for du in ((0,) if k == BAY // 2 else (-1.55, 1.55)):
            if k == BAY // 2:
                F.box(m, c - 1.4, c + 1.4, -.2, .04, g + .55, g + 4.0, "glass", True)
                F.box(m, c - 1.75, c + 1.75, -.1, .25, g + 3.99, g + 4.5, "sv-light")
            else:
                F.window(m, c + du, g + 1.4, g + 4.1, 1.5, frame="sv-light")
    # the glass of the floors above: French windows two to a bay, from the first floor to the attic, behind the balconies
    for c in centres:
        for du in (-1.55, 1.55):
            F.box(m, c + du - .75, c + du + .75, -.2, .03, 10.3, 40.6, "glass", True)
    # the giant order through the first and second floors, on the first-floor terrace, the second floor's balcony between
    posts = [.5] + [bay * k for k in range(1, BAY)] + [F.L - .5]
    F.box(m, .05, F.L - .05, -.1, 1.55, 9.75, 10.15, "sv-light")
    F.box(m, .1, F.L - .1, 1.32, 1.5, 10.1, 11.05, "sv-light")                 # the terrace's balustrade
    F.box(m, .1, F.L - .1, -.1, .75, 13.8, 14.1, "sv-shade")
    for u in posts:
        F.column(m, u, 1.05, 10.12, 17.8, .36, color="sv-light", base="sv-shade", cap="sv-shade")
    # the galleries: a balcony slab on every floor from the third, slim columns between, a parapet rail; spandrels behind
    for k in range(6):
        z = 17.75 + 4 * k
        F.box(m, .05 + .01 * (k % 2), F.L - .05 - .01 * (k % 2), -.1, 1.55, z, z + .35, "sv-light" if k else "sv-shade")
        if k < 5:
            F.box(m, .12, F.L - .12, 1.3, 1.48, z + .34, z + 1.3, "sv-light")
            F.box(m, .3, F.L - .3, -.1, .08, z + 3.0, z + 4.02, "sv-stone")      # the spandrel under the next slab
            for u in posts:
                F.box(m, u - .13, u + .13, 1.05, 1.31, z + .34, z + 4.01, "sv-light")
    F.box(m, .3, F.L - .3, -.1, .08, 13.1, 13.82, "sv-stone")
    F.box(m, .3, F.L - .3, -.1, .08, 17.0, 17.77, "sv-stone")
    # the attic's spandrel, the cornice and the parapet; the green roof
    F.box(m, .02, F.L - .02, -.1, .09, 40.6, 41.65, "sv-stone")
    F.box(m, -.05, F.L + .05, -.1, .9, 41.6, 42.3, "sv-light")
    F.box(m, 0, F.L, -.1, .3, 42.25, 43.1, "sv-shade")
    green_roof(m, ring, TOP_RIVER, .5, 1.4)        # a pantiled verge behind the parapet; the roof is flat at 43.7
    return ring


def canopy(m, site):
    """Savoy Court's awning: glass on a lattice of steel beams at the DSM's 21-23 m, let into the hotel's walls on two sides, over
    the forecourt; the entrance under it in the south range's face, coupled columns either side of the door."""
    z = 21.0
    prism(m, COURT, z + .45, z + .57, "glass", True)     # the glass laid on the lattice
    y = 20.0
    while y < 35.0:                               # beams across the court
        x1 = -1.95 if y < 31.9 else -10.4
        prism(m, [(-21.85, y - .1), (x1, y - .1), (x1, y + .1), (-21.85, y + .1)], z, z + .47, "sv-steel")
        y += 1.6
    for j in range(9):                            # and along it
        x = -21.5 + 19.2 * j / 8
        y1 = 35.4 if x < -10.4 else 31.95
        prism(m, [(x - .09, 18.95), (x + .09, 18.95), (x + .09, y1), (x - .09, y1)], z + .03, z + .49, "sv-steel")
    edge = [(-21.95, 18.95), (-21.6, 18.95), (-20.8, 35.3), (-21.15, 35.65)]
    prism(m, edge, z - .4, z + .55, "sv-steel")                                      # the open west edge's beam
    prism(m, [(-21.12, 35.3), (-10.4, 35.0), (-10.4, 35.32), (-21.1, 35.62)], z - .38, z + .53, "sv-steel")
    E = Edge((-2.0, 19.0), (-22.1, 19.0))
    g = min(site.grade(*E.at(u, .5)) for u in (6, 10, 14))
    for u in (7.0, 7.9, 12.2, 13.1):
        E.column(m, u, .45, g, g + 5.2, .32, color="sv-light", base="sv-shade", cap="sv-shade")
    E.box(m, 8.6, 11.5, -.2, .04, g + .05, g + 4.2, "glass", True)
    E.box(m, 6.3, 13.8, -.1, .85, g + 5.15, g + 5.8, "sv-light")


def strand_front(m, site):
    """The 1903-04 block's Strand storey: tall openings in a rusticated base under a cornice (the rows above come from strips)."""
    E = Edge((21.7, 65.6), (-5.9, 66.0))
    g = max(site.grade(*E.at(u, .5)) for u in (1, E.L / 2, E.L - 1))
    E.box(m, .05, E.L - .05, -.1, .06, g - .6, g + 2.95, "sv-shade")
    E.box(m, -.1, E.L + .1, -.05, .45, g + 2.9, g + 3.3, "sv-light")
    for u in (2.0 + 3.36 * k for k in range(8)):
        E.box(m, u - .95, u + .95, -.2, .09, g + .35, g + 2.65, "glass", True)


def make(site):
    m = KitMesh()
    base = site.lowest(site.footprint(95199889)) - .3
    near = neighbours(site)
    river = river_front(m, site, base)
    near_all = near + [(river, TOP_RIVER)] + PIECES
    for k, (ring, top) in enumerate(PIECES):
        prism(m, ring, base - .04 * (k + 1), top, "sv-stone")      # no two pieces share a base vertex
        prism(m, offset(ring, .3), top - .55 - .01 * k, top - .05, "sv-light")      # the cornice
        others = [(r, h) for r, h in near_all if r is not ring]
        for i in range(len(ring)):
            strips(m, site, Edge(ring[i], ring[(i + 1) % len(ring)]), top, others)
        if ring in ROOFED:
            green_roof(m, ring, top, 2.6, 3.2)
    for i in range(1, len(river)):              # the river block's sides and back above the ranges behind
        strips(m, site, Edge(river[i], river[(i + 1) % len(river)]), TOP_RIVER - .8, near + PIECES)
    strand_front(m, site)
    canopy(m, site)
    return m


if __name__ == "__main__":
    build(NAME, make, 15000, FINISH)
