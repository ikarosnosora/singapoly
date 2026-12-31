import sys, os; [sys.path.append(p) for p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), d) for d in ('../models', '../fx', '.', '..')) if p not in sys.path]
"""D, 20 beats: over the water to the red roofs, the durian, alone, hops to its tile and into the picture on its card and out again; there it stays. When the card is down the camera leaves it, west round the bend; in the gardens
the shoe comes along by itself, fast, and brakes, because somebody crosses the road (the hen is a flat cut-out, put in on the Mac: compose/hen.py, hen() below says where) and takes her time; it waits, runs on, out of the picture; it begins to rain, and at the flats the backpack stands in the wet: the balcony; the shoe comes back a step and is there. One weather, one way: clear, then rain.
Everything is a pure function of t in beats. The camera is one rail (path()), places and targets joined so that speed and turning never jump:  python shots/take_city.py  prints it."""
from film import *
from fx import event
import coast as CO, joints as J
from coast import S_, gauss, Lag, leaps, flesh, fruit, tumble, wheel, rock, tip, STEP, K, rad, seen
from mathutils import Vector, Matrix
import numpy as np
BEATS = 20      # of the way as it was laid out. In the film it lasts LONG: the big cat stays longer, the camera almost comes to rest on it, the light goes, the first drops fall
LONG = 22
def slow(t, a=13.7, b=14.6, c=16.4, d=17.6, lost=2.):
    """the clock of the camera and of the town: the film's own until a, nearly at rest from b to c, from d on two beats behind"""
    def I(p, q): u = clamp((t - p) / (q - p)); return (q - p) * (2.5 * u ** 4 - 3 * u ** 5 + u ** 6) + max(0., t - q)
    return t - lost / ((c + d - a - b) / 2) * (I(a, b) - I(c, d))
S5 = lambda a, b, x: (lambda u: u ** 3 * (10 - 15 * u + 6 * u * u))(clamp((x - a) / (b - a)))
# ------------------------------------------------------------------ the beats
CARD1, SHUT1 = 1., 6.1; IN, OUT_, BACK = 3.66, 5.42, 5.95      # the durian lands; the card falls; the durian goes through the picture, comes out of it, is on its tile
STOP = 9.15; GO = 13.15; HEN = (7.8, 13.1); REST = (10.0, 10.5)      # the brake; the shoe goes on; she is under way; she stands in the middle
CARD2, SHUT2 = 14.5, 18.10
TILE1, SIDE1 = 21.05, .10; TILE2 = 35.0      # the second card stands beside the backpack, not behind it: nothing covers the backpack
HALT = dict(shoe=(28.36, 0.)); SLIDE = .46; AHEAD = 37.2      # where the shoe stops for the hen; how far it has run past the backpack, out of the picture on the left
def off(tile, side=0., up=0.): x, y, h = ring(tile); return (x - math.sin(h) * side, y + math.cos(h) * side, L.GROUND + .130 + up)
class Rail:
    """knots (t, value) or (t, value, speed): quintic pieces with the given speed and no acceleration at the knots; a speed that is not given is taken from the neighbours (as in take C)"""
    def __init__(s, *k):
        s.t = [q[0] for q in k]; s.p = [np.array(q[1], float) for q in k]; n = len(k); s.v = []
        for i, q in enumerate(k):
            if len(q) > 2: s.v.append(np.array(q[2], float)); continue
            a, b = max(0, i - 1), min(n - 1, i + 1); da, db = s.t[i] - s.t[a], s.t[b] - s.t[i]; va = (s.p[i] - s.p[a]) / da if da else None; vb = (s.p[b] - s.p[i]) / db if db else None
            s.v.append(vb if va is None else va if vb is None else (va * db + vb * da) / (da + db))
    def __call__(s, t):
        if t <= s.t[0]: return s.p[0] + s.v[0] * (t - s.t[0])
        if t >= s.t[-1]: return s.p[-1] + s.v[-1] * (t - s.t[-1])
        i = max(j for j in range(len(s.t) - 1) if s.t[j] <= t); h = s.t[i + 1] - s.t[i]; u = (t - s.t[i]) / h; a, b, v, w = s.p[i], s.p[i + 1], s.v[i] * h, s.v[i + 1] * h; d = b - a
        return a + v * u + (10 * d - 6 * v - 4 * w) * u ** 3 + (-15 * d + 8 * v + 7 * w) * u ** 4 + (6 * d - 3 * v - 3 * w) * u ** 5
def soft(f, wide=.30, a=0., b=BEATS, edge=1.1):
    """the same path without the small pulses at its knots; at the two joins it is left alone"""
    G = [(i / 10 * wide * 2.4, math.exp(-(i / 10 * 2.4) ** 2 / 2)) for i in range(-10, 11)]; n = sum(g for _, g in G)
    def q(t):
        k = S5(a + .1, a + edge, t) * (1 - S5(b - edge, b - .1, t))
        return f(t) if k <= 0 else f(t) * (1 - k) + sum(f(t + d) * g for d, g in G) / n * k
    return q
# ------------------------------------------------------------------ the camera
W1, W2, L1 = 2.0, 1.9, 30
def front(tile, side, deg, d, up):
    """a place d in front of a tile, as seen under this compass direction (degrees, the way the lens looks), and up above the ground"""
    x, y, _ = off(tile, side); a = rad(deg); return (x - math.cos(a) * d, y - math.sin(a) * d, up)
LOOK1, LOOK2 = 82., -103.
def joint():
    j = J.C_D; v = j.get('aim_speed', (.09, .53, -.12))      # how the target of take C moves in its last frame
    return j['cam'], j['speed'], v
class Table:
    """a smooth function read once every 1/50 beat and then only looked up (cubic between the readings)"""
    def __init__(s, f, a=-1.2, b=BEATS + 1.2, n=50): s.a, s.n = a, n; s.y = np.array([f(a + i / n) for i in range(round((b - a) * n) + 1)], float)
    def __call__(s, t): x = clamp((t - s.a) * s.n, 1, len(s.y) - 2.001); i = int(x); u = x - i; p, q, r, w = s.y[i - 1:i + 3]; return q + .5 * u * (r - p + u * (2 * p - 5 * q + 4 * r - w + u * (3 * (q - r) + w - p)))
_road = {}
def mean_road(q):
    k = round(q * 50)
    for j in (k, k + 1):
        if j not in _road: _road[j] = mean_road_(j / 50)
    u = q * 50 - k; a, b = _road[k], _road[k + 1]; return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
def mean_road_(q): W = [(i * .3, math.exp(-(i * .3 / 1.1) ** 2)) for i in range(-8, 9)]; n = sum(g for _, g in W); return tuple(sum(ring(q + d)[k] * g for d, g in W) / n for k in (0, 1))      # the ring without its small corners
def path():
    """C, T, N(t): place, target, lens. Built the way a crane is: a point to look at (T), and round it a direction, a distance and a height, each one a rail. So the turning is as even as the numbers below"""
    (c0, m0, l0), vc, vm = joint(); e = J.D_E; m1 = off(21.); x2 = off(TILE2); M1 = (m1[0] - .02, m1[1] + .3, 1.66); M3 = (x2[0], x2[1], 1.62)
    def polar(c, m): return math.degrees(math.atan2(m[1] - c[1], m[0] - c[0])), math.hypot(m[0] - c[0], m[1] - c[1])
    def end(c, m, v, w): h = .01; A, B = (polar([p + q * d for p, q in zip(c, v)], [p + q * d for p, q in zip(m, w)]) for d in (-h, h)); a, r = polar(c, m); return a, (B[0] - A[0]) / (2 * h), r, (B[1] - A[1]) / (2 * h)
    a0, va0, r0, vr0 = end(c0, m0, vc, vm); a9, va9, r9, vr9 = end(e['cam'][0], e['cam'][1], e['speed'], (0, 0, 0))
    A = Rail((0, (a0,), (va0,)), (2., (LOOK1 + 1,), (-1.2,)), (5.9, (LOOK1 - 5,), (-2.,)), (6.8, (LOOK1 - 8,), (-7.,)), (8.2, (-10.,), (-76.,)), (9.7, (LOOK2,), (0.,)), (13., (LOOK2 + 1.2,), (.5,)), (15.5, (-93.,), (.1,)), (18.8, (-92.6,), (.1,)), (20, (a9,), (va9,)))
    D = Rail((0, (r0,), (vr0,)), (2., (3.74,), (-.02,)), (5.9, (3.70,), (0,)), (6.8, (3.70,), (0,)), (8.2, (4.6,), (0,)), (9.9, (3.25,), (0,)), (13., (3.20,), (0.,)), (14.2, (4.7,), (0,)), (15.5, (3.82,), (-.02,)), (18.8, (3.77,), (-.02,)), (20, (r9,), (vr9,)))
    U = Rail((0, (c0[2],), (vc[2],)), (2., (2.02,), (-.02,)), (5.9, (2.0,), (0,)), (6.8, (1.98,), (-.04,)), (8.4, (1.35,), (0,)), (10., (1.30,), (0,)), (13., (1.30,), (0,)), (14.2, (2.75,), (0,)), (15.5, (1.62,), (-.03,)), (18.8, (1.54,), (-.03,)), (20, (e['cam'][0][2],), (e['speed'][2],)))
    q = Rail((6.75, (21.,), (0,)), (8.1, (26.2,), (3.5,)), (9.6, (28.5,), (0,)), (13., (28.6,), (.1,)), (14.2, (33.1,), (3.7,)), (15.4, (35.,), (0,))); h = Rail((6.75, (0.,), (0,)), (8.1, (.84,), (0,)), (9.8, (.66,), (0,)), (13., (.68,), (0,)), (14.2, (1.0,), (.3,)), (15.5, (1.62,), (0,)))
    T0 = Rail((0, m0, vm), (2.0, M1, (0, 0, 0)), (6.75, M1, (0, 0, 0))); T9 = Rail((15.5, M3, (0, 0, 0)), (18.8, M3, (0, 0, 0)), (20, e['cam'][1], (0, 0, 0))); r1, r9_ = mean_road(21.), mean_road(35.)
    def T(t):
        if t <= 6.75: return T0(t)
        if t >= 15.5: return T9(t)
        x, y = mean_road(float(q(clamp(t, 6.75, 15.4))[0])); i, o = 1 - S5(6.75, 8.1, t), S5(14.2, 15.5, t); return np.array((x + (M1[0] - r1[0]) * i + (M3[0] - r9_[0]) * o, y + (M1[1] - r1[1]) * i + (M3[1] - r9_[1]) * o, float(h(t)[0]) + M1[2] * i))
    T = Table(soft(Table(T), .34)); A, D, U = Table(soft(Table(A), .34)), Table(soft(Table(D))), Table(soft(Table(U)))
    def C(t): m = T(t); a = rad(float(A(t)[0])); d = float(D(t)[0]); return np.array((m[0] - math.cos(a) * d, m[1] - math.sin(a) * d, float(U(t)[0])))
    N = Rail((0, (l0,)), (2.0, (L1,), (0,)), (6.8, (L1,), (0,)), (8.4, (33,), (0,)), (10., (35,), (0,)), (13., (35,), (0,)), (14.2, (33,), (0,)), (15.5, (35,), (0,)), (20, (e['cam'][2],), (0,)))
    return Table(C), T, Table(soft(N))
def check(step=1 / 14, every=7):
    C, T, N = path(); I = range(-4, BEATS * 14 + 5); P = [C(i * step) for i in I]; D = [T(i * step) - p for i, p in zip(I, P)]; D = [d / np.linalg.norm(d) for d in D]; V = [np.linalg.norm(b - a) / step for a, b in zip(P, P[1:])]; W = [math.degrees(math.acos(min(1, float(a @ b)))) / step for a, b in zip(D, D[1:])]
    for i in range(4, len(V), every): print(f'{(i - 4) * step:5.1f}  place {P[i][0]:6.2f} {P[i][1]:6.2f} {P[i][2]:5.2f}  speed {V[i]:5.2f}  turning {W[i]:6.1f}  yaw {math.degrees(math.atan2(D[i][1], D[i][0])):7.1f} pitch {math.degrees(math.asin(D[i][2])):5.1f}')
    print('biggest change per frame: speed %.2f, turning %.1f' % (max(abs(a - b) for a, b in zip(V, V[1:])), max(abs(a - b) for a, b in zip(W, W[1:]))), 'lowest', min(p[2] for p in P))
# ------------------------------------------------------------------ the pieces
class Way:
    """a chain of hops (leave, land, (tile, side), height) from a first place on the ring"""
    def __init__(s, first, *hops, squash=.2, coil=.12): s.P = [first] + [h[2] for h in hops]; s.J = [(h[0], h[1], i, i + 1, h[3]) for i, h in enumerate(hops)]; s.sq, s.co, s.slip = squash, coil, lambda t: 0.
    def tile(s, t): k = leaps(t, s.J, s.sq, s.co)[0]; i = min(int(k), len(s.P) - 1); a, b = s.P[i], s.P[min(i + 1, len(s.P) - 1)]; return a[0] + (b[0] - a[0]) * (k - i) + s.slip(t), a[1] + (b[1] - a[1]) * (k - i)
    def __call__(s, t): k, up, tall, fore, air = leaps(t, s.J, s.sq, s.co); q = s.tile(t); return Vector(off(q[0], q[1], up)), tall, fore, air
    def loose(s): return lambda t: (lambda q: (q[0].x + q[0].y, q[0].z))(s(t))
class Head:
    """where the nose points, against the way along the ring at that place, in degrees: (first, (moment at which it is there, angle, beats the turn takes), ...)"""
    def __init__(s, first, *k):
        s.a = first; s.k = []; a = first
        for t, b, d in k: b = a + (b - a + 180) % 360 - 180; s.k.append((t, b - a, d)); a = b
    def __call__(s, t): return rad(s.a + sum(d * S_(m - w, m, t) for m, d, w in s.k))
to = lambda p, q: math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi / 2      # heading of something at p that faces q
along = lambda tile: ring(tile)[2] + math.pi / 2
def face(tile, side, q): return math.degrees((to(off(tile, side), q) - along(tile) + math.pi) % math.tau - math.pi)
def ways():
    """each has its own turn: the durian to its stall; the shoe through the gardens and out of the picture, at the end back to the backpack; the backpack only stands there, in the rain"""
    z, e = J.C_D['pieces'], J.D_E['pieces']; H = HALT
    wd = Way(z['durian'][:2], (.24, .8, (TILE1, SIDE1), .5), squash=.17, coil=.14)
    ws = Way((23.25, 0), (7.40, 7.80, (24.4, 0), .42), (7.85, 8.23, (25.6, 0), .42), (8.28, 8.65, (26.8, 0), .40), (8.70, STOP, (H['shoe'][0] - SLIDE, 0), .46),
             (GO, GO + .36, (30.2, 0), .45), (GO + .41, GO + .74, (32.3, 0), .5), (GO + .79, GO + 1.1, (34.5, 0), .5), (GO + 1.14, GO + 1.42, (AHEAD, 0), 1.1), (19.28, 19.7, e['shoe'][:2], .42))
    ws.slip = lambda t: (SLIDE * (1 - (1 - clamp((t - STOP) / .40)) ** 2.3) - .15 * S_(9.78, 10.08, t)) * (1 - clamp((t - GO) / .36)) if t > STOP else 0.      # it slides on, and draws back a little before her
    wb = Way(e['backpack'][:2], (-2., -1.5, e['backpack'][:2], 0.))
    return ws, wb, wd
NEAR = ('avenue', -9.25, .10, .76, 5.85); GREEN = (100, 219)      # the road tree of the gardens: a clean bole beside the ring, its crown turned away from it, so that the shoe passes free; in the picture from frame 104 to 216 and only there
CATS = (12.9, 19.60); DUCK = (18.92, 19.50); CAT = (-5.8, .9, -.1, 2.7)      # x, y, z, height
@shot(203, beats=LONG, light='day', name='D', sky=[(0, 'day'), (13.9, 'day'), (17.0, 'rain')], longer=(BEATS, slow))
def take_d(S):
    # One block of flats stands elsewhere from the rain on, and with it every loose palm and house of the island is dealt anew. Take C ends with the
    # old deal in the picture, so frames -4 to 108 are drawn with EARLY=1 SPAN=-4:108 and the new deal comes in the whip to the hen, where nothing is sharp
    C, T, N = path(); LITE = os.environ.get("LITE") == "1"
    if os.environ.get('EARLY') != '1': L.PLACE['hdb.3'] = J.HDB3
    S.city(skip=tuple(k.split('.')[0] for k in L.PLACE if k not in ('chinatown', 'temple', 'botanic', 'hdb.3')) if LITE else ())
    from fx import wet; late = os.environ.get('EARLY') != '1'      # what is cleared for the walk in the rain still stood in take C
    if late: wet.gap(S); S.clear(-7.7, -5.85, 4.95, 5.85, ('fab.', 'green'))
    def rainclock(add):      # the rain runs at its own pace, never in slow motion, and is where take E takes it over
        n = len(S.lives); add(); S.lives[n:] = [lambda t, q=q: q(t if S.now is None else S.now - 2.) for q in S.lives[n:]]
    rainclock(lambda: soak(S, lambda t: S_(13.1, 15.2, t)))
    if late: CO.trees(S, -11.9, -9.3, 1.75, 4.7); CO.trees(S, -11.9, -10.45, .2, 1.8); CO.trees(S, -9.75, -8.95, .4, 1.9); S.clear(-9.4, -8.3, 3.7, 4.8, ('fab.', 'green')); S.clear(-6.3, -5.9, -4.3, -3.9, ('green',))      # what stands between the lens and them
    rainclock(lambda: wet.add(S, 74, lambda b: (lambda t: S_(12.9, 14.9, t) * .92 if t < 17.5 else .92 + (.34 - .92) * S_(17.5, 20., t))(b - 74), box=(-8.2, -.2, 2.4, 7.4), lens=lambda b: tuple(float(v) for v in C(slow(b - 72)))))
    shoe, bag, dur = CO.cast(S, 'shoe'), CO.cast(S, 'backpack'), CO.cast(S, 'durian')
    c1, c2 = C(4.), C(17.); one_ = event.Card(S, 'city/30-durian', tile=21, at=CARD1, hold=SHUT1 - CARD1 - 1, face=tuple(c1[:2]), width=W1, arc=.30); two = event.Card(S, 'city/34', tile=TILE2, at=CARD2, hold=SHUT2 - CARD2 - 1, face=tuple(c2[:2]), width=W2, light=.35, arc=.30)      # little light left in the tile when take E begins
    two.clock = lambda r: r if r < 13. else r - 2.
    ws, wb, wd = ways(); laces, straps = Lag(ws.loose(), -.6, 20.6, 1.9, .16, 140), Lag(wb.loose(), -.6, 20.6, 1.3, .22, 140); z, e = J.C_D['pieces'], J.D_E['pieces']
    p1, p2 = one_.middle(), two.middle(); hs = Head(0, (9.75, -10, .4), (12.2, 15, 1.7), (13.0, 0, .35), (15., e['shoe'][2], .4))
    hb = Head(face(*e['backpack'][:2], p2), (19.95, e['backpack'][2], .5)); go = Hop(S, one_); hd = Head(z['durian'][2], (2.2, 25, .5))
    from fx import cutout; cat = cutout.Standee(S, 'cat', CAT[3], light=.16);      # the flat cat behind the housing blocks, as tall as they would be to it: it is simply there, says nothing, and nobody mentions it
    print_ = next(q for q in cat.o.data.materials[0].node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']; S.live(lambda t: setattr(print_, 'default_value', .16 + .42 * (1 - S_(14.2, 16.8, S.now if S.now is not None else t))))      # it sits against the sun: as long as that shines, the print needs more light of its own
    swing = lanterns(S) if not LITE else None
    up = lambda t, a, b, k=1.: k * (S_(a, a + .45, t) - S_(b, b + .5, t))      # leaning back to look up
    def act(t):      # t is the clock of the town (slow), r the film's; s = the shoe: it runs out of the picture at full speed and comes back two beats later; x = the card and what looks at it
        r = S.now; s = t if r is None else r if r < 15. else max(15., r - 2.); x = t if r is None or r < 13. else r - 2.; stare = 0. if r is None else S_(14.1, 14.7, r) * (1 - S_(16.5, 17.2, r))
        cat.put((*CAT[:2], CAT[2] - 2.9 * S_(*DUCK, t)), tuple(C(t))); cat.o.hide_render = not CATS[0] < t < CATS[1]; one_.pose(t); two.pose(x); v = clamp((x - two.shut) / event.DOWN); q = two.glow.color; two.glow.color = (*q[:3], q[3] * (1 - S_(.1, .7, v))); two.glow.hide_render = two.glow.hide_render or v > .86; two.root.location.z -= .11 * S_(.86, 1., v); g1, g2 = one_.give(t) if .9 < t < 12 else 0., two.give(x) if x > 14.4 else 0.      # the card goes down into the wet tile: no light and no dry card is left on it
        p, tall, fore, air = ws(s); fore *= .72; k = ws.tile(s); fore *= -1 if s > 18 else 1; stop = -27 * gauss(s - STOP - .14, .13) + 9 * gauss(s - STOP - .52, .09) - 3 * gauss(s - STOP - .74, .08); tall = 1 + (tall - 1) * (1 - S_(19.84, 20., s))      # the brake: nose up, half a step of sliding, forward, back
        S.set(shoe, (p.x, p.y, p.z), along(k[0]) + hs(s), pitch=-fore * .45 * air); flesh(shoe, fore * (1 - .45 * air) + stop, 2.2 * math.sin(s * 2.1) * air, 0, tall, lag=tuple(v * (1 - S_(19.75, 20., s)) for v in laces(s))); away(shoe, t < 6.7)
        p, tall, fore, air = wb(t); look = up(x, 14.75, 18.7, 5); wind = S_(13., 14., t) * (1 - S_(19., 19.8, t)); f, u = straps(t); tall -= .012 * gauss(t - 19.76, .06)      # it waits in the rain, its straps move a little
        S.set(bag, (p.x, p.y, p.z + g2), along(wb.tile(t)[0]) + hb(t), pitch=look * .3); flesh(bag, -look * .8, .9 * wind * math.sin(t * 1.9 + 1), 0, tall, lag=(f + .035 * wind * math.sin(t * 2.6), u + .03 * wind * math.sin(t * 3.7 + 1))); away(bag, t < 10.6)
        # the durian: one hop to its tile, into the picture and out, and there it stays
        if t < 1.9:
            p, tall, fore, air = wd(t); look = 0.; S.set(dur, (p.x, p.y, p.z + g1), along(wd.tile(t)[0]) + hd(t), pitch=-fore * .45 * air + look * .5, roll=rock(t, .8, 5., .32) if t > .8 else 0.); fruit(dur, tall, 0, 0, 0, nod=-fore * .8 - look * 1.2 + 10 * gauss(t - .93, .08)); away(dur, False)
        else: go(dur, t, along(TILE1) + hd(t), g1)
        if t > 10.6: away(dur, True)
        if swing: swing(t)
        c, m, l = C(t), T(t), float(N(t)[0]); at_ = lambda q: seen(tuple(c), tuple(m), l, Vector(q))[2]; f_ = at_(ws(s)[0] + Vector((0, 0, .35))); f_ += (at_(wb(t)[0]) - f_) * S_(13.7, 14.4, t); d_ = at_(tuple(dur.location) if t < 1.9 else ws(t)[0]); k0 = 1 - S_(1.6, 2.2, t); k1, k2, k3 = S_(1.4, 2., t) * (1 - S_(6.2, 6.9, t)), S_(14.9, 15.6, x) * (1 - S_(18.9, 19.6, x)), S_(9.4, 10., t) * (1 - S_(12.5, 13., t))
        fo = f_ + (d_ - f_) * k0; fo += (at_(one_.middle()) - .14 - fo) * k1; fo += (at_(two.middle()) - .08 - fo) * k2; fo += (at_((*hen(clamp(t, *HEN))[:2], .6)) - fo) * k3 * .6; fo += (math.dist(J.D_E['cam'][0], J.D_E['cam'][1]) - fo) * S_(19.2, 20., t); fo += (at_((CAT[0], CAT[1], 1.9)) - fo) * stare
        S.cam(tuple(c), tuple(m), l, fstop=16 - 3 * k1 - 5 * k2 - 3 * k3, focus=float(fo))
        steady(t, S.C, shoe, bag, dur, one_.root, two.root)
    S.near = dict(trees=(NEAR,), cam=(tuple(C(11.)), tuple(T(11.)), float(N(11.)[0])), seen=GREEN)      # fx/meadow.portrait: the big rain tree of the gardens and leaves over the lens
    steady = Steady(); act.C, act.T = C, T; return act
def away(r, x):
    """somewhere else on the board: only ever switched while its place is outside the picture"""
    for o in r.children_recursive:
        if 'was' not in o: o['was'] = int(o.hide_render)
        o.hide_render = bool(x or o['was'])
class Steady:
    """angles that go on where they were, however often a thing has turned: a jump from 180 to -180 degrees between two pictures would be a whole turn in the blur of one of them"""
    def __init__(s): s.p, s.t = {}, None
    def __call__(s, t, *O):
        near = s.t is not None and abs(t - s.t) < .2
        for o in O:
            if near and o.name in s.p: e = o.rotation_euler.copy(); e.make_compatible(s.p[o.name]); o.rotation_euler = e
            s.p[o.name] = o.rotation_euler.copy()
        s.t = t
def tumble_(S, dur, start, first, t, t0, t1, turns, one, lift=0., side=0., give=0., extra=0.):
    """rolls 'turns' whole turns from tile first between t0 and t1 and rocks to rest; before t0 it stands at tile start"""
    w = (t - t1) * BEAT / FPS; th = max(0., math.tau * turns * io((t - t0) / (t1 - t0), 1.6) + (rad(8) * math.exp(-6 * w) * math.sin(15 * w) if w > 0 else 0.))
    tumble(S, dur, first if t >= t0 else start, th, side=side, lift=lift + give); dur.rotation_euler.z += extra; k = S_(t0 - .3, t0 + .1, t) * (1 - S_(t1 - .35, t1 + .15, t)); fruit(dur, nod=-78 * k + 14 * gauss(t - t1 - .16, .09))
class Hop:
    """the durian and its picture. In the world it leaps at the card and is gone behind its surface; the same flight, seen through the card as through a window, is rendered alone by shots/take_city_table.py and lands on the real table (compose/table.py)"""
    SPOT = (.66, .775); DEEP = .75; TILT = 11.      # where its foot stands in the picture (from the left, from the top), how far behind the surface, how much more from above the real camera looked
    def __init__(s, S, card):
        s.S, s.card = S, card; C, T, N = path(); s.home = Vector(off(TILE1, SIDE1)); s.n = Vector((*card.n, 0)); s.r = Vector((math.cos(card.yaw), math.sin(card.yaw), 0)); s.back = s.home + s.n * .34; c = Vector(C(4.4)); u, v = s.SPOT
        p = Vector((*card.p, card.t0 + card.lift)) + s.r * ((u - .5) * card.pw) + s.n * .08 + Vector((0, 0, card.z0 + (1 - v) * card.ph)); s.table = c + (p - c) * (1 + s.DEEP / abs((p - c).dot(s.n))); s.H0 = along(TILE1) + rad(25)
    def way(s, t):
        """-> place of the foot, squash, nose, how far it already belongs to the table (0..1), turn"""
        A = [(3.66, 4.02, s.home, s.back, .17), (4.30, 5.0, s.back, s.table, .42), (6.16, BACK + 1, s.table, s.home, .40)]; p, tall, fore, w = s.home.copy(), 1., 0., 0.; t = t + 1      # everything on this card came one beat later when its clip was made (take_city_table.py): the numbers in here still count from there
        for a, b, p0, p1, h in A:
            if t >= b: p = p1.copy()
            elif t > a: u = (t - a) / (b - a); p = p0.lerp(p1, u) + Vector((0, 0, 4 * h * u * (1 - u)))
            tall += -.13 * gauss(t - a + .06, .085) + .10 * gauss(t - a - .10, .10) - .15 * gauss(t - b - .05, .065) + .05 * gauss(t - b - .2, .07); fore += 10 * gauss(t - a - .1, .12) - 7 * gauss(t - b + .12, .10)
        w = S_(4.45, 5.0, t) * (1 - S_(6.2, 6.8, t)); return p, tall, fore, w, math.tau * S5(5.18, 6.0, t)
    def pose(s, dur, t, heading, give=0.):
        p, tall, fore, w, turn = s.way(t); p.z += give; k = rock(t, BACK, 6., .34) if BACK < t < BACK + .9 else 0.; look = 7 * (S_(2.05, 2.4, t) - S_(2.6, 2.9, t)); s.S.set(dur, tuple(p), heading + turn, pitch=-fore * .6 + look * .5, roll=k)
        if w: dur.rotation_euler = (Matrix.Rotation(rad(s.TILT) * w, 3, s.r) @ dur.rotation_euler.to_matrix()).to_euler('XYZ')
        fruit(dur, tall, 0, 0, 0, nod=-fore * .8 - look * 1.2 + 10 * gauss(t - 4.12, .08)); return p
    def __call__(s, dur, t, heading, give=0.):
        p = s.pose(dur, t, heading, give); gone = (p - Vector((*s.card.p, 0))).dot(s.n) < -.45
        for o in dur.children_recursive:
            if 'was' not in o: o['was'] = int(o.hide_render)
            o.hide_render = bool(gone or o['was'])
# ------------------------------------------------------------------ who else is there
PACE, MIDDLE = .50, .05      # how far she walks in a beat; where across the road she stops
def paces(t):
    """slowly to the middle of the road, a short pause, and slowly on"""
    soft_ = lambda x, w=.13: 0. if x <= 0 else x * x / (2 * w) if x < w else x - w / 2
    return MIDDLE - PACE * soft_(REST[0] - t) + PACE * soft_(t - REST[1])
def hen(t):
    """the contact line of the hen: out of the garden, past the monitor, over the road and down to the beach, straight across the picture; she steps up on the tile and down again. She is on the road before they are: that is why they stop"""
    k = paces(t); x, y, _ = off(29.27 + .02 * k, k); return x, y, L.GROUND + .035 + .095 * (1 - S5(.30, .66, abs(k)))
def pond(S):
    """somebody who lives at the water in the gardens, on the grass between it and the road"""
    from models import monitor as MO
    animal = MO.build('rest'); K_ = K * 1.02; q = Vector(off(28.82, -.93)); animal.location = (q.x, q.y, L.GROUND + .03 - .07 * K_); animal.rotation_euler = (0, 0, to((q.x, q.y), off(29.02, -.1))); animal.scale = (K_,) * 3
    for o in animal.children_recursive:
        if o.get('piece_part') == 'base': o.hide_render = True
    import meadow; G_ = meadow.Garden; hero, tree, free = G_.hero, G_.tree, G_.free; near = lambda x, y: -11.9 < x < -9.2 and 1.75 < y < 4.8; G_.hero = lambda g, kind, x, y, *a, **k: None if near(x, y) else hero(g, kind, x, y, *a, **k); G_.tree = lambda g, kind, x, y, *a, **k: None if near(x, y) else tree(g, kind, x, y, *a, **k)      # no crown before the lens
    meadow.Garden.free = lambda g, x, y, *a, **k: free(g, x, y, *a, **k) and math.dist((x, y), q[:2]) > .62 and math.dist((x, y), off(29.3, -.75)[:2]) > .30      # nothing grows where it lies and where she comes out
    S.track(animal, *[o for o in animal.children_recursive if o.get('piece_part') == 'head' or o.type == 'MESH' and o.data.shape_keys or o.get('flick')])
    return lambda t: MO.pose(animal, clamp(t - 10.2, 0, 2) if t < 14.2 else 0.)
def lanterns(S):
    """one long garland along the fronts of the street and over to the temple. The lanterns come out one after the other as the durian rolls by under them, and the light turns golden"""
    silk, = CO.load('chinatown', 'Scarlet silk.001'); silk.hide_render = True; silk.data = silk.data.copy(); silk.data.transform(Matrix.Translation((0, 0, -.086))); wire = metal('ink'); H = []
    for i, m in enumerate(silk.data.materials):      # lit from inside, a little
        b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None; c = b and tuple(b.inputs['Base Color'].default_value)
        if b and c[0] > 2 * c[1] and c[0] > 2 * c[2]: m = m.copy(); silk.data.materials[i] = m; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (1., .10, .03, 1); b.inputs['Emission Strength'].default_value = .55
    P_ = [Vector(q) for q in ((-2.55, -2.30, 1.10), (-3.62, -2.56, 1.02), (-4.70, -2.79, 1.06), (-5.62, -2.62, 1.12), (-6.55, -2.34, 1.18), (-7.45, -2.36, 1.10))]
    for i, (a, b) in enumerate(zip(P_, P_[1:])):
        d = b - a; at_ = lambda u: a + d * u - Vector((0, 0, .16 * 4 * u * (1 - u))); w = S.track(tube([at_(k / 20) for k in range(21)], .005, wire, smooth_path=False, seg=6)); w['t0'] = max(.15, .5 + (-3.6 - a.x) * .4); H.append((w, None)); n = 4
        for k in range(n): u = (k + .5) / n; o = silk.copy(); link(o); o.hide_render = False; q = at_(u); o.location = q; o['r'] = (i * 5 + k) * 2.4 % 1; o['t0'] = max(.2, .55 + (-3.6 - q.x) * .4); H.append((S.track(o), q))
    def swing(t):
        for o, q in H:
            x = (t - o['t0']) * BEAT / FPS; o.hide_render = x <= 0 or t > 15.4      # take E knows nothing of them: they go, tiny and far away, while the second card flies up
            if q is None: continue
            k = spring(x, 2.1, .38) if x > 0 else 0.; o.scale = (max(.001, 1.45 * k * (1 - S_(14.7, 15.35, t))),) * 3; a = 2.4 * math.sin(t * 2.3 + 6 * o['r']) + 12 * math.exp(-2.2 * max(0, x)) * math.sin(x * 9 + o['r']) * (x > 0); o.rotation_euler = (rad(a), rad(.5 * a), o['r'] * 3)
    return swing
def soak(S, level):
    """fx/wet.soak, but the road gets wet while we look: level(t) 0..1, at 1 it is the same as in take E"""
    from fx.wet import pool_tint
    from lawn import wire; sc = bpy.context.scene; sc['soaked'] = 1; K_ = []; done = []
    def build():
        for m in list(bpy.data.materials):
            nm = m.name.split('.')[0]; b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
            if not b or not (nm == 'skin-tile' or nm.startswith(('enamel-', 'pave', 'road'))): continue
            q = wire(m); I = b.inputs; c = I['Base Color']; src = c.links[0].from_socket if c.is_linked else tuple(c.default_value); P = q('NewGeometry', out='Position'); f = q('TexNoise', None, q('VectorMath', 'MULTIPLY', P, (2.6, 2.6, 0.))); f.node.inputs['Scale'].default_value = 1.; f.node.inputs['Detail'].default_value = 3.
            v = m.node_tree.nodes.new('ShaderNodeValue'); K_.append(v.outputs[0]); v = v.outputs[0]; pool = q('MapRange', None, f, .44, .60, 0., 1., interpolation_type='SMOOTHSTEP'); wet_ = q('MixRGB', None, pool_tint(m, q, pool), (.66, .68, .71, 1.), (.34, .39, .45, 1.)); dark = q('MixRGB', None, v, (1., 1., 1., 1.), wet_)
            m.node_tree.links.new(q('MixRGB', None, 1., src, dark, blend_type='MULTIPLY'), c); e = I['Emission Strength']
            if e.is_linked: m.node_tree.links.new(q('Math', 'MULTIPLY', e.links[0].from_socket, q('MapRange', None, v, 0., 1., 1., .22)), e)
            for name, to_ in (('Coat Weight', 1.), ('Coat IOR', 1.45), ('Coat Roughness', q('MapRange', None, pool, 0., 1., .13, .012))):
                s = I[name]; was = s.links[0].from_socket if s.is_linked else s.default_value; m.node_tree.links.new(q('MapRange', None, v, 0., 1., was, to_), s)
        print('SOAK', len(K_), 'materials', flush=True)
    def pose(t):
        if not done: done.append(1); build()
        for o in K_: o.default_value = level(t)
    S.live(pose)
HEN_SIZE = .00104      # board units per pixel of her cut-out (760 x 700, feet at 660): she is .57 tall
def hen_track():
    """for compose/hen.py on the Mac: out/take_city/hen.json, for every picture of the take in which she can be seen, five times inside the shutter: the corners of her upright cut-out and of its shadow on the ground (0..1 of the picture), which picture of the walk"""
    import json; C, T, N = path(); ref = rad(LOOK2 + .5); r = Vector((math.sin(ref), -math.cos(ref), 0)); up = Vector((0, 0, 1)); a, e = rad(-99.), rad(43.); fall = Vector((-math.cos(a), -math.sin(a), 0)) / math.tan(e); out_ = {}; k = HEN_SIZE; per = math.dist(off(29.27, .5)[:2], off(29.27, -.5)[:2]) / (30.906 * k)      # pictures of the walk per unit of way, so that a planted foot stays where it is; 31 = the one on which she stands on both feet
    for f in range(round(HEN[0] * 14) - 10, round(HEN[1] * 14)):
        rows = []
        for j in range(5):
            t = (f + .25 * (j / 2 - 1)) / 14; p = Vector(hen(t)); c, m, l = tuple(C(t)), tuple(T(t)), float(N(t)[0]); q = lambda v: [round(x, 6) for x in seen(c, m, l, v)[:2]]; d = seen(c, m, l, p)[2]
            if d < .3: rows = []; break
            card = [p + r * 380 * k * s_ + up * h * k for s_, h in ((-1, 660), (1, 660), (1, -40), (-1, -40))]; shade = [p + r * 380 * k * s_ + fall * h * k for s_, h in ((-1, 660), (1, 660), (1, -40), (-1, -40))]; rows.append(dict(card=[q(v) for v in card], shade=[q(v) for v in shade]))
        if rows and (min(x for w in rows for x, _ in w['card'] + w['shade']) < 1 and max(x for w in rows for x, _ in w['card'] + w['shade']) > 0): out_[f] = dict(step=round(31.4 + (paces(f / 14) - MIDDLE) * per, 3), sub=rows)
    os.makedirs(os.path.join(OUT, 'take_city'), exist_ok=True); json.dump(dict(take='D', fps=30, handle=HANDLE, frames=out_), open(os.path.join(OUT, 'take_city', 'hen.json'), 'w'), separators=(',', ':')); print('HEN', len(out_), 'frames', min(out_), max(out_), 'pictures per frame %.2f' % (per * PACE / 14))
if __name__ == '__main__': hen_track() if sys.argv[1:2] == ['hen'] else check()
