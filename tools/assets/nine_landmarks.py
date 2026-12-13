"""London's western crossings, parks, concert hall and Docklands skyline.
Run with build_assets.py nine_landmarks. Survey notes in content/landmarks/SOURCES.md.
Local x runs across a site, y along its bearing. All heights are metres OD.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "worldbuild")]
from city_landmarks import box, lathe, obox, prism, rod, slab_y, solid, export, PALETTE
from urban import COLORS, MATERIALS, KitMesh, linear, make_material
from worldbuild.bridges import SPANS

FINISH = {
    "sky": "7ba2b5", "quay": "436376", "silver": "c7d3d6", "steel": "8c9fa7", "pool": "559397",
    "terracotta": "ab543e", "ochre": "dc945d", "biscuit": "ebc18b", "oxide": "5c8982", "ruby": "94352b",
    "leaf": "285a4a", "sage": "65917a", "rose": "e6a2a8", "aqua": "7abac1", "ivory": "fff0d6",
}
SIGNS = (-1, 1)


def canada(far, east=False):
    """The pyramid and vertical stainless bays at One. Eight has rounded corners,
    dark spandrels and a narrower silver crown above the glazed shoulders.
    """
    m = KitMesh()
    base, top, half = (1, 201, 28) if east else (9, 216, 25)
    bevel = 5 if east else 1.2
    m.box(0, 0, base, 57, 57, 14.5 - base, "quay", bevel, True)
    m.box(0, 0, 14, 58, 58, 1.6, "silver", bevel)
    m.box(0, 0, 15, half*2, half*2, top-15, "pool" if east else "sky", bevel, True)
    if east:
        m.rectangular(0, 0, [(200, 54, 54), (205, 51, 51), (210.5, 40, 40)], "silver", 6)
        m.box(0, 0, 203.9, 52, 52, 1.4, "steel", 5.9)
    else:
        m.box(0, 0, 214, 50.7, 50.7, 3.5, "silver", .8)
        m.rectangular(0, 0, [(217, 49.8, 49.8), (244, .85, .85)], "steel", sheen=True)
        lathe(m, 0, 0, [(243.7, .45), (244.5, .35)], "kiosk-red")
        for sx in SIGNS:
            for sy in SIGNS:
                rod(m, (sx*24.8, sy*24.8, 217.2), (sx*.34, sy*.34, 243.95), .35, "silver")
    floors = 46 if east else 49
    for i in range(1, floors, 4 if far else 1):
        z = 15.7 + i*(top-16)/floors
        m.box(0, 0, z, half*2+.28, half*2+.28, 1.25 if east else .86, "quay" if east else "steel", bevel)
    for face in range(4):
        angle = face*math.pi/2
        c, s = math.cos(angle), math.sin(angle)

        def panel(u, v, w, d, z0, z1, color):
            obox(m, u*c-v*s, u*s+v*c, w/2, d/2, z0, z1, angle, color)

        for i in range(-5, 6):
            if not east or not far:
                panel(i*4.5, half+.1, .52 if east else 1.28, .76, 15.35, top+.2, "silver")
            if not far:
                panel(i*4.45, 28.5, .76, 1.06, 9.4, 14.4, "silver")
        if not far:
            panel(0, 29.4, 18, 3, 13.5, 13.95, "steel")
            panel(0, 28.58, 8, .44, 9.55, 13.8, "window-light")
            for u in (-4, -2, 0, 2, 4):
                panel(u, 28.8, .16, .26, 9.62, 13.65, "ivory")
    return m


def newfoundland(far):
    """Tapered ends and a contrasting diamond exoskeleton on both long faces."""
    m = KitMesh()
    outline = [(-5.6, -28), (5.6, -28), (13.2, -6), (13.2, 6), (5.6, 28), (-5.6, 28), (-13.2, 6), (-13.2, -6)]
    prism(m, outline, 3.8, 222, "quay", True)
    prism(m, [(x*.94, y*.96) for x, y in outline], 221, 226, "steel")
    for i in range(1, 59, 6 if far else 1):
        z = 9+i*3.55
        prism(m, [(x*1.012, y*1.006) for x, y in outline], z, z+.57, "sky")
    for j, (a, b) in enumerate(zip(outline, outline[1:]+outline[:1])):
        if j in (0, 4):
            continue
        for i in range(7):
            z = 7+i*30.7
            for start, end in [(a, b), (b, a)]:
                rod(m, (*start, z), (*end, z+30.72), .55, "silver", 5)
    return m


def park_drive(far):
    """Three zones of cylindrical terraces. Deep staggered bays in the middle."""
    m = KitMesh()
    sides = 20 if far else 32
    lathe(m, 0, 0, [(4.9, 19.4), (57, 19.4), (58, 18.4), (145, 18.4), (146, 19.7), (209, 19.7)], "quay", sides, True)
    for i in range(58):
        if far and i % 3:
            continue
        z = 10+i*3.45
        r = 22 if i < 14 else 20.6 if i < 40 else 21.5
        lathe(m, 0, 0, [(z, r), (z+.77, r)], "portland", sides)
        if not far and 14 <= i < 40:
            for k in range(8):
                a = (k+i*.5)*math.pi/4
                obox(m, 19*math.cos(a), 19*math.sin(a), 2.8, 2.6, z+.24, z+3.6, a, "stone-light")
    lathe(m, 0, 0, [(208.7, 21), (212, 21)], "portland", sides)
    return m


def concert_hall(far):
    """An elliptical drum. Build the arcades in the round then stretch to plan."""
    m = KitMesh()
    sides = 48
    lathe(m, 0, 0, [(9, 39), (46, 39)], "terracotta", sides)
    for z, r, height, colour in [(19, 39.5, 1.4, "portland"), (27, 39.7, 1.15, "biscuit"),
                                  (40, 39.6, .7, "biscuit"), (41, 39.25, 3.2, "ochre"), (45, 39.8, 1.4, "biscuit")]:
        lathe(m, 0, 0, [(z, r), (z+height, r)], colour, sides)
    for k in range(sides):
        a = k*math.tau/sides
        c, s = math.cos(a), math.sin(a)
        obox(m, 39*c, 39*s, .36, .52, 27.7, 40.3, a, "biscuit")
        t = a + math.pi/sides
        ct, st = math.cos(t), math.sin(t)
        if far:
            obox(m, 39*ct, 39*st, .22, 1.5, 29, 38, t, "window-dark")
            continue
        for z, h, w in [(21, 4.2, 1.18), (29, 7.4, 1.55)]:
            arch = [(w, z), (-w, z)] + [(w*math.cos(i*math.pi/6), z+h+w*math.sin(i*math.pi/6)) for i in range(6, -1, -1)]
            solid(m, [[(r*ct-u*st, r*st+u*ct, v) for u, v in arch] for r in (38.76, 39.12)], "window-dark", True)
            obox(m, 39.1*ct, 39.1*st, .13, .1, z+.05, z+h+.55, t, "biscuit")
        obox(m, 39.25*ct, 39.25*st, .2, 1.65, 41.4, 43.8, t, "biscuit")
        obox(m, 39.4*ct, 39.4*st, .18, .65, 41.7, 43.5, t, "terracotta")
    for j in range(4):
        a = j*math.pi/2
        c, s = math.cos(a), math.sin(a)
        for r, w, d, z0, z1, col in [(41, 5, 8, 9.4, 32, "terracotta"), (41, 5.5, 8.6, 31, 32.6, "biscuit"),
                                     (41, 5.2, 8.4, 26, 27.4, "portland")]:
            obox(m, r*c, r*s, w, d, z0, z1, a, col)
        for u in (-4.6, 0, 4.6):
            obox(m, 46*c-u*s, 46*s+u*c, .25, 1.66, 17, 25.4, a, "window-dark")
            if not far:
                obox(m, 46.2*c-u*s, 46.2*s+u*c, .2, 1.8, 22.7, 23.05, a, "ochre")
    levels = [(46, 38.8), (50, 35.4), (55.4, 28.2), (59.2, 19.5), (61.5, 9.2), (62, 2)]
    lathe(m, 0, 0, levels, "oxide", 24 if far else sides, True)
    if not far:
        for k in range(24):
            a = math.tau*k/24
            line = [(r*math.cos(a), r*math.sin(a), z) for z, r in levels]
            for u, v in zip(line, line[1:]):
                rod(m, u, v, .17, "silver")
    lathe(m, 0, 0, [(61.3, 6), (63, 6), (64.8, 1.8)], "steel", 12)
    m.verts = [(x, y*1.11, z) for x, y, z in m.verts]
    return m


def pagoda(far):
    m = KitMesh()
    lathe(m, 0, 0, [(6.65, 8.5), (7.8, 8.5), (8.2, 6.8)], "portland")
    lathe(m, 0, 0, [(7.7, 5.6), (51, 1.9)], "terracotta")
    for i in range(10):
        z = 11.6 + i*4.32
        r = 5.28 - .367*i
        lathe(m, 0, 0, [(z-.4, r), (z, r+2.8), (z+.26, r+2.8), (z+1.64, r-.15)], "oxide")
        lathe(m, 0, 0, [(z-.53, r+.6), (z-.2, r+.6)], "ruby")
        for j in range(8):
            a = j*math.pi/4
            c, s = math.cos(a), math.sin(a)
            obox(m, .94*r*c, .94*r*s, .24, .44, z-2.45, z-.47, a, "window-dark")
            if not far:
                a += math.pi/8
                c, s = math.cos(a), math.sin(a)
                rod(m, ((r+2.4)*c, (r+2.4)*s, z+.06), ((r+3.15)*c, (r+3.15)*s, z+.86), .21, "gilt", 5)
    lathe(m, 0, 0, [(51.9, 2.1), (54, .36), (54.5, .61), (57.15, .05)], "gilt")
    return m


def glasshouse(far):
    m = KitMesh()
    for wing in (-1, 0, 1):
        y, length = wing*37.2, 33 if wing else 43
        w = 7.7 if wing else 15.6
        m.box(0, y, 6.05 if wing else 5.95, 2*w+.38, length+.45, 1.57 if wing else 1.84, "portland")
        curve = [(-1, 0), (-1, .41), (-.89, .7), (-.68, .84), (-.37, .93), (0, 1),
                 (.37, .93), (.68, .84), (.89, .7), (1, .41), (1, 0)]
        if not wing:
            curve = [(-1, 0), (-.99, .24), (-.91, .37), (-.62, .46), (-.58, .77), (-.48, .91),
                     (-.26, .98), (0, 1), (.26, .98), (.48, .91), (.58, .77), (.62, .46), (.91, .37), (.99, .24), (1, 0)]
        line = [(x*w, 7.32+z*(8.4 if wing else 17.8)) for x, z in curve]
        slab_y(m, line, y-length/2, y+length/2, "window-light")
        count = (5 if wing else 7) if far else (12 if wing else 16)
        for i in range(count+1):
            yy = y-length/2 + length*i/count
            rib = [(x*1.016, z+.18) for x, z in line] + [(x*.989, z-.09) for x, z in reversed(line)]
            slab_y(m, rib, yy-.106, yy+.106, "ivory")
        for x, z in line[1:-1:2]:
            rod(m, (x, y-length/2-.05, z), (x, y+length/2+.05, z), .11, "ivory", 5)
    return m


def lodge(far):
    m = KitMesh()
    m.box(0, 0, 44.9, 9.65, 5.35, 3.98, "portland")
    m.box(0, 0, 45.15, 9.86, 5.54, .58, "stone-dark")
    m.box(0, 0, 48.7, 10.02, 5.76, .33, "ivory")
    m.rectangular(0, 0, [(48.96, 10.3, 5.95), (50.97, 5.1, .24)], "slate")
    for s in SIGNS:
        m.box(s*2.46, 0, 49.3, .83, .65, 2.15, "terracotta")
        for x in (-3.13, 0, 3.13):
            z = 45.4 if x == 0 else 46.18
            m.box(x, 2.67*s, z, 1.14, .12, 48.14-z, "leaf" if x == 0 else "window-dark")
            if not far:
                m.box(x, 2.74*s, 48.08, 1.45, .23, .22, "ivory")
                if x:
                    m.box(x, 2.73*s, 46.05, 1.37, .18, .19, "ivory")
                    m.box(x, s*2.74, 46.11, .075, .1, 2.02, "ivory")
                    m.box(x, s*2.75, 47.16, 1.23, .09, .08, "ivory")
        m.box(s*4.82, 0, 46.15, .15, 1.2, 1.9, "window-dark")
    return m


def crossing(far, albert=False):
    """Sweep footways below the network ribbon. Keep the lane open under both portals."""
    m = KitMesh()
    _, _, _, knots = SPANS["albert-bridge" if albert else "hammersmith-bridge"]
    deck = lambda y: float(np.interp(y, *zip(*knots)))
    towers = (-55, 67) if albert else (-69, 59)
    lo, hi = (-114, 126) if albert else (-111, 111)
    w, x, cap = (6.4, 6.7, 28.7) if albert else (5.6, 4.85, 19.9)
    paint, trim, chain = ("rose", "ivory", "aqua") if albert else ("leaf", "sage", "leaf")
    stations = np.linspace(lo, hi, 17 if far else 65)
    for side in SIGNS:
        def strip(inner, outer, bottom, top, colour, inset=0):
            solid(m, [[(u*side, y, deck(y)+v) for u, v in [(inner, bottom), (outer, bottom), (outer, top), (inner, top)]]
                      for y in np.clip(stations, lo+inset, hi-inset)], colour)
        strip(1.8, w, -1.08, .02, trim)
        strip(w-.24, w+.17, -.65, .37, paint, .08)
        strip(w-.12, w+.09, 1, 1.18, trim)
        for y in np.linspace(lo+.23, hi-.23, 14 if far else 101):
            z = deck(y)
            m.box(side*w, y, z+.25, .21, .22, .82, paint)
        for y in towers:
            z = deck(y)
            u = side*x
            if albert:
                lathe(m, u, y, [(-2, 2), (z, 1.85), (z+.8, 1.7)], "iron", 10)
                lathe(m, u, y, [(z+.6, 1.6), (z+2, 1.4), (z+3, .96), (cap-1.6, .83), (cap, 1.35)], paint)
                if not far:
                    for i in range(8):
                        a = i*math.pi/4
                        lathe(m, u+.87*math.cos(a), y+.87*math.sin(a), [(z+2, .17), (cap-.3, .17)], trim, 5)
            else:
                m.box(u, y, -2, 4.3, 7, z+1.85, "granite", .62)
                m.rectangular(u, y, [(z-.3, 3.42, 5.4), (z+2, 3.2, 5), (cap-1, 2.36, 3.7), (cap, 3, 4.1)], paint, .32)
                for t in (z+1.2, cap-1):
                    m.box(u, y, t, 3.55, 5.22, .43, trim, .39)
                for sign in SIGNS:
                    m.box(u, y+sign*2.06, z+2, 1.3, .81, cap-z-3, trim, .15)
            m.box(u, y, cap-.24, 3.18, 4.25, .91, paint, .35)
            lathe(m, u, y, [(cap+.51, 1.44), (cap+2.1, 1.29)], trim)
            lathe(m, u, y, [(cap+2, 1.57), (cap+3.6, .52), (cap+4.35, .18)], paint)
            lathe(m, u, y, [(cap+4, .15), (cap+4.42, .32), (cap+4.89, .04)], "gilt", 6)
        # Side chains and the central catenary, each anchored at the saddles.
        for a, b in zip([lo, *towers], [*towers, hi]):
            def cable(y):
                t = (y-a)/(b-a)
                if a == lo:
                    return deck(a)+.12 + t**1.4*(cap-deck(a))
                if b == hi:
                    return deck(b)+.12 + (1-t)**1.4*(cap-deck(b))
                return cap+.35 - (cap-12.2)*4*t*(1-t)
            count = (8 if far else 24) if a in towers and b in towers else (4 if far else 10)
            line = np.linspace(a, b, count+1)
            for y, end in zip(line, line[1:]):
                rod(m, (side*x, y, cable(y)), (side*x, end, cable(end)), .18 if albert else .31, chain, 5)
                if not far and y != a and cable(y) > deck(y)+.5:
                    rod(m, (side*x, y, cable(y)), (side*(w-.1), y, deck(y)-.2), .088, paint)
            if albert and not far:
                for anchor in (a, b):
                    if anchor in towers:
                        for frac in (.15, .25, .35, .46):
                            y = anchor+(a+b-2*anchor)*frac
                            rod(m, (side*x, anchor, cap-.15), (side*w, y, deck(y)-.1), .116, trim, 5)
        if not far:
            for y in np.linspace(lo+8, hi-8, 8):
                z = deck(y)
                lathe(m, side*w, y, [(z+.28, .15), (z+3.5, .081), (z+3.63, .26)], paint, 6)
                lathe(m, side*w, y, [(z+3.52, .22), (z+4.18, .32), (z+4.39, .04)], "warm-glass", 6)
        if albert:
            for y in (lo+1.6, hi-1.6):
                z = deck(y)
                lathe(m, side*5.72, y, [(z-.3, 1.18), (z+2.55, 1.18)], trim)
                lathe(m, side*5.72, y, [(z+1.09, 1.2), (z+2.3, 1.2)], "window-dark")
                lathe(m, side*5.72, y, [(z+2.49, 1.5), (z+3.52, .12)], "slate")
    for y in towers:
        m.box(0, y, cap-.74, x*2, 1.53, 1.43, paint)
        m.box(0, y, cap+.5, x*2-.3, 1.85, .37, trim)
        arc = [(u, y, cap-1.01-3.5*(u/x)**2) for u in np.linspace(-x, x, 7 if far else 13)]
        for p, q in zip(arc, arc[1:]):
            rod(m, p, q, .41, trim, 5)
            if not far and abs(p[0]) < x:
                rod(m, p, (p[0], y, cap-.25), .12, paint)
        for sign in SIGNS:
            rod(m, (0, y+sign*.58, cap), (0, y+sign*1.08, cap), .76, "gilt", 10)
    return m


MODELS = {
    "one-canada-square": (8.3, canada),
    "eight-canada-square": (8.3, lambda far: canada(far, True)),
    "newfoundland": (9.7, newfoundland),
    "one-park-drive": (0, park_drive),
    "royal-albert-hall": (-8.3, concert_hall),
    "great-pagoda": (-3, pagoda),
    "palm-house": (-20.3, glasshouse),
    "richmond-gate-lodge": (21.6, lodge),
    "hammersmith-bridge": (SPANS["hammersmith-bridge"][2], crossing),
    "albert-bridge": (SPANS["albert-bridge"][2], lambda far: crossing(far, True)),
}


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    quay = make_material("Quay Glass", .28, .12)
    window = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | FINISH).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name, (bearing, make) in MODELS.items():
        if not only or name in only:
            MATERIALS[True] = window if name in {"royal-albert-hall", "palm-house"} else quay
            export(name, make(False), 15000, bearing)
            export(name+"-lod1", make(True), 4000, bearing)
