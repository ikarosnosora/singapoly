"""Closed, object-space food surfaces. Measurements in cm below a 1/24 root."""
from math import tau
import numpy as np
from numpy import sin, cos, pi, exp
from mathutils import Euler
from fx import food as F
from models.monitor import unit, xyz, smooth, spline, mix, tint
from models.peacock import _ramp as ramp
import kit as K


def base(name):
    o=F.root(name)
    o.scale=(1/24,)*3
    return o


def pose(o, centre, rotation=(0,0,0)):
    o.location=centre
    o.rotation_euler=rotation
    return o


def batch(parent, name, mat, data, n=9, rings=5, power=1, bend=0):
    if not data:
        return
    centres,sizes,angles=zip(*data)
    return F.ellipses(name,parent,mat,centres,sizes,[Euler(a).to_matrix() for a in angles],
                      n,rings,power,bend)


def spice(name, colors, freq=3, bump=.07, rough=.32, coat=.33, sss=.08, stretch=(1,1,1), **kw):
    stops=list(zip(np.linspace(.26,.74,len(colors)),colors))
    m=F.finish(name,colors[len(colors)//2],rough,coat,sss,**kw)
    return F.mottled(m,stops,freq,stretch,grain=(bump,.035) if bump else None)


def painted(o, col, strength=.84):
    """Blend a sculpt's colour field with the fine object-space grain."""
    m=o.data.materials[0]
    nt=m.node_tree
    a=o.data.color_attributes.new('Pigment','FLOAT_COLOR','POINT')
    c=np.ones((len(o.data.vertices),4),'f')
    c[:,:3]=col.reshape(-1,3)
    a.data.foreach_set('color',c.ravel())
    if nt.nodes.get('Pigment'):
        return o
    v=nt.nodes.new('ShaderNodeVertexColor')
    v.name=v.layer_name='Pigment'
    s=nt.nodes.new('ShaderNodeMixRGB')
    s.blend_type='MULTIPLY'
    s.inputs[0].default_value=strength
    b=nt.nodes['Principled BSDF'].inputs['Base Color']
    L=nt.links.new
    L(v.outputs[0],s.inputs[1])
    L(b.links[0].from_socket,s.inputs[2])
    L(s.outputs[0],b)
    return o


def spow(x,p):
    return np.sign(x)*np.abs(x)**p


def surface(parent,name,p,m,col=None):
    """A closed sweep, including UV seam and separate end-cap charts."""
    rows,n=p.shape[:2]
    o=F.grid(name,parent,p,m,True)
    me=o.data
    u=me.uv_layers.new()
    j,i=np.mgrid[:rows-1,:n]
    uv=np.empty((len(me.loops),2),'f')
    for k,(x,y) in enumerate(((0,0),(1,0),(1,1),(0,1))):
        uv[k:-2*n:4,0]=.003+.994*(i.ravel()+x)/n
        uv[k:-2*n:4,1]=.003+.832*(j.ravel()+y)/(rows-1)
    a=tau*np.arange(n)/n
    for k in range(2):
        uv[len(uv)-2*n+k*n:len(uv)-n+k*n]=np.c_[.1+.18*k+.075*cos(a),.919+.075*sin(a)][::2*k-1]
    u.data.foreach_set('uv',uv.ravel())
    return painted(o,col) if col is not None else o


def sweep(path,w,h=None,n=12,ref=(0,0,1),power=1):
    path=np.asarray(path)
    t=unit(np.gradient(path,axis=0))
    side=unit(np.cross(ref,t))
    up=np.cross(t,side)
    a=np.arange(n)[None,:,None]*tau/n
    q=spow(cos(a),power)*np.asarray(w).reshape(-1,1,1)*side[:,None,:]
    q+=spow(sin(a),power)*np.asarray(w if h is None else h).reshape(-1,1,1)*up[:,None,:]
    return path[:,None,:]+q


def tube(parent,name,mat,path,w,h=None,n=12,**kw):
    return surface(parent,name,sweep(path,w,h,n,**kw),mat)


def pillow(radii,power=.55,n=44,rows=25):
    a=np.arange(n)[None,:]*tau/n
    u=np.linspace(-1.566,1.566,rows)[:,None]
    return spow(xyz(cos(u)*cos(a),cos(u)*sin(a),sin(u)),power)*radii


def wrinkle(p,phase,amount=.05,freq=5):
    x,y,z=(p*freq).T
    return p+amount*xyz(sin(y+phase+cos(z))*cos(x*1.2),
                        cos(z+phase+sin(x))*sin(y*1.34),sin(x+phase+cos(y))*cos(z*1.17)).transpose(1,0,2)


def beads(parent,rng,m,z,r,count,name,scale=1):
    data=[]
    for i in range(count):
        a=rng.uniform(0,tau)
        b=rng.uniform(.01,.13)**1.4*scale
        d=rng.uniform(.01,r*r)**.5-b
        data.append(((d*cos(a),d*sin(a),z), (b,b*rng.uniform(.6,1),b*.3),(0,0,a)))
    return batch(parent,name,m,data,7,4)


def uv_finish(parent):
    # Closed kit primitives and disconnected seeds have no authored UV.
    # Use independent per-face patches for baking these tiny surfaces.
    for o in parent.children_recursive:
        if o.type!='MESH' or o.data.uv_layers:
            continue
        me=o.data
        count=len(me.polygons)
        m=int(np.ceil(count**.5))
        start=np.empty(count,np.int32)
        me.polygons.foreach_get('loop_start',start)
        size=np.diff(np.r_[start,len(me.loops)])
        j=np.repeat(np.arange(count),size)
        a=tau*(np.arange(len(j))-start[j])/size[j]
        uv=np.c_[j%m+.5+.45*cos(a),j//m+.5+.45*sin(a)]/m
        me.uv_layers.new().data.foreach_set('uv',uv.astype('f').ravel())
    return parent

def garnish_bed(parent,prefixes,level):
    """Local height of the exposed food, before the garnish goes on."""
    import bpy
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    v,f=[],[]
    inverse=parent.matrix_world.inverted()
    for o in parent.children_recursive:
        if o.type!='MESH' or not o.name.startswith(prefixes):
            continue
        p=inverse @ o.matrix_world
        n=len(v)
        v.extend(p @ x.co for x in o.data.vertices)
        f.extend(tuple(n+i for i in poly.vertices) for poly in o.data.polygons)
    tree=BVHTree.FromPolygons(v,f)
    def highest(x,y):
        hit=tree.ray_cast((x,y,60),(0,0,-1))[0]
        return max(level,hit.z) if hit else level
    return highest


def sponge(p,rng,count,depth,width):
    """Pit the skin along its normal. Darken the walls where oil collects."""
    rows,n=p.shape[:2]

    normal=unit(np.cross(np.roll(p,-1,axis=1)-np.roll(p,1,axis=1),np.gradient(p,axis=0)))
    field=np.zeros((rows,n))
    for _ in range(count):
        r=rng.uniform(.44,1.43)
        x,y=rng.integers(2,rows-2),rng.integers(n)
        for k in range(-2,3):
            for l in range(-2,3):
                h=exp(-(k*k+l*l)/(r*r*width))
                field[x+k,(y+l)%n]+=h*r
    return p-normal*(field*depth)[...,None],np.clip(field,0,1)

