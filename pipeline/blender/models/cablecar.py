"""Singapore Cable Car, Sentosa Line: cabins, tower, station, rope.
What makes it that cable car (refs/claude/cablecar/a03, a09, a06; refs/web/cablecar 01, 04, 05):
 1. barrel-shaped 8-seat cabin, widest at mid height, narrower at roof and floor
 2. thick coloured arched frame around each end window (blue one, yellow one), a printed band of flowers across it, black oval bumpers at the corners
 3. big see-through windows on all four sides, black-framed double doors, two benches facing each other
 4. grey steel C-shaped hanger that bows OUTWARD, ending in a detachable grip with little wheels on a twisted wire rope
 5. tower: one tapered steel tube, T cross-head, V frames with a top beam, curved trains of sheaves, catwalks with railings, ladder. The harbour tower is the concrete shaft with the red band and green steel
 6. station: cabins swing around a big bullwheel under blue tyre rails; blue and white striped wall, queue belts, swooping white roof
Everything travels along +x at heading 0. A cabin's origin is the point where the rope passes through its grip."""
from south_parts import *
import os
G = .66                    # distance between the two ropes
RS = 1.02                  # rope height inside the station (platform top is at .16)
A, B, H, Z0 = .210, .195, .45, -.795     # cabin half length, half width, body height, z of its floor edge
NAMES = dict(blue=('#3A8CC4', '#CFE6F2', 'coral'), yellow=('#E8AE36', '#FFF3D0', 'teal'), red=('#CB4238', '#FBE3DC', 'butter'))

# ---------- the cabin skin: s runs once around the plan (0 = +x end, .25 = +y door side), v from floor to roof, h = distance outside the skin
_N = 4.4
def _table():
    P = []; n = 2400
    for i in range(n + 1): a = i / n * TAU; c, q = math.cos(a), math.sin(a); P.append((A * math.copysign(abs(c) ** (2 / _N), c), B * math.copysign(abs(q) ** (2 / _N), q)))
    S = [0]
    for p, q in zip(P, P[1:]): S.append(S[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    return P, S
_P, _S = _table(); PER = _S[-1]
def plan(s):
    import bisect
    d = (s % 1) * PER; i = min(max(bisect.bisect_right(_S, d) - 1, 0), len(_P) - 2); t = (d - _S[i]) / max(1e-9, _S[i + 1] - _S[i]); a, b = _P[i], _P[i + 1]; return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
def girth(v): t = (v - .46) / (.54 if v > .46 else .46); return 1 - (.255 if v > .46 else .275) * abs(t) ** 2.1
def raw(s, v): x, y = plan(s); k = girth(v); return Vector((x * k, y * k, Z0 + v * H))
def skin(s, v, h=0.):
    p = raw(s, v); e = .004
    if not h: return p
    n = (raw(s + e, v) - raw(s - e, v)).cross(raw(s, v + e) - raw(s, v - e)).normalized(); return p + n * h
def normal(s, v): return (skin(s, v, 1.) - raw(s, v)).normalized()
def patch(s0, s1, v0, v1, m, h=0., thick=0., ns=28, nv=24, name='patch'):
    def grid(k): return [[skin(s0 + (s1 - s0) * i / ns, v0 + (v1 - v0) * j / nv, k) for i in range(ns + 1)] for j in range(nv + 1)]
    if not thick: return loft(grid(h), m, False, False, name)
    a, b = grid(h), grid(h + thick); R = [p + list(reversed(q)) for p, q in zip(a, b)]; o = loft(R, m, True, True, name); rounded(o, min(.003, thick * .45), 2, 50); return o
def band(path, w, h0, h1, m, closed=False, r=None, name='band'):
    """rounded strip lying on the skin; path = [(s, v)]"""
    P = [skin(s, v) for s, v in path]; n = len(P); sec = rrect(w, h1 - h0, r or min(w, h1 - h0) * .42, 4); R = []
    for i, (s, v) in enumerate(path):
        a = P[(i - 1) % n] if closed or i else P[i]; b = P[(i + 1) % n] if closed or i < n - 1 else P[i]; t = (b - a).normalized(); N = normal(s, v); q = t.cross(N).normalized(); R.append([P[i] + q * x + N * (y + (h0 + h1) / 2) for x, y in sec])
    if closed: R.append(R[0])
    o = loft(R, m, True, not closed, name, 50); return weld(o) if closed else o
def loop(s0, s1, v0, v1, r=.05, step=.011):
    """rounded window outline on the skin, as (s, v)"""
    w, h = (s1 - s0) * PER, (v1 - v0) * H; P = resample([(x, y, 0) for x, y in rrect(w, h, r, 10)], step, True); return [((s0 + s1) / 2 + p.x / PER, (v0 + v1) / 2 + p.y / H) for p in P]
def line(s0, v0, s1, v1, n=20): return [(s0 + (s1 - s0) * i / n, v0 + (v1 - v0) * i / n) for i in range(n + 1)]
def flower(s, v, r, m, mc, seed=0):
    N = normal(s, v); p = skin(s, v, .0085); u = Vector((0, 0, 1)); u = (u - N * u.dot(N)).normalized(); q = u.cross(N); L = []
    for k in range(5):
        a = k / 5 * TAU + seed; d = q * math.cos(a) + u * math.sin(a); o = blob(1, m, sub=1, rough=0, name='petal'); M = Matrix((d, N.cross(d), N)).transposed().to_4x4() @ Matrix.Diagonal((r * .52, r * .36, .0016, 1)); M.translation = p + d * r * .55; o.matrix_world = M; L.append(o)
    o = blob(1, mc, sub=1, rough=0, name='petal'); M = Matrix((q, u, N)).transposed().to_4x4() @ Matrix.Diagonal((r * .22, r * .22, .0024, 1)); M.translation = p; o.matrix_world = M; return L + [o]

def _body(color):
    c, pale, seat = NAMES[color]; body = paint(c, rough=.30, coat=.6, coat_rough=.08); light = paint(pale, rough=.36, coat=.5); dark = paint('#23272E', rough=.36, coat=.4); white = paint('white', rough=.34, coat=.5); st = steel(); st2 = steel('#7C848C', rough=.42); rb = rubber(); gl = pane(k=1.7); cu = cloth(seat); L = []
    for e in (0, .5):       # the two end faces: window, thick coloured frame, printed band, inner rubber seal
        L.append(patch(e - .118, e + .118, .035, .965, gl, .0, ns=40, nv=36, name='glass')); L.append(band(loop(e - .1175, e + .1175, .030, .968, .062), .036, -.008, .013, body, True, .0075)); L.append(band(loop(e - .1025, e + .1025, .080, .918, .048), .007, -.005, .004, rb, True))
        L.append(patch(e - .104, e + .104, .315, .430, light, .001, .0045, nv=8)); L += [band(line(e - .104, v, e + .104, v), .008, .001, .0085, body) for v in (.315, .430)]
        for k, (ds, dv, r) in enumerate([(-.078, .375, .016), (-.046, .372, .011), (-.012, .378, .017), (.024, .368, .011), (.052, .378, .013), (.082, .371, .016)]): L += flower(e + ds, dv, r, body if k % 2 == 0 else white, white if k % 2 == 0 else body, k * .6)
        L.append(band(line(e - .104, .845, e + .104, .845), .007, -.003, .004, rb))         # the tilting vent window at the top
        for sg in (-1, 1):      # oval corner bumpers with a perforated face
            s = e + sg * .1185; N = normal(s, .455); p = skin(s, .455, .012); u = (raw(s, .47) - raw(s, .44)).normalized(); q = u.cross(N); o = blob(1, rb, sub=3, rough=0, name='bumper'); M = Matrix((q, u, N)).transposed().to_4x4() @ Matrix.Diagonal((.0165, .044, .013, 1)); M.translation = p; o.matrix_world = M; L.append(o)
            for i in range(-3, 4): c = math.sqrt(1 - (i * .0105 / .044) ** 2); o = blob(1, rubber('#3B3F46'), sub=1, rough=0, name='ridge'); M = Matrix((q, u, N)).transposed().to_4x4() @ Matrix.Diagonal((.0092 * c, .0018, .0011, 1)); M.translation = p + N * .0120 * c + u * i * .0105; o.matrix_world = M; L.append(o)
    for e in (.25, .75):    # door sides: two leaves with black frames, a mid rail, handles, threshold
        L.append(patch(e - .110, e + .110, .040, .960, gl, .0, ns=40, nv=36, name='glass'))
        for sg in (-1, 1):
            a, b = sorted((e + sg * .0022, e + sg * .1010)); L.append(band(loop(a + .004, b - .004, .055, .935, .030), .0125, -.006, .0085, dark, True)); L.append(band(line(a + .006, .345, b - .006, .345), .011, -.004, .006, dark)); s = e + sg * .017; L.append(band(line(s, .40, s, .56, 10), .006, .008, .016, st)); L += [band(line(s, v, s, v + .012, 2), .006, .000, .012, st) for v in (.41, .54)]
            L.append(band(line(a + .006, .800, b - .006, .800), .006, -.003, .004, dark))
        L.append(band(line(e - .108, .975, e + .108, .975, 30), .020, -.006, .016, st2)); L += [rod(skin(e + d, .975, .013), skin(e + d, .975, .020), .0055, dark, seg=16) for d in (-.07, 0, .07)]      # door drive above the leaves
    # rims, roof, floor pan
    full = lambda v: [(i / 120, v) for i in range(120)]; L.append(band(full(.992), .026, -.012, .012, body, True, .009)); L.append(band(full(.010), .024, -.012, .010, body, True, .009)); ring = lambda k, z: [Vector((x * k, y * k, z)) for x, y in [plan(i / 120) for i in range(120)]]; zt = Z0 + H
    L.append(loft([ring(k, zt + z) for k, z in ((.735, -.012), (.742, .002), (.735, .012), (.715, .019), (.66, .026), (.55, .031), (.38, .034), (.18, .0355), (.02, .036))], white, name='roof', sm=60)); L.append(loft([ring(k, zt - .016 - z) for k, z in ((.72, 0), (.5, -.004), (.02, -.004))], light, name='ceiling'))
    L.append(loft([ring(k, Z0 + z) for k, z in ((.02, -.034), (.60, -.034), (.645, -.031), (.672, -.022), (.69, -.004), (.70, .008), (.60, .010), (.02, .010))], st2, name='pan', sm=50))
    for i in range(9): L.append(box((.016, .245, .003), ((i - 4) * .026, 0, Z0 + .009), rubber('#4A4F57'), r=.001, seg=1, name='tread'))
    for sg in (-1, 1): L.append(box((.215, .030, .011), (0, sg * .152, Z0 - .020), dark, r=.004)); L.append(box((.180, .012, .003), (0, sg * .157, Z0 - .009), st, r=.001, seg=1)); L.append(box((.05, .10, .010), (sg * .10, 0, Z0 - .043), dark, r=.004))
    # inside: two benches face to face, seat backs, grab poles, a light ring
    L.append(tube([(.085 * math.cos(a), .075 * math.sin(a), zt - .013) for a in [i / 40 * TAU for i in range(40)]], .0055, lamp('window_warm', glow_k=1.2, night_glow=64), cyclic=True, seg=12)); L.append(at(cyl(.052, .003, m=mat('cabin-light', '#FFE9C4', rough=.5, glow='#FFC98A', glow_k=.35, night_glow=70), r=.001, seg=48), (0, 0, zt - .0162)))
    L.append(band([(i / 64, .938) for i in range(64)], .008, -.021, -.016, lamp('window_warm', glow_k=.5, night_glow=46), True, .002, 'ledstrip'))      # slim light strip behind the top frame: washes the seats and the inside of the coloured arch
    L.append(tube([(x * .750, y * .750, zt + .0112) for x, y in [plan(i / 96) for i in range(96)]], .0021, lamp('window_warm', glow_k=.35, night_glow=15), cyclic=True, smooth_path=False, seg=6))      # and a hairline between roof and frame, so the cabin keeps its outline at night
    for sg in (-1, 1):
        L.append(box((.060, .225, .070), (sg * .117, 0, Z0 + .010), light, r=.008))
        for j in (-1, 0, 1):
            y = j * .077; c0 = box((.084, .073, .026), (sg * .108, y, Z0 + .078), cu, r=.011, seg=4, name='seat'); b0 = box((.022, .073, .098), (sg * .148, y, Z0 + .096), cu, r=.010, seg=4, rot=(0, sg * .20, 0), name='seat'); L += [c0, b0]
        for k in (-1, 1): L.append(rod((sg * .098, k * .118, Z0 + .010), (sg * .090, k * .110, zt - .012), .0036, st, seg=16)); L.append(tube([(sg * .098, k * .118, Z0 + .175), (sg * .112, k * .118, Z0 + .178), (sg * .152, k * .112, Z0 + .172)], .0034, st, seg=10))
    # roof gear: cross beam under the hanger, brackets with pins, four rubber-capped posts, a small solar panel
    zr = zt + .034
    for sx in (-1, 1):
        L.append(box((.013, .215, .014), (sx * .034, 0, zr - .004), st2, r=.003))
        for sy in (-1, 1):
            x, y = sx * .112, sy * .104; L.append(cyl(.0125, .018, (x, y, zt + .016), st2, r=.003, seg=32)); L.append(cyl(.0105, .017, (x, y, zt + .034), rb, r=.005, seg=32)); yy = sy * .052; L.append(prism([(-.017, 0), (.017, 0), (.011, .046), (-.011, .046)], .007, st, r=.002, seg=2)); L[-1].rotation_euler = (math.pi / 2, 0, math.pi / 2); L[-1].location = (sx * .0185 - .0035, yy, zr + .008); L.append(rod((-.030, yy, zr + .044), (.030, yy, zr + .044), .0055, dark, seg=20))
    L.append(box((.060, .150, .006), (.080, 0, zt + .030), glass('#1F3550', night_glow=0, glow_k=0, glow=None, var=0), r=.002, rot=(0, .05, 0))); L += [box((.0012, .150, .002), (.080 + d, 0, zt + .0355 - d * .05), st, r=0, rot=(0, .05, 0)) for d in (-.015, .0, .015)]; L += [box((.060, .0012, .002), (.080, d, zt + .0355), st, r=0, rot=(0, .05, 0)) for d in (-.05, -.025, 0, .025, .05)]
    # C-shaped hanger, bowing to the outside of the lane (-y)
    zb = zr + .044; P = spline([(0, -.027, -.031), (0, -.058, -.047), (0, -.085, -.082), (0, -.094, -.135), (0, -.088, -.190), (0, -.064, zb + .012), (0, -.022, zb), (0, .03, zb), (0, .085, zb)], 10)
    L.append(sweep(P, rrect(.030, .024, .006), st, up=(1, 0, 0), scale=lambda t: (lerp(.80, 1.12, ss(0, .8, t)), lerp(.86, 1.05, ss(0, .8, t))), name='hanger', sm=45)); L.append(box((.036, .018, .034), (0, .088, zb - .017), dark, r=.004))
    L.append(tube(spline([(.0125, -.040, -.044), (.0140, -.078, -.084), (.0145, -.090, -.135), (.0150, -.084, -.190), (.0155, -.058, zb + .014), (.0155, -.018, zb + .004), (.0155, .03, zb + .004)], 8), .0026, rb, smooth_path=False)); L += [box((.034, .008, .030), (0, y, zb - .015), st2, r=.002) for y in (-.052, .052)]
    return bake(L, f'cabin-{color}')
def _grip():
    st = steel('#C3C8CC', rough=.30); dk = steel('#6F767E', rough=.4); rb = rubber(); yl = paint('mustard'); L = [box((.070, .0180, .037), (0, -.0252, -.027), st, r=.005), box((.050, .0300, .009), (0, -.0045, .0068), st, r=.003), box((.050, .0105, .0145), (0, -.0118, -.0020), st, r=.0022), box((.050, .0050, .0145), (0, .0090, -.0020), st, r=.0018), box((.036, .020, .040), (0, -.0255, -.006), dk, r=.005), rod((-.019, -.0262, -.031), (.019, -.0262, -.031), .0092, dk, seg=28)]      # the jaw closes over the rope from above and leaves its underside free, so it rolls over the sheaves
    pl = lambda q, t, y, m: at(prism(q, t, m, r=.0025, seg=2, name='plate'), (0, y, 0), (math.pi / 2, 0, 0)); cr = [(-.014, -.022), (.014, -.022), (.022, .008), (.052, .020), (.056, .032), (.048, .042), (.0, .036), (-.048, .042), (-.056, .032), (-.052, .020), (-.022, .008)]
    L += [pl(cr, .007, -.031, st), pl([(x * .5, z * .55 + .006) for x, z in cr], .004, -.0375, dk)]
    for sx in (-1, 1): L += _wheel((sx * .042, -.020, .031), .0165, .012, rb, st); L.append(rod((sx * .042, -.040, .031), (sx * .042, -.012, .031), .0042, dk, seg=20))
    L += [tube([(-.022 + .044 * i / 96, -.049 + .0078 * math.cos(i / 96 * TAU * 6), -.008 + .0078 * math.sin(i / 96 * TAU * 6)) for i in range(97)], .0021, yl, smooth_path=False, seg=8), rod((-.030, -.049, -.008), (.030, -.049, -.008), .0040, dk, seg=20)] + [rod((sx * .022, -.049, -.008), (sx * .030, -.049, -.008), .0100, st, seg=24) for sx in (-1, 1)] + [box((.052, .018, .007), (0, -.043, -.026), st, r=.002)]
    L.append(bar((0, -.034, .024), (0, -.062, .052), .012, .009, st, name='lever')); L += _wheel((0, -.066, .056), .0105, .009, yl, st, (0, 0, math.pi / 2)); return bake(L, 'grip')
def _wheel(c, r, w, tyre, hub, rot=(math.pi / 2, 0, 0), seg=40):
    """small roller; its axle points along y unless rot says otherwise"""
    t = lathe([(r * .55, -w / 2), (r * .92, -w / 2), (r, -w * .28), (r, w * .28), (r * .92, w / 2), (r * .55, w / 2)], tyre, seg, name='wheel'); h = lathe([(0, -w * .62), (r * .22, -w * .62), (r * .26, -w * .42), (r * .60, -w * .36), (r * .60, w * .36), (r * .26, w * .42), (r * .22, w * .62), (0, w * .62)], hub, seg - 8, name='wheel'); return [at(t, c, rot if rot[0] else (0, math.pi / 2, 0)), at(h, c, rot if rot[0] else (0, math.pi / 2, 0))]
_C = {}
def cabin(color='blue'):
    """one cabin, colour 'blue' | 'yellow' | 'red'. Returns [body, grip]; the grip is a child of the body, both have their origin on the rope. Meshes are shared between calls"""
    def get(k, f):
        try: me = _C[k]; me.name; return link(bpy.data.objects.new(k, me))
        except (KeyError, ReferenceError): o = f(); _C[k] = o.data; return o
    b = get(f'cabin-{color}', lambda: _body(color)); g = get('cabin-grip', _grip); g.name = f'cabin-{color}-grip'; g.parent = b; return [b, g]
def ride(cab, path, s, sway=0.):
    """put a cabin on a rope path [points] at distance s; the body hangs plumb, only the grip follows the slope. Keyframe-friendly"""
    P = [V3(p) for p in path]; i = 0
    while i < len(P) - 2 and s > (P[i + 1] - P[i]).length: s -= (P[i + 1] - P[i]).length; i += 1
    d = P[i + 1] - P[i]; p = P[i] + d.normalized() * s; h = math.atan2(d.y, d.x); cab[0].location = p; cab[0].rotation_euler = (sway, 0, h); cab[1].rotation_euler = (0, -math.atan2(d.z, math.hypot(d.x, d.y)), 0); return cab


# ---------- rope geometry over a tower: a gentle hump, so cabins roll over the sheaves
HUMP = 1.2; TRAIN = .30           # radius of the hump, half length of the sheave train
def over(x0, y, z, slope_in=None):
    return [(x0 + TRAIN * k / 8, y, z - (TRAIN * k / 8) ** 2 / (2 * HUMP)) for k in range(-8, 9)]
def span(a, b, sag=.06, n=60): a, b = V3(a), V3(b); return [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]

def _sheaves(y, z, sg, L):
    """one train of eight sheaves; the carrying plates sit on the tower side so the hanger arms pass outside"""
    st = steel(); dk = steel('#7C848C', rough=.42); rb = rubber(); r = .034; wheel = bake([lathe([(.010, -.009), (r * .86, -.010), (r * 1.06, -.011), (r * 1.08, -.008), (r, -.003), (r, .003), (r * 1.08, .008), (r * 1.06, .011), (r * .86, .010), (.010, .009)], rb, 48), lathe([(0, -.014), (.008, -.014), (.010, -.0095), (r * .80, -.0085), (r * .80, .0085), (.010, .0095), (.008, .014), (0, .014)], steel('#C3C8CC'), 40)] + [cyl(.0042, .0225, (.017 * math.cos(a), .017 * math.sin(a), -.01125), dk, r=.0005, seg=10) for a in [i / 5 * TAU for i in range(5)]], 'sheave')
    xs = [(i - 3.5) * .080 for i in range(8)]; zz = lambda x: z - x * x / (2 * HUMP) - r - .0065; L += instances(wheel, [Matrix.Translation((x, y, zz(x))) @ Matrix.Rotation(math.pi / 2, 4, 'X') for x in xs]); q = y - sg * .022
    for i in range(0, 8, 2):       # rocker plates carry two sheaves, longer rockers carry two plates
        x0, x1 = xs[i], xs[i + 1]; xm = (x0 + x1) / 2; L += [bar((x0 - .012, q, zz(x0)), (x1 + .012, q, zz(x1)), .006, .024, st, r=.002), rod((xm, q - .010, zz(xm) - .012), (xm, q + .010, zz(xm) - .012), .007, dk, seg=20)] + [rod((x, q - .006, zz(x)), (x, q + .006, zz(x)), .008, dk, seg=20) for x in (x0, x1)]; L.append(box((.030, .006, .034), (xm, q - sg * .006, zz(xm) - .040), st, r=.002))
    for i in (0, 4): xa, xb = (xs[i] + xs[i + 1]) / 2, (xs[i + 2] + xs[i + 3]) / 2; L.append(bar((xa - .012, q - sg * .011, zz(xa) - .040), (xb + .012, q - sg * .011, zz(xb) - .040), .008, .026, st, r=.003)); xm = (xa + xb) / 2; L += [rod((xm, q - .020, zz(xm) - .052), (xm, q + .014, zz(xm) - .052), .010, dk, seg=24), box((.044, .008, .036), (xm, q - sg * .019, zz(xm) - .088), st, r=.003)]
    xa = (xs[1] + xs[2]) / 2; L.append(bar((-abs(xa) - .02, q - sg * .026, zz(xa) - .082), (abs(xa) + .02, q - sg * .026, zz(xa) - .082), .016, .034, st, r=.004)); L.append(box((.060, .030, .060), (0, q - sg * .034, zz(xa) - .112), st, r=.005)); return L
def _grating(x0, x1, y0, y1, z, m, L):
    for y in (y0, y1): L.append(bar((x0, y, z), (x1, y, z), .008, .014, m, r=.002))
    n = max(2, round((x1 - x0) / .016)); L += [box((.0045, abs(y1 - y0), .005), (x0 + (x1 - x0) * i / n, (y0 + y1) / 2, z), m, r=0, name='slat') for i in range(n + 1)]
    return L
def tower(h=1.7, kind='steel'):
    """rope tower, returns one object with its origin on the ground between the lanes. kind 'steel' = Sentosa Line tube; 'harbour' = concrete shaft with the red band. Ropes run along x at y = +-G/2, top of the hump at z = h - .19"""
    z = h - .19; st = steel('#A9B0B6', rough=.42); dk = steel('#7C848C', rough=.42); cc = clay('concrete'); L = []; zc = z - .155; green = paint('#3F7F6A', rough=.4)
    frame = st if kind == 'steel' else green
    if kind == 'steel':
        L += [cyl(.170, .045, (0, 0, 0), cc, r=.014, seg=96), cyl(.128, .040, (0, 0, .040), cc, r=.012, seg=96)]; rr = lambda q: lerp(.074, .052, (q - .08) / (zc - .08)); L.append(lathe([(0, .078), (.100, .078), (.102, .081), (.102, .090), (.100, .093), (rr(.093), .095)] + [(rr(q), q) for q in [.12 + (zc - .14) * i / 12 for i in range(13)]] + [(0, zc)], st, 96, name='mast'))
        for i in range(12): a = i / 12 * TAU; L.append(cyl(.0075, .012, (.088 * math.cos(a), .088 * math.sin(a), .092), dk, r=.002, seg=6)); L.append(bar((rr(.1) * math.cos(a + .26), rr(.1) * math.sin(a + .26), .115), (.098 * math.cos(a + .26), .098 * math.sin(a + .26), .092), .006, .012, st))
        for q in (.55, 1.02):
            L.append(lathe([(rr(q) - .004, q - .012), (rr(q) + .012, q - .012), (rr(q) + .014, q - .010), (rr(q) + .014, q + .010), (rr(q) + .012, q + .012), (rr(q) - .004, q + .012)], st, 96)); L += [cyl(.0034, .032, ((rr(q) + .008) * math.cos(a), (rr(q) + .008) * math.sin(a), q - .016), dk, r=.001, seg=6) for a in [i / 20 * TAU for i in range(20)]]
        lx = -.098; wide = .020
        for y in (-wide, wide): L.append(rod((lx, y, .10), (lx, y, z - .06), .0034, dk, seg=14))
        n = int((z - .20) / .030); L += [rod((lx, -wide, .13 + .030 * i), (lx, wide, .13 + .030 * i), .0022, dk, seg=8) for i in range(n)]; L += [bar((-rr(q) + .004, y, q), (lx, y, q), .005, .005, dk) for q in (.20, .48, .76, 1.04, 1.30) for y in (-wide, wide)]
        for q in [.36 + .085 * i for i in range(int((zc - .45) / .085))]: L.append(tube([(lx - .040 * math.sin(a), .032 * math.cos(a), q) for a in [i / 14 * math.pi for i in range(15)]], .0022, dk, smooth_path=False, seg=6))
        for a in (-.9, 0, .9): L.append(rod((lx - .040 * math.cos(a), .032 * math.sin(a), .36), (lx - .040 * math.cos(a), .032 * math.sin(a), zc - .12), .0018, dk, seg=8))
        L += [box((.050, .040, .070), (rr(.2) + .018, 0, .16), paint('stone'), r=.006), box((.004, .030, .056), (rr(.2) + .044, 0, .167), paint('white'), r=.001), box((.008, .006, .012), (rr(.2) + .046, -.008, .19), dk, r=.001)]
    else:       # the famous one in the harbour: fat concrete, red band, green funnel
        q0 = h * .60; R0 = .150; L += [cyl(R0 + .06, .05, (0, 0, 0), cc, r=.016, seg=96), lathe([(0, .04), (R0, .04), (R0 * .965, q0), (0, q0)], cc, 96, name='mast'), lathe([(R0 * .97 - .01, q0 - .075), (R0 * .97 + .006, q0 - .075), (R0 * .97 + .009, q0 - .07), (R0 * .97 + .009, q0 + .004), (R0 * .97 + .004, q0 + .010), (0, q0 + .010)], paint('coral'), 96, name='collar')]
        for i in range(1, 7): qz = .04 + (q0 - .115) * i / 7; L.append(lathe([(R0 * .97, qz - .003), (R0 * 1.001, qz - .001), (R0 * 1.001, qz + .001), (R0 * .97, qz + .003)], clay('stone'), 96, name='joint'))
        L.append(rod((0, -R0 * .9, q0 - .15), (0, -R0 - .004, q0 - .15), .026, glass(), seg=40)); L.append(at(lathe([(.024, 0), (.034, 0), (.034, .010), (.024, .010)], cc, 48), (0, -R0 - .006, q0 - .15), (math.pi / 2, 0, 0)))
        k0, k1 = .080, .050; C = lambda k, sx, sy: Vector((sx * lerp(k0, k1, k), sy * lerp(k0, k1, k), lerp(q0 + .008, zc, k)))
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)): L += [rod(C(0, sx, sy), C(1, sx, sy), .0095, frame, seg=20), box((.040, .040, .008), (sx * k0, sy * k0, q0 + .008), dk, r=.002)]
        for i in range(4):
            a, b = i / 4, (i + 1) / 4; Q = ((1, 1), (-1, 1), (-1, -1), (1, -1))
            for j in range(4): u, v = Q[j], Q[(j + 1) % 4]; L += [rod(C(a, *u), C(b, *v), .0050, frame, seg=12), rod(C(a, *v), C(b, *u), .0050, frame, seg=12), rod(C(b, *u), C(b, *v), .0060, frame, seg=12)]
    # T cross-head: a deep box beam that tapers to the ends
    sec = rrect(.084, .080, .010); ys = [-.300 + .600 * i / 24 for i in range(25)]; L.append(sweep([(0, y, zc + .034) for y in ys], sec, frame, scale=lambda t: (1 - .22 * abs(2 * t - 1), 1.10 - .48 * abs(2 * t - 1) ** 1.3), name='crosshead')); L += [cyl(.066, .020, (0, 0, zc - .030), frame, r=.006, seg=64), box((.092, .010, .090), (0, -.10, zc - .010), frame, r=.003), box((.092, .010, .090), (0, .10, zc - .010), frame, r=.003)]
    for sg in (-1, 1):
        y = sg * G / 2; _sheaves(y, z, sg, L); yi, yo = sg * .150, sg * .262; zf = z - .108; _grating(-.33, .33, yi, yo, zf, dk, L); L += [bar((x, sg * .03, zc + .055), (x, yo, zf - .008), .010, .014, frame) for x in (-.03, .03)]; L += [bar((sx * .30, yo, zf - .010), (0, sg * .20, zc + .010), .008, .010, frame) for sx in (-1, 1)]
        L += railing([(-.33, yo, zf + .012), (-.33, yi, zf + .012), (.33, yi, zf + .012), (.33, yo, zf + .012)], .092, dk, .083, .0030, 2)
        # V frame that carries the lifting beam
        for sx in (-1, 1): L += [bar((sx * .030, sg * .165, zc + .05), (sx * .018, sg * .095, h - .035), .013, .013, frame), bar((sx * .030, sg * .165, zc + .05), (sx * .018, sg * .300, h - .035), .013, .013, frame)]
        L.append(bar((-.030, sg * .165, zc + .15), (.030, sg * .165, zc + .15), .008, .008, frame)); L += [box((.050, .070, .008), (0, sg * .20, h - .040), frame, r=.002)]
        for yy in (.30, .395): L += [box((.034, .012, .040), (0, sg * yy, h - .050), frame, r=.003), rod((0, sg * yy, h - .006), (0, sg * yy, h + .022), .0046, dk, seg=14)]
        L += [box((.034, .022, .020), (.020, sg * .232, h + .004), rubber(), r=.004), box((.003, .017, .014), (.038, sg * .232, h + .007), lamp('window_warm'), r=.001), box((.014, .010, .012), (.008, sg * .232, h - .007), dk, r=.002)]      # flood lights
    L.append(bar((0, -.405, h - .022), (0, .405, h - .022), .026, .032, frame, r=.004)); hb = h - .006; L += [rod((0, 0, hb - .012), (0, 0, h + .045), .0036, dk, seg=20), blob(.0105, lamp('red', night_glow=14), sub=3, rough=0, loc=(0, 0, h + .052)), cyl(.0068, .004, (0, 0, h + .040), dk, r=.0012, seg=28), rod((0, -.05, hb - .012), (0, -.05, h + .058), .0026, dk, seg=16)]
    for y, k in ((0, 1.), (-.05, .85)): L += [cyl(.0118 * k, .0045, (0, y, hb - .001), frame, r=.0014, seg=32), cyl(.0066 * k, .0075, (0, y, hb + .002), dk, r=.0018, seg=28)] + [cyl(.0015, .0022, (.0088 * k * math.cos(a), y + .0088 * k * math.sin(a), hb + .003), dk, r=.0004, seg=6) for a in [q / 4 * TAU + .785 for q in range(4)]]
    for i in range(3): a = i / 3 * TAU; L += [rod((0, -.05, h + .058), (.020 * math.cos(a), -.05 + .020 * math.sin(a), h + .058), .0015, dk, seg=8), blob(.0052, dk, sub=2, rough=0, loc=(.021 * math.cos(a), -.05 + .021 * math.sin(a), h + .058))]
    for sg in (-1, 1):       # two lamps under the lifting beam light the sheaves and the walkways
        L += [bar((-.105, sg * .392, h - .0405), (.105, sg * .392, h - .0405), .008, .007, dk, r=.0012, seg=1)]       # a yoke under each beam end with two spots that look back at the outer faces of the wheels
        for sx in (-1, 1):
            c = Vector((sx * .098, sg * .392, h - .056)); ax = (c - Vector((sx * .165, sg * (G / 2 + .012), z - .030))).normalized(); rt = ax.to_track_quat('Z', 'Y').to_euler(); L += [bar((c.x, c.y, h - .042), c + ax * .010, .006, .005, dk, r=.001, seg=1), at(lathe([(0, .016), (.0060, .016), (.0088, .012), (.0100, .001), (.0100, -.002), (.0086, -.002), (.0084, .0006), (0, .0006)], dk, 24, name='spot'), c, rt), at(cyl(.0080, .0012, m=lamp('window_warm', glow_k=.25, night_glow=900), r=.0003, seg=20), c - ax * .0002, rt)]
        p = Vector((0, sg * .262, h - .050)); L += [rod(p, p + Vector((0, 0, .022)), .0030, dk, seg=14), lathe([(0, .004), (.0060, .004), (.0125, -.008), (.0130, -.011), (.0112, -.011), (.0105, -.0085), (0, -.0085)], dk, 28, p), cyl(.0102, .0016, p - Vector((0, 0, .0101)), lamp('window_warm', glow_k=.25, night_glow=1100), r=.0004, seg=24)]
    rm = .056 if kind == 'steel' else .150; zl = zc - .062 if kind == 'steel' else h * .60 - .100
    for a in [math.pi / 2, -math.pi / 2, math.pi] if kind == 'harbour' else [math.pi / 2, -math.pi / 2]:       # wall washers, looking down along the shaft
        d = Vector((math.cos(a), math.sin(a), 0)); p = d * (rm + .034) + Vector((0, 0, zl)); ax = (d * .40 + Vector((0, 0, 1))).normalized(); rt = ax.to_track_quat('Z', 'Y').to_euler(); L += [bar(d * (rm - .008) + Vector((0, 0, zl + .020)), p + ax * .016, .007, .007, dk, r=.0015), at(lathe([(0, .026), (.0075, .026), (.0110, .021), (.0125, .002), (.0125, -.002), (.0108, -.002), (.0105, .001), (0, .001)], dk, 28, name='washer'), p, rt), at(cyl(.0100, .0015, m=lamp('window_warm', glow_k=.25, night_glow=760), r=.0004, seg=32), p - ax * .0002, rt)]
    return bake(L, f'cablecar-tower-{kind}')

# ---------- station. Ropes leave toward +x; the bullwheel and the round glass end are at -x; stairs come up on the -y side
WX, SR, SW, FX = -.30, .78, .78, .80        # bullwheel centre, radius of the round end, half width, front edge
def _u(r, x1=FX, n=36, x0=WX): return [(x1, -r)] + [(lerp(x1, x0, i / 12), -r) for i in range(1, 12)] + [(x0 + r * math.cos(a), r * math.sin(a)) for a in [-math.pi / 2 - math.pi * i / n for i in range(n + 1)]] + [(lerp(x0, x1, i / 12), r) for i in range(1, 13)]      # U-shaped line around the wheel, from -y lane to +y lane
def roof_z(x, y): d = abs(y) / .88 if x > WX else math.hypot(x - WX, y) / .88; return 1.265 + .27 * ss(-1.1, 1.15, x) ** 1.15 - .190 * d ** 2.4
def _roof(L):
    """metal roof in bays: warm off-white sheets a shade apart, tall standing seams, laps, gutter with downpipes, hatches and cowls"""
    tints = [mat(f'membrane-{i}', c, rough=.44, coat=.22, coat_rough=.22, sss=0, ao=.5, ao_dist=.05) for i, c in enumerate(('#DAD1C1', '#D0C6B5', '#E3DBCD'))]; under = timber('#C99A66', var=.12); steelw = paint('white', rough=.36); zinc = paint('#C6BFB2', rough=.40, coat=.3); dk = paint('#5B6068', rough=.45); R = .88; X1 = 1.00; NK = 16; base = _u(1., X1, 60)
    def pt(i, k): bx, by = base[i]; ax = (WX, 0) if bx <= WX else (bx, 0); x = ax[0] + (bx - ax[0]) * R * k; y = by * R * k; x += .035 * math.cos(y / R * math.pi / 2) * ss(.55, X1, bx) * 1.6; return Vector((x, y, roof_z(x, y)))
    n = len(base); V = [pt(i, k / NK) for i in range(n) for k in range(NK + 1)]; F = []; bay = []; W = NK + 1; sky = lambda i, k: k < 4 and WX - .001 < min(base[i][0], base[i + 1][0]) and max(base[i][0], base[i + 1][0]) < .76
    gl = []; pick = [i for i in range(n) if i % 3 == 1 or base[i][0] > WX]; rnd = random.Random(8); tone = [0]
    while len(tone) < len(pick) + 2: tone.append(rnd.choice([q for q in (0, 1, 2) if q != tone[-1]]))
    for i in range(n - 1):
        for k in range(NK): f = (i * W + k, (i + 1) * W + k, (i + 1) * W + k + 1, i * W + k + 1); (gl if sky(i, k) else F).append(f); sky(i, k) or bay.append(tone[sum(q <= i for q in pick)])
    o = mesh('roof', V, F, tints[0], 0); [o.data.materials.append(q) for q in (under, tints[1], under, tints[2], under)]; assert len(o.data.polygons) == len(bay)
    for p, q in zip(o.data.polygons, bay): p.material_index = q * 2
    weld(o); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .026; so.offset = -1; so.material_offset = 1; so.material_offset_rim = 0; so.use_even_offset = True; b = o.modifiers.new('b', 'BEVEL'); b.width = .006; b.segments = 3; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50); weighted(o); up = sum(p.normal.z for p in o.data.polygons)
    if up < 0: o.data.flip_normals()
    for p in o.data.polygons: p.use_smooth = True
    L.append(o); g = mesh('skylight', V, gl, pane(k=1.5), 60); weld(g); L.append(g); lift = lambda h: Vector((0, 0, h))
    rim = [pt(i, 1.) for i in range(n)] + [pt(n - 1, k / NK) for k in range(NK - 1, 0, -1)] + [pt(0, k / NK) for k in range(0, NK)]; L.append(sweep([p + lift(-.012) for p in resample(rim, .026, True)], rrect(.022, .042, .009), steelw, closed=True, name='fascia'))
    for q, i in enumerate(pick):     # standing seams: tall enough to throw a shadow, folded over at the top
        k0 = .25 if WX - .001 < base[i][0] < .76 else .108 if base[i][0] <= WX else .042; P = [pt(i, lerp(k0, .990, j / 16)) for j in range(17)]; L.append(sweep([p + lift(.007) for p in P], rrect(.0075, .026, .0022, 2), tints[1], name='seam')); L.append(sweep([p + lift(.0205) for p in P], rrect(.0125, .0055, .0024, 2), tints[2], name='seam'))
        if i + 1 < n and q + 1 < len(pick):
            for k in ((.50, .80) if q % 2 else (.64, .92)): L.append(sweep([pt(j, k) + lift(.0012) for j in range(i, pick[q + 1] + 1)], rrect(.011, .0050, .002, 2), tints[tone[q + 1]], name='lap'))
    xx = [q for q in range(n) if WX - .001 < base[q][0] < .77]; half = xx[:len(xx) // 2]
    for i in xx: L.append(sweep([pt(i, 4 / NK * j / 6) + lift(.002) for j in range(7)], rrect(.008, .016, .003, 2), steelw))
    for sg_i in (half, xx[len(xx) // 2:]):
        for k in (0, 4): L.append(sweep([pt(i, k / NK) + lift(.005) for i in sg_i], rrect(.016, .030, .004, 2), steelw))
    rd = [Vector((x, 0, roof_z(x, 0) + .011)) for x in [lerp(.684, 1.052, k / 12) for k in range(13)]]; L.append(sweep(rd, rrect(.086, .030, .009, 3), tints[2], name='ridge')); zc = roof_z(WX, 0); L += [at(lathe([(0, -.012), (.120, -.012), (.127, -.004), (.127, .008), (.118, .016), (.092, .024), (.090, .040), (.097, .044), (.097, .050), (.088, .056), (.050, .068), (.012, .073), (0, .073)], steelw, 96), (WX - .012, 0, zc), (0, -.05, 0)), at(lathe([(.080, .022), (.0915, .022), (.0915, .040), (.080, .040)], glass(night_glow=3), 96), (WX - .012, 0, zc), (0, -.05, 0))]      # vent cap where the seams meet
    # half-round gutter along both eaves and round the back, stopped at the front corners
    gut = []; out_ = [Vector((base[i][0], base[i][1], 0)) - Vector((WX if base[i][0] <= WX else base[i][0], 0, 0)) for i in range(n)]
    for i in range(n): d = out_[i].normalized(); p = pt(i, 1.); gut.append(p + d * .0245 + lift(-.020))
    arc_ = [k / 12 * math.pi for k in range(13)]; sec = [(.0150, .006)] + [(.0150 * math.cos(a), -.0150 * math.sin(a)) for a in arc_] + [(-.0150, .006), (-.0118, .006)] + [(-.0118 * math.cos(a), -.0118 * math.sin(a)) for a in arc_] + [(.0118, .006)]
    gp = resample(gut, .03); L.append(sweep(gp, sec, zinc, name='gutter', sm=50)); L += [tube([p + (Vector((p.x - max(WX, p.x), p.y, 0)).normalized()) * d + lift(.006) for p in gp], .0026, zinc, smooth_path=False, seg=8, name='bead') for d in (.0150,)]
    for p in (gp[0], gp[-1]): L.append(at(prism([(.0150 * math.cos(a), -.0150 * math.sin(a)) for a in reversed(arc_)] + [(-.0150, .0065), (.0150, .0065)][::-1], .003, zinc, r=.0008, seg=1), (p.x - .0015, p.y, p.z), (math.pi / 2, 0, math.pi / 2)))
    for p in gp[1::4]: d = Vector((p.x - max(WX, p.x), p.y, 0)).normalized(); L.append(bar(p + d * .0165 + lift(.0065), p - d * .020 + lift(.0065), .006, .0022, zinc, r=.0006, seg=1))
    near = lambda q: min(gp, key=lambda p: (p.x - q[0]) ** 2 + (p.y - q[1]) ** 2)
    def pipe(p, q, foot, wall):       # outlet, swan neck, pipe beside its post, clips, shoe
        q = V3((*q, 0)); L.append(cyl(.0145, .018, p - lift(.034), zinc, r=.003, seg=32)); zq = p.z - .20; L.append(tube(spline([p - lift(.030), p - lift(.062), p.lerp(Vector((q.x, q.y, p.z)), .5) - lift(.125), Vector((q.x, q.y, zq)), Vector((q.x, q.y, zq - .05))], 8), .0090, zinc, smooth_path=False, seg=20, name='pipe')); L.append(rod((q.x, q.y, foot), (q.x, q.y, zq - .04), .0090, zinc, seg=28)); L.append(cyl(.0112, .016, (q.x, q.y, zq - .058), zinc, r=.002, seg=28)); L.append(cyl(.0150, .012, (q.x, q.y, foot - .002), zinc, r=.003, seg=32))
        for zz in (foot + .12, foot + .33): L.extend([cyl(.0112, .008, (q.x, q.y, zz), dk, r=.0015, seg=28), bar((q.x, q.y, zz + .004), (wall[0], wall[1], zz + .004), .006, .006, dk, r=.001)])
    for sg in (-1, 1):
        for x, dx in ((.20, .044), (.72, -.044)): pipe(near((x + dx, sg * .90)), (x + dx, sg * .704), .160, (x, sg * .700))
        a = math.radians(180 - sg * 52); c, q = math.cos(a), math.sin(a); pipe(near((WX + .9 * c, .9 * q)), (WX + .762 * c, .762 * q), .152, (WX + .725 * c, .725 * q))
    # things bolted to the sheets: three cowls round the back, a hatch on each side, a cable tray for the lamps
    def seat(x, y, h=.0): e = .01; nn = Vector((roof_z(x - e, y) - roof_z(x + e, y), roof_z(x, y - e) - roof_z(x, y + e), 2 * e)).normalized(); u = Vector((1, 0, 0)); u = (u - nn * u.dot(nn)).normalized(); M = Matrix((u, nn.cross(u), nn)).transposed().to_4x4(); M.translation = Vector((x, y, roof_z(x, y))) + nn * h; return M
    def fit(objs, M):
        bpy.context.view_layer.update()
        for o in objs: o.matrix_world = M @ o.matrix_world
        L.extend(objs)
    for m in (5, 9, 13): a = math.radians(-97.5 - 9 * m); x, y = WX + .53 * math.cos(a), .53 * math.sin(a); fit([lathe([(0, -.010), (.034, -.010), (.036, -.004), (.034, .004), (.022, .010), (.0205, .034), (0, .034)], zinc, 48), lathe([(0, .030), (.031, .030), (.0345, .033), (.0335, .038), (.022, .047), (.006, .051), (0, .051)], steelw, 48)] + [rod((.0265 * math.cos(b), .0265 * math.sin(b), .006), (.0265 * math.cos(b), .0265 * math.sin(b), .034), .0014, dk, seg=8) for b in [k / 6 * TAU for k in range(6)]], seat(x, y))
    for x, y in ((.296, -.50), (.079, .52), (.621, .46)): fit([box((.084, .100, .022), (0, 0, -.006), zinc, r=.004), box((.078, .094, .012), (0, 0, .015), steelw, r=.005, seg=4), box((.060, .076, .003), (0, 0, .0262), tints[1], r=.0014), tube([(-.014, -.040, .026), (-.012, -.040, .034), (.012, -.040, .034), (.014, -.040, .026)], .0020, dk, seg=10)] + [box((.014, .010, .008), (s * .024, .048, .016), dk, r=.002) for s in (-1, 1)], seat(x, y))
    # laminated ribs and tree columns
    for x in (-.30, .20, .72):
        A0 = [Vector((x, y, roof_z(x, y) - .046)) for y in [-.80 + 1.60 * i / 30 for i in range(31)]]; L.append(sweep(A0, rrect(.030, .040, .006), under, up=(1, 0, 0), name='rib'))
        for sg in (-1, 1):
            f = (x, sg * .700, .16); t = Vector((x, sg * .655, .74)); L += [cyl(.040, .020, f, steel('#7C848C'), r=.006, seg=48), rod(f, t, .0225, steelw, seg=40, top=.0175)]
            for y2, x2 in ((sg * .46, x), (sg * .775, x), (sg * .63, x - .15), (sg * .63, x + .15)): L.append(rod(t - Vector((0, 0, .015)), (x2, y2, roof_z(x2, y2) - .040), .0115, steelw, seg=24, top=.0085))
    return L
def _machinery(L):
    blue = paint('#3E6FA8', rough=.36, coat=.4); st = steel(); dk = steel('#6F767E', rough=.4); yl = paint('mustard'); rb = rubber(); g = G / 2
    L.append(lathe([(g - .050, RS - .016), (g - .018, RS - .024), (g - .004, RS - .022), (g - .0025, RS - .015), (g - .0025, RS - .0075), (g - .0135, RS - .0066), (g - .0140, RS + .010), (g - .018, RS + .018), (g - .050, RS + .016)], yl, 128, (WX, 0, 0), 'bullwheel')); L += [cyl(.060, .062, (WX, 0, RS - .031), dk, r=.008), cyl(.026, 1.0, (WX, 0, .20), st, r=.004), cyl(.085, .05, (WX, 0, .16), clay('concrete'), r=.012)]
    for i in range(8): a = i / 8 * TAU + .2; L.append(bar((WX + .05 * math.cos(a), .05 * math.sin(a), RS), (WX + (g - .045) * math.cos(a), (g - .045) * math.sin(a), RS), .022, .016, yl, r=.004))
    L += [box((.17, .12, .075), (WX + .02, 0, RS + .062), blue, r=.012), cyl(.040, .085, (WX - .08, 0, RS + .060), dk, r=.008), rod((WX + .10, 0, RS + .10), (WX + .25, 0, RS + .10), .040, st, seg=48, r=.01)] + [rod((WX + .125 + .017 * i, 0, RS + .10), (WX + .133 + .017 * i, 0, RS + .10), .0435, blue, seg=48, r=.002) for i in range(6)]
    # two blue guide rails and the row of little tyres that push the cabins round
    for r, zz in ((g - .060, RS + .090), (g + .072, RS + .090)): L.append(sweep([(x, y, zz) for x, y in _u(r, .82)], rrect(.014, .026, .003, 2), blue, name='rail'))
    tyre = bake(_wheel((0, 0, 0), .030, .013, rb, st, seg=28), 'tyre'); U = [Vector((x, y, 0)) for x, y in _u(g, .80)]; Q = resample(U, .072); M = []
    for i, p in enumerate(Q): a = Q[max(0, i - 1)]; b = Q[min(len(Q) - 1, i + 1)]; h = math.atan2(b.y - a.y, b.x - a.x); q = Matrix.Translation((p.x, p.y, RS + .098)) @ Matrix.Rotation(h, 4, 'Z'); M.append(q)
    L += instances(tyre, M); L.append(sweep([(p.x, p.y, RS + .140) for p in resample(U, .02)], rrect(.026, .012, .003, 2), blue, name='rail'))
    for i in range(0, len(M), 3):
        q = M[i]; c = q @ Vector((0, 0, .050)); L += [bar(q @ Vector((0, y, -.004)), q @ Vector((0, y, .052)), .012, .012, blue) for y in (.072, -.060)] + [bar(q @ Vector((0, .080, .052)), q @ Vector((0, -.068, .052)), .012, .014, blue)]; top = c.copy(); top.z = roof_z(c.x, c.y) - .035; L.append(rod(c, top, .0052, blue, seg=12))
    return L
def _planter(x, y, w, d, z, L, seed=0):
    rnd = random.Random(seed); L += [box((w, d, .060), (x, y, z), paint('white', rough=.5), r=.010, seg=4), box((w - .022, d - .022, .006), (x, y, z + .056), clay('wood_dark'), r=.002)]
    m1, m2, fl = leafy('leaf'), leafy('leaf_lime'), [mat('petal-m', 'magenta', rough=.5, sss=.3), mat('petal-w', 'white', rough=.5, sss=.3)][seed % 2]
    for i in range(int(w * d * 5200)):
        a, e = rnd.uniform(0, TAU), rnd.uniform(.5, 1.35); px, py = x + rnd.uniform(-.5, .5) * (w - .04), y + rnd.uniform(-.5, .5) * (d - .035); l = rnd.uniform(.030, .052); P = []
        for k in range(5): t = k / 4; ww = .0085 * math.sin(math.pi * (t * .86 + .10)); u = Vector((math.cos(a) * math.cos(e - t * .9), math.sin(a) * math.cos(e - t * .9), math.sin(e - t * .9))) * l * t; s = Vector((-math.sin(a), math.cos(a), 0)) * ww; c = Vector((px, py, z + .058)) + u; P.append([c - s + Vector((0, 0, ww * .4)), c, c + s + Vector((0, 0, ww * .4))])
        L.append(loft(P, m1 if i % 3 else m2, False, False, 'leaf', 80))
        if i % 9 == 0: L.append(blob(.0085, fl, sub=2, rough=.1, loc=(px, py, z + .058 + l * .95)))
    return L
def station():
    """returns [building, glass-and-roof] with the origin on the ground at the middle of the plan; ropes at y = +-G/2, z = RS, leaving toward +x"""
    L = []; stone = clay('stone'); cc = clay('concrete'); white = paint('white', rough=.36); blue = paint('#3A8CC4', rough=.40); st = steel(); dk = steel('#6F767E', rough=.4); yl = paint('mustard', rough=.5); O = lambda d: [(FX + d, -SW - d)] + [(FX + d, SW + d)] + [(WX + (SR + d) * math.cos(a), (SR + d) * math.sin(a)) for a in [math.pi / 2 + math.pi * i / 60 for i in range(61)]]
    L += [prism(O(.045), .030, cc, r=.010), prism(O(.0), .150, stone, r=.012, seg=4), prism(O(-.022), .158, cc, r=.003)]
    rnd = random.Random(3); tl = [clay('#D8D0C3', var=.05), clay('#CFC6B7', var=.05)]; T = .098
    def inside(x, y, d=.03): return (WX < x < FX - d and abs(y) < SW - d) or (x <= WX and math.hypot(x - WX, y) < SR - d)
    lane = lambda x, y: abs((math.hypot(x - WX, y) if x < WX else abs(y)) - G / 2) < .245
    base = box((T - .005, T - .005, .008), (0, 0, 0), tl[0], r=.0018, seg=1, name='tile'); b2 = box((T - .005, T - .005, .008), (0, 0, 0), tl[1], r=.0018, seg=1, name='tile')
    for i in range(-12, 9):
        for j in range(-8, 9):
            x, y = i * T + .03, j * T
            if all(inside(x + a * T / 2, y + b * T / 2) for a in (-1, 1) for b in (-1, 1)) and not all(lane(x + a * T / 2, y + b * T / 2) for a in (-1, 1) for b in (-1, 1)): o = (base if rnd.random() < .6 else b2).copy(); link(o); o.location = (x, y, .1545); L.append(o)
    retire(base); retire(b2)
    # cabin lane: dark anti-slip strip between two yellow safety lines
    def ribbon(r0, r1, z, h, m): a, b = _u(r0, FX - .004), _u(r1, FX - .004); R = [[(p[0], p[1], z), (p[0], p[1], z + h), (q[0], q[1], z + h), (q[0], q[1], z)] for p, q in zip(a, b)]; o = loft(R, m, True, True, 'lane', 30); L.append(o)
    ribbon(G / 2 - .235, G / 2 + .235, .156, .0085, rubber('#4B5058')); ribbon(G / 2 + .226, G / 2 + .244, .157, .0095, yl); ribbon(max(.02, G / 2 - .244), G / 2 - .226, .157, .0095, yl)
    # round end: blue and white striped wall, glass above, slim mullions
    zw, za, zg = .155, .56, 1.0; th = lambda i, n: math.radians(100 + 160 * i / n); N = 32; ra = SR - .045
    for i in range(N):
        a0, a1 = th(i + .02, N), th(i + .98, N); sec = [(ra * math.cos(a), ra * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)]; inn = [((ra - .030) * math.cos(a), (ra - .030) * math.sin(a)) for a in (a1, (a0 + a1) / 2, a0)]; L.append(prism([(x + WX, y) for x, y in sec + inn], za - zw, blue if i % 2 else white, (0, 0, zw), r=.004, seg=2, name='stripe'))
    arc = lambda r, z, n=64: [(WX + r * math.cos(th(i, n)), r * math.sin(th(i, n)), z) for i in range(n + 1)]
    for z, w, h in ((za + .008, .050, .020), (.80, .016, .012)): L.append(sweep(arc(ra - .015, z), rrect(w, h, min(w, h) * .3), white))
    top = [Vector((x, y, roof_z(x, y) - .030)) for x, y, z in arc(ra - .015, 0)]; g = loft([[Vector((p.x, p.y, za + .01)), p] for p in top], pane(k=1.5), False, False, 'hallglass'); L.append(g); L.append(sweep(top, rrect(.022, .022, .005), white))
    for i in range(0, 65, 4): p = top[i]; L.append(bar((p.x, p.y, za + .01), p, .012, .020, white, up=(math.cos(th(i, 64)), math.sin(th(i, 64)), 0)))
    L.append(sweep(arc(ra - .10, RS + .10), rrect(.012, .006, .002), lamp('window_warm', glow_k=.8, night_glow=11)))
    _roof(L); _machinery(L)
    # front stairs with cheek walls, handrails, planters
    sx0, sx1 = -.235, .145
    for k in range(3): h = .158 - .0385 * k; L.append(box((sx1 - sx0, .062, max(.02, h - .0385 + .000)), ((sx0 + sx1) / 2, -SW - .028 - .056 * k, 0), stone, r=.006, seg=3)); L.append(box((sx1 - sx0 - .02, .008, .003), ((sx0 + sx1) / 2, -SW - .050 - .056 * k, max(.02, h - .0385) - .001), yl, r=.001, seg=1))
    for x in (sx0 - .022, sx1 + .022):
        L.append(prism([(0, 0), (.25, 0), (.25, .045), (.03, .185), (0, .185)], .034, white, r=.007, seg=3)); L[-1].matrix_world = Matrix(((0, 0, -1, x + .017), (-1, 0, 0, -SW + .01), (0, 1, 0, 0), (0, 0, 0, 1)))
        L += [tube([(x, -SW + .06, .275), (x, -SW - .02, .275), (x, -SW - .22, .140), (x, -SW - .255, .135)], .0052, st, smooth_path=False, seg=16)] + [rod((x, -SW - q, .185 - .56 * q), (x, -SW - q, .272 - .60 * max(0, q - .02)), .004, st, seg=14) for q in (.0, .11, .215)]
    for k, (x, w) in enumerate(((-.40, .22), (.48, .52))): _planter(x, -SW - .085, w, .095, 0, L, k)
    # railings around the open edges
    rl = lambda P: L.extend(railing(P, .105, st, .098, .0034, 3))
    z = .160; e = .030; rl([(sx1 + .03, -SW + e, z), (FX - e, -SW + e, z), (FX - e, -G / 2 - .25, z)]); rl([(-.415, -SW + e, z), (sx0 - .03, -SW + e, z)]); rl([(FX - e, -G / 2 + .25, z), (FX - e, G / 2 - .25, z)]); rl([(FX - e, G / 2 + .25, z), (FX - e, SW - e, z), (-.42, SW - e, z)])
    # queue: chrome posts with blue belts; ticket kiosk; benches; bin; a blank lit totem
    pts = [(sx, -.655) for sx in (.42, .52, .62, .72)]
    for i, (x, y) in enumerate(pts):
        L += [cyl(.019, .007, (x, y, z), st, r=.003, seg=32), rod((x, y, z), (x, y, z + .092), .0042, st, seg=16), cyl(.0062, .012, (x, y, z + .086), dk, r=.002, seg=20)]
        if i: a = pts[i - 1]; L.append(sweep([(lerp(a[0], x, t), lerp(a[1], y, t), z + .090 - .012 * 4 * t * (1 - t)) for t in [k / 10 for k in range(11)]], rrect(.0015, .011, .0006, 1), blue))
    kx, ky = .445, .665      # control booth on the far side
    L += [box((.30, .150, .125), (kx, ky, z), white, r=.012, seg=4), box((.29, .140, .105), (kx, ky, z + .125), glass(var=.05), r=.006), box((.33, .180, .020), (kx, ky, z + .230), blue, r=.008, seg=4)] + [box((.008, .146, .105), (kx + d, ky, z + .125), white, r=.002) for d in (-.142, -.05, .05, .142)]
    for x in (-.40, .0): L += [box((.17, .050, .010), (x, -.660 if x < -.1 else -.660, z + .040), timber(), r=.004)] + [box((.010, .042, .040), (x + d, -.660, z), dk, r=.003) for d in (-.06, .06)] if x < -.1 else []
    L += [cyl(.020, .055, (.80 - .075, .66, z), paint('leaf_dark'), r=.006, seg=40), cyl(.022, .008, (.80 - .075, .66, z + .054), dk, r=.003, seg=40)]
    tx, ty = -.68, -SW - .02; L += [box((.075, .034, .42), (tx, ty - .06, 0), blue, r=.012, seg=4), box((.056, .006, .25), (tx, ty - .078, .13), lamp('white', glow_k=.35, night_glow=5), r=.002), box((.10, .06, .020), (tx, ty - .06, 0), cc, r=.006)]
    N8 = normal; fm = [paint('coral'), paint('butter'), paint('white')]
    for k, zz in enumerate((.345, .275, .200)):
        for j in range(5): a = j / 5 * TAU + k; L.append(at(blob(1, fm[k], sub=2, rough=0), (tx + .0105 * math.cos(a), ty - .0815, zz + .0105 * math.sin(a)), (0, -a, 0), (.0095, .002, .0070)))
        L.append(at(blob(1, fm[(k + 1) % 3], sub=2, rough=0), (tx, ty - .082, zz), (0, 0, 0), (.0048, .0028, .0048)))
    for x in (-.05, .42): [L.append(o) for o in (rod((x, 0, roof_z(x, 0) - .050), (x, 0, roof_z(x, 0) - .12), .003, dk, seg=10), at(lathe([(0, .055), (.010, .055), (.040, .010), (.042, .004), (.038, .004), (.008, .050), (0, .050)], white, 48), (x, 0, roof_z(x, 0) - .17)), blob(.016, lamp('window_warm', night_glow=60), sub=3, rough=0, loc=(x, 0, roof_z(x, 0) - .160)))]
    for sg in (-1, 1): L.append(sweep([(x, sg * .60, roof_z(x, .60) - .036) for x in [lerp(-.24, .90, k / 20) for k in range(21)]], rrect(.012, .006, .002), lamp('window_warm', glow_k=.7, night_glow=13), name='eavelight'))
    return bake(L, 'cablecar-station')

def line_path(xs, xt, x1, h=1.7):
    """the whole rope as one path: far end of the +y lane -> over the tower -> round the bullwheel -> out along the -y lane -> over the tower -> far end. xs / xt = x of station and tower"""
    z = h - .19; g = G / 2; e = TRAIN; ze = z - e * e / (2 * HUMP); lane = lambda y: span((xs + FX + .12, y, RS), (xt - e, y, ze), .05, 60)[:-1] + over(xt, y, z)[:-1] + span((xt + e, y, ze), (x1, y, ze - .26 * (x1 - xt - e)), .012, 30); out = lane(-g); wheel = [(xs + WX + (g) * math.cos(a), g * math.sin(a), RS) for a in [math.pi / 2 + math.pi * i / 40 for i in range(41)]]
    return [V3(p) for p in lane(g)[::-1]] + [V3((xs + WX + (FX + .12 - WX) * (1 - i / 10), g, RS)) for i in range(1, 10)] + [V3(p) for p in wheel] + [V3((xs + WX + (FX + .12 - WX) * i / 10, -g, RS)) for i in range(1, 10)] + [V3(p) for p in out]
def path_len(P): return sum((b - a).length for a, b in zip(P, P[1:]))

PART = os.environ.get('PART', '')
XS, XT, XE = -1.85, 1.10, 2.35
def build():
    st = station(); st.location.x = XS; t = tower(); t.location.x = XT; P = line_path(XS, XT, XE); n = path_len(P); r = rope(P, name='cablecar-rope'); O = [st, t, r]
    for c, d in (('yellow', n - 1.78), ('blue', n - 2.75), ('red', .95), ('yellow', 2.30), ('blue', n / 2 - .52), ('red', n / 2 + .92)): O += ride(cabin(c), P, d)
    return O
REVIEW = dict(views=((-24, 14), (30, 20), (155, 22), (-15, 58)), close=[(-38, 12, .115, (.655, .235, .52)), (32, 8, .13, (.655, .235, .60)), (28, 10, .15, (.75, .3, .84)), (34, 10, .27, (.20, .3, .42)), (-28, 34, .30, (.18, .5, .45))])
if PART == 'draft': REVIEW = dict(REVIEW, views=((-24, 14), (155, 22)), res=(800, 600), samples=20, night=False)
