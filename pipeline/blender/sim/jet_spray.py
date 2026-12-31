"""Free fall from a pressure nozzle, capillary ligaments and whitewater.
Positions in the nozzle basis are (side, forward, up).
"""
import numpy as np
from numpy import sin, cos, exp, sqrt, pi
from jet import (H, REACH, MOUTH, IMPACT, SIDE, FORWARD, FALL, SPEED,
                 DOWN, G, eddy, pump, stack, ss, X, Y, D)


def world(p):
    return stack(*(p[...,0]*s+p[...,1]*f+m for s,f,m in zip(SIDE,FORWARD,MOUTH)),p[...,2])


def flow(u,t,j):
    # Nozzle perturbations are painted in emission time. A packet therefore
    # translates and stretches under gravity without boiling on the spot.
    launch = t-u*FALL
    dx,dy = pump(launch)
    a = j*2.39996+.33*eddy(launch,7+j,4.7)+.39*u
    dist = sqrt((j+.3)/18.)
    w = .016*dist
    vel = DOWN+G*FALL*u
    speed = np.hypot(SPEED,vel)
    shrink = sqrt(SPEED/speed)
    growth = (.004+.045*dist)*u*ss(.09,.55,u)
    radius = w*shrink + growth*(.86+.41*eddy(launch,j,6.8))
    kink = (.0006+.006*u)*ss(.07,.34,u)
    x = u*dx+radius*cos(a)+kink*eddy(launch,j+22,18)
    n = radius*sin(a)+kink*eddy(launch,j+82,16)
    y = REACH*u+dy*u+n*vel/speed
    z = H-(DOWN+.5*G*FALL*u)*FALL*u+n*SPEED/speed
    return stack(x,y,z),a,shrink,vel


def core(t):
    """A single interface at the mouth. Kelvin waves convect along it
    and lobes thin away where the outer sheets separate."""
    u = np.linspace(-.016,.46,170)[None,:,None]
    a = np.arange(40)*2*pi/40.
    launch = t-u*FALL
    dx,dy = pump(launch)
    v = DOWN+G*FALL*u
    speed = np.hypot(SPEED,v)
    taper = ss(.43,.12,u)
    ripples = (.56*sin(4*a+101*launch)+.40*sin(7*a-167*launch)
               + .24*cos(3*a+292*launch)+.20*sin(11*a-414*launch))
    r = .018*sqrt(SPEED/speed)*taper*(1+(.063+.49*u)*ripples)+.00004
    return world(stack(u*dx+r*cos(a),REACH*u+u*dy+r*sin(a)*v/speed,
                      H-(DOWN+.5*G*FALL*u)*FALL*u+r*sin(a)*SPEED/speed)).astype('f')


def sheets(t):
    j = np.arange(18)[:,None]
    u = np.linspace(-.01,1.009,385)[None,:]
    launch = t-u*FALL
    p,a,shrink,v = flow(u,t,j)
    # Corrugated sheet edges stretch apart, neck down, then resolve as
    # individual beads. The outer ligaments separate first.
    rough = eddy(launch,j+11,28)+.5*eddy(launch,j+75,51)
    wave = eddy(launch,j,12)+.38*rough
    neck = ss(.47-.016*j,.83-.014*j,u)
    section = .0057*shrink*(1+(.16+.43*u)*rough)*ss(.085,.29,u+.022*wave)
    r = np.maximum(.000005,section*(1-neck*ss(.13,-.50,wave-.42*u)))
    flat = 1+ss(.09,.40,u)*(1.0+.73*sin(3*j+8*u))
    b = np.arange(8)*2*pi/8
    def offset(component):
        return (r*component)[...,None]
    rx = offset(cos(a)/flat)*cos(b)-offset(sin(a)*flat)*sin(b)
    rn = offset(sin(a)/flat)*cos(b)+offset(cos(a)*flat)*sin(b)
    slope = v[...,None]/SPEED
    rn /= sqrt(1+slope**2)
    return world(p[...,None,:]+stack(rx,rn*slope,rn)).astype('f')


def drops(p, vel, r, shutter):
    # S.live meshes have no Cycles deformation blur. Store a short shutter
    # vector, never a screen-space streak. Ellipsoids face velocity in 3D.
    axis = vel*(.5*shutter)
    axis = world(axis)-world(np.zeros(3))
    return np.column_stack((world(p),axis,r)).astype('f')


def airborne(t, rng, n, mist=False):
    # Spawn from a moving parent. Integrate gravity with size-dependent
    # linear drag, dv/dt = g - k(v-wind). Denser beads carry the arc.
    j = rng.integers(2,18,n)
    detach = rng.uniform(.17,.86,n)
    age = (rng.random(n)+t/1.14)%1*1.14
    p,angle,_,v = flow(detach,t-age,j)
    r = (.00072+.00135*rng.random(n)**2 if mist else .0013+.00365*rng.random(n)**2)
    k = .00053/r
    scatter = (.024+.151*rng.random(n))*(1.87 if mist else .86)
    theta = angle+.78*rng.normal(size=n)
    dv = scatter*sin(theta)/np.hypot(SPEED,v)
    launch = stack(scatter*cos(theta), SPEED+dv*v, -v+dv*SPEED)
    # Wind in the shade of the statue, directed slightly back.
    terminal = stack(.08,-.20,-G/k)
    q = exp(-k*age)[:,None]
    p += age[:,None]*terminal+(1-q)/k[:,None]*(launch-terminal)
    velocity = terminal+q*(launch-terminal)
    # Clumped droplets emerge in packets from the thinning sheets.
    pulse = eddy(t-age-detach*FALL,1,7.3)
    r *= (.72+.33*pulse)*ss(0,.030,age)*ss(-.014,.014,p[:,2])
    active = r>.00023
    return drops(p[active],velocity[active],r[active],.0055 if mist else .008)


def splash(t,rng,n):
    theta = rng.random(n)*2*pi
    r = .00095+.0044*rng.random(n)**3
    life = .115+.425*rng.random(n)**1.7
    age = (rng.random(n)+t/life)%1*life
    dx,dy = pump(t-age-FALL)
    burst = .68+.32*eddy(t-age,7,3.2)
    speed = rng.uniform(.16,.87,n)
    vel = stack(speed*cos(theta),.21+speed*sin(theta),life*.5*G*burst)
    k = (.0017/r)[:,None]
    terminal = stack(0,0,-G/k[:,0])
    p = stack(dx+rng.normal(0,.046,n),REACH+dy+rng.normal(0,.049,n),.004)
    p += terminal*age[:,None]+(1-exp(-age[:,None]*k))/k*(vel-terminal)
    velocity = terminal+exp(-age[:,None]*k)*(vel-terminal)
    return drops(p,velocity,r*ss(-.018,.013,p[:,2])+.00001,.0065)


def foam(t,rng,z,n):
    # First swept below the surface, then air rises and follows the
    # diverging surface current. Keep foam attached to the moving relief.
    life = .44+1.16*rng.random(n)**2
    q = (rng.random(n)+t/life)%1
    age = q*life
    a = rng.uniform(0,2*pi,n)
    dx,dy = pump(t-age-FALL)
    rho = rng.uniform(0,.069,n)+age*rng.uniform(.092,.30,n)
    x = dx+rho*cos(a)+.009*eddy(t-age,12,6.)
    y = dy+rho*sin(a)+.141*age
    wx,wy = (IMPACT[i]+x*SIDE[i]+y*FORWARD[i] for i in (0,1))
    j = (wx-X[0,0])/D
    i = (wy-Y[0,0])/D
    b,c = i%1,j%1
    i,j = i.astype(int),j.astype(int)
    surface = ((1-b)*((1-c)*z[i,j]+c*z[i,j+1])+b*((1-c)*z[i+1,j]+c*z[i+1,j+1]))
    depth = rng.uniform(.006,.146,n)*sin(np.pi*np.minimum(1,q/.45))
    r = (.00105+.0051*rng.random(n)**2)*ss(1.,.64,q)
    p = stack(x,y+REACH,surface-depth+.0015+rng.normal(0,.002,n))
    return drops(p,np.zeros_like(p),r+.00001,0.)


def spray(t,z):
    rng = np.random.default_rng(7513)
    # Pad to a fixed count after culling beads that have entered the bay.
    water = airborne(t,rng,14800)
    veil = airborne(t,rng,17400,True)
    def pad(a,n):
        padded = np.zeros((n,7),'f')
        padded[:len(a)] = a
        padded[len(a):,:3] = (*IMPACT,-.30)
        return padded
    water,veil = pad(water,6800),pad(veil,8200)
    impact = splash(t,rng,2100)
    bubbles = foam(t,rng,z,4600)
    x,y = X-IMPACT[0],Y-IMPACT[1]
    a = x*SIDE[0]+y*SIDE[1]
    b = x*FORWARD[0]+y*FORWARD[1]
    r = np.hypot(a,(b-.046)*.80)
    mask = np.zeros_like(z)
    near = r<.29
    radius = r[near]
    noise = eddy(t-2.9*radius,31*a[near]+11*b[near],2.2)
    mask[near] = ss(.231,.068,radius-.069*noise)*(.69+.25*noise)
    return dict(core=core(t),lace=sheets(t),beads=water,mist=veil,kick=impact,
                air=bubbles,boil=(255*mask.clip(0,1)).astype('u1'))
