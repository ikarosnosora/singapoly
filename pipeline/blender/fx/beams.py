"""Light you can see in the air, as its own layer: every surface black, only lit air left, half size, screened over the main picture.

    undo = beams.pools(view, light, t0)       optional, BEFORE the main frames of a dawn shot: the same shafts also land on the city (sand, tiles, one side of the merlion). undo() after the last main frame
    ... all main frames of the shot, then in the same scene, camera where it stands at t0:
    undo = beams.layer(view, light, t0)       view = a name in assemble.VIEW, or None for any other camera. light = 'day' | 'dawn' | 'night'
    for each frame: move the camera and pieces; beams.tick(t); shot(air.png, res=beams.HALF, samples=beams.SAMPLES[light]); beams.fit(main.png, air.png)
    undo()                                    the main scene again, exactly as it was
    beams.over(main.png, air.png, out.png, k)     screen blend, the same as mix-blend-mode: screen or ffmpeg blend=screen; k = 0..1 fades it

fit() once per frame, always: it keeps water blue, leaves green and the paper calm under the light, and at night it lets windows and tiles bleed into the mist. It needs the camera as it was for that frame, so call it right after the shot.
dawn   a few shafts, each aimed at a point: shafts=[(point, width in degrees, strength)], point = (x, y, z) in the city, or (u, v) on screen, 0..1 from the top left. They stay on their points when the camera moves
night  a thin mist that hugs the lit tiles, and the light show on the roof of Marina Bay Sands (FAN)
day    no lit air at all: a breath of distance, painted on by depth. About a second a frame
There is no ambient light in the air, so where nothing shines the layer is black and the picture under it does not change. Any key of LOOK can be overridden: layer(..., strength=.6, slope=30)."""
import bpy, math, os, sys
sys.path[:0] = [p for p in (os.path.dirname(os.path.dirname(os.path.abspath(__file__))),) if p not in sys.path]
from mathutils import Vector
from kit import link, lin
import layout as L
HALF = (540, 960); SAMPLES = {'dawn': 40, 'night': 40, 'day': 24}
# dawn: slope = angle of the shafts on screen (the lamp of assemble.sun('dawn') stands at 17 degrees; raise it to about 28 and the shadows and the shafts agree); reach = distance to the point they fan out from; tint = colour of lit air; land = colour and strength of the same light on the ground (pools)
#       air = (density at the ground, height it thins out over, density higher up); near, far = where the haze starts / is full and where it fades / ends, measured from the focus distance: nothing hangs in front of the subject, and the far end does not add up to fog
# night: tile = the lit tiles in the mist, beam = the roof lasers, toe = black level, takes the last faint veil off
# day: mist = (starts, full, strength), measured from the focus distance
# fall = (starts, ends, what is left): along the shaft, measured from the middle of the city towards the lamp (-) and away from it (+). Bright where the light comes in, almost gone over the sea
LOOK = {
    'dawn':  dict(sun=(13, -5, 4.2), slope=28, reach=24., tint=(1., .60, .33), k=7.5, air=(.016, 1.6, .0030), near=(-2.5, 2.5), far=(6., 11.), fall=(-10., 3., .06), size=.16, toe=.005, land=((1., .66, .42), .22),
                  shafts=[((.40, .30), .55, .7), ((.55, .34), 1.5, 1.), ((.68, .38), .40, .6), ((.80, .42), .95, .8)]),
    'day':   dict(sun=None, tint=(1., .90, .74), mist=(1.5, 17., .17), toe=0.),
    'night': dict(sun=None, tile=14., beam=1., tint=(1., .60, .24), air=(.13, .15, 0.), near=(-7., -1.), far=(60., 80.), toe=.05)}
VIEW = {('hero', 'dawn'): dict(shafts=[((.27, .30), .50, .7), ((.42, .36), 1.35, 1.), ((.53, .38), .36, .6), ((.66, .42), .85, .85)], land=((1., .66, .42), .15)),
        ('run', 'dawn'): dict(shafts=[((.16, .16), .6, .6), ((.38, .24), 1.7, 1.), ((.54, .28), .45, .6), ((.70, .30), 1.0, .75)], land=((1., .66, .42), .34))}
# Marina Bay Sands: (degrees on screen, 0 = right, 90 = up; tilt towards the camera; colour; strength; place along the roof -1..1). One family of cool white-blue, never more than three. low = for cameras that have the roof at the top of the frame
FAN = {'high': ((62, 3, '#DCEDFF', 1., .70), (88, 0, '#EEF6FF', .8, .05), (117, 3, '#DCEDFF', 1., -.70)),
       'low': ((13, 0, '#DCEDFF', 1., .92), (38, 0, '#EEF6FF', .75, .84), (154, 0, '#DCEDFF', 1., -.92))}
SWAY = 4.; BEAM, LAMP = .45, 1.0      # how bright: the cones next to their lamps, the glow around the lamps
_S = {}
class Graph:
    """a few lines of node plumbing"""
    def __init__(g, tree): g.t = tree; g.n = tree.nodes; g.l = tree.links; g.n.clear()
    def node(g, kind, *ins, out=0, name=None, **kw):
        q = g.n.new(kind); [setattr(q, a, b) for a, b in kw.items()]
        if name: q.name = name
        for i, v in enumerate(ins):
            if v is None: continue
            if hasattr(v, 'links') and hasattr(v, 'node'): g.l.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[out] if len(q.outputs) else q
    def m(g, op, *a): return g.node('ShaderNodeMath', *a, operation=op)
    def v(g, op, *a, **kw): return g.node('ShaderNodeVectorMath', *a, operation=op, out=1 if op in ('DOT_PRODUCT', 'LENGTH') else 0, **kw)
    def knob(g, name, v=0.): q = g.n.new('ShaderNodeValue'); q.name = name; q.outputs[0].default_value = v; return q.outputs[0]
    def step(g, x, a, b, lo=0., hi=1.): return g.node('ShaderNodeMapRange', x, a, b, lo, hi, interpolation_type='SMOOTHSTEP')
# ---------- the camera
def _cam():
    bpy.context.view_layer.update(); c = bpy.context.scene.camera; q = c.matrix_world.to_quaternion(); return c, c.matrix_world.translation.copy(), q @ Vector((0, 0, -1)), q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))
def _focus(c): return c.data.dof.focus_distance if c.data.dof.use_dof and c.data.dof.focus_distance else 12.
def _tan(c):
    # AUTO fits the long side of the negative. Respect explicit sensor fit too.
    r = bpy.context.scene.render
    aspect = r.resolution_x * r.pixel_aspect_x / (r.resolution_y * r.pixel_aspect_y)
    fit = c.data.sensor_fit
    half = (c.data.sensor_height if fit == 'VERTICAL' else c.data.sensor_width) / (2 * c.data.lens)
    return (half * aspect, half) if fit == 'VERTICAL' or (fit == 'AUTO' and aspect < 1) else (half, half / aspect)
def _ray(u, v): c, _, f, r, up = _cam(); w, h = _tan(c); return f + r * ((u * 2 - 1) * w) + up * ((1 - 2 * v) * h)
def _spot(p): c, o, f, r, up = _cam(); w, h = _tan(c); q = Vector(p) - o; z = q.dot(f); return (.5 + q.dot(r) / z / w / 2, .5 - q.dot(up) / z / h / 2, z) if z > .05 else None
# ---------- turning the scene black
def _black(m):
    """a material turns black (one that is only volume, such as a cloud, turns clear). Returns what is needed to put it back"""
    t = m.node_tree; o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    if not o: return None
    old = [(s, s.links[0].from_socket if s.links else None) for s in (o.inputs['Surface'], o.inputs['Volume'])]
    d = t.nodes.new('ShaderNodeBsdfDiffuse' if old[0][1] or not old[1][1] else 'ShaderNodeBsdfTransparent'); d.inputs[0].default_value = (0, 0, 0, 1) if old[0][1] else (1, 1, 1, 1)
    for s, _ in old: [t.links.remove(k) for k in list(s.links)]
    t.links.new(d.outputs[0], old[0][0])
    def back():
        t.nodes.remove(d); [t.links.new(f, s) for s, f in old if f]
    return back
def _air(look):
    """one box of thin air over the island: thicker near the ground, none over the open sea, starting behind the subject"""
    from kit import box
    m = bpy.data.materials.new('air'); m.use_nodes = True; g = Graph(m.node_tree); lo, H, hi = look['air']; geo = g.node('ShaderNodeNewGeometry'); z = g.node('ShaderNodeSeparateXYZ', geo, out=2)
    d = g.m('ADD', g.m('MULTIPLY', g.m('EXPONENT', g.m('MULTIPLY', g.m('MAXIMUM', g.m('SUBTRACT', z, L.GROUND), 0.), -1 / H)), lo), hi)
    cam = g.node('ShaderNodeSeparateXYZ', g.node('ShaderNodeTexCoord', out=4), out=2); d = g.m('MULTIPLY', d, g.m('MULTIPLY', g.step(cam, g.knob('near0'), g.knob('near1')), g.step(cam, g.knob('far0'), g.knob('far1'), 1., 0.)))
    x = g.node('ShaderNodeSeparateXYZ', geo, out=0); y = g.node('ShaderNodeSeparateXYZ', geo, out=1); edge = g.m('SQRT', g.m('ADD', g.m('POWER', g.m('DIVIDE', x, 17.), 2.), g.m('POWER', g.m('DIVIDE', y, 10.5), 2.))); d = g.m('MULTIPLY', g.m('MULTIPLY', d, g.step(edge, .68, 1., 1., 0.)), g.step(y, -6.6, -4.9))
    s = g.node('ShaderNodeVolumeScatter', (1, 1, 1, 1), d); g.node('ShaderNodeOutputMaterial', None, s); m.cycles.volume_sampling = 'DISTANCE' if look['sun'] else 'MULTIPLE_IMPORTANCE'
    o = box((34, 24, 13), (0, 0, -.3), m, r=0, name='air'); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o
# ---------- dawn: the sun through a few gaps
def _sun(look, k, tint, name='air.sun', land=False):
    """a lamp on the sun's side that shines through a few gaps only. Each gap is a thin sheet of light through the lamp, the camera and one point of the city, so it is seen edge-on, crisp and exactly where it was aimed, instead of adding up to fog"""
    suns = [o for o in bpy.context.scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN' and not o.get('retired')]; c, cam, fwd, right, _ = _cam(); Z = Vector((0, 0, 1)); f0 = _focus(c)
    s = (max(suns, key=lambda o: o.data.energy).rotation_euler.to_quaternion() @ Z if suns else Vector(look['sun'])).normalized()
    if look['slope'] is not None: a = math.radians(look['slope']); r = Vector((right.x, right.y, 0)).normalized(); f = Vector((fwd.x, fwd.y, 0)).normalized(); s = (r * math.copysign(math.cos(a), s.dot(r)) + Z * math.sin(a) + f * s.dot(f) * .4).normalized()
    D = look['reach']; pos = Vector((0, -.6, .6)) + s * D; d = bpy.data.lights.new(name, 'SPOT'); o = link(bpy.data.objects.new(name, d)); o.location = pos; o.rotation_euler = s.to_track_quat('Z', 'Y').to_euler(); d.spot_size = 2 * math.atan(17 / D); d.spot_blend = .5; d.shadow_soft_size = look['size']; d.energy = 1000; d.color = (1, 1, 1); d.use_nodes = True; g = Graph(d.node_tree)
    way = g.node('ShaderNodeNewGeometry', out=4); dot = lambda n: g.v('DOT_PRODUCT', way, name=n); turn = g.m('MULTIPLY', g.m('ARCTAN2', dot('ay'), dot('ax')), 57.2958); drift = g.knob('drift'); f = None; aim = []
    for i, (p, wide, e) in enumerate(look['shafts']):
        aim.append(Vector(p) if len(p) == 3 else cam + _ray(*p) * f0); q = g.m('DIVIDE', g.m('SUBTRACT', turn, g.knob(f'a{i}')), wide / 2)
        soft = g.m('EXPONENT', g.m('MULTIPLY', g.m('MULTIPLY', q, q), -1.6)); w = g.node('ShaderNodeCombineXYZ', g.m('MULTIPLY', q, .9 + .25 * wide), i * 7.3, drift); grain = g.step(g.node('ShaderNodeTexNoise', w, None, 1., 1.5, .5, noise_dimensions='3D'), .25, .68, .62, 1.)      # a few finer rays inside one shaft
        b = g.m('MULTIPLY', g.m('MULTIPLY', soft, grain), e); f = g.m('ADD', f, b) if f else b
    if land:      # where this ray meets the ground: nothing on the open sea, so the light stays with the city and Sentosa
        far = g.m('DIVIDE', pos.z - L.GROUND, g.m('MAXIMUM', g.m('ABSOLUTE', g.node('ShaderNodeSeparateXYZ', way, out=2)), .05)); x, y = (g.m('ADD', pos[i], g.m('MULTIPLY', g.node('ShaderNodeSeparateXYZ', way, out=i), far)) for i in (0, 1))
        shore = g.step(x, -3.4, -1.4, -7.9, -6.3); f = g.m('MULTIPLY', f, g.m('MULTIPLY', g.step(y, shore, g.m('ADD', shore, 1.3)), g.step(y, 5.2, 6.6, 1., 0.)))
    if not land: ray = g.n.new('ShaderNodeLightPath').outputs['Ray Length']; a, b, rest = look['fall']; f = g.m('MULTIPLY', f, g.step(ray, D + a, D + b, 1., rest))
    near_, even = (g.node('ShaderNodeLightFalloff', q, 0., out=i) for q, i in ((.7 * D, 1), (.3, 2))); g.node('ShaderNodeOutputLight', g.node('ShaderNodeEmission', (*tint, 1), g.m('MULTIPLY', g.m('MULTIPLY', f, g.m('ADD', near_, even)), k)))
    o['aim'] = [tuple(p) for p in aim]; o['s'] = tuple(s); _cut(o); return o
def _cut(o, t=0.):
    """turns the sheets of light so that they pass through the camera as it stands now, and still through their points"""
    _, cam, *_ = _cam(); pos = o.location; s = Vector(o['s']); e = (cam - pos).normalized(); x = -s; x = (x - e * x.dot(e)).normalized(); y = e.cross(x); n = o.data.node_tree.nodes; n['ax'].inputs[1].default_value = x; n['ay'].inputs[1].default_value = y; n['drift'].outputs[0].default_value = t * .10
    for i, p in enumerate(o['aim']): q = Vector(p) - pos; n[f'a{i}'].outputs[0].default_value = math.degrees(math.atan2(q.dot(y), q.dot(x)))
def pools(view=None, light='dawn', t=0., strength=1., **look):
    """main picture, dawn: warm light on the ground and the landmarks where the shafts of layer() come down. The scene's own sun stays. Returns undo()"""
    from kit import retire
    lk = {**LOOK[light], **VIEW.get((view, light), {}), **look}
    if not lk.get('land'): return lambda: None
    o = _sun({**lk, 'size': .5}, lk['land'][1] * strength, lk['land'][0], 'sun.pools', True); return lambda: retire(o)
# ---------- night
def _tiles(look, k):
    """the running track: one lamp lying on every tile"""
    T, st = L.tiles(); d = bpy.data.lights.new('air.tile', 'AREA'); d.shape = 'RECTANGLE'; d.size = st * .8; d.size_y = .46; d.energy = k; d.color = look['tint']; O = []
    for i, (x, y, a) in enumerate(T): o = link(bpy.data.objects.new(f'air.tile.{i}', d)); o.location = (x, y, L.GROUND + .16); o.rotation_euler = (math.pi, 0, a); o.visible_camera = False; O.append(o)
    return O
def _keepout():
    """the merlion on screen, with some room around it: (left, right, top) or None"""
    e = bpy.data.objects.get('merlion')
    if not e or e.hide_render or not e.instance_collection: return None
    bpy.context.view_layer.update(); P = [_spot(e.matrix_world @ (o.matrix_basis @ Vector(c))) for o in e.instance_collection.all_objects if o.type == 'MESH' for c in o.bound_box]
    if not P or None in P: return None
    return min(p[0] for p in P) - .02, max(p[0] for p in P) + .02, min(p[1] for p in P) - .05
def _fan(view):
    """which beams, for the camera as it stands: flat ones when the roof is at the top of the picture, and none that would cross the merlion"""
    x, y, h, s = L.PLACE['mbs']; roof = _spot((x, y, L.GROUND + 3.2 * s)); low = roof and roof[1] < .20; F = FAN.get(view) or FAN['low' if low else 'high']; K = _keepout(); O = []; r = bpy.context.scene.render; asp = r.resolution_x / r.resolution_y
    for deg, lean, col, e, q in F:
        b = _spot(_roof(q)); up = 1 if deg < 90 else -1
        def hits(a):
            for j in range(1, 80):
                u, v = b[0] + math.cos(math.radians(a)) * j * .012, b[1] - math.sin(math.radians(a)) * j * .012 * asp
                if K[0] < u < K[1] and v > K[2]: return True
        while b and K and abs(deg - 90) > 12 and (hits(deg - SWAY - 1) or hits(deg + SWAY + 1)): deg += 2 * up
        while any(abs(deg - d) < 9 for d, *_ in O): deg += up
        O.append((deg, lean, col, e, q))
    return O
def _roof(q):
    """a point on the deck of the SkyPark, which is a shallow curve; q = -1..1 along it"""
    x, y, h, s = L.PLACE['mbs']; h = math.radians(h); a = q * 1.62; b = .008 + .043 * a * a - .20; return Vector((x + (math.cos(h) * a - math.sin(h) * b) * s, y + (math.sin(h) * a + math.cos(h) * b) * s, L.GROUND + .01 + 3.21 * s))
def _reach(p, a, most=7.):
    """how far a beam from p at the angle a (radians, on screen) may go before it leaves the picture, in units of the city"""
    b = _spot(p); c = bpy.context.scene.camera; w, h = _tan(c)
    if not b: return most
    u, v, z = b; dx, dy = math.cos(a), -math.sin(a) * w / h; T = [t for t in (((1 - u) if dx > 0 else -u) / (dx or 1e-6), ((1 - v) if dy > 0 else -v) / (dy or 1e-6)) if t > 0]; return min(most, max(.02, min(T or [.02])) * 2 * w * z)
def _sands(view, k, wide=7.5):
    """the light show on the roof. Each beam is a cone of glowing air, not a lamp: no noise, so a thin beam never shimmers. The cone is one unit long and tick() makes it as long as the way to the edge of the picture: it opens with the distance, is soft across, bright at the lamp and gone before the edge. A small soft glow where it starts"""
    from kit import lathe, blob
    O = []; r0, sl = .008, math.tan(math.radians(wide)); up = Vector((0, 0, .06))      # the lamps stand on the deck
    for i, (deg, lean, col, e, q) in enumerate(_fan(view)):
        c = lin(col); m = bpy.data.materials.new(f'air.beam.{i}'); m.use_nodes = True; g = Graph(m.node_tree); m.cycles.volume_step_rate = .25; P = g.node('ShaderNodeTexCoord', out=3); z = g.node('ShaderNodeSeparateXYZ', P, out=2); R = g.m('MULTIPLY_ADD', z, sl, r0); r = g.m('DIVIDE', g.v('LENGTH', g.v('MULTIPLY', P, (1, 1, 0))), R)
        across = g.m('POWER', g.step(r, 0., 1., 1., 0.), 1.3); along = g.m('DIVIDE', g.step(z, 0., .97, 1., 0.), g.m('MULTIPLY_ADD', z, 1.8, 1.)); run = g.m('MULTIPLY', g.m('DIVIDE', along, R), g.knob('gain', 1.)); g.node('ShaderNodeOutputMaterial', None, g.node('ShaderNodeEmission', (*c, 1), g.m('MULTIPLY', g.m('MULTIPLY', across, run), BEAM * k * e)))
        o = lathe([(0, 0), (r0, 0), (r0 + sl, 1.), (0, 1.)], m, 48, name=f'air.beam.{i}'); o.location = _roof(q) + up; o['fan'] = (deg, lean, i); O.append(o)
        w = bpy.data.materials.new(f'air.lamp.{i}'); w.use_nodes = True; g = Graph(w.node_tree); w.cycles.volume_step_rate = .25; r = g.v('LENGTH', g.node('ShaderNodeTexCoord', out=3)); G = .27; soft = g.m('ADD', g.m('POWER', g.step(r, 0., G, 1., 0.), 2.2), g.m('MULTIPLY', g.step(r, 0., .06, 1., 0.), 4.)); g.node('ShaderNodeOutputMaterial', None, g.node('ShaderNodeEmission', tuple(.35 + .65 * v for v in c) + (1,), g.m('MULTIPLY', soft, LAMP * k * e ** .5))); b = blob(G, w, rough=0, sub=3, loc=_roof(q) + up, name=f'air.lamp.{i}'); O.append(b)
    return O
# ---------- day
def _mist(look, k):
    m = bpy.data.materials.new('air.mist'); m.use_nodes = True; m.cycles.emission_sampling = 'NONE'; g = Graph(m.node_tree); d = g.node('ShaderNodeCameraData', out=1); f = g.step(d, g.knob('near0'), g.knob('near1')); g.node('ShaderNodeOutputMaterial', g.node('ShaderNodeEmission', (*look['tint'], 1), g.m('MULTIPLY', f, k))); return m
# ---------- the layer
def tick(t=0.):
    """everything that moves; call once per frame after moving the camera"""
    if not _S: return
    c, pos, fwd, right, up = _cam(); look = _S['look']; f = _focus(c); n = _S['knobs']; flat = Vector((right.x, right.y, 0)).normalized(); back = Vector((-fwd.x, -fwd.y, 0)).normalized(); _S['view'] = (pos, fwd, right, up, _tan(c))
    for o in _S['dark']: o.hide_render = True      # a baked shot switches its own lamps on again with every frame
    if 'mist' in look: a, b, _ = look['mist']; n['near0'].outputs[0].default_value = f + a; n['near1'].outputs[0].default_value = f + b; return
    for k, v in zip(('near0', 'near1', 'far0', 'far1'), (*look['near'], *look['far'])): n[k].outputs[0].default_value = max(.2 if k == 'near0' else 1., f + v)
    for o in _S['lamps']:
        if 'aim' in o: _cut(o, t)
        if 'fan' in o: deg, lean, i = o['fan']; a = math.radians(deg + SWAY * math.sin(t * .55 + i * .8)); d = flat * math.cos(a) + Vector((0, 0, 1)) * math.sin(a) + back * math.sin(math.radians(lean)); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); q = _reach(o.location, math.atan2(d.z, d.dot(flat))); o.scale = (q,) * 3; o.data.materials[0].node_tree.nodes['gain'].outputs[0].default_value = 1 / q
def _toe(vs, t):
    """a soft black level per colour, x * x / (x + t): the last faint veil goes to pure black without an edge where it ends"""
    vs.use_curve_mapping = True; cm = vs.curve_mapping; cm.initialize()
    for cu, k in zip(cm.curves, t):
        while len(cu.points) > 2: cu.points.remove(cu.points[1])
        cu.points[0].location = (0, 0); cu.points[-1].location = (1, 1 / (1 + k)); [cu.points.new(x, x * x / (x + k)) for x in (.004, .008, .016, .03, .06, .12, .3)]
    cm.update()
def layer(view=None, light='day', t=0., strength=1., **look):
    """scene -> light layer. Returns undo(). look = anything in LOOK, to override it"""
    from kit import retire
    s = bpy.context.scene; c = s.cycles; vl = bpy.context.view_layer; lk = {**LOOK[light], **VIEW.get((view, light), {}), **look}; keep = {a: getattr(c, a) for a in ('max_bounces', 'volume_bounces', 'transparent_max_bounces', 'adaptive_min_samples', 'sample_clamp_direct', 'sample_clamp_indirect', 'adaptive_threshold', 'volume_biased', 'volume_step_rate', 'use_denoising')}; world = s.world; vs = s.view_settings; film = s.render.film_transparent, vs.use_curve_mapping
    lamps = [(o, o.hide_render) for o in bpy.data.objects if o.type == 'LIGHT']; mats = []; dark = [o for o, _ in lamps]; ghosts = []; extra = []
    if light == 'day':
        paper = [(o, o.hide_render) for o in bpy.data.objects if o.type == 'MESH' and any(m and m.name.startswith('table') for m in o.data.materials)]; lamps += paper; dark += [o for o, _ in paper]; mist = _mist(lk, lk['mist'][2] * strength); vl.material_override = mist; knobs = mist.node_tree.nodes
    else:
        mats = [b for b in (_black(m) for m in list(bpy.data.materials) if m.node_tree and m.users) if b]; ghosts = [o for o in bpy.data.objects if o.type == 'MESH' and not o.visible_camera and o.visible_shadow]
        for o in ghosts: o.visible_shadow = False
        air = _air(lk); knobs = air.data.materials[0].node_tree.nodes; extra = [air] + ([_sun(lk, lk['k'] * strength, lk['tint'])] if lk['sun'] else []) + (_tiles(lk, strength * lk['tile']) + _sands(view, strength * lk['beam']) if light == 'night' else [])
        _toe(vs, [lk['toe'] * q for q in lk['tint']])
    w = bpy.data.worlds.new('air.dark'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0; s.world = w
    c.max_bounces = 0; c.volume_bounces = 0; c.transparent_max_bounces = 2; c.sample_clamp_direct = 0; c.adaptive_threshold = .03; c.adaptive_min_samples = 24 if light != 'day' else 8; c.volume_biased = True; c.volume_step_rate = 1.; c.use_denoising = light != 'day'; s.render.film_transparent = False
    _S.clear(); _S.update(look=lk, light=light, knobs=knobs, lamps=extra, dark=dark); tick(t)
    def undo():
        [retire(o) for o in extra]; [b() for b in mats]; s.world = world; s.render.film_transparent, vs.use_curve_mapping = film; vl.material_override = None; _S.clear()
        for o, h in lamps: o.hide_render = h
        for o in ghosts: o.visible_shadow = True
        for a, v in keep.items(): setattr(c, a, v)
    return undo
# ---------- pictures
def _load(p, size=None):
    import numpy as np; from PIL import Image
    im = Image.open(p).convert('RGB')
    if size and size != im.size: im = im.reduce(im.width // size[0]) if im.width % size[0] == 0 and im.width > size[0] else im.resize(size, Image.BICUBIC)
    return np.asarray(im, 'f4') / 255
def _save(a, p):
    from PIL import Image; Image.fromarray((a.clip(0, 1) * 255 + .5).astype('u1')).save(p, compress_level=1); return p
def _blur(a, r):
    """soft blur of an (h, w, channels) picture; wide ones are done on a small copy"""
    import numpy as np; from PIL import Image
    if r > 5: h, w, _ = a.shape; q = _blur(a[:h // 4 * 4, :w // 4 * 4].reshape(h // 4, 4, w // 4, 4, -1).mean((1, 3)), r / 4); return np.stack([np.asarray(Image.fromarray(q[..., i]).resize((w, h), Image.BICUBIC)) for i in range(q.shape[2])], 2)
    r = max(1, round(r))
    for ax in (0, 1, 0, 1, 0, 1): p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(3)]); c = np.cumsum(p, ax, dtype='f8'); n = 2 * r + 1; m = a.shape[ax]; a = ((np.take(c, range(n, n + m), ax) - np.take(c, range(0, m), ax)) / n).astype('f4')
    return a
_step = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(((x - a) / (b - a)).clip(0, 1))
_MAP = []
def _sea(h, w):
    """1 where a line of sight comes down in the bay or on the sea; the sea north of the city only counts from high up, further down there are towers in front of it. What stands in front of the water is sorted out by colour in fit()"""
    import numpy as np; from PIL import Image, ImageDraw
    if not _MAP:
        q = 32; im = Image.new('L', (40 * q, 28 * q), 255); d = ImageDraw.Draw(im); to = lambda P: [((x + 20) * q, (y + 14) * q) for x, y in P]; d.rectangle((0, 13 * q, 40 * q, 28 * q), fill=128); d.polygon(to(L.spline(L.COAST, 12)), fill=0); d.polygon(to(L.spline(L.BAY, 12)), fill=255); _MAP.append(np.asarray(im, 'f4') / 255)
    pos, f, r, up, (tw, th) = _S['view']; u, v = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2); d = [f[i] + r[i] * u * tw + up[i] * v * th for i in range(3)]; k = np.where(d[2] < -1e-4, (L.GROUND * .5 - pos.z) / np.minimum(d[2], -1e-4), 0)
    x, y = pos.x + d[0] * k, pos.y + d[1] * k; q = _MAP[0]; X, Y = ((x + 20) * 32).astype(int), ((y + 14) * 32).astype(int); inside = (d[2] < -1e-4) & (X >= 0) & (Y >= 0) & (X < q.shape[1]) & (Y < q.shape[0]); q = np.where(inside, q[Y.clip(0, q.shape[0] - 1), X.clip(0, q.shape[1] - 1)], 0.); north = min(1., max(0., (pos.z - 5) / 5)); return np.where(q > .9, 1., np.where(q > .3, north, 0.)).astype('f4')
def fit(main, beam, out=None, glow=.5, tint=(1., .50, .15), water=None, paper=.62, top=.46):
    """fits the light layer to its main picture and writes it back (or to out): over water only a part of the light, so it stays blue instead of turning to mud; leaves keep their green; the plain paper stays calm; nothing burns out. Night: windows, tiles and lamps of the main picture bleed into the mist"""
    import numpy as np
    light = _S['light']; B = _load(beam)
    if light == 'day': return _save(B, out) if out else beam
    h, w, _ = B.shape; A = _load(main, (w, h)); u = min(w, h) / 540; R, G, Bl = A[..., 0], A[..., 1], A[..., 2]; mx = A.max(2); sat = (mx - A.min(2)) / (mx + 1e-3)
    if light == 'night':
        q = _step((A ** 2.2).max(2, keepdims=True), .55, .88); g = glow * (.50 * _blur(q, 2.5 * u) + .34 * _blur(q, 7 * u) + .10 * _blur(q, 18 * u)); g = g * g / (g + .035) * np.array(tint, 'f4'); B = 1 - (1 - B) * (1 - g.clip(0, 1) ** (1 / 2.2))
    wet = _blur((_sea(h, w) * _step(Bl - R, .0, .06) * _step(sat, .15, .35))[..., None], 1.5 * u); B = B * (1 - (1 - (water if water is not None else .15)) * wet)
    if light == 'dawn':
        from assemble import BACK
        c = np.array([int(BACK['dawn'][i:i + 2], 16) / 255 for i in (1, 3, 5)], 'f4'); sheet = _blur((1 - _step(abs(A / (mx[..., None] + 1e-3) - c / c.max()).max(2), .05, .11))[..., None] * _step(mx, .7, .8)[..., None], 1.5 * u); B = B * (1 - (1 - paper) * sheet)
        v = B.max(2, keepdims=True); B = B * np.where(v > top * .6, (top * .6 + (top * .4) * (1 - np.exp(-(v - top * .6) / (top * .4)))) / (v + 1e-4), 1)
        leaf = _blur((_step(G - np.maximum(.94 * R, Bl), .01, .05) * _step(sat, .18, .36))[..., None], 1.2 * u); B = B * (1 - .85 * leaf)      # leaves stay in front of the light: lit air over a palm turns it brown
    return _save(B, out or beam)
def halo(main, beam, out=None, **k): return fit(main, beam, out, **k)      # older name
def over(main, beam, out, k=1.):
    """main picture + light layer, screen blend"""
    from PIL import Image, ImageChops
    a = Image.open(main).convert('RGB'); b = Image.open(beam).convert('RGB'); b = b.resize(a.size, Image.BICUBIC) if b.size != a.size else b; b = b.point(lambda v: v * k) if k != 1 else b; ImageChops.screen(a, b).save(out, compress_level=1); return out
