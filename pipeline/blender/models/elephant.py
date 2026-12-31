"""Elephas maximus, adult cow. Ground at zero, head towards -Y.
Four beats to find a leafy branch, close the finger over it and lift it.

refs/claude/elephant/3 for profile, mouth and ear fold, 2 for the way
the dust settles on top, 5 for the pigment islands, 6 for the nails.
The transverse wrinkles, joints and helix are modelled. The very fine
network of intersecting skin lines is a bakeable bump in object space.
"""
import numpy as np
from numpy import cos,sin,pi,exp
from fx.night_safari import (X,Y,Z,tau,col,xyz,unit,tint,ramp,mix,spline,smooth,bell,
    surface,joint,shell,oval,wire,stroke,swept,eye,Chart,finish,origin,key)

SLATE = tint('615952')
ROSE = tint('BF8772')
DUST = tint('A79072')


def hide():
    mat = surface('Elephas hide',.67,.28,.34,575,sss=.035)
    n,l = mat.node_tree.nodes,mat.node_tree.links
    if not n.get('Skin crevices'):
        q = n.new('ShaderNodeTexVoronoi')
        q.name = 'Skin crevices'
        q.feature = 'DISTANCE_TO_EDGE'
        q.inputs['Scale'].default_value = 158.
        tc = next(a for a in n if a.type=='TEX_COORD')
        l.new(tc.outputs['Object'],q.inputs['Vector'])
        r = n.new('ShaderNodeMapRange')
        l.new(q.outputs[0],r.inputs[0])
        r.inputs[2].default_value = .155
        b = n.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = .32
        b.inputs['Distance'].default_value = .00133
        l.new(r.outputs[0],b.inputs['Height'])
        l.new(next(a for a in n if a.type=='BUMP' and a!=b).outputs[0],b.inputs['Normal'])
        l.new(b.outputs['Normal'],n['Principled BSDF'].inputs['Normal'])
    return mat


def skin(p,rng,creases=0,pink=0,dust=0):
    x,y,z = np.moveaxis(p,-1,0)
    blotch = sin(x*.074+sin(y*.02))*sin(z*.096+y*.02)+.43*cos(z*.18+y*.13)
    pigment = np.clip(pink+.21*blotch*smooth(.03,.27,pink),0,1)
    islands = smooth(.03,.22,pigment)*smooth(-.06,.22,pigment-rng.random(x.shape)*.91)
    c = mix(SLATE,ROSE,.24*pigment+.67*islands)
    c = mix(c,DUST,np.clip(dust*(.9+.12*blotch),0,1))
    return c*col((1-.47*creases)*(.96+.069*blotch+rng.normal(0,.075,x.shape)))


def folds(phase):
    return ((1+cos(phase))*.5)**4


def bristles(parent,p,rng,num,extent,name):
    chart = Chart(p,1.)
    s = rng.uniform(.04,.96,(num,1))
    a = rng.uniform(-extent,extent,(num,1))
    q,n = chart.sample(s,a)
    t = np.array([0,.53,1.])[None,:,None]
    v = n*rng.uniform(3,12,(num,1,1))+Y*rng.uniform(0,6,(num,1,1))+rng.normal(0,1.37,q.shape)
    wire(parent,name,q-n*.65+t*v-Z*2*t*t,[.42,.255,.04],surface('coarse hair',.62,.18,0),
         ramp(rng.random((num,1,1)),(0,'211F1F'),(.76,'534339'),(1,'A58D70')),3,ref=Y)


def form(knots,n,k):
    y = np.linspace(knots[0][0],knots[-1][0],n)[:,None]
    a = np.arange(k)*tau/k
    belly,top,w = np.moveaxis(spline(knots,y),-1,0)
    return xyz(sin(a)*w,y,(top+belly)*.5+cos(a)*(top-belly)*.5),a


def body(root,rng):
    p,a = form([(-415,592,798,95),(-367,521,839,162),(-288,422,888,214),
                (-188,366,926,246),(-79,327,946,260),(72,311,948,284),
                (196,303,927,282),(327,322,906,267),(438,394,874,225),
                (524,511,813,151),(558,604,737,86),(571,654,683,22)],201,164)
    x,y,z = np.moveaxis(p,-1,0)
    shoulder = bell(y+195,131)*bell(z-668,159)
    thigh = bell(y-332,141)*bell(z-567,180)
    fold = folds(y*.263+sin(9*a)+.015*z+1.1*sin(z*.037))*(shoulder+.7*thigh)
    fold += .46*folds(z*.29+.025*y+sin(y*.066))*smooth(1.,1.88,abs(a-pi)*-1+pi)
    x *= 1.+.052*shoulder-.036*thigh
    z -= 11*bell(x,67)*bell(y-318,108)*smooth(638,851,z)
    p -= col(3.6*fold)*xyz(sin(a),0,cos(a))
    c = skin(p,rng,fold,dust=smooth(707,946,z)*(.85+.13*cos(.021*y)))
    shell(root,'barrel and shoulders',p,hide(),c)
    bristles(root,p,rng,3400,1.48,'spinal bristles')
    line = spline([(0,0,476,784),(1,5,555,692),(2,32,582,493),
                   (3,45,565,257),(4,70,542,129)],np.linspace(0,4,48))
    wire(root,'tail',line,np.linspace(24,7,48),hide(),'544C47')
    t = np.array([0,.5,1])[None,:,None]
    line = line[-1]+rng.normal(0,3,(122,1,3))+t*rng.normal((6,-12,-68),(9,6,14),(122,1,3))
    wire(root,'tail brush',line,[1.12,.93,.12],hide(),'302925',4)


def foot(root,d,fore,rng):
    cx,cy = (d*156,-217+d*33) if fore else (d*154,318-d*54)
    m = joint(root,('front ' if fore else 'back ')+str(d),(cx,cy,574))
    z = np.linspace(0,786,241)[:,None]
    a = np.arange(106)*tau/106
    table = [(0,79,87,-13),(12,83,90,-12),(48,79,81,-4),(84,69,68,2),
             (133,65,65,4),(213,67,73,5),(286,76,91,1),(350,82,96,4),
             (430,102,124,16),(519,111,145,18),(634,112,146,21),
             (717,93,122,22),(786,41,72,28)]
    w,h,shift = np.moveaxis(spline(table,z),-1,0)
    if not fore:
        w *= .92+.21*smooth(269,551,z)
        shift += 57*bell(z-188,95)-42*bell(z-441,99)
        h += 30*bell(z-525,155)
    bend = .88*bell(z-119,55)+.59*bell(z-291,71)+.31*bell(z-486,96)
    folds1 = folds(.395*z+1.1*sin(a*3+z*.03)+.6*sin(a*8)+.62*cos(z*.115+a*5))
    folds2 = folds(.205*z+1.6*sin(4*a+z*.018)+.49*cos(a*11))
    fold = (.7*folds1+.9*folds2)*bend*(.89+.22*cos(3*a+.026*z))
    dr = 4.5*fold+1.35*sin(8*a+z*.015)
    # Taper the upper leg into the weight-bearing shoulder.
    p = xyz(cx-d*54*smooth(360,788,z)+(w-dr)*sin(a),
            cy+shift-(h-dr)*cos(a),z)
    c = skin(p,rng,fold,dust=.18*smooth(85,0,z))
    shell(m,'carpus and sole',p,hide(),c)
    for i in (range(-2,3) if fore else [-1.5,-.5,.5,1.5]):
        angle = i*.542+d*.042
        t = np.linspace(0,1,16)[:,None]
        b = np.arange(32)*tau/32
        w = .245*(1-.071*abs(i))*(1-t**2)**.5
        u = angle+w*.999*cos(b)+.0015*cos(b)
        r = 3.2+6.5*sin(b)*(1.-.49*t)-6*t*t
        p = xyz(cx+(82+r)*sin(u),cy-13+(4*t)-(89+r)*cos(u),1.2+t*(36-3*abs(i)))
        color = ramp(t,(0,'665448'),(.28,'958071'),(.77,'A18D79'),(.98,'554A40'))
        shell(m,'toenail',p,surface('striated nail',.51,.28,.23,522),color*col(.93+.073*sin(t*27+u*5)),True)


def ear(head,d,rng):
    base = np.array([d*159,-455,731])
    e = joint(head,'ear '+str(d),base)
    # Paired surfaces join at a rolled, creased helix. A folded triangular
    # flap below the ear narrows to the point just above the jaw.
    t = np.linspace(0,1,119)[:,None]
    a = np.arange(192)*tau/192
    u = .5-.5*cos(a)
    s = spline([(0,0,0,0,5),(.075,28,4,70,54),(.26,46,9,159,106),
                (.53,51,21,235,151),(.69,48,19,254,152),
                (.92,23,11,203,119),(1,4,8,76,32)],t)
    x0,y0,l,w = np.moveaxis(s,-1,0)
    z = -210+351*t+u*(1-t)**2*23-12*u*t**5
    z += u**4*(4*sin(37*t)+2*sin(89*t))
    x = x0+w*u+11*sin(6*u+3*t)+u**5*(1.7*sin(t*91)+3*cos(t*24))
    y = y0+l*u+9*sin(4*u+5*t)+8*cos(9*u-t*3)
    y -= 10*bell(t-.94,.063)*(.5+u)
    x += 12*bell(t-.94,.063)*(.5+u)
    y += sin(a)*(12-5*u)
    x -= sin(a)*(10-4*u)
    crease = folds(22*u+6*t+2*sin(t*5+u*2))*bell(t-.55,.47)
    y += crease*5.5+1.3*sin(55*u+6*t)
    p = base+xyz(x*d,y,z)
    pink = (.04+.74*smooth(.65,.96,u)+.45*smooth(.43,.06,t))*(.82+.19*sin(t*12+8*u))
    shell(e,'freckled ear',p,hide(),skin(p,rng,crease*.64,pink,smooth(.73,1,t)*.36),d>0)
    rim = p[-7,:97]
    wire(e,'rolled helix',rim,4.6-2*np.cos(np.linspace(0,pi,97)),hide(),'8F7867',8,ref=Z)


def head_model(root,rng):
    head = joint(root,'head',(0,-329,701))
    p,a = form([(-727,639,736,53),(-705,593,791,105),(-670,521,825,139),
                (-630,466,877,168),(-583,442,929,190),(-527,438,946,201),
                (-470,446,943,206),(-392,486,918,185),(-332,558,884,154),
                (-283,615,835,131),(-270,666,798,111)],169,192)
    x,y,z = np.moveaxis(p,-1,0)
    cheek = np.hypot(y+613,z-678)
    socket = bell(cheek,28)
    brow = bell(y+610,45)*bell(z-714,17)
    z -= 32*bell(x,55)*smooth(795,926,z)
    z += 5*bell(abs(x)-84,45)*smooth(805,937,z)
    # The lower folds run into the cheek and break up at the temple.
    wave = 1.74*sin(y*.074+z*.056)+1.43*cos(.133*y-.046*z)
    fold = folds(.38*np.hypot(.81*(y+613),z-678)+wave)*bell(cheek-46,40)*smooth(730,675,z)
    fold += .68*folds(.32*z+.092*y+.75*wave)*bell(y+568,66)*bell(z-592,64)
    fold += folds(.31*z+2.1*sin(.032*y)+1.2*sin(.02*z+y*.015))*bell(z-523,76)
    x *= 1.+(.075*brow-.065*socket+.032*bell(z-562,83))-.016*fold
    hue = skin(p,rng,fold,pink=.26*bell(y+638,64)*bell(z-597,54),dust=.63*smooth(783,938,z))
    shell(head,'double-domed skull',p,hide(),hue)
    bristles(head,p,rng,1420,1.05,'crown hairs')
    for d in [-1,1]:
        ear(head,d,rng)
        # Wrinkled skin around a small dark eye with a lifted outer corner.
        center = np.array([d*172,-613,678])
        eye(head,'elephant',center,[d,-.377,.035],13.6,7.8,('3D241A','845337'),'382A24',d*.09,.70)
        for j in [-1,1]:
            a = np.linspace(-1,1,26)
            path = center+xyz(d*(a*7+1.3-2.4*a*a),a*18,j*(10.4-6*a*a)+2*a)
            wire(head,'lid fold',path,3.-1.7*a*a,hide(),'503F37',9)
        line = np.array([(d*x,y,z) for x,y,z in [(37,-691,459),(85,-664,468),
                   (122,-625,497),(143,-590,517),(165,-564,529)]])
        stroke(head,'lip fold',line,[1,3.7,3.9,2.2,.5],hide(),'33261F',ref=Z)
    stroke(head,'lower lip',[(0,-550,494),(0,-613,453),(0,-675,415),(0,-708,399)],
           [75,50,33,3.5],hide(),'574940',k=31,n=33)
    # Fit the front surface to the sculpted head. The trunk follows this
    # surface into the brow for the last few millimetres of the join.
    front = (y<-587)&(z>570)&(z<858)&(abs(x)<133)
    basis = forehead(x[front],z[front])
    return head,np.linalg.lstsq(basis,y[front],rcond=None)[0]


def forehead(x,z):
    u = (x/125)**2
    v = (z-692)/131
    return np.stack([np.ones_like(x),u,v,v*v,u*v,u*u,v**3,u*v*v],-1)


# All poses use the same stations. The last five describe the wrap
# around a transverse stick. During the lift the wrap translates intact.
GRIP = np.array([0.,-853.,52.])
LIFT = np.array([58.,81.,208.])
RADII = [92,115,96,80,65,53,44,36,29,23,19,17,13,5]
REST = np.array([(0,-567,780),(0,-665,660),(0,-712,565),(0,-757,459),
                 (0,-813,345),(0,-854,235),(0,-880,143),(0,-895,86),
                 (0,-894,53),(0,-881,31),(0,-854,20),(0,-829,28),
                 (0,-819,44),(0,-824,59)],float)
CURL = REST+LIFT
CURL[:8] = [(0,-567,780),(0,-665,660),(6,-726,577),(8,-811,501),
            (18,-901,410),(28,-944,308),(38,-911,249),(49,-863,235)]
# The approach to the coil turns back towards the breast.
CURL[7] = (51,-851,268)
CURL[8] = (58,-817,258)


def trunk(head,bridge,rng):
    joint0 = joint(head,'trunk',REST[0])
    a = np.arange(100)*tau/100
    t = np.linspace(0,13,391)[:,None]
    phase = t*(9.4+.39*t)+1.02*sin(a*3+.55*t)+.63*sin(7*a+t)
    folds1 = folds(phase)*(.48+.52*bell(t-5,4))
    folds2 = folds(phase*.57+sin(a*5-t))
    amount = .86*folds1+.47*folds2
    radius = np.interp(t,np.arange(14),RADII)
    r = radius-(4.13*amount+1.45*sin(a*4+t))*(.28+.72*smooth(11,3,t))
    def pose(ctrl):
        path = spline(np.column_stack([np.arange(14),ctrl]),t[:,0])
        tangent = unit(np.gradient(path,axis=0))
        b = unit(np.cross(tangent,X))
        side = np.cross(b,tangent)
        v = (r*cos(a))[...,None]*side[:,None,:]+(r*sin(a))[...,None]*b[:,None,:]
        p = path[:,None,:]+v
        x,y,z = np.moveaxis(p,-1,0)
        near = smooth(2.,1.,t)*smooth(-623,-682,y)
        gap = y-forehead(x,z)@bridge
        # Smooth union along the exposed contour. Keep the back half
        # of the trunk round and free to bend below the cheek.
        y -= .96*near*np.clip(1+gap/27,0,2)**2*6.75
        return p
    p = pose(REST)
    pink = (.10+.31*bell(t-2.1,1.15)+.23*bell(t-8,2))*smooth(-.21,.7,sin(a))*smooth(.77,1.63,t)
    c = skin(p,rng,amount*.8,pink,dust=.63*smooth(783,938,p[...,2]))
    o = shell(joint0,'prehensile trunk',p,hide(),c)
    open_tip = REST.copy()
    open_tip[5:] += np.array([(0,-14,10),(0,-22,24),(0,-28,36),(0,-25,38),(0,-24,42),
                             (0,-22,43),(0,-22,43),(0,-20,35),(0,-17,21)])
    swing = REST.copy()
    swing[:,0] += 177*smooth(0,9,np.arange(14))
    swing[:,2] += 29*smooth(2,9,np.arange(14))
    for label,ctrl in [('swing',swing),('reach',open_tip),('curl',CURL)]:
        key(o,label,pose(ctrl)-origin(joint0))
    return joint0


def branch(root,rng):
    b = joint(root,'browse',GRIP)
    wood = surface('stripped bark',.58,.29,.41,255)
    leaf = surface('fresh browse',.37,.34,.075,520,coat=.16)
    line = GRIP+np.array([(-266,30,-40),(-219,11,-30),(-140,3,-14),
                         (-50,-2,1),(27,0,0),(96,-8,-4),(155,-9,-16),(220,11,1)])
    stroke(b,'branch',line,[6,9,10,11,10,9,7,4],wood,'725033',k=13,n=58,ref=Z)
    for i,j in enumerate([1,2,5,6,7]):
        d = -1 if i<2 else 1
        start = line[j]
        end = start+np.array([d*82,(-1)**i*55,[69,-27,39,-27,47][i]])
        stem = mix(start,end,np.linspace(0,1,12))+col(sin(np.linspace(0,pi,12)))*Z*6
        wire(b,'sprig',stem,np.linspace(3.2,1.,12),wood,'726039',ref=Z)
        for k in range(5):
            v = np.linspace(0,1,11)[:,None]
            a = np.arange(10)*tau/10
            n = unit(np.array([d*(.36+k*.17),(-1)**k*.93,rng.uniform(.1,.76)]))
            side = unit(np.cross(n,Z))
            L = rng.uniform(53,83)
            p = stem[3+2*k]+col(v*L)*n+col((3+sin(v*pi)*13)*(1-.88*v**5)*cos(a))*side
            p += col(L*(.24*v-.54*v*v)+2.8*cos(a)**2+sin(a)*.67)*Z
            p[...,2] = np.maximum(.9,p[...,2])
            shell(b,'browse leaf',p,leaf,mix(tint('3B6326'),tint('8DAA41'),v),True)


def build():
    root = joint(None,'Asian elephant')
    root['piece'] = 'elephant'
    rng = np.random.default_rng(677)
    body(root,rng)
    for side in [-1,1]:
        foot(root,side,True,rng)
        foot(root,side,False,rng)
    head,bridge = head_model(root,rng)
    trunk(head,bridge,rng)
    branch(root,rng)
    look(root,0)
    return finish(root)


def look(root,beat):
    t = np.clip(beat,0,4)
    swing = -.77+.77*smooth(.02,1.65,t)+.46*bell(t-1.09,.37)*(1-smooth(1.14,1.83,t))
    open_amount = 1-smooth(1.51,2.16,t)
    up = smooth(2.21,3.86,t)
    for o in root.children_recursive:
        label = o['piece_part']
        if label=='prehensile trunk':
            ks = o.data.shape_keys.key_blocks
            ks['swing'].value = swing
            ks['reach'].value = open_amount
            ks['curl'].value = up
        elif label=='browse':
            o.location = .001*(GRIP+up*LIFT)
            o.rotation_euler = (0,.11*up+.047*bell(t-3.08,.38),.12*up)
        elif label.startswith('ear '):
            d = int(label.split()[1])
            q = t-.13*d
            o.rotation_euler = (.063*bell(q-1.5,.67),d*.043*sin(q*2.4),
                                 -d*(.34*bell(q-1.24,.54)+.15*bell(q-3.34,.52)))

