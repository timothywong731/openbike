"""Photo-checked London street elevations. Dimensions are local metres.
Photo sources and observations are recorded in content/landmarks/photographs.csv.
Build only observed features. The surveyed footprint closes unseen returns.
"""
import math
from city_landmarks import lathe, prism, rod, slab_y, pointed
from district_landmarks import arch
from _lettering import inscription


def pane(m, x, z, w, h, trim="limestone", frame="iron", curved=False, bars=2, y=0, glass="glass"):
    # Head and reveal are independent of the glazing bars.
    if curved:
        arch(m,x,y+.02,z-.07,w+.27,h+.21,.18,trim)
        arch(m,x,y-.098,z,w,h,.09,glass)
        h -= w/2
    else:
        m.box(x,y-.053,z-.08,w+.21,.196,h+.205,trim)
        m.box(x,y-.143,z,w,.079,h,glass,sheen=True)
    for i in range(1,bars):
        m.box(x+w*(i/bars-.5),y-.19,z-.01,.047,.05,h+.022,frame)
    m.box(x,y-.194,z+.62*h,w+.023,.061,.057,frame)
    m.box(x,y-.096,z-.138,w+.317,.357,.128,trim)


def gable(m,x,z,w,h,wall,trim,y=0):
    slab_y(m,[(x-w/2,z-.23),(x+w/2,z-.23),(x,z+h)],y-.12,y+.49,wall)
    for sign in (-1,1):
        rod(m,(x+sign*.016,y-.11,z+h+.009),(x+sign*w/2,y-.11,z),.14,trim,4)
    m.box(x,y-.135,z-.085,w+.14,.49,.173,trim)


def pier(m,x,z,h,r,colour="limestone",y=-.09):
    lathe(m,x,y,[(z,r*1.25),(z+.18,r*1.25),(z+.31,r),(z+h-.36,r*.86),
                 (z+h-.22,r*1.2),(z+h-.06,r*1.26),(z+h,r*1.26)],colour,10)


def rail(m,x,z,w,y):
    m.box(x,y,z,w,.14,.087,"iron")
    m.box(x,y,z+.858,w,.116,.093,"iron")
    n=round(w/.19)
    for j in range(n+1):
        m.box(x+w*(j/n-.5),y,z+.071,.037,.046,.823,"iron")


def entablature(m,x,z,w,stone):
    for rise,depth,height in ((0,.37,.225),(.215,.55,.091),(.292,.68,.15)):
        m.box(x,-depth*.36,z+rise,w+depth*.37,depth,height,stone)


def acton_baptist(m,w,h):
    # White stucco chapel. Three round-headed lights with low set-back wings.
    gable(m,0,h-.1,w*.681,2.62,"pale-stone","limestone")
    for side in (-1,1):
        m.box(side*w*.316,-.163,0,.475,.42,h,"limestone")
        m.box(side*w*.48,-.121,0,.47,.38,h-.052,"pale-stone")
        pane(m,side*w*.401,5.91,1.04,3.09,curved=True,bars=1)
        pane(m,side*w*.401,.02,1.5,3.97,curved=True,glass="soot")
        m.box(side*w*.4,-.11,h-.3,w*.19,.51,.24,"limestone")
        for i in range(5):
            m.box(side*w*.478,-.292,8.09+i*.24,.181,.09,.161,"lead")
    for x in (-3.27,0,3.27):
        pane(m,x,5.46,1.68,4.09,curved=True,bars=3)
        pane(m,x,.15 if x==0 else 1.28,2.25 if x==0 else 1.04,3.63 if x==0 else 2.16,
             curved=True,glass="soot" if x==0 else "glass")
    for x in (-1.68,1.68):
        pier(m,x,.015,2.52,.19,"white",-.28)
    for i in range(17):
        a=i*math.pi/16
        rod(m,(1.67*math.cos(a),-.086,2.49+1.67*math.sin(a)),
            (1.91*math.cos(a),-.086,2.49+1.91*math.sin(a)),.161,"limestone",6)
    for j in range(67):
        m.box((j-33)*.169,-.125,4.48,.112,.33,.191,"blue")
    m.box(0,-.068,4.73,w*.92,.39,.14,"limestone")
    for side in (-1,1):
        m.box(5.55*side,-.175,.03,.092,.12,4.5,"blue")
        m.box(3.25*side,-.04,.55,.79,.15,.481,"iron")
    rod(m,(0,-.074,h+.92),(0,-.262,h+.92),.354,"slate",16)


def acton_centre(m,w,h):
    # The retained King's Rooms facade in front of the modern pool.
    for z in (3.92,4.34,9.27,h-.66):
        m.box(0,-.102,z,w+.03,.35,.171,"limestone")
    for i in range(-3,4):
        x=i*2.87
        if i:
            for z,hh in ((.59,2.79),(4.89,3.82),(9.99,2.63)):
                pane(m,x,z,1.46,hh)
                m.box(x,-.131,z+hh-.087,.211,.32,.498,"limestone")
        else:
            for z,hh in ((4.9,3.73),(9.85,2.94)):
                for j in (-1,1):
                    pane(m,j*.536,z,.834,hh,bars=1)
            pane(m,x,.08,2.32,3.25,glass="soot")
            gable(m,x,3.28,3.45,1.12,"limestone","pale-stone",-.204)
    for sign in (-1,1):
        for x in (1.61,4.34,7.22,9.98):
            m.box(x*sign,-.13,4.53,.46,.41,h-5.12,"brick")
            for j in range(9):
                m.box(x*sign,-.18,4.61+j*.996,.49,.38,.214,"limestone")
    entablature(m,0,h-.48,w,"limestone")
    m.box(0,-.026,h-.22,3.8,.42,1.53,"brick")
    for side in (-1,1):
        m.box(1.58*side,-.104,h-.51,.414,.72,2,"limestone")
    m.box(0,-.11,h+1.23,4.04,.87,.29,"limestone")
    m.box(0,-.08,h+1.51,2.85,.81,.25,"copper")


def chinese_church(m,w,h):
    # Shaftesbury Avenue, former Soho Baptist Chapel. Narrow twin brick piers.
    for side in (-1,1):
        x=side*w*.361
        m.box(x,-.225,-.1,3.08,.56,h+2.62,"brick")
        for dx in (-1.41,1.41):
            m.box(x+dx,-.45,-.04,.28,.29,h+2.73,"umber")
        gable(m,x,2.87,2.64,1.36,"sand","umber",-.58)
        pane(m,x,.04,1.98,2.811,"cream","soot",True,2,-.55,"stock")
        for j in (-1,1):
            for z in (4.75,9.13):
                pane(m,x+j*.62,z,.48,3.29,"umber","iron",True,1,-.502)
        rod(m,(x,-.32,13.37),(x,-.592,13.37),.34,"cream",12)
        for j in range(4):
            m.box(x+(j-1.5)*.878,-.195,h+2.436,.461,.59,.51,"brick")
    for i in (-1,0,1):
        for z,hi in ((.03,1.82),(2.83,2.77),(6.96,5.93 if not i else 4.91)):
            pane(m,i*1.367,z,1.016,hi,"umber","black",True,3)
        for z in (2.08,5.93):
            m.box(i*1.341,-.079,z,1.135,.233,.733,"sand")
    for side in (-1,1):
        for j in range(8):
            m.box(side*2.38,-.079,.25+1.42*j,.201,.244,1.406,"umber")


def dyson(m,w,h):
    for z in (1.13,5.92,12.21,h-.78):
        entablature(m,0,z,w,"limestone")
    m.box(0,-.047,-.32,w-.11,.185,6.29,"limestone")
    bays=max(5,2*round((w-5)/7)+1)
    pitch=(w-5.9)/(bays-1)
    for i in range(1,bays//2+1):
        for side in (-1,1):
            x=side*(2.89+(i-.5)*pitch)
            for z,hh in ((1.68,3.27),(7.1,4.24),(13.22,3.54)):
                pane(m,x,z,pitch*.619,hh,"limestone","white",z<2,4,-.15 if z<2 else 0)
                for j in range(3):
                    m.box(x,-.36 if z<2 else -.189,z+.51+j*.52,pitch*.61,.057,.036,"white")
    for side in (-1,1):
        m.box(side*2.52,-.15,5.52,.73,.54,h-5.81,"limestone")
        for z in (7.19,13.23):
            pane(m,side*1.68,z,.75,3.41,"limestone","white")
        pier(m,side*1.161,6.79,4.16,.177)
    for z in (7.13,13.21):
        pane(m,0,z,1.876,3.46,"limestone","white",False,4)
    pane(m,0,.01,3.691,5.29,"flint","iron",True,2,-.16)
    for j in range(15):
        a=math.pi*j/14
        rod(m,(1.92*math.cos(a),-.249,3.46+1.92*math.sin(a)),
            (2.49*math.cos(a),-.249,3.46+2.49*math.sin(a)),.214,"limestone",5)
    for j in range(15):
        x=(j-7)*.26
        m.box(x,-.17,11.15,.268,.535,1.322-.18*x*x,"limestone")
    for j in range(round(w/.35)):
        m.box(.19-w/2+j*.35,-.15,h-1.13,.14,.52,.375,"limestone")


def irish(m,w,h):
    # Deep brick piers around a two-storey glazed base and pale residential floors.
    n=7 if w>25 else 3
    pitch=w/n
    m.box(0,-.066,-.31,w-.1,.21,7.72,"soot")
    for j in range(n):
        x=pitch*(j-(n-1)/2)
        for z in (.12,3.81):
            pane(m,x,z,pitch-.553,3.18,"soot","iron",False,3,-.184,"blue")
        for z in (8.12,11.35,14.58,17.81):
            pane(m,x,z,pitch*(.43 if j%3==0 else .715),2.08,"flint","iron",bars=2)
        for i in range(14):
            m.box(x+(i-6.5)*pitch/14,-.15,3.39,.095,.18,.291,"umber")
    for i in range(n+1):
        m.box((i-n*.5)*pitch,-.196,-.06 if n>3 else -.098,.451,.53,7.45 if n>3 else 7.426,"soot")
    m.box(0,-.09,7.41,w-.1,.376,.292,"flint")


def hamilton(m,w,h):
    # Five axes at No. 4. The three east bays bow out over the railings.
    stride=w/5
    for j in range(5):
        x=(j-2)*stride
        y=(0,0,-.73,-1.13,-.73)[j]
        m.box(x,y/2+.041,.04,stride-.012,.19-y,h-3.289,"limestone")
        for z in (5.64,11.61,16.68,h-3.17):
            entablature(m,x,z,stride,"limestone")
            for i in range(8):
                m.box(x+(i-3.5)*stride/8,y-.22,z-.21,.177,.351,.219,"cream")
        for z,hh,ww in ((.61,3.63,1.46),(6.35,4.42,2.19),(12.45,3.54,1.976),(17.26,1.33,1.724)):
            door=j==1 and z<1
            pane(m,x,0 if door else z,2.45 if door else ww,4.84 if door else hh,
                 "flint","black",door or z==6.35,4,y-.06,"black" if door else "glass")
            if not door:
                for i in range(1,int(hh/.68)):
                    m.box(x,y-.265,z+.55*i,ww-.051,.068,.036,"iron")
        for side in (-1,1):
            for z,high in ((6.15,5.39),(12.08,4.55),(17.14,1.817)):
                pier(m,x+side*1.37,z,high,.149,"limestone",y-.155)
        if j>=2: rail(m,x,5.98,stride-.046,y-.445)
        if j!=1: rail(m,x,.17,stride-.04,-1.66)
        m.box(x,-.028,h-3.13,1.956,.742,2.46,"lead")
        pane(m,x,h-2.98,1.461,2.06,"iron","iron",bars=3,y=-.423)
    for x in (-4.77,-1.96):
        pier(m,x,.034,4.943,.168,"flint",-.189)
    entablature(m,-stride,4.914,3.28,"flint")


def brazil(m,w,h):
    # Cockspur Street, graphite shop floor and metal framed windows.
    m.box(0,-.054,-.217,w-.31,.24,6.91,"soot")
    for j in range(7):
        x=(j-3)*w/7
        pane(m,x,.14,2.865,5.46,"soot","black",bars=4,y=-.182)
        offset=-.58 if j in (1,5) else 0
        if offset:
            m.box(x,-.29,6.47,3.32,.79,17.53,"limestone")
        for z in (7.36,11.55,15.74,20.32):
            pane(m,x,z,2.437,3.322,"limestone","iron",False,3,offset-.113)
            if z==15.74 and j in (0,2,4,6):
                m.box(x,-.34,z-.248,2.926,1.034,.249,"flint")
                rail(m,x,z-.02,2.748,-.748)
        for i in range(6):
            m.box(x,-.24,24.02+i*.234,2.96,.51,.163,"limestone")
        pane(m,x,26.32,1.921,2.542,"limestone","iron",True)
    for z in (6.66,19.46,25.47,h-.391):
        entablature(m,0,z,w,"limestone")
    for j in range(8):
        m.box((j-3.5)*w/7,-.138,6.98,.44,.65,17.157,"limestone")
    for j in range(7):
        m.box((j-3)*.49,-.786,4.85-.037*(j-3)**2,.481,1.833,.153,"blue")
    rod(m,(-3.31,0,12.34),(-3.31,-2.83,14.38),.054,"silver",8)
    m.box(-3.31,-2.202,12.568,.052,1.337,1.297,"jade")


FRONTS = {
    "acton-baptist": ("pale-stone",acton_baptist,[0]),
    "acton-centre": ("brick",acton_centre,[0]),
    "brazil-embassy": ("limestone",brazil,[0]),
    "dyson-school": ("brick",dyson,[1,0]),
    "irish-cultural-centre": ("sand",irish,[0,1]),
    "aeronautical-society": ("limestone",hamilton,[0]),
    "chinese-church": ("umber",chinese_church,[0]),
}


# On sloping station sites only the passenger entrance sits at the upper
# street level. Lifting the whole shell would also raise the track side.
RAISED_FRONTS = {"shepherds-bush-rail": 2, "fenchurch-station": 2, "high-street-kensington-station": 2}


def build(m,name,site,orient):
    outline,h=site["outline"],site["eaves"]
    colour,make,edges=FRONTS[name]
    if make==lister:
        h=18.571
    if make==barnabas_apses:
        # The outer wall steps down to let the curved chapels stand clear.
        prism(m,outline,-1.47,5.286,colour)
        prism(m,[(x*.706,y*.693-1.28) for x,y in outline],5.207,h,colour)
    elif make==gateway:
        prism(m,outline,-1.47,-.251,colour)
        prism(m,outline[:2]+outline[5:],-.278,9.46,colour)
    elif make==portland:
        prism(m,outline,-1.47,h,colour)
        m.rectangular(0,0,[(h-.164,18.94,23.68),(h+2.463,14.63,18.94)],"slate",3.9)
    elif make==fenchurch:
        prism(m,outline,-1.47,14.086+site['entranceRise'],colour)
        # Keep the taller upper block clear of the west clock gable.
        prism(m,[(x*.85,y*.85) for x,y in outline],14.025+site['entranceRise'],h,"soot")
    elif make==kensington_high:
        prism(m,outline,-1.47,h+site["entranceRise"],colour)
    elif make==west_kensington:
        prism(m,outline,-1.47,5.011,colour)
        prism(m,[(x*.53,y*.53) for x,y in outline],4.948,h,"soot")
    elif make==hamilton:
        prism(m,outline,-1.47,h-3.18,colour)
        prism(m,[(x*.966,y*.966) for x,y in outline],h-3.215,h,"slate")
    else:
        prism(m,outline,-1.47,h,colour)
    if make==chinese_church:
        prism(m,outline,h-.016,h+1.23,colour)
    for i in edges:
        start=len(m.verts)
        w=math.dist(outline[i],outline[(i+1)%len(outline)])
        make(m,w,h)
        if make==cyprian and i==1:
            m.rectangular(0,19.62,[(h-.166,w-.516,38.651),(h+5.292,.617,38.119)],"slate",.135)
        if RAISED_FRONTS.get(name) == i:
            m.verts[start:] = [(x, y, z + site["entranceRise"]) for x, y, z in m.verts[start:]]
        orient(m,outline,i,start)


# Each string describes the observed street elevation from left to right.
# Storeys run upwards. No signage, towers, badges or other details are inferred
# from the name, use, or category of a building.
def measured(m, w, h, wall, trim, storeys, details):
    n=len(storeys)
    base=h/(n+.23)*1.23 if n>1 else h
    for floor,row in enumerate(storeys):
        level=0 if not floor else base+(floor-1)*(h-base)/(n-1)
        height=base if not floor else (h-base)/(n-1)
        dx=(w-.48)/len(row)
        if floor==0 and "base" in details:
            m.box(0,-.044,-.172,w-.057,.184,height+.104,details["base"])
        for j,symbol in enumerate(row):
            if symbol=="-":
                continue
            x=(j+.5-len(row)/2)*dx
            door=symbol in "deu"
            deep=symbol in "bB"
            shop=symbol in "ged"
            y=-.654 if deep else -.174 if not floor and "base" in details else 0
            if deep:
                m.box(x,-.213,level-.023,dx-.082,.831,height-.003,trim)
            ratio={"l":.32,"s":.48,"w":.62,"b":.75,"B":.84,"t":.74,"p":.53,
                   "a":.59,"A":.769,"g":.899,"e":.846,"d":.687,"u":.717,"r":.831,"o":.775}[symbol]
            width=min(dx*ratio,dx-.352)
            z=level+(.032 if door else height*(.054 if shop else .323 if symbol=="r" else .184))
            hi=height*(.86 if door else .78 if shop else .365 if symbol=="r" else .692)
            curved=symbol in "aApuB" and width<1.58*hi
            bars=1 if symbol=="l" else 4 if symbol in "to" else 3 if symbol in "bpBg" else 2
            pane(m,x,z,width,hi,trim,details.get("frames","iron"),curved,bars,y,
                 "black" if door else "blue" if shop else "glass")
            if sum(map(len,storeys)) <= 40:
                # Model the projecting sill, glazing rebate and inner frame.
                jamb=hi-width/2 if curved else hi
                frame=details.get("frames","iron")
                for sign in (-1,1):
                    m.rectangular(x+sign*(width*.5-.048),y-.189,
                        [(z+.012,.104,.101),(z+.088,.104,.101),(z+.112,.072,.084),
                         (z+jamb-.072,.072,.084),(z+jamb-.048,.105,.106),
                         (z+jamb-.017,.105,.106)],frame,.014)
                if curved:
                    for a in range(12):
                        t0,t1=math.pi*a/12+.004,math.pi*(a+1)/12-.004
                        section=[(x+r*math.cos(t),z+jamb+r*math.sin(t)) for r,t in
                                 ((width*.5+.019,t0),(width*.5+.086,t0),
                                  (width*.5+.086,t1),(width*.5+.019,t1))]
                        slab_y(m,section,y-.237,y-.061,trim)
                else:
                    m.box(x,y-.201,z+hi-.081,width-.182,.093,.068,frame,.012)
                if door:
                    for sign in (-1,1):
                        m.box(x+sign*.152,y-.23,z+.87,.048,.161,.42,"silver",.009)
                else:
                    m.rectangular(x,y-.192,[(z-.229,width+.17,.25),(z-.175,width+.17,.25),
                         (z-.134,width+.273,.328),(z-.082,width+.273,.328)],trim,.033)
        if floor in details.get("bands",()):
            entablature(m,0,level+height-.412,w-.215,trim)
    for pos,span,rise in details.get("gables",()):
        gable(m,w*pos,h-.031,span*w,rise,wall,trim)
    if "front" in details:
        m.box(0,-.174,base*.862,w-.111,.542,base*.139,details["front"])
    if "canopy" in details:
        reach=details["canopy"]
        m.box(0,-reach*.48,base*.835,w-.212,reach,.179,"lead")
        m.box(0,-reach*.94,base*.825,w-.242,.232,.338,trim)
    if "columns" in details:
        count=details["columns"]
        for j in range(count):
            x=(j/(count-1)-.5)*(w-.81)
            pier(m,x,base+.052,h-base-.205,min(.282,w/(count*8)),trim,-.084)
    if "stone" in details:
        for i in range(1,10):
            m.box(0,-.115,base*i/10,w-.101,.096,.047,"flint")
    if "dentils" in details:
        count=min(70,round(w/.349))
        for j in range(count):
            m.box((j+.5-count/2)*(w-.14)/count,-.171,h-.681,.163,.429,.25,trim)
    if "roof" in details:
        roof=details["roof"]
        for j in range(roof):
            x=w*((j+.5)/roof-.5)
            m.box(x,.711,h-.081,1.739,1.972,1.645,"slate")
            pane(m,x,h+.09,1.224,1.238,"lead","iron",bars=2,y=-.279)
    if "balcony" in details:
        for i in details["balcony"]:
            z=base+(h-base)/(n-1)*(i-1)
            m.box(0,-.343,z-.18,w-.145,.946,.152,trim)
            rail(m,0,z-.05,w-.287,-.742)
    if "stripes" in details:
        for i in range(1,details["stripes"]+1):
            m.box(0,-.052,h*i/(details["stripes"]+1),w-.194,.171,.117,trim)
    if "piers" in details:
        for p in details["piers"]:
            m.box(p*w,-.083,-.041,.386,.529,h+.086,trim)
    if "gate" in details:
        # Vertical wrought bars and two cross rails behind the arch.
        for j in range(-19,20):
            x=w*.016*j
            height=h*.84-1.75*(j/19)**2
            rod(m,(x,-.226,.051),(x,-.226,height),.028,"iron",8)
        for z in (1.72,3.1):
            m.box(0,-.236,z,w*.622,.074,.088,"iron")
    if "cladding" in details:
        colours=details["cladding"]
        for i,c in enumerate(colours):
            m.box(w*((i+.5)/len(colours)-.5),-.253,base+.125,.42,.464,h-base-.24,c)


def conway(m,w,h):
    # The tripartite high windows sit above the rusticated entrance surround.
    for i in (-1,0,1):
        pane(m,i*w*.109,h*.748,w*.083,h*.188,"sand","white",bars=3)
        pane(m,i*w*.098,.052,w*.073,h*.273,"umber","copper",glass="black")
    pane(m,0,h*.345,w*.278,h*.32,"flint","white",True,6)
    for sign in (-1,1):
        for j in range(10):
            m.box(sign*.177*w,-.179,j*h*.071,w*.064,.569,h*.069,"flint",.03)
        x=sign*w*.178
        lathe(m,x,-.138,[(h*.7,.303),(h*.728,.349),(h*.753,.176),(h*.78,.111),
                            (h*.793,.256),(h*.815,.142),(h*.826,.052)],"white",12)
    for i in range(-4,5):
        x=i*w*.029
        end=h*.665-1.21*(i/4)**2
        rod(m,(x,-.215,h*.352),(x,-.215,end),.022,"white",10)
    for row in (.406,.472):
        m.box(0,-.218,row*h,.28*w,.054,.041,"white")
    for i in (-1,0,1):
        for sign in (-1,1):
            rod(m,(i*w*.098+sign*.124,-.194,.82),(i*w*.098+sign*.124,-.194,1.397),.027,"copper",10)
    entablature(m,0,h*.689,w*.411,"limestone")
    gable(m,0,h-.05,w*.415,1.21,"umber","sand")


def chapel(m,w,h):
    gable(m,-.149*w,h-.075,.685*w,2.065,"brick","white")
    gable(m,.358*w,h-.048,.302*w,1.247,"brick","white")
    pane(m,.342*w,h*.465,w*.256,h*.486,"white","white",True,6)
    pane(m,-.158*w,.053,w*.211,h*.495,"white","iron",False,4,glass="blue")
    for sign in (-1,1):
        x=(-.158+sign*.157)*w
        m.box(x,-.13,-.016,.644,.631,h*.634,"white",.028)
        m.box(x,-.147,h*.582,.996,.792,.42,"white",.046)
    for j in range(24):
        x=w*(-.365+j*.018)
        lathe(m,x,-.642,[(2.094,.036),(2.173,.036),(2.216,.067),(2.334,.013)],"iron",8)
        x=w*(-.365+j*.018)
        rod(m,(x,-.642,.031),(x,-.642,2.155),.024,"iron",8)
    for z in (.31,1.862):
        m.box(-.162*w,-.621,z,w*.455,.122,.076,"iron")
    for x in (-.398,.072):
        m.box(x*w,-.475,-.1,.621,1.143,2.592,"brick",.025)
        m.box(x*w,-.505,2.432,.733,1.294,.197,"white",.025)


def elevation(wall,trim,levels,**details):
    return (wall,lambda m,w,h: measured(m,w,h,wall,trim,levels.split(),details),[0])


def tooley(m,w,h):
    # The 1877 station at 139?141 has one projecting bay and two engine doors.
    span=w/4
    for i in range(4):
        x=(i-1.5)*span
        y=-.603 if i==0 else 0
        if i==0:
            m.box(x,-.204,-.15,span-.028,.743,h+.31,"brick")
        for z in (5.58,9.61):
            for side in (-1,1):
                pane(m,x+side*.603,z,.873,2.753,"umber","white",True,2,y)
        if i in (0,3):
            gable(m,x,h,span,3.579,"brick","umber",y)
            for side in (-1,1):
                pane(m,x+side*.607,h-.034,.82,1.971,"umber","white",True,2,y)
            for j in (-1,0,1):
                pane(m,x+j*.91,.918,.652,2.67,"umber","white",False,2,y if i==0 else -.461)
            if i:
                m.box(x,-.178,.011,3.155,.563,3.84,"brick")
                m.box(x,-.298,3.784,3.346,.79,.48,"umber",.084)
        else:
            pane(m,x,.033,span*.831,4.765,"umber","black",True,3,glass="black")
            m.box(x,.493,h-.18,1.486,1.14,1.82,"brick")
            pane(m,x,h+.047,.923,1.45,"umber","white",y=-.121)
            gable(m,x,h+1.612,1.684,.653,"slate","slate")
            for j in range(11):
                m.box(x+(j-5)*.342,-.229,h-.656,.171,.512,.26,"brick")
    m.box(0,-.076,4.663,2*span-.19,.297,.642,"sand")
    inscription(m,"FIRE BRIGADE STATION",2*span-.494,-.24,4.98,"black",font="sans",cap=.32)
    for x in (-span,span,w*.452):
        m.box(x,2.62,h-.1,.974,1.16,4.376,"brick")
        m.box(x,2.62,h+3.962,1.199,1.294,.201,"umber")
        for i in (-1,0,1):
            rod(m,(x+i*.298,2.62,h+4.11),(x+i*.298,2.62,h+4.787),.12,"brick",10)


def beit(m,w,h):
    # Prince Consort Road runs along the south edge, opposite the courtyard.
    m.box(0,-.068,-.08,w-.018,.218,4.381,"limestone")
    for z in (4.22,5.71,11.62,h-.461):
        entablature(m,0,z,w,"limestone")
    for i in range(-13,14):
        x=i*w/27
        if not i:
            pane(m,x,.018,2.871,3.869,"flint","iron",True,2,glass="black")
            continue
        for z in (6.248,9.146,12.152):
            pane(m,x,z,1.09,1.844,"limestone","white",bars=3)
        pane(m,x,4.818,.96,.56,"limestone","white")
        if i%3==0:
            pane(m,x,.943,2.491,2.777,"pale-stone","white",True,4,y=-.178)
        elif i%3==1:
            rod(m,(x,-.151,2.773),(x,-.273,2.773),.457,"iron",16)
    m.box(0,-.134,6.08,4.569,.426,6.392,"pale-stone")
    for x in (-1.9,1.9):
        pier(m,x,6.021,6.304,.291,"limestone",-.378)
    for z in (6.277,9.169):
        pane(m,0,z,1.38,1.917,"limestone","white",True,3,-.373)
    gable(m,0,12.25,5.107,1.403,"limestone","flint",-.406)


def waterloo_ambulance(m,w,h):
    # Grey panels, dark window bands and a cantilevered service wing.
    m.box(0,-.079,-.07,w-.131,.228,h*.273,"soot")
    for level in range(3):
        z=h*(.353+.218*level)
        for j in range(18):
            if j in (5,6,10): continue
            x=w*(j-8.5)/18
            pane(m,x,z,w/18-.332,h*.113,"soot","iron",bars=3)
    for i in (5,10,16):
        m.box((i/18-.5)*w,-.134,0,.272,.417,h+.29,"flint")
    m.box(-w*.31,1.645,h-.106,4.456,3.77,1.609,"flint")
    for x in (-w*.33,-w*.21):
        rod(m,(x,.718,h-.127),(x,.718,h+4.14),.059,"iron",8)


FRONTS.update({
    "tooley-fire-brigade": ("brick", tooley, [0]),
    "embassy-of-ireland": elevation("limestone","flint","ssud aaa www sss",
        base="flint",stone=True,bands=(0,1,2,3),dentils=True,roof=3),
    "iran-embassy": elevation("white","limestone","wwd www www sss",
        base="white",stone=True,bands=(0,2,3),balcony=(1,),frames="white"),
    "the-builders-arms": elevation("white","limestone","ggdg www www",
        base="soot",front="black",frames="white",canopy=1.062,bands=(1,2),dentils=True),
    "the-groucho-club": elevation("white","white","ggedgg sssss sssss",
        base="black",front="soot",bands=(2,)),
})

def doubletree(m,w,h):
    # Bayswater Road hotel. Long strip windows stop at a full-height white pier.
    for side,pitch,count in ((-.138,w*.708/7,7),(.412,w*.171/2,2)):
        for i in range(count):
            x=side*w+(i-(count-1)/2)*pitch
            for j in range(7):
                z=h*(.023+j*.142)
                m.box(x,-.051,z,pitch-.015,.194,h*.093,"iron")
                for sign in (-1,1):
                    m.box(x+sign*pitch*.242,-.145,z+.046,pitch*.451,.064,h*.087,"glass",sheen=True)
    for i in range(7):
        m.box(0,-.063,h*(.125+i*.142),w-.037,.166,.041,"flint")
    for j in range(3):
        x=(j-1)*w*.211-.082*w
        lathe(m,x,-1.22,[(3.548,1.457),(3.598,1.45),(4.376,.087)],"white",8)
        rod(m,(x,-1.22,.025),(x,-1.22,4.44),.042,"silver",8)


def hilton(m,w,h):
    measured(m,w,h,"brick","sand",["-ggggggggggggggg","-bwwbwbbwbbwbwwb","-bwwbwbbwbbwbwwb",
               "-bwwbwbbwbbwbwwb","-bwwbwbbwbbwbwwb"],dict(base="sand",bands=(0,1,3,4),frames="white"))
    gable(m,-w*.23,h-.17,w*.223,3.712,"brick","sand")
    # Rounded corner over the arcade and the smaller glazed lantern.
    x,y=2.338-w/2,1.691
    lathe(m,x,y,[(.02,2.685),(h,2.685),(h+.19,2.873),(h+.34,2.808),
          (h+.46,2.139),(h+2.68,2.139)],"brick",24)
    lathe(m,x,y,[(h+2.56,2.18),(h+3.27,1.957),(h+3.85,1.542),
          (h+4.193,.986),(h+4.4,.091)],"silver",24)
    for j in range(5):
        z=4.67+j*4.077
        radius=2.152 if j==4 else 2.696
        lathe(m,x,y,[(z-.16,radius+.165),(z+.046,radius+.165),(z+.138,radius)],"sand",24)
        for i in range(8):
            a=math.pi*(.977+i/12)
            ztop=z+(1.67 if j==4 else 3.421)
            left=a+.045
            right=a+.225
            for dz in (z+.17,ztop-.044):
                rod(m,(x+radius*math.cos(left),y+radius*math.sin(left),dz),
                    (x+radius*math.cos(right),y+radius*math.sin(right),dz),.063,"cream",6)
            rod(m,(x+radius*math.cos(a+.135),y+radius*math.sin(a+.135),z+.154),
                (x+radius*math.cos(a+.135),y+radius*math.sin(a+.135),ztop),.247,"glass",6)


def kingsway(m,w,h):
    m.box(0,-.049,-.22,w-.032,.141,h*.332,"flint")
    for i in range(5):
        m.box(0,-.107,i*.696,w-.055,.07,.031,"soot")
    for j in range(-8,9):
        m.box(j*w/18,-.112,.05,.023,.056,3.372,"soot")
    for x,ww in ((-.211*w,1.684),(.073*w,3.542)):
        m.box(x,-.119,-.12,ww+.34,.182,3.237,"iron")
        m.box(x,-.202,-.079,ww,.097,3.005,"black")
    m.box(0,-.074,h*.636,w*.661,.23,2.679,"soot")
    for i in range(-10,11):
        m.box(i*w*.03,-.275,h*.642,.111,.572,2.583,"pale-stone",.023)
    m.box(0,-.173,h*.371,w*.343,.465,2.371,"iron")
    for i in range(25):
        m.box((i-12)*.204,-.414,h*.379,.024,.079,2.212,"black",.005)
    for row in range(14):
        m.box(0,-.436,h*.382+.164*row,5.037,.053,.032,"iron",.006)
    for j in (-1,1):
        rod(m,(j*2.27,-.489,h*.39),(j*.13,-.489,h*.559),.109,"black")
    m.box(0,-1.247,h*.522,.201,2.679,.338,"soot")
    m.box(0,-1.225,h*.553,.352,2.707,.073,"iron")


def citizen(m,w,h):
    m.box(0,-.031,-.079,w-.049,.118,4.087,"iron")
    for i in range(20):
        x=(i-9.5)*w/20
        for j in range(7):
            if j in (4,5) and i>=17:continue
            if j==6 and i>=16:continue
            z=4.06+(j-1)*(h-4.06)/6 if j else .096
            m.box(x,-.097,z,w/20-.123,.181,3.695,"glass",sheen=True)
        m.box(x-w*.023,-.247,.051,.117,.529,h-.083,"iron")
    m.box(w*.424,-.207,h-11.518,w*.15,.528,7.581,"limestone")
    for z in (3.67,15.12,h-4.17):
        m.box(0,-.174,z,w-.062,.773,.438,"white")
    m.box(0,-.864,3.33,w-.193,1.825,.363,"cream")
    inscription(m,"CITIZENM HOTEL",7.04,-1.799,3.50,"black",font="sans",cap=.241)


FRONTS.update({
    "doubletree-by-hilton-hotel-london-hyde-park": ("white", doubletree, [0]),
    "hilton-hyde": ("brick", hilton, [0]),
    "kingsway-exchange": ("umber", kingsway, [0]),
    "citizen-tower": ("iron", citizen, [0]),
    "hotel-oliver": elevation("stock","limestone","dww www www sss", base="limestone",stone=True,
                              bands=(0,2,3),frames="white",dentils=True,roof=3),
})

def bevis(m,w,h):
    # The entrance wall is shorter than the adjoining elevation.
    count=3 if w<20 else 5
    for i in range(count):
        x=w*((i+.5)/count-.5)
        pane(m,x,5.469,2.104,6.226,"limestone","iron",True,4)
        for j in range(1,7):
            m.box(x,-.207,5.47+.699*j,2.131,.043,.043,"iron")
        if count!=3 or i!=1:
            pane(m,x,1.357,2.027,2.683,"limestone","iron",True,4)
        else:
            pane(m,x,.036,2.791,4.208,"limestone","black",glass="black")
            for sign in (-1,1):
                pier(m,x+sign*1.641,.011,4.158,.222,"limestone",-.457)
            entablature(m,x,4.128,3.817,"limestone")
            arch(m,x,-.174,3.115,3.228,2.108,.449,"limestone")
    m.box(0,-.054,4.693,w-.115,.229,.178,"pale-stone")
    entablature(m,0,h-.991,w-.303,"limestone")


def holborn_exchange(m,w,h):
    # High Holborn. Flanking doors and a gridded glass block screen.
    for i in range(14):
        m.box(0,-.073,.586*i,w-.017,.241,.541,"flint")
    m.box(0,-.193,1.743,w*.436,.133,5.478,"glass")
    for j in range(-10,11):
        m.box(j*w*.021,-.254,1.731,.057,.105,5.512,"silver")
    for j in range(13):
        m.box(0,-.263,1.765+.447*j,w*.442,.093,.049,"silver")
    for side in (-1,1):
        x=side*w*.348
        pane(m,x,.018,1.672,4.217,"flint","iron",False,1,-.242,"black")
        entablature(m,x,4.391,2.64,"limestone")
        for j in (-1,1):
            m.box(x+j*.985,-.26,-.071,.416,.585,4.463,"flint")
    for i in range(-2,3):
        x=i*w*.172
        for z,hh in ((8.946,3.983),(13.933,4.443),(19.94,2.834)):
            pane(m,x,z,1.874,hh,"flint","iron",False,3)
            for j in range(1,6):
                m.box(x,-.211,z+hh*j/6,1.883,.038,.04,"iron")
        entablature(m,x,18.539,2.324,"flint")
        for sign in (-1,1):
            m.box(x+sign*1.093,-.149,13.622,.19,.511,4.987,"flint")
        m.box(x,.651,h-.06,1.785,1.626,1.517,"lead")
        pane(m,x,h+.105,1.313,1.122,"lead","iron",y=-.18)
    for z in (8.017,23.619,h-.493):
        entablature(m,0,z,w-.067,"flint")


def pavilion(m,w,h):
    # Watling Street. Tall pale piers and bronze upper mullions.
    measured(m,w,h,"limestone","flint",["ggdgg","ttttt","ttttt","ttttt"],
             dict(base="black",front="iron",frames="iron",bands=(1,2,3)))
    for i in range(5):
        x=(i-2)*w/5
        m.box(x,-.203,4.167,.071,.157,h-4.461,"copper")
        if i: rail(m,x,.181,w/5-.055,-.673)
        if i!=4: pier(m,x+w*.1,.035,3.713,.141,"cream",-.373)
    inscription(m,"THE PAVILION END",w*.547,-.466,3.851,"gold",cap=.297)


def hamleys(m,w,h):
    # Street banners and red awnings. Seasonal light curtains omitted.
    measured(m,w,h,"limestone","pale-stone",["ggdggdg","wwwwwww","wwwwwww","wwwwwww"],
             dict(base="soot",front="cream",frames="iron",bands=(1,2,3),balcony=(1,)))
    for i in range(-3,4):
        x=i*w/7
        for j in range(8):
            m.box(x,-.324-.147*j,3.214-.089*j,w/7-.213-.006*j,.192,.125,"wine")
        m.box(x,-1.407,2.319,w/7-.248,.124,.296,"wine")
    for x,text in ((0,"HAMLEYS"),(-w*.284,"TOYS"),(w*.284,"TOYS")):
        inscription(m,text,w*.177,-.463,3.792,"wine",x=x,cap=.315)
    for i in (-1,1):
        x=i*w*.241
        rod(m,(x,.005,6.04),(x,-1.591,7.447),.034,"iron",8)
        m.box(x,-1.297,5.607,.042,.836,1.562,"wine")


def bush_rail(m,w,h):
    # Two different faces. The shopping centre side has horizontal cladding.
    if w>40:
        for i in range(20):
            m.box(0,-.059,i*h/20,w-.041,.147,h/20-.021,"silver" if i%4 else "flint")
        for i in range(-7,8):
            x=i*w/15
            m.box(x,-.145,.127,2.605,.166,2.278,"glass",sheen=True)
            m.box(x,-.292,2.467,2.737,.727,.131,"iron")
            for j in range(4):
                m.box(x+.553*(j-1.5),-.242,.104,.05,.049,2.342,"silver")
        return
    for i in range(14):
        x=(i+.5-7)*w/14
        for z in (.069,3.566):
            m.box(x,-.079,z,w/14-.047,.204,3.271,"glass",sheen=True)
            m.box(x-w/28+.032,-.154,z-.016,.051,.173,3.307,"silver")
        m.box(x,-.164,3.326,w/14-.024,.491,.226,"white")
    for j in (-1,1):
        m.box(j*w*.297,-.257,3.384,3.546,.362,.188,"gold")
        for i in (-1,1):
            m.box(j*w*.297+i*.768,-.245,1.118,1.486,.192,.138,"silver")
    for i in range(32):
        x=(i-15.5)*w/32
        m.box(x,-.662,7.319-abs(x)*.114,w/32-.007,1.836,.743,"white")


FRONTS.update({
    "bevis-marks": ("umber",bevis,[0,1]),
    "holborn-exchange": ("limestone",holborn_exchange,[0]),
    "the-pavilion-end": ("limestone",pavilion,[0]),
    "hamleys": ("limestone",hamleys,[0]),
    "shepherds-bush-rail": ("silver",bush_rail,[0,2]),
})

# Fitted bay sequences from individual photographs. Repeated openings use
# multiplication only along a single measured row.
FRONTS.update({
    "baker-post-office": elevation("stock","limestone","eggeg wwwww wwwww wwwww",
        base="white",frames="white",bands=(0,3),piers=(-.48,.48)),
    "beit-hall": ("brick", beit, [15]),
    "bethesda-baptist": elevation("white","limestone","gdeg ssss",
        frames="white",canopy=.93,bands=(1,)),
    "castelnau-library": elevation("umber","white","gggeggg sssss",
        base="pale-stone",frames="white",canopy=.842),
    "chelsea-methodist": elevation("brick","limestone","aaau aaap",
        gables=((.292,.406,2.298),(-.316,.295,1.43)),piers=(-.48,-.163,.118,.48)),
    "church-house": elevation("umber","limestone","AAuAA",
        stripes=2,piers=(-.48,.48)),
    "coningham-arms": elevation("stock","cream","gdgg aaa www",front="jade",
        base="jade",bands=(0,1,2),dentils=True,roof=2),
    "cutlers-hall": elevation("brick","clay","sds tt wwwww",
        bands=(0,2),piers=(-.48,-.16,.16,.48),dentils=True),
    "devon-mansions": elevation("stock","pale-stone","wwdwww wwbbww wwbbww wwbbww wwbbww wwwwww",
        frames="white",bands=(0,4,5),roof=3),
    "embassy-of-japan": elevation("limestone","pale-stone","swsuwws wwwwwww wwwwwww sssssss rrrrrrr",
        roof=7,columns=8,stone=True,base="limestone",bands=(0,2,4),dentils=True),
    "fashion-museum": elevation("clay","clay","--e----- sssss---",piers=(-.435,.36)),
    "french-protestant-church-of-london": elevation("brick","umber","uuu aaa -p-",
        piers=(-.48,-.301,.301,.48),gables=((0,.644,3.984),),bands=(0,)),
    "holy-redeemer": elevation("brick","limestone","-dd- waw",piers=(-.469,.469),
        gables=((0,.985,2.685),),bands=(0,1),dentils=True,stripes=5),
    "jubilee-market": elevation("limestone","jade","gegegege oooo",canopy=1.319,
        bands=(1,),frames="white",piers=(-.48,-.239,0,.239,.48)),
    "middle-temple-gatehouse": elevation("brick","limestone","udu www www",
        base="flint",bands=(0,2),columns=4,gables=((0,.917,1.7),),frames="white",dentils=True),
    "noel-coward-theatre": elevation("pale-stone","limestone","ggedegg wwwwwww wwwwwww",
        columns=8,canopy=1.518,bands=(0,2),dentils=True,gables=((0,.594,2.847),)),
    "odeon-kensington": elevation("umber","soot","geeggeeg rrrr ---",
        canopy=1.39,front="navy",bands=(2,)),
    "passmore-edwards-cottage-hospital": elevation("umber","white","bdb www",
        frames="white",bands=(1,),roof=3,piers=(-.476,.476)),
    "queen-alexandra": elevation("brick","sand","swudws bwwbbt bwwbbt wwwwww",
        bands=(0,2),gables=((-0.31,.348,3.214),(.314,.321,2.23)),stripes=4),
    "queen-elizabeth-building": elevation("umber","limestone","ssdss sssss sssss sssss",
        frames="white",base="limestone",bands=(0,3)),
    "rosewood-london": elevation("limestone","pale-stone","aaauaaa www-www wwwwwww wwwwwww sssssss",
        columns=8,base="limestone",bands=(0,3,4),stone=True,dentils=True,roof=7),
    "royal-opera-arcade": elevation("flint","limestone","u",piers=(-.431,.431),dentils=True,gate=True),
    "royal-mines": elevation("limestone","pale-stone","sssdssssdssssdsssss wwwwwwwwwwwwwwwwwww",
        bands=(0,1),columns=20,base="limestone",stone=True,dentils=True),
    "sir-john-soane-s-museum": elevation("limestone","cream","auaua aaa lll rrr",
        bands=(1,3),balcony=(1,),columns=4),
    "brown-bear": elevation("stock","white","ggde ssss ssss",front="black",
        frames="white",bands=(2,),base="soot"),
    "defectors-weld": elevation("stock","pale-stone","ggdeg wwwww wwwww",
        base="soot",bands=(0,2),piers=(-.472,.472),dentils=True),
    "giraffe-house": elevation("stock","sand","aaauaaa",bands=(0,),piers=(-.472,.472)),
    "golden-fleece": elevation("stock","cream","gdegg ttttt wwwww wwwww",
        front="black",frames="white",roof=5,bands=(1,2,3),balcony=(2,3)),
    "hand-flower": elevation("pale-stone","limestone","gdeg aaaw",front="black",
        gables=((-0.25,.471,1.973),(.223,.412,2.166)),bands=(1,)),
    "horse-guardsman": elevation("brick","pale-stone","auaa tttt tttt",
        base="limestone",frames="white",bands=(0,2),roof=3,piers=(-.47,.47)),
    "hound": elevation("brick","sand","wwdww wwtww",
        gables=((0,.304,1.786),),frames="white",bands=(0,1),piers=(-.47,-.16,.16,.47)),
    "old-deanery": elevation("umber","white","sssdsss sssssss",bands=(0,1),frames="white",roof=4),
    "the-old-shades": elevation("limestone","cream","e b b t",
        gables=((0,.95,1.912),),front="black",bands=(0,2),dentils=True,balcony=(1,)),
    "packhorse": elevation("umber","cream","ggdegg wwrrww",gables=((-0.31,.355,2.1),),
        roof=2,front="black",base="soot"),
    "salvation-army-hq": elevation("glass","silver","gggeggg ggggggg ggggggg ggggggg",
        frames="jade",bands=(0,),piers=(-.48,-.31,-.16,0,.16,.31,.48)),
    "two-temple-place": elevation("limestone","sand","bssdssb btttttb",
        frames="iron",bands=(0,1),dentils=True,piers=(-.48,-.35,.35,.48)),
    "zoological-society": elevation("soot","limestone","wwdww wwwww",
        columns=6,base="sand",bands=(0,1),dentils=True),
    "barons-keep": elevation("umber","sand","wwwwdwwww wwwwwwwww wwwwwwwww wwwwwwwww",
        balcony=(1,2,3),frames="white",bands=(3,)),
    "blackfriars-station-south-entrance": elevation("lead","silver","-eee- ggggg ggggg",
        stripes=27,front="navy"),
    "central-synagogue-london": elevation("limestone","flint","aaaaad",piers=(-.48,.307,.48)),
    "chiswick-town-hall": elevation("stock","sand","auaaa ttttt",bands=(0,1),
        dentils=True,piers=(-.483,-.286,.296,.483),gables=((-0.32,.304,2.123),)),
    "coin-street-neighbourhood-centre": elevation("soot","iron","ggeggeggge gggggggggg gggggggggg",
        cladding=("gold","stock","cream","clay","sand","gold","clay","stock","cream","gold")*2),
    "consulate-general-of-france": elevation("white","limestone","sssdsss wwwwwww sssssss sssssss",
        balcony=(1,),base="limestone",bands=(0,1,3),stone=True),
    "embassy-of-afghanistan": elevation("limestone","cream","wwuww wbwbw wwwww wwwww rrrrr",
        columns=6,base="limestone",bands=(0,3,4),stone=True,dentils=True),
    "embassy-of-the-netherlands": elevation("brick","limestone","wwwuwww wwwwwww wwwwwww wwwwwww wwwwwww",
        bands=(0,1,2,3,4),frames="white",balcony=(2,3,4),piers=(-.47,.47)),
    "institut-francais-du-royaume-uni": elevation("brick","clay","pppppp",gables=((0,.987,2.771),),frames="white"),
    "lyceum-tavern": elevation("white","pale-stone","egd sss sss sss",
        front="soot",bands=(3,),base="umber",piers=(-.461,.461)),
    "mall-tavern": elevation("white","iron","gdeg wwww wwww",front="black",
        base="pale-stone",piers=(-.468,-.224,.247,.464),frames="white",bands=(2,)),
    "orange-street-congregational-church": elevation("white","limestone","sds -w-",
        gables=((0,.968,2.425),),bands=(0,1),columns=2,piers=(-.423,.423),dentils=True),
    "thames-house": elevation("limestone","flint","aaauaaa wwwwwww wwwwwww wwwwwww wwwwwww sssssss",
        stone=True,base="limestone",bands=(0,4,5),piers=(-.434,-.127,.126,.432)),
    "the-bear-staff": elevation("stock","cream","ged www ss",front="black",bands=(0,1),
        base="soot",dentils=True,piers=(-.448,.448)),
    "the-cambridge": elevation("brick","pale-stone","ggdeg wwwww wwwww wwwww",
        front="black",base="soot",bands=(0,1,2,3),roof=3),
    "the-hop-pole": elevation("white","limestone","ggdg w-w",
        front="iron",base="soot",frames="white",bands=(1,)),
    "waterloo-ambulance-station": ("flint", waterloo_ambulance, [4]),
})

FRONTS.update({
    "conway-red-lion": ("umber", conway, [0]),
    "hammersmith-station": elevation("sand","flint","geeg gggg ----", piers=(-.451,.442),base="soot",bands=(1,2)),
    "haymarket-hotel": elevation("white","limestone","ssddsssssss wwwwwwwwwww sssssssssss", base="limestone",stone=True,columns=12,bands=(0,2),dentils=True),
    "milestone-hotel": elevation("umber","brick","uaaua bwwbb bwwbb wwwws wwwww", frames="white",gables=((-0.35,.276,2.35),(.283,.377,3.1)),stripes=4),
    "the-cumberland-hotel": elevation("limestone","pale-stone","gggeeggeegggg wwwwwwwwwwwww wwwwwwwwwwwww wwwwwwwwwwwww wwwwwwwwwwwww sssssssssssss", columns=14,bands=(0,4,5),dentils=True,roof=7),
    "1-millbank": elevation("brick","limestone","aawauwaa ttwbwbtt ttwbwbtt wwswswsw", frames="white",bands=(0,1,3),roof=4),
    "charing-cross-library": elevation("brick","limestone","auauaa wwwwww bwwbww wsswss", base="flint",stone=True,bands=(0,3),dentils=True,frames="white"),
    "embassy-of-the-philippines": elevation("white","limestone","aua www www sss", base="limestone",stone=True,balcony=(1,),bands=(0,3),frames="white"),
    "hotel-strand-continental": elevation("flint","pale-stone","geeg wwww wwww wwww ssbs", base="soot",bands=(0,2,4),roof=3,piers=(-.444,.444)),
    "market-tavern": elevation("cream","limestone","gedg ssss ssss", base="soot",front="black",bands=(2,),piers=(-.48,.48),dentils=True),
    "opera-tavern": elevation("white","limestone","gdg wwb wwb", front="wine",base="soot",bands=(1,2),piers=(-.458,.458)),
    "oriental-club": elevation("pale-stone","white","ssuduss wwwwwww wwwwwww", base="limestone",stone=True,columns=8,bands=(0,2),dentils=True),
    "the-clarence-centre": elevation("soot","white","gggeggggg ooooooooo ooooooooo", bands=(0,1,2),frames="white",piers=(-.46,-.17,.15,.46)),
    "the-lamb-and-flag": elevation("stock","cream","gedg sss sss", base="umber",front="wine",frames="white",bands=(0,)),
    "the-leinster-arms": elevation("white","pale-stone","gedeg wwwww sssss", base="soot",front="black",bands=(0,2),frames="white",piers=(-.462,.462)),
    "the-old-ship": elevation("limestone","white","gedgg wwwww sssss", base="umber",front="black",bands=(2,),frames="white"),
    "the-portland-hospital": elevation("pale-stone","flint","ggedgg ssssss ssssss ssssss ssssss ssssss ssssss", base="slate",stripes=6),
    "the-theodore-bullfrog": elevation("stock","limestone","gdeg ttwt", frames="white",front="iron",bands=(0,1)),
    "the-wilton-arms": elevation("cream","pale-stone","gdeg ssss ssss", base="black",frames="white",bands=(2,)),
    "the-z-hotel-victoria": elevation("sand","limestone","auauau wwwwww wwwwww wwwwww wwwwww", base="flint",stone=True,bands=(0,3,4),dentils=True,roof=6),
    "wax-chandlers-hall": elevation("umber","limestone","wuw lll lll", base="limestone",bands=(0,2),columns=4,frames="white"),
    "whites": elevation("limestone","white","ssdss aaaaa", balcony=(1,),columns=6,bands=(0,1),dentils=True),
    "zetland-arms": elevation("white","limestone","gged wwww wwww", base="black",front="wine",bands=(0,2)),
    "botanist-kew": elevation("cream","iron","ggdegg wwwwww", base="soot",front="black",bands=(1,),frames="white"),
    "cavalry-club": elevation("white","limestone","wwdww wwwww sssss", columns=6,balcony=(1,),bands=(0,2),dentils=True,frames="white"),
    "caxton-hall": elevation("brick","umber","ttudtt bbttbb bbttbb", gables=((-0.334,.28,3.255),(.306,.29,2.845)),bands=(0,2),piers=(-.474,-.177,.177,.474)),
    "columbia-hotel": elevation("white","limestone","gggedgggg wwwwwwwww wwwwwwwww sssssssss sssssssss", columns=10,balcony=(1,),bands=(0,4),frames="white"),
    "covent-garden-station": elevation("wine","white","eeggee AAA", base="wine",front="navy",frames="white",bands=(0,1)),
    "doubletree-ealing": elevation("umber","flint","ssdswsss ssssssss ssssssss ssssssss", bands=(3,),frames="white"),
    "ealing-centre": elevation("brick","white","gggeeggegggee ttttttttttttt ttttttttttttt ttttttttttttt", canopy=1.828,base="soot",frames="white",bands=(3,)),
    "embassy-of-france": elevation("limestone","pale-stone","wwudww wwwwww wwwwww wwwwww ssssss", base="limestone",stone=True,bands=(0,3,4),dentils=True,roof=4),

    "evelina-hospital": elevation("brick","silver","-ggggg- -ggggg- -ggggg- -ggggg- -ggggg-", piers=(-.372,.372),bands=(4,)),
    "mechanical-engineers": elevation("limestone","sand","ttaautta wwwwwwww ssssssss", columns=9,dentils=True,bands=(0,2),roof=5),
    "lillywhites": elevation("limestone","pale-stone","gedggged wwwwwwww wwwwwwww ssssssss", base="flint",stone=True,bands=(0,3),columns=9,dentils=True),
    "london-elizabeth": elevation("white","pale-stone","eguge wwwww wwwww sssss sssss", balcony=(1,),columns=6,bands=(0,4),frames="white"),
    "monument-exchange": elevation("flint","limestone","aauaa wwwww wwwww wwwww sssss", columns=6,bands=(0,3,4),base="limestone",stone=True),
    "morpeth-arms": elevation("white","limestone","edg www www", base="soot",front="wine",bands=(0,2)),
    "new-testament": ("brick", chapel, [0]),
    "adelaide-putney": elevation("pale-stone","white","gdeg www", base="jade",front="jade",gables=((-0.283,.408,2.12),(.302,.362,1.92)),dentils=True),
    "queens-chapel": elevation("limestone","pale-stone","ssudss wwwwww", columns=7,piers=(-.46,.46),gables=((0,.818,2.82),),bands=(1,),dentils=True),
    "rose-crown": elevation("umber","cream","dee bbb www", front="black",frames="white",bands=(0,2),gables=((0,.467,1.654),)),
    "bush-telephone-exchange": elevation("brick","limestone","wwuw wwww ssss", frames="white",bands=(2,),roof=3),
    "southwark-police": elevation("stock","cream","sssudsss ssssssss", bands=(1,),frames="white"),
    "swedenborg-house": elevation("soot","limestone","swds wwws ssss ssss", base="limestone",stone=True,frames="white",bands=(0,3)),
    "beehive": elevation("brick","sand","gdeg www www", front="black",base="umber",piers=(-.466,.466),bands=(1,2),dentils=True),
    "bollo-acton": elevation("stock","white","gedgg wwwww", base="soot",front="iron",frames="white",bands=(1,)),
    "castle-holland-park": elevation("pale-stone","cream","gedg sss", base="soot",front="black",bands=(0,1),dentils=True),
    "champion-notting-hill": elevation("pale-stone","white","gdeg sss sss", base="soot",front="iron",frames="white",bands=(2,)),
    "churchill-arms": elevation("white","cream","ggdeg wwwww", base="umber",front="jade",bands=(1,),piers=(-.477,.477)),
    "the-clarence": elevation("brick","limestone","gge aaa www sss", front="iron",frames="white",bands=(0,2,3)),
    "the-dixon-hotel": elevation("brick","limestone","uww www wwa sss", base="pale-stone",stone=True,bands=(0,3)),
    "glassblower": elevation("white","limestone","gdeg wwww wwww ssss", front="wine",base="iron",bands=(0,3),dentils=True),
    "gunnersbury-pub": elevation("umber","stock","ggdegg ssssss ssssss", front="soot",frames="white",bands=(1,2)),
    "the-lamb-brewery": elevation("stock","soot","gwed www", front="black",base="soot",bands=(1,),piers=(-.468,.468)),
    "london-library": elevation("limestone","pale-stone","wwduww wwwwww wwwwww ssssss", columns=7,base="limestone",stone=True,bands=(0,3),dentils=True),
    "the-photographers-gallery": elevation("brick","iron","gge tt- tt- --- ---", front="black",base="soot",piers=(-.482,.482)),
    "roebuck-richmond": elevation("stock","cream","gdeg wwww", base="soot",front="wine",frames="white",bands=(0,1),dentils=True),
    "nursing-college": elevation("limestone","pale-stone","aaaaauaaaaa wwwwwwwwwww wwwwwwwwwww sssssssssss", columns=12,base="limestone",stone=True,bands=(0,3)),
    "the-royal-society-of-arts": elevation("limestone","white","ssuduss wwwwwww wwwwwww", columns=8,bands=(0,2),gables=((0,.421,2.064),),dentils=True),
    "ship-borough": elevation("stock","cream","gdg www aaa sss", base="iron",front="black",frames="white",bands=(3,)),
})


def prince_charles(m,w,h):
    for level in range(4):
        z=4.28+level*2.82
        for j in range(12):
            x=(j-5.5)*w/12
            pane(m,x,z,w/12-.29,1.696,"soot","iron",bars=2)
        for side in (-1,1):
            m.box(side*(w*.5-.19),-.078,z-.65,.35,.38,2.835,"flint")
    for j in range(9):
        pane(m,(j-4)*w/9,.07,w/9-.28,2.864,"iron","iron")
    # Deep light box, changeable copy tracks and a narrow projecting poster blade.
    m.box(0,-.981,3.106,w-.309,2.22,.419,"iron")
    m.box(0,-1.905,3.484,w-.382,.349,2.171,"light")
    for i in range(8):
        m.box(0,-2.083,3.54+i*.295,w-.453,.051,.034,"flint")
    for z in (3.479,5.609):
        m.box(0,-1.963,z,w-.298,.452,.112,"black")
    m.box(0,-1.861,2.755,w-.396,.524,.492,"black")
    inscription(m,"PRINCE CHARLES CINEMA",w*.653,-2.142,2.835,"white",font="sans",cap=.309)
    m.box(-w*.409,-.972,5.577,.413,1.975,5.543,"iron")
    for i in range(3):
        m.box(-w*.408,-1.105,5.822+i*1.753,.434,1.491,1.538,"soot")


def unicorn(m,w,h):
    corner=w*.31
    x=(w-corner)*.5
    for i in range(14):
        a=w*((i+.5)/14-.5)
        m.box(a,-.148,.032,w/14-.026,.341,8.849,"glass",sheen=True)
        m.box(a+w/28-.033,-.287,0,.059,.144,8.924,"iron")
    for z in (2.91,5.92,8.835):
        m.box(0,-.281,z,w-.047,.214,.103,"iron")
    m.box(x,-.162,8.854,corner-.058,.495,h-8.786,"white")
    m.box(x,-.385,h-2.65,corner*.815,.172,2.095,"black")
    inscription(m,"UNICORN",corner*.694,-.492,h-2.114,"white",font="sans",x=x,cap=.974)
    length=w-corner
    m.box(-corner/2,-.563,3.215,length-.01,1.239,h-3.894,"soot")
    for j in range(69):
        m.box(-corner/2,-1.163,3.279+j*.186,length-.023,.126,.058,"iron")
    for j in range(8):
        pane(m,-corner/2+(j-3.5)*length*.099,3.889,length*.099-.213,2.489,"iron","iron",y=-1.191)
    m.box(-corner/2,-1.096,3.519,length*.847,2.442,.373,"white")


def bosnia(m,w,h):
    measured(m,w,h,"soot","soot",["ss--ss","tttttt","wwwwww","aaaaaa"],{"frames":"umber"})
    for j in range(6):
        x=w*(j-2.5)/6
        for z,d in ((5.412,.825),(8.131,.415)):
            m.box(x,-.139,z,w/6-.871,.321,d,"pale-stone")
    for i in range(8):
        m.box(0,-1.748+.224*i,-.08-i*.011,4.028-i*.016,.362,.18+.155*i,"limestone")
    m.box(0,-.052,1.144,2.729,.194,2.078,"umber")
    for x in (-.64,.64):
        for z in (1.276,1.963):
            m.box(x,-.149,z,1.101,.084,.571,"soot")
    m.box(0,-.332,3.092,w-.139,1.019,.336,"limestone")
    rail(m,0,3.414,w-.311,-.757)
    for x in (-2.21,2.21):
        m.box(x,-.421,2.681,.301,.969,.473,"limestone")
        rod(m,(x,-1.783,.916),(x,.085,1.999),.054,"iron",8)


def chile(m,w,h):
    measured(m,w,h,"brick","limestone",["bb-bb","bbwbb","bbwbb","bbwbb","bbwbb"],
             {"base":"limestone","frames":"white","bands":(0,4)})
    for sign in (-1,1):
        for j in range(22):
            m.box(sign*w*.124,-.193,4.06+j*.602,.439,.471,.449,"sand")
        pier(m,sign*1.55,.058,3.793,.214,"limestone",-.461)
        for j in range(3):
            m.box(sign*2.47,-.086,4.15+j*4.241,.162,.201,4.239,"iron")
    pane(m,0,.102,2.355,3.44,"limestone","umber",curved=True,glass="umber")
    for i in (-1,1):
        for j in range(3):
            m.box(i*.562,-.202,.248+j*.649,.913,.227,.517,"soot")
    m.box(0,-.348,3.737,3.892,.961,.205,"limestone")


def mongolia(m,w,h):
    measured(m,w,h,"brick","white",["dwwwwwww","wwwwwwww","wwwwwwww"],
             {"base":"white","frames":"white","balcony":(1,),"bands":(1,2)})
    for j in range(28):
        m.box((j-13.5)*w/28,-.258,6.847,.297,.141,.252,"limestone")
    for j in range(9):
        m.box((j-4)*w/8.27,-.334,3.373,.186,.755,.481,"limestone")
    m.box(0,.431,h-.113,6.74,1.251,1.863,"brick")
    for x in (-1.52,0,1.52):
        pane(m,x,h+.091,1.172,1.289,"white","white",y=-.201)
    entablature(m,0,h+1.629,6.81,"white")


def melaka(m,w,h):
    measured(m,w,h,"stock","limestone",["---","ss","ss"],{"base":"white","frames":"white"})
    for i in range(3):
        x=(i-1)*w*.282
        m.box(x,-.201,.028,w*.274,.14,2.679,"cream")
        pane(m,x,1.11,w*.211,1.227,"cream","cream",bars=3,y=-.283)
        for j in range(3):
            m.box(x,-.479,1.159+j*.352,w*.224,.051,.047,"white")
            m.rectangular(x+(j-1)*.287,-.29,[(.109,.239,.087),(.149,.211,.055),
                          (.83,.211,.055),(.878,.249,.089)],"limestone",.02)
        m.box(x,-.288,2.523,w*.238,.092,.172,"iron")
    for sign in (-1,1):
        x=sign*1.952
        rail(m,x,.197,.632,-1.081)
        for j in range(5):
            a=x+(j-2)*.133
            rod(m,(a,-1.08,.118),(a,-1.08,2.174),.03,"iron",8)
            lathe(m,a,-1.08,[(2.14,.059),(2.196,.066),(2.314,.013)],"iron",8)
        for z in (.29,1.86):
            m.box(x,-1.081,z,.722,.069,.079,"iron")
        m.box(sign*1.723,-.506,.032,.171,1.133,2.205,"iron")


def sun_inn(m,w,h):
    measured(m,w,h,"cream","cream",["dgggd","www"],{"frames":"white","bands":(1,)})
    m.box(0,-.285,3.112,w-.053,.779,.451,"iron")
    m.box(0,-.418,3.501,w*.312,.274,.704,"black")
    inscription(m,"SUN INN",w*.254,-.577,3.679,"gold",font="sans",cap=.382)
    for i in range(3):
        x=(i-1)*(w-.48)/3
        for z in (4.511,4.929,5.623):
            m.box(x,-.212,z,(w-.48)*.207,.051,.047,"white")
        m.box(x,-.313,4.061,2.466,.609,.281,"umber")
        for j in range(12):
            m.box(x+(j-5.5)*.19,-.278,4.319,.193,.27,.146+(j%3)*.09,"leaf")
    m.rectangular(0,2.378,[(h-.134,w,5.166),(h+1.362,w-.512,.23)],"slate")
    for x in (w*.124,w*.408):
        m.box(x,2.498,h+.676,.684,.738,1.259,"soot")
        m.box(x,2.498,h+1.847,.81,.843,.142,"sand")
        for dx in (-.168,.168):
            lathe(m,x+dx,2.5,[(h+1.971,.126),(h+2.378,.11),(h+2.406,.124)],"clay",10)


def strathmore(m,w,h):
    if w>30:
        measured(m,w,h,"white","pale-stone",["swwwwwwwwwwd","wwwwwwwbbbbw","wwwwwwwbbbbw",
                 "wwwwwwwwwwww","aaaaaaaaaaaa"],{"bands":(0,2,4),"dentils":True,"frames":"white"})
    else:
        measured(m,w,h,"white","pale-stone",["wwdww","wbwbw","wbwbw","wwwww","aaaaa"],
                 {"bands":(0,2,4),"dentils":True,"frames":"white"})
    x=w*.445 if w>30 else 0
    for sign in (-1,1):
        pier(m,x+sign*1.46,.044,3.284,.157,"white",-1.355)
        m.box(sign*(w/2-.334),-.132,.02,.531,.416,h-.195,"white")
        for j in range(29):
            m.box(sign*(w/2-.334),-.239,j*.492,.649,.322,.376,"pale-stone")
    m.box(x,-.804,3.225,3.791,1.957,.296,"white")
    rail(m,x,3.498,3.622,-1.716)


FRONTS.update({
    "embassy-of-bosnia-and-herzegovina": ("soot",bosnia,[0]),
    "embassy-of-chile": ("brick",chile,[0]),
    "embassy-of-mongolia": ("brick",mongolia,[0]),
    "house-left-behind": ("stock",melaka,[1]),
    "prince-charles-cinema": ("soot",prince_charles,[0]),
    "strathmore-hotel": ("white",strathmore,[0,1]),
    "the-sun-inn": ("cream",sun_inn,[0]),
    "unicorn-theatre": ("white",unicorn,[0]),
})


def holland_park(m,w,h):
    # The entrance canopy sits between two canted bays. Each bay has a
    # balustraded top, with an individual dormer above each of the three axes.
    measured(m,w,h,"white","limestone",["-d-","-w-","www"],
             {"stone":True,"bands":(0,2),"frames":"white"})
    for sign in (-1,1):
        cx=sign*w*.326
        section=[(cx-1.627,.117),(cx-1.073,-1.112),(cx+1.073,-1.112),(cx+1.627,.117)]
        prism(m,section,-.057,10.465,"white")
        for i in range(3):
            ax,ay=section[i]
            bx,by=section[i+1]
            dx,dy=bx-ax,by-ay
            length=math.hypot(dx,dy)
            start=len(m.verts)
            for z in (.416,6.14):
                pane(m,0,z,length*.697,3.509,"limestone","white",bars=3 if i==1 else 1)
            for z in (4.97,10.061):
                m.box(0,-.078,z,length+.063,.435,.274,"limestone")
            rail(m,0,10.294,length-.131,-.138)
            m.verts[start:]=[((ax+bx)/2+(x*dx-y*dy)/length,(ay+by)/2+(x*dy+y*dx)/length,t)
                             for x,y,t in m.verts[start:]]
    m.box(0,-.69,3.606,3.011,1.685,.19,"iron")
    gable(m,0,3.81,2.974,.673,"iron","iron",-1.389)
    for side in (-1,1):
        pier(m,side*1.258,.059,3.656,.069,"iron",-1.324)
    rail(m,0,h-.069,w-.391,-.157)
    m.rectangular(0,1.453,[(h-.086,w-.079,3.279),(h+1.943,w-1.348,1.744)],"slate")
    for j in (-1,0,1):
        x=j*w*.317
        m.box(x,.262,h-.15,1.991,1.378,2.414,"white")
        pane(m,x,h+.263,1.202,1.648,"limestone","white",True,y=-.436)
        entablature(m,x,h+2.093,2.061,"white")


def passmore(m,w,h):
    # Central projecting entrance and the two reading rooms on Borough Road.
    if w<6:
        pane(m,0,.026,2.291,3.767,"brick","umber",True,3,glass="umber")
        pane(m,0,5.106,2.678,4.385,"sand","white",True,5)
        for sign in (-1,1):
            m.box(sign*1.995,-.109,.016,.675,.517,h-.264,"brick")
            for i in range(6):
                m.box(sign*1.995,-.369,8.41+i*.389,.717,.196,.066,"clay")
        gable(m,0,h-.198,w-.063,1.621,"brick","clay")
        m.box(0,-.253,4.187,3.154,.652,.379,"sand")
        return
    measured(m,w,h,"brick","sand",["www","www"],{"frames":"white","bands":(0,)})
    for j in (-1,1):
        m.box(j*(w/2-.622),-.122,.033,1.059,.52,h-.201,"brick")
    for z in (1.008,4.231,5.486,9.89):
        m.box(0,-.224,z,w-.097,.328,.115,"limestone")
    m.rectangular(0,2.719,[(h-.425,w-.111,6.087),(h+2.037,w-.247,.211)],"slate")


def arts(m,w,h):
    # Four red fanlights below paired brick oriels on Great Newport Street.
    m.box(0,.033,h-.202,w-.088,1.131,4.239,"umber")
    for i in range(4):
        x=w*(i-1.5)/4
        pane(m,x,.091,2.37,2.992,"iron","umber",bars=3)
        pane(m,x,4.158,2.445,3.206,"brick","wine",curved=True,bars=2)
        for j in (-1,0,1):
            rod(m,(x,-.247,6.14),(x+j*.841,-.247,7.205-abs(j)*.371),.046,"wine",6)
    for j in (-1,1):
        x=j*w*.237
        m.box(x,-.327,7.629,w*.357,.699,5.944,"umber")
        for z in (7.991,10.797):
            for p in (-1,1):
                pane(m,x+p*1.053,z,1.688,2.153,"brick","wine",y=-.681)
        m.box(j*w*.473,-.522,3.89,.764,1.125,4.944,"iron")
        for i,letter in enumerate("ARTS"):
            inscription(m,letter,.585,-1.099,7.66-i*1.094,"white",font="sans",x=j*w*.473,cap=.756)
    m.box(0,-.562,3.079,w-.284,1.372,1.074,"iron")
    entablature(m,0,13.588,w-.163,"soot")


def lyceum(m,w,h):
    # Six fluted shafts project clear of the recessed entrance wall.
    span=w*.894
    for j in range(5):
        x=(j-2)*span/5
        pane(m,x,.127,3.098,4.646,"limestone","iron",bars=3)
        pane(m,x,6.256,2.973,4.933,"limestone","iron",curved=True,bars=4)
    for i in range(6):
        x=span*(i/5-.5)
        pier(m,x,.02,12.365,.981,"pale-stone",-2.946)
        for j in range(20):
            a=math.tau*j/20
            rod(m,(x+.983*math.cos(a),-2.946+.983*math.sin(a),.431),
                  (x+.849*math.cos(a),-2.946+.849*math.sin(a),11.874),.064,"limestone",6)
        for j in range(10):
            a=math.tau*j/10
            rod(m,(x+.797*math.cos(a),-2.946+.797*math.sin(a),11.488),
                  (x+1.204*math.cos(a),-2.946+1.204*math.sin(a),12.041),.17,"white",6)
    for z,dh,depth,c in [(12.211,.587,4.631,"limestone"),(12.755,1.825,4.48,"white"),(14.49,.515,4.85,"limestone")]:
        m.box(0,-2.112,z,w-depth*.119,depth,dh,c)
    inscription(m,"LYCEUM THEATRE",w*.586,-4.38,13.159,"soot",cap=1.016)
    slab_y(m,[(-w*.475,14.935),(w*.475,14.935),(0,19.252)],-4.301,.357,"pale-stone")
    for j in (-1,1):
        rod(m,(j*.026,-4.37,19.287),(j*w*.485,-4.37,14.978),.261,"limestone",4)


def pinter(m,w,h):
    measured(m,w,h,"limestone","pale-stone",["ggddd","wwwww"],{"bands":(0,1),"frames":"white","stone":True})
    for i in range(6):
        pier(m,(i-2.5)*w*.185,4.471,6.831,.249,"white")
    for i in range(5):
        x=(i-2)*w*.185
        arch(m,x,-.198,9.496,1.384,1.211,.352,"limestone")
        m.box(x,-.237,9.246,1.991,.492,.286,"white")
    gable(m,0,h-.048,w*.862,2.364,"pale-stone","white")
    m.box(w*.176,-.708,3.526,w*.581,1.553,.879,"iron")
    inscription(m,"HAROLD PINTER THEATRE",w*.531,-1.507,3.845,"gold",x=w*.176,cap=.341)


def orange_tree(m,w,h):
    # Former school and red return with the white clock on the street corner.
    if w>14:
        measured(m,w,h,"brick","umber",["-aaaww","----ww"],{"frames":"white","bands":(0,)})
        gable(m,-w*.214,h-.107,w*.405,3.914,"umber","brick")
        arch(m,-w*.214,-.189,h+.314,1.431,1.618,.172,"glass")
        for j in range(3):
            pane(m,-w*.214+(j-1)*1.577,4.637,1.269,3.119,"sand","white",curved=True,bars=2)
    else:
        measured(m,w,h,"pale-stone","iron",["gg--","-ww-","-ww-"],{"frames":"iron"})
        m.box(-w*.371,-.053,.017,w*.251,.214,h+.323,"red")
        m.box(0,-.309,2.239,w-.017,.716,.327,"lead")
        rod(m,(0,.05,h-.923),(0,-.227,h-.923),.753,"white",24)
        for dx,dz in ((-.293,.169),(.056,.556)):
            rod(m,(0,-.249,h-.923),(dx,-.239,h-.923+dz),.046,"iron",6)


def marquee(m,w,text,z=3.141,reach=1.673,colour="iron",ink="white"):
    m.box(0,-reach*.464,z,w,reach,.205,"lead")
    m.box(0,-reach*.938,z-.012,w-.019,reach*.14,.611,colour)
    if text:
        inscription(m,text,min(w*.86,len(text)*.472),-reach*1.008-.017,z+.116,ink,font="sans",cap=.347)
    for i in range(round(w)):
        m.box((i+.5-round(w)/2)*.976,-reach*.747,z-.042,.184,.178,.068,"light")


def cambridge(m,w,h):
    if w<4:
        pane(m,0,.075,w*.75,3.008,"limestone","iron",True)
        m.box(0,-.106,3.689,w-.149,.276,h-3.431,"soot")
        pane(m,0,h-2.061,1.047,1.832,"white","iron")
        marquee(m,w,"",3.344,1.016)
    else:
        n=7 if w>25 else 6
        for j in range(n):
            x=(j+.5-n/2)*w/n
            pane(m,x,.072,w/n*.627,3.181,"limestone","iron",True,bars=3)
            pane(m,x,4.323,1.625,3.088,"pale-stone","iron",bars=4)
            for z in (8.748,11.063):
                pane(m,x,z,.942,1.189,"pale-stone","iron",bars=3)
        entablature(m,0,h-.356,w-.37,"white")
        marquee(m,w-.288,"CAMBRIDGE THEATRE",3.352,1.122)


def aldwych(m,w,h):
    # Stacked arched lights above the curved ticket entrance.
    measured(m,w,h,"pale-stone","limestone",["gdddg","aaaaa","wwwww"],
             {"bands":(0,2),"columns":6,"stone":True,"dentils":True})
    for j in (-1,0,1):
        x=j*w*.184
        m.box(x,-.152,h-.131,2.014,.666,1.427,"limestone")
        gable(m,x,h+1.231,2.109,.635,"pale-stone","limestone")
    for i in range(17):
        x=(i-8)*w/17
        reach=1.011+1.168*(1-((i-8)/8.5)**2)
        m.box(x,-reach*.445,3.328,w/17-.023,reach,.231,"iron")
        m.box(x,-reach*.927,3.397,w/17-.003,.226,.642,"gold")
        for j in range(4):
            m.box(x+(j-1.5)*.199,-reach*.761,3.265,.096,.124,.141,"light")


def novello(m,w,h):
    # Faceted bow with lit reveals behind the projecting lower cornice.
    def recess(x):
        return 2.537*(1-(2*x/w)**2)
    for i in range(5):
        a=w*(i/5-.5)+.006
        b=a+w/5-.012
        ya,yb=-recess(a),-recess(b)
        prism(m,[(a,ya),(b,yb),(b,.148),(a,.148)],-.084,h+.089,"limestone")
        length=math.hypot(b-a,yb-ya)
        start=len(m.verts)
        for z,rise in ((.103,3.416),(4.299,3.763),(9.132,5.421),(15.31,2.572)):
            pane(m,0,z,length*.706,rise,"pale-stone","iron",z<15,bars=3)
        for z in (3.457,8.246,14.543,18.208):
            entablature(m,0,z,length-.123,"white")
        pier(m,-length*.423,8.667,5.897,.137,"white")
        m.box(0,-.577,3.237,length-.018,1.412,.594,"iron")
        for j in range(7):
            m.box((j-3)*length*.13,-1.286,3.289,.061,.051,.409,"light")
        m.verts[start:]=[((a+b)/2+(x*(b-a)-y*(yb-ya))/length,(ya+yb)/2+(x*(yb-ya)+y*(b-a))/length,t)
                         for x,y,t in m.verts[start:]]


def gillian(m,w,h):
    for i in range(24):
        x=w*((i+.5)/24-.5)
        m.box(x,-.056,3.916,w/24-.048,.213,h-4.362,"glass",sheen=True)
        m.box(x-w/48+.052,-.157,3.791,.084,.162,h-4.104,"silver")
        pane(m,x,.169,w/24-.262,2.944,"iron","iron")
    for i in range(5):
        m.box(0,-.138,5.424+4.386*i,w-.183,.136,.087,"lead")
    m.box(0,-.108,h-.511,w-.115,.343,.536,"white")
    marquee(m,w-.122,"GILLIAN LYNNE THEATRE",3.239,2.047)


def fortune(m,w,h):
    m.box(0,.382,h-.402,w-.047,1.156,.781,"white")
    for j in (-3,-2,2,3):
        x=w*j/8
        for z in (5.686,9.175):
            pane(m,x,z,.693,.817,"limestone","white")
            for sign in (-1,1):
                rod(m,(x-sign*.314,-.208,z+.074),(x+sign*.314,-.208,z+.766),.037,"white",5)
    pane(m,0,3.833,2.97,7.892,"limestone","white",True,4)
    for j in (-1,1):
        m.box(j*2.016,-.053,3.259,.373,.51,8.472,"pale-stone")
    for i in range(7):
        pane(m,(i-3)*w*.135,.185,1.857,2.329,"iron","umber",bars=3)
    marquee(m,w-.229,"FORTUNE THEATRE",2.748,1.596,"iron","gold")


def odeon(m,w,h):
    # Ribbed black tower with separate vertical lettering.
    x=-w*.385
    m.box(x,-.519,-.098,5.435,2.393,29.435,"iron")
    for j in range(14):
        m.box(x+(j-6.5)*.361,-1.639,.215,.178,.354,28.783,"soot")
    m.box(x,-1.593,28.891,6.106,1.217,.671,"iron")
    m.box(x,-1.767,15.37,2.046,.312,13.62,"black")
    for i,letter in enumerate("ODEON"):
        inscription(m,letter,1.822,-1.948,26.511-i*2.663,"white",font="sans",x=x,cap=1.992)
    for i in range(14):
        pane(m,(i-6.5)*w/14,.139,w/14-.278,3.568,"iron","silver")
    m.box(0,-.463,4.477,w-.225,1.253,3.02,"black")
    for j in range(23):
        m.box((j-11)*w/24,-1.119,4.621,.184,.173,2.722,"lead")
    marquee(m,w-.33,"ODEON",3.824,2.226)
    m.box(w*.089,-.17,8.073,w*.682,.449,8.089,"black")
    m.box(w*.089,-.392,8.247,w*.672,.172,7.806,"soot")


def prince_edward(m,w,h):
    measured(m,w,h,"umber","soot",["aaaaaaa","wwwwwww","wwwwwww"],
             {"base":"brick","bands":(0,2),"frames":"iron"})
    if w>24:
        for j in (-1,1):
            pier(m,j*w*.206,6.156,9.421,.359,"limestone")
            m.box(j*w*.392,-.262,6.441,w*.171,.826,7.332,"soot")
        marquee(m,w-.249,"PRINCE EDWARD THEATRE",4.189,1.648,"iron","gold")


def vaudeville(m,w,h):
    measured(m,w,h,"pale-stone","limestone",["addda","aaaaa","wwwww"],{"columns":6,"bands":(1,2)})
    for x in (-w*.364,w*.364):
        m.box(x,.121,h-.112,1.474,.792,.789,"limestone")
        gable(m,x,h+.628,1.613,.409,"pale-stone","white")
    marquee(m,w-.173,"VAUDEVILLE",3.259,1.535,"iron","gold")
    arch(m,0,-1.493,3.527,3.74,2.103,.27,"limestone")
    arch(m,0,-1.712,3.561,3.473,1.883,.324,"glass")


FRONTS.update({
    "ukraine-embassy": ("white",holland_park,[0]),
    "passmore-centre": ("brick",passmore,[0,2,4]),
    "arts-theatre": ("umber",arts,[0]),
    "lyceum-theatre": ("limestone",lyceum,[0]),
    "harold-pinter": ("pale-stone",pinter,[0]),
    "orange-tree-theatre": ("umber",orange_tree,[0,1]),
    "cambridge-theatre": ("pale-stone",cambridge,[0,1,2]),
    "aldwych-theatre": ("limestone",aldwych,[0]),
    "novello-theatre": ("pale-stone",novello,[0]),
    "gillian-lynne": ("white",gillian,[0]),
    "fortune-theatre": ("white",fortune,[0]),
    "odeon-luxe-leicester-square": ("iron",odeon,[0]),
    "prince-edward": ("umber",prince_edward,[0,1]),
    "the-vaudeville-theatre": ("limestone",vaudeville,[0]),
})


def dial(m,x,z,r,y):
    rod(m,(x,y+.33,z),(x,y-.086,z),r*1.079,"iron",28)
    rod(m,(x,y+.115,z),(x,y-.129,z),r,"white",28)
    for i in range(12):
        a=i*math.pi/6
        m.box(x+.826*r*math.sin(a),y-.132,z+.826*r*math.cos(a)-.047,.068,.051,.104,"iron")
    for dx,dz in ((-.415,.229),(.487,.471)):
        rod(m,(x,y-.161,z),(x+dx*r,y-.161,z+dz*r),.042,"iron",6)


def fenchurch(m,w,h):
    # The forecourt is at the west end of the tracks. The clock sits inside
    # the segmental parapet, above the headhouse rather than above the platforms.
    for i in range(9):
        x=w*(i-4)/9
        pane(m,x,.168,2.575,4.211,"sand","iron",bars=3)
        pane(m,x,6.201,2.33,6.707,"limestone","cream",True,3)
        m.box(x,-.236,10.784,2.367,.119,.133,"white")
        for j in (-1,1):
            m.box(x+j*1.433,-.161,5.682,.277,.565,6.069,"sand")
        m.box(x,-1.216,4.486,w/9-.047,2.621,.318,"lead")
        for j in range(8):
            x0=x+w/9*((j+.05)/8-.5)
            x1=x0+w/9*.124
            z0=4.276+.649*math.cos(j*math.pi/4)
            z1=4.276+.649*math.cos((j+1)*math.pi/4)
            slab_y(m,[(x0,z0),(x1,z1),(x1,5.024),(x0,5.024)],-2.621,-2.432,"pale-stone")
    for j in range(10):
        x=w*(j/9-.5)
        pier(m,x,.071,4.548,.106,"iron",-2.217)
    for z in (5.273,13.473):
        entablature(m,0,z,w-.449,"limestone")
    for i in range(24):
        a,b=(i-12)/12,(i-11)/12
        z1,z2=14.403+4.327*(1-a*a),14.403+4.327*(1-b*b)
        p,q=a*w*.499+.003,b*w*.499-.003
        slab_y(m,[(p,13.751),(q,13.751),(q,z2),(p,z1)],-.218,.414,"umber")
        rod(m,(p+.019,-.286,z1+.043),(q-.019,-.286,z2+.043),.176,"limestone",8)
    dial(m,0,16.059,1.509,-.339)


def portland(m,w,h):
    # Individual chords of the OSM oval carry the string courses and reveals.
    for z,thick,depth in ((.061,.402,.291),(3.867,.311,.42),(4.397,.104,.356),(8.366,.229,.387)):
        m.box(0,-.085,z,w-.045,depth,thick,"pale-stone")
    n=max(1,round(w/3.593))
    for j in range(n):
        x=w*((j+.5)/n-.5)
        pane(m,x,5.261,min(1.468,w/n*.592),1.832,"pale-stone","iron",bars=3)
        pane(m,x,.173,w/n*.741,3.317,"pale-stone","iron",bars=3)
        for sign in (-1,1):
            m.box(x+sign*w*.411/n,-.136,.102,.308,.402,3.766,"limestone")
    if w>8:
        m.box(0,-.362,3.609,w-.368,.559,.558,"navy")
        inscription(m,"GREAT PORTLAND STREET",w-.736,-.664,3.739,"white",font="sans",cap=.328)


def barons(m,w,h):
    if w>14:
        n=4
    else:
        n=2
    for j in range(n):
        x=(j+.5-n/2)*(w-.319)/n
        span=(w-.319)/n
        pane(m,x,.075,span*.78,5.219,"umber","iron",True,bars=4)
        m.box(x,-.213,3.232,span*.842,.163,.262,"black")
        for i in range(9):
            a=i*math.pi/8
            rod(m,(x,-.227,3.396),(x+span*.346*math.cos(a),-.224,3.396+1.513*math.sin(a)),.032,"iron",6)
    for i in range(n+1):
        x=(i/n-.5)*(w-1.383)
        m.box(x,-.093,-.119,.442,.561,h+.19,"umber")
        for z in (.059,.825,3.297,5.485,6.015):
            m.box(x,-.191,z,.611,.679,.186,"sand")
        m.rectangular(x,-.099,[(h-.13,.661,.763),(h+.161,.637,.751),(h+.588,.107,.133)],"sand")
    for z in (5.833,6.462):
        m.box(0,-.133,z,w-.218,.53,.215,"sand")
    if n==2:
        gable(m,0,h-.188,2.73,1.313,"umber","sand")
        dial(m,0,h+.148,.491,-.296)
        marquee(m,w-.242,"BARONS COURT",3.109,1.133,"navy")


def borough(m,w,h):
    for z,hh,c in ((.053,.181,"soot"),(1.557,.428,"sand"),(3.384,.306,"sand"),(4.161,1.141,"limestone"),(5.58,.267,"soot")):
        m.box(0,-.098,z,w-.021,.299,hh,c)
    m.box(0,-.073,5.809,w-.031,.193,2.219,"lead")
    for i in range(21):
        m.box(0,-.178,5.88+i*.097,w-.047,.069,.041,"silver")
    for x in (-w*.473,0,w*.473):
        m.box(x,-.196,5.805,.121,.137,2.273,"pale-stone")
    if w>7:
        for x in (-w*.26,0,w*.26):
            pane(m,x,.027,w*.237,3.116,"iron","iron",bars=2,y=-.197)
        marquee(m,w-.421,"BOROUGH",3.217,1.249,"navy")


def dean(m,w,h):
    for i in range(5):
        x=(i-2)*w*.168
        for z,hh in ((.069,3.786),(4.018,2.817)):
            pane(m,x,z,w*.156,hh,"iron","iron",bars=3)
    for sign in (-1,1):
        m.box(sign*w*.432,-.173,-.051,.653,.651,7.494,"pale-stone")
    m.box(0,-.177,6.912,w*.883,.715,.516,"pale-stone")
    m.box(0,-.421,3.484,w*.816,.476,.686,"rail-purple")
    inscription(m,"TOTTENHAM COURT ROAD",9.396,-.672,3.588,"white",font="sans",cap=.461)
    for i in range(8):
        x=(i-3.5)*w/8
        for z in (8.273,12.087,15.893):
            pane(m,x,z,w*.097,2.816,"lead","iron",bars=2)


def holland(m,w,h):
    count=2 if w<16 else 5
    for j in range(count):
        x=(j+.5-count/2)*(w-.44)/count
        width=(w-.44)/count
        pane(m,x,.076,width*.776,4.387,"umber","iron",True,3)
        m.box(x,-.196,3.081,width*.821,.184,.173,"white")
        m.box(x,-.139,4.814,width*.821,.37,.289,"umber")
        for sign in (-1,1):
            m.box(x+sign*width*.444,-.082,.027,.293,.458,5.181,"stock")
    for z in (4.558,5.478,6.064):
        m.box(0,-.052,z,w-.114,.371,.172,"umber")
    if count==2:
        marquee(m,w-.224,"HOLLAND PARK",3.156,.761,"navy")


def kensington_high(m,w,h):
    m.box(0,.037,h-.223,w-.182,.827,6.242,"limestone")
    for j in range(9):
        x=(j-4)*w*.106
        for z in (6.678,10.776):
            pane(m,x,z,1.769,3.145,"white","soot",bars=2,y=-.414)
            for sign in (-1,1):
                m.box(x+sign*1.162,-.361,z-.194,.241,.433,3.778,"umber")
        if abs(j-4)>1:
            pane(m,x,.126,w*.081,4.381,"white","silver",bars=3)
    pane(m,0,.049,7.691,6.514,"limestone","iron",True,5)
    for i in range(11):
        t=math.pi*i/10
        rod(m,(.131*math.cos(t),-.259,2.785+.13*math.sin(t)),(3.709*math.cos(t),-.255,2.785+3.625*math.sin(t)),.056,"silver",8)
    m.box(0,-.35,2.682,8.144,.521,.64,"navy")
    inscription(m,"HIGH STREET KENSINGTON",7.753,-.631,2.811,"white",font="sans",cap=.357)
    dial(m,0,6.359,.667,-.574)
    entablature(m,0,14.535,w-.212,"white")


def shepherds_central(m,w,h):
    for j in range(18):
        x=(j-8.5)*w/18
        pane(m,x,.103,w/18-.265,6.546,"silver","iron",bars=1)
        m.box(x,-.261,3.514,w/18-.049,.271,.136,"iron")
        for level in (1.193,5.39):
            m.box(x,-.213,level,w/18-.054,.149,.081,"silver")
        m.box(x-w/36+.119,-.137,.066,.118,.422,6.976,"silver")
    for x in (-w*.404,-w*.113,w*.174,w*.413):
        m.box(x,-.221,-.074,.471,.694,7.723,"pale-stone")
    m.box(0,-.784,7.261,w+.327,2.009,.776,"pale-stone")
    for i in range(26):
        m.box((i-12.5)*w/26,-1.326,7.228,.132,.901,.058,"silver")


def west_kensington(m,w,h):
    for i in range(9):
        x=(i-4)*w*.107
        pane(m,x,.032,w*.091,3.274,"iron","iron",bars=3)
    for sign in (-1,1):
        m.box(sign*w*.418,-.213,.012,.361,.605,3.909,"limestone")
    m.box(0,-.127,4.957,w-.124,.449,.192,"sand")
    m.box(0,-.09,5.036,w*.68,.323,.471,"limestone")
    m.box(0,-.085,5.476,w*.57,.283,.267,"sand")
    marquee(m,w*.819,"WEST KENSINGTON",3.169,.939,"navy")


def gloucester(m,w,h):
    if w<10:
        count=1
    else:
        count=5
    for j in range(count):
        x=(j+.5-count/2)*w/count
        a=w/count
        tile=count>1 and j<2
        trim="wine" if tile else "sand"
        if tile:
            m.box(x,-.053,-.097,a-.045,.141,h+.142,"wine")
        pane(m,x,.034,a*.748,4.361,trim,"iron",not tile,bars=3,y=-.144)
        pane(m,x,5.131,a*(.782 if tile else .456),3.588,trim,"cream",True,bars=5 if tile else 3,y=-.135)
        for z in (4.51,4.769,8.939):
            m.box(x,-.178,z,a-.034,.456,.166,trim)
        if not tile:
            for i in range(10):
                m.box(x+(i-4.5)*a/10,-.108,h-.014,.137,.194,.676,"cream")
            m.box(x,-.124,h+.601,a-.106,.23,.131,"sand")
    if count==5:
        m.box(w*.169,-.609,3.669,w*.414,1.584,.587,"navy")
        inscription(m,"GLOUCESTER ROAD",w*.371,-1.413,3.821,"white",x=w*.169,font="sans",cap=.34)


FRONTS.update({
    "fenchurch-station": ("umber",fenchurch,[2]),
    "great-portland-street-station": ("limestone",portland,list(range(12))),
    "barons-court-station": ("umber",barons,[0,6,7]),
    "borough-station": ("umber",borough,[0,1,2,3]),
    "dean-street-station": ("soot",dean,[0]),
    "holland-park-station": ("stock",holland,[0,2]),
    "high-street-kensington-station": ("limestone",kensington_high,[2]),
    "shepherd-s-bush-tube-station": ("pale-stone",shepherds_central,[0]),
    "west-kensington-station": ("limestone",west_kensington,[0]),
    "gloucester-road-station": ("cream",gloucester,[0,8]),
})


def pushkin(m,w,h):
    # Blank recessed panels at the right of the Bloomsbury Square elevation.
    for i in range(7):
        x=(i-3)*w*.138
        if i==3:
            pane(m,x,.142,1.738,4.313,"pale-stone","white",True,glass="iron")
            pane(m,x,6.114,1.974,4.133,"white","white",True,bars=3)
            for sign in (-1,1):
                pane(m,x+sign*1.659,6.193,.721,2.996,"limestone","white",bars=1)
                pier(m,x+sign*1.199,.029,3.241,.126,"limestone")
            arch(m,x,-.137,11.991,2.937,1.571,.187,"white")
            arch(m,x,-.319,12.064,2.698,1.365,.144,"glass")
            continue
        for z,rise in ((.646,3.405),(6.165,3.972),(11.697,2.323)):
            if i>4:
                m.box(x,-.021,z,1.731,.102,rise,"soot")
                m.box(x,-.064,z+.057,1.578,.064,rise-.113,"umber")
            else:
                pane(m,x,z,1.463,rise,"pale-stone","white",bars=3)
                for dz in (.171,.34,.49,.852):
                    m.box(x,-.227,z+dz*rise,1.472,.118,.049,"white")
    for z in (4.617,14.484):
        entablature(m,0,z,w-.379,"limestone")
    gable(m,0,14.944,w*.427,1.711,"umber","limestone")
    for j in (-2,-1,1,2):
        x=w*j*.177
        m.box(x,.379,h-.271,1.441,1.11,1.211,"slate")
        pane(m,x,h-.066,1.106,.819,"white","white",y=-.197)


def elizabeth(m,w,h):
    # The copper lantern is seated on a stock brick bell tower at one end of the nave.
    for j in range(6):
        x=(j-2.5)*w*.146
        pane(m,x,2.479,2.244,5.086,"umber","iron",True,bars=3)
    m.box(0,-.131,1.361,w-.022,.443,.307,"sand")
    entablature(m,0,h-.382,w-.431,"limestone")
    m.rectangular(0,5.44,[(h-.458,w-.113,11.53),(h+2.847,w-.552,.243)],"soot")
    x=-w*.364
    m.box(x,2.382,.102,6.846,6.258,18.239,"stock")
    for z in (1.638,9.408,10.631,17.173,18.194):
        m.box(x,2.392,z,7.158,6.614,.248,"limestone")
    for side in range(4):
        start=len(m.verts)
        for sign in (-1,1):
            a=sign*1.132
            pane(m,a,11.616,1.673,4.717,"umber","iron",True,bars=1,glass="black")
            for j in range(17):
                m.box(a,-.198,11.707+j*.219,1.548,.142,.074,"soot")
        angle=side*math.pi/2
        cs,sn=math.cos(angle),math.sin(angle)
        r=3.129 if side%2==0 else 3.423
        m.verts[start:]=[(x+u*cs-(v-r)*sn,2.382+u*sn+(v-r)*cs,z) for u,v,z in m.verts[start:]]
    m.rectangular(x,2.383,[(18.192,7.122,6.72),(18.627,6.826,6.416),(20.01,3.471,3.24)],"dome-green")
    lathe(m,x,2.378,[(19.83,1.531),(20.193,1.737),(20.391,1.641),(21.344,1.199),
                     (21.456,1.404),(21.901,.847),(24.631,.093)],"dome-green",8)
    rod(m,(x,2.381,24.472),(x,2.381,25.832),.059,"iron",8)
    rod(m,(x-.365,2.38,25.418),(x+.365,2.38,25.418),.049,"iron",8)


def casson(m,w,h):
    # Broad pale verticals bracket recessed three-storey glazing panels.
    m.box(0,-.071,.046,w-.197,.232,h-.096,"glass",sheen=True)
    for j in range(13):
        x=(j/12-.5)*(w-.651)
        m.box(x,-.218,.058,.357 if j%3==0 else .167,.472,h-.081,"pale-stone" if j%3==0 else "silver")
    for j in range(1,30):
        z=h*j/30
        m.box(0,-.187,z,w-.516,.311,.297 if j%3==0 else .172,"pale-stone" if j%3==0 else "lead")
    for i in range(4):
        for j in range(10):
            m.box(w*(i-1.5)*.239,-.226,h*j/10+.189,.498,.11,h/10-.224,"lead")
    m.box(0,-.121,h-.394,w-.033,.434,.423,"white")


def riding_house(m,w,h):
    measured(m,w,h,"limestone","pale-stone",["wwuuwww","wwwwwww","wwwwwww","sssssss"],
             {"stone":True,"bands":(0,2,3),"base":"limestone","frames":"soot"})
    for j in (-1,1):
        m.box(j*w*.328,-.281,.023,.624,.674,h-.385,"sand")
        for i in range(19):
            m.box(j*w*.328,-.494,i*.671,.743,.429,.553,"limestone")
    for j in (-1,0,1):
        x=w*(j-.5)/7
        arch(m,x,-.141,3.771,2.269,2.664,.295,"limestone")
        arch(m,x,-.407,3.843,1.983,2.447,.194,"glass")
        m.box(x,-.453,3.533,2.621,1.076,.235,"pale-stone")
        rail(m,x,3.729,2.473,-.89)


def white_star(m,w,h):
    measured(m,w,h,"pale-stone","limestone",["ggdgg","wwwww","wwwww","wwwww","sssss","sssss"],
             {"bands":(0,3,5),"dentils":True,"frames":"iron"})
    for i in range(6):
        pier(m,(i-2.5)*w*.181,5.044,12.316,.34,"limestone",-.172)
    for i in (-2,2):
        m.box(i*w*.186,-.318,17.324,2.541,.912,5.232,"limestone")
        pane(m,i*w*.186,18.256,1.643,3.757,"white","iron",True,y=-.789)
        gable(m,i*w*.186,22.537,3.481,1.279,"limestone","white")
    gable(m,0,h-.222,w*.464,1.714,"pale-stone","limestone")


def duchess(m,w,h):
    for j in (-1,0,1):
        x=w*j*.298
        pane(m,x,.082,w*.226,2.841,"iron","iron")
        for z in (4.037,7.173):
            pane(m,x,z,w*.184,2.508,"sand","umber",bars=3)
            m.box(x,-.208,z-.416,w*.21,.468,.241,"gold")
        for i in range(5):
            m.box(x+(i-2)*.274,-.173,6.612,.085,.53,.578,"sand")
    for j in (-.475,-.15,.15,.475):
        m.box(j*w,-.122,3.077,.286,.447,7.871,"white")
        for i in range(12):
            m.box(j*w,-.308,3.34+i*.596,.208,.134,.333,"sand")
    marquee(m,w-.058,"DUCHESS THEATRE",3.033,1.897,"white","iron")
    for i in range(12):
        a,b=i*math.pi/12,(i+1)*math.pi/12
        rod(m,(1.856*math.cos(a),-1.89,3.53+.759*math.sin(a)),(1.856*math.cos(b),-1.89,3.53+.759*math.sin(b)),.094,"lead",6)


def peacock(m,w,h):
    m.box(0,-.077,7.974,w-.861,.316,h-8.921,"soot")
    for j in range(6):
        m.box(0,-.233,6.092+j*.313,w-.326,.528,.144,"iron")
    measured(m,w,h,"limestone","iron",["gggggg","------","------","------"],{})
    for i,c in enumerate("PEACOCK"):
        inscription(m,c,.921,-.786,16.45-i*1.358,"iron",font="sans",x=-w*.429,cap=1.008)
    m.box(-w*.429,-.321,7.713,1.526,.899,10.387,"white")
    for i in range(20):
        x=w*((i+.5)/20-.5)
        m.box(x,-.126,.046,.131,.319,4.944,"silver")


def piccadilly(m,w,h):
    for j in range(9):
        x=(j-4)*w*.107
        depth=1.441*(1-((j-4)/4.5)**2)
        m.box(x,-depth*.419,-.134,w*.107-.024,depth,h-.016,"limestone")
        pane(m,x,.121,2.182,3.874,"sand","iron",True,3,-depth*.923)
        pane(m,x,5.782,1.837,5.423,"pale-stone","soot",bars=3,y=-depth*.924)
        for z in (4.171,11.803,12.452,14.512):
            m.box(x,-depth*.86,z,w*.107-.015,.615,.34,"pale-stone")
        for i in range(7):
            m.box(x+(i-3)*.344,-depth*.889,12.208,.142,.429,.248,"sand")
    marquee(m,w*.945,"PICCADILLY THEATRE",3.727,2.163,"wine","white")


def playhouse(m,w,h):
    measured(m,w,h,"white","limestone",["aaddaa","wwwwww"],{"bands":(0,1),"frames":"white","stone":True})
    for j in range(36):
        x=(j-17.5)*w/36
        m.box(x,-.082,h-.109,.161,.27,1.186,"pale-stone")
    m.box(0,-.115,h+.922,w-.042,.433,.135,"white")
    for x in (-w*.346,w*.346):
        pier(m,x,.063,3.774,.237,"white")
    marquee(m,w*.467,"PLAYHOUSE",3.445,1.534)


FRONTS.update({
    "pushkin-house": ("umber",pushkin,[0]),
    "embassy-of-uzbekistan": ("white",holland_park,[0]),
    "embassy-of-algeria": ("pale-stone",riding_house,[1]),
    "st-elizabeth-of-portugal": ("stock",elizabeth,[0]),
    "thirty-casson": ("glass",casson,[0,1,2,3]),
    "oceanic-house": ("limestone",white_star,[0]),
    "duchess-theatre": ("white",duchess,[0]),
    "peacock-theatre": ("pale-stone",peacock,[0]),
    "piccadilly-theatre": ("limestone",piccadilly,[0]),
    "playhouse": ("white",playhouse,[0]),
    "bridewell-theatre": elevation("brick","sand","aaa www www ss-",frames="white",bands=(0,2),gables=((0,.613,1.748),),dentils=True),
})


def gateway(m,w,h):
    # Glass drum and radial ribs wrap the south stair entrance. The back half
    # blends into the elevated covered walkway.
    y=3.879
    lathe(m,0,y,[(3.326,4.169),(3.579,4.265),(8.462,4.269),(8.729,4.224)],"glass",32,True)
    profile=[(8.657+4.123*math.sin(t*.147),4.263*math.cos(t*.147)) for t in range(11)]
    profile.append((12.841,.082))
    lathe(m,0,y,profile,"silver",32,True)
    for j in range(32):
        a=(j+.5)*math.tau/32
        cs,sn=math.cos(a),math.sin(a)
        last=(cs*4.237,y+sn*4.237,3.34)
        for z,r in profile[:-1]:
            pt=(cs*r,y+sn*r,z)
            rod(m,last,pt,.071,"iron",6)
            last=pt
    lathe(m,0,y,[(3.198,4.278),(3.41,4.349),(3.572,4.282)],"lead",32)
    for x in (-3.313,3.313):
        pier(m,x,0,3.456,.231,"lead",1.624)
    for i in range(13):
        m.box(0,.42+i*.222,-.061-i*.013,4.698-i*.015,.269,.138+i*.18,"soot")
    for x in (-2.316,0,2.316):
        rod(m,(x,.269,.928),(x,3.126,3.11),.062,"iron",8)
        for t in range(4):
            m.box(x,.611+t*.65,.163+t*.49,.086,.093,1.061,"silver")
    m.box(0,.061,7.412,5.721,1.038,1.098,"blue")
    inscription(m,"TOWER GATEWAY",5.298,-.469,7.704,"white",font="sans",cap=.441)


def shaftesbury(m,w,h):
    if w<4:
        # The corner spans two short chords between the long street walls.
        pane(m,0,.058,w*.683,3.016,"umber","bronze",bars=2,glass="black")
        for i in range(12):
            m.box(w*.408,-.127,.011+i*.26,.317,.433,.231,"sand")
        marquee(m,w-.031,"",3.186,1.593,"wine","white")
        m.box(0,-.128,3.977,w-.018,.493,6.064,"iron")
        m.box(0,-.374,4.103,w-.166,.069,5.806,"navy")
        for z in (3.739,10.157,12.646):
            m.box(0,-.124,z,w-.041,.511,.213,"limestone")
        pane(m,0,10.631,w*.461,1.778,"limestone","soot",bars=2)
        for sign in (-1,1):
            pier(m,sign*w*.392,10.321,2.448,.102,"sand")
        if w>2.5:
            return
        lathe(m,0,1.313,[(12.183,2.543),(14.296,2.522),(14.547,2.849),(15.092,2.268),
                          (16.714,1.981),(17.041,2.182)],"sand",12)
        lathe(m,0,1.313,[(16.97,1.92),(19.966,1.792),(20.278,2.024)],"soot",12)
        for j in range(12):
            a=j*math.pi/6
            x,y=math.cos(a),math.sin(a)
            rod(m,(x*1.89,1.313+y*1.89,15.918),(x*2.298,1.313+y*2.298,15.918),.334,"limestone",16)
            rod(m,(x*2.084,1.313+y*2.084,15.918),(x*2.328,1.313+y*2.328,15.918),.244,"iron",16)
            pier(m,1.866*math.cos(a),17.02,3.029,.154,"limestone",1.313+1.866*math.sin(a))
        lathe(m,0,1.313,[(20.201,2.139),(20.497,2.016),(21.172,1.638),(21.692,.852),
                          (21.812,.262),(22.637,.067)],"dome-green",16)
        return
    measured(m,w,h,"sand","limestone",["wwaaaww","wwwwwww","aawwwaa"],
             {"bands":(0,2),"frames":"soot","dentils":True,"piers":(-.442,-.26,.26,.442)})
    for j in (-1,0,1):
        x=j*w*.12
        rod(m,(x,.106,11.74),(x,-.334,11.74),.863,"limestone",16)
        rod(m,(x,.008,11.74),(x,-.377,11.74),.666,"glass",16)
    marquee(m,w-.312,"SHAFTESBURY THEATRE",3.21,1.734,"wine","white")


def savoy(m,w,h):
    # Savoy Court is an enclosed drop-off. Glazing above the gold doors is
    # shallower and more closely spaced than on the stone upper floors.
    measured(m,w,h,"limestone","pale-stone",["-------","wwwwwww","wwwwwww","wwwwwww","sssssss"],
             {"bands":(1,4),"frames":"iron","piers":(-.449,-.226,.226,.449)})
    for j in range(12):
        x=(j-5.5)*w*.079
        pane(m,x,.075,w*.072,3.632,"bronze","gold",bars=2)
        m.box(x,-.179,1.132,1.735,.159,.107,"gold")
    marquee(m,w*.967,"SAVOY THEATRE",3.739,1.889,"iron","gold")
    for j in range(15):
        x=(j-7)*w*.064
        m.box(x,-.275,4.387,w*.064-.128,.694,.737,"glass",sheen=True)
        m.box(x,-.423,5.134,w*.064-.063,1.157,.114,"bronze")


def marble_arch(m,w,h):
    # The hotel supplies the upper storeys and their windows.
    for j in range(3):
        x=(j-1)*w*.281
        pane(m,x,.051,1.162,3.274,"iron","iron",bars=2,y=-.519)
        for k in range(4):
            m.box(x,-.756,1.321+k*.191,1.118,.159,.041,"silver")
    for sign in (-1,1):
        m.box(sign*w*.458,-.242,.011,.434,.911,4.393,"limestone")
        for i in range(14):
            m.box(sign*w*.458,-.517,.17+i*.298,.468,.417,.162,"pale-stone")
        for i in range(20):
            rod(m,(sign*w*.388,-.89,.138+i*.137),(sign*w*.388,-.89,.228+i*.137),.029,"iron",8)
        m.box(sign*w*.388,-.489,.057,.084,.841,2.948,"iron")
    m.box(0,-.472,3.299,w+.223,1.037,.713,"navy")
    inscription(m,"MARBLE ARCH",w-.204,-1.008,3.477,"white",font="sans",cap=.403)
    entablature(m,0,4.139,w-.183,"limestone")


FRONTS.update({
    "tower-gateway": ("lead",gateway,[3]),
    "shaftesbury-theatre": ("sand",shaftesbury,[0,1,2,3]),
    "savoy-theatre": ("limestone",savoy,[0]),
    "marble-arch-station": ("limestone",marble_arch,[0]),
})

def reveal(m,x,y,z,w,h,stone):
    # Stepped jambs, inner glazing rebate and projecting sill.
    for sign in (-1,1):
        m.rectangular(x+sign*(w*.5+.057),y-.155,
            [(z-.108,.17,.161),(z+.021,.17,.161),(z+.084,.122,.127),
             (z+h-.085,.122,.127),(z+h-.024,.149,.164),(z+h+.034,.149,.164)],stone,.015)
        m.box(x+sign*(w*.5-.064),y-.191,z+.006,.039,.086,h-.014,"iron",.013)
    m.rectangular(x,y-.159,[(z-.186,w+.32,.209),(z-.108,w+.376,.341),
                            (z-.056,w+.354,.333),(z-.028,w+.257,.225)],stone,.013)


def masonry(m,x,y,z,w,h,stone,course=.32):
    # Broken vertical joints on the brick and stone piers.
    for j in range(int(h/course)):
        a=x+w*(.081 if j%2 else -.093)
        for left,right in ((x-w/2,a-.009),(a+.009,x+w/2)):
            m.box((left+right)/2,y,z+j*course,right-left,.094,course-.017,stone,.013)


def lancet(m,x,z,w,h,y=0,bars=2,trim="limestone",glass="soot"):
    spring=z+h-w*.86
    reveal(m,x,y-.021,z,w,spring-z,trim)
    arc=[(x-w/2-.07,spring)]+pointed(x-w/2-.07,x+w/2+.07,spring,z+h+.085,7)+[(x+w/2+.07,spring)]
    for a,b in zip(arc,arc[1:]):
        rod(m,(a[0],y-.174,a[1]),(b[0],y-.174,b[1]),.046,trim,7)
    for r,base,top,depth,material in ((w/2+.173,z-.172,z+h+.219,.149,trim),
                                       (w/2,z,z+h,.226,glass)):
        section=[(x-r,base),(x-r,spring)]+pointed(x-r,x+r,spring,top,6)+[(x+r,spring),(x+r,base)]
        slab_y(m,section,y-depth,y+.046+depth*.27,material)
    for j in range(1,bars):
        xx=x+w*(j/bars-.5)
        m.box(xx,y-.241,z-.023,.087,.096,spring-z+.155,trim)
        for side in (-1,1):
            rod(m,(xx,y-.241,spring),(xx+side*w/(bars*2),y-.241,spring+w*.34),.053,trim,6)


def wardrobe(m,w,h):
    m.rectangular(0,9.613,[(h-.128,w-.374,19.527),(h+3.103,w-6.626,1.119)],"lead",.231)
    entablature(m,0,h-.31,w,"pale-stone")
    m.box(0,-.093,4.529,w-.193,.36,.19,"limestone")
    for i in range(5):
        x=(i-1.57)*w*.165
        pane(m,x,5.12,2.07,4.29,curved=True)
        pane(m,x,1.51,1.71,2.45,curved=True)
    x=-w*.392
    m.box(x,2.251,-.45,5.63,5.95,23.938,"brick")
    for z in (4.51,11.13,16.36,22.72,23.41):
        m.box(x,2.216,z,5.95,6.183,.226,"pale-stone")
    for sign in (-1,1):
        for j in range(42):
            m.box(x+sign*2.593,-.692,.11+j*.54,.44+.28*(j%2),.32,.505,"limestone")
    for z in (5.3,17.01):
        pane(m,x,z,2.54,4.918,curved=True,y=-.75)
    for j in range(14):
        m.box(x,-1.033,17.21+j*.233,2.58,.182,.141,"iron")
    pane(m,x,.05,1.93,3.24,y=-.75,glass="black")


def auriol(m,w,h):
    for i in (-3,-1,1,3):
        x=w*i*.123
        pane(m,x,5.65,1.86 if abs(i)==1 else 1.06,3.209,"stock","white",bars=3 if abs(i)==1 else 2)
        reveal(m,x,0,5.65,1.86 if abs(i)==1 else 1.06,3.209,"stock")
        if abs(i)==1:
            reveal(m,x,0,.09,3.157,4.173,"white")
            pane(m,x,.09,3.157,4.173,"white","white",bars=4)
            m.box(x,-.22,.037,3.154,.184,1.592,"white")
            rail(m,x,5.382,2.55,-.36)
    for j in (-1,1):
        m.box(j*w*.123,-.384,5.249,2.703,.857,.119,"lead",.021)
    for z in (4.889,9.892,h-.054):
        m.box(0,-.091,z,w+.026,.298,.186,"limestone")
    slab_y(m,[(-w*.382,h-.1),(w*.382,h-.1),(w*.303,h+2.069),(-w*.303,h+2.069)],.22,4.08,"slate")
    m.box(-w*.183,.311,h+.214,2.68,.918,1.546,"lead")
    pane(m,-w*.183,h+.241,2.461,1.283,"lead",y=-.178)


def lodge(m,w,h):
    for i in (-3,-1,1,3):
        pier(m,w*i*.143,.016,3.67,.253,"limestone",-1.372)
        x=w*i*.143
        m.box(x,-1.372,3.489,.737,.737,.132,"limestone",.022)
        m.box(x,-1.372,.029,.734,.734,.107,"limestone",.017)
        for j in range(16):
            a=j*math.pi/8
            rod(m,(x+.246*math.cos(a),-1.372+.246*math.sin(a),.362),
                (x+.211*math.cos(a),-1.372+.211*math.sin(a),3.196),.024,"limestone",6)
    pane(m,0,.02,1.836,3.013,glass="soot")
    m.box(0,-.841,3.602,w+.174,1.937,.883,"limestone")
    m.box(0,-.905,4.481,w+.371,2.052,.193,"pale-stone")
    gable(m,0,4.694,w+.309,1.102,"limestone","pale-stone",-1.751)
    for sign in (-1,1):
        m.box(sign*w*.442,.32,4.35,.733,.773,.948,"limestone")


def holy_trinity(m,w,h):
    gable(m,-3.719,h-.1,9.514,6.281,"sand","limestone")
    lancet(m,-3.719,2.67,4.65,7.77,bars=4)
    x=4.026
    m.box(x,2.814,-.27,6.148,6.934,21.206,"sand")
    for sign in (-1,1):
        xx=x+sign*2.897
        m.box(xx,-.694,.14,.733,.88,19.3,"limestone")
        lathe(m,xx,-.69,[(19.32,.622),(20.961,.517),(24.521,.069)],"sand",4)
        lancet(m,x+sign*1.211,13.48,1.614,4.8,-.667)
        for j in range(7):
            m.box(x+sign*1.211,-.927,13.622+j*.427,1.598,.239,.193,"stock")
    for z in (10.51,12.657,18.663,20.816):
        m.box(x,2.738,z,6.523,7.123,.246,"limestone")
    lathe(m,x,2.782,[(20.9,3.274),(22.64,3.13),(36.57,.061)],"sand",8)


def temple(m,w,h):
    gable(m,0,h-.1,w*.75,6.252,"sand","limestone")
    lancet(m,0,4.16,4.202,8.68,bars=4)
    for sign in (-1,1):
        x=sign*w*.418
        m.box(x,.681,-.213,w*.197,2.54,15.111,"sand")
        for z in (3.997,9.867,13.668,14.846):
            m.box(x,.627,z,w*.217,2.807,.258,"limestone")
        for xx in (x-.939,x+.939):
            lathe(m,xx,-.469,[(14.42,.252),(15.494,.216),(16.798,.033)],"stock",4)
        lancet(m,x,.023,1.549,3.761,-.608,1)
        lancet(m,x,5.28,1.363,3.722,-.608)


def synagogue(m,w,h):
    if w>25:
        m.rectangular(0,10.026,[(h-.106,w-.718,19.9),(h+4.128,w-3.146,1.033)],"slate",.146)
        measured(m,w,h,"brick","clay",["aaaaaaaaa","aaaaaaaaa"],{"bands":[0,1]})
        return
    m.box(0,-.153,.047,w*.598,.882,18.02,"brick")
    gable(m,0,17.962,w*.538,2.773,"brick","clay",-.5)
    for x in (-w*.272,w*.272):
        m.box(x,.432,.11,1.769,2.417,19.036,"brick")
        for z in (8.33,15.71,17.619,19.136):
            m.box(x,.42,z,1.967,2.639,.237,"clay")
        pane(m,x,17.92,.84,1.267,"clay",curved=True,y=-.797)
    for sign in (-1,1):
        lancet(m,sign*w*.396,8.32,1.617,3.931,trim="clay")
    for j in range(4):
        lancet(m,0,.019+j*.031,6.831-j*.652,8.081-j*.347,-.615-j*.122,1,"brick" if j%2 else "clay")
    # Actual tracery inside the high recessed opening, above the portal.
    rod(m,(0,-.59,12.729),(0,-.864,12.729),3.347,"soot",32)
    for j in range(16):
        a=j*math.pi/8
        rod(m,(.55*math.cos(a),-.92,12.729+.55*math.sin(a)),
            (3.22*math.cos(a),-.92,12.729+3.22*math.sin(a)),.099,"sand",6)


def cyprian(m,w,h):
    if w>25:
        for j in range(6):
            x=w*(j-2.5)/6
            lancet(m,x,1.874,3.362,7.615,bars=3,trim="sand")
            m.box(x-.078,.719,h-.072,6.522,2.039,2.046,"brick")
            for k in (-1,0,1):
                pane(m,x+k*1.631,h+.216,1.05,1.379,"sand",curved=True,y=-.314)
            m.box(x+w/12,-.167,.01,.773,.944,10.472,"brick")
    else:
        gable(m,0,h-.03,w*.645,5.716,"brick","sand")
        lancet(m,0,1.79,5.617,11.968,bars=5,trim="sand")
        for sign in (-1,1):
            lancet(m,w*.355*sign,1.79,3.697,7.214,bars=3,trim="sand")
            m.box(w*.203*sign,-.131,.072,.729,.86,10.635,"brick")
        m.box(w*.191,.723,10.049,1.101,1.548,5.91,"brick")
        pane(m,w*.191,14.293,.618,1.287,"sand",curved=True,y=-.084)

def norlands(m,w,h):
    if w>18 or w<16:
        for j in range(3):
            lancet(m,(j-1)*w/3,1.988,w*.154,6.822)
        entablature(m,0,h-.391,w,"sand")
        return
    m.rectangular(0,9.663,[(h-.136,15.813,18.921),(h+3.621,13.082,1.082)],"slate",.183)
    m.box(0,2.44,-.214,6.151,6.843,23.561,"flint")
    for z in (3.89,12.399,15.967,21.922,23.179):
        m.box(0,2.383,z,6.559,7.112,.276,"limestone")
    for sign in (-1,1):
        xx=sign*3.033
        m.box(xx,-.962,.043,.68,.722,22.781,"sand")
        lathe(m,xx,-.971,[(22.69,.462),(24.05,.407),(25.496,.053)],"limestone",4)
        lancet(m,sign*1.087,16.579,1.776,4.894,-1.028,1)
        lancet(m,sign*w*.349,2.07,2.078,6.532)
    dial(m,0,14.406,1.358,-1.132)
    lancet(m,0,4.154,3.948,7.723,-1.026,4)
    gable(m,0,3.271,4.104,2.169,"sand","limestone",-1.348)
    lancet(m,0,.032,2.394,3.846,-1.437,1)


def luke(m,w,h):
    x=w*.159
    pane(m,x,1.261,w*.373,h-1.794,"iron","iron",bars=3)
    for sign in (-1,1):
        masonry(m,x+sign*w*.233,-.53,.018,1.211,h+.37,"brick",.244)
    for j in range(10):
        m.box(x,-.19,1.47+j*.667,w*.376,.079,.048,"iron")
    for sign in (-1,1):
        m.box(x+sign*w*.233,-.159,.009,1.264,.711,h+.46,"brick")
    lathe(m,-w*.293,1.981,[(-.641,2.74),(h-.973,2.74),(h-.84,2.788)],"brick",24)


def soho(m,w,h):
    x=-w*.167
    lathe(m,x,2.856,[(-.177,3.706),(7.073,3.724),(7.18,3.918),(7.464,3.873),
                      (7.621,3.643),(14.86,3.618),(15.346,3.832),(15.743,3.688)],"brick",16)
    for j in range(16):
        a=j*math.pi/8
        u,v=x+3.548*math.sin(a),2.856-3.548*math.cos(a)
        rod(m,(u,v,7.374),(u,v,15.493),.082,"clay",6)
        for z in (7.65,14.341,14.717):
            lathe(m,u,v,[(z,.162),(z+.173,.167)],"clay",8)
    m.box(x,2.78,15.68,5.826,6.61,6.911,"brick")
    for sign in (-1,1):
        pane(m,x+sign*1.104,16.671,1.471,4.697,"clay",curved=True,y=-.538)
        m.box(x+sign*2.581,-.558,15.625,.333,.361,6.927,"clay")
    m.box(x,2.728,22.414,6.324,7.162,.433,"clay")
    lathe(m,x,2.766,[(22.793,4.957),(25.431,.11)],"dome-green",4)


def waterloo_patrick(m,w,h):
    # Bare stock brick, open bell stage to the right and narrow central gable.
    gable(m,0,h-.031,w*.44,2.683,"stock","stock")
    m.box(0,-.143,1.671,w*.421,.467,h-1.711,"stock")
    for sign in (-1,1):
        x=sign*w*.319
        pane(m,x,2.521,1.279,2.818,"stock",curved=True,bars=1)
    pane(m,0,.058,2.226,2.886,"limestone",curved=True,bars=2,y=-.393)
    rod(m,(0,-.359,8.14),(0,-.44,8.14),1.712,"limestone",28)
    rod(m,(0,-.429,8.14),(0,-.501,8.14),1.513,"glass",28)
    for i in range(-2,3):
        length=2*math.sqrt(1.51**2-(i*.502)**2)
        m.box(i*.502,-.521,8.14-length*.5,.059,.069,length,"limestone")
        m.box(0,-.542,8.14+i*.502,length,.061,.056,"limestone")
    for sign in (-1,1):
        masonry(m,sign*w*.222,-.033,.151,.712,h-.207,"stock",.417)
    m.box(0,-.409,3.866,.137,.168,2.162,"lead")
    m.box(0,-.417,5.165,1.186,.149,.117,"lead")
    x=w*.344
    for sign in (-1,1):
        m.box(x+sign*1.702,.38,h-.061,.924,1.382,3.841,"stock")
    m.box(x,.421,h+3.647,4.353,1.492,.841,"stock")


def sophia(m,w,h):
    for sign in (-1,1):
        m.box(sign*4.726,1.471,h-.093,7.918,2.946,.304,"slate")
    gable(m,0,h-.061,w,3.113,"brick","sand")
    for j in (-1,0,1):
        pane(m,j*w*.297,.072,2.267,5.044,"sand",curved=True)
        pane(m,j*w*.283,6.51,2.054,5.916,"sand",curved=True)
    for z in (5.914,12.971):
        m.box(0,-.118,z,w+.193,.486,.263,"sand")
    lathe(m,0,13.483,[(h-.047,7.375),(h+2.247,7.34),(h+2.362,7.733),
                       (h+2.626,7.783)],"stock",24)
    for i in range(24):
        a=i*math.pi/12
        c,s=math.cos(a),math.sin(a)
        rod(m,(7.353*c,13.483+7.353*s,h+.131),(7.353*c,13.483+7.353*s,h+2.311),.131,"sand",8)
        for (z1,r1),(z2,r2) in zip(((2.57,7.768),(3.719,7.317),(5.229,6.068)),((3.719,7.317),(5.229,6.068),(6.721,3.759))):
            rod(m,(r1*c,13.483+r1*s,h+z1),(r2*c,13.483+r2*s,h+z2),.036,"lead",6)
    lathe(m,0,13.483,[(h+2.544,7.793),(h+3.715,7.356),(h+5.229,6.107),
                       (h+6.729,3.784),(h+7.382,.464)],"lead",24)


def barnabas_apses(m,w,h):
    for i,r in enumerate((2.097,2.848)):
        x=(-.271,.184)[i]*w
        y=r-.756
        z=(6.075,7.231)[i]
        lathe(m,x,y,[(-.246,r),(z-.37,r),(z-.293,r+.113),(z,r+.145)],"sand",24)
        lathe(m,x,y,[(z-.097,r+.28),(z+r*1.016,.063)],"slate",24)
        for a in (-.81,0,.81):
            start=len(m.verts)
            lancet(m,0,1.637,.832,3.644,0,1,"stock")
            c,s=math.cos(a),math.sin(a)
            m.verts[start:]=[(x+u*c-(v-r)*s,y+u*s+(v-r)*c,t) for u,v,t in m.verts[start:]]
    lathe(m,0,5.823,[(h-.082,w*.409),(h+3.63,.069)],"slate",12)


def old_school(m,w,h):
    measured(m,w,h,"brick","limestone",["wwwwduwwwwww","wwwwwwwwwwww","wwwwwwwwwwww"],
             {"frames":"white","bands":[0,1,2]})
    m.rectangular(0,3.818,[(h-.077,w-.152,7.645),(h+3.512,w-2.132,4.246)],"slate",.137)
    for sign in (-1,1):
        gable(m,sign*w*.389,h-.017,w*.188,3.329,"brick","limestone")
        pane(m,sign*w*.389,h+.168,1.363,1.739,"limestone","white",y=-.151)
    for j in range(6):
        x=(j-2.5)*3.792
        m.box(x,1.023,h+.055,1.738,1.882,2.143,"lead")
        pane(m,x,h+.19,1.22,1.738,"limestone","white",y=.058)


def jewel(m,w,h):
    masonry(m,w*.368,-.031,.074,min(w*.129,1.223),h-.361,"flint",.421)
    m.box(0,.162,h-.163,w+.121,.576,.581,"flint")
    for j in range(3):
        pane(m,-w*.143,.911+j*3.948,1.217,2.344,"limestone",bars=1,curved=True,glass="soot")
    if w>9:
        pane(m,w*.297,.02,1.412,2.849,curved=True,glass="black")
    else:
        m.box(0,1.737,h-.149,w,3.509,1.767,"flint")
        m.box(0,1.723,h+1.519,w+.217,3.761,.301,"stock")


FRONTS.update({
    "andrew-wardrobe": ("brick",wardrobe,[0]),
    "auriol-rowing": ("stock",auriol,[0]),
    "lodge-cafe": ("limestone",lodge,[0]),
    "holy-trinity-roman-catholic-church": ("sand",holy_trinity,[0]),
    "kensington-temple": ("sand",temple,[0]),
    "new-west-end-synagogue": ("brick",synagogue,[0,1]),
    "st-cyprians": ("brick",cyprian,[0,1,2,3]),
    "st-james-norlands": ("flint",norlands,[0,1,9,10]),
    "st-luke-bush": ("brick",luke,[0]),
    "st-patrick-s-church-soho-square": ("brick",soho,[0]),
    "st-patricks": ("stock",waterloo_patrick,[0]),
    "st-sophia": ("brick",sophia,[0]),
    "the-chapel-of-the-house-of-st-barnabas-in-soho": ("sand",barnabas_apses,[0]),
    "the-old-school": ("brick",old_school,[11]),
    "jewel-tower": ("flint",jewel,[0,2,7,8]),
})

def gallery(m,w,h):
    for j in range(6):
        x=w*(j-2.5)/6
        pane(m,x,.135,w*.098,4.778,"pale-stone",curved=True,bars=1,glass="soot")
        for side in (-1,1):
            pane(m,x+side*w*.024,5.94,w*.037,6.425,"pale-stone",curved=True,bars=1)
        pane(m,x,13.91,w*.109,3.942,"pale-stone",curved=True,bars=4)
        for q in (-1,0,1):
            xx=x+q*1.549
            for side in (-1,1):
                rod(m,(xx-.692*side,-.19,12.605),(xx+.692*side,-.19,13.937),.123,"limestone")
        pane(m,x,h+.816,1.744,2.41,curved=True,y=.541)
        m.box(x,.973,h+.12,2.12,1.282,.675,"limestone")
    for z in (5.271,18.133,h-.382):
        entablature(m,0,z,w,"limestone")
    m.rectangular(0,5.52,[(h-.074,w-.782,11.237),(h+4.627,w-6.463,5.281)],"slate",.221)


def oxford_store(m,w,h):
    m.box(0,-.09,.026,w-.41,.247,h-.136,"soot")
    for j in range(22):
        x=(j-10.5)*(w-.45)/22
        pane(m,x,.218,3.354,3.697,"iron","iron",bars=2,y=-.22)
        if j<19:
            m.box(x,-.227,5.213,3.675,.161,h-7.954,"glass",sheen=True)
            for f in range(5):
                m.box(x,-.343,6.762+f*3.69,3.746,.152,.203,"silver")
            for q in (-1,1):
                m.box(x+q*.941,-.368,5.116,.103,.211,h-7.557,"lead")
            m.box(x-1.887,-.373,5.154,.33,.483,h-7.227,"limestone")
    m.box(w*.43,-.245,5.021,w*.137,.623,h-5.061,"pale-stone")
    m.box(0,-.383,h-.292,w+.124,.99,.268,"limestone")
    m.box(0,-.618,4.113,w+.221,1.288,1.148,"soot")


def fleet_bank(m,w,h):
    measured(m,w,h,"limestone","pale-stone",["-wwwwww","-wwwwww","-aaaaaa"],{"base":"flint","bands":[0,1,2]})
    x=-w*.413
    for j in range(14):
        m.box(x,-.318,j*.508,w*.182,.883,.479,"limestone")
    pane(m,x,.131,2.958,5.328,"stock",curved=True,y=-.785,glass="soot")
    for z in (7.03,12.23):
        pane(m,x,z+.504,2.731,3.83,"pale-stone",y=-.096)
        m.box(x,-.252,z+.037,w*.209,1.412,.347,"pale-stone")
    for i in range(6):
        pier(m,(i-2.5)*w/7+w/14,1.517,4.893,.208,"limestone",-.316)


def fountain_court(m,w,h):
    for i in (-2,-1,0,1,2):
        x=i*w*.194
        lancet(m,x,2.472,2.621,8.333,bars=3,trim="sand")
    x=w*.268
    m.box(x,1.456,h-.26,4.218,4.257,2.941,"stock")
    for sign in (-1,1):
        lancet(m,x+sign*.916,h+.126,1.184,2.19,-.696,2)
    lathe(m,x,1.471,[(h+2.633,2.438),(h+2.898,2.422),(h+3.265,1.74)],"copper")
    lathe(m,x,1.471,[(h+3.223,1.826),(h+6.923,1.813)],"soot")
    for i in range(8):
        a=i*math.pi/4
        start=len(m.verts)
        pane(m,0,h+3.921,.698,2.313,"iron",curved=True,bars=2)
        c,s=math.cos(a),math.sin(a)
        m.verts[start:]=[(x+u*c-(v-1.692)*s,1.471+u*s+(v-1.692)*c,t) for u,v,t in m.verts[start:]]
    lathe(m,x,1.471,[(h+6.911,2.026),(h+8.197,.235)],"dome-green")
    rod(m,(x,1.471,h+8.119),(x,1.471,h+9.428),.056,"gold",6)
    rod(m,(x-.717,1.471,h+9.219),(x+.731,1.471,h+9.219),.084,"gold")


def south_korea(m,w,h):
    for j in range(6):
        x=w*(j-2.5)/6
        for f in range(6):
            z=.123+f*h/6
            pane(m,x,z,w*.144,3.149,"lead","iron",bars=2)
        m.box(x-w/12+.086,-.22,.03,.196,.558,h,"iron")
        m.box(x-w/12+.091,-.523,.02,.134,.104,h-.012,"lead")
    rod(m,(1.837,.029,5.746),(1.833,-3.056,8.961),.059,"silver",8)


def engine_house(m,w,h):
    x=-w*.353
    m.box(x,1.336,-.321,w*.203,4.647,h+7.252,"stock")
    for sign in (-1,1):
        masonry(m,x+sign*1.867,-.974,.257,.671,h+2.742,"stock",.389)
    for level in (h+3.33,h+6.677):
        m.box(x,1.296,level,w*.223,4.988,.347,"flint")
    for j in (-1,1):
        pane(m,x+j*1.024,h+4.016,1.221,2.214,"flint",curved=True,y=-1.022)
    for j in range(3):
        for f in range(3):
            if f==1 and j!=1:
                continue
            pane(m,(j-.312)*3.467,3.886+f*4.299,2.142,3.536,"stock",curved=True)
    for level in (h-3.239,h-1.019,h-.235):
        m.box(0,-.115,level,w+.053,.469,.197,"flint")
    for j in range(18):
        m.box((j-8.5)*w/18,-.102,h-2.861,.441,.407,1.686,"stock")


def ashfield(m,w,h):
    if w<15:
        for sign in (-1,1):
            m.box(sign*w*.286,-.21,.04,w*.363,.687,h-.193,"stock")
            m.box(sign*w*.091,-.087,.02,.298,.282,h-.647,"soot")
        pane(m,0,.168,1.512,2.739,"stock",glass="black")
    else:
        for i in range(16):
            x=(i-7.5)*w/16
            for j in range(7):
                pane(m,x,j*3.417+1.219,1.416,2.026,"stock",bars=1)
    m.box(0,-.298,h-1.846,w+.264,.949,1.928,"stock")


def imperial(m,w,h):
    for j in range(9):
        x=(j-4)*w/9
        m.box(x,-.15,.081,.119,.411,h-.182,"silver")
        for i in range(6):
            m.box(x,-.224,1.047+i*3.313,w/9-.055,.106,.086,"lead")
    for j in range(5):
        x=(j-2)*w*.235
        m.box(x,-2.352,-.073,.239,.316,h+.425,"white")
        m.box(x,-1.182,h+.057,.256,2.927,.292,"white")
    for i in range(9):
        x=(i-4)*w/9
        m.box(x,-1.171,h-.094,.11,2.419,.131,"silver",.012)
    for z in (h+.064,4.177):
        m.box(0,-2.411,z,w*.977,.293,.303,"white")


def civic(m,w,h):
    reveal(m,0,0,.126,w*.674,h*.36,"clay")
    for j in (-1,0,1):
        reveal(m,j*w*.294,-.903,3.818,w*.166,2.12,"brick")
    for sign in (-1,1):
        masonry(m,sign*w*.442,-.027,.016,.712,h-.941,"brick",.308)
    pane(m,0,.126,w*.674,h*.36,"clay",bars=5,glass="soot")
    for j in range(3):
        x=(j-1)*w*.294
        m.box(x,-.37,3.029,w*.273,.981,3.632,"brick")
        pane(m,x,3.818,w*.166,2.12,"brick",bars=3,y=-.903)
    m.box(0,-.063,h-.781,w+.013,.21,.733,"clay")
    for j in range(6):
        m.box(0,-.137-j*.204,-.372+j*.021,w*.739-j*.018,1.847-j*.215,1.014-j*.136,"stock")


def artilleries(m,w,h):
    n=7
    measured(m,w,h,"brick","clay",["ggguggg"]+["bbbbbbb"]*5+["wwwwwww"],
             {"frames":"white","bands":[0,2,4,6]})
    for j in range(n):
        x=(j-3)*w/n
        gable(m,x,h-.042,w*.132,1.951,"brick","limestone")
        for z in (8.417,16.326,24.411):
            m.box(x,-.524,z,w*.118,1.049,.187,"limestone")
        if j%2:
            m.box(x,-.056,h-.097,.834,.553,2.486,"brick")
    lancet(m,0,.027,3.267,7.866,-.951,1)


def lister(m,w,h):
    n=16
    measured(m,w,h,"brick","sand",["A"*n,"t"*n,"a"*n,"w"*n],{"bands":[0,2,3]})
    for i in range(4):
        x=(i-1.5)*w/4
        gable(m,x,h-.074,7.426,3.996,"brick","sand")
        pane(m,x,h+.255,2.512,1.577,"sand",y=-.238)
        for sign in (-1,1):
            m.box(x+sign*4.111,-.173,.22,.541,.638,h+.21,"clay")


def princess(m,w,h):
    measured(m,w,h,"brick","sand",["ggedgg","aaaaaa","wwwwww"],
             {"base":"soot","front":"iron","bands":[0,1,2]})
    x=w*.181
    m.box(x,.816,h-.152,4.899,2.07,2.687,"sand")
    pane(m,x,h+.133,2.418,2.054,"limestone",curved=True,y=-.249)
    lathe(m,x,1.261,[(h+2.491,3.413),(h+3.672,1.48),(h+4.024,.24)],"lead",8)


def adelaide(m,w,h):
    measured(m,w,h,"brick","limestone",["gggdeggg","wbbwwbbw","wbbwwbbw"],
             {"base":"iron","front":"soot","frames":"white"})
    for sign in (-1,1):
        x=w*.261*sign
        gable(m,x,h-.011,4.747,2.414,"pale-stone","soot",-.649)
        for j in range(-3,4):
            m.box(x+j*.504,-.791,h+.034,.163,.153,2.144-abs(j)*.496,"soot")
        m.box(x,-.431,h-.15,4.679,.972,.184,"iron")

def anchor(m,w,h):
    measured(m,w,h,"stock","limestone",["aaaaaa","wwwwww","tttttt","aaaaaa"],{"frames":"white","bands":[0,2]})
    if w<20:
        gable(m,0,h-.067,w*.92,6.171,"stock","limestone")
        lathe(m,0,2.876,[(h-.074,1.62),(h+11.63,1.205),(h+12.137,1.452)],"stock",12)
    else:
        for i in range(12):
            m.box((i-5.5)*w/12,-.203,11.42,.347,.589,h-10.911,"white")
        m.box(w*.283,3.186,h-.04,5.04,5.1,4.772,"white")
        lathe(m,w*.283,3.186,[(h+4.56,3.631),(h+6.127,1.283),(h+7.876,.256)],"lead",8)


def cardinal(m,w,h):
    for f in range(11):
        m.box(0,-.113,3.07+f*4.332,w-.063,.352,.31,"lead")
    for j in range(19):
        m.box((j-9)*w/19,-.224,.032,.165,.454,h-.214,"silver")
    for sign in (-1,1):
        for y in (-.422,-1.807):
            rod(m,(0.201*sign,y,.112),(sign*12.28,y,25.606),.338,"silver",8)
        for i in range(1,10):
            rod(m,(sign*1.233*i,-.398,i*2.565),(sign*1.233*i,-1.838,i*2.565),.113,"white")
    for j in range(1,16):
        z=1.599*j
        x=z*.471+.231
        m.box(0,-1.065,z,2*x,1.363,.131,"silver",.026)
        for sign in (-1,1):
            rod(m,(sign*x,-1.951,z),(sign*x,-.256,z),.079,"lead",8)
    for j in range(12):
        x1=-12.37+j*2.063
        crown=lambda x:29.15-.023*x*x
        slab_y(m,[(x1,crown(x1)),(x1+2.048,crown(x1+2.048)),(x1+2.048,crown(x1+2.048)+.291),
                  (x1,crown(x1)+.291)],-2.284,.168,"glass")
        rod(m,(x1,-2.313,crown(x1)),(x1+2.063,-2.313,crown(x1+2.063)),.155,"silver",8)


def college(m,w,h):
    n=max(3,round(w/2.624))
    measured(m,w,h,"stock","sand",["a"*n,"s"*n,"s"*n],{"frames":"white","bands":[0,2]})
    if w>19:
        for j in range(4):
            pane(m,(j-1.5)*4.279,h+.142,1.181,1.264,"lead","white",y=.086)
        m.rectangular(0,3.24,[(h-.103,w,6.505),(h+2.152,w-3.634,3.052)],"slate",.272)


def curved_bays(m,x,r,z,h,levels,wall,glass):
    # Project the centre of the balcony by 0.9 m, keeping the ends in the wall.
    for f in range(levels):
        t=z+f*h
        for j in range(10):
            a=(j-5)*.168
            b=a+.166
            def point(theta,dr):
                return x+(r+dr)*math.sin(theta),r-.913-(r+dr)*math.cos(theta)
            corners=[point(a,0),point(b,0),point(b,-.273),point(a,-.273)]
            prism(m,corners,t,t+h-.043,glass)
            prism(m,[point(a+.001,.223),point(b-.001,.223),point(b-.001,-.366),point(a+.001,-.366)],t-.051,t+h*.26,wall)
            u,v=point(a,.017)
            m.box(u,v,t-.063,.104,.126,h+.042,"iron")


def doggett(m,w,h):
    m.box(0,-.047,.026,w-.139,.198,h-.236,"glass")
    for i in range(10):
        angle=(i-4.5)*.168
        x=1.228+9.113*math.sin(angle)
        y=8.202-9.113*math.cos(angle)
        for f in range(3):
            m.box(x,y-.026,1.748+f*4.529,.073,.147,3.092,"iron",.009)
    curved_bays(m,1.228,9.132,.503,4.529,3,"limestone","glass")
    m.box(-w*.379,-.184,.017,2.373,1.217,h+.431,"limestone")
    for j in range(4):
        m.box(.804,-.497,.741+4.081*j,w*.718,1.054,.219,"pale-stone")


def police(m,w,h):
    n=round(w/3.773)
    measured(m,w,h,"sand","limestone",["a"*n,"s"*n,"s"*n,"s"*n,"s"*n],{"bands":[0,3,4]})
    curved_bays(m,w*.398,6.415,.197,4.635,4,"sand","soot")


def park_modern(m,w,h):
    measured(m,w,h,"soot","iron",["g"*16]+["t"*16]*7,{"bands":[0,6]})
    for j in range(5):
        curved_bays(m,(j-2)*w*.195,7.983,5.978,5.142,7,"sand","glass")
        m.box((j-2.5)*w*.195,-.376,6.096,.853,1.249,35.897,"limestone")


def gorilla(m,w,h):
    for j in range(18):
        a,b=(j-9)*.107,(j-8)*.107
        def point(t):
            return 2.647+7.514*math.sin(t),2.035-4.219*math.cos(t)
        x,y=point(a)
        x2,y2=point(b)
        rod(m,(x,y,.03),(x,y,h+.814),.067,"iron",6)
        for z in (.21,h-.126,h+.738):
            rod(m,(x,y,z),(x2,y2,z+.011),.093,"iron",6)
        rod(m,(x,y,h+.766),(2.649+.11*x,3.009,h+.771),.054,"iron")
    reveal(m,-w*.369,0,.117,1.748,3.135,"white")
    pane(m,-w*.369,.117,1.748,3.135,"white",glass="soot")
    pane(m,-w*.241,h-1.596,w*.429,1.332,"white",bars=9)


def petersham(m,w,h):
    measured(m,w,h,"sand","limestone",["awwaaaw","wbbwbww","waaaaww","wttttww"],{"bands":[0,1,3]})
    x=w*.215
    gable(m,x,h-.014,w*.294,3.772,"clay","sand")
    pane(m,x,h+.273,1.824,2.02,"limestone",curved=True,y=-.183)
    for j in (1,2):
        rail(m,x,h*j/4.01,w*.328,-.861)
        m.box(x,-.578,h*j/4.01-.131,w*.343,1.209,.181,"limestone")


def tower_hotel(m,w,h):
    n=max(3,round(w/3.316))
    for f in range(11):
        z=4.762+3.284*f
        m.box(0,-.062,z,w-.039,.396,1.943,"glass")
        m.box(0,-.165,z-.836,w-.154,.781,.916,"sand")
        for i in range(n):
            m.box((i+.5-n/2)*w/n,-.236,z-.028,.419,.373,2.063,"sand")
    for j in range(3):
        m.box(0,3.128,h-.168+j*2.21+w*.014,w*(.79-j*.155),6.847-j*1.457,2.422,"stock")


FRONTS.update({
    "anchor-brewhouse": ("stock",anchor,[0,1,7]),
    "artillery-mansions": ("brick",artilleries,[0]),
    "ashfield-house": ("stock",ashfield,[0,2,4,6]),
    "cardinal-place": ("glass",cardinal,[0]),
    "charing-police": ("sand",police,[0]),
    "college-of-arms": ("stock",college,[0,1,-1]),
    "doggetts-blackfriars": ("limestone",doggett,[0]),
    "embassy-of-south-korea": ("lead",south_korea,[0,1]),
    "engine-rooms": ("stock",engine_house,[0]),
    "gorilla-house": ("white",gorilla,[0]),
    "guildhall-gallery": ("limestone",gallery,[0]),
    "imperial-entrance": ("glass",imperial,[0,1]),
    "john-lewis": ("limestone",oxford_store,[0]),
    "kensington-town": ("brick",civic,[0]),
    "lister-hospital": ("brick",lister,[0]),
    "middle-temple-hall": ("brick",fountain_court,[0]),
    "park-modern": ("soot",park_modern,[0]),
    "petersham": ("sand",petersham,[0]),
    "princess-victoria": ("brick",princess,[0]),
    "queen-adelaide": ("brick",adelaide,[0]),
    "the-old-bank-of-england": ("limestone",fleet_bank,[0]),
    "the-tower-hotel": ("sand",tower_hotel,[0,12,13]),
})
