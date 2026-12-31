"""Mobula alfredi. One continuous disc from tip to tip, orbit to tail stock.

See refs/claude/manta/01,04,10,12 for the shoulder hook, 02,06,07 for
the folds on the underside and 03,05,11 for the rolled feeding lobes.
Spans 1.32 board units with the wings flat. Forward is -Y. move(root,t)
samples a four-beat stroke. Geometry uses the monitor's 1/1000 units.
"""
from time import perf_counter
import numpy as np
from numpy import sin, cos, exp, pi
from models.monitor import mix, xyz, unit, tint, smooth, bell
from models.peacock import _loft, _ramp
from fx.aquarium import Y,Z,tau,loft,pipe,pigment,pivot,finish,shapes
import kit as K

# Absolute distance from spine, leading edge, trailing edge, dorsal height,
# ventral depth, neutral axis. A blunt forehead and a scooped trailing edge.
PLAN = _loft([
    (0,-296,300,83,65,0),(46,-298,298,81,64,0),(96,-294,290,69,58,0),
    (125,-290,275,58,54,0),(150,-274,246,45,48,0),(181,-215,210,34,40,1),
    (206,-193,178,29,32,2),(260,-167,133,25,25,3),(344,-124,92,20,18,5),
    (439,-65,78,16,12,8),(524,-5,86,11,7,10),(603,59,112,6,4,13),
    (646,104,128,2.9,1.9,16),(660,127,129,.52,.33,18)])
NPOSE = 10
TAKE = 4


def _gill(j,x):
    """Five pairs, receding towards the narrower waist."""
    a,b = 25+1.5*j,154-10.4*j
    u = (abs(x)-a)/(b-a)
    return (-212+47*j+13*u+7*sin(pi*u)+1.1*sin(8*u+.8*j),u)


def _disc(x,a):
    r = abs(x)
    front,aft,up,down,z = PLAN(r)
    c = .5-.5*cos(a)
    y = front+(aft-front)*c
    # The blunt front edge rolls into the underside, the trailing edge
    # tapers sharply and is lifted by a thin cord of elastic cartilage.
    section = np.maximum(abs(sin(a)),1.e-9)**(.74+.24*smooth(148,302,r))
    foil = (1.34-.91*c)*section
    foil *= 1+.18*smooth(198,104,r)*bell(c,.15)
    z = z+np.where(sin(a)>0,up,-down)*foil
    z += (7*bell(c-.11,.16)-6*bell(c-.82,.16))*smooth(565,180,r)
    # Re-entrant lip, actual recessed mouth with a pale lower jaw.
    jaw = np.maximum(0.,1-(r/122)**3)**.56
    lip = (z-6)/np.maximum(.01,28*jaw)
    pit = smooth(1.12,.76,abs(lip))*smooth(123,100,r)*smooth(.066,.009,c)
    y += 31*pit-6*bell(abs(lip)-1.11,.17)*smooth(123,103,r)*smooth(.064,.01,c)
    z -= 6*bell(r-151,22)*bell(y+255,40)
    # Physical channels in the white skin with an overlapping rear shelf.
    tone = np.zeros_like(y)
    for j in range(5):
        yy,u = _gill(j,x)
        edge = smooth(-.03,.08,u)*smooth(1.04,.91,u)*(sin(a)<0)
        groove = (y-yy)/(4.6-j*.36)
        z = z+edge*(6*bell(groove,.88)-3*bell(groove-1.1,.75))
        tone = np.maximum(tone,edge*bell(groove,.97))
    return xyz(x,y,z),c,pit,tone


def _skin(p,c,pit,gill):
    x,y,z = np.moveaxis(p,-1,0)
    r = abs(x)
    pattern = sin(.093*x+.021*y)*sin(.083*y+.076*x)+.51*sin(.17*y-.16*x)
    # Shoulder flashes come to a broken point on either side of the V.
    hook = -107-87*bell(r-150,70)+.12*(r-140)
    ink = _ramp(r,(0,'#222d39'),(136,'#17283a'),(212,'#111e29'),
                  (405,'#213444'),(606,'#394858'),(660,'#536575'))
    band = bell(y-hook+5*pattern,35+8*sin(.024*x))*smooth(36,115,r)*smooth(247,166,r)
    shawl = bell(r-131+.14*(y+165),22)*bell(y+199,42)
    back = mix(ink,tint('#cfdbd5'),np.clip(.82*band+.77*shawl,0,.98))
    ridge = bell(r-78+.23*y,14)*bell(y-102,156)
    back = mix(back,tint('#667887'),.36*ridge+.38*bell(c-.065,.032)*smooth(190,478,r))
    back = mix(back,tint('#70838a'),.56*bell(c-.92,.064)*smooth(247,526,r))
    # Ventral freckling, including the identification marks between the
    # gills. Each spot is independently placed and has a broken margin.
    belly = _ramp(r,(0,'#f3ede0'),(118,'#f4f0e8'),(375,'#e2e5dd'),(584,'#b9c0bf'),(660,'#657078'))
    shade = smooth(.97,.68,c)*smooth(.03,.24,c)
    margin = smooth(191,486,r)*(1-shade)*.58+.29*smooth(520,650,r)
    belly = mix(belly,tint('#293b46'),margin)
    rng = np.random.default_rng(119)
    marks = np.zeros_like(r)
    for u,v,w,h in [(0,-81,11,17),(-17,-42,6,9),(14,-65,6,5),(-7,-122,8,5),
                      (13,-164,3.5,5),(48,49,19,13),(-54,61,17,14),(-76,72,12,16)] + [
         (side*rng.uniform(8,302),rng.uniform(33,175),rng.uniform(2.6,7.9),rng.uniform(3,8.3))
         for side in (-1,1) for _ in range(31)]:
        a,b = np.searchsorted(x[:,0],(u-w*2,u+w*2))
        d = ((x[a:b]-u)/w)**2+((y[a:b]-v)/h)**2+.15*pattern[a:b]
        marks[a:b] = np.maximum(marks[a:b],smooth(1.73,.45,d))
    belly = mix(belly,tint('#14212c'),np.maximum(marks,.95*gill))
    # Follow the raised wing margin. The ventral pigment should continue
    # beneath the tip even when the whole section sits above the spine.
    _,_,up,_,axis = PLAN(r)
    sep = smooth(-.024,.059,(z-axis)/(up+1)-.065-pattern*.012)
    skin = mix(belly,back,sep)
    skin = mix(skin,tint('#ebe9d9'),.83*bell(c,.014)*smooth(148,105,r))
    skin = mix(skin,tint('#10131a'),pit)
    return skin*(1+.043*pattern+.026*sin(x*.382)*cos(y*.275))[...,None]


def _stroke(p,t):
    """Integrate the local fin tangent along each span. The tip curls
    after the wrist and the trailing margin follows the leading edge.
    Arc length is preserved even at the top and bottom of the stroke."""
    x,y,z = np.moveaxis(p,-1,0)
    half = len(p)//2
    r = x[half:]
    s = np.clip((r-159)/501,0,1)
    omega = tau*t-1.95*s-.385
    angle = smooth(0,.48,s)*(.15+(.78+.57*s)*sin(omega)+.062*sin(2*omega+.31))

    mid = (angle[1:]+angle[:-1])*.5
    length = np.diff(r,axis=0)
    def integrate(rate):
        disp = np.cumsum(rate*length,axis=0)
        return np.concatenate([disp[::-1],np.zeros_like(disp[:1]),disp],axis=0)
    dx,dz = integrate(cos(mid)-1),integrate(sin(mid))
    bend = np.concatenate([angle[:0:-1],angle],axis=0)
    # Pitch each foil about its quarter chord. A phase offset based on
    # normalized chord alone would separate the two sides of a tapering tip.
    fore,aft = PLAN(abs(x))[:2]
    axis = fore+.36*(aft-fore)
    twist = -.36*smooth(154,458,abs(x))*cos(tau*t-1.95*abs((abs(x)-159)/501)-.385)
    height = z*cos(twist)+(y-axis)*sin(twist)
    return xyz(x+np.sign(x)*(dx-height*sin(bend)),axis+(y-axis)*cos(twist)-z*sin(twist),
               height*cos(bend)+dz)


def _wings(body):
    # Tight sampling over the belly and face. The spine is shared.
    r = np.r_[np.linspace(0,176,125),np.linspace(179,660,91)]
    x = np.r_[-r[:0:-1],r][:,None]
    a = np.arange(240)[None,:]*tau/240
    p,c,pit,gill = _disc(x,a)
    skin = _skin(p,c,pit,gill)
    m = pigment('Reef manta | dermal denticles',.55,.28,grain=.134)
    n,l = m.node_tree.nodes,m.node_tree.links
    if not n.get('Cartilage'):
        attr = n.new('ShaderNodeAttribute')
        attr.attribute_name = 'Edge light'
        attr.name = 'Cartilage'
        I = n['Principled BSDF'].inputs
        l.new(attr.outputs['Fac'],I['Transmission Weight'])
        I['IOR'].default_value = 1.11
        I['Subsurface Weight'].default_value = .065
    o = loft(body,'Mobula | pectoral disc',p,m,skin)
    edge = smooth(224,607,abs(x))*(.09+.39*smooth(.52,.99,c)+.21*smooth(.14,0,c))
    o.data.attributes.new('Edge light','FLOAT','POINT').data.foreach_set('value',edge.astype('f').ravel())
    shapes(o,((f'Stroke {k}',_stroke(p,k/NPOSE)) for k in range(NPOSE)))


def _vents(body):
    v = np.linspace(0,1,49)
    for side in (-1,1):
        parts = []
        for j in range(5):
            x = side*(25+1.5*j+(129-11.9*j)*v)
            y,_ = _gill(j,x)
            front,rear = PLAN(abs(x))[:2]
            a = -np.arccos(1-2*(y-front)/(rear-front))
            path = _disc(x,a)[0]-Z*4.96
            parts.append(pipe(path,(.22+3.42*sin(v*pi)**.53)*(1-.065*j),10,Z,
                              height=.28+1.02*sin(v*pi)))
        loft(body,'Mobula | gill slits '+str(side),np.array(parts),
             K.mat('Branchial tissue','#25242b',rough=.65,ao=0))


def _lobes(body):
    for s in (-1,1):
        t = np.linspace(0,1,84)[:,None]
        a = np.arange(54)*tau/54
        # A thin scroll with two free edges, curving inward toward the
        # snout. The inner face catches the reflection off the belly.
        w = (1.28+.95*sin(t*2.67))*cos(a)+.5-.9*t
        radius = (22+7*exp(-((t-.43)/.26)**2))*(1-.94*smooth(.835,1,t)**3)
        radius = radius + (2.2+5.6*exp(-9*t))*sin(a)*(.052+.948*smooth(1,.87,t))
        x = s*(127+13*sin(3.67*t)-23*t*t+radius*cos(w))
        y = -257-162*t+3*sin(w)*t
        z = -3-30*t-13*sin(pi*t)+radius*sin(w)
        p = xyz(x,y,z)
        color = _ramp(sin(w),(-1,'#efe9db'),(-.1,'#bbc5c0'),(.57,'#526270'),(1,'#192936'))
        color = mix(color,tint('#f5eee0'),.86*smooth(.35,-.56,sin(a)))
        o = loft(body,'Mobula | cephalic fin '+str(s),p,pigment('Mobula | scroll',grain=.1),
                 color,(s*129,-264,0))
        shapes(o,[('Feed',p+xyz(s*14*t*t,3*t,-9*t*t))])


def _eyes(body):
    for s in (-1,1):
        a = np.arange(40)*tau/40
        v = np.linspace(-1.55,1.55,26)[:,None]
        centre = np.array([s*145,-272,12])
        normal = unit(np.array([s*.90,-.41,.14]))
        side = unit(np.cross(Z,normal))
        up = np.cross(normal,side)
        def ball(label,pos,r,mat):
            p = pos+(cos(v)*cos(a))[...,None]*r[0]*normal+(cos(v)*sin(a))[...,None]*r[1]*side+sin(v)[...,None]*r[2]*up
            loft(body,'Mobula | '+label+str(s),p,mat)
        ball('brow',centre,(18,28,23),K.mat('Manta orbit','#394a52',ao=.24,rough=.56))
        ball('eye',centre+normal*13,(10.5,12.2,10.6),K.mat('Manta eye','#070d11',rough=.14,coat=.46,ao=0))
        t = np.linspace(.001,tau-.001,57)[:,None]
        iris = centre+normal*21.8+6.5*cos(t)*side+5.2*sin(t)*up
        loft(body,'Mobula | iris '+str(s),pipe(iris,.91,8,normal),
             K.mat('Manta iris','#987953',rough=.25,coat=.25,ao=0))
        ball('spiracle',centre+Y*28+normal*3+Z*10,(4,14,5),
             K.mat('Spiracle','#0a151b',rough=.52,ao=0))


def _tail(body):
    a = np.arange(26)*tau/26
    v = np.linspace(0,1,65)[:,None]
    fin = xyz((.32+9*(1-v))*sin(a),228+42*v+cos(a)*(61*(1-v)**.85+2),13+85*v)
    mat = K.mat('Dorsal fin','#1c2a35',rough=.54,ao=.22,bump=.081,bump_scale=420)
    loft(body,'Mobula | dorsal fin',fin,mat)
    for s in (-1,1):
        p = xyz(s*(36+7*v+26*cos(a)*(1-.989*v**3)),234+94*v,
                -8-3*v+sin(a)*(8-6.9*v))
        loft(body,'Mobula | pelvic fin '+str(s),p,pigment('Manta | pelvic'),
             _ramp(sin(a),(-1,'#d7d8c9'),(0,'#485766'),(1,'#192434')))
    t = np.linspace(0,1,97)
    centre = xyz(126*t*t-135*t**3,264+586*t,10-174*t*t+37*t)
    radius = .85+3*(1-t)+12*exp(-17*t)
    p = pipe(centre,radius,10)
    o = loft(body,'Mobula | tail',p,mat,joint=centre[0])
    shapes(o,[('Follow',p+xyz(81*t*t*cos(t*3),-9*t**3,38*t*t)[:,None,:]),
              ('Bend',p+xyz(56*t*t*sin(t*3),-3*t**3,-30*t*t)[:,None,:])])


def build():
    start = perf_counter()
    root = pivot(None,'Reef manta')
    root['piece'] = 'manta'
    body = pivot(root,'Cruise',(0,0,425))
    _wings(body)
    _vents(body)
    _lobes(body)
    _eyes(body)
    _tail(body)
    move(root,0.)
    return finish(root,start)


def move(root,t):
    # Periodic Catmull-Rom on samples of the inextensible fin.
    f = (t/TAKE+.31)%1
    w = f*NPOSE
    k = int(w)
    u = w-k
    weights = [-.5*u*(1-u)**2,1-2.5*u*u+1.5*u**3,.5*u+2*u**2-1.5*u**3,-.5*u*u*(1-u)]
    coeff = {f'Stroke {(k+i-1)%NPOSE}':q for i,q in enumerate(weights)}
    a = tau*f
    coeff.update(Feed=.5+.45*cos(a-.28),Follow=sin(a-.7),Bend=cos(a-.7))
    for o in root.children_recursive:
        if o.type=='EMPTY':
            o.location = (.012*cos(a),-.036*sin(a-.8),.425-.034*sin(a-.94))
            o.rotation_euler = (.047*cos(a-.4),.045*cos(a),.058*sin(a-.62))
        elif o.data.shape_keys:
            for key in o.data.shape_keys.key_blocks[1:]:
                key.value = coeff.get(key.name,0)
    return root
