"""Seekable Merlion Park fountain. Board units, surface of Marina Bay at z=0.

water = build() links the effect once. Call update(water, seconds) before
each shot. All vertex motion is evaluated in local coordinates, so the water
can share a transform with the statue. The 3-second loop has no simulation
cache, RNG state or dependencies on the order in which frames are rendered.
"""
import bpy
import numpy as np
import kit as K

PERIOD = 3.
ORIGIN = np.array([0., -.281, 2.-226*.00162])
REACH = 2.05
LANDING = np.array([0., ORIGIN[1]-REACH, 0.])
TAU = np.pi*2
cos, sin = np.cos, np.sin


def _vec(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)


def _angle(n):
    return TAU*np.arange(n)[None,None,:]/n


def _path(u):
    # Zero crosswind. Launch pitched down by about three degrees.
    sag = ORIGIN[2]-.106
    return ORIGIN+_vec(0,-u*REACH,-u*(.106+u*sag))


def _axis(u):
    slope = (.106+2*(ORIGIN[2]-.106)*u)/REACH
    return _vec(0,-slope,1)/np.sqrt(1+slope*slope)[...,None]


def _radius(u):
    return .016+.020*u+.013*u*u


def _stream(time, foam):
    """Turbulence advects at the same speed as the airborne droplets."""
    u = np.linspace(0,1.018,168 if foam else 204)[None,:,None]
    v = TAU*(u-5*time)
    a = _angle(10 if foam else 32)
    B = _axis(u)
    center = _path(u)
    if not foam:
        r = _radius(u)*(1+(.025+.096*u)*(sin(4*a-9*v)+.55*cos(7*a+16*v)+.37*sin(3*a+34*v)))
        return center + _vec(r*cos(a),0,0) + B*(r*sin(a))[...,None]
    j = np.arange(9)[:,None,None]
    alpha = j*TAU/9 + .31*sin(3*v+j*4.1)+.08*cos(7*v-j)+1.7*u
    offset = _radius(u)*(.58+.52*u+.15*sin(v*8+j*2)+.075*cos(v*13+j))
    r = (.003+.0038*u+.002*u*u)*(.94+.39*sin(11*v+j)+.19*sin(19*v-1.5*j))
    return center+_vec(cos(alpha)*offset+r*cos(a),0,0)+B*(sin(alpha)*offset+r*sin(a))[...,None]


def _drop_cloud(time, spray, foam):
    """Closed elongated drops follow local velocity. Wet spray follows
    shorter ballistic arcs from under the splash to below the waterline."""
    rng = np.random.default_rng(9821+int(spray)*77+int(foam))
    count = (186 if foam else 121) if spray else (229 if foam else 149)
    def rnd():
        return rng.random((count,1,1))
    a = _angle(8)
    b = np.linspace(-1.42,1.42,7)[None,:,None]
    theta = rnd()*TAU
    if spray:
        cycles = np.floor(7+5*rnd())
        q = (rnd()+cycles*time)%1.
        distance = .086+.225*rnd()
        zmax = 9.81*(PERIOD/cycles)**2/8
        z = 4*zmax*q*(1-q)-.015
        rho = (.014+distance*q)*(.80+.2*sin(theta*3))
        center = LANDING+_vec(rho*cos(theta),rho*sin(theta)-.068*q,z)
        velocity = _vec(distance*cos(theta),distance*sin(theta)-.068,4*zmax*(1-2*q))
        radius = (.002+.008*rnd()**2)*(.05+.95*sin(q*np.pi)**.4)
        elongation = 1.05+.7*rnd()
    else:
        q = (rnd()+time*5)%1.
        u = .065+.966*q
        offset = (.009+u*(.024+.092*rnd()**1.6))*(.52+.48*q)
        center = _path(u)+_vec(offset*cos(theta),0,0)+_axis(u)*(offset*sin(theta))[...,None]
        velocity = _vec(0,-REACH,-.106-2*u*(ORIGIN[2]-.106))
        radius = (.0019+.0068*rnd()**2)*(.28+.86*u)*np.minimum(1,q*6+.001)*np.minimum(1,(1-q)*24+.001)
        elongation = 1.8+2.8*rnd()
    def unit(v):
        return v/np.linalg.norm(v,axis=-1,keepdims=True)
    V = unit(velocity)
    A = unit(np.cross(V,[1.,0.,0.]))
    B = np.cross(V,A)
    return center+radius[...,None]*((cos(b)*cos(a))[...,None]*A+(cos(b)*sin(a))[...,None]*B+
                                     (elongation*sin(b))[...,None]*V)


def _impact(time,foam):
    # A flared crown, rolled over on itself, with white water along the rim.
    a = _angle(144)
    phase = TAU*time
    height = .061+.025*sin(7*a-8*phase)+.016*sin(13*a+11*phase)+.009*cos(23*a-9*phase)
    if foam:
        b = _angle(10).transpose(0,2,1)
        rho = .126+height*.55+.011*cos(b)
        z = height+.009*sin(b)
    else:
        rho = np.array([.026,.042,.064,.083,.105,.118,.127,.133,.130,.119,.110,.104,.091,.060])[:,None]
        lift = np.array([0,.36,.55,.78,.93,.98,1,.96,.88,.79,.65,.46,.19,0])[:,None]
        z = (height+.015)*lift-.015
        rho = rho+.55*height*lift**2
    v = LANDING+_vec(rho*cos(a),rho*sin(a)-.034,z)
    return v if foam else v[:,::-1]


def _ripples(time):
    a,b = _angle(128),_angle(8).transpose(0,2,1)
    u = ((np.arange(3)[:,None,None]+time*9)/3)%1
    w = .002+.007*(1-u)
    r = .129+.303*u+w*cos(b)+.006*sin(a*4+u*TAU)
    return LANDING+_vec(r*cos(a),r*sin(a)-.038,w*sin(b)-.011*(1-sin(np.pi*u)**.44))


def _geometry(t):
    time = (float(t)%PERIOD)/PERIOD
    for foam in (False,True):
        yield 'plume',foam,False,_stream(time,foam)
        yield 'mist',foam,False,_drop_cloud(time,False,foam)
        yield 'splash',foam,False,_drop_cloud(time,True,foam)
        yield 'crown',foam,True,_impact(time,foam)
    yield 'ripples',False,True,_ripples(time)


def _link(name, coords, material, loop):
    n,u,v,_ = coords.shape
    i = np.arange(n*u*v).reshape(n,u,v)
    j = np.roll(i,-1,axis=2)
    quads = np.stack((i,j,np.roll(j,-1,axis=1),np.roll(i,-1,axis=1)),axis=-1)
    if loop:
        faces = quads.reshape(-1,4).tolist()
    else:
        faces = quads[:,:-1].reshape(-1,4).tolist()+i[:,0,::-1].tolist()+i[:,-1].tolist()
    me = bpy.data.meshes.new(name)
    me.from_pydata(coords.reshape(-1,3).tolist(),[],faces)
    me.materials.append(material)
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    me.update()
    return K.link(bpy.data.objects.new(name,me))


def build(t=0.0):
    glass = K.mat('Merlion • fresh water','#CEF4F9',rough=.055,trans=1,ior=1.333,ao=0,coat=.12)
    froth = K.mat('Merlion • white water','#F1FBFF',rough=.29,trans=.21,ior=1.333,sss=.10,ao=0,
                  glow='#D2EFF9',glow_k=.13,night_glow=.13)
    return [_link('Merlion • '+name+(' foam' if foam else ''),v,froth if foam else glass,loop)
            for name,foam,loop,v in _geometry(t)]


def update(water,t):
    """Use the list returned by build, in order. No object churn per frame."""
    for obj,(_,_,_,v) in zip(water,_geometry(t),strict=True):
        obj.data.vertices.foreach_set('co', np.ascontiguousarray(v,dtype='f').ravel())
        obj.data.update()
    return water
