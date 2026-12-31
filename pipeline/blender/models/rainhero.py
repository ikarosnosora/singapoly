"""The old rain trees of Singapore (Samanea saman), three of them, big enough to stand right in front of the lens.
Objects: rainhero-a (the classic umbrella), rainhero-b (leans out over a road, towards +x), rainhero-c (younger), rainhero-a-far (the first one again, light, for views from above). Origin at the foot, ground at z 0.

What makes it our tree (refs/claude/raintree; HT 2003-107 and the one above the steps at Fort Canning are the closest to what is built here):
  1 a crown two to two and a half times as wide as the tree is high   2 a trunk no thicker than a twelfth of the height that divides low
  3 dark limbs that kink at every fork and fork again and again, so the whole underside is ribs   4 leaves only on the outside, in thin stepped clouds, each cloud on its own little umbrella of twigs, sky between them
  5 bird's-nest ferns with their brown skirts, staghorns and creepers on the big limbs

How it grows: first the clouds are laid out (crown), then the wood is grown backwards from them: a branch carries a set of clouds, walks towards the middle of its set, and divides as soon as the two halves of the set lie far enough apart (wood).
Thickness follows from what a branch has to carry (pipe model). Leaves hang on the ends. Shade of every vertex is stored in the UV map: u = place on the colour ramp, v = moss (bark only)."""
import sys, numpy as np, kit
from kit import *
import plants
from plants import Plant, ramped, spline, unit, polar, UP, STOPS

TREES = dict(
    a=dict(seed=13, twist=11, high=1.50, wide=3.40, trunk=.069, fork=.185, pads=52, low=15, rim=.86, lean=(.03, .02), sprays=1235, size=(.300, .205), ferns=11, stag=5),
    b=dict(seed=14, twist=28, high=1.30, wide=2.80, trunk=.064, fork=.235, pads=42, low=12, rim=.74, lean=(.17, -.02), sprays=1180, size=(.285, .195), ferns=8, stag=4, out=(.52, 0.)),
    c=dict(seed=27, twist=0, dome=1.45, high=1.05, wide=2.03, trunk=.041, fork=.215, pads=38, low=6, rim=.58, lean=(-.03, .015), sprays=800, size=(.205, .150), ferns=3, stag=1))
nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
V3 = lambda v: Vector([float(x) for x in v])

# ---------- the crown: thin clouds in steps, like shingles on a shallow dome, and a second, lower storey under the outer half
def crown(t, r):
    R = t['wide'] / 2; top = t['high'] - .035; cx, cy = t.get('out', (0, 0)); ph = r.uniform(0, 6.28, 3); pads = []; best = []
    edge = lambda a: 1 + .055 * np.sin(2 * a + ph[0]) + .045 * np.sin(3 * a + ph[1]) + .03 * np.sin(5 * a + ph[2])
    big, small = t['size']; n = t['pads']; have = []
    for i in range(n):                       # best of many: every new cloud goes where there is most room
        c = r.random((160, 2)); q, a = np.sqrt(c[:, 0]), c[:, 1] * TAU; xy = np.stack([q * np.cos(a), q * np.sin(a)], 1)
        if have: k = np.argmax(np.min(np.linalg.norm(xy[:, None] - np.array(have)[None], axis=2), axis=1) + .10 * q)
        else: k = np.argmin(q)
        have.append(xy[k])
    for i, (x, y) in enumerate(have):
        q = math.hypot(x, y); a = math.atan2(y, x); s = (big + (small - big) * q ** 1.5) * r.uniform(.84, 1.18); rr = (R - s * .80) * q * edge(a); z = t['rim'] + (top - t['rim']) * (1 - q ** t.get('dome', 2.1)) ** .82 - .02 - (.055 if i % 3 == 1 else 0) * (.6 + .6 * q) + r.uniform(-.02, .02); pads.append([rr * math.cos(a) + cx, rr * math.sin(a) + cy, z, s, q, a, 0])
    for i in range(t['low']):                # the lower storey: smaller clouds on the ends of the long low limbs, the flat underside of the umbrella
        a = i / t['low'] * TAU + r.uniform(-.16, .16) + ph[0]; q = r.uniform(.50, .88); s = small * r.uniform(.72, 1.05); rr = (R - s) * q * edge(a); pads.append([rr * math.cos(a) + cx, rr * math.sin(a) + cy, t['rim'] - .10 + r.uniform(-.035, .055) + .16 * (.88 - q), s, q, a, 1])
    P = np.array(pads); hi = P[:, 2].max(); P[:, 2] += top - hi - .02
    ex = (P[:, 0] + P[:, 3]).max(), (P[:, 0] - P[:, 3]).min(), (P[:, 1] + P[:, 3]).max(), (P[:, 1] - P[:, 3]).min(); P[:, 0] *= (t['wide'] - .11) / (ex[0] - ex[1]); P[:, 1] *= (t['wide'] * .97 - .11) / (ex[2] - ex[3])
    return P
def tips(t, P, r):
    """the ends of the twigs in every cloud: a shallow cap with a frayed outline"""
    n = np.maximum(6, np.round(t['sprays'] * P[:, 3] ** 2 / (P[:, 3] ** 2).sum())).astype(int); out = []
    for (x, y, z, s, q, a, lo), m in zip(P, n):
        u = np.sqrt((np.arange(m) + .5) / m) * r.uniform(.93, 1.07, m); b = np.arange(m) * 2.39996 + r.uniform(-.25, .25, m) + a; f = r.uniform(0, 6.28, 2); w = 1 + .16 * np.sin(2 * b + f[0]) + .11 * np.sin(3 * b + f[1])
        h = s * (.36 if not lo else .24); X = np.stack([x + s * u * w * np.cos(b), y + s * u * w * np.sin(b), z + h * (.30 - 1.05 * u ** 2.2) + r.uniform(-.11, .11, m) * s * .8], 1); out.append(X)
    return out

# ---------- the wood
def wood(t, P, T, r):
    """returns points, parents, weights. Grown from the foot up; every branch knows which clouds it has to reach"""
    H = t['high']; k = H / 1.5; N, par = [], []
    def add(p, i): N.append(np.array(p, float)); par.append(i); return len(N) - 1
    lx, ly = t['lean']; f = t['fork']; C = spline([(0, 0, 0), (lx * .30, ly * .3 + .006, f * .33), (lx * .72, ly * .7 - .004, f * .70), (lx, ly, f)], 9); i = -1
    for p in C: i = add(p, i)
    def cut(p, Q, W):
        """two halves of a set as seen from p: along its longest side, at the widest gap somewhere near the middle"""
        D = nrm(Q - p); D = np.where((np.linalg.norm(Q - p, axis=1) < .02)[:, None], Q - p, D); X = (D - D.mean(0)) if np.ptp(D, axis=0).max() > .1 else Q - Q.mean(0); ax = np.linalg.svd(X, full_matrices=False)[2][0]; o = np.argsort(X @ ax); s = (X @ ax)[o]; w = np.cumsum(W[o]) / W.sum(); g = s[1:] - s[:-1]; ok = (w[:-1] > .24) & (w[:-1] < .76)
        if not ok.any(): ok = np.abs(w[:-1] - .5) == np.abs(w[:-1] - .5).min()
        j = int(np.argmax(np.where(ok, g + 1e-6, -1))) + 1; return o[:j], o[j:]
    def walk(i, d, Q, W, way, twig, leafs):
        """i = node to start from, d = direction, Q, W = targets and what each weighs, way = length walked since the trunk"""
        p0 = N[i]; w = W.sum(); one = len(Q) == 1; big = min(1, (w / t['sprays']) ** .5); st = (.012 + .030 * big ** .7) * (1 if not twig else .9) * k; lam = (.035 + .075 * big) * k; ph = r.uniform(0, 6.28, 4); amp = (.42 + .18 * big) if not twig else .30; wl = (.050 + .055 * big) * k; run = 0.; e1 = nrm(np.cross(d, [.3, .2, 1.])); e2 = np.cross(d, e1)
        if not one: A, B = cut(p0, Q, W); ca, cb = np.average(Q[A], 0, W[A]), np.average(Q[B], 0, W[B])
        c = np.average(Q, 0, W); reach = np.linalg.norm(c - p0) + 1e-6; wide = math.radians(62 if twig else 42 + 16 * (1 - big)); least = (.05 + .13 * big) * min(1, .12 + way / (.42 * k)) * k if not twig else .014
        for _ in range(400):
            p = N[i]; left = np.linalg.norm(c - p)
            if one and (left < st * 1.35 or (left < st * 3.5 and d @ nrm(c - p) < .5)): return leafs(add(c, i), d)
            if not one:
                a, b = nrm(ca - p), nrm(cb - p)
                if (run > least and math.acos(np.clip(a @ b, -1, 1)) > wide) or (run > least * .4 and min(d @ a, d @ b) < .35) or left < max(st * 1.2, reach * .12): break
            want = nrm(c - p); fade = min(1, left / (reach * .35)); want = want + (e1 * math.sin(run / wl + ph[0]) + e2 * math.sin(run / wl * .8 + ph[1])) * amp * fade * min(1, run / .03) + np.array([0, 0, 1.]) * (.75 * math.exp(-way / (.30 * k)) * min(1, .12 + max(0, c[2] - p[2]) / (.32 * k)) if not twig else 0) * fade
            q = 1 - math.exp(-st / lam); q = max(q, .55 * (1 - fade)) if one else q; q = max(q, .55) if d @ nrm(want) < .25 else q; d = nrm(d * (1 - q) + nrm(want) * q); s_ = min(st, left); i = add(p + d * s_, i); run += s_; way += s_
        a, b = nrm(ca - N[i]), nrm(cb - N[i])
        for S, e in ((A, a), (B, b)): sh = W[S].sum() / w; m = .30 + .55 * (1 - sh); walk(i, nrm(d * (1 - m) + e * m), Q[S], W[S], way, twig, leafs)
    ends = []; hub = P[:, :3].copy(); foot = N[i]; back = nrm((foot + [0, 0, .25]) - hub); hub[:, 2] -= P[:, 3] * np.where(P[:, 6] > 0, .20, .42); hub[:, :2] += back[:, :2] * P[:, 3:4] * .30; ws = np.array([len(x) for x in T], float)
    def arrive(j, d): m = int(np.argmin(np.linalg.norm(hub - N[j], axis=1))); walk(j, d, T[m], np.ones(len(T[m])), 9., True, lambda e, d2: ends.append((e, m, d2)))
    walk(i, nrm(N[i] - N[i - 1]), hub, ws, 0., False, arrive)
    N, par = np.array(N), np.array(par); W = np.zeros(len(N)); W[[e[0] for e in ends]] = 1
    for j in range(len(N) - 1, 0, -1): W[par[j]] += W[j]
    return N, par, W, ends
def relax(N, par, n=5, k=.42, base=9):
    """pulls every point a little towards its neighbours along the wood: a coil opens into a bend, a kink stays a kink. The trunk and the ends stay where they are"""
    N = N.copy(); m = len(N); c = np.bincount(par[1:], minlength=m); fix = (c == 0) | (np.arange(m) <= base)
    for _ in range(n): S = N[np.maximum(par, 0)].copy(); np.add.at(S, par[1:], N[1:]); N = np.where(fix[:, None], N, N + k * (S / (c + 1)[:, None] - N))
    return N
def radii(t, par, W):
    e = 1.98; tip = t['trunk'] * .92 / t['sprays'] ** (1 / e); return np.maximum(tip * W ** (1 / e), .0016)
def paths(N, par, R, W):
    """the wood as a few long strands: at every fork the thicker branch goes on, the thinner one begins there"""
    kids = [[] for _ in N]
    for j, p in enumerate(par):
        if p >= 0: kids[p].append(j)
    out, todo = [], [(0, -1)]
    while todo:
        j, src = todo.pop(); S = [j]
        while kids[j]:
            K = sorted(kids[j], key=lambda q: -W[q]); todo += [(q, j) for q in K[1:]]; j = K[0]; S.append(j)
        pre = [] if src < 0 else [src]; out.append((pre, S))
    return out

# ---------- bark: plates with long cracks that follow every limb, moss where the weather comes from
STOPS['bark-old'] = ['#2A231E', '#443A33', '#62564B', '#80736A', '#A0958A']
WEATHER = Vector((.80, -.42, .10)).normalized()
def bark():
    """like plants.ramped('bark'), plus: the point attribute 'grain' (place across and along the limb, so the cracks run along it) and v of the UV map = moss"""
    m = mat('plant-bark', '#62564Bold', rough=.88, spec=.20, ao=.62, ao_dist=.10, var=.05)
    if m.get('ramped'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; to = [q.to_socket for q in next(q for q in n if q.type == 'RGB').outputs[0].links]; b = next(q for q in n if q.type == 'BSDF_PRINCIPLED')
    def N(t, **k):
        q = n.new('ShaderNode' + t)
        for a, v in k.items(): setattr(q, a, v)
        return q
    def M(op, *v, clamp=False):
        q = N('Math', operation=op, use_clamp=clamp)
        for i, x in enumerate(v): l.new(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', x)
        return q.outputs[0]
    def tex(kind, scale, vec, detail=2, **k):
        q = N('Tex' + kind, **k); q.inputs['Scale'].default_value = scale; l.new(vec, q.inputs['Vector'])
        if kind == 'Noise': q.inputs['Detail'].default_value = detail
        return q
    def step(x, lo, hi): q = N('MapRange', interpolation_type='SMOOTHSTEP'); q.inputs[1].default_value = lo; q.inputs[2].default_value = hi; l.new(x, q.inputs[0]); return q.outputs[0]
    def ramp(x, stops):
        q = N('ValToRGB'); e = q.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (at_, _) in enumerate(stops): e[i].position = at_
        for i, (_, c) in enumerate(stops): e[i].color = rgba(c)
        l.new(x, q.inputs[0]); return q.outputs[0]
    uv = N('UVMap'); sp = N('SeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0]); g = N('Attribute', attribute_name='grain').outputs['Vector']; here = N('TexCoord').outputs['Object']
    sc = N('VectorMath', operation='SCALE'); sc.inputs['Scale'].default_value = .020; l.new(tex('Noise', 26, g).outputs['Color'], sc.inputs[0]); wob = N('VectorMath', operation='ADD'); l.new(g, wob.inputs[0]); l.new(sc.outputs[0], wob.inputs[1]); wob = wob.outputs[0]
    crack = step(tex('Voronoi', 92, wob, feature='DISTANCE_TO_EDGE').outputs['Distance'], 0, .15); fine = tex('Noise', 190, wob, 4).outputs[0]
    wood_ = ramp(M('ADD', sp.outputs[0], M('ADD', M('MULTIPLY_ADD', crack, .19, -.14), M('MULTIPLY_ADD', fine, .46, -.23)), clamp=True), [(i / 4, c) for i, c in enumerate(STOPS['bark-old'])])
    moss = M('MULTIPLY', step(M('ADD', sp.outputs[1], M('MULTIPLY_ADD', tex('Noise', 46, here, 5).outputs[0], 1.5, -.75)), .40, .78), .84); tuft = tex('Noise', 260, here).outputs[0]
    x = N('Mix', data_type='RGBA'); s = [q for q in x.inputs if q.enabled]; l.new(moss, s[0]); l.new(wood_, s[1]); l.new(ramp(tuft, [(.30, '#262F18'), (.72, '#66783A')]), s[2]); out = next(q for q in x.outputs if q.enabled); [l.new(out, q) for q in to]
    h = M('ADD', M('MULTIPLY', crack, M('MULTIPLY_ADD', moss, -.55, 1.)), M('ADD', M('MULTIPLY', fine, .28), M('MULTIPLY', M('MULTIPLY', tuft, moss), 1.1))); bu = N('Bump'); bu.inputs['Strength'].default_value = .85; bu.inputs['Distance'].default_value = .0042; l.new(h, bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal']); m['ramped'] = 1; return m

class Tree(Plant):
    """a Plant that also remembers moss and grain for every point of the bark"""
    def __init__(s, seed): super().__init__(seed); s.moss, s.grain, s.corner = [], [], None
    def v(s, p, shade, n=None): s.moss.append(0.); s.grain.append((0., 0., 0.)); return super().v(p, shade, n)
    def branch(s, P, R, m, seg, shade, along=0., mossy=0.):
        """a tapered round branch; the frame is carried along without twisting, and every point knows where on the limb it sits"""
        ref = prev = None; N = len(P); L = along
        for j, (p, r) in enumerate(zip(P, R)):
            d = unit(P[min(j + 1, N - 1)] - P[max(j - 1, 0)]); ref = unit(d.orthogonal() if ref is None else ref - d * ref.dot(d)); b = d.cross(ref); L += (p - P[j - 1]).length if j else 0; row = []
            for i in range(seg): a = i / seg * TAU; o = ref * math.cos(a) + b * math.sin(a); k = s.v(p + o * r, shade + .10 * o.z + .10 * noise.noise(p * 17 + o)); s.grain[k] = (r * math.cos(a) + along * 3, r * math.sin(a), L * .11); s.moss[k] = mossy * max(0., .25 + .75 * o.z); row.append(k)
            if prev: [s.f(prev[i], prev[(i + 1) % seg], row[(i + 1) % seg], row[i], m=m) for i in range(seg)]
            prev = row
    def done(s, name):
        me = super().done(name); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li); me.uv_layers[0].data.foreach_set('uv', np.stack([np.array(s.S)[li], np.array(s.moss)[li]], 1).ravel()); g = np.array(s.grain, float)[li]
        if s.corner: f0, G = s.corner; l0 = me.polygons[f0].loop_start; g[l0:l0 + len(G)] = G
        me.attributes.new('grain', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', g.ravel()); return me

def soften(R, k):
    R = np.array(R, float)
    for _ in range(k): q = R.copy(); q[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4; R = q
    return R
def timber(P, t, N, par, R, W, far=False):
    """everything thicker than `thr` is melted into one skin with the trunk and the roots, the rest are clean tubes that slide out of it. Returns the thick limbs, as places to sit on"""
    r = P.r; m = P.m(bark()); T0 = t['trunk']; thr = T0 * .20; seat = []
    for k, (pre, idx) in enumerate(paths(N, par, R, W)):
        I = pre + idx; X = N[I]; q = R[I].copy()
        if pre: q[0] = q[1] * 1.02
        if k == 0: z = X[:, 2]; q = soften(np.maximum(q, np.where(np.arange(len(q)) < 10, T0 * (1 - .10 * z / t['fork']), 0)), 6); q[:10] *= 1 + .16 * np.exp(-z[:10] / (T0 * .7))
        else: q = soften(q, 3)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(X[1:] - X[:-1], axis=1))]); big = int((q > thr).sum()); fat = q[0] > thr and big > 3
        if fat: e = min(len(I), big + 1); seat.append((X[:e], q[:e], L[:e], k))
        a = max(0, big - 2) if fat and not far else 0
        if a >= len(I) - 1 or (far and q[a] < .0040): continue
        side = (lambda w: 6 if w > .02 else 4 if w > .009 else 3) if far else (lambda w: 8 if w > .0085 else 6 if w > .0052 else 4 if w > .0031 else 3); step = (lambda w: .085 if w > .008 else .11) if far else (lambda w: .028 if w > .0052 else .042 if w > .0031 else .064); keep = [a]
        for j in range(a + 1, len(I)):
            g = L[j] - L[keep[-1]]; bent = not far and j + 1 < len(I) and g > .018 and nrm(X[j] - X[keep[-1]]) @ nrm(X[j + 1] - X[j]) < .88
            if g >= step(q[j]) or bent or j == len(I) - 1: keep.append(j)
        if len(keep) > 2 and L[keep[-1]] - L[keep[-2]] < step(0) * .4: keep.pop(-2)
        rr = q[keep].copy(); rr[-1] *= .62; sd = [side(w) for w in rr[:-1]]; i = 0
        if a: rr[0] *= .6; rr[1] *= .9; sd[0] = sd[min(1, len(sd) - 1)]
        while i < len(sd):       # fewer sides as it gets thinner
            e = i
            while e < len(sd) and sd[e] == sd[i]: e += 1
            K = keep[i:e + 1]; P.branch([V3(p) for p in X[K]], rr[i:e + 1], m, sd[i], .33 + .03 * math.sin(k), L[K[0]], .5 if rr[i] > .007 and not far else 0); i = e
    if far: return seat
    skin = [(X, q) for X, q, _, _ in seat]; n = 8 if T0 > .05 else 6; foot = N[0]; up = V3(N[4] - N[0]).normalized()
    wander = []
    for i in range(n):       # roots: they leave the trunk as folds, wander over the ground half sunk, fork and dive under. No two alike, or it is a starfish
        a = i / n * TAU + r.uniform(-.34, .34); d = polar(a, 0); s = d.cross(UP) * r.uniform(-1.3, 1.3); out = T0 * r.choice((1.2, 2.0, 2.8, 3.6, 5.0)) * r.uniform(.85, 1.15); w = T0 * r.uniform(.24, .42); g = -w * .34; Q = spline([up * T0 * r.uniform(1.5, 2.8) + d * T0 * .60, d * T0 * 1.00 + UP * T0 * .66, d * T0 * 1.45 + UP * T0 * .16, d * (T0 * 1.45 + out * .40) + UP * g * .4 + s * T0 * .5, d * (T0 * 1.45 + out * .74) + UP * g * 1.7 + s * T0 * 1.3, d * (T0 * 1.4 + out) - UP * w * 1.7 + s * T0 * 1.7], 18); wander.append((np.array([tuple(p) for p in Q]), w * np.array([.50, .75, .95, 1.08, 1.14, 1.12, 1.06, 1., .94, .88, .82, .76, .70, .64, .58, .52, .46, .40, .34])))
        if out > T0 * 2.4: u = Q[10]; e = unit(Q[13] - Q[9]); e = unit(e + e.cross(UP) * r.choice((-1, 1)) * r.uniform(.6, 1.1)); h = out * r.uniform(.35, .6); Z = spline([Q[8], u, u + e * h * .5 - UP * w * .15, u + e * h - UP * w * .8], 8); wander.append((np.array([tuple(p) for p in Z]), np.linspace(w * .72, w * .30, 9)))
    skin += wander; X0, q0 = skin[0]; skin[0] = (np.vstack([[foot[0], foot[1], -.03], X0]), np.concatenate([[q0[0] * 1.04], q0])); vox = t.get('voxel', .0056); k0 = len(P.V); f0 = len(P.F); LB = []
    for X, q in skin: n_ = max(4, 2 * (len(X) - 1)); u = np.linspace(0, len(X) - 1, n_ + 1); LB.append((spline([V3(p) for p in X], n_), [float(x) + vox * .28 for x in np.interp(u, np.arange(len(X)), q)]))
    low = t['fork'] + T0 * 1.2; P.fuse(LB, m, vox, t.get('skin', 20000), lambda p, n: .45 + .16 * noise.noise(p * 13) + .10 * n.z - .10 * min(1, max(0, p.z - low) * 2.2), 5, None, floor=-.014, polish=1)
    F = []                   # where on which limb does every point of the skin sit? From that: grain and moss
    for X, q, L, k in seat + [(X[2:], q[2:] * .9, np.linspace(0, float(np.linalg.norm(X[-1] - X[2])), len(X) - 2), 700 + i) for i, (X, q) in enumerate(wander)]:
        e = None
        for j in range(len(X)): d = nrm(X[min(j + 1, len(X) - 1)] - X[max(j - 1, 0)]); e = nrm(np.cross(d, [.2, 1., .1])) if e is None else nrm(e - d * (e @ d)); F.append((*X[j], q[j], *d, *e, L[j], k))
    F = np.array(F); Vs = np.array(P.V[k0:]); near = lambda X, A: A[np.concatenate([np.argmin(np.linalg.norm(c[:, None] - A[None, :, :3], axis=2) - A[None, :, 3], axis=1) for c in np.array_split(X, max(1, len(X) // 3000))])]; f = near(Vs, F); o = Vs - f[:, :3]; d = f[:, 4:7]; al = (o * d).sum(1)
    Q = [np.array(q) - k0 for q in P.F[f0:]]; own = near(np.array([Vs[q].mean(0) for q in Q]), F)[:, 11]; li = np.concatenate(Q); own = np.repeat(own, [len(q) for q in Q]); G = np.zeros((len(li), 3))
    for k in np.unique(own): j = own == k; X = Vs[li[j]]; g = near(X, F[F[:, 11] == k]); u = X - g[:, :3]; G[j] = np.stack([(u * g[:, 7:10]).sum(1) + k * .37, (u * np.cross(g[:, 4:7], g[:, 7:10])).sum(1), (g[:, 10] + (u * g[:, 4:7]).sum(1)) * .11], 1)
    P.corner = (f0, G)
    for i, (p, u, q) in enumerate(zip(Vs, nrm(o - al[:, None] * d), f[:, 3])): z = p[2]; side = max(0., V3(u).dot(WEATHER) + .10) * max(0., 1 - max(0., z - .16) / (t['high'] * .30)); lie = max(0., u[2]) * min(1, max(0, z - low * .8) * 9) * (.95 if q > thr * 1.3 else .7); P.moss[k0 + i] = min(1., .74 * t.get('moss', 1.) * max(side, lie * .92, .62 * max(0., 1 - z / .05)) + .34 * noise.noise(V3(p) * 9) + .16 * noise.noise(V3(p) * 23))
    return seat

# ---------- leaves: a rain tree leaf is a feather of feathers; here every twig ends in a fan of feather leaves with round-ended leaflets
STOPS['rain-old'] = ['#294A28', '#477234', '#719A3E', '#A2B84D', '#CDD272']      # a little warmer than the one in plants: an old crown in the sun is olive and yellow-green, not blue-green
def leaves(P, t, N, ends, pads, far=False):
    r = P.r; keep = STOPS['rain']; STOPS['rain'] = STOPS['rain-old']; lf = P.m(ramped('rain', tag='hero', var=.10, ao=.55, ao_dist=.07)); STOPS['rain'] = keep; top, rim = pads[:, 2].max(), pads[:, 2].min(); tone = [r.uniform(-.07, .08) for _ in pads]; mid = t.get('out', (0, 0))
    for j, m, d in ends:
        x, y, z, s, q, a, low = pads[m]; p = V3(N[j]); o = (p - Vector((x, y, z))) / s; rim_ = min(1, math.hypot(o.x, o.y)); flat = unit(Vector((o.x, o.y, 0)) * 1.1 + Vector((d[0], d[1], 0)) * .8 + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), 0))); side = unit(flat.cross(UP)); soft = unit(Vector((o.x, o.y, .85 + o.z * .4)) + Vector((x - mid[0], y - mid[1], 0)) * .22)
        up = max(-1., min(1., o.z * 2.4)); sh = .345 + .185 * up + .11 * (z - rim) / (top - rim) - .05 * low + tone[m] + r.uniform(-.05, .05) + (.11 if r.random() < .12 else 0); big = r.uniform(.86, 1.12)      # one spray in eight is new growth, lighter
        for i in range((2 if low else 3) if far else 5 if low else 9): a = r.uniform(0, TAU); e = polar(a, r.uniform(-.2, .2)); c = polar(a + 1.57, r.uniform(-.5, .5)) * (.0105 if far else .0056); g = p - flat * .05 * max(0., rim_ - .55) + e * r.uniform(0, .040) - UP * r.uniform(-.002, .012); P.f(P.v(g - c, sh - .20, soft), P.v(g + c, sh - .17, soft), P.v(g + e * r.uniform(.030, .042), sh - .10, soft), m=lf)
        for w, L, T in ((r.uniform(-.2, .2), .076, ((.26, -1), (.34, 1), (.62, -1), (.70, 1), (1., 0))), (1.28 + r.uniform(-.2, .2), .058, ((.42, -1), (.50, 1), (.86, 1), (1., 0))), (-1.28 + r.uniform(-.2, .2), .058, ((.42, 1), (.50, -1), (.86, -1), (1., 0)))):       # three leaves, every one a stalk with feathers left and right
            e = flat * math.cos(w) + side * math.sin(w); e = unit(e + UP * (r.uniform(-.06, .30) - .24 * rim_ * max(0, math.cos(w)))); a_ = unit(e.cross(UP)); fc = unit(a_.cross(e) + a_ * r.uniform(-.30, .30) + Vector((o.x, o.y, 0)) * .25 * rim_); a_ = unit(e.cross(fc)); L *= big; dr = r.uniform(.10, .34); at_ = lambda x: p + e * (L * x) - UP * (dr * L * x * x); lone = r.uniform(-.045, .045)
            if not far: P.f(P.v(p - a_ * .0011, .10), P.v(p + a_ * .0011, .10), P.v(at_(.93), .22), m=lf)
            for x, u in T:
                d_ = e * (.62 if u else 1.) + a_ * u * .86 + fc * r.uniform(-.16, .16) - UP * dr * x * .7; n_ = fc + a_ * r.uniform(-.34, .34) + e * r.uniform(-.2, .2); h = sh + lone + .05 * x + r.uniform(-.04, .04); l_ = .043 * big * r.uniform(.88, 1.12)
                if far: d_ = unit(d_); c = unit(d_.cross(n_)); q_ = at_(x); P.f(P.v(q_ - c * .0125 + d_ * .006, h - .05, soft), P.v(q_ + c * .0125 + d_ * .012, h - .02, soft), P.v(q_ + d_ * l_ * 1.12, h + .06, soft), m=lf)
                else: feather(P, at_(x), d_, n_, l_, h, lf, soft, not (w < .3 and w > -.3 and x > .5))
def feather(P, p, d, n, L, shade, m, soft, plain=False, pairs=4, k=.46):
    """one feather: four pairs of leaflets sitting right on a drooping rib, and one at the end. The outer ones have blunt, oblique leaflets of two triangles; plain = pointed ones of a single triangle"""
    r = P.r; d = unit(d); a = unit(d.cross(n)); n = a.cross(d); dr = r.uniform(.08, .32); q = lambda x: p + d * (L * x) - UP * (dr * L * x * x); W = L * .215; nn = unit(n * (1 - k) + soft * k)
    for i in range(pairs):
        x = .12 + .62 * i / (pairs - 1); l = L * (.225 + .115 * math.sin(math.pi * (.12 + .80 * x))); c = q(x); f = d * W
        for s in (-1, 1):
            z = r.uniform(-.10, .20); e = unit(d * (.30 + .50 * x) + a * s + n * z - UP * dr * x) * (l * r.uniform(.90, 1.10)); h = shade + .06 * x + r.uniform(-.035, .035); v = unit(nn - a * s * (z + .16) * .55); b = n * (l * .10)
            if plain: P.f(P.v(c - f * .44, h - .06, v), P.v(c + f * .48, h - .04, v), P.v(c + e * 1.06 + f * .10 - b, h + .05, v), m=m)
            else: P.f(P.v(c - f * .34, h - .07, v), P.v(c + f * .40, h - .05, v), P.v(c + e * .90 + f * .50 - b * .7, h + .04, v), P.v(c + e - f * .22 - b, h + .06, v), m=m)
    c = q(.80); e = (d - UP * dr * 1.4) * (L * .29); b = a * W
    if plain: P.f(P.v(c - b * .42, shade, nn), P.v(c + b * .42, shade, nn), P.v(c + e, shade + .11, nn), m=m)
    else: P.f(P.v(c - b * .22, shade, nn), P.v(c + e * .9 - b * .52, shade + .09, nn), P.v(c + e + b * .34, shade + .11, nn), P.v(c + b * .30, shade, nn), m=m)

# ---------- what lives on the tree
STOPS['husk'] = ['#33251A', '#4C3826', '#6A5037', '#8A6C4B', '#A98C66']
fern_ = lambda P: P.m(ramped('fresh', tag='fern', rough=.38, spec=.5))
def nestfern(P, p, n, L):
    """bird's-nest fern: a wide shuttlecock of long glossy straps with a pale rib and wavy edges, over a ragged skirt of dead brown ones"""
    r = P.r; g = fern_(P); b = P.m(ramped('husk', tag='skirt', rough=.9)); n = unit(n); k = r.randint(18, 22); P.ball(p - n * L * .03, L * .14, .22, b, 8, 5, .8); T = (0, .20, .44, .68, .88, 1); Wd = (.32, .66, 1., .94, .52, 0)
    for i in range(15): a = i * 2.39996 + r.uniform(-.3, .3); d = polar(a, 0); s = polar(a + 1.57, 0) * r.uniform(-.28, .28); l = L * r.uniform(.26, .70); o = p + d * L * .07 - UP * L * .02; P.blade([o, o + (d + s * .3) * l * .28 - UP * l * .10, o + (d * 1.05 + s * .7) * l * .36 - UP * l * .38, o + (d * .8 + s * 1.3) * l * .38 - UP * l * .74, o + (d * .4 + s * 2.) * l * .40 - UP * l], [L * .030, L * .056, L * .062, L * .046, L * .012], d + UP * .2, .42 + r.uniform(-.30, .34), b, fold=r.uniform(-.6, .7), tip=.14)
    for i in range(k):
        q = (i + r.uniform(0, 1)) / k; a = i * 2.39996 + r.uniform(-.15, .15); d = unit(polar(a, 1.15 - 1.10 * q + r.uniform(-.12, .12)) + n * .30); s = d.cross(UP) * r.uniform(-.16, .16); l = L * r.uniform(.80, 1.12) * (1 - .10 * q); fall = .22 + .50 * q; w = L * .080 * r.uniform(.85, 1.12); w0 = r.uniform(0, 6)
        P.blade([p + d * l * x + s * l * math.sin(x * 2.6 + w0) * x - UP * l * fall * x * x for x in T], [w * h * (1 + .16 * math.sin(j * 2.4 + w0)) for j, h in enumerate(Wd)], UP - d * .3 + s * math.sin(w0), .50 - .20 * q + r.uniform(-.09, .09), g, fold=.30, tip=.09)
def staghorn(P, p, out, L):
    """staghorn fern: brown shields pressed against the limb, a loose bunch of long antlers hanging from them, forked twice, no two the same"""
    r = P.r; g = P.m(ramped('straw', tag='stag', rough=.6)); b = P.m(ramped('husk', tag='skirt', rough=.9)); out = unit(Vector((out.x, out.y, .15))); side = unit(out.cross(UP)); face = out + UP * .4
    for i in range(4): P.broad(p + out * .003 * i - UP * L * .12 + side * L * r.uniform(-.12, .12), UP + side * r.uniform(-.7, .7), out, L * r.uniform(.30, .42), L * .30, .30 + .12 * i, b if i < 3 else g, -.30, .10, .2)
    for i in range(10):
        d = unit(out * r.uniform(.5, 1.2) + side * r.uniform(-1.1, 1.1) + UP * r.uniform(-.1, .7)); l = L * r.uniform(.55, 1.25); sh = r.uniform(.08, .30); fall = r.uniform(.45, .62); X = [p + d * l * .42 * x - UP * l * fall * x ** 2. for x in (0, .35, .7, 1)]; P.blade(X, [L * .015, L * .026, L * .036, L * .044], face + side * r.uniform(-.5, .5), sh, g, tip=.05); dn = unit(X[-1] - X[-2])
        for s in (-1, 1):
            e = unit(dn + side * s * r.uniform(.22, .55)); m_ = l * r.uniform(.16, .30); Y = [X[-1] - dn * L * .008, X[-1] + e * m_ * .6 - UP * m_ * .15, X[-1] + e * m_ - UP * m_ * .4]; P.blade(Y, [L * .023, L * .021, L * .022], face, sh + .06, g, tip=.04)
            for u in (-1, 1): h = unit(Y[-1] - Y[-2] + side * u * r.uniform(.25, .6)); P.blade([Y[-1], Y[-1] + h * l * .16 - UP * l * .05], [L * .014, 0], face, sh + .10, g, tip=.05)
def guests(P, t, seat, N, pads):
    """nests in the forks and on the backs of the big limbs, staghorns on their sides, small ferns and creepers along the upper side, a few hanging strands"""
    r = P.r; C = [(V3(X[j]), float(q[j]), V3(nrm(X[j + 1] - X[j - 1]))) for X, q, _, _ in seat for j in range(1, len(X) - 1)]; T0 = t['trunk']; sm = fern_(P); H = t['high']; have = []; K = [c for c in C if c[1] > T0 * .24 and c[0].z > t['fork'] * .9]; r.shuffle(K); gap = H * .17; all_ = t['ferns'] + t['stag']
    while len(have) < all_ and gap > .02:
        for p, q, d in K:
            if len(have) >= all_: break
            if any((p - h).length < gap for h in have) or p.z > pads[:, 2].min() + H * .22: continue
            if len(have) >= t['ferns'] and p.z < t['fork'] * 1.7: continue
            have.append(p); s = unit(d.cross(UP)) * r.choice((-1, 1))
            if len(have) <= t['ferns']: n = unit(UP * .9 + s * .45 - d * .2) if abs(d.z) < .8 else unit(Vector((p.x - N[8][0], p.y - N[8][1], 0)).normalized() + UP * .4); nestfern(P, p + n * q * .75, n, H * r.uniform(.066, .098))
            else: staghorn(P, p + s * q * .95, s, H * r.uniform(.046, .062))
        gap *= .8
    F = [c for c in C if c[1] > T0 * .20 and c[0].z > t['fork'] * .7]
    def seat_(d): s = unit(d.orthogonal()) if abs(d.z) > .95 else unit(d.cross(UP)); u = unit(s.cross(d)); return s, (u if u.z > 0 else -u)
    for i in range(int(300 * t.get('green', 1.) * T0 / .064)):       # tufts of small ferns along the backs of the limbs; after rain they stand up like hair
        p, q, d = r.choice(F); s, u = seat_(d); b = r.gauss(0, .55); o = u * math.cos(b) + s * math.sin(b); g = p + d * r.uniform(-.02, .02) + o * q * .96; l = H * r.uniform(.009, .021)
        for j in range(r.randint(4, 7)): e = unit(o * .9 + d * r.uniform(-.9, .9) + s * r.uniform(-.9, .9)); P.kite(g, e, unit(e.cross(s) + o * .4), l * r.uniform(.7, 1.15), l * .27, .34 + r.uniform(-.12, .22), sm)
    for X, q, _, _ in r.sample(seat, min(len(seat), int(4 * t.get('green', 1.)) + 1)) + [seat[0]]:       # creepers: they climb along a limb, leaf by leaf, flat on the bark
        a = r.uniform(-.6, .6); L = 0.
        for j in range(3 if X is seat[0][0] else 1, len(X) - 1):
            p, p2 = V3(X[j]), V3(X[j + 1]); d = unit(p2 - p); s, u = seat_(d); W_ = unit(WEATHER - d * WEATHER.dot(d)) if abs(d.z) > .6 else u
            for h in range(max(1, int((p2 - p).length / .0085))): b = a + .5 * math.sin(L * 9) + r.uniform(-.35, .35); L += .0085; o = unit(W_ * math.cos(b) + d.cross(W_) * math.sin(b)); P.oval(p.lerp(p2, r.random()) + o * (float(q[j]) * 1.02 + .002), d * r.uniform(-.3, 1.) + d.cross(o) * r.choice((-1, 1)) - UP * .25, o + d * r.uniform(-.25, .25), H * r.uniform(.0085, .0130), H * .0085, .36 + r.uniform(-.14, .18), sm, sharp=2)
    for i in range(int(8 * t.get('green', 1.))):       # a few hanging strands
        p, q, d = r.choice(K); L = H * r.uniform(.07, .20); x = p - UP * q * .8; a = r.uniform(0, 6); at_ = lambda u: x + Vector((math.cos(a) * .010 * math.sin(u * 5), math.sin(a) * .012 * math.sin(u * 4), -L * u))
        if p.z - L < .1: continue
        P.branch([at_(u) for u in (0, .25, .5, .75, 1)], [.0016, .0014, .0012, .001, .0006], P.m(bark()), 3, .4)
        for j in range(int(L / .0085)): P.oval(at_(r.random()), polar(r.uniform(0, 6.28), -.7), polar(r.uniform(0, 6.28), .5), .011, .0068, .38 + r.uniform(-.14, .16), sm, sharp=2)
def powder(P, t, N, ends, pads, n, far=False):
    """pink powder puffs standing just above the leaves, in twos and threes: white at the heart, pink at the tips. Only some clouds are in flower"""
    r = P.r; fl = P.m(ramped('magenta', 'petal', tag='puff')); some = set(r.sample(range(len(pads)), max(3, len(pads) * 2 // 5))); E = [(j, m) for j, m, d in ends if m in some and not pads[m][6] and N[j][2] > pads[m][2] - pads[m][3] * .10]; r.shuffle(E)
    for j, m in E[:n]:
        for _ in range(1 if far else r.choice((1, 2, 2, 3))):
            c = V3(N[j]) + Vector((r.uniform(-.022, .022), r.uniform(-.022, .022), r.uniform(.009, .017))); ax = unit(UP + Vector((r.uniform(-.5, .5), r.uniform(-.5, .5), 0))); R = r.uniform(.0105, .0138); x = unit(ax.orthogonal()); y = ax.cross(x)
            if far: P.kite(c - x * .011, x, ax, .024, .022, .70, fl, UP, .8); continue
            for i in range(26): q = (i + .5) / 26; a = i * 2.39996; e = unit(ax * (1.05 - .95 * q) + (x * math.cos(a) + y * math.sin(a)) * math.sqrt(q)); w = unit(e.cross(ax if q > .15 else x)) * R * .085; l = R * r.uniform(.85, 1.12); P.f(P.v(c, .99, e), P.v(c + e * l + w, .58 + r.uniform(-.14, .14), e), P.v(c + e * l * 1.05 - w, .58 + r.uniform(-.14, .14), e), m=fl)

_SK = {}
def skeleton(id):
    if id not in _SK: t = TREES[id]; r = np.random.default_rng(t['seed']); P = crown(t, r); T = tips(t, P, r); N, *w = wood(t, P, T, np.random.default_rng((t['seed'], t['twist']))); _SK[id] = (P, relax(N, w[0]), *w)
    return _SK[id]
def grow(id, far=False):
    t = TREES[id]; pads, N, par, W, ends = skeleton(id); P = Tree(t['seed']); c = lambda: sum(len(f) - 2 for f in P.F); a = [0]; seat = timber(P, t, N, par, radii(t, par, W), W, far); a.append(c()); leaves(P, t, N, ends, pads, far); a.append(c()); far or guests(P, t, seat, N, pads); a.append(c()); powder(P, t, N, ends, pads, t.get('puffs', 60), far); a.append(c())
    nm = f'rainhero-{id}' + '-far' * far; me = P.done(nm); z = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', z); z = z.reshape(-1, 3); w = [y - x for x, y in zip(a, a[1:])]; print(f'{nm}: {a[-1]} triangles (wood {w[0]}, leaves {w[1]}, ferns {w[2]}, flowers {w[3]}), {np.ptp(z[:, 0]):.2f} x {np.ptp(z[:, 1]):.2f} wide, {z[:, 2].max():.2f} high', flush=True); return link(bpy.data.objects.new(nm, me))

# ---------- review. kit.review looks at a model from outside, through one lens, with everything in the picture; a tree has to be seen from below too
A = (('a', 0, 0),)
SHOTS = dict(   # name = (who stands where, camera, target, lens)
    eye=(A, (0, -7.2, .30), (0, 0, .74), 62), under=(A, (1.18, 1.22, .16), (.05, -.12, .98), 24), above=(A, (-4.2, -5.6, 4.3), (0, 0, .72), 62), top=(A, (0, -.9, 9.6), (0, 0, .7), 70), bark=(A, (.58, -1.18, .46), (.01, 0, .37), 50),
    beside=((('a', -.78, 0), ('old', 1.72, -.35)), (.10, -9.6, .60), (.10, 0, .70), 62), leaf=(A, (-.9, -3.0, 1.95), (-.25, -.75, 1.18), 85), bside=((('b', 0, 0),), (.4, -6.6, .30), (.45, 0, .64), 62), cside=((('c', 0, 0),), (0, -5.4, .25), (0, 0, .52), 62), far=((('a', -1.8, 0), ('far', 1.8, 0)), (0, -9.4, 7.8), (0, 0, .6), 62),
    old=((('old', 0, 0),), (0, -3.0, .30), (0, 0, .42), 62))      # old = the present tree filling the same frame, only to compare render times
ENV = lambda k, d: [x for x in os.environ.get(k, d).split(',') if x]      # RH_SHOTS=eye,under RH_TREES=a RH_SPP=32 RH_RES=960,720 while working on one tree
_only = ENV('RH_SHOTS', '') or list(SHOTS)[:-1]; REVIEW = dict(views=((0, 10),), close=[(0, 10, 1, (.5, .5, .5))] * (len(_only) - 1), night=False, res=tuple(map(int, ENV('RH_RES', '1200,900'))), samples=int(ENV('RH_SPP', '96')[0]))
def rig(cast):
    """between saving the model and the first picture: a round lawn, the old tree for comparison, light through the leaves as in the film (fx/skin), and our own camera for every picture"""
    stage, shoot, names = kit.studio, kit.shot, list(_only)
    def studio(*a, **k):
        kit.studio = stage; stage(2.2); cast['lawn'] = lathe([(0, -.02), (2.6, -.02), (2.6, .003), (0, .003)], mat('ground', '#8FA868', rough=.95, spec=.1, ao=0), 96, name='lawn')
        if {'beside', 'old'} & set(names): cast['old'] = plants.raintree_near(0)
        sys.path.insert(0, os.path.join(kit.HERE, 'fx')); import skin; skin.enrich()
    def shot(path, loc=None, target=None, lens=None, res=None, samples=64, **k):
        who, loc, target, lens = SHOTS[names.pop(0)]
        for n, o in cast.items(): o.hide_render = n != 'lawn'
        for n, x, y in who: cast[n].hide_render = False; cast[n].location = (x, y, 0)
        shoot(path, loc, target, lens, res, samples)
        if not names: kit.shot = shoot
    kit.studio, kit.shot = studio, shot
def build():
    cast = {}
    for id, x in (('a', -4.7), ('b', -1.7), ('c', 1.5), ('far', 4.4)):
        if id in ENV('RH_TREES', 'a,b,c,far'): cast[id] = at(grow('a', True) if id == 'far' else grow(id), (x, 0, 0))
    if len(sys.argv) > 1 and sys.argv[1] == 'rainhero': rig(cast)
    return list(cast.values())
