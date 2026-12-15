"""Original London streetscape and park variants in metres, with +Y facing the street. Trees come from trees.py."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from urban import COLORS, MATERIALS, OUT, ROOT, KitMesh, ico, inspect_glb, lantern, linear, make_material, post
import _variation as var  # noqa: E402  (paint masks: art bible section 3)

COLORS.update({name: tuple(linear(int(value[i:i+2],16)/255) for i in (0,2,4)) for name,value in {
    "lime-dark":"4c632d","lime-light":"a8b94f","oak-dark":"3b5835","oak-light":"83934e",
    "birch-dark":"688444","birch-light":"b8c76d","beech-dark":"624354","beech-light":"a76b63",
    "chestnut-dark":"465d30","chestnut-light":"92a847","poplar-dark":"476d55","poplar-light":"a8bb76",
    "lavender":"a28bbf","bluebell":"8a99d6","rose":"da9092","poppy":"dc634f","hydrangea":"a0afd4",
    "yew":"3e6043","fern":"739455","rust":"b95d36","reflector":"d9a673","birch-bark":"d7cfb6",
    "grass":"b1a86c","moss":"66754d",
}.items()})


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


def swan_lamp(m, crown):
    # painted (the lamp palette, 1.4): body paint slot 1, the crown's gilt ring slot 2, trims a shade darker
    if crown:
        post(m,4.52,.185,"paint","paint-cavity")
        m.lathe(0,0,[(4.46,.09),(4.54,.22),(4.61,.26),(4.66,.25)],"paint2",12)
        lantern(m,0,0,4.64,.85,"paint","paint-cavity")
        return
    post(m,5.08,.136,"paint","paint-cavity")
    points=[(0,0,4.91),(0,.12,5.22),(0,.38,5.39),(0,.72,5.41),
            (0,.97,5.29),(0,1.08,5.09)]
    pipe(m,points,[.05,.048,.045,.04,.039,.037],8,("paint","paint-cavity","paint"),m.rng)
    m.lathe(0,1.08,[(4.76,.25),(4.84,.30),(4.93,.266),(5.11,.052)],"paint",14)
    m.lathe(0,1.08,[(4.71,.19),(4.765,.245)],"warm-glass",14,sheen=True)


def signal(m, cycle):
    h=2.44 if cycle else 3.2
    m.lathe(0,0,[(0,.111),(.082,.111),(.117,.094),(.186,.093),(.215,.096),
                 (.259,.083),(.56,.071),(.68,.043),(h+.17,.032)],"paint",10)   # the pole: the signal palette (1.4)
    m.box(0,.141,h-.95,.323,.203,1.01,"galvanised",bevel=.020)
    m.box(0,.183,h-.928,.294,.168,.96,"ink",bevel=.018)
    for i,colour in enumerate(("green","amber-off","red-off")):
        z=h-.735+i*.284
        r=.098 if cycle else .119
        m.icon(0,.270,z,1,[(r*math.cos(j*math.tau/14),r*math.sin(j*math.tau/14))
                          for j in range(14)],colour)
        for j in range(8):
            a,b=(j*math.pi/8,(j+1)*math.pi/8)
            points=[(r*1.11*math.cos(k), z+r*1.11*math.sin(k)) for k in (a,b)]
            m.add([(x,y,zz) for y in (.238,.377) for x,zz in points],[(0,1,3,2)],"iron")
    if cycle:
        m.box(0,.187,h-1.144,.242,.136,.213,"blue",bevel=.02)
        for x in (-.058,.058):
            m.icon(x,.256,h-1.06,1,[(.033*math.cos(j*math.tau/10),.033*math.sin(j*math.tau/10))
                                    for j in range(10)],"white")
            m.icon(x,.258,h-1.06,1,[(.025*math.cos(j*math.tau/10),.025*math.sin(j*math.tau/10))
                                    for j in range(10)],"blue")
        m.beam((-.058,.260,h-1.06),(0,.26,h-1.005),.007,"white",4)
        m.beam((0,.26,h-1.005),(.058,.26,h-1.06),.007,"white",4)


def bollard(m, stone):
    # stone: fixed colours; banded: painted body and collar (palette family bollard, slot 1), the reflective band fixed
    if stone:
        m.masked=True
        m.rectangular(0,0,[(0,.33,.32),(.10,.33,.32),(.139,.264,.264),
                            (.72,.19,.19),(.827,.104,.104),(.843,.034,.034)],"stone",.04)
        m.box(0,.117,.60,.113,.020,.071,"stone-dark",bevel=.012)
    else:
        m.lathe(0,0,[(0,.122),(.075,.121),(.104,.086),(.78,.069),(.83,.046),(.847,.016)],"paint1",12)
        m.lathe(0,0,[(.61,.078),(.689,.079),(.72,.075)],"reflector",12)
        m.lathe(0,0,[(.165,.094),(.193,.092)],"paint1",12)


def manhole(m, round_lid):
    if round_lid:
        m.lathe(0,0,[(0,.40),(.012,.409),(.023,.386)],"edge",20)
        m.lathe(0,0,[(.019,.348),(.029,.356)],"iron",20)
    else:
        m.box(0,0,0,.78,.62,.021,"edge",bevel=.051)
        for x in (-.165,.165):
            m.box(x,0,.016,.318,.556,.012,"iron",bevel=.015)
    for ix in range(-4,5):
        for iy in range(-3,4):
            if round_lid and ix*ix+iy*iy>19: continue
            x,y=ix*.073,iy*.070
            m.beam((x-.019,y-.012,.028),(x+.019,y+.012,.030),.011,"edge",4)
    for x in (-.203,.203):
        m.box(x,0,.030,.049,.015,.006,"ink",bevel=.003)


def fence(m, hoop):
    # Painted (palette family railing): the iron slot 1, the finials and top rails slot 2.
    m.box(0,0,.161,2,.044,.036,"paint1",bevel=.007)
    for x in (-.93,0,.93):
        m.box(x,0,0,.061,.071,1.11,"paint1",bevel=.007)
    if hoop:
        m.box(0,0,.739,2,.036,.035,"paint2",bevel=.005)
        for j in range(4):
            x=(j-1.5)*.443
            centreline=[(x-.169,.18,-1,0)]
            for k in range(8,-1,-1):
                u,v=math.cos(k*math.pi/8),math.sin(k*math.pi/8)
                centreline.append((x+.169*u,.821+.186*v,u,v))
            centreline.append((x+.169,.18,1,0))
            rings=[[(cx+u*.022*math.cos(t),.022*math.sin(t),z+v*.022*math.cos(t))
                    for t in (j*math.tau/8 for j in range(8))] for cx,z,u,v in centreline]
            m.profile(rings,"paint1")
    else:
        m.box(0,0,1.013,2,.038,.058,"paint2",bevel=.007)
        for j in range(12):
            x=(j-5.5)*.151
            m.box(x,0,.141,.029,.029,1.011,"paint1")
            m.rectangular(x,0,[(1.136,.032,.032),(1.205,.068,.042),
                                (1.281,.009,.009)],"paint2",bevel=.008)


def barrier(m, works):
    for x in (-.721,.721):
        m.box(x,0,0,.207,.445,.069,"ink",bevel=.029)
        m.box(x,0,.051,.041,.046,.999,"galvanised",bevel=.007)
    for z in (.17,.97):
        m.box(0,0,z,1.56,.058,.046,"galvanised",bevel=.011)
    if works:
        m.box(0,0,.45,1.529,.103,.38,"rust",bevel=.047)
        for j in range(7):
            x=(j-3)*.199
            m.front(.054,[(x-.051,.48),(x+.025,.48),(x+.118,.80),(x+.046,.80)],"white")
    else:
        for j in range(11):
            m.beam(((j-5)*.119,0,.16),((j-5)*.119,0,.99),.011,"galvanised",6)


def lump(m, shape, centre, scale, palette):
    verts,faces=shape
    points=[Vector((v.x*scale[0],v.y*scale[1],v.z*scale[2]))*m.rng.uniform(.85,1.14) for v in verts]
    middle=palette[0]+palette[1]
    if middle not in COLORS:
        COLORS[middle]=tuple((a+b)*.5 for a,b in zip(COLORS[palette[0]],COLORS[palette[1]]))
    colors=[]
    for f in faces:
        z=sum(points[p].z for p in f)/len(f)
        shade=z/scale[2]+m.rng.uniform(-.30,.30)
        colors.append(palette[0] if shade<-.34 else palette[1] if shade>.29 else middle)
    m.add([tuple(v+Vector(centre)) for v in points],faces,colors)


SHRUBS=(
    ("laurel-shrub",1.24,1.02,6,("oak-dark","oak-light"),None),
    ("hawthorn-shrub",1.52,1.15,6,("chestnut-dark","lime-light"),"white"),
    ("rose-shrub",1.13,.91,6,("oak-dark","fern"),"rose"),
    ("lavender-shrub",.88,.47,7,("moss","fern"),"lavender"),
    ("yew-shrub",.90,1.43,5,("yew","poplar-dark"),None),
    ("hydrangea-shrub",1.17,.92,6,("lime-dark","fern"),"hydrangea"),
)


def shrub(m,i):
    _,wide,high,n,palette,flowers=SHRUBS[i]
    m.rng.seed(55+i*151)
    m.lathe(0,0,[(0,.074),(.15,.16),(.41*high+.151,.13)],"bark-shade",7)
    for j in range(n):
        a=j*2.39996
        r=wide*(.21+.18*(j%3)/2)
        x,y=math.cos(a)*r,math.sin(a)*r*.70
        z=high*(.49+.25*(j%2))
        m.beam((x*.12,y*.12,.086+j*.026),(x,y,z),.042,"bark",5)
        lump(m,CROWN,(x,y,z),(wide*.385,wide*.39,high*.35),palette)
        if flowers:
            for k in range(3):
                dx,dy=(k-1)*wide*.17,(k%2-.5)*wide*.19
                top=(x+dx,y+dy,z+high*.31)
                lump(m,SMALL,top,(.105,.096,.073),(flowers,flowers))


FLOWERS=(
    ("fern-clump","fern",.67),
    ("bluebell-clump","bluebell",.42),
    ("daisy-clump","white",.24),
    ("poppy-clump","poppy",.53),
    ("ornamental-grass","grass",.85),
)


def groundcover(m,index):
    _,colour,height=FLOWERS[index]
    rng=m.rng
    rng.seed(678+index*311)
    for j in range(9):
        a=j*2.399963
        x,y=math.cos(a)*(.12+j*.077),math.sin(a)*(.11+j*.060)
        h=height*rng.uniform(.72,1.23)
        # Group stems at a short basal tuft so the silhouette breaks up at bike height.
        m.lathe(x,y,[(0,.071),(.062,.075),(.11,.031)],"leaf-shade",6)
        for k in range(3):
            phi=a+k*math.tau/3
            dx,dy=math.cos(phi),math.sin(phi)
            end=(x+dx*h*.46,y+dy*h*.46,h)
            mid=(x+dx*h*.20,y+dy*h*.20,h*.66)
            m.beam((x,y,.04),mid,.014,"fern",4)
            m.beam(mid,end,.009,"fern",4)
            if index in (0,4):
                for f in (.30,.54,.73,.89):
                    z=h*f
                    current=Vector((x,y,.04)).lerp(Vector(mid),(z-.04)/(mid[2]-.04)) if z<mid[2] \
                        else Vector(mid).lerp(Vector(end),(z-mid[2])/(h-mid[2]))
                    size=h*(.21-f*.10)
                    side=Vector((-dy,dx,.37))*size*(1 if k%2==0 else -1)
                    forward=Vector((dx,dy,.31))*size
                    m.add([tuple(current),tuple(current+side+forward*.42),
                           tuple(current+side*.78+forward),tuple(current+forward*.47)],
                          [(0,1,2,3)],colour)
            else:
                lump(m,SMALL,end,(.052 if index==3 else .039,.048,.029),(colour,colour))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.preferences.filepaths.save_version=0
    MATERIALS[False]=make_material("London Streets",.82,.05)
    MATERIALS[True]=make_material("London luminous glass",.31,.08)
    global CROWN, SMALL
    CROWN, SMALL=ico(2),ico(1)
    groups=(
        ("Street lighting",5,0,[
            ("swan-neck-lamp",swan_lamp,False),("crown-lantern",swan_lamp,True),
            ("compact-road-signal",signal,False),("cycle-road-signal",signal,True),
        ]),
        ("Street edges",3,-6,[
            ("stone-bollard",bollard,True),("banded-bollard",bollard,False),
            ("round-manhole",manhole,True),("split-manhole",manhole,False),
            ("hoop-fence",fence,True),("finial-fence",fence,False),
            ("crowd-barrier",barrier,False),("works-barrier",barrier,True),
        ]),
        ("Shrub beds",3,-36,[(row[0],shrub,i) for i,row in enumerate(SHRUBS)]),
        ("Groundcover",2.5,-41,[(row[0],groundcover,i) for i,row in enumerate(FLOWERS)]),
    )
    for title,spacing,y,items in groups:
        collection=bpy.data.collections.new(title)
        bpy.context.scene.collection.children.link(collection)
        for i,(name,model,arg) in enumerate(items):
            mesh=KitMesh()
            model(mesh,arg)
            ob=mesh.finish(name,3100)
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.to_mesh(ob.data)
            bm.free()
            ob.data.update()
            # the first UV map (an empty one when KitMesh wrote the Mask), so the Mask stays second: TEXCOORD_1
            uv=ob.data.uv_layers[0] if ob.data.uv_layers else ob.data.uv_layers.new()
            uv.name="FinishCoordinates"
            for face in ob.data.polygons:
                axis=max(range(3),key=lambda j: abs(face.normal[j]))
                for loop in face.loop_indices:
                    p=ob.data.vertices[ob.data.loops[loop].vertex_index].co
                    uv.data[loop].uv=((p.y,p.z),(p.x,p.z),(p.x,p.y))[axis]
            var.by_name(ob.data,[c for c,_ in mesh.finishes])   # Mask, the second UV map, on the painted lamps and signals only
            collection.objects.link(ob)
            bpy.context.view_layer.objects.active=ob
            ob.select_set(True)
            path=OUT/(name+".glb")
            bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_yup=True,export_animations=False)
            bounds=inspect_glb(path,ob)
            if name in ("hoop-fence","finial-fence"):
                assert (bounds[0][0],bounds[1][0])==(-1,1),(name,bounds)
            ob.select_set(False)
            ob.location=(i*spacing,y,0)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"content/urban/london-streets.blend"),compress=True)


if __name__=="__main__":
    main()
