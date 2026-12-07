"""Model two recognizable London silhouettes at their OS grid positions (Horse Guards: horse_guards.py)."""
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from park_landmarks import bvh, cornice, write
from route_landmarks import site, order
from wellington import prepare_mesh


def face(m, angle, x, y, build):
    start = {part: len(data[0]) for part,data in m.parts.items()}
    co,si=math.cos(angle),math.sin(angle)
    build()
    for part,(verts,_,_) in m.parts.items():
        cut=start[part]
        verts[cut:]=[(x+co*a-si*b,y+si*a+co*b,h) for a,b,h in verts[cut:]]


def glazing(m,x,y,h,w,height,rise=0,divisions=2, tone=4):
    a,b=x-w/2,x+w/2
    border=[(a,h),(b,h),(b,h+height)]
    if rise:
        border.extend((x+w/2*math.cos(i*math.pi/10),h+height+rise*math.sin(i*math.pi/10)) for i in range(1,10))
    border.append((a,h+height))
    m.profile(border,y-.234,y+.049,2)
    inner=[(x+(u-x)*.88,h+.054+(v-h)*.933) for u,v in border]
    m.add([(u,y-.240,v) for u,v in inner],[(tuple(range(len(inner))))],tone,"Lantern glass")
    for j in range(1,divisions):
        u=a+w*j/divisions
        m.box(u-.03,u+.03,y-.274,y-.214,h+.066,h+height+rise*.78-.016,1)
    for t in (.32,.66):
        zz=h+height*t
        m.box(a+.052,b-.052,y-.268,y-.217,zz-.025,zz+.025,1)
    m.box(a-.13,b+.13,y-.36,y+.044,h-.11,h+.024,1)
    if rise:
        for i in range(9):
            def arc(t,r):
                return x+(w/2+r)*math.cos(t),h+height+(rise+r*.80)*math.sin(t)
            p,q=(i+.02)*math.pi/9,(i+.98)*math.pi/9
            m.profile([arc(p,.008),arc(q,.008),arc(q,.188),arc(p,.188)],y-.19,y+.027,1)
    else:
        m.box(a-.13,b+.13,y-.31,y+.033,h+height+.01,h+height+.137,1)


def pediment(m,width,y0,y1,z,rise):
    w=width/2
    m.profile([(-w,z),(w,z),(0,z+rise)],y0,y1,0)
    for side in (-1,1):
        m.beam((side*w,y0-.12,z+.075),(0,y0-.12,z+rise+.09),.23,1,"Stone")


def gable_roof(m,x0,x1,y0,y1,z,rise):
    w=(x0+x1)/2
    m.profile([(x0,z),(x1,z),(w,z+rise)],y0,y1,9,"Slate")


def balustrade(m,x0,x1,y,z):
    m.box(x0,x1,y-.24,y+.24,z,z+.115,3)
    m.box(x0,x1,y-.19,y+.19,z+.76,z+.89,1)
    count=max(1,int((x1-x0)/.56))
    for i in range(count):
        x=x0+(x1-x0)*(i+.5)/count
        m.rings(x,y,[(z+.105,.12,.12),(z+.21,.13,.13),(z+.41,.086,.086),
                     (z+.59,.058,.058),(z+.77,.10,.10)],6,1)


def saint_martin():
    m,z=site("st-martin-in-the-fields",530102.7,180541.3,-88.1)
    w=12.35
    m.box(-w,w,-17.05,24.53,z-1.6,z+16.42,0)
    cornice(m,-w,w,-17.05,24.53,z+15.93,1.22)
    cornice(m,-w,w,-17.05,24.53,z+6.46,.44)
    gable_roof(m,-w-.19,w+.19,-16.2,24.61,z+16.73,3.8)
    for side in (-1,1):
        for j in range(6):
            pos=-13.6+j*6.28
            def return_bays():
                glazing(m,0,0,z+2.55,2.1,2.76,.75)
                glazing(m,0,0,z+8.08,2.72,4.59,1.31)
                m.box(2.42,2.79,-.26,.02,z+7.13,z+15.78,1)
            face(m,side*math.pi/2,side*(w+.012),pos,return_bays)
        glazing(m,side*10.63,-17.08,z+8.36,1.18,4.24,.54)
        order(m,side*10.91,-17.67,z+2.21,z+15.385,.37)
    for i in range(8):
        h=z-.6+i*.359
        m.box(-10.45+i*.023,10.45-i*.024,-25.72+i*.355,-16.92+i*.008,h-.28,h+.365,3,"Paving")
    for y in (-22.42,-20.3):
        for x in (-8.32,-5.02,-1.69,1.69,5.02,8.32):
            order(m,x,y,z+2.23,z+14.52,.438)
    m.box(-9.58,9.58,-23.28,-16.92,z+14.48,z+15.53,0)
    cornice(m,-9.6,9.6,-23.32,-16.91,z+15.51,.94)
    pediment(m,19.65,-23.34,-16.88,z+16.12,3.77)
    for x in (-4.2,0,4.2):
        glazing(m,x,-17.105,z+2.78,2.02 if not x else 1.53,4.2,.53)
    for x in (-4.58,0,4.58):
        face(m,math.pi,0,24.56,lambda: glazing(m,x,0,z+8.13,3.5 if x==0 else 1.75,4.72,1.18 if x==0 else .44))
    # The portico reads as a distinct layer in front of Gibbs' stacked clock tower and spire.
    y=-12.3
    for radius,low,high in ((5.09,15.46,21.2),(4.43,21.11,26.49),(3.43,26.43,33.01),(2.86,32.96,37.22)):
        m.box(-radius,radius,y-radius,y+radius,z+low,z+high,0)
        cornice(m,-radius,radius,y-radius,y+radius,z+high-.11,.47)
    for i in range(4):
        t=i*math.tau/4
        def tower_face():
            glazing(m,0,-3.45,z+27.08,2.99,3.48,1.36,3)
            for x in (-2.32,2.32):
                order(m,x,-3.56,z+26.57,z+32.83,.216)
            m.box(-1.3,1.3,-4.50,-4.37,z+22.84,z+25.44,2)
            clock(m,0,-4.505,z+24.14,1.19)
        face(m,t,0,y,tower_face)
    m.rings(0,y,[(z+37.18,3.02,3.02),(z+37.49,3.03,3.03),(z+39.2,2.28,2.28),
                 (z+43.1,1.65,1.65),(z+52.4,.78,.78),(z+56.6,.19,.19)],12,9,"Slate")
    m.oval(0,y,z+56.78,.245,.245,.24,6,"Iron")
    m.beam((0,y,z+56.8),(0,y,z+58.10),.071,6,"Iron")
    m.beam((-.56,y,z+57.54),(.56,y,z+57.54),.057,6,"Iron")
    return m


def clock(m,x,y,z,r):
    m.add([(x+r*math.cos(i*math.tau/24),y,z+r*math.sin(i*math.tau/24)) for i in range(24)],
          [tuple(range(24))],4,"Iron")
    for i in range(12):
        a=i*math.tau/12
        m.beam((x+r*.82*math.cos(a),y-.027,z+r*.82*math.sin(a)),
               (x+r*.94*math.cos(a),y-.027,z+r*.94*math.sin(a)),.044,6,"Iron")
    for a,l in ((1.85,.56),(.48,.75)):
        m.beam((x,y-.032,z),(x+l*r*math.cos(a),y-.032,z+l*r*math.sin(a)),.054,6,"Iron")


def mosque():
    m,z=site("london-central-mosque",527382,182715.23,62.4)
    m.parts["Dome gold"]=([],[],[])
    # Flats and pierced screens form a courtyard, with the taller prayer hall at the east.
    for x0,x1,y0,y1,height in ((-31,31,-16,-7,11.12),(-20,25,11,19,8.6),
                               (-26,-16,-6.99,10.99,8.93),(11.7,31, -6.996,18.99,12.14)):
        m.box(x0,x1,y0,y1,z-1.8-x1*.004,z+height,1)
        m.box(x0-.24,x1+.24,y0-.21,y1+.21,z+height-.08,z+height+.43,1)
    near=-16.026
    for j in range(15):
        x=-28.3+j*4.04
        glazing(m,x,near,z+1.66,2.98,2.04,.39,3)
        glazing(m,x,near,z+5.37,3.07,3.68,.78,3)
        if j<14:
            m.box(x+1.71,x+2.02,near-.47,near+.01,z+.15,z+10.88,1)
    for y in (-12.9,-7.96,-3.0,1.98,6.94,11.94,16.3):
        face(m,math.pi/2,31.02,y,lambda: glazing(m,0,0,z+4.8,3.42,4.66,1.22,3))
    for x in (-15.3,-10.8,-6.2,-1.7,2.9,7.51):
        glazing(m,x,10.98,z+1.44,2.46,3.08,.61,2,13)
    # The dome seams are geometry, keeping the characteristic warm highlights at distance.
    cx,cy=18.6,1.57
    m.rings(cx,cy,[(z+11.92,12.3,12.3),(z+12.47,12.45,12.45),(z+12.86,11.99,11.99),
                    (z+14.25,11.7,11.7)],36,1)
    m.palette.extend([(0.55,.275,.064),(0.87,.522,.083),(.81,.496,.104)])
    dome=[]
    for j in range(11):
        a=math.pi*.5*j/11
        r=11.88*math.cos(a)
        h=z+14.21+11.72*math.sin(a)
        dome.append((h,r,r))
    dome.append((z+25.95,.18,.18))
    m.rings(cx,cy,dome,48,15,"Dome gold")
    for i in range(24):
        a=i*math.tau/24
        for (h,r,_),(h1,r1,_) in zip(dome[1:-1],dome[2:]):
            m.beam((cx+(r+.035)*math.cos(a),cy+(r+.035)*math.sin(a),h),
                   (cx+(r1+.035)*math.cos(a),cy+(r1+.035)*math.sin(a),h1),.065,16,"Dome gold")
    min_x,min_y=-18,-9.67
    m.rings(min_x,min_y,[(z+.08,2.72,2.72),(z+8.89,2.72,2.72),(z+9.32,2.10,2.10),
                        (z+29.32,2.05,2.05),(z+33.7,1.90,1.90)],12,1)
    m.rings(min_x,min_y,[(z+30.55,2.10,2.10),(z+30.91,2.79,2.79),
                        (z+31.62,2.79,2.79),(z+31.81,2.25,2.25)],16,1)
    for i in range(12):
        a=i*math.tau/12
        x,y=min_x+1.54*math.cos(a),min_y+1.54*math.sin(a)
        m.rings(x,y,[(z+33.62,.21,.21),(z+40.13,.21,.21)],8,1)
    m.rings(min_x,min_y,[(z+40.06,2.05,2.05),(z+40.48,2.04,2.04),
                        (z+41.28,1.55,1.55),(z+42.49,.18,.18)],16,15,"Dome gold")
    for x,y,h in ((cx,cy,z+25.94),(min_x,min_y,z+42.47)):
        m.beam((x,y,h),(x,y,h+.87),.086,15,"Dome gold")
        for i in range(10):
            a=math.pi*.21+math.pi*1.52*i/10
            b=math.pi*.21+math.pi*1.52*(i+1)/10
            p=lambda k: (x+.41*math.cos(k),y,h+1.08+.43*math.sin(k))
            m.beam(p(a),p(b),.091,16,"Dome gold")
    return m


if __name__ == "__main__":
    for asset in (saint_martin(),mosque()):
        _,_,triangles=bvh(asset)
        assert 800 <= triangles <= 27000,(asset.name,triangles)
        print(f"{asset.name}: {triangles} triangles")
        write(asset,prepare_mesh)
