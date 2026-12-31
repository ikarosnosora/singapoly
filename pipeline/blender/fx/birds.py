"""The pigeons. flock(cams, shot, S) puts them into a shot and returns at(t), t in beats, a pure function like the shots' own (or None). cams: see lawn.py.

    python fx/birds.py takeoff | cruise | walk | peck | land | glide      a neutral stage: out/birds/<name>.jpg (the frames of a 30 fps film, with its blur), <name>.mp4 (four times slower)      look: the bird itself, close      quick: fewer samples

A way of moving is a function of u in seconds -> the pose of models/pigeon.py plus where the bird is: 'at' (units, the ground under it), 'heading' (radians, 0 = nose toward -y).
stay()    stands, looks about in quick small turns, now and then pecks, walks a step
hurry()   walks off, the head standing still in space while the body passes under it
leave()   the fright, two frames of crouching, the jump, the clap of the wings over the back, steep up, then away
cruise()  flapping flight, about nine beats a second and never quite even; glide(): wings held up in a V
land()    feet first, tail and wings as brakes
The wing beat follows Muybridge's plates 755 to 757: straight wings strike down and forward until they nearly meet under the breast; on the way up the wrist leads, folded, the long feathers opened like a blind.

A beat is three frames. So every bird is keyed three times per frame, at the edges of the exposure too: otherwise the wings would smear along a straight line between two frames."""
import math, os, sys, random
H_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [p for p in (H_, os.path.join(H_, 'models')) if p not in sys.path]
import bpy, layout as L, pigeon as B
from mathutils import Vector, Matrix
FPS, BEAT, K = 30, 14, B.K; rad = math.radians; TAU = math.tau
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
def S_(a, b, x): x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x)
def bump(x, a, b, c): return S_(a, b, x) * (1 - S_(b, c, x))
lerp = lambda a, b, k: a + (b - a) * k

# ---------- on the ground
STAND = dict(pitch=19., z=9.5)
FORAGE = dict(pitch=12., z=9.15, fly=.12, hp=-12., tp=2.)
DOWN = dict(pitch=-11.9, z=9., peck=1., hp=-49., tp=4.)
def glance(u, seed, wide=46):
    """a pigeon does not turn its head, it switches it: 60 ms, then it holds"""
    r = random.Random(seed * 7919 + 13); t = -r.uniform(1., 1.5); y = p = tilt = 0.; a = (y, p, tilt)
    while True:
        b = (r.choice((-1, 1)) * r.uniform(.15, 1) * wide, r.uniform(-9, 9), r.uniform(-9, 9))
        if u < t: return a
        if u < t + .065: k = S_(0, 1, (u - t) / .065); return tuple(lerp(p_, q_, k) for p_, q_ in zip(a, b))
        a = b; t += r.uniform(.24, .85)
def pecks(u, seed, busy=1.):
    """0 = up, 1 = bill on the ground. Down, two or three quick picks, up for a look, down again. busy = share of birds' time spent on it"""
    r = random.Random(seed * 104729 + 5); t = -r.uniform(0., 1.1) - 1.
    while True:
        n = r.choice((1, 2, 2, 3)); d = .115 + n * .15 + .11; rest = r.uniform(.10, .75) / max(busy, .05)
        if u < t: return 0.
        if u < t + d:
            v = u - t
            if v < .115: return S_(0, .115, v) ** 1.3
            if v > d - .11: return 1 - S_(d - .11, d, v)
            w = ((v - .115) / .15) % 1; return 1 - .30 * math.sin(w * math.pi) ** 2
        t += d + rest
def stay(at, heading, seed=0, busy=1., look=None, base=None):
    """look = (yaw, pitch) of the head: keeps looking there"""
    def go(u):
        k = pecks(u, seed, busy) if busy else 0.; y, p, tl = glance(u, seed) if look is None else (*look, 6.); up = {**STAND, **(base or {})} if not busy else {**FORAGE, **(base or {})}; q = B.mix(up, DOWN, k); q['hy'] = y * (1 - S_(0, .5, k)); q['hp'] += p * (1 - k); q['hr'] = tl * (1 - k); q['pitch'] += .5 * (1 - k) * math.sin(u * 5 + seed); return dict(q, at=at, heading=heading)
    return go
def stride(u, v, seed=0):
    """walking on the spot at v cm a second: (pose, way in cm). Two steps to a stride; the head waits, then goes"""
    st = clamp(4.2 + v * .11, 4.5, 8.); T = st / max(v, .1); ph = u / T + .37 * seed; q = dict(pitch=17. + 2 * math.sin(TAU * ph), z=8.9 + .28 * math.cos(TAU * ph), roll=3.2 * math.sin(math.pi * ph), hp=-6., fly=.10, tp=-2.); f = ph % 1; hold = .62; reach = v * T * hold; q['ahead'] = .4 + reach * (.5 - f / hold) if f < hold else .4 + reach * (-.5 + S_(hold, 1, f)); q['above'] = -.25 * abs(q['ahead'] - .4)
    for c, o in (('l', 0.), ('r', .5)):
        g = (ph / 2 + o) % 1; duty = .60; run = 2 * st * duty
        if g < duty: q[c + 'f'] = 1.1 + run * (.5 - g / duty); q[c + 'toe'] = 34 * S_(duty - .16, duty, g)
        else: w = (g - duty) / (1 - duty); q[c + 'f'] = 1.1 + run * (-.5 + S_(0, 1, w)); q[c + 'z'] = 1.7 * math.sin(math.pi * w) ** .8; q[c + 'toe'] = lerp(34, -14, S_(0, .75, w)) * (1 - S_(.8, 1, w))
        q[c + 'x'] = .95 if c == 'l' else -.95
    return q, v * u
def hurry(at, heading, start, speed=34., seed=0, before=None, turn=0.):
    """hears it, looks up, and goes on foot"""
    before = before or stay(at, heading, seed, 1.); d = lambda h: Vector((math.sin(h), -math.cos(h), 0))
    def go(u):
        w = u - start
        if w < 0: return before(u)
        a = before(start); k = S_(0, .10, w); v = speed; run = v * (max(0., w - .09) + .04 * (math.exp(-max(0., w - .09) / .04) - 1)); q, _ = stride(max(0., w - .09), v, seed); h = heading + turn * S_(.03, .3, w); q = B.mix({n: x for n, x in a.items() if n not in ('at', 'heading')}, {**B.REST, **q, 'alert': .35, 'hp': 2.}, k); p = Vector(at)
        for i in range(12): z = i / 12; p = p + d(heading + turn * S_(.03, .3, w * z)) * (run * K / 12)
        return dict(q, at=tuple(p), heading=h)
    return go

# ---------- in the air
def beat(ph, k=1.):
    """one wing beat, ph in turns, 0 = wings up. k = 1 the first ones after the jump (they clap), 0 = travelling"""
    p = ph % 1; w = .5 + .04 * (1 - k)      # the way down takes a little longer when travelling
    x = p / w * .5 if p < w else .5 + (p - w) / (1 - w) * .5; c, s = math.cos(TAU * x), math.sin(TAU * x); dn, up = max(0., s), max(0., -s); top = lerp(54, 90, k); low = lerp(-34, -58, k); el = (top + low) / 2 + (top - low) / 2 * c
    return dict(el=el, er=el, sw=lerp(4, 10, k) - lerp(13, 28, k) * c, flex=lerp(.62, .92, k) * up ** .8 + lerp(.10, 0, k) , hel=-lerp(20, 44, k) * up ** .9 + lerp(5, 9, k) * dn + 6 * max(0., c) ** 4, tw=lerp(8, 13, k) * dn - lerp(12, 34, k) * up, htw=-lerp(10, 62, k) * up, bend=lerp(.34, .75, k) * dn - lerp(.10, .35, k) * up, twist=lerp(.15, 1., k) * up, bob=-lerp(.35, .7, k) * s)
class Way:
    """a smooth line through points (units), walked by distance; goes on straight behind its end"""
    def __init__(s, P, n=40):
        P = [Vector(p) for p in P]; Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; s.p = []
        for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): s.p += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / n for i in range(n))]
        s.p.append(P[-1]); s.l = [0.]; [s.l.append(s.l[-1] + (b - a).length) for a, b in zip(s.p, s.p[1:])]; s.length = s.l[-1]
    def at(s, d):
        if d <= 0: return s.p[0] + (s.p[1] - s.p[0]).normalized() * d
        if d >= s.length: return s.p[-1] + (s.p[-1] - s.p[-2]).normalized() * (d - s.length)
        import bisect; i = bisect.bisect_right(s.l, d) - 1; i = min(i, len(s.p) - 2); return s.p[i].lerp(s.p[i + 1], (d - s.l[i]) / max(1e-9, s.l[i + 1] - s.l[i]))
    def way(s, d, h=.04): v = s.at(d + h) - s.at(d - h); return v.normalized()
wrap = lambda a: (a + math.pi) % TAU - math.pi
def head_of(v, old): return old if math.hypot(v.x, v.y) < 1e-4 else math.atan2(v.x, -v.y)
def leave(at, heading, start, via, v0=.55, v1=2.6, accel=.42, rate=9.2, seed=0, before=None, crouch=.075, end=1.):
    """at start it hears it; crouch seconds later it is in the air. via = points in the air (units) it goes through; v0, v1 = speed of the jump and of the flight, units a second (life size would be .7 and 2.2)"""
    r = random.Random(seed * 31 + 7); before = before or stay(at, heading, seed, 1.); W = Way([at, *via]); go0 = start + crouch; ph0 = -.07; f1, f2, a1 = r.uniform(.9, 1.6), r.uniform(0, 6), r.uniform(.03, .06)
    dist = lambda w: v0 * w + (v1 - v0) * (w - accel * (1 - math.exp(-w / accel))) if w > 0 else 0.
    phase = lambda w: ph0 + rate * w * (1 - .12 * S_(.3, .9, w)) + a1 * math.sin(TAU * f1 * w + f2)      # quick at first, then loose
    def go(u):
        w = u - go0
        if u < start: return before(u)
        # Feet stay planted right through the double action: snap up to
        # look, compress the legs, then extend before leaving the ground.
        ready = dict(B.REST, z=8.7, pitch=18., alert=.72, hp=10., lift=13., tp=7.)
        if w < 0:
            c = (u - start) / crouch
            q = B.mix(before(start), ready, S_(0, .49, c))
            q['z'] += .76 * bump(c, 0, .42, .74) - 1.14 * bump(c, .42, .78, 1.)
            q['pitch'] -= 3. * bump(c, .46, .80, 1.)
            return dict(q, at=at, heading=heading)
        d = dist(w); p = W.at(d); v = W.way(max(d, .03)); k = 1 - S_(.10, .60, w)
        # On a nearly vertical spring the horizontal tangent may reverse.
        # Hold the take-off bearing until the bird has forward speed.
        steer = S_(.045, .43, math.hypot(v.x, v.y))
        h = heading + wrap(head_of(v, heading) - heading) * S_(0, .12, w) * steer
        turn = wrap(head_of(W.way(d + .12), h) - head_of(v, h))
        bank = clamp(-math.degrees(turn) * 1.1, -44, 44) * S_(.05, .2, w) * steer
        b = beat(phase(w), k); rise = math.degrees(math.asin(clamp(v.z, -1, 1)))
        # Clear the tail and the primary tips before the first downstroke.
        sprung = S_(0, .048, w); lifted = S_(.012, .086, p.z - at[2])
        pitch = lerp(24 + .32 * rise, 5 + .5 * rise, S_(.12, .70, w)) + 4 * math.sin(TAU * phase(w)) * k
        bob = b.pop('bob')
        q = dict(B.REST, **b)
        q.update(open=1., z=lerp(8.7, 9.6, sprung) + bob * S_(.04, .1, w),
                 pitch=lerp(18., pitch, lifted), roll=bank, alert=.72 * (1 - S_(.05, .22, w)),
                 fly=S_(.05, .28, w), hp=lerp(10., 2. + .25 * rise, S_(0, .3, w)), hr=bank * .3,
                 fan=S_(0, .065, w) * (1 - .82 * S_(.22, .8, w)),
                 tp=lerp(7., lerp(-14, -3, S_(.1, .6, w)) + 5 * math.sin(TAU * phase(w) + 1.) * k, lifted),
                 stand=1 - S_(.0, .035, w), ltoe=30 * sprung, rtoe=30 * sprung,
                 a1=lerp(82, 14, S_(.10, .34, w)), a2=lerp(74, 0, S_(.12, .38, w)), curl=S_(.06, .24, w))
        for key, da in (('er', .10), ('el', -.10)):
            q[key] = max(-10. - 50. * lifted, q[key] + da * bank)
        return dict(q, at=tuple(p), heading=h)
    go.air = go0; go.beats = lambda: [go0 + x for x in _tops(phase)]; return go
def _tops(phase, top=2.):
    """when the wings are at their highest"""
    o, n, x = [], 0, 0.
    while x < top:
        if phase(x) >= n: o.append(x); n += 1
        x += .002
    return o
def cruise(via, speed=3.2, rate=8.6, seed=0, start=None, shift=0., amp=0., at0=None):
    """travelling; via = points in the air (the bird is at the first one at u = start; None: at the second one at u = 0). shift = beats ahead of the others; at0 = exactly this moment of the beat at u = 0 (stills)"""
    r = random.Random(seed * 17 + 3); W = Way(via); o, f1, f2, sw = r.random(), r.uniform(.5, 1.1), r.uniform(0, 6), r.uniform(.012, .03)
    start = -W.l[40] / speed if start is None else start; phase = lambda w: o + shift + rate * w + .16 * math.sin(TAU * f1 * w + f2)
    if at0 is not None: o += at0 - phase(-start)
    def go(u):
        w = u - start; d = speed * w; v = W.way(d); h = head_of(v, 0.); bank = clamp(-math.degrees(wrap(head_of(W.way(d + .3), h) - head_of(W.way(d - .3), h))) * .8, -40, 40) + 5 * math.sin(w * 3 + f2); b = beat(phase(w), amp); rise = math.degrees(math.asin(clamp(v.z, -1, 1))); q = {**B.REST, **b}; bob = q.pop('bob'); p = W.at(d) + Vector((0, 0, sw * math.sin(w * 2.6 + f2)))
        q.update(open=1., z=bob, pitch=5 + .7 * rise + 2 * math.sin(TAU * phase(w)), roll=bank, fly=1., hp=1 + .3 * rise, hr=.25 * bank, fan=.10 + .05 * math.sin(w * 4 + f2), tp=-2., stand=0., a1=13., a2=0., curl=1.); return dict(q, at=tuple(p), heading=h)
    go.beats = lambda: [start + x for x in _tops(lambda x: phase(x) - math.floor(phase(0)) - 1)]; return go
def glide(via, speed=2.6, seed=0, start=0., vee=26.):
    """wings held up in a V, tips bent, a touch of rocking"""
    W = Way(via); r = random.Random(seed * 23 + 1); f = r.uniform(0, 6)
    def go(u):
        w = u - start; d = speed * w; v = W.way(d); h = head_of(v, 0.); rock = 4 * math.sin(w * 5 + f); bank = clamp(-math.degrees(wrap(head_of(W.way(d + .3), h) - head_of(W.way(d - .3), h))) * .8, -40, 40) + rock; rise = math.degrees(math.asin(clamp(v.z, -1, 1))); q = dict(B.REST, open=1., z=0., pitch=4 + .5 * rise, roll=bank, el=vee, er=vee, sw=2., flex=.16, tw=3., hel=-4., bend=.42, fly=1., hp=0., hr=.3 * bank, fan=.32, tp=-3., stand=0., a1=13., a2=0., curl=1.); return dict(q, at=tuple(W.at(d)), heading=h)
    return go
def land(at, heading, touch, frm, seed=0, after=None, rate=8.8, v=2.4):
    """from the point frm to at, feet down at u = touch"""
    after = after or stay(at, heading, seed, 0.); a, b = Vector(frm), Vector(at); fwd = Vector((math.sin(heading), -math.cos(heading), 0)); m = b - fwd * .34 + Vector((0, 0, .11)); W = Way([a, m, b]); T = W.length / v * 1.5; r = random.Random(seed + 5); o = r.random()
    def go(u):
        w = u - touch
        if w >= .16: return after(u)
        x = clamp(1 + w / T, -9, 1); d = W.length * (1 - (1 - x) ** 1.6) if x > 0 else W.length * 1.6 * x; p = W.at(d); br = S_(-.42, -.12, w); ph = o + rate * (w + .16); bt = beat(ph, br); q = {**B.REST, **bt}; bob = q.pop('bob'); hd = head_of(W.way(d), heading); h = hd + wrap(heading - hd) * S_(-.35, -.05, w)
        air = dict(q, open=1., z=9.4 + bob, pitch=lerp(6, 52, br), fly=1 - br, alert=.4 * br, hp=lerp(0, -10, br), fan=lerp(.1, 1., br), tp=lerp(-2, -20, br), stand=S_(-.03, 0, w), lf=1.6, rf=1.6, a1=lerp(14, 112, S_(-.36, -.14, w)), a2=lerp(0, 128, S_(-.36, -.10, w)), curl=1 - S_(-.32, -.12, w))
        if w < 0: return dict(air, at=tuple(p), heading=h)
        g = after(u); e = {n: y for n, y in g.items() if n not in ('at', 'heading')}; k = S_(0, .16, w); m_ = B.mix(air, {**B.REST, **e}, k); m_['z'] -= 1.7 * math.sin(math.pi * clamp(w / .15)); m_['open'] = 1. if w < .05 else 0.; m_['lift'] = 16 * (1 - S_(.05, .16, w)); m_['el'] = m_['er'] = lerp(70, 40, w / .05); m_['flex'] = clamp(.4 + w / .05); return dict(m_, at=tuple(at), heading=heading)
    return go

# ---------- into the film
class Bird:
    def __init__(s, act, q='bar', S=None, size=1., fine=True, shutter=1.):
        s.shutter = shutter
        s.r = B.make(q, fine); s.act, s.size = act, size; s.P = B.parts(s.r); s.all = [s.r, *s.P.values()]; s.r.scale = (size,) * 3
        if S: S.track(*s.all)
    def set(s, u, near=None): q = s.act(u); s.r.location = q.pop('at'); s.r.rotation_euler = (0, 0, q.pop('heading')); return B.pose(s.r, near, **q)
    def keys(s, f):
        for o in s.all:
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); k = o.type == 'MESH' and o.data.shape_keys
            if k: [b.keyframe_insert('value', frame=f) for b in k.key_blocks[1:]]
def fly(birds, still, blur=.5):
    def at(t):
        f = t * BEAT; h = blur / 2
        for b in birds:
            near = None
            if not still:
                # At full shutter a small bird moves farther than its own
                # length during the exposure. Keep the centre pose and
                # feather detail, shorten only its motion sample. The
                # bird sweeping across the lens keeps a long exposure.
                for e in (-h, h):
                    near = b.set((f + e * b.shutter) / FPS, near)
                    b.keys(f + e + 100)
            b.set(f / FPS, near)
    at.birds = birds; return at
class Eye:
    """a camera as the picture: point(x, y, depth) and its inverse seen(p) (0..1, from the upper left)"""
    def __init__(s, cam, res=(1080, 1920)):
        m, lens = cam
        s.o = m.translation.copy()
        s.r, s.u, s.f = m.col[0].xyz.normalized(), m.col[1].xyz.normalized(), -m.col[2].xyz.normalized()
        # AUTO sensor fit uses the long side. film.setup() hasn't set the
        # render size yet when flock() is called, so use the shot's format.
        w, h = res
        s.kx, s.ky = (36 * v / (lens * max(w, h)) for v in (w, h))
    def point(s, x, y, d):
        return s.o + s.f * d + s.r * ((x - .5) * s.kx * d) + s.u * ((.5 - y) * s.ky * d)
    def seen(s, p):
        q = Vector(p) - s.o; d = q.dot(s.f)
        return .5 + q.dot(s.r) / (d * s.kx), .5 - q.dot(s.u) / (d * s.ky), d

def drop(x, y, z=.40, keep=('tile', 'track', 'ground', 'lawn.sod', 'bed', 'kerb', 'pave', 'road')):
    """height of the ground at a place of the board"""
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector((x, y, z))
    for _ in range(40):
        hit, p, n, i, ob, mw = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: return L.GROUND
        if not ob.hide_render and (ob.name.startswith(keep) or ob.data.name.startswith(('slab-', 'trail'))): return p.z
        o = p - Vector((0, 0, .002))
    return L.GROUND
# ---------- the shots. Places are read off the picture (0..1 from the upper left, depth in units), so they follow the camera; frames count from the start of the shot at 30 a second
def toward(a, b): d = Vector(b) - Vector(a); return math.atan2(d.x, -d.y)
def on_board(x, y):
    return Vector((x, y, drop(x, y)))
def piece(S, name):
    return next(o.location.copy() for o in S.tracked if not o.parent and o.name.startswith('Piece • ' + name))

def launch(S, coat, seed, p, heading, start, up, via, duration, rate, fine=False, size=1., shutter=.22):
    """Feet and time belong to the board. The flight ends at a camera mark
    after duration frames. Integrate the acceleration ramp to meet it."""
    t, a = duration / FPS, .105
    ramp = a * (1 - math.exp(-t / a))
    v0 = 2.2
    v1 = (Way([p, *via]).length - v0 * ramp) / (t - ramp)
    act = leave(tuple(p), heading, start / FPS, via, seed=seed, crouch=(up - start) / FPS,
                v0=v0, v1=v1, accel=a, rate=rate, before=stay(tuple(p), heading, seed, 1.4))
    return Bird(act, coat, S, size, fine, shutter)

def bend_(eyes, S):
    """22. The shoe hits the bend on twelve. Feed on 28, 29 and the inside
    verge. Split around the run, leaving the middle to the shoe. One
    flies close, continuing up above the lens after it leaves frame."""
    E = eyes[3]; tiles, _ = L.tiles(); birds = []
    # tile, along, across, plumage, seed, turn, startle, spring, rate,
    # shoulder of the arc and exit (picture x, y, depth), flight time
    marks = [
        (28,-.105,.215,'bar',     1, -86, 12., 14., 9.9, (.85,.48,2.19), (.78,-.06,2.10), 11.8),
        (28, .203,.041,'checker', 2,  62, 12.8,15.5,9.1, (1.02,.61,1.61),(1.41,.10,1.15), 11.6),
        (28, .10,-.41, 'bar',     7,  -7, 12.9,15.6,9.5, (.13,.56,1.85), (-.38,.08,1.15), 10.),
        (28,-.21,-.69, 'pale',    3,-101, 13.2,15.9,8.7, (.10,.47,2.37), (.145,.04,2.52), 11.4),
        (28, .22,-.65, 'checker', 6, -58, 14., 16.6,9.3, (.03,.60,1.47), (-.37,.16,1.22), 10.),
        (28, .283,.25, 'bar',     4, -55, 12.4,14.65,10.,(.97,.50,1.85), (.89,-.06,1.69), 11.4),
        (29,-.23,-.596, 'checker', 8, -62, 14.5,17., 9.6, (.07,.58,1.26), (-.15,-.08,1.08),10.3),
        (29,-.20,-.105,'bar',    11,  20, 16., 18.7,9.0, (1.027,.61,.91),(.46,-.24,.46), 8.1)]
    for i, along, side, coat, seed, turn, start, up, rate, a, b, duration in marks:
        x, y, h = tiles[i]; c, s = math.cos(h), math.sin(h)
        p = on_board(x + along * c - side * s, y + along * s + side * c)
        # Keep the kerb bird parallel to the narrow strip of stone.
        heading = h + math.pi / 2 if side == -.41 else toward(p, E.o) + rad(turn)
        via = [eyes[5].point(*a), eyes[-1].point(*b)]
        birds.append(launch(S, coat, seed, p, heading, start, up, via, duration, rate,
                            fine=seed in (8, 11), size=random.Random(seed).uniform(.96, 1.05),
                            shutter=.86 if seed == 11 else .29))
    return birds

def door(eyes, S):
    """60. Three take off behind the bag, then peel off above its left
    shoulder. The camera follows the shoe right up to the stadium."""
    bag = piece(S, 'backpack'); E = eyes[5]; bx, _, _ = E.seen(bag)
    x = clamp(bx, .125, .21); birds = []
    for i, (dx, dy, coat, turn, f, rate, offset, exit_x) in enumerate((
            (-.61, .374, 'bar', -48, 14., 9.7, -.030, -.01),
            (-.29, .275, 'checker', 101, 14.8, 8.8, .092, .07),
            (-.64, .009, 'pale', -70, 15.6, 9.2, -.065, -.14))):
        p = on_board(bag.x + dx, bag.y + dy)
        depth = E.seen(p)[2]
        # The middle bird stays behind the swinging shoulder strap until it clears the bag.
        via = [E.point(x + offset, .395 + .018 * i, depth + (.34 if i == 1 else -.18)),
               eyes[-1].point(exit_x, -.08 + i * .069, depth + (.73 if i == 1 else -.52 - i * .12))]
        birds.append(launch(S, coat, 21 + i, p, toward(p, E.o) + rad(turn),
                            f, f + 2., via, 11. - .65 * i, rate))
    return birds

def crossing(eyes, S):
    """75. The low one disappears behind the crown. A ragged line,
    travelling slightly away from us, with the others against the sky."""
    E = eyes[3]; x, y, _, scale = L.PLACE['merlion']
    X, Y, depth = E.seen((x, y, L.GROUND + .01 + 2. * scale)); birds = []
    for i, (dx, dy, dz, coat) in enumerate((
            (.204, -.046, .48, 'bar'), (.103, -.090, .84, 'checker'),
            (.069, .008, .57, 'bar'), (.002, -.058, .44, 'pale'),
            (-.099, -.091, .79, 'bar'), (-.14, -.051, .53, 'checker'))):
        d = depth + dz
        p = E.point(X + dx, Y + dy, d)
        v = E.r * (E.kx * d * (.98 + .03 * (i % 3))) + E.u * (.16 + i * .024) + E.f * .31
        act = cruise([p - v * .5, p, p + v * .5], speed=v.length,
                     start=BEAT / (2 * FPS) - .5, rate=8.55 + (i * .41) % 1.1, seed=i + 75,
                     shift=(0., -.18, .04, .16, .41, -.32)[i])
        birds.append(Bird(act, coat, S, .96, fine=False, shutter=.45))
    return birds

def flats(eyes, S):
    """33. The group on the path and lawn all look up at the backpack.
    Keep the roof clear so the scale of the food hall is unambiguous."""
    bag = piece(S, 'backpack'); birds = []
    # Stand on the flat of the tile, the kerb and the grass beside the
    # crossing. The strip between tiles is a deep slot.
    for i, (x, y, coat, turn, tilt) in enumerate((
            (-1.48, 3.43, 'checker', -21, 16), (-1.225, 3.092, 'bar', -44, 23),
            (-1.06, 2.975, 'pale', -35, 13))):
        p = on_board(x, y)
        pose = dict(pitch=21. + i % 2, z=9.55, tp=6., alert=.34 + .1 * i)
        act = stay(tuple(p), toward(p, bag) + rad(turn), i + 41, 0.,
                   look=(-turn, tilt + 4), base=pose)
        birds.append(Bird(act, coat, S))
    return birds

def board(eyes, S):
    """53. One low flock over the shallows. Daybreak shadows fall
    three heights to the left, into the gaps between the birds."""
    birds = []; r = random.Random(53); C = Vector((1.40, -6.27, .19))
    for i, (a, b, ph, coat) in enumerate((
            (-.25,-.31,.08,'bar'), (-.43,.11,.45,'checker'), (-.59,.50,.16,'bar'),
            (-.70,-.56,.93,'pale'), (-1.38,.08,.55,'bar'), (-1.67,-.56,.38,'checker'))):
        p = C + Vector((a, b, r.uniform(-.012, .02)))
        d = Vector((1, .10 + r.uniform(-.09, .09), 0)).normalized()
        act = cruise([p - d * 1.5, p, p + d * 1.5], speed=3., rate=8.8, seed=i + 53, at0=ph)
        birds.append(Bird(act, coat, S, 1.25, fine=False))
    return birds

# D, the gardens: the flock of 22, at the same bend, for a camera that moves. Everything in places of the board: ring tile, side of it (+ = the beach), plumage, seed,
# where it looks (degrees, 0 = at us), share of its time it spends pecking, frame of the fright, of the jump, wing beats a second, the air it goes through, speed.
# Nobody stands on the way of the hen (tile 29.27), nobody in the stones and tufts beside tile 28 (rock at side .69-.88, grass at tile 28.3), and the beaks stay off the edge of the path (side .42) when they peck. The shoe turns to them, crouches, and comes: they are up before it lands. Those on the left climb over the rain tree and away, the others out over the beach
GARDEN = [
    (30.02, -.10, 'bar',      1,  78, 1.3, 175.0, 177.2, 9.9, ((-9.22, 1.95, 1.15), (-8.92, 1.25, 2.10), (-8.95, -.8, 2.95)), 3.5),
    (29.86,  .27, 'bar',      2, -92,  .7, 176.4, 178.6, 9.3, ((-10.55, 1.75, .85), (-11.60, 1.20, 1.60), (-13.4, .4, 2.1)), 3.3),
    (29.80, -.21, 'checker',  3, 100,  .9, 177.2, 179.6, 8.8, ((-8.98, 1.58, .85), (-8.30, .85, 1.80), (-9.40, -.9, 2.55)), 3.1),
    (29.66,  .64, 'bar',      6,  52, 1.2, 177.6, 179.8, 9.5, ((-10.95, 1.95, .90), (-12.00, 1.50, 1.55), (-13.8, .8, 2.0)), 3.2),
    (28.51,  .58, 'checker',  7, -94,  .8, 180.2, 182.6, 9.7, ((-11.00, 1.10, .95), (-11.90, .60, 1.65), (-13.5, -.2, 2.05)), 3.1),
    (28.15,  .58, 'pale',     8,  45, 1.0, 181.2, 183.6, 8.9, ((-11.45, .45, .95), (-12.30, -.05, 1.60), (-13.8, -.9, 2.0)), 3.0),
    (28.45, -.52, 'checker', 11, 140, 1.2, 183.6, 186.0, 9.1, ((-9.95, 1.05, .85), (-10.60, .75, 1.45), (-12.2, .1, 2.1)), 3.3),
    (28.05, -.74, 'bar',      4, -40, 1.4, 184.4, 186.8, 9.6, ((-9.85, .95, .85), (-10.50, .50, 1.50), (-12.0, -.3, 2.1)), 3.1)]
def garden(eyes, S, first=99, last=214):
    """out of the picture before the first and after the last frame, so they may come and go there. Baked here, like passage(): nobody else has to carry sixteen parts of eight birds through 290 frames"""
    from assemble import ring; flock = []
    for tile, side, coat, seed, look, busy, start, up, rate, via, speed in GARDEN:
        x, y, h = ring(tile); p = on_board(x - math.sin(h) * side, y + math.cos(h) * side); heading = math.pi + rad(look)
        act = leave(tuple(p), heading, start / FPS, via, v0=2.2, v1=speed, accel=.12, rate=rate, seed=seed, crouch=(up - start) / FPS, before=stay(tuple(p), heading, seed, busy))
        flock.append(Bird(act, coat, size=random.Random(seed).uniform(.96, 1.05), fine=True, shutter=.35))
    pose = fly(flock, False, S.cfg['blur'] or .5)
    for f in range(first, last + 1):
        pose(f / BEAT)
        for b in flock:      # folded wings on the ground, open ones in the air: pose() shows the right ones
            for o in b.all: o.keyframe_insert('hide_render', frame=100 + f)
    for b in flock:
        for o in b.all:
            for f in (first - 1, last + 1): o.hide_render = True; o.keyframe_insert('hide_render', frame=100 + f)
    print('PIGEONS', len(flock), 'in the gardens', first, last, [tuple(round(v, 2) for v in b.act(0.)['at']) for b in flock], flush=True)

FLOCKS = {'22': bend_, '33': flats, '33-mask': flats, '33-piece': flats,
          '53': board, '60': door, '75': crossing}
def passage(cams, shot, S):
    """A short flight over the bay or the east shore. Stage it against
    open sky from the nearest sample, then leave its path in world space.
    A second of wing beats needs no keys for the other 48 beats."""
    # Stay out of the held race portrait over tile 41 (beats 21–25).
    window = {'H': (.5, 3.), 'F': (25., 27.), 'pano-lap': (25., 27.),
              'pano-east': (6.5, 10.)}.get(str(shot))
    if not window or S.cfg['still'] or len(cams)<2: return
    survey = getattr(S,'garden_view',(None,))[0]
    focus = getattr(survey,'focus_run',())
    choices = []
    for i,cam in enumerate(cams):
        beat = i*S.cfg['beats']/(len(cams)-1)
        if not window[0] <= beat <= window[1]: continue
        view = Eye(cam,S.cfg['res'])
        if abs(view.r.z)>.38 or view.o.z>5: continue
        # Keep the little silhouettes on the plane of focus when the
        # camera is low. A fixed distance makes them read as dust.
        d = min(focus,key=lambda p:abs(p[0]-beat))[1] if focus else 1.65/view.kx
        d = clamp(d,1.31/view.kx,2.55/view.kx)
        centre = view.point(.5,.217,d)
        if centre.z < 1.18: continue
        score = min(centre.z,3.) - .2*abs(view.o.z-1)
        choices.append((score,beat,view,d))
    if not choices: return
    _,beat,view,d = max(choices,key=lambda a:a[0])
    f = round(beat*BEAT)
    vel = view.r.copy()
    vel.z = .065
    vel.normalize()
    flock = []
    for i,(coat,u,v,z) in enumerate([('bar',.635,.218,.07),
                                     ('pale',.48,.179,0.),('checker',.35,.25,.19)]):
        p = view.point(u,v,d+z)
        speed = 3.26+.12*i
        path = [p-vel*speed,p,p+vel*speed]
        act = cruise(path,speed=speed,rate=8.48+.34*i,seed=i+75,start=f/FPS-1.)
        flock.append(Bird(act,coat,size=.81,fine=False,shutter=.45))
    # Bake locally, without registering the entire skeleton in Stage.track.
    pose = fly(flock,False,S.cfg['blur'] or .5)
    for j in range(f-30,f+31):
        pose(j/BEAT)
        for b in flock: b.keys(100+j)
    for bird in flock:
        for obj in bird.all:
            if obj.hide_render: continue  # the folded-wing meshes stay hidden
            for offset,hide in [(-31,True),(-30,False),(30,False),(31,True)]:
                obj.hide_render = hide
                obj.keyframe_insert('hide_render',frame=100+f+offset)
    print('PIGEONS',len(flock),'at beat',round(beat,2),flush=True)

def flock(cams, shot, S):
    if str(shot) == 'D': return garden([Eye(c, S.cfg['res']) for c in cams], S)
    if S.cfg.get('sky'): return passage(cams,shot,S)
    f = FLOCKS.get(str(shot))
    if not f: return None
    birds = f([Eye(c, S.cfg['res']) for c in cams], S)
    print(f'PIGEONS {len(birds)}', flush=True)
    return fly(birds, S.cfg['still'], S.cfg['blur'] or .5)

# ---------- the neutral stage
def studio(name):
    import kit; from PIL import Image; import subprocess; quick = 'quick' in sys.argv; s = kit.reset(); O = os.path.join(kit.OUT, 'birds'); os.makedirs(O, exist_ok=True); lens = 60
    if name == 'takeoff': A = [(leave((-.14, 0, 0), rad(100), .10, [(-.02, -.01, .16), (.30, -.05, .42), (.9, -.2, .62)], seed=1, before=stay((-.14, 0, 0), rad(100), 3, 1.)), 'bar'), (leave((.10, .22, 0), rad(10), .17, [(.09, .14, .17), (-.02, -.2, .42), (-.3, -.9, .60)], seed=4), 'checker')]; T, cam = range(0, 24), ((-.10, -1.75, .34), (.06, .1, .24))
    if name == 'cruise': A = [(cruise([(-.9, 0, .3), (0, .05, .34), (.9, 0, .4)], 2.2, seed=1), 'bar'), (cruise([(-1.05, .2, .16), (0, .1, .16), (.9, .1, .22)], 2.2, seed=2), 'pale')]; T, cam = range(-7, 8), ((0, -2.1, .2), (0, 0, .26))
    if name == 'walk': A = [(lambda u: dict(stride(u, 16., 0)[0], at=(-.25 + 16. * u * K, 0, 0), heading=rad(90)), 'bar'), (hurry((-.10, .12, 0), rad(80), .3, seed=2, turn=rad(20)), 'checker')]; T, cam = range(0, 40, 2), ((0, -1.4, .16), (0, 0, .06))
    if name == 'peck': A = [(stay((-.16, 0, 0), rad(75), 1), 'bar'), (stay((.02, .06, 0), rad(140), 2), 'pale'), (stay((.19, -.02, 0), rad(-60), 5), 'checker')]; T, cam = range(0, 40, 2), ((0, -1.4, .22), (0, 0, .05))
    if name == 'land': A = [(land((.05, 0, 0), rad(70), .62, (-.75, .15, .42), 1), 'bar')]; T, cam = range(4, 28), ((0, -1.7, .28), (-.08, 0, .16))
    if name == 'glide': A = [(glide([(-.9, 0, .5), (0, -.05, .36), (.9, 0, .22)], 2.2, 1), 'bar')]; T, cam = range(2, 22, 2), ((0, -2., .1), (0, 0, .3))
    birds = [Bird(a, q) for a, q in A]; go = fly(birds, False)
    for f in range(T[0] - 1, T[-1] + 2):
        go(f / BEAT)
        for b in birds:
            b.keys(f + 100)
            for o in b.all: o.keyframe_insert('hide_render', frame=f + 100)
    from film import curves
    for a in bpy.data.actions:
        for cv in curves(a):
            for q in cv.keyframe_points: q.interpolation = 'LINEAR'
    kit.studio(.5); kit.camera(*cam, lens); r = s.render; r.use_motion_blur = True; r.motion_blur_shutter = .5; r.resolution_x, r.resolution_y = (640, 400); s.cycles.samples = 14 if quick else 40; s.cycles.adaptive_threshold = .05; F = []
    with kit.gpu():
        for f in T: s.frame_set(f + 100); r.filepath = f'{O}/{name}-{f:03d}.png'; bpy.ops.render.render(write_still=True); F.append(r.filepath)
    I = [Image.open(f).convert('RGB').resize((480, 300), Image.LANCZOS) for f in F]; c = 5; o = Image.new('RGB', (c * 480, -(-len(I) // c) * 300)); [o.paste(im, (i % c * 480, i // c * 300)) for i, im in enumerate(I)]; o.save(f'{O}/{name}.jpg', quality=90); print('SHEET', f'{O}/{name}.jpg', flush=True)
    step = T[1] - T[0]; open(f'{O}/list.txt', 'w').write(''.join(f"file '{f}'\nduration {step / 30:.4f}\n" for f in F)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{O}/list.txt', '-vf', 'fps=30,setpts=4*PTS', '-pix_fmt', 'yuv420p', '-crf', '18', f'{O}/{name}.mp4']); os.remove(f'{O}/list.txt'); [os.remove(f) for f in F]
if __name__ == '__main__':
    for n in [a for a in sys.argv[1:] if a != 'quick']:
        if n == 'look':      # the bird itself, close: out/birds/look.jpg
            import kit; from PIL import Image; kit.reset(); kit.studio(1.6); O = os.path.join(kit.OUT, 'birds'); os.makedirs(O, exist_ok=True); w, h = (900, 640); I = []; q_ = 'quick' in sys.argv
            air = dict(z=0., open=1., stand=0.); up = dict(air, pitch=34, fly=.6, hp=4, el=74, er=74, sw=-4, bend=.1, fan=.9, tp=-14, a1=60, a2=40, curl=.4); level = dict(air, pitch=6, fly=1., hp=0, el=6, er=6, sw=6, tw=6, bend=.35, fan=.3, tp=-2, a1=13, a2=0, curl=1.)
            V = [('bar', {}, 78, (0, 0, .055), .62, 7), ('bar', dict(hy=-20), 30, (0, 0, .055), .62, 12), ('checker', dict(DOWN), 100, (0, 0, .045), .62, 14), ('pale', dict(pitch=36, alert=.8, hy=40, hp=2, z=9.4), 60, (0, 0, .06), .66, 8), ('green', dict(pitch=30, hp=0), 82, (0, 0, .055), .62, 8), ('greenhen', dict(hy=-30), 200, (0, 0, .055), .62, 18), ('bar', up, 70, (0, 0, .28), 1.1, 4), ('checker', level, 40, (0, 0, .30), 1.15, 34), ('bar', level, 40, (0, 0, .42), 1.15, -18), ('bar', {}, 70, (.036, -.013, .088), .30, 6)]
            with kit.gpu():
                for i, (q, p, az, c, d, e) in enumerate(V):
                    b = B.make(q); b.location = (i * 1.6, 0, 0 if p.get('stand', 1) else c[2]); B.pose(b, **p); t = Vector(c) + Vector((i * 1.6, 0, 0)); [setattr(o, 'location', (o.location.x + (1.6 if i else 0.), *o.location[1:])) for o in bpy.context.scene.objects if o.type == 'LIGHT' and o.data.type == 'AREA']; b.rotation_euler.z = rad(az); el = rad(e); f = f'{O}/look-{i}.png'; kit.shot(f, t + Vector((0, -math.cos(el), math.sin(el))) * d, t, 70, (w, h), 24 if q_ else 80); I.append(Image.open(f).convert('RGB'))
            o = Image.new('RGB', (2 * w, -(-len(I) // 2) * h)); [o.paste(im, (i % 2 * w, i // 2 * h)) for i, im in enumerate(I)]; o.save(f'{O}/look.jpg', quality=92); print('SHEET', f'{O}/look.jpg', flush=True)
        else: studio(n)
