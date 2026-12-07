"""Rebuild the original Apsley Gate and Marble Arch assets in metres.

Run with Blender 4.2+ --background --factory-startup --python-exit-code 1 --python this-file.
Blender axes are east, north, up. The glTF exporter converts them to east, up, south.
Each origin is horizontal only. Vertex heights come from the London terrain datum.
"""
import json
import math
import random
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from palace import ICO, linear


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "game/world_data/london_p1"
GRAPH = json.loads((DATA / "graph.json").read_bytes())


class Landmark:
    def __init__(self, name, origin, azimuth, chunk, palette):
        self.name = name
        self.origin = origin
        angle = math.radians(azimuth)
        self.c, self.s = math.cos(angle), math.sin(angle)
        folder = DATA / "chunks" / chunk
        self.world = json.loads((folder / "world.json").read_bytes())
        self.grid = self.world["terrain"]
        self.heights = [h for (h,) in struct.iter_unpack("<f", (folder / self.grid["file"]).read_bytes())]
        self.palette = [tuple(linear(int(code[i:i+2], 16) / 255) for i in (0, 2, 4))
                        for code in palette.split()]
        self.parts = {"Stone": ([], [], []), "Iron": ([], [], []), "Lantern glass": ([], [], [])}
        self.rng = random.Random(731)

    def xyz(self, x, y, z):
        return (x*self.c - y*self.s, x*self.s + y*self.c, z)

    def local(self, e, n):
        e, n = e-self.origin[0], n-self.origin[1]
        return e*self.c+n*self.s, -e*self.s+n*self.c

    def grade(self, x, y):
        e, n, _ = self.xyz(x, y, 0)
        g = self.grid
        q = (e+self.origin[0]-g["e0"])/g["cell_m"]
        r = (n+self.origin[1]-g["n0"])/g["cell_m"]
        i, j = math.floor(q), math.floor(r)
        assert 0 <= i < g["cols"]-1 and 0 <= j < g["rows"]-1
        a = i + j*g["cols"]
        b = a + g["cols"]
        p, t = q-i, r-j
        h = self.heights
        return ((1-p)*h[a]+p*h[a+1])*(1-t) + ((1-p)*h[b]+p*h[b+1])*t

    def add(self, vertices, faces, tone, part="Stone"):
        verts, polygons, colors = self.parts[part]
        offset = len(verts)
        verts.extend(vertices)
        polygons.extend(tuple(offset+i for i in face) for face in faces)
        rgb = self.palette[tone]
        variation = self.rng.uniform(.945, 1.035) if part == "Stone" else 1
        colors.extend([tuple(min(1, c*variation) for c in rgb)+(1,)] * len(faces))

    def profile(self, poly, y0, y1, tone, part="Stone"):
        # A positive area in the XZ plane faces the front (-Y).
        if sum(x*z1-x1*z for (x,z),(x1,z1) in zip(poly, poly[1:]+poly[:1])) < 0:
            poly = poly[::-1]
        n = len(poly)
        faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
        faces.extend((i, i+n, (i+1)%n+n, (i+1)%n) for i in range(n))
        self.add([(x,y,z) for y in (y0,y1) for x,z in poly], faces, tone, part)

    def box(self, x0, x1, y0, y1, z0, z1, tone=0, part="Stone"):
        assert x1 > x0 and y1 > y0 and z1 > z0
        self.profile([(x0,z0), (x1,z0), (x1,z1), (x0,z1)], y0, y1, tone, part)

    def rings(self, x, y, rings, sides, tone, part="Stone", fluted=False, phase=0):
        vertices = []
        for z, rx, ry in rings:
            for i in range(sides):
                angle = math.tau*i/sides+phase
                radius = .945 if fluted and i%2 else 1
                vertices.append((x+radius*rx*math.cos(angle), y+radius*ry*math.sin(angle), z))
        last = len(vertices)-sides
        faces = [tuple(reversed(range(sides))), tuple(range(last, last+sides))]
        for start in range(0, last, sides):
            for i in range(sides):
                j = (i+1)%sides
                faces.append((start+i, start+j, start+sides+j, start+sides+i))
        self.add(vertices, faces, tone, part)

    def oval(self, x, y, z, sx, sy, sz, tone, part="Stone"):
        vertices, faces = ICO
        self.add([(x+sx*u,y+sy*v,z+sz*w) for u,v,w in vertices], faces, tone, part)

    def beam(self, a, b, width, tone, part):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        right = axis.cross(Vector((0,0,1)))
        if right.length < .0001:
            right = Vector((1,0,0))
        right = right.normalized()*width/2
        up = axis.cross(right)
        verts = [tuple(p+i*right+j*up) for p in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.add(verts, [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], tone, part)

    def base(self, x0, x1, y0, y1, top, tone=3):
        ground = [self.grade(x, y) for x in (x0,x1) for y in (y0,y1)]
        assert 0 < top-min(ground) < .7, (self.name, x0, min(ground), top)
        self.box(x0,x1,y0,y1,min(ground)-.14,top,tone)


def cornice(m, x0, x1, y0, y1, z, scale):
    for dz, h, lip, tone in [
        (0,.16,.01,2), (.16,.23,.12,0), (.39,.13,.22,1), (.52,.065,.28,2), (.585,.095,.25,1)
    ]:
        p = lip*scale
        m.box(x0-p,x1+p,y0-p,y1+p,z+dz*scale,z+(dz+h)*scale,tone)


def pier(m, x0, x1, y0, y1, z, top, lift=0):
    # A shallow darker bed stays behind the tightly fitted, staggered courses. lift: 1 mm off the base (Apsley Gate's QA fit).
    m.box(x0+.018,x1-.018,y0+.018,y1-.018,z+3*lift,top,2)
    z += lift
    rows = math.ceil((top-z)/.76)
    for i in range(rows):
        low = z+(top-z)*i/rows
        high = z+(top-z)*(i+1)/rows-.013
        if x1-x0 > 1.5:
            split = x0+(x1-x0)*(.44 if i%2 else .62)
            for a,b in [(x0,split-.008),(split+.008,x1)]:
                m.box(a,b,y0,y1,low,high,0)
        else:
            m.box(x0,x1,y0,y1,low,high,0)


def arc_point(cx, rx, z, rz, angle):
    return cx+rx*math.cos(angle), z+rz*math.sin(angle)


def opening(m, cx, rx, spring, rise, top, y0, y1, trim, coffers=False, joints=False):
    """Make the wall above a genuinely empty elliptical vault. joints (Apsley Gate): the spandrel wall is one piece, the voussoirs stand
    apart by true joints and every trim piece is let into the wall, so no two faces lie in one plane or share an edge."""
    steps = 14 if coffers else 18
    if joints:
        arc = [arc_point(cx,rx,spring,rise,math.pi*(1-j/steps)) for j in range(steps+1)]
        m.profile(arc+[(arc[-1][0],top),(arc[0][0],top)],y0,y1,0)
    for i in range(steps):
        left, right = (math.pi*(1-j/steps) for j in (i,i+1))
        a,b = [arc_point(cx,rx,spring,rise,t) for t in (left,right)]
        if not joints:
            m.profile([a,b,(b[0],top),(a[0],top)],y0,y1,0)
        for y, side in ((y0,-1),(y1,1)):
            for k, (inset, lip, extension, tone) in enumerate([(0,.135,.11,1), (.135,trim,.065,0), (trim,trim+.065,.12,1)]):
                # Radial joints remain visible between individually cut voussoirs.
                angles = (left+.0015,right-.0015) if joints else (left-.002,right+.002)
                inner = [arc_point(cx,rx+inset,spring,rise+inset,t) for t in angles]
                outer = [arc_point(cx,rx+lip,spring,rise+lip,t) for t in angles]
                back = y-side*.004*(k+1) if joints else y
                m.profile(inner+outer[::-1],min(back,y+side*extension),max(back,y+side*extension),tone)
        if coffers and 0 < i < steps-1:
            p,q = (Vector(a),Vector(b))
            tangent = (q-p).normalized()
            inward = Vector((tangent.y,-tangent.x))
            for j in range(2):
                y = y0+(y1-y0)*(j+.5)/2
                half = (y1-y0)/4-.045
                verts = []
                # The frame's outer edge is let into the soffit, its inner edge stands 12 mm proud: a coffer, not a floating frame.
                for w,h,proud in ((.42,half,-.004 if joints else .012),(.34,half-.054,.012)):
                    edge = tangent*(q-p).length*w
                    mid = (p+q)/2 + inward*proud
                    verts.extend((mid.x+s*edge.x,y+t*h,mid.y+s*edge.y)
                                 for s,t in ((-1,-1),(1,-1),(1,1),(-1,1)))
                m.add(verts,[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)],2)
    for y, side in ((y0,-1),(y1,1)):
        back = y-side*.02 if joints else y
        ya,yb = sorted((back,y+side*.17))
        for x in (cx-rx-trim-.08,cx+rx):
            m.box(x,x+trim+.08,ya,yb,spring-.12,spring+.075,1)
        z = spring+rise
        m.profile([(cx-.13,z-.065),(cx+.13,z-.065),(cx+.22,z+trim+.075),(cx-.22,z+trim+.075)],
                  min(back,y+side*.19),max(back,y+side*.19),1)


def scroll(m, x, y, z, size, turn, facing, tone):
    points = []
    for i in range(10):
        a = i*.58
        r = size*(1-i/12)
        for w in (-.08,.08):
            points.append((x+turn*(r+w*size)*math.cos(a),y,z+(r+w*size)*math.sin(a)))
    faces = [(2*i,2*i+1,2*i+3,2*i+2) for i in range(9)]
    m.add(points,[face[::-1] for face in faces] if turn == facing else faces,tone)


def column(m, x, y, ground, top, r, corinthian=False, display_faces=(-1,1), lift=0, pedestal=None):
    pedestal = pedestal or (1.72 if corinthian else .5)
    shaft = ground+pedestal
    base = r*1.72
    m.base(x-base,x+base,y-base,y+base,ground+.12)
    m.box(x-base,x+base,y-base,y+base,ground+.12+lift,ground+.24,1)   # lift: clear of the plinth's edges (Apsley Gate)
    m.box(x-base*.85,x+base*.85,y-base*.85,y+base*.85,ground+.24,shaft-.16,0)
    m.box(x-base,x+base,y-base,y+base,shaft-.16,shaft,1)
    m.rings(x,y,[(shaft,r*1.23,r*1.23),(shaft+.09,r*1.23,r*1.23),
                  (shaft+.18,r,r)],12,1)
    collar = top-(.8 if corinthian else .36)
    m.rings(x,y,[(shaft+.17,r,r),(collar,r*.83,r*.83)],24 if corinthian else 16,0,fluted=True)
    if corinthian:
        m.rings(x,y,[(collar-.03,r*.83,r*.83),(collar+.05,r*.98,r*.98),
                      (top-.16,r*1.28,r*1.28)],12,1)
        for i in range(8):
            a = math.tau*i/8
            for f,z in ((.89,collar+.26),(1.15,collar+.54)):
                dx,dy = math.cos(a),math.sin(a)
                p = (x+r*f*dx,y+r*f*dy,z)
                m.oval(*p,r*.30,r*.30,.22,1)
                m.beam((x+r*(f-.14)*dx,y+r*(f-.14)*dy,z-.17),
                       (x+r*(f+.20)*dx,y+r*(f+.20)*dy,z+.13),.07,2,"Stone")
    else:
        m.rings(x,y,[(collar-.02,r*.88,r*.88),(collar+.12,r*1.12,r*1.12)],12,1)
        for side in display_faces:
            for offset in (-1,1):
                sx = x+offset*r*.73
                sy = y+side*r*.93
                m.oval(sx,sy,top-.175,r*.57,.09,.16,1)
                scroll(m,sx,sy+side*.074,top-.175,.115,offset,side,2)
    cap = r*1.34
    m.box(x-cap,x+cap,y-cap,y+cap,top-.14,top,1)


def rail(m, a, b, z, height, fancy=False, tip=0):
    dx,dy = b[0]-a[0],b[1]-a[1]
    distance = math.hypot(dx,dy)
    bars = math.ceil(distance/(.21 if fancy else .29))
    for dz in (.13,height-.22):
        m.beam((*a,z+dz),(*b,z+dz),.065,4,"Iron")
    for i in range(bars+1):
        t = i/bars
        x,y = a[0]+dx*t,a[1]+dy*t
        thick = .08 if i in (0,bars) else .032
        m.beam((x,y,z),(x,y,z+height),thick,4,"Iron")
        base = [(x-.04,y,z+height-tip),(x,y-.04,z+height-tip),(x+.04,y,z+height-tip),(x,y+.04,z+height-tip)]   # tip: let into the bar
        m.add(base+[(x,y,z+height+.08)],[(i,(i+1)%4,4) for i in range(4)],4,"Iron")
        if fancy and i < bars:
            qx,qy = x+dx/bars,y+dy/bars
            m.beam((x,y,z+.17),(qx,qy,z+.43),.022,4,"Iron")
            m.beam((x,y,z+.43),(qx,qy,z+.17),.022,4,"Iron")


def figure(m, x, y, z, h, lean, tone):
    """A low relief silhouette with modeled folds and a turned head."""
    m.oval(x+lean*.57*h,y,z+h*.60,h*.205,.11,h*.31,tone)
    m.oval(x+lean*h,y,z+h*.94,h*.102,.13,h*.11,tone)
    m.oval(x-lean*.16*h,y,z+h*.28,h*.24,.09,h*.30,tone)
    for k in (-1,1):
        m.beam((x+lean*.55*h+k*.055*h,y,z+h*.67),
               (x-lean*.14*h+k*.11*h,y,z+.07*h),h*.062,tone,"Stone")
    m.beam((x+lean*.55*h,y,z+h*.70),
           (x+(lean-.23)*h,y,z+h*.51),h*.09,tone,"Stone")


def apsley():
    m = Landmark("apsley-gate",(528321.14,179867.14),20.1,"1056_359",
                 "cec0a5 e2d4b8 b9aa90 ac9b81 344941 9a8066")
    # Three projecting arches separated by open Ionic colonnades. Heights fitted to the EA 1 m DSM along the Screen's axis (tile
    # 528000_179500, ground 16.2-16.7): the side arches' cornices 26.3-26.4, the central attic 28.0-28.1, the colonnades' 25.6-25.8.
    # Each section is raised whole (spring, roof, columns): the OSM plan and the opening widths stay as they were.
    for cx,rx,x0,x1,y0,y1,z,spring,rise,roof in [
        (0,2.77,-3.94,4.59,-1.92,1.93,16.53,24.52,1.13,25.91),
        (19.47,3.31,14.17,24.78,-3.36,2.16,16.56,24.26,1.52,26.17),
        (38.19,2.65,33.66,42.71,-2.27,1.96,16.70,23.88,1.63,25.96),
    ]:
        for a,b in [(x0,cx-rx),(cx+rx,x1)]:
            m.base(a,b,y0,y1,z)
            pier(m,a,b,y0,y1,z,roof,lift=.001)
        opening(m,cx,rx,spring,rise,roof,y0,y1,.205,True,joints=True)
        cornice(m,x0,x1,y0,y1,roof,.65)
        for x in (x0+.38,x1-.38):
            for y,side in ((y0+.02,-1),(y1-.02,1)):
                column(m,x,y,m.grade(x,y)+.027,roof-.19,.34,display_faces=(side,),lift=.001)
        if cx:
            # Leaves folded against their jambs retain the approach path.
            for side in (-1,1):
                x = cx+side*(rx-.12)
                rail(m,(x,y0+.21),(x,min(y1-.16,y0+2.20)),z-.11,2.05,True,tip=.03)
    for x0,x1 in [(4.59,14.17),(24.78,33.66)]:
        for i in range(4):
            x = x0+.7+(x1-x0-1.4)*i/3
            column(m,x,-.3,m.grade(x,-.3)+.03,24.86,.35,lift=.001)   # 8.3 m tall: thickened to about 12 diameters
        cornice(m,x0,x1,-1.58,.95,25.26,.65)
        m.box(x0,x1,-1.51,.91,24.86,25.26,0)
        rail(m,(x0+.10,-.3),(x1-.10,-.3),m.grade((x0+x1)/2,-.3)+.03,1.28,tip=.03)   # its rails clear the plinths' faces
    # The central attic is a separate sculpted band above the main entablature.
    m.box(14.4,24.56,-3.18,1.98,26.58,27.79,0)
    for y in (-3.19,1.99):
        sign = 1 if y > 0 else -1
        ya,yb = sorted((y-.09,y+.09))
        m.box(14.57,24.39,ya,yb,27.01,27.64,2)
        for i in range(18):
            x = 14.88+i*.54
            figure(m,x,y+sign*.085,27.07,.48+.055*(i%3),(.22 if i%4 else -.19),1)
    cornice(m,14.37,24.59,-3.23,2.03,27.76,.42)
    for x,inner in [(-6.02,-4.01),(45.88,42.82)]:
        z = m.grade(x,-.25)+.04
        m.base(x-.40,x+.40,-1.06,.56,z+.22)
        m.box(x-.35,x+.35,-.96,.46,z+.22,z+1.91,0)
        cornice(m,x-.38,x+.38,-1.01,.51,z+1.91,.54)
        rail(m,(x,-.27),(inner,-.27),z+.08,1.45,tip=.03)
    return m


def relief_panel(m,x,y,z,side):
    for offset,w,h,tone in [(0,2.52,2.50,2),(.065,2.39,2.39,1),(.10,2.11,2.10,0)]:
        p = y+side*offset
        m.box(x-w/2,x+w/2,p-.045,p+.045,z-h/2,z+h/2,tone)
    for direction in (-1,1):
        figure(m,x+direction*.48,y+side*.17,z-.92,1.66,direction*.12,1)


def lantern(m,x,y,top):
    z = top-1.24
    m.beam((x,y,top),(x,y,z+1),.065,4,"Iron")
    m.rings(x,y,[(z+.08,.075,.075),(z+.21,.13,.13),(z+.72,.22,.22)],6,5,"Lantern glass")
    m.rings(x,y,[(z+.72,.25,.25),(z+.82,.26,.26),(z+.94,.12,.12),
                  (z+1.01,.12,.12)],8,4,"Iron")
    for i in range(6):
        c,s = math.cos(i*math.tau/6),math.sin(i*math.tau/6)
        m.beam((x+c*.08,y+s*.08,z+.08),(x+c*.22,y+s*.22,z+.74),.028,4,"Iron")
    m.oval(x,y,z+.065,.075,.075,.10,4,"Iron")


def roundel(m, x, y, z, r, side, depth=.12, back=-.02, tone=1):
    """A disc on an end face (the YZ plane at x), from `back` to `depth` proud toward `side`."""
    ring = [(y+r*math.cos(a*math.tau/16), z+r*math.sin(a*math.tau/16)) for a in range(16)]
    verts = [(x+side*d, v, w) for d in (back, depth) for v, w in ring]
    faces = [tuple(range(15, -1, -1)), tuple(range(16, 32))]+[(i, (i+1)%16, (i+1)%16+16, i+16) for i in range(16)]
    m.add(verts, faces if side > 0 else [f[::-1] for f in faces], tone)


def marble():
    # M11 (hyde-west): the elevation measured, the plan kept. Carrara white (the marble's sunlit white scaled for the game's light,
    # art bible section 2). Heights from the EA 1 m DSM over the arch (tile 527500_180500: attic 40.45 m OD) and Historic England
    # list entry 1239534 (three archways, Corinthian columns on pedestals, attic), the openings scaled on look-only Commons photos
    # (SOURCES.md): the centre arch 4.6 m wide springing at 33.77 with its crown at 36.10, the side arches 2.67 m springing at 31.3
    # under 32.65, the capitals at 37.47, the pedestals 2.33 m, the entablature to 39.04.
    m = Landmark("marble-arch",(527852.0,180968.0),12.77,"1055_361",
                 "dbd8d0 e4e2db c3c0b8 b8b5ad 303739 a79773")
    # Centre and plinth axes fitted to the projections in OSM way 41772567.
    x0,x1,y0,y1 = -6.62,10.78,-3.02,3.20
    floor = 27.64
    upper = 37.65
    arches = [(-3.31,1.335,31.30,1.35),(2.12,2.30,33.77,2.33),(7.54,1.335,31.30,1.35)]
    end = x0
    for cx,rx,spring,rise in arches:
        m.base(end,cx-rx,y0,y1,floor)
        pier(m,end,cx-rx,y0,y1,floor,upper,lift=.001)
        opening(m,cx,rx,spring,rise,upper,y0,y1,.19,joints=True)   # trims let into the wall: no coplanar faces (QA)
        for side in (-1,1):
            x = cx+side*(rx-.09)
            rail(m,(x,y0+.25),(x,y0+1.97),floor-.18,2.60 if cx==2.12 else 2.25,True,tip=.03)   # the gates, folded to the jambs
        lantern(m,cx,-.75,spring+rise)
        end = cx+rx
    m.base(end,x1,y0,y1,floor)
    pier(m,end,x1,y0,y1,floor,upper,lift=.001)
    column_x = (-5.61,-1.03,5.25,9.73)
    for x in column_x:
        for y in (-3.55,3.83):
            column(m,x,y,floor-.04,upper-.18,.42,True,lift=.001,pedestal=2.33)
    for cx,rx,spring,rise in arches:
        for side in (-1,1):
            y = y0 if side<0 else y1
            height = .84 if cx==2.12 else .48
            for mirror in (-1,1):
                x = cx+mirror*rx*.78
                z = spring+rise*.80
                figure(m,x,y+side*.13,z,height,mirror*.38,1)
                lean = mirror*.38
                m.beam((x+lean*.57*height,y+side*.13,z+height*.6),(x+lean*height,y+side*.13,z+height*.94),height*.07,1,"Stone")   # neck
                m.oval(x+mirror*height*.42,y+side*.07,z+height*.56,height*.54,.09,height*.23,1)   # let into the spandrel
            if cx != 2.12:
                # the centre arch's impost level runs on over the side arches as a band, the relief panels above it
                relief_panel(m,cx,y,35.15,side)
                a,b = sorted((y,y+side*.19))
                m.box(cx-rx-.23,cx+rx+.23,a,b,33.61,33.77,1)
    # Entablature projects over the column axes and supports the blind attic.
    m.box(x0,x1,y0,y1,upper,upper+.82,0)
    cornice(m,x0,x1,y0,y1,upper+.82,.85)
    m.box(x0+.15,x1-.14,y0+.10,y1-.08,upper+1.39,40.06,0)
    cornice(m,x0+.10,x1-.09,y0+.06,y1-.04,40.06,.57)
    for side in (-1,1):
        y = y0 if side < 0 else y1
        for i in range(45):
            x = x0+.29+i*(x1-x0-.58)/44
            a,b = sorted((y,y+side*.25))
            m.box(x-.065,x+.065,a,b,upper+.92,upper+1.10,1)
        for x in column_x:
            a,b = sorted((y,y+side*1.18))
            m.box(x-.64,x+.64,a,b,upper-.05,upper+.84,0)
            cornice(m,x-.68,x+.68,a,b,upper+.77,.78)
            ai,bi = sorted((y,y+side*.82))
            m.profile([(x-.46,upper+1.28),(x+.46,upper+1.28),(x+.33,40.11),(x-.33,40.11)],ai,bi,1)
            scroll(m,x,y+side*.83,38.95,.24,side,side,2)
            cornice(m,x-.44,x+.44,ai,bi,40.05,.60)
        # the attic's panel between the centre pair of columns
        a,b = sorted((y-side*.2,y+side*.06))     # let into the attic's face (0.1 m behind the entablature's)
        m.box(-.2,4.44,a,b,39.22,39.88,2)
    # Roundels on the end faces, between the entablature and the side arches' heads
    for x,side in ((x0,-1),(x1,1)):
        roundel(m,x,.09,35.1,.82,side,tone=2)
        roundel(m,x,.09,35.1,.64,side,depth=.2,back=.08)
    # The game path clips the mapped southeast corner. Keep the centre bays
    # registered and taper the eastern return into its remaining clearance.
    for vertices, _, _ in m.parts.values():
        for i,(x,y,z) in enumerate(vertices):
            limit = min(11.02,10.36+.292*y)
            if x > 8.9 and limit < 11.02:   # clear of the east arch's jamb (8.875), which stays plumb
                vertices[i] = (8.9+(x-8.9)*(limit-8.9)/(11.02-8.9),y,z)
    return m


def bvh(model):
    verts, faces = [], []
    for points, polygons, _ in model.parts.values():
        offset = len(verts)
        verts.extend(points)
        faces.extend(tuple(offset+i for i in p) for p in polygons)
    assert all(math.isfinite(c) for p in verts for c in p)
    return BVHTree.FromPolygons(verts,faces), verts, sum(len(p)-2 for p in faces)


def check_ribbon(m, tree, points, width, headroom, span):
    # Use the same neighbour tangents as MeshBuilders.RoadRibbon and test the
    # padded ribbon along, across and vertically through the full structure.
    points = [Vector((*m.local(e,n),h+.165)) for e,n,h in points]  # highest rendered road lift
    edges = []
    for i,p in enumerate(points):
        t = points[min(i+1,len(points)-1)]-points[max(0,i-1)]
        side = Vector((-t.y,t.x,0)).normalized()*(width/2+.1)
        edges.append((p-side,p+side))
    checked = 0
    for (a,b),(c,d) in zip(edges,edges[1:]):
        if min(a.y,b.y,c.y,d.y) > span[1] or max(a.y,b.y,c.y,d.y) < span[0]:
            continue
        if min(a.x,b.x,c.x,d.x) > span[3] or max(a.x,b.x,c.x,d.x) < span[2]:
            continue
        for j in range(43):
            start,end = a.lerp(b,j/42),c.lerp(d,j/42)
            delta = end-start
            samples = math.ceil(delta.length/.15)
            for i in range(1,samples):
                p = start+delta*(i/samples)
                assert tree.ray_cast(p,Vector((0,0,1)),headroom)[0] is None, (m.name,"height",tuple(p))
            for k in range(1,math.ceil(headroom/.12)+1):
                p = start+Vector((0,0,min(k*.12,headroom)))
                assert tree.ray_cast(p,delta,delta.length)[0] is None, (m.name,"ribbon",tuple(p))
                checked += 1
    assert checked > 1000, (m.name, checked)
    print(f"{m.name} swept ribbon checks: {checked}")


def verify(m):
    tree, verts, triangles = bvh(m)
    bounds = [[round(f(m.xyz(*p)[i] for p in verts),3) for i in range(3)] for f in (min,max)]
    print(f"{m.name}: {triangles} triangles, Blender XYZ bounds {bounds}")
    if m.name == "apsley-gate":
        source = next(a for a in m.world["arches"] if a["id"]=="osm-185548919")
        assert list(m.origin) == [source["e"],source["n"]]
        edge = next(e for e in GRAPH["edges"] if e["id"]=="wellington-arch")
        points = [(p["e"],p["n"],p["h"]) for p in edge["points"]]
        assert edge["widthM"] == 4
        check_ribbon(m,tree,points,edge["widthM"],6,(-4,4,-5,5))
        path = next(r for r in m.world["roads"] if r["id"]=="osm-845712788")
        check_ribbon(m,tree,[p[:3] for p in path["points"]],path["width_m"],3,(-5,5,15,24))
        apertures = [(0,16.80,26.07),(19.47,16.80,26.02),(38.19,16.80,26.10)]
        assert triangles <= 20000 and -6.6 <= min(v[0] for v in verts) <= -6.3
        assert 46 <= max(v[0] for v in verts) <= 46.6
    else:
        edge = next(e for e in GRAPH["edges"] if e["id"]=="marble-arch")
        points = [(p["e"],p["n"],p["h"]) for p in edge["points"]]
        check_ribbon(m,tree,points,edge["widthM"],6,(-12,10,8,15))
        path = next(r for r in m.world["roads"] if r["id"]=="osm-667510421")
        check_ribbon(m,tree,[p[:3] for p in path["points"]],path["width_m"],3,(-5,5,-2,7))
        apertures = [(-3.31,27.82,36.78),(2.12,27.82,36.78),(7.54,27.82,36.78)]
        assert triangles <= 25000 and -7 <= min(v[0] for v in verts) <= -6.55
        assert 10.77 <= max(v[0] for v in verts) <= 11.1
        assert min(m.xyz(*p)[1]+m.origin[1] for p in verts) >= 180962.0
        assert max(m.xyz(*p)[1]+m.origin[1] for p in verts) <= 180975.15
    for x,bottom,top in apertures:
        assert tree.ray_cast(Vector((x,-8,bottom)),Vector((0,1,0)),16)[0] is None, (m.name,x,bottom)
        assert tree.ray_cast(Vector((x,-8,top)),Vector((0,1,0)),16)[0] is not None, (m.name,x,top)


def write(m, prepare=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["bng_origin"] = list(m.origin)
    scene["authorship"] = "OpenBike original geometry. See SOURCES.md for layout and reference credits."
    for part, (verts, faces, colors) in m.parts.items():
        if not faces:
            continue
        mesh = bpy.data.meshes.new(part)
        mesh.from_pydata([m.xyz(*p) for p in verts],[],faces)
        mesh.update()
        tint = mesh.color_attributes.new(name="Stone and finish",type="FLOAT_COLOR",domain="CORNER")
        for face, color in zip(mesh.polygons,colors):
            for index in face.loop_indices:
                tint.data[index].color = color
        material = bpy.data.materials.new(part)
        material.use_nodes = True
        nodes = material.node_tree.nodes
        bsdf = nodes.get("Principled BSDF")
        color = nodes.new("ShaderNodeVertexColor")
        color.layer_name = tint.name
        material.node_tree.links.new(color.outputs["Color"],bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = {"Iron":.53,"Lantern glass":.35,"Water":.24,"Fountain spray":.26,"Dome gold":.34}.get(part,.86)
        bsdf.inputs["Metallic"].default_value = {"Iron":.25,"Dome gold":.18}.get(part,0)
        mesh.materials.append(material)
        obj = bpy.data.objects.new(part,mesh)
        scene.collection.objects.link(obj)
        obj.select_set(True)
        if prepare:
            prepare(mesh)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"content/landmarks"/f"{m.name}.blend"),compress=True)
    path = ROOT/"game/assets/models/landmarks"/f"{m.name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True,
                              export_animations=False,export_cameras=False,export_lights=False,
                              export_yup=True)
    raw = path.read_bytes()
    magic, version, length, json_size = struct.unpack_from("<4sIII",raw)
    assert magic == b"glTF" and version == 2 and length == len(raw)
    gltf = json.loads(raw[20:20+json_size])
    assert len(gltf["meshes"]) == sum(bool(faces) for _,faces,_ in m.parts.values())
    assert all("COLOR_0" in p["attributes"] for mesh in gltf["meshes"] for p in mesh["primitives"])


if __name__ == "__main__":
    assets = [apsley(),marble()]
    for asset in assets:
        verify(asset)
    for asset in assets:
        write(asset)
