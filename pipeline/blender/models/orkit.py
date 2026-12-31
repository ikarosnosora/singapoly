"""Helpers shared by the Orchard Road set (ion, tangs, vehicles, orchard): curved surfaces with real lattices on them, many bars in one mesh, windows that light up at random."""
from kit import *
UP = Vector((0, 0, 1))
def lerp(a, b, t): return a + (b - a) * t
def sstep(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)
def crom(P, t):
    """smooth curve through the points P (tuples of any length), t = 0..1"""
    n = len(P) - 1; x = max(0., min(1., t)) * n; i = min(int(x), n - 1); f = x - i; p1, p2 = P[i], P[i + 1]
    p0 = P[i - 1] if i else tuple(2 * a - b for a, b in zip(p1, p2)); p3 = P[i + 2] if i + 2 <= n else tuple(2 * b - a for a, b in zip(p1, p2))
    return tuple(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3) for a, b, c, d in zip(p0, p1, p2, p3))
def raw(name, V, F, m=None, sm=40, idx=None):
    """big mesh straight from lists; m may be a list of materials with idx giving one index per face"""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); o = link(bpy.data.objects.new(name, me))
    for x in (m if isinstance(m, (list, tuple)) else [m]): me.materials.append(x)
    if idx: me.polygons.foreach_set('material_index', idx)
    me.update(); return smooth(o, sm) if sm else o
def bars(items, m, sides=6, name='bars', sm=50):
    """many round bars in one mesh. items = [(points, radius or [r at start, r at end] or list per point, closed?)]"""
    V, F = [], []
    for it in items:
        P = [Vector(p) for p in it[0]]; r = it[1]; cl = len(it) > 2 and it[2]; n = len(P); R = r if isinstance(r, (list, tuple)) and len(r) == n and n > 2 else [lerp(r[0], r[1], i / (n - 1)) for i in range(n)] if isinstance(r, (list, tuple)) else [r] * n; b = len(V); N = None
        for i in range(n):
            T = (P[(i + 1) % n] - P[i - 1]) if cl or 0 < i < n - 1 else (P[1] - P[0] if i == 0 else P[-1] - P[-2]); T.normalize()
            if N is None: N = T.cross(UP) if abs(T.z) < .95 else T.cross(Vector((1, 0, 0)))
            N = (N - T * N.dot(T)); N.normalize(); B = T.cross(N)
            V += [P[i] + (N * math.cos(a) + B * math.sin(a)) * R[i] for a in [k / sides * TAU for k in range(sides)]]
        for i in range(n if cl else n - 1):
            j = (i + 1) % n
            for k in range(sides): q = (k + 1) % sides; F.append((b + i * sides + k, b + i * sides + q, b + j * sides + q, b + j * sides + k))
        if not cl: F += [tuple(b + k for k in reversed(range(sides))), tuple(b + (n - 1) * sides + k for k in range(sides))]
    return raw(name, V, F, m, sm)
def skin(S, nu, nv, m, name='skin', u=(0, 1), v=(0, 1), closed=False, sm=60, uv=False):
    """smooth sheet sampled from S(u, v) -> point"""
    w = nu if closed else nu + 1; V = [S(lerp(*u, i / nu), lerp(*v, j / nv)) for j in range(nv + 1) for i in range(w)]
    o = raw(name, V, [(j * w + i, j * w + (i + 1) % w, (j + 1) * w + (i + 1) % w, (j + 1) * w + i) for j in range(nv) for i in range(nu)], m, sm)
    if uv:
        L = o.data.uv_layers.new(name='UVMap')
        for p in o.data.polygons:
            i, j = p.index % nu, p.index // nu
            for k, q in zip(p.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): L.data[k].uv = ((i + q[0]) / nu, (j + q[1]) / nv)
    return o
def normal(S, u, v, e=.002): a = Vector(S(u + e, v)) - Vector(S(u - e, v)); b = Vector(S(u, min(1, v + e))) - Vector(S(u, max(0, v - e))); n = a.cross(b); return n.normalized() if n.length > 1e-12 else UP.copy()
def off(S, d): return lambda u, v: Vector(S(u, v)) + normal(S, u, v) * d
def panes(S, cells, m, gap=.06, pick=None, name='panes'):
    """loose glass panes on a surface: cells = [(u0, u1, v0, v1)]; every pane is its own island, so the tint and the night light differ from pane to pane"""
    V, F, X = [], [], []
    for c in cells:
        u0, u1, v0, v1 = c[:4]; du, dv = (u1 - u0) * gap, (v1 - v0) * gap; b = len(V); V += [S(u0 + du, v0 + dv), S(u1 - du, v0 + dv), S(u1 - du, v1 - dv), S(u0 + du, v1 - dv)]; F.append((b, b + 1, b + 2, b + 3)); X.append(pick(c) if pick else 0)
    return raw(name, V, F, m, 0, X)
def outline(a, b, n=2.5, cx=0, cy=0, N=720):
    """superellipse sampled evenly along its length: f(u) -> (x, y), counter-clockwise from +x"""
    P = []
    for i in range(N + 1): t = i / N * TAU; c, s = math.cos(t), math.sin(t); P.append((cx + a * math.copysign(abs(c) ** (2 / n), c), cy + b * math.copysign(abs(s) ** (2 / n), s)))
    return along(P)
def along(P):
    """even-length parameter along a 2D or 3D polyline"""
    L = [0.]
    for p, q in zip(P, P[1:]): L.append(L[-1] + math.dist(p, q))
    import bisect
    def f(u):
        s = (u % 1. if not 0 <= u <= 1 else u) * L[-1]; i = min(max(bisect.bisect_right(L, s) - 1, 0), len(P) - 2); t = (s - L[i]) / max(L[i + 1] - L[i], 1e-9); return tuple(lerp(a, b, t) for a, b in zip(P[i], P[i + 1]))
    f.length = L[-1]; return f
def lit(m, frac=.6, low=.06, seed=0.):
    """windows of this material light up at random at night: about frac of the panes, the rest stay almost dark"""
    if m.get('lit'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; e = n.get('Principled BSDF').inputs['Emission Strength']; src = e.links[0].from_socket; g = n.new('ShaderNodeNewGeometry'); o = n.new('ShaderNodeObjectInfo')
    def M(op, a, b): q = n.new('ShaderNodeMath'); q.operation = op; [(l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v)) for i, v in enumerate((a, b))]; return q.outputs[0]
    h = M('FRACT', M('ADD', M('MULTIPLY', g.outputs['Random Per Island'], 13.7), M('ADD', o.outputs['Random'], seed)), 0); k = M('MAXIMUM', M('MULTIPLY', M('LESS_THAN', h, frac), M('ADD', M('MULTIPLY', h, 1 / max(frac, .01) * .7), .3)), low); l.new(M('MULTIPLY', src, k), e); m['lit'] = 1; m['rand'] = (frac, low); return m
def tile(poly, z0, z1, c=.004):
    """one paving slab with a chamfered top: verts, faces. poly = 2D counter-clockwise"""
    n = len(poly); cx = sum(p[0] for p in poly) / n; cy = sum(p[1] for p in poly) / n
    def ins(p): d = math.dist(p, (cx, cy)); k = 1 - c / max(d, 1e-6) * 1.4; return (cx + (p[0] - cx) * k, cy + (p[1] - cy) * k)
    V = [(*p, z0) for p in poly] + [(*p, z1 - c) for p in poly] + [(*ins(p), z1) for p in poly]; F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))]; return V, F
def tiles(L, ms, name='paving'):
    """L = [(poly, z0, z1, material index)]"""
    V, F, X = [], [], []
    for poly, z0, z1, k in L: v, f = tile(poly, z0, z1); b = len(V); V += v; F += [tuple(b + i for i in q) for q in f]; X += [k] * len(f)
    return raw(name, V, F, ms, 25, X)
def balls(P, r, m, name='balls', sub=2):
    """many small spheres in one mesh. P = [point or (point, radius)]"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); T = [v.co.copy() for v in bm.verts]; Q = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); V, F = [], []
    for p in P: c, k = (p if isinstance(p[0], (tuple, list, Vector)) else (p, r)); c = Vector(c); b = len(V); V += [c + t * k for t in T]; F += [tuple(b + i for i in q) for q in Q]
    return raw(name, V, F, m, 180)
def shrub(r, m, seed=0, n=90, leaf=.44):
    """a clipped bush made of real leaves, one mesh; copy it with copies()"""
    q = random.Random(seed); core = blob(r * .84, m, seed=seed, sub=2, rough=.09); V = [v.co.copy() for v in core.data.vertices]; F = [tuple(p.vertices) for p in core.data.polygons]; retire(core); lf = [(0, -.5, 0), (.26, -.05, .05), (0, .5, 0), (-.26, -.05, .05)]
    for i in range(n):
        z = q.uniform(-.2, 1); a = q.uniform(0, TAU); s = math.sqrt(1 - z * z); d = Vector((s * math.cos(a), s * math.sin(a), z)); R = (d + Vector((q.uniform(-.7, .7), q.uniform(-.7, .7), q.uniform(0, .8)))).to_track_quat('Y', 'Z').to_matrix(); b = len(V); V += [d * r * .9 + R @ Vector(p) * r * leaf * q.uniform(.8, 1.2) for p in lf]; F += [(b, b + 1, b + 2, b + 3)]
    return raw('shrub', V, F, m, 60)
def scatter(src, places):
    """stamp a list of small source objects over many places into one mesh. places = [(source index, loc, rot_z, scale)]"""
    T = [([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons], o.data.materials[0]) for o in src]; ms = []; V, F, X = [], [], []
    for t in T:
        if t[2] not in ms: ms.append(t[2])
    for k, loc, rz, s in places:
        P, Q, m = T[k]; M4 = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(s, 4); b = len(V); V += [M4 @ p for p in P]; F += [tuple(b + i for i in q) for q in Q]; X += [ms.index(m)] * len(Q)
    [retire(o) for o in src]; return raw('planting', V, F, ms, 60, X)
def tune(cfg):
    """while iterating: OR_FAST="0,2|1" renders only views 0 and 2 and close-up 1, small and quick (no effect on normal runs)"""
    f = os.environ.get('OR_FAST')
    if f: a, _, b = f.partition('|'); cfg = dict(cfg); cfg.update(views=tuple(cfg['views'][int(i)] for i in a.split(',') if i) or cfg['views'][:1], close=[cfg['close'][int(i)] for i in b.split(',') if i] or cfg['close'][:1], samples=28, night='n' in os.environ.get('OR_NIGHT', '')); cfg['res'] = tuple(int(v * .72) for v in cfg.get('res', (960, 720)))
    return cfg
def fillet(P, r=.05, n=8, ang=22):
    """round the corners of a 2D outline"""
    Q = []; N = len(P)
    for i in range(N):
        a, b, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % N]); d0, d1 = a - b, c - b
        if d0.length < 1e-6 or d1.length < 1e-6: continue
        if math.degrees(math.pi - d0.angle(d1)) < ang: Q.append(tuple(b)); continue
        k = min(r, d0.length * .45 if d0.length > r else r, d1.length * .45 if d1.length > r else r); p, q = b + d0.normalized() * k, b + d1.normalized() * k
        Q += [tuple(p.lerp(b, t / n).lerp(b.lerp(q, t / n), t / n)) for t in range(n + 1)]
    return Q
def cone(r, h, m, seed=0, n=220):
    """a slim conifer made of real leaves"""
    q = random.Random(seed + 50); V, F = [], []
    for i in range(n):
        t = q.random() ** .8; a = q.uniform(0, TAU); k = r * (1 - t) ** .75 * q.uniform(.65, 1.05) + .002; d = Vector((math.cos(a), math.sin(a), .55)).normalized(); R = d.to_track_quat('Y', 'Z').to_matrix(); p = Vector((k * math.cos(a), k * math.sin(a), h * (.10 + .90 * t))); s = r * lerp(.85, .45, t); b = len(V); V += [p + R @ Vector(c) * s for c in ((0, -.5, 0), (.28, 0, .06), (0, .55, 0), (-.28, 0, .06))]; F.append((b, b + 1, b + 2, b + 3))
    return raw('conifer', V, F, m, 60)
def media(name, S, u0, u1, v0, v1, nu, nv, seed, grid=True, cols=('#E8327A', '#5B35C8', '#1593D8', '#FF9A3D', '#F3DCEB')):
    """a curved wall of light: soft abstract colour fields, no picture and no letters"""
    T = off(S, .012); o = skin(T, nu, nv, None, name, (u0, u1), (v0, v1), sm=60); me = o.data; me.materials.clear(); C = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); P = [Vector(lin(c)) for c in cols]
    for p in me.polygons:
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index; a, b = (vi % (nu + 1)) / nu, (vi // (nu + 1)) / nv; q = Vector((a * 1.5 + seed, b * 1.1 + a * .5, seed * 2.)); w = [max(0, .5 + 1.1 * noise.noise(q + Vector((i * 5.3, i * 2.1, 0)))) ** 2.4 for i in range(5)]; w[4] *= .25; w = [q ** 1.7 for q in w]; s = sum(w) + 1e-6; c = sum((P[i] * w[i] for i in range(5)), Vector()) / s; C.data[li].color = (*c, 1)
    m = mat(f'{name}-light', '#F0568F', rough=.18, coat=.6, ao=0, glow='#FFFFFF', glow_k=.30, night_glow=2.4); n, l = m.node_tree.nodes, m.node_tree.links; a = n.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; b = n.get('Principled BSDF'); l.new(a.outputs[0], b.inputs['Base Color']); l.new(a.outputs[0], b.inputs['Emission Color']); me.materials.append(m)
    fr = mat('screen-frame', '#30343C', rough=.35, coat=.4); W = off(S, .014); edge = [W(lerp(u0, u1, i / 24), v0) for i in range(25)] + [W(u1, lerp(v0, v1, i / 8)) for i in range(1, 9)] + [W(lerp(u1, u0, i / 24), v1) for i in range(1, 25)] + [W(u0, lerp(v1, v0, i / 8)) for i in range(1, 8)]
    gr = off(S, .0135); g = [] if not grid else [([gr(lerp(u0, u1, i / 12), lerp(v0, v1, j / 8)) for j in range(9)], .0009) for i in range(1, 12)] + [([gr(lerp(u0, u1, i / 24), lerp(v0, v1, j / 6)) for i in range(25)], .0009) for j in range(1, 6)]
    U = off(S, .0050); back = [U(lerp(u0, u1, i / 24), v0) for i in range(25)] + [U(u1, lerp(v0, v1, i / 8)) for i in range(1, 9)] + [U(lerp(u1, u0, i / 24), v1) for i in range(1, 25)] + [U(u0, lerp(v1, v0, i / 8)) for i in range(1, 8)]; return o, bars([(edge, .0065, True), (back, .0062, True)] + g, fr, 6, 'frame')      # the second ring closes the gap to the wall
def pool(name, spots, color, k):
    """light that the camera cannot see: small sheets hung under lamps, they only throw a pool of light on what is below, and only at night. spots = [((x, y, z), (size x, size y))]"""
    V, F = [], []
    for (x, y, z), (a, b) in spots: q = len(V); V += [(x - a / 2, y - b / 2, z), (x + a / 2, y - b / 2, z), (x + a / 2, y + b / 2, z), (x - a / 2, y + b / 2, z)]; F.append((q + 3, q + 2, q + 1, q))
    m = mat(f'{name}-light', color, ao=0); n, l = m.node_tree.nodes, m.node_tree.links; out = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = rgba(color); g = n.new('ShaderNodeGroup'); g.node_tree = night_group(); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = k; l.new(g.outputs[0], q.inputs[0]); l.new(q.outputs[0], e.inputs[1]); t = n.new('ShaderNodeBsdfTransparent'); a = n.new('ShaderNodeAddShader'); l.new(e.outputs[0], a.inputs[0]); l.new(t.outputs[0], a.inputs[1]); l.new(a.outputs[0], out.inputs[0])
    o = raw(name, V, F, m, 0); o.visible_camera = o.visible_glossy = o.visible_shadow = o.visible_transmission = False; return o
def duo(m, frac=.12, warm=1.5, cool='#17346B', ck=.12, seed=0.):
    """window glass for the night: about frac of the panes light up warm, all the others keep a deep blue instead of a brown half light"""
    if m.get('lit'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; I = n.get('Principled BSDF').inputs; w = tuple(I['Emission Color'].default_value); g = n.new('ShaderNodeNewGeometry'); o = n.new('ShaderNodeObjectInfo'); N = n.new('ShaderNodeGroup'); N.node_tree = night_group()
    def M(op, a, b): q = n.new('ShaderNodeMath'); q.operation = op; [(l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v)) for i, v in enumerate((a, b))]; return q.outputs[0]
    h = M('FRACT', M('ADD', M('MULTIPLY', g.outputs['Random Per Island'], 13.7), M('ADD', o.outputs['Random'], seed)), 0); on = M('LESS_THAN', h, frac); k = M('ADD', M('MULTIPLY', on, M('ADD', M('MULTIPLY', h, warm * .65 / max(frac, .01)), warm * .35 - ck)), ck); l.new(M('MULTIPLY', N.outputs[0], k), I['Emission Strength'])
    x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; s = [q for q in x.inputs if q.enabled]; l.new(on, s[0]); s[1].default_value = rgba(cool); s[2].default_value = w; l.new([q for q in x.outputs if q.enabled][0], I['Emission Color']); m['lit'] = 1; m['duo'] = (frac, warm, ck, *lin(cool)); return m
def pearls(P, r, m, name='pearls', n=3):
    """small round beads from quads: 6 n n faces each, rounder than balls() for the same count. P = [point or (point, radius)]"""
    T, Q = [], []; seen = {}
    def at_(v): k = tuple(round(c, 5) for c in v); seen.setdefault(k, len(T)); T.append(v) if seen[k] == len(T) else None; return seen[k]
    for ax in range(3):
        for sg in (-1, 1):
            def pt(i, j): a, b = math.tan(math.pi / 4 * (2 * i / n - 1)), math.tan(math.pi / 4 * (2 * j / n - 1)); v = [0, 0, 0]; v[ax] = sg; v[(ax + 1) % 3] = a * sg; v[(ax + 2) % 3] = b; return Vector(v).normalized()
            for i in range(n):
                for j in range(n): Q.append(tuple(at_(pt(*q)) for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))))
    V, F = [], []
    for p in P: c, k = (p if isinstance(p[0], (tuple, list, Vector)) else (p, r)); c = Vector(c); b = len(V); V += [c + t * k for t in T]; F += [tuple(b + i for i in q) for q in Q]
    return raw(name, V, F, m, 180)
