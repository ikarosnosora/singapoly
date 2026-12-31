"""A bowl of chicken-fat rice. The offline solver lives in jasmine.cpp.

jasmine.bin is the outer 7.9 mm of the inverted serving, ten little-endian
floats per grain. Everything here is baked once at model export.
"""
from pathlib import Path
import numpy as np
import bpy
import kit as K
from fx import food as F


def tabletop(m, tint, gloss, rough, varied=False):
    """Fade out subpixel scattering in a wide shot.

    Account for both the camera distance and the scale of the plate. This
    keeps the close material intact even if the group is rescaled in A1.
    At a distance the glaze still catches the sky and the key.
    """
    t = m.node_tree
    new,link = t.nodes.new,t.links.new
    # Respect both the direct model view and the board camera. The 68 mm
    # pouring insert is filmed from 23 board units away, the opening from
    # over 40. A long lens must not flatten the pores in the insert.
    world = new('ShaderNodeCameraData').outputs['View Distance']
    axis = new('ShaderNodeVectorTransform')
    axis.vector_type,axis.convert_from,axis.convert_to = 'VECTOR','OBJECT','WORLD'
    axis.inputs[0].default_value = (0.,0.,1.)
    scale = new('ShaderNodeVectorMath')
    scale.operation = 'LENGTH'
    link(axis.outputs[0],scale.inputs[0])
    unit = new('ShaderNodeMath')
    unit.operation = 'MAXIMUM'
    unit.inputs[1].default_value = .626
    link(scale.outputs['Value'],unit.inputs[0])
    d = new('ShaderNodeMath')
    d.operation = 'DIVIDE'
    link(world,d.inputs[0])
    link(unit.outputs[0],d.inputs[1])
    fade = new('ShaderNodeMapRange')
    fade.interpolation_type = 'SMOOTHSTEP'
    fade.inputs[1].default_value = 58.
    fade.inputs[2].default_value = 64.
    link(d.outputs[0],fade.inputs[0])
    base = new('ShaderNodeBsdfDiffuse')
    base.inputs[0].default_value = K.rgba(tint)
    if varied:
        ivory = new('ShaderNodeMixRGB')
        link(new('ShaderNodeNewGeometry').outputs['Random Per Island'],ivory.inputs[0])
        ivory.inputs[1].default_value = K.rgba(tint)
        ivory.inputs[2].default_value = K.rgba('#FFFCEF')
        link(ivory.outputs[0],base.inputs[0])
    else:
        # Preserve skin pigmentation and cut fibres in the wide view.
        pigment = t.nodes['Principled BSDF'].inputs['Base Color']
        if pigment.is_linked:
            link(pigment.links[0].from_socket,base.inputs[0])
    oil = new('ShaderNodeBsdfGlossy')
    oil.inputs['Roughness'].default_value = rough
    far = new('ShaderNodeMixShader')
    far.inputs[0].default_value = gloss
    link(base.outputs[0],far.inputs[1])
    link(oil.outputs[0],far.inputs[2])
    out = t.nodes['Material Output'].inputs['Surface']
    mix = new('ShaderNodeMixShader')
    link(fade.outputs[0],mix.inputs[0])
    link(out.links[0].from_socket,mix.inputs[1])
    link(far.outputs[0],mix.inputs[2])
    link(mix.outputs[0],out)


def starch():
    """Chalkier in the middle, clearer at the germ, with oil over both."""
    m = F.finish('Rice • chicken fat', '#FFF3D2', .248, .84, .76,
                 ior=1.395, spec=.44, coat_rough=.108, scatter=.028,
                 sss_tint=(1., .90, .73), glow='#FFC055', glow_k=.033)
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    bs = nodes['Principled BSDF']
    bs.inputs['Coat IOR'].default_value = 1.457

    def math(op, a, b=None):
        q = nodes.new('ShaderNodeMath')
        q.operation = op
        for i,v in enumerate((a,b)):
            if v is None:
                continue
            if hasattr(v,'links'):
                link(v,q.inputs[i])
            else:
                q.inputs[i].default_value=v
        return q.outputs[0]

    def ramp(x, stops):
        q = nodes.new('ShaderNodeValToRGB')
        link(x,q.inputs[0])
        e = q.color_ramp.elements
        e.remove(e[1])
        for i,(u,c) in enumerate(stops):
            p = e.new(u) if i else e[0]
            p.position,p.color=u,K.rgba(c)
        return q.outputs[0]

    # The local coordinates turn and bend with each grain inside the batch.
    coord = nodes.new('ShaderNodeAttribute')
    coord.attribute_name = 'endosperm'
    split = nodes.new('ShaderNodeSeparateXYZ')
    link(coord.outputs['Vector'],split.inputs[0])
    end = math('POWER',math('ABSOLUTE',split.outputs[0]),3.)
    age = nodes.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    grain = nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 2.8
    grain.inputs['Detail'].default_value = 2.
    grain.inputs['Roughness'].default_value = .54
    link(coord.outputs['Vector'],grain.inputs[0])
    ridge = grain.outputs['Fac']
    tone = math('ADD',math('MULTIPLY',age,.68),math('MULTIPLY',ridge,.32))
    tone = math('ADD',tone,math('MULTIPLY',end,.159))
    wet = nodes.new('ShaderNodeAttribute')
    wet.attribute_name = 'soy'
    base = ramp(tone,[(.11,'#FFFFF7'),(.44,'#FFFDF0'),(.72,'#FFF9E6'),(.96,'#FFEBC4')])
    tinted = nodes.new('ShaderNodeMixRGB')
    link(wet.outputs['Fac'],tinted.inputs[0])
    link(base,tinted.inputs[1])
    tinted.inputs[2].default_value = K.rgba('#C77121')
    # Cooked in chicken fat: pale gold, not the white of plain rice.
    fat = nodes.new('ShaderNodeMixRGB'); fat.name = 'fat tint'; fat.blend_type = 'MULTIPLY'; fat.inputs[0].default_value = 1.; fat.inputs[2].default_value = (1.,.885,.60,1)
    link(tinted.outputs[0],fat.inputs[1]); link(fat.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Subsurface Radius'].default_value = (1.,.78,.42); bs.inputs['Roughness'].default_value = .21
    link(math('ADD',math('ADD',.05,math('MULTIPLY',age,.037)),math('MULTIPLY',end,.189)),
         bs.inputs['Transmission Weight'])
    link(math('ADD',.067,math('MULTIPLY',age,.117)),bs.inputs['Coat Roughness'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .0037
    bump.inputs['Strength'].default_value = .262
    link(ridge,bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(bump.outputs[0],bs.inputs['Coat Normal'])
    # Forward-scattered light through the thin portions complements the
    # short path inside the swollen starch. Keep refraction modest.
    through = nodes.new('ShaderNodeBsdfTranslucent')
    through.inputs['Color'].default_value = K.rgba('#FFF3CF')
    mixed = nodes.new('ShaderNodeMixShader')
    link(math('ADD',.11,math('MULTIPLY',end,.165)),mixed.inputs[0])
    link(bs.outputs[0],mixed.inputs[1])
    link(through.outputs[0],mixed.inputs[2])
    # At the second bounce light has lost the narrow glint. A warm
    # diffuse response keeps multiple scattering through the pile bounded.
    bounce = nodes.new('ShaderNodeBsdfDiffuse')
    bounce.inputs['Color'].default_value = K.rgba('#FFF3CC')
    direct = nodes.new('ShaderNodeMixShader')
    link(math('GREATER_THAN',nodes.new('ShaderNodeLightPath').outputs['Ray Depth'],1.),direct.inputs[0])
    link(mixed.outputs[0],direct.inputs[1])
    link(bounce.outputs[0],direct.inputs[2])
    link(direct.outputs[0],nodes['Material Output'].inputs['Surface'])
    tabletop(m,'#FBE6B8',.071,.177,True)
    return m


def frames(axis, roll):
    # Choose a stable transverse axis even for almost vertical kernels.
    y = np.cross(axis,np.eye(3)[np.argmin(abs(axis),axis=1)])
    y /= np.linalg.norm(y,axis=1)[:,None]
    z = np.cross(axis,y)
    y = y*np.cos(roll[:,None]) + z*np.sin(roll[:,None])
    return np.stack((axis,y,np.cross(axis,y)),axis=2)


def kernels(parent, m, P, rot, length, width, chipped, rng, on_plate=False):
    """Closed rings with a shallow germ notch and separate, torn end profiles."""
    count = len(P)
    def random(lo,hi):
        return rng.uniform(lo,hi,(count,1,1))
    n = 10
    a = np.arange(n)*2*np.pi/n
    x = np.array([-.998,-.925,-.755,-.55,-.29,.09,.45,.76,.911,.984,.996])[None,:,None]
    r = np.array([.29,.58,.816,.955,1.,1.,.968,.939,.893,.767,.474])[None,:,None]
    w = width[:,None,None]
    germ = np.maximum(0.,-x)**5 * np.maximum(0.,np.cos(a))**4
    shape = r*(1.+random(-.185,.138)*x + random(-.087,.085)*np.cos(2*a))
    shape *= 1.+.065*np.sin(4*a+random(0,6)+x*.8)+.036*np.cos(5*a+x*2.)
    shape = np.maximum(.09,shape-.212*germ)
    shape *= 1.+random(-.094,.116)*np.cos(7*x+random(0,6)+.31*np.sin(a))
    shape += chipped[:,None,None]*np.maximum(x,0.)**6*.209
    X = x + random(.072,.192)*germ
    X += np.sin(a+random(0,6))*x**6*random(-.119,.126)
    X += chipped[:,None,None]*np.maximum(0.,x)**4*(.11*np.sin(a)+.044*np.cos(3*a)-.11)
    X += np.sin(3*a+random(0,6))*x**8*random(.011,.053)
    X *= length[:,None,None]*.482
    Y = shape*np.cos(a)
    Z = shape*np.sin(a)*random(.797,1.095)
    # Carry longitudinal coordinates without the bend for the fine furrows.
    local = np.stack((x+0*Y,Y*2.45,Z*2.45),-1)
    Y += random(-.17,.17)*(x*x-.35)
    Z += random(.072,.648)*(x*x-.37)+random(-.158,.156)*np.sin(4*x)
    V = np.stack((X,Y*w,Z*w),-1)
    V += rng.normal(0.,.0045,V.shape)
    V = V.reshape(count,-1,3)@rot.transpose(0,2,1)
    if on_plate:
        P[:,2] -= V[:,:,2].min(axis=1)+.013
    V += P[:,None,:]
    # Triangle fans on the ends, quads down the grain. All grains share a
    # single mesh, so neither import nor drawing traverses thousands of IDs.
    rings = x.size
    i,j = np.mgrid[:rings-1,:n]
    p,q = i*n+j,i*n+(j+1)%n
    faces = np.stack((p,q,q+n,p+n),-1).reshape(-1,4)
    caps = np.array([[0,k+1,k] for k in range(1,n-1)])
    idx = np.r_[faces.ravel(),caps.ravel(),(caps[:,::-1]+(rings-1)*n).ravel()]
    corners = np.r_[np.full(len(faces),4),np.full(len(caps)*2,3)]
    loops = (idx[None,:]+(np.arange(count)*n*rings)[:,None]).ravel()
    starts = np.zeros(count*len(corners),dtype='i')
    np.cumsum(np.tile(corners,count)[:-1],out=starts[1:])
    me = bpy.data.meshes.new('Rice • jasmine')
    me.vertices.add(V.size//3)
    me.vertices.foreach_set('co',V.astype('f').ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index',loops.astype('i'))
    me.polygons.add(len(starts))
    me.polygons.foreach_set('loop_start',starts)
    me.polygons.foreach_set('use_smooth',np.ones(len(starts),dtype=bool))
    me.materials.append(m)
    me.update(calc_edges=True)
    me.attributes.new('endosperm','FLOAT_VECTOR','POINT').data.foreach_set('vector',local.astype('f').ravel())
    if on_plate:
        soy = np.zeros(V.shape[:2],dtype='f')
        soy[-2:] = np.clip((.148-V[-2:,:,2])*6.2,0.,.83)
        me.attributes.new('soy','FLOAT','POINT').data.foreach_set('value',soy.ravel())
    return F.place(K.link(bpy.data.objects.new(me.name,me)),parent)


def scatter(rice, m, center, chicken, turn, rng):
    # The melamine well rises at the edge. A few grains land beyond the
    # skirt, two at the thin edge of the soy dressing under the first cut.
    xy = [(-1.75,-4.67),(-1.46,-5.03),(-1.19,-4.71),
          (-.42,-5.41),(-.28,-5.582),(-2.82,-4.66),(-3.19,-4.03),
          (-2.67,-4.32),(-2.61,-4.13),(-3.53,-3.50),(-4.88,-.36),
          (-4.77,-.77),(-4.98,-1.15),(-4.26,-2.36),(-4.33,-2.58),
          (-2.24,-5.49),(.34,-5.88),(3.78,3.64),(3.51,3.66),(5.23,1.15)]
    xy = np.array(xy)
    soy = np.array([[-.26,-5.84],[-2.,-5.46]])
    ca,sa = np.cos(turn),np.sin(turn)
    xy = np.vstack((xy,soy@np.array([[ca,sa],[-sa,ca]])+np.subtract(chicken[:2],center[:2])))
    r = np.linalg.norm(xy+center[:2],axis=1)
    z = np.interp(r,[7.347,8.176,8.77,9.48,10.9],[.0024,.039,.105,.251,.704])
    z[-2:] -= .008
    count = len(xy)
    a = rng.uniform(0,2*np.pi,count)
    a[:5]=[.282,.54,.28,.243,.16]
    a[-2:]=[-.49,.92]
    c = np.c_[np.cos(a),np.sin(a),rng.uniform(-.07,.07,count)]
    c /= np.linalg.norm(c,axis=1)[:,None]
    rot = frames(c,rng.uniform(0,6.28,count))
    cut = rng.random(count)<.21
    cut[[0,1,3,4,15,16]]=False
    kernels(rice,m,np.c_[xy,z],rot,rng.uniform(.564,.75,count)*(1-.45*cut),
            rng.uniform(.08,.103,count),cut,rng,True)


def garnish(rice, P, rot, normal, depth, rng):
    # Choose particles seated on the outside. Drop the oil into the hollows
    # on their flanks, leaving a small crescent of specular reflection.
    exposed = np.flatnonzero((depth>-.19)&(P[:,2]>.15))
    crumbs = F.finish('Rice • minced ginger and garlic','#DEAC53',.28,.49,.22,var=.43)
    ix = rng.choice(exposed,45,replace=False)
    F.ellipses('Rice • slivers of ginger',rice,crumbs,P[ix]+normal[ix]*.076,
               rng.uniform([.025,.017,.013],[.097,.046,.032],(len(ix),3)),rot[ix],n=6,rings=4,power=.56)
    oil = F.finish('Rice • golden chicken drippings','#FFC557',.108,.81,.068,trans=.54,
                   ior=1.454,coat_rough=.062)
    ix = rng.choice(exposed,247,replace=False)
    s = .014+.048*rng.random(len(ix))**2
    centers = P[ix]+normal[ix]*.047+rot[ix,:,1]*.071
    F.ellipses('Rice • beads of chicken fat',rice,oil,centers,np.c_[s*1.28,s,s*.89],rot[ix],n=10,rings=5)
    leaf = F.mottled(F.finish('Rice • pandan','#728120',.28,.42,.21,.14,11),
                     [(.25,'#38491C'),(.7,'#91A342')],9,(.14,1.,1.))
    i = exposed[np.argmin(np.linalg.norm(P[exposed]-[1.21,-3.85,2.48],axis=1))]
    u,v = np.linspace(-1,1,23)[:,None],np.linspace(-1,1,9)[None,:]
    piece = np.stack((.298*u+.012*v,.086*v*(1.-.49*u),.112+.045*abs(v)-.135*u**2+.026*np.sin(u*3+v)),-1)
    y = np.cross(normal[i],np.array([1.,0,.48]))
    y /= np.linalg.norm(y)
    R = np.array([np.cross(y,normal[i]),y,normal[i]])
    F.grid('Rice • pandan tip',rice,piece[:,::-1]@R+P[i],leaf,loop=False)


def steam(parent):
    """Three feathered sections sample the same advected vapour field.

    Slice through the wisp at 60-degree intervals. Squared projected area
    weights the views continuously as the camera circles. This avoids a
    scene-wide volume pass in the opening and closing takes.
    """
    m = bpy.data.materials.new('Rice • steam')
    m.use_nodes = True
    t = m.node_tree
    new,link = t.nodes.new,t.links.new
    t.nodes.remove(t.nodes['Principled BSDF'])
    def op(kind,x,y):
        q = new('ShaderNodeMath')
        q.operation = kind
        for socket,v in zip(q.inputs,(x,y)):
            if hasattr(v,'links'):
                link(v,socket)
            else:
                socket.default_value=v
        return q.outputs[0]
    def vec(kind,p,b):
        q = new('ShaderNodeVectorMath')
        q.operation=kind
        link(p,q.inputs[0])
        q.inputs[1].default_value=b
        return q
    p = vec('SUBTRACT',new('ShaderNodeTexCoord').outputs['Generated'],(.5,.5,.5)).outputs[0]
    length = new('ShaderNodeVectorMath')
    length.operation='LENGTH'
    link(p,length.inputs[0])
    falloff = op('SUBTRACT',1.,op('MULTIPLY',length.outputs[1],2.))
    falloff.node.use_clamp = True
    move = vec('ADD',vec('MULTIPLY',p,(1.,1.,.62)).outputs[0],(0,0,0))
    for frame in (0,100,390):
        s=(frame-100)/30.
        move.inputs[1].default_value=(4.73-.05*s,.2,-s*.29)
        move.inputs[1].keyframe_insert(data_path='default_value',frame=frame)
    noise = new('ShaderNodeTexNoise')
    link(move.outputs[0],noise.inputs[0])
    noise.inputs['Scale'].default_value=3.
    noise.inputs['Detail'].default_value=3.
    noise.inputs['Distortion'].default_value=.62
    plume=op('SUBTRACT',noise.outputs['Fac'],.463)
    plume.node.use_clamp=True
    side = new('ShaderNodeLayerWeight').outputs['Facing']
    weight = op('POWER',op('SUBTRACT',1.,side),2.)
    density = op('MULTIPLY',op('MULTIPLY',plume,falloff),op('MULTIPLY',weight,1.56))
    mist = new('ShaderNodeEmission')
    mist.inputs[0].default_value=(1.08,1.12,1.17,1.)
    mix = new('ShaderNodeMixShader')
    link(density,mix.inputs[0])
    link(new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
    link(mist.outputs[0],mix.inputs[2])
    link(mix.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    m.cycles.emission_sampling='NONE'
    verts,faces=[],[]
    for a in np.arange(3)*np.pi/3.:
        start=len(verts)
        for j,z in enumerate(np.linspace(0.,1.,33)):
            for k,r in enumerate(np.linspace(-1.9,1.9,9)):
                dx=.24*np.sin(z*7.)+.32*z
                dy=.21*np.cos(z*9.)
                verts.append((dx+r*np.cos(a),dy+r*np.sin(a),z*8.8))
                if j and k:
                    i=start+9*j+k
                    faces.append((i-10,i-9,i,i-1))
    fog=F.geometry('Rice • steam',parent,verts,faces,m)
    fog.location=(.48,.17,3.58)
    fog.display_type='WIRE'
    fog.visible_diffuse=fog.visible_glossy=fog.visible_transmission=False
    fog.visible_shadow=fog.visible_volume_scatter=False


def make(center,chicken,turn):
    rice = F.tag(F.root('Rice • chicken stock and pandan',xyz=center),'rice')
    rng = np.random.default_rng(860)
    cache = np.fromfile(Path(__file__).with_suffix('.bin'),dtype='<f4').reshape(-1,10)
    P,axis = cache[:,:3]*.1,cache[:,3:6]
    length,width,cut,depth = cache[:,6]*.1,cache[:,7]*.105,cache[:,8],cache[:,9]*.1
    # Neighbouring spoonfuls took up a little more stock together.
    swell = np.sin(P[:,0]*4.3+P[:,1]*1.72)*np.cos(P[:,2]*5.12-P[:,0]*2.7)
    width *= 1.011+.096*swell
    rot = frames(axis,rng.uniform(0,2*np.pi,len(P)))
    normal = np.c_[P[:,:2],np.zeros(len(P))]
    radius = np.linalg.norm(normal,axis=1)
    normal[:,2] = .108*radius+1.31*P[:,2]**2/np.maximum(.01,radius)
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    # A deeply recessed, hollow shell stops rays that pass all the layers.
    # Its amber bounce only shows through the deepest cracks.
    core = F.finish('Rice • steamed centre','#F6CB7D',.39,.16,.18,.13,17,
                    glow='#FBA93A',glow_k=.096)
    h = np.linspace(0.,1.,83)
    r = 3.93*np.cbrt(1.-h**3)-.34*h
    F.place(K.lathe([(0.,0.)]+[(rr,3.47*z) for rr,z in zip(r[:-1],h[:-1])]+[(0.,3.47)],
                    core,112,name='Rice • bowl mould'),rice)
    mat = starch()
    pile = kernels(rice,mat,P,rot,length,width,cut,rng)
    pile['kernels'] = len(P)
    garnish(rice,P,rot,normal,depth,rng)
    scatter(rice,mat,center,chicken,turn,rng)
    steam(rice)
    return rice
