"""The bay: 36-41, 60 (into the stadium), 75, 77, 79, and the cut-outs 8, 10, 30.
Times are beats of the shot, 14 frames each. Every hit is a cue in audio/v2/cues.json; the shoe is 2 frames early, the bag on time, the durian 3 to 4 late."""
from film import *
from fx import impact
import pieces as PC, durian as DU, dice, gel
from fx import jet, shore
from fx import gel as gel_fx
V3 = Vector; D2R = math.radians
# ---------- timing
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(clamp(x))
lin_ = lambda x: clamp(x)
def back(x, c=1.6): x = clamp(x) - 1; return 1 + (c + 1) * x ** 3 + c * x * x      # arrives with a small overshoot
def keys(t, *K):
    """(time, value[, easing into it]) ..."""
    if t <= K[0][0]: return K[0][1]
    for a, b in zip(K, K[1:]):
        if t <= b[0]: return a[1] + (b[1] - a[1]) * (b[2] if len(b) > 2 else sm)((t - a[0]) / (b[0] - a[0]))
    return K[-1][1]
def hill(t, a, b, c): return sm((t - a) / (b - a)) * (1 - sm((t - b) / (c - b)))
def ring_out(t, t0, amp, f=2.6, d=5.): u = (t - t0); return amp * math.exp(-d * u) * math.sin(TAU * f * u) if u > 0 else 0.      # a knock that dies away
# ---------- acting: every joint of a player as a plain number, so gestures can be added up
def act(r, high=0., fore=0., lean=0., yaw=0., tall=1., swing=0., nod=0., flick=0., bank=(0., 0.), slide=0.):
    """fore + = nose down, lean + = to its own right (seen from behind: left), yaw = the body on its foot, tall = stretch; swing = laces, flap and strap following; nod, flick = the stalk of the durian; bank = the brass foot, high = its lift, slide = its way along the nose axis (+ = back), in the piece's own units"""
    P = {o.get('piece_part'): o for o in r.children_recursive}; base, a = P['base'], P['action']
    if 'thorns' in P:
        body, stem = P['body'], P['stem']; w = DU._scale(body, P['thorns'], tall); body.rotation_euler = (D2R(fore), D2R(lean), D2R(yaw)); body.location = (0, 0, DU._seat(body, w, tall)); rot = Euler((D2R(bank[0]), D2R(bank[1]), 0)); base.rotation_euler = a.rotation_euler = rot; base.location = (0, 0, high); a.location = base.location + rot.to_matrix() @ V3((0, 0, PC.PLINTH))
        stem.location = (DU.NECK.x * w, DU.NECK.y * w, DU.NECK.z * tall); stem.rotation_euler = (D2R(nod), D2R(flick), 0); return r
    base.rotation_euler = (D2R(bank[0]), D2R(bank[1]), 0); base.location = (0, slide, high); a.rotation_euler = (D2R(fore), D2R(lean), D2R(yaw)); w = tall ** -.46; a.scale = (w, w, tall); PC._seat(base, a, r['piece'])
    if 'bow' in P: P['bow'].rotation_euler = (-swing * .5, swing * .25, -swing * .32); P['tongue'].rotation_euler.x = swing * .034
    if 'flap' in P:
        P['flap'].rotation_euler.x = -.054 * max(0, swing)
        for s in (-1, 1): P[f'strap{s}'].data.shape_keys.key_blocks['Swing'].value = max(-.65, min(1, swing * (.92 + .08 * s) + s * lean * .01))
    return r
TOP = L.GROUND + .130
def on(r, x, y, turn=0., lift=0., z=TOP, scale=.86, **k):
    """turn: 0 = nose to the west (the way the game runs), 90 = to the camera in the south, 180 = east"""
    r.location = (x, y, z + lift); r.rotation_euler = (0, 0, D2R(270 + turn)); r.scale = (scale,) * 3; return act(r, **k)
def follow_through(fn, t, k, d=.12): return k * (fn(t) - fn(t - d)) / d
RIM = .31
def step(t, a, b, tip=9., hop=.045):
    """one careful step between a and b: the foot tips onto its front rim, goes forward just above the tile, comes down. -> (way 0..1, tip in degrees, lift, what the landing presses out of the body)"""
    u = (t - a) / (b - a); v = clamp((u - .22) / .64); return sm((u - .24) / .60), tip * hill(u, 0, .30, .86), hop * 4 * v * (1 - v), .035 * hill(u, .80, 1., 1.45)
def tipped(turn, way, a, lift=0.):
    """foot of a piece standing at 'turn', on the rim that points to 'way' (0 = east, 180 = west). For act()"""
    q = D2R(way - 270 - turn); return dict(bank=(-math.sin(q) * a, math.cos(q) * a), high=RIM * math.sin(D2R(a)) + lift / .86)
LEVEL = 21.5      # the shoe stands on its foot nose down by this much
def rocker(r):
    """the shoe sitting back: first the heel comes down until the sole lies flat on the brass, then toe and brass lift together and it stands on its heel. Whatever touches the tile does not slip. -> a (degrees) -> numbers for act()"""
    P = {o.get('piece_part'): o for o in r.children_recursive}; T = []; old = None; c = 0.; soft = lambda a: .5 * (a - LEVEL + math.sqrt((a - LEVEL) ** 2 + 16)) - .5 * (math.sqrt(LEVEL ** 2 + 16) - LEVEL) * (1 - clamp(a / LEVEL))
    for i in range(0, 141):
        a = i * .5; act(r, fore=-a, bank=(-soft(a), 0)); b, o = P['base'], P['action']; Mb, Mo = b.rotation_euler.to_matrix(), o.rotation_euler.to_matrix(); q = [Mb @ V3((0, y, 0)) for y in (RIM, -RIM)] + [o.location + Mo @ p for p in PC._support('shoe')]; k = min(range(len(q)), key=lambda j: q[j].z)
        if old: c -= q[k].y - old[k].y
        T.append((c, -q[k].z, soft(a))); old = q
    act(r)
    def f(a): x = clamp(a / .5, 0, 139.99); i = int(x); return mixv(T[i], T[i + 1], x - i)
    return f
# ---------- the die that stands on a corner
DIE = .5; FC = (3.25, -4.42); YAW = D2R(-10); AL = D2R(125); KC = V3((-1, 1, -1)) * (.8875 * .5 * DIE); CORNER = math.acos(1 / math.sqrt(3))
def die_at(o, spin=0., beta=0., wob=(0., 0.), slip=(0., 0.), lift=0.):
    """beta: CORNER = balanced on a corner, 0 = lying with its number up. The corner is the pivot, the tile is never entered (support function of the rounded cube)"""
    tilt = lambda az, a: Matrix.Rotation(a, 3, V3((-math.sin(az), math.cos(az), 0)))
    M = Matrix.Rotation(spin, 3, 'Z') @ tilt(wob[0], wob[1]) @ tilt(AL, beta) @ Matrix.Rotation(YAW, 3, 'Z'); n = M.transposed() @ V3((0, 0, -1)); q = 9.2 / 8.2; h = .5 * DIE * sum(abs(c) ** q for c in n) ** (1 / q)
    p0 = V3((*FC, 0)) + Matrix.Rotation(YAW, 3, 'Z') @ KC; c = p0 - M @ KC; o.location = (c.x + slip[0], c.y + slip[1], TOP + h + lift); o.rotation_euler = M.to_euler(); o.scale = (DIE,) * 3; return o
# ---------- the place: tiles 9-14 in front of the bay. Whole foot on one tile: 14 = x 1.05..1.41, 13 = 2.04..2.39, 12 = the die, 11 = 4.02..4.37, 9 = 6.05..6.29
FAR = ('sentosa', 'merlion', 'skywalk', 'skyhelix', 'port', 'airport', 'chinatown', 'temple', 'ion', 'tangs', 'orchard', 'hdb', 'mrt', 'mosque', 'flyer')
def seafront(S):
    """low city and trees behind them, and nothing blue or white: the pouch needs the plain sky, the die must not wear the museum as a crown"""
    S.city(skip=FAR + ('mbs', 'gardens', 'artscience', 'cbd')); S.clear(1.0, 7.0, -7.6, -4.6, ('green',)); S.clear(4.2, 5.3, -4.0, -3.6, ('green',))
    shore.install(S)
def no_glare(S):
    """the wide soft sun would lie on the sea as a torn white patch"""
    S.live(lambda t: [setattr(o, 'visible_glossy', False) for o in bpy.data.objects if o.type == 'LIGHT'])
BAG, DUR, SHOE = (1.40, -4.36), (2.22, -4.30), (4.22, -4.40)
GEL = (6.05, -4.36); GK = 1.8 / 2.6

@shot(36, beats=3, light='day', blur=.7)
def spinning(S):
    """a die on its corner, slower and slower; three things that cannot help coming closer, one careful step at a time."""
    seafront(S); shoe, bag, dur = S.piece('shoe'), S.piece('backpack'), S.piece('durian'); plain, crammed = S.track(dice.die(6)), S.track(dice.die(42)); T0, T1 = 2.46, 3.05; W0, K = 2.6, .74; TD = 4 / 14      # frame 4: it touches the tile
    def turns(t):      # turns still to go: fast, dying away, the last bit eaten by the fall
        f = lambda u: W0 / K * (1 - math.exp(-K * u)); rest = W0 * math.exp(-K * T0); u = clamp((t - T0) / (T1 - T0)); return f(min(t, T0)) - f(T0) - rest * (T1 - T0) / 3 * (1 - u) ** 3
    def two(t, a, b, d1, d2, way, turn):      # two steps: where it is, how its foot stands, how far it has got, what the landing takes from its height
        p, q = step(t, *a), step(t, *b); return d1 * p[0] + d2 * q[0], tipped(turn, way, p[1] + q[1], p[2] + q[2]), p[3] + q[3]
    def at(t):
        g = clamp((t - T0) / (T1 - T0)) ** 2.5; w = .03 + .13 * clamp(t / T0) ** 2; w *= 1 - sm((t - T0 + .2) / .35); c = .05 * (1 - sm(t / T0))
        for o in (plain, crammed): die_at(o, TAU * turns(t), CORNER * (1 - g), (AL + 2.2 * TAU * (t - T0) * .5, w), (c * math.cos(5 * t), c * math.sin(5 * t)))
        plain.hide_render = t > 2.72; crammed.hide_render = not plain.hide_render
        d = TD - t; fall = 8. * d - 7.2 * d * d if 0 < d < .55 else 2.22 if d >= .55 else 0.; h1, h2 = -d / .34, (-d - .34) / .18; fall += .15 * 4 * h1 * (1 - h1) if 0 < h1 < 1 else .035 * 4 * h2 * (1 - h2) if 0 < h2 < 1 else 0.      # out of the sky, one bounce, a second no higher than a coin
        for o in (plain, crammed): o.location.z += fall
        go = lambda t: two(t, (.18, .60), (1.24, 1.64), .11, .11, 180, 4); x, foot, dip = go(t); a = keys(t, (.30, 0), (.62, 1), (1.36, 1), (1.66, 2), (2.5, 2.2), (2.86, 1.2))
        on(shoe, 4.36 - x, SHOE[1], 4, fore=4.2 * a, tall=1 + .012 * a - dip, yaw=1.5 * a, swing=follow_through(lambda t: -go(t)[0], t, .5), **foot)
        go = lambda t: two(t, (.40, .84), (1.46, 1.90), .17, .17, 0, 122); x, foot, dip = go(t); b = keys(t, (.45, 0), (.85, 1), (1.5, 1), (1.92, 2), (2.55, 2.2), (2.95, 1.3))
        on(bag, 1.06 + x, BAG[1], 122 + 5 * b, fore=6 * b, lean=-1.5 * b, tall=1 + .01 * b - dip, swing=.12 * b + follow_through(lambda t: go(t)[0], t, -.7), **foot)
        x, foot, dip = two(t, (.64, 1.04), (1.70, 2.10), .17, .16, 0, 90); c = keys(t, (.70, 0), (1.08, 1), (1.74, 1), (2.14, 2.1), (2.6, 2.2), (2.98, 1.4))
        on(dur, 2.05 + x, DUR[1], 90, lean=6.5 * c, fore=2 * c, tall=1 + .02 * c - 1.4 * dip, yaw=-14, flick=5 * c, **foot)
        k = sm((t + .3) / 3.6); S.cam((6.35, -6.4, 1.27), (3.03, -4.21, 1.09), 44 + 2 * k, fstop=22, focus=(3.2, -4.5, .75))
    return impact.add(S, at, 36)

@shot(37, beats=2, light='day', still=True)
def die_at_rest(S):
    """the same view from above as the other two rolls. Only the die"""
    S.city(skip=FAR + ('stadium', 'cbd', 'esplanade', 'helix', 'artscience')); d = S.track(dice.die(42))
    def at(t): die_at(d); S.cam((FC[0] + .04, FC[1] - 1.11, 2.6), (FC[0], FC[1] + .09, .6), 52, fstop=22, focus=(FC[0], FC[1], TOP + DIE))
    return at

def tail(S, at0=0.):
    """38 and 39 are one take, f = frames from the start of 38. 0-9.5 the bag looks at the shoe, then the durian; 9.5-13.5 nothing; three scrapes on the cues; at 42 the sky drops a pouch behind it"""
    seafront(S); BAG, DUR, GEL = (1.36, -4.44), (2.30, -4.30), (6.03, -4.34); S.clear(6.4, 7.6, -5.4, -4.3, ('green',)); shoe, bag, dur, d = S.piece('shoe'), S.piece('backpack'), S.piece('durian'), S.track(dice.die(42)); g = S.track(gel.build()[0]); tilt = rocker(shoe)
    SCR = [(13.5 / 14, .33, .38), (24 / 14, .23, .29), (33 / 14, .15, .21)]      # start of each scrape (cues), length, time it takes
    gone = lambda t: sum(l * out((t - a) / d_, 3) for a, l, d_ in SCR); HIT = 3.0
    def fine(t):      # the pouch falls through two frames in long streaks: enough samples to melt them. It touches the tile a third of a frame early, so on the frame of the hit it simply stands there, sharp
        c = bpy.context.scene.cycles; n = S.__dict__.setdefault('n', c.samples); c.samples = n * 5 if 2.70 < t < 2.99 and n > 22 else n
        if not S.__dict__.setdefault('down', False):
            S.down = True; z = next(q for q in curves(g.animation_data.action) if q.data_path == 'location' and q.array_index == 2); k = z.keyframe_points.insert(100 + (HIT - at0) * 14 - .3, TOP); k.interpolation = 'LINEAR'; z.update()
    S.live(lambda t: fine(t + at0))
    def at(t):
        f = t * 14 - 42      # frames of 39
        # the shoe: stiff, not a thread moves before the first scrape. Slides its foot first, body a little late, and looks nowhere
        x = SHOE[0] + gone(t); u = (t - HIT - .02) / .56; fly = 4 * u * (1 - u) if 0 < u < 1 else 0.; e = lambda a, d_, q: a + d_ / .38 * q
        fore = sum(l / .33 * (6.5 * hill(t, a, e(a, d_, .10), e(a, d_, .24)) - 5 * hill(t, e(a, d_, .14), e(a, d_, .30), e(a, d_, .50))) for a, l, d_ in SCR); tall = 1 - .03 * sum(hill(t, a, a + .05, a + .16) for a, _, _ in SCR); lace = sum(l / .33 * ring_out(t, a + .04, -.75, 1.7, 5.5) for a, l, _ in SCR)
        fore += -15 * hill(t, 3.0, 3.18, 3.48) + 8 * hill(f, 5.2, 8.0, 10.2); tall += .10 * hill(t, 3.02, 3.14, 3.5) - .19 * hill(f, 7.2, 8.6, 10.4)
        look = keys(f, (13, 0), (14, -.05), (16.9, 1.03), (17.5, 1)); back_ = 52 * keys(f, (18.5, 0), (24, 1, lambda k: io(k, 2.2))); slide, high, plate = tilt(back_)      # round, one frame of nothing, then slowly up its whole height
        on(shoe, x, SHOE[1], 4 + 198 * look, high=high + .40 * fly, slide=slide, fore=fore - back_ + 3 * hill(f, 13, 14.4, 16.4), lean=4 * hill(t, 3.02, 3.3, 3.6) - 3 * hill(f, 14, 15.8, 17.5), tall=tall, swing=lace + ring_out(t, 3.04, .8, 1.4, 4.2) + .35 * hill(f, 14, 16.5, 20), bank=(-7 * hill(t, 3.02, 3.2, 3.55) - plate, 4 * hill(t, 3.05, 3.3, 3.56)))
        # the bag: upright, a quarter turn, then nothing at all
        k = keys(t, (0, 0), (1.2 / 14, -.035), (6.1 / 14, 1.03), (7 / 14, 1)); jump = (t - 3.05) / .34; j = 4 * jump * (1 - jump) if 0 < jump < 1 else 0.; u2 = keys(t, (3.86, 0), (4.32, 1, back))
        on(bag, *BAG, 128 + 54 * k, high=.11 * j, fore=5 * (1 - sm(t * 14 / 6)) - 13 * u2, tall=1 + .02 * k - .09 * hill(t, 3.36, 3.44, 3.62), swing=.25 * hill(t * 14, 1, 5, 9.4) + ring_out(t, 3.06, .7, 1.5, 3), bank=(3 * j, 2 * j))
        # the durian: round, so it looks with its outline. It hangs back with its stalk the other way, then rolls its whole top over towards the shoe, to see past the die
        m = keys(t, (3 / 14, 0), (4 / 14, -.05), (8.7 / 14, 1.05), (9.5 / 14, 1)); jump = (t - 3.12) / .40; j = 4 * jump * (1 - jump) if 0 < jump < 1 else 0.; u3 = keys(t, (4.0, 0), (4.5, 1, back)); q = clamp(m)
        on(dur, *DUR, 130, high=.15 * j, yaw=-180 + 180 * m, lean=8 * (1 - m) + 14 * m - 7 * math.sin(math.pi * q) - 23 * u3, tall=.985 + .055 * m - .13 * hill(t, 3.48, 3.56, 3.74), flick=10 + 16 * m - 22 * u3 + ring_out(t, 3.14, 20, 1.6, 2.6), bank=(-5 * j, -4 * j))
        q = (t - 3.04) / .26; die_at(d, lift=.05 * 4 * q * (1 - q) if 0 < q < 1 else 0.)
        # the pouch: heavy. two frames of falling, one squash, one stretch, and it never moves again
        h = HIT - t; z = 14.5 * h - 6 * h * h if h > 0 else 0.; sq = 1 - .13 * hill(t, 3.0, 3.075, 3.20) + .045 * hill(t, 3.12, 3.26, 3.42) - .012 * hill(t, 3.36, 3.46, 3.56); wd = sq ** -.7; g.location = (*GEL, TOP + z); g.rotation_euler = (0, 0, D2R(42)); g.scale = (GK * wd, GK * wd, GK * sq); g.hide_render = h > .45
        # the camera gives way as well: it stands still, and with every scrape it is pushed back a little; before the sky falls it stands again
        q_ = sum(l * sm((t - a) / (d_ + .17)) for a, l, d_ in SCR) / .71; c = mixv((7.45, -6., 1.5), (9.2, -6.2, 1.7), q_); S.cam(c, (c[0] - 3.633 + .013 * q_, c[1] + 1.609 + .029 * q_, c[2] - .465), 48, fstop=44, focus=(x - .25, -4.5, .8))
    return at
@shot(38, beats=3, light='day')
def backing_away(S): return impact.add(S, tail(S), 38)
@shot(39, beats=2, light='day')
def pouch_lands(S): f = tail(S, 3.); return impact.add(S, lambda t: f(t + 3), 39)

# ---------- the pouch from the front, and the tear
PDIST = 5.42
def studio_gel(S):
    """flat paper colour to the camera, soft boxes in the foil. Returns the node to repaint the paper"""
    w = world(sky=(1, .95, .86), ground=(1., .74, .30), k=.62); n, l = w.node_tree.nodes, w.node_tree.links; bg = n['Background']; b2 = n.new('ShaderNodeBackground'); mx = n.new('ShaderNodeMixShader'); lp = n.new('ShaderNodeLightPath'); l.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); l.new(bg.outputs[0], mx.inputs[1]); l.new(b2.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n['World Output'].inputs[0])
    K = [light('AREA', *a) for a in (((-3.4, -3.4, 4.6), (0, 0, 1.3), 150, 2.6, (1, .96, .89), 4.4), ((3.4, -1.9, 2.4), (0, 0, 1.3), 80, .8, (.86, .93, 1), 4.8), ((-.4, 1.6, 5.2), (0, 0, 1.3), 90, 3., (1, .95, .86), 1.7), ((.4, -4.2, .6), (0, 0, 1.2), 26, 2.6, (1, .84, .52), 1.2))]
    for q in K: q.visible_camera = False
    for az, wd in ((-49, .5), (14, .62), (80, 1.27), (-112, 1.55)):      # dark strips, only for the foil to reflect: they draw its folds
        a = D2R(az); f = box((wd, .01, 5.5), (2.4 * math.sin(a), -2.4 * math.cos(a), 1.6), mat('flag', '#1B2440', rough=1, spec=0, ao=0), r=0, rot=(0, 0, a), name='flag'); f.visible_camera = f.visible_diffuse = f.visible_shadow = False
    return bg, b2, K
@shot(40, beats=2, light=None, still=True)
@gel_fx.enhance
def label(S):
    bg, b2, K = studio_gel(S); S.track(gel.build()[0]); b2.inputs[0].default_value = rgba(A.BACK['day']); return lambda t: S.cam((0, -PDIST, 1.318), (0, 0, 1.318), 60)
def silver(m):
    """the lining by depth: bright at the torn edge, darker and darker on the way down, one ember at the very bottom. Read from the print's own coordinates, so it stays on the film while the pouch bends. -> the ember's switch"""
    n, l = m.node_tree.nodes, m.node_tree.links; I = next(q for q in n if q.type == 'BSDF_PRINCIPLED').inputs; uv = n.new('ShaderNodeUVMap'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0])
    def ramp(*stops):
        r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; l.new(sp.outputs[1], r.inputs[0])
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
        return r.outputs[0]
    l.new(ramp((.06, (.010, .010, .014)), (.24, (.028, .029, .040)), (.44, (.13, .135, .165)), (.68, (.42, .44, .49)), (.905, (.80, .82, .86))), I['Base Color']); I['Roughness'].default_value = .36
    d = n.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; w = n.new('ShaderNodeVectorMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = (1 / .22, 1 / .085, 0); l.new(uv.outputs[0], w.inputs[0]); l.new(w.outputs[0], d.inputs[0]); d.inputs[1].default_value = (.5 / .22, .07 / .085, 0); g = n.new('ShaderNodeMapRange'); g.interpolation_type = 'SMOOTHERSTEP'; l.new(d.outputs['Value'], g.inputs[0]); g.inputs[3].default_value, g.inputs[4].default_value = 1, 0
    k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; l.new(g.outputs[0], k.inputs[0]); k.inputs[1].default_value = 0; l.new(k.outputs[0], I['Emission Strength']); I['Emission Color'].default_value = (1., .74, .44, 1); return k.inputs[1]
@shot(41, beats=2, light=None)
@gel_fx.enhance
def torn(S):
    """the first frame is 40. The band goes left to right in the first beat, the paper sinks to the blue of the night with it. The mouth stops where it is still a torn pouch; the camera does the rest, and looks down silver folds into the dark, where the cards come from"""
    bg, b2, K = studio_gel(S); parts = gel.build(); S.track(parts[0]); ember = silver(bpy.data.materials[next(m.name for m in parts[0].data.materials if m.name.startswith('gel.lining'))]); K0 = [q.data.energy for q in K]; sky = next(q for q in bpy.context.scene.world.node_tree.nodes if q.type == 'VALTORGB').color_ramp.elements; day_ = [Vector(e.color) for e in sky]
    fold = light('POINT', (0, 0, 1.8), k=0., color=(.94, .97, 1)); fold.data.shadow_soft_size = .16; plain = light('AREA', (-.6, -4.4, .5), (0, 0, 1.3), 0., 2.4, (.93, .96, 1)); plain.visible_glossy = False; S.track(fold)      # a small one inside, for the folds of the upper half; and one that only lights the ink, never shows as a square on the film
    for q in (fold, plain): q.visible_camera = False
    f = lambda t: clamp(t * 14 / 24); soft = lambda q: q if q < .62 else .62 + .20 * (1 - math.exp(-(q - .62) / .20)); dusk = [Vector(lin(c)) for c in (A.BACK['day'], '#F2803A', '#90406E', A.BACK['night'])]      # an evening in one beat, so the yellow never goes through mud
    def paint(t):
        import numpy as np
        q = f(t); o = parts[0]; o.data.vertices.foreach_set('co', np.concatenate([gel.surface(False, soft(q)), gel.surface(True, q)])); o.data.update()      # the band flies on, the pouch comes to rest
        k = sm((t - .16) / 1.0); u = min(k * 3, 2.999); c = dusk[int(u)].lerp(dusk[int(u) + 1], u % 1); b2.inputs[0].default_value = (*c, 1); bg.inputs[1].default_value = .62 - .30 * k; ember.default_value = .40 * sm((t - .5) / .8); plain.data.energy = 60 * k
        for e, d, q in zip(sky, day_, ((.03, .05, .22, 1), (.34, .44, .80, 1))): e.color = d.lerp(Vector(q), k)
        for i, (q, e) in enumerate(zip(K, K0)): q.data.energy = e * (1 - (.70, .70, .62, .97)[i] * k)      # the low front one would lie on the print as a grey square once the pouch leans over
    S.live(paint)
    def at(t):
        tilt = .87 * float(gel.ease(soft(f(t)), .50, .965)); r = lambda y, z: (0, y * math.cos(tilt) - (z - 1.32) * math.sin(tilt), 1.32 + y * math.sin(tilt) + (z - 1.32) * math.cos(tilt) + .245 * (1 - math.cos(tilt)))
        k = io((t - .72) / 1.42, 2.4); m = Vector(r(.0, 2.26)); a = Vector((0, -PDIST, 1.318)); fold.location = r(-.04, 1.42); fold.data.energy = .5 * sm((t - .35) / .6); w = tilt + D2R(20); b = m + 2.35 * Vector((0, -math.sin(w), math.cos(w))); S.cam(a.lerp(b, k), Vector((0, 0, 1.318)).lerp(Vector(r(-.095, 2.12)), k), 60)
    return at

# ---------- cut-outs: they stand exactly where the real thing is in the photograph, then leave it. Rotation, position and proportions come from fitting the model to its outline in the photo
def looker(S, el, lens, sx, sy):
    """the shift brings it to its place in the upright picture without touching the fit"""
    def look(): c = S.cam((0, -7 * math.cos(D2R(el)), 7 * math.sin(D2R(el))), (0, 0, 0), lens); c.data.shift_x, c.data.shift_y = sx, sy
    return look
def fitted(r, fit, move=(0, 0, 0), yaw=0., pitch=0., roll=0., soft=0., **k):
    """soft 0 = the proportions of the real one, 1 = the piece's own. yaw about the vertical, pitch about its own width, roll about the line of sight"""
    e, p, s = fit[:3], fit[3:6], fit[6:9]; R0 = Euler(e).to_matrix(); u = (s[0] * s[1] * s[2]) ** (1 / 3); M = Matrix.Rotation(D2R(roll), 3, 'Y') @ Matrix.Rotation(D2R(yaw), 3, 'Z') @ Matrix.Rotation(D2R(pitch), 3, R0 @ V3((1, 0, 0))) @ R0
    r.location = V3(p) + V3(move); r.rotation_euler = M.to_euler(); r.scale = [a + (u - a) * soft for a in s]; return act(r, **k)
def soft_light(key, fill, rim, sky, ground, k): world(sky=sky, ground=ground, k=k); [light(*a) for a in (key, fill, rim) if a]
SHOE_FIT = (-.32959, -.06637, -.56471, -.53947, 0., -.26659, 1.24078, 1.03279, 1.02139); BAG_FIT = (-.00077, .03195, .60468, -.50189, 0., -.88428, 2.142, 1.82115, 1.96336)
@shot(8, beats=1, light=None, alpha=True, blur=.28)
def shoe_out(S):
    """presses itself together on frames -4 to -2, leaves with the pop at -2, up and then down past us"""
    r = S.piece('shoe', base=False); look = looker(S, 8, 75.6, -.1085, .1189); world(sky=(.72, .84, 1.), ground=(.62, .60, .60), k=.95); light('SUN', (-7, 5.5, 5.2), k=2.6, size=3, color=(1, .84, .60)); light('AREA', (-3, -6, 5), (0, 0, 0), k=260, size=6, color=(.92, .96, 1)); light('AREA', (4, 3, 2.5), (0, 0, 0), k=90, size=3, color=(1, .88, .70))
    A0, D0, F = (500., 1109.), 6.95, 75.6 / 36 * 1920; cu, cv = 540 + .1085 * 1920, 960 + .1189 * 1920; e = D2R(8); right, up, into = V3((1, 0, 0)), V3((0, math.sin(e), math.cos(e))), V3((0, math.cos(e), -math.sin(e)))
    place = lambda u, v, d: right * ((u - cu) / F * d) + up * ((cv - v) / F * d) + into * d; home = place(*A0, D0)      # a pixel and a distance -> a point: its way is drawn in the picture
    def way(f):
        """off the foot, up to the top of its jump on frame 4, then down past us and out at the bottom"""
        g = clamp((f + 1.9) / 5.9); h = max(f - 4, 0.); return place(500 + 122 * g + 16.5 * h ** 1.6, 522 + 587 * (1 - g) ** 2 + 10.6 * h ** 2.65, D0 - .30 * g - .19 * h ** 1.15) - home
    def at(t):
        f = t * 14; u = clamp((f + 1.4) / 14.6, 0, 1.3)
        fitted(r, SHOE_FIT, way(f), yaw=70 * sm((u - .08) / .8), pitch=-30 * hill(u, 0, .26, .62) + 40 * sm((u - .40) / .5), roll=-8 * hill(u, .1, .5, 1), soft=sm((f + 1) / 4), tall=1 - .10 * hill(f, -4, -2.2, -1.3) + .16 * hill(f, -1.9, .2, 5), swing=.9 * hill(f, -1.5, 2.5, 7) - .5 * hill(f, 6, 9, 13)); look()
    return at
@shot(10, beats=1, light=None, alpha=True, blur=.3)
def bag_out(S):
    r = S.piece('backpack', base=False); look = looker(S, 13, 60, -.1224, -.0365); world(sky=(.80, .90, 1.), ground=(.80, .56, .38), k=.48); light('AREA', (-3.6, -3.4, 7), (0, 0, 0), k=720, size=4.5, color=(1, .97, .92)); light('AREA', (5, -2, 2.4), (0, 0, 0), k=110, size=3, color=(1, .88, .76))
    def at(t):
        f = t * 14; up_ = keys(f, (0, 0), (1.7, 1.2), (2.4, .97), (3, 1)); glance = keys(f, (4.9, 0), (5.3, -.05), (6.2, 1.05), (6.5, 1)); u = clamp((f - 9) / 5.3, 0, 1.9); h = max(f - 9, 0.)      # up by 3, still, looks 5-6.5, still, folds 8-9, then straight up and out at the top
        fitted(r, BAG_FIT, (.12 * up_ + .064 * h, -.10 * h, .02 * up_ + .10 * hill(f, .2, 1.3, 2.6) + .40 * h + .10 * h * h), yaw=-20 * up_ + 58 * glance, pitch=-3 * up_ + 9 * glance - 14 * hill(u, 0, .3, .9), roll=-9 * up_ + 14 * u, soft=sm(f / 2.6), tall=1 + .07 * sm(f / 2.4) + .05 * hill(f, 0, 1.5, 3) - .22 * hill(f, 7.9, 8.8, 9.6) + .15 * hill(f, 9.0, 10.2, 13.4), swing=.55 * hill(f, .8, 2.2, 3.9) + .9 * hill(f, 9.4, 11.4, 16)); look()
    return at
@shot(30, beats=1.5, light=None, alpha=True)
def durian_out(S):
    """starts on the beat and a half of shot 30. 0: a rustle. .5 (7 frames): on the table, on the knock of the wood. Then it has always stood there"""
    r = S.piece('durian', base=False); F_ = 44.43 / 36 * 1920; spot = lambda u, v, d: V3(((u - 540) / F_ * d, -6 + d, .45 - (v - 960) / F_ * d)); a, b = spot(664, 466, 5.4), spot(639, 1525, 3.92)
    for o in r.children_recursive:      # night market: less lime, more straw, like its neighbours
        for m in (o.data.materials if o.type == 'MESH' else ()):
            n, l = m.node_tree.nodes, m.node_tree.links; I = n['Principled BSDF'].inputs['Base Color']
            if I.links and not n.get('stall'): h = n.new('ShaderNodeHueSaturation'); h.name = 'stall'; h.inputs['Saturation'].default_value = .80; h.inputs['Value'].default_value = .82; l.new(I.links[0].from_socket, h.inputs['Color']); l.new(h.outputs[0], I)
    world(sky=(.80, .86, .92), ground=(.30, .24, .18), k=.42); light('AREA', (-.8, -5.2, 5.2), (-.8, -1, .5), k=330, size=2.4, color=(1, .98, .92)); light('AREA', (2.5, -5.5, 2.4), (-.8, -1.5, .5), k=60, size=2, color=(.86, .93, 1))
    def at(t):
        f = t * 14; sh = math.sin(f * 2.4) * (1 - sm((f - 2.4) / .8)) * sm(f / .4) if f > 0 else 0.; u = clamp((f - 3.2) / 3.8); p = a.lerp(b, u ** 1.1) + V3((0, 0, 4 * .40 * u * (1 - u))); s = 1.05
        r.location = p - V3((0, 0, PC.PLINTH * s)); r.rotation_euler = (0, 0, D2R(-8 + 30 * u)); r.scale = (s,) * 3
        act(r, lean=6 * sh + 9 * hill(u, 0, .5, 1) + 5 * ring_k(f, 7.6, 2.0), fore=-10 * hill(u, 0, .4, .95) - 4 * ring_k(f, 7.4, 2.4), tall=1 - .13 * hill(f, 1.8, 3.0, 3.7) + .08 * hill(f, 3.2, 4.8, 6.6) - .24 * hill(f, 6.7, 7.8, 9.6) + .06 * hill(f, 9.0, 10.4, 12.2), flick=16 * sh + 22 * ring_k(f, 7.2, 2.2, .34), nod=-24 * hill(u, 0, .5, 1) + 14 * ring_k(f, 7.0, 2.2, .30)); S.cam((0, -6, .45), (0, 0, .45), 44.43)
    return at
def ring_k(f, f0, half, rate=.26):
    """a wobble in frames that has died after about four half-lives"""
    u = f - f0; return math.exp(-u * .7 / half) * math.sin(TAU * rate * u) * (1 - sm((u - 5) / 4)) if u > 0 else 0.

# ---------- morning at the stadium
def morning(top='#7FC4EE', low='#E4F1F6'):
    """an hour after sunrise: the day set with a low clear sun, and pale air instead of the paper, deeper towards the top of the picture"""
    sun('day'); table(low)
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN': o.rotation_euler = Vector((11, 6.5, -4.6)).to_track_quat('-Z', 'Y').to_euler(); o.data.energy = 4.0; o.data.color = (1, .90, .74); o.data.angle = D2R(4)
    m = next(m for m in bpy.data.materials if m.name.startswith('table')); w = bpy.context.scene.world
    for tree, q in ((m.node_tree, next(n for n in m.node_tree.nodes if n.type == 'EMISSION').inputs[0]), (w.node_tree, [n for n in w.node_tree.nodes if n.type == 'BACKGROUND'][-1].inputs[0])):
        n, l = tree.nodes, tree.links; c = n.new('ShaderNodeTexCoord'); y = n.new('ShaderNodeSeparateXYZ'); r = n.new('ShaderNodeValToRGB'); l.new(c.outputs['Window'], y.inputs[0]); l.new(y.outputs[1], r.inputs[0]); e = r.color_ramp.elements; e[0].position, e[0].color = .60, rgba(low); e[1].position, e[1].color = 1.06 - .06, rgba(top); r.color_ramp.interpolation = 'EASE'; l.new(r.outputs[0], q)
@shot(60, beats=2, light=None)
def into_the_stadium(S):
    """two footfalls, on 0 and 1; the second one is the take-off. The bag by the door sees it coming and hops first, lands with its buckle on the take-off, and after that only turns to follow"""
    import stadium as ST; px, py, _, ps = L.PLACE['stadium']; L.PLACE['stadium'] = (px, py, 30, ps)      # the great mouth turns to us
    S.city(skip=('gardens', 'sentosa', 'skywalk', 'skyhelix', 'port', 'chinatown', 'temple', 'ion', 'tangs', 'orchard', 'mrt', 'cbd', 'merlion', 'mbs', 'artscience', 'helix', 'esplanade', 'flyer')); S.clear(6.1, 10.4, -3.6, .75, ('green', 'fab')); S.clear(8.6, 9.12, .7, 1.05, ('green',)); S.clear(10.2, 11.4, .5, 3.0, ('green',)); ST.open_roof(1.); morning()
    shoe, bag = S.piece('shoe'), S.piece('backpack'); D0, B0 = (8.12, 1.02), (8.54, -.22); T1, H = 2.06, 1.45
    def at(t):
        if t < 1:      # the run: contact on the whole beats
            tt = T1 - .62 * (1 - t); x, y, h = ring(tt); PC.pose(shoe, 'run', t); shoe.location = (x, y, TOP); shoe.rotation_euler = (0, 0, h + math.pi / 2 - .5 * sm((t - .4) / .6)); shoe.scale = (.86,) * 3
        else:
            u = (t - 1) / 1.05; x0, y0, h = ring(T1); a = Vector((x0, y0)).lerp(Vector(D0), u); hd = h + math.pi / 2 - .5 - .95 * sm(u / .7); near = 4 * .30 * u * (1 - u); shoe.location = (a.x + .12 * near, a.y - .95 * near, TOP + 4 * H * u * (1 - u) - .02 * u); shoe.rotation_euler = (0, 0, hd); shoe.scale = (.86,) * 3
            act(shoe, fore=-24 * hill(u, 0, .25, .7) + 24 * sm((u - .45) / .5), lean=8 * hill(u, .1, .45, .9), tall=1 - .12 * hill(t, .9, 1.0, 1.08) + .15 * hill(t, 1.0, 1.16, 1.6), swing=1. * hill(u, .05, .3, .75) - .6 * hill(u, .6, .85, 1.1), bank=(-8 * hill(u, 0, .3, .7), 0))
        f = t * 14; q = (f - 7.5) / 6.5; j = 4 * q * (1 - q) if 0 < q < 1 else 0.; see = sm((f - 1) / 3.5); go = sm((f - 16) / 9)      # sees it, folds at 6, up at 7.5, down on 14
        bag.location = (*B0, L.GROUND + .035); bag.scale = (.86,) * 3; bag.rotation_euler = (0, 0, D2R(66 + 6 * see - 34 * go)); act(bag, high=.30 * j, fore=-6 * hill(f, 7.5, 10, 13.5) - 8 * go, tall=1 + .02 * see - .15 * hill(f, 4.6, 6.5, 8.0) + .10 * hill(f, 7.4, 9.2, 12.5) - .15 * hill(f, 13.4, 14.8, 17.2) + .03 * hill(f, 16.2, 17.8, 19.8), swing=.9 * hill(f, 8.6, 11.5, 14.6) - .45 * hill(f, 13.8, 15.8, 19))
        k = sm((t - .55) / 1.35); a = D2R(131 + 1.8 * k); S.cam((11.2, -1.9, 1.2), (11.2 + 4 * math.cos(a), -1.9 + 4 * math.sin(a), 1.36 + .05 * k), 27, fstop=22, focus=(9.5, .8, .8))
    from fx import stadium as finish_line
    return impact.add(S, finish_line.add(S, at), 60)
def who(S, cam, tgt, lens):
    """BAY_WHO=x0,x1,y0,y1 ./shot 60 test : names whatever stands in that part of the picture"""
    if not os.environ.get('BAY_WHO'): return
    x0, x1, y0, y1 = map(float, os.environ['BAY_WHO'].split(',')); bpy.context.view_layer.update(); f = (V3(tgt) - V3(cam)).normalized(); r = f.cross(V3((0, 0, 1))).normalized(); up = r.cross(f)
    for o in bpy.data.objects:
        for m, n in ([(o.matrix_world, o.name)] if o.type == 'MESH' and o.name in bpy.context.scene.objects else [(o.matrix_world @ q.matrix_world, o.name + ' > ' + q.name) for q in o.instance_collection.objects] if o.instance_type == 'COLLECTION' and o.instance_collection else []):
            p = m.translation - V3(cam); d = p.dot(f)
            if d > .3 and not o.hide_render: x, y = .5 + p.dot(r) / d * lens / 20.25, .5 - p.dot(up) / d * lens / 36; x0 <= x <= x1 and y0 <= y <= y1 and print('WHO', n, 'x %.2f y %.2f depth %.1f' % (x, y, d), [round(v, 2) for v in m.translation], flush=True)

# ---------- the bay
@shot(75, beats=1, light='day')
def lion(S):
    """from across the water of the bay: it stands up into the sky and pours down into the bottom of the picture"""
    S.city(skip=tuple(k for k in FAR if k != 'merlion') + ('mbs', 'gardens', 'stadium', 'artscience', 'cbd')); x, y = L.PLACE['merlion'][:2]; FACE = 134
    S.clear(-6., 1.5, -4.4, 2.6, ('fab', 'block', 'office', 'shop', 'house', 'bung')); next(o for o in S.objs if o.name == 'merlion').rotation_euler.z = D2R(FACE)
    lathe([(0, -.5), (.53, -.5), (.53, L.GROUND + .012), (.545, L.GROUND + .02), (.545, L.GROUND + .045), (.532, L.GROUND + .056), (0, L.GROUND + .056)], clay('stone'), 96, loc=(x, y, 0), name='bastion')      # it stands on its own round of the quay, out in the water
    jet.install(S)
    return lambda t: S.cam((3.7, -3.05, .8), (.42, -2.31, 1.03), 30, fstop=20, focus=(x + .3, y, 1.3))
@shot(77, beats=2, light='day', still=True)
def one_missing(S):
    """two backs, a gap, and the building right above the gap"""
    L.ISLETS = [q for q in L.ISLETS if q[0] != (5.6, -7.0)]; S.city(skip=FAR + ('cbd', 'artscience')); S.clear(4.2, 9.5, -7.6, -4.55, ('green',)); S.hide('supertree-0', 'supertree-1', 'skyway', 'skyway-landing'); shoe, bag = S.piece('shoe'), S.piece('backpack')
    shore.install(S)
    def at(t):
        a, b = ring(10), ring(8); on(shoe, a[0] + .10, a[1] - .02, -42, fore=-3); on(bag, b[0] - .16, b[1] - .02, -92, fore=-4); S.cam((6.42, -11.6, .9), (6.12, -3.6, 1.60), 58.5, fstop=22, focus=(6.2, -4.4, .8))
    return at
@shot(79, beats=2, light='day')
def dive(S):
    """off the roof of the hotel, over, and straight down the eye of the flower"""
    S.city(skip=FAR + ('stadium', 'gardens')); S.clear(2.6, 5.0, -4.2, -2.0, ('green',)); import island; island.extend_sea([(V3((.7, .7, .1)).to_track_quat('Z', 'Y').to_matrix().to_4x4(), 24.)]); no_glare(S); x, y, h, s = L.PLACE['artscience']; eye = Vector((x, y)); mx, my = L.PLACE['mbs'][:2]; d = (eye - Vector((mx, my))).normalized(); G0 = L.GROUND + .01
    cyl(.24 * s, .004, (x, y, G0 + .611 * s), mat('down there', '#000000', rough=1, spec=0, ao=0), r=.0005, name='down there')      # the eye is dark glass; from here on it is simply dark
    def at(t):
        u = clamp(t / 2, -.15, 1.1); z0, z1 = 3.92, G0 + .611 * s + .035; back_ = 2.42 * (1 - sm((u + .04) / .74)); z = z0 + .10 * hill(u, -.02, .16, .40) - (z0 - z1) * clamp((u + .02) / .965, 0, 1) ** (2 + .7 * sm((u - .6) / .36)); p = eye - d * back_
        pitch = math.atan2(z - (G0 + .3), back_) - D2R(11) * (1 - sm((u - .02) / .42)); f = Vector((d.x * math.cos(pitch), d.y * math.cos(pitch), -math.sin(pitch))); up = Vector((d.x * math.sin(pitch), d.y * math.sin(pitch), math.cos(pitch))); r = f.cross(up)
        S.cam((p.x, p.y, z), (x, y, 0), 24); c = S.C; c.data.clip_start = .004; c.rotation_euler = (Matrix((r, up, -f)).transposed() @ Matrix.Rotation(D2R(-26) * sm((u - .1) / .9), 3, 'Z')).to_euler()
    return at
