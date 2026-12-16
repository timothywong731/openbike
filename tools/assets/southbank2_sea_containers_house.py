"""Sea Containers House, 20 Upper Ground, by Blackfriars Bridge (Warren Platner, designed 1974 as a hotel, opened 1978 as offices; its
south wing a hotel since 2014; no list entry was found): a long cream riverside block of deep concrete bands over bronze glazing, stepping back
in glazed storeys to a curved-roofed centre, with a round stair tower at each end.

python tools/assets/build_assets.py southbank2_sea_containers_house

Survey (lm164_southbank2_survey.json, OSM way 28967337). The outline runs 0.3 degrees clockwise of the survey grid, so the plan is built
in that frame (u east, v north towards the river). EA LiDAR DSM on a 3 m and a 2 m grid (ground 3.1-5 m OD; heights m OD):
- the podium over the whole outline at 18 (the DSM's 18-19 over the low south parts east and west of the south wing);
- the river block (u -55..50, v -5..25) banded to 43.7, its edge terraces read at 43.6-44 on the east wing and the centre's west side;
- a glazed storey set back to 48 (the east wing's roof, DSM 48.1-48.3) and a second to 51.2 over the west wing and the centre
  (DSM 51.2, its north face at v 15 west of the centre and 24.5 in it), the stepped tiers falling to the river and the ends;
- the centre (u -11.5..15.5, v -4..17) a third glazed storey under a curved roof to 57.4 (the DSM top 57.55);
- the south wing to Upper Ground (u -2..18, v -50..-4) banded to 53.3 with a glazed top storey to 55.6 (DSM 52.3-53 at its edges,
  55.1-55.9 over it) and a stair core at its south end (52.5);
- a concrete core at the west wing's south-west (u -50.5..-45.5, DSM 51.2), the round stair towers at u -54 (DSM 54.2) and u 52.5
  (DSM 49.3), and a lower block at the west end (DSM 20-34).
Storey heights (3.2 m), band depth, the mullion rhythm, the colours and the roof's section are stylised (content/landmarks/SOURCES.md).
The podium is given the whole outline, including the strip of the riverside walk the DSM reads as open ground west of the centre.
No lettering: the building's name letters on the roof, its signs and the gilded globes and figures are left out.

Lane rule: everything stands on or inside the OSM outline: the podium's bands on the outline itself and its glazing 0.8 m in, every
mass above it inside the outline.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import area, at, offset, run, stack, turn

NAME = "sea-containers-house"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"sch-band": "d6cdb9", "sch-soffit": "b2a997", "sch-fin": "c9c0ac", "sch-core": "cdc4b0", "sch-roof": "a39c90",
           "sch-crown": "b9b2a5", "sch-glass": "4d4336"}
SURVEY = json.loads((Path(__file__).resolve().parent / "lm164_southbank2_survey.json").read_text(encoding="utf-8"))
UV = turn(-.3)
BAND, SOFFIT, FIN, CORE, ROOF, GLASS = (("sch-band", False), ("sch-soffit", False), ("sch-fin", False), ("sch-core", False),
                                         ("sch-roof", False), ("sch-glass", True))
SETBACK = .8      # the glazing behind the bands
DEPTH = 1.1       # a band's depth (the spandrel)
STOREY = 3.2
PODIUM = 18.0     # the podium's roof, m OD (DSM 18-19)
RIVER = 43.7      # the river block's banded top (DSM 43.6-44 on its terraces)
SOUTH = 53.311    # the south wing's banded top: in step with the river block's floors, 1 cm off its planes
TIER1, TIER2, TIER3 = 48.0, 51.2, 54.0   # the glazed storeys' roofs
CROWN = 57.4      # the curved roof's crown (DSM top 57.55)

# The masses in (u, v), each CCW from above.
BLOCK = [(-54.8, -4.8), (18.0, -4.8), (18.0, 3.0), (50.5, 3.0), (50.5, 25.2), (-21.0, 25.2), (-21.0, 16.6), (-54.8, 16.6)]
STEP1 = [(-54.0, -4.0), (17.0, -4.0), (17.0, 6.0), (46.5, 6.0), (46.5, 20.5), (17.0, 20.5), (17.0, 24.6), (-17.8, 24.6),
         (-17.8, 16.0), (-54.0, 16.0)]
STEP2 = [(-53.0, -3.4), (16.4, -3.4), (16.4, 24.0), (-17.2, 24.0), (-17.2, 15.0), (-53.0, 15.0)]
CENTRE = (-11.5, 15.5, -4.0, 17.2)              # u0 u1 v0 v1
WING = [(-2.0, -49.6), (18.0, -49.6), (18.0, -4.4), (-2.0, -4.4)]
WING_TOP = [(0.2, -47.6), (15.8, -47.6), (15.8, -5.0), (0.2, -5.0)]
STAIR = [(4.9, -53.5), (14.1, -53.5), (14.1, -49.2), (4.9, -49.2)]
WEST_CORE = [(-50.5, -15.7), (-45.5, -15.7), (-45.5, -4.5), (-50.5, -4.5)]
WEST_END = [(-60.3, 0.0), (-54.4, 0.0), (-54.4, 7.0), (-60.3, 7.0)]
TOWERS = [((-54.0, 3.0), 3.4, 54.2), ((52.5, 12.0), 3.0, 49.2)]   # the round stair towers: centre, radius, top


def ring(poly):
    return [UV(u, v) for u, v in poly]


def fins(m, ring_, z0, z1, pitch, width):
    """Concrete mullions between the bands, pitch apart along every edge, none within 1.2 m of a corner."""
    for i, a in enumerate(ring_):
        b = ring_[(i + 1) % len(ring_)]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        inward = (-d[1], d[0])
        usable = length - 2.4 - width
        if usable < pitch * .5:
            continue
        n = int(usable // pitch) + 1
        for k in range(n):
            c = 1.2 + width / 2 + (usable - (n - 1) * pitch) / 2 + k * pitch
            p = lambda s, w: (a[0] + d[0] * s + inward[0] * w, a[1] + d[1] * s + inward[1] * w)
            pts = [p(c - width / 2, .16), p(c + width / 2, .16), p(c + width / 2, SETBACK + .06), p(c - width / 2, SETBACK + .06)]
            stack(m, [at(pts, z0), at(pts, z1)], [FIN], FIN, FIN)


def block(m, poly, z0, z1, depth=DEPTH, storey=STOREY, pitch=3.0, width=.3):
    """Glazing SETBACK in from z0, under concrete bands DEPTH deep on the ring every storey down from z1 (the top one its roof),
    mullions between them."""
    r = ring(poly)
    assert area(r) > 0
    glass = offset(r, SETBACK)
    stack(m, [at(glass, z0), at(glass, z1 - depth + .05)], [GLASS], GLASS, GLASS)
    zb = z1
    while zb - depth > z0 + 1.0:
        stack(m, [at(r, zb - depth), at(r, zb - depth + .25), at(r, zb)], [SOFFIT, BAND], SOFFIT, ROOF if zb == z1 else BAND)
        zb -= storey
    fins(m, r, z0 + .011, z1 - depth + .3, pitch, width)


def plain(m, poly, z0, z1, finish=CORE):
    r = ring(poly)
    stack(m, [at(r, z0), at(r, z1 - .5), at(offset(r, .25), z1 - .5), at(offset(r, .25), z1)], [finish, ROOF, finish], finish, ROOF)


def build(p):
    from city_landmarks import solid
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    # The podium on the outline: two tall glazed storeys between bands.
    outline = [tuple(q) for q in p["outline"]]
    glass = offset(outline, SETBACK)
    stack(m, [at(glass, foot), at(glass, PODIUM - DEPTH + .05)], [GLASS], GLASS, GLASS)
    for top in (PODIUM, 11.2):
        stack(m, [at(outline, top - DEPTH), at(outline, top - DEPTH + .25), at(outline, top)], [SOFFIT, BAND], SOFFIT,
              ROOF if top == PODIUM else BAND)
    fins(m, outline, foot + .011, PODIUM - DEPTH + .3, 3.0, .35)
    # The river block, its glazed tiers, the south wing.
    block(m, BLOCK, PODIUM - .3, RIVER)
    block(m, STEP1, RIVER - .3, TIER1, depth=.7, storey=99, pitch=2.0, width=.2)
    block(m, STEP2, TIER1 - .3, TIER2, depth=.7, storey=99, pitch=2.0, width=.2)
    u0, u1, v0, v1 = CENTRE
    block(m, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], TIER2 - .3, TIER3, depth=.7, storey=99, pitch=2.0, width=.2)
    block(m, WING, PODIUM - .313, SOUTH)
    block(m, WING_TOP, SOUTH - .3, 55.6, depth=.7, storey=99, pitch=2.0, width=.2)
    block(m, WEST_END, PODIUM - .287, 30.911)
    plain(m, STAIR, PODIUM - .32, 52.5)
    plain(m, WEST_CORE, PODIUM - .33, 51.0)
    # The round stair towers: plain concrete drums, a coping ring.
    for (cu, cv), radius, top in TOWERS:
        drum = [UV(cu + radius * math.cos(a * math.tau / 16), cv + radius * math.sin(a * math.tau / 16)) for a in range(16)]
        stack(m, [at(drum, PODIUM - .34), at(drum, top - .6)], [CORE], CORE, ROOF)
        cap = offset(drum, -.15)
        stack(m, [at(cap, top - .7), at(cap, top)], [BAND], SOFFIT, ROOF)
    # The curved roof over the centre, its axis along v: flat-topped, rounded down to the sides.
    half, mid, rise = (u1 - u0) / 2 - .3, (u0 + u1) / 2, CROWN - TIER3
    arc = [(mid + half * s, TIER3 + rise * (1 - abs(s) ** 3) ** .5) for s in (-1 + 2 * k / 16 for k in range(17))]
    section = [(arc[0][0], TIER3 - .25)] + arc + [(arc[-1][0], TIER3 - .25)]
    solid(m, [[(*UV(u, v), z) for u, z in section] for v in (v0 + .3, v1 - .3)], "sch-crown")
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE, survey=SURVEY)
