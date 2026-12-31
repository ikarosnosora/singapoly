"""Jewel inserts. Only the 'tile' variant changes an existing Changi set."""
import os
import math
import time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix
from kit import at, light
from fx import jet


def _lantern(origin, scale, intensity):
    """A warm island of light inside the cool steel, under the glass."""
    for axis, color in ((-.37, (1., .50, .17)), (.37, (1., .68, .30))):
        p = origin + Vector((axis, -.03, .28)) * scale
        bulb = light('POINT', p, k=intensity*scale**2, color=color)
        bulb.data.shadow_soft_size = .16*scale


def _tile(S, dusk):
    # The ribbed shell at the left of 11/84 was the stadium. With the
    # original camera the actual airport is all the way off screen right.
    import changi as C
    from airport import JX, JY, TOP
    from layout import GROUND
    airport = next(o for o in S.objs if o.name == 'airport')
    for o in S.objs:
        if o.name == 'stadium':
            o.hide_render = True
    depth = 4.91
    centre = C.screen(.254, .5, depth)
    centre.z = GROUND + .008
    yaw = math.atan2(C.R2.y, C.R2.x) + math.radians(56)
    k = .409 * 20.25 * depth / (1.706*C.LENS)
    rot = Matrix.Rotation(yaw, 3, 'Z')
    at(airport, centre - rot @ Vector((JX*k, JY*k, 0)), (0, 0, yaw), k)
    # The view skims the plinth. Leave the tower's proportions alone.
    jewel = next(o for o in airport.instance_collection.objects if o.name.split('.')[0] == 'jewel')
    jewel.rotation_euler.z = math.radians(-47)
    jewel.scale.z = 1.25
    # The garden is planted by film.make after the actors are placed.
    # Keep the path but remove vegetation rooted in the borrowed plot.
    def sightline(t):
        if getattr(S, 'jewel_cleared', False):
            return
        S.jewel_cleared = True
        for o in bpy.context.scene.objects:
            if o.name.startswith(('meadow.raintree', 'fab.', 'green.')):
                p = rot.transposed() @ (o.location-airport.location)
                if abs(p.x)<1.72*k and abs(p.y)<1.17*k:
                    o.hide_render = True
    S.live(sightline)
    if dusk:
        _lantern(centre + Vector((0, 0, TOP*k)), k, 5.2)
        wash = light('POINT',centre+Vector((0,0,(TOP+.25)*k)),
                     k=1.35*k*k,color=(.12,.78,1.))
        wash.data.shadow_soft_size = .10*k
    print('Jewel tile', tuple(airport.location), math.degrees(yaw), k, flush=True)


def add(S, variant='tile', *, dusk=False):
    """Dress shots 11 and 84 in place, or return a complete reserve shot.

    Call once the airport instance exists. The tile follows changi.view()
    and leaves the shot's existing camera and all action keys alone.
    """
    start = time.monotonic()
    if variant == 'tile':
        play = _tile(S, dusk)
    elif variant == 'inside':
        play = _inside(S, dusk)
    elif variant == 'outside':
        play = exterior(S)
    else:
        raise ValueError(variant)
    S.jewel_build = time.monotonic()-start
    print('Jewel build', variant, round(S.jewel_build, 4), flush=True)
    return play


def exterior(S):
    from airport import JX, JY, TOP
    from kit import box, mat, set_night
    from film import sun
    import changi
    import sky, skies
    sun('dawn')
    port = S.bring('airport', (-JX, -JY, -TOP))
    tower = next(o for o in port.children if o.name.startswith('control-tower'))
    tower.location = (JX+.59, JY+.91, TOP)
    tower.scale = (.81,)*3
    for o in port.children_recursive:
        if o.name.startswith('plane'):
            o.hide_render = True
    # On the shoulder of the roof, one clear continuous coat over the
    # faceted panes. Smooth the *optical* normals, keep the steel straight.
    dome = next(o for o in port.children_recursive if o.name.startswith('jewel-glass'))
    for face in dome.data.polygons:
        face.use_smooth = True
    # A locally flatter run of panes over the front door. A continuously
    # convex mirror compresses the wings to one row of triangles. Ease
    # back to the original curvature before the rim and the side walls.
    normals = []
    front = Vector((.05,-.50,.865)).normalized()
    for v in dome.data.vertices:
        x,y,z = v.co
        radius = math.hypot(x,y)
        d = math.hypot(x/.58,(radius-.70)/.205,(z-.49)/.28)
        w = min(1.,max(0.,(1.-d)/.45)) if y<0 else 0.
        normals.append(v.normal.lerp(front,.78*w*w*(3.-2.*w)).normalized())
    dome.data.normals_split_custom_set_from_vertices(normals)
    n = dome.active_material.node_tree.nodes
    gain = next(q for q in n if q.type == 'MATH' and q.operation == 'MULTIPLY_ADD')
    gain.inputs[2].default_value = .60
    next(q for q in n if q.type in ('BSDF_GLOSSY', 'BSDF_ANISOTROPIC')).inputs['Roughness'].default_value = .012
    _lantern(Vector(), 1, 3.9)
    set_night(.79)
    # A sliver of runway and the sea around the tabletop airport.
    grass = mat('Airport turf', '#508468', bump=.24, bump_scale=150, rough=.87)
    box((10, 4.7, .19), (0,.31,-.27), grass, r=.09)
    water = mat('Roadstead', '#473D67', rough=.18, coat=.73, coat_rough=.08,
                bump=.08, bump_scale=19, ao=0)
    box((180, 130, .07), (0,33,-.29), water, r=0)
    for j in range(2):
        path = -1.32-.23*j
        box((8,.21,.025), (0,path,-.083), mat('Service road', '#526070'), r=.007)
        for i in range(-10,11):
            box((.11,.008,.003), (.21*i,path,-.058), mat('Line', 'butter'), r=.001)
    lamp = mat('Apron lamps', '#F3C883', glow='#FFBA57', glow_k=4., ao=0)
    for y in (-1.6,-1.2,1.92,2.57):
        for i in range(-15,16):
            box((.024,.024,.032), (i*.24,y,-.08), lamp, r=.009)
    plane = changi.Plane(S, scale=.62)
    # The underside is in shade against the bright sky. Preserve that
    # silhouette in the curved panes, without changing the key light on
    # the airliner seen directly. The reflection is traced by Cycles.
    for m in {s.material for o in plane.e.children_recursive for s in o.material_slots}:
        if not m or not m.node_tree:
            continue
        n,L = m.node_tree.nodes,m.node_tree.links
        surface = next(q for q in n if q.type=='OUTPUT_MATERIAL').inputs['Surface']
        mix = n.new('ShaderNodeMixShader')
        dark = n.new('ShaderNodeEmission')
        dark.inputs[0].default_value = ((.48,.026,.018,1) if m.name.startswith('plane-tail')
                                        else (.025,.012,.04,1))
        L.new(n.new('ShaderNodeLightPath').outputs['Is Glossy Ray'],mix.inputs[0])
        L.new(surface.links[0].from_socket,mix.inputs[1])
        L.new(dark.outputs[0],mix.inputs[2])
        L.new(mix.outputs[0],surface)
    # Avoiding the back of the tower also puts the belly in a glancing
    # reflection, on the *near* side of the steel ring.
    def go(t):
        plane.fly((-1.42,-.59,1.36), (1.41,-.69,1.77), t/2, 11, -12, t)
        S.cam((.42-.17*t,-3.29+.066*t,1.73+.042*t), (0,0,.82), 35,
              fstop=49, focus=(0,-.53,.88))
    go(0.)
    bpy.context.view_layer.update()
    sunlamp = next(o for o in bpy.context.scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
    sunlamp.rotation_euler = Vector((1.,-.22,-.27)).to_track_quat('-Z','Y').to_euler()
    skies.SHOTS['jewel-out'] = skies.sky('dusk',.245,(.14,.194),
        (.95,.175,.76,.14,.08,-.05),(-.05,.099,.39,.09,.32,.06),seed=468)
    sky.daylight(S, 'dawn', {})
    return go


# ---- Playback of sim/jewel.py, in metres. Jets and drops share the
# Merlion renderer, including the velocity-aligned shutter ellipsoids.
CACHE = Path(os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'jewel'))
FALL = {'rings': 'Annular curtain', 'beads': 'Scattered drops', 'mist': 'Flying spray'}


def _sections(rings):
    r, a, z, half, thick, turn = np.moveaxis(rings,-1,0)
    # Flattened hexagon. The near-flat faces converge to rounded rivulets
    # without switching topology as the edges break free.
    x,y = (np.array(q,'f') for q in ((1,.72,-.72,-1,-.72,.72),(0,1,1,0,-1,-1)))
    across = half[...,None]*x
    deep = thick[...,None]*y
    c,s = np.cos(turn)[...,None],np.sin(turn)[...,None]
    radial = r[...,None] + deep*c-across*s
    tangent = across*c+deep*s
    ca,sa = np.cos(a)[...,None],np.sin(a)[...,None]
    return np.stack((radial*ca-tangent*sa, radial*sa+tangent*ca,
                     np.broadcast_to(z[...,None],radial.shape)),axis=-1)


def _drops(data, limit):
    live = data[data[:,6]>.0005]
    assert len(live) <= limit, (len(live),limit)
    scratch = np.empty((limit,12,3),'f')
    scratch[:len(live)] = jet.particles(live.astype('f'))
    scratch[len(live):] = (0.,0.,-8.)
    return scratch


def _coords(f):
    # sim/jewel.py is a formula in t: the pictures between two frames (31.5) have
    # their own solution, in a folder of their own, numbered 2f.
    path = CACHE/f'{int(f):04}.npz' if f == int(f) else CACHE.with_name('jewel-60')/f'{round(2*f):04}.npz'
    with np.load(path) as data:
        yield 'rings', _sections(data['rings'])
        yield 'beads', _drops(data['beads'],25200)
        yield 'mist', _drops(data['mist'],47000)


def water_meshes():
    surfaces = dict(rings=jet.liquid('Weir',.72,.085,.23,.32),
                    beads=jet.liquid('Ballistic drops',.54,.115,.32,.13),
                    mist=jet.liquid('Windborne spray',.25,.26,.33,.29))
    for key,p in _coords(0):
        if key=='rings':
            j = np.arange(p.size//3).reshape(p.shape[:-1])
            k = np.roll(j,-1,axis=2)
            faces = np.stack((j[:,:-1],k[:,:-1],k[:,1:],j[:,1:]),-1).reshape(-1,4)
            for section in (j[:,0,::-1],j[:,-1]):
                faces = np.vstack((faces,section[:,[0,1,2,3]],section[:,[0,3,4,5]]))
        else:
            faces = (12*np.arange(len(p))[:,None,None]+jet.ICO).reshape(-1,3)
        jet.mesh(FALL[key],p,faces,surfaces[key])


def _project(m, brightness):
    """Projected colour lives on the falling geometry. Allow the same
    bands to pass across the spray and the rim of each thinning strand."""
    n,L = m.node_tree.nodes,m.node_tree.links
    bsdf = n['Principled BSDF']
    position = n.new('ShaderNodeNewGeometry').outputs['Position']
    cross = n.new('ShaderNodeVectorMath')
    cross.operation = 'DOT_PRODUCT'
    cross.inputs[1].default_value = (.016,.002,.020)
    L.new(position,cross.inputs[0])
    sweep = n.new('ShaderNodeMath')
    sweep.operation = 'ADD'
    L.new(cross.outputs['Value'],sweep.inputs[0])
    grad = n.new('ShaderNodeValToRGB')
    grad.color_ramp.interpolation = 'EASE'
    from kit import rgba
    colors = [(0.,'#3BEBFF'),(.35,'#4077FF'),(.58,'#A14DFF'),
              (.79,'#FF7496'),(.93,'#FFDDB0'),(1.,'#FFEBCC')]
    ramp = grad.color_ramp.elements
    ramp.remove(ramp[1])
    for i,(p,h) in enumerate(colors):
        e = ramp.new(p) if i else ramp[0]
        e.color = rgba(h)
    L.new(sweep.outputs[0],grad.inputs[0])
    L.new(grad.outputs[0],bsdf.inputs['Emission Color'])
    socket = bsdf.inputs['Emission Strength']
    for l in list(socket.links):
        L.remove(l)
    socket.default_value = brightness
    return sweep.inputs[1]


def _playback(S, night):
    from film import tick
    meshes = {k:bpy.data.objects[name].data for k,name in FALL.items()}
    project = []
    for k,me in meshes.items():
        m = me.materials[0]
        m.cycles.emission_sampling = 'NONE'
        # Thin interfaces are lit from above. The visible specular glints
        # survive, but never sample every one of the droplets as a lamp.
        if k == 'rings':
            tree = m.node_tree
            bsdf = tree.nodes['Principled BSDF']
            bsdf.inputs['Base Color'].default_value = (.57,.77,.88,1.)
            power = bsdf.inputs['Emission Strength']
            for edge in list(power.links):
                tree.links.remove(edge)
            power.default_value = .135
            mix = next(q for q in tree.nodes if q.type == 'MIX_SHADER')
            mix.inputs[0].default_value = .39 if night else .41
    if night:
        for k,b in zip(FALL,(.91,1.52,.90)):
            project.append(_project(meshes[k].materials[0], b))
    def live(t):
        start = time.monotonic()
        for k,p in _coords(tick(t)):
            jet.write(meshes[k],p)
        for pos in project:
            pos.default_value = .048+.084*t
        S.jewel_update = time.monotonic()-start
    S.live(live)


def _vapour(name, a, b, width, density, tint, glow):
    """Soft-edged spray or a shaft of lit air, evaluated in local 3D.
    The ends fade to zero so nothing prints through the roof or floor."""
    from kit import box, rgba
    axis = Vector(b)-Vector(a)
    v = box((2*width,2*width,axis.length), a, r=0, name=name)
    v.rotation_euler = axis.to_track_quat('Z','Y').to_euler()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n,L = m.node_tree.nodes,m.node_tree.links
    n.clear()
    p = n.new('ShaderNodeTexCoord').outputs['Generated']
    radius = n.new('ShaderNodeVectorMath')
    radius.operation = 'DISTANCE'
    radius.inputs[1].default_value = (.5,.5,.5)
    L.new(p,radius.inputs[0])
    fog = n.new('ShaderNodeMapRange')
    fog.interpolation_type = 'SMOOTHSTEP'
    L.new(radius.outputs['Value'],fog.inputs[0])
    fog.inputs[1].default_value = 0.
    fog.inputs[2].default_value = .49
    fog.inputs[3].default_value = density
    fog.inputs[4].default_value = 0.
    sc = n.new('ShaderNodeVolumePrincipled')
    sc.inputs['Anisotropy'].default_value = .32
    sc.inputs['Color'].default_value = rgba(tint)
    sc.inputs['Emission Color'].default_value = rgba(tint)
    mul = n.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = glow
    L.new(fog.outputs[0],mul.inputs[0])
    L.new(fog.outputs[0],sc.inputs['Density'])
    L.new(mul.outputs[0],sc.inputs['Emission Strength'])
    L.new(sc.outputs[0],n.new('ShaderNodeOutputMaterial').inputs['Volume'])
    v.data.materials.append(m)
    v.visible_shadow = False
    v.visible_diffuse = False
    v.visible_glossy = False
    return v


def _light_inside(night):
    from kit import set_night, lin
    import sky
    set_night(1. if night else 0.)
    if night:
        light('SUN',(-24,32,58),k=.39,size=8,color=(.41,.56,1.))
        wd = sky.apply('night',mirror=.20,light=.17)
    else:
        light('SUN',(-24,32,58),k=5.4,size=2.1,color=(1.,.82,.58))
        wd = sky.apply('day',mirror=1.23,light=1.06,
                       hues=[(0,'#FFF7CE'),(20,'#DDF5EB'),(42,'#96DDEF'),(90,'#53B9E2')])
    tree = wd.node_tree
    tree.links.new(tree.nodes['mirror'].outputs[0],tree.nodes['paper'].inputs[0])
    def area(a,b,k,size,color):
        o = light('AREA',a,b,k=k,size=size,color=lin(color))
        o.visible_glossy = False
    if night:
        # Cool foliage either side, warm reflected light at the galleries.
        for x in (-18,18):
            area((x,11,5),(x,19,27),3000,7,'#4695EE' if x<0 else '#36EBBB')
            area((x,-11,12),(x,0,23),1800,6,'#5CA6FA')
        area((1,7,8),(0,0,31),2900,8,'#966DFC')
        area((4,6,38),(0,0,16),2900,6,'#5D92FF')
        area((0,1,1.8),(0,4,0),1600,5,'#53FDFF')
        area((-3,-20,12),(0,-17,5),390,6,'#FFCB98')
        # Only the real airport tower appears beyond the panes.
        from kit import OUT,link
        with bpy.data.libraries.load(str(Path(OUT)/'airport.blend')) as (src,dst):
            dst.objects = [o for o in src.objects if o.startswith('control-tower')]
        tower = link(dst.objects[0])
        at(tower,(52,87,0),scale=68.)
        set_night(.92)
        area((2,34,85),(39,68,86),7300,21,'#FFCC8D')
    else:
        area((-11,3,33),(0,0,17),3200,12,'#FFF6D5')
        area((-4,-23,13),(-2,-18,6),690,6,'#FFF0D5')
        area((5,-11,12),(0,-18,6),530,5,'#FFCE82')
        for x,y,r in ((-6,1,3.35),(-10,1,1.64),(-13,1,.84)):
            mid = Vector((x,y,25))
            half = Vector((-13.8,14.66,26.59))
            _vapour('Light through the panes',mid+half,mid-half,r,.013,'#FFE9B8',2.45)
    _vapour('Wind in the well',(0,0,-8),(1,0,10),9.5,.107,
            '#70D9FF' if night else '#EBF7FF',.87 if night else .46)
    _vapour('Fine spray',(0,0,-5),(0,0,42),7.4,.024,
            '#B391F7' if night else '#E8F2F7',.56 if night else .38)
    sc = bpy.context.scene
    sc.cycles.volume_bounces = 0
    sc.cycles.volume_biased = True
    sc.cycles.volume_step_rate = 5.
    sc.cycles.volume_max_steps = 24
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 2
    if not night:
        # Sunlit paths otherwise pass through many more water/air
        # interfaces than one can resolve at the size of the strands.
        sc.cycles.transmission_bounces = 2
        sc.cycles.transparent_max_bounces = 7
        sc.cycles.volume_max_steps = 16
        # The fronds are open blades. Random walks through solid material
        # have no exit surface here. Keep the wet coat and the bump map.
        for m in bpy.data.materials:
            if m.name.startswith('Rain leaf '):
                m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0


def _inside(S, night):
    from film import io
    from models.jewel_inside import DECK
    import changi
    room = S.bring('jewel-inside')
    shuttle = S.track(next(o for o in room.children_recursive if o.name=='Valley shuttle'))
    for o in room.children_recursive:
        if o.name.startswith(('Fern','Bird nest')) and o.location.y < -24:
            o.scale.z *= .56 if night else .42
    _light_inside(night)
    _playback(S,night)
    people = []
    if not night:
        people = [(S.piece(kind), (x,y,DECK), math.radians(bearing))
                  for kind,x,y,bearing in [('shoe', 1.4,-18.35,244),
                                            ('backpack', -.93,-17.9,143),
                                            ('durian', -3.13,-18.46,158)]]

    def play(t):
        shuttle.location.x = -14.65 + 8.9*t if not night else 12.6-7.7*t
        for i,(piece,where,a) in enumerate(people):
            watch = io((t-.10*i+.08)/.83,2.1)
            S.set(piece,where,a,scale=2.41)
            if i<2:
                changi.act(piece,fore=-10.-watch*(13-i*4),lean=2.-i*4.)
            else:
                parts = {o.get('piece_part'):o for o in piece.children_recursive}
                parts['stem'].rotation_euler.x = -.34*watch
        if night:
            eye = (-4.9+1.65*t,-36.+.48*t,17.8)
            S.cam(eye,(0,0,19.1),21.6,fstop=3.6,focus=(0,0,21))
        else:
            rise = io((t+.02)/3.05,2.04)
            eye = (-1.9+2.1*rise,-35.+8.6*rise,9.25+7.15*rise)
            S.cam(eye,(-.9+.9*rise,0,16.6+18.3*rise),19.7+8.5*rise,
                  fstop=5.8,focus=17.3+17.8*io((t-.18)/2.24,2.))
    return play
