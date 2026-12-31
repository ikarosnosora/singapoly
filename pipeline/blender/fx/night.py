"""Singapore after lights out. Hooks for coast.night and changi.above.

The actor and camera keys belong to the shot. Every effect has either the
same sampled transforms (the spray, cloth, moving lights) or an analytic
value at render time (the lamps inside the tiles and the Flyer).
"""
from math import atan2, cos, sin, tau, exp, pi, floor
import random
import time

import bpy
import numpy as np
from mathutils import Vector
import kit as K
import layout as L

# A single exposure for the run, the high view and the blackout. The film
# already uses PBR Neutral, so let that take care of rolling off the lamps.
EXPOSURE = -.26
TOP = L.GROUND + .130


def rise(x):
    x = min(1., max(0., x))
    return x*x*(3-2*x)


def pin(tree, socket, value):
    if hasattr(value, 'links'):
        tree.links.new(value, socket)
    else:
        for edge in list(socket.links):
            tree.links.remove(edge)
        socket.default_value = value


def scalar(tree, op, *args):
    q = tree.nodes.new('ShaderNodeMath')
    q.operation = op
    for i, x in enumerate(args):
        pin(tree, q.inputs[i], x)
    return q.outputs[0]


def led(name, colour, power):
    m = K.mat(name, colour, glow=colour, glow_k=power, ao=0., rough=.26)
    m.cycles.emission_sampling = 'NONE'
    return m


def illuminate(m, colour, strength):
    tree = m.node_tree
    p = tree.nodes['Principled BSDF'].inputs
    pin(tree, p['Emission Color'], K.rgba(colour) if isinstance(colour, str) else colour)
    pin(tree, p['Emission Strength'], strength)
    return p


def tide(S, running):
    """Wind ripples perpendicular to the line of sight. A long low swell
    carries the fast ripples so that reflected towers break up in depth."""
    water = bpy.data.objects.get('water')
    if not water:
        return
    tree = water.data.materials[0].node_tree
    nodes = tree.nodes
    b = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value)
    b.inputs['IOR'].default_value = 1.37
    b.inputs['Roughness'].default_value = .072
    v = next(n for n in nodes if n.type == 'VOLUME_ABSORPTION')
    v.inputs['Color'].default_value = (.08, .39, .57, 1)
    v.inputs['Density'].default_value = 2.0
    bump = b.inputs['Normal'].links[0].from_node
    pin(tree, bump.inputs['Height'], ripples(S, tree, running))
    bump.inputs['Distance'].default_value = .012
    bump.inputs['Strength'].default_value = .35


def ripples(S, tree, running, near=False):
    nodes = tree.nodes
    uv = nodes.new('ShaderNodeVectorRotate')
    uv.rotation_type = 'Z_AXIS'
    front = -S.C.rotation_euler.to_matrix().col[2]
    uv.inputs['Angle'].default_value = atan2(front.x, front.y)
    pin(tree, uv.inputs['Vector'], nodes.new('ShaderNodeTexCoord').outputs['Object'])
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (4.1, 24., 1.) if near else (4., 23., 1.)
    tree.links.new(uv.outputs[0], scale.inputs[0])
    wave = nodes.new('ShaderNodeTexNoise')
    wave.noise_dimensions = '4D'
    pin(tree, wave.inputs[0], scale.outputs[0])
    wave.inputs['Scale'].default_value = 1
    wave.inputs['Detail'].default_value = 1.12 if near else 1.4

    def drift(t):
        # Wind direction stays fixed in the world as the dolly turns.
        if near:
            wave.inputs['W'].default_value = .138*t
        else:
            wave.inputs['W'].default_value = 2.1 + .15*t if running else 2.1
    S.live(drift)
    return wave.outputs[0]


def porcelain(running):
    """One shader shared by every real enamel face and a gentler one
    beneath the brass lip. Object colour carries each tile's light level."""
    for name, intensity in [('enamel-ivory', 1.16), ('skin-tile', .115)]:
        m = bpy.data.materials.get(name)
        if not m:
            continue
        tree = m.node_tree
        nodes = tree.nodes
        obj = nodes.new('ShaderNodeObjectInfo')
        rgb = nodes.new('ShaderNodeSeparateXYZ')
        pin(tree, rgb.inputs[0], obj.outputs['Color'])
        heat, flash = rgb.outputs[0], rgb.outputs[1]
        tint = nodes.new('ShaderNodeMixRGB')
        pin(tree, tint.inputs[0], flash)
        tint.inputs[1].default_value = (1., .32, .040, 1)
        tint.inputs[2].default_value = (1., .64, .27, 1)
        if name == 'enamel-ivory' and 'Tile light' in nodes:
            # Drive the same enamel as dusk and the daytime cards. Keep the
            # edge, glaze, contact shade and card envelope downstream intact.
            pin(tree, nodes['Tile light'].inputs[0], scalar(tree,'MULTIPLY',heat,1.07))
            pin(tree, nodes['Tile tint'].inputs[1], tint.outputs[0])
            p = nodes['Principled BSDF'].inputs
        else:
            if name == 'skin-tile':
                # A little warm bleed through the shoulder, falling away at
                # the foot. The return underneath bounces onto the stone bed.
                uv = nodes.new('ShaderNodeTexCoord').outputs['Object']
                z = nodes.new('ShaderNodeSeparateXYZ')
                pin(tree,z.inputs[0],uv)
                fade = scalar(tree,'MULTIPLY_ADD',z.outputs[2],1.54,.015)
                lip = scalar(tree,'LESS_THAN',z.outputs[2],.026)
                bounce = nodes.new('ShaderNodeLightPath').outputs['Is Diffuse Ray']
                bleed = scalar(tree,'MULTIPLY_ADD',bounce,.92,.26)
                intensity = scalar(tree,'MULTIPLY_ADD',lip,bleed,fade)
            p = illuminate(m, tint.outputs[0], scalar(tree,'MULTIPLY',heat,intensity))
        if running:
            p['Coat Weight'].default_value = .95
            p['Coat Roughness'].default_value = .053
            p['Coat IOR'].default_value = 1.62
            p['Roughness'].default_value = .13
        # The face is broad enough for indirect bounce. Sampling each bevel
        # as a separate light wastes most shadow rays and causes sparkle.
        m.cycles.emission_sampling = 'NONE'


def phase(hits, t):
    """One envelope per contact. The heel occasionally straddles a join.
    Its share of the impact falls on the tile behind the toe."""
    heat = {}
    peak = 0.
    for when, tile in hits:
        a = t - when
        if not -.10 < a < 2.6:
            continue
        u = max(0., a)
        contact = rise((a+.066)/.066) * exp(-u*5.1)
        trail = rise((a+.060)/.090) * exp(-u*1.20)
        ahead = rise((a-.015)/.13) * exp(-max(0., a-.14)*5.8)
        peak = max(peak, contact)
        i = floor(tile+.5)
        for j, k in [(i, .79*contact+.49*trail),
                     (i+1, .57*ahead),
                     (i-1, max(0., i-tile-.08)*1.55*contact)]:
            heat[j % L.TILES] = heat.get(j % L.TILES, 0.) + k
    return peak, heat


def cloth(shoe):
    """One displacement field for both halves of the knit and their
    piping. Zero at the counter's glued lower edge and the root of the bow."""
    hems = []
    loops = []
    for o in shoe.children_recursive:
        if o.type != 'MESH':
            continue
        if o.data.shape_keys and 'fly' in o.data.shape_keys.key_blocks:
            loops.append(o.data.shape_keys.key_blocks)
        if not o.name.startswith(('Vamp • knit', 'Sock •', 'Counter •', 'Stitch')):
            continue
        P = np.empty((len(o.data.vertices), 3), 'f4')
        o.data.vertices.foreach_get('co', P.ravel())
        x, y, z = P.T
        w = np.clip((y-.18)/.29, 0., 1.) * np.clip((z-.32)/.16, 0., 1.)**2
        if w.max() < .001:
            continue
        o.data = o.data.copy()
        o.shape_key_add(name='Basis')
        key = o.shape_key_add(name='Slipstream', from_mix=False)
        key.slider_min = -1.
        Q = P.copy()
        Q[:, 0] += .007*w*np.sin(y*36 + 2*x)
        Q[:, 1] += .013*w
        Q[:, 2] += .011*w*np.cos(x*14)
        key.data.foreach_set('co', Q.ravel())
        hems.append(key)

    def wind(t, power):
        for key in hems:
            key.value = .21 + .46*sin(16*t+.3) - .22*power
        for keys in loops:
            # 'fly' is in the shoe's local -Y (forward). Leave the shot's
            # damped spring intact and bias it gently aft in the air.
            keys['fly'].value -= .21*(1.-power)
            keys['flap'].value += .11*sin(t*22+.33)
    return wind


def spray(S, shoe, action, hits):
    """Ballistic droplets, released from the actual back edge at each hit.
    Sample the action instead of approximating the curve of the road."""
    rng = random.Random(4611)
    water = K.mat('Dew on the causeway', '#D5E8EF', rough=.07, coat=.8,
                  ior=1.33, trans=.5, ao=0, glow='#FFE7B5', glow_k=1.66)
    water.cycles.emission_sampling = 'NONE'
    pool = []
    for when, _ in hits:
        if when < -.4 or when > S.cfg['beats']+.3:
            continue
        action(when)
        back = shoe.rotation_euler.to_matrix() @ Vector((0, 1, 0))
        side = Vector((-back.y, back.x, 0))
        drops = []
        for j in range(5):
            angle = rng.uniform(-1.45, -.19) if j < 3 else rng.uniform(.2, 1.42)
            direction = cos(angle)*back + sin(angle)*side
            start = shoe.location + .277*direction
            start.z = TOP+.003
            vel = direction*rng.uniform(.71, 1.16)
            vel.z = rng.uniform(.98, 1.67)
            drops.append((start, vel, rng.uniform(.004, .0095), rng.uniform(.0, .055)))
        pool.append((when, drops))
    droplets = [S.track(K.blob(1., water, sub=2, rough=0., loc=(0,0,0), name='Dew')) for _ in range(5)]
    for q in droplets:
        q.visible_shadow = False

    def scatter(t):
        for j, ob in enumerate(droplets):
            ob.scale = (.000001,)*3
            for when, drops in pool:
                pos, vel, radius, delay = drops[j]
                a = t-when-delay
                if not -.085 < a < .33:
                    continue
                ob.location = pos + vel*a - Vector((0, 0, 5.4*a*a))
                r = radius*rise((a+.055)/.092)*rise((ob.location.z-TOP+.008)/.036)
                ob.scale = (r, r, 1.2*r)
    return scatter


def tile_objects():
    return [(int(o.name.split('.')[1]), o) for o in bpy.context.scene.objects
            if o.name.startswith('tile.') and o.name.split('.')[1].isdigit()]


def add(S, action, hits, shoe, key, rim, floor_light, mates):
    """Shot 45. hits is zip(c, tiles_) from the existing stride solver."""
    start = time.perf_counter()
    hits = tuple(hits)
    wind = cloth(shoe)
    scatter = spray(S, shoe, action, hits)
    action(0.)
    sweep = skyline(S, True)
    if sweep:
        boardwalk(S, action, hits, shoe)
        drive = traffic(S)
        harbour(S)
        reflections(S)
        show = fountains(S)
    tide(S, True)
    tiles = tile_objects()
    key.data.color = (1., .91, .78)
    rim.data.color = (.53, .74, 1.)
    floor_light.data.color = (1., .47, .11)
    bounce = []
    for ob, lamp in mates:
        fill = K.light('AREA', (0, 0, 0), k=1.5, size=.62, color=(1., .5, .17))
        fill.light_linking.receiver_collection = lamp.light_linking.receiver_collection
        bounce.append((ob, S.track(fill)))
        lamp.data.color = (.76, .85, 1.)
        lamp.data.energy *= 1.32
    ready = False

    def live(t):
        nonlocal ready
        if not ready:
            bpy.context.scene.view_settings.exposure = EXPOSURE
            porcelain(True)
            night_air()
            ready = True
        K.set_night(.49)
        _, heat = phase(hits, t)
        for i, o in tiles:
            k = heat.get(i, 0.)
            o.color = (.055+k, min(1., k), 0., 1.)
    S.live(live)

    def take(t):
        action(t)
        kick, _ = phase(hits, t)
        key.data.energy = 20.5
        rim.data.energy = 29.
        floor_light.data.energy = .83+2.2*kick
        for ob, glow in bounce:
            aim = Vector((ob.location.x, ob.location.y, .74))
            glow.location = aim + Vector((-.42, -.46, -.39))
            glow.rotation_euler = (aim - glow.location).to_track_quat('-Z', 'Y').to_euler()
            glow.data.energy = 1.28+.54*kick
        wind(t, kick)
        scatter(t)
        if sweep:
            sweep(t)
            drive(t)
            show(t)
    print('NIGHT built run %.3fs' % (time.perf_counter()-start), flush=True)
    return take


def materials(root):
    return {m for o in root.instance_collection.all_objects if o.type == 'MESH'
            for m in o.data.materials if m and m.node_tree and 'Principled BSDF' in m.node_tree.nodes}


def rooms(root):
    """Pigment behind the windows. Keep the model's actual occupied suites.
    Tint whole banks of adjacent rooms together, then split the colours of
    lights behind the partitions. These are stable in building space."""
    for m in materials(root):
        if not m.name.startswith('glass-'):
            continue
        tree = m.node_tree
        p = tree.nodes['Principled BSDF'].inputs
        if not p['Emission Strength'].links:
            continue
        geo = tree.nodes.new('ShaderNodeNewGeometry')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 2.8
        noise.inputs['Detail'].default_value = 1
        pin(tree, noise.inputs[0], geo.outputs['Position'])
        n = scalar(tree, 'MULTIPLY', geo.outputs['Random Per Island'], .36)
        n = scalar(tree, 'MULTIPLY_ADD', noise.outputs[0], .64, n)
        ramp = tree.nodes.new('ShaderNodeValToRGB')
        v = ramp.color_ramp.elements
        v[0].position, v[0].color = .18, (.28, .45, .78, 1)
        v[1].position, v[1].color = .76, (1., .42, .13, 1)
        v.new(.35).color = (.70, .88, 1., 1)
        v.new(.445).color = (.96, .79, .57, 1)
        v.new(.56).color = (.76, .48, .245, 1)
        pin(tree, ramp.inputs[0], n)
        pin(tree, p['Emission Color'], ramp.outputs[0])


def roof_show(S, root):
    """Bounded volumes at the three SkyPark lamp heads. Analytic radial
    falloff inside the haze avoids stochastic spotlight samples at night."""
    import mbs
    from beams import Graph
    cones = []
    for j, (x, slope, colour) in enumerate([(-1.36, -.63, '#7ECBFF'), (.06, .16, '#BFAAFF'),
                                           (1.36, .78, '#73D2FF')]):
        m = bpy.data.materials.new('SkyPark mist')
        m.use_nodes = True
        m.cycles.volume_step_rate = .3
        m.cycles.emission_sampling = 'NONE'
        g = Graph(m.node_tree)
        point = g.node('ShaderNodeTexCoord', out='Object')
        z = g.node('ShaderNodeSeparateXYZ', point, out=2)
        radius = g.m('MULTIPLY_ADD', z, .093, .021)
        distance = g.v('LENGTH', g.v('MULTIPLY', point, (1, 1, 0)))
        u = g.m('DIVIDE', distance, radius)
        profile = g.m('POWER', g.step(u, .0, 1., 1., 0.), 1.6)
        fall = g.m('DIVIDE', g.step(z, 0., 2.95, .40, 0.), g.m('MULTIPLY_ADD', z, 1.6, 1.))
        strength = g.m('MULTIPLY', g.m('DIVIDE', fall, radius), profile)
        g.node('ShaderNodeOutputMaterial', None, g.node('ShaderNodeEmission', K.rgba(colour), strength))
        ob = K.lathe([(0, 0), (.021, 0), (.302, 3.), (0, 3.)], m, 24, name='SkyPark searchlight')
        ob.location = root.matrix_basis @ Vector((x, mbs.axis(x)-.31, mbs.Z+.075))
        ob.visible_diffuse = ob.visible_shadow = False
        K.blob(.019, led('SkyPark lens', '#B7E8FF', 3.), loc=ob.location, rough=0., sub=2)
        cones.append((S.track(ob), slope, j))

    def sweep(t):
        for ob, slope, j in cones:
            local = Vector((slope + .21*sin(1.3*t + j*1.25), -.26, 1.))
            ob.rotation_euler = (root.matrix_basis.to_3x3() @ local).to_track_quat('Z', 'Y').to_euler()
    return sweep


def low_beams(S, root):
    """The same three lamps for the lap. The lens goes down beside the hotel
    and leaves it at the right, so two of the beams lie low over the city and
    lean into the picture, behind the card. One long slow breath, no flashes."""
    import mbs
    from beams import Graph
    from math import radians
    LONG = 2.35      # the cone is three units long, times this
    cones = []
    # place along the roof, compass (0 = east, 180 = west), height above the horizon, colour, strength
    for j, (x, compass, high, colour, power) in enumerate([
            (-1.36, 187., 27., '#8FC4FF', .46), (.06, 194., 42., '#BFAAFF', .42), (1.36, 118., 63., '#86C6FF', .46)]):
        m = bpy.data.materials.new('SkyPark mist')
        m.use_nodes = True
        m.cycles.volume_step_rate = .3
        m.cycles.emission_sampling = 'NONE'
        g = Graph(m.node_tree)
        point = g.node('ShaderNodeTexCoord', out='Object')
        z = g.node('ShaderNodeSeparateXYZ', point, out=2)
        radius = g.m('MULTIPLY_ADD', z, .048, .010)
        u = g.m('DIVIDE', g.v('LENGTH', g.v('MULTIPLY', point, (1, 1, 0))), radius)
        profile = g.m('POWER', g.step(u, .0, 1., 1., 0.), 1.6)
        fall = g.m('DIVIDE', g.step(z, 0., 2.95, power, 0.), g.m('MULTIPLY_ADD', z, 1.1, 1.))
        strength = g.m('MULTIPLY', g.m('DIVIDE', fall, radius), profile)
        g.node('ShaderNodeOutputMaterial', None, g.node('ShaderNodeEmission', K.rgba(colour), g.m('DIVIDE', strength, LONG)))
        ob = K.lathe([(0, 0), (.010, 0), (.154, 3.), (0, 3.)], m, 24, name='SkyPark searchlight')
        ob.location = root.matrix_basis @ Vector((x, mbs.axis(x)-.31, mbs.Z+.075))
        ob.scale = (LONG,)*3
        ob.visible_diffuse = ob.visible_shadow = ob.visible_glossy = ob.visible_transmission = False
        K.blob(.019, led('SkyPark lens', '#B7E8FF', 3.), loc=ob.location, rough=0., sub=2)
        cones.append((S.track(ob), radians(compass), radians(high), j))

    def sweep(t, on=True):
        for ob, compass, high, j in cones:
            ob.hide_render = not on
            a = compass + .15*sin(.42*t + 1.9*j - 2.1)
            b = high + .06*sin(.31*t + 2.4*j)
            ob.rotation_euler = Vector((cos(a)*cos(b), sin(a)*cos(b), sin(b))).to_track_quat('Z', 'Y').to_euler()
    return sweep


def skyline(S, running, show=None):
    """Dress the existing instances in their own coordinates, including
    landmarks that have moved for one particular camera."""
    import helix, flyer, chinatown
    objects = bpy.data.objects
    generic = bpy.data.materials.get('glass-window')
    if generic and generic.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].links:
        tree = generic.node_tree
        p = tree.nodes['Principled BSDF'].inputs
        source = p['Emission Strength'].links[0].from_socket
        geom = tree.nodes.new('ShaderNodeNewGeometry')
        coord = tree.nodes.new('ShaderNodeObjectInfo')
        rnd = scalar(tree, 'FRACT', scalar(tree, 'ADD', geom.outputs['Random Per Island'], coord.outputs['Random']))
        level = tree.nodes.new('ShaderNodeMapRange')
        for i,v in enumerate((rnd, .35, .82, .024, .9)):
            pin(tree, level.inputs[i], v)
        pin(tree, p['Emission Strength'], scalar(tree, 'MULTIPLY', level.outputs[0], source))
    m = objects.get('mbs')
    sweep = None
    if m:
        rooms(m)
        for material in materials(m):
            name = material.name.split('.')[0]
            if name == 'Pearl aluminium':
                illuminate(material, '#4A72F5', .46)
            elif name == 'ceramic-white':
                illuminate(material, '#7198FF', .315)
            elif name == 'lamp-#FFD699':
                illuminate(material, '#FFCD87', 2.)
        if running:
            sweep = (show or roof_show)(S, m)
        for y, z, power in [(-.795, .244, 1.1), (-.614, .447, .75)]:
            K.tube([m.matrix_basis @ Vector((x, y, z)) for x in (-1.68, 1.68)],
                   .009, led('Promenade '+str(z), '#638BFF', power), smooth_path=False)
    cbd = objects.get('cbd')
    if cbd:
        rooms(cbd)
        red = led('Aircraft warning lights', '#FF1808', 4.8)
        for o in cbd.instance_collection.all_objects:
            if o.type != 'MESH' or not o.name.startswith(('cbd-uob1', 'cbd-capitaspring', 'cbd-raffles', 'cbd-landtower')):
                continue
            # A tilted or split crown may rise to one corner only.
            points = np.empty((len(o.data.vertices), 3), 'f4')
            o.data.vertices.foreach_get('co', points.ravel())
            apex = points[points[:,2].argmax()]
            loc = cbd.matrix_basis @ o.matrix_basis @ (Vector(apex) + Vector((0., 0., .012)))
            K.blob(.013, red, sub=2, rough=0, loc=loc, name='Beacon')
    lotus = objects.get('artscience')
    if lotus:
        for mat in materials(lotus):
            if mat.name.startswith(('resin-white', 'pearl-shell')):
                illuminate(mat, '#8787FC', .185)
    bridge = objects.get('helix')
    if bridge:
        for side, c in [(-1, '#AB64F8'), (1, '#5189FF')]:
            path = [bridge.matrix_basis @ Vector(helix.helix(i/144, side)) for i in range(145)]
            K.tube(path, .009, led('Helix '+str(side), c, 1.4), smooth_path=False)
    gardens = objects.get('gardens')
    if gardens:
        for mat in materials(gardens):
            if mat.name.startswith('treelight-#FF'):
                illuminate(mat, '#FFBC49', 11.)
            elif mat.name.startswith('treelight-#7F'):
                illuminate(mat, '#9756FF', 9.)
            elif mat.name.startswith('supertree-cup'):
                illuminate(mat, '#C689FF', .92)
    wheel = objects.get('flyer')
    if wheel:
        ring = led('Flyer light ribbon', '#849AFF', 1.96)
        for y in (-.107, .107):
            P = [wheel.matrix_basis @ Vector((1.39*sin(i*tau/224), y, flyer.H+1.39*cos(i*tau/224)))
                 for i in range(224)]
            K.tube(P, .013, ring, True, smooth_path=False, name='Flyer lights')
        lamp = ring.node_tree.nodes['Principled BSDF'].inputs['Emission Color']

        def change(t):
            a = rise((t+.4)/3.7) if running else .42
            lamp.default_value = (.065+.55*a, .49-.35*a, 1., 1.)
        S.live(change)
    street = objects.get('chinatown')
    if street:
        rooms(street)
        # The back street faces the track. Catch the glazed shopfronts
        # in strips of teal and vermilion under their canvas awnings.
        for i, c in enumerate(('#FF6243', '#4ADEDA', '#FF9251', '#FF3865', '#4ADFD9')):
            x = (i-2)*chinatown.W
            P = [street.matrix_basis @ Vector((x+k, -1.236, .295)) for k in (-.27, .27)]
            K.tube(P, .008, led('Arcade light '+str(i), c, 1.85), smooth_path=False, name='Shopfront')
            l = K.light('AREA', street.matrix_basis @ Vector((x, -1.33, .33)),
                        street.matrix_basis @ Vector((x, -1.2, .535)),
                        k=.28, size=.37, size_y=.046, color=K.lin(c))
            l.visible_glossy = False
        silk = next((ob for ob in street.instance_collection.all_objects
                     if ob.name.startswith('Scarlet silk') and not ob.hide_render), None)
        if silk and running:
            def wire(x):
                return street.matrix_basis @ Vector((x, -1.382, .815+.070*cos(pi*x/1.55)))
            K.tube([wire(i/10) for i in range(-16, 17)], .003, K.metal('ink'), name='Hanging wire')
            for i in range(-6, 7):
                o = K.link(silk.copy())
                o.location = wire(i*.245) - Vector((0, 0, .062))
                o.scale = (.68,)*3
    return sweep


def island(S, action, state='on'):
    """The same high view for each plate. 'spill' measures only the
    ring's contribution with all ordinary city lights already cut."""
    # The proof can request the ring pass from the ordinary off setup.
    if getattr(S, '_night_island', False):
        return action
    S._night_island = True
    state = getattr(S, 'night_plate', state)
    start = time.perf_counter()
    action(0.)
    tide(S, False)
    if state == 'on':
        skyline(S, False)
    tiles = tile_objects()
    banks = []
    if state != 'off':
        for i, ob in tiles:
            lamp = K.light('AREA', (ob.location.x, ob.location.y, TOP+.045),
                           (ob.location.x, ob.location.y, TOP+1),
                           k=5.5, size=.735, size_y=.49, color=(1., .45, .104))
            lamp.rotation_euler = (pi, 0., ob.rotation_euler.z)
            lamp.visible_glossy = False
            banks.append(lamp.data)
            lamp.name = 'Tile spill'
            lamp.data.use_custom_distance = True
            lamp.data.cutoff_distance = 1.18
    sources = []
    def light(t):
        bpy.context.scene.view_settings.exposure = EXPOSURE
        mode = state(t) if callable(state) else state
        if mode == 'on':
            K.set_night(.68)
        if mode != 'off':
            if not sources:
                porcelain(False)
                for name in ('enamel-ivory', 'skin-tile'):
                    m = bpy.data.materials.get(name)
                    if m:
                        power = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
                        sources.append((m.node_tree, power, power.links[0].from_socket))
            for tree, target, feed in sources:
                if not target.links:
                    pin(tree, target, feed)
            for i, ob in tiles:
                ob.color = (.98, .90, 0., 1.)
            for data in banks:
                data.energy = 5.5
    S.live(light)
    print('NIGHT built island %.3fs' % (time.perf_counter()-start), flush=True)
    return action


def boardwalk(S, action, hits, shoe):
    """Fast foreground layer. Posts sit on the outer kerb, the lamp is
    short enough that the running foot clears it in projection."""
    import assemble
    zinc = K.metal('#61707D', rough=.32)
    collar = K.metal('#D4AA6A')
    bulb = led('Path light', '#FFBB68', 1.8)
    def edge(i, z, lateral=.424):
        x, y, a = assemble.ring(i)
        return (x - sin(a)*lateral, y + cos(a)*lateral, z)

    for i, count in [(14.24, 3), (17.01, 3), (20.21, 4), (22.61, 2)]:
        span = .44*(count-1)
        for h in (.307, .376):
            K.tube([edge(i+span*q/12, h) for q in range(13)],
                   .008 if h > .35 else .0035, zinc, name='Promenade rail')
        for j in range(count):
            p = edge(i+.44*j, .248)
            K.lathe([(0,0), (.031,0), (.031,.016), (.017,.021), (.014,.135),
                     (.019,.139), (.012,.144), (0,.144)], zinc, 20, p, name='Rail post')
            if j == 0:
                K.cyl(.019, .009, edge(i, .382), collar, r=.0012, seg=20)
                K.cyl(.016, .006, edge(i, .391), bulb, r=.001, seg=20)
    for i in (15.77, 19.78):
        K.lathe([(0,0), (.05,0), (.05,.018), (.033,.028), (.028,.165),
                 (.045,.18), (.045,.193), (0,.193)], zinc, 24, edge(i,.236), name='Bollard')
        K.cyl(.038, .042, edge(i, .428), bulb, r=.006, seg=24)
        K.lathe([(0,0), (.046,0), (.046,.009), (.03,.019), (0,.022)],
                zinc, 24, edge(i,.468), name='Lamp hood')
    # A trunk whips past during flight, clear of both adjacent contacts.
    palm = next((o for o in S.objs if o.type == 'MESH' and o.data.name.startswith('royalpalm')), None)
    if palm:
        t = .5*(hits[6][0]+hits[7][0])
        action(t)
        eye = S.C.location.copy()
        p = eye.lerp(shoe.location, .22)
        q = K.link(palm.copy())
        q.hide_render = False
        K.at(q, (p.x, p.y, .025), (0., -.058, 0.), (.73, .73, 1.86))
        q.visible_shadow = False
        q.name = 'Coastal palm'
        action(0.)


def headlamps(name, colour):
    """Trail fades along the path and through the sides of the light.
    The path is in the car's own coordinates, with a soft transparent edge."""
    from beams import Graph
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    g = Graph(m.node_tree)
    p = g.node('ShaderNodeTexCoord', out='Generated')
    x = g.node('ShaderNodeSeparateXYZ', p, out=0)
    y = g.node('ShaderNodeSeparateXYZ', p, out=2)
    a = g.m('MULTIPLY', g.m('POWER', x, 1.55),
            g.step(g.m('ABSOLUTE', g.m('SUBTRACT', y, .5)), .02, .5, 1., 0.))
    em = g.node('ShaderNodeEmission', K.rgba(colour), g.m('MULTIPLY', a, 1.20))
    g.node('ShaderNodeOutputMaterial', g.node('ShaderNodeAddShader',
           g.node('ShaderNodeBsdfTransparent'), em))
    m.cycles.emission_sampling = 'NONE'
    return m


def traffic(S):
    """A narrow causeway along the inner side of the track. The two
    directions have separate head and tail lamps, on Singapore lanes."""
    import os
    T, spacing = L.tiles()
    asphalt = K.mat('Wet bitumen', '#282838', rough=.32, coat=.5, coat_rough=.18, ao=0)
    def place(i, side, z):
        k = floor(i)
        a, b = T[k % len(T)], T[(k+1) % len(T)]
        h = a[2] + (i-k)*atan2(sin(b[2]-a[2]), cos(b[2]-a[2]))
        return Vector((a[0]+(i-k)*(b[0]-a[0])+side*sin(h),
                       a[1]+(i-k)*(b[1]-a[1])-side*cos(h), z))
    road = [i/8 for i in range(8*9, 8*24+1)]
    K.loft([[place(i, w, z) for w, z in [(.46,.20),(.46,.26),(.696,.26),(.696,.20)]]
            for i in road], asphalt, name='Coast highway')
    K.tube([place(i, .688, .266) for i in road], .009, K.metal('slate'), name='Crash barrier')
    with bpy.data.libraries.load(os.path.join(K.OUT, 'vehicles.blend')) as (a, b):
        b.objects = [n for n in a.objects if n in ('taxi-blue', 'sedan', 'mpv')]
    cars = []
    for j, car in enumerate(b.objects):
        if not car:
            continue
        K.link(car)
        car.scale = (.70,)*3
        v = (-1 if j == 0 else 1)*(.81+.1*j)
        cars.append((S.track(car), (16.2, 12.8, 16.6)[j], v))
        colour = '#FF4A22' if v < 0 else '#FFDBA3'
        mat = headlamps('Brake light' if v < 0 else 'Low beam', colour)
        for side in (-1, 1):
            begin = -.119 if v < 0 else .127
            q = K.tube([(begin-1.08, side*.043, .054), (begin, side*.043, .054)],
                       .013, mat, smooth_path=False, name='Exposure trail')
            q.parent = car
            q.visible_diffuse = q.visible_shadow = False
    def drive(t):
        for o, i, v in cars:
            at = i+t*v/spacing
            q = lambda x: place(x, .526 if v > 0 else .633, .26)
            o.location = q(at)
            d = q(at+.07*v)-q(at-.07*v)
            o.rotation_euler.z = atan2(d.y, d.x)
    return drive


def reflections(S):
    """Water close to the lens. The raised causeway hides most of the bay
    in this view. Bring a shallow tidal channel right up to its stone foot.
    Its waves run across the frame. The lamps reflected in it are real."""
    import assemble
    m = K.mat('High water', '#17203B', rough=.095, metal=.52, coat=.62,
              coat_rough=.067, ao=0)
    tree = m.node_tree
    b = tree.nodes['Principled BSDF']
    wave = ripples(S, tree, True, near=True)
    n = tree.nodes.new('ShaderNodeBump')
    n.inputs['Strength'].default_value = .41
    n.inputs['Distance'].default_value = .027
    pin(tree, n.inputs['Height'], wave)
    for k in ('Normal', 'Coat Normal'):
        pin(tree, b.inputs[k], n.outputs[0])
    edge = []
    for j in range(90, 251):
        x, y, h = assemble.ring(j/10)
        edge.append([(x - sin(h)*w, y + cos(h)*w, L.GROUND + .032) for w in (.40, 2.3)])
    K.loft(edge, m, closed=False, caps=False, name='Bay beside the causeway')


def harbour(S):
    """The group of shorter trees on the seaward side of the hotel.
    Place it in the gap over the far bend, just beyond the main garden. A few working lamps are visible on the distant quay."""
    root = bpy.data.objects.get('gardens')
    if not root:
        return
    trees = sorted((o for o in root.instance_collection.all_objects if o.name.startswith('supertree')),
                   key=lambda o: o.dimensions.z, reverse=True)
    rng = random.Random(45)
    # Sightline through the right third at the start of the run.
    cam = S.C
    M = cam.rotation_euler.to_matrix()
    axis = -M.col[2]
    right = M.col[0]
    width, height = S.cfg['res']
    across = cam.data.sensor_width*width/height / cam.data.lens
    far = (root.location-cam.location).length + .55
    for i, (tree, u, dist) in enumerate(zip(trees, (.87, 1., .76), (0., .50, .71))):
        ob = K.link(tree.copy())
        p = cam.location + (far+dist)*(axis+right*(u-.5)*across)
        ob.location = (p.x, p.y, L.GROUND)
        ob.scale = root.scale * 1.56
        ob.rotation_euler.z += i*1.7
        ob.name = 'Grove behind the bend'
    # The low shore continues beyond the island, behind the Supertrees.
    dark = K.mat('Across the straits', '#202336', rough=.75)
    lamps = [led('Quay '+str(i), c, k) for i,(c,k) in enumerate(
             [('#FFD48A', 2.), ('#FF7844', 1.35), ('#92CFFF', 1.66)])]
    for i in range(32):
        p = cam.location + axis*rng.uniform(15., 18.) + right*(i-11)*.47
        z = rng.uniform(.50, .91)
        K.box((.94, .81, z), (p.x, p.y, -.05), dark, r=0, name='Distant shore')
        for j in range(rng.randrange(1, 5)):
            pt = p - axis*.63 + right*rng.uniform(-.19, .19)
            K.blob(rng.uniform(.009, .028), rng.choice(lamps), rough=0., sub=1,
                   loc=(pt.x, pt.y, rng.uniform(.29, .49)), name='Quay lamp')


def fountains(S, flow=0., flow_on=lambda t: True):
    """Three banks of Spectra water jets on floating pontoons. A gentle
    pressure wave changes the height along the bank. Rooted at sea level."""
    from beams import Graph
    root = bpy.data.objects.get('mbs')
    if not root:
        return lambda t: None
    centres = [Vector((2.95, -1.98, .015)), Vector((2.65, -1.72, .015)), Vector((2.32, -1.49, .015))]
    direction = (centres[-1]-centres[0]).normalized()
    P, tides = [], []
    for index, centre in enumerate(centres):
        c = ['#58CEF9','#919AFF','#58B0FF'][index]
        m = bpy.data.materials.new('Spectra water')
        m.use_nodes = True
        m.cycles.emission_sampling = 'NONE'
        g = Graph(m.node_tree)
        p = g.node('ShaderNodeTexCoord', out='Generated')
        z = g.node('ShaderNodeSeparateXYZ', p, out=2)
        k = g.step(z, .06, .98, .86, .09)
        if flow:      # the water rises: the grain of the noise travels up the jet
            lift = g.node('ShaderNodeCombineXYZ', 0., 0., g.knob('rise'))
            k = g.m('MULTIPLY', k, g.step(g.node('ShaderNodeTexNoise', g.v('SUBTRACT', g.v('MULTIPLY', p, (1., 1., 3.2)), lift), None, 2.2, 2., out='Fac'), .28, .68, .25, 1.3))
            tides.append(m.node_tree.nodes['rise'].outputs[0])
        else: k = g.m('MULTIPLY', k, g.node('ShaderNodeTexNoise', p, out='Fac'))
        em = g.node('ShaderNodeEmission', K.rgba(c), k)
        g.node('ShaderNodeOutputMaterial', g.node('ShaderNodeAddShader',
               g.node('ShaderNodeBsdfTransparent'), em))
        parts = []
        for j in range(-3,4):
            path = []
            for n in range(15):
                u = n/14
                path.append(direction*j*(.010+.046*u) + Vector((0., 0., u*(2.-u)*(.78-.037*j*j))))
            jet = K.tube(path, .012, m, smooth_path=False, name='Fountain jet')
            jet.visible_shadow = jet.visible_diffuse = False
            parts.append(jet)
        P.append(S.track(K.group(parts, 'Spectra', centre)))
    def play(t):
        for j, o in enumerate(P):
            o.scale.z = .84+.22*sin(flow*t-j*.83) if flow else .78+.37*sin(3.7*t-j*.83)
    def draw(t):      # by day there is no water in the pipes
        for v in tides: v.default_value = 1.5*t
        for o in P:
            for q in o.children: q.hide_render = not flow_on(t)
    if flow: S.live(draw)
    return play


def quay_lamps(S, gap=.40):
    """The promenade round Marina Bay: a small warm globe on a thin post on the
    granite, every few steps. Free of the river's mouth and of what stands there."""
    import math
    rim = L.spline(L.BAY, 24)
    river = L.spline(L.RIVER, 10, closed=False)
    keep = [(*L.PLACE['merlion'][:2], .74), (*L.PLACE['artscience'][:2], .50), (*L.PLACE['helix'][:2], .42)]
    zinc, bulb = K.metal('#61707D', rough=.32), led('Quay lamp', '#FFBE78', 5.)
    posts, globes, since = None, None, gap
    n = 0
    for i, p in enumerate(rim):
        a, b = rim[i-1], rim[(i+1) % len(rim)]
        since += math.dist(p, a)
        if since < gap: continue
        d = math.hypot(b[0]-a[0], b[1]-a[1])
        x, y = p[0]+(b[1]-a[1])/d*.075, p[1]-(b[0]-a[0])/d*.075
        if any(math.hypot(x-u, y-v) < r for u, v, r in keep) or min(math.dist((x, y), q) for q in river) < .34: continue
        since = 0.
        z = L.GROUND+.055
        if posts is None:
            posts = K.lathe([(0, 0), (.011, 0), (.011, .008), (.0045, .014), (.0038, .118), (.007, .122), (0, .122)], zinc, 10, (x, y, z), name='Quay post')
            globes = K.blob(.0125, bulb, rough=0., sub=2, loc=(x, y, z+.133), name='Quay globe')
        else:
            for o, h in ((posts, 0.), (globes, .133)):
                q = K.link(o.copy())
                q.location = (x, y, z+h)
        n += 1
    print('QUAY lamps', n, flush=True)


def mirror(S, night, strength=.6):
    """The lit town in the dark water. The sea of the lap is rebuilt after the
    shot (fx/lagoon), so this goes in with the first picture: one more glossy
    layer over the water, under its foam. It is there only by night, only for
    the lens and only close by: from above and out at the horizon the sea
    stays as it is."""
    from beams import Graph
    knob = []

    def build():
        sea = bpy.data.objects.get('water')
        tree = sea.data.materials[0].node_tree
        nodes = tree.nodes
        glass = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value > .9)
        foam = next((n for n in nodes if n.type == 'MIX_SHADER' and n.inputs[2].links
                     and n.inputs[2].links[0].from_node.type == 'BSDF_PRINCIPLED'
                     and n.inputs[2].links[0].from_node != glass), None)
        target = foam.inputs[1] if foam else next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output).inputs['Surface']
        water = target.links[0].from_socket
        g = Graph.__new__(Graph)      # its few lines of plumbing, without emptying the tree
        g.t, g.n, g.l = tree, tree.nodes, tree.links
        geo = g.node('ShaderNodeNewGeometry', out='Normal').node.outputs
        # Waves that run on to the beach, long across and short along the
        # line of sight, so that a lamp becomes a column of broken strokes.
        run = g.node('ShaderNodeCombineXYZ', 0., g.knob('Night drift'), 0.)
        place = g.v('ADD', geo['Position'], run)
        fine, long = [g.node('ShaderNodeTexNoise', g.v('MULTIPLY', place, k), g.knob(name), 1., detail, out=0, noise_dimensions='4D')
                      for k, name, detail in (((5.2, 27., 1.), 'Night ripple', 1.3), ((1.7, 6.8, 1.), 'Night swell', .6))]
        bump = g.node('ShaderNodeBump').node
        bump.inputs['Strength'].default_value = bump.inputs['Distance'].default_value = 1.
        g.l.new(g.m('ADD', g.m('MULTIPLY', fine, .0085), g.m('MULTIPLY', long, .016)), bump.inputs['Height'])
        g.l.new(geo['Normal'], bump.inputs['Normal'])
        calm = bump.outputs[0]
        slope = g.v('DOT_PRODUCT', geo['Incoming'], geo['Normal'])
        ray = g.node('ShaderNodeLightPath', out='Is Camera Ray').node.outputs
        k = g.m('MULTIPLY', g.knob('Night mirror'), ray['Is Camera Ray'])
        k = g.m('MULTIPLY', k, g.step(slope, .50, .86, 1., 0.))
        k = g.m('MULTIPLY', k, g.step(ray['Ray Length'], 8., 17., 1., 0.))
        k = g.m('MULTIPLY', k, g.m('SUBTRACT', 1., geo['Backfacing']))
        shine = g.node('ShaderNodeBsdfAnisotropic', (.84, .93, 1., 1.), .06).node
        g.l.new(calm, shine.inputs['Normal'])
        g.l.new(g.node('ShaderNodeMixShader', k, water, shine.outputs[0]), target)
        knob.extend(tree.nodes[n].outputs[0] for n in ('Night mirror', 'Night drift', 'Night ripple', 'Night swell'))

    def draw(t):
        k = round(strength*night(t), 3)
        if not knob:
            if k <= 0: return
            build()
        if knob[0].default_value != k: knob[0].default_value = k
        if k > 0:
            for q, v in zip(knob[1:], (.012*t, .075*t, .034*t)): q.default_value = v
    S.live(draw)


def shine(S, first=9, last=31):
    """The lit tiles in the sea. Their faces look up, the lens sees them, the
    water does not. So each tile by the shore gets a sheet of its own light on
    the kerb, which nothing sees but a mirror that lies lower than it, on its
    seaward side. It carries the tile's own level, step by step."""
    from beams import Graph
    m = bpy.data.materials.new('Tile light on the water')
    m.use_nodes = True
    m.cycles.emission_sampling = 'NONE'
    g = Graph(m.node_tree)
    heat = g.node('ShaderNodeSeparateXYZ', g.node('ShaderNodeObjectInfo', out='Color')).node.outputs
    place = g.node('ShaderNodeSeparateXYZ', g.node('ShaderNodeTexCoord', out='Object')).node.outputs
    side = g.step(g.m('ABSOLUTE', place[0]), .04, .41, 1., 0.)
    high = g.m('MULTIPLY', g.step(place[2], -.10, .02, 0., 1.), g.step(place[2], -.02, .56, 1., 0.))
    front = g.m('SUBTRACT', 1., g.node('ShaderNodeNewGeometry', out='Backfacing'))
    tint = g.node('ShaderNodeMixRGB', heat[1], (1., .30, .05, 1.), (1., .50, .17, 1.))
    k = g.m('MULTIPLY', g.m('MULTIPLY', g.m('MULTIPLY', heat[0], 1.0), g.m('MULTIPLY', side, high)), front)
    g.node('ShaderNodeOutputMaterial', g.node('ShaderNodeAddShader', g.node('ShaderNodeBsdfTransparent'), g.node('ShaderNodeEmission', tint, k)))
    sheet = bpy.data.meshes.new('Tile light')
    sheet.from_pydata([(-.43, 0, -.10), (.43, 0, -.10), (.43, 0, .56), (-.43, 0, .56)], [], [(0, 1, 2, 3)])
    sheet.materials.append(m)
    pairs = []
    for i, tile in tile_objects():
        if not first <= i <= last: continue
        x, y, h = L.tiles()[0][i]
        o = K.link(bpy.data.objects.new('Tile light', sheet))
        o.location = (x - sin(h)*.40, y + cos(h)*.40, TOP)
        o.rotation_euler = (0, 0, h + pi)      # its face, local -y, to the sea
        o.visible_camera = o.visible_diffuse = o.visible_transmission = o.visible_shadow = o.visible_volume_scatter = False
        o.hide_render = True      # until the first picture: the lawn is laid round everything that stands there
        pairs.append((o, tile))

    def follow(t):
        for o, tile in pairs:
            k, white = tile.color[0], tile.color[1]      # a step is a flash on the tile, in the water only a breath
            c = (min(k, .62) + .3*max(0., k-.62), .5*white, 0., 1.)
            if tuple(o.color) != c: o.color = c
            o.hide_render = k < .004
    S.live(follow)


def night_air():
    """Shade the lower sky on the existing camera backcloth. The high
    clouds and their silver edges stay at the filmed exposure."""
    m = bpy.data.materials.get('sky plane')
    if m:
        tree = m.node_tree
        e = next(n for n in tree.nodes if n.type == 'EMISSION')
        y = tree.nodes.new('ShaderNodeSeparateXYZ')
        pin(tree, y.inputs[0], tree.nodes.new('ShaderNodeTexCoord').outputs['Window'])
        v = tree.nodes.new('ShaderNodeMapRange')
        v.interpolation_type = 'SMOOTHSTEP'
        for i, x in enumerate((y.outputs[1], .46, .72, .30, .96)):
            pin(tree, v.inputs[i], x)
        pin(tree, e.inputs[1], v.outputs[0])
