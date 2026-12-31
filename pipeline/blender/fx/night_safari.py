"""Closed swept shells for the three Mandai studies. Coordinates in .001 board units.

A shell can be a muscle, many thousands of tapered guard hairs, or a batch
of horn plates. Point colours stay on the mesh. Each component has a chart
of its own, split at the seam, with the ends on separate islands.
"""
import bpy
import numpy as np
from numpy import pi, cos, sin
import kit as K
from models.monitor import xyz, unit, mix, spline, smooth, bell, tint, mesh, key, Chart
from models.peacock import _col as col, _ramp as ramp

X,Y,Z = np.eye(3)
tau = 2*pi


def surface(label, rough=.55, spec=.28, grain=.08, freq=1200, coat=0., sheen=0., sss=0.):
    m = K.mat('Mandai | '+label,'#664B39',rough=rough,spec=spec,ao=.38,ao_dist=.012,
              bump=grain,bump_scale=freq,coat=coat,coat_rough=.14,sheen=sheen,sss=sss)
    nodes, links = m.node_tree.nodes,m.node_tree.links
    if not nodes.get('Pelt'):
        attr = nodes.new('ShaderNodeVertexColor')
        attr.name,attr.layer_name = 'Pelt','Scutes'
        base = next(n for n in nodes if n.type=='RGB')
        for link in list(base.outputs[0].links):
            links.new(attr.outputs[0],link.to_socket)
        if grain:
            next(n for n in nodes if n.type=='BUMP').inputs['Distance'].default_value = .0015
        nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = .0025
    return m


def joint(parent,name,pos=(0,0,0)):
    o = K.link(bpy.data.objects.new(name,None))
    o.parent = parent
    o['home'] = list(map(float,pos))
    o['piece_part'] = name
    o.location = .001*(np.asarray(pos)-origin(parent))
    return o


def origin(parent):
    return np.array(parent.get('home',(0,0,0))) if parent else np.zeros(3)


def shell(parent,label,p,m,hue,reverse=False):
    """[...,rings,section,xyz], with the section running CCW looking upstream."""
    p = np.asarray(p)
    c = np.broadcast_to(tint(hue) if isinstance(hue,str) else hue,p.shape)
    rows,sides = p.shape[-3:-1]
    p = p.reshape(-1,rows,sides,3)-origin(parent)
    n = len(p)
    idx = np.arange(n*rows*sides,dtype='i').reshape(n,rows,sides)
    j = np.roll(idx,-1,axis=2)
    side = np.stack([idx[:,:-1],j[:,:-1],j[:,1:],idx[:,1:]],-1).reshape(-1,4)
    caps = np.concatenate([idx[:,0,::-1],idx[:,-1]])
    faces = [side,caps]
    if reverse:
        faces = [f[:,::-1] for f in faces]
    o = mesh(parent,label,p,faces,m,c)
    o.name = o.data.name = 'Mandai | '+label
    o['piece_part'] = label
    uv = o.data.uv_layers.new(name='Surface')
    # The two end caps take a narrow strip above a full-length chart.
    size = int(np.ceil(np.sqrt(n)))
    i = np.arange(n,dtype='i')
    tile = np.stack((i%size,i//size),-1).astype('f')[:,None,:]
    u,v = np.meshgrid(np.linspace(.012,.988,sides+1),np.linspace(.012,.812,rows))
    grid = np.stack([u,v],-1)
    rect = np.stack((grid[:-1,:-1],grid[:-1,1:],grid[1:,1:],grid[1:,:-1]),-2)
    a = np.arange(sides)*tau/sides
    circle = .08*np.stack([cos(a),sin(a)],-1)
    if reverse:
        rect,circle = rect[...,::-1,:],circle[::-1]
    coords = np.concatenate([(tile+rect.reshape(1,-1,2)).reshape(-1,2),
                             (tile+circle+(.24,.90)).reshape(-1,2),
                             (tile+circle+(.76,.90)).reshape(-1,2)])
    uv.data.foreach_set('uv',np.asarray(coords/size,'f').ravel())
    return o


def capsule(center,radii,n=24,k=32,axes=None):
    v = np.linspace(-1.555,1.555,n)[:,None]
    a = np.arange(k)*tau/k
    d = xyz(cos(v)*cos(a),cos(v)*sin(a),sin(v))*np.asarray(radii)[...,None,None,:]
    if axes is not None:
        d = d@np.asarray(axes)
    return np.asarray(center)[...,None,None,:]+d


def oval(parent,label,center,radii,m,hue,axes=None,n=18,k=28):
    return shell(parent,label,capsule(center,radii,n,k,axes),m,hue)


def swept(path,radius,k=12,ref=X,depth=None):
    path = np.asarray(path)
    t = unit(np.gradient(path,axis=-2))
    b = unit(np.cross(t,ref))
    w = np.cross(b,t)
    a = (np.arange(k)*tau/k)[:,None]
    return (path[...,None,:] + col(col(radius))*w[...,None,:]*cos(a)
            + col(col(radius if depth is None else depth))*b[...,None,:]*sin(a))


def wire(parent,label,path,radius,m,hue,k=9,ref=X,depth=None):
    p = swept(path,radius,k,ref,depth)
    if not isinstance(hue,str) and np.ndim(hue)==p.ndim-1:
        hue = hue[...,None,:]
    return shell(parent,label,p,m,hue)


def stroke(parent,label,points,radii,m,hue,k=9,n=24,ref=X):
    d = np.linspace(0,len(points)-1,n)
    line = spline(np.column_stack([np.arange(len(points)),points]),d)
    r = np.interp(d,np.linspace(0,len(points)-1,len(radii)),radii)
    return wire(parent,label,line,r,m,hue,k,ref)


def eye(parent,label,center,normal,width,height,iris,margin,slant=.08,pupil=.54):
    """Compound eyelid margins over a wet corneal dome, radial iris fibres."""
    front = unit(np.array(normal,dtype=float))
    side = unit(np.cross(Z,front))
    up = np.cross(front,side)
    def at(u,v,d):
        return center+col(u)*side+col(v+slant*u)*up+col(d)*front
    a = np.arange(80)*tau/80
    r = np.linspace(.003,1.1,31)[:,None]
    r2 = r+.013*sin(19*a)+.008*sin(31*a)
    fibre = 1+.19*sin(39*a+r)+.1*sin(21*a-r)+.12*cos(16*a)
    dye = ramp(r2,(0,'09070B'),(pupil-.02,'0B090D'),(pupil+.025,iris[0]),
               (.78,iris[1]),(.94,iris[0]),(1,'190F12'))*col(fibre)
    p = at(r*width*cos(a),r*height*sin(a)*(1-.15*cos(a)**2),width*(.33-.44*r*r))
    shell(parent,label+' iris',p,surface('cornea',.115,.46,0,coat=.27),dye,True)
    for sign in [-1,1]:
        u = np.linspace(-.988,.988,36)
        v = sign*(1-u*u)**.62
        line = at(width*u,height*v,width*(.01+.047*v))
        wire(parent,label+' lid',line,width*(.136-.073*u*u),surface('waterline',.30),margin,10,front)


def finish(root):
    count = 0
    for o in root.children_recursive:
        if o.type!='MESH':
            continue
        me = o.data
        count += len(me.loops)-2*len(me.polygons)
        assert me.uv_layers and 'piece_part' in o
    root['triangles'] = count
    print('FRAME',root.name,count,'triangles',flush=True)
    return root


# Set dressing for the forest clearing. Only the scene calls these functions.
def tram():
    """Empty open-sided train on the rise behind the trees."""
    brass = K.mat('ochre rails','#BC8946',rough=.38,metal=.51,ao=.24,ao_dist=.03)
    timber = K.mat('tram livery','#66351B',rough=.44,coat=.23,ao=.36,ao_dist=.02)
    canvas = K.mat('khaki awning','#B89561',rough=.68,bump=.13,bump_scale=320)
    rubber = K.mat('tyres','#171419',rough=.72)
    light = K.mat('tram lamps','#FFE2A6',glow='#FFB955',glow_k=6,ao=0)
    whole = joint(None,'Forest tram')
    def child(obj):
        obj.parent = whole
        return obj
    for i in range(3):
        x = .388*i
        child(K.box((.364,.16,.059),(x,0,.075),timber,.011))
        child(K.box((.39,.19,.025),(x,0,.239),canvas,.01))
        child(K.box((.384,.19,.008),(x,0,.228),brass,.003))
        for d in [-1,1]:
            for s in [-1,1]:
                child(K.cyl(.039,.021,(x+d*.119,.075*s,.039),rubber,.004,seg=18,
                            name='tram wheel')).rotation_euler.x = pi/2
        for j in range(5):
            u = x+(j-2)*.084
            child(K.box((.006,.006,.131),(u,-.073,.165),brass,.002))
            child(K.box((.006,.006,.131),(u,.073,.165),timber,.002))
            if j==4: continue
            child(K.box((.017,.139,.067),(u+.068,0,.132),timber,.007))
            child(K.box((.064,.132,.013),(u+.037,0,.114),canvas,.005))
            child(K.box((.023,.018,.012),(u+.041,-.072,.219),light,.005))
        lamp = K.light('AREA',(x,0,.214),(x,0,.079),k=.24,size=.287,size_y=.072,
                       color=(1.,.43,.16))
        child(lamp)
    child(K.box((.087,.152,.097),(-.194,0,.098),timber,.015))
    for y in (-.057,.057):
        child(K.box((.01,.028,.021),(-.237,y,.102),light,.005))
    return K.at(whole,(-.79,1.126,.46),(0,0,-.14),.83)


def tree(root,x,y,r,seed):
    """A fluted dipterocarp with sail-shaped roots and lianas."""
    rng = np.random.default_rng(seed)
    trunk = surface('wet dipterocarp bark',.61,.25,.58,85)
    v = np.linspace(0,1,58)[:,None]
    a = np.arange(78)*tau/78
    z = 2350*v-85
    phi = a+v*.57+.044*sin(17*v+3*a)
    rr = r*(1+.052*sin(7*phi)+.037*cos(13*phi)+.025*sin(22*phi)-.29*v
            +(.62+.38*cos(6*phi))*np.exp(-v*11))
    p = xyz(x+rr*cos(a)+v*114*sin(seed),y+rr*sin(a)+v*130*cos(seed),z)
    hue = ramp(.4+.15*cos(8*phi)+.08*sin(26*phi)+.18*sin(17*phi+21*v),
               (0,'1E1818'),(.44,'4D392C'),(.76,'716254'),(1,'877D6A'))
    shell(root,'fluted bole',p,trunk,hue)
    for i in range(6):
        a = i*tau/6+rng.normal(0,.19)
        d = np.array([cos(a),sin(a),0])
        t = np.linspace(0,1,21)
        # Upright flanges taper into the soil. Keeping sections vertical
        # avoids rolling the high ridge out over itself at the trunk.
        side = np.cross(Z,d)
        path = (x,y,-32)+col(r*(.45+3.23*t))*d
        path += col((sin(t*6+i)-sin(i))*r*.18)*side
        h = r*(.04+.64*(1-t)+3.98*(1-t)**2.45)*(1+.036*sin(12*t+i))
        b = np.arange(24)*tau/24
        f = .5+.5*sin(b)
        width = r*(.63-.59*t[:,None])*(1.19-.94*f)
        p = path[:,None,:]+col(h[:,None]*f)*Z+col(width*cos(b))*side
        tone = .72*f+.15*sin(13*b+9*t[:,None])+.12*sin(6*b+19*t[:,None])
        shell(root,'buttress',p,trunk,ramp(tone,(0,'2A241E'),(.42,'483830'),(.85,'766456')))
    for i in range(4):
        a = rng.uniform(0,tau)
        d = np.array([cos(a),sin(a),0])
        path = [(x,y,900+i*232),(x,y,1110+i*204)+d*152,
                (x,y,1270+i*191)+d*430,(x,y,1510+i*165)+d*745]
        if seed==74 and i==0:
            path = [np.asarray(p)+Z*v for p,v in zip(path,(0,114,181,220))]
        stroke(root,'bough',path,[r*.56,r*.43,r*.24,6],trunk,'594639',n=20,ref=Z)
    for i in range(6):
        v = np.linspace(0,1,35)
        a = v*6+i*2
        path = xyz(x+r*(1.22*cos(a)+.4),y+r*(sin(a)-.54),z.min()+v*1720)
        wire(root,'liana',path,3+i,trunk,'55452C' if i%2 else '485026',6)



def bank(x,y):
    basin = np.hypot((x+.213+.032*sin(17*y))/.552,(y+.936+.047*cos(12*x))/.542)
    basin += .19*smooth(.18,.318,x)*bell(y+.77,.22)
    z = -.102+.177*smooth(.67,1.15,basin)
    # The far side climbs in two terraces, with a narrow path for the tram.
    # The cat follows the lower shelf. The elephant's four soles and its
    # branch share the higher eastern shelf, away from the tram approach.
    east = smooth(.021,.101,x)*smooth(-.36,-.164,y)
    rise = .17*smooth(-.06,.17,x)
    z += .12*np.maximum(smooth(.274,.605,y),east)+.265*smooth(.874,1.044,y-rise)
    z += .078*smooth(.77,1.5,np.abs(x)) + .036*smooth(1.12,1.42,y)
    noise = .012*sin(14*y+3*cos(6*x))*cos(18*x+3*y)+.004*sin(50*x+13*y)*sin(49*y)
    z += noise*(.08+.92*smooth(.55,1.,np.abs(x))+.84*bell(basin-.99,.27))
    return z


def pool(root,rng):
    from models.peacock import _grid
    x,y = np.meshgrid(np.linspace(-1.5,1.5,242),np.linspace(-1.635,1.5,252))
    z = bank(x,y)
    soil = K.mat('rain-darkened earth','#70513A',rough=.55,bump=.47,bump_scale=101,
                 coat=.07,coat_rough=.39,ao=.56,ao_dist=.035)
    _grid(root,'forest floor',xyz(x,y,z),soil)
    x,y = np.meshgrid(np.linspace(-.91,.5,250),np.linspace(-1.51,-.295,241))
    r = np.hypot(x+.04,y+.92)
    z = .028+.00014*sin(72*x-18*y)
    # Quadrature pairs let a slight breeze run across the real reflection.
    # The surface is fixed at the bank as the capillary ripples pass.
    wind = 50*y+2*sin(14*x)
    envelope = smooth(.046,-.046,bank(x,y))
    rings = .00021*bell(r-.18,.154)*envelope
    swell = .00045*envelope
    water = K.mat('blackwater','#0A3440',rough=.052,spec=.65,ior=1.337,trans=.34,ao=0,coat=.24)
    pond = _grid(root,'waterhole',xyz(x,y,z),water)
    for name,dz in [('r0',rings*sin(123*r)),('r1',rings*cos(123*r)),
                    ('w0',swell*sin(wind)),('w1',swell*cos(wind))]:
        key(pond,name,xyz(x,y,z+dz)*1000.)
    a = rng.uniform(0,tau,170)
    r = rng.normal(1.04,.116,len(a))
    x = -.213+cos(a)*.552*r
    y = -.936+sin(a)*.542*r
    x -= .032*sin(17*y)
    y -= .047*cos(12*x)
    size = rng.uniform(.013,.080,len(x))**1.12
    size *= 1-.65*bell(y+.40,.088)*smooth(-.36,.12,x)
    # Bare landing places along the bank, including the final pair
    # of forepaws and both the small plantigrade feet beside the pool.
    for px,py in [(-.168,-.339),(-.024,-.273),(.321,-.721),(.363,-.828)]:
        size = np.minimum(size,np.maximum(.002,(np.hypot(x-px,y-py)-.05)*.62))
    centres = xyz(x,y,bank(x,y)-size*.13)
    p = capsule(centres,xyz(size*1.42,size,size*.66),9,14)
    p += rng.normal(0,.064,p.shape)*size[:,None,None,None]
    shell(root,'damp cobbles',p*1000,surface('river stone',.395,.29,.36,165,coat=.14),
          ramp(rng.random((len(size),1,1)),(0,'262025'),(.7,'675246'),(1,'978877')))
    return pond


def ripples(pond,t):
    keys = pond.data.shape_keys.key_blocks
    w = (t-52/14)*1.61
    keys['r0'].value = cos(2.3*w)
    keys['r1'].value = -sin(2.3*w)
    keys['w0'].value = cos(w)
    keys['w1'].value = -sin(w)


def forest(root,rng):
    from models import plants as P
    for i,(x,y,r) in enumerate([(-1.08,-.36,.194),(.96,-.32,.164),(-.87,.64,.124),
                                (1.06,.87,.152),(-1.24,1.23,.16),(.156,1.34,.113),
                                (-.64,1.47,.077),(-.263,1.49,.056),(.83,1.42,.151)]):
        tree(root,x*1000,y*1000,r*1000,i+72)
        for j in range(4):
            a = j*tau/4
            K.at(P.travellers(j%2),(x+.09*cos(a),y+.086*sin(a),1.38+.54*rng.random()),
                 (.31,.54,a),rng.uniform(1.16,1.98))
        for j in range(3):
            K.at(P.shrub(j%2),(x+.1*cos(j),y+.18*sin(j),1.39+.6*rng.random()),
                 (0,0,j),rng.uniform(2.4,3.94))
    # Two offset heights of understorey break up the gaps between trunks.
    for i in range(15):
        u = i/14
        x = -1.26+2.48*u
        K.at(P.shrub(i%3),(x,1.417,.491),(0,0,4*u),2.4+1.26*cos(19*u)**2)
        if i%2:
            K.at(P.travellers(i%2),(x,1.451,.46),(0,.21*sin(i),i*.87),1.12+.36*sin(i))
    for i in range(44):
        x,y = rng.uniform(-1.47,1.47),rng.uniform(-1.44,1.47)
        if abs(x)<.74 and y<1.33: continue
        shrub = rng.uniform(1.25,3.24)
        if x>0 and -.42<y<.11:
            shrub *= .65
        K.at(P.shrub(i%3),(x,y,bank(x,y)-.038),(0,0,i),shrub)
    # Glossy pinnate ferns and bird's-nests at the root collars.
    ferns = []
    for i in range(2):
        q = P.Plant(451+i)
        mat = q.m(P.ramped('blue' if i else 'fresh',tag=' | after rain',rough=.36,coat=.18))
        for j in range(9):
            P.frond(q,(0,0,0),j*tau/9,rng.uniform(.51,1.4),rng.uniform(.205,.374),
                    rng.uniform(1.1,1.68),mat,mat,n=17,leaflet=.158,width=.038,
                    hang=.48,shade=.34+.27*rng.random(),twist=.35*sin(j*3))
        ferns.append(q.done('sword fern'))
    for i in range(66):
        x = rng.choice([-1,1])*rng.uniform(.645,1.4)
        y = rng.uniform(-1.46,1.33)
        if i<8:
            x,y = -.72+.16*i,-1.42-.1*sin(i)
        o = K.link(bpy.data.objects.new('sword fern',ferns[i%2]))
        scale = rng.uniform(.52,1.54)
        if i < 8:
            scale *= .31 if 1<=i<=4 else .76
        K.at(o,(x,y,bank(x,y)-.028),(0,0,3*i),scale)
    for i,(x,y,z,scale) in enumerate([(-.84,.16,.16,1.38),(.79,-.46,.147,.98),
             (-.75,.69,.58,1.03),(-.62,1.39,1.16,1.3),(.63,1.42,1.22,1.5),
             (-.53,.85,.176,.85),(.013,.83,.19,.76),(-.35,.86,.18,.46)]):
        o = K.link(bpy.data.objects.new('root fern',ferns[i%2]))
        K.at(o,(x,y,z),(0,0,i),scale)
    litter = P.Plant(692)
    materials = [litter.m(P.ramped(p,tag=' | wet litter',rough=.34,coat=.2)) for p in ('dry','blue','broad')]
    for i in range(1750):
        x,y = rng.uniform(-1.47,1.47),rng.uniform(-1.45,1.46)
        z = bank(x,y)
        if z<.023 or (abs(x)<.59 and rng.random()<.68): continue
        length = rng.uniform(.026,.105)
        a = rng.uniform(0,tau)
        litter.leaf(P.Vector((x,y,z+.004)),P.polar(a,rng.uniform(.025,.27)),P.UP,length,length*.42,
                    rng.uniform(.19,.84),materials[i%3],bend=.092,fold=.25)
    K.link(bpy.data.objects.new('shed leaves',litter.done('shed leaves')))



def mist():
    # A very low layer over the pond. Density falls away with height, so
    # there is no hard edge where it crosses a foot or the raised bank.
    m = bpy.data.materials.new('foam of the night air')
    m.use_nodes = True
    n,l = m.node_tree.nodes,m.node_tree.links
    n.clear()
    vol = n.new('ShaderNodeVolumeScatter')
    vol.inputs['Color'].default_value = (.42,.69,.99,1.)
    vol.inputs['Anisotropy'].default_value = .29
    tex = n.new('ShaderNodeTexCoord')
    split = n.new('ShaderNodeSeparateXYZ')
    l.new(tex.outputs['Generated'],split.inputs[0])
    noise = n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 4.8
    noise.inputs['Detail'].default_value = 3.
    l.new(tex.outputs['Generated'],noise.inputs[0])
    density = n.new('ShaderNodeMapRange')
    density.inputs[1].default_value = .05
    density.inputs[2].default_value = .97
    density.inputs[3].default_value = 1.06
    density.inputs[4].default_value = 0.
    l.new(split.outputs[2],density.inputs[0])
    mul = n.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    l.new(noise.outputs[0],mul.inputs[0])
    l.new(density.outputs[0],mul.inputs[1])
    l.new(mul.outputs[0],vol.inputs[1])
    l.new(vol.outputs[0],n.new('ShaderNodeOutputMaterial').inputs['Volume'])
    K.box((3.,3.05,.285),(0,-.025,.012),m,0,name='low mist')


def clearing():
    from mathutils import Vector
    root = joint(None,'Mandai')
    rng = np.random.default_rng(253)
    pond = pool(root,rng)
    forest(root,rng)
    tram()
    mist()
    K.world(sky=(.143,.327,.59),ground=(.028,.064,.12),k=.67)
    K.light('SUN',(-1,3.1,3.6),k=3.7,size=7.,color=(.21,.5,1.))
    sky = K.light('AREA',(-.47,.47,1.168),(.085,-.46,.28),k=33.,size=.438,size_y=.304,color=(.254,.595,1.))
    sky.visible_glossy = False
    K.light('AREA',(.33,-1.84,1.216),(0.,0.,.35),k=16.,size=1.24,color=(.44,.67,1.))
    K.light('AREA',(.565,.939,1.224),(.46,.184,.67),k=17.,size=.429,size_y=.216,color=(.24,.56,1.))
    K.light('AREA',(.603,-.352,.653),(.37,-.76,.181),k=7.,size=.294,size_y=.169,color=(.28,.61,1.))
    K.light('AREA',(-.85,-.83,.91),(-.32,-.09,.27),k=9.,size=.42,color=(1.,.62,.343))
    K.light('AREA',(.918,-.813,.833),(.351,-.253,.42),k=9.85,size=.364,color=(1.,.696,.449))
    # A physical disc, reflected in the rippled surface of the pond.
    moon = K.cyl(.118,.005,(-.378,.93,1.403),
                 K.mat('lunar disc','#DCEFFF',glow='#DBF1FF',glow_k=13.,ao=0),
                 r=.001,seg=84,name='moon')
    moon.rotation_euler = Vector((.08,-2.,-1.14)).to_track_quat('Z','Y').to_euler()
    moon.visible_shadow = False
    # A small pocket of damp air catches the light through the foliage.
    air = bpy.data.materials.new('lunar haze')
    air.use_nodes = True
    n,l = air.node_tree.nodes,air.node_tree.links
    n.clear()
    pos = n.new('ShaderNodeTexCoord')
    dist = n.new('ShaderNodeVectorMath')
    dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = (.5,.5,.5)
    l.new(pos.outputs['Generated'],dist.inputs[0])
    fall = n.new('ShaderNodeMapRange')
    fall.interpolation_type = 'SMOOTHERSTEP'
    fall.inputs[1].default_value = .035
    fall.inputs[2].default_value = .5
    fall.inputs[3].default_value = 1.13
    fall.inputs[4].default_value = 0
    l.new(dist.outputs['Value'],fall.inputs[0])
    haze = n.new('ShaderNodeVolumeScatter')
    haze.inputs[0].default_value = (.49,.74,.98,1.)
    haze.inputs['Anisotropy'].default_value = .18
    l.new(fall.outputs[0],haze.inputs[1])
    l.new(haze.outputs[0],n.new('ShaderNodeOutputMaterial').inputs['Volume'])
    K.box((.98,.84,.98),(-.378,.93,.913),air,0,name='moonlit air')
    return pond

