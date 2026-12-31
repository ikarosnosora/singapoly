"""Take E, 14 beats. One camera, no cut. t = beats of the take.
 0    the flats, the last drops; shoe and backpack on the wet road, a first warm streak
 0.3  a die, thrown from above: 0.6 it strikes the road, one high bounce over the backpack, 1.5, 2.05; 2.3 it lies on its six for a blink, still has some way on it, climbs its last edge,
 3.05 hangs there for half a beat, falls over: 4.0 the die comes to rest, right under the camera. It stands before us until 6.5, nothing else moves
 6.5  out again, low along the road, against the light. The shoe moves (8.35, 8.85, 9.35)
10.5  the pack; the shoe looks up at it; 11.93 it is torn, the gel swells and fills the lens, 13.86 blue
Everything here moves in road numbers (tile, side; side + = away from the city = towards the camera)."""
from film import *
import os
CLEAR = os.getenv("GEL") != "old"
from fx import impact, wet, gel as G
import joints as J, bay, dice, gel, numpy as np
from bay import sm, back, keys, hill, ring_out, step, tipped, follow_through, rocker, TOP
START = 94; HIT1, HIT2, HIT3, LIES, HANG, FLAT, PACK, TEAR = .6, 1.5, 2.05, 2.3, 3.05, 4., 10.5, 14 - 29 / 14
SCR = [(8.35, .29, .34), (8.85, .21, .28), (9.35, .13, .21)]      # the shoe scrapes backwards: start, length, time it takes
T0S, T0B = (J.D_E['pieces'][k][0] for k in ('shoe', 'backpack'))      # where take D leaves them; everything else is counted from there
D1, D2 = (T0B - .43, -.30), (T0S + .10, .10); SHOE, BAG = (T0S + 1.22, .16), (T0B - .30, -.12); GEL = (T0S + 2.62, -.17); GK, FRONT = 2.0 / 2.6, 21.      # FRONT: compass direction the print looks to
DIE = .5; ABOVE = (lambda o: (lambda a: a + (14 - a) * .75)(math.degrees(math.atan2(o[1], o[0]))))(np.subtract(*J.D_E['cam'][:2]))      # compass direction of the camera when it hangs over the die: the rows lie square in the picture there
def spot(tile, side=0.): x, y, h = ring(tile); return Vector((x - math.sin(h) * side, y + math.cos(h) * side, TOP)), h
# ---------- the camera: one C2 curve
class Curve:
    """cubic spline through (time, values); starts with the speed v0, ends with v1"""
    def __init__(s, T, V, v0, v1):
        s.T, s.V = np.asarray(T, float), np.asarray(V, float); n = len(T); h = np.diff(s.T); A, B = np.zeros((n, n)), np.zeros_like(s.V); d = np.diff(s.V, axis=0) / h[:, None]
        A[0, 0], A[0, 1], B[0] = 2 * h[0], h[0], 6 * (d[0] - v0); A[-1, -1], A[-1, -2], B[-1] = 2 * h[-1], h[-1], 6 * (np.asarray(v1) - d[-1])
        for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; B[i] = 6 * (d[i] - d[i - 1])
        s.M = np.linalg.solve(A, B); s.h, s.v0, s.v1 = h, np.asarray(v0, float), np.asarray(v1, float)
    def __call__(s, t):
        if t <= s.T[0]: return s.V[0] + s.v0 * (t - s.T[0])
        if t >= s.T[-1]: return s.V[-1] + s.v1 * (t - s.T[-1])
        i = int(np.searchsorted(s.T, t, 'right') - 1); h, a, b = s.h[i], s.T[i + 1] - t, t - s.T[i]
        return (s.M[i] * a ** 3 + s.M[i + 1] * b ** 3) / (6 * h) + (s.V[i] / h - s.M[i] * h / 6) * a + (s.V[i + 1] / h - s.M[i + 1] * h / 6) * b
def camera_path():
    """az, el, distance round a centre, lens. The first knot is the join with take D, place, target and speed"""
    p, q, lens = J.D_E['cam']; o = np.subtract(p, q); d = float(np.linalg.norm(o)); az, el = math.degrees(math.atan2(o[1], o[0])), math.degrees(math.asin(o[2] / d)); v = np.asarray(J.D_E['speed'], float); r = o / d; a_, e_ = math.radians(az), math.radians(el)
    ea, ee = np.array((-math.sin(a_), math.cos(a_), 0)), np.array((-math.sin(e_) * math.cos(a_), -math.sin(e_) * math.sin(a_), math.cos(e_))); v0 = [math.degrees(v @ ea / (d * math.cos(e_))), math.degrees(v @ ee / d), v @ r, 0, 0, 0, 0]
    D, _ = spot(*D2); top = D.z + DIE; s, _ = spot(SHOE[0]); g, _ = spot(*GEL); m = (s + g) / 2
    ang = lambda k: az + (14 - az) * k; c = lambda n, side, z: (*spot(n, side)[0][:2], z); n = D2[0]      # one way round, wherever take D leaves the camera; ABOVE lies on that way
    p0 = D - TO * DIE; e = (p0 + D) / 2
    K = [(0, az, el, d, *map(float, q), lens),
         (.8, ang(.09), 10.5, 3.92, *c(T0B + .42, 0, 1.20), 35),
         (1.6, ang(.30), 16, 3.50, *c(T0B + .62, 0, 1.02), 35),
         (2.4, ang(.55), 26, 2.70, p0.x, p0.y, .74, 35),
         (3.1, ang(.70), 36, 2.05, e.x, e.y, .68, 35),
         (3.6, ang(.74), 45, 1.75, e.x + .05, e.y + .03, .70, 35),
         (4.3, ang(.75), 84, .945, D.x, D.y, top, 36),
         (6.5, ang(.75), 84, .895, D.x, D.y, top, 36),
         (6.8, ang(.755), 81.5, .96, D.x + .01, D.y, top, 36),
         (7.7, 23, 27, 2.45, *c(n + .27, 0, .86), 35),
         (8.8, 17, 9, 3.65, m.x - .28, m.y - .05, 1.16, 35),
         (10.7, 17, 4, 3.55, m.x - .18, m.y - .10, 1.22, 35),
         (11.35, 17.5, -3, 2.95, g.x - .10, g.y + .19, 1.36, 34),
         (12.0, 20, -4, 1.72, g.x, g.y, 1.88, 32),
         (12.6, 21, 5, 1.62, g.x, g.y, 2.22, 34),
         (13.2, 20, 10, 1.36, g.x + .04, g.y, 2.40, 35),
         (14.0, 19, 14, 1.08, g.x + .06, g.y, 2.54, 35)]
    # there, a hold of more than a second with nothing in it but a very slow push, and out
    j = next(i for i, k in enumerate(K) if k[0] == 4.3); T, V = [k[0] for k in K], [k[1:] for k in K]; push = np.subtract(V[j + 1], V[j]) / (T[j + 1] - T[j]); c1, c2 = Curve(T[:j + 1], V[:j + 1], v0, push), Curve(T[j + 1:], V[j + 1:], push, [0, 3, -.25, 0, 0, .1, 0]); c = lambda t: (c1 if t < 5.5 else c2)(t)
    def at(t):
        a, e, d, x, y, z, f = map(float, c(t)); a, e = math.radians(a), math.radians(e); q = Vector((x, y, z)); return q + d * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))), q, f
    return at
# ---------- the die
TO = Vector((math.cos(math.radians(ABOVE)), math.sin(math.radians(ABOVE)), 0)); AXIS = Vector((-TO.y, TO.x, 0))      # the way of the last roll: towards the camera.
def theta(t):
    """the last roll in degrees: 0 = it lies on the face before, 90 = over. It comes down tilted, claps flat, climbs, hangs just before the top, goes over like a pendulum that stood on its head"""
    if t < LIES: return -38 * (LIES - max(t, HIT3)) / (LIES - HIT3)
    if t < HANG: return 42 * (1 - (1 - (t - LIES) / (HANG - LIES)) ** 2)
    if t < FLAT: return 42 + 48 * (math.cosh(6 * (t - HANG)) - 1) / (math.cosh(6 * (FLAT - HANG)) - 1)
    d = t - FLAT; return 90 - 2.6 * abs(math.sin(TAU * d * 2.1)) * math.exp(-8 * d)
def over(a):
    """how far its middle has come over the edge"""
    h, a = DIE / 2, math.radians(a); return h * math.sin(a) + (h - h * math.cos(a) if a > 0 else h * math.cos(a) - h)
def toss():
    """-> at(t): place, turning. In the air it falls and spins evenly; at every contact the spin gets another axis"""
    yaw = Matrix.Rotation(math.radians(ABOVE - 90), 3, 'Z'); P1, P2 = spot(*D1)[0], spot(*D2)[0]; P0 = P2 - TO * DIE; Pa = P0 - TO * .10 + Vector((-.03, -.06, 0))
    def rolled(t): a = theta(t); return P0 + TO * over(a), Matrix.Rotation(math.radians(a - 90), 3, AXIS) @ yaw
    ax = lambda p, q, k=0.: (lambda w: (Vector((-w.y, w.x, k))).normalized())((q - p).normalized()); a1, a2, a0 = ax(P1, Pa, .25), (AXIS * .8 + Vector((TO.x, TO.y, .3)) * .5).normalized(), ax(P1, Pa, -.6); G = 13.
    p3, M3 = rolled(HIT3); M2 = Matrix.Rotation(-TAU * .95 * (HIT3 - HIT2), 3, a2) @ M3; M1 = Matrix.Rotation(-TAU * 1.2 * (HIT2 - HIT1), 3, a1) @ M2
    def high(M): n = M.transposed() @ Vector((0, 0, -1)); q = 9.2 / 8.2; return .5 * DIE * sum(abs(v) ** q for v in n) ** (1 / q)      # how high its middle is while it touches the road
    def fly(t, a, b, p, q, Ma, Mb): T, u = b - a, (t - a) / (b - a); return p + (q - p) * u, high(Ma) + (high(Mb) - high(Ma)) * u + G * T * T / 2 * u * (1 - u)
    def at(t):
        if t >= HIT3: p, M = rolled(t); z = high(M)
        elif t >= HIT2: M = Matrix.Rotation(-TAU * .95 * (HIT3 - t), 3, a2) @ M3; p, z = fly(t, HIT2, HIT3, Pa, p3, M2, M3)
        elif t >= HIT1: M = Matrix.Rotation(-TAU * 1.2 * (HIT2 - t), 3, a1) @ M2; p, z = fly(t, HIT1, HIT2, P1, Pa, M1, M2)
        else: d = HIT1 - t; M = Matrix.Rotation(-TAU * 1.5 * d, 3, a0) @ M1; p = P1 - (Pa - P1) * .9 * d + Vector((0, .5, 0)) * d; z = high(M1) + 13.5 * d - G / 2 * d * d
        return Vector((p.x, p.y, TOP + max(z, high(M)))), M
    at.P = (P1, Pa, p3, P0, P2); return at
def die_action(S):
    dice.FACES['last_roll'] = (42, 1, 3, 4, 6, 5); plain, crammed = S.track(dice.die(2)), S.track(dice.die('last_roll')); way = toss()
    def at(t):
        p, M = way(t); q = (t - PACK - .04) / .26; p.z += .2 * q * (1 - q) if 0 < q < 1 else 0.
        for o in (plain, crammed): o.location = p; o.rotation_euler = M.to_euler(); o.scale = (DIE,) * 3
        plain.hide_render = t > LIES + .2; crammed.hide_render = not plain.hide_render
    at.P = way.P; return at, [plain, crammed]
# ---------- the pack
def read_pack(t):
    # End the short exposure before the first surge of gel.
    return sm((t - 10.52) / .36) * (1 - sm((t - 12.13) / .46))


class Pack:
    def __init__(s, S):
        s.S = S; s.p, _ = spot(*GEL); s.root = S.track(link(bpy.data.objects.new('Pack', None))); s.lean = S.track(link(bpy.data.objects.new('Pack • lean', None))); s.lean.parent = s.root
        s.film = S.track(gel.build()[0]); bay.silver(bpy.data.materials[next(m.name for m in s.film.data.materials if m.name.startswith('gel.lining'))]); s.foil = G.Foil(s.film); s.film.parent = s.lean
        s.falls = link(s.film.copy()); s.falls.data = s.film.data.copy(); s.falls.name = 'Gel • falling'; S.track(s.falls); s.falls.parent = s.root      # the same pouch with its creases as shape keys: the blow bends it, the tear is written into the other one
        if CLEAR:
            from fx.clear_gel import Clear, laminate
            laminate(s.film.data.materials[2])
            s.gel = Clear(s.lean)
            S.live(s.draw)
            return
        G.NIGHT = (*J.GEL, 1.); s.gel = G.Liquid(); g = s.gel
        for m in (g.mat,):
            for n in m.node_tree.nodes:
                if n.type == 'MAP_RANGE': n.inputs[1].default_value *= GK; n.inputs[2].default_value *= GK
                if n.type in ('VOLUME_ABSORPTION', 'VOLUME_SCATTER'): n.inputs['Density'].default_value /= GK
        g.strips = [(q, w * GK * GK * .5) for q, w in g.strips]; s.parts = [g.mass, g.air, g.glow, *[d[0] for d in g.drops], *[q for q, _ in g.strips]]
        for o in s.parts: o.parent = s.lean
        m = bpy.data.materials.new('gel on the glass'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); q = lambda k: n.new('ShaderNode' + k)
        e, a, x, o, w, z, d, v, k = q('Emission'), q('BsdfTransparent'), q('MixShader'), q('OutputMaterial'), q('TexCoord'), q('TexNoise'), q('VectorMath'), q('Math'), q('MapRange'); i = q('ObjectInfo'); d.operation = 'LENGTH'; v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = .34; z.inputs['Scale'].default_value = 1.3; z.inputs['Detail'].default_value = 0.
        k.interpolation_type = 'SMOOTHSTEP'; k.inputs[1].default_value, k.inputs[2].default_value, k.inputs[3].default_value, k.inputs[4].default_value = .80, 1.10, 1., 0.      # soft, uneven rims: it is on the glass, far out of focus
        l.new(w.outputs['Object'], d.inputs[0]); l.new(w.outputs['Object'], z.inputs['Vector']); l.new(z.outputs[0], v.inputs[0]); l.new(d.outputs['Value'], v.inputs[2]); l.new(v.outputs[0], k.inputs[0]); l.new(k.outputs[0], x.inputs[0]);
        # while it moves there is light in it: broad pale places and a bright rim. Object alpha = how much of that is left; at 0 it is one even blue
        def ramp(src, a_, b_): c_ = q('MapRange'); c_.interpolation_type = 'SMOOTHSTEP'; c_.inputs[1].default_value, c_.inputs[2].default_value = a_, b_; l.new(src, c_.inputs[0]); return c_.outputs[0]
        def mul(p_, q_): c_ = q('Math'); c_.operation = 'MULTIPLY'; l.new(p_, c_.inputs[0]); l.new(q_, c_.inputs[1]) if hasattr(q_, 'links') else setattr(c_.inputs[1], 'default_value', q_); return c_.outputs[0]
        def mix(base, col, f_): c_ = q('MixRGB'); l.new(f_, c_.inputs[0]); l.new(base, c_.inputs[1]); c_.inputs[2].default_value = (*col, 1); return c_.outputs[0]
        y = q('TexNoise'); y.inputs['Scale'].default_value = 2.1; y.inputs['Detail'].default_value = .6; y.inputs['Distortion'].default_value = 1.4; l.new(w.outputs['Object'], y.inputs['Vector']); left = i.outputs['Alpha']; rim = mul(ramp(v.outputs[0], .52, .80), left)
        l.new(mix(mix(mix(i.outputs['Color'], (.012, .10, .80), mul(ramp(y.outputs[0], .42, .62), left)), (.16, .34, 1.), mul(mul(ramp(y.outputs[0], .60, .74), left), .8)), (.10, .26, 1.), mul(rim, .7)), e.inputs[0]); l.new(a.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0]); s.blue = []
        for i in range(len(s.WET) + 1):
            me = bpy.data.meshes.new('gel on the glass'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); b = S.track(link(bpy.data.objects.new('gel on the glass', me))); s.blue.append(b); b['tint'] = 1
            for w in ('shadow', 'diffuse', 'glossy', 'transmission'): setattr(b, 'visible_' + w, False)
        S.live(s.draw)
    def f(s, t): return clamp((t - TEAR) * BEAT, 0., 27.)
    def pose(s, t):
        h = PACK - t; z = 14.5 * h - 6 * h * h if h > 0 else 0.; q = 1 - .13 * hill(t, PACK, PACK + .075, PACK + .20) + .045 * hill(t, PACK + .12, PACK + .26, PACK + .42) - .012 * hill(t, PACK + .36, PACK + .46, PACK + .56); w = q ** -.7
        s.root.location = s.p + Vector((0, 0, z)); s.root.rotation_euler = (0, 0, math.radians(FRONT + 90)); s.root.scale = (GK * w, GK * w, GK * q); s.film.hide_render = t < TEAR - .1 or s.f(t) >= 27; s.falls.hide_render = h > .45 or not s.film.hide_render or t > TEAR
        a = G.motion(s.f(t))[3]; b = -.62 * a; y, z = 1.32 * math.sin(a), -1.32 * math.cos(a) + 1.32 + .245 * (1 - math.cos(a)); s.lean.rotation_euler = (b, 0, 0); s.lean.location = (0, -(y * math.cos(b) - z * math.sin(b)), -(z * math.cos(b) + y * math.sin(b)))
    # drops on the glass: where (half pictures from the middle), when (picture of the gel), how big, how wide
    WET = [(-.62, -.42, 21.6, .20, 1.), (.46, -.12, 22.4, .15, 1.1), (.86, -.80, 22.9, .34, .9), (-.20, .30, 23.3, .13, 1.), (-.95, .52, 23.9, .27, .9), (.62, .66, 24.3, .22, 1.1), (-.30, .92, 24.7, .28, 1.)]
    def veil(s, t):
        """the gel reaches the glass: first drops, then the mass itself from below, both far out of focus and running into one another; the last two pictures are nothing but blue"""
        if CLEAR: return
        c, f = s.S.C, (t - TEAR) * BEAT; u = .20 * 18 / c.data.lens; R = c.rotation_euler.to_matrix(); g = sm((f - 23.1) / 3.4)
        for i, (x, y, f0, r, wide) in enumerate([*s.WET, (.10, 0, 23.1, 0, 1.)]):
            o = s.blue[i]; last = i == len(s.WET); k = f - f0; o.hide_render = k <= 0
            if last: size = .75 + 3.9 * g ** 1.25; x, y = .06 * (1 - g), -1.95 * (1 - g)
            else: size = max(.001, r * back(k / 1.3, 1.2) + .05 * max(0, k - .8) ** 1.7); y -= .015 * max(0, k) ** 1.5; x *= 18 / 32
            m = sm((f - 23) / 3) if not last else 1.; o.color = (*[a + (b - a) * m for a, b in zip((.010, .085, .56), J.GEL)], 1 - sm((f - 24.9) / 1.7)); o.rotation_euler = R.to_euler(); o.scale = (u * size * wide, u * size, 1); o.location = c.location + R @ Vector((u * x, u * y, -.20 - (.0006 * (i + 1) if not last else 0.)))
    def draw(s, t):
        # During the push a full half-frame smears the red stripe and
        # lettering by several dozen pixels. Keep the camera move intact.
        bpy.context.scene.render.motion_blur_shutter = .5 - .36 * read_pack(t)
        f = s.f(t)
        if t > TEAR - .2: s.foil.pose(min(f, 26.9))
        if CLEAR:
            bpy.context.scene.render.motion_blur_shutter *= 1-.86*sm((f-9)/4)
            s.gel.draw((t-TEAR)*BEAT)
            return
        eye = type('Eye', (), {})(); eye.location = s.lean.matrix_world.inverted() @ s.S.C.matrix_world.translation; s.gel.pose(f, eye)
        if f > 25.4: [setattr(d[0], 'hide_render', True) for d in s.gel.drops]
        if f > 25.7: [setattr(o, 'hide_render', True) for o in s.parts]      # nothing swims in front of the last blue
# ---------- the two
def seat(r, tile, side, turn, lift=0., **k):
    """bay.on along any stretch of road. turn 0 = nose back along the road, 90 = to the camera, 180 = the way the game runs; the acting of bay.py is mirrored, because this camera stands on the other side"""
    p, h = spot(tile, side); r.location = p + Vector((0, 0, lift)); r.rotation_euler = (0, 0, h + math.radians(270 - turn)); r.scale = (.86,) * 3; b = k.pop('bank', (0., 0.)); return bay.act(r, bank=(b[0], -b[1]), **{a: (-v if a in ('lean', 'yaw', 'flick') else v) for a, v in k.items()})
def arc(t, a, b): u = (t - a) / (b - a); return 4 * u * (1 - u) if 0 < u < 1 else 0.
def actors(S):
    shoe, bag = S.piece('shoe'), S.piece('backpack'); tilt = rocker(shoe); at0 = J.D_E['pieces']; mix = lambda a, b, k: a + (b - a) * k
    gone = lambda t: sum(l * out((t - a) / d, 3) for a, l, d in SCR)
    def two(t, a, b, d1, d2, way, turn): p, q = step(t, *a), step(t, *b); return d1 * p[0] + d2 * q[0], tipped(turn, way, p[1] + q[1], p[2] + q[2]), p[3] + q[3]
    def at(t):
        f = (t - PACK) * 14
        # the shoe: hears it, leaves the ground just before the die is there, turns in the air, lands facing it
        s0, z0, a0 = at0['shoe']; k = sm((t - .94) / .60); hop = .66 * arc(t, .96, 1.54); near, foot, dip = 0., dict(high=0., bank=(0., 0.)), 0.; lean_in = keys(t, (6.7, 0), (7.9, 1.6), (8.2, 1.6), (8.5, 0))      # the die falls, lies, is read: nobody moves
        x = mix(s0, SHOE[0], k) - near + gone(t); e = lambda a, d, q: a + d / .38 * q; u = (t - PACK - .02) / .56; fly = 4 * u * (1 - u) if 0 < u < 1 else 0.
        fore = sum(l / .33 * (6.5 * hill(t, a, e(a, d, .10), e(a, d, .24)) - 5 * hill(t, e(a, d, .14), e(a, d, .30), e(a, d, .50))) for a, l, d in SCR); tall = 1 - .03 * sum(hill(t, a, a + .05, a + .16) for a, _, _ in SCR); lace = sum(l / .33 * ring_out(t, a + .04, -.75, 1.7, 5.5) for a, l, _ in SCR)
        fore += -15 * hill(t, PACK, PACK + .18, PACK + .48) + 8 * hill(f, 5.2, 8., 10.2) + 4.2 * lean_in - 9 * hill(t, .5, .72, .98) + 10 * hill(t, .84, .96, 1.1) - 12 * hill(t, 1., 1.2, 1.5); tall += .10 * hill(t, PACK + .02, PACK + .14, PACK + .5) - .19 * hill(f, 7.2, 8.6, 10.4) - .16 * hill(t, .78, .94, 1.04) + .09 * hill(t, 1., 1.12, 1.4) - .16 * hill(t, 1.50, 1.60, 1.86) - dip + .012 * lean_in
        g_ = f + 3.4; look = keys(g_, (10.6, 0), (11.4, -.05), (14.2, 1.03), (14.8, 1)); back_ = 50 * keys(g_, (15., 0), (20.6, 1, lambda k: io(k, 2.2))); slide, high, plate = tilt(back_)
        turn = mix(180 - a0, 364, k) + 198 * look; b = foot['bank']
        seat(shoe, x, mix(z0, SHOE[1], k), turn, high=high + .40 * fly + hop / .86 + foot['high'], slide=slide, fore=fore - back_ + 3 * hill(g_, 10.6, 12, 14), lean=4 * hill(t, PACK + .02, PACK + .3, PACK + .6) - 3 * hill(g_, 11.4, 13.2, 14.9) + 9 * hill(t, 1., 1.25, 1.55), tall=tall, yaw=1.5 * lean_in,
             swing=lace + ring_out(t, PACK + .04, .8, 1.4, 4.2) + .35 * hill(g_, 11.4, 14, 17.5) + ring_out(t, 1.54, .8, 1.5, 3.6), bank=(b[0] - 7 * hill(t, PACK + .02, PACK + .2, PACK + .55) - plate + 6 * hill(t, 1., 1.2, 1.5), b[1] + 4 * hill(t, PACK + .05, PACK + .3, PACK + .56)))
        # the bag: ducks while it goes over, is knocked back a little by the landing and stays there: it watches, it is not its throw; later one quiet turn to the shoe
        s0, z0, a0 = at0['backpack']; k = sm((t - 1.38) / .32); duck = hill(t, .62, .96, 1.3); hop = .13 * arc(t, 1.40, 1.72); c = keys(t, (7., 0), (7.8, 1.), (8.3, 1.), (9., 0)); u2 = keys(t, (PACK + .86, 0), (PACK + 1.32, 1, back)); q = keys(t, (7.30, 0), (7.38, -.035), (7.82, 1.03), (7.9, 1)); j = arc(t, PACK + .05, PACK + .39)
        turn = keys(t, (.55, 180 - a0), (.85, 172), (1.5, 170), (1.9, 138), (7.3, 138)) + 46 * q
        seat(bag, mix(s0, BAG[0], k), mix(z0, BAG[1], k), turn, high=(hop + .11 * j) / .86, fore=2.6 * c + 13 * duck - 8 * hill(t, 1.4, 1.56, 1.9) - 12 * u2, lean=-1.5 * c, tall=1 - .20 * duck + .05 * hill(t, 1.2, 1.4, 1.6) + .02 * q + .01 * c - .09 * hill(t, PACK + .36, PACK + .44, PACK + .62) - .08 * hill(t, 1.70, 1.78, 1.98), swing=.5 * duck + ring_out(t, 1.54, .7, 1.5, 3) + ring_out(t, PACK + .06, .7, 1.5, 3) + .25 * hill(t, 7.3, 7.5, 8.), bank=(3 * j, 2 * j))
    return at, dict(shoe=shoe, backpack=bag)
# ---------- what the blows do to the road
def splash(at_, frame, n, reach, high, seed, U=None):
    from random import Random
    u = Random(seed).uniform; G_ = []
    for i in range(n):
        a = u(0, TAU); c, s = math.cos(a), math.sin(a); q = u(.35, 1.)
        if U: e = u(-.36, .36); start = at_ + U * e + Vector((-U.y, U.x, 0)) * .05 * (1 if s > 0 else -1); v = (reach * q * (U.x * (e * 1.3 + .3 * c) - U.y * s), reach * q * (U.y * (e * 1.3 + .3 * c) + U.x * s))
        else: start = at_ + Vector((c, s, 0)) * .04; v = (c * reach * q, s * reach * q)
        G_.append((start, (*v, high * u(.25, 1.) ** 1.6), u(4.5, 9.), u(.004, .015), u(.7, 1.), 0, u(0, .6), .1, False))
    impact._grains(None, seed, frame, G_, [wet.water(f'splash {seed}', .04, .36)])
def blows(S, cast_, dice_, pack, way):
    floor = impact._Floor(S); P1, Pa, P3, P0, P2 = way; cast = {k: (r, {o['piece_part']: o for o in r.children_recursive if 'piece_part' in o}) for k, r in cast_.items()}; a, b, p = HIT1 * 14, HIT2 * 14, PACK * 14
    floor.press(P1, a, .024, ()); floor.press(Pa, b, .020, ()); floor.press(P0, HIT3 * 14, .010, ()); floor.press(P2, FLAT * 14, .022, dice_); floor.press(P2, p + 4, .006, dice_); floor.press(pack.p, p, .028, [pack.root])
    dark = floor.press(pack.p, p, 0., (), shade=.35)
    for k, f, d in (('shoe', 8, .012), ('backpack', 5.5, .007)): r = cast_[k]; floor.press(spot({'shoe': SHOE[0] + .38, 'backpack': BAG[0]}[k])[0], p + f, d, [r])
    floor.press(spot(*SHOE)[0], 1.55 * 14, .012, [cast_['shoe']])
    splash(P1, round(a), 70, .55, .42, 421); splash(Pa, round(b), 80, .5, .34, 422); splash(P0, round(HIT3 * 14), 40, .4, .2, 425); splash(P2, round(FLAT * 14), 90, .85, .09, 423); w = math.radians(FRONT + 90); splash(pack.p, round(p), 330, 1.0, .62, 424, Vector((math.cos(w), math.sin(w), 0)))
    shake = impact._foil(pack.falls)
    def drive(f):
        shake(f - p); dark(f)
        for k, gain, late in (('shoe', .05, 8.), ('backpack', .05, 5.5)): r, parts = cast[k]; impact._coin(r, parts, gain * impact._wave(f - p - late, 3.75, 2.5)); impact._loose(parts, f - p - late, .68); impact._loose(parts, f - b - 1, .5)
        floor.update(f)
    return drive
def lamps(S, g):
    """the pack stands against the light: one big white card behind the camera, as a photographer would hold it"""
    a = math.radians(FRONT + 38); k = S.track(light('AREA', g + Vector((2.3 * math.cos(a), 2.3 * math.sin(a), 1.9)), g + Vector((0, 0, 1.05)), 0., 1.7, (1, .93, .84))); k.visible_camera = False
    b = math.radians(FRONT - 62); r = S.track(light('AREA', g + Vector((1.7 * math.cos(b), 1.7 * math.sin(b), 1.3)), g + Vector((0, 0, 1.1)), 0., .5, (.80, .90, 1), 1.9)); r.visible_camera = False
    # the low sun gives the two a golden edge; a soft one from the camera's side keeps their colours
    m = spot(T0S + .3)[0]; e = S.track(light('AREA', m + Vector((-3.4, -1.9, 1.15)), m + Vector((0, 0, .45)), 0., .9, (1, .60, .26))); e.visible_camera = False
    w = S.track(light('AREA', m + Vector((2.6, 1.5, 2.3)), m + Vector((-.2, 0, .4)), 0., 1.8, (1, .86, .74))); w.visible_camera = False
    # The broad warm fill must not print its rectangle on the die's clear coat.
    # Leave the dusk reflection and the low rim light in the polish.
    w.visible_glossy = False
    def at(t): u = sm((t - 8.8) / 1.6); v = .30 * sm((t - .2) / 1.) + .70 * sm((t - 1.8) / 2.8); k.data.energy = 28 * u; r.data.energy = 8 * u; e.data.energy = 85 * v; w.data.energy = 26 * v
    return at
def trim(S, x0, x1, y0, y1):
    """the road ends in the verge right beside the pack: its two kerb stones stick out of the slope like white sticks"""
    import bmesh
    for o in S.objs:
        if not o.name.startswith('pave') or o.type != 'MESH': continue
        bm = bmesh.new(); bm.from_mesh(o.data); V = [v for v in bm.verts if x0 < (o.matrix_world @ v.co).x < x1 and y0 < (o.matrix_world @ v.co).y < y1]
        if V: bmesh.ops.delete(bm, geom=V, context='VERTS'); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=12); bm.to_mesh(o.data); print('TRIM', o.name, len(V), flush=True)
        bm.free()
@shot(202, beats=14, light='day', name='E', sky=[(0, 'rain'), (.4, 'rain'), (4.2, 'dusk'), (14, 'dusk')])
def die_at_rest(S):
    L.PLACE['hdb.3'] = J.HDB3; S.city(skip=('sentosa', 'skywalk', 'skyhelix', 'airport')); wet.gap(S); S.clear(-7.7, -5.85, 4.95, 5.85, ('fab.', 'green')); gx = spot(GEL[0])[0].x; S.clear(gx - .8, gx + 1.6, 3.9, 4.75, ('green',)); path = camera_path(); act, cast = actors(S); roll, dice_ = die_action(S); pack = Pack(S); roof = bpy.data.objects['hawker'];      # the camera goes over it later, it would be a green blur in front of the die
    S.track(roof); trim(S, gx - 1.9, gx + 2.2, 3.55, 4.95)
    hit = blows(S, cast, dice_, pack, roll.P); lit = lamps(S, pack.p); D = spot(*D2)[0]; g = pack.p
    wet.add(S, START, lambda b: .34 * clamp(1 - (b - START) / 2.) ** 1.5 if b > START else .34, box=(-8.2, -.2, 2.4, 7.4), lens=lambda b: path(b - START)[0])
    P0 = roll.P[3]; sharp = Curve([0, .9, 1.7, 2.4, 3.1, 4.1, 6.5, 7.6, 8.8, 10.4, 11.4, 12.1, 14], [tuple(map(float, J.D_E['cam'][1])), (*spot(T0B + .3)[0][:2], .8), (*spot(T0B + .5)[0][:2], .75), (P0.x, P0.y, .65), (P0.x + .15, P0.y + .1, .7), (D.x, D.y, TOP + DIE), (D.x, D.y, TOP + DIE), (*spot(T0S + .7)[0][:2], .75), (*spot(T0S + 1.5)[0][:2], .8), (*spot(T0S + 2.15)[0][:2], .9), (g.x + .1, g.y + .04, 1.5), (g.x + .1, g.y + .04, 2.1), (g.x + .15, g.y + .05, 2.3)], [0] * 3, [0] * 3)
    stop = Curve([0, 1.5, 3., 4.1, 6.5, 8., 10.5, 11.6, 12.4, 14], [[v] for v in (16, 18, 28, 44, 44, 30, 30, 24, 20, 20)], [0], [0])
    def at(t):
        act(t); roll(t); pack.pose(t); roof.hide_render = t > .5
        if t > 1.7:      # the last of the rain in the gutter has run off when we come close: near by its ripples look like a printed pattern. fx/monsoon makes these as it goes and shows them again on every frame
            for o in bpy.data.objects:
                if o.name.startswith('Run along kerb'): o.hide_render = True
        hit(t * BEAT); lit(t); p, q, lens = path(t); shake = .012 * math.exp(-(t - PACK) * 5) if t > PACK else .009 * math.exp(-(t - FLAT) * 11) if t > FLAT else 0.
        label = read_pack(t)
        focus = mixv(sharp(t), (g.x + .108, g.y + .042, q.z), label)
        aperture = float(stop(t)[0]) + 27 * label
        if CLEAR:
            f = (t - TEAR)*BEAT
            pull = sm((f-9)/7)
            dive = sm((f-19)/8)
            # Follow the curl across the slit. Advance along the original optical axis.
            direction = (q-p).normalized()
            across = direction.cross(Vector((0,0,1))).normalized()
            q += across*(-.075*sm((f-12)/7)+.10*dive) + Vector((0,0,.095*pull-.31*dive))
            p += direction*(.49*dive) - across*(.26*dive) - Vector((0,0,.34*dive))
            depth = float(np.interp(f,[9,13,15,17,19,21,23,25,27],[.1,.19,.34,.50,.64,.72,.81,.82,.83]))
            focus = max(.065, (1-pull)*math.dist(p,focus)+pull*((p-q).length-depth))
            aperture += 124*pull+200*dive
        S.cam(tuple(p), tuple(q), lens, fstop=aperture, focus=focus, shake=shake, t=t)
        S.C.data.clip_start = .01; pack.veil(t)
    return at
if __name__ == '__main__':      # the camera, numbers only:  python shots/take_gel.py
    c = camera_path(); T = np.arange(-4, 201) / 14; P = np.array([c(t)[0] for t in T]); Q = np.array([(c(t)[1] - c(t)[0]).normalized() for t in T]); v = np.linalg.norm(np.diff(P, axis=0), axis=1); w = np.degrees(np.arccos(np.clip((Q[1:] * Q[:-1]).sum(1), -1, 1))); az = np.unwrap(np.arctan2(-Q[:, 1], -Q[:, 0])); r = np.degrees(np.diff(az))
    BOX = dict(hdb3=(-7., -5.36, 4.9, 5.8, 1.5), hawker=(-3.28, -1.7, 4.9, 5.96, .9), hdb=(-1.86, -.12, 4.8, 5.4, 1.7), ion=(-5.74, -3.83, 1.16, 2.75, 2.4), tangs=(-3.33, -2.1, 1.4, 2.65, 1.8))
    for i in range(0, len(T) - 1, 4): p = P[i]; print(f't {T[i]:6.2f}  at {p[0]:6.2f} {p[1]:6.2f} {p[2]:5.2f}  speed {v[i]:.3f}  turn {w[i]:5.2f}  round {r[i]:6.2f}', [k for k, (a, b, c_, d, h) in BOX.items() if a - .1 < p[0] < b + .1 and c_ - .1 < p[1] < d + .1 and p[2] < h])
    print('biggest change of speed per frame', np.abs(np.diff(v)).max().round(4), 'of turning', np.abs(np.diff(w)).max().round(3), 'lowest', P[:, 2].min().round(2))
