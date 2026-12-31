"""Closed lofts for the three swimmers. Coordinates in thousandths of a tile unit.
All pigmentation, morph targets and UVs live on the mesh. No scene dependencies.
"""
from time import perf_counter
import numpy as np
from numpy import sin, cos, pi
from models import monitor as M, peacock as P, pieces
from models.monitor import xyz, unit
import kit as K

X, Y, Z = np.eye(3)
tau = 2*pi


def pivot(parent, label, p=(0,0,0)):
    o = pieces.node(label, parent, np.asarray(p)*.001)
    o['piece_part'] = label
    return o


def finish(root, start):
    parts = [o for o in root.children_recursive if o.type=='MESH']
    root['triangles'] = sum(len(o.data.loops)-2*len(o.data.polygons) for o in parts)
    root['build_seconds'] = perf_counter()-start
    print('FRAME', root.name, root['triangles'], 'triangles, build %.3fs'%root['build_seconds'],flush=True)
    return root


def pigment(name, rough=.48, spec=.32, emission=0., grain=0., **options):
    m = K.mat(name, '#aaaaaa', rough=rough, spec=spec, ao=0, bump=grain, bump_scale=650, **options)
    n,l = m.node_tree.nodes,m.node_tree.links
    if n.get('Chromatophores'):
        return m
    I = n['Principled BSDF'].inputs
    dye = n.new('ShaderNodeVertexColor')
    dye.name = 'Chromatophores'
    dye.layer_name = 'Scutes'
    l.new(dye.outputs[0],I['Base Color'])
    if emission:
        l.new(dye.outputs[0],I['Emission Color'])
        I['Emission Strength'].default_value = emission
    if grain:
        next(q for q in n if q.type=='BUMP').inputs['Distance'].default_value = .00068
    I['Subsurface Scale'].default_value = .002
    return m


def loft(parent, name, p, mat, dye=None, joint=(0,0,0)):
    """p[..., station, angle, xyz]. Pack each shell in its own UV strip,
    cut down the meridian. Two small circular charts per strip cap the poles."""
    p = p-joint
    h,w = p.shape[-3:-1]
    q = p.reshape(-1,h,w,3)
    N = len(q)
    idx = np.arange(p.size//3,dtype='i').reshape(N,h,w)
    nxt = np.roll(idx,-1,2)
    side = np.stack((idx[:,:-1],nxt[:,:-1],nxt[:,1:],idx[:,1:]),-1)
    caps = np.stack((idx[:,0,::-1],idx[:,-1]),1)
    # Mirrored anatomy and inside-out profiles need opposite winding.
    c = q-q.mean((1,2),keepdims=True)
    a,b = c[:,:-1],c[:,1:]
    d,e = np.roll(a,-1,2),np.roll(b,-1,2)
    vol = (a*np.cross(d,e)+a*np.cross(e,b)).sum((1,2,3))
    for s,j in [(-1,0),(1,-1)]:
        v = c[:,j]
        vol += s*(v.mean(1)*np.cross(v,np.roll(v,-1,1)).sum(1)).sum(1)
    flip = vol<0
    side[flip] = side[flip,...,::-1]
    caps[flip] = caps[flip,...,::-1]
    faces = [side.reshape(-1,4),caps.reshape(-1,w)]
    o = M.mesh(parent,name,p,faces,mat,None if dye is None else np.broadcast_to(dye,p.shape))
    o.name = o.data.name = name
    o['piece_part'] = name
    o.location = np.asarray(joint)*.001
    uv = np.empty((len(o.data.loops),2),'f')
    u = (side%w)/w
    u[:,:,-1] = np.where(u[:,:,-1]==0,1,u[:,:,-1])
    uv[:side.size,0] = (.005+.888*u).ravel()
    uv[:side.size,1] = ((side//(h*w)+.005+.99*(side//w%h)/(h-1))/N).ravel()
    t = (caps%w)*tau/w
    uv[side.size:,0] = (.947+.047*cos(t)).ravel()
    uv[side.size:,1] = ((caps//(h*w)+.25+.5*(caps//w%h>0)+.22*sin(t))/N).ravel()
    o.data.uv_layers.new(name='Mantle').data.foreach_set('uv',uv.ravel())
    return o


def pipe(path, r, sides=8, ref=X, height=None):
    t = unit(np.gradient(path,axis=-2))
    x = unit(np.cross(t,ref))
    y = np.cross(t,x)
    a = np.arange(sides)[:,None]*tau/sides
    return (path[...,None,:]+np.asarray(r)[...,None,None]*cos(a)*x[...,None,:]
            +np.asarray(r if height is None else height)[...,None,None]*sin(a)*y[...,None,:])


def shapes(o, poses):
    joint = np.array(o.location)*1000
    for label,p in poses:
        M.key(o,label,p-joint)
    return o


def tracked(S,root):
    S.track(root,*[o for o in root.children_recursive if o.type=='EMPTY' or 'phase' in o or o.data.shape_keys])
    return root


def kelp(S,centre,scale,seed,round_window=False):
    """Anchored holdfasts, wavering stipes and translucent crimped blades.
    Leave an open diagonal channel between the fronds."""
    rng = np.random.default_rng(seed)
    centres,leaves,colors,bladders = [],[],[],[]
    for i,(cx,cy,height) in enumerate([
           (-.36,-.18,.74),(-.31,.18,.91),(-.20,.27,.72),(-.07,.44,1.0),
           (.24,.35,.92),(.33,.14,.81),(.37,-.19,.71),(.11,.29,.46),
           (.01,.27,.26),(-.24,-.15,.24),(.28,-.29,.29)]):
        phase = rng.uniform(-pi,pi)
        def stem(t):
            return xyz(cx+.053*sin(6*t+phase)+.032*t,cy+.047*cos(9*t+phase),-.448+t*height)
        centres.append(stem(np.linspace(0,1,31)))
        for j in range(9):
            s = .18+j*.089+rng.uniform(-.027,.027)
            p = stem(s)
            v = np.linspace(0,1,42)[:,None]
            a = j*2.4+i+phase
            w = .011+rng.random()*.023
            t = np.arange(10)*tau/10
            length = rng.uniform(.112,.23)
            wave = a+.52*sin(v*5+phase)+.32*v
            tangent = xyz(cos(wave),sin(wave),0)
            above = xyz(-sin(wave),cos(wave),0)
            blade = p+tangent*(length*v*(1.02-.57*v))[...,None]+Z*(length*(v*.47+.43*v*v))[...,None]
            roll = v*2.3+2.6*i+phase
            lateral = above*cos(roll)[...,None]+Z*sin(roll)[...,None]
            normal = above*sin(roll)[...,None]-Z*cos(roll)[...,None]
            width = w*(.016+sin(pi*v)**.68)*(1+.13*sin(v*37+phase))
            corrugation = (.0014*sin(t)+.0031*cos(t)**2*sin(47*v+i)+.005*cos(t)**2)
            blade = blade+lateral*(width*cos(t))[...,None]+normal*corrugation[...,None]
            leaves.append(blade)
            bladders.append(p)
            color = P._ramp(rng.random(),(0,'#344221'),(.29,'#62632b'),(.7,'#a29434'),(1,'#c78928'))
            colors.append(M.mix(color,M.tint('#c8aa46'),.44*abs(cos(t))**8+.21*v))
    stems = np.array(centres)
    nodes = np.asarray(bladders)
    f = np.linspace(-1.48,1.48,8)[:,None]
    a = np.arange(10)*tau/10
    air = nodes[:,None,None,:]+xyz(.007*cos(a)*cos(f),.007*sin(a)*cos(f),.011*sin(f))
    root = pivot(None,'Holdfast',np.asarray(centre)*1000)
    mats = [pigment('Olive blades',.48,.23,.014,.073,trans=.13,ior=1.18),
            K.mat('Kelp rope','#786425',rough=.57,ao=.2),
            K.mat('Pneumatocysts','#987a2d',rough=.38,ao=.4)]
    def fit(p):
        if not round_window:
            return p
        # Ease the fronds against the curved inside of the drum. Roots
        # end in the rebate. Apply the same map to all the matching joints.
        r = np.hypot(p[...,0],p[...,2])
        k = (np.minimum(345,r)+84*np.tanh(np.maximum(r-345,0)/84))/np.maximum(r,1.e-6)
        return xyz(p[...,0]*k,p[...,1],p[...,2]*k)
    for p,m,label,dye in [(np.array(leaves),mats[0],'Blades',np.array(colors)),
                          (pipe(stems,.0038,7),mats[1],'Stipes',None),
                          (air,mats[2],'Air bladders',None)]:
        p *= scale*1000
        o = loft(root,label,fit(p),m,dye)
        h = p[...,2]/(scale*1000)+.448
        bend = xyz(.044*h*sin(4*h+1.2),.028*h*cos(3*h-1.3),0)*scale*1000
        shapes(o,[('Current',fit(p+bend)),('Reflux',fit(p-bend))])
        S.track(o)
    def sway(t):
        for o in root.children:
            flow = sin(.97*t+.91)
            keys = o.data.shape_keys.key_blocks
            keys['Current'].value = max(flow,0)
            keys['Reflux'].value = max(-flow,0)
    return sway
