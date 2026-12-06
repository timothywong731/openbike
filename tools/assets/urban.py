"""Build the London kit with Blender 4.2 in a separate background process.

blender --background --factory-startup --python-exit-code 1 --python tools/assets/urban.py
Metres, +X along the rail, Blender +Y toward the street (glTF -Z).
"""
import json
import math
import random
import struct
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "game/assets/models/urban"
SOURCE = ROOT / "content/urban/london-urban.blend"
PALETTE = {
    "iron": "30363e", "edge": "51565d", "ink": "22272d", "antique": "a28b52",
    "wood": "88644a", "wood-warm": "9e7856", "wood-dark": "75553d", "warm-glass": "e1bd82",
    "white": "e5ded2", "ceremonial-blue": "294369", "blue": "2463a5", "yellow": "eac536",
    "kiosk-red": "b82424", "kiosk-edge": "d43e32", "kiosk-shadow": "7f2426",
    "window": "4d6876", "window-light": "6b8996", "window-dark": "3b515c",
    "green": "59ca71", "green-off": "2b4237", "red": "dc4734", "red-off": "52302f", "amber-off": "584631",
    "cabinet": "6a7470", "galvanised": "94968c", "stone": "bdb4a5", "stone-light": "cec5b5",
    "stone-dark": "a99e8e", "slab": "beb8ad", "tactile": "c79971", "tactile-light": "d2a27a",
    "bark-shade": "574935", "bark": "75644c", "bark-light": "9a8b6c", "bark-mask": "847d64",
    "leaf-shade": "45632d", "leaf-core": "5d8034", "leaf-green": "799e3c", "leaf-sun": "98b948",
    "leaf-tip": "adc64b",
}
MATERIALS = {}


def linear(value):
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


COLORS = {name: tuple(linear(int(hexcode[i:i+2], 16) / 255) for i in (0, 2, 4))
          for name, hexcode in PALETTE.items()}


class KitMesh:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.finishes = []
        self.rng = random.Random(731)

    def add(self, verts, faces, color, sheen=False):
        base = len(self.verts)
        self.verts.extend(verts)
        self.faces.extend(tuple(base + i for i in face) for face in faces)
        colors = [color] * len(faces) if isinstance(color, str) else color
        self.finishes.extend((c, sheen) for c in colors)

    def profile(self, rings, color, sheen=False):
        # Rings are anticlockwise when seen from above.
        count = len(rings[0])
        end = count * (len(rings) - 1)
        faces = [tuple(reversed(range(count)))]
        for start in range(0, end, count):
            faces.extend((start+i, start+(i+1)%count, start+count+(i+1)%count, start+count+i)
                         for i in range(count))
        faces.append(tuple(range(end, end+count)))
        self.add([p for ring in rings for p in ring], faces, color, sheen)

    def lathe(self, x, y, levels, color, sides=10, sheen=False):
        self.profile([[(x+r*math.cos(a*math.tau/sides), y+r*math.sin(a*math.tau/sides), z)
                       for a in range(sides)] for z, r in levels], color, sheen)

    def rectangular(self, x, y, levels, color, bevel=0, sheen=False):
        rings = []
        for z, w, d in levels:
            a, b = w/2, d/2
            corner = min(bevel, min(a, b)*.48)
            points = [(-a,-b),(a,-b),(a,b),(-a,b)]
            if corner:
                points = [(-a+corner,-b),(a-corner,-b),(a,-b+corner),(a,b-corner),
                          (a-corner,b),(-a+corner,b),(-a,b-corner),(-a,-b+corner)]
            rings.append([(x+u, y+v, z) for u, v in points])
        self.profile(rings, color, sheen)

    def box(self, x, y, z, w, d, h, color, bevel=0, sheen=False):
        self.rectangular(x, y, [(z,w,d),(z+h,w,d)], color, bevel, sheen)

    def beam(self, a, b, r, color, sides=6, tip=None):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = axis.cross(Vector((0,1,0)))
        if u.length_squared < .000001:
            u = axis.cross(Vector((1,0,0)))
        u.normalize()
        v = axis.cross(u)
        dirs = [u*math.cos(i*math.tau/sides)+v*math.sin(i*math.tau/sides) for i in range(sides)]
        self.profile([[tuple(p+d*rr) for d in dirs] for p, rr in ((a,r),(b,tip if tip else r))], color)

    def front(self, y, points, color, sheen=False):
        # x/z points in visual order, front-facing from Blender +Y.
        verts = [(x,y,z) for x,z in points]
        self.add(verts, [tuple(reversed(range(len(verts))))], color, sheen)

    def icon(self, x, y, z, scale, points, color):
        self.front(y, [(x-u*scale,z+v*scale) for u,v in reversed(points)], color)

    def finish(self, name, budget):
        assert self.verts and all(math.isfinite(x) for v in self.verts for x in v), name
        assert len(self.faces) == len(self.finishes), name
        assert abs(min(v[2] for v in self.verts)) < 1e-6, (name, "base is above ground")
        assert min(v[0] for v in self.verts) <= 0 <= max(v[0] for v in self.verts), name
        assert min(v[1] for v in self.verts) <= 0 <= max(v[1] for v in self.verts), name
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        assert not mesh.validate(), (name, "invalid mesh")
        mesh.update()
        mesh.calc_loop_triangles()
        assert all(t.area > 1e-10 for t in mesh.loop_triangles), (name, "degenerate triangle")
        assert 4 <= len(mesh.loop_triangles) <= budget, (name, len(mesh.loop_triangles), budget)
        mesh.materials.append(MATERIALS[False])
        if any(sheen for _, sheen in self.finishes):
            mesh.materials.append(MATERIALS[True])
        colors = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
        for face, (color, sheen) in zip(mesh.polygons, self.finishes):
            face.material_index = int(sheen)
            # Darken junctions with low-frequency vertex colour rather than painted sun shadows.
            for li in face.loop_indices:
                z = mesh.vertices[mesh.loops[li].vertex_index].co.z
                contact = .82 + .18 * min(1, z/.45)
                colors.data[li].color = (*(c*contact for c in COLORS[color]), 1)
        return bpy.data.objects.new(name, mesh)


def kerb(mesh, kind):
    if kind == "return":
        stops = [(-.5+.5*math.sin(a), -.5+.5*math.cos(a), .142, math.sin(a), math.cos(a))
                 for a in (0, math.pi/8, math.pi/4, 3*math.pi/8, math.pi/2)]
    else:
        stops = [(-.5,0,.142,0,1),(.5,0,.028 if kind == "dropped" else .142,0,1)]
    profile = [(-.095,0),(.095,0),(.095,-.016),(.080,0),(-.081,0),(-.095,-.014)]
    for i, (x, y, h, dx, dy) in enumerate(stops):
        # The first two cross-section points share a ground-height seam.
        section = [(x+offset*dx,y+offset*dy,0 if j < 2 else h+rise)
                   for j,(offset,rise) in enumerate(profile)]
        if i == 0:
            verts, faces, colors = list(section), [(5,4,3,2,1,0)], ["stone-dark"]
        else:
            size = len(profile)
            base = len(verts)-size
            verts.extend(section)
            faces.extend((base+j,base+(j+1)%size,base+size+(j+1)%size,base+size+j) for j in range(size))
            colors.extend(("stone-dark","stone-dark","stone-light","stone","stone-light","stone"))
    faces.append(tuple(range(len(verts)-6,len(verts))))
    colors.append("stone-dark")
    mesh.add(verts, faces, colors)


def slab(mesh):
    mesh.rectangular(0,0,[(0,.8,.6),(.038,.8,.6),(.050,.780,.580)],"slab",.015)


def tactile(mesh):
    mesh.rectangular(0,0,[(0,.6,.6),(.038,.6,.6),(.046,.586,.586)],"tactile",.008)
    for ix in range(-2,3):
        for iy in range(-2,3):
            mesh.lathe(ix*.103,iy*.103,[(.045,.020),(.055,.016)],"tactile-light",sides=6)


def drain(mesh):
    mesh.box(0,0,0,.45,.32,.017,"iron",.022)
    for y in (-.148,.148):
        mesh.box(0,y,.017,.444,.023,.013,"galvanised",.006)
    for x in (-.207,.207):
        mesh.box(x,0,.017,.029,.274,.013,"galvanised",.005)
    for i in range(-5,6):
        mesh.box(i*.034,0,.019,.016,.274,.011,"edge")
    mesh.box(0,0,.021,.394,.021,.008,"edge")


def cover(mesh, kind):
    if kind == "hydrant":
        mesh.box(0,0,0,.36,.25,.016,"edge",.020)
        mesh.box(0,0,.011,.323,.215,.012,"iron",.016)
        for x in (-.037,.037):
            mesh.box(x,0,.022,.018,.091,.005,"galvanised")
        mesh.box(0,0,.022,.080,.016,.005,"galvanised")
        for x in (-.109,.109):
            mesh.box(x,0,.024,.038,.012,.002,"ink")
    else:
        mesh.lathe(0,0,[(0,.285),(.017,.285),(.025,.273)],"edge",16)
        mesh.lathe(0,0,[(.022,.244),(.027,.244)],"iron",16)
        for x in range(-3,4):
            for y in range(-3,4):
                if x*x+y*y <= 12:
                    mesh.box(x*.061,y*.061,.027,.022,.022,.004,"edge")


def hydrant_marker(mesh):
    mesh.rectangular(0,0,[(0,.17,.12),(.42,.125,.095),(.44,.108,.080)],"stone",.012)
    mesh.box(0,.058,.38,.175,.038,.188,"ink",.017)
    mesh.box(0,.078,.388,.162,.008,.172,"yellow",.012)
    for x in (-.036,.036):
        mesh.box(x,.083,.423,.017,.003,.10,"ink")
    mesh.box(0,.083,.465,.067,.003,.016,"ink")
    for x in (-.045,.045):
        mesh.lathe(x,.084,[(.399,.003),(.401,.003)],"ink",4)


def ironwork(mesh, kind):
    if kind in ("end", "corner"):
        mesh.rectangular(0,0,[(0,.16,.16),(.055,.16,.16),(.085,.105,.105),(1.18,.105,.105),
                              (1.214,.14,.14),(1.248,.14,.14),(1.281,.012,.012)],"iron",.014)
        if kind == "corner":
            for z in (.19,.97):
                mesh.box(-.071,0,z,.075,.058,.049,"edge",.006)
                mesh.box(0,-.071,z,.058,.075,.049,"edge",.006)
        return
    gate = kind == "gate"
    for z in (.16,.90,1.08) if gate else (.19,.97):
        mesh.box(0,0,z,2,.053,.041,"iron",.008)
    for i in range(15):
        x = -.925 + i*.132
        top = 1.19 + (.115*(1-abs(x)) if gate else 0)
        mesh.box(x,0,.14,.025,.026,top-.14,"iron")
        mesh.rectangular(x,0,[(top-.022,.022,.022),(top+.015,.045,.029),(top+.076,.006,.007)],"edge")
    for x in ((-.969,.969) if gate else (0,)):
        mesh.rectangular(x,0,[(0,.06,.073),(.055,.06,.073),(.078,.039,.043),(1.065,.039,.043)],"iron",.006)
    if gate:
        mesh.box(.835,.039,.985,.18,.044,.032,"edge",.006)


def bollard(mesh, kind):
    if kind == "black":
        mesh.lathe(0,0,[(0,.112),(.046,.112),(.067,.093),(.114,.077),(.697,.062),(.738,.082),
                        (.779,.083),(.806,.077),(.859,.035),(.869,.019)],"iron",10)
        mesh.lathe(0,0,[(.712,.078),(.739,.084),(.756,.084)],"edge",10)
        return
    mesh.rectangular(0,0,[(0,.38,.28),(.065,.38,.28),(.10,.302,.211)],"ink",.052)
    mesh.rectangular(0,0,[(.075,.292,.203),(.64,.319,.209),(.771,.298,.186),(.810,.202,.143)],"yellow",.06)
    for r, y, color in ((.126,.113,"white"),(.114,.115,"blue")):
        mesh.icon(0,y,.648,1,[(r*math.cos(a*math.tau/16),r*math.sin(a*math.tau/16)) for a in range(16)],color)
    mesh.icon(0,.117,.648,.085,[(-.73,-.84),(.17,-.81),(-.05,-.56),(.67,.35),(.34,.61),
                                (-.35,-.28),(-.65,-.07)],"white")


def lantern(mesh, x, y, z, size):
    def levels(*values):
        return [(z+h*size,w*size,w*size) for h,w in values]

    mesh.rectangular(x,y,levels((0,.24),(.08,.33),(.115,.40)),"iron",.012*size)
    mesh.rectangular(x,y,levels((.095,.371),(.635,.550)),"warm-glass",sheen=True)
    for a in (-1,1):
        for b in (-1,1):
            mesh.beam((x+a*.188*size,y+b*.188*size,z+.09*size),
                      (x+a*.278*size,y+b*.278*size,z+.659*size),.019*size,"iron",4)
        mesh.beam((x,y+a*.187*size,z+.103*size),(x,y+a*.276*size,z+.637*size),.009*size,"edge",4)
    mesh.rectangular(x,y,levels((.630,.578),(.665,.603),(.698,.578),(.834,.23),(.853,.154)),"iron",.025*size)
    mesh.lathe(x,y,[(z+h*size,r*size) for h,r in ((.845,.073),(.892,.048),(.938,.068),
                                                   (.972,.052),(1.027,.007))],"edge",8)


def post(mesh, height, radius):
    mesh.lathe(0,0,[(0,radius*1.17),(.069,radius*1.17),(.102,radius),(.58,radius*.81),
                    (.65,radius*.84),(.70,radius*.48),(.82,radius*.37),
                    (height-.2,radius*.22),(height-.16,radius*.30),(height,radius*.24)],"iron",10)
    mesh.lathe(0,0,[(.181,radius*.967),(.207,radius*.967),(.224,radius*.951)],"edge",10)


def lamp(mesh, kind):
    if kind == "park":
        post(mesh,3.8,.207)
        lantern(mesh,0,0,3.79,.98)
    elif kind == "modern":
        post(mesh,5.62,.128)
        for side in (-1,1):
            mesh.beam((0,0,5.32),(side*.63,0,5.29),.034,"iron")
            mesh.beam((side*.62,0,5.29),(side*.82,0,5.22),.031,"iron")
            mesh.rectangular(side*.956,0,[(5.177,.39,.272),(5.215,.46,.32),(5.270,.385,.260)],"iron",.075)
            mesh.rectangular(side*.967,0,[(5.173,.353,.229),(5.178,.366,.239)],"warm-glass",.075,sheen=True)
    else:
        post(mesh,5.51,.302)
        for z, r in ((.68,.169),(1.14,.120),(4.36,.108),(5.13,.098)):
            mesh.lathe(0,0,[(z,r*.83),(z+.026,r),(z+.064,r*.83)],"antique",10)
        for side in (-1,1):
            points = [(0,0,4.52),(side*.38,0,4.55),(side*.78,0,4.76),(side*.98,0,5.16)]
            for a,b in zip(points,points[1:]):
                mesh.beam(a,b,.055,"iron",8,.044)
            points = [(side*.23,0,4.62),(side*.48,0,4.99),(side*.64,0,5.00),(side*.67,0,4.87)]
            for a,b in zip(points,points[1:]):
                mesh.beam(a,b,.027,"iron",6)
            mesh.lathe(side*.98,0,[(5.10,.049),(5.17,.105),(5.22,.13)],"iron",8)
            lantern(mesh,side*.98,0,5.17,.85)
        lantern(mesh,0,0,5.50,1)


def flagpole(mesh):
    mesh.lathe(0,0,[(0,.195),(.083,.195),(.108,.151),(.46,.129),(.54,.107)],"ceremonial-blue",12)
    mesh.lathe(0,0,[(.50,.084),(8.88,.039),(8.946,.042)],"white",12)
    mesh.lathe(0,0,[(8.929,.039),(8.953,.063),(8.978,.051),(9.0,.021)],"antique",10)
    mesh.beam((.016,0,8.72),(1.65,0,8.72),.032,"white",8,.022)
    for x in (.12,1.60):
        mesh.lathe(x,0,[(8.662,.017),(8.738,.027)],"edge",6)


def bench(mesh):
    for x in (-.65,.65):
        mesh.box(x,.20,0,.13,.115,.031,"iron",.014)
        mesh.box(x,-.21,0,.13,.115,.031,"iron",.014)
        mesh.beam((x,.2,.03),(x,.135,.424),.034,"iron",4)
        mesh.beam((x,-.21,.03),(x,-.152,.40),.036,"iron",4)
        mesh.beam((x,-.22,.817),(x,-.141,.406),.034,"iron",4)
        mesh.box(x,0,.387,.08,.512,.036,"iron",.008)
        for a,b in zip([(x,-.190,.72),(x,-.133,.65),(x,.13,.63),(x,.193,.578)],
                       [(x,-.133,.65),(x,.13,.63),(x,.193,.578),(x,.16,.424)]):
            mesh.beam(a,b,.022,"iron")
    for i, color in enumerate(("wood-dark","wood","wood-warm","wood","wood-warm")):
        mesh.box(0,-.204+i*.102,.423+(i%2)*.002,1.8,.091,.035,color,.010)
    for i, color in enumerate(("wood","wood-warm","wood")):
        z, y = .538+i*.111,-.155-i*.020
        mesh.box(0,y,z,1.8,.038,.099,color,.009)
        for x in (-.65,.65):
            mesh.front(y+.020,[(x-.009,z+.046),(x,z+.036),(x+.009,z+.046),(x,z+.056)],"edge")


def waste_bin(mesh, kind):
    if kind == "street":
        mesh.rectangular(0,0,[(0,.53,.44),(.064,.55,.47),(.10,.51,.43),(.91,.55,.47)],"iron",.045)
        mesh.rectangular(0,0,[(.93,.56,.47),(1.003,.57,.48),(1.052,.51,.42)],"edge",.043)
        mesh.box(0,.239,.123,.414,.012,.584,"edge",.019)
        mesh.box(0,.248,.135,.385,.012,.559,"iron",.015)
        mesh.box(0,.24,.752,.400,.022,.159,"ink",.032)
        mesh.box(0,.254,.743,.423,.047,.036,"galvanised",.009)
        mesh.box(0,.255,.646,.114,.007,.024,"galvanised",.004)
        mesh.box(0,.257,.211,.342,.006,.029,"edge",.005)
        return
    r = .257
    side_count = 14
    mesh.lathe(0,0,[(0,r*.91),(.05,r*.99),(.089,r*.91),(.825,r*.93)],"iron",side_count)
    mesh.lathe(0,0,[(.71,r*.94),(.742,r*1.02),(.784,r*1.02),(.795,r*.98)],"edge",side_count)
    mesh.lathe(0,0,[(.944,r*1.01),(.982,r*1.03),(1.013,r*.94),(1.049,r*.668)],"iron",side_count)
    for i in range(side_count):
        a = i*math.tau/side_count
        x,y = math.cos(a),math.sin(a)
        mesh.beam((x*r*.899,y*r*.899,.085),(x*r*.919,y*r*.919,.742),.021,"edge",4)
    for side in (-1,1):
        mesh.box(side*r*.739,0,.775,r*.30,r*.87,.171,"iron",.013)
    mesh.box(0,-r*.712,.774,r*1.64,.045,.172,"iron",.008)
    mesh.box(0,-r*.343,.772,r*1.50,.034,.173,"ink")
    mesh.front(r*.946,[(-.078,.560),(.078,.560),(.078,.63),(-.078,.63)],"antique")
    mesh.front(r*.95,[(-.048,.585),(.048,.585),(.048,.603),(-.048,.603)],"iron")


def signal(mesh, ped):
    if ped:
        post(mesh,3.03,.095)
        heights = (2.49,2.77)
        mesh.rectangular(0,.131,[(2.34,.31,.176),(2.93,.31,.176)],"iron",.024)
    else:
        post(mesh,3.56,.110)
        heights = (2.59,2.865,3.14)
        mesh.rectangular(0,.130,[(2.391,.385,.174),(3.341,.385,.174)],"white",.028)
        mesh.box(0,.144,2.412,.349,.16,.911,"iron",.025)
    for i,z in enumerate(heights):
        ring = .119 if ped else .124
        # Hood's open front leaves the signal display visible from below.
        mesh.front(.226,[(ring*math.cos(a*math.tau/12),z+ring*math.sin(a*math.tau/12)) for a in range(12)],"ink")
        inner = ring*.91
        if not ped:
            mesh.icon(0,.230,z,1,[(inner*math.cos(a*math.tau/12),inner*math.sin(a*math.tau/12))
                                 for a in range(12)],("green","amber-off","red-off")[i])
        else:
            color = ("green-off","red")[i]
            mesh.icon(0,.232,z+.063,.022,[(math.cos(a*math.tau/8),math.sin(a*math.tau/8)) for a in range(8)],color)
            if i == 0:
                body = [(-.70,-1),(-.28,-.35),(-.21,.23),(-.64,.02),(-.79,.25),(-.20,.69),
                        (.36,.62),(.72,.15),(.47,.02),(.19,.35),(.04,-.32),(.62,-1),(.30,-1),(-.15,-.58),(-.42,-1)]
            else:
                body = [(-.37,-1),(-.35,.17),(-.71,-.26),(-.90,-.10),(-.58,.65),(.58,.65),
                        (.90,-.10),(.72,-.26),(.35,.17),(.37,-1),(.08,-1),(0,-.32),(-.07,-1)]
            mesh.icon(0,.232,z-.014,.070,body,color)
        steps = [(math.cos(a*math.pi/8)*ring, math.sin(a*math.pi/8)*ring) for a in range(9)]
        for a,b in zip(steps,steps[1:]):
            mesh.add([(a[0],.220,z+a[1]),(a[0],.301+a[1]*.54,z+a[1]),
                      (b[0],.301+b[1]*.54,z+b[1]),(b[0],.220,z+b[1])],[(0,1,2,3)],"ink")


def signal_button(mesh):
    post(mesh,1.19,.090)
    mesh.box(0,.075,.842,.183,.131,.264,"yellow",.018)
    mesh.box(0,.147,.871,.152,.014,.206,"iron",.013)
    mesh.box(0,.155,.981,.117,.009,.061,"ink",.008)
    mesh.box(0,.166,1.003,.064,.005,.015,"white",.003)
    mesh.icon(0,.168,.924,.032,[(math.cos(a*math.tau/10),math.sin(a*math.tau/10)) for a in range(10)],"edge")
    mesh.icon(0,.17,.924,.022,[(math.cos(a*math.tau/10),math.sin(a*math.tau/10)) for a in range(10)],"white")


def cabinet(mesh):
    mesh.box(0,0,0,.57,.45,.073,"stone-dark",.025)
    mesh.rectangular(0,0,[(.069,.49,.389),(1.072,.49,.389),(1.091,.461,.360)],"cabinet",.021)
    mesh.box(0,.197,.114,.423,.010,.922,"edge",.008)
    mesh.box(0,.204,.123,.405,.011,.900,"cabinet",.007)
    for z in (.205,.78):
        mesh.box(-.193,.218,z,.023,.024,.080,"galvanised",.004)
    mesh.box(.154,.217,.61,.039,.028,.093,"edge",.006)
    for z in (.896,.920,.944,.968):
        mesh.box(-.020,.218,z,.236,.007,.010,"edge",.003)


def kiosk(mesh):
    mesh.rectangular(0,0,[(0,.94,.94),(.055,.94,.94),(.086,.89,.89)],"kiosk-shadow",.026)
    mesh.box(0,0,.07,.87,.87,1.91,"kiosk-shadow",.028)
    for x in (-.432,.432):
        for y in (-.432,.432):
            mesh.box(x,y,.096,.102,.102,1.943,"kiosk-red",.014)
    for angle in range(4):
        start = len(mesh.verts)
        mesh.box(0,.446,.09,.790,.057,.332,"kiosk-red",.011)
        mesh.box(0,.478,.128,.678,.004,.230,"kiosk-edge",.010)
        mesh.box(0,.487,1.956,.863,.072,.191,"kiosk-red",.019)
        mesh.box(0,.526,1.987,.692,.012,.128,"white",.007)
        for row in range(8):
            for col in range(3):
                color = ("window","window-light","window-dark","window")[((col*3+row*7+angle)%7)%4]
                x, z = (col-1)*.233, .462+row*.181
                mesh.front(.449,[(x-.106,z),(x+.106,z),(x+.106,z+.164),(x-.106,z+.164)],color,sheen=True)
        for x in (-.36,-.116,.116,.36):
            mesh.box(x,.455,.442,.020,.030,1.486,"kiosk-edge")
        for row in range(9):
            mesh.box(0,.459,.436+row*.181,.742,.025,.021,"kiosk-red")
        if angle == 0:
            mesh.box(-.348,.486,1.02,.051,.035,.126,"kiosk-shadow",.009)
            mesh.box(-.346,.520,1.043,.025,.037,.081,"antique",.006)
        lettering(mesh,.534,2.049)
        crown = [(-.047,0),(.047,0),(.055,.037),(.029,.023),(0,.050),(-.029,.023),(-.055,.037)]
        mesh.icon(0,.520,2.156,1,crown,"kiosk-edge")
        rotation = Matrix.Rotation(angle*math.pi/2,3,"Z")
        mesh.verts[start:] = [tuple(rotation@Vector(v)) for v in mesh.verts[start:]]
    mesh.rectangular(0,0,[(2.128,1.026,1.026),(2.167,1.026,1.026),(2.205,.981,.981),
                           (2.228,.955,.955),(2.316,.842,.842),(2.368,.615,.615),
                           (2.391,.300,.300),(2.402,.080,.080)],"kiosk-red",.05)
    mesh.rectangular(0,0,[(2.195,.984,.984),(2.210,.966,.966)],"kiosk-edge",.047)


def lettering(mesh, y, z):
    # Original single-stroke letterforms for this enamel panel.
    glyphs = {
        "T": (((-1,1),(1,1)),((0,1),(0,-1))),
        "E": (((1,1),(-1,1),(-1,-1),(1,-1)),((-1,0),(.65,0))),
        "L": (((-1,1),(-1,-1),(1,-1)),),
        "P": (((-1,-1),(-1,1),(.62,1),(1,.75),(1,.26),(.62,0),(-1,0)),),
        "H": (((-1,1),(-1,-1)),((1,1),(1,-1)),((-1,0),(1,0))),
        "O": (((-.61,1),(.61,1),(1,.68),(1,-.68),(.61,-1),(-.61,-1),(-1,-.68),(-1,.68),(-.61,1)),),
        "N": (((-1,-1),(-1,1),(1,-1),(1,1)),),
    }
    for i,char in enumerate("TELEPHONE"):
        for path in glyphs[char]:
            points = [Vector((u*.017,v*.030)) for u,v in path]
            for a,b in zip(points,points[1:]):
                tangent = (b-a).normalized()*.0045
                normal = Vector((-tangent.y,tangent.x))
                outline = [a-tangent-normal,b+tangent-normal,b+tangent+normal,a-tangent+normal]
                mesh.icon((4-i)*.060,y,z,1,outline,"ink")


def tree(mesh, variant):
    rng = random.Random(103+variant*17)
    height = (13.8,15.2,12.7)[variant]
    reach = (4.7,4.25,5.1)[variant]
    bark = ("bark-shade","bark","bark","bark-light","bark-mask")
    bend = (-.33,.24,.36)[variant]
    trunk = [(0,0,0),(0,0,.62),(.05,-.08,1.63),(bend*.48,-.17,2.81),(bend,-.22,4.35),
             (bend*.88,-.08,5.66),(bend+.29,-.45,height*.62)]
    pipe(mesh,trunk,[.51,.41,.35,.32,.28,.22,.076],9,bark,rng)
    for a in range(0,360,90):
        rad = math.radians(a+11+variant*13)
        root = math.cos(rad),math.sin(rad)
        pipe(mesh,[(root[0]*.78,root[1]*.78,.061),(.03,.02,.49)], [.079,.224],6,bark,rng)
    crowns = []
    for i in range(6):
        angle = variant*.82 + i*math.tau/6 + rng.uniform(-.26,.26)
        side = Vector((math.cos(angle),math.sin(angle),0))
        extent = reach*rng.uniform(.62,1.07)
        z = height*rng.uniform(.63,.82)
        parent = Vector(trunk[(3,4,3,5,4,3)[i]])
        fork = side*(extent*.57) + Vector((0,0,z*.76))
        tip = side*extent + Vector((0,0,z))
        knuckle = parent.lerp(fork,.42)+Vector((side.y*-.19,side.x*.19,.39))
        pipe(mesh,[tuple(parent),tuple(knuckle),tuple(fork),tuple(tip)], [.218,.162,.126,.032],7,bark,rng)
        twig = tip + Vector((-side.y,side.x,rng.uniform(.62,1.6)))
        pipe(mesh,[tuple(fork),tuple(twig)], [.109,.024],6,bark,rng)
        crowns.extend([tuple(tip),tuple(twig),tuple(tip*.68+Vector((0,0,height*.31))),
                       tuple(tip*.91+Vector((side.y*1.0,-side.x*1.0,-.6)))])
    crowns.extend([(0,0,height*.86),(.97,-.85,height*.79),(-1.32,-.54,height*.81),(-.35,1.38,height*.81)])
    fringes = [(x*rng.uniform(.98,1.17)+rng.uniform(-1.04,1.04),y*rng.uniform(.98,1.17)+rng.uniform(-.91,.91),
                z+rng.uniform(-1.25,1.28)) for x,y,z in crowns[:22]]
    for i, (x,y,z) in enumerate(crowns+fringes):
        core = i < len(crowns)
        scale = ((rng.uniform(1.42,2.16),rng.uniform(1.32,2.02),rng.uniform(1.21,1.98)) if core else
                 (rng.uniform(.57,1.01),rng.uniform(.56,1.22),rng.uniform(.44,.94)))
        turn = Matrix.Rotation(rng.uniform(0,math.tau),3,"Z")
        vertices, faces = CROWN if core else LEAF_SPRAY
        points = [turn @ (v*rng.uniform(.69,1.20)) for v in vertices]
        verts = [(x+v.x*scale[0],y+v.y*scale[1],z+v.z*scale[2]) for v in points]
        colors = []
        choices = ("leaf-shade","leaf-core","leaf-green","leaf-sun","leaf-tip")
        for f in faces:
            face_z = sum(points[p].z for p in f)*.33
            value = (z/height-.6)*3.2 + face_z*.94 + rng.uniform(.14,.66) + min(i,24)*.008
            colors.append(choices[min(4,max(0,int(value*2.18)))])
        mesh.add(verts,faces,colors)


def pipe(mesh, points, radii, sides, colors, rng):
    axis = (Vector(points[-1])-Vector(points[0])).normalized()
    u = axis.cross(Vector((0,1,0))).normalized()
    v = axis.cross(u)
    roots = [u*math.cos(i*math.tau/sides)+v*math.sin(i*math.tau/sides) for i in range(sides)]
    verts = [tuple(Vector(p)+d*r*rng.uniform(.86,1.11)) for p,r in zip(points,radii) for d in roots]
    if points[0][2] == 0:
        verts[:sides] = [(x,y,0) for x,y,_ in verts[:sides]]
    if .0 < points[0][2] < .1:
        verts[:sides] = [(x,y,max(0,z)) for x,y,z in verts[:sides]]
    end = len(verts)-sides
    faces = [tuple(reversed(range(sides)))]
    for offset in range(0,end,sides):
        for j in range(sides):
            a,b = offset+j,offset+(j+1)%sides
            faces.extend(((a,b,b+sides),(a,b+sides,a+sides)))
    faces.append(tuple(range(end,len(verts))))
    mesh.add(verts,faces,rng.choices(colors,k=len(faces)))


def make_material(name, roughness, metallic):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    vertex_color = nodes.new("ShaderNodeVertexColor")
    vertex_color.layer_name = "Finish"
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if name == "London Glazing":
        shader.inputs["Specular IOR Level"].default_value = .35
    material.node_tree.links.new(vertex_color.outputs["Color"],shader.inputs["Base Color"])
    return material


def inspect_glb(path, obj):
    data = path.read_bytes()
    magic, version, length, json_length, chunk = struct.unpack_from("<4sIII4s",data)
    assert (magic,version,length,chunk) == (b"glTF",2,len(data),b"JSON"), path.name
    gltf = json.loads(data[20:20+json_length])
    mesh, = gltf["meshes"]
    node, = gltf["nodes"]
    assert set(node) == {"name","mesh"}, (path.name, node)
    assert "images" not in gltf
    positions = [gltf["accessors"][p["attributes"]["POSITION"]] for p in mesh["primitives"]]
    assert all("COLOR_0" in p["attributes"] for p in mesh["primitives"]), path.name
    bounds = [[round(fn(p[key][axis] for p in positions),4) for axis in range(3)]
              for key,fn in (("min",min),("max",max))]
    assert bounds[0][1] == 0, (path.name,bounds)
    tris = sum(gltf["accessors"][p["indices"]]["count"]//3 for p in mesh["primitives"])
    assert tris == len(obj.data.loop_triangles), (path.name,tris)
    print(f"{path.stem:20} {tris:4} triangles  {bounds}")
    return bounds


def ico(subdivisions):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=subdivisions,radius=1)
    bm.verts.index_update()
    geometry = ([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces])
    bm.free()
    return geometry


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.preferences.filepaths.save_version = 0
    MATERIALS[False] = make_material("London Finish",.81,.06)
    MATERIALS[True] = make_material("London Glazing",.33,.08)
    global CROWN, LEAF_SPRAY
    CROWN = ico(2)
    LEAF_SPRAY = ico(1)
    groups = [
        ("Ground", 0, 1.95, 600, [
            ("kerb-straight",kerb,"straight"),("kerb-return",kerb,"return"),("kerb-dropped",kerb,"dropped"),
            ("paving-slab",slab),("tactile-patch",tactile),("drain-grate",drain),
            ("utility-cover",cover,"utility"),("hydrant-cover",cover,"hydrant"),("hydrant-marker",hydrant_marker),
        ]),
        ("Ironwork and seating", -3, 3, 1800, [
            ("iron-rail",ironwork,"rail"),("rail-end",ironwork,"end"),("rail-corner",ironwork,"corner"),
            ("iron-gate",ironwork,"gate"),("black-bollard",bollard,"black"),("keep-left-bollard",bollard,"keep-left"),
            ("park-bench",bench),("park-bin",waste_bin,"park"),("street-bin",waste_bin,"street"),
        ]),
        ("Lights and flags", -7, 4, 2500, [
            ("park-lantern",lamp,"park"),("ceremonial-lantern",lamp,"ceremonial"),
            ("modern-lamp",lamp,"modern"),("flagpole",flagpole),
        ]),
        ("Street and crossing", -11, 3, 3500, [
            ("road-signal",signal,False),("pedestrian-signal",signal,True),("signal-button",signal_button),
            ("signal-cabinet",cabinet),("k6-kiosk",kiosk),
        ]),
        ("London planes", -23, 16, 3500, [(f"plane-tree-{i+1}",tree,i) for i in range(3)]),
    ]
    OUT.mkdir(parents=True,exist_ok=True)
    SOURCE.parent.mkdir(parents=True,exist_ok=True)
    for name,y,spacing,budget,items in groups:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
        for i,(filename,build,*args) in enumerate(items):
            geometry = KitMesh()
            build(geometry,*args)
            limit = {"iron-rail":1200,"iron-gate":1200,"road-signal":1600,"pedestrian-signal":1600,
                     "signal-button":1600,"signal-cabinet":1600}.get(filename,budget)
            obj = geometry.finish(filename,limit)
            collection.objects.link(obj)
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            path = OUT / f"{filename}.glb"
            bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_yup=True,export_animations=False)
            bounds = inspect_glb(path,obj)
            if filename in ("iron-rail","iron-gate","kerb-straight","kerb-dropped"):
                endpoints = (-1,1) if filename.startswith("iron-") else (-.5,.5)
                assert (bounds[0][0],bounds[1][0]) == endpoints, (filename,bounds)
            obj.select_set(False)
            obj.location = (i*spacing,y,0)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "VERTEX"
                area.spaces.active.region_3d.view_distance = 56
                area.spaces.active.region_3d.view_location = (13,-9,3.8)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)


if __name__ == "__main__":
    main()
