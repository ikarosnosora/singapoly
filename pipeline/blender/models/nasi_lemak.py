"""Nasi lemak. The ground pivot is the ring foot, 24 cm = one board unit.

Sculpt in cm under the pivot. The packed rice reuses jasmine's physical
settling cache. Seeded details are independent of the shot and the timeline.
"""
from math import tau, pi
from pathlib import Path

import bmesh
import bpy
import numpy as np
from numpy import sin, cos, exp, sqrt
import kit as K
from fx import food as F
from models import jasmine as J, chickenrice as CR, kayatoast as KT
from models.monitor import xyz, unit, smooth, spline
from models.peacock import _ramp, _loft

REVIEW = dict(views=((-8, 42),), night=False)
WELL = 1.34 * .44


def part(ob, name):
    ob['piece_part'] = name
    return F.tag(ob, name)


def varnish(name, color, *args, **kw):
    """Vertex pigments under a continuous, textured Principled glaze."""
    m = F.finish(name, color, *args, **kw)
    t = m.node_tree
    if not t.nodes.get('Pigment'):
        attr = t.nodes.new('ShaderNodeVertexColor')
        attr.name = attr.layer_name = 'Pigment'
        t.links.new(attr.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color'])
    return m


def mesh(parent, name, points, faces, mat, rgb=None):
    me = bpy.data.meshes.new(name)
    v = np.ascontiguousarray(points, 'f').reshape(-1, 3)
    idx = np.concatenate([f.ravel() for f in faces]).astype('i')
    counts = np.concatenate([np.full(len(f), f.shape[1], 'i') for f in faces])
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.ravel())
    me.loops.add(len(idx))
    me.loops.foreach_set('vertex_index', idx)
    me.polygons.add(len(counts))
    me.polygons.foreach_set('loop_start', np.cumsum(counts, dtype='i') - counts)
    me.polygons.foreach_set('use_smooth', np.ones(len(counts), bool))
    me.update(calc_edges=True)
    me.materials.append(mat)
    if rgb is not None:
        color = me.color_attributes.new('Pigment', 'FLOAT_COLOR', 'POINT')
        c = np.ones((len(v),4),'f')
        c[:,:3] = np.broadcast_to(rgb, points.shape).reshape(-1,3)
        color.data.foreach_set('color', c.ravel())
    return F.place(K.link(bpy.data.objects.new(name, me)), parent)


def unwrap(o, u, v, island, count):
    """Each whole strip (or cap) gets an island with a gutter for mip levels."""
    cols = int(np.ceil(sqrt(count)))
    layer = o.data.uv_layers.new(name='Bake')
    uv = np.c_[.008+.984*u+island%cols,.008+.984*v+island//cols]/cols
    layer.data.foreach_set('uv',uv.astype('f').ravel())
    return o


def loft(parent, name, v, mat, rgb=None):
    """Batches of solid swept sections, including both end plates."""
    h,w = v.shape[-3:-1]
    ix = np.arange(v.size//3).reshape(-1,h,w)
    a,b = ix[:,:-1],ix[:,1:]
    quad = np.stack([a,np.roll(a,-1,2),np.roll(b,-1,2),b],-1)
    ob = mesh(parent,name,v,[quad.reshape(-1,4),ix[:,0,::-1],ix[:,-1]],mat,rgb)
    # One continuous surface between the two caps. Split only the final
    # meridian, which is shared in the mesh but distinct in the bake.
    i = quad.ravel()
    seam = (i%w==0) & np.isin(np.arange(len(i))%4,[1,2])
    ends = np.r_[ix[:,0,::-1].ravel(),ix[:,-1].ravel()]
    a = ends*tau/w
    u = np.r_[(i%w)/w+seam,.5+.47*cos(a)]
    v = np.r_[(i//w%h)/(h-1),.5+.47*sin(a)]
    islands = np.r_[i//(h*w),len(ix)+np.arange(len(ends))//w]
    return unwrap(ob,u,v,islands,3*len(ix))


def slab(parent,name,top,bottom,mat,rgb=None,wrap=False,mask=None):
    """Join the two skins around every exposed edge including pierced lace."""
    h,w = top.shape[:2]
    ids = np.arange(w*h).reshape(h,w)
    if wrap:
        ids = np.c_[ids,ids[:,0]]
    q = np.stack((ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]),-1)
    if mask is None:
        mask = np.ones(q.shape[:2],bool)
    sides = []
    for k,(dy,dx) in enumerate(((1,0),(0,-1),(-1,0),(0,1))):
        neighbor = np.roll(mask,(dy,dx),(0,1))
        if dy:
            neighbor[0 if dy>0 else -1] = False
        if dx and not wrap:
            neighbor[:,0 if dx>0 else -1] = False
        a,b = q[mask & ~neighbor][:,[k,(k+1)%4]].T
        sides.append(np.c_[b,a,a+w*h,b+w*h])
    f = np.vstack([q[mask],q[mask][:,::-1]+w*h,*sides])
    # The two intact faces use the original sheet coordinates. Unroll each
    # narrow edge separately, including the internal rims of the fried egg.
    i = f[:2*mask.sum()].ravel()
    seam = (i%w==0) & (np.max(i.reshape(-1,4)%w,axis=1).repeat(4)==w-1) & wrap
    u = .012+.976*((i%w)/(w if wrap else w-1)+seam)
    v = .02+.46*(i//w%h)/(h-1)+.5*(i//(h*w))
    edges = len(f)-2*mask.sum()
    strip = np.arange(edges)
    side_u = (strip[:,None]+np.array([.04,.96,.96,.04]))/edges
    side_v = np.broadcast_to([.49,.49,.51,.51],side_u.shape)
    uv = np.c_[np.r_[u,side_u.ravel()],np.r_[v,side_v.ravel()]]
    v = np.stack((top,bottom)).reshape(-1,3)
    c = None if rgb is None else np.broadcast_to(rgb,(2,h,w,3)).reshape(-1,3)
    if not mask.all():
        used,inv = np.unique(f,return_inverse=True)
        v,f = v[used],inv.reshape(-1,4)
        if c is not None:
            c = c[used]
    ob = mesh(parent,name,v,[f],mat,c)
    ob.data.uv_layers.new(name='Bake').data.foreach_set('uv',uv.astype('f').ravel())
    return ob


def uv_map(group):
    """Unfold each rice kernel individually, pack other surfaces by polygon.

    A separate island for the two caps avoids the pinch at each broken tip.
    Coordinates are local to each mesh, for the subsequent game bake.
    """
    for o in group.children_recursive:
        if o.type != 'MESH' or o.data.uv_layers:
            continue
        me = o.data
        count = len(me.polygons)
        ids = np.empty(len(me.loops),'i')
        me.loops.foreach_get('vertex_index',ids)
        if me.attributes.get('endosperm'):
            start = np.arange(len(ids)) % 448
            n = len(me.vertices)//110
            island = ids//110
            i = ids % 110
            along = (i//10)/10
            seam = (i%10==0) & ((start%4==1) | (start%4==2))
            angle = (i%10)/10+seam
            u = np.where(start<400, .03+along*.94, .26+.185*cos(i*tau/10)+.48*(i>=100))
            v = np.where(start<400, .02+angle*.65, .83+.14*sin(i*tau/10))
        else:
            starts = np.empty(count,'i')
            me.polygons.foreach_get('loop_start',starts)
            island = np.repeat(np.arange(count),np.diff(np.r_[starts,len(ids)]))
            n = count
            a = tau*(np.arange(len(ids))-starts[island])/np.diff(np.r_[starts,len(ids)])[island]+pi*.25
            u,v = .5+.46*cos(a),.5+.46*sin(a)
        unwrap(o,u,v,island,n)


def plate(name, color, depth=1.34, band=None):
    ob = part(F.root(name),name)
    ob.scale = (1/24,)*3
    m = F.finish(name+' • melamine',color,.244,.38,.08,.026,16,scatter=.025)
    F.plate(ob,name+' • rolled rim',12,m,depth,band)
    return ob


def leaf_height(x,y):
    r = np.hypot(x,y)
    dish = np.interp(r,[0,7.44,8.28,8.88,9.6,11.04,11.7],[.44,.44,.465,.51,.61,.92,1.])
    t = .89*x-.44*y
    return (1.34*dish+.063+.013*sin(4*t)+.019*cos(.83*y+1.2*x)
            +(.067+.113*sin(1.25*x+.71*y)**4)*smooth(8.3,11.2,r))


def banana(parent):
    # Lamina cut to the dish, with a few tears running in the vein direction.
    u,v = np.meshgrid(np.linspace(-1,1,365),np.linspace(-1,1,151))
    p = u*10.99
    q = v*10.72*sqrt(1-.9998*u*u)
    edge = smooth(.83,1,np.hypot(p,q)/10.8)
    q += edge*(.08*sin(4*p)+.036*cos(11*p)+.048*sin(p*2.2))
    for x0,depth in ((-6.3,1.05),(2.2,.68),(6.15,1.43),(-3.4,.31)):
        q += depth*exp(-((p-x0)/.056)**2)*smooth(-.65,-1,v)
    x,y = .9*p+.435*q,-.435*p+.9*q
    phase = p+.053*q+.013*q*q+.032*sin(p*1.72)
    ridge = (.5+.5*cos(phase*12.9))**6
    z = leaf_height(x,y)+.016*ridge+.011*sin(phase*5.1)+.129*edge**3*cos(p*1.3)**6
    green = .36+.086*sin(p*2.)+.074*cos(p*.86+q*.31)+.273*ridge+.06*cos(phase*26.1)
    color = _ramp(green,(0,'#143C18'),(.37,'#29631C'),(.74,'#609325'),(1,'#A7BE44'))
    mat = varnish('Pisang • wax bloom','#41822C',.367,.252,.18,.23,20,scatter=.012,coat_rough=.21)
    top = xyz(x,y,z)
    slab(parent,'Pisang • fluted banana leaf',top,top-[0,0,.045],mat,color)


def coconut(parent, study=False):
    rice = part(F.root('Nasi • coconut cream',parent,(-1.34,1.86,WELL+.066),-.43),'rice')
    rng = np.random.default_rng(486)
    data = np.fromfile(Path(J.__file__).with_suffix('.bin'),'<f4').reshape(-1,10)
    # Steam rounds out the shoulders. Keep the long axes of the packed grains
    # and let the creamy centre come up into the spaces among the top layers.
    P = data[:,:3]*.1
    P[:,2] *= 1.096-.118*(np.hypot(*P[:,:2].T)/4.61)**2
    d = data[:,9]*.1
    rot = J.frames(data[:,3:6],rng.uniform(0,tau,len(P)))
    m = F.finish('Santan • tender starch','#FFFCF2',.188,.92,.73,ior=1.38,
                 coat_rough=.096,scatter=.041,sss_tint=(1,.92,.78),trans=.082,var=.036,
                 glow='#FFF8E8',glow_k=.185)
    t = m.node_tree
    bs = t.nodes['Principled BSDF']
    local = t.nodes.new('ShaderNodeAttribute')
    local.attribute_name = 'endosperm'
    n = t.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 2.2
    t.links.new(local.outputs['Vector'],n.inputs[0])
    b = t.nodes.new('ShaderNodeBump')
    b.inputs['Distance'].default_value = .003
    b.inputs['Strength'].default_value = .20
    t.links.new(n.outputs[0],b.inputs['Height'])
    t.links.new(b.outputs[0],bs.inputs['Normal'])
    t.links.new(b.outputs[0],bs.inputs['Coat Normal'])
    through = t.nodes.new('ShaderNodeBsdfTranslucent')
    through.inputs[0].default_value = K.rgba('#FFF7E5')
    mix = t.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .166
    t.links.new(bs.outputs[0],mix.inputs[1])
    t.links.new(through.outputs[0],mix.inputs[2])
    # The thick pile diffuses secondary light rather than absorbing it at
    # the transmission limit. Keep the front-surface coat and end highlights.
    bounce = t.nodes.new('ShaderNodeBsdfDiffuse')
    bounce.inputs[0].default_value = K.rgba('#FFF7DD')
    indirect = t.nodes.new('ShaderNodeMixShader')
    t.links.new(t.nodes.new('ShaderNodeLightPath').outputs['Is Diffuse Ray'],indirect.inputs[0])
    t.links.new(mix.outputs[0],indirect.inputs[1])
    t.links.new(bounce.outputs[0],indirect.inputs[2])
    t.links.new(indirect.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    # Coconut milk swells the kernel across its short axis. Light crosses
    # the tips more easily than it does the dense, chalkier middle.
    if not study:
        split = t.nodes.new('ShaderNodeSeparateXYZ')
        t.links.new(local.outputs['Vector'],split.inputs[0])
        curve = t.nodes.new('ShaderNodeMath')
        curve.operation = 'MULTIPLY'
        for sock in curve.inputs[:2]:
            t.links.new(split.outputs[0],sock)
        for socket,low,high in ((bs.inputs['Transmission Weight'],.073,.256),
                                (mix.inputs[0],.134,.264)):
            ramp = t.nodes.new('ShaderNodeMapRange')
            ramp.inputs[3].default_value = low
            ramp.inputs[4].default_value = high
            t.links.new(curve.outputs[0],ramp.inputs[0])
            t.links.new(ramp.outputs[0],socket)
        bs.inputs['Subsurface Scale'].default_value = .035
        bs.inputs['Coat Roughness'].default_value = .119
    widths = data[:,7]*(.116 if study else .131)*(1+.062*sin(P[:,0]*4.73+P[:,1]*2.3)*cos(P[:,2]*3.68))
    lengths = data[:,6]*(.1 if study else .093)
    grains = J.kernels(rice,m,P,rot,lengths,widths,data[:,8],rng)
    grains['kernels'] = len(P)
    cream = F.finish('Santan • cream','#FFF7DE',.167,.53,.51,.18,16,scatter=.036,ior=1.36)
    h = np.linspace(0,1,83)
    r = (4.27 if study else 4.41)*np.cbrt(1-h**3)-.415*h
    z = (3.89 if study else 4.023)*h*(1.096-.118*(r/4.61)**2)
    F.place(K.lathe([(0,0),*zip(r[:-1],z[:-1]),(0,z[-1])],cream,96,name='Santan • steamed heart'),rice)
    ix = rng.choice(np.flatnonzero((d>-.28)&(d<-.075)&(P[:,2]>.31)),470 if study else 740,replace=False)
    F.ellipses('Santan • caught between grains',rice,cream,P[ix]+rot[ix,:,1]*.084,
               rng.uniform([.095,.06,.05],[.24,.096,.093],(len(ix),3)),rot[ix],n=8,rings=4)
    a = np.array([-1.05,-1.16,-1.19,-1.24,-1.63,-1.68,-1.74,-2.14,-2.34,-2.51,2.32,2.46])
    p = xyz(4.83*cos(a),4.83*sin(a),.003)
    p[2,1] -= .38
    p[5,1] -= .21
    axis = xyz(cos(a*4),sin(a*4),0)
    J.kernels(rice,m,p,J.frames(axis,a*3),rng.uniform(.44,.72,len(a)),
              rng.uniform(.088,.106,len(a)),np.zeros(len(a)),rng,True)
    return rice


def cucumber(parent):
    # Keep the hand-cut chambers and pips of the other hawker stall. Fan the
    # slices around the far shoulder, with each knife face leaning on the next.
    fan = F.root('Timun • six slices',parent)
    CR.cucumber(fan)
    for i,c in enumerate(fan.children):
        a = 3.44-.275*i
        x,y = -1.18+6.44*cos(a),1.42+6.44*sin(a)
        c.location = (x,y,leaf_height(x,y)+.30)
        c.rotation_euler = (.251,.035*cos(i),a-pi+.04*cos(i*3))
        c.scale = (1.34+.041*cos(i),1.035,1.)
        for o in c.children:
            if o.name.startswith('Cucumber • peel'):
                bm = bmesh.new()
                bm.from_mesh(o.data)
                edges = [e for e in bm.edges if e.is_boundary]
                bmesh.ops.bridge_loops(bm,edges=edges)
                bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
                bm.to_mesh(o.data)
                bm.free()
            elif o.name.startswith('Cucumber • water drops'):
                o.data.materials[0] = F.finish('Timun • juice','#E4FABB',.077,.62,.14,trans=.69,ior=1.337)


def egg(parent):
    rng = np.random.default_rng(102)
    egg = F.root('Telur • sunny side up',parent,(5.57,1.95,0),-.15)

    def pan(x,y):
        # The inner edge of the white drapes partway up the rice.
        return (.683+.012*sin(3*x+2*y)+.42*smooth(2.1,4.15,x)
                +2.95*smooth(1.7,3.45,-x)*exp(-((y-.18)/3.42)**2))

    count = 334
    a = np.arange(count)*tau/count
    r = np.r_[np.linspace(.001,.65,30,endpoint=False),np.linspace(.65,1.,37)][:,None]
    edge = (.048*sin(3*a)+.038*sin(7*a)+.033*cos(11*a)+.024*sin(17*a+1.5)
            +.017*cos(37*a)+.015*cos(69*a)+.009*sin(89*a))
    R = r*(1.+r**2*edge)
    x = 3.97*R*cos(a)
    y = 3.76*R*sin(a)
    blister = (.5+.24*sin(x*6.6+1.3*y)*cos(y*5.35-x)+.12*cos(14*y+4*x)*sin(11*x)
               +.086*cos(x*22-y*31)+.071*sin(y*19+21*x))
    rim = smooth(.67,1.,r+.23*(blister-.5))
    brown = smooth(.814,1.038,r+.36*(.49-blister)+.038*sin(14*a))
    base = pan(x,y)+rim**2*(.036+.243*(.5+.5*sin(10*a+sin(26*a)))**4)
    z = (.265+.21*(1-r**2)+.09*cos(5*a)*r+.064*sin(y*3.14)*cos(x*3.28)
         +(.02+.91*r**3)*(blister-.48))
    top = xyz(x,y,base+np.maximum(.055,z)*(1-.61*rim)+.025)
    color = _ramp(brown,(0,'#FFFDF5'),(.17,'#FFF5D8'),(.44,'#F3C66E'),(.69,'#CF7824'),
                  (.86,'#A7490D'),(1,'#75310B'))*(.95+.11*blister[:,:,None])
    white = varnish('Telur • wok lace','#FAEED8',.235,.44,.38,.117,12,
                    scatter=.043,coat_rough=.15,trans=.036)
    mask = np.ones((len(r)-1,count),bool)
    for j in rng.choice(count,55,replace=False):
        k = rng.integers(55,65)
        mask[k:k+rng.integers(1,4),j:j+rng.integers(1,4)] = False
    # Do not allow two holes to touch at a single vertex.
    for _ in range(3):
        q = mask[:-1].astype(int)+2*np.roll(mask[:-1],1,1)+4*mask[1:]+8*np.roll(mask[1:],1,1)
        mask[:-1][(q==6)|(q==9)] = False
    o = slab(egg,'Telur • sputtered white',top,xyz(x,y,base),white,color,True,mask)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=count)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(o.data)
    bm.free()
    # Raised blisters and tiny oil beads on the frizzled part of the white.
    for j,(n,c,rad) in enumerate(((121,'#FFF6DF',.22),(155,'#EBA747',.093),(89,'#FFF2CA',.059))):
        b = F.finish('Telur • blisters %d'%j,c,.191,.48,.22,.12,17,scatter=.024,var=.12,
                     trans=.54 if j==2 else .03,ior=1.39)
        i = rng.integers([28,55,33][j],[58,65,63][j],n)
        k = rng.integers(0,count,n)
        s = rad*rng.uniform(.22,1,n)**1.3
        F.ellipses('Telur • frill',egg,b,top[i,k]-xyz(0,0,.22*s),xyz(s,s*.82,s*.77),n=9,rings=5)
    glaze = F.mottled(F.finish('Telur • runny yolk','#FF9702',.129,.54,.47,.013,12,
                               scatter=.084,coat_rough=.078,ior=1.36),
                      [(.22,'#EA6A00'),(.46,'#FF9805'),(.69,'#FFAD0A'),(.84,'#FFCD33')],.65)
    KT.puddle(egg,'Telur • soft membrane',(.19,-.31,1.047),(1.78,1.73),1.175,glaze,5,.034,.57)


def sambal(parent):
    rng = np.random.default_rng(6419)
    chili = F.root('Sambal tumis • shallot and chilli',parent,(4.48,-4.19,WELL+.082),.44)
    def crest(u,a):
        radius = u*(1+.067*sin(3*a)+.085*sin(5*a+.2)+.052*cos(8*a)+.042*sin(11*a)
                    +.018*cos(19*a)+.019*cos(37*a))
        x,y = 3.11*radius*cos(a),2.26*radius*sin(a)
        lumps = (.195*sin(3*x-2*y)*cos(4*y)+.125*cos(6*x+y)*sin(5.4*y-x)
                 +.077*cos(x*12-y*8)*cos(y*14)+.064*sin(19*x+22*y+sin(y*6))
                 +.036*cos(39*y)*sin(28*x))
        z = .072+np.maximum(.012,1-u*u)**.56*(1.46+.087*x+.12*y+lumps)
        return xyz(x,y,z)
    a = np.arange(212)*tau/212
    u = np.linspace(1.,.001,92)[:,None]
    top = crest(u,a)
    paste = F.mottled(F.finish('Sambal • stone ground','#991904',.237,.56,.205,.336,15,
                              scatter=.023,coat_rough=.139,ior=1.415),
                      [(.23,'#3D0802'),(.39,'#601103'),(.53,'#891505'),(.64,'#CA3512'),
                       (.79,'#E25C18')],3.25,grain=(.42,.024),detail=5)
    # A few glints in the dark paste are continuous with the glaze on the strips.
    t = paste.node_tree
    bs = t.nodes['Principled BSDF']
    t.links.new(bs.inputs['Normal'].links[0].from_socket,bs.inputs['Coat Normal'])
    bottom = top[:1].copy()
    bottom[:,:,2] = .011
    loft(chili,'Sambal • mortar paste',np.concatenate((bottom,top)),paste)
    oil = F.finish('Sambal • pecah minyak','#BA4208',.106,.79,.08,trans=.47,ior=1.455,coat_rough=.067)
    R = 1.133+.057*sin(4*a)+.073*sin(7*a+.72)+.022*cos(23*a)
    edge = crest(1.,a)
    rings = []
    for f,h in ((.79,-.021),(.982,-.011),(1,.032),(.984,.067),(.93,.079),(.62,.092),(.03,.092)):
        x,y = (edge[:,:2]*(f*R)[:,None]).T
        rings.append(xyz(x,y,h+.11*smooth(7.33,8.85,np.hypot(4.48+.9*x-.43*y,-4.19+.43*x+.9*y))))
    loft(chili,'Sambal • red oil meniscus',np.array(rings),oil)
    a = rng.uniform(0,tau,64)
    oilp = crest(rng.uniform(1.09,1.245,len(a)),a)
    oilp[:,2] = .038
    s = .017+.118*rng.random(len(a))**2
    F.ellipses('Sambal • oil beads',chili,oil,oilp,xyz(s,s*.91,s*.44),n=10,rings=6)
    for i,(c,n) in enumerate((('#861603',255),('#C3300A',169),('#EBAA4F',32))):
        m = F.finish('Sambal • skin and seeds %d'%i,c,.207,.54,.16,.17,21,
                     coat_rough=.112,scatter=.016,var=.31)
        a = rng.uniform(0,tau,n)
        u = sqrt(rng.uniform(.003,.971,n))
        p = crest(u,a)
        tangent = unit(crest(u+.002,a)-p)
        normal = unit(np.cross(tangent,crest(u,a+.002)-p))
        side = np.cross(normal,tangent)
        b = rng.uniform(0,tau,n)
        axis = tangent*cos(b[:,None])+side*sin(b[:,None])
        rot = np.stack((axis,np.cross(normal,axis),normal),-1)
        dims = (rng.uniform([.056,.038,.013],[.122,.086,.028],(n,3)) if i==2 else
                rng.uniform([.058,.035,.031],[.231,.118,.112],(n,3)))
        F.ellipses('Sambal • crushed chillies',chili,m,p+normal*(.008 if i==2 else -.019),
                   dims,rot,n=7,rings=4,power=.69,bend=.32)
    onion = F.mottled(F.finish('Bawang • caramelised onion','#BD4D20',.17,.66,.25,.18,11,
                               scatter=.046,coat_rough=.11,trans=.12),
                      [(.23,'#651103'),(.52,'#AA340A'),(.76,'#E4712B')],4,(1,1,.21))
    for i in range(14):
        t = np.linspace(-1,1,32)
        a = rng.uniform(0,tau)+rng.uniform(.26,.88)*t
        u = np.clip(rng.uniform(.29,.86)+rng.uniform(-.14,.14)*t+.091*t*t,.12,.99)
        p = crest(u,a)
        p[:,2] = np.convolve(np.pad(p[:,2],2,mode='edge'),[.12,.23,.30,.23,.12],'valid')-.115*t**4
        d = unit(np.gradient(p,axis=0))
        x = unit(np.cross(d,[0,0,1]))
        y = np.cross(d,x)
        b = np.arange(9)*tau/9
        r = (.04+.043*rng.random())*(1.18-.95*t**4)
        V = p[:,None,:]+r[:,None,None]*(x[:,None,:]*cos(b)[:,None]*1.56+y[:,None,:]*sin(b)[:,None])
        loft(chili,'Sambal • wilted onion',V,onion)


def garnishes(parent):
    rng = np.random.default_rng(1102)
    # Seat successive pieces on the highest point of contact along their
    # curved spines. Try a few pitches to find the lowest stable resting pose.
    placed = []

    def rest(x,y,yaw,X,Y,R):
        p = xyz(x+X*cos(yaw)-Y*sin(yaw),y+X*sin(yaw)+Y*cos(yaw),0.)
        floor = leaf_height(*p[:,:2].T)+R
        if placed:
            others = np.vstack(placed)
            ds = p[:,None,:2]-others[None,:,:2]
            h = (.95*(R[:,None]+others[:,3]))**2-np.sum(ds**2,axis=2)
            floor = np.maximum(floor,np.max(np.where(h>0,others[:,2]+sqrt(np.maximum(h,0)),-1.),axis=1))
        curve = rng.uniform(-.22,.26)*X**2+.018*sin(6*X)
        test = curve+np.linspace(-.48,.48,25)[:,None]*X
        Z = test+np.max(floor-test,axis=1)[:,None]
        p[:,2] = Z[np.argmin(Z.mean(1))]-.018
        placed.append(np.c_[p,R])
        return p

    nuts = []
    for j in range(29):
        x,y = rng.normal([-5.36,-4.37],[1.56,1.26],(56,2)).T
        ok = ((np.hypot(x+5.3,(y+4.42)*1.05)<2.37)&(x*x+y*y<8.77**2)
              &(np.hypot(x+1.32,y-1.8)>5.28)&(y<-2.63))
        x,y = x[ok],y[ok]
        angle = rng.uniform(0,tau,len(x))
        # Choose among a few positions to avoid piling all the nuts vertically.
        trials = []
        for i in range(min(8,len(x))):
            v = np.linspace(-1,1,9)
            p = rest(x[i],y[i],angle[i],.33*v,.047*v**2,.382-.035*cos(4*v))
            trials.append((p[:,2].mean()+.21*np.hypot(x[i]+5.4,y[i]+4.59),p,placed.pop()))
        _,p,box = min(trials,key=lambda item:item[0])
        placed.append(box)
        nuts.append(p)
    skin = varnish('Kacang • roasted skin','#983416',.38,.21,.121,.64,24,scatter=.018,coat_rough=.204)
    t = np.linspace(-1.,1.,24)[:,None]
    a = np.arange(26)*tau/26
    N,C = [],[]
    for i,p in enumerate(nuts):
        d = unit(p[-1]-p[0])
        y = unit(np.cross([0,0,1],d))
        z = np.cross(d,y)
        c = a+rng.uniform(0,tau)+.17*t
        r = (.36+.019*sin(4.32*t)+.035*sin(3.18*t)**2)*np.maximum(.004,1.-t**2)**.43
        r *= rng.uniform(.91,1.08)
        r = r*(1-.085*exp(-((a-pi)/.212)**2)+.046*sin(7*a+t*3)+.026*sin(12*a+2*t))
        shape = xyz(.59*t,r*cos(c)+.056*t**2,r*sin(c)*.87)
        N.append(shape@np.stack((d,y,z))+p[4])
        peel = sin(5*a+2*t)+.66*cos(3*a-5*t)+.38*cos(15*a+7*t)
        color = _ramp(.42+.065*peel+.053*cos(11*a+1.4*t)+rng.uniform(-.22,.27),(0,'#591906'),(.42,'#933015'),
                      (.76,'#B95A30'),(1.,'#D38C51'))
        crack = ((abs(a-pi+.12*sin(3*t)) < (.098+.31*(i%5==1))) & (abs(t-.26)<.66))
        color[crack | ((t>.85)&(peel>1.12))] = K.lin('#F6CA87')
        C.append(color)
    loft(parent,'Kacang • split red skins',np.array(N),skin,np.array(C))

    fish = varnish('Ikan bilis • fried silver','#AC702E',.327,.24,.086,.62,34,scatter=.014,
                   metal=.095,coat_rough=.201)
    fin = F.mottled(F.finish('Ikan bilis • thin fins','#BD7729',.39,.17,.14,.32,16,
                             trans=.14,var=.42),[(.26,'#7F400D'),(.67,'#D9953D')],6)
    pupil = F.finish('Ikan bilis • dark eye','#311907',.271,.32,var=.39)
    iris = F.finish('Ikan bilis • toasted rim','#CC994C',.298,.31,metal=.26,var=.4)
    V,C,T,eyes,rot = [],[],[],[],[]
    profile = _loft([(0,.024),(.045,.109),(.125,.187),(.193,.166),(.255,.208),
                     (.42,.183),(.64,.132),(.87,.077),(1,.042)])
    t = np.linspace(0,1,35)
    a = np.arange(16)*tau/16
    for i in range(24):
        tries = []
        for _ in range(10):
            x,y = rng.uniform([-3.25,-7.63],[.89,-3.77])
            yaw = rng.uniform(0,tau)
            X = (t-.48)*rng.uniform(2.43,3.92)
            Y = rng.uniform(-.69,.69)*sin(t*pi)+.081*sin(8*t+i)
            p = rest(x,y,yaw,X,Y,profile(t)[0]*.81)
            rating = (p[:,2].mean()+.35*np.hypot(x+1.,(y+5.38)*1.11)
                      +max(0,np.hypot(*p[:,:2].T).max()-8.34)*1.4)
            tries.append((rating,p,placed.pop()))
        _,p,box = min(tries,key=lambda tr:tr[0])
        placed.append(box)
        tangent = unit(np.gradient(p,axis=0))
        transverse = unit(np.cross([0,0,1],tangent))
        roll = rng.uniform(-1.63,1.63)+.53*sin(4.1*t+i)
        side = transverse*cos(roll[:,None])+np.cross(tangent,transverse)*sin(roll[:,None])
        up = np.cross(tangent,side)
        radius = profile(t)[0]*rng.uniform(.86,1.17)
        r = radius[:,None]*(1+.044*cos(5*a+34*t[:,None])+.085*sin(56*t[:,None]))
        shape = xyz(0,r*cos(a)*(.57+.31*exp(-(t[:,None]/.19)**2)),r*sin(a))
        V.append(p[:,None,:]+np.einsum('hwi,hij->hwj',shape,np.stack((tangent,side,up),1)))
        q = sin(a)+.057*sin(t[:,None]*39+i)
        colors = _ramp(q,(-1,'#DC933D'),(-.51,'#F5C974'),(-.23,'#F3D598'),(.02,'#E5CE9B'),
                       (.16,'#63553A'),(.44,'#4C2A0A'),(.65,'#AD6825'),(1,'#7C410F'))
        colors *= (.93+.19*sin(t[:,None]*102+3*a)+rng.uniform(-.23,.24)+.18*cos(5*a+9*i))[:,:,None]
        colors[6] *= .54
        C.append(colors)
        for k in (-1,1):
            eyes.append(p[4]+k*side[4]*radius[4]*.741+.036*up[4])
            rot.append(np.stack([tangent[4],up[4],side[4]],-1))
            # Two separate pointed lobes of the caudal fin and a pectoral fin.
            for j in (7,-1):
                v = np.linspace(0,1,8)
                along = tangent[j]
                delta = ((.265*along+.183*k*up[j]) if j<0 else (.34*along+.164*k*side[j]-.097*up[j]))
                center = p[j]+delta*v[:,None]+(.082*k*side[j] if j>0 else 0)
                b = np.arange(6)*tau/6
                r = (.026+.054*sin(pi*v))*(1-.68*v**5)
                T.append(center[:,None,:]+r[:,None,None]*(up[j]*cos(b)[:,None]-.29*side[j]*sin(b)[:,None]))
    # Let the very thin tail and paired fins curl against the waxy leaf.
    for batch in (V,T):
        for p in batch:
            clearance = leaf_height(p[...,0],p[...,1])+.017-p[...,2]
            p[...,2] += np.maximum(0.,clearance.max(axis=1,keepdims=True))
    loft(parent,'Ikan bilis • whole anchovies',np.array(V),fish,np.array(C))
    loft(parent,'Ikan bilis • fins',np.array(T),fin)
    F.ellipses('Ikan bilis • eye ring',parent,iris,eyes,(.063,.058,.029),rot,n=10,rings=5)
    F.ellipses('Ikan bilis • eyes',parent,pupil,eyes,(.044,.043,.037),rot,n=9,rings=5)


def knot(parent):
    # One long pleated strip loops over itself and its two ends are tucked
    # back through the centre diagonally. The pale keel follows the whole tie.
    knot = F.root('Pandan • tied blade',parent,(3.46,6.62,.96),-.49)
    m = varnish('Pandan • pleats','#447D20',.32,.42,.23,.16,16,scatter=.02,coat_rough=.177)
    knots = [(-3.8,.42,1.39,.11),(-2.41,.34,.67,.39),(-.76,.14,.22,.56),
             (.69,-.22,-.03,.78),(1.29,.47,.34,1.46),(.55,.74,1.1,2.48),
             (-.52,-.11,1.31,2.55),(-.96,-.41,.41,1.29),(-.39,.66,.061,.37),
             (.31,.24,.78,1.27),(.74,-.45,1.03,2.12),(2.77,-.58,1.61,2.28)]
    t = np.linspace(0,len(knots)-1,122)
    coord = spline([[i,*v] for i,v in enumerate(knots)],t)
    p = coord[:,:3]
    d = unit(np.gradient(p,axis=0))
    side = unit(np.cross([0,0,1],d))
    b = coord[:,3:]
    side = side*cos(b)+np.cross(d,side)*sin(b)
    normal = np.cross(d,side)
    v = np.linspace(-1,1,33)
    w = .54*np.clip(t*.83+.038,.02,1)*np.clip((11-t)*1.68+.21,.1,1)
    V = (p[:,None,:]+side[:,None,:]*w[:,None,None]*v[:,None]
         +normal[:,None,:]*(.154*abs(v)**1.32+.009*cos(41*v))[:,None])
    color = _ramp(.39+.15*cos(18*v)+.12*cos(28*v)+.49*exp(-(v/.068)**2),
                  (0,'#183809'),(.53,'#447D18'),(1,'#B4CA4A'))
    slab(knot,'Pandan • folded ribbon',V,V+.036*normal[:,None,:],m,color)


def move(root, beat):
    for o in root.children_recursive:
        if o.get('piece_part') == 'vapour':
            t = beat*14/30
            socket = o.data.materials[0].node_tree.nodes['Advection'].inputs[1]
            socket.default_value = (4.73-.084*t,.2,-.467*t)


def build(study=False):
    root = plate('Nasi lemak','#E5F0DB')
    banana(root)
    rice = coconut(root,study)
    cucumber(root)
    egg(root)
    sambal(root)
    garnishes(root)
    knot(root)
    F.steam(rice,(.12,.35,3.33),10.6,2.09,4.73,density=7.31)
    fog = part(next(o for o in rice.children if o.name.startswith('Steam •')),'vapour')
    fog.display_type = 'WIRE'
    nodes = fog.data.materials[0].node_tree.nodes
    next(n for n in nodes if n.type=='VECT_MATH' and n.operation=='ADD').name = 'Advection'
    move(root,0.)
    uv_map(root)
    return root

