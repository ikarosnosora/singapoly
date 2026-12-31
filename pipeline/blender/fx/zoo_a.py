"""Reserve mammals and the Mandai board stop. Stage time in beats.
add(S,'otters',(0,0,0),.5,'cross') returns an at(t) callable. Turn its
.root about Z to redirect travel from +X. No scene or camera dependencies.
"""
from importlib import import_module
import time
from math import pi,sin,cos
from random import Random
import kit as K
from models.zoo_coat import joint,mat,stroke

ACTIONS = {'redpanda': ('listen','rest'),
           'hippo': ('walk-yawn','walk','yawn'),
           'orang': ('swing','sit'),
           'otters': ('cross','run','look')}


def add(S,name,where=(0,0,0),scale=1.,action=None):
    from film import BEAT
    start = time.perf_counter()
    choices = ACTIONS[name]
    action = action or choices[0]
    if action not in choices:
        raise ValueError(f'{name} actions are {choices}')
    model = import_module('models.zoo_'+name)
    root = joint(None,'Mandai | '+name,where)
    root.scale = (scale,)*3
    controls,pose = model.rig(root,action)
    S.track(root,*controls)
    def at(t):
        pose(t*BEAT)
    at.root = root
    at(0.)
    S.zoo_a = root
    S.zoo_build = round(time.perf_counter()-start,3)
    print('ZOO BUILD',name,S.zoo_build,'s',flush=True)
    return at


def plank(p,dim,seed=1):
    shades = ['#AE6C42','#B5784E','#A5613D','#C18351','#AF7247','#A76942']
    wood = mat('Merbau',shades[seed%6],.54,bump=.16,bump_scale=38)
    if not wood.get('sawn'):
        tree = wood.node_tree
        tex = next(n for n in tree.nodes if n.type=='TEX_NOISE')
        stretch = tree.nodes.new('ShaderNodeVectorMath')
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (.065,1.4,.9) if dim[0]>dim[1] else (1.4,.065,.9)
        tree.links.new(tex.inputs[0].links[0].from_socket,stretch.inputs[0])
        tree.links.new(stretch.outputs[0],tex.inputs[0])
        wood['sawn'] = True
    return K.box(dim,(p[0],p[1],p[2]-dim[2]),wood,.008,name='Deck | merbau')


def wetland():
    """A shallow green moat. Irregular granite lips and reflected leaves."""
    import plants
    r = Random(140)
    m = mat('Reservoir','#328E86',.155,coat=.58,coat_rough=.105,ior=1.333,
            bump=.118,bump_scale=6)
    K.box((24,22,.062),(0,0,-.233),m,name='Moat')
    stone = mat('Granite','#8A8071',.78,bump=.18,bump_scale=31,var=.26)
    for row in range(2):
        for i in range(-8,9):
            x = i*.51+r.uniform(-.2,.2)
            y = 1.21+row*1.46+.21*sin(2.8*x)+r.uniform(-.1,.1)
            h = r.uniform(.19,.43)+.22*row
            K.blob(.55,stone,seed=r.randrange(500),rough=.155,sub=3,
                   squash=(.72,.58,h/.55),loc=(x,y,-.18),name='Granite')
            for v in range(3):
                fn = [plants.grass,plants.fanpalm,plants.travellers][v]
                o = fn(r.randrange(2) if v!=2 else 0)
                K.at(o,(x+r.uniform(-.19,.19),y+v*.21,-.087+.1*row),
                     (0,0,r.uniform(-1.3,1.3)),r.uniform(.88,1.93)*(1+.95*row))
    for i in range(-4,5):
        K.at(plants.raintree(i%3),(i*1.46,4.6+.3*sin(i),-.45),(0,0,i),3.8)


def crossing():
    """A flush boardwalk intersects the actual enamel and brass track."""
    import layout
    import island
    import plants
    _,step = layout.tiles()
    masters = island.tile_set()
    for i in range(-4,5):
        obj = K.link(masters[i%5].copy())
        K.at(obj,(0,i*step,-.097),(0,0,pi/2))
    for obj in masters:
        K.retire(obj)
    K.box((.75,10,.103),(0,0,-.205),K.clay('stone'),.014,name='Track bed')
    r = Random(199)
    screw = mat('Patinated pins','#674734',.36,metal=.64)
    for side in (-1,1):
        for i in range(18):
            x = side*(.455+.161*i)
            plank((x,0,-.001),(.157,1.122,.078),r.randrange(6))
            for y in (-.482,.482):
                K.cyl(.010,.003,(x,y,-.004),screw,r=.001,seg=10,name='Deck pin')
        for y in (-.425,.425):
            plank((side*1.83,y,-.079),(2.94,.136,.21))
        for j in range(11):
            x = side*(.55+r.random()*1.82)
            y = -.86-r.random()*.28
            K.at(plants.fanpalm(1),(x,y,-.25),(0,0,r.random()*pi),r.uniform(.59,.99))



def manila(parent,points,r=.019,twists=8):
    """Three plies around a shared centre. Z runs along the rope."""
    from mathutils import Vector
    from math import tau
    P = [Vector(p) for p in points]
    yarn = mat('Abaca','#B88E5C',.70,bump=.27,bump_scale=76,sheen=.14)
    stroke(parent,'Heart',yarn,P,r*.77)
    axis = (P[-1]-P[0]).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    for j in range(3):
        q = []
        for i in range(twists*9+1):
            t = i/(twists*9)
            a = tau*(t*twists+j/3)
            z = (len(P)-1)*t
            k = min(int(z),len(P)-2)
            q.append(P[k].lerp(P[k+1],z-k)+(u*cos(a)+v*sin(a))*r*.54)
        stroke(parent,'Three strand lay',yarn,q,.545*r)


def canopy(level=0):
    """Open sides, suspended path behind the deck and a few wild lianas."""
    from mathutils import Vector
    import plants
    rng = Random(27)
    bark = mat('Ironwood','#57412F',.72,bump=.25,bump_scale=18)
    cut = mat('End grain','#AF784B',.65,bump=.16,bump_scale=56)
    # A sagging bridge. The board edges meet the cables along the tangent.
    def point(t,y,z):
        return (-2.1+4.2*t,1.65+y-.84*t,level+z+.89+.4*t-1.32*t*(1-t))
    for side in (-1,1):
        for dz in (0,.37):
            manila(None,[point(i/32,.2*side,dz) for i in range(33)],.018,26)
        for i in range(9):
            t = i/8
            stroke(None,'Dropper',bark,[point(t,.2*side,z) for z in (0,.37)],.011)
    for i in range(25):
        t = (i+.5)/25
        p = plank(point(t,0,.056),(.141,.476,.048),rng.randrange(6))
        p.rotation_euler = (0,-(.40-1.32*(1-2*t))/4.24,-.197)
    P = plants.Plant(672)
    m = P.m(plants.ramped('broad'))
    for s in (-1,1):
        x,y,h = point((s+1)/2,0,0)
        K.cyl(.108,h+1.02,(x,y,-.48),bark,top=.086,name='Ironwood')
        K.cyl(.081,.008,(x,y,h+.54),cut,name='Sawn heart')
        for j in range(4):
            x0 = s*(.70+.245*j)
            length = rng.uniform(.85,2.10)
            q = [Vector((x0+.145*sin(t*.6+j),1.30+.13*cos(t*.47),level+2.48-length*t/18)) for t in range(19)]
            stroke(None,'Liana',bark,q,[.016-.0007*i for i in range(19)])
            for i in range(2,18,2):
                d = Vector(((-1)**(i//2),-.5,-.72))
                P.oval(q[i],d,Vector((0,-1,1)),rng.uniform(.11,.19),.072,rng.uniform(.25,.79),m)
    K.link(K.bpy.data.objects.new('Epiphytes',P.done('Epiphytes')))


def feeding_platform(level=0):
    wood = mat('Ironwood','#57412F',.72,bump=.25,bump_scale=18)
    for j in range(11):
        plank((.20,(j-5)*.102,level),(1.76,.099,.073),j*5)
    for x in (-.53,.92):
        plank((x,0,level-.073),(.102,1.154,.107))
        for y in (-.4,.4):
            K.cyl(.068,level+.40,(x,y,-.56),wood,name='Deck pile')
    for x in (-.56,.93):
        for j in range(11):
            K.cyl(.009,.004,(x,(j-5)*.102,level-.004),wood,seg=12,name='Treenail')


def perch(level):
    """A rain-tree arm with an almost flat top, clothed in epiphytes."""
    from mathutils import Vector
    import plants
    from models.zoo_coat import sculpt
    bark = mat('Rain tree','#77604A',.72,bump=.46,bump_scale=24,var=.45)
    def weather(x,y,z):
        p = .007*sin(67*y+31*z+3*x)+.003*cos(41*z-7*x)
        z -= .16*min(1,max(0,z/.14))**2*min(1,abs(y)/.3)**3
        return x,y+p,level+min(z+.012+p,0)
    sculpt(None,'Limb',bark,[(-2,.31,.24,.22,.2),(-1.22,.26,.26,-.077,.081),
        (-.61,.223,.201,-.166,.036),(-.23,.24,.204,-.172),(.23,.268,.187,-.143),
        (.57,.27,.175,-.130),(.99,.27,.19,-.169), (2,.31,.25,-.251)],
        warp=weather,seg=48,steps=9)
    Q = plants.Plant(581)
    leaf = Q.m(plants.ramped('fresh'))
    for p,l in [((.67,-.102,level-.037),.184),((.82,-.167,level-.078),.248),
                ((-.826,-.047,level+.035),.31),((.94,.115,level),.365)]:
        plants.fern(Q,Vector(p),plants.UP,l,leaf,17)
    for i in (-1,0,1):
        K.at(plants.raintree(i%3),(i*1.7,5.5,.033),(0,0,i*.91),5.75)
    for side in (-1,1):
        b = [Vector((side*x,.38+.19*side,level+z)) for x,z in
              [(1.25,-.11),(1.12,.45),(.94,.98),(.61,1.21+.112*side),(-.36,1.90)]]
        pts = plants.spline(b,22)
        Q.limb(pts,[.101-.0043*j for j in range(len(pts))],
            Q.m(plants.ramped('bark','bark')),seg=12)
        for j,p in enumerate(pts[7:]):
            for sign in (-1,1):
                Q.pinnate(p,Vector((sign*.7,-1,sin(j*1.29+side)-.17)),plants.UP,
                          .26+.11*cos(j*2+side),.109,.043,.44+.15*sin(j),leaf,pairs=7,droop=.89)
    K.link(K.bpy.data.objects.new('Rain tree | epiphytes',Q.done('Fronds')))

