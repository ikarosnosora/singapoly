import sys, os; [sys.path.append(p) for p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), d) for d in ('../models', '../fx', '.', '..')) if p not in sys.path]
"""C, 34 beats: from Changi along the coast to the harbour, the cabin on its card, one long low leap over the strait to Sentosa, two pictures on the beach, and on the way back over the water.
The pieces travel alone (22:40): the backpack's turn from Changi to the pool; the shoe is on the beach before us, for the picture of the two; then the durian comes over the water, meets the peacock and goes on to Chinatown by itself.
23:20 (final): the harbour card stands on tile 16, not 19: from there the strait is wide, and the camera can go low behind the leap.
Everything here is a pure function of t in beats. The camera is one rail: places, targets, and the speed at each of them, joined so that speed and turning never jump."""
from film import *
from fx import event
import coast as CO, joints as J
from coast import S_, gauss, Lag, leaps, flesh, fruit, tumble, wheel, rock, STEP, K, rad, seen
from mathutils import Vector
from models import peacock as PV
import numpy as np
BEATS = 34
class Rail:
    """knots (t, value) or (t, value, speed): quintic pieces with the given speed and no acceleration at the knots; a speed that is not given is taken from the neighbours"""
    def __init__(s, *k):
        s.t = [q[0] for q in k]; s.p = [np.array(q[1], float) for q in k]; n = len(k); s.v = []; s.a = [np.array(q[3], float) if len(q) > 3 else np.zeros(len(q[1])) for q in k]
        for i, q in enumerate(k):
            if len(q) > 2: s.v.append(np.array(q[2], float)); continue
            a, b = max(0, i - 1), min(n - 1, i + 1); da, db = s.t[i] - s.t[a], s.t[b] - s.t[i]; va = (s.p[i] - s.p[a]) / da if da else None; vb = (s.p[b] - s.p[i]) / db if db else None
            s.v.append(vb if va is None else va if vb is None else (va * db + vb * da) / (da + db))
    def __call__(s, t):
        if t <= s.t[0]: return s.p[0] + s.v[0] * (t - s.t[0])
        if t >= s.t[-1]: return s.p[-1] + s.v[-1] * (t - s.t[-1])
        i = max(j for j in range(len(s.t) - 1) if s.t[j] <= t); h = s.t[i + 1] - s.t[i]; u = (t - s.t[i]) / h; a, b, v, w = s.p[i], s.p[i + 1], s.v[i] * h, s.v[i + 1] * h; d = b - a; e, g = s.a[i] * h * h, s.a[i + 1] * h * h
        return a + v * u + .5 * e * u * u + (10 * d - 6 * v - 4 * w - 1.5 * e + .5 * g) * u ** 3 + (-15 * d + 8 * v + 7 * w + 1.5 * e - g) * u ** 4 + (6 * d - 3 * v - 3 * w - .5 * e + .5 * g) * u ** 5
# ------------------------------------------------------------------ the beats
CARD1, HOLD1 = 5., 4.; CARD2, HOLD2 = 14., 7.5; TURNS = (19.,); CARD3, END3 = 26.5, 30.7
PORT = 16; RP = ring(PORT); N1 = Vector((.375, -.927, 0))      # the harbour card looks to the south-east, towards the lens
LEAP = (12., 14.)                                                      # over the strait
BEACH = (-4.86, -6.28); H2 = 200.                                      # the loose tile on the sand, its coloured strip away from us
AS1, AS2, W2 = -.36, -.20, 2.35                                        # how far the cards stand aside of the piece; width of the pack
WIDER = (.305, .080)                                                   # the tile for the two is this much longer to the left and to the right
RUN = (1.3, 4.15)
def lead(t):
    """the place the backpack is at, without its hops: tile, smoothed over a third of a beat"""
    k = [(0, .9), (.6, .9), (1., 2.3), (1.5, 4.2), (2., 6.1), (2.5, 8.), (3., 9.9), (3.5, 11.8), (4., 13.6), (5., PORT), (9., PORT)]; g = lambda x: next(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in zip(k, k[1:]) if x <= b[0]) if 0 < x < 9 else .9 if x <= 0 else float(PORT)
    w = [(i * .06, math.exp(-(i * .06 / .34) ** 2)) for i in range(-14, 15)]; return sum(g(t + d) * q for d, q in w) / sum(q for _, q in w)
def road(q):
    """the ring without its small corners: place and outward direction"""
    def mean(f, wide, step): w = [(i * step, math.exp(-(i * step / wide) ** 2)) for i in range(-9, 10)]; R = [(f(ring(q + d)), g) for d, g in w]; n = sum(g for _, g in R); return [sum(v[k] * g for v, g in R) / n for k in (0, 1)]
    x, y = mean(lambda r: r[:2], 1.1, .25); nx, ny = mean(lambda r: (-math.sin(r[2]), math.cos(r[2])), 3.4, .75); m = math.hypot(nx, ny); return Vector((x, y, 0)), Vector((nx / m, ny / m, 0))
def off(tile, side=0.): x, y, h = ring(tile); return (x - math.sin(h) * side, y + math.cos(h) * side)
def rail():
    a, d = J.A3_C, J.C_D; f1 = lambda d_, side, up: tuple(Vector((RP[0], RP[1], 0)) + N1 * d_ + Vector((-N1.y, N1.x, 0)) * side + Vector((0, 0, up)))
    n2 = Vector((math.sin(rad(H2)) * -1, math.cos(rad(H2)), 0)); f2 = lambda d_, side, up: tuple(Vector((*BEACH, 0)) + n2 * d_ + Vector((-n2.y, n2.x, 0)) * side + Vector((0, 0, up)))
    F1, V1, M1 = f1(5.05, AS1 + .10, 2.10), (-.10, .05, .01), f1(-.3, AS1 + .02, 1.98)
    C = Rail((0, a['cam'][0], a['speed']), (1.15, (12.75, -2.0, 1.25)), (2.2, (10.6, -5.9, 1.0)), (6.3, F1, V1), (10.75, f1(4.75, AS1 + .16, 2.10), (.10, .40, -.12)),
             (12., (1.70, -6.35, .86)), (12.5, (.83, -5.72, .55)), (13., (-.22, -5.74, .48)), (13.5, (-1.27, -6.62, .60)), (14., (-2.30, -7.86, .98)), (14.6, (-3.05, -9.45, 1.55)), (15.3, f2(4.42, AS2 + .06, 1.95), (-.10, .02, .01)), (23.3, f2(4.20, AS2 - .04, 1.96), (-.05, .02, 0)),
             (24.6, f2(4.16, AS2 - .05, 1.96), (-.02, .0, 0)), (26.6, f2(4.60, -.87, 1.48), (-.02, .04, 0)), (31.2, f2(4.46, -.88, 1.46), (0, .10, .04)), (34, d['cam'][0], d['speed']))
    M2 = f2(-.4, AS2, 1.72); M3 = f2(.14, -.88, 1.34)
    T = Rail((0, a['cam'][1], a.get('aim_speed', (0, 0, 0))), (1.15, (9.9, .75, .75)), (2.2, (8.1, -3.0, .75)), (6.3, M1, (0, 0, 0)), (10.75, M1, (0, 0, 0)),
             (12., (-1.05, -4.45, .98)), (12.6, (-2.00, -4.95, 1.0)), (13.2, (-3.10, -5.48, 1.03)), (13.8, (-4.32, -6.04, 1.06)), (14.4, (-4.92, -6.18, 1.30)), (15.3, M2, (0, 0, 0)), (23.3, M2, (0, 0, 0)), (24.6, M2, (0, 0, 0)), (26.6, M3, (0, 0, 0))      # the lens waits until the durian is in the air and finds the peacock with it
            , (31.2, M3, (0, 0, 0)), (34, d['cam'][1], d['aim_speed']))
    def on(rail_, how, stop):
        def f(t):
            if t >= RUN[1]: return last(t) if t < 6.3 else rail_(t)
            w = S5(RUN[0] - 1.1, RUN[0] + .9, t); p = rail_(t)
            if w <= 0: return p
            q, n = road(lead(t)); tan = Vector((n.y, -n.x, 0)); return p * (1 - w) + np.array(how(q, n, tan, t)) * w
        x, h = RUN[1], .04; q_ = [f(x - k * h) for k in (3, 2, 1)]; v = (q_[2] - q_[0]) / (2 * h); e = (q_[2] - 2 * q_[1] + q_[0]) / (h * h); last = Rail((x, q_[2] + v * h + .5 * e * h * h * 1., v + e * 2 * h, e), (6.3, *stop)); return f      # leaves the road where it is, with the speed it has
    sway = lambda t: S5(1.2, 5.2, t)      # first the lens runs ahead of the bag, then the bag overtakes it
    return on(C, lambda q, n, k, t: q + n * (3.05 + .9 * sway(t)) + k * (2.3 - 3.3 * sway(t)) + Vector((0, 0, .80 + .6 * sway(t))), (F1, V1)), on(T, lambda q, n, k, t: q + k * (.44 - .10 * sway(t)) + Vector((0, 0, 1.08 + .10 * sway(t))), (M1, (0, 0, 0)))
S5 = lambda a, b, x: (lambda u: u ** 3 * (10 - 15 * u + 6 * u * u))(clamp((x - a) / (b - a)))
# ------------------------------------------------------------------ the pieces
class Way:
    """a chain of hops (leave, land, place, height) from a first place. place = ('r', tile, side) on the ring or (x, y, z)"""
    def __init__(s, first, *hops, squash=.2, coil=.12): s.P = [first] + [h[2] for h in hops]; s.J = [(h[0], h[1], i, i + 1, h[3]) for i, h in enumerate(hops)]; s.sq, s.co = squash, coil
    def spot(s, q): return Vector((*off(q[1], q[2]), L.GROUND + .130)) if q[0] == 'r' else Vector(q)
    def __call__(s, t):
        k, up, tall, fore, air = leaps(t, s.J, s.sq, s.co) if s.J else (0, 0, 1, 0, 0); i = min(int(k), len(s.P) - 1); u = k - i; a = s.P[i]; b = s.P[min(i + 1, len(s.P) - 1)]
        p = s.spot(('r', a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)) if a[0] == b[0] == 'r' else s.spot(a).lerp(s.spot(b), u); return p + Vector((0, 0, up)), tall, fore, air
    def loose(s): return lambda t: (lambda q: (q[0].x + q[0].y, q[0].z))(s(t))
class Head:
    """where the nose points, radians, 0 = towards -y: (moment at which it is there, angle, beats the turn takes)"""
    def __init__(s, first, *k):
        s.a = first; s.k = []; a = first
        for t, b, d in k: b = a + (b - a + math.pi) % math.tau - math.pi; s.k.append((t, b - a, d)); a = b
    def __call__(s, t): return s.a + sum(d * S_(m - w, m, t) for m, d, w in s.k)
to = lambda p, q: math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi / 2
def longer(tile, left, right):
    """a loose tile for two: only the straight part grows; the corners, the wire and the depth of the strip stay as they are. left, right as the camera on the beach sees them"""
    e = (left + right) / 2; me = tile.data = tile.data.copy(); W = STEP * .90 - .115; lx = .5 * W - .06
    for v in me.vertices: v.co.x += e * clamp(v.co.x / lx, -1, 1)
    me.update()
    for i, m in enumerate(me.materials):      # the shade of the glaze follows the longer field
        if not m.name.startswith('enamel-ivory'): continue
        m = me.materials[i] = m.copy(); n = 0
        for q in m.node_tree.nodes:
            if q.type == 'VECT_MATH' and q.operation == 'MULTIPLY' and abs(q.inputs[1].default_value[0] - 2 / W) < 1e-4: q.inputs[1].default_value[0] = 2 / (W + 2 * e); n += 1
        assert n == 1, n
    a = tile.rotation_euler.z; k = (left - right) / 2; tile.location.x += k * math.cos(a); tile.location.y += k * math.sin(a); return 2 * e
@shot(201, beats=34, light='day', name='C', sky=[(0, 'morning'), (20, 'day')])
def take_c(S):
    LITE = os.environ.get('LITE') == '1'; S.city(skip=tuple(k.split('.')[0] for k in L.PLACE if k not in ('sentosa',)) if LITE else ('skyhelix',))      # the white mast of the SkyHelix stood right in the way of the lens (critics 41)
    from fx import jet; jet.board(S)      # the Merlion's water, as in H; only frames 48..70
    import take_changi as TC, dice
    if not LITE: TC.world(S)      # the airport where A3 has it
    CO.trees(S, 9.2, 13.5, -6.5, 2.2); S.clear(-3.1, -1.6, -7.0, -5.7, what=None); S.clear(-1.9, 2.4, -5.7, -4.35, what=('green', 'palm', 'coconut', 'tree')); S.clear(-1.5, 1.4, -4.3, -2.9, what=('fab.',));      # nothing green between the lens and the harbour tile
    q0, q1 = TC.die_rest(); five = dice.die(5); five.location, five.scale = q0, (.5,) * 3; five.rotation_euler = q1      # the throw of A3 lies where it lay
    shoe, bag, dur = CO.cast(S, 'shoe'), CO.cast(S, 'backpack'), CO.cast(S, 'durian')
    # ---- the beach: a tile lies where the sand is free
    beach = Vector((*BEACH, 0)); n2 = Vector((-math.sin(rad(H2)), math.cos(rad(H2)), 0)); r2 = Vector((-n2.y, n2.x, 0)); at2 = lambda k, o, z=0.: tuple(beach + r2 * k + n2 * o + Vector((0, 0, z)))
    PK = (-1.22, .52); e = bpy.data.objects.get('sentosa'); gone = 0
    if e:
        M = e.matrix_basis
        for o in e.instance_collection.all_objects:
            if o.type == 'MESH' and o.name.split('.')[0] in ('palawan-bridge', 'lookout-short', 'lookout-link', 'lookout-tall', 'string-lights', 'light-hooks'): o.hide_render = True; continue      # the small island in the lagoon is where the peacock lives
            if o.type != 'MESH' or o.name.split('.')[0] not in ('volleyball', 'beach-sail', 'umbrella', 'lounger', 'shrub', 'guard-chair', 'cafe-set'): continue
            c = M @ (o.matrix_basis @ Vector(sum((Vector(q) for q in o.bound_box), Vector()) / 8)); q = c - beach; k, w = q.x * r2.x + q.y * r2.y, q.x * n2.x + q.y * n2.y
            if abs(k) < 1.25 and -.75 < w < .95 or abs(k - PK[0] + .2) < .75 and abs(w - PK[1]) < .5: o.hide_render = True; gone += 1
    print('beach cleared', gone, flush=True); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    def sand(x, y, top=.30):      # the height of the ground on Sentosa
        hit, p, *_ = bpy.context.scene.ray_cast(dg, Vector((x, y, top)), Vector((0, 0, -1))); return p.z if hit else .1
    ZT = max(sand(*at2(a, b)[:2]) for a in (-.3, 0, .3) for b in (-.2, .1)) - .036; on = ZT + .095      # pressed a little into the sand, so that it lies and does not hover
    print('sand', ZT, flush=True)
    # ---- the two cards
    C, T = rail(); c1, c2 = C(8.5), C(19.)
    one_ = event.Card(S, 'sentosa/15', tile=PORT, at=CARD1, hold=HOLD1, face=tuple(c1[:2]), behind=.36, aside=AS1, arc=.15)
    two = event.Card(S, 'sentosa/16', tile=20, at=CARD2, hold=HOLD2, face=tuple(c2[:2]), behind=.40, place=(*BEACH, ZT, H2), width=W2, aside=AS2); two.tw += longer(two.tile, *WIDER); two.home = (*two.tile.location[:2], two.heading); two.swap('sentosa/18', TURNS[0])      # the card itself stands where it stood
    # ---- the one that lives there has a tile of its own
    z3 = max([.075] + [sand(*at2(PK[0] + a, PK[1] + b)[:2]) for a in (-.3, 0, .3) for b in (-.25, 0, .25)]) - .046; c3 = C(29.)
    own = event.Pop(S, 'sentosa/19', tile=19, at=CARD3, until=END3, side=-.30, width=1.50, aside=.42, wait=.2, face=tuple(c3[:2]), place=(*at2(*PK)[:2], z3, H2), light=.8); own.sway = lambda u: 5.5 * event.smo(.5, 1.6, u) * math.sin((u - .5) * 1.5)      # the foil card is turned in the light, slowly to one side and back
    # Bring the loose tile under the bird, keeping the card hinge, the
    # peacock's mark and every landing on the other tile where they were.
    from models.sentosa import tile_footing
    own.home = (*at2(PK[0]-.45, PK[1]-.134)[:2], own.heading)
    own.tile.location.xy = own.home[:2]
    tile_footing(two.tile, e, 23, WIDER)
    tile_footing(own.tile, e, 41)
    # ---- whose turn it is: the backpack to the pool, the shoe only where it stands and leaves, the durian from 27 on
    j = J.A3_C['pieces']; z = J.C_D['pieces']; r = lambda tile, side=0.: ('r', tile, side); w1 = .07; b2 = lambda k, o: (*at2(k, o)[:2], on)
    SH, BG = b2(-.433, .055), b2(.208, -.01); away_ = (*at2(2.0, .30)[:2], .25)
    ws = Way(SH, (23.9, 24.65, away_, .95))      # on the beach before anybody; it leaves when the pack is back in its tile, after the bag
    wb = Way(r(*j['backpack'][:2]), (.12, 1.0, r(2.4), 1.24), (1.08, 1.5, r(4.2), .45), (1.58, 2., r(6.1), .45), (2.08, 2.5, r(8.), .45), (2.58, 3., r(9.9), .45), (3.08, 3.5, r(11.8), .45), (3.58, 4., r(13.6), .45), (4.1, 5., r(PORT, w1), .85),
             (*LEAP, BG, .84), (23.45, 24.2, away_, .95), squash=.26, coil=.17)
    D1 = 18.02; wd = Way((*off(18.3, .85), .12), (24.2, 25.5, b2(.225, -.03), 1.25), (26.1, 26.5, b2(.225, .06), .10), (31.5, 32.9, r(*z['durian'][:2]), 1.35), squash=.10, coil=.06); hub = .33 * K
    laces, straps = Lag(ws.loose(), -.6, 34.6, 1.9, .16, 140), Lag(wb.loose(), -.6, 34.6, 1.3, .22, 140)
    along = lambda tile: ring(tile)[2] + math.pi / 2; face1, face2 = one_.yaw, two.yaw; q = lambda k, i: rad(k * i)
    deg = lambda *k: Head(0., *[(a, rad(b) if not isinstance(b, tuple) else b[0], c) for a, b, c in k])      # against the way the road goes: 0 along it, about -55 = to the card on the beach, 125 = to the lens, 30 = to the left
    way_in = to(wd.spot(wd.P[0]), wd.spot(wd.P[1]))      # the durian flies nose first, then hd turns it from there
    toC = math.degrees(two.yaw - along(PORT)); hs = toC + 14.      # nose to the lens, a little to the picture
    fly = to(wb.spot(wb.P[-3]), b2(.28, .06)); d5 = lambda x: (x - along(PORT) + math.pi) % math.tau - math.pi
    hb = deg((6.4, (d5(one_.yaw + rad(158)),), .6), (12., (d5(fly),), .7), (14.9, (d5(two.yaw + rad(168)),), .8), (24.0, (d5(two.yaw + rad(95)),), .4))
    hd = deg((26.5, (along(D1) + rad(30) - way_in,), .5), (31.35, (along(D1) - rad(70) - way_in,), .4), (32.9, (along(z['durian'][0]) - way_in,), .8))      # it comes over the water facing us, then turns to the bird
    def way_tile(w, t):
        k, *_ = leaps(t, w.J, .2, .12); i = min(int(k), len(w.P) - 1); a = w.P[i]; b = w.P[min(i + 1, len(w.P) - 1)]; return a[1] + (b[1] - a[1]) * (k - i)
    bird = PV.build('rest'); d_ = r2 * math.cos(rad(-14)) + n2 * math.sin(rad(-14)); PB = at2(PK[0] - .58, PK[1] - .06)[:2]; zb = own.t0; bird.location = (*PB, zb); bird.rotation_euler = (0, 0, math.atan2(d_.y, d_.x) + math.pi / 2); bird.scale = (.72,) * 3; S.track(bird, *[o for o in bird.children_recursive if o.get('piece_part') in ('head', 'crest') or (o.type == 'MESH' and o.data.shape_keys)])      # it lives here
    parts = {k: [o for o in (k, *k.children_recursive) if not o.hide_render] for k in (shoe, bag, dur)}; away = lambda k, on: [setattr(o, 'hide_render', on) for o in parts[k]]      # somewhere else on the board
    crown = next(o for o in bird.children_recursive if o.get('piece_part') == 'head')
    up = lambda t, a, b, k=1.: k * (S_(a, a + .45, t) - S_(b, b + .5, t))      # leaning back to look up at the card
    from fx import life; rope, haul = life._line(S)      # the cabins between the harbour and the island: slow, all the time
    def act(t):
        one_.pose(t); two.pose(t); own.pose(t); haul(-3.2 + (t - 11.) * .62)
        # the shoe: stays at Changi, then it is the one that was on the beach before us
        away(shoe, 4.6 < t < 11.5 or t > 24.7)
        if t < 5.3: S.set(shoe, (*off(*j['shoe'][:2]), L.GROUND + .130), along(j['shoe'][0]) + rad(j['shoe'][2])); flesh(shoe, 0, 0, 0, 1., lag=(.02 * math.sin(t * 2.2) * S_(.1, .6, t), 0))
        else:
            p, tall, fore, air = ws(t); look = up(t, 14.7, 22.7, 6); S.set(shoe, (p.x, p.y, p.z + (two.give(t) if 13.9 < t < 23.85 else 0.)), along(PORT) + rad(hs) + rad(75) * S_(23.45, 23.9, t), pitch=-fore * .45 * air + look * .5); flesh(shoe, fore * (1 - .45 * air) - look, 2.2 * math.sin(t * 2.1) * air, 0, tall, lag=laces(t))
        # the bag: its turn
        away(bag, t > 24.25)
        p, tall, fore, air = wb(t); h = along(way_tile(wb, t)) + rad(j['backpack'][2]) * (1 - S_(-.2, .2, t)) if t < 5.02 else along(PORT) + hb(t) - hb(5.02); look = up(t, 6.1, 9.9, 6) + up(t, 15.1, 22.5, 6)
        p.z += one_.give(t) if 4.9 < t < 11.95 else two.give(t) if 13.95 < t < 23.4 else 0.
        S.set(bag, tuple(p), h, pitch=-fore * .35 * air + look * .3)
        flesh(bag, fore * .6 - look * .8, 3 * math.sin(t * 1.7 + 1) * air, 0, tall, lag=straps(t))
        bird.location.z = zb + own.give(t)
        PV.look(bird, clamp((t - 27.) * .8, 0, .62)); crown.rotation_euler.x -= rad(15) * S_(27.2, 27.8, t) * (1 - S_(30.9, 31.4, t))
        # the durian: stays at Changi, then its turn. It comes over the water head over heels, once round
        away(dur, 4.6 < t < 24.15)
        if t < 20: S.set(dur, (*off(*j['durian'][:2]), L.GROUND + .130), along(j['durian'][0]) + rad(j['durian'][2]), roll=1.6 * gauss(t - .5, .2)); fruit(dur, nod=-5 * gauss(t - .5, .2))
        else:
            p, tall, fore, air = wd(t); look = up(t, 27.1, 30.7, 5); q = clamp((t - 24.24) / 1.24); th = -math.tau * (1 - q); w = max(0., (t - 25.5) * BEAT / FPS); a = way_in + hd(t)
            if 0 < q < 1: k_ = Vector((math.sin(a), -math.cos(a), 0)) * math.sin(th) + Vector((0, 0, math.cos(th))); p += Vector((0, 0, hub)) - k_ * hub      # turns about its middle
            S.set(dur, tuple(p), a, pitch=-math.degrees(th) if 0 < q < 1 else -fore * .5 * air, roll=4 * math.exp(-5 * w) * math.sin(14 * w) if t < 30. else 0.); fruit(dur, tall, look * -.9, 0, 0, nod=-fore * .8 - look)
        c, m = C(t), T(t); f_ = seen(tuple(c), tuple(m), 35, wb(t)[0].lerp(wd(t)[0], S_(23.9, 24.9, t)) + Vector((0, 0, .35)))[2]; K_ = (S_(5.4, 6.1, t) * (1 - S_(10.0, 10.8, t)), S_(14.4, 15.1, t) * (1 - S_(22.5, 23.3, t)), S_(26.7, 27.3, t) * (1 - S_(30.7, 31.4, t))); fo = f_ + sum((seen(tuple(c), tuple(m), 35, Vector(e.middle()))[2] - f_) * k for e, k in zip((one_, two, own), K_)); fo += (seen(tuple(c), tuple(m), 35, Vector(J.A3_C.get('focus', (10.45, 2.3, .6))))[2] - fo) * (1 - S_(.1, .9, t))
        S.cam(tuple(c), tuple(m), 35, fstop=16 + 10 * S_(.3, 1.4, t) * (1 - S_(33, 34, t)) - 17 * max(K_), focus=fo)
    act.C, act.T = C, T; return act
def check(step=1 / 14):
    """speed in units per beat and turning in degrees per beat, frame by frame; the biggest change from one frame to the next. python shots/take_c.py"""
    C, T = rail(); P = [np.array(C(i * step)) for i in range(-4, 34 * 14 + 5)]; D = [np.array(T(i * step)) - p for i, p in zip(range(-4, 34 * 14 + 5), P)]; D = [d / np.linalg.norm(d) for d in D]; V = [np.linalg.norm(b - a) / step for a, b in zip(P, P[1:])]; W = [math.degrees(math.acos(min(1, float(a @ b)))) / step for a, b in zip(D, D[1:])]
    for i in range(4, len(V), 7): yaw = lambda d: math.degrees(math.atan2(d[1], d[0])); print(f'{(i - 4) * step:5.1f}  place {P[i][0]:6.2f} {P[i][1]:6.2f} {P[i][2]:5.2f}  speed {V[i]:5.2f}  turning {W[i]:6.1f}  yaw {yaw(D[i]):7.1f} pitch {math.degrees(math.asin(D[i][2])):5.1f}')
    print('biggest change per frame: speed %.2f, turning %.1f' % (max(abs(a - b) for a, b in zip(V, V[1:])), max(abs(a - b) for a, b in zip(W, W[1:]))), 'lowest', min(p[2] for p in P))
if __name__ == '__main__': check()
