"""Phycodurus eques. A four-beat hover. Front -Y, root at floor level.

Refs/claude/leafy_dragon: female 01 for the colour breaks, Australian
Museum 2-08 for the little crown and chin, Fishes of Australia 1-03 for
the long ventral spines, lateral bars and the spacing of the appendages.
The chart follows eighteen trunk plates, then forty-two caudal rings.
"""
from time import perf_counter
import numpy as np
from numpy import sin,cos,pi,exp
from models.monitor import xyz, unit, mix, tint, smooth, bell, spline
from models.peacock import _ramp, _loft
from fx.aquarium import pivot, loft, shapes, pipe, pigment, finish, tau, X, Y, Z
import kit as K

# Ring index, Y, Z, half width and depth. Negative indices run
# forward from the operculum through cheek, orbit, snout and lips.
STATIONS = [
    (-11,-453,-31,6,6),(-10.8,-450,-28,17,12),(-10.45,-443,-20,17,15),
    (-9.8,-433,-8,11,10),(-8,-404,32,9,10),(-6.6,-385,63,10,12),
    (-5.7,-370,81,13,17),(-4.8,-359,97,22,23),
    (-4,-348,113,26,27),(-3,-327,132,35,38),(-2,-303,143,37,41),
    (-1,-277,145,27,34),(0,-254,136,22,28),
    (1,-239,115,21,25),(2,-233,91,20,27),(3,-222,67,25,32),
    (4,-199,54,24,41),(5,-174,53,20,37),(6,-152,55,22,34),
    (7,-132,55,24,46),(8,-113,59,30,64),(9,-93,66,33,76),
    (10,-71,76,34,81),(11,-50,91,35,78),(12,-30,106,33,68),
    (13,-9,118,31,55),(14,11,120,27,43),(15,31,111,22,36),
    (16,51,96,22,40),(17,72,84,23,48),(18,92,74,22,42),
    (20,116,60,18,32),(23,144,28,15,27),(26,170,-4,12,22),
    (29,200,-27,10,16),(33,250,-39,8,12),(37,299,-37,7,10),
    (41,350,-46,6.5,9),(45,392,-69,5.8,7.9),(49,418,-114,5.2,7),
    (53,413,-164,4.4,6),(57,380,-202,3.4,4),(60,342,-208,1.3,1.5)]
RADII = _loft([(s,w,h) for s,y,z,w,h in STATIONS])
CURVE = [(s,y,z) for s,y,z,w,h in STATIONS]


def _axis(t):
    t = np.asarray(t)
    y,z = np.moveaxis(spline(CURVE,t),-1,0)
    d = spline(CURVE,t+.013)-spline(CURVE,t-.013)
    w,h = RADII(t)
    T = unit(xyz(0,d[...,0],d[...,1]))
    N = np.cross(X,T)
    # The large plates are oblique to the spine in the deep trunk.
    N = unit(mix(N,Z,.87*smooth(2,4,t)*smooth(23,17,t)))
    return xyz(0,y,z),T,N,w,h


def _hide(t,a):
    centre,T,N,w,h = _axis(t)
    ridge = .5+.5*cos(4*a+.25)
    lateral = cos(a)
    along = sin(a)
    u = t+.16*abs(lateral)**2+.1*along+.028*sin(4*a+2*t)
    line = (u+.5)%1-.5
    rings = smooth(-.2,.5,t)
    relief = 1+rings*(.041*ridge-.036*bell(line,.10)+.026*bell(line-.19,.16))
    p = centre+(w*lateral*relief)[...,None]*X+N*(h*along*relief)[...,None]
    return p,line


def _trunk(parent):
    t = np.r_[np.linspace(-11,0,137)[:-1],np.linspace(0,19,457)[:-1],np.linspace(19,60,493)][:,None]
    a = np.arange(82)[None,:]*tau/82
    p,d = _hide(t,a)
    n = sin(a)
    pigment_map = _ramp(n,(-1,'#efd99c'),(-.62,'#ffb938'),(-.06,'#ef9a1b'),
                        (.57,'#bd7623'),(.94,'#91802a'),(1,'#be9e48'))
    pigment_map = mix(pigment_map,tint('#905932'),smooth(17,43,t)*.52)
    mottling = cos(a*8+t)*sin(t*3.1-13*a)+.41*sin(21*t+4*a)+.25*cos(11*t-48*a)
    bar = smooth(-.31,.4,t)*smooth(32,17,t)*smooth(.998,.59,abs(n))
    shadow = bell(d,.13)*(.29*smooth(0,4,t)+.56*bar)
    pigment_map = mix(pigment_map,tint('#693113'),shadow)
    pigment_map = mix(pigment_map,tint('#fff7e7'),bell(d+.012,.048)*bar)
    mask = bell(t+4.5,1.22)*(.19+.79*bell(n-.03,.32))
    pigment_map = mix(pigment_map,tint('#622019'),mask)
    flash = bell(n+.23+.11*sin(3*t),.29)*smooth(-8.25,-7.95,t)*smooth(-4.4,-5.16,t)
    flash += bell(n-.18+.081*cos(t*3.4),.081)*smooth(-4.81,-4.23,t)*smooth(-1.2,-1.81,t)
    flash += bell(n+.43,.138)*bell(t+3.63,.9)+bell(n+.22,.081)*bell(t-.42,.55)
    pigment_map = mix(pigment_map,tint('#fff6da'),np.minimum(.98,flash))
    pigment_map *= (1+.07*mottling)[...,None]
    mat = pigment('Leafy | gilded scutes',.51,.36,grain=.13,sss=.063)
    loft(parent,'Leafy | head, trunk and ringed tail',p,mat,pigment_map)
    # Lanceolate spines, most prominent beneath the thorax.
    spines = []
    for sign in (-1,1):
        for j in range(17):
            t = j+.1
            foot = _hide(t,-pi/2+sign*.38)[0]
            if j in (4,9,17):
                continue
            v = np.linspace(0,1,15)
            l = 27+37*sin((j+1)*.69)**2
            path = foot+xyz(sign*v*(9+8*cos(j)),v*(9-18*cos(j*.46))+6*sin(v*pi),-l*v+6)
            spines.append(pipe(path,6.3*(1-v)**.75+.32,9))
    for j in (3,5,6,8,10,11,14,15,17,18):
        v = np.linspace(0,1,15)
        foot = _hide(j,pi/2)[0]
        path = foot+xyz(5*sin(j)*v,8*v+8*sin(pi*v),v*(22+17*cos(j)**2)-6)
        spines.append(pipe(path,(1-v)*7+.65,9))
    dye = _ramp(v,(0,'#ce7d23'),(.69,'#c09543'),(1,'#f5e995'))
    loft(parent,'Leafy | bony spines',np.array(spines),pigment('Leafy | spines',grain=.073,
         sss=.084),dye[:,None,:])


def _head(parent):
    a = np.arange(48)*tau/48
    t = np.linspace(-1.54,1.54,32)[:,None]
    sphere = xyz(sin(t),cos(t)*cos(a),cos(t)*sin(a))
    for side in (-1,1):
        centre = _axis(-4.36)[0]+np.array([side*22,-3,4])
        eye = centre+sphere*[14,16,16]
        dye = _ramp(sin(t)*side,(-1,'#6c351a'),(.18,'#692a10'),(.39,'#c26b17'),
                    (.64,'#ffdb33'),(.79,'#d28715'),(.82,'#241514'),(1,'#070b13'))
        dye = dye*(1+.14*sin(41*a+2*t)*bell(sin(t)*side-.6,.22))[...,None]
        loft(parent,'Leafy | iris '+str(side),eye,pigment('Leafy | iris',.19,.43,coat=.44),dye)
        cornea = centre+sphere*[14.9,16.3,16.3]
        loft(parent,'Leafy | cornea '+str(side),cornea,
             K.mat('Leafy | cornea','#fffef9',rough=.061,trans=1,ior=1.135,ao=0))
    # Terminal mouth is flared with an opening angled towards the sand.
    base,T,N,_,_ = _axis(-10.91)
    v = np.linspace(0,1,21)[:,None]
    opening = base+X*(10*cos(a)*(.2+.8*v))[...,None]+N*(6.3*sin(a)*(.2+.8*v))[...,None]-T*(3.8-v)[...,None]
    loft(parent,'Leafy | mouth',opening,K.mat('Leafy | mouth','#60311d',rough=.6,ao=0))


def _leaf(parent,name,base,axis,width,pitch,phase,mat,shade,notch):
    """Elliptical sections across a flat blade. A rolled light margin,
    bruised olive throat, central vein and short paired lateral veins."""
    t = np.linspace(0,1,51)[:,None]
    a = np.arange(24)*tau/24
    u = cos(a)
    T = unit(np.asarray(axis))
    R = unit(np.cross(T,X))
    B = R*cos(pitch)+X*sin(pitch)
    D = unit(np.cross(T,B))
    centre = t[...,None]*axis
    centre += (width*sin(t*pi)*.24)[...,None]*D
    centre += (width*t*sin(t*4.4+phase)*.46)[...,None]*B
    broad = _loft([(0,.071),(.19,.25),(.42,.83),(.69,1),(.84,.79),(.96,.43),(1,.041)])(t)[0]
    fluting = 1+.077*sin(25*t+phase+u)+.045*sin(47*t-2*u+phase)
    lobes = broad*fluting*(1-notch*bell(t-.77,.084)*smooth(.16,1,u))
    x = width*lobes*u
    y = width*(.189*u*u+.089*sin(t*6.5+phase)*u+.047*sin(17*t+u+phase)*u*u)*broad
    y += width*sin(a)*(.033+.086*bell(u,.21))*(.81+.19*broad)
    p = centre+B*x[...,None]+D*y[...,None]
    # The distal split has a soft cleft between two different-length lobes.
    p -= T*(notch*width*bell(u-.17,.25)*smooth(.68,1,t))[...,None]
    dye = mix(tint('#796422'),tint('#b8af50'),shade)
    spot = .76*bell(t-.43-.15*sin(phase),.19)*bell(u-.3*cos(phase),.56)
    dye = mix(dye,tint('#43343b'),spot)
    veins = bell(u,.105)*.44+bell(sin(19*t-3.7*abs(u)+phase),.19)*.21
    dye = mix(dye,tint('#e3c675'),veins+.21*bell(t,.21))
    dye = mix(dye,tint('#e2e482'),smooth(.915,.999,abs(u))*.79+.17*smooth(.89,.996,t))
    dye = dye*(1+.067*sin(18*u+phase+23*t)*cos(31*t+u))[...,None]
    o = loft(parent,name,p+base,mat,dye,base)
    o['phase'] = phase
    o['angle'] = .068+.041*sin(phase)


def _fronds(body):
    """Each cluster grows from a single bony stalk. Its blades have
    individual attachment pivots. No billboards or camera-facing normals."""
    mat = pigment('Leafy | foliaceous skin',.46,.31,grain=.089,trans=.13,ior=1.14,sss=.095)
    stem = pigment('Leafy | stems',.46,.29,grain=.085,sss=.065)
    rng = np.random.default_rng(707)
    # Station, surface angle, excursion in x,y,z, bow, blade count, width.
    groups = [(-1.37,1.57,(9,129,173),-32,4,24),
              (11.8,1.51,(-12,189,128),-27,4,31),
              (17.1,1.56,(27,155,52),-28,3,22),
              (30,1.56,(-12,146,176),-23,4,30),
              (40,1.57,(25,132,72),-26,3,24),
              (47,1.53,(-4,155,-4),-18,3,21),
              (52,-1.46,(22,104,-75),33,3,24),
              (56,-1.52,(-3,25,-92),12,2,20),
              (59.6,-1.58,(-8,-54,-43),5,2,14),
              (3.72,-1.48,(8,-56,-172),26,3,22),
              (9.66,-1.57,(9,24,-204),27,4,32),
              (17.15,-1.54,(-8,64,-181),22,4,28),
              (-6.7,-1.41,(2,41,-70),8,4,9),
              (-4.21,1.49,(-4,-40,95),9,4,7),
              (-3.33,1.36,(7,2,86),8,3,6),
              (-5.32,1.56,(4,-32,16),2,1,13)]
    for i,(station,a,step,bow,num,width) in enumerate(groups):
        start = _hide(station,a)[0]
        start -= _axis(station)[2]*(4*np.sign(a))
        step = np.asarray(step,float)
        stalk = pivot(body,'Leafy | stalk %02d'%i,start)
        stalk['phase'] = .3+i*.62
        stalk['angle'] = .039
        bend = unit(np.cross(step,X))
        phi = rng.uniform(-pi,pi)
        def line(v):
            return (step*np.asarray(v)[...,None]+sin(np.asarray(v)*pi)[...,None]*
                    (bow*bend+X*width*.47*sin(phi)))
        v = np.linspace(0,1,34)
        radius = max(2,width*.28)*(.94-.64*v+.07*sin(8*v))
        loft(stalk,'Leafy | petiole %02d'%i,pipe(line(v),radius,9),stem,
             _ramp(v,(0,'#c28222'),(.43,'#8a722a'),(1,'#a4a351'))[:,None,:])
        for j,s in enumerate(np.linspace(.19,1,num) if num>1 else [1.]):
            attach = line(s)
            D = unit(line(s+.02)-line(s-.02))
            split = (1 if step[2]>0 else -1)
            if i in (4,5,6,7,8): split = 1
            if i in (12,13,14): split = (-1)**j
            direction = unit(np.cross(D,X))*split
            length = width*rng.uniform(2.6,4.55)*(.91 if j==0 else 1.)
            span = unit(D*(.27 if j<num-1 else 1)+direction*(.95 if j<num-1 else .25)+X*.12*sin(i+j))*length
            _leaf(stalk,'Leafy | blade %02d.%d'%(i,j),attach,span,
                  width*rng.uniform(.62,1.08),rng.uniform(-.67,.67),phi+j*1.3,
                  mat,rng.uniform(.26,.96),rng.uniform(.16,.67))


def _fin(body,name,base,axis,reaches,n,phase):
    """A standing membrane with moving wave and a rib per fin ray."""
    u = np.linspace(0,1,n*4+1)[:,None]
    a = np.arange(18)*tau/18
    v = .5-.5*cos(a)
    width = .1+.9*sin(pi*u)**.58
    rays = .5+.5*cos(u*n*tau)
    p = (base+axis*u[...,None]+reaches*(width*v)[...,None]
         +Y*(v*(u-.5)*.27*np.linalg.norm(reaches))[...,None])
    normal = unit(np.cross(axis,reaches))
    p += normal*(sin(a)*(.31+.47*rays))[...,None]
    dye = mix(tint('#88afa4'),tint('#f8da88'),rays**5*.83+.14*v)
    o = loft(body,name,p,pigment('Leafy | hyaline fins',.29,.36,alpha=.28,trans=.67,
             ior=1.035),dye,base)
    o['flutter'] = phase
    wave = 2.8*pi*u+.8*v
    strength = (width*v**1.35*np.linalg.norm(reaches)*.21)[...,None]*normal
    shapes(o,[('Advance',p+strength*cos(wave)[...,None]),('Return',p+strength*sin(wave)[...,None])])


def build():
    start = perf_counter()
    root = pivot(None,'Leafy seadragon')
    root['piece'] = 'leafy_dragon'
    fish = pivot(root,'Float',(0,0,412))
    _trunk(fish)
    _head(fish)
    _fronds(fish)
    _fin(fish,'Leafy | dorsal fan',np.array([0,94,101.]),np.array([0,117,-121]),
         np.array([0,49,51]),36,0.)
    for side in (-1,1):
        _fin(fish,'Leafy | pectoral '+str(side),np.array([side*21,-264,142]),
             np.array([0,20,-28]),np.array([side*48,11,-1]),20,side*.78)
    move(root,0.)
    return finish(root,start)


def move(root,t):
    slow = tau*t/4
    fast = 13*slow
    for o in root.children_recursive:
        if o['piece_part']=='Float':
            o.location = (.009*sin(slow+.83),-.025*sin(slow-.22),.412+.021*cos(slow-.52))
            o.rotation_euler = (.067*sin(slow),.041*cos(slow),.074*sin(slow+.87))
        elif 'phase' in o:
            amp = o['angle']
            phi = slow+o['phase']
            o.rotation_euler = (amp*sin(phi),amp*cos(phi-.3),.62*amp*cos(phi))
        elif 'flutter' in o:
            q = fast+o['flutter']
            keys = o.data.shape_keys.key_blocks
            keys['Advance'].value = cos(q)
            keys['Return'].value = sin(q)
    return root
