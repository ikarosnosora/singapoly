"""老巴刹。以片主 0488、0489 和 lau pasat 00、01、05、07 为准。
八角形通透的熟食中心，两层退台红棕陶瓦，八面人字入口和扇形铁花，
白色挂落与铸铁拱券、深绿铁柱，中央奶油色四面钟楼和镂空尖顶。
"""
from kit import *
from math import pi,sin,cos,atan,hypot
def build():
    O=[]
    ivory=ceramic('ivory'); green=paint('#235448'); gold=metal('#CE9C46')
    tile=mat('Oxide roof','#A8513E',rough=.62,var=.09)
    rib=mat('Tile crest','#BA6351',rough=.57,var=.1)
    cream=clay('#E8D2AB'); pane=glass('#25423B',night_glow=1.4)
    def octagon(R,z):
        return [(R*sin((j+.5)*pi/4),-R*cos((j+.5)*pi/4),z) for j in range(8)]
    def base(R,z,h,m,r=.004):
        O.append(prism([p[:2] for p in octagon(R,z)],h,m,(0,0,z),r,2))
    def roof(R,r,z,h):
        O.append(rounded(loft([octagon(R,z-.017),octagon(R,z),octagon(r,z+h)],tile),.003,2))
        base(R-.004,z-.028,.012,ivory)
        base(r-.009,z+h-.005,.051,pane)
    base(.669,0,.021,clay('concrete'),.008)
    base(.647,.018,.014,clay())
    base(.349,.03,.217,paint("#323D35"))
    roof(.65,.441,.256,.119)
    roof(.465,.179,.422,.103)
    def B(x,y,z,w,d,h,m,r=.003):
        O.append(box((w,d,h),(x,y,z),m,r,2))
    B(0,0,.494,.204,.204,.155,cream)
    B(0,0,.633,.228,.228,.019,ivory)
    B(0,0,.649,.165,.165,.049,cream)
    B(0,0,.687,.184,.184,.014,ivory)
    B(0,0,.698,.16,.16,.128,cream)
    def ring(r,z):
        return [(-r,-r,z),(r,-r,z),(r,r,z),(-r,r,z)]
    O.append(rounded(loft([ring(.106,.646),ring(.077,.68)],green),.004))
    O.append(rounded(loft([ring(.091,.818),ring(.028,.874)],cream),.003))
    O.append(cyl(.004,.087,(0,0,.865),gold,.001))
    # Eight identical radial trusses. Build the south bay, then rotate it.
    L=[]
    def beam(x,y,z,w,d,h,m,r=.002,a=0):
        L.append(box((w,d,h),(x,y,z),m,r,2,(0,a,0)))
    for x in (-.219,-.088,.088):
        L.append(lathe([(0,0),(.019,0),(.019,.018),(.014,.024),(.014,.049),(.011,.054),(.01,.155),(.012,.161),(.012,.172),(.017,.18),(.018,.197),(0,.197)],green,64,(x,-.529,.031)))
    for f in (-1,1):
        beam(f*.055,-.518,.312,.152,.209,.018,tile,.003,f*.668)
        beam(f*.055,-.624,.303,.152,.015,.014,ivory,.002,f*.668)
    beam(0,-.537,.218,.451,.031,.021,green)
    # Scalloped cast-iron brackets, one complete arch per opening
    for left,right in [(-.219,-.088),(-.088,.088),(.088,.219)]:
        r=(right-left)/2; x=(right+left)/2
        for y,m,t in [(-.536,ivory,.006),(-.544,green,.002)]:
            L.append(tube([(x+r*cos(j*pi/32),y,.149+.064*sin(j*pi/32)) for j in range(33)],t,m,smooth_path=False,seg=6))
        for f in (-1,1):
            u=x+f*(r-.017)
            L.append(tube([(u+.009*cos(j*pi/12),-.537,.202+.009*sin(j*pi/12)) for j in range(24)],.0026,ivory,cyclic=True,smooth_path=False,seg=4))
            beam(x+f*(r-.005),-.534,.168,.01,.015,.048,ivory)
        L.append(cyl(.003,.025,(x,-.49,.198),green,.001))
        L.append(lathe([(0,0),(.009,.003),(.012,.014),(.009,.021),(0,.023)],lamp('#FFC374',glow_k=.22,night_glow=5),64,(x,-.49,.18)))
    # Fanlight and toothed white bargeboards in the front gable
    L.append(at(prism([(-.115,0),(.115,0),(0,.089)],.015,pane,r=.002),(0,-.604,.25),(pi/2,0,0)))
    for k in range(11):
        a=k*pi/10
        L.append(tube([(0,-.622,.253),(.086*cos(a),-.622,.253+.06*sin(a))],.0032,green,smooth_path=False,seg=4))
    L.append(tube([(.086*cos(k*pi/24),-.622,.253+.06*sin(k*pi/24)) for k in range(25)],.006,green,smooth_path=False,seg=6))
    beam(0,-.62,.241,.228,.019,.013,ivory)
    for f in (-1,1):
        for j in range(7):
            beam(f*(.01+j*.016),-.624,.336-.0126*j,.009,.009,.019,ivory)
        for j in range(8):
            beam(f*(.124+j*.016),-.593,.215,.011,.013,.017,ivory)
        beam(.163*f,-.422,.041,.107,.068,.082,green)
        beam(.163*f,-.425,.122,.118,.073,.009,ivory)
        beam(.163*f,-.404,.145,.121,.008,.031,lamp('#FFCC87',glow_k=.03,night_glow=1.6))
        beam(.163*f,-.391,.092,.116,.027,.057,pane)
    # Courses of overlapping tiles and raised hip seams
    for R,r,z,h in [(.65,.441,.256,.119),(.465,.179,.422,.103)]:
        def course(t): return ((1-t)*R+t*r)
        N=round((R-r)/.019)
        for k in range(N):
            t=(k+.22)/N; rad=course(t)
            beam(0,-rad*cos(pi/8),z+h*t,.7654*rad,.008,.0055,rib)
        L.append(tube([octagon(R,z+.003)[0],octagon(r,z+h+.003)[0]],.006,rib,smooth_path=False))
        for j in range(-7,8):
            beam(j*r*.047,-r*.924,z+h,.007,.008,.049,ivory)
        beam(0,-r*.924,z+h,.765*r,.012,.007,ivory)
    # Cast ridge cresting with open diamond tracery, tied to both rails
    beam(0,-.429,.414,.356,.007,.006,ivory)
    beam(0,-.429,.439,.356,.005,.004,ivory)
    for j in range(-7,8):
        x=j*.0225
        L.append(tube([(x,-.429,.414),(x+.011,-.429,.427),(x,-.429,.441),(x-.011,-.429,.427)],.0018,ivory,cyclic=True,smooth_path=False,seg=4))
    for f in (-1,1):
        for i in range(1,7):
            x=.016*i
            beam(f*x,-.519,.374-x*.79,.006,.209,.005,rib,.002,f*.668)
        # Gridded stall fronts leave the central aisle open.
        beam(f*.095,-.323,.065,.136,.009,.135,pane)
        for i in range(4):
            beam(f*(.033+.042*i),-.331,.059,.006,.009,.148,green)
        beam(f*.095,-.332,.142,.133,.008,.008,green)
        beam(f*.094,-.416,.171,.046,.019,.011,lamp('#FFC777',glow_k=.13,night_glow=2.6))
        L.append(tube([(f*.093,-.417,.178),(f*.093,-.417,.226)],.002,green,smooth_path=False))
    beam(0,-.411,.085,.109,.067,.011,paint('wood'))
    for f in (-1,1):
        for g in (-1,1):
            beam(f*.04,-.411+.023*g,.032,.009,.008,.054,green)
        for x in (-.031,.031):
            beam(x,-.411+f*.056,.032,.01,.01,.03,green)
            beam(x,-.411+f*.056,.061,.031,.031,.009,paint('wood_dark'))
    # Pale underside of the arches extends well below the pitched fascia.
    for x,r in [(-.1535,.0655),(0,.088),(.1535,.0655)]:
        L.append(tube([(x+r*cos(j*pi/32),-.544,.137+.066*sin(j*pi/32)) for j in range(33)],.004,ivory,smooth_path=False,seg=6))
    # Clock, hands, and louvred belfry on alternating sides
    source=bake(L,'Market truss')
    O.extend(copies(source,[((0,0,0),k*pi/4,1) for k in range(8)]))
    retire(source)
    L=[]
    for j in (-1,0,1):
        x=j*.052
        beam(x,-.104,.535,.04,.009,.088,pane)
        beam(x,-.113,.535,.004,.005,.09,ivory)
        for i in range(3): beam(x,-.112,.546+.023*i,.042,.006,.004,ivory)
        L.append(tube([(x+.022*cos(i*pi/20),-.113,.614+.018*sin(i*pi/20)) for i in range(21)],.004,ivory,smooth_path=False))
    for f in (-1,1):
        beam(.093*f,-.102,.514,.023,.023,.121,ivory)
        beam(.074*f,-.08,.697,.015,.012,.128,ivory)
        beam(.04*f,-.08,.834,.101,.017,.012,ivory,.002,f*.56)
    for k in range(-5,6): beam(.013*k,-.085,.663,.007,.009,.026,ivory)
    for radius,y,m in [(.061,-.081,gold),(.056,-.087,paint('ink')),(.049,-.094,lamp('#FFF0C3',glow_k=.07,night_glow=2.6))]:
        L.append(at(cyl(radius,.009,m=m,r=.002),(0,y,.761),(pi/2,0,0)))
    for j in range(12):
        a=j*pi/6
        beam(.043*sin(a),-.104,.761+.043*cos(a),.004,.006,.009,paint('ink'),.001,a)
    for angle,length in [(-1.04,.027),(1.047,.04)]:
        L.append(tube([(0,-.11,.761),(length*sin(angle),-.11,.761+length*cos(angle))],.0036,paint('ink'),smooth_path=False))
    L.append(tube([(-.031,0,.869),(-.029,-.01,.894),(0,-.008,.925),(0,0,.934)],.0027,ivory))
    source=bake(L,'Four faces • ten past ten')
    O.extend(copies(source,[((0,0,0),k*pi/2,1) for k in range(4)]))
    retire(source)
    return [bake(O,'Telok Ayer Market')]
REVIEW=dict(res=(792,730),samples=28,views=((-14,17),(29,25),(150,14),(-9,58)),close=[(9,9,.53,(.5,.26,.48))])
