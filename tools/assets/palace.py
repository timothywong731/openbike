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


MU, MV = site(529157.1, 179739.2)   # Victoria Memorial centre, Core.World.PalaceSite.MemorialE/N: OSM 374945234 and its pools
MEMORIAL_GROUND_R = 30              # Core.World.PalaceSite.MemorialGroundRadius: the pools' outer wall plus one terrain cell
MEMORIAL_M = 37                     # Core.World.PalaceSite.MemorialM: the paved surround's kerb, before the roundabout
STATUES = ROOT / "tools/assets/statues"
ROAD_H = 5.8   # the pavement round the memorial (EA LiDAR DTM 5.7-5.9 m AOD), which the statues' recipes measure plinth_m from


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
    "red": "a82329", "flowerlight": "dd3236", "white": "f0e2c2", "marble": "f2ead8",   # red: scarlet geraniums
}
# The memorial is one marble surface: granite steps and walls and shadowed panels are vertex tints ("Finish", linear, multiplied
# into the marble by the game's landmark_stone shader), so its stonework costs one draw rather than four. Material "marble:granite".
TINTS = {"": (1, 1, 1), "granite": (.6, .58, .58), "shadow": (.34, .32, .31), "warm": (.95, .91, .84)}
VERTEX_COLOURED = {"marble"}
MATERIALS = {}
BASE_CHECKS = []
CLEARANCE_CHECKS = []
TREES = []
LAMPS = []   # (u, v, h) of the forecourt's lamp markers
STATUE_MARKERS = []   # (name, u, v, h, (fu, fv)): where the game stands a ring-fenced statue (tools/assets/statues), front toward (fu, fv)


class Batch:
    """One mesh per material, with repeated details baked together rather than thousands of nodes."""
    def __init__(self, name):
        self.name = name
        self.parts = defaultdict(lambda: ([], [], []))
        self.objects = []

    def mesh(self, vertices, faces, material):
        material, _, tint = material.partition(":")
        verts, polys, tints = self.parts[material]
        start = len(verts)
        verts.extend(xyz(p) for p in vertices)
        polys.extend(tuple(start + i for i in f) for f in faces)
        tints.extend([TINTS[tint]] * len(faces))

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
                  [(2,1,0),(3,4,5),(1,4,3,0),(2,5,4,1),(0,3,5,2)], material)   # outward: the front, at v, faces +v

    def finish(self):
        collection = bpy.data.collections.new(self.name)
        bpy.context.scene.collection.children.link(collection)
        for material, (vertices, faces, tints) in self.parts.items():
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
            if material in VERTEX_COLOURED:
                finish = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
                for poly in mesh.polygons:
                    for loop in poly.loop_indices:
                        finish.data[loop].color = (*tints[poly.index], 1)
            mesh.update()
            obj = bpy.data.objects.new(mesh.name, mesh)
            collection.objects.link(obj)
            self.objects.append(obj)
        return sum(len(f)-2 for _, faces, _ in self.parts.values() for f in faces)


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

    def surround(self, r, t):
        """The memorial's paved surround, r m out at t degrees (polar): the unlowered ground, held flat inside 29.5 m where the
        pools' carve dips it, 0.1 m up."""
        a = math.radians(t); r = max(r, 29.5)
        return self.terrain(MU + r * math.cos(a), MV + r * math.sin(a)) + .1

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


# The east front is authored to its old 20.2 m and stretched upright about its floor: its parapet then meets the EA LiDAR's
# 30.2-30.5 m AOD over the 6.35 m forecourt, the published 24 m (Wikipedia), the bays keeping their 4.15 m pitch.
PALACE_FLOOR, PALACE_STRETCH = 5.85, (30.35 - 5.85) / (26.075 - 5.85)


def stretch(batch, floor, k):
    for verts, _, _ in batch.parts.values():
        verts[:] = [(x, y, floor + (z - floor) * k) for x, y, z in verts]


def palace(batch, data):
    floor = PALACE_FLOOR
    # Keep the actual rear footprint as a quieter complete volume, behind the detailed east front.
    ring = [(u,min(v,-2)) for u,v in (site(*p) for p in data.palace["footprint"])]
    vertices = [(u,v,min(floor-1,data.palace["base_h"])) for u,v in ring] + [(u,v,24.6) for u,v in ring]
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
            batch.box((u,-.605,z),(w,.21,h),"glass" if (i%4) else "glasslight")   # its face meets the mullions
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
        batch.box(at(0,-size*.12,size*.4+.01),(size*.68,size*.3,size*.8),material,math.atan2(-fu,fv))   # 1 cm up: no coplanar base


def polar(r, t, h):
    """A point r m from the memorial's centre, t degrees from +u toward +v (90 = east, down The Mall)."""
    a = math.radians(t)
    return (MU + r * math.cos(a), MV + r * math.sin(a), h)


def sweep(batch, profile, t0, t1, segs, material, caps=None):
    """A solid turned about the memorial's axis from t0 to t1 degrees. profile(t) is the closed (r, h) outline at angle t,
    counter-clockwise with r to the right and the same number of points at every t. caps: index tuples splitting the outline
    into convex pieces for the two end faces (default: the outline itself); a full turn has none."""
    full = t1 - t0 >= 360
    rows = segs if full else segs + 1
    rings = [[polar(r, t, h) for r, h in profile(t)] for t in (t0 + (t1 - t0) * j / segs for j in range(rows))]
    n = len(rings[0])
    assert all(len(ring) == n for ring in rings)
    faces = [(j * n + i, (j + 1) % rows * n + i, (j + 1) % rows * n + (i + 1) % n, j * n + (i + 1) % n)
             for j in range(segs) for i in range(n)]
    if not full:
        pieces = caps or [tuple(range(n))]
        faces += pieces + [tuple(segs * n + i for i in reversed(piece)) for piece in pieces]
    batch.mesh([p for ring in rings for p in ring], faces, material)


def plinth(name):
    """The statue's mounting height above the road, from its recipe (tools/assets/statues/<name>/recipe.json)."""
    return json.loads((STATUES / name / "recipe.json").read_text())["plinth_m"]


# The memorial's plan, from OSM and the EA LiDAR (docs/superpowers/plans/2026-12-07-palace-group.md): the podium to 16 m at 7.6 m AOD,
# crescent pools from 16 to 26 m (water 5.4 m) either side, a flight of steps east and west between them, the stepped pylon with the
# four seated groups, the gilt upper stage and Victory, and the four lion groups at the pools' ends flanking the flights.
POOLS = [(-66, 66), (114, 246)]    # OSM 374945232 (south-east) and 374945230 (north-west), degrees from +u toward +v
FLIGHTS = [(66, 114), (246, 294)]  # the east and west steps between them
PLATFORM_H, WATER_H = 7.6, 5.4
POOL_IN, POOL_OUT, WALL_OUT = 16.0, 26.0, 26.6
LIONS = [(60, 1), (120, 1), (240, -1), (300, -1)]   # pedestal bearing, facing +v (The Mall) or -v (the Palace)
LION_R = 22.5


def memorial(batch, data):
    floor = data.memorial_base   # the pools' carved bed, the lowest ground inside the outer wall (Core PalaceSite.MemorialBase)
    plat = PLATFORM_H
    batch.cylinder((MU,MV,floor),POOL_IN,plat-floor,"marble",sides=72)   # the podium, its side the pools' inner retaining wall
    # The pylon on its two granite steps; the main block, the upper stage and the drum Victory's globe stands on.
    for (w,z0,z1,mat) in [(16,plat-.05,7.95,"marble:granite"),(14,7.9,8.3,"marble:granite"),(9,8.25,17.4,"marble"),
                          (10,17.35,17.9,"marble:warm"),(6.4,17.85,21.0,"marble"),(7.2,20.95,21.35,"marble:warm")]:
        batch.box((MU,MV,(z0+z1)/2),(w,w,z1-z0),mat)
    victory_h = ROAD_H + plinth("victory")
    batch.cylinder((MU,MV,21.3),1.6,victory_h-.5-21.3,"marble",top=1.25,sides=16)
    batch.cylinder((MU,MV,victory_h-.55),1.35,.55,"gold",top=1.1,sides=16)
    STATUE_MARKERS.append(("victory",MU,MV,victory_h,(0,1)))
    # Queen Victoria enthroned on the east face, looking down The Mall, before a shadowed niche under a pediment.
    queen_h = ROAD_H + plinth("queen-victoria")
    # Her group is 5.0 x 3.3 m (the statue's bounds): its back 1.67 m behind her pivot, which stands 1.72 m out from the pylon.
    batch.box((MU,MV+4.4+1.8,(8.27+queen_h-.35)/2),(5.3,3.6,queen_h-.35-8.27),"marble")
    batch.box((MU,MV+4.3+1.95,queen_h-.2),(5.7,3.9,.4),"marble:warm")
    batch.box((MU,MV+4.52,15.4),(4.4,.06,4.6),"marble:shadow")
    batch.pediment(MU,MV+5.05,17.88,6.2,1.3,.65,"marble:warm")
    STATUE_MARKERS.append(("queen-victoria",MU,MV+4.5+1.72,queen_h,(0,1)))
    # Motherhood toward the Palace, Justice toward Green Park, Truth toward St James's Park: seated marble groups on pedestals.
    for fu,fv in ((0,-1),(-1,0),(1,0)):
        batch.box((MU+fu*5.95,MV+fv*5.95,(8.27+11.6)/2),(5.0 if fv else 3.1,3.1 if fv else 5.0,11.6-8.27),"marble")
        robed_figure(batch,(MU+fu*5.6,MV+fv*5.6,11.6-.02),3.8,"marble",True,(fu,fv))
    # Courage and Constancy, gilt, seated at the foot of Victory's drum.
    for du in (-2.6,2.6):
        robed_figure(batch,(MU+du,MV,21.33),2.6,"gold",True)
    if BLOCKOUT:
        return
    # The pools: the podium's granite parapet along them, the water, the outer wall 0.35 m above the paved surround (furniture()).
    parapet = lambda t: [(15.3,plat-.1),(16.08,plat-.1),(16.08,8.5),(16.18,8.5),(16.18,8.68),(15.2,8.68),(15.2,8.5),(15.3,8.5)]
    for t0,t1 in POOLS:
        segs = int((t1-t0)/3)
        sweep(batch,parapet,t0,t1,segs,"marble:granite",caps=[(0,1,2,7),(7,2,3,4,5,6)])
        sweep(batch,lambda t: [(POOL_OUT,floor-.05),(WALL_OUT,floor-.05),(WALL_OUT,data.surround(WALL_OUT,t)+.35),
                               (POOL_OUT,data.surround(WALL_OUT,t)+.35)],t0,t1,segs,"marble:granite")
        verts = [polar(r,t0+(t1-t0)*j/segs,WATER_H) for j in range(segs+1) for r in (POOL_IN,POOL_OUT)]
        batch.mesh(verts,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(segs)],"water")
    # The flights: eleven granite steps from the podium's edge to the surround, a stepped solid down to the floor at each end.
    n = 11
    rs = [POOL_IN-.1+(WALL_OUT-POOL_IN+.1)*k/n for k in range(n+1)]
    for t0,t1 in FLIGHTS:
        low = max(data.surround(WALL_OUT,t0+(t1-t0)*j/16) for j in range(17))+.12
        zs = [plat-(plat-low)*(k+1)/n for k in range(n)]
        outline = [(r,floor-.05) for r in rs] + [p for k in range(n-1,-1,-1) for p in ((rs[k+1],zs[k]),(rs[k],zs[k]))]
        at = {p:i for i,p in enumerate(outline)}
        caps = [(at[rs[k],zs[k]],k,k+1,at[rs[k+1],zs[k+1]]) if k < n-1 else (at[rs[k],zs[k]],k,k+1,at[rs[k+1],zs[k]])
                for k in range(n)]
        caps += [(at[rs[k],zs[k]],at[rs[k+1],zs[k+1]],at[rs[k+1],zs[k]]) for k in range(n-1)]
        sweep(batch,lambda t: outline,t0,t1,16,"marble:granite",caps=caps)
    # The fountain groups in the pools' far ends: Art and Science (north-west), Naval and Military Power (south-east), bronze on granite.
    for t,(fu,fv) in ((180,(-1,0)),(0,(1,0))):
        sweep(batch,lambda _: [(POOL_IN-.05,floor-.05),(19.7,floor-.05),(19.7,WATER_H+.45),(POOL_IN-.05,WATER_H+.45)],
              t-7,t+7,6,"marble:granite")
        u,v,_ = polar(17.7,t,0)
        robed_figure(batch,(u,v,WATER_H+.43),2.6,"bronze",False,(fu,fv))
        for side in (-1,1):
            a,b,_ = polar(18.2,t+side*4.2,0)
            batch.ellipsoid((a,b,WATER_H+.75),(.75,.75,.4),"bronze",True)
            batch.ellipsoid((a+fu*.45,b+fv*.45,WATER_H+1.25),(.32,.32,.42),"bronze")
    # The lion groups' pedestals at the pools' ends, in the water beside each flight (the groups are statues: Statue_ markers).
    lion_h = ROAD_H + plinth("memorial-lion")
    for t,fv in LIONS:
        u,v,_ = polar(LION_R,t,0)
        batch.box((u,v,(floor-.05+WATER_H+.6)/2),(3.3,3.6,WATER_H+.6-floor+.05),"marble:granite")
        batch.box((u,v,(WATER_H+.58+lion_h-.35)/2),(2.9,3.2,lion_h-.35-WATER_H-.58),"marble")
        batch.box((u,v,lion_h-.19),(3.2,3.5,.38),"marble:warm")
        body = lion_h-.35-WATER_H-.58   # the sunk panel on its outer face: half the body's height, a tenth above its middle
        batch.box((u+.0,v+fv*1.61,(WATER_H+.58+lion_h-.35)/2+.1*body),(1.8,.05,.5*body),"marble:shadow")
        STATUE_MARKERS.append(("memorial-lion",u,v,lion_h,(0,fv)))


def crown(batch, u, v, z, size=.45):
    batch.cylinder((u,v,z),size*.6,size*.22,"gold",sides=8)
    for i in range(5):
        a = i*math.tau/5
        batch.beam((u+math.cos(a)*size*.6,v+math.sin(a)*size*.6,z+size*.2),
                   (u+math.cos(a)*size*.25,v+math.sin(a)*size*.25,z+size*.8),size*.13,"gold")
    batch.ellipsoid((u,v,z+size*.8),(size*.24,size*.24,size*.18),"gold")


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
        end = min(u-a,b-u)
        if end < .7:
            continue   # inside the pier's shaft
        h=base(u)
        arch = .7*math.sin((u-a)/width*math.pi) if royal else 0
        top = h+3.7+arch
        foot = h+.01 if end > .97 else base(a if u-a < b-u else b)+.41   # on the pier's plinth beside it; 1 cm clear of shared faces
        batch.box((u,v,(foot+top)/2),(.055,.065,top-foot),"iron")
        batch.cylinder((u,v,top),.095,.27,"gold",top=0,sides=5)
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
        batch.mesh([(c-.5,v+.18,h+3.1),(c+.5,v+.18,h+3.1),(c+.45,v+.18,h+2.4),
                    (c,v+.18,h+1.85),(c-.45,v+.18,h+2.4)],[(4,3,2,1,0)],"iron")
        batch.box((c,v+.2,h+2.65),(.06,.05,.85),"gold")
        batch.box((c,v+.2,h+2.65),(.85,.05,.06),"gold")
        for du,dz in ((-.23,.22),(.23,.22),(-.23,-.2),(.23,-.2)):
            batch.ellipsoid((c+du,v+.23,h+2.65+dz),(.12,.06,.16),"gold")
        for side in (-1,1):
            batch.ellipsoid((c+side*.8,v+.12,h+2.5),(.2,.1,.48),"gold")
            batch.ellipsoid((c+side*.72,v+.12,h+2.95),(.2,.1,.22),"gold")
            batch.beam((c+side*.75,v+.1,h+2.5),(c+side*.42,v+.12,h+2.75),.1,"gold")
        crown(batch,c,v,h+4.43,.55)   # clear of the middle bar's tip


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
    # A marker, not a mesh: the game plants the shared London plane (tools/assets/trees.py) here, so the avenue matches every
    # other tree and sways from the root with it. Exported as an empty scaled to the tree's height.
    TREES.append((u,v,data.height(u,v),height))


def mall_half_width(distance):
    """Keep the wider surface and authored kerbs in step with Core.World.NearbySite.MallWidth."""
    t = max(0, min(1, (distance - 18) / (72 - 18)))
    return 4.5 + 4.5 * t * t * (3 - 2 * t)


def road_pieces(data, base_id):
    """The pieces of a road, in order: base_id, base_id~2, ... by numeric suffix (as Core's GraphEdge.BaseOffsetM)."""
    pieces=[e for e in data.graph["edges"] if e["id"]==base_id or e["id"].startswith(base_id+"~")]
    return sorted(pieces,key=lambda e:int(e["id"].partition("~")[2] or 1))


def road_edges(batch, data, edge_id, start, end):
    """Kerbs and paving along a road from start to end metres of the base road, across all its pieces."""
    half=road_pieces(data,edge_id)[0]["widthM"]/2; distance=0; next_drain=35
    segments=[(a,b) for edge in road_pieces(data,edge_id) for a,b in zip(edge["points"],edge["points"][1:])]
    for a,b in segments:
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


# The forecourt railings, OSM 153405712 in the east-front frame: the front line 39 m out with the three gates, and the returns
# round the wings' corners to the grounds' boundaries.
FRONT_V = 39.0
FRONT = [(-72.7,-50,False),(-50,-42,True),(-42,-7,False),(-7,7,True),(7,42,False),(42,50,True),(50,71.6,False)]
RAIL_NORTH = [(-72.7,39.0),(-72.7,32.6),(-76.3,30.8),(-78.0,29.5),(-80.1,27.8),(-81.3,26.5),(-83.5,23.3),(-84.5,21.9),(-86.0,18.1),
              (-86.5,15.3),(-86.6,12.7),(-86.6,11.2),(-92.4,11.2),(-93.1,-21.6)]
RAIL_SOUTH = [(71.6,39.0),(71.3,32.9),(73.6,32.6),(76.1,31.6),(79.9,28.4),(81.8,26.6),(83.6,24.0),(85.8,19.4),(86.6,14.3),
              (91.5,14.3),(91.3,9.9),(91.2,1.8),(90.7,-21.7)]
SENTRIES = [(-13.5,5.0),(13.5,5.0)]   # the two guard posts before the centre of the east front
# Canada Gate (Green Park; WGS84 51.50253 N 0.14135 W, (-92.7, 96.9) here), its screen along the park's boundary facing the Memorial;
# the Australia Gate's two pedestrian gates either side of Spur Road, between OSM's piers (374947926/923, 374947921/922). The ridden
# Spur Road (v 104.2 here) runs 6.6 m north of the middle between OSM's inner piers, so the north gate stands 2.05 m north of its
# survey (OSM 106.15-112.25), its pier off the carriageway and out of the lane.
CANADA = ((-93.5,86.0),(-93.5,108.0))
AUSTRALIA = [((91.6,82.9),(91.6,89.15)),((91.1,108.2),(91.25,114.3))]
# The Memorial Gardens' flower beds, OSM leisure=garden 374951657-663 (south-east) and 1173052793-799 (north-west), planted red.
GARDEN_BEDS = [
    [(21.2,169.4),(21.2,171.4),(26.1,169.8),(33.2,166.8),(39.8,163.2),(46.3,158.6),(51.8,153.7),(54.2,156.5),(48.5,161.5),(41.7,166.0),
     (34.3,170.1),(27.1,173.3),(21.0,175.7),(17.6,176.1),(17.4,169.6)],
    [(71.7,114.5),(78.9,114.6),(76.5,122.4),(73.8,128.7),(70.6,136.0),(67.1,141.5),(63.5,146.7),(59.3,151.6),(56.2,148.9),(60.9,143.6),
     (65.5,136.9),(69.2,130.1),(72.1,123.1),(74.0,117.9),(71.7,117.9)],
    [(66.8,117.8),(62.5,117.8),(60.7,119.8),(58.7,121.2),(57.2,122.1),(55.9,122.6),(53.3,127.9),(50.6,132.2),(47.7,136.1),(45.2,138.8),
     (42.5,136.2),(46.4,131.5),(49.3,127.2),(51.4,123.4),(52.3,120.6),(55.8,118.9),(58.3,116.8),(60.5,114.3),(66.9,114.4)],
    [(17.3,164.1),(17.1,157.9),(19.3,156.0),(21.0,153.9),(22.0,152.0),(22.8,149.9),(26.2,148.6),(31.5,145.3),(35.9,142.3),(39.5,139.6),
     (41.9,142.3),(37.1,146.1),(31.9,149.6),(28.6,151.4),(26.3,152.7),(24.7,155.6),(22.9,157.8),(21.2,159.2),(21.2,163.8)],
    [(36.8,152.7),(40.2,153.7),(39.5,156.9),(31.4,161.7),(28.1,160.7),(28.6,157.5)],
    [(55.7,134.1),(56.4,137.4),(59.6,136.8),(64.8,127.9),(63.3,124.9),(60.0,126.2)],
    [(43.0,147.9),(46.7,144.5),(50.6,140.5),(54.1,140.6),(53.9,144.2),(50.5,148.0),(46.3,151.6),(43.0,151.1)],
    [(-80.9,115.3),(-76.6,126.4),(-72.0,136.5),(-67.2,144.0),(-60.4,152.1),(-57.8,149.7),(-64.6,141.3),(-68.9,134.5),(-75.8,119.0),
     (-73.9,118.8),(-73.8,115.4)],
    [(-68.5,118.9),(-63.2,118.9),(-61.3,121.0),(-58.7,123.0),(-56.9,123.5),(-54.2,128.8),(-50.8,134.2),(-46.4,139.3),(-43.8,136.8),
     (-50.2,128.9),(-53.0,123.4),(-54.7,120.5),(-57.4,119.5),(-60.1,117.3),(-61.7,115.4),(-68.4,115.5)],
    [(-22.4,164.6),(-19.0,164.6),(-19.0,158.0),(-22.1,155.7),(-23.8,152.9),(-24.2,150.6),(-32.6,146.5),(-40.5,140.1),(-43.0,142.9),
     (-39.3,146.1),(-36.1,148.3),(-31.1,151.3),(-27.0,153.5),(-26.3,155.2),(-25.3,156.8),(-24.2,158.4),(-22.6,159.7)],
    [(-55.6,156.7),(-53.0,154.0),(-44.9,161.2),(-39.5,164.2),(-29.7,169.1),(-22.8,171.7),(-22.5,170.1),(-19.0,169.5),(-18.6,176.9),
     (-30.2,172.7),(-38.5,168.9),(-45.4,164.9),(-49.4,161.8)],
    [(-40.9,157.1),(-41.6,153.7),(-38.5,152.8),(-30.4,157.7),(-29.7,161.0),(-32.7,162.1)],
    [(-66.0,129.5),(-65.1,126.0),(-61.9,126.7),(-56.9,134.8),(-57.9,138.0),(-61.0,137.6)],
    [(-51.9,140.7),(-48.4,144.3),(-44.2,148.1),(-44.3,151.5),(-47.9,151.5),(-51.8,148.2),(-55.4,144.0),(-55.1,140.8)],
]


def triangulate(poly):
    """Ear clipping of a simple polygon [(u, v)], either winding: triangles as index triples, counter-clockwise."""
    area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
    idx = list(range(len(poly))) if area > 0 else list(range(len(poly)))[::-1]
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    out = []
    while len(idx) > 3:
        for k in range(len(idx)):
            i,j,l = idx[k-1],idx[k],idx[(k+1)%len(idx)]
            a,b,c = poly[i],poly[j],poly[l]
            if cross(a,b,c) <= 1e-9:
                continue
            if any(cross(a,b,poly[m]) >= 0 and cross(b,c,poly[m]) >= 0 and cross(c,a,poly[m]) >= 0 for m in idx if m not in (i,j,l)):
                continue
            out.append((i,j,l)); idx.pop(k)
            break
        else:
            raise ValueError("polygon is not simple")
    return out + [tuple(idx)]


def inside(poly, u, v):
    hit = False
    for (au,av),(bu,bv) in zip(poly,poly[1:]+poly[:1]):
        if (av > v) != (bv > v) and u < au+(v-av)*(bu-au)/(bv-av):
            hit = not hit
    return hit


def garden_bed(batch, data, poly, k):
    """A bed of red geraniums: the planted top 0.26 m up, soil sides down into the lawn, flower heads scattered over it."""
    top = [(u,v,data.height(u,v)+.26) for u,v in poly]
    batch.mesh(top,triangulate(poly),"red")   # flat between OSM's vertices: the flower heads follow it (surface)
    n = len(poly)
    ccw = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1])) > 0
    for i in range(n):
        j = (i+1)%n
        (au,av,ah),(bu,bv,bh) = top[i],top[j]
        quad = [(au,av,ah),(bu,bv,bh),(bu,bv,data.height(bu,bv)-.08),(au,av,data.height(au,av)-.08)]
        batch.mesh(quad,[(3,2,1,0)] if ccw else [(0,1,2,3)],"soil")
    tris = triangulate(poly)
    def surface(u, v):
        for i,j,l in tris:
            (au,av),(bu,bv),(cu,cv) = poly[i],poly[j],poly[l]
            d = (bv-cv)*(au-cu)+(cu-bu)*(av-cv)
            wa = ((bv-cv)*(u-cu)+(cu-bu)*(v-cv))/d; wb = ((cv-av)*(u-cu)+(au-cu)*(v-cv))/d
            if min(wa,wb,1-wa-wb) >= 0:
                return wa*top[i][2]+wb*top[j][2]+(1-wa-wb)*top[l][2]
        return data.height(u,v)+.26
    rng = random.Random(500+k)
    placed = []
    us, vs = [u for u,_ in poly], [v for _,v in poly]
    for _ in range(int(abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1])))/2/2.5)):   # one try per 2.5 m2
        u, v = rng.uniform(min(us),max(us)), rng.uniform(min(vs),max(vs))
        if inside(poly,u,v) and min(math.hypot(u-a,v-b) for a,b in poly+placed) > .6:
            placed.append((u,v))
            batch.ellipsoid((u,v,surface(u,v)+.02),(.42,.42,.13),"flowerlight")


def railing(batch, pts, data, h=3.2):
    """Black railings with gilt spear tips along a polyline (u, v): bars every 0.45 m, three rails."""
    for (au,av),(bu,bv) in zip(pts,pts[1:]):
        length = math.hypot(bu-au,bv-av)
        yaw = math.atan2(bv-av,bu-au)
        k = max(1,round(length/.45))
        for i in range(k):
            u,v = au+(bu-au)*i/k,av+(bv-av)*i/k
            g = data.height(u,v)+.055
            batch.box((u,v,g+h/2+.005),(.065,.055,h-.01),"iron",yaw)
            batch.cylinder((u,v,g+h),.095,.27,"gold",top=0,sides=5)
        for z in (.35,1.5,h-.45):
            batch.beam((au,av,data.height(au,av)+.055+z),(bu,bv,data.height(bu,bv)+.055+z),.11,"iron")


def gilt_screen(batch, a, b, data, h, arch=0.0):
    """Gilded wrought-iron gates between a and b (u, v): bars every 0.3 m under an arched top rail, a crest at the middle."""
    (au,av),(bu,bv) = a,b
    yaw = math.atan2(bv-av,bu-au)
    k = max(2,round(math.hypot(bu-au,bv-av)/.3))
    def at(t):
        u,v = au+(bu-au)*t,av+(bv-av)*t
        return u,v,data.height(u,v)
    for i in range(1,k):
        u,v,g = at(i/k); top = h+arch*math.sin(i/k*math.pi)
        batch.box((u,v,g+top/2),(.05,.05,top),"gold",yaw)
    for z in (.3,1.3):
        p,q = at(0),at(1)
        batch.beam((p[0],p[1],p[2]+z),(q[0],q[1],q[2]+z),.08,"gold")
    for j in range(12):
        p,q = at(j/12),at((j+1)/12)
        batch.beam((p[0],p[1],p[2]+h+arch*math.sin(j/12*math.pi)),(q[0],q[1],q[2]+h+arch*math.sin((j+1)/12*math.pi)),.1,"gold")
    u,v,g = at(.5)
    batch.ellipsoid((u,v,g+h*.55),(.4,.4,.55),"gold",True)


def stone_pier(batch, u, v, w, h, data, finial=True):
    """A Portland stone gate pier w m square and h m tall, with a cornice and a gilt crown."""
    g = data.height(u,v)
    BASE_CHECKS.append(("gatepier",u,v,g+.055 if abs(u)<=74 and 0<=v<=50 else g))
    r = (w+.35)/2   # the cornice's half-width: the whole pier off every carriageway
    CLEARANCE_CHECKS.extend(("gatepier",u+du,v+dv) for du in (-r,r) for dv in (-r,r))
    batch.box((u,v,g+h/2-.02),(w,w,h),"stone")
    batch.box((u,v,g+h+.15),(w+.35,w+.35,.34),"trim")
    if finial:
        batch.ellipsoid((u,v,g+h+.6),(w*.28,w*.28,w*.25),"stone")
        crown(batch,u,v,g+h+.6+w*.23,w*.25)


def sentry_box(batch, u, v, data):
    """A guardsman's sentry box: dark painted timber on a plinth, a gabled roof and gilt finial, open toward The Mall (+v)."""
    g = data.height(u,v)+.055
    BASE_CHECKS.append(("sentry",u,v,g))
    batch.box((u,v,g+.06),(1.4,1.4,.12),"iron")
    for du in (-.6,.6):
        batch.box((u+du,v,g+1.4),(.12,1.25,2.6),"iron")
    batch.box((u,v-.57,g+1.4),(1.2,.12,2.6),"iron")
    batch.box((u,v-.49,g+1.4),(1.05,.05,2.4),"recess")
    batch.box((u,v,g+2.78),(1.5,1.45,.2),"iron")
    batch.pediment(u,v+.72,g+2.86,1.55,.62,1.45,"iron")
    batch.cylinder((u,v,g+3.46),.08,.3,"gold",top=0,sides=6)


def canada_gate(batch, data):
    """Canada Gate: a five-portal gilded screen between two massive Portland pillars topped with statuary; four inner iron columns
    crowned by lanterns."""
    (u0,v0),(_,v1) = CANADA
    for v in (v0+1.1,v1-1.1):
        stone_pier(batch,u0,v,2.2,5.6,data,finial=False)
        g = data.height(u0,v)
        batch.box((u0,v,g+6.45),(1.7,1.7,.7),"stone")
        robed_figure(batch,(u0,v,g+6.79),2.2,"gold",False,(1,0))
        batch.ellipsoid((u0+1.12,v,g+3.6),(.06,.55,.7),"gold",True)
    widths = [3.0,3.5,5.0,3.5,3.0]
    scale = (v1-v0-4.4)/sum(widths)
    edges = [v0+2.2+scale*sum(widths[:i]) for i in range(6)]
    for i in range(5):
        tall = i == 2
        gilt_screen(batch,(u0,edges[i]+.25),(u0,edges[i+1]-.25),data,3.9 if tall else 3.2,.9 if tall else .4)
    for v in edges[1:5]:
        g = data.height(u0,v)
        batch.cylinder((u0,v,g-.05),.3,4.6,"iron",top=.22,sides=8)
        batch.box((u0,v,g+4.85),(.42,.42,.55),"glasslight")
        batch.cylinder((u0,v,g+5.1),.3,.3,"gold",top=.05,sides=8)


def australia_gate(batch, data):
    """The Australia Gate's two pedestrian gates on Spur Road's pavements: Portland piers on OSM's footprints, gilded gates between."""
    for (au,av),(bu,bv) in AUSTRALIA:
        for u,v in ((au,av),(bu,bv)):
            stone_pier(batch,u,v,2.2,3.4,data)
        gilt_screen(batch,(au,av+1.15),(bu,bv-1.15),data,2.6,.35)


def memorial_surround(batch, data):
    """The memorial's paved surround, from the pools' outer wall and the flights (memorial()) to its kerb before the roundabout
    (Core PalaceSite.MemorialM), on the unlowered ground: inside Core's 30 m ground clamp it covers the lowered terrain."""
    rings, segs = (WALL_OUT,27.6,29.5,31.5,33.5,35.5,MEMORIAL_M), 144
    angles = [j*360/segs for j in range(segs)]
    n = len(rings)
    for k,mat in enumerate(("paving","pavinglight")):
        batch.mesh([polar(r,t,data.surround(r,t)) for t in angles for r in rings],
                   [(j*n+i,j*n+i+1,(j+1)%segs*n+i+1,(j+1)%segs*n+i) for j in range(segs) for i in range(n-1) if (i+j//4)%2==k],mat)
    # The kerb: a granite face from the surround's edge 0.4 m into the roundabout's ground.
    batch.mesh([p for t in angles for p in (polar(MEMORIAL_M,t,data.surround(MEMORIAL_M,t)),polar(MEMORIAL_M,t,data.surround(MEMORIAL_M,t)-.5))],
               [(2*j,2*j+1,2*k+1,2*k) for j in range(segs) for k in [(j+1)%segs]],"trim")


def furniture(batch, data):
    ground_patch(batch,data,(-74,0,74,50),lambda u,v:True,"paving",forecourt=True)
    memorial_surround(batch,data)
    road_edges(batch,data,"the-mall",0,300)
    road_edges(batch,data,"constitution-hill",490,684)
    if BLOCKOUT:
        return
    # The forecourt railings on OSM's line, the three gilded gates in the front, the returns round the wings; two sentry boxes.
    for a,b,royal in FRONT:
        gate(batch,a,b,FRONT_V,data,royal=royal)
    for u in sorted({x for a,b,_ in FRONT for x in (a,b)}):
        pier(batch,u,FRONT_V,data.height(u,FRONT_V)+.055)
    railing(batch,RAIL_NORTH,data)
    railing(batch,RAIL_SOUTH,data)
    for u,v in SENTRIES:
        sentry_box(batch,u,v,data)
    canada_gate(batch,data)
    australia_gate(batch,data)
    # The forecourt's lamps are markers: the game stands The Mall's ship-topped standard (tools/assets/mall_lamp.py) on each, its front
    # (+Y) to the road. Along The Mall itself the game's own placement runs them on at one pitch (SceneryBuilder.Furniture).
    for u in (-61,-31,31,61):
        LAMPS.append((u,48,data.height(u,48)+.055))
    checked=[]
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
    # The Memorial Gardens' beds, on OSM's outlines.
    for k,poly in enumerate(GARDEN_BEDS):
        garden_bed(batch,data,poly,k)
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
    assert all(data.clear(u,v,.3) for u,v in checked), "authored tree intersects a road"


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
                                  export_yup=True,export_apply=True,export_vertex_color="NAME",export_vertex_color_name="Finish",
                                  export_copyright="OpenBike original geometry, MIT; OSM/EA layout attribution in SOURCES.md")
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
    assert data.clear(MU,MV,.3), "memorial centre is on a generated carriageway"
    batches=[Batch("buckingham-palace"),Batch("victoria-memorial"),Batch("palace-furniture")]
    palace(batches[0],data); stretch(batches[0],PALACE_FLOOR,PALACE_STRETCH)
    memorial(batches[1],data); furniture(batches[2],data)
    errors=[f"{kind} base {u:.1f},{v:.1f}: {h-data.height(u,v)-(.055 if abs(u)<=74 and 0<=v<=50 else 0):.2f} m"
            for kind,u,v,h in BASE_CHECKS if abs(h-data.height(u,v)-(.055 if abs(u)<=74 and 0<=v<=50 else 0))>.08]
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
        for i,(u,v,h,height) in enumerate(TREES):
            marker=bpy.data.objects.new(f"Tree_{i:02}",None)
            marker.location=xyz((u,v,h))
            marker.rotation_euler=(0,0,i*2.39996)
            marker.scale=(height,)*3
            bpy.data.collections['palace-furniture'].objects.link(marker)
            batches[2].objects.append(marker)
        # The ring-fenced statues (tools/assets/statues): their front (glTF +Z, Blender -Y) toward the marker's facing.
        for i,(name,u,v,h,(fu,fv)) in enumerate(STATUE_MARKERS):
            marker=bpy.data.objects.new(f"Statue_{name}_{i:02}",None)
            marker.location=xyz((u,v,h))
            dx,dy,_=xyz((fu,fv,0))
            marker.rotation_euler=(0,0,math.atan2(dx,-dy))
            bpy.data.collections['victoria-memorial'].objects.link(marker)
            batches[1].objects.append(marker)
        for i,(u,v,h) in enumerate(LAMPS):
            marker=bpy.data.objects.new(f"Lamp_{i:02}",None)
            marker.location=xyz((u,v,h))
            marker.rotation_euler=(0,0,math.atan2(UN,UE))   # +Y along +v, toward the road beyond the forecourt
            bpy.data.collections['palace-furniture'].objects.link(marker)
            batches[2].objects.append(marker)
    assert stats['buckingham-palace']<30000,stats
    assert stats['victoria-memorial']<25000,stats
    # shortcut: scene includes ground and the whole avenue, rebalance individual meshes if the total or measured frame time grows.
    assert sum(stats.values())<100000 and stats['palace-furniture']<70000,stats
    save_and_export(batches,stats)


if __name__=="__main__":
    main()
