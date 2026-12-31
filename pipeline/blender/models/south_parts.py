"""Shared helpers for the southern coast (cablecar, sentosa, boats, port): bars, sweeps, railings, rope, clear panes. Everything uses the kit's materials."""
from kit import *

# ---------- materials the kit does not have
def pane(c='#DCEBEE', tint=.86, k=1., name='pane'):
    """thin window glass you can really look through: straight-through light plus a sharp reflection that grows at grazing angles. No refraction, so interiors stay bright and noise-free"""
    m = mat(f'{name}-{tint}', c, rough=.03, ao=0, coat=0)
    if m.get('pane'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; out = next(q for q in n if q.type == 'OUTPUT_MATERIAL')
    t = n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = tuple(v * tint for v in lin(c)) + (1,); g = n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .03; g.inputs[0].default_value = (1, 1, 1, 1)
    f = n.new('ShaderNodeFresnel'); ge = n.new('ShaderNodeNewGeometry'); io = n.new('ShaderNodeMath'); io.operation = 'MULTIPLY_ADD'; io.inputs[1].default_value = -.8333; io.inputs[2].default_value = 1.5; l.new(ge.outputs['Backfacing'], io.inputs[0]); l.new(io.outputs[0], f.inputs[0]); lp = n.new('ShaderNodeLightPath'); a = n.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = k; b = n.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; l.new(f.outputs[0], a.inputs[0]); l.new(a.outputs[0], b.inputs[0]); l.new(lp.outputs['Is Camera Ray'], b.inputs[1])
    x = n.new('ShaderNodeMixShader'); l.new(b.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); l.new(x.outputs[0], out.inputs[0]); m['pane'] = 1; return m
def _tag(k): return ''.join(f'-{a[:3]}{a[-1]}{v}' for a, v in sorted(k.items()))
def lamp(c='window_warm', **k): return mat(f'lamp-{c}{_tag(k)}', c, **{**dict(rough=.5, glow=c, glow_k=.6, night_glow=7), **k})      # like the kit's, but every brightness is its own material (the kit caches by colour only)
def glass(c='window', **k): return mat(f'glass-{c}{_tag(k)}', c, **{**dict(rough=.10, coat=.7, coat_rough=.03, var=.22, ao=.3, spec=.5, glow='window_warm', night_glow=2.2), **k})
def steel(c='#B7BDC3', **k): return metal(c, **{**dict(rough=.34), **k})
def rubber(c='#24262B', **k): return mat(f'rubber-{c}', c, **{**dict(rough=.62, spec=.35, ao=.4), **k})
def cloth(c='coral', **k): return mat(f'cloth-{c}', c, **{**dict(rough=.86, sheen=.35, sss=.08, bump=.08, bump_scale=160, spec=.2), **k})
def timber(c='wood', **k): return mat(f'timber-{c}', c, **{**dict(rough=.62, var=.20, bump=.22, bump_scale=44, spec=.3), **k})

# ---------- geometry
def V3(p): return Vector(p)
def bar(p, q, w=.02, h=None, m=None, r=.003, up=(0, 0, 1), seg=2, name='bar'):
    """straight beam with a rounded rectangular section between two points; w = sideways, h = along `up`"""
    p, q = V3(p), V3(q); d = q - p; L = d.length; d.normalize(); up = V3(up)
    if abs(d.dot(up)) > .99: up = Vector((1, 0, 0))
    s = d.cross(up).normalized(); u = s.cross(d).normalized(); h = h or w; o = box((L, w, h), (0, 0, 0), m, min(r, w * .45, h * .45), seg, name=name)
    M = Matrix((d, s * -1, u)).transposed().to_4x4(); M.translation = p + d * L / 2 - u * h / 2; o.matrix_world = M; return o
def rod(p, q, rad=.01, m=None, top=None, seg=24, r=None, name='rod'):
    p, q = V3(p), V3(q); d = q - p; l = d.length; e = min(rad * .35, l * .3); o = lathe([(0, 0), (rad - e, 0), (rad, e), (rad, l - e), (rad - e, l), (0, l)], m, seg, name=name) if rad < .0042 and r is None and top is None else cyl(rad, l, (0, 0, 0), m, r=rad * .3 if r is None else r, seg=seg, top=top, name=name);      # thin rods keep a plain chamfer: nobody sees more, and it halves the mesh
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.location = p; return o
def rrect(w, h, r, n=4):
    """rounded rectangle outline, counter-clockwise, centred"""
    P = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); P.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return P
def frames(path, up=(0, 0, 1), closed=False):
    """[(point, side, up)] along a path; side = travel x up"""
    P = [V3(p) for p in path]; n = len(P); L = []; up = V3(up); last = None
    for i in range(n):
        a = P[(i - 1) % n] if closed or i else P[i]; b = P[(i + 1) % n] if closed or i < n - 1 else P[i]; d = (b - a).normalized(); s = d.cross(up)
        if s.length < 1e-3: s = last or d.cross(Vector((1, 0, 0)))
        s.normalize(); last = s; L.append((P[i], s, s.cross(d).normalized()))
    return L
def sweep(path, sec, m=None, closed=False, up=(0, 0, 1), scale=None, caps=True, sm=40, name='sweep', uv=False):
    """sec = 2D outline (sideways, up); scale(t) -> number or (sx, sy)"""
    F = frames(path, up, closed); R = []
    for i, (p, s, u) in enumerate(F):
        k = scale(i / max(1, len(F) - 1)) if scale else 1; kx, ky = k if hasattr(k, '__len__') else (k, k); R.append([p + s * x * kx + u * y * ky for x, y in sec])
    if closed: R.append(R[0])
    o = loft(R, m, True, caps and not closed, name, sm, uv)
    if closed: weld(o)
    return o
def weld(o, d=1e-5):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return smooth(o)
def spline(P, n=8, closed=False):
    """Catmull-Rom through the points"""
    P = [V3(p) for p in P]; N = len(P); out = []
    for i in range(N if closed else N - 1):
        a, b, c, d = (P[(i - 1) % N], P[i], P[(i + 1) % N], P[(i + 2) % N]) if closed else (P[max(0, i - 1)], P[i], P[i + 1], P[min(N - 1, i + 2)])
        for k in range(n): t = k / n; out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: out.append(P[-1])
    return out
def resample(P, step, closed=False):
    P = [V3(p) for p in P]; Q = P + [P[0]] if closed else P; S = [0]
    for a, b in zip(Q, Q[1:]): S.append(S[-1] + (b - a).length)
    n = max(1, round(S[-1] / step)); out = []; j = 0
    for i in range(n + (0 if closed else 1)):
        s = S[-1] * i / n
        while j < len(Q) - 2 and S[j + 1] < s: j += 1
        out.append(Q[j].lerp(Q[j + 1], (s - S[j]) / max(1e-9, S[j + 1] - S[j])))
    return out
def lerp(a, b, t): return a + (b - a) * t
def ss(a, b, x): t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def railing(path, h=.09, m=None, gap=.09, rad=.0035, mids=2, cap=None, closed=False, post=None, name='rail'):
    """posts + top rail + thinner horizontals along a floor path"""
    P = [V3(p) for p in path]; L = []; up = Vector((0, 0, h)); D = resample(P, .03, closed); L.append(tube([p + up for p in D], rad * 1.35, cap or m, cyclic=closed, smooth_path=False, seg=12, name=name))
    for k in range(mids): L.append(tube([p + up * (k + 1) / (mids + 1) for p in D], rad * .6, m, cyclic=closed, smooth_path=False, seg=8, name=name))
    for p in resample(P, gap, closed): L.append(rod(p, p + up, post or rad, m, seg=12, name=name))
    return L
def rope(path, rad=.007, m=None, pitch=.085, strands=6, name='rope'):
    """a real twisted wire rope: six strands winding around each other"""
    P = resample(path, pitch / 9); K = strands * 4; R = []
    for i, (p, s, u) in enumerate(frames(P)):
        a0 = i / 9 * TAU / 1.; ring = []
        for k in range(K): a = k / K * TAU; r = rad * (.86 + .16 * abs(math.cos(a * strands / 2)) ** .7); ring.append(p + (s * math.cos(a + a0) + u * math.sin(a + a0)) * r)
        R.append(ring)
    return loft(R, m or steel('#6A6F75', rough=.45), True, True, name, 75)
def instances(src, mats4):
    L = []
    for M in mats4: o = src.copy(); link(o); o.matrix_world = M; L.append(o)
    retire(src); return L
def moved(objs, loc=(0, 0, 0), rz=0., scale=1.):
    """place finished parts (objects without parents)"""
    M = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(scale, 4); bpy.context.view_layer.update()
    for o in objs: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return objs

# ---------- thatch: thousands of separate straws laid in overlapping rows over any roof surface S(u, v), v = 0 eave .. 1 ridge
def strips(P, m, name='strips', sm=80):
    """P = [[left, right], ...] quads chains, all in one mesh"""
    V, F = [], []
    for s in P:
        b = len(V)
        for a, c in s: V += [a, c]
        F += [(b + 2 * k, b + 2 * k + 1, b + 2 * k + 3, b + 2 * k + 2) for k in range(len(s) - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update(); o = link(bpy.data.objects.new(name, me)); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return o
def straw(c='#B08F63', **k): return mat(f'straw-{c}', c, **{**dict(rough=.85, var=.34, spec=.15, sss=.05, ao=.75, ao_dist=.03), **k})
def thatch(S, rows, per, m, seed=0, hang=.35, lift=.004, width=.0042, over=1.9, v1=1., base=.0045, tip=.55, jit=.35):
    rnd = random.Random(seed); P = []; e = .004
    for r in range(rows):
        for i in range(per):
            u = min(.9999, max(0., (i + rnd.random()) / per)); vt = min(v1, (r + over + rnd.uniform(-.2, .2)) / rows * v1); vb = (r - hang * rnd.uniform(.4, 1.5)) / rows * v1; du = rnd.uniform(-jit, jit) / per; Q = []
            for k in range(3):
                t = k / 2; v = lerp(vt, vb, t); uu = min(.9999, max(0., u + du * t)); c = V3(S(uu, max(0, v)))
                a = V3(S(max(0, uu - e), max(0, v))); b = V3(S(min(.9999, uu + e), max(0, v))); d = (b - a); d = d.normalized() if d.length > 1e-9 else Vector((1, 0, 0)); g = V3(S(uu, min(1, max(0, v) + .02))) - V3(S(uu, max(0, v) )); g = g.normalized() if g.length > 1e-9 else Vector((0, 0, 1)); n = d.cross(g).normalized(); n = n if n.z > 0 else -n
                if v < 0: c = c + g * v * (V3(S(uu, .1)) - V3(S(uu, 0))).length * 10 + Vector((0, 0, v * .05))
                w = width * (1 - (1 - tip) * t) * rnd.uniform(.8, 1.2) / 2; h = base + lift * (.10 + .75 * t) + rnd.uniform(0, lift * .5); Q.append((c - d * w + n * h, c + d * w + n * h))
            P.append(Q)
    return strips(P, m, 'thatch')
def fringe(S, per, m, seed=0, drop=.020, width=.0020, rows=2):
    """loose straw hanging from the eave of a roof surface: gives the edge its thickness"""
    rnd = random.Random(seed); P = []
    for r in range(rows):
        for i in range(per):
            u = min(.9999, (i + rnd.random()) / per); a = V3(S(u, 0)); b = V3(S(u, .12)); o = Vector((a.x - b.x, a.y - b.y, 0)); o = o.normalized() if o.length > 1e-9 else Vector((1, 0, 0)); d = V3(S(min(.9999, u + .003), 0)) - V3(S(max(0, u - .003), 0)); d = d.normalized() if d.length > 1e-9 else o.cross(Vector((0, 0, 1))); l = drop * rnd.uniform(.45, 1.25); k = rnd.uniform(-.35, .35); c = a - o * (.006 + .005 * r) + Vector((0, 0, .003 - .004 * r)); w = width * rnd.uniform(.7, 1.3) / 2
            P.append([(p - d * w * q, p + d * w * q) for p, q in ((c, 1.), (c + o * l * rnd.uniform(.30, .60) + d * l * k * .4 - Vector((0, 0, l * .42)), .9), (c + o * l * rnd.uniform(.35, .75) + d * l * k - Vector((0, 0, l)), .25))])
    return strips(P, m, 'fringe')
def shell(S, nu, nv, m, thick=.012, name='roofshell', cyclic=False):
    o = loft([[V3(S(min(.99999, i / nu), j / nv)) for i in range(nu + 1)] for j in range(nv + 1)], m, False, False, name, 35); weld(o); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = thick; so.offset = 0; return o
def hip(cx, cy, z0, a, h, top=.0, flare=1.35, rz=0., tilt=.014):
    """square hip roof surface: a = half width at the eave, top = half width where it stops"""
    c, s = math.cos(rz), math.sin(rz)
    def S(u, v):
        q = u * 4; k = int(q) % 4; f = (q - int(q)) * 2 - 1; r = lerp(a, top, v); x, y = [(f, -1), (1, f), (-f, 1), (-1, -f)][k]; x *= r; y *= r; return (cx + x * c - y * s, cy + x * s + y * c, z0 + h * (v ** flare) + tilt * (abs(f) ** 4) * (1 - v) ** 2)
    return S

# ---------- beach furniture
def umbrella(c1='coral', c2='white', r=.085, h=.150, n=8, tilt=0., loc=(0, 0, 0), rz=0., valance=.013, light=0.):
    """striped parasol: gently concave panels between ribs, scalloped valance, pole and finial"""
    L = []; N = n * 6; mats = [cloth(c1), cloth(c2)]; nr = 10; R = []
    def P(a, t):
        k = (a / TAU * n) % 1; sag = math.sin(math.pi * k); rr = r * t * (1 - .055 * sag * t); return Vector((rr * math.cos(a), rr * math.sin(a), h - .036 * (r / .085) * t ** 1.7 - .005 * sag * t * t))
    for j in range(nr + 1): R.append([P(i / N * TAU, .04 + .96 * j / nr) for i in range(N)])
    R += [[P(i / N * TAU, 1.) + Vector((0, 0, -valance * f * (.62 + .38 * math.sin(math.pi * ((i / 6) % 1))))) for i in range(N)] for f in (.5, 1.)]
    o = loft(R, mats[0], True, False, 'canopy', 50); o.data.materials.append(mats[1])
    for p in o.data.polygons: p.material_index = (min(v % N for v in p.vertices) // 6 if max(v % N for v in p.vertices) - min(v % N for v in p.vertices) < 6 * n - 7 else n - 1) % 2
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0014; L.append(o); wd = timber('wood', var=.05); st = paint('white')
    for i in range(n): a = i / n * TAU; L.append(tube([P(a, t) + Vector((0, 0, -.0022)) for t in [.06 + .92 * k / 6 for k in range(7)]], .0011, st, seg=6)); L.append(rod((0, 0, h * .66), P(a, .52) + Vector((0, 0, -.0022)), .0008, st, seg=6))
    L += [rod((0, 0, 0), (0, 0, h), .0030, wd, seg=16), blob(.0055, wd, sub=3, rough=0, loc=(0, 0, h + .002)), cyl(.0052, .010, (0, 0, h * .64), st, r=.0015, seg=20), cyl(.018, .005, (0, 0, 0), clay('concrete'), r=.002, seg=40)] + ([lathe([(.0036, h * .60), (.0100, h * .60 - .0015), (.0104, h * .60 + .003), (.0036, h * .60 + .0055)], lamp('window_warm', glow_k=.35, night_glow=light), 24)] if light else []); b = bake(L, 'umbrella'); b.location = loc; b.rotation_euler = (tilt, 0, rz); return b
def lounger(c='teal', loc=(0, 0, 0), rz=0., back=.75):
    """slatted sunbed .15 long with a cushion, a rolled towel and a raised back; head toward +y"""
    wd = timber('#B98B5A', var=.16); wh = paint('white'); cu = cloth(c); L = []; w = .054; z = .026
    for s in (-1, 1): L += [bar((s * w / 2, -.075, z), (s * w / 2, .020, z), .005, .007, wd, r=.0015), bar((s * w / 2, .020, z), (s * w / 2, .020 + .055 * math.cos(back), z + .055 * math.sin(back)), .005, .007, wd, r=.0015)] + [rod((s * w / 2, y, 0), (s * w / 2, y, z), .0030, wd, seg=12) for y in (-.066, .012)]
    L += [box((w, .0058, .003), (0, -.072 + .0098 * i, z + .002), wd, r=.0008, seg=1) for i in range(9)]; L += [box((w, .0058, .003), (0, .024 + (.0098 * i) * math.cos(back), z + .005 + .0098 * i * math.sin(back)), wd, r=.0008, seg=1, rot=(back, 0, 0)) for i in range(5)]
    L += [box((w - .006, .040, .009), (0, -.051, z + .006), cu, r=.0040, seg=4), box((w - .006, .044, .009), (0, -.008, z + .006), cu, r=.0040, seg=4), box((w - .006, .052, .009), (0, .018 + .026 * math.cos(back) - .003, z + .009 + .026 * math.sin(back)), cu, r=.0040, seg=4, rot=(back, 0, 0)), rod((-.019, .056, z + .056), (.019, .056, z + .056), .0062, wh, seg=24, r=.002)]; b = bake(L, 'lounger'); b.location = loc; b.rotation_euler = (0, 0, rz); return b
def shrub(r=.05, c='leaf', seed=0, n=130, loc=(0, 0, 0)):
    """low glossy beach shrub: cupped leaves pointing outward from a soft core"""
    q = random.Random(seed); m = leafy(c); core = blob(r * .72, leafy('leaf_dark'), seed=seed, sub=2, rough=.12, squash=(1, 1, .62)); P = []
    for i in range(n):
        z = q.uniform(-.05, 1); a = q.uniform(0, TAU); s0 = math.sqrt(max(0, 1 - z * z)); nn = Vector((s0 * math.cos(a), s0 * math.sin(a), z)); b = Vector((nn.x, nn.y, nn.z * .62)) * r * q.uniform(.62, .86); d = (nn + Vector((q.uniform(-.5, .5), q.uniform(-.5, .5), q.uniform(.1, .8)))).normalized(); sd = d.cross(nn if abs(d.dot(nn)) < .95 else Vector((1, 0, 0))).normalized(); up = sd.cross(d); l = r * q.uniform(.42, .60); rows = []
        for k in range(5): t = k / 4; w = l * .30 * math.sin(math.pi * (t ** .8 * .90 + .08)); c0 = b + d * l * t + up * l * .16 * math.sin(t * 2.2); rows.append((c0 - sd * w, c0 + sd * w))
        P.append(rows)
    o = strips(P, m, 'leaves'); b = bake([core, o], 'shrub'); b.location = loc; return b
