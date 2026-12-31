"""Small closed solids shared by the three dishes. Work in cm under a 1/24 root."""
import bpy
import numpy as np
from numpy import sin, cos, pi
from fx import food as F
from models.monitor import unit, xyz, mix, tint, smooth, bell
from models.peacock import _loft as loft, _ramp as ramp
import kit as K

TAU = 2*pi


def root(name):
    o = F.root(name)
    o.scale = (1/24,)*3
    o['cm_per_unit'] = 24
    return o


def moving(o, name):
    o['piece_part'] = name
    return F.tag(o, name)


def paint(material, attr='Glaze'):
    tree = material.node_tree
    if not tree.nodes.get(attr):
        v = tree.nodes.new('ShaderNodeVertexColor')
        v.layer_name = v.name = attr
        tree.links.new(v.outputs[0], tree.nodes['Principled BSDF'].inputs['Base Color'])
    return material


def solid(parent, name, v, faces, mat, dye=None, soft=True, uv=None):
    """Bulk mesh creation, including disconnected islands and end caps."""
    v = np.ascontiguousarray(v, 'f').reshape(-1,3)
    size = np.concatenate([np.full(len(a),a.shape[1],'i') for a in faces])
    ids = np.concatenate([a.ravel() for a in faces]).astype('i')
    m = bpy.data.meshes.new(name)
    m.vertices.add(len(v))
    m.vertices.foreach_set('co',v.ravel())
    m.loops.add(len(ids))
    m.loops.foreach_set('vertex_index',ids)
    m.polygons.add(len(size))
    m.polygons.foreach_set('loop_start',np.cumsum(size, dtype='i')-size)
    if soft:
        m.polygons.foreach_set('use_smooth',np.ones(len(size),bool))
    m.update(calc_edges=True)
    if dye is not None:
        ca=m.color_attributes.new(name='Glaze',type='FLOAT_COLOR',domain='POINT')
        c=np.ones((len(v),4),'f')
        c[:,:3]=dye.reshape(-1,3)
        ca.data.foreach_set('color',c.ravel())
    if uv is not None:
        m.uv_layers.new(name='UVMap').data.foreach_set('uv',np.ascontiguousarray(uv,'f').ravel())
    m.materials.append(mat)
    return F.place(K.link(bpy.data.objects.new(name,m)),parent)


def tube(parent,name,p,mat,dye=None,soft=True):
    """Stacked rings. One rectangular UV island and two cap discs per solid."""
    p=np.asarray(p)
    rows,n=p.shape[-3:-1]
    ids=np.arange(p.size//3,dtype='i').reshape(-1,rows,n)
    a=ids[:,:-1]
    b=np.roll(a,-1,axis=2)
    f=np.stack([a,b,b+n,a+n],-1).reshape(-1,4)
    k=len(ids)
    cols=int(np.ceil(np.sqrt(k)))
    boxes=np.c_[np.arange(k)%cols,np.arange(k)//cols]
    i,j=np.mgrid[:rows-1,:n]
    side=np.stack([j/n,i/(rows-1)],-1)[:,:,None]+np.array([(0,0),(1/n,0),(1/n,1/(rows-1)),(0,1/(rows-1))])
    side=side.reshape(-1,2)*[.96,.7]+[.02,.02]
    u=np.arange(n)*TAU/n
    cap=np.stack([cos(u),sin(u)],-1)*.12
    uv=np.concatenate([((boxes[:,None]+q)/cols).reshape(-1,2)
                       for q in (side, cap[::-1]+[.25,.86],cap+[.75,.86])])
    return solid(parent,name,p,[f,ids[:,0,::-1],ids[:,-1]],mat,dye,soft,uv)


def face_uv(o):
    """Small lathed utensils and chips. Each polygon gets its own atlas cell."""
    me=o.data
    if me.uv_layers:
        return
    n=len(me.polygons)
    side=np.ceil(np.sqrt(n))
    start=np.empty(n,'i')
    me.polygons.foreach_get('loop_start',start)
    count=np.diff(np.r_[start,len(me.loops)])
    idx=np.repeat(np.arange(n),count)
    angle=(np.arange(len(idx))-start[idx])*TAU/count[idx]
    uv=np.c_[idx%side+.5+.46*cos(angle),idx//side+.5+.46*sin(angle)]/side
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.ascontiguousarray(uv,'f').ravel())


def finish(o):
    for item in o.children_recursive:
        if item.type=='MESH':
            face_uv(item)
    return o


def fractal(x,y,z,f=1,seed=31,octaves=4):
    """Band-limited irregularity on a surface, continuous across the seam."""
    rng=np.random.default_rng(seed)
    x,y,z=np.broadcast_arrays(x,y,z)
    val=0
    for k in range(octaves):
        a,b,c=unit(rng.normal(size=(3,3)))*f*2**k
        pa,pb,pc=rng.uniform(-pi,pi,3)
        val=val+(.57**k)*(sin(a[0]*x+a[1]*y+a[2]*z+pa)
            *cos(b[0]*x+b[1]*y+b[2]*z+pb)*sin(c[0]*x+c[1]*y+c[2]*z+pc))
    return val


def matrix(angles):
    from mathutils import Euler
    return np.array([np.array(Euler(tuple(a)).to_matrix()) for a in angles])


def shavings(parent,name,pos,size,mat,rng,color,rough=.31):
    """Unequal, thin chipped prisms with two broken faces. No billboards."""
    k=len(pos)
    a=np.arange(5)*TAU/5
    q=np.r_[np.c_[cos(a),sin(a),np.zeros(5)],[[0,0,1],[0,0,-1]]]
    v=q+rng.uniform(-rough,rough,(k,7,3))
    d=unit(rng.normal(size=(k,3)))
    e=unit(np.cross(rng.normal(size=(k,3)),d))
    v=v*np.asarray(size)[:,None,:]@np.stack([d,e,np.cross(d,e)],1)+pos[:,None,:]
    i=np.arange(5)
    faces=np.r_[np.c_[i,(i+1)%5,i*0+5],np.c_[(i+1)%5,i,i*0+6]]
    faces=(faces[None]+np.arange(k)[:,None,None]*7).reshape(-1,3)
    return solid(parent,name,v,[faces],mat,np.repeat(color,7,axis=0),False)
