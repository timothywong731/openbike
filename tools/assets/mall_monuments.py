"""Model the two monuments framing the Mall and Waterloo Place."""
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from park_landmarks import bvh, cornice, write
from route_landmarks import site
from wellington import prepare_mesh


def york_column():
    m,z=site("duke-of-york-column",529758.75,180251.88,-58)
    for i in range(3):
        w=3.12-i*.18
        m.box(-w,w,-w,w,z-.49+i*.28,z-.19+i*.29,3,"Paving")
    cornice(m,-2.62,2.62,-2.62,2.62,z+.35,.61)
    m.box(-2.39,2.39,-2.39,2.39,z+.72,z+5.73,2)
    cornice(m,-2.53,2.53,-2.53,2.53,z+5.71,.85)
    m.rings(0,0,[(z+6.21,2.4,2.4),(z+6.47,2.32,2.32),(z+6.76,2,2),(z+7.13,1.77,1.77)],32,3)
    m.rings(0,0,[(z+7.105,1.76,1.76),(z+8.54,1.761,1.761),
                 (z+20.4,1.61,1.61),(z+34.89,1.406,1.406)],32,2)
    m.rings(0,0,[(z+34.87,1.40,1.40),(z+35.02,1.49,1.49),
                 (z+35.24,1.48,1.48),(z+35.52,1.73,1.73),(z+35.74,2.07,2.07)],32,3)
    m.box(-2.18,2.18,-2.18,2.18,z+35.72,z+36.42,2)
    m.rings(0,0,[(z+36.36,2.0,2.0),(z+36.53,2.02,2.02),(z+36.73,1.88,1.88)],32,3)
    for i in range(32):
        a=i*math.tau/32
        x,y=1.74*math.cos(a),1.74*math.sin(a)
        m.box(x-.034,x+.034,y-.034,y+.034,z+36.71,z+37.13,5,"Iron")
    m.rings(0,0,[(z+37.026,1.784,1.784),(z+37.08,1.79,1.79)],32,5,"Iron")
    m.box(-.71,.71,-.62,.62,z+36.73,z+37.34,2)
    m.rings(0,0,[(z+37.30,.53,.42),(z+38.54,.56,.47),(z+39.46,.44,.28),
                 (z+40.18,.61,.32),(z+40.55,.37,.31)],12,5,"Iron")
    m.oval(.062,-.035,z+40.86,.24,.25,.35,5,"Iron")
    m.beam((.47,-.02,z+40.11),(.65,-.26,z+39.61),.22,5,"Iron")
    m.beam((.65,-.26,z+39.61),(.54,-.48,z+39.37),.19,5,"Iron")
    m.beam((-.46,.14,z+40.10),(-.58,.23,z+38.87),.21,5,"Iron")
    return m


def artillery_memorial():
    m,z=site("mall-artillery-memorial",529809.61,180158.84,-145)
    m.box(-6.43,6.43,-3.69,3.54,z-.65,z+.13,3,"Paving")
    for i in range(5):
        h=z+.11+i*.224
        m.box(-5.73+i*.033,5.73-i*.026,-3.61+i*.38,2.6-i*.015,h-.025,h+.23,3,"Paving")
    for i in range(12):
        a,b=-5.85+i*.975,-5.85+(i+1)*.975
        def arc(x): return 3.19-.069*x*x
        for back,front,low,top,tone in ((.20,-.26,1.17,3.11,0),(.27,-.32,3.10,3.38,1),(.26,-.30,1.18,1.36,3)):
            verts=[(x,arc(x)+y,z+h) for h in (low,top) for x,y in
                   ((a,front),(b,front),(b,back),(a,back))]
            m.add(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(2,3,7,6)],tone)
        m.beam((a+.067,arc(a)-.291,z+2.72),(b-.067,arc(b)-.291,z+2.72),.102,5,"Iron")
    for x in (-5.85,5.85):
        y=.83
        m.box(x-.57,x+.57,y-.53,y+.51,z+1.16,z+3.46,0)
        cornice(m,x-.58,x+.58,y-.52,y+.52,z+3.43,.46)
        m.rings(x,y,[(z+3.71,.55,.49),(z+3.84,.49,.42),(z+4.0,.29,.26),(z+4.07,.05,.05)],12,1)
        m.box(x-.37,x+.37,y-.588,y-.51,z+1.92,z+2.84,5,"Iron")
    cornice(m,-1.47,1.47,-1.34,1.34,z+1.24,.59)
    m.box(-1.27,1.27,-1.16,1.16,z+1.61,z+4.63,0)
    for x in (-.77,-.32,.16,.61):
        m.oval(x,-1.24,z+3.91,.20,.14,.26,6,"Iron")
    m.box(-1.17,1.17,-1.27,-1.153,z+3.56,z+4.18,5,"Iron")
    cornice(m,-1.32,1.32,-1.22,1.22,z+4.61,.71)
    h=z+5.10
    # The horse's forelegs lift as Fame takes the bridle.
    m.oval(.36,.09,h+1.21,.38,.84,.51,5,"Iron")
    m.beam((.38,-.47,h+1.29),(.34,-.81,h+2.21),.51,5,"Iron")
    m.oval(.34,-.97,h+2.27,.268,.42,.29,5,"Iron")
    m.oval(.34,-1.22,h+2.15,.202,.24,.16,6,"Iron")
    for side in (-1,1):
        m.beam((.34+side*.158,-.93,h+2.41),(.34+side*.169,-.88,h+2.71),.097,5,"Iron")
        x=.36+side*.215
        m.beam((x,.65,h+1.19),(x,.74,h+.68),.221,5,"Iron")
        m.beam((x,.74,h+.70),(x,.69,h-.02),.137,5,"Iron")
        m.oval(x,.62,h+.059,.15,.22,.11,6,"Iron")
        m.beam((x,-.44,h+1.48),(x,-.67-side*.10,h+.93),.196,5,"Iron")
        m.beam((x,-.68-side*.10,h+.96),(x,-.96-side*.084,h+1.065),.124,5,"Iron")
    m.beam((.36,.71,h+1.45),(.66,1.08,h+1.08),.18,5,"Iron")
    m.beam((.65,1.065,h+1.11),(.73,1.20,h+.51),.124,5,"Iron")
    m.rings(-.74,-.42,[(h-.025,.39,.32),(h+.48,.40,.34),(h+1.13,.23,.22),
                       (h+1.46,.19,.181),(h+1.88,.275,.185)],12,5,"Iron")
    m.oval(-.74,-.44,h+2.09,.18,.19,.25,6,"Iron")
    m.beam((-.59,-.48,h+1.78),(-.31,-.77,h+1.81),.148,5,"Iron")
    m.beam((-.32,-.77,h+1.81),(-.15,-1.00,h+1.92),.104,5,"Iron")
    m.beam((-.17,-1.014,h+1.93),(.27,-1.25,h+2.15),.041,6,"Iron")
    for side in (-1,1):
        root=(-.71,-.28,h+1.76)
        points=[root,(-.76+side*.39,.15,h+2.39),(-.76+side*.93,.37,h+2.78),
                (-.76+side*.66,.53,h+1.93),(-.76+side*.23,.17,h+1.46)]
        m.add(points,[(0,1,2),(0,2,3),(0,3,4)],5,"Iron")
        for i in range(4):
            t=(i+1)/5
            px,py,pz=points[2]
            m.beam(root,(-.76+(px+.76)*t,.15+(py-.15)*t,h+1.61+(pz-h-1.61)*t),.077,6,"Iron")
    return m


if __name__ == "__main__":
    for asset in (york_column(),artillery_memorial()):
        _,_,triangles=bvh(asset)
        assert 750<triangles<4500,(asset.name,triangles)
        print(f"{asset.name}: {triangles} triangles")
        write(asset,prepare_mesh)
