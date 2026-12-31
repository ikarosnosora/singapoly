"""Real volume clouds for the miniature Singapore: small, fluffy, lit by the same sun as the city.
Every cloud is grown once (a density field on a voxel grid, geometry nodes) and stored as an OpenVDB file in fx/vdb/. A frame only moves those files around, so animation is cheap.

own pass (empty scene, transparent film):   stage(light); layer(view, light, t, open=1.); shot(path, res=size of the film, samples=SAMPLES)      full size, so that the rim keeps its fine threads; clean() also takes a smaller picture and enlarges it
main scene (the whole city, rendered as usual on its paper):   shadows(t, light, open=1.)      invisible stand-ins, only shadow rays see them
together:                                                      comp(city.png, front.png, out.png)
check after moving a cloud, a shade or a building:             python fx/test_clouds.py check      (no GPU)"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from kit import *
VDB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vdb'); VOX = .015; SIZE, SAMPLES = (1080, 1920), 24
# shape: seed, big puffs, length, depth, height. Crown puffs and crumbs are added by balls()
SHAPES = {'heap': (3, 6, 2.2, 1.1, 1.15), 'bank': (12, 7, 3.1, 1.2, 1.0), 'tower': (23, 5, 1.8, 1.2, 1.50), 'puff': (8, 4, 1.2, .8, .75), 'loaf': (15, 6, 2.5, 1.1, .80)}

# ---------- growing a cloud
class Field:
    """a small way of writing maths on a geometry node tree"""
    def __init__(s, name): s.t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); s.t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); s.out = s.t.nodes.new('NodeGroupOutput')
    def n(s, k, i=(), **p):
        x = s.t.nodes.new(k); [setattr(x, a, b) for a, b in p.items()]
        for a, v in (i.items() if isinstance(i, dict) else enumerate(i)): s.t.links.new(v, x.inputs[a]) if hasattr(v, 'links') else setattr(x.inputs[a], 'default_value', v)
        return x
    def m(s, op, *a): return s.n('ShaderNodeMath', a, operation=op).outputs[0]
    def v(s, op, *a): x = s.n('ShaderNodeVectorMath', a, operation=op); return x.outputs['Value' if op in ('LENGTH', 'DISTANCE') else 'Vector']
    def warp(s, p, scale, amount, detail=2.): return s.v('MULTIPLY', s.v('SUBTRACT', s.n('ShaderNodeTexNoise', {'Vector': p, 'Scale': scale, 'Detail': detail}).outputs[1], (.5,) * 3), (amount,) * 3)
def balls(id):
    """puffs that make the silhouette: a row along a soft base, round heads piled up in the middle, small ones breaking the outline"""
    seed, n, L, W, H = SHAPES[id]; r = random.Random(seed); B = []; h0 = min(H, .9)
    for i in range(n): u = (i + .5) / n * 2 - 1 + r.uniform(-.10, .10); e = 1 - abs(u) ** 2; q = (.24 + .20 * e) * r.uniform(.84, 1.14) * h0; B.append((u * (L * .5 - .22 * h0), r.uniform(-.5, .5) * W * .5 * (.3 + .7 * e), q * r.uniform(.75, .95), q))
    peak = r.uniform(-.22, .22) * L; top = lambda x, y: max([z + math.sqrt(max(q * q - (x - a) ** 2 - (y - b) ** 2, 0)) for a, b, z, q in B if (x - a) ** 2 + (y - b) ** 2 < q * q] or [0])
    for i in range(n + 2): t = (i + 1) / (n + 2); s = (1 - t) * .34 * L; x, y = peak + r.uniform(-1, 1) * s, r.uniform(-.28, .22) * W; q = (.36 - .10 * t) * r.uniform(.8, 1.15) * h0; B.append((x, y, min(max(top(x, y) - q * .35, q), max(H * (1 - .55 * abs(x - peak) / (.5 * L)) - q, q)), q))
    for i in range(n + 3): x, y, z, q = r.choice(B); a, b = r.uniform(0, TAU), r.uniform(.0, 1.2); k = r.uniform(.36, .52) * q; B.append((x + math.cos(a) * math.cos(b) * q * .92, y + math.sin(a) * math.cos(b) * q * .92, max(z + math.sin(b) * q * .92, k), k))
    return B
def grow(id, force=False):
    """density field -> voxels -> fx/vdb/<id>.vdb. Billows are inverted cells (round lumps, sharp creases) in four sizes; the skin fades over a few voxels so it never looks like plaster"""
    f = os.path.join(VDB, f'{id}.vdb')
    if os.path.exists(f) and not force: return f
    os.makedirs(VDB, exist_ok=True); B = balls(id); S = min(1., .25 + .75 * SHAPES[id][4] / .8); g = Field(f'grow-{id}'); pos = g.n('GeometryNodeInputPosition').outputs[0]; p = g.v('ADD', pos, g.warp(pos, 1.7, .20 * S)); d = None
    for x, y, z, r in B: q = g.m('SUBTRACT', g.v('DISTANCE', p, (x, y, z)), r); d = q if d is None else g.m('SMOOTH_MIN', d, q, .085 * S)
    z = g.n('ShaderNodeSeparateXYZ', [p]).outputs[2]; d = g.m('SMOOTH_MAX', d, g.m('SUBTRACT', .07, z), .20 * S); up = g.n('ShaderNodeMapRange', [z, .0, .35, .6 * S, S]).outputs[0]; q = g.v('ADD', p, g.warp(pos, 5.5, .08))
    for a, k in ((.19, 2.7 / S), (.11, 5.2 / S), (.040, 10.5), (.018, 22.)): w = g.n('ShaderNodeTexVoronoi', {'Vector': q, 'Scale': k}, feature='SMOOTH_F1'); w.inputs['Smoothness'].default_value = .22; d = g.m('MULTIPLY_ADD', g.m('SUBTRACT', w.outputs[0], .46), g.m('MULTIPLY', up, a), d)
    skin = g.n('ShaderNodeMapRange', [d, .016, -.090, 0., 1.], interpolation_type='SMOOTHERSTEP').outputs[0]
    fray = g.n('ShaderNodeTexNoise', {'Vector': g.v('ADD', pos, g.warp(pos, 4., .25)), 'Scale': 7., 'Detail': 4., 'Roughness': .62}).outputs[0]; halo = g.m('MULTIPLY', g.n('ShaderNodeMapRange', [d, .085, 0., 0., 1.]).outputs[0], g.n('ShaderNodeMapRange', [fray, .50, .70, 0., .22]).outputs[0]); den = g.m('MAXIMUM', skin, halo)      # loose threads just outside the skin
    lo = [min(b[i] - b[3] for b in B) - .40 for i in range(3)]; hi = [max(b[i] + b[3] for b in B) + .40 for i in range(3)]; R = [int((h - l) / VOX) for l, h in zip(lo, hi)]; g.t.links.new(g.n('GeometryNodeVolumeCube', [den, 0., tuple(lo), tuple(hi), *R]).outputs[0], g.out.inputs[0])
    o = link(bpy.data.objects.new(g.t.name, bpy.data.meshes.new(g.t.name))); o.modifiers.new('gn', 'NODES').node_group = g.t; t = time.time(); dg = bpy.context.evaluated_depsgraph_get(); keep = o.evaluated_get(dg).evaluated_geometry(); v = keep.volume; v.grids.load(); v.grids.save(f); o.hide_render = o.hide_viewport = True; o['retired'] = True
    print(f'GROW {id} voxels {R} {os.path.getsize(f) / 1e6:.1f} MB {time.time() - t:.1f}s', flush=True); return f

# ---------- light and stuff. sun, disc = direction and width of the sun in the city (assemble.sun), it throws the shade; lamp = the light on the clouds themselves, turned a little further to the side so they have a light and a dark flank; under = (from, strength, width, colour) of the light that comes back up from the paper, or at night from the city: it is what makes a cloud live in this room. Shade is a colour, never grey
RIG = {'day': dict(sun=(-11, -8, 7.0), disc=12, lamp=(-12, -1.5, 7.0), k=8.6, size=10, color=(1, .95, .85), sky=(.20, .43, .88), ground=(1.30, .86, .30), w=1., fill=(.60, .74, .96), f=.13, under=((3, -5, -7), 1.3, 50, (1, .72, .28))),
       'dawn': dict(sun=(13, -5, 4.2), disc=5, lamp=(13, -3, 4.6), k=12., size=16, color=(1, .62, .36), sky=(.26, .24, .66), ground=(.66, .24, .22), w=1., fill=(.70, .34, .72), f=.07, under=((-3, -5, -7), 1.2, 70, (1, .50, .32))),
       'night': dict(sun=(-8, 6, 10), disc=6, lamp=(-8, 2, 10), k=1.25, size=24, color=(.42, .64, 1), sky=(.025, .065, .30), ground=(.16, .11, .08), w=1., fill=(.06, .14, .70), f=.034, under=((1, 7, -4.5), 1.0, 14, (1, .58, .24)))}
def stage(light_='day'):
    """an empty scene for the cloud pass: transparent film, few bounces, straight ray marching (its alpha is clean, the unbiased tracker leaves speckled edges)"""
    s = reset(); c = s.cycles; q = RIG[light_]; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; c.volume_biased = True; c.volume_bounces = 2; c.max_bounces = 4; c.volume_step_rate = 3.5; c.adaptive_threshold = .04; c.adaptive_min_samples = 8; c.denoising_prefilter = 'FAST'      # the accurate prefilter costs 1 s more at full size and looks the same here; without the two guide passes the shade gets blotches
    world(k=q['w'], sky=q['sky'], ground=q['ground']); s.world.cycles.sampling_method = 'NONE'; light('SUN', q['lamp'], k=q['k'], size=q['size'], color=q['color']); u = q.get('under'); u and light('SUN', u[0], k=u[1], size=u[2], color=u[3]); return s      # the sky needs no shadow rays of its own through all that cloud: a third of the time, same picture
def stuff(light_, dens=70., g=0.):
    m = bpy.data.materials.new(f'cloud-{light_}'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); q = RIG[light_]; o = n.new('ShaderNodeOutputMaterial'); a = n.new('ShaderNodeAttribute'); a.attribute_name = 'density'
    def M(x, k): h = n.new('ShaderNodeMath'); h.operation = 'MULTIPLY'; l.new(x, h.inputs[0]); h.inputs[1].default_value = k; return h.outputs[0]
    d = M(a.outputs['Fac'], dens); v = n.new('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value = (.995, .995, .995, 1); v.inputs['Anisotropy'].default_value = g; l.new(d, v.inputs['Density']); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (*q['fill'], 1); l.new(M(d, q['f']), e.inputs[1]); j = n.new('ShaderNodeAddShader'); l.new(v.outputs[0], j.inputs[0]); l.new(e.outputs[0], j.inputs[1]); l.new(j.outputs[0], o.inputs['Volume']); return m
def cloud(id, m, name=None):
    v = bpy.data.volumes.get(f'cloud-{id}')
    if not v: v = bpy.data.volumes.new(f'cloud-{id}'); v.filepath = grow(id); v.materials.append(m)
    return link(bpy.data.objects.new(name or f'cloud-{id}', v))

# ---------- where they float. Placed through the lens: (shape, across, up, distance, size, turn, layer); across and up are -1..1 = the frame edges
# All of them hang in the free paper above the skyline and lie over the finished city picture ('front'). 'back' = behind the city, for a tracking camera whose clouds have to pass behind a tower: see matte()
SETS = {
    'hero': [('bank', -.78, .75, 27, 1.0, 10, 'front'), ('heap', .56, .78, 28, 1.0, -20, 'front'), ('puff', .16, .82, 30, 1.0, 40, 'front'), ('heap', -.99, .36, 21, 1.0, 30, 'front')],
    'lion': [('heap', .76, .70, 9.6, .47, 20, 'front'), ('puff', .36, .80, 11, .46, 0, 'front')],
    'bay': [('heap', -.34, .80, 13, .55, 0, 'front'), ('puff', -.68, .88, 15, .55, 30, 'front')],
    'run': [('heap', .79, .66, 15, .85, -15, 'front'), ('puff', .52, .85, 14, .50, 30, 'front')],
    'trio': [('heap', .64, .60, 10, .58, 20, 'front'), ('puff', .34, .80, 12, .55, 0, 'front')],
    'west': [('heap', -.80, .80, 15, .8, 25, 'front'), ('puff', -.07, .84, 16, .46, 0, 'front'), ('loaf', .30, .88, 16, .55, 0, 'front')],
    'east': [('bank', .25, .82, 18, .9, 0, 'front'), ('heap', .80, .80, 16, .8, 25, 'front')],
    'top': [('heap', -.86, .70, 34, 1.5, 0, 'front'), ('bank', .97, .80, 34, 1.4, 0, 'front'), ('tower', -.92, -.70, 33, 1.4, 40, 'front'), ('heap', .90, -.74, 33, 1.4, 60, 'front')] }
# every model on the board: its own box (x0, x1, y0, y1, top) before layout.py scales, turns and places it, so a building that moves is protected where it stands now. The second line: not built yet, sizes guessed; a model that is missing here counts as 2 x 2 x 1.5
BOX = {'merlion': (-.48, .48, -.58, .58, 2.0), 'cbd': (-1.33, 1.33, -.88, .88, 3.57), 'chinatown': (-1.68, 1.68, -1.28, 1.28, 1.32), 'temple': (-.73, .73, -.62, .68, 1.7), 'mbs': (-1.98, 1.83, -.83, .83, 3.46), 'artscience': (-2.38, 2.33, -1.73, 2.48, 2.22), 'helix': (-1.33, 1.33, -.33, .33, .48), 'esplanade': (-1.28, 1.18, -.78, .78, .78), 'gardens': (-1.73, 1.73, -1.12, 1.12, 1.89), 'stadium': (-1.43, 1.43, -1.43, 1.43, 1.0), 'mosque': (-.62, .62, -.53, .53, 1.35), 'ion': (-.93, .93, -.68, .73, 2.62), 'tangs': (-.62, .62, -.58, .53, 2.01), 'orchard': (-1.68, 1.73, -.58, .62, .78), 'hdb': (-.93, .88, -.28, .28, 1.77), 'airport': (-1.53, 1.68, -.93, 1.03, 1.71), 'mrt': (-1.33, 1.33, -.73, .73, 1.0), 'flyer': (-1.58, 1.58, -.93, .93, 3.54), 'port': (-.93, .93, -.78, .58, 1.22), 'sentosa': (-1.68, 1.73, -.88, .98, .74), 'skyhelix': (-.43, .43, -.43, .43, 1.9), 'skywalk': (-.88, .88, -.38, .33, .97),
       'fullerton': (-.6, .6, -.45, .45, .8), 'laupasat': (-.6, .6, -.6, .6, .7), 'botanic': (-1., 1., -.9, .9, .7)}
def boxes(n=5, m=4):
    """name -> points spread through every model's box in world space (plus the three players on their tiles)"""
    import layout as L; out = {}
    for k, (x, y, h, s) in [*L.PLACE.items(), ('pieces', (1.0, -4.3, 0, 1.))]:
        a, b, c, d, top = BOX.get(k.split('.')[0], (-1.9, 1.9, -.4, .4, .85) if k == 'pieces' else (-1., 1., -1., 1., 1.5)); q, w = math.cos(math.radians(h)) * s, math.sin(math.radians(h)) * s; out[k] = [(x + u * q - v * w, y + u * w + v * q, L.GROUND + .01 + z * s) for u in [a + (b - a) * i / (n - 1) for i in range(n)] for v in [c + (d - c) * i / (n - 1) for i in range(n)] for z in [top * i / (m - 1) for i in range(m)]]
    return out
def views(): import assemble; return assemble.VIEW
def lens(view): return views()[view] if isinstance(view, str) else (tuple(view) + (None,))[:4]
def spot(view, u, v, dist, aspect=SIZE[0] / SIZE[1]):
    """frame position + distance -> world position"""
    loc, tgt, mm, _ = lens(view); R = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); k = 18 / mm * dist; return Vector(loc) + R @ Vector((u * k * min(1., aspect), v * k / max(1., aspect), -dist))
def frame_of(view, p, aspect=SIZE[0] / SIZE[1]):
    loc, tgt, mm, _ = lens(view); q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').inverted() @ (Vector(p) - Vector(loc)); d = max(-q.z, 1e-3); k = 18 / mm * d; return q.x / k / min(1., aspect), q.y / k * max(1., aspect), d
def curtain(seed=48, cols=4, rows=4, k=1.32):
    """the bank of cloud that hides the city at open = 0: a wall of sixteen, and seven behind it where the city would show through (test_clouds.py check: open share 0)"""
    r = random.Random(seed); P = []
    for j in range(rows):
        for i in range(cols): P.append((('heap', 'loaf', 'tower', 'bank')[(i + j * 3) % 4], ((i + .5 + (.22 if j % 2 else -.22)) / cols * 2 - 1) * 1.10 + r.uniform(-.05, .05), .98 - (j + .72) / rows * 2.05 + r.uniform(-.04, .04), 13.2 + 1.1 * ((i + j) % 3) + r.uniform(-.3, .3), r.uniform(1.80, 2.10) * k, r.uniform(-35, 35), 'front'))
    return P + [(id, u, v, 17., 2.75, 0, 'front') for id, u, v in (('heap', -1.1, .34), ('bank', -1.1, -.92), ('heap', .44, -1.2), ('heap', .55, -.36), ('heap', -.45, .42), ('heap', -.50, -1.25), ('heap', .64, .36))]
glide = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, x)))
ease = lambda x: (lambda q: q * q * q * (q * (q * 6 - 15) + 10))(min(1, max(0, x)))
WIND = Vector((.055, .014, 0))
def plan(view='hero', t=0., open=1., sets=None):
    """where every cloud is at time t (seconds). open 0..1: the curtain closed .. parted to both sides, only the resting clouds left. Near clouds are faster than far ones, all of them swell and settle a little, and the curtain opens in the middle first, coming towards the lens as it parts, so nothing slides like cardboard"""
    name = view if isinstance(view, str) else 'hero'; P = [(*q, False) for q in (sets or SETS[name])] + ([(*q, True) for q in curtain()] if open < 1 else []); out = []; mid = sum(q[3] for q in P) / len(P)
    for i, (id, u, v, d, s, turn, lay, cur) in enumerate(P):
        side = 1 if u >= 0 else -1; near = 1 - min(1, abs(u)); a = i * 2.4; pace = min(1.8, (mid / d) ** 1.5)
        if cur: k = glide(open * 1.22 - min(1, math.hypot(u, v * .6)) * .22); u, v, d, turn = u + side * k * (.85 + near * .95) * pace, v + k * .10 * (1 if v > 0 else -1), d * (1 - .20 * k), turn + side * k * 40
        else: k = ease(open); u -= side * .45 * (1 - k)
        p = spot(view, u, v, d) + WIND * t * pace * (.85 + .3 * math.sin(a * 3.1) ** 2) + Vector((0, 0, .025 * math.sin(t * .55 + a))); swell = tuple(1 + e * math.sin(t * w + a * c) for e, w, c in ((.030, .45, 1.), (.030, .38, 1.7), (.045, .52, 2.3)))
        out.append(dict(id=id, p=p, s=s, swell=swell, r=math.radians(turn + .7 * t * math.sin(a)), layer=lay, curtain=cur, gone=cur and abs(u) - 1.35 * s / (.36 * d) > 1.0))
    return out
def _seat(objs, L, only=None):
    for o, q in zip(objs, L): at(o, q['p'], (0, 0, q['r']), tuple(q['s'] * e for e in q['swell'])); o.hide_render = q['gone'] or bool(only and q['layer'] != only)
    for o in objs[len(L):]: o.hide_render = True
def layer(view='hero', light='day', t=0., open=1., only=None, sets=None, aim=True, crisp=3.):
    """the cloud pass, t seconds into the shot (0 = the composition in SETS). Call it for every frame: the first call makes the clouds, later calls only move them. only = 'front' or 'back'. aim = also set the camera of that view (a moving shot sets its own afterwards; crisp = f-stop multiplier, the city's miniature focus would melt the puffs). view may be a VIEW name or (loc, target, lens, fstop)"""
    L = plan(view, t, open, sets); m = bpy.data.materials.get(f'cloud-{light}') or stuff(light); have = [o for o in bpy.data.objects if o.name.startswith('sky.')]; objs = sorted(have, key=lambda o: o.name)
    if [o.get('id') for o in objs[:len(L)]] != [q['id'] for q in L]:
        for o in objs: retire(o); o.name = 'old-' + o.name
        objs = [cloud(q['id'], m, f'sky.{i:02d}') for i, q in enumerate(L)]
        for o, q in zip(objs, L): o['id'] = q['id']
    _seat(objs, L, only); bpy.context.scene.cycles.volume_step_rate = 8 if any(q['curtain'] and not q['gone'] for q in L) else 3.5      # the curtain is close, soft and moving: longer steps, no visible difference
    if aim: loc, tgt, mm, fs = lens(view); camera(loc, tgt, mm, fs and fs / 40 * crisp * (2 - ease(open * 1.25)))
    return [o for o in objs if not o.hide_render]
# soft shade on the board: where it falls (x, y), which shape, how big. One set for the whole film, so every cut agrees. The island is built over from coast to coast, so shade only ever lies on the sea and the beaches: a building in the shade of a cloud nobody sees just looks badly lit (test_clouds.py check)
SHADE = {'day': [(9.3, -6.4, 'heap', 1.15), (-11.4, -5.0, 'loaf', 1.1), (-12.6, 5.6, 'heap', 1.1), (11.0, 7.3, 'bank', 1.0)],
         'dawn': [(10.8, -4.2, 'heap', .9), (4.8, -7.4, 'bank', .9), (-10.6, -4.2, 'loaf', .9)],
         'night': []}        # moonlight is the only light on the sea at night: shade there is a black hole, not a cloud
def casts(t=0., light='day', open=1.):
    """the stand-ins: (shape, position, scale, turn, gone). They hang low on the line from the shade to the sun, because a cloud at its true height would only leave a smear under this 10 degree sun. While the curtain is closed the whole city lies in shade; it slides off to both sides and the sun comes in"""
    s = Vector(RIG[light]['sun']).normalized(); L = []
    def put(x, y, id, k, turn, h, gone=False): L.append((id, Vector((x, y, .2)) + s * (h / s.z) + Vector((0, 0, .02 * math.sin(t * .5 + x))), k, turn, gone))
    for i, (x, y, id, k) in enumerate(SHADE[light]): put(x + WIND.x * t, y + WIND.y * t, id, k, i * .5, 1.9)
    if open < 1:
        for i in range(12): x, y = (-9 + (i % 6) * 3.6, -2.6 + (i // 6) * 5.4); q = ease(open * 1.15 - .15 * (1 - abs(x) / 9)); put(x + (1 if x >= 0 else -1) * 17 * q, y, 'heap', 2.2, i * .9, 4.6, q > .98)
    return L
def shadows(t=0., light='day', open=1.):
    """main scene: closed stand-ins that nothing sees except shadow rays, so soft shade drifts over the city at no cost. Call per frame, like layer()"""
    L = casts(t, light, open); objs = sorted([o for o in bpy.data.objects if o.name.startswith('shade.')], key=lambda o: o.name)
    for i in range(len(objs), len(L)):
        id = L[i][0]; me = bpy.data.meshes.get(f'shade-{id}')
        if not me:
            bm = bmesh.new()
            for x, y, z, r in balls(id): bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation((x, y, z)))
            me = bpy.data.meshes.new(f'shade-{id}'); bm.to_mesh(me); bm.free()
        o = link(bpy.data.objects.new(f'shade.{i:02d}', me)); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False; objs.append(o)
    for o, (id, p, k, turn, gone) in zip(objs, L): at(o, p, (0, 0, turn), k); o.hide_render = gone
    for o in objs[len(L):]: o.hide_render = True
    return objs
def sealed(view='hero', f=.80):
    """share of the frame the closed curtain leaves open (f = the part of a puff that is surely solid). Has to be 0"""
    import numpy as np; W, H = 180, 320; X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); C = np.zeros((H, W), bool); mm = lens(view)[2]
    for q in plan(view, 0, 0):
        c, s = math.cos(q['r']), math.sin(q['r'])
        for x, y, z, r in balls(q['id']) if q['curtain'] else []: u, v, d = frame_of(view, q['p'] + Vector((x * c - y * s, x * s + y * c, z)) * q['s']); k = f * r * q['s'] / (18 / mm * d); C |= ((X - u) * W / max(W, H)) ** 2 + ((Y - v) * H / max(W, H)) ** 2 < k * k
    return round(float((~C).mean()), 4)
def covered(view='hero', t=0., open=1., sets=None):
    """how much of each model on the board lies behind a front cloud (share of its box on screen, 0..1). Keep it at 0. For a moving shot call it with the camera of several moments and the sets placed for one of them"""
    import numpy as np; W, H = 180, 320; X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); C = np.zeros((H, W), bool); mm = lens(view)[2]
    for q in plan(view, t, open, sets):
        if q['layer'] != 'front' or q['gone']: continue
        c, s = math.cos(q['r']), math.sin(q['r'])
        for x, y, z, r in balls(q['id']): u, v, d = frame_of(view, q['p'] + Vector((x * c - y * s, x * s + y * c, z)) * q['s']); k = 1.08 * r * q['s'] / (18 / mm * d); C |= ((X - u) * W / max(W, H)) ** 2 + ((Y - v) * H / max(W, H)) ** 2 < k * k
    out = {}
    for n, P in boxes(2, 2).items():
        P = [frame_of(view, p) for p in P]; B = (X > min(p[0] for p in P)) & (X < max(p[0] for p in P)) & (Y > min(p[1] for p in P)) & (Y < max(p[1] for p in P)); x = float((B & C).sum() / max(B.sum(), 1)) if min(p[2] for p in P) > .5 else 0
        if x: out[n] = round(x, 3)
    return out
def shaded(light='day', t=0.):
    """sunlight each model on the board loses to the drifting shade (0..1, average over its box). Keep it under .03: shade belongs on sea, beach and empty lawn, never on a building"""
    import numpy as np; s = Vector(RIG[light]['sun']).normalized(); a = math.radians(RIG[light]['disc'] / 2); u = s.orthogonal().normalized(); w = s.cross(u); D = np.array([s + (u * math.cos(i * 2.4) + w * math.sin(i * 2.4)) * math.tan(a) * math.sqrt((i + .5) / 14) for i in range(14)]); D /= np.linalg.norm(D, axis=1)[:, None]; C, R = [], []
    for id, p, k, turn, gone in casts(t, light):
        c, q = math.cos(turn), math.sin(turn)
        for x, y, z, r in balls(id): C.append(p + Vector((x * c - y * q, x * q + y * c, z)) * k); R.append(r * k)
    if not C: return {}
    C, R = np.array(C), np.array(R); out = {}
    for n, P in boxes().items(): V = C[None] - np.array(P)[:, None]; m = np.einsum('pcx,dx->pcd', V, D); q = (V ** 2).sum(-1)[..., None] - m ** 2; out[n] = round(float(((q < R[None, :, None] ** 2) & (m > 0)).any(1).mean()), 3)
    return {n: x for n, x in out.items() if x > .004}

# ---------- putting the layers together
def paper(kind):
    """assemble.BACK colour as it looks on screen after the Khronos Neutral view transform (the city pass with alpha has no paper of its own)"""
    import assemble; c = lin(assemble.BACK.get(kind, kind)); x = min(c); o = x - 6.25 * x * x if x < .08 else .04; c = [q - o for q in c]; p = max(c)
    if p > .76: e = 1 - .24 ** 2 / (p + .24 - .76); g = 1 - 1 / (.15 * (p - e) + 1); c = [q * e / p * (1 - g) + e * g for q in c]
    return '#' + ''.join(f'{round(255 * (12.92 * q if q < .0031308 else 1.055 * max(q, 0) ** (1 / 2.4) - .055)):02x}' for q in c)
def _slide(a, ax, w):
    """small blur along one axis; the frame edge repeats, nothing wraps round"""
    import numpy as np; n = len(w) // 2; p = np.pad(a, [(n, n) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'); return sum(k * np.take(p, np.arange(i, i + a.shape[ax]), ax) for i, k in enumerate(w))
def clean(path, size=None):
    """cloud picture -> premultiplied float array at `size`; colour never above alpha, never below zero. Cycles denoises the colour but not the alpha, so single grains of alpha at the rim carry a colour that is nearly black: specks that crawl when the cloud drifts. Here the thin rim takes its colour from the solid cloud beside it, the alpha is smoothed only where it is thin and alone, and everything under .02 goes"""
    import numpy as np; from PIL import Image
    im = Image.open(path).convert('RGBA'); W, H = size or im.size; full = np.zeros((H, W, 4), np.float32); box = im.getchannel('A').getbbox()
    if not box: return full
    m = 16; x0, y0, x1, y1 = max(0, box[0] - m), max(0, box[1] - m), min(im.width, box[2] + m), min(im.height, box[3] + m); a = np.asarray(im.crop((x0, y0, x1, y1)), np.float32) / 255; C, A = a[..., :3], a[..., 3:]      # only the part with clouds in it
    def blur(x, r):
        for _ in range(r):
            for ax in (0, 1): x = _slide(x, ax, (.0625, .25, .375, .25, .0625))
        return x
    k = np.clip((blur(((A > .02) & (A < .98)).astype(np.float32), 6) - .78) * 6, 0, 1); A = A * (1 - k) + blur(A, 6) * k if k.any() else A      # a wide rim, far out of focus: there is no detail to keep
    B = blur(A, 2); k = np.clip(20 * B * (1 - B), 0, 1); A = A * (1 - k) + B * k; A = np.minimum(A, 2.2 * blur(A, 2))      # a grain with nothing around it is not a cloud
    w = a[..., 3:] ** 3; q = np.concatenate([C * w, w], -1); q = blur(q, 2) + .02 * blur(q, 9) + 1e-7; S = q[..., :3] / q[..., 3:]      # colour of the solid cloud close by, or a little further off
    t = np.clip(1 - 14 * (1 - blur(a[..., 3:], 2)), 0, 1); a = np.concatenate([(S * (1 - t) + C * t) * A, A], -1)
    if (W, H) != im.size:      # enlarge: this part only, on the grid of the whole picture
        fx, fy = W / im.width, H / im.height; X0, Y0, X1, Y1 = math.floor(x0 * fx), math.floor(y0 * fy), math.ceil(x1 * fx), math.ceil(y1 * fy); r = (X0 / fx - x0, Y0 / fy - y0, min(X1 / fx - x0, x1 - x0), min(Y1 / fy - y0, y1 - y0)); r = (max(0, r[0]), max(0, r[1]), r[2], r[3]); a = np.stack([np.asarray(Image.fromarray(a[..., i], 'F').resize((X1 - X0, Y1 - Y0), Image.BICUBIC, box=r)) for i in range(4)], -1)
    else: X0, Y0, X1, Y1 = x0, y0, x1, y1
    A = np.clip(a[..., 3:], 0, 1); K = np.clip((A - .02) / .96, 0, 1); full[Y0:Y1, X0:X1] = np.concatenate([np.clip(a[..., :3] * K / np.maximum(A, 1e-4), 0, K), K], -1); return full
def export(path, out, size=SIZE):
    """the cleaned, enlarged cloud picture as an ordinary PNG with alpha, for laying over video in the browser or ffmpeg"""
    import numpy as np; from PIL import Image
    a = clean(path, size); c = a[..., :3] / np.maximum(a[..., 3:], 1 / 512); Image.fromarray((np.clip(np.concatenate([c, a[..., 3:]], -1), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(out); return out
from contextlib import contextmanager
@contextmanager
def matte():
    """main scene, only for clouds that hang behind the city:  with K.matte(): shot(alpha.png, samples=24). A quick outline of the city without any light. The picture itself stays the ordinary render on its paper, so its soft edges stay clean"""
    s = bpy.context.scene; c = s.cycles; old = (s.render.film_transparent, s.render.image_settings.color_mode, c.use_denoising, c.max_bounces); T = [o for o in s.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('table') and o.visible_camera]
    s.render.film_transparent, s.render.image_settings.color_mode, c.use_denoising, c.max_bounces = True, 'RGBA', False, 0
    for o in T: o.visible_camera = False
    try: yield
    finally:
        s.render.film_transparent, s.render.image_settings.color_mode, c.use_denoising, c.max_bounces = old
        for o in T: o.visible_camera = True
def comp(city, front, out, back=None, alpha=None, paper=None):
    """front clouds over the finished city picture. With `back`, those clouds show only where the city lets the paper through: alpha = the matte() picture, paper = #rrggbb as it appears on screen (K.paper(light)) or a picture of the sky"""
    import numpy as np; from PIL import Image
    im = Image.open(city).convert('RGB'); b = np.asarray(im, np.float32) / 255
    for q in ([back] if back else []):
        a = np.asarray(Image.open(alpha).convert('RGBA').resize(im.size, Image.BICUBIC), np.float32)[..., 3:] / 255; g = _slide(_slide(a, 0, (.06, .24, .40, .24, .06)), 1, (.06, .24, .40, .24, .06)); P = np.array([int(paper[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32) if paper[0] == '#' else np.asarray(Image.open(paper).convert('RGB').resize(im.size), np.float32) / 255
        k = clean(q, im.size); b = b + (1 - g) * (k[..., :3] - k[..., 3:] * P)
    for q in ([front] if isinstance(front, str) else front or []): k = clean(q, im.size); b = k[..., :3] + b * (1 - k[..., 3:])
    Image.fromarray((np.clip(b, 0, 1) * 255 + .5).astype(np.uint8)).save(out); return out
