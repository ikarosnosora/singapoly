"""Shared look for the miniature Singapore: palette, materials, rounded geometry, studio, camera, one-at-a-time GPU renders.
Units: 1 Blender unit = 1 board unit. The whole island is about 26 x 15. z = up, front of a building faces -y.
A model file: models/<id>.py with build() -> list of objects; run  ./go models/<id>.py  -> out/<id>.blend + out/<id>-*.png"""
import bpy, bmesh, math, os, sys, time, random
try: import fcntl      # not on Windows. Only needed where several processes take turns on one graphics card
except ImportError: fcntl = None
from mathutils import Vector, Matrix, Euler, noise
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
TAU = math.tau
FINE = True  # turned feet and inlaid track, see turning.py

# ---------- palette: calm, warm, a little chalky. Saturation lives in small things (lanterns, doors, flowers), never in big ones.
PAL = dict(
    ivory='#F3EBDD', white='#F7F3EA', stone='#D9CDB9', sand='#E8CFA0', concrete='#C9C2B6', slate='#5C6672', ink='#2B2F3A',
    terracotta='#C9674A', brick='#B65440', coral='#E7806A', blush='#EDB3A6', peach='#F0C09A', butter='#EFCB7A', mustard='#D9A441',
    jade='#2F7D6B', mint='#A9D3BE', sage='#8FB08C', leaf='#5E9A4B', leaf_dark='#3B7442', leaf_lime='#96BC57', grass='#8DB765',
    sky='#9CC7DA', teal='#2E8C97', navy='#2A3F66', lilac='#B9A5D1', plum='#8A5A8C', magenta='#C94F86', red='#C8372D', gold='#D9A94A',
    window='#234653', window_warm='#FFD08A', wood='#A9713F', wood_dark='#6B4427', road='#6E6F76')
def lin(h):
    if not isinstance(h, str): return tuple(h)[:3]
    h = PAL.get(h, h).lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v)
def rgba(h): return (*lin(h), 1.0)

# ---------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences; kind = 'METAL' if sys.platform == 'darwin' else 'OPTIX'; p.compute_device_type = kind; p.get_devices()
    for d in p.devices: d.use = d.type == kind
    c = s.cycles; c.device = 'GPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_use_gpu = True; c.use_adaptive_sampling = True; c.adaptive_threshold = .015
    c.max_bounces = 10; c.diffuse_bounces = 5; c.glossy_bounces = 5; c.transmission_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.blur_glossy = .6
    s.render.use_persistent_data = True; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; s.render.image_settings.file_format = 'PNG'; s.render.film_transparent = False
    return s

# ---------- materials (all share the same recipe: base colour, crevice tint from AO, tiny surface variation, sensible roughness)
_M = {}
def night_group():
    g = bpy.data.node_groups.get('Night')
    if g: return g
    g = bpy.data.node_groups.new('Night', 'ShaderNodeTree'); g.interface.new_socket('Night', in_out='OUTPUT', socket_type='NodeSocketFloat'); v = g.nodes.new('ShaderNodeValue'); v.name = 'Night'; v.outputs[0].default_value = 0; o = g.nodes.new('NodeGroupOutput'); g.links.new(v.outputs[0], o.inputs[0]); return g
def set_night(k):
    for g in bpy.data.node_groups:
        if g.name.startswith('Night') and 'Night' in g.nodes: g.nodes['Night'].outputs[0].default_value = k
def mat(name, color='ivory', rough=.5, metal=0., coat=0., coat_rough=.08, sss=0., sss_tint=None, sheen=0., trans=0., ior=1.46, alpha=1., bump=0., bump_scale=60., var=.0, ao=.55, ao_dist=.18, glow=None, glow_k=0., night_glow=0., spec=.5, panel=None):
    """panel = (columns, rows, line width) seams drawn along the UV map; var = brightness variation between separate objects, copies and loose parts; glow = always on; night_glow = only when set_night(k) is raised"""
    key = f'{name}|{color}'
    if key in _M:
        try: _M[key].name; return _M[key]
        except ReferenceError: pass
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n.get('Principled BSDF') or n.new('ShaderNodeBsdfPrincipled'); I = b.inputs
    I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['IOR'].default_value = ior; I['Alpha'].default_value = alpha; I['Specular IOR Level'].default_value = spec
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = coat_rough; I['Transmission Weight'].default_value = trans; I['Sheen Weight'].default_value = sheen
    I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (1., .55, .35); I['Subsurface Scale'].default_value = .06
    base = n.new('ShaderNodeRGB'); base.outputs[0].default_value = rgba(color); out = base.outputs[0]
    def mix(kind, fac, a, c):
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind; s = [q for q in x.inputs if q.enabled];
        (l.new(fac, s[0]) if hasattr(fac, 'links') else setattr(s[0], 'default_value', fac)); l.new(a, s[1]); (l.new(c, s[2]) if hasattr(c, 'links') else setattr(s[2], 'default_value', c)); return [q for q in x.outputs if q.enabled][0]
    if var:
        o = n.new('ShaderNodeObjectInfo'); o2 = n.new('ShaderNodeNewGeometry'); w = n.new('ShaderNodeMath'); w.operation = 'ADD'; w2 = n.new('ShaderNodeMath'); w2.operation = 'FRACT'; l.new(o.outputs['Random'], w.inputs[0]); l.new(o2.outputs['Random Per Island'], w.inputs[1]); l.new(w.outputs[0], w2.inputs[0]); h = n.new('ShaderNodeHueSaturation'); r = n.new('ShaderNodeMapRange'); r.inputs[3].default_value = 1 - var; r.inputs[4].default_value = 1 + var * .6; l.new(w2.outputs[0], r.inputs[0]); l.new(r.outputs[0], h.inputs['Value']); l.new(out, h.inputs['Color']); out = h.outputs[0]
    if ao and not trans and not metal:   # crevices keep their hue and get deeper, instead of going grey
        a = n.new('ShaderNodeAmbientOcclusion'); a.samples = 6; a.inputs['Distance'].default_value = ao_dist; r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = .15; r.inputs[2].default_value = .95; r.inputs[3].default_value = ao; r.inputs[4].default_value = 0; l.new(a.outputs['AO'], r.inputs[0])
        d = n.new('ShaderNodeHueSaturation'); d.inputs['Saturation'].default_value = 1.25; d.inputs['Value'].default_value = .55; l.new(out, d.inputs['Color']); out = mix('MIX', r.outputs[0], out, d.outputs[0])
    l.new(out, I['Base Color'])
    if sss and sss_tint: I['Subsurface Radius'].default_value = lin(sss_tint)
    if bump:
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = bump_scale; t.inputs['Detail'].default_value = 3; tc = n.new('ShaderNodeTexCoord'); l.new(tc.outputs['Object'], t.inputs['Vector']); q = n.new('ShaderNodeBump'); q.inputs['Strength'].default_value = bump; q.inputs['Distance'].default_value = .02; l.new(t.outputs[0], q.inputs['Height']); l.new(q.outputs[0], I['Normal'])
        r = n.new('ShaderNodeMapRange'); r.inputs[3].default_value = rough - .06; r.inputs[4].default_value = rough + .08; l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], I['Roughness'])
    if panel:
        uv = n.new('ShaderNodeUVMap'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0]); ln = []
        def M(op, a, c=None):
            q = n.new('ShaderNodeMath'); q.operation = op
            for i, v in enumerate((a, c)):
                if v is not None: (l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v))
            return q.outputs[0]
        for i in [i for i in (0, 1) if panel[i]]: f = M('FRACT', M('MULTIPLY', sp.outputs[i], panel[i])); e = M('MINIMUM', f, M('SUBTRACT', 1., f)); ln.append(M('LESS_THAN', e, panel[2] * panel[i]))
        L = M('MAXIMUM', ln[0], ln[-1]); src = I['Base Color'].links[0].from_socket; dk = n.new('ShaderNodeHueSaturation'); dk.inputs['Value'].default_value = .72; l.new(src, dk.inputs['Color']); l.new(mix('MIX', L, src, dk.outputs[0]), I['Base Color'])
    if glow or night_glow:
        I['Emission Color'].default_value = rgba(glow or color)
        if night_glow:
            g = n.new('ShaderNodeGroup'); g.node_tree = night_group(); k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = night_glow; k.inputs[2].default_value = glow_k; l.new(g.outputs[0], k.inputs[0]); l.new(k.outputs[0], I['Emission Strength'])
        else: I['Emission Strength'].default_value = glow_k
    _M[key] = m; return m
def ceramic(c='ivory', **k): return mat(f'ceramic-{c}', c, **{**dict(rough=.34, coat=.45, coat_rough=.12, sss=.12), **k})          # walls of the hero buildings
def clay(c='stone', **k): return mat(f'clay-{c}', c, **{**dict(rough=.72, sss=.10, bump=.10, spec=.35), **k})                       # ground, plinths, quiet surfaces
def paint(c='coral', **k): return mat(f'paint-{c}', c, **{**dict(rough=.42, coat=.25, coat_rough=.2), **k})                         # doors, roofs, vehicles
def leafy(c='leaf', **k): return mat(f'leaf-{c}', c, **{**dict(rough=.62, sss=.35, sss_tint=(.35, .6, .12), bump=.25, bump_scale=38, var=.16, spec=.3), **k})
def metal(c='gold', **k): return mat(f'metal-{c}', c, **{**dict(rough=.26, metal=1, bump=.03, bump_scale=120), **k})
def glass(c='window', **k): return mat(f'glass-{c}', c, **{**dict(rough=.10, coat=.7, coat_rough=.03, var=.22, ao=.3, spec=.5, glow='window_warm', night_glow=2.2), **k})    # opaque "window" glass: dark, glossy, lights up at night
def clear(c='white', **k): return mat(f'clear-{c}', c, **{**dict(rough=.03, trans=1, ior=1.3), **k})                                 # real see-through glass, for domes and canopies
def lamp(c='window_warm', **k): return mat(f'lamp-{c}', c, **{**dict(rough=.5, glow=c, glow_k=.6, night_glow=7), **k})               # lanterns, bulbs

# ---------- geometry. Every edge you can see is rounded; r is the rounding radius.
def link(o, coll=None): (coll or bpy.context.scene.collection).objects.link(o); return o
def smooth(o, angle=40):
    me = o.data
    for p in me.polygons: p.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle))
    bm.to_mesh(me); bm.free(); return o
def mesh(name, verts, faces, m=None, sm=40, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate(); me.update(); o = link(bpy.data.objects.new(name, me), coll)
    if m: me.materials.append(m)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return smooth(o, sm) if sm else o
def weighted(o):
    w = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; return o
def rounded(o, r=.02, seg=3, angle=30):
    """bevel modifier + weighted normals: soft highlights on every edge without losing flat faces"""
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = r; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.miter_outer = 'MITER_ARC'
    for p in o.data.polygons: p.use_smooth = True
    return weighted(o)
def subsurf(o, lv=2):
    s = o.modifiers.new('subsurf', 'SUBSURF'); s.levels = s.render_levels = lv
    for p in o.data.polygons: p.use_smooth = True
    return o
def at(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; return o
def box(size, loc=(0, 0, 0), m=None, r=.02, seg=3, rot=(0, 0, 0), name='box'):
    """loc = centre of the BOTTOM face"""
    x, y, z = size[0] / 2, size[1] / 2, size[2]; o = mesh(name, [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, 0)
    if r: rounded(o, min(r, min(size) * .48), seg)
    return at(o, loc, rot)
def lathe(profile, m=None, seg=96, loc=(0, 0, 0), name='lathe', sm=35):
    """profile = [(radius, z), ...] bottom to top. Starts and ends on the axis = solid; otherwise it is closed into a ring (tyre, rim, collar)"""
    if profile[0][0] > 1e-6 and profile[-1][0] > 1e-6: profile = list(profile) + [profile[0]]
    V, F = [], []; n = len(profile)
    for i in range(seg):
        a = i / seg * TAU; V += [(p[0] * math.cos(a), p[0] * math.sin(a), p[1]) for p in profile]
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1): F.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    o = mesh(name, V, F, m, 0); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return at(smooth(o, sm), loc)
def cyl(rad, h, loc=(0, 0, 0), m=None, r=.02, seg=64, top=None, name='cyl'):
    t = rad if top is None else top; r = min(r, rad * .5, h * .5, max(t, .001) * .5); q = [(rad - r + r * math.sin(a), r - r * math.cos(a)) for a in (0, .4, .8, 1.2, math.pi / 2)]; u = [(t - r + r * math.cos(a), h - r + r * math.sin(a)) for a in (0, .4, .8, 1.2, math.pi / 2)]
    return lathe([(0, 0)] + q + u + [(0, h)], m, seg, loc, name)
def loft(rings, m=None, closed=True, caps=True, name='loft', sm=40, uv=False):
    """rings = list of equally long point lists; closed = each ring is a loop"""
    n = len(rings[0]); V = [p for R in rings for p in R]; F = []; w = n if closed else n - 1
    for i in range(len(rings) - 1):
        for k in range(w): a, b = i * n + k, i * n + (k + 1) % n; F.append((a, b, b + n, a + n))
    if caps and closed: F += [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    o = mesh(name, V, F, m, sm)
    if uv:   # u runs around the ring, v along the loft
        L = o.data.uv_layers.new(name='UVMap'); R = len(rings) - 1
        for p in o.data.polygons:
            ks = [o.data.loops[i].vertex_index % n for i in p.loop_indices]; wrap = max(ks) - min(ks) > 1
            for i, k in zip(p.loop_indices, ks): L.data[i].uv = ((n if wrap and k == 0 else k) / w, (o.data.loops[i].vertex_index // n) / R)
    return o
def prism(poly, h, m=None, loc=(0, 0, 0), r=.02, seg=3, name='prism'):
    """poly = 2D outline, counter-clockwise; extruded upward"""
    n = len(poly); o = mesh(name, [(x, y, 0) for x, y in poly] + [(x, y, h) for x, y in poly], [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], m, 0)
    if r: rounded(o, r, seg)
    return at(o, loc)
def tube(pts, rad=.02, m=None, cyclic=False, seg=10, smooth_path=True, name='tube'):
    """a round bar along points; smooth_path = curved, otherwise straight segments"""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = rad; c.bevel_resolution = max(1, seg // 4); c.use_fill_caps = True; s = c.splines.new('POLY' if not smooth_path else 'NURBS'); s.points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    if smooth_path: s.order_u = 4; s.use_endpoint_u = True; c.resolution_u = 6
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    if m: c.materials.append(m)
    return link(bpy.data.objects.new(name, c))
def copies(src, places, coll=None):
    """linked duplicates (shared mesh). places = [(loc, rot_z or euler, scale)]"""
    L = []
    for p in places:
        loc, rot, sc = (list(p) + [0, 1])[:3] if len(p) < 3 else p; o = src.copy(); link(o, coll); at(o, loc, rot if hasattr(rot, '__len__') else (0, 0, rot), sc); L.append(o)
    return L
def group(objs, name='group', loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    e = link(bpy.data.objects.new(name, None)); e.empty_display_size = .1
    for o in objs:
        if o.parent is None: o.parent = e
    at(e, loc, rot, scale); return e
def retire(o):
    """take an object out of the model. bpy crashes if objects are deleted after a render or bake, so hide instead of removing"""
    o.hide_render = True; o.hide_viewport = True;  o['retired'] = True; o.parent = None
def alive(): return [o for o in bpy.context.scene.objects if not o.get('retired')]
def bake(objs, name='part'):
    """apply all modifiers and join into one mesh (keeps every material). Use for hundreds of small parts"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []; uvl = bm.loops.layers.uv.new('UVMap')
    for o in objs:
        e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); idx = []
        for mt in me.materials:
            if mt is not None and mt not in mats: mats.append(mt)
            idx.append(mats.index(mt) if mt is not None else 0)
        t = bmesh.new(); t.from_mesh(me); t.transform(e.matrix_world); tu = t.loops.layers.uv.active; mp = [bm.verts.new(v.co) for v in t.verts]
        for ed in t.edges:
            if not ed.smooth: q = bm.edges.get((mp[ed.verts[0].index], mp[ed.verts[1].index])) or bm.edges.new((mp[ed.verts[0].index], mp[ed.verts[1].index])); q.smooth = False
        for f in t.faces:
            try: g = bm.faces.new([mp[v.index] for v in f.verts])
            except ValueError: continue
            g.smooth = f.smooth; g.material_index = idx[f.material_index] if idx else 0
            if tu:
                for l1, l2 in zip(g.loops, f.loops): l1[uvl].uv = l2[tu].uv
        t.free()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mt in mats: me.materials.append(mt)
    me.validate(); me.update(); [retire(o) for o in objs]; return link(bpy.data.objects.new(name, me))
def blob(rad=1, m=None, seed=0, rough=.18, sub=4, squash=(1, 1, 1), freq=1.6, loc=(0, 0, 0), name='blob'):
    """soft lump: foliage pads, bushes, rocks, clouds"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); off = Vector((seed * 7.1, seed * 3.3, seed * 1.7))
    for v in bm.verts: p = v.co.normalized(); k = 1 + rough * noise.noise(p * freq + off) * 2 + rough * .45 * noise.noise(p * freq * 2.7 + off); v.co = Vector((p.x * squash[0], p.y * squash[1], p.z * squash[2])) * k * rad
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(name, me));
    if m: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return at(o, loc)

# ---------- light, stage, camera
def world(sky=(.62, .78, .95), ground=(.95, .80, .62), k=.55):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n['Background']; bg.inputs[1].default_value = k
    t = n.new('ShaderNodeTexCoord'); s = n.new('ShaderNodeSeparateXYZ'); r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .38; r.color_ramp.elements[0].color = (*ground, 1); r.color_ramp.elements[1].position = .72; r.color_ramp.elements[1].color = (*sky, 1); a = n.new('ShaderNodeMapRange'); a.inputs[1].default_value = -1
    l.new(t.outputs['Generated'], s.inputs[0]); l.new(s.outputs[2], a.inputs[0]); l.new(a.outputs[0], r.inputs[0]); l.new(r.outputs[0], bg.inputs[0]); return w
def light(kind, loc, target=(0, 0, 0), k=1., size=1., color=(1, 1, 1), size_y=None):
    d = bpy.data.lights.new(kind, kind); d.energy = k; d.color = color; o = link(bpy.data.objects.new(kind, d)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'SUN': d.angle = math.radians(size)
    elif kind == 'AREA': d.size = size; d.shape = 'RECTANGLE'; d.size_y = size_y or size
    return o
def studio(size=3., bg='#DDD8CF', night=0.):
    """neutral review studio, sized to the model: big soft key from the upper left, cool sky, warm bounce"""
    S = size; F = 14 * S; m = mat('floor', bg, rough=.8, ao=0, spec=.2); pts = [(-F, 0)] + [(0, 0)]; prof = [(-F, 0), (F * .55, 0)] + [(F * .55 + F * .25 * math.sin(a), F * .25 - F * .25 * math.cos(a)) for a in [i / 12 * math.pi / 2 for i in range(1, 13)]] + [(F * .8, F)]
    loft([[(-F, y, z), (F, y, z)] for y, z in prof], m, closed=False, name='stage'); d = 1 - .93 * night
    world(k=.62 * d if not night else .10, sky=(.62, .78, .95) if not night else (.10, .16, .42), ground=(.95, .80, .62) if not night else (.10, .08, .16)); light('SUN', (-6, -7, 9), k=3.1 * d, size=9, color=(1, .93, .82) if not night else (.45, .6, 1)); light('AREA', (6 * S, -3 * S, 4 * S), (0, 0, S * .4), k=22 * S * S * d, size=5 * S, color=(1, .86, .74)); light('AREA', (2 * S, 6 * S, 5 * S), (0, 0, S * .5), k=34 * S * S * d, size=4 * S, color=(.80, .90, 1)); set_night(night)
def camera(loc, target, lens=70, fstop=None, focus=None):
    c = bpy.data.objects.get('cam')
    if not c: c = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam')))
    c.location = loc; c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens; c.data.clip_end = 500; c.data.dof.use_dof = bool(fstop)
    if fstop: c.data.dof.aperture_fstop = fstop; c.data.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = c; return c
_held = [0]; CLOUD = sys.platform != 'darwin'      # the rented machine has the memory for several shots at once: no line there
def heat():
    """how hard macOS is braking (0 nothing, 1 a little, 2 heavily, 3 emergency) and the battery in degrees: the MacBook Air has no fan"""
    import subprocess, re
    q = lambda *c: subprocess.run(c, capture_output=True, text=True, timeout=10).stdout
    try: return int(q('notifyutil', '-g', 'com.apple.system.thermalpressurelevel').split()[-1]), int(re.search(r'"Temperature"\s*=\s*(\d+)', q('ioreg', '-rn', 'AppleSmartBattery', '-l')).group(1)) / 100
    except Exception: return 0, 0.
def cool():
    """before every turn on the GPU, while holding it, so nobody renders meanwhile: a breather of up to a minute and a half when macOS brakes heavily, a real stop (at most a quarter of an hour) in an emergency or with a warm battery"""
    t0 = time.time(); h = heat()
    if h[0] > 1 or h[1] >= 40:
        most = 900 if h[0] > 2 or h[1] >= 40 else 90
        print(f'HOT {h}, waiting', flush=True)
        while time.time() - t0 < most and (h[0] > 1 or h[1] >= 38.5): time.sleep(10); h = heat()
    open(os.path.join(HERE, '.heat'), 'a').write(f'{time.strftime("%d %H:%M:%S")} {h[0]} {h[1]:.1f} waited {time.time() - t0:.0f}\n')
class gpu:
    """the one GPU, re-entrant. A render keeps 4-6 GB alive, so a whole review holds it once instead of taking turns shot by shot (that filled the swap)"""
    def __enter__(self):
        _held[0] += 1
        if _held[0] > 1 or CLOUD: return self
        o = lambda n: open(os.path.join(HERE, n), 'w'); self.f, self.g, self.l = o('.gpu.lock'), o('.gpu.first'), None; t0 = time.time()
        if os.environ.get('FIRST') or any(w in ' '.join(sys.argv) for w in ('fx/', 'clouds2', '/skin', '/sky', '/beams')):      # light tests and shots of the film: one after the other in their own line, and after each of them everybody else gets one turn
            self.l = o('.gpu.line'); fcntl.flock(self.l, fcntl.LOCK_EX); fcntl.flock(self.g, fcntl.LOCK_EX); fcntl.flock(self.f, fcntl.LOCK_EX); cool(); return self
        got = False
        while True:      # everybody else asks only while no shot is waiting; the gap in __exit__ is their chance
            try:
                fcntl.flock(self.g, fcntl.LOCK_SH | fcntl.LOCK_NB)
                try: fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError: pass
                else: got = True
                finally: fcntl.flock(self.g, fcntl.LOCK_UN)
            except OSError: pass
            if got: cool(); return self
            time.sleep(.3 if time.time() - t0 > 600 else 1.)
    def __exit__(self, *a):
        _held[0] -= 1
        if _held[0] or CLOUD: return
        self.f.close(); self.g.close()
        if self.l:      # after every third shot the others get a turn
            c = os.path.join(HERE, '.gpu.count'); n = (int(open(c).read() or 0) if os.path.exists(c) else 0) + 1; open(c, 'w').write(str(n)); n % 3 or time.sleep(2.2); self.l.close()
def shot(path, loc=None, target=(0, 0, 0), lens=70, res=(960, 720), samples=64, **k):
    """renders wait for each other: one GPU, one render at a time, across all processes"""
    if loc is not None: camera(loc, target, lens, **k)
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100; s.cycles.samples = samples; s.render.filepath = path if os.path.isabs(path) else os.path.join(OUT, path)
    with gpu(): t = time.time(); bpy.ops.render.render(write_still=True); print(f'SHOT {s.render.filepath} {time.time() - t:.1f}s', flush=True)
def picture(path, plain=(.5, .5, .5, 1.)):
    """a picture from the disk. One that is not part of this project (private, or to be fetched first) becomes a plain one, and the model still builds"""
    if os.path.isfile(path): return bpy.data.images.load(path, check_existing=True)
    print('NO PICTURE', path, '-> plain', flush=True); n = 'plain ' + os.path.basename(path); im = bpy.data.images.get(n) or bpy.data.images.new(n, 4, 4, alpha=True); im.pixels = list(plain) * 16; im.pack(); return im
def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in objs:
        if o.type in ('MESH', 'CURVE', 'FONT'): e = o.evaluated_get(dg); P += [e.matrix_world @ Vector(c) for c in e.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
def tris():
    dg = bpy.context.evaluated_depsgraph_get(); return sum(len(o.evaluated_get(dg).data.polygons) for o in alive() if o.type == 'MESH')
def review(id, build, views=((-35, 22), (35, 22), (145, 22), (0, 62)), close=None, res=(960, 720), samples=64, night=True, lens=80):
    """standard review: 4 angles, a close-up and a night view -> out/<id>-sheet.png, and the model alone in out/<id>.blend"""
    s = reset(); objs = build(); bpy.context.view_layer.update(); new = alive(); lo, hi = bounds(new); c = (lo + hi) / 2; R = max((hi - lo).length / 2, .2)
    bpy.data.libraries.write(os.path.join(OUT, f'{id}.blend'), {*new}, fake_user=True); print(f'MODEL {id} objects {len(new)} faces {tris()} size {tuple(round(v, 2) for v in hi - lo)} lo {tuple(round(v, 2) for v in lo)}', flush=True)
    studio(max(R, .4)); F = []; dist = R * lens / 36 * 1.85
    lock = gpu(); lock.__enter__()
    def cam(az, el, d=dist, t=c): a, e = math.radians(az), math.radians(el); return (t[0] + d * math.sin(a) * math.cos(e), t[1] - d * math.cos(a) * math.cos(e), t[2] + d * math.sin(e))
    for i, (az, el) in enumerate(views): f = f'{id}-{i}.png'; shot(f, cam(az, el), c, lens, res, samples); F.append(f)
    for i, q in enumerate(close or [(-25, 14, .42, (.5, .5, .6))]): az, el, k, w = q; t = Vector([lo[j] + (hi[j] - lo[j]) * w[j] for j in range(3)]); f = f'{id}-c{i}.png'; shot(f, cam(az, el, dist * k, t), t, lens, res, samples); F.append(f)
    if night:
        for o in [o for o in alive() if o.name.startswith(('stage', 'SUN', 'AREA'))]: retire(o)
        studio(max(R, .4), night=1.); f = f'{id}-night.png'; shot(f, cam(views[0][0], 12), c, lens, res, samples); F.append(f)
    lock.__exit__(); return F
