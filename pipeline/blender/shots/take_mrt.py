"""G · the platform, one take. Replaces shots 68-74.
The train slows. The camera passes three light boxes, then the fourth box comes down.
Station units as in shots/mrt.py (x U = 3 in the world), x along the platform, the rails at y > .1, f = 3D frames, 14 a beat."""
from film import *
import numpy as np
from fx import event
from station import _m as m
M, W, U, FL, K, wob, hopz = m.M, m.W, m.U, m.FL, m.K, m.wob, m.hopz
rad = math.radians
SLAM, HOME = 8., 9.5                                                               # the blow; the beat at which the old shot 72 begins (doors, train, the little jump after it)
BOX = dict(zip(('home/69a', 'home/69b', 'home/69c'), (-1.401, -.931, -.461)))      # the light boxes on the wall, .47 apart: the camera passes one a beat, on 3, 4 and 5
WALL, BOXW, BOXZ = (-1.636, -.226), .42, .405                                      # the wall between the glass and the door bay; width of a box, its lower edge
LAST_X, LAST_Y, LAST_Z = .565, -.122, .370
HIT = round(SLAM * BEAT)
LEAP, STOP, LAND = HIT - 8, HIT - 2, HIT + 9
FREE = HIT + 1.5      # end of contact
TRAIN0, TSTOP = 3., 2.6                                                            # speed of the train at the join (station units a beat, = 9 in the world), the beat it stands
s5 = lambda u: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(clamp(u))
S5 = lambda u: 0. if u <= 0 else u - .5 if u >= 1 else u ** 4 * (u * u - 3 * u + 2.5)      # its integral
# ---------- the camera: one smooth function of the beat
END = m.PLAT; FAR = ((.410, -1.74, .43), (.410, 0., .76), 27.)                    # the approved platform camera; the look back at the end
V, GO = .47, (1.3, 3.0)
# The integral of the brake leaves the lens at the approved platform mark.
LOCK = (LEAP - 2) / BEAT
BRAKE = (2 * (5 + (END[0][0] - BOX['home/69c']) / V) - LOCK, LOCK)
def along(t):
    """sideways: one steady speed past the boxes, at rest before take-off"""
    if t >= LOCK: return END[0][0]
    a = V * (GO[1] - GO[0]) * S5((t - GO[0]) / (GO[1] - GO[0])) if t < GO[1] else V * (GO[1] - GO[0]) * .5 + V * (t - GO[1])
    b = V * (BRAKE[1] - BRAKE[0]) * S5((t - BRAKE[0]) / (BRAKE[1] - BRAKE[0])); return -1.401 - V * (GO[1] - GO[0]) * .5 + a - b
def eye(t):
    """-> place, target, lens in station units"""
    x = along(t); out_ = s5((t - .15) / 2.85); back = s5((t - 5.2) / (LOCK - 5.2)); far = s5((t - 9.4) / 4.3); mix = lambda a, b, k: a + (b - a) * k
    y = mix(mix(-.286, -1.20, out_), END[0][1], back); z = mix(mix(.482, .60, out_), END[0][2], back); tz = mix(mix(.482, .565, out_), END[1][2] - .0, back)
    p, q = (x, y, z), (x, 0., tz); a, b, l = FAR; return mixv(p, a, far), mixv(q, b, far), mix(29., l, far)
def train_at(t):
    """how far the train still is from its place (+), or how far it has gone (-)"""
    if t < 5: return TRAIN0 * TSTOP / 2.5 * max(0., 1 - t / TSTOP) ** 2.5 if t > 0 else TRAIN0 * TSTOP / 2.5 - TRAIN0 * t
    u = max(0., (t - HOME) * 14 - 8) / 20; return -4.4 * min(1.6, u) ** 2.4
# ---------- the set
class Long(m.Station):
    """the station, three times as long: glass, then a wall with light boxes, then the old door bay"""
    def floor(s): super().floor(); s.near = [o for o in s.root.children if o.name.startswith(('floor-near', 'deck-near'))]; s.more(s.near, 2.6)
    def hall(s): super().hall(3.9)
    def line(s): mt = next(q for q in s.o['platform'].data.materials if q.name.startswith('tactile')); s.put(box((7.4, .034, .0012), (-.5, m.LINE, FL), mt, r=.0004, seg=1, name='line'))
    def more(s, O, dx):
        for o in O:
            for d in (-dx, dx): k = o.copy(); link(k); k.parent = s.root; k.location.x = o.location.x + d
    def longer(s):
        s.more([o for n, o in s.o.items() if not o.hide_render and not n.startswith(('train', 'door-', 'psd'))], 2.6)
        for loc, sx in ((-2.48, -1), (-4.836, 1)):      # the train goes on to the left too: nose to nose, then tail to tail
            c = link(bpy.data.objects.new('car-left', None)); c.parent = s.car; c.scale.x = sx; c.location.x = loc
            for o in s.rolling: k = o.copy(); link(k); k.parent = c; k.location.x = o['x0'] if 'x0' in o else 0.
        psd = s.o['psd']; D = -1.76; left = psd.copy(); left.data = psd.data.copy(); left.name = 'psd-left'; link(left); left.parent = s.root; left.location.x = psd.location.x + D; right = psd.copy(); link(right); right.parent = s.root; right.location.x = psd.location.x + 2.116
        right.data = psd.data.copy(); s.o['psd-left'] = left; s.o['psd-right'] = right
        s.strip_('psd-left', lambda n, c: c.x > .126); s.strip_('psd', lambda n, c: c.x < -.232); s.strip_('psd-right', lambda n, c: c.x < -.81)
        for tag in 'LR':
            o = s.o[f'door-psd-1{tag}']; k = o.copy(); link(k); k.parent = s.root; k.location.x = o['x0'] + D
            r = o.copy(); link(r); r.parent = s.root; r.location.x = o['x0'] + 2.116; o.hide_render = True
        M_ = {q.name.split('.')[0]: q for q in psd.data.materials}; st = next(v for n, v in M_.items() if n.startswith('satin')); navy = M_['fascia']; a, b = -3.4, -.802; c = (a + b) / 2; w = b - a; lamp_ = next(v for n, v in M_.items() if n.startswith('lamp-#FFF4DE'))
        O = [box((w, .058, .006), (c, .040, FL), st, r=.002, seg=2, name='sill'), box((w, .072, .098), (c, .036, .700), navy, r=.010, seg=4, name='fascia'), box((w, .082, .008), (c, .036, .796), st, r=.003, name='fascialid'), box((w, .010, .005), (c, .010, .6965), lamp_, r=.002, seg=2, name='fascia-lamp')]
        en = mat('wall-enamel', '#5E8580', rough=.26, coat=.6, var=.04, ao=.4, ao_dist=.05); x0, x1 = WALL
        for i in range(3):
            q = x0 + .47 * (i + .5); O.append(box((.464, .020, .394), (q, .036, FL + .046), en, r=.004, seg=3, name='wall')); O.append(box((.464, .022, .040), (q, .035, FL + .005), st, r=.003, seg=2, name='kick'))
        s.put(*O)
class Poster(event.Card):
    """A station light box. Its unparented root also drives the corner track on the Mac."""
    def __init__(s, S, clip, x, z, y=-.022, w=BOXW, on=lambda t: 1.):
        s.S, s.clips, s.at, s.hold, s.on = S, [(-1., clip)], -1., 99., on; k = w * U; g = .018 * U; s.w = k; s.pw = s.ph = k - 2 * g; s.z0 = g; s.h = k; s.T = .034 * U; s.pop, s.light, s.yaw, s.tile, s.glow = 1, 0., 0., None, None
        s.root = S.track(link(bpy.data.objects.new(f'event.{clip}', None))); s.root.location = W(x, y, z); fr = mat('box-frame', '#23282F', rough=.32, coat=.5, ao=0); st = M.steel('#C9CFCE', .28)
        o = event.sheet_(event.outline(-k / 2, k / 2, 0, s.h, .055), s.T / 2, s.T, st, bevel=.016, name='box'); q = event.sheet_(event.outline(-s.pw / 2 - .014, s.pw / 2 + .014, g - .014, g + s.ph + .014, .036), s.T / 2 + .004, .02, fr, name='box-lip')
        f = event.sheet_(event.outline(-s.pw / 2, s.pw / 2, g, g + s.ph, .024), s.T / 2 + .012, .02, event.screen(), name=f'card picture {clip}'); f['tint'] = 1; s.parts, s.faces, s.backs = [o, q], [f], []
        for a in (o, q, f): a.parent = s.root; S.track(a)
        event.ALL.append(s)
    def picture(s, t): return [(0, s.clips[0][1], max(0., (t + 1) * BEAT / FPS), s.on(t))]
    def pose(s, t): s.faces[0].color = (*event.tint(s.clips[0][1]), s.on(t))
class Barrier(Poster):
    """The fourth identical box on a pair of steel hangers. Park the whole assembly above the vault."""
    def __init__(s, S):
        super().__init__(S, 'home/71', LAST_X, LAST_Z, LAST_Y, on=lambda t: float(t < BOXOUT))
        s.shade = near(s.faces[0])
        rod = M.steel('#747B80', .32)
        for side in (-1, 1):
            x = side * .31 * s.w
            for o in (cyl(.004 * U, 1.24 * U, (x, 0, s.h), rod, r=.001, seg=16, name='hanger'),
                      cyl(.011 * U, .019 * U, (x, 0, s.h - .002), s.parts[0].data.materials[0], r=.004, seg=24, name='ferrule')):
                o.parent = s.root
    def stand(s, f):
        """-> turn and place of the whole box at the frame f"""
        # Free fall through the top edge, then the stops catch both rods together.
        k = clamp(STOP - f, 0., 9.)
        fall = k * (.344 - .017 * k)
        # The blow is low and left of centre. Give at the bottom lip, about the
        # two ferrules. Keep the picture, the rim and the ink on the same transform.
        pitch = wob(f, HIT, 1.65, 5.2, 4.1) + wob(f, HIT, .52, 15, 12)
        roll = wob(f, HIT, -.84, 6.3, 5.6)
        yaw = wob(f, HIT, -1.15, 4.4, 4.8)
        R = Euler(tuple(map(rad, (pitch, roll, yaw))))
        top = Vector(W(LAST_X, LAST_Y, LAST_Z + BOXW + fall))
        # The box and hangers recoil together, starting on the contact side.

        u = (f - HIT) / (LAND - HIT)
        if 0 < u < 1:
            v = math.sin(math.tau * u) * (1 - u) ** 2
            go = Euler((rad(SWING[0] * v), 0, 0)).to_matrix(); rod = Vector((0, 0, 1.24 * U))
            R = (go @ R.to_matrix() @ Euler((rad(SWING[1] * v), 0, rad(SWING[2] * v))).to_matrix()).to_euler()
            top = top + rod - go @ rod
        return R, top - R.to_matrix() @ Vector((0, 0, s.h))
    def pose(s, t):
        super().pose(t)
        s.root.rotation_euler, s.root.location = s.stand(t * BEAT)
    def give(s, f, x, z):
        """how far the glass has gone back at the place x, z (station units)"""
        R, o = s.stand(f); n = R.to_matrix() @ Vector((0, -1, 0)); q = o + n * (s.T / 2 + .012); p = W(x, 0, z)
        return (q.y + (n.x * (q.x - p[0]) + n.z * (q.z - p[2])) / n.y) / U - (LAST_Y - (s.T / 2 + .012) / U)
SWING = (2.4, 2.4, -4.)                                                           # degrees: from the vault, about the ferrules, the struck side back
def near(face):
    """The picture is laid in on the Mac, so nothing darkens it by itself. The ink of the last box knows the fruit in front of it:
    the part of the sky an egg of its size hides from every point of the glass goes off the matte, and the coat there mirrors a little more."""
    q = face.data.materials[0].copy(); q.name = 'card • picture last'; face.data.materials[0] = q
    N, K_ = q.node_tree.nodes, q.node_tree.links; aov = next(n for n in N if n.type == 'OUTPUT_AOV'); p = N['Principled BSDF'].inputs
    def op(kind, *a, vec=False):
        n = N.new('ShaderNodeVectorMath' if vec else 'ShaderNodeMath'); n.operation = kind
        for i, v in enumerate(a): K_.new(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v)
        return n
    def egg(fall):
        """(R / d)^2 cos of a ball over a plane, in the measure of the egg, a little tighter so that the far side of the box keeps its light"""
        d = op('SUBTRACT', N.new('ShaderNodeTexCoord').outputs['Object'], (0., 0., 0.), vec=True); e = op('DIVIDE', d.outputs[0], (1., 1., 1.), vec=True)
        l = op('LENGTH', e.outputs[0], vec=True).outputs['Value']; h = op('DIVIDE', 1., op('MAXIMUM', l, 1.).outputs[0])
        return d.inputs[1], e.inputs[1], op('POWER', h.outputs[0], fall).outputs[0]
    c0, r0, a = egg(3.4); c1, r1, b = egg(4.4)
    k0 = op('MULTIPLY', a, 0.); k1 = op('MULTIPLY', b, 0.); left = op('MULTIPLY', op('SUBTRACT', 1., k0.outputs[0]).outputs[0], op('SUBTRACT', 1., k1.outputs[0]).outputs[0]).outputs[0]
    src = aov.inputs['Color'].links[0].from_socket; K_.new(op('MULTIPLY', src, left, vec=True).outputs[0], aov.inputs['Color'])
    wet = op('MULTIPLY', a, 0.); shine = op('ADD', .55, wet.outputs[0]); shine.use_clamp = True; K_.new(shine.outputs[0], p['Coat Weight']); K_.new(op('ADD', 1.38, op('MULTIPLY', wet.outputs[0], .30).outputs[0]).outputs[0], p['Coat IOR'])
    # and the green the fruit throws back on it
    out_ = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); glow = N.new('ShaderNodeEmission'); glow.inputs['Color'].default_value = (.34, .42, .035, 1); both = N.new('ShaderNodeAddShader')
    K_.new(op('MULTIPLY', op('MULTIPLY', wet.outputs[0], .045).outputs[0], N.new('ShaderNodeLightPath').outputs['Is Camera Ray']).outputs[0], glow.inputs['Strength'])
    K_.new(out_.inputs['Surface'].links[0].from_socket, both.inputs[0]); K_.new(glow.outputs[0], both.inputs[1]); K_.new(both.outputs[0], out_.inputs['Surface'])
    return dict(core=(c0, r0, k0.inputs[1]), cast=(c1, r1, k1.inputs[1]), wet=wet.inputs[1])
def shade(r, barrier):
    """once a frame, from the baked pose: where the egg is, seen from the glass"""
    f = bpy.context.scene.frame_current - 100; Q = barrier.shade; on = s5((f - LEAP) / 4) * (1 - s5((f - FREE) / (LAND - FREE)))
    Q['core'][2].default_value = .92 * on; Q['cast'][2].default_value = .90 * on; Q['wet'].default_value = 1.6 * on
    if on <= 0: return
    q = tips(r, np.array(barrier.root.matrix_world.inverted())); a, b = q.min(0), q.max(0); c, e = (a + b) / 2, (b - a) / 2
    Q['core'][0].default_value = tuple(c); Q['core'][1].default_value = tuple(e)
    # the big lamp stands high on the left behind the camera
    h = max(e[1], -(barrier.T / 2 + .012) - c[1]); Q['cast'][0].default_value = (c[0] + .75 * h, c[1], c[2] - .42 * h); Q['cast'][1].default_value = tuple(e * 1.12)
# ---------- the lamps
CLICK, BOXOUT = (11.55, 11.9, 12.25, 12.6, 12.6), 13.64  # four relays from the outside in, then the box itself
def lit(x, t):
    """a lamp at the place x along the platform: 1 burning, 0 out"""
    d = abs(x - .30); k = 4 if d < .12 else 3 if d < .34 else 2 if d < .56 else 1 if d < .80 else 0; u = (t - CLICK[k]) * 14; return 1. if u < 0 else .30 * math.exp(-u / .55) if u < 3.4 else 0.
def share(t): return sum(lit(.30 + d * .22, t) for d in range(-4, 5)) / 9
class Dim:
    """a factor on the glow of many materials at once"""
    def __init__(s, pick):
        s.k = []
        for q in bpy.data.materials:
            if not q.use_nodes or not pick(q.name): continue
            t = q.node_tree; n = next((n for n in t.nodes if n.type in ('BSDF_PRINCIPLED', 'EMISSION')), None)
            if not n: continue
            i = n.inputs['Emission Strength' if n.type == 'BSDF_PRINCIPLED' else 'Strength']; v = t.nodes.new('ShaderNodeMath'); v.operation = 'MULTIPLY'; v.inputs[1].default_value = 1.
            if i.links: t.links.new(i.links[0].from_socket, v.inputs[0])
            elif i.default_value > 0: v.inputs[0].default_value = i.default_value
            else: t.nodes.remove(v); continue
            t.links.new(v.outputs[0], i); s.k.append(v.inputs[1])
    def __call__(s, x): [setattr(i, 'default_value', x) for i in s.k]
# ---------- the walkers
def path(t, start, hops):
    """hops = (take-off, landing, x, y, height) -> x, y, jump, stretch, fore, seconds-ish since the last landing"""
    x, y = start; jump = sq = fore = 0.; last = -9.
    for a, b, X, Y, h in hops:
        load = clamp((t - a + .20) / .20)
        if t < a: sq += -.13 * io(load, 2); fore += 7 * io(load, 2); break
        if t < b:
            u = (t - a) / (b - a); e = u + .06 * math.sin(math.tau * u) * -1; x, y, jump = x + (X - x) * e, y + (Y - y) * e, 4 * h * u * (1 - u); sq += -.13 * max(0, 1 - u * 6) + .10 * math.sin(math.pi * u); fore += 7 * (1 - 2.2 * u); break
        x, y, last = X, Y, b
    w = (t - last) * 14
    if w >= 0 and jump == 0: sq += -.19 * math.exp(-w / 2.1) * math.cos(w * .95); fore += -8 * math.exp(-w / 2.4) * math.cos(w * .9)
    return x, y, jump, 1 + max(-.17, sq), fore, w
SHOE = ((-1.225, -.300), [(3.36, 4.00, -.735, -.300, .085), (4.38, 5.00, -.265, -.300, .085), (5.20, 5.78, .163, -.270, .085), (5.90, 6.44, .536, -.135, .080), (6.51, 6.94, .516, .325, .050)])
BAG = ((-1.495, -.315), [(3.58, 4.22, -1.010, -.315, .075), (4.62, 5.24, -.540, -.315, .075), (5.40, 5.98, -.060, -.290, .080), (6.04, 6.48, .277, -.195, .075), (6.52, 6.80, .427, -.152, .054), (6.84, 7.22, .655, .186, .068)])
SEAT = dict(shoe=(.022, .215, .182), bag=(.232, .195, .165))                       # old shot 72: on the seats, at the window
def climb(t, a, frm, to):
    """inside the car, along the aisle and up on the seat: two hops"""
    u, v = clamp((t - a) / .36), clamp((t - a - .44) / .34); mid = (frm[0] + (to[0] - frm[0]) * .55, .345, .02); p = mixv((*frm, 0.), mid, u) if v <= 0 else mixv(mid, to, v); return p[0], p[1], p[2] + .05 * 4 * u * (1 - u) * (v <= 0) + .075 * 4 * v * (1 - v)
START = (-2.085, -.52); STEP = .47
RUN, TOE, BACK = (.195, -.637), (.211, -.504), (.246, -.625)
STRIKE_X = .408
def strut(t):
    """Nine steps along the wall, turning in to follow the others."""
    x = K(t, (2.35, START[0]), (3., -1.76, 'i2'), (4., -1.20, 'l'), (5., -.64, 'l'), (6., -.090, 'l'), (92 / BEAT, RUN[0], 'l'))
    return x, K(t, (2.35, START[1]), (3., -.545), (5.4, -.545), (92 / BEAT, RUN[1])), clamp((t - 2.35) / .12) * clamp((92 / BEAT - t) / .12)

def flight(f, touch, give=None):
    """The last two strides, then two ballistic arcs and between them a moment flat on the glass."""
    if f < LEAP:
        a = clamp((f - 92) / 5)
        b = clamp((f - 97) / 5)
        x, y = mixv(RUN, TOE, .45 * a + .55 * b)
        return x, y, hopz(f, 92, 97, .031) + hopz(f, 97, 102, .039)
    if f <= HIT:
        u = (f - LEAP) / (HIT - LEAP)
        x, y = mixv(TOE, touch, u)
        return x, y, .157 * u + .295 * u * (1 - u)
    x, y = touch
    if give and f > HIT: y += give(min(f, FREE), x, FL + .157 + .10) - .005
    u = clamp((f - FREE) / (LAND - FREE))
    x, y = mixv((x, y), BACK, u)
    return x, y, .157 * (1 - u) + .247 * u * (1 - u)

def fruit(r, t, touch, give=None):
    f = t * BEAT
    F = lambda *k: K(f, *k)
    if f < 92:
        x, y, on = strut(t); p = (t - 2.35) / STEP; u = p % 1.; side = 1 if int(math.floor(p)) % 2 else -1; air = clamp((u - .12) / .76); hop = 4 * air * (1 - air); glance = sum(math.exp(-((t - a) / .20) ** 2) for a in (3.42, 4.46, 5.44)); go = clamp((t - 2.35) / .3)
        sq = (.050 * hop - .085 * math.exp(-((u - .02) / .10) ** 2) - .085 * math.exp(-((u - 1.02) / .10) ** 2)) * on
        m.fruit(r, x, y, heading=K(t, (1.7, 158), (2.35, 82), (5.6, 78), (92 / BEAT, m.TURN)) + 34 * glance, tall=1.035 * go + (1 - go) + sq + .03 * glance, lean=(-9 + 5 * hop) * go * on + 3 * side * hop * on + (1 - on) * (t > 5) * 6, bank=-3.5 * hop * on, pitch=-3 * glance, flick=(-16 + 20 * math.sin(math.tau * (p - .1))) * on - 12 * glance, nod=8 * math.sin(math.tau * p) * on, jump=.026 * hop * on); return
    x, y, z = flight(f, touch, give)
    e = F((146, 0), (153, 1, 'l'))   # one little hop after the departing train
    m.fruit(r, x - .035 * e, y + .062 * e,
        heading=F((92, m.TURN), (102, 60), (112, 63), (113, 62), (121, -10, 'o2'), (133, -10), (139, -26), (147, -40), (160, -44), (171, -42), (180, -12)),
        tall=1 + F((92, .035), (93, -.07), (95, .06), (97, -.09), (100, .055), (103, -.19), (104, -.12), (106, .115, 'o2'), (111, .035), (112, 0), (113, -.04), (115, .09), (120, .025), (121, -.18), (123, .042), (125, -.018), (128, 0), (133, 0), (136, .035), (142, 0), (145, -.2), (147, .13), (152.4, .09), (154, -.24, 'o'), (156.5, .06), (159, 0), (171, -.035), (181, -.02), (185, .03)),
        lean=F((92, 6), (95, 12), (97, 4), (100, 14), (103, 21), (106, 8), (111, 18), (112, 21), (113, 22), (116, -30, 'o2'), (120, -10), (122, 10), (125, -4), (128, 0), (133, 0), (136, -14), (141, -9), (147, 4), (154, -8), (159, 5), (163, 0)),
        pitch=F((94, 0), (97, 5), (102, -4), (111, 4), (116, -7), (123, 4), (128, 0), (172, 0), (182, -11)),
        bank=F((92, 0), (94, -5), (97, 0), (99, -7), (102, 0), (104, 0), (107, -13), (111, -4), (113, -2), (117, 11), (121, 7), (123, -4.6), (126, 2.1), (128, 0)),
        flick=F((92, 0), (95, -25), (97, 11), (100, -19), (103, 21), (106, -27), (111, -10), (113, 24), (116, -26), (120, -14), (122, 23), (125, -12), (128, 4), (133, 4), (135, -14), (139, -16), (144, 20), (149, -30), (154, 22), (158, -8), (160, -4), (172, -26), (184, -30)),
        nod=F((92, 0), (95, -8), (98, 9), (103, -5), (107, 8), (111, 4), (113, -22), (117, 2), (121, 16), (124, -6), (128, 0), (134, 0), (145, 10), (149, -16), (154, 14), (158, 0), (171, 12), (182, 4)),
        jump=z + hopz(f, 146, 153, .075), shift=F((111, 0), (112, .040), (113, .040), (115, 0)))
    flat(r, F((110, 0), (111, -.03), (112, .32, 'l'), (113, .40, 'l'), (114, .13, 'l'), (115, -.05), (117, .02), (119, 0)), (x, y))

def joint(S, r):
    """two empties between the foot and the fruit, so that it can be pressed along the way of the station whatever its heading is"""
    a, b = (S.track(link(bpy.data.objects.new(f'press {i}', None))) for i in '12'); a.parent = r; b.parent = a; m.parts(r)['action'].parent = b; r['press'] = [a.name, b.name]

def flat(r, k, at):
    """the soft part of the piece k flatter towards the glass, wider to the sides, from the plane it lies on"""
    if 'press' not in r: return
    a, b = (bpy.data.objects[n] for n in r['press']); h = r.rotation_euler.z; wide = (1 - k) ** -.5; A_ = Vector((wide, 1 - k, 1 + .70 * (wide - 1)))
    foot = m.parts(r)['base'].location.z * r.scale.x + r.location.z + .046; v = Vector((0., r['reach'] * U, foot - r.location.z)); v = Vector(((1 - A_[i]) * v[i] for i in range(3)))
    a.rotation_euler = (0, 0, -h); a.scale = A_; b.rotation_euler = (0, 0, h); a.location = Matrix.Rotation(-h, 3, 'Z') @ v / r.scale.x

def tips(r, to=None):
    """the ends of the thorns in the world (or in the space `to`)"""
    body = m.parts(r)['body']
    p = np.asarray(body['support']).reshape(-1, 6)
    keys = body.data.shape_keys.key_blocks
    wide, tall = 1 + keys['Girth'].value, 1 + keys['Length'].value
    scale = np.array([wide, wide, tall])
    local = p[:, :3] * scale + p[:, 3:] * (.82 + .18 * scale)
    M_ = np.array(body.matrix_world)
    if to is not None: M_ = to @ M_
    return local @ M_[:3, :3].T + M_[:3, 3]

def contact(r, barrier):
    """Seat the leading thorn on the glass, using the model's own support points. The pressing happens from this plane."""
    r['reach'] = 0.; joint(barrier.S, r); fruit(r, SLAM, (STRIKE_X, 0.)); a, b = (bpy.data.objects[n] for n in r['press']); a.scale = (1, 1, 1); a.location = (0, 0, 0)
    bpy.context.view_layer.update()
    foot = m.parts(r)['base']; q = np.array([foot.matrix_world @ Vector(c) for c in foot.bound_box]); mid, wide = q.mean(0), (np.array(foot.bound_box)[:, 0].max() * r.scale.x)
    r['reach'] = float(tips(r)[:, 1].max()) / U
    return STRIKE_X, LAST_Y - (barrier.T / 2 + .012) / U - max(r['reach'], (mid[1] + wide) / U)

def hold_contact(r):
    """Pin just the fruit across the open shutter. film.py bakes the frames on either side as usual."""
    for o in (r, *r.children_recursive):
        for at in (100 + HIT - .2, 100 + HIT + .2):
            for prop in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(prop, frame=at)
            if o.type == 'MESH' and o.data.shape_keys:
                for k in o.data.shape_keys.key_blocks[1:]: k.keyframe_insert('value', frame=at)

def two(shoe, bag, t):
    # Hold the pose until landing.

    t = min(t, LEAP / BEAT) if t < 8.78 else t
    f = t * BEAT; go = train_at(t)
    # the shoe: finds food at once, then no more time for reading
    x, y, j, st, fo, w = path(t, *SHOE); sw = .8 * math.exp(-max(0, w) / 5) * math.sin(max(0, w) * .75); z = FL
    x += hopz(t, 6.51, 6.94, .062)
    h = K(t, (1.3, 188), (1.95, 200), (2.45, 96), (2.72, 150), (3.12, 152), (3.36, 50), (5.9, 54), (6.4, 158), (6.94, 172), (7.40, 22))
    if t > 8.78: x, y, q = climb(t, 8.78, (x, y), SEAT['shoe']); z += q; j = 0.; h = K(t, (8.78, 22), (9.14, -80), (9.56, -42), (HOME + 1.04, 50)); st, fo = 1 + wob(f, 9.56 * 14, .08, 7, 3), -6
    m.body(shoe, x + (go if t > 8 else 0.), y, heading=h, stretch=st, fore=fo, swing=sw, jump=j, z=z, lean=K(f, (HOME * 14 + 8, 0), (HOME * 14 + 12, 6)))
    # the bag: a step behind it, stops for the cigarette
    x, y, j, st, fo, w = path(t, *BAG); sw = .7 * math.exp(-max(0, w) / 6) * math.sin(max(0, w) * .7); z = FL
    # Round the jamb, leaving a clean view of the shoe's hop just ahead.
    x += hopz(t, 6.84, 7.22, .042)
    h = K(t, (1.5, 172), (2.2, 168), (2.75, 92), (3.6, 52), (4.22, 54), (4.40, 128), (4.56, 130), (4.72, 54), (6.1, 60), (6.8, 120), (7.22, 158), (8.78, 158)); ln = 0.
    if t > 8.98: x, y, q = climb(t, 8.98, (x, y), SEAT['bag']); z += q; j = 0.; r = K(f, (HOME * 14 + 3, 0), (HOME * 14 + 16, 1)); h = K(t, (8.98, 158), (9.32, 78), (9.76, -8)) + 52 * r; st, fo = 1 + wob(f, 9.76 * 14, .08, 7, 3), 5; ln = K(f, (HOME * 14, 4), (HOME * 14 + 8, -4), (HOME * 14 + 12, 7))
    m.body(bag, x + (go if t > 8 else 0.), y, heading=h, stretch=st, fore=fo, lean=ln, swing=sw, jump=j, z=z)
@shot(205, beats=14, light=None, name='G', blur=.3, samples=40)
def platform(S):
    m.HOOPS = [(i + .5) * .21667 for i in range(-18, 11)]
    st = Long(S, cars=2)
    st.longer()
    m.platform_finish()
    A.world(k=.14, sky=(.84, .91, 1.), ground=(.88, .91, .95))
    A.table('#C5CBCB')
    A.set_night(0)
    m.tint('lining', (.72, .78, .84))
    m.dim(('train-inside', 'train-inside-2'), .55)
    st.fixed('cabin-light', 4.)
    shoe, bag, dur = S.piece('shoe'), S.piece('backpack'), S.piece('durian')
    # Each third rib carries the main tube. Keep the original relay timing.
    strips = []
    for series, positions in ((st.sw, np.linspace(-1.083, 1.083, 6)), (st.hoops, m.HOOPS)):
        for i, (q, x) in enumerate(zip(series, positions)):
            bulb = m.glow(q, 0.)
            bulb.node.inputs['Emission Color'].default_value = (1., .97, .91, 1.)
            strips.append((bulb, x, (15.5, .40, 3.15)[i % 3]))
    boxes = [Poster(S, c, x, BOXZ, on=lambda t: float(t < CLICK[0])) for c, x in BOX.items()]
    barrier = Barrier(S)
    touch = contact(dur, barrier)
    # The visible tubes supply the reflections. The broad banks beneath
    # them give the pieces a real penumbra even under the moving camera.
    L_ = []
    for x in m.HOOPS[::3]:
        if -2.99 < x < 1.95:
            (y, z), n = m.arch(.94, .09)
            bank = light('AREA', W(x,y,z), W(x+.17,y+n.x,z+n.y),
                         k=0., size=.27*U, size_y=.88*U, color=(.87,.942,1.))
            bank.visible_camera = bank.visible_glossy = False
            L_.append((S.track(bank), x, 49.))
    key = light('AREA', W(-1.07, -1.19, 1.29), W(.38, -.50, .36),
                k=0., size=.65*U, size_y=.83*U, color=(1., .955, .886))
    fill = light('AREA', W(1.55, -1.40, .80), W(.40, -.45, .38),
                 k=0., size=1.10*U, color=(.69, .84, 1.))
    keep = bpy.data.collections.new('not the vault')
    for o in st.shell:
        keep.objects.link(o)
    for c in keep.collection_objects: c.light_linking.link_state = 'EXCLUDE'
    for o in (key, fill): S.track(o); o.visible_camera = o.visible_glossy = False; o.light_linking.receiver_collection = keep
    pane_ = light('AREA', W(.16, .125, .75), W(.03, .22, .50), k=0., size=.45, color=(1, .95, .86)); pane_.visible_camera = pane_.visible_glossy = False; S.track(pane_); kx, fx, px = key.location.x, fill.location.x, pane_.location.x
    moon = light('AREA', W(-1.3, -1.6, .75), W(.25, -.4, .5), k=0., size=.9 * U, color=(.20, .34, 1)); moon.visible_camera = moon.visible_glossy = False; S.track(moon)
    # Carry the box's soft light a little higher to catch the crown as the hall goes dark.
    last = light('SPOT', W(LAST_X - .095, -.27, 1.10), W(.23, -.60, .32), k=0., size=1, color=(1, .95, .86))
    last.data.spot_size = rad(54); last.data.spot_blend = 1.; last.data.shadow_soft_size = .82
    last.visible_camera = last.visible_glossy = False; S.track(last)
    day = light('AREA', W(-1.80, -.66, .62), W(-1.80, .10, .46), k=0., size=.5 * U, color=(.40, .68, 1)); day.visible_camera = day.visible_glossy = False; S.track(day)      # the train comes out of the morning of take F
    own = {q.name for q in [*st.sw, *st.hoops]}; rest = Dim(lambda n: n not in own and n.startswith(('lamp-', 'map-screen', 'glass-', 'card')) and not n.startswith('card •')); bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs[1]
    def glow(t):
        for i, x, watts in strips: i.default_value = watts * lit(x, t)
        k = share(t); rest(k); bg.default_value = .14 * k + .016 * (1 - k) * (t < BOXOUT)
    S.live(glow); S.live(lambda t: shade(dur, barrier))
    st.panel(share)
    def at(t):
        f = t * BEAT; go = train_at(t); st.car.location.x = go
        st.open(s5((t - 5.75) / .55) * (1. if t < HOME else K((t - HOME) * 14, (.5, 1), (7.5, 0, 'i2'))) + (hopz((t - HOME) * 14, 7.5, 10, .03) if t > HOME else 0.))
        two(shoe, bag, t); fruit(dur, t, touch, barrier.give)
        for b_ in boxes: b_.pose(t)
        barrier.pose(t)
        if abs(f - HIT) < 1e-5: hold_contact(dur)
        (px_, py_, pz_), b, lens = eye(t)
        dx = along(t) - END[0][0]; key.location.x = kx + dx * U; fill.location.x = fx + dx * U; k = share(t)
        for o, x, e in L_: o.data.energy = e * lit(x, t) * (1 + 1.6 * (1 - k))
        out_ = s5(t / 1.5); key.data.energy = 371. * k ** 1.6 * (.22 + .78 * out_); fill.data.energy = 22. * k; day.data.energy = 17. * (1 - out_)
        pane_.data.energy = 9. * smooth(t, 8.8, 9.3); pane_.location.x = px + (go * U if t > 8 else 0.)
        moon.data.energy = 24. * (1 - k) * (t < BOXOUT); last.data.energy = 755. * (1 - k) ** 1.5 * (t < BOXOUT)
        look = K(t, (0, 0.), (.9, 1.)); on = K(t, (4.7, 0.), (5.7, 1.)); P = mixv(mixv((px_, .095, .47), (px_, -.24, .45), look), (dur.location.x / U, dur.location.y / U - .07, .38), on)
        # Keep the walkers in the depth of field during the lateral pass.
        still = smooth(t, 6.1, LOCK) * (1 - smooth(t, 10.25, 11.4))
        P = mixv(P, (.375, -.425, .48), still)
        passage = smooth(t, 2., 2.7) * (1 - smooth(t, 5.1, 5.7))
        P = mixv(P, (px_, -.043, BOXZ + BOXW / 2), .57 * passage)
        # After contact rack to the acrylic. Focus is axial camera depth, not
        # slant range to the off-centre box. Follow it as the camera retreats.
        hold = smooth(f, HIT, HIT + 8)
        pos = Vector(W(px_, py_, pz_))
        normal = (Vector(W(*b)) - pos).normalized()
        centre = barrier.root.location + barrier.root.rotation_euler.to_matrix() @ Vector((0, -barrier.T / 2 - .012, barrier.h / 2))
        focus = (1 - hold) * math.dist(pos, W(*P)) + hold * (centre - pos).dot(normal)
        stop = (40 + 14 * still + 22 * passage) * (1 - hold) + 76 * hold
        S.cam(pos, W(*b), lens, fstop=stop, focus=focus)
    return at
def smooth(t, a, b): return s5((t - a) / (b - a))
def check(n=14):
    """speed and turning speed of the camera, frame by frame; the pieces against each other, the camera and the wall"""
    P = [eye(f / 14) for f in range(-4, 14 * 14 + 5)]; v = [math.dist(a[0], b[0]) for a, b in zip(P, P[1:])]; d = [(Vector(b) - Vector(a)).normalized() for a, b, _ in P]; w = [math.degrees(a.angle(b)) for a, b in zip(d, d[1:])]; ac = [abs(b - a) for a, b in zip(v, v[1:])]
    print('speed max %.4f a frame, change max %.4f; turning max %.2f deg a frame, change max %.3f' % (max(v), max(ac), max(w), max(abs(b - a) for a, b in zip(w, w[1:])))); low = {}
    for f in range(0, 14 * 14, 1):
        t = f / 14; s = path(t, *SHOE)[:2]; b = path(t, *BAG)[:2]; u = strut(t)[:2] if f < 92 else flight(f, (STRIKE_X, -.24))[:2]; e = eye(t)[0][:2]; q = dict(shoe_bag=(s, b), shoe_fruit=(s, u), bag_fruit=(b, u), cam_shoe=(e, s), cam_bag=(e, b), cam_fruit=(e, u))
        for n_, (a, c) in q.items():
            if t < 8.6: low[n_] = min(low.get(n_, (9, 0)), (round(math.dist(a, c), 3), round(t, 2)))
    print(low)
