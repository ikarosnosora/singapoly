"""Helpers shared by airport.py, mrt.py and gamebox.py: thin see-through panes, patches that hug a curved body, fast merging of instances."""
from kit import *
import numpy as np
_C = {}
def cached(key, make):
    if key in _C:
        try: _C[key].name; return _C[key]
        except ReferenceError: pass
    _C[key] = make(); return _C[key]
def pane(name='pane', tint=(.88, .96, .94), base=.045, power=4., rough=.02, k=.85, body=0., body_color='white'):
    """Architectural glass without thickness: light and shadows pass through, reflections grow toward grazing angles. body = share of milky diffuse"""
    def make():
        m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
        out = n.new('ShaderNodeOutputMaterial'); mx = n.new('ShaderNodeMixShader'); tr = n.new('ShaderNodeBsdfTransparent'); gl = n.new('ShaderNodeBsdfGlossy'); lw = n.new('ShaderNodeLayerWeight'); pw = n.new('ShaderNodeMath'); ma = n.new('ShaderNodeMath')
        tr.inputs[0].default_value = (*tint, 1); gl.inputs['Roughness'].default_value = rough; lw.inputs['Blend'].default_value = .5; pw.operation = 'POWER'; pw.inputs[1].default_value = power; ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = k; ma.inputs[2].default_value = base
        l.new(lw.outputs['Facing'], pw.inputs[0]); l.new(pw.outputs[0], ma.inputs[0]); l.new(ma.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(gl.outputs[0], mx.inputs[2]); src = mx
        if body:
            d = n.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = rgba(body_color); m2 = n.new('ShaderNodeMixShader'); m2.inputs[0].default_value = body; l.new(mx.outputs[0], m2.inputs[1]); l.new(d.outputs[0], m2.inputs[2]); src = m2
        l.new(src.outputs[0], out.inputs[0]); return m
    return cached(name, make)
def rrect(w, h, r, n=6):
    """rounded rectangle outline, centred, counter-clockwise"""
    P = []; r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 1), (-w / 2 + r, -h / 2 + r, 2), (w / 2 - r, -h / 2 + r, 3)): P += [(cx + r * math.cos((a0 + k / n) * math.pi / 2), cy + r * math.sin((a0 + k / n) * math.pi / 2)) for k in range(n + 1)]
    return P
def dense(P, k=26):
    """extra points along long edges, so outlines follow a curved skin instead of cutting through it"""
    per = sum(math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]) for i in range(len(P))); Q = []
    for i, a in enumerate(P):
        b = P[(i + 1) % len(P)]; n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / per * k)); Q += [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(n)]
    return Q
def patch(surf, outline, m, thick=.003, lift=.0, rings=4, edge=.0015, name='patch'):
    """surf(u, v) -> (point, normal). Lays a flat outline (in u, v) on a curved body: raised by thick, with a softened edge"""
    outline = dense(outline, 16); cu = sum(p[0] for p in outline) / len(outline); cv = sum(p[1] for p in outline) / len(outline); n = len(outline); R = []
    def ring(k, h):
        o = []
        for u, v in outline: p, q = surf(cu + (u - cu) * k, cv + (v - cv) * k); o.append(Vector(p) + Vector(q) * h)
        return o
    s = 1 - edge * 14
    R = [ring(1, lift - .004), ring(1, lift + thick - edge), ring((1 + s) / 2, lift + thick - edge * .25), ring(s, lift + thick)] + [ring(s * (1 - k / rings), lift + thick) for k in range(1, rings)]
    V = [p for r in R for p in r]; p, q = surf(cu, cv); V.append(Vector(p) + Vector(q) * (lift + thick)); F = []
    for i in range(len(R) - 1): F += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    b = (len(R) - 1) * n; F += [(b + k, b + (k + 1) % n, len(V) - 1) for k in range(n)]; return mesh(name, V, F, m, 60)
def outline_tube(surf, outline, rad, m, lift=0., name='seam'):
    pts = []
    for u, v in dense(outline, 40): p, q = surf(u, v); pts.append(Vector(p) + Vector(q) * lift)
    return tube(pts, rad, m, cyclic=True, seg=6, smooth_path=False, name=name)
def merge(items, name='merged'):
    """items = [(object, matrix)]. Fast numpy join of many instances of a few evaluated meshes; keeps materials, smooth flags, sharp edges and the first UV map"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cache = {}; mats = []; VV, LV, LS, LT, MI, SM, EV, NO, UV = [], [], [], [], [], [], [], [], []; nv = nl = 0
    for o, M in items:
        if o.name not in cache:
            e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); lv = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', lv); P = len(me.polygons); ls = np.empty(P, 'i'); lt = np.empty(P, 'i'); mi = np.empty(P, 'i'); sm = np.empty(P, '?'); me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('use_smooth', sm)
            ev = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', ev); es = np.empty(len(me.edges), '?'); me.edges.foreach_get('use_edge_sharp', es); uv = np.zeros(len(me.loops) * 2, 'f'); no = np.empty(len(me.loops) * 3, 'f'); me.corner_normals.foreach_get('vector', no)
            if me.uv_layers: me.uv_layers[0].data.foreach_get('uv', uv)
            idx = []
            for mt in me.materials:
                if mt not in mats: mats.append(mt)
                idx.append(mats.index(mt))
            mi = np.array(idx or [0])[np.minimum(mi, max(0, len(idx) - 1))]; cache[o.name] = (a.reshape(-1, 3).copy(), lv, ls, lt, mi, sm, ev.reshape(-1, 2), es, uv, no.reshape(-1, 3))
        a, lv, ls, lt, mi, sm, ev, es, uv, no = cache[o.name]; A = np.array(M); no = no @ np.linalg.inv(A[:3, :3]); W = a @ A[:3, :3].T + A[:3, 3]; flip = np.linalg.det(A[:3, :3]) < 0
        if flip:   # mirrored copies: turn every face around so normals stay outside
            lv = lv.copy(); uv = uv.reshape(-1, 2).copy(); no = no.copy()
            for s, t in zip(ls, lt): lv[s:s + t] = lv[s:s + t][::-1]; uv[s:s + t] = uv[s:s + t][::-1]; no[s:s + t] = no[s:s + t][::-1]
            uv = uv.ravel()
        VV.append(W); LV.append(lv + nv); LS.append(ls + nl); LT.append(lt); MI.append(mi); SM.append(sm); EV.append((ev + nv)[es]); UV.append(uv); NO.append(no); nv += len(a); nl += len(lv)
    me = bpy.data.meshes.new(name); V = np.concatenate(VV); L = np.concatenate(LV); S = np.concatenate(LS); T = np.concatenate(LT); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel().astype('f')); me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype('i')); me.polygons.add(len(S)); me.polygons.foreach_set('loop_start', S.astype('i')); me.polygons.foreach_set('material_index', np.concatenate(MI).astype('i')); me.polygons.foreach_set('use_smooth', np.concatenate(SM)); u = me.uv_layers.new(name='UVMap'); me.update(calc_edges=True); u.data.foreach_set('uv', np.concatenate(UV))
    sharp = {tuple(sorted(map(int, e))) for e in np.concatenate(EV)}
    if sharp:
        ev = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', ev); ev = np.sort(ev.reshape(-1, 2), 1); me.edges.foreach_set('use_edge_sharp', np.array([(int(a), int(b)) in sharp for a, b in ev]))
    for mt in mats: me.materials.append(mt)
    N = np.concatenate(NO); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); me.normals_split_custom_set(N.tolist()); me.update(); return link(bpy.data.objects.new(name, me))
def TRS(loc=(0, 0, 0), rot=(0, 0, 0), sc=1.):
    return Matrix.LocRotScale(Vector(loc), Euler(rot), Vector((sc,) * 3 if isinstance(sc, (int, float)) else sc))
def join(objs, name='part'):
    """bake() without the slow python loop: apply modifiers, join, retire the sources"""
    bpy.context.view_layer.update(); o = merge([(q, q.matrix_world) for q in objs], name); [retire(q) for q in objs]; return o
def spline(P, n):
    """Catmull-Rom through points, n samples, evenly spaced by arc length"""
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; S = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(24): t = k / 24; S.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    S.append(P[-1]); D = [0]
    for a, b in zip(S, S[1:]): D.append(D[-1] + (b - a).length)
    out = []; j = 0
    for i in range(n):
        s = D[-1] * i / (n - 1)
        while j < len(D) - 2 and D[j + 1] < s: j += 1
        out.append(S[j].lerp(S[j + 1], min(1, (s - D[j]) / max(1e-9, D[j + 1] - D[j]))))
    return out
def arc_block(r0, r1, a0, a1, h, m, z=0., r=.006, n=40, name='arc'):
    """a slice of a ring, extruded upward"""
    P = [(r1 * math.cos(a0 + (a1 - a0) * i / n), r1 * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)] + [(r0 * math.cos(a1 + (a0 - a1) * i / n), r0 * math.sin(a1 + (a0 - a1) * i / n)) for i in range(n + 1)]
    return prism(P, h, m, (0, 0, z), r=r, seg=2, name=name)

# ---------- small plants, only for the garden inside Jewel and the planters on the plinth
def leaf_card(m, w=.42, name='leafcard'):
    return mesh(name, [(0, 0, 0), (-w, .45, .10), (0, .42, 0), (w, .45, .10), (0, 1, -.06)], [(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)], m, 0)
def bush(r, m, seed, n=110, squash=.8, leaf=.42, core=2):
    q = random.Random(seed); c = blob(r * .84, m, seed=seed, sub=core, rough=.10, squash=(1, 1, squash)); lf = leaf_card(m); I = [(c, Matrix())]
    for i in range(n):
        z = q.uniform(-.35, 1); a = q.uniform(0, TAU); s = math.sqrt(1 - z * z); N = Vector((s * math.cos(a), s * math.sin(a), z)); d = (N * .7 + Vector((q.uniform(-.8, .8), q.uniform(-.8, .8), q.uniform(-.1, .7)))).to_track_quat('Y', 'Z').to_euler(); I.append((lf, TRS((N.x * r * .8, N.y * r * .8, N.z * r * .8 * squash), d, r * leaf * q.uniform(.8, 1.2))))
    o = merge(I, 'bush'); retire(c); retire(lf); return o
def tree(h, r, mleaf, mtrunk, seed, pads=4, leaves=70):
    q = random.Random(seed); I = []; t = tube([(0, 0, 0), (q.uniform(-.1, .1) * h, 0, h * .4), (0, q.uniform(-.1, .1) * h, h * .8)], h * .045, mtrunk, seg=6); I.append((t, Matrix())); B = [bush(r * .62, mleaf, seed * 9 + i, leaves, .72, .5, 1) for i in range(2)]
    I.append((B[0], TRS((0, 0, h * .92), (0, 0, 0), 1.05)))
    for i in range(pads): a = i / pads * TAU + q.random(); I.append((B[i % 2], TRS((r * .55 * math.cos(a), r * .55 * math.sin(a), h * q.uniform(.68, .86)), (0, 0, a * 3), q.uniform(.75, .95))))
    o = merge(I, 'tree'); [retire(x) for x in B + [t]]; return o
def palm(h, r, mleaf, mtrunk, seed, fronds=10):
    q = random.Random(seed); lean = q.uniform(-.12, .12) * h; t = tube([(0, 0, 0), (lean * .3, 0, h * .5), (lean, 0, h)], h * .035, mtrunk, seg=6); I = [(t, Matrix())]; V, F = [], []
    for k in range(9):       # one arching frond, folded along the rib
        s = k / 8; x = r * s; z = r * (.42 * math.sin(s * 2.5) - .55 * s * s); w = r * .17 * math.sin(math.pi * (.08 + .92 * s)) ** .6 * (1.0 if k % 2 else .62) + r * .004; V += [(x, -w, z - w * .5), (x, 0, z), (x, w, z - w * .5)]
        if k: b = 3 * k; F += [(b - 3, b - 2, b + 1, b), (b - 2, b - 1, b + 2, b + 1)]
    f = mesh('frond', V, F, mleaf, 0)
    for i in range(fronds): I.append((f, TRS((lean, 0, h), (q.uniform(-.2, .2), q.uniform(-.45, .30), i / fronds * TAU + q.uniform(-.2, .2)), q.uniform(.85, 1.1))))
    o = merge(I, 'palm'); retire(t); retire(f); return o
