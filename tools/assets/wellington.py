"""Build the rideable Wellington Arch and its faceted bronze quadriga.

The model is registered to the EPSG:27700 footprint and checked against the
loaded cycling corridor through the entire island.
"""
import math
import sys
from pathlib import Path

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_landmarks import GRAPH, Landmark, bvh, check_ribbon, cornice, write

GROUND = 14.28
ORIGIN = (528445.05, 179799.05)
OPENING = 3.13


def architecture(m):
    deck, spring, barrel, body = GROUND, GROUND + 6.30, 3.12, GROUND + 11.63
    half_depth, half_span = 7.72, 10.02
    points = [(-half_span, deck-.85), (-OPENING, deck-.85)]
    points += [(OPENING*math.cos(a),spring+barrel*math.sin(a))
               for a in (math.pi*(1-i/24) for i in range(25))]
    points += [(OPENING,deck-.85),(half_span,deck-.85),(half_span,body),(-half_span,body)]
    m.profile(points,-half_depth,half_depth,0)

    for side in (-1,1):
        a,b = sorted((side*(OPENING+.05),side*(half_span+.20)))
        m.box(a,b,-7.95,7.95,deck-.64,deck+1.02,2)
        m.box(a+.025,b-.025,-8.01,8.01,deck+.97,deck+1.18,1)
        x0,x1 = sorted((side*9.97,side*10.10))
        for y in (-4.2,0,4.2):
            m.box(x0,x1,y-.97,y+.97,deck+1.17,body-.35,1)
            m.box(x0-.04,x1+.04,y-1.10,y+1.10,deck+1.15,deck+1.43,2)

        for face in (-1,1):
            y1,y2=sorted((face*7.68,face*8.15))
            for j in range(15):
                a0 = math.pi*j/15+.006
                a1 = math.pi*(j+1)/15-.006
                lip = .40 if j != 7 else .56
                if side == -1: # one set per face
                    wedge = [(r*math.cos(a),spring+(barrel+r-OPENING)*math.sin(a))
                             for r,a in ((OPENING+.014,a0),(OPENING+lip,a0),
                                         (OPENING+lip,a1),(OPENING+.014,a1))]
                    m.profile(wedge,y1,y2,1 if j in (3,7,11) else 0)
            for x in (side*4.85,side*8.46):
                column(m,x,face*7.94,deck,body)
            y0,y1=sorted((face*7.70,face*7.81))
            m.box(a+.30,b-.24,y0,y1,deck+1.43,deck+1.52,2)
            plaque0,plaque1=sorted((side*5.82,side*7.55))
            m.box(plaque0,plaque1,y0,y1,deck+2.10,deck+2.69,3,"Iron")
            for x in (side*6.37,side*7.02):
                m.oval(x,face*7.77,body-.59,.24,.085,.24,2)

    # Coffers follow the curve through the vault and leave the full cycling envelope open.
    for y in (-6.5,-4.88,-3.26,-1.64,0,1.64,3.26,4.88,6.5):
        for i in range(9):
            c = math.pi*(i+.5)/9
            a,b = c-.125,c+.125
            poly=[(r*math.cos(t),spring+(barrel+r-OPENING)*math.sin(t))
                  for r,t in ((OPENING-.046,a),(OPENING+.018,a),
                              (OPENING+.018,b),(OPENING-.046,b))]
            m.profile(poly,y-.54,y+.54,2)

    m.box(-10.18,10.18,-7.84,7.84,body-.06,body+.30,2)
    m.box(-10.28,10.28,-7.94,7.94,body+.30,body+.86,1)
    for face in (-1,1):
        y0,y1 = sorted((7.92*face,8.28*face))
        for i in range(34):
            x = (i-16.5)*.59
            m.box(x-.11,x+.11,y0,y1,body+.61,body+.89,1)
    cornice(m,-10.36,10.36,-8.22,8.22,body+.89,1.20)
    m.box(-9.85,9.85,-7.65,7.65,body+1.70,body+2.08,2)
    m.box(-8.27,8.27,-6.47,6.47,body+2.08,body+2.50,0)
    m.box(-7.88,7.88,-6.05,6.05,body+2.50,body+4.57,0)
    m.box(-8.04,8.04,-6.22,6.22,body+4.57,body+4.84,1)
    m.box(-4.52,4.52,-3.24,3.24,body+4.84,body+5.23,2)
    return body+5.23


def column(m,x,y,base,top):
    m.box(x-.76,x+.76,y-.64,y+.64,base+.43,base+1.09,2)
    m.rings(x,y,[(base+1.08,.75,.70),(base+1.29,.75,.70),(base+1.47,.60,.59),
                 (base+1.62,.66,.63),(base+1.77,.57,.57)],20,1)
    m.rings(x,y,[(base+1.74,.535,.548),(base+2.02,.52,.535),
                 (top-1.28,.431,.461),(top-1.16,.45,.465)],24,0,fluted=True)
    m.rings(x,y,[(top-1.24,.46,.49),(top-1.11,.48,.50),
                 (top-.65,.60,.62),(top-.44,.66,.62)],16,1)
    for i in range(8):
        a=math.tau*i/8
        m.oval(x+.56*math.cos(a),y+.54*math.sin(a),top-.66,.16,.17,.285,2)
    m.box(x-.67,x+.67,y-.65,y+.65,top-.48,top-.21,1)
    m.box(x-.73,x+.73,y-.71,y+.71,top-.22,top+.015,0)


def limbs(m, points, radii, tone=3):
    for (a,b),radius in zip(zip(points,points[1:]),radii,strict=True):
        m.beam(a,b,radius,tone,"Iron")


def horse(m,x,y,z,lean,index):
    # One low-poly sculpture assembled in the gesture of a harnessed horse.
    m.oval(x,y-.05,z+1.39,.38,1.02,.47,3,"Iron")
    m.oval(x,y+.66,z+1.52,.40,.48,.56,4,"Iron")
    m.oval(x,y-.77,z+1.43,.37,.45,.42,3,"Iron")
    neck = [(x,y+.57,z+1.56),(x+lean*.07,y+.80,z+2.02),(x+lean*.19,y+.94,z+2.49)]
    limbs(m,neck,(.48,.35),4)
    m.oval(x+lean*.19,y+1.09,z+2.53,.252,.423,.239,4,"Iron")
    m.oval(x+lean*.19,y+1.42,z+2.42,.206,.259,.173,3,"Iron")
    for ear in (-1,1):
        a=(x+lean*.19+ear*.14,y+.97,z+2.68)
        b=(a[0]+ear*.04,a[1]+.09,a[2]+.32)
        limbs(m,[a,b],[.108],4)
    for side in (-1,1):
        m.oval(x+side*.219+lean*.19,y+1.16,z+2.58,.033,.059,.038,5,"Iron")
        xx=x+side*.223
        fore = [(xx,y+.54,z+1.51),(xx,y+.80+(index%2)*.14,z+.92),
                (xx,y+.73+side*.35,z+.48),(xx,y+.97+side*.34,z+.09+(.39 if side==(-1)**index else 0))]
        rear = [(xx,y-.79,z+1.48),(xx,y-.91,z+.83),
                (xx,y-.69+side*.15,z+.44),(xx,y-.81+side*.19,z+.10)]
        limbs(m,fore,(.22,.13,.10),3)
        limbs(m,rear,(.24,.15,.105),3)
        for a,b,c in (fore[-1],rear[-1]):
            m.oval(a,b+.04,c,.118,.165,.11,5,"Iron")
    limbs(m,[(x,y-1.02,z+1.56),(x+lean*.23,y-1.31,z+1.15),
             (x+lean*.4,y-1.43,z+.45)],(.17,.115),4)
    # Harness around the chest and reins from the bit.
    for side in (-1,1):
        limbs(m,[(x+side*.38,y+.72,z+1.78),(x+side*.30,y+.97,z+2.33),
                 (x+lean*.19+side*.22,y+1.30,z+2.43)],(.052,.042),5)
        m.beam((x+lean*.19+side*.20,y+1.24,z+2.44),(.42*side,-1.27,z+1.85),.033,5,"Iron")


def wing(m,side,z):
    root=(side*.25,-2.36,z+2.16)
    lead=(side*.86,-2.65,z+2.91)
    elbow=(side*1.52,-2.85,z+3.45)
    tip=(side*2.00,-3.15,z+4.07)
    m.add([root,lead,elbow,tip,(side*1.46,-2.81,z+2.77),(side*.64,-2.47,z+1.98),
           (side*.75,-2.70,z+2.68)],
          [(0,1,6),(1,2,6),(2,3,4),(2,4,6),(4,5,6),(5,0,6),
           (5,4,3,2,1,0)],4,"Iron")
    for i in range(7):
        a=(side*(.70+i*.16),-2.65-i*.073,z+2.64+i*.16)
        b=(side*(.65+i*.23),-2.53-i*.095,z+1.86+i*.13)
        m.oval((a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2,.135,.145,abs(b[2]-a[2])*.63,4,"Iron")
        m.beam(a,b,.135,3,"Iron")


def sculpture(m,z):
    m.box(-3.85,3.85,-3.11,3.22,z-.035,z+.21,3,"Iron")
    for i,x in enumerate((-2.57,-.87,.87,2.57)):
        y=1.04+(.23 if i in (0,3) else 0)
        horse(m,x,y,z+.23,-1 if x<0 else 1,i)
        m.box(x-.30,x+.30,y-1.05,y-1.00,z+.17,z+.52,5,"Iron")
    m.box(-1.35,1.35,-2.67,-.94,z+.23,z+.86,3,"Iron")
    m.rings(0,-1.61,[(z+.56,.98,.69),(z+.75,.98,.69),(z+1.02,.88,.62)],14,4,"Iron")
    for side in (-1,1):
        m.oval(side*1.40,-1.57,z+.76,.17,.62,.65,4,"Iron")
        limbs(m,[(side*1.48,-1.57,z+.27),(side*1.48,-1.57,z+1.27)],[.085],5)
    # Charioteer and Peace, facing the horses.
    m.oval(0,-1.22,z+1.53,.27,.198,.49,4,"Iron")
    m.oval(0,-1.21,z+2.08,.19,.18,.24,4,"Iron")
    for side in (-1,1):
        limbs(m,[(side*.22,-1.19,z+1.80),(side*.40,-.96,z+1.55),
                 (side*.43,-.78,z+1.63)],(.19,.132),4)
    m.rings(0,-2.37,[(z+.30,.46,.39),(z+.94,.41,.30),(z+1.68,.22,.21),
                     (z+2.06,.27,.20)],10,3,"Iron")
    m.oval(0,-2.37,z+2.16,.28,.21,.38,4,"Iron")
    m.oval(0,-2.30,z+2.61,.192,.192,.24,4,"Iron")
    limbs(m,[(-.22,-2.33,z+2.30),(-.49,-2.25,z+2.77),(-.65,-2.21,z+3.24)],(.18,.127),4)
    limbs(m,[(.22,-2.32,z+2.29),(.65,-2.15,z+2.13),(.98,-2.01,z+2.25)],(.18,.12),4)
    for side in (-1,1):
        wing(m,side,z)
    for i in range(14):
        a,b=math.tau*i/14,math.tau*(i+1)/14
        m.beam((-.65+.24*math.cos(a),-2.21,z+3.44+.25*math.sin(a)),
               (-.65+.24*math.cos(b),-2.21,z+3.44+.25*math.sin(b)),.052,5,"Iron")


def prepare_mesh(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv = mesh.uv_layers.new(name="Stone coordinates")
    for p in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(p.normal[i]))
        for li in p.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((v.y,v.z),(v.x,v.z),(v.x,v.y))[axis]


def main():
    m = Landmark("wellington-arch", ORIGIN, -90.44, "1056_359", "e4d7bf ece0c9 b4a795 4a513f 686e53 333b32")
    plinth = architecture(m)
    # Bring the bronze forward on the plinth so the Peace silhouette reads from the riding approach.
    sculpture(m,plinth)
    verts, _, _ = m.parts["Iron"]
    for i, (x, y, z) in enumerate(verts):
        if z > plinth-.07:
            verts[i] = (x, y+.60, plinth+(z-plinth)*1.12)
    tree, verts, triangles = bvh(m)
    path=next(e for e in GRAPH["edges"] if e["id"]=="wellington-arch")
    points=[(p["e"],p["n"],p["h"]) for p in path["points"]]
    check_ribbon(m,tree,points,path["widthM"],6,(-8.65,8.65,-3.3,3.3))
    assert 5000 < triangles < 28000
    print(f"Wellington Arch: {triangles} triangles; {max(p[2] for p in verts)-GROUND:.2f} m above pavement")
    write(m, prepare_mesh)


if __name__ == "__main__":
    main()
