"""The opening of the film and its echo: one camera from the breakfast table into the box, over the water, round the island.

    A1    film beats 0-7      the table, the box, its sea        @shot name='A1' (since 23:40 two beats shorter; the path is still drawn over nine, dive() runs over it)
    A2    22 beats, film 7-29 the duck, the island, the name     @shot name='A2' (since 21:00 four beats longer: everything after it plays later, the numbers below are those of the storyboard)
    J     lives in take_end.py and shares the breakfast table and camera path.
    A0    not in the film: the real sea with the duck, seen by A1's camera (film beats 3-9). A1 looks at it through the window of the board, so the sea in the box IS the sea of A2 and the join at 9 cannot be seen.
          python -m shots.take_open sea [W]      renders it into SEA (needed once per change of the camera before beat 9)

Time. f = 30 fps frames of the old shot 6 (fx/duck, fx/sea, fx/title, compose/lens.py all count in them): f = (film beat - 12) * 14. The bump is f 42.
Camera. path(f) gives heading, height, distance and lens for all 27 beats as ONE smooth curve; everything else asks it. ./r is not needed to look at it: python shots/take_open.py check"""
import sys, os
if __name__ == '__main__': sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('.', 'models', 'shots', 'fx')]
from film import *
import film
import numpy as np
SEA = os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'open-sea'); TANK = os.path.join(os.environ.get('SIM_CACHE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache'), 'sea6/openA')
A1_, A2_ = -168, -42      # f of the first frame of A1 and of A2
Rd, D = math.radians, math.degrees

# ---------- the place: the west end of the island. From here one looks along its whole length towards the sunrise and Changi
WEST = ((-21.4, 1.04, 2.3), (-7.4, .80, 1.94), 27)      # what changi.LOW was for the old shot 6
ORIGIN = (-11.0124, .8619)      # where the duck swims and the land comes up: first lawn behind the beach on that line (fx/duck.interlude finds it, sim/open_set.py prints it)
SIZE = .54                  # of the duck
def course(f):
    """the drift of the duck, slower than in the old shot: it has all the time in the world. Still from f 31 on"""
    t = min(f, 27.) + 2 * (1 - (1 - clamp((f - 27.) / 4)) ** 2); return (29 - t) * .013, (29 - t) * .0028
def west():
    """moves the old shot 6 to the west end. Only inside this process"""
    import changi; from fx import duck; from shots import sea as proof
    from fx import title; title.PRESS = 238      # tap to start: comes up from f 148 in one long breath (title.BREATH), is pushed on beat 20 of A2 and is under water (title.GONE) before the airplane comes in at 20.5
    changi.LOW = WEST; duck.course = proof.course = course; os.environ['SEA6_CACHE'] = TANK
    changi.FLEET = [('container', 11.9, -4.3, 118, .42), ('sailboat', 7.7, -6.5, 60, .55), ('container', -4.5, 19.5, 172, .52), ('sailboat', 14.6, 7.4, 200, .5)]
    changi.ROADS = [changi.far_ship(-14, 54, 182, .74), changi.far_ship(-10.2, 83, -4, .60), changi.far_ship(-3.2, 66, 193, .60), changi.far_ship(13.6, 58, 177, .66), changi.far_ship(10.6, 88, 18, .60)] + changi.FLEET
    # While the duck only sits there the ships are under way and the clouds pass; both are on their old places when the island comes (ships f 60, clouds half way through the duck's pause)
    # (sail() counts in the city's own time, which runs four times as fast from f 48 on: back to film beats first, or they leap when the land comes)
    v, end, s = (.7, .8, .7, .8, .9, .5, .25, .3, .3), 52 / BEAT, .4; changi.RUSH = lambda t, i: -v[i] * s * math.log1p(math.exp(min(60., (end - duck.film_time(t)) / s)))
    import skies; k = skies.SHOTS['6']
    if k['wind'] < .05: w = .08; skies.SHOTS['6'] = dict(k, wind=w, banks=tuple((x - .6 * w * (1 - fog) * (.52 + wide), y, wide, tall, fog, lean) for x, y, wide, tall, fog, lean in k['banks']))
    return changi

# ---------- the camera
def smoother(x): x = clamp(x); return x * x * x * (10 + x * (6 * x - 15))
def curve(keys, x):
    """through the keys without overshoot (monotone cubic): a key between two equal ones is a rest"""
    X = np.array([k[0] for k in keys], float); Y = np.array([k[1] for k in keys], float); h = np.diff(X); d = np.diff(Y) / h; m = np.zeros(len(X))
    for i in range(1, len(X) - 1):
        if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = np.clip(np.searchsorted(X, x) - 1, 0, len(h) - 1); t = np.clip((x - X[i]) / h[i], 0, 1); return Y[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + Y[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1)
F0, F1, STEP = -190, 296, .25
HD0 = D(math.atan2(WEST[1][0] - WEST[0][0], WEST[1][1] - WEST[0][1]))      # compass heading of the first view of the sea
NORTH = ((-.1, -26.5, 57), (-.1, -.6, 0), 47)      # = changi.NORTH, the frame the name was set in (fx/title)
TURN = (42.5, 126)      # rising and turning: up over the first roofs, in towards the bay while the great buildings land one by one (POP), and out and round to the map when the merlion stands
GLIDE_IN = [      # f, heading, down, distance, looks at x, y (share of the way for the lens): the camera between its two old places. Slow from 61 to 101, so that one sees every landing
    (61, 78., 22.5, 19., -5.2, -.7, .22), (101, 45., 32.5, 18., .6, -2., .45), (113, 11., 57., 46.5, .1, -.95, .88)]
TIP = (239, 266)      # the name is read, it is pushed (title.PRESS, f 238), and only then the camera begins to go down again, as joints.A2_P says: at 266 it stands on NORTH and moves with that speed
REST = (118, 248)     # until then it only breathes: a hair closer
def _near():
    e, a = Vector(WEST[0]), Vector(WEST[1]); d = a - e; q = d.normalized(); lens = WEST[2]; far = SIZE * 2.22 * lens / (36 * .5625 * .503); s = d.z / d.xy.length; h = (.216 * 36 / lens - s) / (1 + .216 * 36 / lens * s)      # fx/duck.interlude: waterline on 72% of the height
    eye = Vector((*ORIGIN, 0)) - d.xy.to_3d().normalized() * far + Vector((0, 0, far * h)); return eye, q, far
def _path():
    x = np.arange(F0, F1, STEP); eye, q, far = _near(); T = eye + q * far; p0 = D(math.asin(-q.z)); O = np.array([*ORIGIN, 0.]); n = np.array(NORTH[1]); v = Vector(NORTH[1]) - Vector(NORTH[0]); pn, dn = D(math.asin(-v.z / v.length)), v.length
    table = np.array(from_box((0., .2, 0)))      # the first frame looks at the middle of the box
    k = lambda *P: curve(P, x)
    # table -> the box -> its water -> eye to eye with the duck
    hd = k((-168, HD0 + 19), (-140, HD0 + 18), (-56, HD0), (0, HD0)); pt = k((-168, 56), (-144, 56.4), (-84, 65), (-46, 63), (12, p0), (30, p0)); ld = k((-168, math.log(30.6)), (-142, math.log(29.8)), (-44, math.log(3.95)), (12, math.log(far * 1.07)), (44, math.log(far))); lens = k((-168, 30), (-60, 30), (14, WEST[2]), (30, WEST[2]))
    P = np.stack([k((-168, table[i]), (-146, table[i]), (-52, O[i] + (0, 0, .24)[i]), (12, T[i]), (30, T[i])) for i in range(3)], -1); X, Y = np.array([course(f) for f in x]).T * SIZE; b = Rd(HD0); w = k((-150, 0), (-70, .8), (-20, .6), (22, 0))      # the lens goes a little with the drifting duck
    P[:, 0] += w * (X * math.cos(b) + Y * math.sin(b)); P[:, 1] += w * (-X * math.sin(b) + Y * math.cos(b))
    # up and round, both at once
    on = x >= TURN[0]; g = lambda i, a, b: curve([(TURN[0], a)] + [(r[0], r[i]) for r in GLIDE_IN] + [(TURN[1], b)], x)
    hd, pt, d = np.where(on, g(1, HD0, 0.), hd), np.where(on, g(2, p0, pn), pt), np.exp(np.where(on, curve([(TURN[0], math.log(far))] + [(r[0], math.log(r[3])) for r in GLIDE_IN] + [(TURN[1], math.log(dn))], x), ld)); lens = np.where(on, WEST[2] + (NORTH[2] - WEST[2]) * g(6, 0., 1.), lens)
    S_ = np.array(P[np.searchsorted(x, TURN[0])]); P = np.where(on[:, None], np.stack([g(4, S_[0], n[0]), g(5, S_[1], n[1]), curve([(TURN[0], S_[2]), (61, .3), (113, .1), (TURN[1], n[2])], x)], -1), P)
    # out of the hold into the next take (joints.A2_P: place NORTH, speed per beat). w = frames of that movement still to come
    n = TIP[1] - TIP[0]; w = np.where(x < TIP[0], -n / 2.6, np.where(x < TIP[1], n / 2.6 * (np.clip((x - TIP[0]) / n, 0, 1) ** 2.6 - 1), x - TIP[1])); global GLIDE; GLIDE = (x, w)
    A = np.stack([P[:, 0], P[:, 1], P[:, 2], hd, pt, np.log(d), lens], -1); s = 3.2 / STEP; r = int(4 * s); K = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); K /= K.sum(); A = np.pad(A, ((r, r), (0, 0)), 'edge'); return x, np.stack([np.convolve(A[:, i], K, 'valid') for i in range(A.shape[1])], -1)      # and once over it with a soft brush: no corner anywhere
_P = []
def path(f):
    """(place, target, lens) at frame f"""
    if not _P: _P.extend(_path())
    x, A = _P; a = [float(np.interp(f, x, A[:, i])) for i in range(7)]; T = Vector(a[:3]); h, p = Rd(a[3]), Rd(a[4]); q = Vector((math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), -math.sin(p))); e = T - q * math.exp(a[5]); k = clamp((f - 96) / 34); k = k * k * k * (10 + k * (6 * k - 15)); w = float(np.interp(f, *GLIDE)) * k / BEAT; e = e - q * 1.3 * k * (1 - smoother((f - REST[0]) / (REST[1] - REST[0])))
    if f > 60: import joints; e = e + Vector(joints.A2_P['speed']) * w; q = q.lerp((Vector(NORTH[1]) - e).normalized(), k).normalized(); T = e + q
    return tuple(e), tuple(T), a[6]
def look(f): e, t, l = path(f); q = (Vector(t) - Vector(e)).normalized(); return e, tuple(Vector(e) + q * 10), l

# ---------- A1 in seven beats. The path above stays as it was drawn, f -168 to -42 in nine beats: J retraces it and counts on it. Only the clock over it is another one
A1 = 7      # beats
def _dive():
    t = np.linspace(0, A1, 1401); x = np.clip((t - .25) / 5., 0, 1); q = x ** 1.25 * (1 - x) ** 2.2; q *= 2 / (q.sum() * (t[1] - t[0])); v = 1 + q; p = np.concatenate([[0.], np.cumsum((v[1:] + v[:-1]) / 2) * (t[1] - t[0])]); return t, p * 9 / p[-1]      # two beats are made up on the way: off quickly when the sea lies open, softly down to the duck, and at both ends with the old speed
_D = _dive()
def dive(f):
    """frame of the film (A1 runs from A2_ - 98 to A2_) -> place on the path"""
    t = (f - A2_) / BEAT + A1; return A1_ + BEAT * (t if t < 0 else 9 + t - A1 if t > A1 else float(np.interp(t, *_D)))
def undive(p):
    """place on the path -> frame of the film, which is the number of the picture of the sea (SEA)"""
    s = (p - A1_) / BEAT; return A2_ + BEAT * (s - A1 if s < 0 else s - 9 if s > 9 else float(np.interp(s, _D[1], _D[0])) - A1)
def lid_clock(t):
    """beat of A1 -> beat of the lid's own nine: one knock from inside at .55, off at 1.3"""
    return t + 1.45 if t < 1.05 else 2.5 + (t - 1.05) * 2. if t < 1.3 else 3 + (t - 1.3) * 1.12

# ---------- the box round that sea. Same camera, other scale: box units = BOX * (world - ORIGIN) turned, the window lies on the water
BOX = .85 / SIZE; DUCK = (.9, -2.1)      # where the duck swims in the box
TURNED = HD0 - 10.      # the box stands 29 degrees across the first view, as it always did; on the way down the camera turns in to it
def to_box(p, z):
    x, y, h = p[0] - ORIGIN[0], p[1] - ORIGIN[1], p[2]; a = Rd(TURNED); return (DUCK[0] + BOX * (x * math.cos(a) - y * math.sin(a)), DUCK[1] + BOX * (x * math.sin(a) + y * math.cos(a)), z + BOX * h)
def from_box(p): x, y, a = p[0] - DUCK[0], p[1] - DUCK[1], Rd(TURNED); return (ORIGIN[0] + (x * math.cos(a) + y * math.sin(a)) / BOX, ORIGIN[1] + (-x * math.sin(a) + y * math.cos(a)) / BOX, p[2] / BOX)
def box_look(f, z): e, t, l = look(f); return to_box(e, z), to_box(t, z), l

# ---------- A2: the old shot 6 at its new place, six calm beats longer, with this camera
def horizon_first(): w = bpy.context.scene.world; return not (w and w.node_tree and w.node_tree.nodes.get('Tropical sky'))      # the painted sky is measured with the first camera it meets: show it the horizon
POP = dict(temple=63, flyer=73, mbs=84, merlion=98)      # f at which they stand (beats 7.5, 8.2, 9, 10): one thing to look at after the other, the merlion last and strongest. All others come with the houses, quietly
def hero(f):
    """the merlion comes far too large for the map and grows into its place while the camera goes up. Its water with it"""
    return 1 + .7 * (1 - smoother((f - 104) / 26))
def facing(f):
    """radians it still has to turn. It stands with its face to us, and goes round with the camera to where it looks out over the bay: from the lens the two cancel out"""
    return Rd(-92 * (1 - smoother((f - 102) / 26)))
def _plain(x): return 55.5 + .42 * (x + 11)      # one wave from where the duck was to the far end
def order(changi):
    """tells changi.city_rise and fx/life when each building stands, in their own beats"""
    from fx.duck import city_time; changi.BATCH = {}; changi.LEAD = {}
    for k in {n.split('.')[0] for n in L.PLACE}: f = POP.get(k) or _plain(L.PLACE[k][0]); changi.BATCH.setdefault(round(city_time(f / BEAT), 4), []).append(k)
def growing(S):
    """the buildings: the plain ones slide up without a bounce, the great ones pop. Overrides what city_rise did with them"""
    import changi; marks = {o.name: o for o in S.objs if o.name in L.PLACE}; home = {k: L.BASE.get(k.split('.')[0], None) for k in marks}; z0 = {k: o.location.z for k, o in marks.items()}
    def at(f):
        for k, o in marks.items():
            id = k.split('.')[0]; s = L.PLACE[k][3]; h = changi.TALL.get(id, 2.) * s
            if id in POP:
                big = id == 'merlion'; v = f - POP[id]; rise = 12. if big else 7.; s = s * (hero(f) if big else 1 + .45 * (1 - smoother((f - 67) / 20)) if id == 'temple' else 1); h = changi.TALL.get(id, 2.) * s; o.hide_render = v <= -rise
                if v < 0: u = clamp((v + rise) / rise); g = out(u / .5, 2.2); a = math.sin(math.pi * clamp((u - .06) / .94)); sz, sx = g * (1 + (.55 if big else .50) * a), g * (1 + (.40 if big else .26) * a); z = (.7 if big else .14) * h * math.sin(math.pi * clamp((u - .16) / .84)) ** 1.3      # from above a jump is small: they come up too large and shrink into their place
                else: q = min(1., (v + 1) / 2) * math.exp(-(.12 if big else .17) * v) * math.cos(math.tau * v / (9. if big else 7.5)); a = .40 if big else .24; sz, sx = 1 - a * q, 1 + .45 * a * q; z = (.15 if big else .06) * h * math.sin(math.pi * clamp((v - 2) / (9. if big else 6.)))      # they land, give, and hop once more
                o.scale = (s * max(sx, .001), s * max(sx, .001), s * max(sz, .001)); o.location.z = z0[k] + z
                if big: o.rotation_euler.z = Rd(L.PLACE[k][2]) + facing(f)
            else: f0 = _plain(L.PLACE[k][0]) + (1.6 * int(k[-1]) if k[-1].isdigit() else 0); u = clamp((f - f0 + 7) / 7); o.hide_render = u <= 0; o.location.z = z0[k] - (h + .12) * (1 - u) ** 2.2; o.scale = (s,) * 3
    return at
SPOUT = POP['merlion'] + 8      # when it has come to rest
def fountain(S, clock):
    """the merlion stands, and its water shoots out into the bay and goes on. Small, for the view from above (the near one is fx/jet). clock(t) -> f. Take P may call it too: fountain(S, lambda t: ...)"""
    from fx.marina import fountain
    return fountain(S,clock,hero,facing,SPOUT)
def attention(S):
    """before the bump it looks round once, at whoever is coming down to it, and on again"""
    from fx.duck import pose; head = next(o for o in bpy.data.objects['duck • root'].children_recursive if o.get('duck_part') == 'head')
    def at(f):
        if f < -1: head.rotation_euler = (Rd(pose(f, (-60, 1), (-34, 8), (-14, 8), (-2, 1))), Rd(pose(f, (-60, -1), (-34, -9), (-14, -9), (-2, -1))), Rd(pose(f, (-52, 1), (-34, 34), (-12, 34), (-1, 1))))
    return at
def clear_water(S, sparkle=True):
    """deep water is not black: light comes back up out of it. As long as one looks down on it; it fades as the lens comes to the surface, and the real sea bed takes over with the land. The lamps lie on this water as white blots just where the camera looks now: they do not, until one is high above it"""
    t = bpy.data.objects['water'].data.materials[0].node_tree; N, K_ = t.nodes, t.links; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); old = o.inputs[0].links[0].from_socket
    e = N.new('ShaderNodeEmission'); a = N.new('ShaderNodeAddShader'); K_.new(old, a.inputs[0]); K_.new(e.outputs[0], a.inputs[1]); K_.new(a.outputs[0], o.inputs[0])
    g = N.new('ShaderNodeNewGeometry'); z = N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = .55; z.inputs['Detail'].default_value = 1.; K_.new(g.outputs['Position'], z.inputs['Vector']); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; q = [i for i in mx.inputs if i.enabled]; K_.new(z.outputs[0], q[0]); q[1].default_value = (.002, .105, .185, 1); q[2].default_value = (.012, .33, .37, 1); K_.new([i for i in mx.outputs if i.enabled][0], e.inputs[0])
    f_ = N.new('ShaderNodeFresnel'); f_.inputs[0].default_value = 1.6; lp = N.new('ShaderNodeLightPath'); s = N.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; K_.new(lp.outputs['Is Camera Ray'], s.inputs[0]); K_.new(f_.outputs[0], s.inputs[1]); s.use_clamp = True; b = N.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; K_.new(b.outputs[0], e.inputs[1]); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; K_.new(g.outputs['Normal'], dot.inputs[0]); a_ = Rd(HD0 + 62); dot.inputs[1].default_value = (math.sin(a_), math.cos(a_), 0)      # the sides of the waves that look at the light are brighter: from above one sees them travel, and the ring round the duck
    d = dot.outputs['Value']; wave = math_(t, 'ADD', 1., math_(t, 'MULTIPLY', d, 3.4)); crest = math_(t, 'MULTIPLY', math_(t, 'POWER', math_(t, 'MAXIMUM', d, 0.), 2.), 26.); K_.new(math_(t, 'MULTIPLY', s.outputs[0], math_(t, 'MINIMUM', math_(t, 'MAXIMUM', math_(t, 'ADD', wave, crest), .55), 2.6)), b.inputs[0])
    lamps = [q for q in bpy.data.objects if q.type == 'LIGHT']; O = Vector((*ORIGIN, 0)); from fx.duck import ease; r = Vector((math.sin(Rd(HD0 + 90)), math.cos(Rd(HD0 + 90)), 0)); w = Vector((-r.y, r.x, 0)); top = light('AREA', O - r * 1.6 - w * .9 + Vector((0, 0, 3.4)), O + Vector((0, 0, .3)), k=60, size=2.2, color=(1., .93, .82)); top.visible_glossy = False
    from fx.shoal import Shoal
    S.shoal = Shoal(e, a.inputs[0], A1_)
    def go(t):
        f = t * BEAT; b.inputs[1].default_value = .72 * (1 - .84 * ease(-44, 6, f)) * (1 - ease(30, 47, f)); top.data.energy = 60 * (1 - ease(-30, 24, f)); top.hide_render = f > 24
        S.shoal.f = f      # the same exposure on the way back, including the light on the bottom
        for q in lamps:
            sun = q.data.type == 'SUN'
            q.visible_glossy = f >= 74 and sparkle and sun
            # The sky already paints the sun track. Glass can still see
            # the lamp through transmission as a second sun on the right.
            if sun: q.visible_transmission = f >= 74
    S.live(go)
def sea_scene(S, f0, name=True, land=True, clock=None, eye=None):
    """at(t): the sea, the island, the name. clock(t) -> f, default f0 + t * 14"""
    changi = west(); order(changi); from fx.duck import opening; clock = clock or (lambda t: f0 + t * BEAT); num = S.cfg['n']
    if not land:
        import island
        def beach(skip=()): S.objs = [island.ground(), island.water()] + island.tiles(); S.objs += [link(bpy.data.objects.new(k, None)) for k in L.PLACE]; return S.objs
        S.city = beach
    S.cfg = dict(S.cfg, n='6', beats=14, still=False); go = opening(S, changi.city_rise, WEST); wits = attention(S); grow = growing(S)
    sunk = bpy.data.objects['ground'].data.shape_keys.key_blocks['Sunk']; sunk.slider_max = 4
    def deep(f):      # as long as one looks straight down the land lies below the bottom of the water, or its outline shows
        if f < 30: from fx.duck import ease; sunk.value = 1 + 1.8 * (1 - ease(-8, 28, f))
    def play(t): f = t * BEAT; go(t); wits(f); grow(f); deep(f); S.cam(*(look(20) if horizon_first() else (eye or look)(f))); S.C.data.clip_end = 5000; S.C.data.clip_start = .05
    if name: from fx import title; play = title.add(S, play)
    if DRESS:
        import lawn, meadow, birds; from fx import life
        if land: play = life.add(S, play, '6')
        play(0.); bpy.context.view_layer.update(); film.finish(*film.GLOW['6'], stage=S); V = []
        for f in [0, 40, 52, 60, 70, 80, 92, 110, 150, 250, 0]: play(f / BEAT); bpy.context.view_layer.update(); V.append((S.C.matrix_world.copy(), S.C.data.lens))
        if land: meadow.plant(V[:-1], '6', S)
        lawn.lay(V[:-1], '6', S); fly = birds.flock(V[:-1], '6', S) if land else None
        if fly: p0 = play; play = lambda t: (p0(t), fly(t))
        clear_water(S, eye is None); bpy.data.objects['ground'].name = 'sea ground'      # film.make: the garden stands already
    trees = []      # fx/meadow bakes the groves on its own time line: read their keys, and let them follow ours
    for o in [o for o in bpy.data.objects if o.name.startswith('meadow.grove') and o.animation_data]:
        q = [k.co[:] for c in film.curves(o.animation_data.action) for k in c.keyframe_points]; o.animation_data_clear(); trees.append((S.track(o), [k[0] - 100 for k in q], [k[1] for k in q]))
    if trees: acted = play; play = lambda t: (acted(t), [setattr(o.location, 'z', float(np.interp(t * BEAT, X, Y))) for o, X, Y in trees])
    S.lives[:] = [lambda t, fn=fn: fn(clock(t) / BEAT) for fn in S.lives]; S.cfg = dict(S.cfg, n=num)
    if land: fountain(S, clock)
    return lambda t: play(clock(t) / BEAT)
@shot(201, beats=22, light=None, name='A2')
def island_take(S):
    play = sea_scene(S, A2_)
    from fx import plane; return plane.add(S, play, 20.5)      # the airplane of the next take comes in over the map (joints.P_PLANE)
def sea_in_the_box(S): return sea_scene(S, A2_ - 84, name=False, land=False, eye=lambda f: look(dive(f)))
A0 = shot(200, beats=6, light=None, name='A0')(sea_in_the_box)      # not at the head of a line: the dailies need not make a film of it

def rewind(t, a, b, n, v0, v1=0.):
    """frame number that runs from a to b in n beats, with the speeds v0 and v1 (frames per frame) at the ends"""
    u = t / n; m0, m1 = v0 * n * BEAT, v1 * n * BEAT
    if u < 0: return a + v0 * t * BEAT
    if u > 1: return b + v1 * (t - n) * BEAT
    return a * (1 + 2 * u) * (1 - u) ** 2 + m0 * u * (1 - u) ** 2 + b * u * u * (3 - 2 * u) + m1 * u * u * (u - 1)
BACK = 3.      # how fast the sea and the box go backwards where they meet, at film beat 200
def upright(f):
    """the way back: the same path, but the island stands upright all the time, as it did when it came"""
    e, t, l = look(f)
    if f <= 42: return e, t, l
    eye, q, far = _near(); c = smoother(clamp((f - TURN[0]) / (TURN[1] - TURN[0])) ** .88); up, on = c ** .8, 1 - (1 - c) ** 2.1; p0 = D(math.asin(-q.z)); v = Vector(NORTH[1]) - Vector(NORTH[0]); T = (eye + q * far).lerp(Vector(NORTH[1]), on); p = Rd(p0 + (D(math.asin(-v.z / v.length)) - p0) * up); h = Rd(HD0 - 2 * c); d = far + (v.length - far) * up; q = Vector((math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), -math.sin(p))); return tuple(T - q * d), tuple(T), WEST[2] + (NORTH[2] - WEST[2]) * c
SINK = 88      # f at which the camera comes out of the cloud on its way back
_K = lambda t: rewind(t, SINK, A2_, 3, 0., -BACK)
# Retired staging reference. J now follows 88-towel directly.
def under_again(S):
    play = sea_scene(S, 0, name=False, clock=_K, eye=upright); from take_changi import Cloud; puffs = []      # the same clouds as at the end of take I
    for i, (f, x, y, d, k) in enumerate(((87.4, .5, .2, 1.8, 3.6), (85.5, -1.3, .5, 2.2, 3.8), (83., 1.5, -.3, 2.4, 3.8), (80., -1.45, -.6, 2.6, 4.2), (77., 1.75, -.9, 2.8, 4.), (73.5, -2.1, .5, 3., 3.6))): e, a, _ = upright(f); q = (Vector(a) - Vector(e)).normalized(); r = q.cross(Vector((0, 0, 1))).normalized(); puffs.append((Vector(e) + q * d + r * x + r.cross(q) * y, k, -q, i + 31))
    cloud = Cloud(S, puffs); cloud.veil(lambda t: 1 - io((t - 1.6 / BEAT) / .42, 1.6))
    def at(t): play(t); cloud.ride(upright(_K(t)), t < 1.6)
    return at

# ---------- A1 and J: the table
def lid_leaves(S, l, z):
    """one push from inside on beat 2, on beat 3 it flies up, shows its white inside and is gone over our heads; the camera goes down under it"""
    import changi; SHUT = Vector((0, 0, changi.SH))
    def frame(f): e, a, lens = box_look(f, z); F = (Vector(a) - Vector(e)).normalized(); R = F.cross(Vector((0, 0, 1))).normalized(); return Vector(e), F, R, R.cross(F), lens
    def at(f, view=None):      # view = place of the camera on its path, where that is not f
        s = (f - A1_) / BEAT + .035; l.hide_render = s > 4.62
        if s < 3:
            u = (s - 2) / .34; v = (s - 2.34) / .15; a = 0 if s < 2 else changi.hop_arc(u) + .16 * changi.hop_arc(v); changi.seat(l, 0, -a * 1.5, a * 1.3, 0, (14.3, 8.8)); return
        u = s - 3; e, F, R, U, lens = frame(f if view is None else view); D_ = (e - SHUT).length
        def pic(x, y, d): return e + F * d + R * ((x - .5) * 20.25 / lens * d) - U * ((y - .5) * 36 / lens * d)
        k = io(min(1, u / 1.62), 1.7); w = out(u / .55, 2.4); a, b = SHUT + Vector((0, 0, 9.5)) * w, pic(.62, -1.6, 9.); m = clamp((u - .28) / 1.3) ** 1.6; l.location = a.lerp(b, m)
        th = -30 * w - 96 * m; l.rotation_euler = (Matrix.Rotation(Rd(10 * w - 26 * m), 3, F) @ Matrix.Rotation(Rd(th), 3, R)).to_euler('XYZ')
    return at

def clear_tray(rgb, amount):
    """Recover light on the sand in the cached A0 view. Red transmission
    rises rapidly over the shallow hummocks. Separate this slow change of
    depth from the caustics. Exclude the yellow toy and its contact shadow."""
    if amount <= 0: return rgb
    import cv2
    h,w = rgb.shape[:2]
    r,g,b = cv2.split(rgb)
    water = np.clip((b-r-36.)/74.,0,1)*np.clip((g-94.)/47.,0,1)
    # Normalised convolution prevents colour leaking out of the duck.
    small = cv2.resize(np.stack((r*water,g*water,water),-1),
                       (max(1,w//6),max(1,h//6)),interpolation=cv2.INTER_AREA)
    low = cv2.GaussianBlur(small,(0,0),max(.85,w/480.))
    red,light,valid = cv2.split(cv2.resize(low,(w,h),interpolation=cv2.INTER_LINEAR))
    valid = np.maximum(valid,.01)
    red /= valid
    light /= valid
    gain = water * amount
    shallow = np.maximum(0.,red-12.)
    focus = np.clip(g-light,-27.,53.)*.46
    return cv2.merge((r+gain*(.45*focus-.76*shallow),
                      g+gain*(focus-.49*shallow),
                      b+gain*(focus*.87-.21*shallow))).clip(0,255)


def window(S, insert):
    """the sea on the board: a hole in the print through which one looks at the real one (SEA), the walls of the box throw a soft shade on its edge"""
    from models import folding_board as B; from PIL import Image; import sky; a, b = B.W / 2 - .315 - 1.88 - .17, B.H / 2 - .315 - 1.88 - .17
    m = bpy.data.materials.new('sea in the box'); m.use_nodes = True; t = m.node_tree; N, K_ = t.nodes, t.links; N.clear(); M = lambda op, *v: math_(t, op, *v)
    o = mesh('sea in the box', [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [(0, 1, 2, 3)], m); o.parent = insert; o.location = (0, 0, WINDOW); o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    tx = N.new('ShaderNodeTexImage'); tx.extension = 'EXTEND'; tx.interpolation = 'Linear'; c = N.new('ShaderNodeTexCoord'); K_.new(c.outputs['Window'], tx.inputs[0]); sp = N.new('ShaderNodeSeparateXYZ'); K_.new(c.outputs['Object'], sp.inputs[0]); x, y, _ = sp.outputs
    def shade(d, k, r): return M('SUBTRACT', 1., M('MULTIPLY', k, M('EXPONENT', M('DIVIDE', M('MULTIPLY', d, -1.), r))))
    dx, dy = M('SUBTRACT', a, M('ABSOLUTE', x)), M('SUBTRACT', b, M('ABSOLUTE', y)); sh = M('MULTIPLY', M('MULTIPLY', shade(dx, .55, .34), shade(dy, .55, .34)), shade(M('SUBTRACT', b, y), .35, .9)); clear = N.new('ShaderNodeValue'); sh = M('MAXIMUM', sh, clear.outputs[0])      # the shade is gone before its edge leaves the picture
    e = N.new('ShaderNodeEmission'); K_.new(tx.outputs[0], e.inputs[0]); K_.new(sh, e.inputs[1]); K_.new(e.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); r = bpy.context.scene.render; cache = {}
    def read(i):
        p = f'{SEA}/{i + 200:04d}.png'
        if not os.path.exists(p): return np.broadcast_to(np.array([.02, .25, .33], 'f4'), (r.resolution_y, r.resolution_x, 3))
        im = Image.open(p).convert('RGB')
        size = r.resolution_x, r.resolution_y
        if im.size != size: im = im.resize(size, Image.LANCZOS)
        pixels = np.asarray(im,'f4')
        return sky.negative(clear_tray(pixels, 1-smoother((i+98)/32.)) / 255)
    def go(f, v):
        """f = its moment, v = how fast time runs: backwards at speed several moments share one exposure, as on film"""
        clear.outputs[0].default_value = io((f + 80) / 28); lo, hi = A2_ - 88, A2_ + 4; n = max(1, min(7, round(abs(v) * .5))); a = np.mean([read(int(max(lo, min(hi, round(undive(f + v * .5 * ((j + .5) / n - .5))))))) for j in range(n)], 0); old = tx.image; tx.image = sky.image('sea', a)
        if old and old != tx.image and not old.users: bpy.data.images.remove(old)
    return o, go
def math_(t, op, *v):
    n = t.nodes.new('ShaderNodeMath'); n.operation = op
    for i, x in enumerate(v): t.links.new(x, n.inputs[i]) if hasattr(x, 'links') else setattr(n.inputs[i], 'default_value', x)
    return n.outputs[0]
WINDOW, FOOD = .05, 1.85      # food is made in centimetres of a board that is 70 cm long; beside a box one takes for 40 cm it has to be larger
def on_table(x, y, z):
    """the point of the table under this place of the first picture"""
    e, a, lens = box_look(A1_, z); e = Vector(e); F = (Vector(a) - e).normalized(); R = F.cross(Vector((0, 0, 1))).normalized(); U = R.cross(F); q = F + R * ((x - .5) * 20.25 / lens) - U * ((y - .5) * 36 / lens); return e - q * (e.z / q.z)
def breakfast(S, z, eaten=False):
    """two dishes: at the head of the box the kopitiam set, toast, eggs and kopi with their rims together; at its foot the chicken rice, a finger clear of the box"""
    lunch(S, z, eaten)
    from fx import food as F; r = F.add(S, (0, 0, 0), FOOD, dish='kayatoast'); k = F.CM * FOOD; P = {n: F.part(r, n) for n in ('cup', 'toast', 'eggs')}; keep = {o for g in P.values() for o in (g, *g.children_recursive)}
    for o in r.children_recursive:
        if o not in keep: o.hide_render = True      # its own marble table and the chair stay in the coffee shop
    # Pack the three circular rims as a triangle, measured on the table.
    # A fraction of a millimetre of air keeps the rolled lips from cutting.
    scale = dict(cup=1.18, toast=1., eggs=1.12)
    cup, toast, eggs = (7.32 * scale['cup'], 9.55, 6.65 * scale['eggs'])
    a, b, c = cup + toast + .015, cup + eggs + .015, toast + eggs + .015
    x = (a*a + b*b - c*c) / (2*a)
    u = Vector((math.cos(Rd(-25)), math.sin(Rd(-25)), 0))
    v = Vector((-u.y, u.x, 0))
    anchor = on_table(.367, .223, z) / k
    offsets = dict(cup=Vector((0, 0, 0)), toast=a*u, eggs=x*u + math.sqrt(b*b - x*x)*v)
    for n, turn in dict(cup=-18, toast=24, eggs=60).items():
        P[n].scale = (scale[n],) * 3
        P[n].location.xy = (anchor + offsets[n]).xy
        P[n].rotation_euler.z = Rd(turn)
    if eaten:
        from fx.eaten import breakfast as clear_breakfast
        clear_breakfast(P)
        return lambda s: None
    from models.kopitiam_table import coffee_steam
    return coffee_steam(P['cup'])
def lunch(S, z, eaten):
    from fx import food as F; p = on_table(.100, .985, z); r = F.add(S, (p.x, p.y, -.4 * F.CM * FOOD), FOOD, dish='chickenrice'); r.rotation_euler.z = Rd(8); keep = set()
    for o in r.children:
        if o.name.startswith(('Chicken rice • plate', 'Chicken • bed', 'Chicken • fanned breast', 'Rice • chicken stock')): keep.update([o, *o.children_recursive])
    if eaten:
        from fx.eaten import lunch as clear_lunch
        clear_lunch(r)
        return
    for o in r.children_recursive: o.hide_render = o not in keep or o.name.startswith('Rice • steam')

def table_scene(S, clock, speed=None, eaten=False, *, steam_time=None, box=None):
    """clock(t) -> place on the camera's path. box(t) -> beat of the lid, where that is not the same clock"""
    import changi, carton as C
    from models import kopitiam_table
    from models.folding_board import board
    paper = changi.paper(S)
    b, l, dark = changi.carton(S)
    dark.inputs['Value'].default_value = 1.
    insert = S.insert = S.track(board(bpy.data.objects['carton-base'])); top = C.H - .22; z = top + WINDOW
    if speed is not None:
        _, sea = window(S, insert)
        S.live(lambda t: sea(clock(t), speed(t)))
    lid = lid_leaves(S, l, z); steam = breakfast(S, z, eaten)
    room = kopitiam_table.install(S, paper, b, l)
    from models.gamebox_open import tray_paper
    tray_paper(b)
    seconds = steam_time or (lambda t: (clock(t) - A1_) / FPS)
    def at(t):
        f = clock(t); u = box(t) if box else (f - A1_) / BEAT; insert.location.z = .37 + (top - .37) * io((u - 2.93) / .07, 1.5); b.location.z = .13 * changi.hop_arc((u - 3) / .24) + .03 * changi.hop_arc((u - 3.24) / .1); lid(A1_ + u * BEAT, f)
        S.cam(*box_look(f, z)); S.C.data.clip_start = .05; S.C.data.clip_end = 900
        room(t, seconds(t))
    S.live(lambda t: steam(seconds(t)))
    return at
@shot(200, beats=A1, light=None, name='A1')
def table_take(S): return table_scene(S, lambda t: dive(A2_ + (t - A1) * BEAT), lambda t: 1., steam_time=lambda t: t * BEAT / FPS, box=lid_clock)

if __name__ == '__main__':
    if sys.argv[1] == 'sea':      # on the render machine: the pictures of the sea in the box, W wide, sharp enough to be the film's own frames before beat 9
        os.makedirs(SEA, exist_ok=True); W = int(sys.argv[2]) if len(sys.argv) > 2 else 1080; S, cfg, F = film.make('A0'); film.setup(cfg, (W, W * 16 // 9), cfg['samples']); step = int(sys.argv[3]) if len(sys.argv) > 3 else 1; todo = [f for f in range(-4, 6 * BEAT + 5, step)]; got = []
        with film.gpu():
            for f in todo: p = f'{SEA}/{f + A2_ - 84 + 200:04d}.png'; film.draw(S, f, SEA + '/tmp.png'); os.replace(SEA + '/tmp.png', p); got.append(p)
        film.sheet(got[::max(1, len(got) // 20)], os.path.join(film.FILM, 'A0-test.jpg'), 7, 270)
    if sys.argv[1] == 'check':
        eye, q, far = _near(); print('near', tuple(round(v, 2) for v in eye), 'heading', round(HD0, 1), 'dist', round(far, 2)); last = None; rows = []
        for f in np.arange(-172, 271, 1.):
            e, t, l = look(f); e = Vector(e); d = (Vector(t) - e).normalized(); a = (e, d)
            if last: rows.append((f, (e - last[0]).length, D(math.acos(min(1, d.dot(last[1]))))))
            last = a
        R = np.array(rows); jv = np.abs(np.diff(R[:, 1])) / (R[1:, 1] + .02); ja = np.abs(np.diff(R[:, 2])); print('largest change of speed per frame %.0f%% at f %d; turn: max %.2f deg/frame at f %d, largest change %.2f at f %d' % (jv.max() * 100, R[1 + jv.argmax(), 0], R[:, 2].max(), R[R[:, 2].argmax(), 0], ja.max(), R[1 + ja.argmax(), 0]))
        for f in range(-168, 271, 7): e, t, l = look(f); r = R[int(f + 171)]; d = Vector(t) - Vector(e); print('f %4d film beat %5.1f  eye %6.1f %6.1f %6.2f  heading %6.1f down %5.1f lens %4.1f  speed %6.3f turn %5.2f' % (f, f / 14 + 12, *e, D(math.atan2(d.x, d.y)), D(math.asin(-d.normalized().z)), l, r[1], r[2]))
