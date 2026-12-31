"""Close-up finish on the ArtScience instance. The other takes use the
original, smaller city asset. All dimensions here are in museum space."""
import math
import bpy
import numpy as np
from mathutils import Vector
from kit import mat, tube, lathe, mesh, loft
from fx.panorama import Graph


def cladding():
    m = mat('Lotus • satin white', '#B9C1C4', rough=.25, coat=.46,
            coat_rough=.19, ao=.72, ao_dist=.38)
    g = Graph(m.node_tree)
    put = m.node_tree.links.new
    bs = m.node_tree.nodes['Principled BSDF'].inputs
    u,v,_ = g.node('SeparateXYZ',g.node('UVMap')).node.outputs
    # The exposed face spans 11 of the 26 rails around the section.
    x = g.m('MULTIPLY',u,3*26/11)
    y = g.m('MULTIPLY',v,7.)
    def distance(s):
        return g.m('ABSOLUTE',g.m('SUBTRACT',g.m('FRACT',g.m('ADD',s,.5)),.5))
    seam = g.m('MINIMUM',distance(x),distance(y))
    panel = g.node('CombineXYZ',g.m('FLOOR',x),g.m('FLOOR',y),g.node('ObjectInfo',out='Random'))
    batch = g.node('TexWhiteNoise',panel)
    tint = g.m('MULTIPLY_ADD',batch,.114,.943)
    glaze = g.v('SCALE',bs['Base Color'].links[0].from_socket,tint)
    # A pale return bevel catches the sky. The narrow joint is recessed.
    put(g.mix(g.ramp(seam,.002,.016),(.21,.267,.29,1.),glaze),bs['Base Color'])
    put(g.m('MULTIPLY_ADD',batch,.076,.206),bs['Roughness'])
    put(g.m('MULTIPLY_ADD',batch,.075,.137),bs['Coat Roughness'])
    height = g.ramp(seam,.002,.036)
    bump = g.node('Bump',.43,.00165)
    put(height,bump.node.inputs['Height'])
    put(bump,bs['Normal'])
    put(bump,bs['Coat Normal'])
    return m


def refine(ob, enamel, steel, trim):
    """Relax the width stop of the original loft in the transverse
    direction only. Interpolate the rail between rings, leaving the root
    and the glazing seat exactly where the original mould put them."""
    section = 26
    xyz = np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',xyz.ravel())
    rings = xyz.reshape(-1,section,3)
    cross = rings[-1,11]-rings[-1,0]
    cross /= np.linalg.norm(cross)
    w = rings @ cross
    for _ in range(9):
        w[1:-1] = .25*(w[:-2]+2*w[1:-1]+w[2:])
    rings += (w-rings @ cross)[...,None]*cross
    # Catmull-Rom midpoints, with extrapolated end tangents.
    tang = np.gradient(rings,axis=0)
    dense = np.empty((2*len(rings)-1,section,3),'f')
    dense[::2] = rings
    dense[1::2] = .5*(rings[:-1]+rings[1:])+.125*(tang[:-1]-tang[1:])
    skin = loft(dense,steel,caps=True,name='Lotus mould',sm=38,uv=True)
    me = skin.data
    # Preserve the closed root. Only the top cap opens to take the light.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[-1]],context='FACES_ONLY')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(enamel)
    me.materials.append(trim)
    for p in me.polygons:
        if len(p.vertices)!=4: continue
        k = p.index % section
        # Thin white return at each side, then a brushed stainless belly.
        if k <= 10: p.material_index = 1
        elif k in (11,25): p.material_index = 2
    ob.data = me
    bpy.data.objects.remove(skin,do_unlink=True)


def skylight_material():
    # Optical glass over a recessed dark liner. The curtain wall reflects
    # the actual dome and city, with a cooler tint at the zenith.
    m = mat('Lotus • blue graphite glass','#8BBECD',rough=.084,trans=.93,
            coat=.82,coat_rough=.064,ior=1.52,ao=0,spec=.76)
    g = Graph(m.node_tree)
    put = m.node_tree.links.new
    bs = m.node_tree.nodes['Principled BSDF'].inputs
    u,v,_ = g.node('SeparateXYZ',g.node('UVMap')).node.outputs
    # Tension in each unit bows it slightly, breaking up the reflected sky.
    bow = g.m('MULTIPLY',g.m('SINE',g.m('MULTIPLY',u,3*math.pi)),
              g.m('SINE',g.m('MULTIPLY',v,2*math.pi)))
    b = g.node('Bump',.75,.0036)
    put(bow,b.node.inputs['Height'])
    put(b,bs['Normal'])
    put(b,bs['Coat Normal'])
    reflected = g.v('REFLECT',g.v('SCALE',g.node('NewGeometry',out='Incoming'),-1.),b)
    z = g.node('SeparateXYZ',reflected).node.outputs[2]
    sky = g.mix(g.ramp(z,.30,1.),(.155,.33,.40,1.),(.018,.087,.14,1.))
    # The curved panes carry the broad light of the sky across the
    # mullions. Vary the azimuth of the reflected band around the bowl.
    facing = g.node('VectorMath',reflected,(.8,-.6,0.),operation='DOT_PRODUCT',out='Value')
    az = g.m('MULTIPLY_ADD',facing,.27,g.m('MULTIPLY_ADD',u,.28,v))
    high = g.ramp(az,.48,.88)
    band = g.m('MULTIPLY',high,g.ramp(az,1.02,.88))
    colour = g.mix(high,sky,g.v('SCALE',sky,.16))
    put(g.v('ADD',colour,g.v('SCALE',(.23,.36,.40),band)),bs['Emission Color'])
    bs['Emission Strength'].default_value = .44
    m.cycles.emission_sampling = 'NONE'
    return m


def glazing(ob, glass, lining, frame, gasket, add):
    # The rim of the original pane is planar, the second loop gives its
    # outward normal. Fit each muntin to that petal's own curved outline.
    rim = [v.co.copy() for v in ob.data.vertices[:26]]
    centre = sum(rim,Vector())/26
    axis = (rim[11]-rim[0]).normalized()
    n = ob.data.polygons[-1].normal.copy()
    if n.z < 0: n.negate()
    y = axis.cross(n).normalized()
    rim = [p+n*.026 for p in rim]
    xy = np.array([((p-centre).dot(axis),(p-centre).dot(y)) for p in rim])
    uv = (xy-xy.min(0))/np.ptp(xy,axis=0)
    # Dark reveal and backing, a separate optically active pane above it.
    rear = [p-n*.054 for p in rim]
    faces = [(i,(i+1)%26,(i+1)%26+26,i+26) for i in range(26)]
    liner = mesh('Lotus reveal',rim+rear,faces+[tuple(range(26,52))],lining,0)
    ob.data = liner.data
    bpy.data.objects.remove(liner,do_unlink=True)
    pane = mesh('Lotus glass',rim,[tuple(range(25,-1,-1))],glass,0)
    if pane.data.polygons[0].normal.z < 0: pane.data.flip_normals()
    tex = pane.data.uv_layers.new(name='UVMap')
    for j,loop in enumerate(pane.data.loops):
        tex.data[j].uv = uv[loop.vertex_index]
    add(pane)
    add(tube(rim,.006,gasket,cyclic=True,smooth_path=False,name='Glazing seal'))
    # Three lights across, two deep. No bars projecting beyond the stop.
    for k,t in ((0,1/3),(0,2/3),(1,.5)):
        hits = []
        for j,b in enumerate(uv[:,k]):
            a = uv[j-1,k]
            if (a<t) != (b<t):
                hits.append(rim[j-1].lerp(rim[j],(t-a)/(b-a))+n*.003)
        if len(hits)==2:
            add(tube(hits,.0047,frame,seg=8,smooth_path=False,name='Glazing rib'))


def finish(museum):
    group = museum.instance_collection
    def add(o):
        group.objects.link(o)
        bpy.context.scene.collection.objects.unlink(o)
    panel = cladding()
    frame = mat('Lotus • rolled edge','#C7CED0',rough=.25,coat=.54,coat_rough=.15,
                ao=.50,ao_dist=.15)
    steel = mat('Lotus • brushed stainless','#B0BFC5',metal=.62,rough=.34,coat=.16)
    # The lower surface picks up the long reflection of the bright
    # stone lip and sky. Resolve that broad return on the brushed metal
    # for the second, very low-sample bounce seen in the pool.
    g = Graph(steel.node_tree)
    bs = steel.node_tree.nodes['Principled BSDF'].inputs
    normal = g.node('NewGeometry',out='Normal')
    ray = g.node('NewGeometry',out='Incoming')
    horizon = g.node('SeparateXYZ',g.v('REFLECT',g.v('SCALE',ray,-1.),normal)).node.outputs[2]
    fill = g.m('MULTIPLY_ADD',g.ramp(horizon,-.37,.42),.42,.14)
    gloss = g.node('LightPath',out='Is Glossy Ray')
    steel.node_tree.links.new(g.m('MULTIPLY',gloss,fill),bs['Emission Strength'])
    bs['Emission Color'].default_value = (.77,.89,.94,1.)
    steel.cycles.emission_sampling = 'NONE'
    trim = mat('Lotus • aluminium','#B9CED3',metal=.54,rough=.24,coat=.32)
    seal = mat('Lotus • glazing stop','#183041',metal=.44,rough=.25)
    liner = mat('Lotus • dark reveal','#102733',rough=.43,ao=.52,ao_dist=.09)
    glass = skylight_material()
    for ob in list(group.objects):
        kind = ob.name.partition('.')[0]
        if kind == 'finger': refine(ob,panel,steel,frame)
        elif kind in ('skyframe','eye'): ob.data.materials[0] = frame
        elif kind == 'skyglass': glazing(ob,glass,liner,trim,seal,add)
        elif kind == 'belly': ob.data.materials[0] = steel
    # Rolled stainless lip around the rain collector. Keep the lens path
    # and the transition inside the .24 opening completely clear.
    add(lathe([(.251,.697),(.251,.703),(.255,.706),(.261,.706),(.263,.701),
               (.262,.697)],trim,128,name='Oculus lining'))


def pool(S, centre, clock=lambda t: t, until=8.65):
    """A shallow reflecting pool with a true floor and a clear surface.
    The quay and the museum both shade the liner near their footings."""
    from fx import jet
    from models.island import sdf
    import layout as L
    x,y = np.meshgrid(.34+np.arange(-306,253)*(3.90/252),
                      -3.98+np.arange(263)*(3.24/208))
    shore = -sdf(L.spline(L.BAY,12),x,y)
    river = L.spline(L.RIVER,10,closed=False)
    for i,(a,b) in enumerate(river):
        shore = np.maximum(shore,.21-.09*i/len(river)-np.hypot(x-a,y-b))
    foot = np.hypot(x-centre.x,y-centre.y)-.76
    distance = np.minimum(shore,foot)
    i = np.arange(x.size).reshape(x.shape)
    quads = np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],axis=-1)
    quads = quads[distance[:-1,:-1]>-.10]
    # Compact away the unused grid, especially above the river.
    used,indices = np.unique(quads,return_inverse=True)
    faces = indices.reshape(-1,4)
    x,y = x.ravel()[used],y.ravel()[used]
    p = np.column_stack((x,y,np.full_like(x,.012)))
    bed = mat('Lotus • glazed pool floor','#176283',rough=.49,spec=.16,ao=0)
    floor = jet.mesh('Shaded quay',p,faces,bed,surface=True)
    d = floor.attributes.new('Shore distance','FLOAT','POINT')
    d.data.foreach_set('value',distance.ravel()[used].astype('f'))
    g = Graph(bed.node_tree)
    r = g.node('Attribute',attribute_name='Shore distance',out='Fac')
    shade = g.mix(g.ramp(r,.16,.69),(.011,.205,.265,1.),(.006,.117,.193,1.))
    tint = g.mix(g.ramp(r,.002,.22),(.004,.042,.082,1.),shade)
    bed.node_tree.links.new(tint,bed.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    clear = mat('Lotus • clear water','#CAEBF2',rough=.037,trans=1.,ior=1.333,ao=0)
    g = Graph(clear.node_tree)
    # Use actual glossy paths at the nadir as well. The blue sky and
    # the overhanging fingers travel in the same reflected image.
    n = g.node('NewGeometry',out='Normal')
    ray = g.node('NewGeometry',out='Incoming')
    dot = g.node('VectorMath',ray,n,operation='DOT_PRODUCT',out='Value')
    # The camera is centred directly on the flower. Favour the inward
    # facets of the returning wave around the pedestal. The reflection
    # still sees the real geometry and sky at every point and angle.
    xy = g.v('SUBTRACT',(centre.x,centre.y,.062),g.node('NewGeometry',out='Position'))
    inward = g.v('NORMALIZE',xy)
    r = g.node('VectorMath',xy,operation='LENGTH',out='Value')
    k = g.m('MULTIPLY',g.ramp(r,.64,.89),g.ramp(r,1.76,1.17))
    tilt = g.m('MULTIPLY',.391,k)
    normal = g.v('NORMALIZE',g.v('ADD',n,g.v('SCALE',inward,tilt)))
    mirror = g.node('BsdfAnisotropic',(.78,.92,1.,1.),.115,0.,0.,normal)
    weight = g.m('MULTIPLY_ADD',g.ramp(dot,.90,.07),.61,g.m('MULTIPLY_ADD',k,.195,.097))
    # One reflective lobe is enough. A second Fresnel event at this
    # interface would sample the sun again through the quiet water.
    transmitted = g.node('BsdfRefraction',(.76,.91,.96,1.),.015,1.333,n)
    water = g.node('MixShader',weight,transmitted,mirror)
    facet = g.node('VectorMath',n,(-.75,.66,0.),operation='DOT_PRODUCT',out='Value')
    crest = g.ramp(facet,.015,.084)
    sheen = g.node('Emission',(.33,.79,.97,1.),g.m('MULTIPLY',.053,crest))
    water = g.node('AddShader',water,sheen)
    clear.cycles.emission_sampling = 'NONE'
    water = g.node('MixShader',g.node('LightPath',out='Is Shadow Ray'),water,g.node('BsdfTransparent'))
    clear.node_tree.links.new(water,clear.node_tree.nodes['Material Output'].inputs['Surface'])
    surface = jet.mesh('Wind on Marina Bay',p,faces,clear)
    # Directional capillaries, smooth enough to retain long reflections.
    # Cache the phase functions, only advancing the clock on each exposure.
    k = np.clip(distance.ravel()[used]/.14,0,1)
    radius = foot.ravel()[used]
    falloff = .0011*np.exp(-6.*np.maximum(0.,radius))
    bands = [(56*radius+.54*np.cos(19*x-6*y),3.64,falloff),
             (14*x+23*y+1.3*np.sin(6*x-3*y),1.85,.00153),
             (27*x-34*y+.9*np.cos(12*y),-2.26,.00089),
             (47*y+9*x+1.1*np.cos(18*x),2.8,.00062),
             (62*y+39*x+1.4*np.cos(11*x-5*y),3.6,.00039),
             (86*x+38*y+2.1*np.sin(25*y),4.58,.00043),
             (92*x-24*y+2.3*np.sin(16*x-9*y),4.22,.00045)]
    def wind(t):
        if t>until: return
        t = clock(t)
        p[:,2] = .062+k*sum(a*np.sin(w-s*t) for w,s,a in bands)
        jet.write(surface,p)
    S.live(wind)
