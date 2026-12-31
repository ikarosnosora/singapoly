"""Pacific sea nettle, Chrysaora fuscescens. References in refs/claude/jellyfish.
01 and Oregon for the iris of amber under the crown, Cowles 07 & 23 for
the lappets, the suspended whips and the doubled edge on each oral arm.
One three-beat rowing stroke. Local +Z is the direction of travel.
"""
from time import perf_counter
import numpy as np
from numpy import sin, cos, exp, pi
from models.monitor import xyz, mix, tint, smooth, bell
from models.peacock import _ramp, _loft
from fx.aquarium import pivot, loft, shapes, pipe, pigment, finish, tau, Z


# Through exumbrella, curled lip, back up the inner face.
PROFILE = _loft([(0, .4,109),(.11,73,102),(.23,132,82),(.32,170,53),
                 (.4,189,24),(.46,195,1),(.49,194,-7),(.5,191,-10),
                 (.52,187,-6),(.56,185,8),(.64,159,40),(.76,115,61),
                 (.86,67,70),(1,.4,65)])


def umbrella(u,a):
    r,z = PROFILE(u)
    margin = bell(u-.5,.127)
    notch = (.5+.5*cos(32*a))**3
    r = r*(1+.009*sin(3*a)+.006*sin(7*a+.6)) + margin*(2.76*cos(8*a)-2.7*notch)
    z = z+margin*(5.6*notch+4.1*sin(8*a)+2.4*sin(15*a+1)) + 1.9*sin(4*a)*r/190
    return xyz(r*cos(a),r*sin(a),z)


def stroke(p,w):
    """Closing the subumbrella draws the entire lip under the rim.
    Muscle and elastic recoil have different envelopes in time."""
    lower = smooth(88,-14,p[...,2])
    tuck = .08+.135*lower+.085*lower**4
    return p*(1-xyz(tuck,tuck,0)*np.asarray(w)[...,None])+Z*((14-48*lower)*w)[...,None]


def _bell(swim):
    a = np.arange(256)[None,:]*tau/256
    u = np.linspace(0,1,73)[:,None]
    p = umbrella(u,a)
    stripe = (.5+.5*cos(32*a+.24*sin(8*a)+.35*sin(u*21)))**4
    flame = .19*(.5+.5*cos(16*a))+.42*stripe+.18*(1+sin(8*a))*.5
    dye = _ramp(u,(0,'#dd5b12'),(.15,'#ec7113'),(.29,'#ffb32b'),(.4,'#ffdc93'),
                (.49,'#fba146'),(.51,'#bf461d'),(.58,'#ffcb71'),(.85,'#ff930d'),(1,'#ffcb65'))
    dye = mix(dye,tint('#b83c17'),flame*bell(u-.42,.16)+.24*bell(u-.492,.012))
    dye *= (1+.067*sin(a*43+u*80)*sin(77*a-9*u)+.085*sin(a*11+u*35)*sin(23*a-22*u))[...,None]
    mat = pigment('Nettle | mesoglea',.32,.37,.28,.084,alpha=.59,trans=.49,ior=1.047)
    shell = loft(swim,'Nettle | bell',p,mat,dye)
    shapes(shell,[('Row',stroke(p,1))])
    # Four folded horseshoes are just visible through the top.
    i = np.arange(4)[:,None]
    v = np.linspace(0,1,78)[None,:]
    b = pi/2*i+.47
    f = 4.87*(v-.5)
    r = 49+22*cos(f)+2*sin(v*78)
    path = xyz(r*cos(b)-24*sin(f)*sin(b),r*sin(b)+24*sin(f)*cos(b),63+6*sin(32*v+i))
    p = pipe(path,4+4*sin(v*pi)**.4,10,Z)
    o = loft(swim,'Nettle | stomach pouches',p,pigment('Nettle | gonads',alpha=.35,emission=.27),
             tint('#ffad43'))
    shapes(o,[('Row',stroke(p,1))])


def _trail(p,weight):
    # Travelling wave in quadrature. The tips coast behind the bell.
    d = np.maximum(0,-p[...,2])/940
    lag = d*5.4+.23*sin(p[...,1]*.024)
    row = stroke(p,1)-p
    bend = xyz(56*cos(lag),21*sin(lag),19*cos(lag+1))*smooth(0,.84,d)[...,None]
    sway = xyz(56*sin(lag),-21*cos(lag),19*sin(lag+1))*smooth(0,.84,d)[...,None]
    return [('Row',p+row*weight[...,None]),('Surge',p+bend),('Settle',p+sway)]


def _threads(swim):
    i = np.arange(24)[:,None]
    a = (i+1+i//3)*tau/32
    v = np.linspace(0,1,108)[None,:]
    depth = (822+116*sin(i*4.63)+72*cos(i*.73))*v
    t = depth/900
    r = (6+27*sin(t*7+1.25*i)+23*cos(i*3.3+t*15)+7*cos(t*29+i))*(1-exp(-12*v))
    p = umbrella(.516,a)
    path = p+xyz(r*cos(a)+75*t**1.5+22*t*sin(16*t+i),r*sin(a)+31*t*sin(13*t+i),
                 -depth+12*sin(21*t+i)*smooth(0,.5,v))
    path[...,2] += 3
    rad = (.39+.93*(1-v)**1.3+3.8*exp(-v*32))*(1+.19*sin(i*4)+.1*sin(t*43+i))
    p = pipe(path,rad,6)
    dye = _ramp(v,(0,'#ffac51'),(.09,'#d76928'),(.7,'#b94c22'),(1,'#e87b35'))
    mat = pigment('Nettle | cnidocytes',.38,.3,.32,alpha=.93,trans=.14,ior=1.08)
    o = loft(swim,'Nettle | 24 fishing tentacles',p,mat,dye[...,None,:])
    shapes(o,_trail(p,exp(-v*9)[...,None]))


def _arms(swim):
    # Rolled, nearly transparent tissue. The long free edge has more length
    # than the mesentery and buckles twice, at very different wavelengths.
    v = np.linspace(0,1,523)[None,:,None]
    i = np.arange(4)[:,None,None]
    a = tau*np.arange(22)[None,None,:]/22
    u = cos(a)
    d = (630+71*sin(4*i)+32*i)*v
    t = d/720
    th = 1.57*i+.42+t*5.6+.36*sin(12*t+i)
    r = 39+20*sin(6*t+i)+25*t+9*sin(15*t-2*i)
    b = th+1.3+9*t+.9*sin(12*t+2*i)
    s = sin((94+5*i)*t+4*u+i+1.65*sin(35*t+i))
    folds = s*10+5*sin(272*t+u*4+i+2*sin(82*t))+3*sin(486*t-4*u+i)+1.6*sin(821*t+6*u+3*sin(113*t))
    width = (31+5*sin(48*t+i)+3*sin(117*t+u*2))*smooth(1.01,.81,v)**.64+1
    edge = (u*width)
    flute = (folds*abs(u)**2.1+sin(a)*(1.1+2*(1-abs(u)))+8*u*u)*smooth(1.06,.87,v)
    p = xyz(83*t*t+22*t*sin(9*t)+r*cos(th)+edge*cos(b)-flute*sin(b),
            r*sin(th)+edge*sin(b)+flute*cos(b)+28*t*sin(t*11),
            67-d+folds*.38*u**2+5*sin(14*t+i))
    dye = mix(tint('#ffe0ba'),tint('#fff9ec'),.25+.72*abs(u)**1.4)
    dye = dye * (1+.074*s)[...,None]
    mat = pigment('Nettle | lace',.52,.26,.17,.18,trans=.36,ior=1.04,alpha=.32)
    o = loft(swim,'Nettle | four oral arms',p,mat,dye)
    shapes(o,_trail(p,exp(-v*11)))
    # Loose fringe on both margins. Each ruffle follows the local side
    # of its own fold so that it also rolls around the axis of the arm.
    seam = p[:,:,[0,11],:].transpose(0,2,1,3)
    q = np.linspace(0,1,523)[None,None,:,None]
    phase = np.arange(8).reshape(4,2,1,1)
    phi = q*894+phase+sin(q*186+phase)*1.47
    flap = sin(phi)*3.2+2.1*cos(phi*1.63+phase)
    w = np.arange(7)*tau/7
    flutter = xyz(cos(w)*1.3+flap,sin(w)*2.1+cos(phi)*2.8,1.7*sin(w)*sin(q*680))
    edge = seam[...,None,:]+flutter*smooth(1,.9,q)[...,None]*.91+flutter*.09
    o = loft(swim,'Nettle | oral fringe',edge,mat,tint('#fffaef'))
    shapes(o,_trail(edge,exp(-q*11)))


def build():
    start = perf_counter()
    root = pivot(None,'Pacific sea nettle')
    root['piece'] = 'jellyfish'
    swim = pivot(root,'Rowing bell',(0,0,1059))
    _bell(swim)
    _arms(swim)
    _threads(swim)
    move(root,0)
    return finish(root,start)


def move(root,t):
    phase = t*tau/3
    # A quick catch followed by a longer refill and glide.
    catch = (.5-.5*cos(phase+.69*sin(phase*.5)**2))**1.55
    keys = {'Row':catch,'Surge':sin(phase),'Settle':cos(phase)}
    for o in root.children_recursive:
        if o.type=='EMPTY':
            o.location = (.009*sin(phase),-.012*cos(phase),1.059-.037*sin(phase-.5))
            o.rotation_euler = (.042*sin(phase),.041*cos(phase),.06*sin(phase-.48))
        else:
            for block in o.data.shape_keys.key_blocks[1:]:
                block.value = keys[block.name]
    return root
