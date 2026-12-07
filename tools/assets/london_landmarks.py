"""Shared facade helpers (face, glazing, pediment, balustrade, clock) for horse_guards.py. The buildings this file once modelled moved in M11:
London Central Mosque to mosque.py, St Martin-in-the-Fields to trafalgar_buildings.py."""
import math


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



def balustrade(m,x0,x1,y,z):
    m.box(x0,x1,y-.24,y+.24,z,z+.115,3)
    m.box(x0,x1,y-.19,y+.19,z+.76,z+.89,1)
    count=max(1,int((x1-x0)/.56))
    for i in range(count):
        x=x0+(x1-x0)*(i+.5)/count
        m.rings(x,y,[(z+.105,.12,.12),(z+.21,.13,.13),(z+.41,.086,.086),
                     (z+.59,.058,.058),(z+.77,.10,.10)],6,1)


def clock(m,x,y,z,r):
    m.add([(x+r*math.cos(i*math.tau/24),y,z+r*math.sin(i*math.tau/24)) for i in range(24)],
          [tuple(range(24))],4,"Iron")
    for i in range(12):
        a=i*math.tau/12
        m.beam((x+r*.82*math.cos(a),y-.027,z+r*.82*math.sin(a)),
               (x+r*.94*math.cos(a),y-.027,z+r*.94*math.sin(a)),.044,6,"Iron")
    for a,l in ((1.85,.56),(.48,.75)):
        m.beam((x,y-.032,z),(x+l*r*math.cos(a),y-.032,z+l*r*math.sin(a)),.054,6,"Iron")
