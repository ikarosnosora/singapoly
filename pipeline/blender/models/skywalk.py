"""Fort Siloso Skywalk. Photo keys under refs/skywalk.
1. Tall lift tower with a rounded perforated camouflage screen, cool green & rust (walk04, walk11).
2. Glass lift and a spiral ribbon of steps, shaded top landing under a broad silvery cap (bridge10).
3. Long slender curving deck over the crowns, a triangular truss below the edge (bridge00, photos08).
4. Open polygonal steel piers with crossed diagonals and tall forked V heads (photos05).
5. Fine grating, mesh guards, pale lower panels and illuminated handrails (bridge03).
6. Shallow arched shade sails suspended on the ends of leaning masts (bridge05).
7. A pair of old coastal guns on a small bank (fort01, fort03).
The bays under the bridge are open for the island's own trees. Z = .75 at the deck.
"""
from kit import *
from math import sin, cos, pi

Z = .75
CX, CY = -.69,.12
HALF = .084
STAIRS = 88

def polar(r, a, z):
    return Vector((CX+r*cos(a), CY+r*sin(a), z))

def path(t, y=0., z=Z):
    """Cross-sections are perpendicular to the centreline in plan."""
    a = heading(t)
    return Vector((-.57+1.385*t-y*sin(a), CY-.22*sin(pi*t)**2+y*cos(a), z))

def heading(t):
    return math.atan2(-.22*pi*sin(TAU*t),1.385)

def pipe(points, r, m):
    return tube(points, r, m, smooth_path=False, seg=12)

def span(w, h, y, z, m):
    rings = [[path(i/100,y+u*w/2,z+v*h/2) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]] for i in range(101)]
    return rounded(loft(rings,m),min(.003,w*.22,h*.22),3)

def pier_shoes(t,node,steel):
    """Flange plates, anchors, collars and a small recessed light under each fork."""
    L = []
    bolt = metal('#6F797F',rough=.3)
    for i in range(3):
        L.extend([cyl(.018,.006,node(i,.029),steel,r=.0015),
                  cyl(.014,.005,node(i,.536),steel,r=.001)])
        for k in range(4):
            a = k*pi/2
            p = node(i,.035)+Vector((.014*cos(a),.014*sin(a),0))
            L.append(cyl(.002,.0025,p,bolt,r=.0006,seg=6))
    for j in range(3):
        h = .033+.127*(j+1)
        for i in range(3):
            L.append(pipe([node(i,h),node((i+1)%3,h)],.0035,steel))
    L.extend([cyl(.013,.018,path(t,0,.651),steel,r=.002),
              cyl(.010,.0025,path(t,0,.650),lamp('#FFDB9A',night_glow=6),r=.0008)])
    return L

def pier(t, steel):
    L = []
    offsets = [(-.034,-.037),(.034,-.037),(0,.043)]
    def node(i,z):
        x,y = offsets[i]
        return path(t,y,z) + Vector((cos(heading(t))*x,sin(heading(t))*x,0))
    L.extend(pier_shoes(t,node,steel))
    L.append(cyl(.083,.03,path(t,0,0),clay('concrete'),.007))
    for i in range(3):
        L.append(pipe([node(i,.03),node(i,.542)],.010,steel))
        for j in range(4):
            lo = .033+j*.127
            L.extend([pipe([node(i,lo),node((i+1)%3,lo+.127)],.0036,steel),
                      pipe([node((i+1)%3,lo),node(i,lo+.127)],.0036,steel)])
        for s in (-1,1):
            L.append(pipe([node(i,.533),path(t+.067*s,offsets[i][1]*1.55,.720)],.010,steel))
    return L

def shelter(t, steel, dark):
    """Single-sided cantilever, curved soffit and two tie rods."""
    def p(x,y,h):
        a = heading(t)
        return path(t,y,Z+h)+Vector((x*cos(a),x*sin(a),0))
    def rise(y):
        return .18 - .029*(y/.123)**2
    def arch(x,w,h,d,m):
        sections = []
        for k in range(41):
            y = .123*(k/20-1)
            sections.append([p(x+dx*w/2,y,rise(y)+d+dz*h/2)
                             for dx,dz in ((-1,-1),(-1,1),(1,1),(1,-1))])
        return rounded(loft(sections,m),min(.002,w*.3,h*.3),3)
    L = [arch(0,.148,.011,0,paint('#D4D5CC'))]
    for x in (-.071,.071):
        L.append(arch(x,.009,.019,-.004,steel))
        L.append(arch(x,.004,.004,-.014,lamp('#FFE6B3',glow_k=.02,night_glow=1.5)))
        L.append(pipe([p(x,.084,-.012),p(x,.117,.219)],.0083,steel))
        L.append(pipe([p(x,.117,.217),p(x,-.076,rise(-.076)+.005)],.0021,dark))
    for x in (-.042,-.021,0,.021,.042):
        L.append(arch(x,.002,.003,.005,steel))
    for y in (-.089,-.026,.046,.085):
        L.append(pipe([p(-.07,y,rise(y)-.01),p(.07,y,rise(y)-.01)],.004,steel))
    L.append(pipe([p(.071,.117,.217),p(-.071,.117,.217)],.003,steel))
    return L

def truss(steel):
    L = [span(.017,.015,0,.674,steel)]
    for i in range(24):
        t = (i+.5)/24
        L.append(pipe([path(t,-.083,.718),path(t,.083,.718)],.004,steel))
        for s in (-1,1):
            L.append(pipe([path(t,.078*s,.718),path(t,0,.673)],.0044,steel))
            L.append(pipe([path(i/24,.078*s,.718),path(t,0,.673)],.0042,steel))
    return L

def end_bay(steel, dark):
    """A half-oval glass viewing lip closes the exposed, cut-down end of the walk."""
    def tip(a,z):
        return Vector((.815+.056*cos(a), CY+HALF*sin(a), z))
    def edges(z):
        return [tip(-pi/2+pi*k/64,z) for k in range(65)]
    rim = rounded(loft([[tip(a,z) for a in [-pi/2+pi*k/64 for k in range(65)]]
                        for z in (.725,.744)],steel),.003,3)
    deck_glass = rounded(loft([edges(.744),edges(.750)],glass('#80A8AD',night_glow=.45)),.0015,2)
    L = [rim,deck_glass,pipe(edges(.827),.004,dark),pipe(edges(.830),.0022,lamp('#FFD287',glow_k=.08,night_glow=4.5))]
    for z in (.762,.777,.791,.805,.818):
        L.append(pipe(edges(z),.0012,steel))
    for i in range(1,24):
        a = -pi/2+pi*i/24
        L.append(pipe([tip(a,.746),tip(a,.826)],.0035 if i%6==0 else .00085,dark))
    return L

def deck(steel):
    dark = metal('#83929C',rough=.34)
    grille = metal('#AEB8BC',rough=.42)
    L = truss(steel) + end_bay(steel,dark)
    for t in (.18,.495,.90):
        L.extend(pier(t,steel))
    # Open floor made from closely spaced transverse slats and longer runners.
    grate = mat('siloso grate','#D7D3C8',rough=.44,metal=.22)
    for i in range(180):
        t = (i+.5)/180
        o = box((.0058/cos(heading(t)),.159,.007),path(t,0,Z-.007),grate,.0009,2,
                rot=(0,0,heading(t)))
        L.append(o)
    for i in range(-7,8):
        L.append(span(.0026,.008,.010*i,Z-.008,grille))
    for s in (-1,1):
        L.extend([span(.013,.029,s*.081,.732,steel),span(.012,.005,s*.081,Z-.002,grille),
                  span(.009,.007,s*HALF,.827,dark),span(.004,.017,s*HALF,.764,steel),
                  span(.010,.003,s*HALF,.830,lamp('#FFD287',glow_k=.08,night_glow=4.5))])
        for i in range(161):
            t = i/160
            if i%8:
                L.append(pipe([path(t,s*HALF,.771),path(t,s*HALF,.818)],.00072,grille))
            else:
                p = path(t,s*HALF)
                L.append(box((.006,.008,.080),p,dark,.0014,rot=(0,0,heading(t))))
                L.append(box((.011,.010,.006),p,steel,.0016,rot=(0,0,heading(t))))
        for k in range(5):
            L.append(pipe([path(i/100,s*HALF,.774+.011*k) for i in range(101)],.00098,grille))
    for t in (.265,.73):
        L.extend(shelter(t,steel,dark))
    return bake(L,'Siloso • trestles and deck')

def screen(steel):
    """Staggered, individually folded squares on vertical tension rods. Gaps are open holes."""
    colors = ['#235A57','#387568','#629877','#91B989','#6AB1A6','#BD7753']
    enamel = [mat('siloso scales '+str(i),c,rough=.36,coat=.42,var=.09) for i,c in enumerate(colors)]
    parts, V, F, indices = [], [], [], []
    a0, arc = 1.44, 2.78
    cols, rows = 32, 43
    for i in range(cols):
        a = a0 + arc * (i+.5) / cols
        parts.append(pipe([polar(.152,a,.112),polar(.152,a,.727)],.00165,steel))
        for j in range(rows):
            z = .121 + (j + (i%2)*.5)*.0139
            ripple = j + 1.55*sin(i*.34+j*.15) + .84*sin(i*.72-j*.33)
            n = .55*sin(ripple*.82)+.25*cos(i*.98-j*.52)+.12*sin(i*6.4+j*9.1)
            color = 5 if n < -.67 else 0 if n < -.27 else 1 if n < .09 else 2 if n < .38 else 4 if n < .66 else 3
            start = len(V)
            # Softened corners on the outside. The lower edge tilts out like a louvre.
            for dep, half in ((.152,.0059),(.155,.0059),(.15555,.00535)):
                V.extend(polar(dep-h*.09,a+w/.154,z+h) for w,h in
                         [(-half,-half),(half,-half),(half,half),(-half,half)])
            F.append(tuple(start+k for k in (3,2,1,0)))
            for k in (start,start+4):
                for q in range(4):
                    b,c = k+q,k+(q+1)%4
                    F.append((b,c,c+4,b+4))
            F.append(tuple(start+k for k in (8,9,10,11)))
            indices.extend([color]*10)
    scales = mesh('camouflage screen', V, F, sm=0)
    for m in enamel: scales.data.materials.append(m)
    scales.data.polygons.foreach_set('material_index',indices)
    parts.append(scales)
    for a in (a0,a0+arc):
        parts.append(box((.014,.012,.695),polar(.153,a,.034),steel,.003,rot=(0,0,a)))
    for z in (.112,.725):
        parts.append(pipe([polar(.153,a0+arc*i/90,z) for i in range(91)],.0047,steel))
    return parts

def landing(steel):
    """Open the deck above the last half-flight. The lift opens onto the solid half."""
    sandstone = paint('#DED4BE')
    L = []
    def sector(start,end,inner,outer,z,depth,m):
        q = []
        for i in range(113):
            a = start+(end-start)*i/112
            q.append([polar(r,a,h) for r,h in ((inner,z),(outer,z),(outer,z+depth),(inner,z+depth))])
        return rounded(loft(q,m),.0015,2)
    for r,z,d,m in ((.16,.723,.012,steel),(.163,.735,.015,sandstone)):
        L.append(sector(.03,3.39,.057,.137,z,d,m))
        L.append(lathe([(.136,z), (r-.002,z), (r,z+.002), (r,z+d-.002),
                        (r-.002,z+d),(.136,z+d)],m,128,(CX,CY,0)))
    for z in (.781,.807):
        L.append(pipe([polar(.133,3.39+i*3.06/72,z) for i in range(73)],.0017,steel))
    L.append(pipe([polar(.058,3.39,.806),polar(.133,3.39,.806)],.0023,steel))
    L.append(pipe([polar(.133,3.39,.747),polar(.133,3.39,.807)],.0024,steel))
    return L

def tower_head(steel):
    """Overhanging roof with radial beams, shade fins and a viewing gap facing the bridge."""
    dark = mat('siloso frame','#687981',rough=.34,metal=.38)
    L = landing(steel) + [cyl(.172,.009,(CX,CY,.882),dark,r=.003,seg=96),
         lathe([(0,.89),(.176,.89),(.182,.893),(.183,.904),(.181,.910),
                (.17,.914),(.132,.920),(.06,.924),(0,.925)],steel,128,(CX,CY,0))]
    for i in range(20):
        a = TAU*i/20
        L.append(box((.140,.006,.010),polar(.098,a,.875),dark,.002,rot=(0,0,a)))
    for a0,a1 in ((.65,1.75),(2.48,3.74),(4.5,TAU-.65)):
        for i in range(17):
            a = a0+(a1-a0)*i/16
            L.append(box((.017,.005,.129),polar(.148,a,.748),dark,.0015,rot=(0,0,a+.4)))
    for z in (.774,.800,.827):
        L.append(pipe([polar(.148,.63+(TAU-1.26)*i/96,z) for i in range(97)],.003 if z>.81 else .0018,steel))
    L.append(pipe([polar(.116,TAU*i/100,.877) for i in range(101)],.0025,lamp('#FFE0AD',glow_k=.15)))
    return L

def elevator(steel):
    """A glazed shaft with two guide rails, a suspended car, and landing doors."""
    glass_wall = glass('#73A8AB',rough=.12,alpha=.39,var=0,night_glow=.5)
    door_glass = glass('#447C83',rough=.15,var=.08,night_glow=1.3)
    dark = metal('#4E666C',rough=.31)
    ivory = paint('#E3DDD0')
    L = [cyl(.056,.84,(CX,CY,.035),glass_wall,r=.002,seg=96)]
    for i in range(10):
        a = TAU*i/10
        L.append(box((.004,.004,.838),polar(.057,a,.036),steel,.001,rot=(0,0,a)))
    for i in range(6):
        z = .039+.142*i
        L.append(lathe([(.053,z),(.059,z),(.059,z+.003),(.058,z+.005),(.053,z+.005)],dark,64,(CX,CY,0)))
    # The landing door opens away from the spiral staircase.
    for z,a in ((.037,-pi/2),(.75,.72)):
        rot=(0,0,a)
        L.append(box((.012,.071,.105),polar(.054,a,z),dark,.002,rot=rot))
        for s in (-1,1):
            p = polar(.061,a,z+.002)+Vector((-sin(a),cos(a),0))*(s*.015)
            L.append(box((.005,.028,.088),p,door_glass,.0015,rot=rot))
        L.append(box((.004,.029,.006),polar(.062,a,z+.095),lamp('#FDD49D'),.001,rot=rot))
    for i in (-1,1):
        L.append(pipe([(CX+i*.043,CY,.035),(CX+i*.043,CY,.872)],.0027,dark))
        L.append(pipe([(CX+i*.014,CY,.52),(CX+i*.014,CY,.875)],.0014,dark))
    L.append(cyl(.041,.099,(CX,CY,.431),door_glass,.004))
    for h in (.423,.529):
        L.append(cyl(.044,.009,(CX,CY,h),ivory,.002))
    return L

def entry_visor(steel):
    L = []
    dark = metal('#68797D',rough=.35)
    # Folded porch on a pair of splayed supports, just outside the stair.
    for i in (-1,1):
        x=CX+.072*i
        L.append(pipe([(x,CY-.125,.031),(x,CY-.194,.123)],.006,steel))
        L.append(pipe([(x,CY-.109,.119),(x,CY-.210,.124)],.004,dark))
        L.append(box((.020,.022,.015),(x,CY-.131,.026),steel,.003))
    L.append(box((.181,.108,.010),(CX,CY-.162,.120),steel,.004,rot=(-.06,0,0)))
    L.append(box((.146,.010,.004),(CX,CY-.195,.118),lamp('#FFE3AE',glow_k=.08),.002))
    L.append(box((.174,.071,.022),(CX,CY-.162,0),clay('stone'),.006))
    L.append(box((.162,.032,.012),(CX,CY-.168,.022),clay('concrete'),.003))
    return L

def entry(steel):
    L = [cyl(.174,.035,(CX,CY,0),clay('stone'),r=.009,seg=96)]
    L.extend(entry_visor(steel))
    L.extend(screen(steel))
    L.extend(tower_head(steel))
    L.extend(elevator(steel))
    tread = mat('siloso teak','#BA8B62',rough=.47,var=.12,bump=.10,bump_scale=88)
    def stair(i):
        return .18 + TAU*4*i/STAIRS, .036+.714*i/STAIRS
    outline = [(r*cos(a),r*sin(a)) for r,sgn in ((.132,1),(.055,-1)) for a in [sgn*(k/3-1)*.149 for k in range(7)]]
    source = prism(outline,.006,tread,r=.001,seg=2)
    L.extend(copies(source,[((CX,CY,h-.006),a,1) for a,h in (stair(i) for i in range(STAIRS))]))
    retire(source)
    for i in range(0,STAIRS,2):
        a,h = stair(i)
        L.append(pipe([polar(.128,a,h),polar(.128,a,h+.060)],.0024,steel))
    for r,h0,d,material in [(.126,-.007,.0045,steel),(.129,.030,.0012,steel),
                             (.128,.06,.0033,metal('#909D9E'))]:
        L.append(pipe([polar(r,a,h+h0) for a,h in (stair(i/4) for i in range(4*STAIRS+1))],d,material))
    for i in range(7):
        a = .69+i*(TAU-1.38)/6
        L.append(pipe([polar(.144,a,.032),polar(.144,a,.891)],.006,steel))
    return bake(L,'Siloso • access tower')


def cannon():
    """Turned muzzle with a dark bore, stepped cheeks, trunnions and spoked iron trucks."""
    iron = mat('siloso cast iron','#34444E',rough=.42,metal=.64,coat=.18)
    rim = metal('#566068',rough=.32)
    oak = mat('siloso oak','#B57449',rough=.55,bump=.1,bump_scale=170,var=.12)
    tread = paint('#734733')
    L = [cyl(.092,.015,m=clay('#D6CFBD'),r=.005,seg=96),
         cyl(.079,.006,(0,0,.015),rim,.001),box((.152,.076,.023),(0,0,.020),oak,.004)]
    side = [(-.073,.043),(.046,.043),(.046,.078),(-.008,.078),(-.008,.073),
            (-.031,.073),(-.031,.064),(-.047,.064),(-.047,.056),(-.073,.056)]
    for s in (-1,1):
        L.append(at(prism(side,.012,oak,r=.002),(0,.030*s+.006,0),(pi/2,0,0)))
        L.append(box((.143,.008,.009),(0,.035*s,.024),tread,.002))
        for x,r in [(.028,.021),(-.05,.014)]:
            at_wheel = (x,.043*s,.022+r)
            wheel = lathe([(.75*r,-.005),(r*.94,-.005),(r,-.004),(r,.004),(.94*r,.005),(.75*r,.005)],iron,64)
            L.append(at(wheel,at_wheel,(pi/2,0,0)))
            for k in range(4):
                a = pi*k/4
                p = Vector((.88*r*cos(a),0,.88*r*sin(a)))
                L.append(pipe([Vector(at_wheel)-p,Vector(at_wheel)+p],.00185,rim))
            L.append(at(cyl(r*.34,.016,m=iron,r=.0015),(x,.051*s,.022+r),(s*pi/2,0,0)))
        L.append(at(cyl(.011,.019,m=iron,r=.0015),(.018,.024*s,.078),(-s*pi/2,0,0)))
    profile = [(0,-.075),(.008,-.075),(.011,-.072),(.011,-.069),(.008,-.066),(.008,-.062),
               (.021,-.058),(.026,-.054),(.029,-.047),(.029,-.042),(.027,-.04),(.027,.011),
               (.029,.012),(.029,.017),(.026,.019),(.024,.043),(.021,.05),(.017,.123),(.019,.129),
               (.020,.135),(.020,.141),(.019,.143),(.011,.143),(.010,.142),(.010,.107),(0,.107)]
    breech = (.001,0,.079)
    rot = (0,pi/2-.18,0)
    L.append(at(lathe(profile,iron,96),breech,rot))
    L.append(at(lathe([(.010,.138),(.020,.138),(.0205,.139),(.0205,.142),(.019,.1435),(.010,.1435)],rim,64),breech,rot))
    # Low splayed parapet protecting the front of the circular race.
    ashlar = mat('siloso parapet','#D4C7AB',rough=.72,var=.105,bump=.10,bump_scale=97)
    for k in range(9):
        a0 = (k-4)*.236
        sections = []
        for j in range(9):
            a = a0 + .114*(j/4-1)
            sections.append([(r*cos(a),r*sin(a),z) for r,z in
                             ((.081,.011),(.092,.011),(.092,.029),(.081,.029))])
        L.append(rounded(loft(sections,ashlar),.001,2))
    for s in (-1,1):
        for x in (-.058,-.028,.008,.056):
            L.append(at(cyl(.0023,.003,m=iron,r=.0006), (x,.038*s,.035),(-s*pi/2,0,0)))
    return bake(L,'coastal gun')

def battery():
    # Small plateau with a continuous, gently scalloped bank confined to the gun position.
    def outline(a,r,z):
        r *= 1+.035*sin(3*a)+.014*cos(7*a)
        return (.48+.305*r*cos(a),-.224+.181*r*sin(a),z)
    profile = [(1,0),(.99,.012),(.955,.030),(.866,.060),(.816,.074),(.77,.08),(.68,.081)]
    bank = loft([[outline(TAU*i/128,r,z) for i in range(128)] for r,z in profile],
                mat('siloso grass','#8CA65F',rough=.82,bump=.25,bump_scale=76),sm=48)
    gun = cannon()
    pair = copies(gun,[((.359,-.212,.080),-1.40,1),((.60,-.218,.080),-.85,1)])
    retire(gun)
    return bake([bank]+pair,'Siloso • coastal battery')

def build():
    steel = mat('siloso zinc', '#D1D6D5',rough=.38,metal=.37,coat=.25,glow='#85A6D0',night_glow=.07)
    parts = [entry(steel),deck(steel),battery()]
    for obj in parts:
        obj.data.transform(Matrix.Translation((0,.053,0)))
    return parts

REVIEW = dict(views=((-36,17),(24,12),(142,26),(-12,62)), lens=96, samples=48,
              close=[(-24,8,.49,(.13,.69,.555)),(16,18,.365,(.77,.24,.16)),
                     (31,20,.455,(.65,.52,.798)),(-69,28,.33,(.14,.71,.799))])
