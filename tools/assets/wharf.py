"""Canary Wharf. Each row in wharf_plots.json is a commission for one OSM footprint:
name, roof OD, section, glass, cladding, bay spacing and crown depth (all lengths in m).
Survey and design notes in content/landmarks/SOURCES.md. Blender 5.3, build_assets.py wharf.
"""
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from city_landmarks import export, lathe, obox, prism, rod, solid
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

PLOTS = json.loads((HERE / "wharf_plots.json").read_bytes())
SURVEY = json.loads((HERE / "wharf_survey.json").read_bytes())
PAINT = {
    "fjord": "638ca3", "marine": "46758d", "jade": "518885", "emerald": "366865",
    "teal": "70a8b0", "ink": "364d63", "pearl": "ece5d4", "sand": "d5b895",
    "rose": "bb8168", "silver": "bfced4", "bronze": "a5734c", "graphite": "35434c",
    "louvre": "70818b", "lobby": "ecbf79", "brass": "d39b51", "frit": "b3dbdc",
}


def scale(plan, k):
    return [(x*k, y*k) for x, y in plan]


def rect(x, y, w, d, bevel):
    ring = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corner = [(x+sx*(w/2-bevel), y+sy*d/2), (x+sx*w/2, y+sy*(d/2-bevel))]
        ring.extend(corner[::-1] if sx == sy else corner)
    return ring


def faces(plan):
    for a, b in zip(plan, plan[1:]+plan[:1]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dy)
        yield (a[0]+dx/2, a[1]+dy/2, dx/length, dy/length, length)


def panel(m, face, u, v, width, depth, bottom, top, color):
    x, y, c, s, _ = face
    obox(m, x+u*c+v*s, y+u*s-v*c, width/2, depth/2, bottom, top, math.atan2(s, c), color)


def lobby(m, plan, site, z, head, cladding, spacing, far):
    """Arcade facing the road. Keep the cantilever above the cycle corridor."""
    qx, qy, _ = site["street"]
    walls = [f for f in faces(plan) if f[4] > 5]
    def score(f):
        x, y, c, s, length = f
        return ((qx-x)*s-(qy-y)*c) / math.hypot(qx-x, qy-y) + .012*min(length, 28)
    front = max(walls, key=score)
    width = min(16.25, front[4]*.76)
    panel(m, front, 0, .84, width, 2.95, head-1.31, head-.88, "graphite")
    panel(m, front, 0, 2.29, width+.1, .24, head-1.23, head-.79, cladding)
    if far:
        return
    for wall in walls:
        count = max(1, round(wall[4]/spacing))
        step = wall[4]/count
        for i in range(count):
            u = (i+.5)*step-wall[4]/2
            if wall == front and abs(u) < width*.35:
                continue
            panel(m, wall, u, .17, .64, .89, z-.42, head+.18, cladding)
            panel(m, wall, u, .18, .8, .98, z-.38, z+.52, "graphite")
            panel(m, wall, u, .19, .85, 1.04, head-.61, head+.14, cladding)
            if i % 3 == 1:
                panel(m, wall, u+step*.33, .06, step*.44, .19, head-1.4, head-1.18, "lobby")
    w = width*.57
    panel(m, front, 0, .1, w, .37, z-.23, head-1.1, "graphite")
    panel(m, front, 0, .29, w-.25, .13, z+.07, z+3.02, "jade")
    panel(m, front, 0, .32, w-.32, .14, z+3.19, head-1.25, "lobby")
    for i in range(-2, 3):
        panel(m, front, i*w*.24, .35, .135, .22, z-.14, head-1.22, "silver")
    for sign in (-1, 1):
        panel(m, front, sign*.22, .42, .06, .26, z+.92, z+1.88, "brass")
        panel(m, front, sign*w*.52, .31, .31, .36, z-.24, head-.91, cladding)


def storeys(m, plan, start, end, kind, glass, trim, pitch, far):
    """A single glazed volume carries the window shader. Model deep reveals, fins
    and projecting slabs in silhouette, retaining the primary rhythm at distance.
    """
    prism(m, plan, start, end, glass, True)
    flats = kind in ("terraces", "park", "pinnacle")
    floors = max(1, round((end-start)/(3.28 if flats else 4.15)))
    depth, height, band = {
        "terraces": (1.084, .71, trim), "park": (1.052, .8, trim),
        "stone": (1.026, 1.48, trim), "arcade": (1.04, .92, trim),
        "ribbons": (1.037, 1.15, trim), "citi": (1.014, .98, "ink"),
        "pinnacle": (1.009, .36, "louvre"), "rotunda": (1.035, 1.13, trim),
    }.get(kind, (1.012, .66, "louvre"))
    cadence = 3 if flats else 4
    for i in range(1, floors, cadence if far else 1):
        z = start+i*(end-start)/floors
        belt = kind in ("churchill", "bank", "pinnacle", "upper", "citi") and i % 12 == 1
        prism(m, scale(plan, depth+.009*int(belt)), z, z+(1.55 if belt else height), trim if belt else band)
    if kind in ("ribbons", "terraces", "pinnacle") or (far and kind not in ("stone", "citi", "bank")):
        return
    masonry = kind in ("stone", "arcade", "rotunda")
    for wall in faces(plan):
        length = wall[-1]
        if length < 4:
            continue
        n = max(1, round(length/pitch))
        for i in range(0, n, 3 if far else 1):
            u = (i+.5)*length/n-length/2
            major = i in (0, n-1) or kind == "citi" and i % 4 == 0
            w = 1.15 if masonry else .79 if major else .31
            panel(m, wall, u, .13, w, .98 if major else .66, start+.12, end-.18, trim)


def atrium(m, name, base, top, rise, glass, trim, far):
    """Wintergardens span across the street frontage. Crossrail's long timber
    lattice runs along the dock and flares over the two ends of the station.
    """
    rail = name == "crossrail-place"
    half = 143 if rail else 15.5 if name.startswith("west") else 16.7
    w, spring = (17.1 if rail else 19.25), top-rise
    def point(x, angle, offset=0):
        y, z = (w+offset)*math.sin(angle), spring+(rise+offset)*math.cos(angle)
        if rail:
            return x*(1+.041*math.cos(angle)), y, z
        return y, x, z
    count = 8 if far else 12
    arc = [(i/count-.5)*math.pi for i in range(count+1)]
    def section(x):
        edge = [point(x, a) for a in arc]
        return [(*edge[0][:2], base), *edge, (*edge[-1][:2], base)]
    solid(m, [section(-half), section(half)], glass, True)
    bays = (11 if far else 32) if rail else (4 if far else 9)
    for i in range(bays+1):
        x = (2*i/bays-1)*half
        for j, (a, b) in enumerate(zip(arc, arc[1:])):
            p, q = point(x, a), point(x, b)
            if rail and i < bays:
                u = x+2*half/bays
                rod(m, point(x, a, .04), point(u, b, .04), .25, trim, 5)
                rod(m, point(x, b, -.06), point(u, a, -.06), .25, trim, 5)
            if not rail or i in (0, bays):
                rod(m, p, q, .34 if rail else .22, "silver")
        for sign in (-1, 1):
            p = point(x, sign*math.pi/2)
            rod(m, (*p[:2], base+.05), (*p[:2], spring+.16), .31, trim, 5)
    for a in arc[::2]:
        rod(m, point(-half-.09, a), point(half+.09, a), .17, "pearl")
    if not rail:
        for side in (-1, 1):
            for i in range(-5, 6):
                p = point(side*(half+.08), i*.235)
                rod(m, (*p[:2], base+.13), p, .19, "silver", 5)
            m.box(0, side*(half+.87), base+4.8, 19, 3.1, .51, "silver")
    else:
        for z in (7.4, 12.1, 17):
            m.box(0, 0, z, 287, 35, .89, "pearl", 2.5)


def station(m, name, base, top, glass, far):
    """Two opposing, tapering fans of curved laminated glass over the escalators."""
    sign = 1 if name.endswith("east") else -1
    def arch(t):
        x = sign*(12-27*t)
        width = 12.8*math.sqrt(1-.985*t*t)
        h = (top-base)*(1-.88*t*t)
        return [(x, width*math.sin(a), base+h*(.46+.54*math.cos(a))) for a in angles]
    angles = [(i/12-.5)*math.pi for i in range(13)]
    rings = []
    n = 4 if far else 9
    for i in range(n+1):
        row = arch(i/n)
        rings.append([(*row[0][:2], base), *row, (*row[-1][:2], base)])
        for p, q in zip(row, row[1:]):
            rod(m, p, q, .18, "silver")
    solid(m, rings, glass, True)
    for p in arch(0)[::2]:
        rod(m, (*p[:2], base+.04), p, .16, "silver")
    m.box(11.9*sign, 0, base+2.87, 1.3, 15, .39, "ink")
    m.box(12.49*sign, 0, base+2.96, .28, 12, .12, "frit")


def build(key, far):
    name, top, kind, glass, trim, pitch, cap = PLOTS[key]
    site = SURVEY[key]
    plan, base = site["plan"], site["base"]-.64
    m = KitMesh()
    if kind in ("vault", "lattice"):
        atrium(m, name, base, top, cap, glass, trim, far)
        return m
    if kind == "shell":
        station(m, name, base, top, glass, far)
        return m

    if kind == "link":
        # The narrow return along the dock is a raised link, not another tower.
        prism(m, plan, 9.3, top-.4, glass, True)
        prism(m, scale(plan, 1.014), top-.65, top, trim)
        for x in (-17, -5, 7, 18):
            m.box(x, 0, base, 1.33, 2.6, 6.3, "louvre")
        for x, y in [(-17, -19), (18.6, 26)]:
            m.box(x, y, base+.12, 1.9, 2.35, 6.5, "graphite")
        if not far:
            for wall in faces(plan):
                n = int(wall[-1]/2)
                for i in range(n):
                    panel(m, wall, ((i+.5)/n-.5)*wall[-1], .04, .21, .28, 9.36, top-.24, trim)
        return m
    if kind == "cascade":
        # Westferry Road's riverfront steps up towards the north.
        prism(m, plan, base, 15, glass, True)
        for i in range(15):
            z = 14.5+3.5*i
            y = -42+3.58*i
            ring = rect(.5+i*.12, (y+39)/2, 15.7, 39-y, 1.4)
            prism(m, ring, z, min(z+3.68, top-.52), glass, True)
            if not far or i%3 == 0:
                prism(m, scale(ring, 1.066), z+.16, z+.89, trim)
        m.box(2, 24, top-2, 12, 20, 2, "louvre", 1.4)
        return m
    z = max(base+.48, site["street"][2] if site["distance"] < 50 else base+.65)
    head = min(z+6.5, top-cap-1.58)
    prism(m, plan, base, head, "ink", True)
    prism(m, scale(plan, 1.004), base+.04, z+.34, "graphite")
    prism(m, scale(plan, 1.023 if name == "seven-westferry-circus" else 1.033), head-.45, head+.58, trim)
    lobby(m, plan, site, z, head, trim, pitch, far)
    roof = top-cap
    # Shoulder height OD and the actual tower occupying only part of each podium.
    towers = {
        "citi": (47, rect(-2, 0, 49, 49, 1.3)),
        "churchill": (51, rect(3, 4, 53, 49, 3.6)),
        "upper": (58, rect(0, -7, 51, 71, 2.4)),
        "bank": (46, rect(-3, -6, 58, 55, 4.8)),
        "prow": (37, [(-33, -9), (-28, -24), (17, -24), (31, -15), (32, 16),
                      (25, 24), (-20, 24), (-32, 15)]),
        "rotunda": (46, rect(-10, -6, 35, 63, 2)),
        "park": (52, rect(-1, 14, 26, 31, 1) if name == "ten-park-drive" else rect(9, 0, 31, 27, 1)),
    }
    shaft = scale(plan, .974)
    if kind in towers or kind == "steps":
        knee, upper = towers.get(kind, (head+.62*(roof-head), scale(plan, .81)))
        storeys(m, shaft, head+.1, knee, kind, glass, trim, pitch, far)
        prism(m, scale(plan, 1.007), knee-.84, knee+.35, trim)
        shaft, head = upper, knee
    if kind == "rotunda":
        lathe(m, 13, -9, [(41, 16.5), (74, 16.5), (76, 14.9)], glass, 24, True)
        for i in range(7):
            lathe(m, 13, -9, [(46.6+4*i, 17), (47.6+4*i, 17)], trim, 24)
        lathe(m, 13, -9, [(75.8, 15), (83, 4)], "louvre", 24)
    storeys(m, shaft, head+.05, roof, kind, glass, trim, pitch, far)
    prism(m, scale(shaft, 1.025), roof-.71, roof+.23, trim)
    if kind == "blade":
        x0, x1 = min(x for x, y in shaft), max(x for x, y in shaft)
        solid(m, [[(x, y, roof-.12) for x, y in scale(shaft, .98)],
                  [(x, y, top-cap*.78*(x1-x)/(x1-x0)) for x, y in scale(shaft, .98)]], "louvre")
    elif kind == "arcade":
        solid(m, [[(x*k, y*k, h) for x, y in shaft] for h, k in [(roof-.1, .93), (top, .53)]], glass, True)
        for x, y in shaft:
            rod(m, (.93*x, .93*y, roof), (.53*x, .53*y, top), .17, trim)
    elif kind == "pinnacle":
        prism(m, scale(shaft, .995), roof-.12, top, "teal", True)
        for x, y in shaft:
            rod(m, (x, y, head+.1), (x, y, top), .33, "silver")
    else:
        setback = {"citi": .89, "bank": .92, "churchill": .96, "fins": .9, "ribbons": .82}.get(kind, .73)
        prism(m, scale(shaft, setback), roof-.17, top-.28, "louvre")
        prism(m, scale(shaft, setback+.021), top-.45, top, trim)
        if cap >= 4:
            for i in range(1, 4):
                h = roof+cap*i/5
                prism(m, scale(shaft, setback+.012), h, h+.28, "graphite")
    if kind == "citi":
        for x in (-25.97, 21.97):
            for y in (-24, 24):
                m.box(x, y, head-.4, 2.3, 2.3, top-head-1, "silver", .35)
    if kind == "churchill":
        m.box(-22, 4, head-.2, 7, 22, top-head-.43, "silver", 1.1)
        m.box(-25.4, 4, head+.4, 1, 15, top-head-1.42, "ink")
    if kind == "upper":
        m.box(0, 32, 56, 31, 12, 87, "louvre", 1.3)
        for x in (-13, -6, 0, 6, 13):
            m.box(x, 38, 56.5, 1.2, 1, 86.75, "pearl")
    return m


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("Dock Cladding", .68, .09)
    MATERIALS[True] = make_material("Wharf Glass", .25, .16)
    for key, value in PAINT.items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for key, (name, *_) in PLOTS.items():
        if not only or name in only:
            export(name, build(key, False), 15000, 8.3)
            export(name+"-lod1", build(key, True), 4000, 8.3)
