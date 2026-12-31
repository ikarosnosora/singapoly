"""Marina Bay Sands, from the bay.
Three separated pairs of slabs with flared feet, glazed vertical slots between their
limestone cheeks, bowed blue west walls with blades, stepped garden balconies east,
a long north cantilever and a blunt transom on the silver SkyPark, palms and the
infinity edge above, and two tiers of barrel roofs on the Shoppes below.
"""
from kit import *
from math import sin, cos, pi, sqrt

H, Z = 2.92, 3.19
def axis(x):
    return .008 + .043*x*x

def room(x,u,t,back):
    # The east slab sweeps back down to the ground. Its inner edge meets
    # the straight slab above the atrium, then peels away again at the crown.
    X = x + .388*u
    mid = axis(X)
    bulge = .046*(1-u*u)
    if not back:
        return X, mid-.234-bulge+.048*sin(t*pi), mid-.019
    gap = (.345+.055*x)*max(0,1-t/.58)**2.1
    return X, mid+.019+gap, mid+gap+.225+.046*cos(TAU*t)+bulge*.3

def hotel(x,ivory,window):
    depth=room(x,0,0,1)[2]-axis(x)+.049
    box((.848,depth+.313,.038),(x,axis(x)+(depth-.313)/2,0),clay('stone'),.018,4)
    for back in [0,1]:
        def section(t,a,b):
            R = [room(x,a+(b-a)*i/24,t,back) for i in range(25)]
            return [(X,y,H*t) for X,y,Y in R]+[(X,Y,H*t) for X,y,Y in R[::-1]]
        rounded(loft([section(i/48,-1,1) for i in range(49)],window,name='Hotel'),.012,3)
        for a in [-1.016,.962]:
            def cheek(t):
                X,y,Y = room(x,a,t,back)
                return [(u,v,H*t) for u,v in [(X,y-.016),(X+.021,y-.016),(X+.021,Y+.002),(X,Y+.002)]]
            rounded(loft([cheek(i/48) for i in range(49)],ivory,name='Limestone'),.008,4)
    box((.749,.09,H-.91),(x,axis(x),.89),window,.014)
    box((.651,.36,.11),(x,axis(x),H-.01),window,.018)

def outline(s=1):
    return [(s*x,axis(x*s)+s*y) for x,y in
        [(-1.30+.66*cos(a),.365*sin(a)) for a in [pi/2+pi*k/64 for k in range(65)]]
        + [(-1.30+2.97*k/64,-.365) for k in range(1,65)]
        + [(1.67+.13*cos(a),.365*sin(a)) for a in [-pi/2+pi*k/48 for k in range(1,49)]]
        + [(1.67-2.97*k/64,.365) for k in range(1,64)]]

def skypark(shell):
    rings=[]
    for i in range(23):
        t=pi/2*i/22
        rings.append([(x*(.89+.11*sin(t)),axis(x)+sin(t+.055)*(y-axis(x)), Z-.027-.179*cos(t)) for x,y in outline()])
    loft(rings,shell,name='SkyPark',uv=True)
    prism(outline(),.033,clay('sand'),(0,0,Z-.03),.009,name='Promenade')

def shoppes(ivory,window):
    box((3.58,.735,.062),(0,-.425,0),clay('stone'),.03,5)
    for y,w,h,l in [(-.389,.213,.45,3.36),(-.665,.116,.254,3.45)]:
        box((l,w*1.85,h-.054),(0,y,.054),window,.026)
        def arch(x):
            return [(x,y+cos(a)*w,h+sin(a)*w*.63+d) for d,ix in [(0,range(41)),(-.03,reversed(range(41)))] for a in [pi*i/40 for i in ix]]
        for end in [-1,1]:
            def fan(x):
                return [(x,y+cos(a)*w*.93,h-.018+sin(a)*w*.60) for a in [pi*i/40 for i in range(41)]]+[(x,y-.93*w,h-.046),(x,y+.93*w,h-.046)]
            rounded(loft([fan(end*(l/2-.025)),fan(end*(l/2-.009))],window,name='Fanlight'),.003,2)
        rounded(loft([arch(-l/2),arch(l/2)],ivory,name='Vault'),.009,3)

def facades(x,white):
    O=[]
    alloy=mat('Fin','#CCD6CF',.29,.45,coat=.28)
    frame=paint('#73959F')
    dark=paint('#365365')
    rnd=random.Random(int(x*1000))
    panes=[glass(c,night_glow=n,var=.08) for c,n in [('#416579',.05),('#4E7583',.13),('#466E83',.07),('#567D8C',1.25),('#5A8091',.75)]]
    def point(u,t,d=0,side=0):
        X,y,Y=room(x,u,t,side)
        return X,(Y+d if side else y-d),H*t
    n=30
    V,F,I=[],[],[]
    for j in range(n):
        for k in range(16):
            a,b=-1+k/8,-1+(k+1)/8
            F.append(tuple(range(len(V),len(V)+4)))
            V.extend([point(u,t/n,.003) for u,t in ((a,j),(b,j),(b,j+1),(a,j+1))])
            I.append(rnd.choices(range(5),[3,2,4,1,1])[0])
    win=mesh('Suites',V,F,sm=0)
    for m in panes: win.data.materials.append(m)
    for f,i in zip(win.data.polygons,I): f.material_index=i
    for i in range(1,16):
        u=-1+i/8
        rings=[[point(u+w,t/40,d) for w,d in [(-.009,0),(.009,0),(.009,.024),(-.009,.024)]] for t in range(41)]
        O.append(rounded(loft(rings,alloy if i%2==0 else frame),.002,2))
    for j in range(1,n+1):
        t=j/n
        for side in [0,1]:
            def band(d,h,thick,m):
                return rounded(loft([[point(k/12-1,t+(h+dh)/H,y,side) for y,dh in [(-.005,0),(d,0),(d,thick),(-.005,thick)]] for k in range(25)],m),.0025,2)
            if side:
                O.append(band(.048,-.017,.017,white))
                O.append(band(.045,0,.023,frame))
                O.append(band(.048,.022,.005,alloy))
                for i in range(9):
                    u=i/4-1
                    post = [[point(u+dx,v,d,1) for dx,d in [(-.011,-.013),(.011,-.013),(.011,.04),(-.011,.04)]] for v in (t-1/n,t)]
                    O.append(rounded(loft(post,white),.002,2))
                for k in range(rnd.randint(1,4)):
                    u=rnd.randrange(-7,8)/8
                    for m in range(3):
                        O.append(blob(.019,leafy(rnd.choice(['sage','leaf','leaf_dark'])),j+k+m,sub=2,squash=(1.42,.85,.97),loc=point(u+.052*(m-1),t+.007,.045,1)))
            else:
                O.append(band(.007,-.012,.012,dark if j%5 else frame))
    for end in [-1,1]:
        for y in [-.085,.085]:
            for sign in [-1,1]:
                O.append(tube([(x+.33*end,axis(x)+y,H-.01),(x+.345*end,axis(x)+y+.069*sign,H+.112)],.012,alloy,smooth_path=False))
    bake(O,'Hotel screens and planters')

def terrace(white):
    O=[]
    rail=metal('#D8C8AE')
    timber=mat('Teak','#D6A678',.6,bump=.09)
    blue=mat('Water','#2EBCCA',.09,coat=.75,bump=.11,bump_scale=24,glow='#6AE7EF',night_glow=.55)
    def p(x,y,h=0): return x,y+axis(x),Z+h
    def deck(a,b,y,w,h,z,m):
        O.append(rounded(loft([[p(a+(b-a)*k/48,Y,H) for Y,H in [(y,z),(y+w,z),(y+w,z+h),(y,z+h)]] for k in range(49)],m),.006,3))
    deck(-.94,1.13,-.335,.24,.038,0,white)
    deck(-.922,1.112,-.341,.232,.024,.019,blue)
    for x in [-.26,.42]:
        O.append(box((.015,.235,.013),p(x,-.221,.032),white,.004))
    for z,m in [(-.019,metal('#88989D')),(.061,rail),(.006,lamp('#FFD699',glow_k=.08,night_glow=2.1))]:
        O.append(tube([(x,y,Z+z) for x,y in outline()],.005 if z>=0 else .009,m,True,smooth_path=False))
    for x,y in outline()[::3]:
        O.append(tube([(x,y,Z),(x,y,Z+.062)],.003,rail,smooth_path=False))
    # North observation terrace: stepped teak dais and a curved windscreen.
    for k in range(3):
        O.append(prism([(-1.29+(.56-.033*k)*cos(a),axis(-1.29+(.56-.033*k)*cos(a))+(.30-.028*k)*sin(a)) for a in [pi/2+i*pi/48 for i in range(49)]],.018,timber,(0,0,Z+.016*k),.005))
    for x,y in [(-1.33,.19),(-1.55,-.02),(-1.32,-.18)]:
        O.append(cyl(.009,.07,p(x,y,.047),rail,.002))
        O.append(tube([p(x+.016,y,.109),p(x-.023,y,.125)],.014,paint('slate'),smooth_path=False))
    rnd=random.Random(339)
    for i in range(15):
        x=-.93+i*.169
        y=.222+rnd.uniform(-.029,.029)
        h=rnd.uniform(.136,.22)
        O.append(tube([p(x,y),p(x,y,h*.48),p(x+.025,y,h)],.012,clay('wood')))
        for k in range(9):
            a=TAU*k/9+i
            rings=[]
            for j in range(10):
                t=j/9
                w=.022*sin(pi*t)**.64+.001
                r=.107*t*(1-.23*(k%2))
                rings.append([p(x+.025+r*cos(a)-u*sin(a),y+r*sin(a)+u*cos(a),h+.048*sin(pi*t)-.023*t+.026*(k%2)*t-.42*abs(u)) for u in [-w,0,w]])
            f=loft(rings,leafy(['leaf','leaf_dark','leaf_lime'][k%3]),closed=False)
            f.modifiers.new('leaf','SOLIDIFY').thickness=.003
            O.append(f)
        for j in range(3):
            O.append(blob(.057,leafy(['sage','leaf','leaf_dark'][j]),i+j,.15,3,(1,.75,.71),loc=p(x-.056+j*.056,y,.032)))
    for x in [-.79,-.19,.49,1.026]:
        for off in [-.021,.021]:
            O.append(tube([p(x+off,y,h) for y,h in [(-.155,.038),(-.156,.077),(-.13,.083),(-.102,.076),(-.096,.038)]],.003,rail))
    for i in range(10):
        x=-.855+.21*i
        O.append(cyl(.005,.114,p(x,.059),rail,.001))
        O.append(lathe([(0,0),(.08,-.032),(.077,-.022),(.025,.004),(0,.007)],paint('coral') if i%3==0 else white,64,p(x,.059,.117)))
        for dx in [-.05,.05]:
            O.append(box((.046,.114,.017),p(x+dx,-.023,.006),timber,.006))
            O.append(box((.045,.082,.012),p(x+dx,-.076,.021),white,.005))
            O.append(box((.045,.04,.012),p(x+dx,.003,.021),white,.005,rot=(.44,0,0)))
    for x in [-1.07,1.38]:
        O.append(box((.255,.266,.128),p(x,-.015),glass('#385A5F'),.04,6))
        O.append(box((.285,.302,.028),p(x,-.015,.11),white,.013,5))
        O.append(box((.155,.18,.07),p(x,.017,.132),ceramic('ivory'),.017))
    bake(O,'SkyPark gardens')

def arcade(white):
    O=[]
    steel=mat('Roof battens','#ADB9B9',.36,.48)
    for y,w,h,l in [(-.389,.213,.45,3.36),(-.665,.116,.254,3.45)]:
        for i in range(29):
            x=l*(i/28-.5)
            O.append(tube([(x,y+cos(a)*w,h+sin(a)*w*.63) for a in [pi*j/32 for j in range(33)]],.006,steel,smooth_path=False))
            O.append(box((.014,.016,h-.06),(x,y-.926*w,.057),white,.004))
            if i%2==0 and h>.4:
                A=(x,y-w-.006,h+.031)
                O.append(tube([(x,-.76,.243),A],.008,white,smooth_path=False))
                for sign in [-1,1]:
                    if 0<=i+sign<29:
                        O.append(tube([A,(x+sign*l/28,-.764,.279)],.0035,white,smooth_path=False))
        for z in [.14,h-.026]:
            O.append(box((l+.014,.023,.012),(0,y-w*.93,z),steel,.003))
        for i in range(14):
            x=l*((i+.5)/14-.5)
            if h<.4 and i in [2,6,7,11]:
                for sign in [-1,1]:
                    O.append(box((.082,.022,.122),(x+sign*.042,-.776,.06),glass('#305764'),.005))
                    O.append(box((.004,.01,.044),(x+sign*.013,-.79,.092),metal('#EAC08A'),.002))
                O.append(box((.197,.083,.017),(x,-.777,.182),white,.007))
            elif h<.4:
                O.append(box((.19,.053,.041),(x,-.77,.054),clay('stone'),.008))
                for k in range(4):
                    O.append(blob(.033,leafy('leaf'),i+k,.09,2,(1.18,.73,.85),loc=(x-.069+.046*k,-.769,.103)))
                O.append(box((.133,.018,.016),(x,-.779,.206),lamp('#FFE4AF'),.006))
    for x in [-1.68,1.68]:
        for k in range(4):
            O.append(box((.035,.024,.39),(x,-.56+k*.108,.059),white,.007))
    bake(O,'Canopies and promenade')

def build():
    ivory=ceramic('white')
    window=glass('#426A7D',night_glow=.36)
    shell=mat('Pearl aluminium','#D7DAD6',.32,.54,coat=.3,panel=(52,9,.00047))
    for x in [-.96,.161,1.28]: hotel(x,ivory,window); facades(x,ivory)
    skypark(shell)
    shoppes(ivory,window)
    terrace(ivory)
    arcade(ivory)
    return alive()
REVIEW=dict(samples=32,res=(960,940),views=((-19,14),(64,18),(164,20),(-14,62)),close=[(-31,28,.44,(.36,.5,.88))])
