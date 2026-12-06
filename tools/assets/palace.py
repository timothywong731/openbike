"""Author the Palace pilot in an isolated Blender process; existing scenes are never opened.

blender --background --factory-startup --python tools/assets/palace.py [-- --blockout]
Coordinates are metres in the east-front frame shared with Core.World.PalaceSite.
"""
import json
import math
import random
import struct
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "game/world_data/london_p1"
OUT = ROOT / "game/assets/models/landmarks"
SOURCE = ROOT / "content/landmarks"
BLOCKOUT = "--blockout" in sys.argv
E0, N0 = 529076.0, 179683.0
UE, UN = math.sin(math.radians(35)), -math.cos(math.radians(35))
RNG = random.Random(731)


def bng(u, v):
    return E0 + u * UE - v * UN, N0 + u * UN + v * UE


def site(e, n):
    return (e - E0) * UE + (n - N0) * UN, -(e - E0) * UN + (n - N0) * UE


MU, MV = site(529154, 179739)   # Victoria Memorial centre
MEMORIAL_GROUND_R = 34          # Core.World.PalaceSite.MemorialGroundRadius: the basin lip plus one terrain cell


def xyz(p):
    u, v, h = p
    return (u * UE - v * UN, u * UN + v * UE, h)


def linear(x):
    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4


PALETTE = {
    "stone": "cbbda3", "trim": "e0d5bf", "shade": "b0a18a", "recess": "716c65",
    "glass": "526674", "glasslight": "718694", "iron": "20272a", "gold": "d8a537",
    "bronze": "4b4a3e", "roof": "777e80", "paving": "b4ac9d", "pavinglight": "bbb4a5",
    "joint": "a49c8f", "water": "4e9eaf", "soil": "5b4835", "lawn": "7f9d43",
    "leafdark": "456b2e", "leaf": "729633", "leaflight": "a5ba43", "bark": "75644c",
    "red": "c64535", "flowerlight": "e9674c", "white": "f0e2c2",
}
MATERIALS = {}
BASE_CHECKS = []
CLEARANCE_CHECKS = []


class Batch:
    """One mesh per material, with repeated details baked together rather than thousands of nodes."""
    def __init__(self, name):
        self.name = name
        self.parts = defaultdict(lambda: ([], []))
        self.objects = []

    def mesh(self, vertices, faces, material):
        verts, polys = self.parts[material]
        start = len(verts)
        verts.extend(xyz(p) for p in vertices)
        polys.extend(tuple(start + i for i in f) for f in faces)

    def box(self, p, size, material, yaw=0):
        u, v, z = p
        x, y, h = [s / 2 for s in size]
        cs, sn = math.cos(yaw), math.sin(yaw)
        verts = [(u + a * cs - b * sn, v + a * sn + b * cs, z + c)
                 for a, b, c in [(-x,-y,-h),(x,-y,-h),(x,y,-h),(-x,y,-h),
                                 (-x,-y,h),(x,-y,h),(x,y,h),(-x,y,h)]]
        self.mesh(verts, [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], material)

    def cylinder(self, p, r, h, material, top=None, sides=10):
        u, v, z = p
        rt = r if top is None else top
        vertices = [(u + rr * math.cos(i * math.tau / sides), v + rr * math.sin(i * math.tau / sides), zz)
                    for rr, zz in ((r,z),(rt,z+h)) for i in range(sides)]
        faces = [tuple(reversed(range(sides)))]
        if rt:
            faces.append(tuple(range(sides, sides * 2)))
        faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) if rt else (i,(i+1)%sides,i+sides)
                  for i in range(sides)]
        self.mesh(vertices, faces, material)

    def beam(self, a, b, width, material, depth=None):
        a, b = Vector(a), Vector(b)
        delta = b - a
        if delta.length < .0001:
            return
        right = delta.cross(Vector((0,0,1)))
        if right.length < .0001:
            right = Vector((1,0,0))
        right.normalize()
        up = delta.normalized().cross(right)
        vertices = [tuple(p + right * s * width / 2 + up * t * (depth or width) / 2)
                    for p in (a,b) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.mesh(vertices, [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], material)

    def ellipsoid(self, p, scale, material, detail=False):
        vertices, faces = ICO_DETAIL if detail else ICO
        self.mesh([(p[0]+x*scale[0],p[1]+y*scale[1],p[2]+z*scale[2]) for x,y,z in vertices], faces, material)

    def pediment(self, u, v, z, width, height, depth, material):
        self.mesh([(u-width/2,v,z),(u+width/2,v,z),(u,v,z+height),
                   (u-width/2,v-depth,z),(u+width/2,v-depth,z),(u,v-depth,z+height)],
                  [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)], material)

    def finish(self):
        collection = bpy.data.collections.new(self.name)
        bpy.context.scene.collection.children.link(collection)
        for material, (vertices, faces) in self.parts.items():
            if not faces:
                continue
            assert all(math.isfinite(x) for v in vertices for x in v), self.name
            mesh = bpy.data.meshes.new(f"{self.name}_{material}")
            mesh.from_pydata(vertices, [], faces)
            mesh.materials.append(MATERIALS[material])
            if material == "water":
                uv = mesh.uv_layers.new(name="Metres")
                for loop in mesh.loops:
                    p = mesh.vertices[loop.vertex_index].co
                    uv.data[loop.index].uv = p.x, p.y
            mesh.update()
            obj = bpy.data.objects.new(mesh.name, mesh)
            collection.objects.link(obj)
            self.objects.append(obj)
        return sum(len(f)-2 for _, faces in self.parts.values() for f in faces)


def ico():
    t = (1 + math.sqrt(5)) / 2
    vertices = [(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    vertices = [tuple(Vector(v).normalized()) for v in vertices]
    faces = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
             (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    return vertices, faces


ICO = ico()
verts, faces = list(ICO[0]), []
midpoints = {}
for a,b,c in ICO[1]:
    mids = []
    for i,j in ((a,b),(b,c),(c,a)):
        key = tuple(sorted((i,j)))
        if key not in midpoints:
            midpoints[key] = len(verts)
            verts.append(tuple((Vector(verts[i])+Vector(verts[j])).normalized()))
        mids.append(midpoints[key])
    ab,bc,ca = mids
    faces.extend([(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)])
ICO_DETAIL = verts, faces


class SiteData:
    def __init__(self):
        self.graph = json.loads((DATA / "graph.json").read_text())
        self.worlds = {}
        self.heights = {}
        self.roads = []
        self.grid = defaultdict(list)
        for edge in self.graph["edges"]:
            self.add_road([(p["e"],p["n"],p["h"]) for p in edge["points"]], edge["widthM"])
        for cx in (1057,1058,1059):
            for cy in (359,360):
                folder = DATA / f"chunks/{cx}_{cy}"
                if not folder.exists():
                    continue
                world = json.loads((folder / "world.json").read_text())
                self.worlds[cx,cy] = world
                info = world["terrain"]
                raw = (folder / info["file"]).read_bytes()
                self.heights[cx,cy] = (info, struct.unpack(f"<{len(raw)//4}f", raw))
                for road in world["roads"]:
                    self.add_road(road["points"], road["width_m"])
        self.palace = next(b for w in self.worlds.values() for b in w["buildings"] if b["id"] == "osm-5208404")
        # The memorial's lowest step sits on the lowest ground of its 25.8 m rim, so it never hovers (Core PalaceSite.MemorialBase).
        self.memorial_base = min(self.terrain(MU + 25.8 * math.cos(a), MV + 25.8 * math.sin(a))
                                 for a in (i * math.tau / 720 for i in range(720)))

    def add_road(self, points, width):
        for a,b in zip(points,points[1:]):
            u,v = site(a[0],a[1]); x,y = site(b[0],b[1])
            if max(u,x)<-160 or min(u,x)>160 or max(v,y)<-100 or min(v,y)>470:
                continue
            half = (width or 6)/2
            segment = (u,v,x,y,half)
            for i in range(math.floor((min(u,x)-half-3)/20),math.floor((max(u,x)+half+3)/20)+1):
                for j in range(math.floor((min(v,y)-half-3)/20),math.floor((max(v,y)+half+3)/20)+1):
                    self.grid[i,j].append(segment)

    def clear(self, u, v, pad=.3):
        for a,b,c,d,half in self.grid[math.floor(u/20),math.floor(v/20)]:
            dx,dy = c-a,d-b
            t = max(0,min(1,((u-a)*dx+(v-b)*dy)/max(dx*dx+dy*dy,.0001)))
            if math.hypot(u-a-t*dx,v-b-t*dy) < half+pad:
                return False
        return True

    def height(self, u, v):
        """Ground to build on: inside the memorial no higher than its basin floor, as Core PalaceSite.MemorialGround draws it."""
        h = self.terrain(u, v)
        return min(h, self.memorial_base) if math.hypot(u - MU, v - MV) <= MEMORIAL_GROUND_R else h

    def terrain(self, u, v):
        e,n = bng(u,v)
        key = math.floor(e/500),math.floor(n/500)
        if key not in self.heights:
            return 5.85
        info, values = self.heights[key]
        x = max(0,min(info["cols"]-1.00001,(e-info["e0"])/info["cell_m"]))
        y = max(0,min(info["rows"]-1.00001,(n-info["n0"])/info["cell_m"]))
        ix,iy = int(x),int(y); fx,fy = x-ix,y-iy; cols = info["cols"]
        a = values[iy*cols+ix]*(1-fx)+values[iy*cols+ix+1]*fx
        b = values[(iy+1)*cols+ix]*(1-fx)+values[(iy+1)*cols+ix+1]*fx
        return a*(1-fy)+b*fy


def palace(batch, data):
    floor = 5.85
    # Keep the actual rear footprint as a quieter complete volume, behind the detailed east front.
    ring = [(u,min(v,-2)) for u,v in (site(*p) for p in data.palace["footprint"])]
    vertices = [(u,v,min(floor-1,data.palace["base_h"])) for u,v in ring] + [(u,v,24) for u,v in ring]
    n = len(ring)
    batch.mesh(vertices, [tuple(reversed(range(n))),tuple(range(n,n*2))] +
               [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], "shade")
    # Hide the coarse model's east face behind a facade made from actual piers and lintels.
    batch.box((0,-7.2,15.2),(108,12,18.7),"stone")
    batch.box((0,-.7,floor+.6),(110,2.4,1.2),"shade")
    for z, h, depth, mat in [(7.25,.25,1.1,"trim"),(11.3,.55,1.1,"trim"),(17.2,.3,.85,"trim"),
                              (21.5,.4,1.1,"trim"),(24.1,.55,1.6,"shade"),(24.55,.25,1.9,"trim")]:
        batch.box((0,0,z),(110,depth,h),mat)
    if BLOCKOUT:
        return
    # Quieter side elevations are still buildings, rather than a blank extruded block beside Constitution Hill.
    for (au,av),(bu,bv) in zip(ring,ring[1:]+ring[:1]):
        length=math.hypot(bu-au,bv-av)
        if length<12 or min(av,bv)>-4:
            continue
        du,dv=(bu-au)/length,(bv-av)/length
        yaw=math.atan2(dv,du)
        for i in range(int(length/5)):
            t=(i+.5)/int(length/5)
            u,v=au+(bu-au)*t,av+(bv-av)*t
            for z in (9,14,19):
                batch.box((u+dv*.12,v-du*.12,z),(2.0,.2,3.0),"trim",yaw)
                batch.box((u+dv*.24,v-du*.24,z),(1.5,.08,2.4),"glass",yaw)
    # Twenty-five bays with recessed panes, stone jambs and mullions. Flat windows are only on the far-side mass.
    for i in range(25):
        u = (i-12)*4.15
        for z,h in [(9.05,2.5),(14.45,3.8),(19.45,2.8),(23.15,1.15)]:
            w = 1.65 if z<22 else 1.4
            batch.box((u,-.61,z),(w,.18,h),"glass" if (i%4) else "glasslight")
            for side in (-1,1):
                batch.box((u+side*(w/2+.12),-.02,z),(.24,.65,h+.36),"trim")
            batch.box((u,.04,z-h/2-.16),(w+.65,.85,.25),"trim")
            batch.box((u,.02,z+h/2+.12),(w+.45,.65,.2),"trim")
            batch.box((u,-.44,z),(.065,.14,h),"trim")
            batch.box((u,-.44,z+.12),(w,.14,.065),"trim")
            # Narrow stone piers and inter-storey spandrels leave the glass behind the wall plane.
            batch.box((u+2.075,-.48,z),(2.0,.9,h+.6),"stone")
            if z<22:
                batch.box((u,-.38,z-h/2-.7),(2.0,.9,1.0),"stone")
            if z == 14.45 and abs(i-12)>2:
                batch.pediment(u,.35,z+h/2+.28,2.35,.55,.3,"trim")
        # Rusticated ground-floor courses.
        for z in (7.5,8.5,9.5,10.5):
            batch.box((u+2.075,.03,z),(2.05,.14,.065),"shade")
    for u,width in [(-47,14),(0,21),(47,14)]:
        batch.box((u,-.5,25.25),(width,2,1.05),"stone")
        batch.pediment(u,1.15,25.5,width+1,2.25,.85,"shade")
        batch.pediment(u,1.2,25.62,width-.9,1.65,.18,"trim")
        batch.ellipsoid((u,1.35,26.05),(1.6,.18,.55),"stone",True)
        for du in (-width/2+.8,width/2-.8):
            batch.box((u+du,.45,17.4),(.8,1.15,12),"stone")
            batch.box((u+du,.6,23.5),(1.15,1.35,.5),"trim")
    for u in (-8,-4,4,8):
        batch.cylinder((u,1.1,11.6),.42,11.5,"trim",top=.32,sides=12)
        batch.box((u,1.1,11.5),(1.05,1.05,.35),"trim")
        batch.box((u,1.1,23.15),(1.15,1.15,.45),"trim")
    # Central balcony: projecting slab, shadowed openings and a silhouette balustrade.
    batch.box((0,1.4,11.05),(12.8,4,.5),"shade")
    batch.box((0,1.55,11.35),(13.1,4.2,.23),"trim")
    for u in range(-6,7):
        batch.cylinder((u,3.4,11.5),.11,.85,"trim",top=.09,sides=6)
    batch.box((0,3.4,12.42),(13,.3,.18),"trim")
    for u in (-4.2,0,4.2):
        batch.box((u,-.57,8.7),(2.25,.2,3.1),"recess")
        batch.box((u,-.44,8.5),(1.6,.25,2.65),"iron")
    for u in range(-53,54,2):
        batch.box((u,-.1,25.4),(.22,.6,1.0),"trim")
        batch.box((u,.65,23.8),(.55,.65,.3),"trim")
    batch.box((0,-.1,25.95),(108,.8,.25),"trim")
    for u in (-52,-31,31,52):
        batch.box((u,-8,26.1),(2,2,2.1),"stone")
        batch.box((u,-8,27.2),(2.35,2.35,.22),"trim")
    batch.cylinder((0,-4,26),.055,7,"iron",sides=6)
    # The roof is slate, not another bright feature competing with the facade.
    batch.box((0,-7.5,26.2),(105,10,.3),"roof")


def robed_figure(batch, p, size, material, seated=False, facing=(0,1)):
    """facing is a quarter-turn axis (fu,fv), which keeps the scaled ellipsoids axis-aligned."""
    u,v,z = p
    fu,fv = facing
    def at(x, y, h):  # x to the figure's right, y forward
        return (u+x*fv+y*fu, v-x*fu+y*fv, z+h)
    def scale(sx, sy, sz):
        return (sx,sy,sz) if fu == 0 else (sy,sx,sz)
    batch.cylinder((u,v,z),size*.27,size*.56,material,top=size*.14,sides=7)
    batch.ellipsoid(at(0,0,size*.62),scale(size*.24,size*.15,size*.25),material,True)
    batch.ellipsoid(at(0,.03*size,size*.94),scale(size*.12,size*.105,size*.15),material,True)
    for side in (-1,1):
        hand = at(side*size*.29,size*.19,size*(.35 if seated else .47))
        batch.beam(at(side*size*.18,0,size*.71),hand,size*.105,material)
        if seated:
            batch.ellipsoid(at(side*size*.14,size*.24,size*.3),scale(size*.12,size*.25,size*.12),material)
    if seated:
        batch.box(at(0,-size*.12,size*.4),(size*.68,size*.3,size*.8),material,math.atan2(-fu,fv))


def lion(batch, u, v, z, side):
    # Broad mane, muzzle, forward paws and tail keep the bronze groups readable at riding distance.
    batch.ellipsoid((u,v,z+1.4),(1.05,2.05,1.3),"bronze",True)
    batch.ellipsoid((u,v+side*1.35,z+2.25),(1.1,1.0,1.15),"bronze",True)
    batch.ellipsoid((u,v+side*1.9,z+2.35),(.65,.65,.7),"bronze",True)
    batch.ellipsoid((u,v+side*2.35,z+2.1),(.48,.45,.32),"bronze")
    for x in (-.65,.65):
        batch.beam((u+x,v+side*1.1,z+1.3),(u+x,v+side*1.65,z+.24),.4,"bronze")
        batch.ellipsoid((u+x,v+side*1.9,z+.2),(.42,.65,.24),"bronze")
        batch.ellipsoid((u+x,v+side*1.6,z+3.1),(.23,.2,.3),"bronze")
    batch.beam((u+.7,v-side*1.2,z+1),(u+1.3,v-side*2.1,z+.3),.17,"bronze")
    batch.ellipsoid((u+1.3,v-side*2.1,z+.3),(.22,.23,.22),"bronze")


def memorial(batch, data):
    mu,mv = MU,MV
    floor = data.memorial_base  # the rim's lowest ground: the pools' floor, as the terrain pipeline carves it under the water
    base = floor + 1.04         # the raised podium's datum, so the top step meets the DTM platform (7.6-7.8 m)
    # Three steps rise out of the pool to the podium; the lowest one's 0.3 m skirt stays in the ground where the rim is higher.
    for i,(r,mat) in enumerate([(27.9,"stone"),(27.2,"trim"),(26.5,"stone")]):
        z = -.3 if i == 0 else i*(base-floor)/3
        batch.cylinder((mu,mv,floor+z),r,(i+1)*(base-floor)/3-z,mat,sides=64)
    for r,z,h,mat in [(25.8,0,.24,"shade"),(24.9,.24,.25,"trim"),(23.8,.49,.25,"stone"),
                      (22.5,.74,.28,"trim"),(20.8,1.02,.35,"stone"),(18.8,1.37,.35,"trim")]:
        batch.cylinder((mu,mv,base+z),r,h,mat,sides=64)
    batch.box((mu,mv,base+3.1),(10,9,2.8),"stone")
    batch.box((mu,mv,base+4.7),(8.2,7.8,.5),"trim")
    batch.box((mu,mv,base+9.5),(5.4,5.1,9.2),"stone")
    # The cornice collars stack flush from the shaft top (base+14.1) to the platform (base+15.35).
    for z,w,h in [(5.1,7.2,.5),(13.9,6.1,.45),(14.425,5.4,.6),(15.0375,4.8,.625)]:
        batch.box((mu,mv,base+z),(w,w,h),"trim")
    if BLOCKOUT:
        batch.cylinder((mu,mv,base+15.4),2.3,8.1,"gold",top=.4,sides=8)
        return
    # Dark plaques and recessed panels, with a large seated Queen facing The Mall.
    batch.box((mu,mv+2.59,base+7.7),(3.8,.07,4.8),"shade")
    robed_figure(batch,(mu,mv+3.1,base+5.0),5.2,"trim",True)
    batch.cylinder((mu,mv+3.13,base+10.9),.61,.3,"stone",top=.55,sides=10)
    # The other three faces: a figure facing outward with its back to the shaft, on a pedestal projecting from the base.
    # The pedestal starts at the 7.2 m slab's edge, so its top abuts the slab's top rather than z-fighting with it.
    for fu,fv in ((-1,0),(1,0),(0,-1)):
        face = 2.7 if fu else 2.55
        mid, depth = (3.6+face+2.9)/2, face+2.9-3.6
        batch.box((mu+fu*mid,mv+fv*mid,base+3.535),(depth if fu else 2.6,2.6 if fu else depth,3.63),"stone")
        robed_figure(batch,(mu+fu*(face+1),mv+fv*(face+1),base+5.35),3.7,"stone",True,(fu,fv))
    batch.cylinder((mu,mv,base+15.35),2.5,.75,"shade",top=1.8,sides=10)
    for du in (-2.25,2.25):
        robed_figure(batch,(mu+du,mv,base+15.7),2.6,"gold",True)
    # A drum carries the Victory from the platform up to her feet; she keeps her height for the skyline.
    batch.cylinder((mu,mv,base+16.1),1.3,1.9,"stone",top=1.25,sides=10)
    robed_figure(batch,(mu,mv,base+18),4.3,"gold")
    # Layered swept feather solids, rather than a flat angel-shaped card.
    for side in (-1,1):
        for j in range(7):
            a = (mu+side*.65,mv-.2,base+20.55-j*.1)
            b = (mu+side*(3.25+j*.12),mv-.8-j*.07,base+23.4-j*.37)
            batch.beam(a,b,.38,"gold",depth=.18)
            batch.ellipsoid(b,(.18,.13,.34),"gold")
    batch.beam((mu-.6,mv+.1,base+21.0),(mu-1.15,mv+.3,base+23.6),.2,"gold")
    batch.beam((mu+.6,mv+.1,base+21.0),(mu+1.5,mv+.6,base+21.8),.2,"gold")
    for du in (-.23,0,.23):
        batch.beam((mu-1.15,mv+.3,base+23.45),(mu-1.15+du,mv+.3,base+24.3),.06,"gold")
    # The fountain ring at the real pools' level, over the floor and the lowest step. Core's MemorialGround lowers the ground
    # to the floor out to 34 m, and no 2 m terrain or 4 m paving grid can follow the step at the lip. So a paved surround that
    # follows the plaza covers the ring from 30.7 m to 36 m, with a basin wall inside and a kerb outside. The ring is
    # continuous, because the lowered ground would leave the old quadrant gaps as pits (OSM's two pools: M10 Palace rebuild).
    def plaza(r, t):
        return data.terrain(mu+r*math.cos(t), mv+r*math.sin(t)) + .1
    for j in range(64):
        a, b = j*math.tau/64, (j+1)*math.tau/64
        batch.mesh([(mu+r*math.cos(t),mv+r*math.sin(t),floor+.45) for r,t in ((27.1,a),(31,a),(31,b),(27.1,b))],
                   [(0,1,2,3)],"water")
        batch.beam((mu+31*math.cos(a),mv+31*math.sin(a),plaza(31,a)+.05),
                   (mu+31*math.cos(b),mv+31*math.sin(b),plaza(31,b)+.05),.6,"trim",depth=.5)
    rings, angles = (30.7,31.5,32.5,33.5,34.5,35.3,36), [j*math.tau/128 for j in range(128)]
    n = len(rings)
    batch.mesh([(mu+r*math.cos(t),mv+r*math.sin(t),plaza(r,t)) for t in angles for r in rings],
               [(j*n+i,j*n+i+1,(j+1)%128*n+i+1,(j+1)%128*n+i) for j in range(128) for i in range(n-1)],"paving")
    def wall(r, bottom, inward):
        """A ring wall from the surround's edge at radius r down to bottom(t), facing the centre or away from it."""
        batch.mesh([p for t in angles for p in ((mu+r*math.cos(t),mv+r*math.sin(t),plaza(r,t)),
                                                (mu+r*math.cos(t),mv+r*math.sin(t),bottom(t)))],
                   [(2*j,2*k,2*k+1,2*j+1) if inward else (2*j,2*j+1,2*k+1,2*k)
                    for j in range(128) for k in [(j+1)%128]],"trim")
    wall(30.7, lambda t: floor-.05, True)      # the basin wall, down to the floor
    wall(36, lambda t: plaza(36,t)-.4, False)  # the kerb, 0.3 m into the plaza
    for du in (-14.5,14.5):
        for dv in (-14,14):
            batch.box((mu+du,mv+dv,base+2),(5.2,6.5,2.8),"stone")
            batch.box((mu+du,mv+dv,base+3.5),(5.6,6.8,.25),"trim")
            lion(batch,mu+du,mv+dv,base+3.65,1 if dv>0 else -1)
            robed_figure(batch,(mu+du-2.0,mv+dv-.5,base+3.65),2.7,"bronze")


def crown(batch, u, v, z, size=.45):
    batch.cylinder((u,v,z),size*.6,size*.22,"gold",sides=8)
    for i in range(5):
        a = i*math.tau/5
        batch.beam((u+math.cos(a)*size*.6,v+math.sin(a)*size*.6,z+size*.2),
                   (u+math.cos(a)*size*.25,v+math.sin(a)*size*.25,z+size*.8),size*.13,"gold")
    batch.ellipsoid((u,v,z+size*.8),(size*.2,size*.2,size*.18),"gold")


def pier(batch, u, v, h):
    BASE_CHECKS.append(("pier",u,v,h))
    for z,w,dz,mat in [(.2,1.9,.4,"shade"),(2,1.4,3.2,"stone"),(3.65,1.8,.25,"trim"),
                        (3.97,1.5,.35,"stone"),(4.25,2,.22,"trim")]:
        batch.box((u,v,h+z),(w,w,dz),mat)
    batch.ellipsoid((u,v,h+4.6),(.48,.48,.42),"stone")
    crown(batch,u,v,h+4.95,.65)
    batch.box((u,v+.715,h+2.3),(.75,.06,.65),"shade")


def gate(batch, a, b, v, data, royal=False):
    width = b-a
    def base(u):
        return data.height(u,v)+.055
    for u in [a+i*.45 for i in range(int(width/.45)+1)]:
        h=base(u)
        arch = .7*math.sin((u-a)/width*math.pi) if royal else 0
        batch.box((u,v,h+1.85+arch/2),(.055,.065,3.7+arch),"iron")
        batch.cylinder((u,v,h+3.75+arch),.095,.27,"gold",top=0,sides=5)
    for z in (.35,1.5,3.25):
        batch.beam((a,v,base(a)+z),(b,v,base(b)+z),.11,"iron")
    if royal:
        for j in range(16):
            x=a+j*width/16; y=a+(j+1)*width/16
            batch.beam((x,v,base(x)+3.75+.7*math.sin(j*math.pi/16)),
                       (y,v,base(y)+3.75+.7*math.sin((j+1)*math.pi/16)),.13,"gold")
        c=(a+b)/2
        h=base(c)
        # A crowned quartered shield and flanking heraldic silhouettes read as royal ironwork at riding distance.
        batch.ellipsoid((c,v+.1,h+2.5),(.9,.09,1.05),"gold",True)
        batch.mesh([(c-.5,v+.23,h+3.1),(c+.5,v+.23,h+3.1),(c+.45,v+.23,h+2.4),
                    (c,v+.23,h+1.85),(c-.45,v+.23,h+2.4)],[(4,3,2,1,0)],"iron")
        batch.box((c,v+.27,h+2.65),(.06,.05,.85),"gold")
        batch.box((c,v+.27,h+2.65),(.85,.05,.06),"gold")
        for du,dz in ((-.23,.22),(.23,.22),(-.23,-.2),(.23,-.2)):
            batch.ellipsoid((c+du,v+.3,h+2.65+dz),(.12,.06,.16),"gold")
        for side in (-1,1):
            batch.ellipsoid((c+side*.8,v+.12,h+2.5),(.2,.1,.48),"gold")
            batch.ellipsoid((c+side*.72,v+.12,h+2.95),(.2,.1,.22),"gold")
            batch.beam((c+side*.75,v+.1,h+2.5),(c+side*.42,v+.12,h+2.75),.1,"gold")
        crown(batch,c,v,h+4.4,.55)


def lamp(batch, u, v, h):
    BASE_CHECKS.append(("lamp",u,v,h))
    for z,w,dz in [(.15,.7,.3),(.4,.5,.25),(.7,.35,.4)]:
        batch.box((u,v,h+z),(w,w,dz),"iron")
    batch.cylinder((u,v,h+.85),.15,3.8,"iron",top=.09,sides=8)
    for du,dv in ((0,0),(-.7,0),(.7,0)):
        batch.beam((u,v,h+4),(u+du,v+dv,h+4.65),.1,"iron")
        batch.cylinder((u+du,v+dv,h+4.5),.23,.7,"white",top=.35,sides=4)
        for a in range(4):
            t=a*math.tau/4
            batch.beam((u+du+.23*math.cos(t),v+dv+.23*math.sin(t),h+4.5),
                       (u+du+.35*math.cos(t),v+dv+.35*math.sin(t),h+5.2),.045,"iron")
        batch.cylinder((u+du,v+dv,h+5.2),.4,.35,"iron",top=.08,sides=4)
        batch.ellipsoid((u+du,v+dv,h+5.63),(.1,.1,.13),"gold")


def ground_patch(batch, data, bounds, inside, material, step=4, forecourt=False):
    u0,v0,u1,v1=bounds
    for u in range(u0,u1,step):
        for v in range(v0,v1,step):
            corners=[(u,v),(min(u+step,u1),v),(min(u+step,u1),min(v+step,v1)),(u,min(v+step,v1))]
            if not all(inside(x,y) and (forecourt or data.clear(x,y,.4)) for x,y in corners):
                continue
            mat=material
            if material=="paving" and (u//step+v//step)%4==0:
                mat="pavinglight"
            batch.mesh([(x,y,data.height(x,y)+.055) for x,y in corners],[(0,1,2,3)],mat)


def tree(batch, u, v, height, data):
    h=data.height(u,v)
    batch.cylinder((u,v,h),height*.025,height*.56,"bark",top=height*.014,sides=7)
    for i in range(4):
        angle=i*math.tau/4+.4
        du,dv=math.cos(angle)*height*.2,math.sin(angle)*height*.2
        batch.beam((u,v,h+height*.4),(u+du,v+dv,h+height*.7),height*.025,"bark")
    for i in range(6):
        a=i*math.tau/5
        rr=0 if i==5 else height*.19
        z=height*(.84 if i==5 else .65+RNG.random()*.1)
        material=("leafdark","leaf","leaflight")[(i+int(abs(u)))%3]
        batch.ellipsoid((u+math.cos(a)*rr,v+math.sin(a)*rr,h+z),
                        (height*.23,height*.22,height*.22),material,True)


def mall_half_width(distance):
    """Keep the wider surface and authored kerbs in step with Core.World.NearbySite.MallWidth."""
    t = max(0, min(1, (distance - 18) / (72 - 18)))
    return 4.5 + 4.5 * t * t * (3 - 2 * t)


def road_edges(batch, data, edge_id, start, end):
    edge=next(e for e in data.graph["edges"] if e["id"]==edge_id)
    pts=edge["points"]; half=edge["widthM"]/2; distance=0; next_drain=35
    for a,b in zip(pts,pts[1:]):
        length=math.hypot(b["e"]-a["e"],b["n"]-a["n"])
        distance+=length
        if not start<=distance<=end or length<.01:
            continue
        au,av=site(a["e"],a["n"]); bu,bv=site(b["e"],b["n"])
        ru,rv=(bv-av)/length,-(bu-au)/length
        h0,h1=(mall_half_width(distance-length),mall_half_width(distance)) if edge_id=="the-mall" else (half,half)
        for side in (-1,1):
            p=(au+ru*(h0+.12)*side,av+rv*(h0+.12)*side,a["h"]+.18)
            q=(bu+ru*(h1+.12)*side,bv+rv*(h1+.12)*side,b["h"]+.18)
            # Paving band starts beyond the raised kerb, and inherits the road elevation at every segment.
            width=2.3 if edge_id=="the-mall" else 1.5
            corners=[(au+ru*(h0+.23)*side,av+rv*(h0+.23)*side,a["h"]+.3),
                     (bu+ru*(h1+.23)*side,bv+rv*(h1+.23)*side,b["h"]+.3),
                     (bu+ru*(h1+width)*side,bv+rv*(h1+width)*side,b["h"]+.3),
                     (au+ru*(h0+width)*side,av+rv*(h0+width)*side,a["h"]+.3)]
            if not all(data.clear(x,y,.05) for x,y,_ in corners):
                continue
            footprint=[(x+ru*s*.11,y+rv*s*.11) for x,y,_ in (p,q) for s in (-1,1)]
            if not all(data.clear(x,y,0) for x,y in footprint):
                continue
            batch.beam(p,q,.22,"trim",depth=.28)
            CLEARANCE_CHECKS.extend(("kerb",x,y) for x,y in footprint)
            batch.mesh(corners,[(0,1,2,3)] if side==-1 else [(3,2,1,0)],"paving")
            if int(distance/2)%4==0:
                batch.beam(corners[0],corners[3],.025,"joint",depth=.015)
        if edge_id=="the-mall" and distance>=next_drain:
            next_drain+=70
            for side in (-1,1):
                u,v=bu+ru*(h1+.65)*side,bv+rv*(h1+.65)*side
                footprint=[(u+ru*x+(bu-au)/length*y,v+rv*x+(bv-av)/length*y)
                           for x in (-.225,.225) for y in (-.375,.375)]
                if not all(data.clear(x,y,.05) for x,y in footprint):
                    continue
                yaw=math.atan2(rv,ru)
                batch.box((u,v,b["h"]+.30),(.45,.75,.02),"iron",yaw)
                for j in range(4):
                    x=-.17+j*.11
                    batch.box((u+ru*x,v+rv*x,b["h"]+.315),(.025,.68,.01),"shade",yaw)
                CLEARANCE_CHECKS.extend(("drain",x,y) for x,y in footprint)


def furniture(batch, data):
    ground_patch(batch,data,(-74,0,74,51),lambda u,v:True,"paving",forecourt=True)
    mu,mv=site(529154,179739)
    ground_patch(batch,data,(-40,56,40,136),lambda u,v:math.hypot(u-mu,v-mv)<37,"paving")
    road_edges(batch,data,"the-mall",0,300)
    road_edges(batch,data,"constitution-hill",490,684)
    if BLOCKOUT:
        return
    # Continuous forecourt boundary with three ceremonial gates.
    for a,b in [(-66,-48),(-48,-39),(-39,-9),(-9,9),(9,39),(39,48),(48,66)]:
        gate(batch,a,b,43,data,royal=(b-a<20))
    for u in (-67,-48,-39,-9,9,39,48,67):
        pier(batch,u,43,data.height(u,43)+.055)
    for u in (-61,-31,31,61):
        lamp(batch,u,48,data.height(u,48)+.055)
    for side in (-1,1):
        # Forecourt side returns, ending before the north cycle track.
        for j in range(18):
            v=j*2.35
            h=data.height(side*68,v)+.055
            batch.box((side*68,v,h+1.75),(.07,.07,3.5),"iron")
            batch.cylinder((side*68,v,h+3.5),.1,.25,"gold",top=0,sides=5)
        for z in (.5,2.8):
            batch.beam((side*68,0,data.height(side*68,0)+.055+z),
                       (side*68,42,data.height(side*68,42)+.055+z),.12,"iron")
    # Lamps replace only the first 250 m of generated Mall furniture.
    checked=[]
    for v in range(160,441,35):
        for u in (-11.6,11.6):
            if data.clear(u,v,.6):
                lamp(batch,u,v,data.height(u,v))
                checked.append((u,v))
    # Simple park-side rails: two horizontal bars and capped posts, kept outside every carriageway.
    for side in (-1,1):
        last=None
        for v in range(155,438,3):
            u=side*13.1
            if not data.clear(u,v,.8):
                last=None
                continue
            h=data.height(u,v)
            batch.box((u,v,h+.6),(.12,.12,1.2),"iron")
            batch.box((u,v,h+1.23),(.22,.22,.07),"iron")
            if last:
                for z in (.5,.95):
                    batch.beam((u,last[0],last[1]+z),(u,v,h+z),.065,"iron")
            last=v,h
    # Paired curved beds echo the formal semicircle around the memorial; the red mass reads before individual flowers.
    for side in (-1,1):
        def bed_point(r,a):
            u,v=side*r*math.cos(a),147+r*math.sin(a)
            return u,v,data.height(u,v)
        for r0,r1,a0,a1,mat,lift in [(36,55,.18,1.36,"soil",.12),(38,53,.22,1.32,"red",.28)]:
            rings=math.ceil((r1-r0)/2)
            for k in range(rings):
                ra=r0+(r1-r0)*k/rings; rb=r0+(r1-r0)*(k+1)/rings
                for j in range(32):
                    a=a0+(a1-a0)*j/32; b=a0+(a1-a0)*(j+1)/32
                    corners=[bed_point(r,t) for r,t in ((ra,a),(rb,a),(rb,b),(ra,b))]
                    if all(data.clear(u,v,.3) for u,v,_ in corners):
                        batch.mesh([(u,v,z+lift) for u,v,z in corners],[(0,1,2,3)] if side==1 else [(3,2,1,0)],mat)
        for i in range(90):
            a=.24+1.06*((i*.61803398875)%1); r=39+13*((i+.5)/90)
            u,v,h=bed_point(r,a)
            if data.clear(u,v,.5):
                batch.ellipsoid((u,v,h+.4),(.7,.7,.32),"red" if i%4 else "flowerlight")
        for r in (36,55):
            for j in range(32):
                a=.18+1.18*j/32; b=.18+1.18*(j+1)/32
                p,q=bed_point(r,a),bed_point(r,b)
                if data.clear(*p[:2],.3) and data.clear(*q[:2],.3):
                    batch.beam((p[0],p[1],p[2]+.14),(q[0],q[1],q[2]+.14),.12,"trim")
    # Deliberately spaced mature avenue trees; all stand inside the vegetation replacement strip.
    for side in (-1,1):
        for j,v in enumerate(range(162,438,26)):
            u=side*(48+RNG.uniform(-4,4))
            if data.clear(u,v,2):
                tree(batch,u,v,RNG.uniform(11,15),data)
                checked.append((u,v))
            if j%2==0:
                u=side*75
                if data.clear(u,v+8,2):
                    tree(batch,u,v+8,RNG.uniform(12,16),data)
    assert all(data.clear(u,v,.3) for u,v in checked), "authored tree/lamp intersects a road"


def save_and_export(batches, stats):
    OUT.mkdir(parents=True,exist_ok=True)
    SOURCE.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene["bng_origin"]=[E0,N0]
    scene["site_u_east_north"]=[UE,UN]
    scene["source"]="Original OpenBike geometry; layout registered to OSM/EA data. See SOURCES.md."
    # An editable source camera and daylight rig aid later refinement; neither is exported.
    cam_data=bpy.data.cameras.new("PalaceReview")
    cam=bpy.data.objects.new("PalaceReview",cam_data)
    scene.collection.objects.link(cam)
    cam.location=xyz((-100,260,100))
    cam.rotation_euler=(Vector(xyz((0,60,8)))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam_data.lens=40
    scene.camera=cam
    sun_data=bpy.data.lights.new("Daylight","SUN"); sun_data.energy=2.5; sun_data.angle=.06
    sun=bpy.data.objects.new("Daylight",sun_data); scene.collection.objects.link(sun)
    sun.rotation_euler=(math.radians(35),math.radians(-20),math.radians(145))
    scene.world.color=(.4,.5,.65)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"buckingham-palace.blend"),compress=True)
    for batch in batches:
        if "--furniture-only" in sys.argv and batch.name != "palace-furniture":
            continue
        bpy.ops.object.select_all(action='DESELECT')
        for obj in batch.objects:
            obj.select_set(True)
        path=OUT/(batch.name+".glb")
        bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                                  export_animations=False,export_cameras=False,export_lights=False,
                                  export_yup=True,export_apply=True,export_copyright="OpenBike original geometry, MIT; OSM/EA layout attribution in SOURCES.md")
        assert path.stat().st_size>1000,path
    (SOURCE/"asset-stats.json").write_text(json.dumps({"blockout":BLOCKOUT,"triangles":stats,"anchor_bng":[E0,N0]},indent=2)+"\n")
    print("PALACE_ASSETS "+json.dumps(stats),flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.context.scene.world is None:
        bpy.context.scene.world=bpy.data.worlds.new("PalaceDay")
    for name,color in PALETTE.items():
        mat=bpy.data.materials.new(name)
        rgb=tuple(linear(int(color[i:i+2],16)/255) for i in (0,2,4))
        mat.diffuse_color=(*rgb,1)
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value=(*rgb,1)
        bsdf.inputs['Roughness'].default_value=.9 if name!="gold" else .42
        bsdf.inputs['Metallic'].default_value=.55 if name in ("gold","bronze") else 0
        MATERIALS[name]=mat
    data=SiteData()
    assert abs(site(529045.47,179727.79)[1]-.7)<.2
    assert data.clear(*site(529154,179739),.3), "memorial centre is on a generated carriageway"
    batches=[Batch("buckingham-palace"),Batch("victoria-memorial"),Batch("palace-furniture")]
    palace(batches[0],data); memorial(batches[1],data); furniture(batches[2],data)
    errors=[f"{kind} base {u:.1f},{v:.1f}: {h-data.height(u,v)-(.055 if abs(u)<=74 and 0<=v<=51 else 0):.2f} m"
            for kind,u,v,h in BASE_CHECKS if abs(h-data.height(u,v)-(.055 if abs(u)<=74 and 0<=v<=51 else 0))>.08]
    errors.extend(f"{kind} on road {u:.2f},{v:.2f}" for kind,u,v in CLEARANCE_CHECKS if not data.clear(u,v,0))
    assert not errors, errors[:20]
    stats={b.name:b.finish() for b in batches}
    if not BLOCKOUT:
        for i in range(12):
            u,v=-29+i*5.2,47+i%2*1.4
            marker=bpy.data.objects.new(f"Visitor_{i:02}",None)
            marker.location=xyz((u,v,data.height(u,v)+.07))
            bpy.data.collections['palace-furniture'].objects.link(marker)
            batches[2].objects.append(marker)
    assert stats['buckingham-palace']<30000,stats
    assert stats['victoria-memorial']<25000,stats
    # shortcut: scene includes ground and the whole avenue, rebalance individual meshes if the total or measured frame time grows.
    assert sum(stats.values())<100000 and stats['palace-furniture']<70000,stats
    save_and_export(batches,stats)


if __name__=="__main__":
    main()
