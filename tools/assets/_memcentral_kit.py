"""Shared set-up for the 1.6.4 memcentral memorials (tools/assets/memcentral_*.py; build_assets.py runs those, never this).

The builders reuse the borough group's helpers (_borough_kit.py) as they are; this module points the kit at
lm164_memcentral_survey.json and keeps the fleet group's lane guard. Run by hand, it writes that survey:

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_memcentral_kit.py

Most of these memorials are not buildings in the world chunks: the game draws nothing for them, so they are sited by heritage.json
alone (as the Cenotaph is) and replace no footprint. Their outlines are given here instead (FOOTPRINTS, BNG): the OSM way where
one is mapped, else a plan drawn about the memorial's OSM node from its published size, written "n<node id>". The two that are
chunk buildings (the Guards Crimean War Memorial, the York Water Gate) are surveyed from the chunks like any landmark. No --route:
every frame's +y is grid north (bearing 0).
"""
import math

WAVE = "lm164_memcentral"
if __name__ != "__main__":   # the builders, in Blender (the borough kit needs bpy); the survey runs in the worldbuild venv
    import _borough_kit as kit
    from _borough_kit import *  # noqa: F401,F403  (the builders take the borough helpers from here)
    from _fleet_kit import guard  # noqa: F401  (the lane rule: below 2.3 m every vertex inside the outline)

    kit.SURVEY = kit.HERE / f"{WAVE}_survey.json"


def _rect(e, n, length, width, bearing):
    """A length by width rectangle about (e, n), its length along bearing (degrees from grid north)."""
    b = math.radians(bearing)
    ax, ay, cx, cy = math.sin(b) * length / 2, math.cos(b) * length / 2, math.cos(b) * width / 2, -math.sin(b) * width / 2
    return [(e - ax - cx, n - ay - cy), (e + ax - cx, n + ay - cy), (e + ax + cx, n + ay + cy), (e - ax + cx, n - ay + cy)]


def _octagon(e, n, r):
    """A regular octagon about (e, n), r to its corners, flats square to the grid."""
    return [(e + r * math.cos(math.pi / 8 + k * math.pi / 4), n + r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


# name: (ids, outline or None for a chunk building)
SITES = {
    "boudica-group": ("osm-231879495", [(530325.6, 179683.5), (530325.7, 179689.2), (530330.2, 179689.1), (530330.1, 179683.3)]),
    "women-of-world-war-ii": ("osm-297183679", [(530152.9, 179958.2), (530153.2, 179953.3), (530155.0, 179953.4),
                                                (530154.7, 179958.3)]),
    "guards-crimean-war-memorial": ("osm-572758808", None),
    # the pylon's stepped base, square to the Embankment's river wall (way 159663101, bearing 9.5 degrees there)
    "raf-memorial": ("n25507033", _rect(530365.8, 180009.5, 4.6, 4.6, 9.5)),
    # the granite range, 25 m long (Wikipedia) and 2.8 m deep (the LiDAR DSM's strip), along the river wall
    "battle-of-britain-monument": ("n25507034", _rect(530344.9, 179891.8, 25.0, 2.8, 7.5)),
    # the octagonal granite plinth and steps, about 5 m across (the DSM's base)
    "eleanor-cross": ("n10969212579", _octagon(530199.7, 180500.2, 2.6)),
    # the pedestal (OSM building way, stone, height 4); the statue is node 12877095809
    "charles-i-statue": ("osm-267214563", [(530039.4, 180374.7), (530037.6, 180374.1), (530038.6, 180371.1),
                                           (530040.4, 180371.7)]),
    "york-water-gate": ("osm-1184091184", None),
    # the roughly square plinth (Historic England 1392374), its size read from the statue's scale; turned to face Parliament
    "churchill-statue": ("n347142989", _rect(530142.4, 179653.2, 3.0, 3.0, 110.0)),
    # the circular pedestal's plinth and the allegorical groups round it, about 7 m across (the LiDAR DSM's low platform)
    "gladstone-memorial": ("n1928917133", _octagon(530934.9, 181023.1, 3.5)),
}


# ---- stylised figures (controller ruling: procedural faceted forms, no image pipeline) ---------------------------------------
# Each builds a KitMesh in its own frame, life size, facing +x, standing on z 0; put() turns, moves and scales it into place.

def put(dst, src, ang=0.0, dx=0.0, dy=0.0, dz=0.0, k=1.0):
    """src's mesh scaled by k, turned ang (radians) about z and moved to (dx, dy, dz), appended to dst."""
    c, s = math.cos(ang), math.sin(ang)
    base = len(dst.verts)
    dst.verts += [(dx + k * (x * c - y * s), dy + k * (x * s + y * c), dz + k * z) for x, y, z in src.verts]
    dst.faces += [tuple(base + i for i in f) for f in src.faces]
    dst.finishes += src.finishes


def _barrel(m, h, r, stations, color):
    """A body along the direction r (radians up from +x, in the x-z plane) from h: (t along, half width, half height) rings."""
    from city_landmarks import solid
    d, up = (math.cos(r), math.sin(r)), (-math.sin(r), math.cos(r))
    rings = []
    for t, w, hh in stations:
        cx, cz = h[0] + d[0] * t, h[1] + d[1] * t
        rings.append([(cx + up[0] * hh * zc, w * yc, cz + up[1] * hh * zc) for yc, zc in
                      ((-1, 0), (-.75, -.8), (0, -1), (.75, -.8), (1, 0), (.75, .8), (0, 1), (-.75, .8))])
    solid(m, rings, color)


def horse(color, rear=0.0, step=False):
    """A horse with its hind hooves at x 0, facing +x, about 1.6 m at the withers: rear (radians) lifts the forehand on bent
    hind legs, its forelegs folded up; step raises the near foreleg (a walking statue's)."""
    from urban import KitMesh
    t = KitMesh()
    hip = (.12, 1.12 - .12 * (rear > 0))
    d = (math.cos(rear), math.sin(rear))
    sh = (hip[0] + 1.0 * d[0], hip[1] + 1.0 * d[1])                          # the shoulder
    _barrel(t, hip, rear, [(-.38, .12, .16), (-.25, .22, .27), (.05, .27, .32), (.5, .28, .33), (.85, .25, .31),
                            (1.12, .17, .24)], color)
    up = (-d[1], d[0])
    root = (sh[0] + .1 * d[0] + .12 * up[0], sh[1] + .1 * d[1] + .12 * up[1])
    a = rear + math.radians(52 if rear else 58)
    poll = (root[0] + (.7 if rear else .78) * math.cos(a), root[1] + (.7 if rear else .78) * math.sin(a))      # the top of the neck
    t.beam((root[0], 0, root[1]), (poll[0], 0, poll[1]), .17, color, 6, tip=.11)
    a = rear - math.radians(52)
    nose = (poll[0] + .55 * math.cos(a), poll[1] + .55 * math.sin(a))
    t.beam((poll[0] - .04, 0, poll[1] + .02), (nose[0], 0, nose[1]), .12, color, 6, tip=.075)     # the head
    for s in (-1, 1):
        ear = (poll[0] - .02, poll[1] + .06) if rear else (poll[0] - .06, poll[1] + .02)      # rooted in the neck's top
        t.beam((ear[0], s * .05, ear[1]), (ear[0] - .02, s * .07, ear[1] + .14), .03, color, 4, tip=.01)  # ears
        # the hind legs: thigh to hock, cannon to the hoof
        hock = (hip[0] - .22, .5 if rear == 0 else .42)
        t.beam((hip[0] - .1, s * .15, hip[1] - .05), (hock[0], s * .14, hock[1]), .1, color, 6, tip=.065)
        t.beam((hock[0], s * .14, hock[1] + .03), (0, s * .14, .06), .055, color, 5)
        t.box(0, s * .14, -.02, .14, .12, .09, color)
        # the forelegs
        top = (sh[0] - .05 * d[0] - .2 * up[0], sh[1] - .05 * d[1] - .2 * up[1])
        if rear > 0:
            knee = (top[0] + .32, top[1] - .32)
            hoof = (knee[0] - .08, knee[1] - .34)
        elif step and s > 0:
            knee = (top[0] + .2, .62)
            hoof = (knee[0] - .02, .3)
        else:
            knee, hoof = (top[0] + .02, .5), (top[0] + .04, .06)
        t.beam((top[0], s * .15, top[1]), (knee[0], s * .15, knee[1]), .09, color, 6, tip=.06)
        t.beam((knee[0], s * .15, knee[1] + .02), (hoof[0], s * .15, hoof[1]), .055, color, 5)
        if hoof[1] < .1:
            t.box(hoof[0], s * .15, -.02, .14, .12, .09, color)
    rump = (hip[0] - .36 * d[0] + .1 * up[0], hip[1] - .36 * d[1] + .1 * up[1])
    t.beam((rump[0], 0, rump[1]), (rump[0] - .3, 0, max(rump[1] - .75, .15)), .07, color, 5, tip=.03)   # the tail
    return t


def person(color, h=1.8, robe=True, arms=((.0, -.25, .55), (.0, .25, .55)), lean=0.0):
    """A standing figure facing +x, h tall: robe (a gown to the feet) or legs and a coat; arms are each hand's (x, y, z) as a
    share of h, from the shoulders. lean tips the body forward (radians)."""
    from urban import KitMesh
    t, k = KitMesh(), h / 1.8
    if robe:
        t.lathe(0, 0, [(0, .3 * k), (.55 * k, .26 * k), (.95 * k, .21 * k)], color, 8)
    else:
        for y in (-.11, .11):
            t.beam((0, y * k, .02), (0, y * k, .85 * k), .08 * k, color, 6)
            t.box(.05 * k, y * k, -.02, .25 * k, .11 * k, .1 * k, color)
        t.lathe(0, 0, [(.62 * k, .25 * k), (.95 * k, .22 * k)], color, 8)
    sx = math.sin(lean) * .5 * k
    t.rectangular(sx * .2, 0, [(.92 * k, .36 * k, .23 * k), (1.32 * k, .42 * k, .25 * k), (1.47 * k, .38 * k, .22 * k)], color)
    t.lathe(sx * .4, 0, [(1.45 * k, .055 * k), (1.53 * k, .06 * k), (1.57 * k, .1 * k), (1.7 * k, .1 * k), (1.78 * k, .06 * k),
                         (1.8 * k, .02 * k)], color, 6)
    for s, (x, y, z) in zip((-1, 1), arms):
        a = (sx * .3, s * .2 * k, 1.42 * k)
        b = (x * h, y * h if y else s * .25 * k, z * h)
        el = ((a[0] + b[0]) / 2 + .04 * k, (a[1] + b[1]) / 2 + s * .03 * k, (a[2] + b[2]) / 2)
        t.beam(a, el, .055 * k, color, 5)
        t.beam(el, b, .05 * k, color, 5, tip=.04 * k)
    return t


def survey():
    import _landmark_survey as ls
    chunk = ls._footprints

    def footprints(world, ids):
        own = {ls._oid(i): fp for i, fp in (v for v in SITES.values()) if fp and ls._oid(i) in map(ls._oid, ids)}
        rest = [i for i in ids if ls._oid(i) not in own]
        return own | (chunk(world, rest) if rest else {})

    ls._footprints = footprints
    return ls.main([WAVE] + [f"{name}={ids}:stone" for name, (ids, _) in SITES.items()])


if __name__ == "__main__":
    raise SystemExit(survey())
