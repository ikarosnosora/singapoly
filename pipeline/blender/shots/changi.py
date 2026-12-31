"""The box, the island rising, the island from above, and the Changi tile: shots 1 (+ still 1-still), 6, 11, 12, 43 (43-on, 43-off, 43-mask + 43-tiles.json), 53, 84.
LITE=1 ./shot 11 strip   leaves out everything but the ring, the ground and the neighbours, for judging the acting."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try: import probe      # the test file also registers a shot 11; loading it first lets this one win
except ImportError: pass
from film import *
from fx import impact
import numpy as np, island, pieces, durian as dur_model
LITE = bool(os.environ.get('LITE'))
D = math.degrees; Rd = math.radians

# ---------- tools
def K(t, *P):
    """pose to pose. P = (time, value[, ease into this key]); every key is a real stop unless its ease says otherwise. ease: io (default), out, in, lin, or a number = io with that power"""
    if t <= P[0][0]: return P[0][1]
    for a, b in zip(P, P[1:]):
        if t < b[0]:
            u = (t - a[0]) / (b[0] - a[0]); e = b[2] if len(b) > 2 else 2.2; w = u if e == 'lin' else out(u, 2.6) if e == 'out' else inn(u, 2.2) if e == 'in' else io(u, e)
            return mixv(a[1], b[1], w) if hasattr(a[1], '__len__') else a[1] + (b[1] - a[1]) * w
    return P[-1][1]
def ring_down(t, f=3., d=5.):
    """what is left of a knock t beats ago: 1 at once, then swinging out"""
    return 0. if t < 0 else math.exp(-d * t) * math.cos(TAU * f * t)
def act(root, fore=0., lean=0., turn=0., stretch=1., swing=0., high=0.):
    """shoe or bag, free pose: fore - = nose up, lean = sideways, turn = the body on its foot (degrees), swing = laces / flap / strap. Same joints as pieces.pose"""
    q = {o['piece_part']: o for o in root.children_recursive if 'piece_part' in o}; b, a = q['base'], q['action']; bank = min(1, high / .14)
    b.rotation_euler = (Rd(fore) * .44 * bank, Rd(lean) * .48 * bank, 0); b.location.z = high; a.rotation_euler = (Rd(fore), Rd(lean), Rd(turn)); w = stretch ** -.46; a.scale = (w, w, stretch); pieces._seat(b, a, root['piece'])
    if 'bow' in q: q['bow'].rotation_euler = (-swing * .5, swing * .25, -swing * .32); q['tongue'].rotation_euler.x = swing * .034
    if 'flap' in q:
        q['flap'].rotation_euler.x = -.054 * max(0, swing)
        for s in (-1, 1): q['strap' + str(s)].data.shape_keys.key_blocks['Swing'].value = max(-.65, min(1, swing * (.92 + .08 * s) + s * lean * .01))
def hop_arc(u): return 4 * u * (1 - u) if 0 < u < 1 else 0.

class wide_sea:
    """while the island is being built, its height field and its water run on to the horizon: the same number of points, the outer ones further and further apart. One sea, one material, no edge"""
    def __init__(s, reach=1500., m=44): s.reach, s.m = reach, m
    def __enter__(s):
        me = s
        class N:
            def __getattr__(_, k): return getattr(np, k)
            def linspace(_, a, b, n, *r, **k):
                if n not in (1120, 680, 700, 425): return np.linspace(a, b, n, *r, **k)
                x = np.linspace(a, b, n - 2 * me.m); h = x[1] - x[0]; lo, hi = 1.0001, 3.
                for _ in range(60): q = (lo + hi) / 2; lo, hi = (q, hi) if h * (q ** (me.m + 1) - q) / (q - 1) < me.reach else (lo, q)
                e = h * np.cumsum(lo ** np.arange(1, me.m + 1)); return np.concatenate([a - e[::-1], x, b + e])
        island.np = N()
    def __exit__(s, *a): island.np = np
NEAR = ('stadium', 'airport', 'mosque', 'hdb')
def city(S, skip=(), sea=True, near=NEAR):
    skip = tuple(skip) + (tuple({k.split('.')[0] for k in L.PLACE} - set(near)) if LITE else ())
    if sea:
        with wide_sea(): O = S.city(skip=skip)
    else: O = S.city(skip=skip)
    return O
def mow(S, x0, x1, y0, y1):
    """takes the planting out of a rectangle (it is named green.0000, so Stage.clear does not find it by kind)"""
    for o in S.objs:
        if o.name.startswith('green') and x0 <= o.location[0] <= x1 and y0 <= o.location[1] <= y1: o.hide_render = True
def far(S): S.C.data.clip_end = 5000

# ---------- 1 · the box
SH = 1.14
def carton(S):
    import carton as C
    b, l = C.base(), C.lid(); S.track(b, l); inner = C.white()
    # an empty tray: warm grey board, its walls throw their shadow across the floor. The dark comes last, from the lid
    grey = mat('tray-inside', '#A8977F', rough=.8, bump=.12, bump_scale=30, spec=.15, ao=.95, ao_dist=2.2)
    for i, m in enumerate(b.data.materials):
        if m == inner: b.data.materials[i] = grey
    n = inner.node_tree.nodes; k = inner.node_tree.links; bs = n['Principled BSDF']; src = bs.inputs['Base Color'].links[0].from_socket; h = n.new('ShaderNodeHueSaturation'); k.new(src, h.inputs['Color']); k.new(h.outputs[0], bs.inputs['Base Color'])
    return b, l, h
def paper(S):
    """the yellow paper as a real sheet: takes the shadow of the box"""
    m = mat('desk-paper', '#FFC21A', rough=.9, spec=.12, ao=0, bump=.05, bump_scale=9); return box((300, 300, .1), (0, 0, -.1), m, r=0, name='paper')
def seat(l, dz=0., px=0., py=0., yaw=0., at_=(0, 0)):
    """lid on the box: dz = lift, px / py = tilt in degrees about x / y, turning about the point at_ of its rim"""
    R = Euler((Rd(px), Rd(py), Rd(yaw))).to_matrix(); p = Vector((*at_, 0)); q = p - R @ p; l.location = (q.x, q.y, SH + q.z + dz); l.rotation_euler = (Rd(px), Rd(py), Rd(yaw))
TILT, TURN, BOXLENS = 58, 30, 30      # the camera looks down on the box this steeply, and past its left front corner (degrees): the corner that lifts is the one nearest to us. The box fills the width; above it there is room for the lid
def box_cam(y=.585, side=.045):
    """how far away the box just fits between the two sides of the picture, its middle at the height y"""
    a, b = Rd(TILT), Rd(TURN); F = Vector((math.sin(b) * math.cos(a), math.cos(b) * math.cos(a), -math.sin(a))); R = Vector((math.cos(b), -math.sin(b), 0)); U = R.cross(F); O = [Vector((x, q, z)) for x in (-14.35, 14.35) for q in (-8.85, 8.85) for z in (0, 2.8)]; d, sx, sy = 40., 0., 0.; k = BOXLENS / 36
    for _ in range(60):
        C = -F * d - R * sx - U * sy; P = [((o - C).dot(R) / (o - C).dot(F) * k * 16 / 9, (o - C).dot(U) / (o - C).dot(F) * k) for o in O]; x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
        d *= ((x1 - x0) / (1 - 2 * side)) ** .7; sx -= (x0 + x1) / 2 * d / k * 9 / 16 * .8; sy -= ((y0 + y1) / 2 + y - .5) * d / k * .8
    return C, F, R, U
def box_shot(S, still=False):
    sun('day'); paper(S); b, l, dark = carton(S); CAM, F, R, U = box_cam(); TGT = CAM + F * 40
    def pic(y, d): return tuple(CAM + F * d - U * ((y - .5) * 36 / BOXLENS * d))      # the point that far in front of the lens, at this height of the picture
    def knock(t, up, tilt):      # one push from inside: up at once, falls back, two small taps
        if t < 0: return 0., 0.
        u = t / .34; v = (t - .34) / .15; w = (t - .49) / .08; k = hop_arc(u) + .16 * hop_arc(v) + .03 * hop_arc(w); return up * k, tilt * k
    def at(t):
        if still: t = -1.
        s = t + .035      # the sound is the push itself: the lid is already on its way on the frame of the hit
        z1, a1 = knock(s, .0, 2.0); z2, a2 = knock(s - 1, .85, 1.)
        # the first one only lifts the corner next to us: the rim turns on the opposite corner
        if s < 1: seat(l, 0, -a1 * .62, a1 * .55, 0, (14.3, 8.8)); jolt = 0.
        elif s < 2: seat(l, z2, -a2 * 1.5, a2 * 1.1, 0, (0, 0)); jolt = .10 * hop_arc((s - 1) / .2)
        else:
            u = s - 2; jolt = .16 * hop_arc(u / .22) + .03 * hop_arc((u - .22) / .1)      # the tray kicks too
            # blown off: up into the empty half of the picture, the near corner leading; hangs there for a moment, turning its white inside to us; then at the lens. Black on the last quarter beat, as the whoosh ends
            p = K(u, (0, (0., 0., SH)), (.34, pic(.27, 41.), 'out'), (1.72, pic(.5, 4.), 'in')); th = K(u, (0, 0.), (.34, -44., 'out'), (1.42, -90. - TILT, 1.5), (2, -90. - TILT)); roll = K(u, (0, 0.), (.40, 8.), (1.3, 0.))
            l.location = p; l.rotation_euler = (Matrix.Rotation(Rd(roll), 3, F) @ Matrix.Rotation(Rd(th), 3, R)).to_euler('XYZ')
        b.location.z = jolt
        S.cam(CAM, TGT, BOXLENS); S.C.data.clip_start = .05
    def light_in(t): dark.inputs['Value'].default_value = clamp((math.dist(l.location, CAM) - 10) / 17) ** 1.2      # pressed against the lens it shuts out its own light
    S.live(light_in); return at
@shot(1, beats=4, light=None)
def box_opens(S):
    from fx.duck import in_box
    return in_box(S, box_shot)
@shot(1, beats=1, light=None, still=True, name='1-still')
def box_rest(S): return box_shot(S, True)

# ---------- 11, 84 · the Changi tile. Everything is said in screen directions: face 0 = to the camera, -90 = screen left, 90 = right
TOP = L.GROUND + .130
def view(eye, compass, horizon, lens):
    """a camera by what one sees: compass = where it looks (0 north, 90 east), horizon = its height in the picture (0 top, 1 bottom). It also sets the directions every movement on this tile is measured with"""
    global EYE, AIM, LENS, C2, R2; p = math.atan((horizon - .5) * 36 / lens); a = Rd(compass); EYE, LENS = eye, lens
    AIM = (eye[0] + 3 * math.sin(a) * math.cos(p), eye[1] + 3 * math.cos(a) * math.cos(p), eye[2] + 3 * math.sin(p)); C2 = Vector((-math.sin(a), -math.cos(a), 0)); R2 = Vector((math.cos(a), -math.sin(a), 0))
# from the beach, up along the ring: the tiles come in at the lower left, carry the shoe (near), the free place (middle) and the bag (far), and swing away round the lawn
view((11.55, -.47, 1.30), -30.1, .475, 26.2)
def face(a): return math.atan2(C2.x, -C2.y) + Rd(a)
def bearing(v): return D(math.remainder(math.atan2(v[0], -v[1]) - face(0), TAU))      # the other way round: which face() looks along v
def spot(tile, side=0.): x, y, h = ring(tile); return Vector((x - math.sin(h) * side, y + math.cos(h) * side, TOP))      # side + = seaward, towards the camera
def nose(h): return Vector((math.sin(h), -math.cos(h), 0))
def gaze(r, loc, heading, up, flex):
    """up = how far it looks up in degrees (- = down). The body only bends as far as the sole still stands on its foot (flex); beyond that the whole piece rocks back on the rim. Returns the bend for act()"""
    if up <= flex: r.location = loc; r.rotation_euler = (0, 0, heading); r.scale = (.86,) * 3; return -up
    tip(r, loc, heading, -nose(heading), up - flex); return -flex
def tip(r, loc, heading, away, deg, scale=.86):
    """a piece knocked onto the rim of its foot: leans towards 'away' (a flat direction), and the rim keeps touching the tile"""
    if deg < 0: away, deg = -Vector(away), -deg
    ax = Vector((0, 0, 1)).cross(Vector((away[0], away[1], 0)).normalized()); R = Matrix.Rotation(Rd(deg), 3, ax) @ Matrix.Rotation(heading, 3, 'Z'); r.location = Vector(loc) + Vector((0, 0, .31 * scale * math.sin(Rd(deg)))); r.rotation_euler = R.to_euler('XYZ'); r.scale = (scale,) * 3
class Fruit:
    """the durian as a rolling thing: a stand (place, heading) and the piece lying in it. Foot rim and thorn tips have the same radius, so on its side it rolls like a cotton reel"""
    r = .31 * .86
    def __init__(s, S): s.S = S; s.p = S.piece('durian'); s.rig = S.track(link(bpy.data.objects.new('fruit rig', None))); s.p.parent = s.rig; s.p.rotation_mode = 'ZYX'; s.parts = {o.get('piece_part'): o for o in s.p.children_recursive}
    def put(s, loc, lie=0., spin=0., head=0., wob=(0., 0.), stem=(0., 0.), tall=1., lift=0., lean=(0., 0.)):
        """lie 90 = on its side, stem to screen right, rolling along the heading; 0 = on its foot. wob = foot rattling (degrees towards x, y), lean = body only"""
        dur_model.pose(s.p, 'stand', 0.); a = Rd(lie); s.rig.location = loc; s.rig.rotation_euler = (0, 0, head); up = s.r * math.sin(abs(a)) + s.r * math.hypot(*(math.sin(Rd(w)) for w in wob)) + lift
        s.p.location = (-.17 * math.sin(a), 0, up); s.p.rotation_euler = (Rd(wob[0]), a + Rd(wob[1]), spin); s.p.scale = (.86 * tall ** -.4, .86 * tall ** -.4, .86 * tall)
        b, st = s.parts['body'], s.parts['stem']; b.rotation_euler = (Rd(lean[0]), Rd(lean[1]), 0); b.location.z = dur_model._seat(b, 1, 1); st.rotation_euler = (Rd(stem[0]), Rd(stem[1]), 0)
class Way:
    """a path over lawn and tiles, measured in units still to go. Through the free piece of picture between the shoe and the bag, so one sees it come"""
    def __init__(s, *P):
        s.P = [Vector((*p[:2], 0)) for p in P]; F = [s.P[0] * 2 - s.P[1], *s.P, s.P[-1] * 2 - s.P[-2]]; s.Q = []
        for a, b, c, d in zip(F, F[1:], F[2:], F[3:]): s.Q += [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for u in (i / 24 for i in range(24))]
        s.Q.append(s.P[-1]); s.L = [0.]; [s.L.append(s.L[-1] + (q - p).length) for p, q in zip(s.Q, s.Q[1:])]; T, _ = L.tiles(); s.ring = [Vector(ring(i / 4)[:2] + (0,)) for i in range(-16, 13)]
    def flat(s, d):
        d = max(0., d); i = next((i for i, l in enumerate(s.L[1:]) if l >= d), len(s.L) - 2); return s.Q[i].lerp(s.Q[i + 1], (d - s.L[i]) / (s.L[i + 1] - s.L[i]))      # runs on straight beyond its first point
    def __call__(s, d):
        """place on the ground, heading for Fruit.put (stem to the right of the way it rolls)"""
        p = s.flat(d); v = s.flat(max(0, d - .02)) - s.flat(d + .02); return p, math.atan2(v.x, -v.y)
    def ground(s, p):
        """the same point on the tiles, or a step lower on the lawn; and the little jump at each kerb"""
        e = min((Vector((p.x, p.y, 0)) - r).length for r in s.ring); return Vector((p.x, p.y, TOP - .092 * io((e - .34) / .2, 1.4))), .10 * hop_arc((.76 - e) / .5)
def clearing(S, way, r=.46, far=3.6):
    """nothing grows where the durian comes rolling. Asked once, when the garden stands"""
    done = []
    def go(t):
        if done: return
        done.append(1); Q = [q for q, l in zip(way.Q, way.L) if .5 < l < far]
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.hide_render or o.name.startswith(('tile', 'ground', 'water', 'joint', 'sky', 'lawn', 'turf', 'blade')) or o.get('piece_part'): continue
            c = o.matrix_world @ (sum((Vector(q) for q in o.bound_box), Vector()) / 8); 
            if max(o.dimensions) < 2.2 and (min((Vector((c.x, c.y, 0)) - q).length for q in Q) < r or min((Vector((*o.matrix_world.translation[:2], 0)) - q).length for q in Q) < r): o.hide_render = True; print('CLEARING FRAME', o.name, flush=True)
    S.live(go)
class Plane:
    def __init__(s, S, scale=1.15):
        s.e = S.bring('airliner', scale=scale); S.track(s.e); s.k = scale; K_ = s.e.children_recursive; s.fans = [S.track(o) for o in K_ if 'fan' in o.name]; [setattr(o, 'hide_render', True) for o in K_ if 'gear' in o.name]
        C = bpy.data.collections.get('airport'); [setattr(o, 'hide_render', True) for o in (C.all_objects if C else []) if o.name.startswith('plane')]
    def fly(s, a, b, u, pitch=7., bank=0., t=0.):
        a, b = Vector(a), Vector(b); p = a.lerp(b, u); d = b - a; s.e.location = p; s.e.rotation_euler = (Rd(-pitch), Rd(bank), math.atan2(d.y, d.x) + math.pi / 2)
        for f in s.fans: f.rotation_euler = (0, t * 9., 0)
    def pass_(s, t, t0, t1, x, y, d, pace=1., bend=1., bank=0.):
        """over our heads: from one place of the picture to another between two beats, with the distance growing or shrinking by the same factor every frame, so it is a speck for a moment and then enormous (or the other way round). x, y, d = (first, last)"""
        def p(t): w = ((t - t0) / (t1 - t0)); w = w ** pace if w > 0 else pace * w * 1e-3; v = max(0, w) ** bend; return screen(x[0] + (x[1] - x[0]) * v, y[0] + (y[1] - y[0]) * v, d[0] * (d[1] / d[0]) ** w)
        a, b = p(t), p(t + .02); v = b - a; s.fly(a, b, 0., clamp(D(math.atan2(v.z, v.to_2d().length)), -4, 9) + 3, bank, t)
        if not t0 <= t <= t1: s.e.location.z = -30      # an empty cannot hide what hangs on it
def screen(x, y, d):
    """the point that far (along the lens axis) from the Changi camera, at this place of the picture"""
    f = (Vector(AIM) - Vector(EYE)).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); return Vector(EYE) + (f + r * ((x - .5) * 20.25 / LENS) - u * ((y - .5) * 36 / LENS)) * d
def joints(S, *I):
    """the open joint between two tiles gets a floor, a groove as deep as the tile's rounded edge: who stands over it stands on grey stone, not over a black hole"""
    m = mat('joint-floor', '#C9C4B8', rough=.8, spec=.2, ao=0)
    for i in I: x, y, h = ring(i + .5); o = box((.40, .69, .07), (x, y, L.GROUND + .036), m, r=.008, name='joint'); o.rotation_euler.z = h
def shade(id, k):
    """a landmark a tone darker, as if a cloud stood over it: k = factor per channel. The leaves around it stay as they are"""
    C = bpy.data.collections.get(id); M = {q.material for o in (C.all_objects if C else ()) for q in o.material_slots if q.material and not q.material.name.startswith('leaf')}
    for m in M:
        n, l = m.node_tree.nodes, m.node_tree.links; b = next((q for q in n if q.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        c = b.inputs['Base Color']; q = n.new('ShaderNodeVectorMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = k
        if c.links: l.new(c.links[0].from_socket, q.inputs[0])
        else: q.inputs[0].default_value = c.default_value[:3]
        l.new(q.outputs[0], c)
def changi_set(S):
    city(S, skip=('sentosa', 'skywalk', 'skyhelix', 'port', 'mbs', 'artscience', 'helix', 'gardens', 'flyer', 'merlion', 'temple', 'chinatown'), sea=False); mow(S, 10.05, 14, -2.2, 1.6); mow(S, 10.55, 14, 1.5, 3.45); mow(S, 8.9, 10.5, 1.6, 3.4); joints(S, -3, -2, -1, 0, 1, 2, 3)
    from fx import jewel
    jewel.add(S, dusk=S.cfg['n'] == '84')
    return S.piece('shoe'), S.piece('backpack'), Fruit(S), Plane(S)
def lands(root, t, beat, height=.55, act_=True):
    """in the air before the beat, foot down exactly on it, squash, one small rebound"""
    u = t - beat
    if u < 0: q = min(1, -u / .62); return dict(high=height * (1 - (1 - q) ** 2), stretch=1 + .10 * q, fore=8 * q, swing=.9 * q)
    return dict(high=0., stretch=1 - .24 * math.exp(-9 * u) * math.cos(TAU * 1.9 * u) * clamp(u / .05 + .55), fore=-3 * math.exp(-7 * u) * math.sin(TAU * 2 * u), swing=-.95 * math.exp(-4.6 * u) * math.cos(TAU * 1.7 * u + .5))
def add(*Q):
    o = {}
    for q in Q:
        for k, v in q.items(): o[k] = o[k] * v if k == 'stretch' and k in o else o.get(k, 0) + v
    return o
def scoot(t, a, b, h):
    """a small hop that leaves at a and lands on b: (share of the way, pose)"""
    u = (t - a) / (b - a); pre = K(t, (a - .075, 0.), (a - .01, 1.), (a + .05, 0.)); v = t - b; low = .16 * math.exp(-10 * v) * math.cos(TAU * 2.1 * v) if v >= 0 else 0.
    return clamp(u), dict(high=h * hop_arc(u), stretch=1 - .15 * pre + .07 * hop_arc(u) - low, swing=(.5 * hop_arc(u) if v < 0 else -.6 * math.exp(-5.5 * v) * math.cos(TAU * 1.8 * v)), lean=0.)
S0, S1, B0, B1, GAP = (1.20, .01), (1.35, .12), (-.25, .06), (-.62, .04), spot(.5)      # where they stand: (tile, towards the sea), before and after they make room
def trio(): s0, b0 = spot(*S0), spot(*B0); return s0, b0, (s0 - GAP).normalized(), (b0 - GAP).normalized()
@shot(11, beats=6, light='day')
def meet(S):
    shoe, bag, fruit, plane = changi_set(S); import dice
    die = S.track(dice.die(5)); at(die, (0, 0, -5), scale=.5)
    s0, b0, es, eb = trio(); s1, b1 = spot(*S1), spot(*B1); gap = GAP; HIT, FROM = screen(-.06, 1.0, 1.3), screen(.78, -.17, 2.3)
    way = Way(gap, (9.98, 2.60), (9.84, 3.20), (10.24, 3.92), (10.72, 4.15)); clearing(S, way, far=2.1)      # it comes from behind the bag, then down the middle of the picture into the free place
    def go(t):
        # shoe: lands 4 frames early, hears it, follows it across, comes down nose to nose with somebody
        k, hp = scoot(t, 3.62, 3.857, .10); q = lands(shoe, t, -4 / 28); look = K(t, (.98, 0.), (1.08, 3.), (1.34, -27., 'out'), (1.6, -30.), (2.35, -36.), (2.46, -36.), (2.69, 5., 2.6), (2.79, 0.), (5.0, 0.), (5.24, -17., 'out'), (5.7, -5.))
        way_ = K(t, (1.02, -44.), (1.30, -84.), (1.46, -84.), (2.33, 46., 1.7), (2.46, 49.), (2.56, 49.), (2.72, 100.), (5.02, 100.), (5.14, 104.), (5.80, 4., 1.9)); st = K(t, (2.72, 0.), (2.80, 1., 'out'), (3.55, 1.), (3.62, 0.)); look = gaze(shoe, s0.lerp(s1, k) + es * .045 * st, face(way_), -look + 7 * st, 17)      # st: the start they get, held
        act(shoe, **add(q, hp, dict(fore=look, stretch=1 + .035 * st, lean=K(t, (1.46, 0.), (1.9, 5.), (2.36, 0.)), swing=K(t, (1.5, 0.), (1.8, .35), (2.3, -.1), (2.48, 0.), (2.66, .5, 'out'), (2.86, 0.)))))
        # bag: on the beat, slower to turn, last look at the empty sky
        k, hp = scoot(t, 3.755, 4., .10); q = lands(bag, t, 0.); look = K(t, (1.10, 0.), (1.2, 3.), (1.5, -17., 'out'), (2.42, -23.), (2.54, -23.), (2.75, 3.5, 2.6), (2.84, 0.), (5.06, 0.), (5.34, -11., 'out'), (5.8, -4.))
        way_ = K(t, (1.12, 4.), (1.46, -60.), (1.6, -60.), (2.42, 38., 1.7), (2.50, 41.), (2.56, 45.), (2.77, -33., 2.4), (2.84, -30.), (5.1, -30.), (5.2, -25.), (5.8, -36., 1.9)); st = K(t, (2.77, 0.), (2.85, 1., 'out'), (3.69, 1.), (3.755, 0.)); look = gaze(bag, b0.lerp(b1, k) + eb * (.03 * st + .05 * K(t, (2.21, 0.), (2.32, 1., 'out'), (3.74, 1.), (4., 0.))), face(way_), -look + 6 * st, 11)      # + the nudge the durian gives it, unnoticed
        act(bag, **add(q, hp, dict(fore=look, stretch=1 + .055 * st, swing=K(t, (1.6, 0.), (2.0, .3), (2.44, 0.), (2.58, 0.), (2.72, .55, 'out'), (2.86, 0.)))))
        # durian: rolls in from behind the bag while they look up. Foot rim on the tile at 2.25, rattles, stalk up at 2.42
        s = K(t, (1.42, 2.62), (2.25, .0, 1.35)); lie = K(t, (2.20, 90.), (2.40, 0., 1.5)); u = clamp((t - 2.36) / .56); w = 11 * (1 - u) ** 1.5 * (t > 2.36); psi = TAU * 2.2 * u ** .8
        p, head = way(s); p, bump = way.ground(p + es * K(t, (2.2, .10), (2.44, .07), (2.72, .06), (2.92, .02))); p.z -= 9 * (t < 1.42); fruit.put(p, lie, -s / fruit.r, head, (w * math.cos(psi), w * math.sin(psi)),
            (K(t, (2.40, 34.), (2.50, -11., 'out'), (2.62, 4.), (2.74, 0.), (5.25, 0.), (5.5, -8.), (5.8, 3.)), K(t, (2.40, -30.), (2.50, 9., 'out'), (2.62, -3.), (2.74, 0.), (5.22, 0.), (5.46, -18., 'out'), (5.85, -10.))),
            K(t, (2.42, 1.), (2.54, 1.10, 'out'), (2.68, 1.055), (4.42, 1.055), (4.72, .985), (4.95, 1.)), bump, (0, K(t, (5.20, 0.), (5.5, -9., 'out'))))
        # the airliner: a speck on the left at 1.15, over their heads at 1.95, out at the top right over ours
        plane.pass_(t, 1.12, 2.34, (-.09, 1.50), (.405, -.04), (24., 1.7), .85, 2.2, -12)
        # the die: out of the sky, down the whole picture between them and us; it hits on the cut
        q = max(0, 6 - t); u = q / .80; die.location = (*HIT.lerp(FROM, u).to_2d(), HIT.z + (FROM.z - HIT.z) * (1.55 * u - .55 * u * u)); die.rotation_euler = (q * 5.1, q * 3.3, .5 + q * 1.1); die.hide_render = t < 5.
        S.cam(EYE, AIM, LENS, fstop=44, focus=(10.4, 2.1, .6)); far(S)
    return impact.add(S, go, 11)
def low_sun(kind, way, height):
    """the film's own light with its lamp turned: way = the side it stands on (flat vector), height in degrees. Long shadows across the board"""
    sun(kind); table(kind); k = next(o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'); k.location = Vector((way[0], way[1], 0)).normalized() * 14 + Vector((0, 0, 14 * math.tan(Rd(height)))); k.rotation_euler = (-k.location).to_track_quat('-Z', 'Y').to_euler()
@shot(84, beats=4, light=None)
def again(S):
    shoe, bag, fruit, plane = changi_set(S); s0, b0, es, eb = trio(); gap = GAP; low_sun('dawn', -R2 * .92 - C2 * .30, 15)      # evening, low from the left of the picture and a little from behind
    way = Way(gap, (9.98, 2.60), (9.80, 3.10), (9.62, 3.70), (9.50, 4.30), (9.36, 5.10)); clearing(S, way)
    def go(t):
        # nobody makes room this time: both are knocked over their rims, rock back, and stay
        def blow(t0, deg, f, d): u = t - t0; return (0., 0.) if u <= 0 else (deg * math.exp(-d * u) * (math.sin(TAU * f * u) if u < .5 / f else .55 * math.sin(TAU * f * u)), out(u / .24))
        k, go_ = blow(.5, 27, 1.25, 2.3); tip(shoe, s0 + es * .13 * go_, face(-44 - 14 * go_ + 8 * io((t - 1.25) / .5)), es, k); act(shoe, fore=.45 * k, swing=-.045 * k)
        k, go_ = blow(.73, 25, 1.2, 2.3); home = K(t, (1.80, 0.), (2.34, 1.)); tip(bag, b0 + eb * (.12 * go_ - .115 * home), face(-2 + 10 * go_ - 16 * home), eb, k - 8 * home); act(bag, fore=-.25 * k, lean=.25 * k, swing=.045 * k + K(t, (1.80, 0.), (2.08, .3), (2.52, 0.)))
        # in far too fast, all the way down the middle: shoe on .5, bag on .73, then down on its foot
        b_, c = gap + es * ((s0 - gap).length - .53), gap + eb * ((b0 - gap).length - .57); far_ = max(0, .5 - t) * 6.4; p, head = way(far_)
        if t < .5: p = p + (b_ - gap) * (1 - io(far_ / .9, 1.5))
        else: p = K(t, (.5, b_), (.73, c, 'lin'), (.98, gap, 'out'))
        spin = -far_ / fruit.r - K(t, (.5, 0.), (.73, 1.3, 'lin'), (1.1, 1.6, 'out'))
        lie = K(t, (.64, 90.), (1.02, -9., 1.6), (1.2, 4.), (1.34, 0.)); u = clamp((t - .98) / .62); w = 9 * (1 - u) ** 1.5 * (t > .98); psi = TAU * 2.4 * u ** .8
        p, bump = way.ground(Vector(p)); fruit.put(p, lie, spin, head, (w * math.cos(psi), w * math.sin(psi)),
            (K(t, (.98, 30.), (1.12, -12., 'out'), (1.3, 5.), (1.5, 0.)), K(t, (.5, -28.), (.73, 26., 'out'), (1.12, -10.), (1.32, 5.), (1.5, 0.))), K(t, (1.02, 1.), (1.12, .90, 'out'), (1.3, 1.04), (1.5, 1.)), bump)
        # the airliner: right over their heads, huge, and away into the evening
        plane.pass_(t, 2.3, 3.97, (1.5, -.16), (.05, .375), (1.6, 12.), 1.67, .42, 9); S.cam(EYE, AIM, LENS, fstop=44, focus=(10.4, 2.1, .6)); far(S)
    return impact.add(S, go, 84)

# ---------- 12 · the die from above
@shot(12, beats=2, light='day')
def five(S):
    """the hotel and the glass domes stand between the low sun and this tile, outside the picture: they are left out, so all three throws lie in the same sun"""
    city(S, skip=('mbs', 'gardens', 'sentosa', 'skywalk', 'skyhelix', 'port', 'merlion', 'temple', 'chinatown', 'cbd', 'ion', 'tangs', 'orchard', 'esplanade', 'botanic', 'helix', 'artscience'), sea=False); mow(S, 8.2, 11.6, -1.6, 1.2); import dice; die = S.track(dice.die(5)); x, y, h = ring(3); c = Vector((x, y, TOP + .25)); go_ = Vector((math.cos(h), math.sin(h), 0)); rig = S.track(link(bpy.data.objects.new('die rig', None))); die.parent = rig; die.rotation_mode = 'ZYX'      # the rig looks along the roll; first the die is turned on its base, then it rolls
    P = [(-1., -2.0, 6.0, 1.3), (0., -.42, 3.15, .30), (.56, -.15, 1.1, .15), (1., 0., 0., 0.)]      # beat, distance still to go, quarter turns still to go, height of the hop that follows
    def go(t):
        a, b = next(((a, b) for a, b in zip(P, P[1:]) if t < b[0]), (P[-1], P[-1])); u = clamp((t - a[0]) / (b[0] - a[0])) if b is not a else 0.; s = a[1] + (b[1] - a[1]) * u; q = a[2] + (b[2] - a[2]) * u; e = abs(math.cos(q * math.pi / 2)) + abs(math.sin(q * math.pi / 2)); low = .25 * (e - 1) * .84
        v = t - 1.; rest = 2.4 * math.exp(-14 * v) * math.cos(TAU * 3.4 * v) if v > 0 else 0.; rig.location = c + go_ * s + Vector((0, 0, low + a[3] * hop_arc(u) + .25 * math.sin(Rd(abs(rest))))); rig.rotation_euler = (0, 0, h); die.rotation_euler = (0, -q * math.pi / 2 + Rd(rest), -.10 + .42 * s); die.location = (0, 0, 0); die.scale = (.5,) * 3
        S.cam((10.56, -.35, 2.6), (9.39, -.08, .6), 50, fstop=18, focus=c); far(S)
    return impact.add(S, go, 12)

# ---------- 6, 43, 53 · the whole island
# From the Changi end down the whole length of the island. The ring stands upright in the picture: tile 12 half way up on the left, round the far end at the top, down the right side and home to the stadium gate at the bottom, growing all the way
HIGH = ((20.04, 1.12, 17.16), (5.08, .07, 1.07), 40)
LOW = ((5.6, -14.2, 2.3), (.81, -1.04, 1.94), 27)      # shot 6 begins on the sea south of the bay: horizon on .48 of the height, as in the photograph before it. The towers will stand on the left, the hotel on the right, the lion between them
BATCH = {2: ('chinatown', 'temple', 'hdb', 'hawker', 'mosque', 'laupasat', 'mrt', 'orchard', 'esplanade', 'fullerton', 'port'), 3: ('cbd', 'ion', 'tangs', 'stadium', 'airport'), 4: ('mbs', 'gardens', 'artscience', 'helix', 'botanic', 'flyer', 'sentosa', 'skywalk', 'skyhelix'), 5: ('merlion',)}
LEAD = {'chinatown': 0., 'temple': .07, 'hdb': .12, 'hawker': .18, 'mosque': .16, 'mrt': .2, 'orchard': .1, 'esplanade': .22, 'port': .2, 'laupasat': .05, 'fullerton': .1, 'cbd': 0., 'ion': .10, 'tangs': .17, 'stadium': .24, 'airport': .30, 'mbs': 0., 'artscience': .13, 'gardens': .22, 'helix': .2, 'flyer': .28, 'botanic': .3, 'sentosa': .34, 'skyhelix': .5, 'skywalk': .58, 'merlion': 0.}
TALL = dict(airport=1.71, artscience=2.22, botanic=.70, cbd=3.57, chinatown=1.32, esplanade=.78, flyer=3.54, fullerton=.85, gardens=1.89, hawker=1.0, hdb=1.77, helix=.6, ion=2.62, laupasat=.95, mbs=3.46, merlion=2.0, mosque=1.35, mrt=1.0, orchard=.78, port=1.22, sentosa=.75, skyhelix=1.9, skywalk=.97, stadium=1.0, tangs=2.01, temple=1.7)      # heights of the models, unscaled
FLEET = [('container', 11.9, -4.3, 118, .42), ('sailboat', 7.7, -6.5, 60, .55), ('container', -17.4, -4.6, 97, .52), ('container', -20.6, 2.6, 262, .55), ('tug', -15.0, -10.2, 40, .5), ('sailboat', -15.4, 5.0, 20, .55)]      # kind, x, y, heading (0 = bow to the east), scale. Seen from the high camera: two on the left, four beyond the far end
def far_ship(off, dist, heading, scale):
    """a ship out on the roads, by where the first camera of shot 6 sees it: degrees right of the middle, distance, heading (0 = bow to the right)"""
    a = math.atan2(LOW[1][0] - LOW[0][0], LOW[1][1] - LOW[0][1]) + Rd(off); return ('container', LOW[0][0] + dist * math.sin(a), LOW[0][1] + dist * math.cos(a), heading - D(a) + off, scale)
# shot 6: uneven gaps, the right third empty, clear water down to where the land will come
ROADS = [far_ship(-14, 54, 182, .74), far_ship(-10.2, 83, -4, .60), far_ship(-2.2, 66, 193, .60), far_ship(4.6, 42, 177, .66), far_ship(7.6, 88, 18, .60)] + FLEET
RUSH = lambda t, i: 0.      # what a ship is ahead of its own slow way (take_open: while the duck sits still, the sea behind it is under way)
def ships(S, fleet=FLEET, lamps=False):
    """the strait is never empty: a few of the same ships that lay under the real wing. lamps = their deck lights, as in the photo; they go out as the day comes"""
    f = os.path.join(OUT, 'boats.blend')
    if not os.path.exists(f): return lambda t: None
    with bpy.data.libraries.load(f) as (a, b): b.objects = [n for n in a.objects if n in ('container-ship', 'ship-cargo', 'sailboat', 'tug')]
    B = {o.name.split('.')[0]: o for o in b.objects}; O = []
    glow = None
    if lamps: glow = bpy.data.materials.new('ship-lamp'); glow.use_nodes = True; n, l = glow.node_tree.nodes, glow.node_tree.links; n.clear(); em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, .42, .12, 1); l.new(em.outputs[0], n.new('ShaderNodeOutputMaterial').inputs[0]); bulb = lathe([(0, -1), (.5, -.87), (.87, -.5), (1, 0), (.87, .5), (.5, .87), (0, 1)], glow, 12, name='ship lamp'); bulb.hide_render = True
    for kind, x, y, h, k, *since in fleet:
        e = S.track(link(bpy.data.objects.new('ship at sea', None))); O.append((e, x, y, h, k)); own = []
        for n in (('container-ship', 'ship-cargo') if kind == 'container' else (kind,)): o = B[n].copy(); link(o); o.parent = e; o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.visible_shadow = False; own.append(o)      # its shadow would fall on the sea bed, a ship's length away, and lift it out of the water
        far_ = math.dist((x, y, 0), LOW[0])
        if lamps and kind == 'container' and far_ > 35:      # only the ships out on the roads: from close by a lamp that has gone out is a black ball
            r = 1.5 * far_ / (LOW[2] / 36 * 1920) / k
            for a, z in ((-1.02, .46), (-.95, .27), (.10, .30), (1.18, .34)):
                for side in (-.27, .27): o = bulb.copy(); link(o); o.parent = e; o.location = (a, side, z); o.scale = (r * (1 if z > .4 else .72),) * 3; o.visible_shadow = False; o.hide_render = False; own.append(o)
        if since: S.live(lambda t, own=own, t0=since[0]: [setattr(o, 'hide_render', t < t0) for o in own])
    if lamps: S.live(lambda t: setattr(em.inputs[1], 'default_value', 5 * (1 - io((t - 1.6) / 2.2))))
    def sail(t):
        for i, (e, x, y, h, k) in enumerate(O): d = .035 * t + RUSH(t, i); at(e, (x + d * math.cos(Rd(h)), y + d * math.sin(Rd(h)), -.03), (0, 0, Rd(h)), k)
    return sail
def no_table(t):
    """the sea bed closes the picture here; the paper would show through the deep water"""
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(m and m.name.startswith('table') for m in o.data.materials): o.hide_render = True
class Morning:
    """the sky of the real photograph in shot 5 (assets/v2/open/5.jpg), projected from the first camera onto the world: on the cut only the sea changes. Where it lies on the screen: SCREEN, from design/shots/竖屏-位置.md. The photo's coast is squeezed out, its haze lies on our horizon.
    The camera and the far sea see it; everything else keeps the film's light. day(rgb) = how bright it has become, first_light(0..1) = the warm band over the horizon. It is not there on the cut; it comes with the land.
    Shot 85 runs this backwards and closes on it (beats 1.7 to .6)"""
    SCREEN = (1.0272, -561, -2.7, 922)      # size of one pixel of 5.jpg on the screen, place of its corner, height of the horizon
    @classmethod
    def sky(s):
        k_, x0, y0, sea_ = s.SCREEN
        table = os.path.join(ROOT, 'assets/v2/open/5-sky.npy')
        if os.path.isfile(table):
            return np.load(table).astype('f4')
        p = os.path.join(ROOT, 'assets/v2/open/5.jpg')
        if os.path.isfile(p):
            from PIL import Image
            im = np.asarray(Image.open(p).convert('RGB'))[:2912, :2184].astype('f4') / 255
        else:      # the photograph is private: a plain dawn of three colours, so that the scene stands
            print('NO PICTURE assets/v2/open/5.jpg -> a plain dawn. Your own: a morning sky, 2184 x 2916', flush=True)
            v = np.arange(2912) / 2912; im = np.stack([np.interp(v, (0, .16, .27, .30, 1), q) for q in ((.36, .60, .93, .40, .20), (.47, .63, .74, .41, .23), (.68, .72, .66, .47, .29))], -1).astype('f4'); im = np.repeat(im[:, None], 2184, 1)
        im = im.reshape(728, 4, 546, 4, 3).mean((1, 3)); h, w, _ = im.shape
        def soft(a, k):      # box blur, three times
            for _ in range(3):
                for ax in (0, 1): q = np.concatenate([np.repeat(np.take(a, [0], ax), k + 1, ax), a, np.repeat(np.take(a, [-1], ax), k, ax)], ax).cumsum(ax, dtype='f8'); n = q.shape[ax]; a = ((np.take(q, range(2 * k + 1, n), ax) - np.take(q, range(0, n - 2 * k - 1), ax)) / (2 * k + 1)).astype('f4')
            return a
        b = soft(soft(im, 9), 9); y = np.arange(h) / h; keep = (np.clip((y - .245) / .02, 0, 1) * np.clip((.287 - y) / .008, 0, 1))[:, None, None]; im = b * (1 - keep) + soft(im, 1) * keep      # clean air above, the thin pink clouds stay as they are. No lamps of the cabin in the window
        hz, coast = (sea_ - y0) / k_ / 2916, .288; src = np.where(y < .20, y, np.minimum(.20 + (y - .20) * (coast - .20) / (hz - .20), coast)) * h; i = np.clip(src.astype(int), 0, h - 2); f = (src - i)[:, None, None]; im = im[i] * (1 - f) + im[i + 1] * f
        return im
    def __init__(s, eye, aim_, lens):
        k_, x0, y0, sea_ = s.SCREEN; im = s.sky(); h, w, _ = im.shape; y = np.arange(h) / h; hz = (sea_ - y0) / k_ / 2916
        c = np.where(im <= .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4); m = c.min(-1, keepdims=True); c = c + np.where(m >= .04, .04, np.sqrt(m / 6.25) * (1 - 6.25 * np.sqrt(m / 6.25)))      # what the view turns back into the photo
        e = np.abs(hz - y)[:, None, None]; x = np.arange(w)[None, :, None] / w; c = c * (1 - .12 * np.exp(-(e / .032) ** 2)); a = (.42 * np.exp(-(e / .0165) ** 1.7) + .21 * np.exp(-(e / .042) ** 1.3)) * (.52 + .48 * np.exp(-((x - .62) / .30) ** 2))      # the first light: soft on both sides of the horizon, 5% of the picture high, no line
        I = s.image = bpy.data.images.new('morning', w, h, alpha=True, float_buffer=True); I.colorspace_settings.name = 'Non-Color'; I.alpha_mode = 'CHANNEL_PACKED'; I.pixels.foreach_set(np.concatenate([c, a], -1)[::-1].astype('f4').ravel()); I.update()
        s.F = (Vector(aim_) - Vector(eye)).normalized(); s.R = s.F.cross(Vector((0, 0, 1))).normalized(); s.U = s.R.cross(s.F); s.g = lens / 36 * 1920 / k_; s.warm, s.gain = [], []
        t = bpy.context.scene.world.node_tree; N, K_ = t.nodes, t.links; col, f_ = s.look(t, N.new('ShaderNodeTexCoord').outputs['Generated']); bg = N.new('ShaderNodeBackground'); K_.new(col, bg.inputs[0]); lp = N.new('ShaderNodeLightPath'); ahead = N.new('ShaderNodeMapRange'); ahead.interpolation_type = 'SMOOTHSTEP'; K_.new(f_, ahead.inputs[0]); ahead.inputs[1].default_value = .35; ahead.inputs[2].default_value = .75; M = s.math(t)
        o = next(n for n in N if n.type == 'OUTPUT_WORLD'); old = o.inputs[0].links[0].from_socket; mx = N.new('ShaderNodeMixShader'); K_.new(M('MAXIMUM', lp.outputs['Is Camera Ray'], M('MULTIPLY', lp.outputs['Is Glossy Ray'], ahead.outputs[0])), mx.inputs[0]); K_.new(old, mx.inputs[1]); K_.new(bg.outputs[0], mx.inputs[2]); K_.new(mx.outputs[0], o.inputs[0])
    def math(s, t):
        def M(op, *v):
            n = t.nodes.new('ShaderNodeMath'); n.operation = op
            for i, x in enumerate(v): t.links.new(x, n.inputs[i]) if hasattr(x, 'links') else setattr(n.inputs[i], 'default_value', x)
            return n.outputs[0]
        return M
    def look(s, t, d):
        """the colour of the sky in direction d -> colour, cosine to the first line of sight"""
        N, K_, M = t.nodes, t.links, s.math(t)
        def dot(v): n = N.new('ShaderNodeVectorMath'); n.operation = 'DOT_PRODUCT'; K_.new(d, n.inputs[0]); n.inputs[1].default_value = v; return n.outputs['Value']
        f_ = dot(s.F); z = M('MAXIMUM', f_, .05); uv = N.new('ShaderNodeCombineXYZ'); K_.new(M('MULTIPLY_ADD', M('DIVIDE', dot(s.R), z), s.g / 2187, (540 - s.SCREEN[1]) / s.SCREEN[0] / 2187), uv.inputs[0]); K_.new(M('MULTIPLY_ADD', M('DIVIDE', dot(s.U), z), s.g / 2916, 1 - (960 - s.SCREEN[2]) / s.SCREEN[0] / 2916), uv.inputs[1])
        tx = N.new('ShaderNodeTexImage'); tx.image = s.image; tx.interpolation = 'Cubic'; tx.extension = 'MIRROR'; K_.new(uv.outputs[0], tx.inputs[0]); wm = N.new('ShaderNodeMath'); wm.operation = 'MULTIPLY'; K_.new(tx.outputs[1], wm.inputs[0]); wm.inputs[1].default_value = 0; s.warm.append(wm)
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; q = [i for i in mx.inputs if i.enabled]; K_.new(wm.outputs[0], q[0]); K_.new(tx.outputs[0], q[1]); q[2].default_value = (.90, .33, .11, 1)
        mul = N.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'; K_.new([i for i in mx.outputs if i.enabled][0], mul.inputs[0]); mul.inputs[1].default_value = (1, 1, 1); s.gain.append(mul); return mul.outputs[0], f_
    def over(s, m, top=.052):
        """the same haze lies on the far water: towards the horizon the sea turns into the sky, so there is no edge where they meet. top = slope of the line of sight where it begins"""
        t = m.node_tree; N, K_, M = t.nodes, t.links, s.math(t); g = N.new('ShaderNodeNewGeometry'); v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs['Scale'].default_value = -1; K_.new(g.outputs['Incoming'], v.inputs[0]); col, _ = s.look(t, v.outputs[0]); z = N.new('ShaderNodeSeparateXYZ'); K_.new(g.outputs['Incoming'], z.inputs[0]); r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; K_.new(z.outputs[2], r.inputs[0]); r.inputs[1].default_value = 0; r.inputs[2].default_value = top; r.inputs[3].default_value = 1; r.inputs[4].default_value = 0
        lp = N.new('ShaderNodeLightPath'); em = N.new('ShaderNodeEmission'); K_.new(col, em.inputs[0]); o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); old = o.inputs[0].links[0].from_socket; mx = N.new('ShaderNodeMixShader'); K_.new(M('MULTIPLY', r.outputs[0], lp.outputs['Is Camera Ray']), mx.inputs[0]); K_.new(old, mx.inputs[1]); K_.new(em.outputs[0], mx.inputs[2]); K_.new(mx.outputs[0], o.inputs[0])
    def day(s, rgb): [setattr(n.inputs[1], 'default_value', rgb) for n in s.gain]
    def first_light(s, k): [setattr(n.inputs[1], 'default_value', k) for n in s.warm]
def quiet_tiles(k=.82):
    """the ivory faces of the tiles, a tone lower and without their night lamp: at this size fifty-two white plates outshine the city"""
    for m in bpy.data.materials:
        if m.name.startswith('enamel-ivory') and m.node_tree:
            n, l = m.node_tree.nodes, m.node_tree.links; b = next(q for q in n if q.type == 'BSDF_PRINCIPLED'); c = b.inputs['Base Color']; h = n.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = k; old = c.links[0].from_socket if c.links else None
            if old: l.new(old, h.inputs['Color'])
            else: h.inputs['Color'].default_value = c.default_value
            l.new(h.outputs[0], c); e = b.inputs['Emission Strength']; [l.remove(q) for q in list(e.links)]; e.default_value = 0
def crane(c):
    """0 = low over the water south of the bay, 1 = the high camera: one long swing round the south-east corner while it climbs"""
    M = Vector((3, -1, 0)); a, b = Vector(LOW[0]) - M, Vector(HIGH[0]) - M; f, g = math.atan2(a.y, a.x), math.atan2(b.y, b.x); r, q = a.to_2d().length, b.to_2d().length; w = f + (g - f) * c; d = r + (q - r) * c
    return (M.x + d * math.cos(w), M.y + d * math.sin(w), a.z + (b.z - a.z) * c), mixv(LOW[1], HIGH[1], c), LOW[2] + (HIGH[2] - LOW[2]) * c
NORTH = ((-.1, -26.5, 57), (-.1, -.6, 0), 47)      # the map as everybody knows it: north up, Changi on the right, Sentosa below; sea above and below for the title
def north(c):
    """0 = the high camera at the end of the rise, 1 = the map: a quarter turn round the island while the camera goes up"""
    def polar(e, a): v = Vector(e) - Vector(a); return v.length, math.asin(v.z / v.length), math.atan2(v.y, v.x)
    a, b = polar(HIGH[0], HIGH[1]), polar(NORTH[0], NORTH[1]); far_, up = math.exp(math.log(a[0]) + (math.log(b[0]) - math.log(a[0])) * c), a[1] + (b[1] - a[1]) * c; w = a[2] + (b[2] - a[2]) * c
    m = Vector(mixv(HIGH[1], NORTH[1], c)); return tuple(m + Vector((math.cos(w) * math.cos(up), math.sin(w) * math.cos(up), math.sin(up))) * far_), tuple(m), HIGH[2] + (NORTH[2] - HIGH[2]) * c
TURN = (5.85, 8.)      # beats: from the last house to the map
@shot(6, beats=14, light=None)
def rise(S):
    from fx.duck import opening
    go = opening(S, city_rise, LOW)
    def at(t):
        go(t)
        if t > TURN[0]: S.cam(*north(io((t - TURN[0]) / (TURN[1] - TURN[0]), 2.2))); far(S)
    return at
def city_rise(S):
    """six beats in its own time; fx/duck.city_time squeezes them into the end of the shot, behind the duck"""
    risen = lambda t: (io((t - .4) / 4.2, 1.5), io((t - 3.) / 2.2, 1.7))      # the sun comes up with the city, and in the last two beats it is really there
    sun('dawn'); table('dawn'); sky = Morning(*LOW); lamps = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT']; S.track(*[o for o, _ in lamps]); bg = bpy.context.scene.world.node_tree.nodes['Background']; air = bg.inputs[1].default_value
    O = city(S, near=('cbd', 'mbs', 'merlion', 'chinatown', 'ion')); H = {k: TALL.get(k.split('.')[0], 2.) * v[3] for k, v in L.PLACE.items()}; by = {o.name: o for o in O}; g, sea = by['ground'], by['water']
    # the ground: one shape key takes the whole sea bed down into the dark, the middle of the island least, so the sea starts deep, turns turquoise, and the middle breaks the surface first
    n = len(g.data.vertices); co = np.empty(n * 3, 'f4'); g.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); shore = np.empty(n, 'f4'); g.data.attributes['shore'].data.foreach_get('value', shore)
    g.shape_key_add(name='Basis'); sk = g.shape_key_add(name='Sunk'); low = co.copy(); low[:, 2] -= 5.6 - 1.7 * island.ss(0, 2.6, shore); sk.data.foreach_set('co', low.ravel()); sk.slider_min = -1; S.track(g)
    if hasattr(sea.data, 'vertices'):
        for v in sea.data.vertices:
            if v.co.z < -1.2: v.co.z = -9
    foam = next(q for q in sea.data.materials[0].node_tree.nodes if q.type == 'MIX_SHADER' and q.inputs[0].links and q.inputs[0].links[0].from_node.type == 'MATH'); fm = foam.inputs[0].links[0].from_node      # the last multiply before the foam mix
    sky.over(sea.data.materials[0])
    marks = {k: by[k] for k in L.PLACE if k in by}; tiles = sorted((o for o in O if o.name.startswith('tile.')), key=lambda o: o.name); fab = [o for o in O if o.name.startswith('fab.')]; greens = [o for o in O if o.name.startswith('green.')]
    flat = [o for o in O if o not in (g, sea, *marks.values(), *tiles, *fab, *greens) and not o.get('retired')]; skin = S.track(link(bpy.data.objects.new('skin rig', None)))
    for o in flat: o.parent = skin
    cell = {}      # trees come up in groves, not one by one
    for o in greens: cell.setdefault((round(o.location.x / 2.1), round(o.location.y / 1.9)), []).append(o)
    groves = []
    for (i, j), T in cell.items():
        e = S.track(link(bpy.data.objects.new('grove', None))); groves.append((e, i * 2.1, j * 1.9)); [setattr(o, 'parent', e) for o in T]
    S.track(*tiles, *fab, *marks.values()); home = {o: tuple(o.location) for o in (*tiles, *fab, *marks.values())}
    size = {o: max(c[2] for c in o.bound_box) * o.scale.z for o in fab}
    sail = ships(S, ROADS, True); quiet_tiles()
    def up(t, beat, h, hop=.16, dur=.72):
        """comes up from under the ground, overshoots into the air, and is set down on the beat: height above its place, squash"""
        u = (t - beat) / dur
        if u < -1: return -h, 1.
        if u < -.22: return -h + (h + hop) * io((u + 1) / .78, 2.), 1.
        if u < 0: return hop * (1 - ((u + .22) / .22) ** 2), 1.
        v = t - beat; return 0., 1 - .055 * math.exp(-8 * v) * math.cos(TAU * 2.4 * v)
    def go(t):
        k = K(t, (-.1, 0.), (.62, .88, 1.8), (.98, 1., 'out')); g.data.shape_keys.key_blocks['Sunk'].value = 1 - k; skin.location.z = (k - 1) * 3 - .30 * (1 - io((t - .96) / .22))
        for i, o in enumerate(tiles): z, q = up(t, 1.22 + .62 * i / 52, .34, .10, .30); o.location.z = home[o][2] + z + (k - 1) * 3; o.scale.z = q; o.hide_render = z <= -.34
        for e, x, y in groves: z, q = up(t, 1.62 + .055 * math.hypot(x, y + 4), 1., .07, .42); e.location.z = z
        for o in fab: x, y, z0 = home[o]; h = size[o] + .1; z, q = up(t, 2. + .035 * math.hypot(x + 3, y + 1.5), h, .07, .62); o.location.z = z0 + z; o.scale.z = q; o.hide_render = z <= -h
        for name, o in marks.items():
            id = name.split('.')[0]; bt = next((b for b, v in BATCH.items() if id in v), 1.2); big = H[name]; z, q = up(t, bt + LEAD.get(id, .15) + (.05 * int(name[-1]) if name[-1].isdigit() else 0), big + .12, .10 + .035 * big if bt != 5 else .85, .86 if big > 2.2 else .72 if bt != 5 else 1.); o.location.z = home[o][2] + z; o.scale.z = L.PLACE[name][3] * q; o.hide_render = t < bt - .98 if bt > 1.5 else t < .3
        sail(t); c = io((t - 2.55) / 3.2, 2.1); S.cam(*crane(c)); far(S)
        m, n = risen(t)
        for o, e in lamps:
            o.data.energy = e * (.5 + 1.2 * m + .6 * n if o.data.type == 'SUN' else .85 + .85 * m - .25 * n)
            if o.data.type == 'SUN': o.rotation_euler = (-Vector((13, -5, 4.2 + 2.8 * n))).to_track_quat('-Z', 'Y').to_euler()
    def unseen(t):      # what is still under the ground must not shimmer through the water
        no_table(t); [setattr(o, 'hide_render', t < .93) for o in flat]; [setattr(o, 'hide_render', t < 1.) for o in greens]
    def morning_(t):      # what cannot be keyed: colour of the air, of the sun, the windows going out
        m, n = risen(t); sky.day(mixv((1, 1, 1), (1.42, 1.20, 1.02), m)); sky.first_light(io((t - .12) / .74, 1.7)); bg.inputs[1].default_value = air * (1 + .12 * n); set_night(.45 * (1 - n))
        for o, _ in lamps:
            if o.data.type == 'AREA': o.visible_glossy = t < 3.1      # from high up the soft lamp would lie on the open sea as a pale square
            if o.data.type == 'SUN': o.data.color = mixv((1, .62, .38), (1, .77, .52), n)
    dry(S); S.live(unseen); S.live(morning_); S.live(lambda t: setattr(fm.inputs[1], 'default_value', .92 * io((t - .66) / .5))); return go
def dry(S):
    """seen from high up, what stands on the shore throws its shadow through clear water onto the sea bed far out, as a black stain. Whatever would do that throws none; everything whose shadow stays on land keeps it. Asked once, when the garden stands"""
    land = [L.spline(L.COAST, 8), L.spline(L.SENTOSA, 8), *([(c[0] + a * math.cos(w / 24 * TAU), c[1] + b * math.sin(w / 24 * TAU)) for w in range(24)] for c, a, b in L.ISLETS)]; done = []
    def on(P, x, y): return sum((a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(P, P[1:] + P[:1])) % 2
    def go(t):
        if done: return
        k = next((o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'), None)
        if not k: return      # the mask knows no light
        d = k.matrix_world.to_3x3() @ Vector((0, 0, -1)); d /= max(.05, -d.z); done.append(1)
        for o in getattr(bpy.data.collections.get('airport'), 'all_objects', ()):      # the slab under the airport stands right on the beach
            if o.type == 'MESH' and max(o.dimensions) > 2.5 and o.dimensions.z < .5: o.visible_shadow = False
        for o in bpy.data.objects:
            if o.type != 'MESH' or max(o.dimensions) > 3 or o.name.startswith(('ground', 'water', 'tile')): continue
            q = [o.matrix_world @ Vector(c) for c in o.bound_box]; z = o.dimensions.z; x, y = sum(c.x for c in q) / 8, sum(c.y for c in q) / 8
            if z > .12 and not all(any(on(P, x + d.x * z * f, y + d.y * z * f) for P in land) for f in (.8, 1.5)): o.visible_shadow = False
    S.live(go)
def above(S, runner=True, lamp=0.):
    if runner:      # the shoe stands on tile 12, where the light will start. lamp = a small light over it alone, so one finds it in the dark
        S.put(S.piece('shoe'), 12, turn=-30); x, y, _ = ring(12)      # turned a little out of its way: its yellow side shows
        if lamp: k = light('AREA', (x + .5, y - .7, 1.9), (x, y, .6), k=lamp, size=.35, color=(1, .90, .74)); k.name = 'over the shoe'; k.data.name = 'over the shoe'; k.data.spread = Rd(50)
    city(S); ships(S)(5.); S.live(no_table); dry(S)
    def go(t): S.cam(*HIGH); far(S)
    go(0); return go
def corners():
    """the four corners of all 52 tiles from the high camera, in pixels of a 1080 x 1920 picture, in ring order"""
    f = (Vector(HIGH[1]) - Vector(HIGH[0])).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); T, _ = L.tiles(); o = []
    for x, y, h in T:
        q = []
        for a, b in ((-.44, -.36), (.44, -.36), (.44, .36), (-.44, .36)): d = Vector((x + a * math.cos(h) - b * math.sin(h), y + a * math.sin(h) + b * math.cos(h), TOP)) - Vector(HIGH[0]); k = HIGH[2] / 36 * 1920 / d.dot(f); q.append([round(540 + d.dot(r) * k, 1), round(960 - d.dot(u) * k, 1)])
        o.append(q)
    return o
@shot(43, beats=6, light='night', still=True, name='43-on')
def lights_on(S):
    from fx import night as lighting
    return lighting.island(S, above(S, lamp=5), 'on')
@shot(43, beats=6, light='night', still=True, name='43-off')
def lights_off(S):
    """every lamp out, the lanterns and shop fronts that otherwise always glow too"""
    go = above(S, lamp=1.6)
    def dark(t):
        set_night(0)
        for d in bpy.data.lights:      # floodlights that ship with a model (the stadium); the moon is a SUN
            if d.type != 'SUN' and not d.name.startswith('over the shoe'): d.energy = 0
        for m in bpy.data.materials:
            if not m.node_tree or m.name.startswith('table'): continue
            for q in m.node_tree.nodes:
                k = q.inputs.get('Emission Strength' if q.type == 'BSDF_PRINCIPLED' else 'Strength') if q.type in ('BSDF_PRINCIPLED', 'EMISSION') else None
                if k: [m.node_tree.links.remove(l) for l in list(k.links)]; k.default_value = 0
    S.live(dark)
    from fx import night as lighting
    return lighting.island(S, go, 'off')
@shot(43, beats=6, light=None, still=True, alpha=True, name='43-mask')
def tiles_seen(S):
    """white where the porcelain face of a tile is really seen from up there, nothing elsewhere"""
    go = above(S); json.dump(corners(), open(os.path.join(FILM, '43-tiles.json'), 'w')); w = bpy.data.materials.new('white'); w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; n.clear(); e = n.new('ShaderNodeEmission'); u = n.new('ShaderNodeOutputMaterial'); l.new(e.outputs[0], u.inputs[0]); world(k=0)
    for m in bpy.data.materials:      # glass and foil cut out as firmly as brick: no ghosts of the stadium roof in the mask
        if m == w or not m.node_tree: continue
        n, l = m.node_tree.nodes, m.node_tree.links; o = next((q for q in n if q.type == 'OUTPUT_MATERIAL'), None)
        if o: [l.remove(k) for i in o.inputs for k in list(i.links)]; l.new(n.new('ShaderNodeHoldout').outputs[0], o.inputs[0])
    for o in bpy.data.objects: o.is_holdout = True
    T, _ = L.tiles(); hide = [o for o in bpy.data.objects if o.name.startswith('water')]; [setattr(o, 'hide_render', True) for o in hide]
    for x, y, h in T: o = box((.88, .72, .004), (x, y, TOP + .005), w, r=0, name='face'); o.rotation_euler.z = h; o.is_holdout = False
    return go
@shot(53, beats=2, light=None, still=True)
def morning(S):
    """the sun has just come up behind Changi: warm, low, long shadows across the island; the shade is still blue. The shoe is drawn on top, it hops from 44 to 46"""
    low_sun('day', (.30, -.95), 21); bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .50
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        if o.data.type == 'SUN': o.data.energy = 9.4; o.data.color = (1, .73, .47); o.data.angle = Rd(1.8)
        else: o.data.energy *= .24; o.data.color = (.74, .82, 1.)
    go = above(S, False); bpy.data.objects['ground'].visible_shadow = False      # the shore itself would lay a black patch on the sea bed all along the west; houses and trees still throw theirs
    # early light has no turquoise in it: clearer, greyer water, and a breath of warm mist lying on it, more towards the far side
    t = bpy.data.objects['water'].data.materials[0].node_tree; N, l = t.nodes, t.links; v = next(n for n in N if n.type == 'VOLUME_ABSORPTION'); v.inputs['Color'].default_value = (.24, .69, .83, 1); v.inputs['Density'].default_value = .95
    g = N.new('ShaderNodeNewGeometry'); q = N.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], q.inputs[0]); r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; l.new(q.outputs[1], r.inputs[0]); r.inputs[1].default_value = -9; r.inputs[2].default_value = 15; r.inputs[3].default_value = .015; r.inputs[4].default_value = .11
    lp = N.new('ShaderNodeLightPath'); f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; l.new(r.outputs[0], f.inputs[0]); l.new(lp.outputs['Is Camera Ray'], f.inputs[1]); em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (.56, .52, .50, 1); o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); old = o.inputs[0].links[0].from_socket; mx = N.new('ShaderNodeMixShader'); l.new(f.outputs[0], mx.inputs[0]); l.new(old, mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    return go
