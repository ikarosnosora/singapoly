"""Pavo cristatus. Front -Y, board at zero. build('rest' | 'fan') returns
one piece. The enamel disc and lift are pieces.token's. Track the head,
crest and the three throat meshes for look(root, beats).

Study plates: refs/claude/peacock. The Hyderabad bird for the carriage,
Mangalore for how the long upper coverts lie, Trevarno for the cleft in
the blue, Sentosa for the turn. No external maps or frame handlers.
"""
from math import pi, tau, radians, sin, cos
from time import perf_counter

import bpy
import numpy as np
import kit as K
if __package__:
    from . import pieces as PC
else:
    import pieces as PC

X, Y, Z = np.eye(3)
HEAD = np.array([0., -.225, .761])


def _v(*args):
    return np.stack(np.broadcast_arrays(*args), -1)


def _col(a):
    return np.asarray(a)[..., None]


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-10)


def _ss(a, b, t):
    k = np.clip((t-a)/(b-a), 0, 1)
    return k*k*(3-2*k)


def _rgb(h):
    return np.array(K.lin(h))


def _ramp(t, *stops):
    a, b = zip(*stops)
    return _v(*(np.interp(t,a,c) for c in zip(*map(K.lin,b))))


def _loft(rows):
    """Monotone cubic sections, sampled in bulk, including the vane tips."""
    xs, *ys = np.array(rows).T
    y = np.array(ys)
    d = np.diff(y)/np.diff(xs)
    q, r = d[:,:-1], d[:,1:]
    deriv = np.column_stack([d[:,0], np.divide(2*q*r, q+r,
                             out=np.zeros_like(q), where=q*r>0), d[:,-1]])
    def sample(x):
        i = np.clip(np.searchsorted(xs, x)-1, 0, len(xs)-2)
        h = xs[i+1]-xs[i]
        t = np.clip((x-xs[i])/h,0,1)
        s = t*t*(3-2*t)
        return y[:,i]*(1-s)+y[:,i+1]*s + h*t*(1-t)*(
            (1-t)*deriv[:,i]-t*deriv[:,i+1])
    return sample


def _grid(parent, name, p, material, color=None, uv=None, wrap=False):
    """One packed mesh of disconnected patches. Last axes are row, column, xyz."""
    me = bpy.data.meshes.new('Pavo | '+name)
    p = np.ascontiguousarray(p, dtype='f')
    n = p.size//3
    h,w = p.shape[-3:-1]
    ids = np.arange(n,dtype='i').reshape(-1,h,w)
    if wrap:
        ids = np.concatenate([ids,ids[:,:,:1]],2)
    f = np.stack([ids[:,:-1,:-1], ids[:,:-1,1:], ids[:,1:,1:], ids[:,1:,:-1]],-1).ravel()
    me.vertices.add(n)
    me.vertices.foreach_set('co',p.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set('vertex_index',f)
    me.polygons.add(f.size//4)
    me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i'))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.ones(f.size//4,bool))
    if color is not None:
        attr = me.color_attributes.new(name='Plume',type='FLOAT_COLOR',domain='POINT')
        c = np.ones((n,4),'f')
        c[:,:3] = np.broadcast_to(color,p.shape).reshape(n,3)
        attr.data.foreach_set('color',c.ravel())
    if uv is not None:
        layer = me.uv_layers.new(name='Vane')
        coords = np.broadcast_to(uv,(*p.shape[:-1],2)).reshape(-1,2)
        layer.data.foreach_set('uv',np.ascontiguousarray(coords[f],dtype='f').ravel())
    me.materials.append(material)
    obj = K.link(bpy.data.objects.new(me.name,me))
    obj.parent = parent
    return obj


def _reed(parent, name, path, radii, material, color=None, sides=7, ref=X):
    d = _unit(np.gradient(path,axis=-2))
    x = _unit(np.cross(d,ref))
    y = np.cross(d,x)
    a = np.arange(sides)[:,None]*tau/sides
    p = path[...,None,:] + _col(_col(radii))*(x[...,None,:]*np.cos(a)+y[...,None,:]*np.sin(a))
    return _grid(parent,name,p,material,None if color is None else color[...,None,:],wrap=True)


def _silk(parent, name, path, side, width, material, color):
    """Tapered, curved filaments with a vane normal, separate all the way out."""
    q = side*_col(width)*.5
    return _grid(parent,name,np.stack([path-q,path+q],-2),material,color[...,None,:])


def _map(kind):
    """Portable cutout and relief. Rachis at u=.5, distal end at v=1.
    A barbered contour for coverts, a quite different loose one for ocelli.
    The little V at the bottom of the pupil follows the split in the barbs.
    """
    name = 'Pavo | '+kind
    if (found := bpy.data.images.get(name)) is not None:
        return found
    size = 512 if kind == 'ocellus' else 256
    r = np.random.default_rng(182)
    v,u = (np.mgrid[:size,:size].astype('f')+.5)/size
    x = 2*u-1
    a = abs(x)
    grain = r.normal(0,.073,x.shape).astype('f')
    if kind == 'ocellus':
        # Jade, purple, brass, russet and turquoise around a midnight heart.
        y = (v-.485)*1.35
        f = (v-.265*a-.076*x*x+.011*np.sin(18*v+2*x)*a)*127
        groove = .5+.5*np.cos(f*tau)
        y += .003*np.sin(tau*f)
        d = np.hypot(x*(1+.49*y), (y-.015)*1.43)+.006*np.sin(1.1*f)+.004*np.sin(41*x)
        c = _ramp(d,(0,'917031'),(.374,'89602F'),(.456,'A07C39'),(.51,'B6A14E'),
                  (.52,'764345'),(.54,'AE8498'),(.555,'BAD270'),(.58,'629347'),
                  (.64,'25644B'),(.70,'809345'),(.78,'776330'),(.96,'84733C'))
        c = c*(1-.77*_ss(.01,-.24,y)[...,None])+_rgb('502823')*_ss(.01,-.24,y)[...,None]
        b = np.hypot(x*.84, (y+.036)*1.49)
        lagoon = _ramp(y,(-.3,'079C76'),(-.115,'00A5A5'),(.01,'0585C1'),(.18,'184992'))
        c = np.where(_col(b<.31),lagoon,c)
        c = np.where(_col((b<.331)&(b>=.31)),_rgb('294D32'),c)
        core = np.hypot(x,(y+.011)*1.57)+.23*np.exp(-8.6*a)*_ss(.03,-.086,y)
        c = np.where(_col(core<.242),_ramp(y,(-.20,'1D226A'),(.016,'0D1554'),(.16,'11172F')),c)
        shaft = _ss(.009,.001,a)*_ss(.485,.34,v)
        c = c*_col(1-shaft)+_rgb('4B4542')*_col(shaft)
        lose = _ss(.49,.94,d)
        gap = .5+.23*np.sin(1.632*f)+.21*np.cos(.485*f+4*x)+.16*np.cos(.844*f)
        alpha = _ss(1.0,.55,d+.42*lose*gap)*_ss(.02,.13,v)*_ss(.995,.84,v)
        alpha *= 1-lose*_ss(.57,.87,groove)
        c *= _col(.72+.52*groove+grain)
    else:
        f = (v-.31*a-.058*x*x+.024*np.sin(v*9+4*x)*a)*49
        groove = .5+.5*np.cos(f*tau)
        split = np.sin(f*.83+1.2*x)+np.sin(f*1.73)+.28*np.sin(5*f)
        edge = np.hypot(x*.98,(v-.52)*1.88)
        alpha = _ss(1,.90,edge+.049*split+.075*groove+.15*grain)
        alpha *= 1-_ss(.71,.97,edge)*_ss(.61,.96,groove)
        if kind == 'barred':
            l = np.sin(31*v+2.3*x*x+.61*np.sin(11*x+4*v)+.31*np.sin(24*x+7*v)+grain*2.4)
            c = _ramp(l,(-1,'322E32'),(-.10,'554D45'),(.08,'BCA888'),(.43,'E0D3B6'))
        elif kind == 'mantle':
            c = _ramp(edge,(.23,'174837'),(.56,'4D8940'),(.69,'93973B'),
                      (.784,'C2AD56'),(.81,'827335'),(.855,'1D2C24'),(1,'131D20'))
        else:
            c = _col(.64+.49*_ss(.15,.72,v)-.20*_ss(.79,.98,edge))*np.ones(3)
        c *= _col(.77+groove*.41+grain+.14*_ss(.045,0,a))
    image = bpy.data.images.new(name,width=size,height=size,alpha=True)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'CHANNEL_PACKED'
    image.pixels.foreach_set(np.clip(np.dstack([c,alpha]),0,1).astype('f').ravel())
    image.pack()
    return image


def _plume(name, pattern=None, blue=False, through=.08, rough=.49, spec=.33):
    """Fibre direction drives the elliptical highlight. Hue walks from
    cobalt to peacock green as the view skims across the curved vane."""
    m = K.mat('Pavo | '+name,'FFFFFF',rough=rough,spec=spec,ao=0)
    n,l = m.node_tree.nodes,m.node_tree.links
    if n.get('Plume'):
        return m
    bs = n['Principled BSDF']
    I = bs.inputs
    v = n.new('ShaderNodeVertexColor')
    v.name = v.layer_name = 'Plume'
    c = v.outputs[0]
    if pattern:
        tex = n.new('ShaderNodeTexImage')
        tex.image = _map(pattern)
        tex.extension = 'EXTEND'
        uv = n.new('ShaderNodeUVMap')
        uv.uv_map = 'Vane'
        l.new(uv.outputs[0],tex.inputs[0])
        if not through:
            l.new(tex.outputs[1],I['Alpha'])
        mult = n.new('ShaderNodeMixRGB')
        mult.blend_type = 'MULTIPLY'
        mult.inputs[0].default_value = 1
        l.new(c,mult.inputs[1])
        l.new(tex.outputs[0],mult.inputs[2])
        c = mult.outputs[0]
        bump = n.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value = .00039
        bump.inputs['Strength'].default_value = .36
        l.new(tex.outputs[0],bump.inputs['Height'])
        l.new(bump.outputs[0],I['Normal'])
        tangent = n.new('ShaderNodeTangent')
        tangent.direction_type = 'UV_MAP'
        tangent.uv_map = 'Vane'
        l.new(tangent.outputs[0],I['Tangent'])
        next(q for q in I if q.name in ('Anisotropic','Anisotropic IOR Level')).default_value = .74
        I['Anisotropic Rotation'].default_value = .25
    if blue:
        view = n.new('ShaderNodeLayerWeight')
        view.inputs['Blend'].default_value = .34
        shift = n.new('ShaderNodeMapRange')
        shift.inputs[3].default_value = .508
        shift.inputs[4].default_value = .374
        l.new(view.outputs['Facing'],shift.inputs[0])
        hue = n.new('ShaderNodeHueSaturation')
        l.new(shift.outputs[0],hue.inputs[0])
        l.new(c,hue.inputs['Color'])
        c = hue.outputs[0]
        I['Specular Tint'].default_value = (.27,.74,1,1)
        I['Sheen Weight'].default_value = .12
        I['Sheen Tint'].default_value = (.13,.58,.78,1)
    l.new(c,I['Base Color'])
    if through:
        t = n.new('ShaderNodeBsdfTranslucent')
        l.new(c,t.inputs[0])
        mix = n.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = through
        l.new(bs.outputs[0],mix.inputs[1])
        l.new(t.outputs[0],mix.inputs[2])
        l.new(mix.outputs[0],n['Material Output'].inputs[0])
        # The gaps in a vane transmit the entire ray, including the backlight.
        if pattern:
            cut = n.new('ShaderNodeMixShader')
            l.new(tex.outputs[1],cut.inputs[0])
            l.new(n.new('ShaderNodeBsdfTransparent').outputs[0],cut.inputs[1])
            l.new(mix.outputs[0],cut.inputs[2])
            l.new(cut.outputs[0],n['Material Output'].inputs[0])
    return m


# From the dark belly through the keel to the little reverse curve at the nape.
# z, centre Y, half breadth, half depth
_neck = _loft([
    (.237,-.014,.013,.030),(.258,-.036,.082,.123),(.302,-.066,.122,.161),
    (.362,-.094,.137,.160),(.423,-.116,.126,.144),(.483,-.145,.100,.108),
    (.536,-.165,.076,.084),(.602,-.186,.057,.061),(.659,-.193,.046,.049),
    (.694,-.192,.041,.044),(.725,-.199,.037,.042),(.744,-.214,.031,.035),
    (.756,-.221,.026,.027),(.78,-.223,.012,.012)])


def _throat(z,a,offset=0):
    y,xr,yr = _neck(z)
    return _v((xr+offset)*np.sin(a),y-(yr+offset)*np.cos(a),z)


def _throat_dye(z,a):
    return _ramp(z+.014*np.cos(a)+.005*np.sin(5*a+z*42),
                 (.29,'181B21'),(.337,'0F292A'),(.38,'115459'),(.424,'056482'),
                 (.49,'09579B'),(.535,'0753AB'),(.61,'1049AC'),(.69,'0A58A1'),
                 (.72,'066B92'),(.74,'084751'),(.76,'103244'))


def _breath(obj, p):
    obj.shape_key_add(name='Basis')
    key = obj.shape_key_add(name='Inhale',from_mix=False)
    z = p[...,2]
    y,xr,yr = _neck(z)
    normal = _unit(_v(p[...,0],p[...,1]-y,0))
    pulse = _ss(.33,.53,z)*_ss(.75,.59,z)
    disp = (.0046+.0022*np.sin(49*z))*pulse*(1-.33*normal[...,1])
    raised = p+_col(disp)*normal+_col(.0022*pulse)*Z
    key.data.foreach_set('co',raised.astype('f').ravel())
    key.value = 0.
    # Follow the head with the upper third of the neck. The breast stays
    # planted; the bend starts lower than the apparent junction at the nape.
    lean = obj.shape_key_add(name='Reach',from_mix=False)
    lean.slider_min = -1.
    lean.value = 0.
    w = _ss(.568,.755,z)
    delta = _v(.010-.18*(p[...,1]-y),.18*p[...,0]-.002,-.001)
    lean.data.foreach_set('co',(p+_col(w)*delta).astype('f').ravel())


def _bib(parent,r):
    z,a = np.linspace(.238,.776,112)[:,None],np.arange(92)*tau/92
    p = _throat(z,a)
    core = _grid(parent,'throat',p,_plume('under down',blue=True,through=0,rough=.71),
                 _throat_dye(z,a)*.64,wrap=True)
    _breath(core,p)
    rings = []
    z = .296
    while z<.762:
        y,xr,yr = _neck(z)
        size = np.interp(z,[.29,.46,.59,.70,.756],[.019,.015,.009,.0068,.005])
        n = round(pi*(xr+yr)/(.64*size))
        a = tau*(np.arange(n)+r.uniform(-.19,.19,n)+r.random())/n
        z0 = z+.16*size*np.sin(5*a+z*22)+r.uniform(-.17,.17,n)*size
        rings.extend(zip(z0,a,np.full(n,size)))
        z += size*.60
    z,a,s = np.array(rings).T[:,:,None,None]
    N = len(s)
    rand = lambda x,y: r.uniform(x,y,(N,1,1))
    width = s*rand(.93,1.26)
    height = s*rand(1.44,2.15)
    spin = rand(-.21,.21)+.14*np.sin(2*a+z*32)
    tint = _throat_dye(z+rand(-.015,.015),a)*_col(rand(.81,1.25))
    tilt = rand(.061,.135)
    def contour(t,u):
        zz = z-height*t+s*(.22*u*u*t+.3*spin*u)
        aa = a+width*(u*.53+t*spin)/_neck(zz)[1]
        off = s*(.007+t*tilt-.033*u*u+.014*np.sin(t*pi))
        return _throat(zz,aa,off)
    t,u = np.linspace(0,1,5)[None,:,None],np.linspace(-1,1,5)[None,None,:]
    pts = contour(t,u)
    cards = _grid(parent,'hackles',pts,_plume('king blue','barb',True,.06,.405,.46),
                  tint,_v(.5+.5*u,t))
    _breath(cards,pts)
    # Last free ends: clustering, no regular rows of hard scalloped edges.
    k = 13
    t = np.linspace(0,1,4)[None,None,:]
    u = r.uniform(-.89,.89,(N,k,1))
    splay = r.normal(.0,.083,(N,k,1))
    tip = r.uniform(1.03,1.235,(N,k,1))
    def end(t,u):
        return contour(.51+t*(tip-.51),u*(.46+.44*t)+splay*t*t)+_col(.00042*t)*_v(np.sin(a),-np.cos(a),0)
    pts = end(t,u)
    tangent = _unit(end(t,u+.02)-pts)
    floss = _silk(parent,'silk ends',pts,tangent,s*.050*(1-.85*t**1.5),
                  _plume('hackle silk',blue=True,rough=.365),tint*r.uniform(.46,1.67,(N,k,1,1)))
    co = np.empty((len(floss.data.vertices),3),'f')
    floss.data.vertices.foreach_get('co',co.ravel())
    _breath(floss,co)


# y, widest level, half width and height of cranium relative to HEAD
_skull = _loft([(-.070,-.014,.004,.004),(-.058,-.009,.020,.017),
                (-.046,-.005,.029,.028),(-.029,-.001,.036,.036),
                (-.009,.000,.0395,.040),(.011,-.001,.040,.040),
                (.031,-.004,.036,.036),(.045,-.010,.028,.029),
                (.056,-.012,.017,.018),(.062,-.012,.002,.002)])


def _cheek(y,z,side,off=0.):
    mid,x,h = _skull(y)
    return _v(side*(x*np.sqrt(np.maximum(.001,1-((z-mid)/h)**2))+off),y,z)


def _skin(name,c,rough=.55,bump=.1):
    m = K.mat('Pavo | '+name,c,rough=rough,bump=bump,bump_scale=1280,
              ao=.25,ao_dist=.0024,spec=.29)
    for n in m.node_tree.nodes:
        if n.type == 'BUMP':
            n.inputs['Distance'].default_value = .0016
    return m


def _eye(head,side):
    """Pear-shaped orbital skin, palpebral rims and iris on a shallow corneal dome."""
    y0,z0 = -.008,.004
    root = _cheek(y0,z0,side,.0002)
    out = _unit(np.array([side,-.17,.061]))
    up = _unit(Z-out*out[2])
    aft = np.cross(up,out)*side
    def eye_pt(y,z,d):
        return root+_col(y)*aft+_col(z)*up+_col(d)*out
    a = np.arange(112)*tau/112
    c,s = np.cos(a),np.sin(a)
    rad = np.linspace(.0001,1.03,32)[:,None]
    p = eye_pt(c*rad*.00965,s*rad*.0087,.0041-.0047*rad*rad)
    fibre = .16*np.sin(a*43)+.10*np.cos(a*27)+.06*np.sin(a*12)
    hue = _ramp(rad+.021*np.sin(a*23),(.0,'0B0910'),(.481,'100D17'),(.506,'3D281F'),
                (.56,'593D2F'),(.74,'785748'),(.87,'432F27'),(.91,'201817'),(1.,'251C1C'))
    m = _plume('wet eye',through=0,rough=.157,spec=.38)
    m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .12
    _grid(head,'iris',p,m,hue*_col(.81+fibre),wrap=True)
    rad = np.linspace(.813,1.65,28)[:,None]
    y = .01046*rad*c
    z = .00809*rad*s+.00090*c+.00042*np.sin(3*a+.5)
    d = np.interp(rad,[.82,.91,1,1.17,1.34,1.65],[.00102,.00145,.0019,.0013,.0001,-.0019])
    d = d+.00014*np.sin(60*rad+np.sin(a*5))+.00013*np.sin(33*a+rad*6)
    lid = _ramp(rad+.012*np.cos(11*a),(.81,'332830'),(.91,'665457'),(.96,'756468'),
                (1.05,'53434A'),(1.18,'867373'),(1.31,'ABB0AB'),(1.6,'342E38'))
    _grid(head,'orbital folds',eye_pt(y,z,d),_plume('eyelid',through=0,rough=.64),lid,wrap=True)
    for sign in (-1,1):
        u = np.linspace(-1,1,36)
        p = eye_pt(u*.00915,.0011*u+sign*.00755*np.maximum(0,1-u*u)**.60,
                   .0018+.00025*np.sin(5*u))
        _reed(head,'lid margin',p,.00081-.00030*u*u,
              _skin('waterline','423338',.32,.03),sides=8,ref=out)


def _face(head,side):
    ivory = _skin('white facial skin','E1E0D9',.68,.19)
    for points in [
        [(-.057,-.008,-.006),(-.045,-.004,.0015),(-.028,.005,.012),
         (-.014,.013,.018),(.000,.016,.020),(.014,.016,.017)],
        [(-.032,-.018,-.016),(-.021,-.020,-.011),(-.007,-.019,-.007),
         (.005,-.015,.002),(.015,-.010,.007),(.026,-.001,.008),(.033,.005,.006)]]:
        y = np.linspace(points[0][0],points[-1][0],98)[:,None]
        lo,hi = _loft(points)(y)
        u = np.linspace(0,1,23)
        z = lo+(hi-lo)*u+.00050*np.sin(885*y+4*u)+.00022*np.sin(1730*y-6*u)
        z += .00033*np.sin(3950*y+6*u)
        wrinkles = .000070*np.cos(48*u+4*np.sin(188*y))+.000058*np.cos(78*u+1091*y)
        offset = .00164+.00027*np.sin(pi*u)+wrinkles
        _grid(head,'bare cheek',_cheek(y,z,side,offset),ivory)
    _eye(head,side)


def _bill(head):
    # Upper shield narrows into a downward hook over the lower jaw.
    # y, meeting line, width, height up, height down
    f = _loft([(-.112,-.029,.00065,.0007,.0002),(-.108,-.023,.004,.006,.0005),
               (-.098,-.018,.009,.010,.0027),(-.086,-.015,.0125,.013,.0056),
               (-.068,-.013,.0164,.018,.009),(-.054,-.012,.022,.022,.011),
               (-.043,-.013,.022,.020,.011),(-.034,-.015,.019,.012,.009)])
    m = _plume('horn',through=.035,rough=.42)
    for sign in (1,-1):
        y = np.linspace(-.112 if sign>0 else -.105,-.034,78)[:,None]
        a = np.linspace(0,pi,36)
        z,w,h,b = f(y)
        h = h if sign>0 else b
        edge = np.sin(a)
        p = _v(w*np.cos(a)*(1. if sign>0 else .934),y,
               z+sign*(.00016+edge**(.81 if sign>0 else 1.45)*h))
        tint = _ramp(y,(-.112,'978172'),(-.098,'C4B7AF'),(-.079,'CEBDB1'),
                     (-.058,'8A7972'),(-.041,'615454'),(-.034,'796A66'))
        _grid(head,'maxilla' if sign>0 else 'mandible',p,m,
              tint*_col((.65+.45*edge+.045*np.sin(31*a+92*y))*(1 if sign>0 else .87))*
              np.array([1.,.99,1.02] if sign>0 else [1.,.88,1.03]))
    y = np.linspace(-.109,-.044,48)[:,None]
    z,w,h,b = f(y)
    _grid(head,'gape',_v(w*np.linspace(-.99,.99,6),y,z),_skin('mouth','39262A'))
    for sign in (-1,1):
        a = np.arange(44)*tau/44
        t = np.linspace(.005,1.38,14)[:,None]
        y = -.068+.0078*t*np.cos(a)
        theta = .64+.15*t*np.sin(a)+.16*t*np.cos(a)
        z,w,h,_ = f(y)
        off = .00033+.00063*np.exp(-((t-1)/.23)**2)
        p = _v(sign*(w+off)*np.cos(theta),y,z+.00016+(h+off)*np.sin(theta)**.81)
        _grid(head,'naris',p,m,_ramp(t,(0,'261E21'),(.65,'433438'),(.85,'7E6661'),(1,'BAA69B'),(1.36,'8D7769')),wrap=True)


def _crown(head,r):
    def surface(y,a,d):
        z,x,h = _skull(y)
        return _v((x+d)*np.sin(a),y,z+(h+d)*np.cos(a))
    y,a = np.linspace(-.070,.062,90)[:,None],np.arange(84)*tau/84
    core = _ramp(np.cos(a),(-1,'0C242D'),(.12,'07414B'),(.37,'103D60'),(.68,'05689E'),(1,'085291'))
    _grid(head,'crown',surface(y,a,0),_plume('pile',blue=True,through=0,rough=.66),core,wrap=True)
    y0,a0 = np.meshgrid(np.linspace(-.063,.054,53),np.arange(76)*tau/76)
    y0 += r.uniform(-.0018,.0018,y0.shape)
    a0 += r.uniform(-.073,.073,a0.shape)
    x = np.cos(a0)
    keep = (x>.43)|(x<-.51)|(y0>.023)|((y0<-.021)&(x<.09)&(x>-.40))
    y,a = y0[keep,None,None],a0[keep,None,None]
    n = len(y)
    t,u = np.linspace(0,1,4)[None,:,None],np.linspace(-1,1,4)[None,None,:]
    yy = y+t*r.uniform(.004,.010,(n,1,1))
    aa = a+u*r.uniform(.053,.094,(n,1,1))+t*r.uniform(-.05,.05,(n,1,1))
    p = surface(yy,aa,.00030+.00108*t-.00051*u*u)
    c = _ramp(np.cos(a),(-1,'0D2328'),(.15,'035855'),(.59,'026391'),(1,'087FB3'))
    c *= r.uniform(.46,1.68,(n,1,1,1))
    _grid(head,'forehead pin feathers',p,_plume('king blue','barb',True),c,_v(.5+.5*u,t))
    # Short, disordered blue-green velvet at the edges of the facial skin.
    # It follows the skull over the eye and back towards the ear coverts.
    n = 14200
    y = r.uniform(-.061,.053,(n,1))
    a = r.uniform(-pi,pi,(n,1))
    t = np.linspace(0,1,4)
    yy = y+r.uniform(.0024,.0082,(n,1))*t
    aa = a+(.053*np.sin(a)+r.normal(0,.042,(n,1)))*t
    hh = r.uniform(.00053,.00183,(n,1))*t**.8
    p = surface(yy,aa,hh)
    up = _v(np.sin(aa),0,np.cos(aa))
    transverse = _unit(np.cross(up,np.gradient(p,axis=1)))
    c = _ramp(np.cos(a),(-1,'0F2D33'),(-.05,'07564C'),(.33,'074962'),(.55,'076D8A'),(1,'007CB2'))
    pigment = c*r.uniform(.30,1.72,(n,1,1))
    _silk(head,'lore down',p,transverse,.00054*(1-.79*t*t),
          _plume('hackle silk',blue=True,rough=.365),pigment)
    for side in (-1,1):
        _face(head,side)
    _bill(head)
    _nape(head)


def _nape(head):
    # The bottom row of ear coverts overhangs the neck like down. These
    # go with the jaw and turn independently of the blue collar underneath.
    r = np.random.default_rng(129)
    n = 1450
    a = r.uniform(-1.73,1.73,(n,1))
    z = r.uniform(-.030,-.017,(n,1))
    y = .008+.036*np.cos(a)
    start = _cheek(y,z,np.sign(a),-.0007)
    d = _unit(_v(.93*np.sin(a),np.cos(a),0))
    end = start+_v(-.006*np.sin(a),r.uniform(-.003,.006,(n,1)),r.uniform(-.014,-.006,(n,1)))
    t = np.linspace(0,1,5)
    lift = r.uniform(.0014,.004,(n,1))*np.sin(pi*t)
    path = start+_col(t)*(end-start)+d*_col(lift)
    dye = _ramp(t,(0,'062B38'),(.55,'074754'),(1,'10617A'))*r.uniform(.63,1.33,(n,1,1))
    _silk(head,'auriculars',path,np.cross(d,Z),.00062*(1-.92*t*t),
          _plume('hackle silk',blue=True,rough=.365),dye)


def _crest(head,r):
    pivot = np.array([0,.021,.03])
    comb = PC.node('Pavo | crest',head,pivot)
    comb['piece_part'] = 'crest'
    n = 25
    a = np.linspace(-.16,.98,n)+r.uniform(-.061,.061,n)
    spread = r.uniform(-.13,.13,n)
    axis = _unit(_v(spread,np.sin(a),np.cos(a)))
    foot = _v(spread*.049,.008*np.sin(a),-.003+spread*.008)
    length = r.uniform(.076,.089,n)
    def stalk(t):
        return foot[:,None,:]+_col(length[:,None]*t)*axis[:,None,:]+_col(.009*t**2)*Y
    t = np.linspace(0,1,8)
    _reed(comb,'filoplumes',stalk(t),.00056-.00024*t,_plume('quill',rough=.50),
          _ramp(t,(0,'363037'),(.4,'88766B'),(.79,'60525A'),(1,'1F232F')),sides=6)
    normal = _unit(_v(.33*np.sin(a*7),np.cos(a),-np.sin(a)))
    k = 42
    u = np.linspace(-1,1,k)[None,:]+r.uniform(-.036,.036,(n,k))
    height = (.018-.005*u*u)*r.uniform(.83,1.16,(n,k))
    t = np.linspace(0,1,6)
    p = stalk(.86+.115*(1-abs(u)))[:,:,None,:]
    p = p+axis[:,None,None,:]*_col(height[...,None]*t)
    p += normal[:,None,None,:]*_col(u[...,None]*.007*t**.83)
    p += X*_col((r.uniform(-.004,.004,(n,k,1))+.002*u[...,None])*t)
    color = _ramp(t,(0,'161B2A'),(.29,'123245'),(.63,'076DA3'),(.88,'058DA1'),(1,'0A577D'))
    color = color*r.uniform(.6,1.46,(n,k,1,1))
    _silk(comb,'brushes',p,normal[:,None,None,:],.00057*(1-.78*t**5),
          _plume('crest silk',blue=True,rough=.39),color)


# The closed wing slopes back over the true tail. Contours below it
# stay dark between the primaries and the bottle-green shoulder feathers.
_body = _loft([(-.206,.397,.010,.018),(-.156,.398,.102,.112),
               (-.061,.397,.146,.153),(.036,.403,.154,.159),
               (.129,.417,.136,.134),(.213,.429,.100,.099),
               (.301,.432,.047,.059),(.353,.426,.008,.014)])


def _back(y,a,d=0):
    z,w,h = _body(y)
    return _v((w+d)*np.sin(a),y,z+(h+d)*np.cos(a))


def _wings(parent,r,fan):
    y,a = np.linspace(-.205,.352,92)[:,None],np.arange(96)*tau/96
    _grid(parent,'barrel',_back(y,a),_plume('flank',rough=.69),
          _ramp(np.cos(a),(-1,'25232B'),(-.2,'1A1D25'),(.53,'2B3832'),(1,'285337')),wrap=True)
    # Lesser coverts turn green in the light between breast and folded wing.
    # They run across the join, independently of the short mantle feathers.
    patch = np.random.default_rng(793)
    for side in (-1,1):
        n = 370
        t,u = np.linspace(0,1,6)[None,:,None],np.linspace(-1,1,5)[None,None,:]
        y = patch.uniform(-.179,-.073,(n,1,1))
        a = patch.uniform(.49,2.03,(n,1,1))
        yy = y+t*patch.uniform(.032,.061,(n,1,1))
        aa = side*(a+.11*u+.18*t)
        h = (.002+.006*t-.0013*u*u)*_ss(-.018,-.11,yy)
        col = _ramp(a,(.54,'506B3D'),(.89,'205746'),(1.25,'104A4B'),
                    (1.62,'104661'),(1.92,'142343'))
        col = col*_col((.5+.8*t-.15*u*u)*patch.uniform(.74,1.5,(n,1,1)))
        _grid(parent,'lesser coverts',_back(yy,aa,h),_plume('lesser','barb',True,.07,.48),
              col,_v(.5+.5*u,t))
    # Small dark-edged golden scales on mantle, then barred vermiculation.
    for name,pattern,count,start,dy,limit,width,length in [
        ('mantle','mantle',22,-.137,.016,.70,.036,.053),
        ('scapulars','barred',10,-.105,.035,1.46,.054,.102),
        ('blue band','barb',7,-.118,.042,1.88,.050,.099)]:
        rows = []
        for i in range(count):
            y = start+i*dy
            lo = 0 if name=='mantle' else .62 if name=='scapulars' else 1.45
            num = round((limit-lo)*_body(y)[1]/(.57*width))+1
            for side in [-1,1]:
                for j in range(num):
                    a = (j+.32+.4*(i%2))/num*(limit-lo)+lo
                    rows.append((y,side*a))
        y,a = np.array(rows).T[:,:,None,None]
        n = len(y)
        rnd = lambda k: r.uniform(-k,k,(n,1,1))
        y += rnd(.18*dy)
        a += rnd(.043)
        u,t = np.linspace(-1,1,7)[None,None,:],np.linspace(0,1,8)[None,:,None]
        yy = y + t*length*(1+rnd(.16))-.009*u*u
        aa = a+width*.55*u*(1+rnd(.11))/_body(y)[1]+t*(rnd(.084)+.09*np.sign(a))
        d = .004+.009*t-.003*u*u
        if name=='mantle':
            d = .003+.005*t-.0015*u*u
        if name=='blue band':
            d -= .004
        color = np.ones((n,1,1,3))*(1+_col(rnd(.18)))
        if name=='blue band':
            color *= _ramp(abs(a), (1.45,'0D6472'),(1.62,'114284'),(1.79,'172D46'),(1.91,'171E23'))
        v = t
        if pattern=='barred':
            # Vary the width, phase and slant of each feather's bars.
            v = t+(1-t)*t*(patch.uniform(-.62,.62,(n,1,1))+u*patch.uniform(-.52,.52,(n,1,1)))
        _grid(parent,name,_back(yy,aa,d),_plume(name,pattern,blue=name=='blue band',
              rough=.52 if name=='scapulars' else .43),color,_v(.5+.5*u,v))
    for side in (-1,1):
        a = np.linspace(0,1,14)[:,None,None]
        u,t = np.linspace(-1,1,6)[None,None,:],np.linspace(0,1,11)[None,:,None]
        q = a+u*.094
        extent = .394+.064*np.sin(pi*a)-.076*a
        y = -.077+t*extent+r.uniform(-.009,.009,a.shape)
        x = side*(.131-.069*t**1.5+.016*np.sin(t*pi)-.031*q+.004*u*u)
        z = .406-.068*q-.065*t+.069*(1-q)*t**2+.011*np.sin(pi*t)
        if fan:
            # During display the primaries open below the coverts. Each
            # successively shorter blade shows a rusty outer web.
            run = .145+.061*np.sin(2.13*a)+.014*np.sin(13*a+side)
            x = side*(.119+.041*t+.012*np.sin(pi*t)
                      +(.050-.091*q)*t+.0025*u*u+.005*t*side)
            y = -.072+.17*t+.076*q*t+.008*np.sin(8*a+side)+.025*u*t
            z = .416-.041*q-t*run+.004*np.sin(8*q+2*side)
        color = _ramp(a,(0,'181F2B'),(.43,'25212A'),(.51,'7A4224'),(.69,'B96838'),(1,'8C4724'))
        if fan:
            color = _ramp(a,(0,'141B25'),(.16,'262128'),(.25,'914825'),(.54,'BF7038'),(1,'663521'))
        color *= _col(r.uniform(.77,1.15,a.shape))
        _grid(parent,'cinnamon flights',_v(x,y,z),_plume('remiges','barb',rough=.60),
              color*_col(1-.33*u*u),_v(.5+.5*u,t))


def _feet(parent):
    r = np.random.default_rng(272)
    shank = _skin('tarsus','786453',.69,.18)
    scute = _plume('scutes',through=0,rough=.64)
    nail = _skin('claws','46382F',.40,.065)
    for s in (-1,1):
        foot = np.array([s*(.073+s*.013),.007+s*.043,.0097])
        heel = np.array([s*.063,.041+s*.018,.180+s*.007])
        hip = np.array([s*.073,-.017,.312])
        t = np.linspace(0,1,43)
        v = _col(t)
        p = (1-v)*foot+v*heel
        radius = .0104+.0046*np.exp(-((t-.97)/.11)**2)+.0037*np.exp(-(t/.14)**2)
        _reed(parent,'tarsus',p,radius,shank,sides=16)
        # The upper leg disappears into the trouser feathers.
        _reed(parent,'hock',(1-v)*heel+v*hip,.013+.030*t**1.74,
              _plume('flank'),_ramp(t,(0,'877265'),(.26,'69564C'),(.61,'332D2B'),(1,'231E20')),14)
        n = 1300
        t0 = r.uniform(.05,.69,(n,1))
        a = r.uniform(0,tau,(n,1))
        taper = t0 + r.uniform(.12,.27,(n,1))*np.linspace(1,0,4)
        d = _v(np.sin(a),np.cos(a),0)
        width = .013+.030*taper**1.74+r.uniform(-.0006,.0021,(n,1))
        p = heel+_col(taper)*(hip-heel)+d*_col(width)
        c = _ramp(taper,(.05,'887865'),(.31,'5C5145'),(.50,'2D2827'),(.84,'1B2025'))
        _silk(parent,'trousers',p,np.cross(d,Z),np.linspace(.0016,.0002,4),_plume('flank'),
              c*r.uniform(.63,1.33,(n,1,1)))
        u = np.linspace(0,1,115)
        a = np.linspace(-1.94,1.94,16)[None,:]
        tp = u[:,None]
        # The long shields on the front narrow into pebbled, uneven
        # scutes at the sides of each tarsus.
        phase = tau*((22+s)*tp+.183*np.cos(1.65*a)+.206*np.sin(tp*37+2*s)
                   +.102*np.sin(3*a+tp*63)+.086*np.sin(7*a+tp*59*s))
        flank = _ss(.58,1.53,abs(a))
        phase += 1.59*flank*np.sin(13*a+np.cos(tp*45))
        d = np.interp(tp,t,radius)+.00031+.00029*np.sin(phase)
        p = foot+_col(tp)*(heel-foot)+_v(d*np.sin(a),-d*np.cos(a),0)
        col = _ramp(np.sin(phase),(-1,'806C5F'),(-.33,'937E6C'),(.74,'A68E79'),(1,'B29C85'))
        col *= _col(.91+.078*np.sin(tp*22+a)+.08*np.cos(a*7+tp*74+s)
                    +.12*flank*np.sin(8*a+tp*125))
        _grid(parent,'scales',p,scute,col)
        tip = foot*.42+heel*.58
        _reed(parent,'spur',tip+v*np.array((s*.006,.034,.008))+.01*v*v*Z,
              .0068*(1-.99*t),nail,sides=9)
        for j,(angle,length) in enumerate([(-.63,.079),(.06,.112),(.72,.089),(2.95,.047)]):
            a = angle*s+.08*s
            d = np.array([sin(a),-cos(a),0])
            across = np.cross(Z,d)
            base = foot+(j==3)*Z*.003*(1-v)**2
            zz = .00062*np.cos(t*3*pi)-.005*t-.00075*np.sin(pi*t)
            pos = base+length*v*d+_col(zz)*Z+(.005*s*v*v)*across
            radius = .0082-.0039*t+.0008*np.sin(5*pi*t)
            _reed(parent,'toe',pos,radius,shank,ref=across,sides=10)
            a = np.linspace(-1.55,1.55,8)
            ridges = np.sin(t[:,None]*tau*11+.52*np.cos(2*a))
            w = radius[:,None]+.00041+.00039*ridges
            p = pos[:,None,:]+_col(w*np.cos(a))*Z+_col(w*np.sin(a))*across
            _grid(parent,'toe scales',p,scute,_ramp(ridges,(-1,'776355'),(.68,'B39982'),(1,'BFAA97')))
            _reed(parent,'nail',pos[-1]+.018*v*d+.0008*v*Z-.00470*v*v*Z,
                  .0041*(1-.96*t),nail,sides=9,ref=across)


def build(pose='rest'):
    if pose not in ('rest','fan'):
        raise ValueError('pose must be rest or fan')
    start = perf_counter()
    root,parent = PC.token('peacock')
    r = np.random.default_rng(385)
    _feet(parent)
    _wings(parent,r,pose=='fan')
    _bib(parent,r)
    head = PC.node('Pavo | head',parent,HEAD)
    head['piece_part'] = 'head'
    _crown(head,r)
    _crest(head,r)
    _train(parent,r,pose=='fan')
    root['display'] = pose
    root['build_seconds'] = perf_counter()-start
    print('PAVO',pose,'build %.3fs'%root['build_seconds'],flush=True)
    return root


def instance(root):
    """Linked copy for a fixed pose or a synchronized crowd. Mesh data,
    maps and breath keys are shared. Use build() for independent acting.
    """
    parts = [root,*root.children_recursive]
    copies = {o:K.link(o.copy()) for o in parts}
    for o in parts[1:]:
        copies[o].parent = copies[o.parent]
    return copies[root]


def look(root,beat):
    """Two visual fixations with a delayed crest and one quiet inhalation."""
    parts = {o.get('piece_part'):o for o in root.children_recursive if 'piece_part' in o}
    f = beat*14
    def turn(f):
        return -11+45*PC.ease(2.8,6.6,f)-3*PC.ease(6.6,9,f)-54*PC.ease(14.4,18.1,f)+4*PC.ease(18.1,21.1,f)
    head = parts['head']
    yaw = turn(f)
    dip = 4.1*PC.bell(f-5.3,1.7)+5.2*PC.bell(f-16.5,1.6)
    tilt = -4*PC.ease(4,7,f)+7*PC.ease(15,19,f)
    head.rotation_euler = (radians(dip+tilt),radians(.23*dip),radians(yaw))
    head.location = HEAD+np.array([.00027*yaw,-.0012*dip,-.0008*dip])
    lag = (turn(f-1.25)-yaw)*.55-(turn(f-3)-turn(f-1.25))*.14
    parts['crest'].rotation_euler = (radians(-dip*.7),radians(-lag*.48),radians(lag))
    for o in root.children_recursive:
        if o.type=='MESH' and o.data.shape_keys:
            keys = o.data.shape_keys.key_blocks
            keys['Inhale'].value = PC.ease(1,12,f)*(1-PC.ease(12,27,f))
            keys['Reach'].value = (yaw*.72+turn(f-.87)*.28)/35
    return root


def _saddle(parent):
    # In display the short coverts of the rump stand upright behind the
    # neck. Their gold edges form a little green shield over the quills.
    r = np.random.default_rng(1207)
    rows = []
    for i in range(19):
        h = i/18
        span = .110+.046*np.sin(pi*h**.84)-.064*h**5
        count = round(span*2/.012)
        for j in range(count):
            u = 2*(j+.29+.4*(i%2)+r.uniform(-.22,.22))/count-1
            rows.append((span*u,.47+h*.224-(h**3)*.064*u*u+r.uniform(-.003,.003)))
    x,z = np.array(rows).T[:,:,None,None]
    q = np.linspace(-1,1,6)[None,None,:]
    t = np.linspace(0,1,7)[None,:,None]
    rnd = lambda low,high: r.uniform(low,high,x.shape)
    xx = x+q*rnd(.010,.015)+t*(.089*x+rnd(-.006,.006))
    zz = z+t*rnd(.028,.041)-.003*q*q
    yy = .027+.115*(z-.47)+2.1*xx*xx-.009*t+.0018*q*q
    c = _ramp(zz,(.47,'6296BC'),(.53,'BCD5C8'),(.61,'E0E2B0'),(.72,'A2D097'))
    c *= _col(rnd(.61,1.42)*(.78+.44*t))
    _grid(parent,'saddle',_v(xx,yy,zz),_plume('rump','mantle',rough=.41),
          c*_col(.86+.21*np.cos(4*q)),_v(.5+.5*q,t))


def _train(parent,r,fan):
    """Upper coverts. The longest, forked swords open behind the ocellated
    ranks. In repose the same shafts stack on top of one another, following
    the arched rump and draping down behind the disc.
    """
    if fan:
        _saddle(parent)
    stems = []
    for i,count in enumerate([30,27,24,21,19,17,15,13,11,9,7]):
        extent = radians(95.5 if i==0 else 92+i*.32)
        step = extent*2/count
        for j in range(count):
            a = -extent+step*(j+.36+.26*(i%2)+r.uniform(-.16,.16))
            length = (1.555-i*.119)*r.uniform(.975,1.025)*(1-.078*np.sin(a)**2)
            stems.append((a,length,i))
    # A short trailing row under the horizontal edges.
    for side in (-1,1):
        for i in range(1,13):
            stems.append((side*radians(95.3+5*i/12+r.uniform(-.8,.8)),1.37-i*.09,1+i*.75))
    a,length,rank = np.array(stems).T[:, :,None]
    n = len(a)
    rnd = lambda x,y: r.uniform(x,y,(n,1))
    sword = rank==0
    phase = rnd(-pi,pi)
    scale = rnd(.76,1.075)*(1-.032*rank)
    w = (.026+.058*length**.41)*rnd(.81,1.12)
    twist = rnd(-.52,.52)
    bank = rnd(-.22,.22)
    scatter = rnd(-1,1)
    def plume(t):
        # Local frame, with curvature along each shaft as well as yaw.
        sa,ca = np.sin(a),np.cos(a)
        drift = .014*np.sin(t*5+phase)*t+.030*t*t*scatter
        if fan:
            distance = length*t
            drift += (.061*sa*ca+.017*scatter)*t*(1-t)*4
            x = distance*sa+drift*ca+.054*sa*(1-t)
            z = .417+distance*ca-drift*sa-.041*t*sa**2
            y = .293-.022*rank+.11*t-.22*t*t*sa**2+.022*np.sin(pi*t+phase)*t
            d = _unit(_v(sa,.093-.44*t*sa**2,ca-.032*sa**2))
            side = _unit(_v(ca,-.33*sa*ca*t,-sa))
            normal = _unit(np.cross(side,d))
            turn = bank+twist*t**2
        else:
            # The longest lie below the shorter ones, arching clear of the feet.
            distance = length*t
            y = .244-.009*rank+distance*(1+.060*scatter)
            x = sa*(.061+.059*np.sin(1.92*distance)+.025*t)+drift*.76
            decay = np.exp(-1.95*(distance+.04)**2)
            z = .037+.382*decay+(.0053+.004*t)*rank+.013*scatter*t
            z += (.049*(1-sa**2)+.011*np.sin(4*t+phase))*decay
            slope = -1.78*(distance+.04)*decay
            d = _unit(_v(.11*sa*np.cos(2*distance),1,slope))
            side = _unit(_v(1,-d[...,0]/d[...,1],0))
            normal = _unit(np.cross(side,d))
            turn = -sa*1.17+twist*t+.31*bank
        u = side*_col(np.cos(turn))+normal*_col(np.sin(turn))
        return _v(x,y,z),d,u,_unit(np.cross(u,d))
    t = np.linspace(0,1,27)[None,:]
    p,d,u,v = plume(t)
    shaft = _ramp(t,(0,'877756'),(.17,'DDD0A9'),(.48,'B9AC82'),(.80,'887743'),(1,'624431'))
    radius = (.0042-.00372*t)*(.86+.12*length)
    if fan:
        shaft = _ramp(t,(0,'B1A085'),(.19,'FEF7EA'),(.56,'FAEDD7'),(.84,'BDAD83'),(1,'64472F'))
        radius *= 1+.30*np.sin(pi*t)
    _reed(parent,'rachides',p,radius,
          _plume('quill'),shaft,sides=6,ref=Y if fan else Z)

    # Individual tapered barbs, lighter at a kink, the distal comb lifts
    # away from the plane of the ocellus so light shows through it.
    count = 166 if fan else 100
    for sign in (-1,1):
        base = np.linspace(.022,.993,count)[None,:]+r.uniform(-.0028,.0028,(n,count))
        p,d,u,v = plume(base)
        to_end = (1-base)*length
        fall = _ss(-.016,.164,to_end)
        close = _ss(.10,.012,to_end)
        across = sign*w*fall*(.73+.33*np.sin(pi*base)+.16*np.sin(20*base+phase))
        across += sign*.046*close*scale
        across *= r.uniform(.65,1.21,(n,count))
        longitudinal = (.135+.06*np.sin(5*base+phase))*r.uniform(.70,1.19,(n,count))
        longitudinal *= (.54+.46*fall)*(.72+.26*length)
        lift = r.uniform(-.016,.016,(n,count))+.019*np.sin(16*base+phase)
        t = np.linspace(0,1,6)
        lateral = across[...,None]*(1.31*t-.31*t*t)
        rise = longitudinal[...,None]*(.61*t+.39*t*t)
        wave = lift[...,None]*t*t+.0035*np.sin(base[...,None]*47+t*6)*t
        path = (p[:,:,None,:]+u[:,:,None,:]*_col(lateral)+d[:,:,None,:]*_col(rise)
                +v[:,:,None,:]*_col(wave))
        if not fan:
            # Bend loose ends forward where the resting train brushes
            # the tile, including a little clearance for ribbon thickness.
            z = path[...,2]
            hit = np.maximum(-PC.PLINTH+.023-z,0.)
            path[...,1] += .61*hit*hit/(hit+.025)
            z += hit*hit/(hit+.018)
        normal = _unit(_col(longitudinal)*u-_col(across)*d)
        value = .57+.24*np.sin(8*base+phase)+.21*np.cos(base*21+2*phase)
        value += r.uniform(-.25,.25,(n,count))
        dye = _ramp(value,(0,'3A282B'),(.18,'724532'),(.33,'A47C49'),(.5,'788837'),
                    (.64,'419052'),(.78,'157553'),(1,'95AB45'))
        dye = dye[:,:,None,:]*_col(.62+.49*np.sin(t*2.5)+.15*np.cos(t*15))
        width = (.00175+.00056*np.sin(base*18+phase))*r.uniform(.75,1.24,(n,count))
        _silk(parent,'aftershafts',path,normal[:,:,None,:],width[...,None]*(1-.95*t**2),
              _plume('bronze silk',rough=.415,through=.20),dye)
    # The eye is a curved dense part of the vane. The free ends around
    # it are the same 3D barbs that begin below on the shaft.
    p,d,u,v = plume(1-.012/length)
    q,t = np.linspace(-1,1,9)[None,None,:],np.linspace(-1,1,11)[None,:,None]
    size = scale[:,:,None]
    dx = .067*q*size*(.92+.17*t)*rnd(.90,1.09)[:,:,None]
    dy = .168*(t-.51)*size*rnd(.94,1.13)[:,:,None]
    dz = (.008*(1-q*q)+.003*np.sin(t*pi)+q*(t-.48)*twist[:,:,None]*.043)*size
    pts = p[:,None]+u[:,None]*_col(dx)+d[:,None]*_col(dy)+v[:,None]*_col(dz)
    if not fan:
        hit = np.maximum(-PC.PLINTH+.023-pts[...,2],0.)
        pts[...,2] += hit*hit/(hit+.018)
    # The edge of the eye frays along different barbs on each shaft.
    offset = (rnd(-.071,.071)[:,:,None]*(1-q*q)*np.sin(t*pi)
             +rnd(-.044,.044)[:,:,None]*np.sin(4*t+q)*q)
    chart = _v(.5+.5*q+offset,t+q*(1-t)*t*rnd(-.26,.26)[:,:,None])
    dye = _v(rnd(.72,1.24),rnd(.81,1.19),rnd(.84,1.36))[:,None]
    _grid(parent,'ocelli',pts[~sword[:,0]],_plume('iris vanes','ocellus',rough=.436,through=.14),
          dye[~sword[:,0]],chart[~sword[:,0]])
    # Crescent-shaped ends of the longest rank.
    cut = sword[:,0]
    for sign in (-1,1):
        t = np.linspace(0,1,12)[None,:,None]
        q = np.linspace(-1,1,4)[None,None,:]
        tip = p[:,None]+u[:,None]*_col(sign*size*.044*t)
        tip = tip+d[:,None]*_col(.055*size*t**1.9+.011*q*(1-t))
        _grid(parent,'forks',tip[cut],_plume('sword','barb',rough=.42),
              _ramp(t,(0,'4B4B2E'),(.47,'226754'),(1,'223E39')),_v(q*.5+.5,t))


