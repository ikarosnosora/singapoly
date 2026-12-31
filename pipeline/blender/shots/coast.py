"""The coast road: cable car (13), the pile-up at the botanic gardens (21, 22, 24, 26), the durian in Chinatown (29), the night run (45), and the two landings in town (31, 33 with their mattes).
Three weights, three ways of stopping. The shoe is rubber: it bites, the heel flies up, it rocks back. The bag is cloth: it folds into whatever stops it. The durian is a rock with a brass foot: it rolls end over end and clacks.
Laces, straps and stalk are never keyed by hand: Lag() hangs them on a spring behind the piece, so they are late by themselves."""
from film import *
from fx import impact
from fx import shore, night as lighting
import pieces as PC, durian as DR
from mathutils import Matrix, Vector, Euler
WIDE, TALL = 20.25, 36.      # the picture stands: the lens measures the tall side of the film
rad = math.radians; K = .86; RIM = .31 * K; STEP = L.tiles()[1]
gauss = lambda x, w: math.exp(-(x / w) ** 2)
def S_(a, b, x): x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x)
# ------------------------------------------------------------------ the set
def town(S, *keep):
    """the island with only the landmarks this shot can see (memory)"""
    ids = {k.split('.')[0] for k in L.PLACE}; keep = () if os.environ.get('LITE') else keep; return S.city(skip=tuple(ids - set(keep)))
def trees(S, x0, x1, y0, y1): S.clear(x0, x1, y0, y1, what=('green',))
def small(S, x0, x1, y0, y1): S.clear(x0, x1, y0, y1, what=('green', 'fab.'))
def basis(loc, tgt): f = (Vector(tgt) - Vector(loc)).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); return f, r, r.cross(f)
def unseen(loc, tgt, lens, x, y, d): f, r, u = basis(loc, tgt); return Vector(loc) + f * d + r * ((x - .5) * WIDE / lens * d) + u * ((.5 - y) * TALL / lens * d)       # the point at picture position x, y and depth d
def seen(loc, tgt, lens, P): f, r, u = basis(loc, tgt); q = Vector(P) - Vector(loc); d = q.dot(f); return .5 + q.dot(r) / d * lens / WIDE, .5 - q.dot(u) / d * lens / TALL, d
def aim(loc, P, xy, lens):
    """where to look so that point P lands on picture position xy"""
    T = Vector(P)
    for _ in range(12): x, y, d = seen(loc, T, lens, P); f, r, u = basis(loc, T); T = T + r * ((x - xy[0]) * WIDE / lens * d) - u * ((y - xy[1]) * TALL / lens * d)
    return tuple(T)
def land(x, y): return bpy.data.objects['ground'].ray_cast(Vector((x, y, 9)), Vector((0, 0, -1)))[1].z
def move(id, x, y, deg, k=1., z=None):
    """a landmark somewhere else, for this one picture. deg as in layout.PLACE: 0 = its front looks south, + = turned to the east"""
    e = bpy.data.objects[id]; at(e, (x, y, L.GROUND + .01 if z is None else z), (0, 0, rad(deg)), L.PLACE[id][3] * k); return e
def ground(tile, side=0., up=.130): x, y, h = ring(tile); return Vector((x - math.sin(h) * side, y + math.cos(h) * side, L.GROUND + up))
# ------------------------------------------------------------------ bodies
class Lag:
    """a mass on a spring behind a moving point. at(t) = how far it is off, per axis. fn(t) -> tuple of positions, t in beats. Simulated once, so it stays a pure function of t"""
    def __init__(s, fn, t0, t1, hz, damp, n=210):
        w = 2 * math.pi * hz; s.t0, s.n = t0, n; y = list(fn(t0)); v = [0.] * len(y); s.o = []; h = 1 / n; p0 = y[:]
        p1 = fn(t0 + h); v = [(b - a) / h for a, b in zip(p0, p1)]
        for i in range(round((t1 - t0) * n) + 2):
            p = fn(t0 + i * h); s.o.append([a - b for a, b in zip(y, p)])
            for k in range(len(y)): v[k] += (w * w * (p[k] - y[k]) - 2 * damp * w * v[k]) * h; y[k] += v[k] * h
    def __call__(s, t): i = clamp((t - s.t0) * s.n, 0, len(s.o) - 1.001); j = int(i); return [a + (b - a) * (i - j) for a, b in zip(s.o[j], s.o[j + 1])]
def P(r): return {o.get('piece_part'): o for o in r.children_recursive if 'piece_part' in o}
def cast(S, kind):
    r = S.piece(kind)
    if kind == 'shoe':       # loops and loose ends get two bends of their own, growing with the distance from the knot
        for o in r.children_recursive:
            if o.name.startswith(('Bow • loop', 'Bow • ends', 'Bow • aglet')) and not o.data.shape_keys:
                o.data = o.data.copy(); o.shape_key_add(name='Basis')
                for n, d in (('fly', Vector((0, -1, .18))), ('flap', Vector((0, .05, 1)))):
                    k = o.shape_key_add(name=n, from_mix=False); k.slider_min, k.slider_max = -3, 3
                    for q, p in zip(k.data, o.data.vertices): e = (p.co.length / .2) ** 1.6 * .11; q.co = p.co + d * e; q.co.x -= math.copysign(e * e * 1.2, p.co.x)
    return r
def flesh(r, fore=0., lean=0., turn=0., tall=1., deep=1., lag=(0, 0)):
    """shoe or bag on its rigid foot. fore + = nose down, tall = height, deep = length along the way (a squash against something), lag = (forward, up) of whatever hangs loose"""
    p = P(r); b, a = p['base'], p['action']; b.rotation_euler = (0, 0, 0); b.location.z = 0; w = (tall * deep) ** -.46; a.rotation_euler = (rad(fore), rad(lean), rad(turn)); a.scale = (w, w * deep if deep != 1 else w, tall); PC._seat(b, a, r['piece']); f, u = lag
    if 'bow' in p:
        p['bow'].rotation_euler = (clamp(f * 1.6 - u * .7, -.75, .75), 0, clamp(f * .5, -.2, .2)); p['tongue'].rotation_euler.x = clamp(f * .10, -.04, .04)
        for o in r.children_recursive:
            k = o.type == 'MESH' and o.data.shape_keys
            if k and 'fly' in k.key_blocks: k.key_blocks['fly'].value = clamp(f * 4.5, -1.5, 1.5); k.key_blocks['flap'].value = clamp(u * 4.5, -1.2, 1.3)
    if 'flap' in p:
        p['flap'].rotation_euler.x = -clamp(u * .7 + f * .25, 0, .16)
        for s in (-1, 1): p['strap' + str(s)].data.shape_keys.key_blocks['Swing'].value = clamp(-f * 3.2 + abs(u) * 1.1 + s * rad(lean) * .6, -.65, 1)
    return r
def fruit(r, tall=1., pitch=0., lean=0., twist=0., nod=0., flick=0.):
    """durian on its rigid foot; nod + = stalk forward"""
    p = P(r); b, st = p['body'], p['stem']; w = DR._scale(b, p['thorns'], tall); b.rotation_euler = (rad(pitch), rad(lean), rad(twist)); b.location = (0, 0, DR._seat(b, w, tall)); p['base'].rotation_euler = p['action'].rotation_euler = (0, 0, 0); p['base'].location = (0, 0, 0); p['action'].location = (0, 0, DR.PLINTH)
    st.location = (DR.NECK.x * w, DR.NECK.y * w, DR.NECK.z * tall); st.rotation_euler = (rad(nod), rad(flick), 0); return r
def tip(S, r, tile, a, side=0., turn=0., roll=0., lift=0.):
    """the rigid foot standing on its front rim (a > 0, degrees nose down) or its back rim (a < 0)"""
    q = rad(a); d = math.copysign(RIM * (1 - math.cos(q)), a); S.put(r, tile + d * math.cos(rad(turn)) / STEP, side=side + d * math.sin(rad(turn)), lift=lift + RIM * math.sin(abs(q)), turn=turn, pitch=-a, roll=roll)
def rock(t, t0, a, T, k=.36):
    """a foot falling back from its rim: hits flat T/2 after t0, then smaller and quicker over the other rim, and so on"""
    x = t - t0; s = 1
    if x <= 0: return a
    if x < T / 2: return a * (1 - (2 * x / T) ** 2)
    x -= T / 2
    for _ in range(4):
        a *= -k; T *= k ** .5
        if x < T: return a * 4 * x / T * (1 - x / T)
        x -= T
    return 0.
def leaps(t, J, squash=.2, coil=.15):
    """J = [(leave, land, from, to, height)]. -> tile, lift, tall, fore, air. In the air the way is even, on the ground it stands; it coils before it leaves and folds when it lands"""
    tile, lift, tall, fore, air = J[0][2], 0., 1., 0., 0.
    for a, b, p, q, h in J:
        if t >= b: tile = q
        elif t > a: u = (t - a) / (b - a); tile = p + (q - p) * u; lift = 4 * h * u * (1 - u); air = min(1, 5 * u, 5 * (1 - u))
        tall += -coil * gauss(t - a + .06, .085) + .13 * gauss(t - a - .09, .10) + .05 * gauss(t - b + .08, .07) - squash * gauss(t - b - .05, .065) + squash * .34 * gauss(t - b - .21, .075) - squash * .12 * gauss(t - b - .36, .08)
        fore += 9 * gauss(t - a + .05, .10) + 15 * gauss(t - a - .10, .10) - 13 * gauss(t - (a + b) / 2 - .04, .5 * (b - a) * .6) + 8 * gauss(t - b - .05, .08)
    return tile, lift, tall, fore, air
_hull = {}
def wheel(r):
    """the outline of fruit and brass foot in the plane it rolls in. -> theta (radians, 0 = upright) -> (way from the upright place, height of the hub), in units; one turn is about two tiles"""
    if 'w' in _hull: return _hull['w']
    fruit(r, nod=-78); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); back = r.matrix_world.inverted(); Q = []      # the real mesh, stalk folded back as it is while it rolls: anything rounder than that and it floats head down
    for o in r.children_recursive:
        if o.type == 'MESH' and not o.hide_render: M = back @ o.matrix_world; Q += [(-p.y, p.z) for p in (M @ v.co for v in o.evaluated_get(dg).data.vertices)]
    Q = sorted(set((round(x * K, 3), round(z * K, 3)) for x, z in Q)); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, hi = [], []
    for H, pts in ((lo, Q), (hi, Q[::-1])):
        for p in pts:
            while len(H) > 1 and cr(H[-2], H[-1], p) <= 0: H.pop()
            H.append(p)
    H = lo[:-1] + hi[:-1]; hub = (0., .33 * K); H = [(x - hub[0], z - hub[1]) for x, z in H]; n = 1440; X, Z = [], []; m = len(H); per = sum(math.dist(H[i], H[i - 1]) for i in range(m)); acc = [0.]      # H is counter-clockwise: from the back edge of the foot along the ground to the front, then up the nose
    for i in range(1, m): acc.append(acc[-1] + math.dist(H[i], H[i - 1]))
    last = None; turn = 0.
    for k in range(n):
        th = 2 * math.pi * (k + .001) / n; c, q = math.cos(th), math.sin(th); i = min(range(m), key=lambda j: -H[j][0] * q + H[j][1] * c); u, v = H[i]
        if last is not None and acc[i] < last - per / 2: turn += per
        last = acc[i]; X.append(acc[i] + turn - (u * c + v * q)); Z.append(u * q - v * c)
    x0 = X[0]; X = [x - x0 for x in X]; slow = [1 / math.sqrt(1 + 1.5 * (max(Z) - z) / (max(Z) - min(Z))) for z in Z]; C = [0.]
    for v in slow: C.append(C[-1] + v)
    C = [2 * math.pi * v / C[-1] for v in C]
    def f(th): k = math.floor(th / (2 * math.pi)); q = (th / (2 * math.pi) - k) * n; i = int(q) % n; j = (i + 1) % n; e = q - int(q); return k * per + X[i] + ((X[j] + (per if j == 0 else 0)) - X[i]) * e, Z[i] + (Z[j] - Z[i]) * e
    def even(ph):       # heavy things hurry over the fall and labour over the edge: even input, uneven turning
        import bisect; k = math.floor(ph / (2 * math.pi)); q = ph - k * 2 * math.pi; i = min(max(bisect.bisect_right(C, q) - 1, 0), n - 1); return 2 * math.pi * (k + (i + (q - C[i]) / (C[i + 1] - C[i])) / n)
    print(f'one turn of the durian = {per / STEP:.2f} tiles', flush=True); _hull['w'] = (f, per, even); return _hull['w']
def tumble(S, r, tile, th, side=0., turn=0., lift=0., roll=0.):
    """rolls end over end without slipping; tile = where it stands upright at theta 0. turn = the plane it rolls in against the way it goes: a little of it and the lens sees the edge of the foot instead of the bare plate"""
    f, per, _ = wheel(r); x, z = f(th); hub = .33 * K; q = ring(tile + x / STEP); h = q[2]; way = h + rad(turn); s = math.sin(th) * hub
    S.set(r, (q[0] - math.sin(h) * side - s * math.cos(way), q[1] + math.cos(h) * side - s * math.sin(way), L.GROUND + .130 + z - math.cos(th) * hub + lift), h + math.pi / 2 + rad(turn), -math.degrees(th), roll); return tile + x / STEP
def past(C, tile, side, toward, to='left'):
    """turn for tumble() so that it rolls across the picture instead of at the lens: the bare plate under the foot never shows more than 'toward' of itself (0 = only its edge)"""
    x, y, h = ring(tile); w = Vector((C[0] - x + math.sin(h) * side, C[1] - y - math.cos(h) * side)).normalized(); a = Vector((w.y, -w.x)) * (1 if to == 'left' else -1); d = a * math.sqrt(1 - toward * toward) + w * toward; return math.degrees((math.atan2(d.y, d.x) - h + math.pi) % (2 * math.pi) - math.pi)
def world_for(ray, stops, k=1.):
    """what one kind of ray ('Camera', 'Glossy') sees behind everything, by elevation: stops = [(degrees, colour)]. The light itself stays that of assemble.sun()"""
    import sky; t = bpy.context.scene.world.node_tree; N, K = t.nodes, t.links; out = next(n for n in N if n.type == 'OUTPUT_WORLD'); old = out.inputs[0].links[0].from_socket; lp, co, xyz, ramp, bg, mix = [N.new('ShaderNode' + q) for q in ('LightPath', 'TexCoord', 'SeparateXYZ', 'ValToRGB', 'Background', 'MixShader')]; half = N.new('ShaderNodeMath'); half.operation = 'MULTIPLY_ADD'; half.inputs[1].default_value = half.inputs[2].default_value = .5
    E = ramp.color_ramp.elements
    while len(E) < len(stops): E.new(.9)
    for e, (up, c) in zip(sorted(E, key=lambda e: e.position), stops): e.position = .5 + .5 * math.sin(rad(up)); e.color = (*[float(v) for v in sky.unview(sky.lin(c))], 1)
    K.new(co.outputs['Generated'], xyz.inputs[0]); K.new(xyz.outputs[2], half.inputs[0]); K.new(half.outputs[0], ramp.inputs[0]); K.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = k; K.new(lp.outputs[f'Is {ray} Ray'], mix.inputs[0]); K.new(old, mix.inputs[1]); K.new(bg.outputs[0], mix.inputs[2]); K.new(mix.outputs[0], out.inputs[0])
def once(S, fn): done = []; S.live(lambda t: done or (done.append(1), fn()))      # after film.py has hung sun and paper
# ------------------------------------------------------------------ 13 the cable car
def big_sea(w=150., d=110.):
    """the sea goes on past the tray, to the horizon: same swell, same foam, same water as models/island.py, only a wider net"""
    import island, numpy as np
    def net(a, b, n, lo, hi, m): return np.concatenate([np.linspace(lo, a, m, endpoint=False), np.linspace(a, b, n), np.linspace(b, hi, m + 1)[1:]])
    old, bed = bpy.data.objects['water'], bpy.data.objects['ground']; tw, th = L.TRAY; x = net(-tw / 2, tw / 2, 700, -w / 2, w / 2, 60); y = net(-th / 2, th / 2, 425, -d, th / 2 + .01, 60)[:-60]
    X, Y = np.meshgrid(x, y); land, bay = island.fields(X, Y); land = np.where((abs(X) > tw / 2) | (abs(Y) > th / 2), np.maximum(land, 2.), land); k = island.ss(0, 1.2, land); Z = (.022 * island.wave(X, Y, 31, 9, 4.5) + .010 * island.wave(X, Y, 37, 9, 11)) * k + .004 * island.wave(X, Y, 33, 8, 12) * (1 - k); D = np.where(bay < 0, 9., land)
    ny, nx = X.shape; top = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(nx * ny).reshape(ny, nx); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); ed = list(i[0, :]) + list(i[1:, -1]) + list(i[-1, -2::-1]) + list(i[-2:0:-1, 0]); n0 = len(top); low = top[ed].copy(); low[:, 2] = -1.30; m = len(ed)
    F = [tuple(q) for q in F] + [(ed[j], n0 + j, n0 + (j + 1) % m, ed[(j + 1) % m]) for j in range(m)] + [tuple(n0 + j for j in reversed(range(m)))]; o = mesh('sea', np.vstack([top, low]), F, None, 0); a = o.data.attributes.new('foam', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate([D.ravel(), np.full(m, 9.)]).astype('f4'))
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4 and abs(p.normal.z) > .5
    o.data.materials.append(old.data.materials[0]); old.hide_render = True
    V, F = [], []       # the sea bed around the tray
    for x0, x1, a0, a1 in ((-w / 2, -tw / 2, -d, th / 2), (tw / 2, w / 2, -d, th / 2), (-tw / 2, tw / 2, -d, -th / 2)): b = len(V); V += [(x0, a0, -1.02), (x1, a0, -1.02), (x1, a1, -1.02), (x0, a1, -1.02)]; F.append((b, b + 1, b + 2, b + 3))
    q = mesh('sea-bed', V, F, None, 0)
    for n, v in (('shore', -3.), ('quay', 9.), ('paved', 0.)): a = q.data.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', [v] * len(V))
    q.data.materials.append(bed.data.materials[0]); return o
def load(id, *names):
    with bpy.data.libraries.load(os.path.join(OUT, f'{id}.blend')) as (a, b): b.objects = [n for n in a.objects if n in names]
    return [link(o) for o in b.objects]
def crook(body, aside, CC):
    """the real arm drops straight from the rope and then swings over to the middle of the roof, so the cabin hangs well to one side of its grip. The model hangs plumb: this takes its arm off, moves the cabin over and puts on an arm bent like the real one"""
    import bmesh; me = body.data = body.data.copy(); bm = bmesh.new(); bm.from_mesh(me); seen, old = set(), []
    for v in bm.verts:
        if v in seen: continue
        part, todo = [], [v]; seen.add(v)
        while todo:
            q = todo.pop(); part.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in seen: seen.add(w); todo.append(w)
        if max(q.co.z for q in part) > -.2: old += part
    bmesh.ops.delete(bm, geom=old, context='VERTS')
    for v in bm.verts: v.co.y += aside
    bm.to_mesh(me); bm.free(); lerp = lambda a, b, t: a + (b - a) * t; z = -.267
    P = [(-.027, -.031), (-.040, -.054), (-.042, -.100), (-.032, -.155), (-.004, -.208), (.040, -.247), *[(lerp(.04, aside + .085, q), z + .002 * (q < .3)) for q in (.27, .54, .8, 1)]]
    for o in (CC.sweep(CC.spline([(0, y, h) for y, h in P], 10), CC.rrect(.030, .024, .006), CC.steel(), up=(1, 0, 0), scale=lambda t: (lerp(.80, 1.12, S_(0, .8, t)), lerp(.86, 1.05, S_(0, .8, t))), name='cabin-arm', sm=45), CC.tube(CC.spline([(.0150, y + .005, h) for y, h in P[1:-1]], 8), .0026, CC.rubber(), smooth_path=False)): o.parent = body
@shot(13, beats=2)
def cablecar_(S):
    """The real cabin takes over in 14. Cut out of the full height of its picture from x .5625 on, its grip hangs at .540, .400 on the first frame, the body fills x .444-.847, y .567-.792, and it goes right, down and away.
    Ours has just come over our heads: it hangs large in the upper left, swings down past us and is there on the last frame, at that place, that size, that speed. We hang on a rope ourselves, as in 14: so the lens moves a little too, and the rope runs across the picture where the real one does"""
    import cablecar as CC
    town(S, 'sentosa', 'skywalk', 'skyhelix'); big_sea(360., 320.)
    shore.install(S)
    C, F = Vector((-4.45, -.25, 2.9)), 34; view = Vector((-.02, -1, -.2755)); T = C + view * 7; k = .546; W = lambda x, y, d: unseen(C, T, F, x, y, d)
    g, b = W(.556, .413, 1.211), W(.90, .523, 2.2); D = (b - g).normalized(); line = [g - D * 4, g + D * 14]; ro = CC.rope(line, rad=.0055, name='rope')
    come = g - W(.10, .055, .77); own = D * come.dot(D); lens = own - come       # how far the cabin comes in these two beats, seen from us: its own way along the rope, and the rest is ours
    cab = load('cablecar', 'cabin-yellow', 'cabin-yellow-grip'); body = next(o for o in cab if not o.name.startswith('cabin-yellow-grip')); grip = next(o for o in cab if o is not body); S.track(body, grip); yaw = math.atan2(D.y, D.x); fall = -math.atan2(D.z, math.hypot(D.x, D.y))
    crook(body, .245, CC)
    for s in body.material_slots:        # the real ones have dark windows
        if s.material and s.material.name.startswith('pane'):
            for n in s.material.node_tree.nodes:
                if n.type == 'BSDF_TRANSPARENT': n.inputs[0].default_value = (.075, .085, .10, 1)
    def moor(x, y, k, turn, *names):      # far out, where the real ones lie in the next shot
        d = unseen(C, T, F, x, y, 1) - Vector(C); q = Vector(C) + d * (-C[2] / d.z); e = link(bpy.data.objects.new('mooring', None)); at_ = Matrix.Translation(q) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(k, 4)
        O = load('boats', *names); m = sum((o.location for o in O[:1]), Vector()); m.z = 0
        for o in O: o.location -= m; o.parent = e
        e.matrix_world = at_
    moor(.17, .283, 2.4, rad(8), 'container-ship', 'ship-cargo'); moor(.47, .262, 4.2, rad(174), 'tug')
    once(S, lambda: world_for('Glossy', [(0, '#A9E6EA'), (10, '#7FD6EA'), (30, '#3FB2E2'), (90, '#1C86CF')], .95))      # the far sea mirrors the lowest strip of sky, where assemble.sun() fades from blue to warm: grey
    S.live(lambda t: [setattr(o, k, False) for o in bpy.data.objects if o.type == 'LIGHT' for k in ('visible_glossy', 'visible_transmission')])      # or the wide soft sun lies on the sea as a torn white patch
    def at(t):
        q = 1 - t / 2; body.location = g - own * q; body.scale = (k,) * 3; s = .085 * math.exp(-1.1 * (t + .3)) * math.cos((t + .3) * 4.4); body.rotation_euler = (-.074, -.105 + s, yaw + math.pi + .073); grip.rotation_euler = (0, -fall + .105 - s, -.073)
        S.cam(tuple(C + lens * -q), tuple(T + lens * -q), F, fstop=220, focus=tuple(g))
    return at
# ------------------------------------------------------------------ the bend by the botanic gardens
BEND = ((-9.35, 2.32, 1.04), (-10.20, .1, .73), 32)      # inside the bend, over tile 30: the road comes up from the lower edge and curls away to the left, the sea and the sky behind the three
def bend(S, *also):
    town(S, *also); trees(S, -13.2, -10.62, -3.4, 3.4); small(S, -9.9, -7.3, .2, 4.0); trees(S, -9.9, -7.7, -3.2, 1.2)
    shore.install(S)
@shot(21, beats=2)
def two(S):
    """straight down on the die, like every throw. It comes down the picture: first knock on 0, on the stones in the grass, a high turn towards the lens, last knock at .929 on the tile, then nothing moves"""
    import dice
    town(S, 'botanic'); trees(S, -11.6, -9.0, .4, 2.8); o = S.track(dice.die(2)); x, y, h = ring(29); z = L.GROUND + .130; s = .5; end = .929; way = Vector((-.92, .39, 0)).normalized(); far, low = .62, L.GROUND + .03; ax = Vector((-way.y, way.x, 0)); q = Matrix.Rotation(h + .30, 3, 'Z')
    def corner(M): return -min((M @ Vector((a, b, c)) * s * .47).z for a in (-1, 1) for b in (-1, 1) for c in (-1, 1))
    def at(t):
        u = clamp(t / end, -.6, 1); e = 1 - out(u, 1.6) if u > 0 else 1 - 1.6 * u; ang = -1.5 * math.pi * e ** 1.1 if t < end else 0; hop = .27 * 4 * clamp(u) * (1 - clamp(u)) if t > 0 else .9 * -t
        M = Matrix.Rotation(ang * 1.0, 3, ax) @ Matrix.Rotation(-.55 * e, 3, 'Z') @ q; w = 0
        if t >= end: w = rad(3.0) * abs(math.sin((t - end) * 26)) * math.exp(-(t - end) * 17); M = Matrix.Rotation(-w, 3, ax) @ M
        o.location = Vector((x, y, 0)) - way * (far * e) + Vector((0, 0, z + (low - z) * S_(.4, .9, e) + corner(M) + s * .03 + hop)); o.rotation_euler = M.to_euler(); o.scale = (s,) * 3; S.cam((-11.10, 1.93, 2.6), (-10.02, 1.47, .62), 55, fstop=18, focus=(x, y, z + .45))
    return impact.add(S, at, 21)
@shot(22, beats=2)
def chase(S):
    """a step, a step, and a leap at the lens"""
    bend(S); S.hide('road', 'pave', 'dashes'); shoe, bag, dur = cast(S, 'shoe'), cast(S, 'backpack'), cast(S, 'durian'); f, per, even = wheel(dur)
    JS = [(-.86, -.143, 25.55, 26.5, .40), (.10, .857, 26.5, 27.45, .46), (1.10, 2.24, 27.45, 29.15, .46)]; JB = [(-.70, 0, 24.6, 25.6, .32), (.27, 1., 25.6, 26.6, .36), (1.27, 2.10, 26.6, 27.9, .38)]; D0 = 27.02      # tiles; the last leap of the shoe leaves the road, straight at the lens
    pos = lambda J, q: (lambda t: (lambda a: (a[0] * STEP, a[1]))(leaps(t, J, q))); laces, straps = Lag(pos(JS, .16), -.6, 2.4, 1.9, .16), Lag(pos(JB, .24), -.6, 2.4, 1.3, .22)
    def at(t):
        i, up, tall, fore, air = leaps(t, JS, .16); eye = ground(i, 0, .5); go = S_(1.18, 1.8, t); fore = max(fore, 0) + 3 * go; S.put(shoe, i, lift=up, pitch=-fore * .5 * air * (1 - go) + 5 * go, side=-.04 - .52 * S_(1.1, 2.24, t), roll=-5 * go); flesh(shoe, fore * (1 - .5 * air * (1 - go)), 3 * math.sin(t * math.pi), 0, tall, lag=laces(t))
        i, up, tall, fore, air = leaps(t, JB, .24, .17); S.put(bag, i, lift=up, pitch=-fore * .35 * air, side=.10, roll=4 * math.sin(t * 3)); flesh(bag, fore * .6, -5 * math.cos(t * math.pi), 0, tall, lag=straps(t))
        th = even(2 * math.pi * (t - 2.1) * .72); way = D0 + (t - 2.1) * .72 * per / STEP; tumble(S, dur, D0, th, side=-.06, turn=past(BEND[0], way, -.06, .30, 'right')); fruit(dur, nod=-78, flick=8 * math.sin(t * 9)); S.cam(*BEND, fstop=32, focus=tuple(eye))
    return impact.add(S, at, 22)
# how the three stand when it is over (24 ends here, 26 holds it)
REST = dict(shoe=(28., 0.), bag=(27.18, .06), dur=(26.52, -.02))
def halt(S, shoe, bag, dur, laces, straps):
    """shoe: lands on 0, skids on its front rim, heel to the sky, struck at .643, falls back. bag: flies into the raised heel at .643, folds, slides down, is pricked at .964 and hops off. durian: rolls into the bag at .964, rocks back"""
    hit, prick = .643, .964; f, per, even = wheel(dur); veer = past((-12.6, 1.35), 26.0, REST['dur'][1], .22)      # the lens of 24
    def shoe_way(t): return 27.30 + .60 * out(t / .62, 2) + .10 * out((t - hit) / .22, 3) if t > 0 else 27.30 + 1.9 * t
    def bag_way(t):
        if t < hit: return 27.40 + 1.6 * (t - hit)
        if t < 1.0: return 27.40 - .22 * out((t - hit) / .26, 2)
        return 27.18 + (REST['bag'][0] - 27.18) * S_(1., 1.3, t)
    def bag_up(t):
        if t < hit: u = (t + .12) / (hit + .24); return max(0, .36 * 4 * u * (1 - u))
        if t < .80: return .125 * (1 - ((t - hit) / (.80 - hit)) ** 2)
        if 1.0 < t < 1.31: u = (t - 1.) / .31; return .25 * 4 * u * (1 - u)
        return 0.
    def at(t):
        # the shoe
        if t < 0: up, a = -t * .85, -6. * clamp(-t * 5)
        else: up = 0; a = 27 * out(t / .30, 2.4) + 3 * S_(.3, hit, t); a = a if t < hit else 30 + 7 * out((t - hit) / .10, 2) if t < hit + .10 else rock(t, hit + .10, 37, .46, .20)
        dip = gauss(t - .06, .07); tip(S, shoe, shoe_way(t), a, lift=up)
        flesh(shoe, 4 * dip + 7 * S_(.02, .3, t) * (1 - S_(.72, .95, t)) + 5 * S_(1.05, 1.3, t), 0, 0, 1 - .15 * dip + .05 * S_(.1, .3, t) * (1 - S_(.6, .75, t)) - .13 * gauss(t - hit - .03, .05) - .10 * gauss(t - 1.02, .055) + .04 * gauss(t - 1.15, .06), lag=laces(t))
        # the bag
        fold = gauss(t - hit - .05, .075); fall = gauss(t - .86, .06); land = gauss(t - 1.36, .06); up = bag_up(t); yaw = 24 * S_(.98, 1.28, t); back = S_(.98, 1.16, t)
        S.put(bag, bag_way(t), side=REST['bag'][1] * S_(.95, 1.3, t), lift=up, turn=yaw, pitch=(9 * gauss(t - .25, .22) - 7 * fold) if t < .8 else 7 * gauss(t - 1.14, .10))
        flesh(bag, 10 * gauss(t - .5, .16) + 12 * fold + 9 * gauss(t - prick - .02, .05) - 11 * gauss(t - 1.12, .12) + 4 * gauss(t - 1.44, .08) - 3 * S_(1.35, 1.55, t), 4 * back * (1 - S_(1.3, 1.5, t)) - 3 * gauss(t - 1.5, .08), 0,
              1 + .05 * gauss(t - .1, .15) - .10 * fold - .25 * fall + .06 * gauss(t - .97, .05) + .12 * gauss(t - 1.07, .06) - .17 * land + .05 * gauss(t - 1.50, .06), 1 - .27 * fold - .10 * gauss(t - prick - .01, .05), lag=straps(t))
        # the durian
        if t < prick: ph = -(prick - t) * 8.6; th = rad(26) + ph; tumble(S, dur, REST['dur'][0], th, side=REST['dur'][1], turn=veer); fruit(dur, nod=-78 + 50 * S_(.8, .96, t))
        else: a = rock(t, prick, 26, .42, .38); tip(S, dur, REST['dur'][0], a, side=REST['dur'][1], turn=veer * (1 - S_(prick, prick + .34, t))); fruit(dur, 1 - .06 * gauss(t - prick - .02, .05), -2 * S_(1.3, 1.5, t), 0, 0, nod=34 * math.exp(-(t - prick) * 3.4) * math.cos((t - prick) * 12), flick=0)
    at.shoe = lambda t: (shoe_way(t) * STEP + .35 * K * math.sin(rad(30)) * S_(0, .3, t) * (1 - S_(.75, .98, t)), .5 * math.sin(rad(30)) * out(t / .3, 2) * (1 - S_(.75, .98, t)) if t > 0 else -t * .85); at.bag = lambda t: (bag_way(t) * STEP, bag_up(t)); return at
def trio(S):
    shoe, bag, dur = cast(S, 'shoe'), cast(S, 'backpack'), cast(S, 'durian'); q = halt(S, shoe, bag, dur, None, None); laces, straps = Lag(q.shoe, -.6, 2.4, 1.95, .13), Lag(q.bag, -.6, 2.4, 1.35, .24); return halt(S, shoe, bag, dur, laces, straps)
@shot(24, beats=2)
def pileup(S):
    bend(S, 'botanic', 'cbd'); move('cbd', -6.5, -1.95, -40); play = trio(S); C, T = Vector((-12.6, 1.35, .80)), Vector((-10.25, .07, 1.16)); way = Vector((.05, .999, 0))
    def swing(t):        # the camera ran along with them, cannot stop either, and comes back
        w0, v, k = -.30, 3.5, 2.7
        return w0 + v * t if t < 0 else math.exp(-k * t) * (w0 + (v + k * w0) * t) * (1 - S_(.9, 1.45, t))
    def at(t):
        play(t); o = swing(t); j = sum(a * math.exp(-(t - h) * 11) * math.sin((t - h) * 34) for h, a in ((.643, .016), (.964, .010)) if t > h)
        S.cam(tuple(C + way * o * .7 + Vector((0, 0, j))), tuple(T + way * o * 1.15 + Vector((0, 0, j * .4))), 30, fstop=24, focus=(-10.3, .1, .75))
    return impact.add(S, at, 24)
@shot(26, beats=2, still=True)
def crossing(S):
    """nobody breathes. The hen walks in front of this in the graphic layer"""
    bend(S); S.hide('road', 'pave', 'dashes'); play = trio(S)      # the end of a street sticks out of the lawn just here
    def at(t): play(2.0); S.cam(*BEND, fstop=26, focus=(-10.3, .3, .8))
    return at
# ------------------------------------------------------------------ 29 Chinatown
DUSK = 'dusk' if "kind == 'dusk'" in open(os.path.join(HERE_, 'assemble.py')).read() else 'dawn'
@shot(29, beats=2, light=DUSK)
def lanterns(S):
    """down the road beside the shophouses, towards us, small at first; stops dead in front of the lens, and only then the stalk goes up, slowly: it has seen something. The row stands along the road here and the towers of the city behind its end; lanterns hang along the fronts and across the road over our heads"""
    town(S, 'chinatown', 'cbd'); move('chinatown', -3.70, -1.80, -16); move('cbd', .05, -2.25, 24); trees(S, -8.4, 1.2, -7.6, -3.2); S.clear(-8.6, -4.9, -3.4, -.6, what=('fab.',)); S.clear(-3.2, 1.2, -3.8, 0, what=('fab.',)); dur = cast(S, 'durian'); f, per, even = wheel(dur); stop = 1.24; end = 20.05
    silk, = load('chinatown', 'Scarlet silk.001'); silk.hide_render = True; silk.data.transform(Matrix.Translation((0, 0, -.086))); wire = metal('ink'); hang = []      # the street's own lanterns, one string along the shopfronts
    for A_, n, sag in [([(-5.55, -2.42, 1.12), (-4.62, -2.72, 1.06), (-3.66, -3.00, 1.07), (-2.80, -3.12, 1.00)], 4, .075), ([(-5.12, -2.40, 1.15), (-4.95, -4.75, 1.50)], 7, .10), ([(-4.40, -2.60, 1.00), (-3.75, -5.00, 1.72)], 7, .10), ([(-3.25, -2.93, .98), (-2.35, -5.10, 1.72)], 7, .11)]:      # along the fronts, and three from the eaves across the road
        for a, b in zip(A_, A_[1:]):
            q = [Vector(a).lerp(Vector(b), i / 24) - Vector((0, 0, sag * 4 * (i / 24) * (1 - i / 24))) for i in range(25)]; tube(q, .0045, wire, smooth_path=False, seg=6)
            for i in range(n): u = (i + .5) / n; o = silk.copy(); link(o); o.hide_render = False; o.location = Vector(a).lerp(Vector(b), u) - Vector((0, 0, sag * 4 * u * (1 - u))); o.scale = (.80,) * 3; o['r'] = len(hang) * 2.4 % 1; hang.append(S.track(o))
    def sway(t):          # each one stirs when the durian goes by under it
        for o in hang:
            x = o.location.x; go = 1.24 * (1 - math.sqrt(clamp((x + 4.65) / 3.4))) if x > -4.65 else 1.24 + .12 * (-4.65 - x); q = t - go; a = 3.2 * math.sin(t * 5 + 6 * o['r']) + (13 * math.exp(-2.2 * q) * math.sin(q * 10.5) if q > 0 else 0); o.rotation_euler = (rad(a), rad(.4 * a), o['r'] * 3)
    def turn(t): x = stop - t; return -(7.8 * x - 1.18 * x * x) if t < stop else 0.
    def at(t):
        sway(t); go = io((t + .35) / 1.8, 2); C = mixv((-5.30, -4.30, .52), (-5.98, -4.12, .50), go); th = even(turn(t)); aside = past(C, end + f(th)[0] / STEP, 0, .34)      # it comes towards us, but the lens must see it roll, not the bare plate under its foot
        if t < stop: tumble(S, dur, end, th, turn=aside); fruit(dur, nod=-78)
        else:
            a = (11 * math.sin(clamp((t - stop) / .20) * math.pi) if t < stop + .20 else -4 * math.sin(clamp((t - stop - .20) / .13) * math.pi)); tip(S, dur, end, a, turn=aside)
            see = S_(1.47, 1.86, t); fruit(dur, 1 - .05 * gauss(t - stop - .02, .05) + .05 * see, 3 * see, 0, 0, nod=-78 + 162 * S_(stop - .02, stop + .11, t) - 12 * gauss(t - stop - .19, .05) - 91 * see + 7 * S_(1.84, 1.97, t), flick=-6 * see)
        q = ground(17.55 + 2.5 * go); S.cam(C, aim(C, tuple(q), (.70 - .20 * go, .79), 32), 32, fstop=30, focus=(q[0], q[1], .6))
    return at
# ------------------------------------------------------------------ 31, 33 two landings in town
def mall(S):
    """from the ring up Orchard Road: the street comes in at the lower edge beside the shoe and runs away, arch behind arch, past the tall round tower to the pagoda. The street, the tower and the pagoda stand here for this picture: on the board the hill is in the way of a low lens"""
    town(S, 'ion', 'tangs', 'orchard'); small(S, -8.6, -2.2, -3.4, 2.4); S.clear(-8.6, -2.2, -3.4, 2.4, what=('fab.', 'green')); trees(S, -8.4, -1.2, -7.6, -3.2); S.hide('road', 'pave', 'dash')
    move('orchard', -4.64, -1.18, 90); move('ion', -6.04, -.42, 36); move('tangs', -4.08, 1.55, -14); r = cast(S, 'shoe'); S.put(r, 21, turn=66); flesh(r, -5, 0, 0, 1.02); S.live(lambda t: set_night(.55))
    def at(t): S.cam((-5.32, -5.42, 1.22), (-5.32, -.4, .53), 38, fstop=90, focus=(-5.58, -3.28, .75))
    at.piece = r; return at
def flat(S):
    """the bag from behind, leaning back: it looks up at the block. The hawker centre lies at the foot of the block, open towards us; more blocks behind, as there always are"""
    town(S, 'hdb', 'hawker'); small(S, -3.6, .6, -1., 3.3); trees(S, -4.2, .6, 3.0, 6.9); S.hide('hdb-slab'); S.clear(-3.2, .6, 5.0, 6.9, what=('fab.',)); bpy.context.view_layer.update()
    for id, x, y, a, k in (('hdb', -1.95, 6.35, -8, 1.42), ('hdb.2', -.62, 6.5, 14, 1.25), ('hdb.3', -3.6, 6.3, -20, 1.2)): move(id, x, y, a, k, land(x, y) - .02)
    r = cast(S, 'backpack'); S.put(r, 39.17, turn=58); flesh(r, -17, 0, 0, 1.04)
    def at(t): S.cam((-.42, 1.45, .62), (-1.93, 5.4, 1.12), 39, fstop=110, focus=(-1.1, 3.6, .7))
    at.piece = r; return at
def matte(*keep):
    """white where the kept things are, transparent elsewhere, hidden parts cut away (the method of assemble.masks)"""
    for o in bpy.data.objects: o.is_holdout = True
    for o in keep: o.is_holdout = False
    m = bpy.data.materials.new('matte'); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new('ShaderNodeEmission'); n.links.new(e.outputs[0], n.nodes.new('ShaderNodeOutputMaterial').inputs[0]); bpy.context.view_layer.material_override = m; bpy.context.scene.cycles.max_bounces = 0
def pull(name, *starts):
    """takes parts of a landmark out of its instance and stands them free in the same place: a matte sees an instance only as a whole"""
    bpy.context.view_layer.update(); e = bpy.data.objects[name]; O = [o for o in list(e.instance_collection.all_objects) if o.name.startswith(starts)]
    for o in O: M = e.matrix_world @ o.matrix_basis; [c.objects.unlink(o) for c in list(o.users_collection)]; link(o); o.matrix_world = M
    return O
def whole(r): return [r, *r.children_recursive]
def landmark(*names): return [o for k in names for e in [bpy.data.objects[k]] for o in (e, *e.instance_collection.all_objects)]
shot(31, beats=1, still=True)(mall)
shot(33, beats=1, still=True)(flat)
@shot(35, beats=3, light=None, blur=0., samples=48)
def rainy_flats(S):
    from fx import rain
    return rain.add(S, flat(S))
@shot(31, beats=1, still=True, alpha=True, light=None, name='31-mask')
def mall_lights(S): q = mall(S); matte(*whole(q.piece), *pull('orchard', 'orchard-arch', 'orchard-petals', 'orchard-lamps')); return q
@shot(31, beats=1, still=True, alpha=True, light=None, name='31-piece')
def mall_shoe(S): q = mall(S); matte(*whole(q.piece)); return q
@shot(33, beats=1, still=True, alpha=True, light=None, name='33-mask')
def flat_block(S): q = flat(S); matte(*whole(q.piece), *pull('hdb', 'hdb-pink')); return q
@shot(33, beats=1, still=True, alpha=True, light=None, name='33-piece')
def flat_bag(S): q = flat(S); matte(*whole(q.piece)); return q
# ------------------------------------------------------------------ 45 the night run
def amber(k=1.45, windows=.38, color=(1., .52, .05)):
    """the ring is the only light in town: tiles glow warm, the windows are nearly out (43 switched them off)"""
    for m in bpy.data.materials:
        if m.name.split('.')[0] == 'enamel-ivory':
            b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*color, 1)
            for e in m.node_tree.nodes:
                if e.type == 'MATH' and e.operation == 'MULTIPLY_ADD' and any(q.to_socket == b.inputs['Emission Strength'] for q in e.outputs[0].links): e.inputs[1].default_value = k / windows
    set_night(windows)
def dark():
    """44 is a real night over the real bay, nearly black: ours is too, with a little of the town's own light low down"""
    low = '#33262F'; world_for('Camera', [(-90, low), (0, low), (5, '#1D1A2C'), (16, '#0D1022'), (40, '#070A17'), (90, '#05070F')])
    for m in bpy.data.materials:
        if m.name.split('.')[0] == 'table':
            for n in m.node_tree.nodes:
                if n.type == 'EMISSION': import sky; n.inputs[0].default_value = (*[float(v) for v in sky.unview(sky.lin(low))], 1)
def only(lamp_, *roots, name='lit'):
    """a lamp that touches nothing but these pieces"""
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for r in roots:
        for o in whole(r):
            if o.name not in c.objects: c.objects.link(o)
    lamp_.light_linking.receiver_collection = c; return lamp_
@shot(45, beats=4, light='night', blur=.36, samples=64)
def night(S):
    """eight steps, one on every half beat; on the last frame the front of the sole comes down on y .70, its middle near x .52, where the real one takes over"""
    town(S, 'mbs', 'artscience', 'cbd', 'chinatown', 'temple', 'esplanade', 'helix', 'flyer', 'fullerton', 'laupasat', 'ion', 'tangs', 'gardens'); trees(S, -13, 9, -8.6, -3.0); S.clear(-9, 8.5, -4.6, -.9, what=('fab.',)); shoe, bag, dur = cast(S, 'shoe'), cast(S, 'backpack'), cast(S, 'durian'); _, per, even = wheel(dur); EYE = ((.90, -5.32, .74), (-7.62, -4.36, .74)); S.hide('cbd-ocbc')      # that tower turns its windowless end to us
    shore.install(S)
    N = 8; c = [j * .5 for j in range(-1, N)] + [55 / 14, 4.45]; c0, v = 12.6, 2.2; touch = .115; tiles_ = [c0 + v * (j - 1) * .5 for j in range(len(c))]
    def way(t):          # -> tile, lift, phase in the air 0..1 or None, step number
        for j in range(len(c) - 1):
            if t < c[j + 1]:
                a, b = tiles_[j], tiles_[j + 1]; g = .16; x = t - c[j]
                if x < touch: return a + g * clamp(x / touch), 0., None, j
                u = (x - touch) / (c[j + 1] - c[j] - touch); return a + g + (b - a - g) * u, .25 * 4 * u * (1 - u), u, j
        return tiles_[-1], 0., None, len(c)
    laces = Lag(lambda t: (way(t)[0] * STEP, way(t)[1]), -.45, 4.4, 1.9, .17)
    JB = [(.07, .74, 10.0, 8.95, .50), (.92, 1.56, 8.95, 7.9, .46), (1.74, 2.36, 7.9, 6.85, .46)]; straps = Lag(lambda t: (-leaps(t, JB)[0] * STEP, leaps(t, JB)[1]), -.45, 4.4, 1.3, .22)
    key_, rim = light('AREA', (0, 0, 0), k=12, size=.8, color=(1, .86, .66)), light('AREA', (0, 0, 0), k=20, size=.4, color=(1, .56, .20)); floor = light('AREA', (0, 0, 0), k=2., size=.8, color=(1, .50, .10)); S.track(key_, rim, floor); [only(q, shoe) for q in (key_, rim, floor)]; mates = [(o, only(S.track(light('AREA', (0, 0, 0), k=k, size=.7, color=(1, .80, .52))), o, name=n)) for o, k, n in ((bag, 30, 'lit bag'), (dur, 11, 'lit durian'))]; once(S, dark)
    def at(t):
        i, up, u, j = way(t); s = 1 if j % 2 else -1; land = min((abs(t - q) if t >= q else 9 for q in c), default=9); near = gauss(land - .05, .06)
        p = -10 * math.sin(u * math.pi) + 17 * (1 - u) ** 3 if u is not None else 4
        S.put(shoe, i, lift=up, pitch=-p * .55 if u is not None else 0, side=.05 * s, roll=4 * s * (math.sin(u * math.pi) if u is not None else 0), turn=3 * s); flesh(shoe, 9 + (p * .5 if u is not None else 7), 3 * s, 0, 1 - .15 * near + (.07 * math.sin(u * math.pi) if u is not None else 0), lag=laces(t))
        i2, up, tall, fore, air = leaps(t, JB, .2, .2); S.put(bag, i2, lift=up, turn=180 * S_(.02, .42, t), side=-.05 - .5 * S_(.1, 2, t), pitch=-fore * .4 * air); flesh(bag, fore * .6, 0, 0, tall, lag=straps(t))
        # the durian: two turns and a quarter, slower and slower, and it stays on its side, stalk after the others. Then the air goes out of it (2.32)
        down = 4 * math.pi + rad(97); q = clamp((t - .19) / 1.88); th = even(down * (1 - (1 - q) ** 1.45)) - rad(4) * math.sin(clamp((t - 2.02) / .3) * math.pi) * (1 if t > 2.02 else 0); sigh = S_(2.18, 2.42, t)
        eye = mixv(EYE[0], EYE[1], t / 4); back = 1 - S_(.25, 1.7, t); eye = (eye[0] - .38 * back, eye[1] - .36 * back, eye[2] + .08 * back); i3 = 11.15 + th / (2 * math.pi) * per / STEP; tumble(S, dur, 11.15, th, side=.10, turn=past(eye, i3, .10, .35) * S_(.19, .6, t) * (1 - S_(1.46, 2.0, t))); fruit(dur, 1 - .10 * gauss(t - .10, .10) + .05 * gauss(t - 2.2, .08) + .10 * sigh, nod=-78 * S_(.2, .5, t) * (1 - S_(1.7, 2.1, t)) + 24 * S_(1.7, 2.1, t) * (1 - sigh) + 58 * sigh, flick=20 * sigh)
        x, y, h = ring(i); q = ground(c0 + v * t + .02, 0); key_.location = (x - 1.0, y - 1.5, 1.6); key_.rotation_euler = (Vector((x, y, .75)) - Vector(key_.location)).to_track_quat('-Z', 'Y').to_euler(); rim.location = (x + 1.25, y + 1.0, 1.4); rim.rotation_euler = (Vector((x, y, .8)) - Vector(rim.location)).to_track_quat('-Z', 'Y').to_euler(); floor.location = (x - .35, y - .55, .36); floor.rotation_euler = (Vector((x, y, .8)) - Vector(floor.location)).to_track_quat('-Z', 'Y').to_euler()
        for o, l in mates: m = Vector((o.location.x, o.location.y, .70)); l.location = m + Vector((-1.1, -1.5, 1.0)); l.rotation_euler = (m - l.location).to_track_quat('-Z', 'Y').to_euler()
        S.cam(eye, aim(eye, q, mixv((.37, .72), (.62, .692), S_(.2, 3.93, t)), 30), 30, fstop=34, focus=(x, y, .75))
    return lighting.add(S, at, zip(c, tiles_), shoe, key_, rim, floor, mates)
