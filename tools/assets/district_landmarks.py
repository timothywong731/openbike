"""Station halls, theatres and civic buildings for London's ride network.

districts.json is in BNG metres, outline relative to site, counterclockwise
starting at the entrance elevation. Heights are absolute metres OD. See
content/landmarks/SOURCES.md. Rebuild with build_assets.py district_landmarks.
"""
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _lettering import inscription
from city_landmarks import export, lathe, prism, rod, slab_y
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

PALETTE = {
    "cream": "f2dfc0", "limestone": "ddd9cc", "sand": "d3b991", "flint": "938472",
    "brick": "ae513a", "clay": "ce7851", "stock": "a67a50", "soot": "5e514a",
    "umber": "835341", "bronze": "866335", "gold": "ffca65", "copper": "529184",
    "slate": "425164", "lead": "657586", "iron": "202a38", "silver": "b2bfca",
    "sky": "81b5c9", "blue": "527795", "jade": "276961", "navy": "213957",
    "glass": "324b60", "black": "161822", "wine": "831f36", "red": "d23137",
    "white": "fff9e6", "leaf": "386544", "light": "ffdc98",
}
PLOTS = json.loads((HERE / "districts.json").read_bytes())

def dome(m, x, y, z, radius, high, color="copper", sides=12):
    r = radius
    lathe(m, x, y, [(z-.3, r*.92), (z+high*.22, r*.92), (z+high*.26, r*1.04),
                    (z+high*.5, r*.9), (z+high*.75, r*.63), (z+high*.9, r*.18),
                    (z+high, r*.1)], color, sides)


def arch(m, x, y, bottom, w, h, depth, color):
    r = w/2
    arc = [(x+r*math.cos(i*math.pi/8), bottom+h-r+r*math.sin(i*math.pi/8)) for i in range(9)]
    slab_y(m, [(x-r, bottom), (x+r, bottom)] + arc, y-depth, y+.08, color)


def pediment(m, x, y, z, w, h, color="cream"):
    slab_y(m, [(x-w/2, z), (x+w/2, z), (x, z+h)], y-.28, y+.72, color)
    slab_y(m, [(x-w*.38, z+.19*h), (x+w*.38, z+.19*h), (x, z+.82*h)], y-.34, y-.17, "sand")


def clock(m, x, y, z, r):
    for c, size, thick in [("gold", 1.09, .17), ("navy", 1, .22)]:
        rod(m, (x, y+.12+thick, z), (x, y-thick, z), r*size, c, 20)
    for i in range(12):
        a = i*math.pi/6
        m.box(x+.81*r*math.sin(a), y-.23, z+.81*r*math.cos(a)-.07*r, .11*r, .07, .14*r, "white")
    for i, (u, v) in enumerate([(-.46, .26), (.54, .48)]):
        rod(m, (x, y-.234-i*.012, z), (x+u*r, y-.24, z+v*r), .058*r, "gold")


def colonnade(m, w, depth, z, h, n, far):
    m.box(0, -depth/2, z-.55, w+1, depth+1, 1, "sand")
    m.box(0, -depth/2, z+h-.45, w+1.3, depth+1.4, 1.1, "limestone")
    for i in range(n):
        x = w*(i/(n-1)-.5)
        r = min(.79, w/n*.17)
        lathe(m, x, -depth, [(z+.16, r*1.3), (z+.85, r*1.3), (z+1, r),
                            (z+h-1.3, .86*r), (z+h-.97, r*1.37), (z+h-.22, r*1.37)], "white", 6 if far else 10)
    pediment(m, 0, -depth-.55, z+h+.49, w+1.6, .18*w)


def canopy(m, label, w, h, far, color="wine", font="sans"):
    m.box(0, -1.23, h-.3, w, 2.95, .44, "bronze", .15)
    m.box(0, -2.58, h-.22, w+.14, .5, 1.48, color, .08)
    m.box(0, -2.59, h+1.17, w+.3, .56, .19, "gold")
    if not far:
        inscription(m, label, w*.92, -2.83, h+.51, "white", font=font)
        for s in (-1, 1):
            rod(m, (s*w*.4, .06, h+2.64), (s*w*.4, -2.5, h+.67), .063, "iron")
        for j in range(int(w*2)):
            m.box((j+.5)*.5-w/2, -2.77, h-.148, .17, .19, .093, "light")


def elevation(m, name, p, width, side, far):
    """Build in wall coordinates, outward is -Y. Set the window rhythm in metres."""
    z, top, count = p["ground"], p["eaves"], p["levels"]
    wall = p["wall"]
    height = (top-z)/count
    modern = name in {"campden-hill-towers", "portcullis-house", "new-scotland-yard", "barkers"}
    tall = name in {"treasury", "defence-main", "foreign-office", "old-war-office", "cabinet-office"}
    archways = name in {"st-anne-kew", "christ-saviour", "westminster-cathedral", "banqueting-house",
                        "hammersmith-library", "gunnersbury-mansion", "mansion-house", "supreme-court"}
    pitch = 4.5 if tall else 4.25
    bays = max(1, round((width-1) / pitch))
    if name == "banqueting-house" and side == 0:
        bays = 7
    if name == "staple-inn" and side == 0:
        bays = 3
    unit = (width-1.58)/bays
    trim = "white" if wall in {"cream", "limestone"} else "cream"
    # Separate corner returns with a short reveal. The longitudinal cornice casts a shadow.
    inset = .043*side
    m.box(0, -.134, top-.53-inset, width-1.34, .76, .61, trim)
    m.box(0, -.084, z-.56+inset, width-.82, .54, 1.32, "flint")
    if not far:
        for level in range(1, count):
            m.box(0, -.102, z+height*level-.17+inset*.2, width-.94, .53, .25,
                  "slate" if modern else trim)
    if far:
        for floor in range(0, count, 2 if count>5 else 1):
            m.box(0, -.02, z+height*(floor+.26), width-1.93, .19, height*.56, "blue", sheen=True)
        return
    # Bound details on rear elevations of the largest ministries.
    simple = (side != 0 and (tall or side>1 or len(p["outline"])>5 or count>=4)) or name == "campden-hill-towers"
    if tall and not side:
        # Rusticated ground storey and a continuous attic frieze.
        for j in range(6):
            m.box(0, -.039, z+height*(.06+j*.15), width-1.22, .184, .102, "flint")
        m.box(0, -.23, top-1.5, width-.82, .65, .39, "cream")
        m.box(0, -.21, top-.04, width-.77, .83, .59, "limestone")
    if simple:
        for level in range(count):
            m.box(0, -.045, z+height*(level+.22), width-1.23, .21, height*.63, "blue", sheen=True)
    for j in range(bays+1):
        x = (j-bays/2)*unit
        if name != "ten-downing":
            m.box(x, -.14, z+.45+inset*.3, min(.55, unit*.18), .63, top-z-.8-inset, "umber" if name=="portcullis-house" else trim)
            if not simple:
                m.box(x, -.224, top-1.25-inset, min(.82, unit*.22), .7, .88, trim)
        if j == bays or simple:
            continue
        x += unit/2
        for level in range(count):
            ground = level == 0
            w = unit*(.79 if modern or ground and not tall else .44 if tall else .53)
            base = z + height*(level + (.18 if tall or not ground else .045))
            h = height*(.825 if ground and not tall else .61)
            glass = ("glass", "blue", "sky", "glass", "blue")[(level*7+j*3+side)%5]
            if ((archways or tall and name != "defence-main") and ground or name=="banqueting-house" and level==1) and h>w*.66:
                arch(m, x, .012, base, w, h, .19, "navy")
            else:
                m.box(x, -.051, base, w, .27, h, glass, sheen=True)
            if name != "defence-main" or level == 0:
                m.box(x, -.182, base+.015, .104, .116, h*.92, trim if not modern else "iron")
                m.box(x, -.18, base+h*.66, w+.02, .142, .103, trim)
            if ground or level==1:
                m.box(x, -.15, base-.108, w+.19, .53, .18, trim)
            if level == 1 and name in {"foreign-office", "banqueting-house", "old-war-office", "mansion-house"}:
                if j%2:
                    m.box(x, -.21, base+h+.04, w+.53, .57, .29, trim)
                else:
                    pediment(m, x, -.21, base+h+.03, w+.54, .62, trim)


THEATRES = {
    "bush-empire": ("EMPIRE", "wine"), "richmond-theatre": ("RICHMOND", "jade"),
    "victoria-palace": ("VICTORIA PALACE", "navy"), "coronet-theatre": ("CORONET", "wine"),
    "olympic-studios": ("OLYMPIC", "black"), "hammersmith-apollo": ("APOLLO", "jade"),
}


def entrance(m, name, p, w, far):
    z, t = p["ground"], p["eaves"]
    mid = (t+z)/2
    if name in THEATRES:
        label, paint = THEATRES[name]
        canopy(m, label, min(w*.89, 18), z+3.7, far, paint)
        if name in {"bush-empire", "coronet-theatre", "victoria-palace", "richmond-theatre"}:
            x = -w*.27 if name == "bush-empire" else 0
            r = min(3.9, w*.175)
            m.box(x, r*.74, t-1.55, 2*r, r*1.8, 4.4, "sand", .54)
            dome(m, x, r*.74, t+2.6, r, 5.5, "slate" if name=="bush-empire" else "copper")
            if name=="bush-empire":
                clock(m, x, -r*.16, t+.76, 1.25)
            else:
                pediment(m, x, -1.08, t-1.04, 2.8*r, 2.8)
                for s in (-1, 1):
                    lathe(m, s*w*.4, .8, [(t-.5, .91), (t+1.7, .65), (t+2.5, .1)], "cream")
        else:
            for j in range(3):
                m.box(0, .49, t-.7+j*1.25, w*(.86-.16*j), 3-j*.21, 1.55, "cream")
            if not far:
                inscription(m, label, w*.63, -1.01, t+.18, paint, font="sans")   # clear of the gold piers' tops
                for j in (-2, -1, 0, 1, 2):
                    m.box(j*1.78, -.36, z+5.32, .45, 1.55, t-z-5.65, "gold")
    elif name in {"ealing-common-station", "bush-market-station"}:
        canopy(m, "EALING COMMON" if name.startswith("ealing") else "BUSH MARKET", w*.76, z+3.12, far, "navy")
        if name.startswith("ealing"):
            lathe(m, 0, 8, [(t-.5, 7.7), (t+2.45, 7.7)], "blue", 8, True)
            lathe(m, 0, 8, [(t+2.31, 8.11), (t+2.78, 8.11), (t+3.03, 6)], "cream", 8)
        else:
            pediment(m, 0, -.57, t-.6, w*.8, 2.7)
        rod(m, (0, .53, t+.6), (0, -.75, t+.6), 1.54, "red", 20)
        rod(m, (0, -.66, t+.6), (0, -.8, t+.6), 1.05, "white", 20)
        m.box(0, -.82, t+.24, 3.86, .24, .71, "navy")
    elif name in {"acton-town-hall", "richmond-town-hall", "hammersmith-library"}:
        w1 = min(.72*w, 12)
        colonnade(m, w1*.85, 1.42, z, (t-z)*.38, 4, far)
        m.box(0, 1.87, t-1.43, w1, 5.04, 2.37, "clay")
        pediment(m, 0, -.79, t+.78, w1+.8, 2.94)
        if not far and name=="acton-town-hall":
            hp = (t-z)*.38   # on the portico's frieze, between the capitals and the pediment, where nothing hides it
            m.box(0, -2.2, z+hp-.4, w1*.85+1.1, .2, .84, "navy")
            inscription(m, "ACTON TOWN HALL", w1*.85, -2.32, z+hp+.02, "gold", cap=.55)
        if name=="hammersmith-library":
            dome(m, 0, 3, t+.82, 3.05, 4.6)
        else:
            clock(m, 0, -.65, t-1.6, 1.6)
            for s in (-1, 1):
                dome(m, s*w*.38, 2.1, t-.14, 2.08, 5.3, "slate")
    elif name in {"mansion-house", "gunnersbury-mansion", "methodist-hall"}:
        colonnade(m, min(w*.81, 24), 3.83, z+.5, (t-z)*.94, 6, far)
    elif name == "barkers":
        canopy(m, "DEPARTMENT STORE", 19, z+4.16, far, "jade")
        for j in (-1, 0, 1):
            m.box(j*5.5, 1.3, z+6, 5.24, 5.1, t-z+(.7 if j else 2.8), "copper", .67)
            for u in (-1, 0, 1):
                m.box(j*5.5+u*1.45, -1.18, z+6.5, 1.15, .54, t-z-.4, "glass", sheen=True)
        clock(m, 0, -1.51, t+3.13, 2.61)
        m.box(0, 1.32, t+8.64, 4, 4, 2.15, "gold", .36)
    elif name == "orchard-house":
        canopy(m, "OXFORD STREET", w*.81, z+4.1, far, "navy")
        for i in (-1, 1):
            x = i*w*.37
            m.box(x, 2.4, t-.33, 6, 6, 3.36, "cream")
            m.rectangular(x, 2.4, [(t+2.91, 6.2, 6.2), (t+5.95, 3, 3)], "slate")
            if not far:
                for j in range(3):
                    rod(m, (x+j-1, -.3, z+6.3), (x+j-1, -3.3, z+9.5), .072, "gold")
                    m.box(x+j-1, -2.36, z+6.89, .088, 1.73, 1.4, ["wine", "gold", "navy"][j])
    elif name == "ten-downing":
        m.box(0, -.31, z-.22, 2.18, .78, 3.36, "black")
        arch(m, 0, -.12, z+2.9, 2.21, 1.37, .48, "white")
        pediment(m, 0, -.93, z+4.08, 3.51, .71)
        for s in (-1, 1):
            m.box(s*1.25, -.4, z-.12, .29, .9, 4.33, "white")
        if not far:
            inscription(m, "10", .57, -.7, z+2.13, "white")
            m.box(0, -.71, z+.73, .62, .14, .1, "gold")
        for x in (-9, 6):
            m.box(x, 3, t-1.14, 1.7, 2.8, 5.84, "stock")
            for i in range(3):
                lathe(m, x, 2.2+i*.82, [(t+4.5, .32), (t+5.58, .28)], "clay")
    elif name in {"foreign-office", "cabinet-office", "treasury", "defence-main", "banqueting-house"}:
        mod = name=="defence-main"
        if mod:
            for s in (-1, 1):
                m.box(s*14, 1.7, z-.37, 5.34, 8.6, t-z+1.5, "limestone")
                m.box(s*14, -2.5, z+2.6, 3.5, 1.87, 7.6, "cream", .83)
            m.box(0, -.5, z, 22, 2.67, 14.3, "navy")
            for j in range(-3, 4):
                m.box(j*3.43, -1.89, z+.31, .84, 1.38, 14.36, "white")
            m.box(0, 27, t-.5, 32, 36, 8.4, "sand")
        elif name=="banqueting-house":
            for j in range(8):
                x = (w-1.58)*(j/7-.5)
                lathe(m, x, -.44, [(mid-3.36, .42), (t-2, .36), (t-1.7, .64), (t-.96, .64)], "white")
            m.box(0, .18, t-.2, w-.1, 1.67, 1.65, "cream")
            for i in range(8 if far else 32):
                x = (w-1)*(i/(7 if far else 31)-.5)
                m.box(x, -.17, t+1.23, .33, .42, 1.47, "limestone")
            m.box(0, -.1, t+2.54, w, .77, .38, "white")
        else:
            colonnade(m, 17, 1.9, z+.44, (t-z)*.62, 6, far)
            if name!="cabinet-office":
                for s in (-1, 1):
                    m.box(s*(w/2-6.8), 5.8, t-.44, 12.4, 12.4, 2.73, "sand")
                    m.rectangular(s*(w/2-6.8), 5.8, [(t+2.13, 12, 12), (t+5.2, 6, 6)], "lead")
    elif name == "new-scotland-yard":
        m.box(0, -2.64, z-.59, 23, 7, 6.68, "blue", .98, True)
        m.box(0, -2.67, z+5.72, 24, 7.7, .78, "silver", 1)
        m.box(0, -6.05, z+2.87, 15, .47, 1.75, "navy")
        if not far:
            inscription(m, "NEW SCOTLAND YARD", 14, -6.285, z+3.73, "white", font="sans")
    elif name == "staple-inn":
        for s in (-1, 1):
            x = s*w*.25
            slab_y(m, [(x-2.45, t-.78), (x+2.45, t-.78), (x, t+4.3)], -.38, 9, "cream")
            for u in (-1, 1):
                rod(m, (x+u*2.51, -.41, t-.58), (x, -.41, t+4.51), .17, "black")
            m.box(x, -.39, t-1.18, .21, .35, 5.38, "black")
        for j in range(9):
            m.box((j-4)*1.2, -.44, z+.4, .16, .31, t-z-.62, "black")
        for j in range(1, 5):
            m.box(0, -.56, z+j*4-.51, w+.31, .35, .35, "black")
            if not far and j>1:
                for i in (-3, -1, 1, 3):
                    rod(m, (i*1.12-1, -.49, z+j*4-1), (i*1.12+1, -.49, z+j*4-4.29), .094, "black")
    elif name == "westminster-cathedral":
        for j in range(8):
            m.box(0, -.31, z+2+j*2.94, w+.03, .72, .43, "cream")
        arch(m, 0, -.15, z+.12, 16, 24, .87, "cream")
        arch(m, 0, -.83, z+.19, 13, 22, .58, "brick")
        arch(m, 0, -1.32, z+.27, 10, 19, .61, "navy")
        for j in (-1, 0, 1):
            m.box(3.6*j, -1.92, z+.22, .65, .86, 10, "sand")


def roof(m, name, p, far):
    t = p["eaves"]
    if name in {"st-anne-kew", "christ-saviour"}:
        kew = name=="st-anne-kew"
        x, y = (-17, -6) if kew else (-15, -5)
        h = 19 if kew else 53
        m.box(x, y, t-.71, 7, 7, h-t+1, p["wall"])
        m.box(x, y, h-.45, 7.54, 7.54, .87, "cream")
        lathe(m, x, y, [(h+.26, 3.67), (h+1.2, 3.54), (24 if kew else 79, .16)], "lead")
        clock(m, x, y-3.51, h-2.71, 1.45)
        m.rectangular(0, -1, [(t-.24, 32, 13), (t+4.1, 28, .5)], "slate")
    elif name == "westminster-cathedral":
        for j in range(3):
            dome(m, -16+16*j, 26-26*j, t-1, 14, 13, "lead", 16)
        x, y = -34, 30
        m.box(x, y, t-.78, 10, 10, 51, "brick")
        for i in range(12):
            m.box(x, y, 30+4*i, 10.45, 10.45, .63, "cream")
        for u in (-3, 0, 3):
            arch(m, x+u, y-5, 67, 2.4, 8, .33, "iron")
        dome(m, x, y, 78, 5.84, 11, "lead")
        rod(m, (x,y,88), (x,y,92), .21, "gold")
        m.box(x, y, 90, 3, .34, .37, "gold")
    elif name == "methodist-hall":
        dome(m, 0, 0, 27, 21, 35, "lead", 24)
        lathe(m, 0, 0, [(60, 2.8), (64, 2.6), (68, .16)], "gold")
    elif name == "old-war-office":
        for x, y in [(-62, 7), (-45,-54), (39,-30), (56,56)]:
            lathe(m, x, y, [(t-5, 6.9), (t+5, 6.8), (t+6, 7.3)], "cream", 12)
            dome(m, x, y, t+5.7, 7.2, 14.5, "lead")
    elif name in {"supreme-court", "st-mary-woolnoth"}:
        court = name=="supreme-court"
        for x,y,h in ([(11,3,40), (9,20,30)] if court else [(-7,5,41), (-9,0,41)]):
            w = 7 if court else 4.3
            m.box(x, y, t-.5, w, w, h-t+.5, "sand")
            m.box(x, y, h-.5, w+.6, w+.6, .86, "cream")
            for u in (-1,1):
                for v in (-1,1):
                    lathe(m, x+u*w*.43, y+v*w*.43, [(h,.53),(h+1,.49),(h+3,.12)], "cream")
            for i in (-1,0,1):
                arch(m, x+i*w*.25, y-w/2, h-6, w*.16, 4.75, .23, "iron")
    elif name == "portcullis-house":
        m.rectangular(0, 0, [(27.8,74,52), (36,54,34)], "slate")
        for x in range(-30,31,10):
            for y in (-20,20):
                m.rectangular(x, y, [(27,4,4), (38,3,3), (40,5,5)], "iron")
    elif name in {"campden-hill-towers","new-scotland-yard"}:
        m.box(0, 0, t-.6, 10, 18, 3.8, "lead")
    elif name in {"mansion-house", "gunnersbury-mansion", "pembroke-lodge"}:
        m.rectangular(0, 0, [(t-.32, 13, 36 if name!="gunnersbury-mansion" else 16),
                              (t+3.18, 2, 25 if name!="gunnersbury-mansion" else 10)], "slate")
        for s in (-1, 1):
            m.box(4*s, s*6, t-.5, 1.5, 2, 4.2, "stock")


def memorial(m, far):
    m.rectangular(0,0,[(4.02,5.6,9.3),(4.84,5.6,9.3)], "flint", 1)
    for j in range(3):
        m.box(0,0,4.76+j*.2,4.78-j*.5,7.45-j*.5,.27,"limestone")
    m.rectangular(0,0,[(5.29,3.06,5.36),(6.5,3,5.3),(6.87,2.45,4.46),
                       (12.6,2.23,4.2),(13.2,1.92,3.72),(14.1,1.84,3.6)],"limestone")
    m.box(0,0,14,2.05,3.83,.31,"white")
    m.box(0,0,14.21,1.4,3.08,1.15,"cream")
    m.box(0,0,15.2,1.64,3.25,.29,"white")
    for s in (-1,1):
        # The in-game cloth hangs from the upper 1.4 m of each staff.
        for y in (-1.33, 0, 1.33):
            rod(m, (s*1.12,y,7.23), (s*2.07,y,12.56), .049, "gold")
        rod(m,(0,1.94*s,11.71),(0,2.22*s,11.71),.55,"flint",12)
        rod(m,(0,2.17*s,11.71),(0,2.27*s,11.71),.38,"limestone",12)
        if not far:
            poppy_wreath(m, s)


def poppy_wreath(m, side):
    count = 16
    def point(angle, radius, depth):
        z = 6.02 + radius * math.sin(angle)
        return (radius * math.cos(angle), side * (2.64 - .10 * (z - 6.02) + depth), z)

    # Four rings make a closed foliage band against the sloping plinth.
    rings = [(.38, -.07), (.61, -.07), (.61, .08), (.38, .08)]
    vertices = [point(math.tau*i/count, r, d) for r, d in rings for i in range(count)]
    faces = [(j*count+i, j*count+(i+1)%count, ((j+1)%4)*count+(i+1)%count, ((j+1)%4)*count+i)
             for j in range(4) for i in range(count)]
    m.add(vertices, [face[::-1] if side > 0 else face for face in faces], "leaf")
    for i in range(count):
        angle = math.tau*i/count
        x, y, z = point(angle, .495 + .02 * (-1)**i, .07)
        for petal in range(4):
            a = angle + petal * math.tau/4
            px, pz = x + .047*math.cos(a), z + .047*math.sin(a)
            rod(m, (px,y,pz), (px+.018*math.cos(a),y+side*.058,pz+.018*math.sin(a)),
                .049, "red" if (i+petal)%3 else "wine", 6)
        rod(m, (x,y+side*.025,z), (x,y+side*.072,z), .026, "black", 6)


def gates(m, far):
    m.box(0,0,3.19,.57,15,.68,"slate")
    for z in (4.17,5.46,6.8):
        m.box(0,0,z,.23,14.96,.12,"iron")
    for i in range(-36,37,3 if far else 1):
        y = i*.2
        top = 7.52-abs(y)*.09
        m.box(.02,y,3.74,.11,.082,top-3.74,"black")
        lathe(m,.02,y,[(top-.08,.079),(top+.19,.01)],"bronze",4)
    for y in (-7.46,-4,4,7.46):
        m.box(0,y,3.45,.55,.41,4.6,"iron")
        lathe(m,0,y,[(7.91,.34),(8.15,.41),(8.55,.11)],"gold")
    m.box(.18,5.5,5.71,.22,3.24,.69,"white")
    if not far:
        start=len(m.verts)
        inscription(m,"DOWNING STREET",3.15,-.29,6.09,"black",font="sans")
        m.verts[start:]=[(-y,5.5+x,z) for x,y,z in m.verts[start:]]


def build(name,p,far):
    m = KitMesh()
    if name=="cenotaph":
        memorial(m,far)
    elif name=="downing-gates":
        gates(m,far)
    else:
        ring = p["outline"]
        prism(m,ring,p["ground"]-1.8,p["eaves"],p["wall"])
        import civic
        bespoke = {"gunnersbury-mansion": civic.gunnersbury, "foreign-office": civic.foreign,
                   "st-anne-kew": __import__("detail_st_anne_kew").build,
                   "richmond-theatre": __import__("detail_richmond_theatre").build,
                   "st-mary-woolnoth": __import__("detail_st_mary_woolnoth").build,
                   "hammersmith-apollo": __import__("detail_hammersmith_apollo").build,
                   "acton-town-hall": __import__("detail_acton_town_hall").build,
                   "barkers": __import__("detail_barkers").build,
                   "treasury": __import__("whitehall_treasury").treasury,
                   "old-war-office": __import__("whitehall_old_war_office").build,
                   "ten-downing": __import__("whitehall_ten_downing").ten_downing,
                   "new-scotland-yard": __import__("whitehall_curtis_green").curtis_green,
                   "mansion-house": __import__("detail_mansion_house").mansion_house,
                   "defence-main": civic.defence, "victoria-station": civic.victoria,
                   "banqueting-house": __import__("whitehall_banqueting_house").build,
                   "portcullis-house": __import__("westminster_portcullis_house").portcullis,
                   "supreme-court": __import__("westminster_supreme_court").supreme_court,
                   "methodist-hall": __import__("_westminster_methodist_hall").methodist_hall,
                   "victoria-palace": __import__("detail_victoria_palace").victoria_palace,
                   "westminster-cathedral": __import__("detail_westminster_cathedral").cathedral,
                   "staple-inn": __import__("detail_staple_inn").staple_inn,
                   "nova-south": civic.nova}
        bespoke["cabinet-office"] = __import__("whitehall_cabinet_office").cabinet_office
        if name.startswith('quadrant-'):
            civic.quadrant(m, p, name)
            return m
        if name in bespoke:
            bespoke[name](m, p)
            return m
        for i, ((x,y),(u,v)) in enumerate(zip(ring,ring[1:]+ring[:1])):
            w = math.hypot(u-x,v-y)
            if w<5:
                continue
            start = len(m.verts)
            elevation(m,name,p,w,i,far)
            if not i:
                entrance(m,name,p,w,far)
            c,s = (u-x)/w,(v-y)/w
            m.verts[start:]=[((x+u)/2+a*c-b*s,(y+v)/2+a*s+b*c,z) for a,b,z in m.verts[start:]]
        roof(m,name,p,far)
    return m


# Metres from the plot datum to the public entrance on the levelled paving, measured across the front bays.
# Rear courtyards can be several metres lower. Keep the foot of the plinth and the surveyed roof fixed.
ENTRANCE_RISE = {
    "richmond-theatre": 0.37,
    "pembroke-lodge": 0.5,
    "supreme-court": 0.93,
    "foreign-office": 0.36,
    "st-mary-woolnoth": 0.3,
    "staple-inn": 0.32,
    "acton-town-hall": 2.99,
    "barkers": 2.7,
    "bush-empire": 0.93,
    "campden-hill-towers": 0.58,
    "coronet-theatre": 0.78,
    "olympic-studios": 0.72,
    "gunnersbury-mansion": 0.56,
    "st-anne-kew": 0.63,
    "richmond-town-hall": 1.15,
    "hammersmith-apollo": 0.47,
    "mansion-house": 0.72,
    "portcullis-house": 2.9,
    "quadrant-north": 0.86,
    "quadrant-air": 1.07,
    "quadrant-victory": 1.17,
    "quadrant-return": 0.77,
    "quadrant-south": 0.6,
    "quadrant-piccadilly": 0.44,
    "orchard-house": 0.52,
    "new-scotland-yard": 0.83,
    "ten-downing": 1.37,
    "treasury": 1.29,
    "westminster-cathedral": 0.97,
}


def seat_entrance(m, plot, rise):
    floor, roof = plot["ground"], plot["eaves"]
    bottom = min(z for _, _, z in m.verts)

    def level(z):
        if z >= roof:
            return z
        if z < floor:
            return z + rise * (z - bottom) / (floor - bottom)
        return z + rise * (roof - z) / (roof - floor)

    m.verts = [(x, y, level(z)) for x, y, z in m.verts]


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("District Stone", .79, .02)
    MATERIALS[True] = make_material("Heritage Window", .32, .04)
    for key, value in PALETTE.items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name, plot in PLOTS.items():
        if not only or name in only:
            budget = 22000 if name in ("foreign-office", "defence-main", "treasury", "cabinet-office") else 15500 if name == "quadrant-north" else 15000
            budget = plot.get("budget", budget)
            model = build(name, plot, False)
            if name in ENTRANCE_RISE:
                seat_entrance(model, plot, ENTRANCE_RISE[name])
            export(name, model, budget, 0)
