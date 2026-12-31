"""Road traffic of Singapore. Every function returns ONE merged mesh, wheels on z = 0, origin under the middle, nose toward +x.
Singapore drives on the left, so the kerb side (bus doors) is +y. Place many with copies(v, [(loc, rot_z, 1)]) - always give the scale, a two-item place gets scale 0 - then retire(v).
bus()  taxi('blue') taxi('yellow')  sedan(c) suv(c) mpv(c) hatch(c)  motorbike(c, rider=True)
What must be right (refs/claude/vehicles): 1 the lime green double decker: two black window bands, one black glass face over both decks with a dark blind, thin silver lines, two doors on the kerb side, tandem rear axle, grey ear mirrors
2 the all-blue and the all-yellow saloon taxi with a lit roof box  3 blank plates, no letters, no route number  4 real wheels: tyre, rim, spokes, hub  5 lamps that light up at night"""
from orkit import *
def mats():
    g = mat('v-glass', '#1E2A31', rough=.07, coat=1., coat_rough=.02, spec=.6, ao=.2, var=.10); return dict(glass=g, lens=mat('v-lens', '#AEBBC4', rough=.08, coat=1, spec=.7, ao=.15, glow='#FFF1D2', night_glow=.5), tyre=mat('v-tyre', '#26272B', rough=.75, ao=.5), rim=metal('#C9CDD0', rough=.24), chrome=metal('#D8DBDD', rough=.14), trim=mat('v-trim', '#1C1E22', rough=.45, coat=.3), rubber=mat('v-rubber', '#2B2D31', rough=.6), head=mat('v-head', '#F4F8FA', rough=.08, coat=1, glow='#FFF1D2', glow_k=.35, night_glow=9, ao=0), tail=mat('v-tail', '#C0201C', rough=.15, coat=1, glow='#FF2A1A', glow_k=.15, night_glow=4, ao=0), amber=mat('v-amber', '#E98A1E', rough=.2, coat=1, glow='#FF9A2A', glow_k=.15, night_glow=1.5, ao=0), plate=mat('v-plate', '#EFEDE6', rough=.4), wire=mat('v-line', '#D9DDE0', rough=.3, metal=.4, coat=.4), seat=mat('v-seat', '#3A3D45', rough=.8))
def decal(S, u0, u1, v0, v1, m, d=.0008, rc=.004, trim=None, n=4, k=4, fine=.012):
    """a panel that follows the surface S, with rounded corners and an optional bead round it; trim = (material, radius)"""
    T = off(S, d); um, vm = (u0 + u1) / 2, (v0 + v1) / 2; Lu = sum((Vector(S(lerp(u0, u1, i / 12), vm)) - Vector(S(lerp(u0, u1, (i + 1) / 12), vm))).length for i in range(12)); Lv = sum((Vector(S(um, lerp(v0, v1, i / 8))) - Vector(S(um, lerp(v0, v1, (i + 1) / 8)))).length for i in range(8)); r = min(rc, Lu * .48, Lv * .48); B = []
    for cx, cy, a0 in ((Lu - r, Lv - r, 0), (r, Lv - r, 90), (r, r, 180), (Lu - r, r, 270)): B += [((cx + r * math.cos(math.radians(a0 + 90 * i / n))) / Lu, (cy + r * math.sin(math.radians(a0 + 90 * i / n))) / Lv) for i in range(n + 1)]
    C = []                                   # extra points along the straight edges so the panel bends with the body
    for i, p in enumerate(B):
        q = B[(i + 1) % len(B)]; L = math.hypot((q[0] - p[0]) * Lu, (q[1] - p[1]) * Lv); c = max(1, int(L / fine)); C += [(lerp(p[0], q[0], t / c), lerp(p[1], q[1], t / c)) for t in range(c)]
    N = len(C); g = lambda p, s: T(lerp(u0, u1, .5 + (p[0] - .5) * s), lerp(v0, v1, .5 + (p[1] - .5) * s)); V = [g((.5, .5), 0)]; F = []
    for j in range(1, k + 1): V += [g(p, j / k) for p in C]
    F += [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)] + [(1 + j * N + i, 1 + (j + 1) * N + i, 1 + (j + 1) * N + (i + 1) % N, 1 + j * N + (i + 1) % N) for j in range(k - 1) for i in range(N)]
    L = [mesh('decal', V, F, m, 60)]
    if trim: L.append(bars([([g(p, 1.) for p in C], trim[1], True)], trim[0], 5, 'bead'))
    return L
def pane(S, m, d, rc, trim=None, na=44, nb=14):
    """a rounded pane as a regular grid over S(0..1, 0..1): hugs a strongly curved body with few faces"""
    T = off(S, d); Lu = sum((Vector(S((i + 1) / 24, .5)) - Vector(S(i / 24, .5))).length for i in range(24)); Lv = sum((Vector(S(.5, (i + 1) / 12)) - Vector(S(.5, i / 12))).length for i in range(12)); arc = [rc * (1 - math.cos(t)) for t in [i / 6 * math.pi / 2 for i in range(7)]]
    E = arc + [lerp(rc, Lu - rc, i / na) for i in range(1, na)] + [Lu - e for e in reversed(arc)]; V, F = [], []; cut_ = lambda e: (lambda q: rc - math.sqrt(max(0, rc * rc - q * q)))(max(0, rc - min(e, Lu - e)))
    for e in E: c = cut_(e) / Lv; V += [T(e / Lu, lerp(c, 1 - c, j / nb)) for j in range(nb + 1)]
    w = nb + 1; F = [(i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1) for i in range(len(E) - 1) for j in range(nb)]; L = [mesh('pane', V, F, m, 60)]
    if trim: n = len(E); ed = [i * w for i in range(n)] + [(n - 1) * w + j for j in range(1, nb)] + [i * w + nb for i in reversed(range(n))] + [j for j in reversed(range(1, nb))]; L.append(bars([([V[i] for i in ed], trim[1], True)], trim[0], 5, 'bead'))
    return L
def wheel(r, w, M, style=5, seg=36, dish=.0):
    """axis along y, face toward +y, centre at the origin"""
    h = w / 2; ri = r * .66; o = lathe([(ri, -h * .86), (ri * 1.06, -h), (r * .90, -h), (r * .985, -h * .72), (r, -h * .4), (r, h * .4), (r * .985, h * .72), (r * .90, h), (ri * 1.06, h), (ri, h * .86)], M['tyre'], seg, name='tyre'); L = [o]
    L.append(lathe([(ri * .90, h * .20), (ri * .93, h * .86), (ri * 1.03, h * .98), (ri * 1.05, h * .80), (ri * 1.05, -h * .8), (ri * .90, -h * .8)], M['rim'], seg, name='rim')); L.append(lathe([(0, -h * .13), (ri * .92, -h * .13), (ri * .92, h * .17), (0, h * .17)], M['trim'], seg, name='disc'))
    if style == 'bus': L.append(lathe([(0, h * .55), (ri * .30, h * .62), (ri * .34, h * .78), (ri * .55, h * .62), (ri * .90, h * .42), (ri * .90, h * .2), (0, h * .2)], M['rim'], seg)); L.append(balls([((ri * .44 * math.cos(a), ri * .44 * math.sin(a), h * .74), r * .035) for a in [i / 10 * TAU for i in range(10)]], 0, M['chrome'], 'nuts', 1)); L.append(bars([([(ri * .72 * math.cos(a), ri * .72 * math.sin(a), h * .46), (ri * .72 * math.cos(a), ri * .72 * math.sin(a), h * .54)], r * .06) for a in [i / 8 * TAU for i in range(8)]], M['trim'], 10))
    else:
        sp = []
        for i in range(style):
            for s in (-.16, .16): a = i / style * TAU; sp.append(([(ri * .16 * math.cos(a), ri * .16 * math.sin(a), h * .74), (ri * .55 * math.cos(a + s * .8), ri * .55 * math.sin(a + s * .8), h * .80), (ri * .95 * math.cos(a + s), ri * .95 * math.sin(a + s), h * .72)], [r * .062, r * .055, r * .050]))
        L += [bars(sp, M['rim'], 8, 'spokes'), lathe([(0, h * .90), (ri * .13, h * .90), (ri * .20, h * .80), (ri * .20, h * .5), (0, h * .5)], M['rim'], 24)]
    o = bake(L, 'wheel'); return o
def put(o, loc, flip=False):
    """stand a wheel up on the left (+y) side, or mirrored on the right"""
    o.rotation_euler = (math.radians(-90 if not flip else 90), 0, 0); o.location = loc; return o
def wheels(places, r, w, M, style):
    src = wheel(r, w, M, style); L = []
    for x, y in places: c = src.copy(); link(c); L.append(put(c, (x, y, r), y < 0))
    retire(src); return L
def cut(body, places, r, W, deep):
    """wheel wells: cut from the solid body, lined dark, with a rounded lip"""
    cs = []
    for x, y in places: c = cyl(r, deep, (0, 0, 0), None, r=.0002, seg=48); at(c, (x, math.copysign(W / 2 + .01, y), r * .86), (math.radians(90 if y > 0 else -90), 0, 0)); cs.append(c)
    for c in cs: b = body.modifiers.new('well', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.object = c
    o = bake([body], 'body'); [retire(c) for c in cs]; return smooth(o, 32)
def well(x, y0, R, zc, zlow, M, t=.010):
    """dark lining behind a wheel; it stops at the underside of the body, so nothing but the tyre reaches the road"""
    a0 = math.asin(max(-1, min(1, (zlow - zc) / R))); P = [(x + R * math.cos(a), zc + R * math.sin(a)) for a in [lerp(a0, math.pi - a0, i / 40) for i in range(41)]]; n = len(P)
    return raw('well', [(px, y0 - t / 2, pz) for px, pz in P] + [(px, y0 + t / 2, pz) for px, pz in P], [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], M['trim'], 30)
# ------------------------------------------------------------------ cars
CAR = dict(   # L, W, belt line heights (x fraction, z), cabin at the belt (rear x, front x), cabin at the roof, roof height, wheel radius, axles, pillars between the side windows
    sedan=dict(L=.250, W=.114, top=[(-1, .0610), (-.6, .0655), (0, .0630), (.36, .0600), (.72, .0555), (1, .0460)], belt=(-.100, .072), roof=(-.054, .006), H=.0935, r=.0230, ax=(-.074, .079), split=(-.010, -.064), nose=(.76, 6.5, .66, 12)),
    taxi=dict(L=.250, W=.115, top=[(-1, .0640), (-.6, .0680), (0, .0645), (.36, .0610), (.72, .0560), (1, .0465)], belt=(-.112, .074), roof=(-.056, .006), H=.0960, r=.0230, ax=(-.075, .080), split=(-.010, -.065), nose=(.76, 6.5, .66, 12)),
    hatch=dict(L=.212, W=.110, top=[(-1, .0680), (-.6, .0700), (0, .0660), (.36, .0630), (.72, .0580), (1, .0480)], belt=(-.098, .068), roof=(-.074, .008), H=.1020, r=.0215, ax=(-.062, .067), split=(-.008, -.060), nose=(.72, 5.5, .62, 9)),
    suv=dict(L=.240, W=.120, top=[(-1, .0740), (-.6, .0755), (0, .0730), (.36, .0705), (.72, .0665), (1, .0560)], belt=(-.112, .066), roof=(-.078, .006), H=.1130, r=.0265, ax=(-.071, .074), split=(-.010, -.066), nose=(.80, 7.5, .70, 13)),
    mpv=dict(L=.252, W=.118, top=[(-1, .0740), (-.6, .0740), (0, .0720), (.36, .0700), (.72, .0670), (1, .0590)], belt=(-.121, .092), roof=(-.110, .046), H=.1230, r=.0225, ax=(-.076, .083), split=(.002, -.066), nose=(.80, 8, .74, 13)))
def car(kind='sedan', color='#B9BEC2', sign=None, name=None, coat=1.):
    M = mats(); D = CAR[kind]; L, W, H, r = D['L'], D['W'], D['H'], D['r']; hl = L / 2; pm = mat(f'v-paint-{color}', color, rough=.26, coat=coat, coat_rough=.04, metal=.0, ao=.45, ao_dist=.03); O = []; zb = .0125 + (r - .0205) * .8
    tx = [p[0] for p in D['top']]; tz = [p[1] for p in D['top']]
    def top(x):
        x = max(-1, min(1, x)); i = max(0, min(len(tx) - 2, next((k for k in range(len(tx) - 1) if x <= tx[k + 1]), len(tx) - 2))); t = (x - tx[i]) / (tx[i + 1] - tx[i]); return lerp(tz[i], tz[i + 1], t * t * (3 - 2 * t) * .5 + t * .5)
    n0, n1, n2, n3 = D['nose']
    def secx(xn):
        g = min(abs(xn), 1); f, e, h, j = (n0, n1, n2, n3) if xn > 0 else (.72, 5.5, .62, 9); q, k = (1 - g ** e) ** (1 / e), (1 - g ** j) ** (1 / j); zt = top(xn); return xn, W / 2 * (f + (1 - f) * q), (zt + zb) / 2, (zt - zb) / 2 * (h + (1 - h) * k)
    def sec(v):
        """centre x, half width, middle height, half height of the body at v = rear 0 -> nose 1"""
        a = math.sin(math.pi * (v - .5)); return secx(math.copysign(abs(a) ** .84, a))
    wide = lambda z: (1 - .13 * max(0, z) ** 2.2 - .07 * max(0, -z) ** 2) * (1 + .020 * math.exp(-((z - .52) / .13) ** 2) - .014 * math.exp(-((z - .12) / .22) ** 2))
    def B(u, v):
        """u around the section (0 = +y side, .25 = top)"""
        xn, w, zc, hh = sec(v); t = TAU * u; c, d = math.cos(t), math.sin(t); y = math.copysign(abs(c) ** .44, c); z = math.copysign(abs(d) ** .50, d); x = xn * hl * (1 - .030 * abs(y) ** 3 * abs(xn) ** 6) * (1 - .020 * max(0, z) ** 2 * (xn > 0) * abs(xn) ** 4); return Vector((x, y * w * wide(z), zc + hh * z))
    def face(sg):
        """the nose (sg = 1) or the tail (-1) seen flat on: (u, v) = across, up; the point is pushed onto the body"""
        def half(v, z): xn, w, zc, hh = sec(v); q = max(-1, min(1, (z - zc) / hh)); return w * wide(q) * max(0, 1 - abs(q) ** 4) ** .22
        def f(u, v):
            y, z = lerp(-W * .40, W * .40, u) * sg, lerp(zb + .001, top(sg) * .985, v); lo, hi = .80, .996; V = (lambda q: q) if sg > 0 else (lambda q: 1 - q)
            if abs(y) > half(V(hi), z):
                for _ in range(16):
                    m = (lo + hi) / 2
                    if half(V(m), z) >= abs(y): lo = m
                    else: hi = m
                hi = lo
            xn, w, zc, hh = sec(V(hi)); q = max(-1, min(1, (z - zc) / hh)); yy = min(1, abs(y) / w); return Vector((xn * hl * (1 - .030 * yy ** 3 * abs(xn) ** 6) * (1 - .020 * max(0, q) ** 2 * (sg > 0)), y, z))
        return f
    def inside(x, y, z):
        xn = x / hl
        for _ in range(2):
            xn = max(-.9999, min(.9999, xn)); _x, w, zc, hh = secx(xn); q = (z - zc) / hh; yy = min(1, abs(y) / w); xn = x / (hl * (1 - .030 * yy ** 3 * abs(xn) ** 6) * (1 - .020 * max(0, min(1, q)) ** 2 * (xn > 0) * abs(xn) ** 4))
        return abs(xn) < 1 and abs(q) < 1 and abs(y) < w * wide(q) * (1 - q ** 4) ** .22
    eye = hl - .060
    def nose(th, z):
        """the skin of the front wing, looked up by compass direction from a point under the bonnet, so a lamp can run from the grille round the corner"""
        c, d = math.cos(th), math.sin(th); i, j = (abs(th) - .30) / 1.30 * 60, (z - .030) / .034 * 34; a, b = max(0, min(59, int(i))), max(0, min(33, int(j))); fi, fj = i - a, j - b; m = lerp(lerp(NT[a][b], NT[a + 1][b], fi), lerp(NT[a][b + 1], NT[a + 1][b + 1], fi), fj); return Vector((eye + m * c, m * d, z))
    def reach(th, z):
        c, d = math.cos(th), math.sin(th); lo, hi = .010, .13
        for _ in range(16):
            m = (lo + hi) / 2
            if inside(eye + m * c, m * d, z): lo = m
            else: hi = m
        return lo
    NT = [[reach(.30 + 1.30 * i / 60, .030 + .034 * j / 34) for j in range(35)] for i in range(61)]
    def lampskin(s, t0, t1, zc, hh): return lambda u, v: nose(s * math.radians(lerp(t0, t1, u)), crom([(q,) for q in zc], u)[0] + (v - .5) * crom([(q,) for q in hh], u)[0])
    vx = lambda x: brent(lambda v: B(.0, v).x - x)
    N, K = 56, 52
    def shut(v, k):                          # rings that close the nose and the tail on the true surface, not with one flat polygon
        xn, w, zc, hh = sec(v); R = []
        for i in range(K): t = TAU * i / K; c, d = math.cos(t), math.sin(t); y = math.copysign(abs(c) ** .44, c); z = math.copysign(abs(d) ** .50, d); a, b = y * k, z * k; R.append(Vector((xn * hl * (1 - .030 * abs(a) ** 3 * abs(xn) ** 6) * (1 - .020 * max(0, b) ** 2 * (xn > 0) * abs(xn) ** 4), a * w * wide(b), zc + hh * b)))
        return R
    body = loft([shut(.004, k) for k in (.06, .3, .55, .75, .9)] + [[B(i / K, lerp(.004, .996, j / N)) for i in range(K)] for j in range(N + 1)] + [shut(.996, k) for k in (.9, .75, .55, .3, .06)], pm, name='body', sm=50); pl = [(x, s * (W / 2 - .0065)) for x in D['ax'] for s in (1, -1)]
    O.append(cut(body, pl, r * 1.17, W, .034)); O += wheels(pl, r, .0165, M, 5); O.append(bars([([(x, -W / 2 + .010, r), (x, W / 2 - .010, r)], .0026) for x in D['ax']], M['trim'], 8, 'axles'))
    for x, y in pl:                          # arch lips and dark well lining
        s = math.copysign(1, y); arc = []
        for i in range(23):
            a = lerp(-.16, math.pi + .16, i / 22); px, pz = x + r * 1.17 * math.cos(a), r * 1.006 + r * 1.17 * math.sin(a); v = vx(px); best = min((abs(B(u, v).z - pz), u) for u in [k / 160 - .25 + (0 if s > 0 else .5) for k in range(80)])[1]; p = B(best, v); arc.append((px, p.y - s * .0002, max(pz, zb)))
        O.append(bars([(arc, .0016)], pm, 6, 'lip')); O.append(well(x, s * (W / 2 - .0285), r * 1.15, r * 1.006, zb + .001, M))
    # cabin: a tapered shell whose windows are panels on the same surface
    br, bf = D['belt']; rr, rf = D['roof']; zt0 = top(0) - .004
    fb = outline((bf - br) / 2, W / 2 * .885, 3.6, (bf + br) / 2, 0); ft = outline((rf - rr) / 2 + .006, W / 2 * .715, 3.8, (rf + rr) / 2, 0)
    def Cb(u, v):
        p, q = fb(u % 1.), ft(u % 1.); t = v ** 1.10; bul = math.sin(math.pi * min(v, 1)) * .0022; x, y = lerp(p[0], q[0], t), lerp(p[1], q[1], t); d = Vector((x - (br + bf) / 2, y)).normalized(); return Vector((x + d.x * bul, y + d.y * bul, lerp(zt0, H - .0058, v)))
    rings = [[Cb(i / 96, j / 14) for i in range(96)] for j in range(15)]; cx = (rf + rr) / 2
    for a in [i / 6 * math.pi / 2 for i in range(1, 7)]: rings.append([Vector((cx + (p.x - cx) * (1 - .13 * (1 - math.cos(a))), p.y * (1 - .16 * (1 - math.cos(a))), H - .0058 + .0040 * math.sin(a))) for p in rings[14]])
    for k in (.7, .4, .1): rings.append([Vector((cx + (p.x - cx) * k, p.y * k, H - .0018 + .0018 * (1 - k * k))) for p in rings[20]])
    O.append(loft(rings, pm, name='cabin', sm=60)); ub = lambda x, s, v=.45: min(((abs(Cb(u, v).x - x), u) for u in ([k / 400 for k in range(10, 190)] if s > 0 else [1 - k / 400 for k in range(10, 190)])))[1]
    bead = (M['chrome'] if kind != 'hatch' else M['trim'], .00075); v0, v1 = .16, .93
    for s in (1, -1):
        e = [bf - .030, *D['split'], br + .027 - (.012 if kind in ('suv', 'mpv') else 0)]; E = [ub(x, s) for x in e]; g = .0016 * s; O += decal(Cb, min(E[0], E[-1]), max(E[0], E[-1]), v0, v1, M['trim'], .0009, .0060, bead, k=6)
        for i in range(len(E) - 1): a, b = E[i] + (g if i else g * .9), E[i + 1] - g; O += decal(Cb, min(a, b), max(a, b), v0 + .05, v1 - .05, M['glass'], .0017, .0045, k=6)
    hw = .092 if kind != 'mpv' else .085
    O += decal(lambda u, v: Cb(u - .5, v), .5 - hw, .5 + hw, .10, .95, M['glass'], .0014, .007, trim=(M['trim'], .0010), k=12); O += decal(Cb, .5 - hw * .92, .5 + hw * .92, .16, .92, M['glass'], .0014, .006, trim=(M['trim'], .0009), k=12)
    W1 = off(lambda u, v: Cb(u - .5, v), .0026); O.append(bars([([W1(.5 + s * .015, .13), W1(.5 + s * .060, .22), W1(.5 + s * .078, .50)], .0007) for s in (-1, 1)], M['trim'], 6, 'wipers'))
    # door seams, handles, mirrors, lamps, grille, bumpers
    seam = []; T = off(B, .0002); uz = lambda v, z, s: min((abs(B(u, v).z - z), u) for u in [k / 400 - .13 + (0 if s > 0 else .5) for k in range(104)])[1]; on = lambda x, z, s: T(uz(vx(x), z, s), vx(x))
    sill, belt_z = zb + .004, lambda x: top(x / hl) - .0035; rear = D['ax'][0]; xb = D['split'][0]; back = rear + r * .42; RA = r * 1.235
    arc = [(rear + RA * math.cos(a), r * 1.006 + RA * math.sin(a)) for a in [lerp(math.radians(4), math.radians(58), i / 8) for i in range(9)]]; arc = [p for p in arc if p[1] > sill]      # the back edge of the rear door follows the wheel arch
    for s in (1, -1):
        for x in (bf - .014, xb): seam.append(([on(x, lerp(sill, belt_z(x), i / 12), s) for i in range(13)], .00055))
        path = [(arc[0][0], sill)] + arc + [(lerp(arc[-1][0], back, .5), lerp(arc[-1][1], belt_z(back), .45)), (back, belt_z(back))]; seam.append(([on(*crom(path, i / 24), s) for i in range(25)], .00055))
        for x in (xb + .011, back + .012): p = on(x, top(0) - .0125, s); O.append(bars([([p + Vector((-.0055, s * .0010, 0)), p + Vector((-.0030, s * .0028, .0002)), p + Vector((.0030, s * .0028, .0002)), p + Vector((.0055, s * .0010, 0))], .0011)], M['chrome'], 8, 'handle'))
        xm = bf - .020; vm = .13; a = Cb(ub(xm, s, vm), vm); n = Vector((a.x - (br + bf) / 2, a.y, 0)).normalized(); root = Vector((xm, a.y, a.z)) - n * .0025; m = Vector((xm - .001, s * (W / 2 + .0035), a.z + .0052))
        O.append(bars([([root, Vector((xm, lerp(a.y, m.y, .45), a.z + .0008)), m + Vector((0, -s * .001, -.0020))], [.0021, .0017, .0019])], M['trim'], 10, 'arm')); q = at(box((.0074, .0155, .0100), (0, 0, 0), pm, r=.0035, seg=5), m + Vector((0, 0, -.0050)), (0, 0, s * .16)); O.append(q); O.append(at(box((.0008, .0118, .0070), (0, 0, 0), M['chrome'], r=.0003, seg=2), m + Vector((-.0036, 0, -.0035)), (0, 0, s * .16)))
        q0 = (lambda u, v, s=s: B(u if s > 0 else .5 - u, v)); blade = lambda va, vb, ua, ub_, ta, tb: (lambda b, a: q0(lerp(ua, ub_, a) + (b - .5) * 2 * lerp(ta, tb, a ** .7), lerp(va, vb, a)))
        T1 = blade(.180, .026, .146, .098, .008, .036); O += headlamp(kind, s, lampskin, M); O += decal(T1, 0, 1, 0, 1, M['tail'], -.0009 * s, .004, (M['trim'], .0005))
    O.append(bars(seam, M['trim'], 5, 'seams')); F, Fr = face(1), face(-1); gm = mat('v-grille', '#5C626A', rough=.25, metal=.7)
    O += front(kind, F, M, gm, pm)
    O += decal(Fr, .24, .76, .72, .775, M['tail'], .0008, .0012); O += decal(Fr, .37, .63, .50, .62, M['plate'], .0012, .001, (M['chrome'], .0005)); O += decal(Fr, .08, .92, .04, .24, M['trim'], .0008, .003); O.append(bars([([off(Fr, .0004)(lerp(.16, .84, i / 16), .44 + .02 * (2 * i / 16 - 1) ** 2) for i in range(17)], .0005)], M['trim'], 5, 'lid')); O.append(bars([([Vector((-hl + .004, s * W * .24, zb + .0055)), Vector((-hl - .0022, s * W * .24, zb + .0050))], .0026) for s in (1, -1)], M['chrome'], 14, 'tips'))
    O.append(bars([([Vector((x, s * (W / 2 - .0075), zb + .0030)) for x in (D['ax'][0] + r * 1.25, D['ax'][1] - r * 1.25)], .0024) for s in (1, -1)], M['trim'], 8, 'sill'))
    if kind in ('suv', 'mpv'): O.append(bars([([Vector((lerp(rr + .012, rf - .010, i / 10), s * W / 2 * .58, H - .0034 + .0068 * math.sin(math.pi * i / 10) ** .3)) for i in range(11)], .0013) for s in (1, -1)], M['chrome'], 8, 'rack'))
    fin = Vector((rr + .010, 0, H - .0008)); O.append(loft([[fin + Vector((x * k + .004 * z, y * k, z * .0048)) for x, y in ((-.0045, 0), (0, .0014), (.0055, 0), (0, -.0014))] for z, k in ((0, 1), (.6, .6), (1, .15))], pm, name='fin', sm=50))
    if sign:                                 # the lit roof box of a taxi, blank on both faces
        z = H - .0012; O += [box((.020, .052, .0155), (cx + .002, 0, z), pm, r=.0045, seg=4), box((.0215, .040, .0095), (cx + .002, 0, z + .0032), mat(f'v-sign-{sign}', sign, rough=.3, coat=.6, ao=0, glow=sign, glow_k=.5, night_glow=3.5), r=.0025, seg=3), box((.026, .058, .0024), (cx + .002, 0, z - .0004), M['trim'], r=.001, seg=2)]
    return bake(O, name or kind)
def headlamp(kind, s, skin_, M):
    """five different pairs of eyes. t = degrees round the corner from the grille, z and height given at the inner end, the middle and the outer tip"""
    t0, t1, z, h, spots, day = dict(
        taxi=(27, 63, (.0360, .0400, .0465), (.0068, .0098, .0030), ((.26, .0034), (.50, .0036)), (.08, .62, .16)),
        sedan=(25, 57, (.0375, .0400, .0448), (.0092, .0102, .0042), ((.20, .0030), (.44, .0036)), (.05, .92, .84)),
        hatch=(28, 54, (.0400, .0425, .0460), (.0120, .0138, .0095), ((.40, .0052),), (.12, .86, .12)),
        suv=(30, 58, (.0490, .0505, .0532), (.0068, .0072, .0046), ((.24, .0026), (.44, .0026), (.64, .0026)), (.05, .95, .14)),
        mpv=(31, 54, (.0505, .0515, .0530), (.0082, .0082, .0058), ((.24, .0030), (.50, .0030)), (.05, .95, .86)))[kind]
    S = skin_(s, t0, t1, z, h); L = decal(S, 0, 1, 0, 1, M['trim'], .0009 * s, .0035, (M['trim'], .0006), k=4, fine=.005) + decal(S, .05, .95, .12, .88, M['lens'], .0015 * s, .003, k=5, fine=.005)
    for u, r in spots: T = off(S, .0014 * s); c = T(u, .52); n = normal(S, u, .5) * s; e = n.cross(UP).normalized(); f = e.cross(n); L += [pearls([(c - n * r * .55, r)], 0, M['head'], 'beam', 5), bars([([c + (e * math.cos(a) + f * math.sin(a)) * r * .92 for a in [k / 20 * TAU for k in range(20)]], .00045, True)], M['chrome'], 6, 'ring')]
    T = off(S, .0019 * s); a, b, v = day; L.append(bars([([T(lerp(a, b, i / 14), v) for i in range(15)], .00065)], M['head'], 6, 'daylight')); return L
def front(kind, F, M, gm, pm):
    """grille, air intake, number plate; F(u, v) = the nose seen flat on"""
    def trap(v0, v1, w0, w1): return lambda u, v: F(.5 + (u - .5) * lerp(w0, w1, max(0, min(1, (v - v0) / (v1 - v0)))), v)
    def slot(v0, v1, w0, w1, bars_, m, rim, up=False, rc=.004, q=.0007):
        S = trap(v0, v1, w0, w1); T = off(S, .0016); L = decal(S, 0, 1, v0, v1, M['trim'], .0008, rc, rim, k=6, fine=.004); g = lambda i: lerp(.05, .95, i / 16)
        it = [([T(g(i), lerp(v0, v1, (j + 1) / (bars_ + 1))) for i in range(17)], q) for j in range(bars_)] if not up else [([T(lerp(.05, .95, j / (bars_ - 1)), lerp(v0, v1, .10 + .8 * i / 4)) for i in range(5)], q) for j in range(bars_)]
        return L + [bars(it, m, 6, 'grille')]
    c = (M['chrome'], .0007); k = (M['trim'], .0005); L = []
    if kind == 'taxi':    # low wide hexagon, plate under it, long slim intake with two corner pockets
        L += slot(.47, .74, .44, .60, 3, gm, c) + slot(.05, .22, .66, .54, 2, gm, k, rc=.0025); pl = (.28, .40)
        for a, b in ((.04, .15), (.85, .96)): L += decal(F, a, b, .13, .27, M['trim'], .0008, .002, k)
    elif kind == 'sedan': # upright shield with chrome slats, a chrome line along the intake
        L += slot(.36, .80, .34, .50, 4, M['chrome'], (M['chrome'], .0010), q=.0008) + slot(.04, .19, .84, .76, 1, gm, k, rc=.0025); pl = (.22, .33); T = off(F, .0012); L.append(bars([([T(lerp(.06, .94, i / 20), .225 - .02 * math.sin(math.pi * i / 20)) for i in range(21)], .0007)], M['chrome'], 6, 'lip'))
    elif kind == 'hatch': # a thin slot between round eyes, and a big smile below
        L += slot(.66, .76, .50, .54, 1, M['chrome'], c, rc=.0015) + slot(.10, .36, .56, .78, 3, gm, k, rc=.0045); pl = (.43, .55)
    elif kind == 'suv':   # wide two-bar grille and a silver guard under the chin
        L += slot(.42, .74, .52, .66, 2, M['chrome'], c, q=.0014) + slot(.12, .28, .80, .72, 2, gm, k, rc=.003) + decal(F, .20, .80, .02, .08, M['rim'], .0008, .0015); pl = (.31, .40)
    else:                 # the tall chrome waterfall of a people carrier
        L += slot(.33, .84, .60, .52, 13, M['chrome'], (M['chrome'], .0011), True, .005, .0008) + slot(.05, .20, .84, .80, 2, gm, k, rc=.0025); pl = (.22, .31)
    return L + decal(F, .36, .64, *pl, M['plate'], .0013, .001, k)
def brent(f, a=.004, b=.996):
    for _ in range(40):
        m = (a + b) / 2
        if f(m) > 0: b = m
        else: a = m
    return (a + b) / 2
def dc(S, u0, u1, v0, v1, m, s, **k): return decal(S, u0, u1, v0, v1, m, .0008 * s, **k)
def sedan(c='#AEB4BA'): return car('sedan', c)
def hatch(c='#C8443A'): return car('hatch', c)
def suv(c='#EDEBE6'): return car('suv', c)
def mpv(c='#2C3038'): return car('mpv', c)
def taxi(c='blue'): return car('taxi', {'blue': '#1F63C8', 'yellow': '#F2C230'}[c], sign={'blue': '#57E08A', 'yellow': '#57E08A'}[c], name=f'taxi-{c}')
# ------------------------------------------------------------------ double decker
def bus(color='#86CE34', name='bus'):
    M = mats(); L, W, H, r = .55, .150, .240, .0275; hl = L / 2; z0 = .0165; pm = mat(f'v-bus-{color}', color, rough=.28, coat=.9, coat_rough=.05, ao=.45, ao_dist=.04); O = []; rc = .022; P = []
    P += [(hl + .0065 * (1 - (y / (W / 2)) ** 2) , y) for y in [lerp(0, W / 2 - rc, i / 16) for i in range(17)]]; c0 = P[-1][0]
    P += [(c0 - rc + rc * math.cos(a), W / 2 - rc + rc * math.sin(a)) for a in [i / 14 * math.pi / 2 for i in range(1, 15)]]; P += [(lerp(c0 - rc, -hl + .010, i / 40), W / 2) for i in range(1, 41)]; P += [(-hl + .010 - .010 * math.sin(a), W / 2 - .010 + .010 * math.cos(a)) for a in [i / 8 * math.pi / 2 for i in range(1, 9)]]; P += [(-hl, lerp(W / 2 - .010, 0, i / 12)) for i in range(1, 13)]; P += [(x, -y) for x, y in reversed(P[1:-1])]; path = along(P + [P[0]])
    ins = lambda v: (.0030 * (1 - v / .05) if v < .05 else 0) + (.013 * (1 - math.sqrt(max(0, 1 - ((v - .925) / .075) ** 2))) if v > .925 else 0)
    def S(u, v):
        x, y = path(u % 1.); i = ins(v); z = lerp(z0, H, v); k = 1 - i / (W / 2); f = sstep((x - hl + .075) / .07); x = x * (1 - i / hl) - .017 * f * max(0, (z - .075) / (H - .075)) ** 1.35 - .003 * f * max(0, (.06 - z) / .06); return Vector((x, y * k, z))
    US = [lerp(-.0665, .0665, i / 76) % 1. for i in range(77)] + [lerp(.0665, .438, i / 24) for i in range(1, 24)] + [lerp(.438, .562, i / 60) for i in range(61)] + [lerp(.562, 1 - .0665, i / 24) for i in range(1, 24)]
    rings = [[S(u, v) for u in US] for v in [0, .02, .05, *[lerp(.05, .925, j / 28) for j in range(1, 29)], *[.925 + .075 * math.sin(j / 8 * math.pi / 2) for j in range(1, 9)]]]
    top = rings[-1]; rings += [[Vector((p.x * k, p.y * k, H + .0020 * (1 - k * k))) for p in top] for k in (.86, .6, .3, .06)]
    body = loft(rings, pm, name='bus', sm=50); ax = (.168, -.122, -.182); pl = [(x, s * (W / 2 - .0095)) for x in ax for s in (1, -1)]; O.append(cut(body, pl, r * 1.13, W, .046)); O += wheels(pl, r, .022, M, 'bus'); O.append(bars([([(x, -W / 2 + .014, r), (x, W / 2 - .014, r)], .0036) for x in ax], M['trim'], 8, 'axles'))
    for x, y in pl: s = math.copysign(1, y); O.append(bars([([Vector((x + r * 1.14 * math.cos(a), s * (W / 2 + .0002), r * .972 + r * 1.14 * math.sin(a))) for a in [lerp(-.30, math.pi + .30, i / 24) for i in range(25)]], .0014)], M['trim'], 6, 'lip')); O.append(well(x, s * (W / 2 - .040), r * 1.12, r * .97, z0 + .001, M, .012))
    vz = lambda z: (z - z0) / (H - z0); tab = [(path(i / 4000), i / 4000) for i in range(4001)]
    def ux(x, s): return min((abs(p[0] - x), u) for p, u in tab if p[1] * s > W / 2 - .003)[1]
    blk = mat('v-blackglass', '#14181C', rough=.06, coat=1., coat_rough=.02, spec=.6, ao=.1); gl = lit(mat('v-busglass', '#26333A', rough=.07, coat=1., coat_rough=.02, spec=.6, ao=.2, var=.22, glow='#FFD79A', night_glow=.32), 1.)
    line = lambda x0, x1, z, s, m, q=.0011: bars([([off(S, .0006)(u, vz(z)) for u in [lerp(ux(x0, s), ux(x1, s), i / 40) for i in range(41)]], q)], m, 6, 'line')
    def band(x0, x1, za, zb_, s, n):         # one black glass band split into panes by thin bars, seats and poles behind it
        a, b = sorted((ux(x0, s), ux(x1, s))); O.extend(decal(S, a, b, vz(za), vz(zb_), blk, .0005, .006, (M['rubber'], .0009), k=2))
        for i in range(n): u0, u1 = lerp(a, b, (i + .06) / n), lerp(a, b, (i + .94) / n); O.extend(decal(S, u0, u1, vz(lerp(za, zb_, .08)), vz(lerp(za, zb_, .92)), gl, .0010, .0035, k=2))
    for s in (1, -1): band(-.262, .222, .163, .222, s, 9)
    band(-.226, -.036, .083, .130, 1, 4); band(-.236, .150, .083, .130, -1, 7); band(.044, .108, .083, .130, 1, 1)
    # the face: one sheet of black glass from the bumper to the roof on both decks. It ends on the corner, so the front door stands free on the green side. a, b = across (0..1), up (0..1)
    sh = lambda u, v: S(u - .5, v); wf = .0600; low = lambda a: .0605 - .0085 * (1 - (2 * a - 1) ** 2)
    def Fz(z0_, z1_, k=wf, sag=1.):
        """part of the face between two heights; the lower edge hangs like a smile"""
        return lambda a, b: S((a - .5) * 2 * k, vz(lerp(z0_ + (low(a) - .0605) * sag, z1_, b)))
    face_ = Fz(.0605, .2325); O += pane(face_, blk, .0018, .010, (M['rubber'], .0012), 48, 20)
    up_ = Fz(.1715, .2275, wf - .0035, 0.); lo_ = Fz(.0665, .1330, wf - .0035); O += pane(up_, gl, .0030, .008, (M['trim'], .0005)); O += pane(lo_, mat('v-windscreen', '#22303A', rough=.05, coat=1., coat_rough=.02, spec=.7, ao=.15, glow='#FFD79A', night_glow=.012), .0030, .008, (M['trim'], .0005))
    yl = paint('mustard', rough=.35, coat=.5); D = off(up_, .0038); O.append(bars([([D(lerp(.12, .88, i / 24), .26) for i in range(25)], .0009)] + [([D(a, .06), D(a, .26)], .0009) for a in (.30, .70)], yl, 6, 'rail'))          # the yellow handrail behind the upper screen
    # the blind: a row of snowflakes for December, on a dark board inside the glass
    bd = Fz(.1385, .1655, .0420, 0.); O += pane(bd, mat('v-board', '#1E2226', rough=.5, ao=.1), .0026, .002, (M['trim'], .0006), 24, 4); am = mat('v-blind', '#FF9A3C', rough=.4, glow='#FF9A3C', glow_k=.9, night_glow=2.4, ao=0); D = off(sh, .0032)
    flake = ('....#....', '.#..#..#.', '..#.#.#..', '...###...', '####.####', '...###...', '..#.#.#..', '.#..#..#.', '....#....'); px_ = .0019 / path.length; O.append(balls([(D(.5 + ((f - 2) * 12 + c - 4) * px_, vz(.152 + (4 - r_) * .0019)), .00078) for f in range(5) for r_ in range(9) for c in range(9) if flake[r_][c] == '#'], 0, am, 'blind', 1))
    D = off(lo_, .0042); O.append(bars([([D(a, .035), D(a + s_ * .015, .10), D(a + s_ * .17, .60)], [.0011, .0010, .0007]) for a, s_ in ((.34, -1), (.62, 1))], M['trim'], 6, 'wipers')); O.append(balls([(D(a, .035), .0019) for a in (.34, .62)], 0, M['trim'], 'pivots', 2))
    # silver: a line under the screen that runs on round the corner to the door, and a slim tube down each corner
    U = .0665; O.append(bars([([off(sh, .0008)(.5 + t, vz(.0575 - .0085 * max(0, 1 - (t / wf) ** 2))) for t in [lerp(-U, U, i / 84) for i in range(85)]], .0014)], M['wire'], 6, 'chin')); O.append(bars([([off(sh, .0044 * math.sin(math.pi * i / 24) ** .7)(.5 + s * (wf + .0030), vz(lerp(.140, .2325, i / 24))) for i in range(25)], .0013) for s in (1, -1)], M['wire'], 8, 'corner-tubes'))
    # headlamp clusters: long black teardrops, low by the plate and high at the corner
    for s in (1, -1):
        LM = lambda a, b, s=s: S(s * lerp(.0225, .0590, a), vz(lerp(.0315, .0480, max(0, a) ** 1.15) + (b - .5) * crom([(.0075,), (.0135,), (.0125,), (.0050,)], a)[0])); O += decal(LM, 0, 1, 0, 1, M['trim'], .0012 * s, .0045, (M['rubber'], .0006), k=5, fine=.004); T = off(LM, .0016 * s)
        for a, r_ in ((.30, .0036), (.52, .0042), (.73, .0034)): c = T(a, .56); n = normal(LM, a, .5) * s; e = n.cross(UP).normalized(); f = e.cross(n); O += [pearls([(c - n * r_ * .60, r_)], 0, M['head'], 'lamps', 5), bars([([c + (e * math.cos(q) + f * math.sin(q)) * r_ * .95 for q in [k / 24 * TAU for k in range(24)]], .0006, True)], M['chrome'], 6, 'ring')]
        O.append(bars([([T(lerp(.14, .62, i / 12), .13) for i in range(13)], .00075)], M['head'], 6, 'daylight')); O.append(bars([([T(lerp(.84, .95, i / 6), .55) for i in range(7)], .0016)], M['amber'], 8, 'turn'))
        # ear mirrors: the arm grows out of the green corner, the mirror hangs from it
        xc = hl - .024; yc = W / 2 - .0035; m = Vector((hl - .006, s * (W / 2 + .013), .142)); O.append(bars([([Vector((xc - .003, s * (yc - .003), .1665)), Vector((xc + .008, s * (yc + .003), .1675)), Vector((hl - .005, s * (W / 2 + .010), .1670)), m + Vector((.004, 0, .0090))], [.0036, .0034, .0032, .0028])], M['trim'], 12, 'arm')); O.append(at(box((.0075, .0135, .030), (0, 0, 0), M['trim'], r=.0032, seg=4), m + Vector((.004, 0, -.019)))); O.append(at(box((.0012, .0105, .024), (0, 0, 0), M['chrome'], r=.0004, seg=2), m + Vector((-.0002, 0, -.0160)))); O.append(at(box((.0010, .0060, .0050), (0, 0, 0), M['amber'], r=.0004, seg=2), m + Vector((.0078, 0, .0005))))
    O += decal(sh, .5 - .0185, .5 + .0185, vz(.0225), vz(.0310), M['plate'], .0014, .001, (M['trim'], .0005)); O += decal(sh, .5 - .0560, .5 + .0560, vz(.0172), vz(.0198), M['trim'], .0010, .0006, fine=.004); O.append(bars([([off(sh, .0002)(.5 + s * a, vz(z)) for a, z in ((.0215, .0202), (.0205, .0290), (.0200, .0480))], .00045) for s in (1, -1)], mat('v-seam', '#4E7A22', rough=.5), 5, 'bumper-seams'))
    # kerb side: entrance behind the front axle line, exit in the middle, both of dark glass with yellow poles
    for x0, x1 in ((.2015, .2450), (-.026, .034)):
        a, b = sorted((ux(x0, 1), ux(x1, 1))); O += decal(S, a, b, vz(.026), vz(.134), M['trim'], .0008, .004, (M['wire'], .0009)); m = (a + b) / 2
        for p, w in ((a, m), (m, b)): O += decal(S, lerp(p, w, .10), lerp(p, w, .90), vz(.036), vz(.127), gl, .0014, .003); O.append(bars([([off(S, .0020)(lerp(p, w, .24 if p == m else .76), vz(z)) for z in (.052, .094)], .0011)] + [([off(S, .0004)(lerp(p, w, .24 if p == m else .76), vz(z)), off(S, .0022)(lerp(p, w, .24 if p == m else .76), vz(z))], .0008) for z in (.053, .093)], yl, 6, 'pole'))
    # lines, skirts, flaps, rear
    for s in (1, -1): O += [line(-.268, .250, .1605, s, M['wire'])]; O += [line(-.268, -.034, .0795, s, M['wire']), line(.040, .135, .0795, s, M['wire'])] if s > 0 else [line(-.268, .240, .0795, s, M['wire'])]
    fl = []
    for s in (1, -1):
        for x0, x1, a, b in ((-.095, -.045, .024, .070), (-.262, -.222, .030, .070), (.060, .118, .024, .070) if s > 0 else (.030, .110, .024, .070)):
            u0, u1 = ux(x0, s), ux(x1, s); Q = off(S, .0002); fl.append(([Q(u, vz(z)) for u, z in ((u0, a), (u1, a), (u1, b), (u0, b))], .0005, True))
        for j in range(6): z = .034 + j * .0052; fl.append(([off(S, .0008)(ux(x, s), vz(z)) for x in (-.257, -.227)], .0010))
    O.append(bars(fl, mat('v-seam', '#4E7A22', rough=.5), 5, 'flaps')); bk = lambda u, v: S(u, v); O += decal(bk, .5 - .050, .5 + .050, vz(.168), vz(.215), blk, .0008, .006, (M['rubber'], .0010)); O += decal(bk, .5 - .046, .5 + .046, vz(.046), vz(.085), M['trim'], .0008, .003); O.append(bars([([off(S, .0016)(.5 + t, vz(z)) for t in (-.043, .043)], .0011) for z in [.050 + .0052 * i for i in range(7)]], mat('v-seam', '#4E7A22'), 6, 'louvres')); O += decal(bk, .5 - .022, .5 + .022, vz(.0265), vz(.0345), M['plate'], .0008, .001, (M['trim'], .0005))
    for s in (1, -1): c = .5 + s * .0555; O += decal(bk, c - .0045, c + .0045, vz(.044), vz(.078), M['tail'], .0010, .002, (M['chrome'], .0005)); O += decal(bk, c - .0045, c + .0045, vz(.082), vz(.092), M['amber'], .0012, .002)
    sm = mat('v-seam', '#4E7A22', rough=.5); Q = off(bk, .0002); path_ = lambda P: [Q(.5 + a, vz(z)) for a, z in P]; rc_ = lambda a, z0__, z1__, q=.004: [(sx * (a - q * (1 - math.cos(t)) / path.length * 1.) , zz) for sx, t, zz in [(1, 0, z0__), (1, 0, z1__), (-1, 0, z1__), (-1, 0, z0__)]]
    O.append(bars([(path_(rc_(.0490, .0400, .1300)), .0006, True), (path_([(-.0530, .1605), (.0530, .1605)]), .0006), (path_([(-.0490, .0920), (.0490, .0920)]), .0005)] + [(path_([(s * .0500, .0230), (s * .0500, .1600)]), .0005) for s in (1, -1)], sm, 5, 'rear-seams')); O.append(bars([([off(bk, .0016)(.5 + t, vz(.1600)) for t in [lerp(-.0600, .0600, i / 40) for i in range(41)]], .0011)], M['wire'], 6, 'rear-line'))
    O += decal(bk, .5 - .0110, .5 + .0110, vz(.2200), vz(.2240), M['tail'], .0014, .0010, (M['trim'], .0005)); O += decal(bk, .5 - .0120, .5 + .0120, vz(.1050), vz(.1080), M['trim'], .0007, .0010); O.append(bars([([off(bk, .0008)(.5 + t, vz(.0362)) for t in (-.0100, .0100)], .0011)], M['chrome'], 8, 'plate-lamp')); O.append(bars([([Vector((-hl + .0028, s * (W / 2 - .0028), z)) for z in (.0230, .1550)], .0010) for s in (1, -1)], sm, 6, 'rain-gutter'))
    for s in (1, -1): O += decal(bk, .5 + s * .0405 - .0055, .5 + s * .0405 + .0055, vz(.0275), vz(.0320), M['tail'], .0012, .0010, (M['trim'], .0004))
    # roof: two air conditioner pods and a hatch
    O += [box((.105, .094, .0060), (-.165, 0, H - .001), pm, r=.0029, seg=4), box((.040, .050, .0055), (.095, 0, H - .0006), pm, r=.0025, seg=3)]; O.append(bars([([(x, -.034, H + .0051), (x, .034, H + .0051)], .0011) for x in [-.200 + .0078 * i for i in range(10)]], M['trim'], 6, 'vents')); O.append(bars([([S(u, .985) + Vector((0, 0, .0004)) for u in [ux(lerp(.21, -.26, i / 24), s) for i in range(25)]], .0008) for s in (1, -1)], mat('v-seam', '#4E7A22'), 5, 'gutter'))
    return bake(O, name)
# ------------------------------------------------------------------ motorbike with a delivery box
def motorbike(c='#D9402F', rider=True, name='motorbike'):
    M = mats(); pm = mat(f'v-paint-{c}', c, rough=.26, coat=1, coat_rough=.04, ao=.45, ao_dist=.03); r = .0150; O = []; xf, xr = .0400, -.0360; src = wheel(r, .0085, M, 6, 36)
    for x in (xf, xr): a = src.copy(); link(a); put(a, (x, 0, r)); O.append(a); b = src.copy(); link(b); put(b, (x, 0, r), True); O.append(b)
    retire(src); S = lambda L: [[Vector((x + dx * .5, y * w, z + h * k)) for y, k, dx in [(math.cos(a), math.sin(a), 0) for a in [i / 24 * TAU for i in range(24)]]] for x, z, w, h in L]
    O.append(loft(S([(-.056, .0385, .0010, .0010), (-.052, .0385, .0058, .0040), (-.036, .0350, .0088, .0078), (-.016, .0300, .0082, .0090), (.002, .0270, .0070, .0078), (.012, .0300, .0060, .0066), (.016, .0320, .0020, .002)]), pm, name='tail', sm=70)); O.append(loft(S([(.006, .0225, .0012, .001), (.004, .0230, .0070, .0070), (-.010, .0205, .0082, .0085), (-.022, .0195, .0070, .0070), (-.026, .0195, .001, .001)]), M['trim'], name='engine', sm=70)); O.append(loft(S([(.018, .0455, .001, .001), (.016, .0450, .0075, .0062), (.006, .0445, .0098, .0082), (-.006, .0430, .0090, .0070), (-.012, .0420, .002, .002)]), pm, name='tank', sm=70)); O.append(loft(S([(-.004, .0445, .001, .001), (-.008, .0445, .0078, .0036), (-.022, .0440, .0096, .0042), (-.040, .0465, .0090, .0038), (-.050, .0480, .0064, .0028), (-.053, .0480, .001, .001)]), M['seat'], name='seat', sm=70))
    O.append(bars([([(xf, s * .0062, r), (.0290, s * .0062, .0420), (.0250, s * .0060, .0530)], .0018) for s in (1, -1)] + [([(xr, s * .0068, r), (-.012, s * .0060, .0200)], .0019) for s in (1, -1)] + [([(xr + .004, .0080, .018), (-.026, .0074, .0360)], .0015), ([(.004, 0, .0400), (.024, 0, .0500)], .0032)], M['chrome'], 10, 'fork')); O.append(bars([([(.018, -.0230, .0590), (.0215, -.0130, .0610), (.0250, 0, .0560), (.0215, .0130, .0610), (.018, .0230, .0590)], .0014)], M['trim'], 10, 'bar')); O.append(bars([([(.0172, s * .0238, .0588), (.0202, s * .0150, .0608)], .0023) for s in (1, -1)], M['rubber'], 10, 'grips'))
    O.append(bars([([(-.004, -.0085, .0150), (-.020, -.0098, .0120), (-.040, -.0105, .0170), (-.054, -.0105, .0230)], [.0016, .0020, .0027, .0030])], M['chrome'], 14, 'pipe')); O.append(bars([([Vector((x + r * 1.18 * math.cos(a), 0, r + r * 1.18 * math.sin(a))) for a in [lerp(a0, a1, i / 14) for i in range(15)]], .0028) for x, a0, a1 in ((xf, .5, 2.5), (xr, 1.0, 2.9))], pm, 10, 'guards'))
    O.append(balls([((.0330, 0, .0500), .0066)], 0, M['head'], 'lamp', 3)); O.append(lathe([(.0066, 0), (.0078, .002), (.0072, .009), (.004, .013), (.0, .014), (0, .010), (.0055, .008)], pm, 32)); at(O[-1], (.0345, 0, .0500), (0, math.radians(-90), 0)); O.append(balls([((-.0570, 0, .0400), .0030)], 0, M['tail'], 'tail', 2)); O += [balls([((.0205 + .001, s * .0215, .0690), .0044) for s in (1, -1)], 0, M['trim'], 'mirrors', 2), bars([([(.0200, s * .0160, .0610), (.0210, s * .0210, .0690)], .0008) for s in (1, -1)], M['trim'], 6)]
    O.append(bars([([(-.0345, s * .0085, .0465), (-.0380, s * .0095, .0515), (-.0610, s * .0095, .0515), (-.0625, s * .0060, .0515)], .0013) for s in (1, -1)] + [([(-.0600, s * .0095, .0515), (-.0500, s * .0050, .0400)], .0011) for s in (1, -1)], M['trim'], 8, 'rack'))
    O += [box((.027, .034, .028), (-.0485, 0, .0520), mat('v-box', '#2F9E58', rough=.45, coat=.3), r=.0040, seg=4), bars([([(-.0485 + x, y, z) for x, y in ((-.0138, -.0173), (.0138, -.0173), (.0138, .0173), (-.0138, .0173))], .0008, True) for z in (.0580, .0740)], mat('v-box-tape', '#DDE6DC', rough=.3, coat=.5), 6, 'tape')]
    if rider:
        cl = mat('v-jacket', '#2F6FA8', rough=.75, sheen=.3); jean = mat('v-jeans', '#3B465C', rough=.8, sheen=.3); skin_ = mat('v-skin', '#C98F6B', rough=.5, sss=.2); hel = paint('white', rough=.2, coat=1)
        O.append(loft([[Vector((x + b * math.cos(a), w * math.sin(a), z)) for a in [i / 24 * TAU for i in range(24)]] for x, z, b, w in ((-.0215, .0460, .002, .002), (-.0215, .0465, .0090, .0105), (-.0195, .0560, .0088, .0108), (-.0140, .0690, .0088, .0122), (-.0105, .0780, .0070, .0112), (-.0095, .0815, .0035, .005), (-.0095, .082, .001, .001))], cl, name='torso', sm=70))
        O.append(bars([([(-.0110, s * .0105, .0765), (.0000, s * .0175, .0650), (.0175, s * .0185, .0615)], [.0047, .0041, .0034]) for s in (1, -1)], cl, 14, 'arms')); O.append(pearls([((.0190, s * .0190, .0612), .0040) for s in (1, -1)] + [((-.0085, 0, .0835), .0048)], 0, skin_, 'hands', 4)); O.append(bars([([(-.0200, s * .0062, .0485), (-.0060, s * .0115, .0500), (.0020, s * .0125, .0455), (-.0040, s * .0125, .0320), (-.0060, s * .0120, .0210)], [.0060, .0062, .0056, .0046, .0036]) for s in (1, -1)], jean, 14, 'legs')); O.append(pearls([((-.0035 + t, s * .0122, .0185), .0036) for s in (1, -1) for t in (-.0025, .001, .0045)], 0, M['trim'], 'shoes', 4))
        h = Vector((-.0065, 0, .0945)); O.append(at(blob(.0118, hel, rough=0, sub=4, squash=(1.06, .95, 1.0)), h)); hs = lambda u, v: h + Vector((1.06 * math.cos(lerp(-1.25, 1.25, u)) * math.cos(lerp(-.35, .42, v)), .95 * math.sin(lerp(-1.25, 1.25, u)) * math.cos(lerp(-.35, .42, v)), math.sin(lerp(-.35, .42, v)))) * .0118; O += decal(hs, 0, 1, 0, 1, M['glass'], .0005, .003, (M['trim'], .0006))
    return bake(O, name)
def build():
    G = [bus(), taxi('blue'), taxi('yellow'), sedan(), suv(), mpv(), hatch(), motorbike()]
    for o, (x, y) in zip(G, ((0, .30), (-.16, .10), (.16, .10), (-.16, -.06), (.16, -.06), (-.16, -.22), (.13, -.22), (.32, -.22))): o.location = (x, y, 0); o.rotation_euler = (0, 0, math.pi)
    return G
REVIEW = tune(dict(views=((-32, 26), (35, 24), (150, 26), (0, 60)), close=[(-58, 9, .44, (.10, .86, .44)), (-54, 13, .34, (.17, .46, .17)), (-50, 14, .32, (.66, .14, .20)), (128, 14, .50, (.80, .80, .36))]))
