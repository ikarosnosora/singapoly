"""The city pigeon, and Singapore's own pink-necked green pigeon.   ./go models/pigeon.py [quick]

make(plumage, fine) -> a bird of its own: an empty (nose toward -y, origin on the ground between the feet) with 15 parts. pose(bird, **q) puts it into a pose; every number is
a plain float, so poses can be mixed (mix) and animated. fx/birds.py does the acting.

Everything here is in centimetres of a real bird (33 from bill to tail) and multiplied by K at the end: a bird is .16 long on the board.
What makes it a pigeon (refs/claude/pigeon): a full breast and a small round head; the neck a darker, shining sleeve; white cere; the folded wing a scaled shield with two dark bars,
long dark primaries lying along the tail; tail grey with a dark end; coral feet. In flight: white-grey underwing with a dark hem, separate fingers at the tip, tail a wide fan at take-off.

The feathers are real sheets, laid like roof tiles: every row starts under the one before it. The body is a loft between a back line and a belly line; the neck has several of them
(relaxed, alert, flying, pecking) as shape keys. Wings exist twice: 'fold' is moulded to the body, 'arm' + 'hand' fly; pose(open=0 | 1) shows one of them."""
from kit import *
import numpy as np
K = .16 / 33
PLUMAGE = ('bar', 'checker', 'pale', 'green', 'greenhen')
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rad = math.radians
def C(h): return np.array(lin(h))
LOOK = dict(
    bar=dict(head='#778393', neck='#5C6572', breast='#8D9BAC', belly='#B2BDCA', back='#AEBAC8', rump='#D3DAE0', cov='#B0BBC9', bar='#262A33', prim='#656A73', sec='#C4CFDB', tail='#98A3B0', band='#2B303A', under='#DDE2E6', irid=1., eye='#F0701C', bill='#363B45'),
    checker=dict(head='#5B636F', neck='#515864', breast='#727C8B', belly='#919CAD', back='#6A727E', rump='#97A5B4', cov='#4E545E', bar='#23272F', prim='#484C52', sec='#A0ABB8', tail='#6C7682', band='#22262E', under='#B9C1C9', irid=1., eye='#F27A1E', bill='#2C3037', check='#C2CCD8'),
    pale=dict(head='#BBA39B', neck='#A2827D', breast='#CDBEB8', belly='#DDD3CC', back='#E2D9D0', rump='#EFE9E2', cov='#E6DDD3', bar='#A4644A', prim='#C6B7AC', sec='#EAE2D9', tail='#DDD3CA', band='#BB9C8C', under='#F6F2EC', irid=.45, hue=.42, eye='#EE8A2C', bill='#8B746C'),
    green=dict(head='#95A8AC', neck='#CF9AAA', breast='#E58B4A', belly='#B5BD6E', back='#8BA36A', rump='#A3B26B', cov='#7F9C67', bar='#31363A', prim='#2C3136', sec='#7FA65C', tail='#9EA9A4', band='#3C4141', under='#C9D0B4', irid=0., eye='#D9527A', bill='#A9BFC0', edge='#EBD84E'),
    greenhen=dict(head='#9BAE80', neck='#9FB178', breast='#A8B76E', belly='#BEC679', back='#87A067', rump='#A0B069', cov='#7C9964', bar='#31363A', prim='#2F3439', sec='#7CA25A', tail='#97A48F', band='#414642', under='#CBD2B4', irid=0., eye='#D9527A', bill='#A9BFB4', edge='#E6D65A'))

# ---------- a net of small sheets
class Net:
    def __init__(s): s.V, s.F, s.C, s.A, s.U, s.M, s.n = [], [], [], [], [], [], 0
    def add(s, P, col, irid=0., thin=0., hue=0., gloss=0., uv=None, up=None, m=0, wrap=False):
        """P (n, a, t, 3): n sheets of a x t points. up = the side that is the upper one (n, 3); wrap = closes each sheet into a tube"""
        P = np.asarray(P, float); P = P[None] if P.ndim == 3 else P; n, a, t = P.shape[:3]; one = np.ones((n, a, t)); i = np.arange(n * a * t).reshape(n, a, t) + s.n
        if wrap: i = np.concatenate([i, i[:, :, :1]], 2)
        f = np.stack([i[:, :-1, :-1], i[:, 1:, :-1], i[:, 1:, 1:], i[:, :-1, 1:]], -1)
        if up is not None:
            q = np.cross(P[:, a // 2 + 1 if a > 2 else 1, t // 2] - P[:, a // 2, t // 2], P[:, a // 2, t // 2 + 1] - P[:, a // 2, t // 2]); w = (q * np.asarray(up)).sum(-1) < 0; f[w] = f[w][..., ::-1]
        s.V.append(P.reshape(-1, 3)); s.F.append(f.reshape(-1, 4)); s.C.append(np.concatenate([np.broadcast_to(col, (n, a, t, 3)), (one * irid)[..., None]], -1).reshape(-1, 4)); s.A.append(np.stack([one * thin, one * hue, one * gloss, one], -1).reshape(-1, 4))
        if uv is None: uv = np.stack([one * .5, one * 0], -1)
        s.U.append(uv.reshape(-1, 2)); s.M.append(np.full(f.size // 4, m)); s.n += n * a * t
    def V_(s): return np.concatenate(s.V)
def solid(name, net, keys=(), mats=None):
    """mesh with colours, and one shape key for every other version of the same net"""
    V = net.V_() * K; F = np.concatenate(net.F); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i4').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i4')); me.polygons.foreach_set('material_index', np.concatenate(net.M).astype('i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    for n, A in (('Col', net.C), ('aux', net.A)): a = me.attributes.new(n, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate(A).astype('f4').ravel())
    u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.concatenate(net.U)[F.ravel()].astype('f4').ravel())
    for m in mats or MATS(): me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    if keys:
        o.shape_key_add(name='Basis')
        for n, W in keys: k = o.shape_key_add(name=n, from_mix=False); k.slider_min, k.slider_max = -10, 10; k.data.foreach_set('co', (W * K).astype('f4').ravel())
    return me
def vane(L, W, na=6, nt=5, tip=1., lead=1., cam=.12, rag=0., seed=0):
    """n feathers lying flat: along (0 = root), across (+ = leading vane), height of the camber; and a 0..1 along, t -1..1 across. W = half the width"""
    L, W = np.broadcast_arrays(np.atleast_1d(np.asarray(L, float)), np.atleast_1d(np.asarray(W, float))); L, W = L[:, None, None], W[:, None, None]; n = len(L); u = np.linspace(0, 1, na)[None, :, None]; a = 1 - (1 - u) ** 1.35; t = np.linspace(-1, 1, nt)[None, None, :]; lead = np.broadcast_to(np.asarray(lead, float).reshape(-1, 1, 1), (n, 1, 1)); tip = np.broadcast_to(np.asarray(tip, float).reshape(-1, 1, 1), (n, 1, 1))
    r = np.clip(1.25 * tip * W / L, .04, .92); x = np.clip((a - 1 + r) / r, 0, 1); w = W * np.clip(.32 + a / .25, 0, 1) * np.sqrt(1 - .80 * x * x)
    if rag: q = np.random.default_rng(seed).uniform(-1, 1, (n, na, 2)); q[:, -1] = 0; w = w * (1 + rag * np.where(t < 0, q[..., :1], q[..., 1:]))
    s = L * a - .42 * W * t * t * x * x; return s, t * w * np.where(t > 0, lead, 1.), -cam * W * t * t, a + 0 * s, t + 0 * s
def fuv(a, t, L): return np.stack([t * .5 + .5, a * np.asarray(L, float).reshape(-1, 1, 1)], -1)
def tone(c, n, seed, k=.07):
    """every feather a little different"""
    r = np.random.default_rng(seed); return c * (1 + k * r.uniform(-1, 1, (n, 1, 1, 1))) * (1 + .25 * k * r.uniform(-1, 1, (n, 1, 1, 3)))
mixc = lambda a, b, k: a + (b - a) * np.asarray(k)[..., None]

# ---------- body and head: lofts between an upper and a lower line. (forward, up) of both, half width
TRUNK = [((-10.4, .30), (-10.4, -.45), .8), ((-9., .95), (-9., -1.35), 1.7), ((-7., 1.95), (-7., -2.55), 2.75), ((-4.5, 2.95), (-4.5, -3.7), 3.75), ((-1.5, 3.55), (-1.3, -4.55), 4.45), ((1.4, 3.75), (1.7, -4.95), 4.65)]
def neck(turns, stretch=1., slim=1., foot=(6.4, .4), first=.55, row6=((3.5, 3.8), (4.6, -4.7), 4.5)):
    """rows from the shoulders to the head along a bent line; turns = direction of its five pieces, degrees up from the axis of the trunk. -> rows, the point the head turns about"""
    c = np.array(foot); A = [turns[0] * first] + [(a + b) / 2 for a, b in zip(turns, turns[1:])] + [turns[-1]]; out = [row6]; E, W = (4.15, 3.5, 2.8, 2.25, 1.9, 1.76), (4.05, 3.35, 2.6, 2.05, 1.72, 1.56); th = [1, 1 - (1 - slim) * .4, slim, slim, slim, 1 - (1 - slim) * .3]
    for i in range(6):
        q = np.array([math.sin(math.radians(A[i])), -math.cos(math.radians(A[i]))]); out.append((tuple(c - q * E[i] * th[i]), tuple(c + q * E[i] * th[i]), W[i] * th[i]))
        d = np.array([math.cos(math.radians(turns[min(i, 4)])), math.sin(math.radians(turns[min(i, 4)]))]); c = c + d * (1.9 * stretch if i < 5 else .12)
    out.append((tuple(c + d * .55 - q * 1.1), tuple(c + d * .55 + q * 1.1), .95)); return out, tuple(c + q * .12)
# The relaxed bird carries its chin just clear of the crop. It can still
# telescope forward to pick up a grain without tipping onto its toes.
NECK = dict(
    Basis=neck((38, 47, 54, 57, 60), .72, 1.05),
    alert=neck((46, 55, 60, 63, 66), .925, .95),
    fly=neck((17, 15, 11, 8, 5), .60, foot=(6.5, .25), row6=((4.0, 3.8), (4.4, -4.65), 4.45)),
    peck=neck((0, -9, -18, -26, -32), .865, 1., foot=(6.4, -.05), row6=((3.9, 3.7), (4.2, -4.8), 4.45)))
SKULL = [((-1.92, .0), (-1.88, -.9), .5), ((-1.66, .90), (-1.5, -1.5), 1.12), ((-1.02, 1.50), (-.85, -1.72), 1.50), ((-.1, 1.74), (.1, -1.55), 1.62), ((.8, 1.58), (.95, -1.25), 1.42), ((1.5, 1.14), (1.55, -.92), 1.06), ((1.98, .66), (1.92, -.6), .72), ((2.2, .3), (2.08, -.34), .42)]
def cat(P, v):
    """smooth curve through the rows of P at v = 0 .. len(P) - 1"""
    P = np.asarray(P, float); Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); v = np.clip(np.asarray(v, float), 0, len(P) - 1); i = np.minimum(v.astype(int), len(P) - 2); f = (v - i)[..., None]; a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]; return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
class Loft:
    def __init__(s, stations): s.T, s.B, s.W = np.array([q[0] for q in stations]), np.array([q[1] for q in stations]), np.array([[q[2]] for q in stations]); s.n = len(stations) - 1
    def at(s, v, th):
        """th = 0 at the back line, pi at the belly. Widest a little below the middle"""
        T, B, w = cat(s.T, v), cat(s.B, v), cat(s.W, v)[..., 0]; M, e = (T + B) / 2, (T - B) / 2; c = np.cos(th); p = M + e * c[..., None]; return np.stack([w * np.sin(th) * (1 - .10 * c), -p[..., 0], p[..., 1]], -1)
    def frame(s, v, th, h=.02):
        a, b = s.at(np.minimum(v + h, s.n), th) - s.at(np.maximum(v - h, 0), th), s.at(v, th + h) - s.at(v, th - h); d = np.minimum(v + h, s.n) - np.maximum(v - h, 0); n = np.cross(a, b); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; q = s.at(v, th) - s.at(v, th * 0 + math.pi / 2) * np.array([0, 1, 1]); n *= np.sign((n * q).sum(-1, keepdims=True) + 1e-9); return n, np.linalg.norm(a, axis=-1) / d, np.linalg.norm(b, axis=-1) / (2 * h)
def rows(loft, v0, v1, step, half, keep=None):
    """feather roots on a loft, rows from v0 toward v1 (the head), set like roof tiles"""
    V, H, w = [], [], []; v = v0; k = 0
    while v < v1:
        r = loft.at(np.full(41, v), np.linspace(0, TAU, 41)); per = np.linalg.norm(np.diff(r, axis=0), axis=-1).sum(); sz = half(v); n = max(6, round(per / (1.55 * sz) / 2) * 2); th = (np.arange(n) + .5 * (k % 2)) / n * TAU; th = np.where(th > math.pi, th - TAU, th); q = np.full(n, v); ok = np.ones(n, bool) if keep is None else keep(q, th); V.append(q[ok]); H.append(th[ok]); w.append(np.full(ok.sum(), sz)); _, g, _ = loft.frame(np.array([v]), np.array([1.6])); v += step(v) / g[0]; k += 1
    return np.concatenate(V), np.concatenate(H), np.concatenate(w)
def scales(net, loft, ref, V, H, W, long, colour, irid, hue, seed, lift=.042, na=4, nt=3):
    """small body feathers on loft; ref = the loft their sizes were taken from, so that every shape key moves the same points"""
    s, c, h, a, t = vane(W * long, W, na, nt, tip=1.1, cam=.10); _, gv, gt = ref.frame(V, H); v = np.clip(V[:, None, None] - s / gv[:, None, None], 0, loft.n); th = H[:, None, None] + c / np.maximum(gt, .35)[:, None, None]; n, _, _ = loft.frame(v, th); P = loft.at(v, th) + n * (h + .02 + lift * W[:, None, None] * 2.2 * a)[..., None]; col = colour(v, th) * (1 + .045 * (a ** 3)[..., None] - .05 * ((1 - a))[..., None]); r = np.random.default_rng(seed).uniform(-1, 1, (len(V), 1, 1)); net.add(P, col * (1 + .05 * r[..., None]), irid(v, th), 0., hue(v, th) + .16 * r, .0, fuv(a, t, W * long), up=n[:, na // 2, nt // 2])
def skin(net, loft, nv, nt, colour, irid=lambda v, th: 0 * v, hue=lambda v, th: 0 * v, sink=0.):
    v = np.linspace(0, loft.n, nv)[:, None]; th = np.linspace(0, TAU, nt, endpoint=False)[None, :]; v, th = v + 0 * th, th + 0 * v; h = np.where(th > math.pi, th - TAU, th); n, _, _ = loft.frame(v, h); Q = loft.at(v, h) - n * sink; Q[0] = Q[0].mean(0); Q[-1] = Q[-1].mean(0); net.add(Q, colour(v, h), irid(v, h), 0., hue(v, h), wrap=True, up=n[None, nv // 2, nt // 2])
def body_net(q, key, fine):
    P = LOOK[q]; loft, ref = Loft(TRUNK + NECK[key][0]), Loft(TRUNK + NECK['Basis'][0]); net = Net(); head, neck, breast, belly, back, rump = (C(P[k]) for k in ('head', 'neck', 'breast', 'belly', 'back', 'rump')); N = np.array([9.4, 7.6])
    def colour(v, th):
        up = np.cos(th); c = mixc(belly, back, ss(-.35, .55, up)); c = mixc(c, rump, ss(3.4, 1.6, v) * ss(.1, .7, up)); c = mixc(c, mixc(breast, back, .35 * ss(.4, 1., up)), ss(4.6, 6.8, v + .9 * up * (v < 8))); c = mixc(c, neck, ss(7.2, 9.0, v + .5 * up)); return mixc(c, head, ss(10.0, 11.4, v))
    irid = lambda v, th: P['irid'] * ss(7.1, 8.7, v + .35 * np.cos(th)) * ss(11.2, 9.7, v); hue = lambda v, th: .50 * ss(9.7, 8.0, v) - .22 + P.get('hue', 0.)
    skin(net, loft, 60, 36, colour, irid, hue, .03)
    if fine:
        cover = lambda v, th: ~((np.abs(th) < rad(96)) & (np.abs(th) > rad(16)) & (v > 1.3) & (v < 6.15))      # what the folded wing hides
        V, H, W = rows(ref, 1.2, 12.2, lambda v: float(np.interp(v, [1, 5, 8, 10, 12], [.95, .92, .66, .46, .36])), lambda v: float(np.interp(v, [1, 5, 8, 10, 12], [.58, .56, .40, .28, .22])), cover); scales(net, loft, ref, V, H, W, 3.6, colour, irid, hue, 3)
    return net
def head_net(q, fine):
    P = LOOK[q]; loft = Loft(SKULL); net = Net(); h, nk = C(P['head']), C(P['neck']); colour = lambda v, th: mixc(h, h * 1.16, ss(1., 6., v) * ss(-.2, .8, np.cos(th))) * (1 - .10 * ss(.2, -.8, np.cos(th)))[..., None]; skin(net, loft, 26, 28, colour, sink=.02)
    bill = C(P['bill']); pale = C('#CDC8C0')
    for st, c in (([((1.45, .72), (1.45, -.1), .66), ((2.1, .60), (2.1, -.12), .50), ((2.9, .46), (2.9, -.13), .38), ((3.5, .26), (3.5, -.2), .28), ((3.9, -.14), (3.9, -.36), .15), ((4.06, -.42), (4.03, -.48), .04)], bill), ([((1.45, .05), (1.45, -.62), .58), ((2.1, .02), (2.1, -.55), .44), ((2.9, -.02), (2.9, -.46), .31), ((3.45, -.10), (3.45, -.40), .19), ((3.75, -.22), (3.75, -.36), .07)], bill * .82)):
        b = Loft(st); skin(net, b, 14, 14, lambda v, th, c=c, b=b: mixc(c, c * 1.9 + .02, ss(b.n - 1.6, b.n, v))); net.M[-1][:] = 1
    a, t = np.linspace(0, math.pi, 9)[:, None], np.linspace(0, TAU, 14, endpoint=False)[None, :]; ball = np.stack([np.cos(a) + 0 * t, np.sin(a) * np.cos(t), np.sin(a) * np.sin(t)], -1)      # poles left and right
    for s in (-1, 1):
        net.add(np.stack([s * (.23 - .08 * ball[..., 0]) + .27 * ball[..., 1], -2.0 - .56 * ball[..., 0], .50 + .22 * ball[..., 2] - .13 * ball[..., 0]], -1), pale if 'edge' not in P else C(P['bill']) * 1.1, wrap=True, m=1)      # the cere: two powdery beans
        A = np.array([0, 8, 17, 23, 26, 40, 50, 54, 62, 78, 92]) * math.pi / 180; e = np.array([.40, .40, .40, .405, .41, .41, .41, .42, .45, .43, .30]); ir, lid = C(P['eye']), C(P['head']) * .75 + .10; cols = np.array([[.004] * 3] * 3 + [ir * .35, ir * .9, ir, ir * .55, [.012] * 3, lid, lid, lid]); T = np.linspace(0, TAU, 20, endpoint=False)
        E = np.stack([np.cos(A)[:, None] * e[:, None] + 0 * T, np.sin(A)[:, None] * e[:, None] * np.cos(T), np.sin(A)[:, None] * e[:, None] * np.sin(T)], -1); ax = rad(12) * s; E = np.stack([s * E[..., 0], E[..., 1], E[..., 2]], -1); E = np.stack([E[..., 0] * math.cos(ax) + E[..., 1] * math.sin(ax), -E[..., 0] * math.sin(ax) + E[..., 1] * math.cos(ax), E[..., 2]], -1); net.add(E + np.array([s * 1.16, -.72, .36]), cols[:, None, :] * np.ones((1, 20, 1)), gloss=(np.arange(11) < 7)[:, None] * 1., wrap=True, m=2)
    # A rounder forehead, cheeks and nape. The eye, cere and bill share
    # this transform so the eyelids keep their seating in the skull.
    for v in net.V: v *= (1.105, 1.045, 1.12)
    return net

# ---------- the folded wing: rows on a shell that lies over the back and runs out along the tail
SHELL = np.array([[8., .1, 2.5, 2.1], [6.6, 0., 3.75, 3.15], [4.6, -.3, 4.66, 4.05], [2., -.5, 5.02, 4.5], [-1.5, -.5, 4.86, 4.2], [-4.5, -.35, 4.2, 3.45], [-7., -.15, 3.3, 2.55], [-9., 0., 2.6, 1.95], [-11.5, 0., 2.0, 1.4], [-14., -.05, 1.62, 1.05], [-17., -.15, 1.25, .8], [-20.5, -.3, .8, .55]])
def shell(f, th, h):
    i = np.interp(-f, -SHELL[:, 0], np.arange(len(SHELL))); q = cat(SHELL, i); z, a, b = q[..., 1], q[..., 2], q[..., 3]; s, c = np.sin(th), np.cos(th); n = np.stack([s / a, 0 * s, c / b], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return np.stack([a * s, -f, z + b * c], -1) + n * h[..., None], n, (a + b) / 2
def pattern(q, kind, a, t, i=0., n=10):
    """the drawing on one kind of feather: colour (..., 3). a from the root 0 to the tip 1, t from vane to vane; i = number of the feather, counted from the body"""
    P = LOOK[q]; g = {k: C(P[k]) for k in ('cov', 'bar', 'prim', 'sec', 'tail', 'band', 'rump', 'under')}; e = np.abs(t); rim = ss(.55, 1., e) * .5 + ss(.86, 1., a) * .5
    if kind in ('small', 'mid'):
        c = mixc(g['cov'], g['cov'] * 1.13 + .01, rim)
        if 'check' in P: c = mixc(c, C(P['check']), ss(.18, .5, e) * ss(.50, .64, a) * (1 - ss(.80, .93, a)) * (.9 if kind == 'mid' else .65))
        return c
    if kind == 'great':
        c = mixc(g['sec'], g['sec'] * 1.08, rim)
        if 'check' in P: return mixc(mixc(g['cov'], C(P['check']), ss(.15, .5, e) * ss(.42, .55, a) * (1 - ss(.70, .80, a))), g['bar'], ss(.80, .88, a))
        if 'edge' in P: return mixc(mixc(g['bar'], g['cov'], ss(.85, .3, t)), C(P['edge']), ss(.72, .95, t) * ss(.3, .5, a))
        return mixc(c, g['bar'], ss(.66, .74, a) * (1 - .5 * ss(.985, 1., a)))
    if kind == 'sec':
        if 'edge' in P: return mixc(mixc(g['sec'], g['bar'], ss(.3, .8, a) * .85), C(P['edge']), ss(.80, 1., t) * .8)
        c = mixc(g['sec'], g['sec'] * 1.05, rim); return mixc(mixc(c, g['bar'], ss(.70, .78, a)), g['sec'] * .72, ss(.94, 1., a) * (.75 if 'check' not in P else .3))
    if kind == 'prim': c = mixc(g['prim'] * 1.45, g['prim'], ss(.15, .75, a)); return mixc(mixc(c, g['prim'] * .72, ss(.75, 1., a) * .8), g['prim'] * 1.75 if 'edge' not in P else C(P['edge']), ss(.72, 1., t) * (1 - ss(.8, .95, a)) * .55)
    if kind == 'pcov': return mixc(g['prim'] * 1.3, g['prim'] * 1.05, rim) if 'check' in P or 'edge' in P else mixc(g['cov'] * .72, g['prim'], .35 * a)
    if kind == 'tail': c = mixc(g['tail'] * 1.12, g['tail'], ss(.2, .8, a)); c = mixc(c, g['band'], ss(.73, .80, a) * (1 - .45 * ss(.95, 1., a))); return mixc(c, g['under'], ss(.35, .9, t) * ss(n - 1.6, n - .6, i) * (1 - ss(.66, .76, a)) * .9)
    if kind == 'under': return mixc(g['under'], g['under'] * .86, ss(.6, 1., a))
def fold_net(q, side):
    net = Net(); sl = 4.6
    def row(kind, tipline, L, W, lo, hi, tilt, base, na, nt, seed, gap=1.42, thin=0., slant=.42, **k):
        r = 5.6; n = max(2, round(rad(hi - lo) * r / (gap * W))); th0 = np.linspace(rad(lo), rad(hi), n) + (seed % 2) * .02; tip = tipline - sl * (1 - th0 / rad(106)); f0 = tip + L; s, c, h, a, t = vane(np.full(n, L), W, na, nt, seed=seed, **k); s = s - slant * c * a * a; f = f0[:, None, None] - s; th = th0[:, None, None]; _, _, R = shell(f, th + 0 * f, 0 * f); th = th - .02 * s / L + c / np.maximum(R, .6); under = np.clip((th - rad(98)) / rad(14), 0, 1) ** 2 * .32; P, nn, _ = shell(f, th, base + tilt * s + h + .05 * W * -t - under); col = pattern(q, kind, a, t, (n - 1 - np.arange(n))[:, None, None], n); net.add(P, tone(col, n, seed), 0., thin, 0., 0., fuv(a, t, L), up=nn[:, na // 2, nt // 2])
    L = np.array([12.5, 12.8, 13., 13.3, 13.6, 13.8, 14., 14.]); tip = np.array([-11.2, -12.6, -13.9, -15.2, -16.5, -17.7, -18.7, -19.3]); th0 = np.radians([60, 68, 75, 81, 87, 92, 96, 100.]); th1 = np.radians([44, 52, 60, 67, 74, 81, 88, 95.])      # primaries, the longest lowest
    s, c, h, a, t = vane(L, .92, 16, 7, tip=1.2, lead=.62, seed=2, rag=.03); f = (tip + L)[:, None, None] - s; k = s / L[:, None, None]; th = th0[:, None, None] * (1 - k) + th1[:, None, None] * k; _, _, R = shell(f, th, 0 * f); th = th + c / np.maximum(R, .7); P, nn, _ = shell(f, th, .02 - .030 * np.arange(8)[:, None, None] + .016 * s + h - .02 * t); net.add(P, tone(pattern(q, 'prim', a, t, np.arange(8)[:, None, None]), 8, 4, .05), 0., .35, 0., .35, fuv(a, t, L), up=nn[:, 7, 3])
    row('sec', -6.6, 9.5, 1.15, 13, 100, .040, .06, 14, 7, 11, gap=1.05, lead=.85, rag=.02, tip=.75); row('great', -2.0, 5.0, .95, 12, 107, .062, .10, 14, 7, 12, gap=1.0, rag=.015, tip=.75)
    row('mid', .55, 3.4, .78, 12, 108, .075, .12, 7, 5, 13); [row('small', c, 2.6, w, 12, hi, .085, .13, 5, 5, 14 + i) for i, (c, w, hi) in enumerate(((1.75, .66, 108), (2.85, .60, 108), (3.85, .54, 107), (4.75, .50, 106), (5.6, .46, 104), (6.4, .44, 102)))]
    for V in net.V: V[:, 0] *= side
    if side < 0: net.F = [f[:, ::-1] for f in net.F]
    piv = np.array([side * 3.0, -4.6, 1.8]); net.V = [v - piv for v in net.V]; return net

# ---------- the open wing. x outward from the joint, y back, z up; the left wing is the mirror image
WRIST = (10.4, -2.6); FLEX = .70      # where the hand begins; how much shorter the arm gets when the wing is half shut
lead_ = lambda x: -2.6 * (np.clip(x, 0, 11) / 10.4) ** 1.25 - .9 * np.sin(np.clip(x / 10.4, 0, 1) * math.pi) * .4
def thick(x, y, root=1.15, end=.62, chord=5.6): u = np.clip(y / chord, 0, 1); k = root + (end - root) * np.clip(x / 10.4, 0, 1); return k * (2.2 * np.sqrt(u) * (1 - u) ** 1.15)
def flat(net, X, Y, Z, deg, V, col, thin=0., gloss=0., tau=4., tilt=0., bend=0., twist=0., sag=.006, up=1, base=None, L=None):
    """feathers in the plane of the wing: root, direction (0 = back, + = outward); bend = tips up, twist = every feather turned about its shaft"""
    s, c, h, a, t = V; X, Y, Z, deg = (np.asarray(q, float).reshape(-1, 1, 1) for q in np.broadcast_arrays(X, Y, Z, deg)); d = np.radians(deg); T = np.radians(tau * up + twist); x = X + np.sin(d) * s + np.cos(d) * c * np.cos(T); y = Y + np.cos(d) * s - np.sin(d) * c * np.cos(T); reach = np.hypot(np.maximum(y - 2., 0), np.maximum(x, 0) * .55); z = Z + up * h + c * np.sin(T) + tilt * s * up - sag * s * s * (up > 0) + bend * (reach / 14) ** 2 * 5.; n = len(X)
    if base is not None: z = z + base(x, y)
    net.add(np.stack([x, y, z], -1), col, 0., thin, 0., gloss, fuv(a, t, L), up=np.tile([0, 0, up], (n, 1)))
def arm_net(q, flex=0., bend=0.):
    net = Net(); sh = 1 - (1 - FLEX) * flex
    x = np.linspace(-1.6, 11.2, 15)[:, None]; u = np.concatenate([np.linspace(1, 0, 9)[:-1] ** 1.6, np.linspace(0, 1, 9)[:-1] ** 1.6])[None, :]; sgn = np.concatenate([np.ones(8), -np.ones(8)])[None, :]; y = lead_(x) + u * 5.6; z = thick(np.maximum(x, 0), u * 5.6) * np.where(sgn > 0, 1., -.45); net.add(np.stack([x + 0 * u, y, z], -1), mixc(C(LOOK[q]['under']), C(LOOK[q]['cov']), ((sgn > 0) | (u < .16)) + 0 * x), wrap=True)
    top = lambda x, y: thick(np.maximum(x, 0), y - lead_(x)); low = lambda x, y: -.45 * thick(np.maximum(x, 0), y - lead_(x))
    X = np.concatenate([[-1.7, -.9, -.1], np.linspace(.8, 10.1, 11)]); n = len(X); Y = np.concatenate([[2.2, 2.4, 2.6], lead_(X[3:]) + 3.6]); L = np.concatenate([[7.0, 8.4, 9.4], np.linspace(10.2, 10.9, 11)]); deg = np.concatenate([[-20, -14, -9], np.linspace(-5, 7, 11)]) * (1 - .4 * flex); V = vane(L, 1.18, 16, 7, tip=.85, lead=.8, seed=21, rag=.025); num = np.arange(n)[:, None, None]; flat(net, X, Y, -.03 * np.arange(n) + .30, deg, V, tone(pattern(q, 'sec', V[3], V[4], num, n), n, 22, .05), thin=1., bend=bend, L=L)
    def row(kind, at_, L, W, seed, na, up, x1=10.8, tilt=.05, **k): X = np.arange(-1.6, x1, 1.42 * W) + (seed % 2) * .5 * W; n = len(X); V = vane(np.full(n, L), W, na, 5, seed=seed, **k); flat(net, X, lead_(X) + at_, (.05 if up > 0 else -.03), np.linspace(-8, 8, n), V, tone(pattern(q, kind, V[3], V[4], 0., n), n, seed), thin=.4, bend=bend, up=up, tilt=tilt, sag=.004, base=top if up > 0 else low, L=np.full(n, L))
    row('great', 3.1, 5.2, .92, 31, 12, 1, rag=.015, tip=.8); row('mid', 2.3, 3.4, .78, 32, 7, 1); [row('small', y_, 2.4, w, 33 + i, 5, 1) for i, (y_, w) in enumerate(((1.6, .64), (.95, .56), (.40, .50), (-.05, .46)))]
    row('under', 3.2, 5.0, 1.0, 41, 6, -1); row('under', 1.8, 3.6, .9, 42, 5, -1); row('under', .5, 2.8, .8, 43, 5, -1)
    for v in net.V: v[:, 0] *= sh
    return net
def hand_net(q, fold=0., bend=0., twist=0.):
    net = Net(); i = np.arange(10.); g = i / 9; al = 62 * fold; deg = (4 + al) * (1 - g) + 80 * g + 5 * np.sin(g * math.pi); X, Y = .1 + 4.7 * g, 1.9 - 1.5 * g + .4 * np.sin(g * 3.1); L = np.array([10.9, 11.2, 11.7, 12.4, 13.3, 14.4, 15.5, 16.3, 16.6, 15.8]); W = np.array([1.2, 1.2, 1.2, 1.18, 1.14, 1.08, 1.0, .94, .88, .82]); V = list(vane(L, W, 18, 7, tip=.95 + .7 * g, lead=.72 - .30 * g, seed=51, rag=.03)); a, t = V[3], V[4]; V[1] = V[1] * (1 - np.clip((g - .5) * 2, 0, 1)[:, None, None] * .42 * ss(.42, .66, a) * np.where(t < 0, 1, .4))      # the long ones get narrow half way: open fingers
    flat(net, X, Y, .26 - .035 * i, deg, V, tone(pattern(q, 'prim', a, t, i[:, None, None]), 10, 52, .05), thin=1., gloss=.3, bend=bend, twist=twist * (.5 + .5 * g)[:, None, None], sag=.0045, L=L)
    x = np.linspace(-.9, 5.6, 9)[:, None]; u = np.concatenate([np.linspace(1, 0, 8)[:-1] ** 1.5, np.linspace(0, 1, 8)[:-1] ** 1.5])[None, :]; sgn = np.concatenate([np.ones(7), -np.ones(7)])[None, :]; w = 3.6 * (1 - .75 * ss(1.5, 5.6, x)); y = .30 * np.clip(x, 0, 9) ** 1.1 * .9 + u * w - .02; z = .62 * (1 - .8 * ss(0, 5.6, x)) * 2.2 * np.sqrt(u) * (1 - u) * np.where(sgn > 0, 1., -.6); net.add(np.stack([x + 0 * u, y, z], -1), mixc(C(LOOK[q]['under']), C(LOOK[q]['cov']) * .8, ((sgn > 0) | (u < .3)) + 0 * x), wrap=True)
    n = 11; g2 = np.linspace(0, 1, n); d2 = (2 + al) * (1 - g2) + 76 * g2
    for kind, L2, W2, dz, back, up, sd in (('pcov', 5.0, .72, .26, 1.4, 1, 53), ('small', 3.0, .60, .36, .55, 1, 54), ('small', 1.9, .5, .40, .05, 1, 55), ('under', 4.3, .85, -.16, 1.4, -1, 56), ('under', 3.2, .8, -.24, .5, -1, 57)): V = vane(np.full(n, L2), W2, 6, 5, seed=sd); flat(net, -.2 + 5.0 * g2, back * (1 - .55 * g2) + .33 * (5 * g2) ** 1.05, dz * (1 - .55 * g2), d2, V, tone(pattern(q, kind, V[3], V[4], 0., n), n, sd), thin=.4, bend=bend, up=up, tilt=.012, sag=.003, L=np.full(n, L2))
    V = vane([4.6, 3.9, 3.1], [.55, .52, .5], 7, 5, tip=1.3); flat(net, [-.1, .1, .2], [-.05, .05, .2], [.52, .58, .64], [70, 66, 60], V, tone(pattern(q, 'pcov', V[3], V[4]), 3, 58), L=[4.6, 3.9, 3.1]); return net      # alula
def mirror(net, side):
    if side < 0:
        for v in net.V: v[:, 0] *= -1
        net.F = [f[:, ::-1] for f in net.F]
    return net
def tail_net(q, fan=0.):
    net = Net(); n = 12; i = np.arange(n) - 5.5; e = np.abs(i); sg = np.sign(i); d = i * (1.5 + 8.7 * fan); L = 12.1 - .10 * e - .012 * e * e * (1 - fan); s, c, h, a, t = vane(L, 1.28, 16, 7, tip=.62, lead=.86, seed=61, rag=.015); D = np.radians(d)[:, None, None]; o = (sg * 1.)[:, None, None]; T = np.radians(5.); x = (i * .16)[:, None, None] + np.sin(D) * s + np.cos(D) * c * o; y = np.cos(D) * s - np.sin(D) * c * o; z = (.18 - .05 * e)[:, None, None] - (.020 - .013 * fan) * (e ** 2)[:, None, None] * a - np.abs(c) * 0 - c * np.sin(T) + h - .004 * s * s; net.add(np.stack([x, y, z], -1), tone(pattern(q, 'tail', a, t, e[:, None, None] + .5, 6), n, 62, .04), 0., 1., 0., .15, fuv(a, t, L), up=np.tile([0, 0, 1], (n, 1)))
    for m, LL, W, dz, up, kind, sd in ((9, 4.6, 1.0, .42, 1, 'rump', 63), (7, 2.9, .95, .62, 1, 'rump', 64), (8, 6.0, 1.05, -.42, -1, 'under', 65), (6, 4.0, 1.0, -.75, -1, 'under', 66)):
        j = np.linspace(-1, 1, m); d = np.radians(j * (9 + 42 * fan))[:, None, None]; s, c, h, a, t = vane(np.full(m, LL), W, 7, 5, seed=sd); col = pattern(q, 'under', a, t) if up < 0 else mixc(C(LOOK[q]['rump']), C(LOOK[q]['tail']), ss(.2, 1., a) * .7); x = (j * .8)[:, None, None] + np.sin(d) * s + np.cos(d) * c; y = -.9 + np.cos(d) * s - np.sin(d) * c; z = dz + (-.10 * up * j ** 2)[:, None, None] * 2 + up * (h + .02 * -np.abs(t)) - .05 * up * s; net.add(np.stack([x, y, z], -1), tone(col, m, sd), 0., .4, 0., 0., fuv(a, t, LL), up=np.tile([0, 0, up], (m, 1)))
    return net

# ---------- legs
SKIN, CLAW = '#D8756B', '#2C2729'
def pipe(net, P, r, col, m=3, seg=10, rings=0.):
    P = np.asarray(P, float); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.where(np.abs(T[:, 2:]) > .8, [[1., 0, 0]], [[0., 0, 1]]); A = np.cross(T, up); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A); t = np.linspace(0, TAU, seg, endpoint=False); r = np.broadcast_to(r, (n,))[:, None, None]; Q = P[:, None] + r * (A[:, None] * np.cos(t)[None, :, None] + B[:, None] * np.sin(t)[None, :, None]); net.add(Q, col, wrap=True, m=m, up=(Q[n // 2, seg // 2] - P[n // 2])[None])
def thigh_net(q):
    """the feathered part of the leg: a soft cone from the hip (origin) down 5 cm, ends in a ragged cuff"""
    P = LOOK[q]; loft = Loft([((-r * .15 + r, -z), (-r * .15 - r, -z), r * .9) for z, r in ((5.3, .30), (4.9, .44), (4.1, .66), (3., 1.05), (1.8, 1.5), (.5, 1.75), (-.8, 1.4))]); net = Net(); col = lambda v, th: mixc(C(P['belly']) * .86, C(P['belly']), ss(0, 4, v)); skin(net, loft, 14, 16, col); V, H, W = rows(loft, .9, 5., lambda v: .75, lambda v: float(np.interp(v, [0, 5], [.30, .55]))); scales(net, loft, loft, V, H, W, 3.2, col, lambda v, th: 0 * v, lambda v, th: 0 * v, 7); return net
def shank_net(q):
    """bare leg: from the heel (origin) down 3.3"""
    net = Net(); z = np.linspace(.15, -3.3, 24); r = np.interp(-z, [-.15, .1, .6, 2.6, 3.1, 3.3], [.30, .36, .27, .26, .33, .30]) * (1 + .055 * np.sin(z * 15)); pipe(net, np.stack([0 * z, 0 * z, z], -1), r, C(SKIN)); return net
def foot_net(curl=0.):
    net = Net()
    for az, L, r in ((0, 3.0, .27), (34, 2.45, .25), (-34, 2.45, .25), (180, 1.5, .22)):
        s = np.linspace(0, 1, 15); az2 = az * (1 - .55 * curl) if abs(az) < 90 else az; b = np.cumsum(np.concatenate([[0], np.full(14, L / 14)])); ang = (-.35 + s * 2.9) * curl * (1 if az < 90 else .8) + .32 * (1 - s) ** 4 * (1 - curl); f = np.concatenate([[0], np.cumsum(np.cos(ang[1:]) * L / 14)]); d = np.concatenate([[0], np.cumsum(np.sin(ang[1:]) * L / 14)]); x, y = f * math.sin(rad(az2)), -f * math.cos(rad(az2)); z = .24 - d * np.where(curl > 0, 1, .55); rr = r * np.interp(s, [0, .5, .9, 1], [1.1, .95, .82, .6]) * (1 + .13 * np.sin(s * TAU * 2.6 + .5)); P = np.stack([x, y, np.maximum(z, rr) if not curl else z], -1); pipe(net, P, rr, C(SKIN), seg=9)
        e, t = P[-1], P[-1] - P[-2]; t = t / np.linalg.norm(t); c = np.linspace(0, 1, 5)[:, None]; pipe(net, e - t * .1 + t * c * .62 - np.array([0, 0, 1.]) * (c ** 2) * (.10 if not curl else .2), (.15 * (1 - .93 * c[:, 0])), C(CLAW), m=1, seg=7)
    return net

# ---------- materials
def MATS():
    if 'pigeon' in _own:
        try: [m.name for m in _own['pigeon']]; return _own['pigeon']
        except ReferenceError: _own.clear()
    out = []
    for name, rough, spec in (('Pigeon • plumage', .62, .28), ('Pigeon • horn', .48, .4), ('Pigeon • eye', .06, .6), ('Pigeon • skin', .52, .4)):
        m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = next(q for q in n if q.type == 'BSDF_PRINCIPLED'); I = b.inputs; o = next(q for q in n if q.type == 'OUTPUT_MATERIAL'); I['Roughness'].default_value = rough; I['Specular IOR Level'].default_value = spec; a = n.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; out.append(m)
        if name.endswith('skin'): I['Subsurface Weight'].default_value = .25; I['Subsurface Radius'].default_value = (1., .35, .25); I['Subsurface Scale'].default_value = .0015
        if name.endswith('eye'): I['Coat Weight'].default_value = 1.
        if not name.endswith('plumage'): l.new(a.outputs['Color'], I['Base Color']); continue
        def M(op, *v, clamp=False):
            q = n.new('ShaderNodeMath'); q.operation = op; q.use_clamp = clamp
            for i, x in enumerate(v): (l.new(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', x))
            return q.outputs[0]
        def mix(f, x, y, kind='MIX'):
            q = n.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = kind; s = [w for w in q.inputs if w.enabled]
            for w, v in zip(s, (f, x, y)): (l.new(v, w) if hasattr(v, 'links') else setattr(w, 'default_value', v))
            return next(w for w in q.outputs if w.enabled)
        x = n.new('ShaderNodeAttribute'); x.attribute_name = 'aux'; X = n.new('ShaderNodeSeparateColor'); l.new(x.outputs['Color'], X.inputs[0]); thin, hue, gloss = X.outputs[0], X.outputs[1], X.outputs[2]; irid = a.outputs['Alpha']
        uv = n.new('ShaderNodeUVMap'); U = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], U.inputs[0]); off = M('ABSOLUTE', M('SUBTRACT', U.outputs[0], .5)); barb = M('SINE', M('MULTIPLY', M('SUBTRACT', U.outputs[1], M('MULTIPLY', off, 2.2)), 58.)); shaft = M('LESS_THAN', off, .035)      # barbs slant away from the shaft
        g = n.new('ShaderNodeNewGeometry'); base = mix(M('MULTIPLY', g.outputs['Backfacing'], M('MULTIPLY', thin, .42)), a.outputs['Color'], (.80, .83, .86, 1)); base = mix(M('MULTIPLY', M('MULTIPLY', shaft, thin), .35), base, (.03, .03, .035, 1)); k = M('MULTIPLY_ADD', barb, .022, 1.); vk = n.new('ShaderNodeVectorMath'); vk.operation = 'SCALE'; l.new(base, vk.inputs[0]); l.new(k, vk.inputs[3]); base = vk.outputs[0]
        lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; r = n.new('ShaderNodeValToRGB'); E = r.color_ramp.elements; stops = ((0, '#44736C'), (.28, '#4F9084'), (.46, '#566B86'), (.64, '#735C86'), (.84, '#9A6E96'), (1, '#847CA3')); [E.new(.5) for _ in stops[2:]]
        for e, (p, c) in zip(E, stops): e.position = p
        for e, (p, c) in zip(E, stops): e.color = rgba(c)
        l.new(M('ADD', M('MULTIPLY', lw.outputs['Facing'], .75), M('ADD', hue, .16), clamp=True), r.inputs[0]); base = mix(M('MULTIPLY', irid, .60), base, r.outputs[0])      # neck: green to purple with the angle of view, and from feather to feather
        l.new(base, I['Base Color']); l.new(M('MULTIPLY', irid, .30), I['Metallic']); l.new(M('SUBTRACT', M('SUBTRACT', rough, M('MULTIPLY', irid, .24)), M('MULTIPLY', gloss, .14)), I['Roughness']); I['Sheen Weight'].default_value = .12; I['Sheen Roughness'].default_value = .5
        bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .03 * K; l.new(barb, bp.inputs['Height']); l.new(bp.outputs[0], I['Normal'])
        tr = n.new('ShaderNodeBsdfTranslucent'); l.new(base, tr.inputs[0]); ms = n.new('ShaderNodeMixShader'); l.new(M('MULTIPLY', thin, .34), ms.inputs[0]); l.new(b.outputs[0], ms.inputs[1]); l.new(tr.outputs[0], ms.inputs[2]); l.new(ms.outputs[0], o.inputs[0])      # the sun comes through the wing
    _own['pigeon'] = tuple(out); return _own['pigeon']
_own, _mesh = {}, {}
def meshes(q, fine=True):
    """one set of meshes per plumage, built once"""
    key = (q, fine)
    if key in _mesh:
        try: _mesh[key]['body'].name; return _mesh[key]
        except ReferenceError: _mesh.pop(key)
    M = {}; base = body_net(q, 'Basis', fine); V0 = base.V_(); loft_w = None
    keys = [(k, body_net(q, k, fine).V_()) for k in ('alert', 'fly', 'peck')]
    # a shove of the head by one centimetre; the neck follows softly, the trunk stays. How far along the neck a point is: how far the alert key moves it
    d = np.linalg.norm(keys[0][1] - V0, axis=1); w = ss(0., 1., d / 1.95)[:, None]; keys += [(n, V0 + w * np.array(v)) for n, v in (('ahead', (0, -1., 0)), ('aside', (1., 0, 0)), ('above', (0, 0, 1.)))]; M['body'] = solid('Pigeon • body', base, keys); M['head'] = solid('Pigeon • head', head_net(q, fine))
    for s, n in ((1, 'L'), (-1, 'R')):
        M['fold' + n] = solid('Pigeon • fold', fold_net(q, s)); A = lambda **k: mirror(arm_net(q, **k), s); H = lambda **k: mirror(hand_net(q, **k), s)
        M['arm' + n] = solid('Pigeon • arm', A(), [('flex', A(flex=1.).V_()), ('bend', A(bend=1.).V_())]); M['hand' + n] = solid('Pigeon • hand', H(), [('fold', H(fold=1.).V_()), ('half', H(fold=.5).V_()), ('bend', H(bend=1.).V_()), ('twist', H(twist=45.).V_())])
    M['tail'] = solid('Pigeon • tail', tail_net(q), [('half', tail_net(q, .5).V_()), ('fan', tail_net(q, 1.).V_())]); M['thigh'] = solid('Pigeon • thigh', thigh_net(q)); M['shank'] = solid('Pigeon • shank', shank_net(q)); M['foot'] = solid('Pigeon • foot', foot_net(), [('curl', foot_net(1.).V_())]); _mesh[key] = M; return M

# ---------- one bird
PART = ('body', 'head', 'tail', 'foldL', 'foldR', 'armL', 'armR', 'handL', 'handR', 'thighL', 'thighR', 'shankL', 'shankR', 'footL', 'footR')
def make(q='bar', fine=True, name=None, coll=None):
    M = meshes(q, fine); root = link(bpy.data.objects.new(name or f'Pigeon • {q}', None), coll); root.empty_display_size = .02; root['pigeon'] = q
    for p in PART:
        me = M.get(p) or M[p[:-1]]; o = link(bpy.data.objects.new(f'Pigeon • {p}', me.copy() if me.shape_keys else me), coll); o.parent = root; o['pigeon_part'] = p
        if me.shape_keys: o.data.shape_keys.name = o.data.name
        o.cycles.use_deform_motion = p[:-1] in ('arm', 'hand')      # only the wings change shape fast enough to smear; the rest is blurred as it moves
    pose(root); return root
def parts(r): return {o['pigeon_part']: o for o in r.children if 'pigeon_part' in o}
REST = dict(x=0., y=0., z=9.5, pitch=19., roll=0., yaw=0., alert=0., fly=0., peck=0., ahead=0., aside=0., above=0., hp=-4., hy=0., hr=0., open=0., lift=0., el=0., er=0., sw=0., tw=0., flex=0., hel=0., htw=0., bend=0., twist=0., fan=0., tp=4., ty=0.,
            stand=1., lx=1.55, lf=.9, lz=0., rx=-1.55, rf=.9, rz=0., ltoe=0., rtoe=0., a1=78., a2=62., curl=0.)
"""x y z          the middle of the body in cm: left, back, up from the ground      pitch (nose up), roll (right side down), yaw: the trunk, degrees
alert fly peck    the neck, 0..1      ahead aside above: the head shoved, cm      hp hy hr: the head, nose up, to its left, tilted, against the ground, whatever the trunk does
open              0 = the folded wings are seen, 1 = the open ones      lift: the folded ones leave the body, degrees
el er             the two wings up, degrees from level      sw forward   tw leading edge down   flex 0..1 half shut      hel htw: the hand against the arm      bend: tips up   twist: feathers opened like a blind
fan tp ty         tail: spread 0..1, up, aside
stand             1 = feet at (lx, lf, lz), (rx, rf, rz): left, forward, up; toe = heel up, degrees     0 = legs in the air: a1 a2 thigh and shank, degrees from straight back (90 = down), curl = fist"""
Rx, Ry, Rz = (lambda a, x=x: Matrix.Rotation(rad(a), 3, x) for x in 'XYZ')
MIR = Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, 1)))
def mix(a, b, k):
    a, b, k = {**REST, **a}, {**REST, **b}, max(0., min(1., k)); return {n: a[n] + (b[n] - a[n]) * k for n in REST}
def reach(H, F, a=5.0, b=3.3):
    """the heel between hip and foot; it always bends backwards. y = back"""
    d = F - H; D = max(1e-6, d.length); e = min(D, (a + b) * .999); u = d / D; x = (a * a - b * b + e * e) / (2 * e); h = math.sqrt(max(0., a * a - x * x)); back = Vector((0, 1, 0)); back = (back - u * back.dot(u)).normalized(); return H + u * x + back * h
def along(d, front):
    """a frame whose -z runs along d and whose -y looks to the front"""
    z = -d.normalized(); y = -(front - z * front.dot(z)); y = y.normalized() if y.length > 1e-6 else Vector((0, 1, 0)); return Matrix((y.cross(z), y, z)).transposed()
def pose(r, near=None, **q):
    """near = {part: Euler}: keeps angles from jumping by a full turn between two moments of the same exposure"""
    q = {**REST, **q}; P = parts(r); R = Rz(q['yaw']) @ Rx(-q['pitch']) @ Ry(-q['roll']); O = Vector((q['x'], q['y'], q['z'])); W = lambda f, x, z: O + R @ Vector((x, -f, z)); seen = {}
    def put(p, loc, M):
        o = P[p]; o.location = loc * K; e = M.to_euler('XYZ', near[p]) if near and p in near else M.to_euler('XYZ'); o.rotation_euler = e; seen[p] = e
    def key(p, **k): B = P[p].data.shape_keys.key_blocks; [setattr(B[n], 'value', v) for n, v in k.items()]
    put('body', O, R); key('body', **{k: q[k] for k in ('alert', 'fly', 'peck', 'ahead', 'aside', 'above')})
    h = np.array(NECK['Basis'][1]); h = h + sum(q[k] * (np.array(NECK[k][1]) - h) for k in ('alert', 'fly', 'peck')); put('head', W(h[0] + q['ahead'], q['aside'], h[1] + q['above']), Rz(q['yaw'] + q['hy']) @ Rx(-q['hp']) @ Ry(-q['hr']))
    k = q['fan']; key('tail', half=max(0., 1 - abs(2 * k - 1)), fan=max(0., 2 * k - 1)); put('tail', W(-8.0, 0, .25), R @ Rx(q['tp']) @ Rz(q['ty']))
    up = q['open'] > .5
    for s, n, el in ((1, 'L', q['el']), (-1, 'R', q['er'])):
        F = lambda M, s=s: M if s > 0 else MIR @ M @ MIR; V = lambda v, s=s: Vector((v[0] * s, v[1], v[2])); P['fold' + n].hide_render = P['fold' + n].hide_viewport = up; P['arm' + n].hide_render = P['hand' + n].hide_render = P['arm' + n].hide_viewport = P['hand' + n].hide_viewport = not up
        put('fold' + n, O + R @ V((3.0, -4.6, 1.8)), R @ F(Rz(q['lift'] * .8) @ Ry(-q['lift'] * .5)))
        A = Ry(-el) @ Rz(-q['sw']) @ Rx(q['tw']); J = V((2.7, -4.3, 2.0)); put('arm' + n, O + R @ J, R @ F(A)); fx = min(1.2, max(0., q['flex'])); w = V(Vector((0, 0, 0)) + A @ Vector((WRIST[0] * (1 - (1 - FLEX) * fx), WRIST[1], .12))); put('hand' + n, O + R @ (J + w), R @ F(A @ Ry(-q['hel']) @ Rz(62 * fx) @ Rx(q['htw'])))
        key('arm' + n, flex=fx, bend=q['bend']); key('hand' + n, half=max(0., 1 - abs(2 * fx - 1)), fold=max(0., 2 * fx - 1), bend=q['bend'], twist=q['twist'])
        c = 'l' if s > 0 else 'r'; hip = W(-.42, s * 2.0, -2.5)
        g = Vector((q[c + 'x'], -q[c + 'f'], q[c + 'z'] + .34)); t = rad(q[c + 'toe']); g_ = g      # on the ground
        d = lambda a: R @ Vector((0, math.cos(rad(a)), -math.sin(rad(a)))); heel0 = hip + d(q['a1']) * 5.0; foot0 = heel0 + d(q['a2']) * 3.3      # in the air
        st = q['stand']; foot = g_ * st + foot0 * (1 - st); heel = reach(hip, foot) if st > .999 else (reach(hip, foot) * st + heel0 * (1 - st)); front = Rz(q['yaw']) @ Vector((0, -1, 0)) if st > .5 else R @ Vector((0, -1, .4))
        put('thigh' + n, hip, along(heel - hip, front)); put('shank' + n, heel, along(foot - heel, front)); put('foot' + n, foot - Vector((0, 0, .255)) * st, Rz(q['yaw'] + s * 9) @ Rx(q[c + 'toe']) if st > .5 else along(foot - heel, front) @ Rx(62 - 50 * q['curl'])); key('foot' + n, curl=q['curl'])
    return seen

# ---------- the review
# Let the two flying birds clear the heads below, and keep the low
# review camera above the studio floor. All positions here are for the
# model sheet only. The film uses make() and poses each bird separately.
REVIEW = dict(views=((-8, 9), (14, 24), (176, 15)),
              close=[(0, 8, .216, (.116, .52, .175)),
                     (5, 9, .30, (.40, .47, .183)),
                     (12, 6, .406, (.27, .58, .684)),
                     (-10, -6, .432, (.77, .53, .756))],
              res=(1200, 800), samples=72, night=False, lens=85)
def build():
    A = [('bar', (-.36, .018), 74, {}), ('checker', (-.172, -.026), 80, dict(pitch=-11.9, peck=1., hp=-49, z=9., tp=4)), ('pale', (.008, .018), 24, dict(pitch=23, alert=.76, hy=43, hp=12, z=9.65, tp=6)), ('green', (.187, -.016), 75, dict(pitch=20, hp=0)), ('greenhen', (.364, .014), 114, dict(pitch=19, hy=-30))]
    for q, (x, y), h, p in A: b = make(q); at(b, (x, y, 0), (0, 0, rad(h))); pose(b, **p)
    b = make('bar'); at(b, (-.218, .052, .209), (0, 0, rad(50))); pose(b, z=0., pitch=32, fly=.7, hp=0, open=1., el=62, er=62, sw=4, tw=6, bend=.1, fan=.9, tp=-14, stand=0., a1=60, a2=40, curl=.4)
    b = make('checker'); at(b, (.235, .038, .242), (0, 0, rad(-27))); pose(b, z=0., pitch=6, fly=1., hp=0, roll=12, open=1., el=10, er=10, sw=6, tw=6, bend=.35, fan=.25, tp=-2, stand=0., a1=16, a2=2, curl=1.)
    return alive()
