"""City of London bridge, churches and public monuments. Original geometry in metres OD."""
import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from _lettering import inscription
from city_landmarks import export, lathe, prism, rod, slab_y
from district_landmarks import PALETTE, arch, clock, pediment
from street_landmarks import turn
from urban import COLORS, MATERIALS, KitMesh, linear, make_material

IRON = "oxblood"
SIDES = (-1, 1)


def figure(m, x, y, base, scale, pose):
    """Low-poly bronzes. Local feet origin, looking down -Y."""
    start = len(m.verts)
    dark, light = "patina", "verdigris"
    for s in SIDES:
        m.box(.15*s, s*.09-.065, 0, .154, .328, .106, dark, .035)
        rod(m,(.15*s,.09*s,.064),(.14*s,-.054,.51),.091,light,8)
        rod(m,(.14*s,-.054,.51),(.089*s,.01,.89),.124,dark,8)
    if pose not in ("angel","soldier","hill","prince"):
        lathe(m,0,0,[(.102,.288),(.464,.245),(.904,.208),(1.153,.135)],dark,10)
        for i in range(8):
            a = i*math.pi/4
            rod(m,(.274*math.sin(a),.274*math.cos(a),.127),(.164*math.sin(a+.27),.164*math.cos(a+.27),1.111),.034,light)
    lathe(m,0,0,[(.716,.249),(.96,.183),(1.28,.231),(1.389,.233),(1.46,.098),(1.56,.08)],light,10)
    lathe(m,0,-.034,[(1.478,.067),(1.558,.129),(1.71,.132),(1.785,.068)],dark,10)
    lathe(m,0,-.012,[(1.677,.14),(1.772,.135),(1.806,.07)],light)
    m.box(0,-.155,1.583,.045,.057,.081,light,.01)
    rod(m,(-.2,-.11,1.346),(.155,-.133,.854),.047,dark,6)
    for s in SIDES:
        a = (s*.194,0,1.347)
        b = (s*.314,-.06,1.055)
        c = (s*.198,-.271,1.024)
        if pose == "angel" and s == -1:
            b,c = (-.39,-.04,1.58),(-.357,-.154,1.899)
            rod(m,(-.363,-.165,1.808),(-.334,-.14,2.683),.046,"gold")
            rod(m,(-.48,-.14,2.004),(-.224,-.14,2.004),.022,"gold")
        if pose in ("science","prince") and s == 1:
            b,c = (.354,-.132,1.22),(.521,-.29,1.373)
        rod(m,a,b,.096,light,8)
        rod(m,b,c,.071,dark,8)
        lathe(m,c[0],c[1],[(c[2]-.069,.035),(c[2],.078),(c[2]+.065,.044)],light)
    if pose=="soldier":
        lathe(m,0,0,[(1.68,.205),(1.715,.217),(1.748,.139),(1.832,.072)],dark,10)
        rod(m,(.294,-.215,.012),(.157,-.306,1.613),.047,dark,7)
        m.box(.25,-.25,.04,.093,.09,.522,light)
        m.box(0,.184,.868,.398,.19,.426,dark,.056)
    elif pose in ("art","hill","prince"):
        m.box(0,-.258,.959,.422,.114,.303,dark,.024)
        m.box(0,-.32,.995,.376,.018,.228,light)
    elif pose=="agriculture":
        for i in range(-2,3):
            rod(m,(.203+i*.018,-.266,.544+i*.012),(.213+i*.072,-.303,1.292),.024,"bronze",6)
    elif pose=="commerce":
        rod(m,(-.223,-.246,.092),(-.19,-.26,1.68),.037,"bronze",6)
        for s in SIDES:
            rod(m,(-.19+s*.009,-.26,1.507),(-.19+s*.148,-.26,1.624),.038,"gold")
    if pose=="angel":
        for sign in SIDES:
            for i in range(6):
                reach = .8-.087*i
                slab_y(m,[(sign*(.099-.01*i),1.288+.01*i),(sign*(reach+.08),2.014-.132*i),
                          (sign*reach,2.303-.132*i),(sign*(.066-.009*i),1.46+.014*i)],.055+i*.02,.154+i*.02,light if i%2 else dark)
    m.verts[start:] = [(x+scale*a,y+scale*b,base+scale*c) for a,b,c in m.verts[start:]]


def standard(m,x,y):
    lathe(m,x,y,[(.133,.256),(.478,.233),(.516,.196),(.975,.126),(1.315,.183),(1.421,.113),
                 (1.531,.08),(3.721,.061),(3.789,.131),(3.917,.082),(4.14,.071)],IRON,12)
    for h,r in [(.48,.251),(1.398,.161),(3.77,.135),(4.08,.181)]:
        lathe(m,x,y,[(h-.047,r*.75),(h,r),(h+.046,r*.84)],"gold",12)
    rod(m,(x-.396,y,3.898),(x+.396,y,3.898),.033,IRON,8)
    lathe(m,x,y,[(4.044,.102),(4.19,.231),(4.436,.293),(4.531,.206)],"light",12)
    lathe(m,x,y,[(4.488,.321),(4.543,.323),(4.652,.078),(4.802,.023)],IRON,12)
    for i in range(4):
        a=math.pi*i/2
        rod(m,(x+.101*math.cos(a),y+.101*math.sin(a),4.033),
            (x+.325*math.cos(a),y+.325*math.sin(a),4.511),.018,"iron")


def lion(m,x,y,side):
    m.box(x,y,1.224,.879,.542,.169,"bronze")
    rod(m,(x-.262*side,y,1.611),(x+.192*side,y,1.585),.196,"patina",8)
    for s in SIDES:
        rod(m,(x+s*.226,y,1.594),(x+s*.321,y,1.298),.108,"patina",6)
        slab_y(m,[(x,1.621),(x-side*.524,2.497),(x-side*.48,1.916),
                  (x-side*.232,1.584)],y+.131*s-.061,y+.131*s+.061,"verdigris")
    lathe(m,x+side*.274,y,[(1.584,.171),(1.839,.23),(2.055,.134)],"patina")
    m.box(x+side*.392,y,1.752,.225,.24,.158,"verdigris",.049)


def holborn(m):
    # The crossing is skew. Each iron face has shorter side arches framing the main arch.
    m.box(0,0,-.832,46,22.79,.911,IRON)
    for sign in SIDES:
        m.box(0,sign*8.11,-.149,45.97,6.85,.387,"limestone")
        m.box(0,sign*4.774,.163,45.91,.215,.132,"cream")
        for i in range(-11,12):
            m.box(2*i,sign*8.116,.229,1.985,6.412,.033,"stone-pink" if i%2 else "sand")
        first=len(m.verts)
        y=-11.51
        for x in (-16.6,-9.46,9.46,16.6):
            m.box(x,y+.377,-9.438,1.048,1.356,8.952,"flint",.078)
            for z in (-7.62,-3.68,-3.34,-.521):
                m.box(x,y+.28,z,1.306,1.511,.231,"stone-pink",.066)
            m.box(x,y,.067,1.394,1.125,1.215,"stone-pink",.074)
            m.box(x,y,1.259,1.449,1.163,.122,"limestone",.066)
        for x,r in ((-13.03,3.57),(0,9.46),(13.03,3.57)):
            archline=[(x+(r-.006 if x else r)*u/12, -1.436-1.74*(u/12)**2) for u in range(-12,13)]
            slab_y(m,archline+[(archline[-1][0],-.544),(archline[0][0],-.544)],y-.142,y+1.033,IRON)
            for i,(a,b) in enumerate(zip(archline,archline[1:])):
                rod(m,(a[0],y-.154,a[1]+.136),(b[0],y-.163,b[1]+.136),.063,"gold",6)
                if i%2==0:
                    rod(m,(a[0],y-.123,a[1]+.317),(a[0],y-.229,a[1]+.317),.065,"gold",8)
            for s in SIDES:
                for j in range(1,5):
                    xx=x+s*r*(.48+.09*j)
                    rod(m,(xx,y-.146,-.958),(xx+s*.09*r,y-.146,-1.187-.207*j),.033,"gold")
        m.box(0,y,-.795,33.115,.721,.966,IRON)
        for z in (-.701,-.293,.135,1.131):
            m.box(0,y,z,33.172,.328,.083,"gold" if z<0 else IRON)
        for i in range(-10,10):
            x=(i+.5)*1.638
            m.box(x-.819,y,.157,.105,.174,1.011,IRON)
            if abs(abs(x)-9.46)<.88:continue
            for s in SIDES:
                rod(m,(x-.784,y,.684+s*.418),(x+.784,y,.684-s*.418),.048,IRON)
                for u in SIDES:
                    rod(m,(x+.746*u,y-.047,.683+s*.017),(x+.02*u,y-.047,.683+s*.393),.036,"gold")
            rod(m,(x,y+.086,.69),(x,y-.118,.69),.112,"gold",8)
        for x in (-6.58,0,6.58):
            standard(m,x,y+.045)
        # City shield, white field and red cross.
        slab_y(m,[(-.625,1.235),(-.568,.464),(0,.111),(.568,.464),(.625,1.235)],y-.366,y-.021,"white")
        m.box(0,y-.369,.301,.175,.054,.918,"red")
        m.box(0,y-.383,.732,1.163,.041,.165,"red")
        for s in SIDES:
            pose = ("commerce","agriculture") if sign<0 else ("science","art")
            figure(m,9.46*s,y,1.363,1.245,pose[int(s>0)])
            lion(m,s*16.6,y,-s)
        # Opposite balustrade faces the other way.
        if sign>0:
            m.verts[first:]=[(-x,-b,z) for x,b,z in m.verts[first:]]
        m.verts[first:]=[(x-sign*5.878,b,z) for x,b,z in m.verts[first:]]
    m.verts=[(x,b,z+.00174*x) for x,b,z in m.verts]


def window(m,x,y,z,w,h,bells=False):
    arch(m,x,y,z,w,h,.127,"cream")
    arch(m,x,y-.114,z+.124,w-.29,h-.31,.092,"soot" if bells else "glass")
    m.box(x,y-.165,z-.028,w+.218,.38,.18,"sand")
    m.box(x,y-.213,z+.121,.083,.099,h-.278,"limestone")
    if bells:
        for i in range(1,10):
            m.box(x,y-.21,z+.18+i*(h-w*.5-.24)/10,w-.31,.076,.079,"flint")
    else:
        for i in (1,2):
            m.box(x,y-.219,z+h*i*.31,w-.284,.098,.081,"sand")


def tower(m,spire=False):
    w,d = (7.15,5.9) if spire else (6.56,6.42)
    m.box(0,0,-1.684,w,d,23.7,"limestone",.076)
    for i,z in enumerate((.15,6.94,13.751,20.37,21.872)):
        pad = .512 if i in (0,3) else .386
        m.box(0,0,z,w+pad,d+pad,.29,"cream",.059)
        m.box(0,0,z-.147,w+.224,d+.224,.155,"sand")
    for i in range(4):
        a=i*math.pi/2
        start=len(m.verts)
        width,y = (w,-d/2) if i%2==0 else (d,-w/2)
        for side in SIDES:
            x=side*(width/2-.39)
            for j in range(32):
                m.box(x,y,.64+j*.615+.017*(i%2),.64 if j%2 else .86,.186,.57,"cream" if j%3 else "sand")
            window(m,side*.896,y,14.72,1.645,4.672,True)
            m.box(side*2.47,y-.038,14.053,.418,.272,6.22,"cream")
        if spire:
            rod(m,(0,y+.09,10.48),(0,y-.148,10.48),1.173,"sand",20)
            rod(m,(0,y+.022,10.48),(0,y-.189,10.48),.925,"glass",20)
            for j in range(8):
                ang=j*math.pi/4
                rod(m,(.09*math.sin(ang),y-.204,10.48+.09*math.cos(ang)),(.918*math.sin(ang),y-.204,10.48+.918*math.cos(ang)),.048,"cream")
        else:
            window(m,0,y,8.062,2.086,4.23)
            pediment(m,0,y,12.46,2.694,.843)
        window(m,0,y,.264,2.647,5.168)
        if i==0:
            m.box(0,y-.234,.116,2.23,.15,3.754,"umber")
            for j in range(10):
                m.box(-.977+j*.217,y-.31,.128,.156,.047,3.56,"soot")
            for s in SIDES:
                m.box(s*.171,y-.334,1.403,.075,.143,.355,"bronze")
        for j in range(-4,5):
            m.box(j*.547,y-.059,20.751,.339,.171,.778,"flint")
        turn(m,start,0,0,math.cos(a),math.sin(a))
    if not spire:
        # Eight carved finials, alternating obelisk and urn profiles.
        for i in range(8):
            a=i*math.pi/4
            x,y=2.822*round(math.cos(a)),2.761*round(math.sin(a))
            m.box(x,y,22.14,1.343,1.315,1.22,"sand",.125)
            m.box(x,y,23.322,1.47,1.452,.237,"cream",.103)
            if i%2:
                lathe(m,x,y,[(23.519,.758),(23.776,.752),(23.94,.514),(27.39,.095),(27.531,.178),(27.79,.066)],"limestone",4)
            else:
                lathe(m,x,y,[(23.506,.588),(23.991,.338),(24.612,.694),(24.918,.596),
                            (25.124,.33),(25.21,.468),(25.706,.117)],"cream",12)
                for s in SIDES:
                    rod(m,(x+.63*s,y,23.5),(x+.431*s,y,24.526),.142,"sand",8)
        return
    for s in SIDES:
        for t in SIDES:
            lathe(m,s*2.922,t*2.392,[(22.11,.586),(23.394,.603),(23.562,.711),(26.922,.087)],"cream",4)
    lathe(m,0,0,[(22.085,2.93),(23.028,2.627),(23.327,2.874),(26.43,2.132),(26.862,2.33)],"lead")
    for i in range(8):
        a=i*math.pi/4
        x,y=math.cos(a),math.sin(a)
        lathe(m,1.671*x,1.671*y,[(26.78,.274),(27.114,.218),(29.628,.165),(30.38,.314)],"cream")
        rod(m,(x*2.624,y*2.624,23.137),(x*2.012,y*2.012,26.819),.075,"silver")
        rod(m,(x*1.65,y*1.65,30.403),(x*.099,y*.099,43.721),.046,"silver")
    lathe(m,0,0,[(26.778,.491),(28.718,.36),(29.846,.741),(30.271,2.228),(30.681,2.235),
                  (31.152,1.438),(43.744,.121),(44.028,.311),(44.624,.063),(45.729,.041)],"slate")
    lathe(m,0,0,[(43.7,.134),(44.066,.43),(44.428,.154)],"gold")
    slab_y(m,[(-1.03,45.022),(-1.034,45.579),(1.205,45.137)],-.065,.065,"gold")


def dunstan(m):
    footprint=[(5.83, -17.21), (6.49, -16.01), (7.99, -15.43), (9.48, -14.83), (10.41, -15.14), (10.76, -14.38), (9.74, -13.95), (8.86, -11.9), (11.47, -10.74), (11.19, -10.1), (12.07, -8.48), (13.35, -7.93), (14.28, -7.61), (12.55, -2.22), (7.67, 11.44), (6.64, 13.84), (3.37, 15.01), (-0.76, 13.31), (-1.61, 15.67), (-9.1, 13.03), (-8.57, 10.6), (-12.58, 8.91), (-13.39, 6.93), (-11.8, 1.88), (-12.73, 1.58), (-12.26, 0.05), (-11.8, -1.44), (-9.89, -6.08), (-8.78, -5.72), (-7.01, -9.92), (-4.24, -11.36), (-3.08, -14.68), (3.64, -11.93)]
    prism(m,footprint,-1.52,15.618,"sand")
    prism(m,footprint,15.582,16.026,"cream")
    lathe(m,0,.882,[(15.916,10.21),(19.536,2.947),(20.031,2.881),(20.947,.088)],"lead")
    for p,q in zip(footprint,footprint[1:]+footprint[:1]):
        length=math.dist(p,q)
        if length<3.46:continue
        first=len(m.verts)
        count=int(length/3.46)
        for j in range(count):
            x=(j+.5)*length/count
            window(m,x,0,4.07,2.302,8.675)
            pediment(m,x,0,12.671+.01*p[0],2.87,1.883)
            m.box(x-1.486,0,-.525,.624,1.044,17.33,"limestone",.051)
        turn(m,first,*p,(q[0]-p[0])/length,(q[1]-p[1])/length)
    # Fleet Street, projecting clock and bell-strikers beneath the octagonal lantern.
    start=len(m.verts)
    m.box(0,0,-1.274,6.87,7.74,26.6,"limestone",.062)
    for z in (1.13,9.281,16.921,24.717):
        m.box(0,0,z,7.294,8.14,.411,"cream",.115)
    for s in SIDES:
        m.box(s*3.17,-3.914,-.598,.828,1.019,26.613,"cream",.078)
        window(m,s*1.268,-3.87,18.242,2.143,5.79,True)
    window(m,0,-3.87,.14,3.632,6.819)
    m.box(0,-4.101,-.264,2.941,.292,4.226,"umber")
    m.box(0,-4.686,12.116,4.173,1.964,.294,"bronze")
    for s in SIDES:
        figure(m,1.177*s,-4.839,12.382,1.071,"prince")
        rod(m,(s*1.143,-5.094,13.412),(s*.561,-5.021,14.189),.059,"gold")
        if s==1:rod(m,(0,-3.89,7.802),(0,-6.269,12.091),.134,"iron",8)
        j=len(m.verts)
        clock(m,0,-.365,10.678,1.293)
        turn(m,j,0,-5.552,0,s)
    m.box(0,-5.552,10.559,.389,.838,1.593,"iron")
    m.box(0,-5.396,11.981,.455,3.219,.284,"iron")
    lathe(m,0,-4.912,[(13.431,.675),(13.563,.676),(13.945,.432),(14.318,.268),(14.456,.083)],"bronze")
    m.box(0,-4.844,14.381,3.983,2.114,.246,"cream")
    pediment(m,0,-5.802,14.603,4.151,1.713)
    lathe(m,0,0,[(25.151,3.709),(25.91,3.414),(36.123,3.017),(36.519,3.601),(37.324,3.19),(39.28,.091)],"sand")
    for j in range(8):
        k=len(m.verts)
        window(m,0,-2.984,26.021,2.103,9.824)
        for dx in (-.49,.49):
            m.box(dx,-3.142,26.313,.089,.201,8.48,"cream")
        lathe(m,1.253,-2.937,[(25.274,.322),(36.51,.343),(37.063,.504),(41.945,.048)],"cream",6)
        turn(m,k,0,0,math.cos(j*math.pi/4),math.sin(j*math.pi/4))
    turn(m,start,10.12,-11.674,math.cos(-.37),math.sin(-.37))

def watts(m):
    # The shelter, ceramic tablets and the seats on the garden side of Postman's Park.
    m.box(0,0,-.62,20.79,2.26,.775,"limestone")
    m.box(0,.516,.132,20.47,.472,2.521,"brick")
    m.box(0,.223,.594,20.322,.174,1.893,"blue")
    for bay in range(-3,4):
        x=bay*2.858
        for i in range(4):
            for j in range(4):
                u,z=x+(i-1.5)*.667,.679+.446*j
                m.box(u,.126,z,.646,.117,.421,"white" if i%2 else "cream",.018)
                if i+bay+4*j<3:continue
                rod(m,(u-.227,.093,z+.21),(u-.227,.043,z+.21),.062,"blue",8)
                for k in range(4):
                    m.box(u+.074,.059,z+.087+.071*k,.273 if k==3 else .369,.03,.027,"navy" if k<3 else "wine")
        for s in SIDES:
            m.box(x+s*.922,-.201,.11,.133,.572,.451,"umber")
        for r in range(4):
            m.box(x,-.457+.144*r,.539,2.578,.127,.068,"clay")
    for j in range(8):
        x=(j-3.5)*2.858
        m.box(x,-.867,.121,.165,.165,2.741,"umber",.014)
        for s in SIDES:
            rod(m,(x+s*.022,-.867,2.042),(x+.551*s,-.867,2.804),.072,"soot")
    m.box(0,-.862,2.708,21.334,.212,.299,"soot")
    inscription(m,"HEROIC SELF SACRIFICE",5.688,-.972,2.86,"cream",cap=.207)
    for j in range(11):
        y=-1.285+j*.227
        m.box(0,y,2.875+j*.074,21.756+.015*j,.276,.158,"clay" if j%2 else "brick")
    m.box(0,.753,2.42,20.425,.279,1.211,"umber")
    # Borders flanking a path to the shelter.
    for s in SIDES:
        m.box(5.684*s,-3.717,-.629,7.34,1.462,1.071,"stock",.076)
        m.box(5.684*s,-3.717,.407,7.543,1.583,.148,"cream",.057)
        for j in range(16):
            x=s*(2.316+.446*j)
            lathe(m,x,-3.713,[(.476+.016*(j%2),.345),(.798,.582),(.985+.113*(j%3),.219)],"leaf" if j%3 else "jade",7)
            for i in range(3):
                lathe(m,x+.19*(i-1),-4.085,[(.806+.012*i,.065),(.964+.045*i,.087),(1.035+.045*i,.042)],"wine" if j%2 else "light",6)


def monument(m,pose):
    high = pose=="soldier"
    for j,w in enumerate((2.424,2.113,1.824)):
        m.box(0,0,-.691 if j==0 else .21*j,w,w,.928 if j==0 else .227,"limestone",.122)
    top = 5 if high else 2.784
    m.rectangular(0,0,[(.593,1.681,1.681),(.819,1.681,1.681),(.932,1.52,1.52),
                        (top-.612,1.229,1.229),(top-.478,1.51,1.51),(top-.296,1.51,1.51)],"cream",.094)
    m.box(0,0,top-.32,1.403,1.398,.213,"sand",.083)
    m.box(0,0,top-.129,1.106,1.082,.153,"patina",.052)
    m.box(0,-.734,1.023,1.113,.212,.916,"bronze",.064)
    m.box(0,-.849,1.063,1.028,.064,.839,"patina",.047)
    lines={"hill":["ROWLAND HILL"],"angel":["ST MICHAEL"],"soldier":["ROYAL","FUSILIERS"]}[pose]
    for i,line in enumerate(lines):
        inscription(m,line,.952,-.884,1.757-.156*i,"light",cap=.114)
    for i in range(4 if high else 5):
        m.box(0,-.884,1.158+.091*i,.712 if i%2 else .593,.021,.027,"bronze")
    if high:
        for i in range(20):
            a=i*math.pi/10
            rod(m,(.412*math.cos(a),-.553+.01*(i%2),3.628+.412*math.sin(a)),(.412*math.cos(a),-.768+.01*(i%2),3.628+.412*math.sin(a)),.09,"bronze",8)
        rod(m,(0,-.591,3.562),(0,-.788,3.562),.157,"gold",12)
        for j in range(-2,3):
            rod(m,(j*.033,-.718+.012*j,3.591),(j*.069,-.718+.012*j,3.832-.031*abs(j)),.036,"gold",6)
    figure(m,0,0,top,1.421 if high else 1.318,pose)


def paul(m):
    for i in range(4):
        lathe(m,0,0,[(-.692 if not i else .189*i,2.39-.253*i),(.189*i+.213,2.39-.253*i)],"limestone",8)
    lathe(m,0,0,[(.742,1.352),(1.059,1.312),(1.304,1.153),(3.133,1.144),(3.359,1.342),(3.546,1.32)],"sand")
    lathe(m,0,0,[(3.451,1.127),(3.861,1.071),(4.011,.679),(4.229,.828),(4.465,.714),
                 (10.628,.582),(10.784,.774),(10.943,.683),(11.376,1.089),(11.623,1.045)],"cream",16)
    for i in range(8):
        j=len(m.verts)
        m.box(0,-1.054,1.462,.799,.146,1.296,"bronze",.04)
        for k in range(6):
            m.box(0,-1.131,1.63+k*.147,.554 if k<5 else .448,.027,.048,"light")
        rod(m,(0,-.563,10.872),(0,-.895,11.364),.115,"sand",6)
        turn(m,j,0,0,math.cos(i*math.pi/4),math.sin(i*math.pi/4))
    figure(m,0,0,11.601,1.471,"commerce")
    rod(m,(-.318,-.376,11.81),(-.274,-.382,14.864),.046,"gold",8)
    rod(m,(-.609,-.375,14.532),(.079,-.375,14.532),.056,"gold",8)


def fountain(m):
    m.box(0,.233,-.339,2.564,.714,.566,"flint",.073)
    arch(m,0,.377,.169,2.238,2.272,.46,"stone-pink")
    arch(m,0,-.075,.213,1.744,1.946,.136,"limestone")
    arch(m,0,-.18,.223,1.397,1.674,.106,"flint")
    for i in range(16):
        a,b=i*math.pi/16,(i+1)*math.pi/16
        rod(m,(.913*math.cos(a),-.085,1.241+.913*math.sin(a)),
              (.913*math.cos(b),-.091,1.241+.913*math.sin(b)),.052,"bronze",7)
    inscription(m,"1859",.372,-.223,1.991,"soot",cap=.093)
    rod(m,(0,-.221,1.282),(0,-.442,1.282),.109,"bronze",12)
    rod(m,(0,-.419,1.32),(0,-.569,1.147),.04,"gold",10)
    lathe(m,0,-.286,[(.156,.236),(.602,.299),(.716,.563),(.914,.609),(.959,.648)],"stone-pink",16)
    lathe(m,0,-.327,[(.927,.551),(.995,.531)],"glass",16)
    for s in SIDES:
        x=.794*s
        rod(m,(x,-.129,1.506),(x,-.327,1.506),.072,"bronze",8)
        rod(m,(x,-.298,1.515),(x,-.392,1.293),.015,"bronze",6)
        lathe(m,x,-.392,[(1.103,.074),(1.286,.098),(1.308,.106)],"silver")

BUILDERS={
    "holborn-viaduct":holborn,
    "st-mary-somerset":tower,
    "st-augustine-watling":lambda m:tower(m, True),
    "st-dunstan-west":dunstan,
    "watts-memorial":watts,
    "royal-fusiliers":lambda m:monument(m,"soldier"),
    "st-michael-cornhill-memorial":lambda m:monument(m,"angel"),
    "rowland-hill":lambda m:monument(m,"hill"),
    "st-pauls-cross":paul,
    "first-drinking-fountain":fountain,
}

if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("City Stone", .78, .035)
    MATERIALS[True] = make_material("City Glass", .32, .04)
    palette = PALETTE | {"oxblood":"92232e","patina":"283736","verdigris":"45665a","stone-pink":"ab877d"}
    for key, value in palette.items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0,2,4))
    manifest = Path(__file__).resolve().parents[2]/"game/assets/manifest/heritage.json"
    for entry in json.loads(manifest.read_bytes())["assets"]:
        name = entry["name"]
        if name in BUILDERS:
            site = entry["site"]
            m = KitMesh()
            BUILDERS[name](m)
            m.verts = [(x,y,z+site["ground"]) for x,y,z in m.verts]
            export(name,m,36000,site["bearing"])
