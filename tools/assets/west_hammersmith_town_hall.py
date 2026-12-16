"""Hammersmith Town Hall, King Street (E Berry Webber, 1938-39; Historic England 1079785, Grade II; the 1970s extension to the
north is excluded from the listing and was demolished for the civic campus). No lettering or arms.

python tools/assets/build_assets.py west_hammersmith_town_hall

From the list entry: red-purple brick in monk bond with Portland stone dressings; three storeys and an attic, the brick-faced upper
floors slightly set back over a Portland stone ground floor with a moulded plinth and channelled rustication, and a banded brick
parapet; the main front is the south range, facing the Thames across the Great West Road, a symmetrical nine-bay elevation with a
taller projecting centrepiece; long side ranges east and west; inner courtyard elevations in stock brick. The balustraded terrace is
built on the south front's lower wings, either side of the centrepiece.

Survey (lm163_west_survey.json "hammersmith-town-hall", OSM way 6543238, run with --route acton-hammersmith: the ride runs past the
north end). The plan's frame (AZ) has u running north up the long axis and v west. The EA LiDAR DSM on a 2.5 m grid, over the 4.0 m
OD ground, gives: a courtyard open to the ground (u -24 to 4, v -7.5 to 11.5); the side ranges beside it flat at 14.7 m; the south
and north ranges and the side ranges' ends at 16.5-18.5 m, read as an attic under a low slate mansard; the south front's lower wings
at 11.5 m, and the centrepiece at 15-17 m. No tall roof shows in the DSM, so none is built. Window rhythm (about 4.1 m bays) is from
the list entry's bay counts. Details beyond the list entry and the LiDAR are from general knowledge of the building: no photograph,
Street View or 3D Tiles was used. Lane rule: everything stands inside the outline; above 2.3 m only the band courses stand proud,
by 0.1 m at most.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west_kit import balustrade, hip, main, ring_solid, row, seg_dist, window   # noqa: E402

NAME = "hammersmith-town-hall"
AZ = 83.6
G = 3.99                                   # survey ground_min, m OD
ST, STS, BR, SL, STOCK = "c-portland", "c-portland-shade", "w-purple-brick", "c-slate", "c-stock"
COURT = (-24.0, 4.0, -7.5, 11.5)           # u0, u1, v0, v1
GROUND, PARAPET, FLAT, ATTIC = G + 5.0, G + 14.3, G + 14.7, G + 17.6
WING, CENTRE = G + 11.5, G + 16.6


def clip(ring, axis, c, above):
    out = []
    inside = (lambda p: p[axis] >= c) if above else (lambda p: p[axis] <= c)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if inside(a):
            out.append(a)
        if inside(a) != inside(b):
            t = (c - a[axis]) / (b[axis] - a[axis])
            out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(2)))
    return out


def outer_edges(poly, outline, d):
    """The edges of a range's polygon that lie on the OSM outline (its street faces), with the inset d they were built at."""
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if math.dist(a, b) > 3 and min(seg_dist(mid, p, q) for p, q in zip(outline, outline[1:] + outline[:1])) < .05:
            yield a, b


def storeys(m, L, d, ground=True, upper=(G + 6.0, G + 10.0)):
    """A street face in civic.wall's frame: square-headed windows in stone surrounds, the ground floor's in the stone face (y d),
    the upper floors' in the brick face 0.28 m behind it."""
    for x in row(L, 4.1, 1.6):
        if ground:
            window(m, x, G + 1.3, 1.8, 2.6, trim=ST, reveal=.15, y=d)
        for z in upper:
            window(m, x, z, 1.7, 2.7 if z < G + 9 else 2.3, trim=ST, reveal=.12, y=d + .28)


def block(m, poly, d, top, roof=None, dz=0.0):
    """A range: the stone ground storey (inset d), the brick floors over it 0.28 m further in, a stone band at the first floor and
    a stone coping, and a slate mansard over an attic when roof is given. The ranges overlap a little where they meet, so each has
    its own inset d and its levels raised dz: no two faces there share a plane."""
    from _chelsea_kit import offset
    base, g = G - .35 + dz, GROUND + dz
    ring_solid(m, poly, base, g + .1, ST, -d)
    ring_solid(m, poly, base - .05, G + .45 + dz, STS, -d + .06)             # the moulded plinth (6 cm proud, under 2.3 m)
    ring_solid(m, poly, g, top - .1, BR, -d - .28)                           # (its head under the coping)
    ring_solid(m, poly, g + .05, g + .4, STS, -d + .08)                      # band over the stone storey
    ring_solid(m, poly, top - .35, top, ST, -d - .2)                          # coping of the banded parapet
    ring_solid(m, poly, top - 1.4, top - 1.1, STS, -d - .2)                   # its band
    if roof:
        hip(m, offset(poly, d + .6), top - .3, roof, 3.0, SL)


def build(m, p, ring):
    from city_landmarks import box
    from civic import wall
    u0, u1, v0, v1 = COURT
    # the four ranges round the courtyard, and the south front's wings and centrepiece
    south = clip(clip(ring, 0, -41.3, True), 0, u0 + .1, False)
    north = clip(ring, 0, u1 - .1, True)
    middle = clip(clip(ring, 0, u0 - .1, True), 0, u1 + .1, False)
    west, east = clip(middle, 1, v1, True), clip(middle, 1, v0, False)
    front = [q for q in clip(ring, 0, -41.0, False) if -18.2 <= q[1] <= 19.3]   # without the small tab at its east end
    block(m, south, .02, PARAPET, ATTIC)
    block(m, north, .02, PARAPET, ATTIC)
    block(m, west, .05, FLAT, dz=.013)
    block(m, east, .05, FLAT, dz=.013)
    for poly, d in ((south, .02), (north, .02), (west, .05), (east, .05)):
        for a, b in outer_edges(poly, ring, d):
            with wall(m, a, b) as L:
                storeys(m, L, d)
    # the south front: two-storey wings set 0.6 m back with a balustraded terrace on them, and the taller stone centrepiece
    wd, dz = .6, .026
    ring_solid(m, front, G - .35 + dz, GROUND + .1 + dz, ST, -wd)
    ring_solid(m, front, GROUND + dz, WING - .1, BR, -wd - .28)
    ring_solid(m, front, GROUND + .05 + dz, GROUND + .4 + dz, STS, -wd + .08)
    ring_solid(m, front, WING - .25, WING + .05, ST, -wd - .2)
    uf = min(u for u, _ in ring)
    fv = [v for u, v in ring if u < -48]                                          # the front's ends
    cv0, cv1 = (min(fv) + max(fv)) / 2 - 5.3, (min(fv) + max(fv)) / 2 + 5.3        # the centrepiece, on the front's middle
    box(m, uf + .04, -40.6, cv0, cv1, G - .43, CENTRE, ST)
    box(m, uf - .06, -40.75, cv0 - .12, cv1 + .12, CENTRE - .6, CENTRE - .25, STS)   # its cornice, 0.1 m proud, high up
    box(m, uf + .3, -40.9, cv0 + .25, cv1 - .25, CENTRE - .3, CENTRE + .55, ST)      # and its blocking course
    with wall(m, (uf + .04, cv1), (uf + .04, cv0)) as L:
        for x in (-3.2, 0, 3.2):
            window(m, x, G + .9, 2.0, 3.4, arch=6, trim=STS, reveal=.12)              # ground-floor openings
            window(m, x, GROUND + 1.0, 2.0, 6.0, trim=STS, reveal=.12)                # the tall windows of the ceremonial rooms
        balustrade(m, -L / 2 + .3, L / 2 - .3, GROUND + .35, 1.0, ST, y=-.08, depth=.2)  # the first-floor balcony (0.18 m proud)
        m.box(0, -.06, GROUND + .15, L - .4, .26, .2, STS)
    for pa, pb in outer_edges(front, ring, wd):
        if abs(pa[0] - pb[0]) > 1:
            continue
        with wall(m, pa, pb) as L:                                                    # the south face, either side of the centre
            xs = sorted((cv - pa[1]) / (pb[1] - pa[1]) * L - L / 2 for cv in (cv0, cv1))
            for x in [sg * (xs[1] + (L / 2 - xs[1]) * (k + .5) / 3) for sg in (-1, 1) for k in range(3)]:   # the nine bays' outer six
                window(m, x, G + 1.3, 1.8, 2.6, trim=ST, reveal=.15, y=wd)
                window(m, x, G + 6.0, 1.7, 3.2, trim=ST, reveal=.12, y=wd + .28)
        with wall(m, (-41.3, pa[1]), (-41.3, pb[1])) as L2:                           # the second floor over the terrace
            for x in [sg * (xs[1] + (L2 / 2 - xs[1]) * (k + .5) / 3) for sg in (-1, 1) for k in range(3)]:
                window(m, x, WING + .5, 1.7, 2.0, trim=ST, reveal=.12, y=.3)
        with wall(m, pa, pb) as L:
            balustrade(m, -L / 2 + .4, xs[0] - .2, WING + .05, .95, ST, y=wd + .25)   # the terrace on the wings
            balustrade(m, xs[1] + .2, L / 2 - .4, WING + .05, .95, ST, y=wd + .25)


if __name__ == "__main__":
    main(NAME, build, AZ)
