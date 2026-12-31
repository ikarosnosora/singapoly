"""Shared sculpting and groom tools for the reserve mammals. No simulations.
Parts face +X. A joint is an Empty, with the pivot in the parent space.
"""
from math import pi, tau, sin, cos, atan2, hypot
import numpy as np
import bpy
import kit as K
from mathutils import Vector as V

ZERO = (0,0,0)
SIDES = (-1,1)


def ramp(x,a,b):
    u = max(0,min(1,(x-a)/(b-a)))
    return u*u*(3-2*u)


def place(o,parent,loc=ZERO,rot=ZERO,scale=1):
    o.parent = parent
    return K.at(o,loc,rot,scale)


def joint(parent,name,loc=ZERO):
    o = K.link(bpy.data.objects.new(name,None))
    o.empty_display_size = .045
    return place(o,parent,loc)


def clone(root):
    parts = {o:K.link(o.copy()) for o in [root,*root.children_recursive]}
    for old,new in parts.items():
        new.parent = parts.get(old.parent,old.parent)
    return parts


def mat(tag,c,rough=.51,**kw):
    return K.mat('Mandai | '+tag,c,rough=rough,**dict(dict(ao=0),**kw))


def oval(parent,name,m,xyz,radii,rot=ZERO,sub=3):
    return place(K.blob(1,m,rough=0,sub=sub,squash=radii,name=name),parent,xyz,rot)


def stroke(parent,name,m,points,r,loop=False):
    o = K.tube(points,r if isinstance(r,(int,float)) else 1,m,cyclic=loop,name=name)
    if not isinstance(r,(int,float)):
        for p,rad in zip(o.data.splines[0].points,r):
            p.radius = rad
    o.parent = parent
    return o


def sculpt(parent,name,m,rings,axis='X',steps=4,seg=36,warp=None):
    """Catmull-Rom fairing of sections (station, breadth, depth, elevation, side).
    In a vertical section breadth is still Y, depth is X.
    """
    Q = np.array([(*p,*([0.]*(5-len(p)))) for p in rings],float)
    Q = np.vstack((2*Q[0]-Q[1],Q,2*Q[-1]-Q[-2]))
    R = []
    for j in range((len(rings)-1)*steps+1):
        i = min(j//steps,len(rings)-2)
        t = j/steps-i
        a,b,c,d = Q[i:i+4]
        x,w,h,z,y = b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(-a+3*b-3*c+d)))
        row = []
        for k in range(seg):
            angle = tau*k/seg
            Y,Z = y+max(.0001,w)*cos(angle),z+max(.0001,h)*sin(angle)
            p = (x,Y,Z) if axis=='X' else (Z,Y,x)
            row.append(warp(*p) if warp else p)
        R.append(row)
    obj = K.loft(R,m,name=name,sm=180)
    obj.parent = parent
    return obj


def eye(parent,xyz,r,side,angle=.55,colour='#422314',lid='#352123'):
    """Side-facing cornea and inset iris, small limbal ring. Angle from +X."""
    e = joint(parent,'Cornea pivot',xyz)
    e.rotation_euler.z = angle*side
    oval(e,'Canthus',mat('lid',lid,.42),(-.24*r,0,0),(.94*r,1.19*r,1.13*r))
    oval(e,'Globe',mat('limbus','#140F13',.14,coat=.8),ZERO,(r,r,r))
    oval(e,'Iris',mat('iris',colour,.22,coat=.7),(.59*r,0,0),(.46*r,.8*r,.8*r))
    oval(e,'Pupil',mat('pupil','#0E0A0C',.105,coat=.9),(.795*r,0,.045*r),(.32*r,.63*r,.65*r))
    return e


def beam(o,a,b):
    """Seat a revolute link built from 0 to 1 on its local +Z axis."""
    d = V(b)-V(a)
    o.location = a
    o.rotation_euler = (0,atan2(d.x,d.z),0) if abs(d.y)<1e-6 else d.to_track_quat('Z','Y').to_euler()
    o.scale.z = d.length


def leg(parent,m,r,name='Hock'):
    return sculpt(parent,name,m,[
        (-.14,.05*r,.06*r),(-.09,.71*r,.74*r),(.12,r,1.04*r),
        (.54,.90*r,.89*r),(.92,.69*r,.72*r),(1.04,.57*r,.59*r),(1.11,.1*r,.13*r)
    ],axis='Z',seg=16,steps=2)


def _unit(a):
    return a/np.maximum(1e-8,np.linalg.norm(a,axis=-1,keepdims=True))


def _floats(a):
    return np.asarray(a,dtype='f',order='C').ravel()


def paint(obj,palette,selector):
    """Same continuous colour map on the undercoat and the fibres."""
    m = obj.data.materials[0]
    if not m.get('dyed'):
        n,l = m.node_tree.nodes,m.node_tree.links
        att = n.new('ShaderNodeAttribute')
        att.attribute_name = 'coat_rgb'
        l.new(att.outputs['Color'],n['Principled BSDF'].inputs['Base Color'])
        m['dyed'] = True
    def dye(geo,p):
        idx = np.clip(selector(*p.T),0,len(palette)-1)
        col = np.column_stack([np.interp(idx,np.arange(len(palette)),channel)
                               for channel in np.array([K.lin(c) for c in palette]).T])
        attr = geo.attributes.new('coat_rgb','FLOAT_COLOR','POINT')
        attr.data.foreach_set('color',_floats(np.column_stack([col,np.ones(len(col))])))
    dye(obj.data,np.array([v.co[:] for v in obj.data.vertices]))
    return dye


def comb(obj,count,length,radius,direction,seed=41,lock=4,spread=.18,
         lift=.32,curl=.05,drop=.10,mask=None,dye=None,material=None):
    """Draw fixed, tapered locks in object space. Scatter by area, not UV.
    Each small bunch shares a bend and tip. No frame-varying seeds or children.
    """
    me = obj.data
    me.calc_loop_triangles()
    surf = np.array([t.vertices[:] for t in me.loop_triangles])
    pos = np.array([v.co[:] for v in me.vertices])
    norm = np.array([v.normal[:] for v in me.vertices])
    a,b,c = pos[surf].transpose(1,0,2)
    area = np.linalg.norm(np.cross(b-a,c-a),axis=1)
    rng = np.random.default_rng(seed)
    ids = surf[rng.choice(len(area),count,p=area/area.sum())]
    u = np.sqrt(rng.random((count,1)))
    v = u*rng.random((count,1))
    weights = np.hstack([1-u,u-v,v])
    def sample(arr):
        return (arr[ids]*weights[:,:,None]).sum(1)
    p,n = sample(pos),_unit(sample(norm))
    if mask:
        keep = mask(*p.T)
        p,n = p[keep],n[keep]
    count = len(p)
    if count==0:
        return
    d = np.array(direction(p,n) if callable(direction) else direction)
    d = d + rng.normal(0,.09,p.shape)
    tangent = _unit(d-(n*d).sum(1,keepdims=True)*n)
    side = np.cross(tangent,n)
    L = length(p) if callable(length) else length
    L = np.reshape(L,(-1,1))*rng.uniform(.66,1.22,(count,1))
    def repeat(a):
        return np.repeat(a,lock,axis=0)
    bend = repeat(side*L*rng.normal(0,curl,(count,1)))
    p,n,tangent,side,L = map(repeat,(p,n,tangent,side,L))
    offset = (side*rng.normal(0,spread,L.shape) + tangent*rng.normal(0,spread*.55,L.shape))*L
    L = L*rng.uniform(.84,1.12,L.shape)
    points = []
    for t in [0,.28,.65,1]:
        points.append(p+offset*(1-.92*t)+L*(tangent*t+n*(lift*t*(1.65-.72*t))
                      -np.array([0.,0.,drop*t*t]))+bend*sin(pi*t)-n*radius*.92)
    geo = bpy.data.hair_curves.new('Groom | '+obj.name)
    geo.add_curves([4]*len(L))
    geo.attributes['position'].data.foreach_set('vector',_floats(np.stack(points,axis=1)))
    rad = geo.attributes.get('radius') or geo.attributes.new('radius','FLOAT','POINT')
    rad.data.foreach_set('value',_floats(rng.uniform(.75,1.2,L.shape)*radius*np.array([1,.90,.59,.06])))
    geo.materials.append(material or me.materials[0])
    if dye:
        dye(geo,np.repeat(p,4,axis=0))
    return place(K.link(bpy.data.objects.new(geo.name,geo)),obj)
