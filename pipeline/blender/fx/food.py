"""Tabletop inserts. Work in cm inside each model, 2.5 cm per board unit.

from fx import food
table = food.add(S, (x, y, z), 1, dish='kayatoast')  # z at tabletop
The two .blend files are independent of the camera, lighting and animation.
"""
from math import sin, cos, pi, tau
import bpy
import numpy as np
import kit as K

CM = .4


def add(S, where=(0, 0, 0), scale=1., dish=None):
    """Return one movable root. Select the dish automatically for the food shots."""
    if dish is None:
        dish = 'kayatoast' if S.cfg['n'].startswith(('food-kopi', 'food-egg', 'food-toast', 'food-kaya', 'food-durian', 'food-bag')) else 'chickenrice'
    if dish not in ('kayatoast', 'chickenrice'):
        raise ValueError(dish)
    return S.bring(dish, loc=where, scale=scale*CM)


def place(o, parent, xyz=None, turn=None):
    o.parent = parent
    if xyz is not None:
        o.location = xyz
    if turn is not None:
        o.rotation_euler.z = turn
    return o


def root(name, parent=None, xyz=(0, 0, 0), turn=0):
    return place(K.group([], name), parent, xyz, turn)


def part(group, name):
    return next(o for o in group.children_recursive if o.get('food_part') == name)


def tag(o, name):
    o['food_part'] = name
    return o


def finish(name, color, rough=.32, coat=.28, sss=0, bump=0, freq=12, scatter=.04, **kw):
    m = K.mat(name, color, rough=rough, coat=coat, coat_rough=kw.pop('coat_rough', .13),
              sss=sss, bump=bump, bump_scale=freq, ao=0, **kw)
    m.diffuse_color = K.rgba(color)
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Subsurface Scale'].default_value = scatter
    if sss:
        p.subsurface_method = 'BURLEY'
    return m


def mottled(m, stops, freq=2, stretch=(1, 1, 1), grain=None, detail=4, distortion=.26):
    """Object-space grain and colour. All textures travel with the moving mesh."""
    tree = m.node_tree
    if tree.nodes.get('Marbling'):
        return m
    nodes, wire = tree.nodes, tree.links.new
    coord = nodes.new('ShaderNodeTexCoord')
    s = nodes.new('ShaderNodeVectorMath')
    s.operation = 'MULTIPLY'
    s.inputs[1].default_value = stretch
    wire(coord.outputs['Object'], s.inputs[0])
    t = nodes.new('ShaderNodeTexNoise')
    t.name = 'Marbling'
    t.inputs['Scale'].default_value = freq
    t.inputs['Detail'].default_value = detail
    t.inputs['Roughness'].default_value = .64
    t.inputs['Distortion'].default_value = distortion
    wire(s.outputs[0], t.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    wire(t.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e.remove(e[1])
    for i, (x, color) in enumerate(stops):
        q = e.new(x) if i else e[0]
        q.position, q.color = x, K.rgba(color)
    bs = nodes['Principled BSDF']
    wire(ramp.outputs[0], bs.inputs['Base Color'])
    if grain:
        q = nodes.new('ShaderNodeBump')
        q.inputs['Strength'].default_value, q.inputs['Distance'].default_value = grain
        wire(t.outputs[0], q.inputs['Height'])
        if bs.inputs['Normal'].is_linked:
            wire(bs.inputs['Normal'].links[0].from_socket, q.inputs['Normal'])
        wire(q.outputs[0], bs.inputs['Normal'])
    return m


def geometry(name, parent, verts, faces, m, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(m)
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
    return place(K.link(bpy.data.objects.new(name, me)), parent)


def grid(name, parent, coords, m, caps=False, loop=True):
    """Rows of rings, or an open grid. Increasing azimuth then height faces out."""
    rows, n, _ = np.shape(coords)
    j, i = np.mgrid[:rows-1, :n if loop else n-1]
    a, b = j*n+i, j*n+(i+1)%n
    faces = np.stack((a,b,b+n,a+n), axis=-1).reshape(-1,4).tolist()
    if caps:
        faces.extend([list(reversed(range(n))), list(range((rows-1)*n, rows*n))])
    return geometry(name, parent, np.reshape(coords, (-1,3)).tolist(), faces, m)


def ellipses(name, parent, m, positions, sizes, angles=None, n=10, rings=5, power=1., bend=0):
    """One indexed mesh for a whole batch of grains, seeds, bubbles or flecks."""
    centers = np.asarray(positions)
    if not len(centers):
        return
    a = np.arange(n)*tau/n
    b = np.arange(1, rings)[:,None]*pi/rings - pi/2
    p = np.stack((np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)+0*a),-1).reshape(-1,3)
    p = np.vstack((p,(0,0,-1),(0,0,1)))
    p = np.sign(p)*abs(p)**power
    p[:,2] += bend*(p[:,0]**2-.33)
    v = p[None,:,:]*np.broadcast_to(np.asarray(sizes), centers.shape)[:,None,:]
    if angles is not None:
        v = v @ np.transpose(np.array(angles), (0,2,1))
    v += centers[:,None,:]
    count = len(p)
    f = []
    for i in range(n):
        k = (i+1)%n
        f.append((count-2,k,i))
        f.append((count-1,count-2-n+i,count-2-n+k))
        for j in range(rings-2):
            l,h = j*n+i,j*n+k
            f.extend(((l,h,h+n),(l,h+n,l+n)))
    faces = np.asarray(f)[None,:,:] + (np.arange(len(v))*count)[:,None,None]
    return geometry(name,parent,v.reshape(-1,3).tolist(),faces.reshape(-1,3).tolist(),m)


def ring(parent, name, R, z, r, m, n=128):
    q = [(R+r*cos(a*tau/12),z+r*sin(a*tau/12)) for a in range(12)]
    return place(K.lathe(q,m,n,name=name,sm=65),parent)


def plate(parent, name, R, m, depth=1.25, band=None):
    profile = [(0,.15),(.46,.15),(.47,.03),(.48,0),(.5,0),(.51,.05),(.52,.16),
               (.66,.2),(.75,.26),(.81,.35),(.92,.68),(.98,.78),(.995,.81),
               (1,.9),(.997,.96),(.988,1),(.975,1),(.92,.92),(.8,.61),
               (.74,.51),(.69,.465),(.62,.44),(0,.44)]
    place(K.lathe([(R*x,depth*z) for x,z in profile],m,160,name=name,sm=62),parent)
    if band:
        ring(parent,name+' • brush line',R*.977,depth*.997,.043,band)
        ring(parent,name+' • fine line',R*.918,depth*.919,.022,band)
    return .44*depth


def teaspoon(parent, name, m):
    """The bowl points towards -Y. The rising handle starts at its neck."""
    handle = root(name,parent)
    a = np.arange(80)*tau/80
    section = [(.01,.08),(.23,.1),(.50,.19),(.74,.33),(.94,.52),(.99,.58),
               (1,.56),(.995,.51),(.92,.425),(.70,.21),(.49,.09),(.23,.015),(.01,0)]
    bowl = [[(1.37*r*cos(u)*(1-.14*r*sin(u)),1.92*r*sin(u),z) for u in a] for r,z in reversed(section)]
    grid(name+' • bowl',handle,bowl,m,True)
    sections = [(1.47,.55,.4),(1.88,.57,.33),(2.3,.70,.26),(3.7,1.1,.27),
                (6.8,1.76,.33),(9.5,2.07,.52),(10.3,2.10,.56),(10.8,2.12,.42),(10.98,2.12,.04)]
    shape = [[(w*cos(t),y,z-.072*sin(t)) for t in np.arange(24)*tau/24] for y,z,w in sections]
    K.subsurf(grid(name+' • handle',handle,shape,m,True),2)
    return handle


def steel():
    return finish('Teaspoon • polished steel','#DFE4E4',.165,.12,metal=.97)


def steam(parent, center, height, radius, seed, density=1.7):
    """Thin, soft-edged volume, advected upwards through the noise field."""
    m = bpy.data.materials.new('Steam • convection')
    m.use_nodes = True
    t = m.node_tree
    N, L = t.nodes.new, t.links.new
    out = t.nodes.get('Material Output')
    tc = N('ShaderNodeTexCoord')
    def vmath(op, x, y):
        v = N('ShaderNodeVectorMath')
        v.operation = op
        L(x,v.inputs[0])
        v.inputs[1].default_value = y
        return v.outputs[0]
    def calc(op,x,y):
        q = N('ShaderNodeMath')
        q.operation = op
        L(x,q.inputs[0])
        if hasattr(y,'links'):
            L(y,q.inputs[1])
        else:
            q.inputs[1].default_value = y
        return q.outputs[0]
    p = vmath('SUBTRACT',tc.outputs['Generated'],(.5,.5,.5))
    length = N('ShaderNodeVectorMath')
    length.operation = 'LENGTH'
    L(p,length.inputs[0])
    mask = calc('SUBTRACT',calc('MULTIPLY',length.outputs[1],-2.),-1.)
    mask.node.use_clamp = True
    tex = N('ShaderNodeTexNoise')
    vec = vmath('MULTIPLY',p,(1.,1.,.68))
    move = vmath('ADD',vec,(seed,.2,0))
    L(move,tex.inputs['Vector'])
    tex.inputs['Scale'].default_value = 3
    tex.inputs['Detail'].default_value = 3.
    tex.inputs['Distortion'].default_value = .62
    d = calc('SUBTRACT',tex.outputs[0],.475)
    d.node.use_clamp = True
    vol = N('ShaderNodeVolumeScatter')
    L(calc('MULTIPLY',calc('MULTIPLY',mask,d),density),vol.inputs['Density'])
    vol.inputs['Anisotropy'].default_value = .32
    L(vol.outputs[0],out.inputs['Volume'])
    t.nodes.remove(t.nodes['Principled BSDF'])
    place(K.box((2*radius,2*radius,height),center,m,0,name='Steam • rising'),parent)
    return lambda time: setattr(move.node.inputs[1],'default_value',(seed-.05*time,.2,-time*.29))
