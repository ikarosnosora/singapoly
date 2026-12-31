"""the finish ribbon of take F, once it is hit: two halves of silk as a small cloth, against the real shapes of the two shoes. Runs on the Mac in a minute, renders nothing:
     python fx/tape_bake.py        -> fx/tape.json, read by tape() in shots/take_race.py
Needed again only when the leap of the shoes, HIT, SILK or the posts change (the touch is measured from the scene, not set by hand).
Frame of the numbers: x across the way (left post -HALF, right post +HALF), y into the stadium, z up, from the middle of the ribbon; time in take frames (30 a second, 14 a beat)."""
import os, sys, math, json
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(B); sys.path[:0] = [B, B + '/shots', B + '/fx', B + '/models']
import numpy as np, film, bpy
from film import *
import take_race as tr
BF, END = 14, 466                           # frames in a beat; from END on the ends hang exactly as they always did
TEAR_AFTER = 2.04                           # frames from the touch to the tear: one frame to bend, one to stretch
N, W, G, SUBS, IT, PAD = 22, .036, 12., 48, 14, .006; dt = 1 / 30 / SUBS
BREEZE, WALL = .5, 700.                     # the air goes into the stadium: later the ends hang leaning that way, and so they must not swing round to the front of their posts, or they would have to come back through them
RIDE = 1.7                                  # the toe points up and rises: the tight silk rides up on it (units a second). Seen from behind this is what shows that it is hit
KN, KT, GUIDE = 9., 1.4, 150.               # the air across and along the silk; the pull toward the way it hangs later
KICK = ((-1.3, .2, 1.5, -.4), (.2, .3, .9, 0.))      # at the tear, left and right end: along the silk, into the stadium, up, and the twist (upper edge ahead of the lower). Chosen so that the camera never sees much of an end edge-on, where blur would swallow it
CS, CB, CW = 6e-8, 6e-5, 2e-8               # give: along the silk, against bending, across
# ---------- the two feet, posed by the take's own code
class Calm:
    def give(s, t): return 0.
reset(); S = Stage(dict(n='F', light=None, beats=49)); src = open(tr.__file__).read().split('\n'); at_ = lambda s: next(i for i, l in enumerate(src) if l.startswith(s))
feet = [S.piece('shoe', base=False) for _ in range(2)]; ns = {**vars(tr), 'feet': feet, 'one': Calm(), 'two': Calm(), 'won': Calm(), 'S': S}
exec('\n'.join(l[4:] for l in src[at_('    near = lambda'):at_('    from bay import act as pose_') + 1] + src[at_('    turned, up_to'):at_('    out_ = math.atan2')]), ns)
A_, B_ = (Vector(q) for q in tr.silk_line()); f = -tr._n; n = (B_ - A_).normalized(); mid = (A_ + B_) / 2; HALF = (B_ - A_).length / 2; GONE = (tr.HIT + .10) * BF
def cloud(fr):
    ns['feet_at'](fr / BF); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); R = []
    for r in feet:
        L_ = []
        for o in r.children_recursive:
            if o.type != 'MESH' or o.hide_render: continue
            e = o.evaluated_get(dg); v = np.empty(len(e.data.vertices) * 3, 'f4'); e.data.vertices.foreach_get('co', v); M = np.array(e.matrix_world); L_.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        P = np.concatenate(L_) - np.array(mid); R.append(np.stack([P @ np.array(n), P @ np.array(f), P[:, 2]], 1))
    return R
def front(fr): P = cloud(fr)[1]; return P[(abs(P[:, 2] + .01) < W) & (abs(P[:, 0]) < HALF), 1].max()
lo, hi = (tr.HIT - .15) * BF, (tr.HIT + .15) * BF
for _ in range(18): m = (lo + hi) / 2; lo, hi = (lo, m) if front(m) > 0 else (m, hi)
TOUCH, TEAR = hi, hi + TEAR_AFTER; print(f'the toe is at the ribbon in take frame {TOUCH:.3f} = beat {TOUCH / BF:.4f}, it tears at {TEAR:.3f} = beat {TEAR / BF:.4f}', flush=True)
F0, SUB, M_ = math.floor(TOUCH) - 1, 4, 36; HZ = np.arange(-.56, .30, .04); HD = np.stack([np.cos(np.arange(M_) * TAU / M_), np.sin(np.arange(M_) * TAU / M_)], 1)
HT = np.arange(F0 * SUB, (END + 4) * SUB + 1) / SUB; HH = np.full((len(HT), 2, len(HZ), M_), -9., 'f4')      # each foot as a stack of convex slices: how far it reaches in 36 directions
for a, fr in enumerate(HT):
    for k, P in enumerate(cloud(fr)):
        for j, z in enumerate(HZ):
            b = P[abs(P[:, 2] - z) < .03]
            if len(b): HH[a, k, j] = (b[:, :2] @ HD.T).max(0)
def sup(fr): a = min(max((fr - HT[0]) * SUB, 0), len(HT) - 1.001); i = int(a); return HH[i] * (1 - a + i) + HH[i + 1] * (a - i), (HH[i + 1] - HH[i]) * 30 * SUB
# ---------- the silk
s3 = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., x))); s5 = tr.s5; u = np.arange(N + 1) / N; JOIN = (END - 19., float(END))
def lean(fr):
    """how far the pull bends the posts at the height of the ribbon (left, right: across, into), and how they swing out when it lets go"""
    if fr < TEAR: k = s3((fr - TOUCH) / (TEAR - TOUCH))
    else: q = (fr - TEAR) / 30; k = math.exp(-13 * q) * math.cos(TAU * 7.5 * q) * (1 - s3((fr - TEAR - 11) / 6))
    return np.array([[.030 * k, .008 * k], [-.020 * k, .024 * k]])
def hung(fr):
    """how the two ends hang in the take from END on: the part after the tear in tape()"""
    q = max(0., (fr - GONE) / BF); O = np.zeros((2, N + 1, 2, 3)); a = (math.pi / 2) * (1 - math.exp(-9 * q)) + .5 * math.exp(-1.6 * q) * np.sin(9 * q - 2.2 * u); fall = 1 - np.exp(-3.2 * q * (.4 + u)); R = .62 * (1 - .72 * fall)
    for s, sg in enumerate((-1, 1)):
        p = np.stack([sg * HALF - sg * np.cos(a) * R * u, np.sin(a) * R * u, -.50 * fall * u + .05 * math.exp(-1.4 * q) * np.sin(11 * q - 5 * u) * u], 1); w_ = np.stack([.018 * u * np.sin(8 * q - 4 * u), 0 * u, .03 * np.cos(.5 * u * math.sin(6 * q))], 1); O[s, :, 0] = p - w_; O[s, :, 1] = p + w_
    return O
X = np.zeros((2, N + 1, 2, 3)); w = np.ones((2, N + 1, 1)); w[:, 0] = 0.
for s, sg in enumerate((-1, 1)):
    for j in (0, 1): X[s, :, j, 0] = sg * HALF * (1 - u); X[s, :, j, 1] = .008 * u; X[s, :, j, 2] = -.02 * np.sin(math.pi * u * .5) * .968 + (-W, W)[j]
V = np.zeros_like(X); L0 = np.linalg.norm(X[0, 1, 0] - X[0, 0, 0]); DIAG = math.hypot(L0, 2 * W)
def tie(a, ca, b, cb, rest, comp): P, Q = X[:, a, ca], X[:, b, cb]; d = P - Q; l = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; wa, wb = w[:, a], w[:, b]; g = d / l * (rest - l) / (wa + wb + comp / dt / dt + 1e-12); X[:, a, ca] = P + wa * g; X[:, b, cb] = Q - wb * g
def solve(whole):
    for c in (0, 1):
        k = np.arange(c, N, 2)
        for j in (0, 1): tie(k, j, k + 1, j, L0, CS)
        for j in (0, 1): tie(k, j, k + 1, 1 - j, DIAG, CS * 30)
    k = np.arange(1, N + 1); tie(k, 0, k, 1, 2 * W, CW)
    for c in ((0, 1), (2, 3)):
        k = np.array([q for q in range(N - 1) if q % 4 in c])
        for j in (0, 1): tie(k, j, k + 2, j, 2 * L0, CB)
    if whole: X[:, N] = X[:, N].mean(0)
def shoes(fr, old, mu):
    """out of the two shoes, and carried along by them"""
    H, dH = sup(fr); lay = np.clip(np.round((X[..., 2] - HZ[0]) / .04).astype(int), 0, len(HZ) - 1); inz = (X[..., 2] > HZ[0] - .02) & (X[..., 2] < HZ[-1] + .02)
    for k in (1, 0):
        h, vh = H[k][lay], dH[k][lay]; gap = h + PAD - np.einsum('...c,mc->...m', X[..., :2], HD); ok = inz & (h[..., 0] > -5) & (gap.min(-1) > 0); ok[:, 0] = False
        if not ok.any(): continue
        i = np.arange(ok.sum()); m = gap[ok].argmin(-1); nr = HD[m]; p = X[ok]; p[:, :2] += nr * gap[ok][i, m][:, None]
        sv = np.zeros_like(p); sv[:, 1] = np.clip(vh[ok][:, M_ // 4], -1, 5); sv[:, 2] = (RIDE if fr < TEAR else 1.) if k == 1 else 0.; rel = (p - old[ok]) - sv * dt; rel[:, :2] -= nr * (rel[:, :2] * nr).sum(-1, keepdims=True); X[ok] = p - rel * mu
def posts(Q, r=.018):
    """the silk goes round its own post, not through it: each cross line of the strip keeps clear of the axis"""
    for s, sg in enumerate((-1, 1)):
        ax = np.array([sg * HALF + Q[s, 0], Q[s, 1]]); a, b = X[s, 2:, 0, :2] - ax, X[s, 2:, 1, :2] - ax; d = b - a; c = np.clip(-(a * d).sum(1) / ((d * d).sum(1) + 1e-9), 0, 1)[:, None]; e = a + d * c; l = np.linalg.norm(e, axis=1, keepdims=True) + 1e-9; m = np.maximum(0, r - l) * e / l; X[s, 2:, 0, :2] += m; X[s, 2:, 1, :2] += m
unit = lambda q: q / (np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9); OUT = {}; LOW = []; torn = False
for q in range(int((END + .3 - TOUCH) * SUBS)):
    fr = TOUCH + q / SUBS; whole = fr < TEAR; old = X.copy(); nr = unit(np.cross(unit(np.gradient(X.mean(2), axis=1)), unit(X[:, :, 1] - X[:, :, 0])))[:, :, None]; wake = np.zeros_like(X); age = max(0., fr - TEAR) / 30
    if not whole: wake[..., 1] = BREEZE + 1.5 * np.exp(-((X[..., 0] - .05) / .45) ** 2) * math.exp(-2.2 * age); wake[..., 2] = .25 * np.sin(9 * age + 5 * X[..., 0]) * math.exp(-1.5 * age)      # behind the shoes the air still moves into the stadium
    r = V - wake; vn = (r * nr).sum(-1, keepdims=True) * nr; kn, kt = (30., 30.) if whole else (KN, KT)
    if not whole: V = V - dt * np.array([0, 0, G])
    V = V - vn * (1 - math.exp(-kn * dt)) - (r - vn) * (1 - math.exp(-kt * dt))
    if not whole and not torn:
        torn = True
        for s in (0, 1): a, b, c, tw = KICK[s]; g = (u ** 2.5)[:, None]; V[s, ..., 0] += a * g; V[s, ..., 1] += b * g + tw * g * np.array([-1, 1]); V[s, ..., 2] += c * (u ** 3)[:, None] - .9 * c * (np.sin(math.pi * u) ** 2)[:, None]
    if fr > TEAR + 5: g = s5((fr - TEAR - 5) / 16); V = (V + dt * g * GUIDE * (hung(fr).mean(2, keepdims=True) - X.mean(2, keepdims=True))) * math.exp(-g * 9 * dt)
    if not whole: deep = np.maximum(0, .16 * u[:, None] - X[..., 1]); V[..., 1] += dt * WALL * deep; V[..., 1] *= np.where(deep > 0, math.exp(-8 * dt), 1.)
    X = old + V * dt; Q = lean(fr)
    for s, sg in enumerate((-1, 1)):
        for j in (0, 1): X[s, 0, j] = (sg * HALF + Q[s, 0], Q[s, 1], (-W, W)[j])
    for it in range(IT):
        solve(whole)
        if it % 3 == 2 or it == IT - 1: whole or posts(Q); shoes(fr + 1 / SUBS, old, (.95 if whole else .5) if it == IT - 1 else 0.)
    if whole: X[:, N] = X[:, N].mean(0)
    V = (X - old) / dt; V *= np.minimum(1, 9. / (np.linalg.norm(V, axis=-1, keepdims=True) + 1e-9)); Vm = V.copy(); Vm[:, 1:-1] = (V[:, :-2] + V[:, 2:]) / 2; V += (Vm - V) * .02; f1 = fr + 1 / SUBS
    for h in (-.25, 0., .25):
        k = round(f1 - h)
        if k > TOUCH and k < END and abs(f1 - k - h) <= .5 / SUBS: g = s5((k + h - JOIN[0]) / (JOIN[1] - JOIN[0])); OUT[k, h] = X * (1 - g) + hung(k + h) * g; h == 0 and k > 441 and LOW.append((k, *[round(float(X[s_, 3:, :, 1].min()), 3) for s_ in (0, 1)]))
K = sorted({k for k, _ in OUT}); flat = lambda a, d: [round(float(q), d) for q in a.ravel()]
json.dump(dict(touch=round(TOUCH / BF, 4), tear=round(TEAR / BF, 4), first=K[0], P=[flat(OUT[k, 0.], 4) for k in K], V=[flat((OUT[k, .25] - OUT[k, -.25]) * 2 * 30, 3) for k in K], lean=[flat(lean(k), 5) for k in K]), open('fx/tape.json', 'w'), separators=(',', ':'))
print('TAPE', K[0], K[-1], len(K), 'frames', os.path.getsize('fx/tape.json') // 1024, 'KB', flush=True)
print('nearest to the camera side of the posts (0 = the post), left and right end:', min(q[1] for q in LOW), min(q[2] for q in LOW))
