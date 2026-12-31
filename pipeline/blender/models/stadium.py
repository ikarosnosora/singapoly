"""National Stadium (Singapore Sports Hub), the finish of the marathon. The open end faces -y (the bay), as in the aerial photographs.
What makes it recognisable:
1. One enormous low white dome, a slice of a sphere, with a wide slot cut from the ground at the bay end up over the crown; at the far end it is closed.
2. Two translucent roof leaves lie on top of the dome and slide sideways over the slot: ETFE air cushions blown up between white ribs, meeting on the centre line. The film really lets light through (alpha, two layers), so the trusses and the edge of the slot show faintly from outside and the grid of the ribs falls on the pitch.
3. Trussed ribs in crossing pairs run from the ground ring and converge on the slot; seen as ridges outside and as white lattice inside.
4. The skirt: tier upon tier of horizontal white louvres, rising from the open mouth to a third of the height at the sides, light glowing through.
5. A three-tier bowl of red and white seats, almost all red at the bottom and mostly white at the top, real steps, aisles and a lit concourse between the tiers.
6. Green striped pitch, blue running track, blue finish carpet from the open end, a red finish arch without lettering.

Animation: roof-left / roof-right have their origin on the axis of the dome. open_roof(k) turns them about y: 0 = shut, 1 = parked beside the slot.
It also drives the four soft floodlights that ship with the model (stadium-light-*): full when the roof is shut, down to 40 % when it is open.
roof-shell is the fixed dome with its ribs; lift or hide it to look straight in."""
from kit import *
from facade_soup import *
from facade_soup import _n, _x, _a
R0, HT, BZ = 1.45, .93, .05; RS = (R0 * R0 + HT * HT) / (2 * HT); CZ = BZ + HT - RS          # dome: footprint radius, rise, plinth, sphere radius and centre height
XO, YE = .42, .60          # half width of the slot, and where it ends at the back
PARK = .385                # radians a leaf turns to uncover the slot
sph = lambda x, th, R: (x, math.sqrt(R * R - x * x) * math.cos(th), math.sqrt(R * R - x * x) * math.sin(th) + CZ)
rad = lambda z, R=RS: math.sqrt(max(0, R * R - (z - CZ) ** 2))
up = lambda p: _n((p[0], p[1], p[2] - CZ))
def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def skirt(az): return BZ + .012 + .315 * ease((az - math.radians(17)) / math.radians(52))       # height of the louvres, az = angle from the open end
def open_roof(k, objs=None):
    for o in objs or bpy.data.objects:
        if o.name.split('.')[0] == 'roof-left': o.rotation_euler = (0, -PARK * k, 0)
        if o.name.split('.')[0] == 'roof-right': o.rotation_euler = (0, PARK * k, 0)
        if o.type == 'LIGHT' and 'full' in o: o.data.energy = o['full'] * (1 - .60 * ease(k))

def sweep(s, P, U, w, h, m, ch=.003, loop=False, caps=True):
    """chamfered bar along a path; U = the direction of its thickness h at every point"""
    n = len(P); A, B = [], []
    for i in range(n):
        a, b = P[(i - 1) % n if loop else max(0, i - 1)], P[(i + 1) % n if loop else min(n - 1, i + 1)]; t = _n(_a(b, (-1, a))); u = U[i]; x = _n(_x(t, u)); u = _n(_x(x, t)); x2, u2 = w / 2, h / 2; q = lambda i_, j_: _a(P[i], (i_, x), (j_, u))
        A.append([q(-x2 + ch, u2), q(x2 - ch, u2), q(x2, u2 - ch), q(x2, -u2 + ch), q(x2 - ch, -u2), q(-x2 + ch, -u2), q(-x2, -u2 + ch), q(-x2, u2 - ch)]); g = lambda v, k: tuple(k * c for c in v); B.append([u, u, x, x, g(u, -1), g(u, -1), g(x, -1), g(x, -1)])
    for i in range(n if loop else n - 1): j = (i + 1) % n; s.strip(A[i][::-1], A[j][::-1], B[i][::-1], B[j][::-1], m, True)
    if caps and not loop: s.poly(A[0], m); s.poly(A[-1][::-1], m)
def geo(p, q, R, n):
    """shortest line on the sphere"""
    a, b = up(p), up(q); w = math.acos(max(-1, min(1, sum(i * j for i, j in zip(a, b))))); return [_a((0, 0, CZ), (R * math.sin(w * (1 - i / n)) / math.sin(w), a), (R * math.sin(w * i / n) / math.sin(w), b)) for i in range(n + 1)]
def truss(s, P, m, d=.045, w=.020, r=.0026, k=2):
    """three-chord lattice hung under a path"""
    U = [up(p) for p in P]; T = [_n(_a(P[min(i + 1, len(P) - 1)], (-1, P[max(i - 1, 0)]))) for i in range(len(P))]; X = [_x(t, u) for t, u in zip(T, U)]; A = [_a(p, (w / 2, x)) for p, x in zip(P, X)]; B = [_a(p, (-w / 2, x)) for p, x in zip(P, X)]; C = [_a(p, (-d, u)) for p, u in zip(P, U)]
    for L in (A, B, C):
        for a, b in zip(L, L[1:]): s.rod(a, b, r, m, 5, caps=False)
    for i in range(0, len(P) - 1): a, b = (A[i], B[i]); s.rod(a, C[i + 1], r * .6, m, 4, caps=False); s.rod(b, C[i + 1], r * .6, m, 4, caps=False); s.rod(C[i], A[i + 1], r * .6, m, 4, caps=False); s.rod(a, b, r * .6, m, 4, caps=False)

te_ = lambda x: math.acos(YE / math.sqrt(RS * RS - x * x))
def ribs():
    """the crossing ribs of the dome: [(side, path on the skin)]"""
    def target(v):
        if v < YE: return sph(XO, math.acos(max(-1.18, v) / math.sqrt(RS * RS - XO * XO)), RS)
        x = XO - (v - YE) * .95; return sph(x, te_(x), RS)
    for g in (-1, 1):
        for deg in (30, 48, 66, 84, 102, 120, 138, 156, 174):
            a = math.radians(deg); r = rad(BZ); f = (r * math.sin(a), -r * math.cos(a), BZ)
            for off in (-.46, .46):
                if deg == 30 and off < 0: continue
                yield g, [(g * x, y, z) for x, y, z in geo(f, target(-math.cos(a) * .98 + off), RS + .006, 30)]
def dome(M):
    s = Soup(3); T = .020; Ri = RS - T; sk, un, wh, st = M['skin'], M['under'], M['white'], M['truss']
    def low(x, front):      # angle where the dome meets the top of the louvres
        a, b = math.pi / 2, (math.pi if front else 0)
        for _ in range(40):
            m = (a + b) / 2; p = sph(x, m, RS)
            if p[2] > skirt(math.atan2(abs(x), -p[1])): a = m
            else: b = m
        return a
    xm = math.sqrt(RS * RS - (skirt(math.pi / 2) - CZ) ** 2) - .0005; NX, NT = 30, 72
    def sheet(xs, t0, t1, rot):
        for R, m, sg in ((RS, sk, 1), (Ri, un, -1)):
            G = []
            for i, x in enumerate(xs):
                a, b = t0(x), t1(x); row = []
                for j in range(NT + 1): p = sph(x, a + (b - a) * j / NT, R); k = s.v(p, tuple(sg * c for c in up(p))); s.UV[k] = ((a + (b - a) * j / NT) / math.pi, i / len(xs)); row.append(k)
                G.append(row)
            for i in range(len(xs) - 1):
                for j in range(NT): q = (G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]); s.f(q if sg > 0 else q[::-1], m)
    te = lambda x: math.acos(YE / math.sqrt(RS * RS - x * x))
    for g in (1, -1): X = [g * (XO + (xm - XO) * math.sin(math.pi / 2 * i / NX)) for i in range(NX + 1)]; sheet(X if g > 0 else X[::-1], lambda x: low(x, False), lambda x: low(x, True), 0)
    sheet([-XO + 2 * XO * i / 16 for i in range(17)], lambda x: low(x, False), te, 0)
    # trim along the lower edge: from the mouth right round the back to the other side of the mouth
    N = 220; E = []
    for i in range(N + 1):
        a = math.radians(17) + (TAU - 2 * math.radians(17)) * i / N; z = skirt(a if a < math.pi else TAU - a); r = rad(z); E.append((r * math.sin(a), -r * math.cos(a), z))
    sweep(s, [_a(p, (.002, up(p))) for p in E], [up(p) for p in E], .020, .032, wh, .004)
    # frame of the slot: two great arches from the ground, tied by the arch at the back
    a0 = max(math.pi / 2, math.pi - math.asin(max(-1, (BZ - CZ) / math.sqrt(RS * RS - XO * XO))))
    for g in (-1, 1):
        P = [sph(g * XO, te(XO) + (a0 - te(XO)) * i / 64, RS - .006) for i in range(65)]; sweep(s, P, [up(p) for p in P], .040, .050, wh, .007); truss(s, [_a(p, (-.035, up(p)), (.010 * g, (1, 0, 0))) for p in P[::1]], st, .055, .030, .0034)
        s.box((.085, .10, .05), (*P[-1][:2], BZ), M['stone'], .010)
    P = [sph(-XO + 2 * XO * i / 24, te(-XO + 2 * XO * i / 24), RS - .004) for i in range(25)]; sweep(s, P, [up(p) for p in P], .034, .044, wh, .006); truss(s, [_a(p, (-.03, up(p))) for p in P], st, .055, .030, .0030)
    for y, d in ((-1.02, .05), (-.52, .055), (.05, .055)):     # light arches that span the opening
        P = []
        for i in range(29): x = -XO + 2 * XO * i / 28; P.append(sph(x, math.acos(y / math.sqrt((RS - .03) ** 2 - x * x)), RS - .03))
        truss(s, P, wh, d, .034, .0032)
    # crossing ribs: ridges on the skin that run on over the louvres to the ground, lattices below
    for g, P in ribs():
        sweep(s, P, [up(p) for p in P], .0135, .014, wh, .004); D = [_a(p, (-.034, up(p))) for p in P if p[2] > .40]; truss(s, D, st, .045, .020, .0025)
        for p in D[2:-1:3]: u = up(p); c = _a(p, (-.055, u)); s.rod(c, _a(c, (-.008, u)), .0062, M['lamp'], 10)
    return s
def louvres(M):
    s = Soup(4); N = 200; K = 9; zt = skirt(math.pi)
    def meets(z):      # angle at which the centre line of the edge beam passes height z
        lo, hi = math.radians(17), math.pi / 2
        if skirt(lo) >= z: return lo
        for _ in range(40): m = (lo + hi) / 2; lo, hi = (m, hi) if skirt(m) < z else (lo, m)
        return hi
    c, q = math.cos(math.atan2(.6, .8)), math.sin(math.atan2(.6, .8)); w, h, ch = .012, .00375, .0022      # a tilted slat: every corner of its section runs on until it is inside the beam, so the end follows the beam
    SEC = [((-w + ch, h), (0, 1)), ((w - ch, h), (0, 1)), ((w, h - ch), (1, 0)), ((w, -h + ch), (1, 0)), ((w - ch, -h), (0, -1)), ((-w + ch, -h), (0, -1)), ((-w, -h + ch), (-1, 0)), ((-w, h - ch), (-1, 0))]
    for k in range(K):
        z = BZ + .022 + (zt - BZ - .03) * k / K; G, NN = [], []
        for (x, y), (nx, ny) in SEC:
            dr, dz = y * c - x * q, y * q + x * c; a0 = meets(z + dz + .001); r = rad(z) + .004 + dr; A = [a0 + (TAU - 2 * a0) * i / N for i in range(N + 1)]; G.append([(r * math.sin(a), -r * math.cos(a), z + dz) for a in A]); NN.append([(math.sin(a) * (ny * c - nx * q), -math.cos(a) * (ny * c - nx * q), ny * q + nx * c) for a in A])
        for i in range(8): j = (i + 1) % 8; s.strip(G[i], G[j], NN[i], NN[j], M['white'])
    # lit concourse wall behind, floors and columns
    for z0, z1, r0, r1 in ((BZ, .15, 1.335, 1.300), (.165, .255, 1.290, 1.245), (.270, .345, 1.235, 1.185)):
        n = 120; az = math.radians(19)
        for i in range(n):
            a, b = [az + (TAU - 2 * az) * (i + t) / n for t in (.03, .97)]; q = lambda a, r, z: (r * math.sin(a), -r * math.cos(a), z); s.poly([q(a, r0, z0), q(b, r0, z0), q(b, r1, z1), q(a, r1, z1)], M['glass'], wob=.01)
        P = [(math.sin(a) * (r1 + .012), -math.cos(a) * (r1 + .012), z1 + .007) for a in [az + (TAU - 2 * az) * i / N for i in range(N + 1)]]; sweep(s, P, [(0, 0, 1)] * len(P), .07, .013, M['stone'], .003)
    for i in range(60): a = math.radians(22) + (TAU - 2 * math.radians(22)) * i / 59; s.rod((1.385 * math.sin(a), -1.385 * math.cos(a), BZ), (1.30 * math.sin(a), -1.30 * math.cos(a), .27), .0055, M['truss'], 8)
    return s
def leaf(M, g):
    """one sliding half of the roof, built shut; coordinates are relative to the centre of the dome"""
    s = Soup(6); Ro = RS + .050; Ri = Ro - .016; y0, y1 = -1.13, .72; NY, NX = 60, 16; wh = M['white']; fold = lambda y: math.asin((XO + .055) / math.sqrt(Ro * Ro - y * y)); e0 = .004
    P = lambda y, t, R: (g * math.sqrt(R * R - y * y) * math.sin(e0 + (fold(y) - e0) * t), y, math.sqrt(R * R - y * y) * math.cos(e0 + (fold(y) - e0) * t)); Y = [y0 + (y1 - y0) * j / NY for j in range(NY + 1)]
    NB, KY, KX, TX = 26, 8, 8, (0, .34, .67, 1); puff = lambda v: (1 - (2 * v - 1) ** 2) ** .75; B = [(j / NB + v / KY / NB, puff(v / KY)) for j in range(NB) for v in range(KY)] + [(1, 0)]; C = [(TX[k] + (TX[k + 1] - TX[k]) * v / KX, puff(v / KX)) for k in range(3) for v in range(KX)] + [(1, 0)]
    for R, sg, hb in ((Ro - .003, 1, .0105), (Ri + .003, -1, .0060)):      # every bay is a pillow, blown up between the ribs, above and below
        G = [[P(y0 + (y1 - y0) * v, t, R + sg * hb * bv * bt) for t, bt in C] for v, bv in B]; ny, nx = len(G), len(G[0]); I = []
        for j in range(ny):
            row = []
            for i in range(nx):
                u = _a(G[j][min(nx - 1, i + 1)], (-1, G[j][max(0, i - 1)])); w_ = _a(G[min(ny - 1, j + 1)][i], (-1, G[max(0, j - 1)][i])); n = _n(_x(u, w_)); d = sum(a * b for a, b in zip(n, G[j][i])); row.append(s.v(G[j][i], n if d * sg > 0 else tuple(-c for c in n)))
            I.append(row)
        for a, b in zip(I, I[1:]):
            for i in range(nx - 1): s.f((a[i], a[i + 1], b[i + 1], b[i]), M['etfe'])
    W = lambda L, w, h, ch=.003: sweep(s, L, [_n(p) for p in L], w, h, wh, ch)
    for t, w in ((0, .020), (1, .030)): W([P(y, t, Ro - .006) for y in Y], w, .030, .005)
    for y, w in ((y0, .036), (y1, .030)): W([P(y, i / 20, Ro - .006) for i in range(21)], w, .034, .006)
    for j in range(1, 26): y = y0 + (y1 - y0) * j / 26; W([P(y, i / 12, Ro - .001) for i in range(13)], .0052, .010, .0015)       # cushion ribs
    for t in (.34, .67): W([P(y, t, Ro - .001) for y in Y], .0044, .009, .0014)
    for t in (.34, .67): W([P(y, t, Ri - .006) for y in Y[::2]], .009, .012, .002)
    for t in (0.02, .98):      # bogies on the rails
        for y in (-.95, -.45, .05, .55): p = P(y, t, Ri - .012); s.obox(p, (_n(_x(_n(p), (0, 1, 0))), (0, 1, 0), _n(p)), (.010, .022, .009), M['truss'], .002)
    return s

def bowl(t, a):
    """plan of the seating at depth t (0 pitch side, 1 back wall); a = 0 at the open end, turning to +x"""
    ax, ay, n = .55 + .62 * t, .83 + .36 * t, 2.6 - .55 * t; c, q = math.cos(a), math.sin(a); return ax * math.copysign(abs(q) ** (2 / n), q), -ay * math.copysign(abs(c) ** (2 / n), c)
ROWS = [(0, .02 + .415 * i / 13, .085 + .0085 * i) for i in range(13)] + [(1, .485 + .20 * i / 6, .237 + .0110 * i) for i in range(6)] + [(2, .715 + .245 * i / 7, .322 + .0115 * i) for i in range(7)]
def gap(tier): return .19 if tier == 0 else .50      # half width of the opening in each tier at the bay end
def limits(tier, t):
    """angles between which this row exists"""
    lo, hi = 0, math.pi / 2
    for _ in range(40): m = (lo + hi) / 2; lo, hi = (m, hi) if bowl(t, m)[0] < gap(tier) else (lo, m)
    return hi, TAU - hi
AISLES = [math.radians(d) for d in range(24, 340, 14)]
def stands(M):
    s = Soup(8); N = 240; con, dk = M['con'], M['condark']
    for tier in range(3):
        R = [r for r in ROWS if r[0] == tier]; dt = R[1][1] - R[0][1]; dz = R[1][2] - R[0][2]; prof = [(R[0][1] - .010, {0: BZ, 1: R[0][2] - .045, 2: R[0][2] - .040}[tier]), (R[0][1] - .010, R[0][2] + .022), (R[0][1] - .002, R[0][2] + .022), (R[0][1] - .002, R[0][2])]
        for i, (_, t, z) in enumerate(R): prof += [(t + dt, z)] + ([(t + dt, z + dz)] if i < len(R) - 1 else [(t + dt, z + .030), (t + dt + .008, z + .030), (t + dt + .008, z - .05)])
        if tier == 0: prof += [(prof[-1][0], BZ)]
        lim = [limits(tier, min(1, t)) for t, _ in prof]
        for k in range(len(prof) - 1):
            (t0, z0), (t1, z1) = prof[k], prof[k + 1]; A, B, nA = [], [], []
            for i in range(N + 1):
                a, b = lim[k][0] + (lim[k][1] - lim[k][0]) * i / N, lim[k + 1][0] + (lim[k + 1][1] - lim[k + 1][0]) * i / N; p, q = bowl(t0, a), bowl(t1, b); A.append((*p, z0)); B.append((*q, z1))
            if abs(t1 - t0) < 1e-6:
                for i in range(N + 1): p, q = A[max(0, i - 1)], A[min(N, i + 1)]; d = _n((q[0] - p[0], q[1] - p[1], 0)); sg = -1 if z1 > z0 else 1; nA.append((sg * d[1], -sg * d[0], 0))
            else: nA = [(0, 0, 1)] * (N + 1)
            s.strip(A[::-1], B[::-1], nA[::-1], nA[::-1], M['fascia'] if tier and k == 0 else con)
        for side in (0, 1):      # end walls at the open mouth
            P = [(*bowl(t, lim[i][side]), z) for i, (t, z) in enumerate(prof)]
            if tier: P += [P[-1][:2] + (P[0][2],)]
            P = [(p[0], p[1], p[2]) for p in P]; s.poly(P if side else P[::-1], con, (1 if side else -1, 0, 0))
        # parapet rail and glowing ribbon board along the front of the upper tiers
        t, z = prof[1]; l0, l1 = limits(tier, t); L = [bowl(t - .004, l0 + (l1 - l0) * i / N) for i in range(N + 1)]
        if tier: sweep(s, [(x, y, z - .020) for x, y in L], [(0, 0, 1)] * (N + 1), .005, .017, M['ribbon'], .001)
        sweep(s, [(x, y, z + .010) for x, y in L], [(0, 0, 1)] * (N + 1), .0022, .0022, M['steel'], .0005); [s.rod((x, y, z), (x, y, z + .010), .0008, M['steel'], 4, caps=False) for x, y in L[::3]]
        # aisles: a flight of small steps between the blocks of seats
        for a in AISLES:
            if not l0 + .05 < a < l1 - .05: continue
            for _, t, z in R:
                for h, f in ((dz * .5, .0),): p, q = bowl(t + dt * .45, a), bowl(t + dt * 1.0, a); n = _n((q[0] - p[0], q[1] - p[1], 0)); c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); s.box((math.dist(p, q) * 1.0, .022, h), (*c, z), M['step'], .0008, math.atan2(n[1], n[0]))
        # ways out at the head of the aisles: concrete portals with a real opening, warm light only from deep inside, a guard rail in front
        if tier < 2:
            for a in AISLES:
                if not l0 + .05 < a < l1 - .05: continue
                z = R[-1][2]; f, e = bowl(R[-2][1] + dt * .55, a), bowl(R[-1][1] + dt, a); n = _n((e[0] - f[0], e[1] - f[1], 0)); t = (-n[1], n[0], 0); dp = math.dist(f, e); g = lambda x, y, h: (f[0] + n[0] * x + t[0] * y, f[1] + n[1] * x + t[1] * y, z + h); AX = (n, t, (0, 0, 1)); W2, H2, th, bk, ld = .0168, .0385, .0050, dp + .0072, .0105      # it stands on a landing in front of the back wall, the wall itself closes the passage
                for y in (-1, 1): s.obox(g(bk / 2, y * (W2 - th / 2), (H2 - dz) / 2), AX, (bk / 2, th / 2, (H2 + dz) / 2), M['portal'], .0010)
                s.obox(g(bk / 2 - .0012, 0, H2 - .0032), AX, (bk / 2 + .0020, W2 + .0014, .0038), M['portal'], .0013); s.obox(g((dp - ld) / 2, 0, -dz), AX, ((dp + ld) / 2, W2 - .0006, dz + .0014), con, .0008)
                q_ = [g(dp - .0012, y * (W2 - th + .0004), h) for y, h in ((1, .0014), (-1, .0014), (-1, H2 - .0066), (1, H2 - .0066))]; s.poly(q_, M['glow'], tuple(-c for c in n)); s.obox(g(dp * .66, 0, H2 - .0076), AX, (.0018, W2 - th - .0035, .0008), M['doorlamp'], .0002); s.obox(g(dp - .0016, 0, H2 * .40), AX, (.0005, .0006, H2 * .39), M['condark'], .0001)
                for y in (-1, 1): s.rod(g(-ld + .001, y * .0140, 0), g(-ld + .001, y * .0140, .0135), .0009, M['steel'], 6); [s.rod(g(-ld + .001, y * .0140, h), g(.0005, y * .0140, h), .0008, M['steel'], 6) for h in (.0072, .0132)]
                [s.rod(g(-ld + .001, -.0140, h), g(-ld + .001, .0140, h), .0008, M['steel'], 6) for h in (.0072, .0132)]
    # the back of the lower tier faces arriving runners at the open end: glazed doors between fins, a red belt, planting along the top
    t = ROWS[12][1] + .415 / 13 + .008; zt = ROWS[12][2] + .030; l0, l1 = limits(0, t); q = s.q
    for g in (0, 1):
        A = [l0 + .012 + (math.radians(40) - l0) * i / 9 for i in range(10)]; A = A if g == 0 else [TAU - a for a in A][::-1]
        for a, b in zip(A, A[1:]):
            p, r = bowl(t, b), bowl(t, a); f = frame(p, r, BZ, zt)
            if f.n[0] * p[0] + f.n[1] * p[1] < 0: f = frame(r, p, BZ, zt)
            s.bar(f, .006, f.w - .006, .006, .070, -.004, .0035, M['glass'], .001); s.bar(f, f.w / 2 - .0015, f.w / 2 + .0015, .006, .070, 0, .0050, M['white'], .0005); s.bar(f, -.004, .004, 0, zt - BZ - .004, -.002, .012, M['white'], .002); s.bar(f, 0, f.w, .080, .104, -.002, .0045, M['red'], .001); s.bar(f, -.002, f.w + .002, zt - BZ - .006, zt - BZ + .004, -.010, .010, M['white'], .002)
            s.bar(f, -.003, f.w + .003, zt - BZ + .001, zt - BZ + .013, -.026, .008, M['white'], .003); n = max(5, round(f.w / .0095))      # one long planter: an unbroken hedge, stems trailing over the front
            for k in range(n): c = f.p(f.w * (k + .5) / n, zt - BZ + .014 + q.uniform(0, .003), -.009 + q.uniform(-.004, .004)); s.bush(c, q.uniform(.0140, .0190), [q.choice(M['leaf']), M['leaf'][0]], 72, M['leaf'][1])
            for k in range(round(n * .8)):
                if q.random() < .75: s.vine(f.p(f.w * q.uniform(.02, .98), zt - BZ + .015, .004), q.uniform(.016, .046), [q.choice(M['leaf']), M['leaf'][0]], f.n, .0072, .0050)
            for k in range(2): s.fern(f.p(f.w * (k + q.uniform(.2, .8)) / 2, zt - BZ + .018, -.008), .034, [M['leaf'][0], M['leaf'][3]], 9)
    # concourse behind the lower tier: warm wall and columns seen between the tiers
    l0, l1 = limits(1, .52); L = [bowl(.52, l0 + (l1 - l0) * i / N) for i in range(N + 1)]; d = []
    for i in range(N + 1): p, q = L[max(0, i - 1)], L[min(N, i + 1)]; v = _n((q[0] - p[0], q[1] - p[1], 0)); d.append((-v[1], v[0], 0))
    s.strip([(x, y, .185) for x, y in L][::-1], [(x, y, .248) for x, y in L][::-1], d[::-1], d[::-1], M['glow'])
    for i in range(0, N, 4): x, y = bowl(.478, l0 + (l1 - l0) * i / N); s.rod((x, y, .180), (x, y, .238), .0042, con, 6, caps=False)
    return s
def seats(M):
    """thousands of tip-up shells: rounded back, dished seat"""
    s = Soup(12); q = s.q; W = .0162; mats_ = (M['red'], M['seatwhite'])
    for tier, t, z in ROWS:
        dt = {0: .415 / 13, 1: .20 / 6, 2: .245 / 7}[tier]; l0, l1 = limits(tier, t); n = 1400; P = [bowl(t + dt * .62, l0 + (l1 - l0) * i / n) for i in range(n + 1)]; acc = 0; nxt = W; al = [a for a in AISLES if l0 + .05 < a < l1 - .05]; share = {0: .10 + .16 * (t / .435), 1: .52, 2: .72}[tier]
        for i in range(1, n + 1):
            acc += math.dist(P[i], P[i - 1])
            if acc < nxt: continue
            k_ = (acc - nxt) / math.dist(P[i], P[i - 1]); nxt += W; a = l0 + (l1 - l0) * (i - k_) / n; x, y = P[i][0] + (P[i - 1][0] - P[i][0]) * k_, P[i][1] + (P[i - 1][1] - P[i][1]) * k_; tx, ty, _ = _n((P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1], 0)); rr = math.hypot(x, y)
            if any(abs(a - b) * rr < .017 for b in al) or a - l0 < .012 or l1 - a < .012: continue
            f = (-ty, tx, 0) if (-ty * x + tx * y) < 0 else (ty, -tx, 0); e = (tx, ty, 0); dep = min(.0115, .55 * math.dist(bowl(t, a), bowl(t + dt, a))); h = .0135; w = W * .42; m = mats_[q.random() < share]; o = (x, y, z + .004); g = lambda u, v, k: _a(o, (u, e), (v, f), (k, (0, 0, 1)))
            r = .30; B = [(-w, 0), (w, 0), (w, h * (1 - r)), (w * .55, h), (-w * .55, h), (-w, h * (1 - r))]; n1 = _n(_a(f, (.25, (0, 0, 1)))); n2 = tuple(-c for c in f); F = [g(u, -.0008 - k * .16, k) for u, k in B]; K = [g(u, -.0034 - k * .16, k) for u, k in B]; flip = _x(e, (0, 0, 1)); sg = sum(i * j for i, j in zip(flip, f)) > 0
            s.poly(F if sg else F[::-1], m, n1); s.poly(K[::-1] if sg else K, m, n2)
            for j in range(1, 5): c, d = j, j + 1; un = [(1, 0), (.75, .7), (0, 1), (-.75, .7), (-1, 0)][j - 1]; nn = _n(_a((0, 0, 0), (un[0], e), (un[1], (0, 0, 1)))); s.poly([F[c], K[c], K[d], F[d]] if sg else [F[d], K[d], K[c], F[c]], m, nn)
            S = [g(-w, -.001, .0045), g(w, -.001, .0045), g(w, dep, .0052), g(-w, dep, .0052)]; s.poly(S if sum(c * d for c, d in zip(_x(e, f), (0, 0, 1))) > 0 else S[::-1], m, (0, 0, 1)); S2 = [g(-w, dep, .0052), g(w, dep, .0052), g(w * .9, dep - .001, .0005), g(-w * .9, dep - .001, .0005)]; s.poly(S2[::-1] if sg else S2, m, f)
    return s

def loop(L, R, n=48):
    """running-track outline: two straights of half length L joined by half circles of radius R"""
    return [(R * math.cos(a), L + R * math.sin(a)) for a in [math.pi * i / n for i in range(n + 1)]] + [(R * math.cos(a), -L + R * math.sin(a)) for a in [math.pi + math.pi * i / n for i in range(n + 1)]]
def field(M):
    s = Soup(14); z = BZ; q = s.q; Lf = .33; flat = lambda P, m, h: s.poly([(x, y, z + h) for x, y in P], m, (0, 0, 1)); P = [bowl(.02, i / 200 * TAU) for i in range(200)]; flat(P if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(200)) > 0 else P[::-1], M['floor'], .001)
    r0, dr, nl = .335, .0205, 6; r1 = r0 + dr * nl; flat(loop(Lf, r1 + .012), M['trackedge'], .003); flat(loop(Lf, r1), M['track'], .004)
    def line(R, w, h=.0052): a, b = loop(Lf, R + w / 2), loop(Lf, R - w / 2); s.strip([(x, y, z + h) for x, y in a], [(x, y, z + h) for x, y in b], [(0, 0, 1)] * len(a), [(0, 0, 1)] * len(a), M['line'], True)
    for k in range(nl + 1): line(r0 + dr * k, .0017)
    flat(loop(Lf, r0 - .004), M['dzone'], .0050); g0, g1 = -.40, .52; px = .275
    G = [(x, y) for x, y in loop(Lf, r0 - .016)]; A = [(max(-.31, min(.31, x)), max(g0 - .03, min(g1 + .03, y))) for x, y in G]; flat(A, M['grass'][1], .0062)
    n = 12
    for i in range(n): a, b = g0 + (g1 - g0) * i / n, g0 + (g1 - g0) * (i + 1) / n; flat([(-px, a), (px, a), (px, b), (-px, b)], M['grass'][i % 2], .0070)
    def ln(x0, y0, x1, y1, w=.0028): d = _n((x1 - x0, y1 - y0, 0)); nx, ny = -d[1] * w / 2, d[0] * w / 2; ex, ey = d[0] * w / 2, d[1] * w / 2; flat([(x0 - nx - ex, y0 - ny - ey), (x0 + nx - ex, y0 + ny - ey), (x1 + nx + ex, y1 + ny + ey), (x1 - nx + ex, y1 - ny + ey)][::-1], M['line'], .0078)
    def arc(cx, cy, r, a0, a1, k=40): [ln(cx + r * math.cos(a0 + (a1 - a0) * i / k), cy + r * math.sin(a0 + (a1 - a0) * i / k), cx + r * math.cos(a0 + (a1 - a0) * (i + 1) / k), cy + r * math.sin(a0 + (a1 - a0) * (i + 1) / k)) for i in range(k)]
    x0, y0, y1 = px - .015, g0 + .015, g1 - .015; cy = (y0 + y1) / 2
    for a, b, c, d in ((-x0, y0, x0, y0), (-x0, y1, x0, y1), (-x0, y0, -x0, y1), (x0, y0, x0, y1), (-x0, cy, x0, cy)): ln(a, b, c, d)
    arc(0, cy, .075, 0, TAU, 56); arc(0, cy, .004, 0, TAU, 8)
    for e, sg in ((y0, 1), (y1, -1)):
        for w, d in ((.150, .125), (.070, .045)): ln(-w, e, -w, e + sg * d); ln(w, e, w, e + sg * d); ln(-w, e + sg * d, w, e + sg * d)
        arc(0, e + sg * .090, .062, *((math.asin(.035 / .062), math.pi - math.asin(.035 / .062)) if sg > 0 else (math.pi + math.asin(.035 / .062), TAU - math.asin(.035 / .062))), 20); gw, gh = .034, .026; b = e - sg * .022
        for x in (-gw, gw): s.rod((x, e, z), (x, e, z + gh), .0016, M['white'], 8); s.rod((x, e, z + gh), (x, b, z + .002), .0006, M['white'], 5)
        s.rod((-gw, e, z + gh), (gw, e, z + gh), .0016, M['white'], 8); [s.rod((-gw + 2 * gw * i / 12, e, z + gh), (-gw + 2 * gw * i / 12, b, z + .002), .0003, M['white'], 3, caps=False) for i in range(13)]; [s.rod((-gw, e + (b - e) * i / 6, z + gh * (1 - i / 6)), (gw, e + (b - e) * i / 6, z + gh * (1 - i / 6)), .0003, M['white'], 3, caps=False) for i in range(7)]
    # low boards round the arena, plain red and white
    N = 92
    for i in range(N):
        a, b = [(i + t) / N * TAU for t in (.02, .98)]; p, r = bowl(-.045, a), bowl(-.045, b)
        if abs(p[0]) < .20 and p[1] < 0: continue
        s.beam((*p, z + .013), (*r, z + .013), .004, .024, M['red'] if i % 3 else M['white'], .001)
    # finish carpet from the open end, fences, checkered line
    c0, c1, cw = -1.472, -.425, .150; flat([(-cw - .008, c0), (cw + .008, c0), (cw + .008, c1), (-cw - .008, c1)], M['line'], .0084); flat([(-cw, c0), (cw, c0), (cw, c1), (-cw, c1)], M['carpet'], .0092)
    for k in (-1, 1): flat([(k * .05 - .0012, c0), (k * .05 + .0012, c0), (k * .05 + .0012, -.60), (k * .05 - .0012, -.60)], M['line'], .0098)
    for i in range(20):
        for j in range(3): flat([(-cw + 2 * cw * (i + d) / 20, -.575 + .015 * (j + e)) for d, e in ((0, 0), (1, 0), (1, 1), (0, 1))], M['ink'] if (i + j) % 2 else M['line'], .0100)
    for sx in (-1, 1):
        for i in range(12):
            y = -1.44 + i * .070; x = sx * (cw + .022)
            if y > -.60: break
            s.box((.0022, .064, .0022), (x, y, z + .038), M['steel'], .0006); s.box((.0022, .064, .0018), (x, y, z + .006), M['steel'], .0006); [s.box((.0018, .0018, .040), (x, y - .031 + .062 * k / 9, z), M['steel'], .0004) for k in range(10)]; [s.box((.022, .0024, .0018), (x, y + e, z), M['steel'], .0004) for e in (-.024, .024)]
    return s
def arch(M):
    """the red finish gantry: two boxed legs, a deep beam with a raised crown, blank panels, a blank lit clock"""
    s = Soup(16); w, d, h, b = .185, .046, .180, .058; rd = M['gantry']; wh = M['white']
    c_ = .058; rf = .0065; X = w + .056; top = h + b * .72; O_ = []      # outline as (x, z, outward normal): straight runs, true arcs with exact normals, one smooth crown
    fil = lambda cx, cy, a0: [(cx + rf * math.cos(a), cy + rf * math.sin(a), math.cos(a), math.sin(a)) for a in [a0 + math.pi / 2 * i / 8 for i in range(9)]]; NA = 40
    O_ += fil(-X + rf, rf, math.pi) + fil(-w - rf, rf, math.pi * 1.5)
    O_ += [(-w + c_ - c_ * math.cos(a), h - c_ + c_ * math.sin(a), math.cos(a), -math.sin(a)) for a in [math.pi / 2 * i / NA for i in range(NA + 1)]] + [(w - c_ + c_ * math.sin(a), h - c_ + c_ * math.cos(a), -math.sin(a), -math.cos(a)) for a in [math.pi / 2 * i / NA for i in range(NA + 1)]]
    O_ += fil(w + rf, rf, math.pi) + fil(X - rf, rf, math.pi * 1.5)
    for i in range(97):
        a = math.pi * (.5 - .5 * math.cos(math.pi * i / 96)); S_, C_ = max(1e-9, math.sin(a)), math.cos(a); nn = (1, 0) if i == 0 else (-1, 0) if i == 96 else _n((.034 * .8 * S_ ** -.2 * C_, X * S_, 0))[:2]; O_.append((X * C_, top + .034 * (S_ ** .8 if 0 < i < 96 else 0), *nn))
    r = .006; off = lambda t: [(x - nx * t, y - ny * t, nx, ny) for x, y, nx, ny in O_]; P = off(0); Q = off(r); V = lambda x, y, k: (x, k, y); n = len(P)
    for sg in (-1, 1):
        A = [i / 6 * math.pi / 2 for i in range(7)]; L = [([V(x, y, sg * (d / 2 - r + r * math.sin(a))) for x, y, _, _ in off(r - r * math.cos(a))], [_n((nx * math.cos(a), sg * math.sin(a), ny * math.cos(a))) for _, _, nx, ny in O_]) for a in A]
        for (p0, n0), (p1, n1) in zip(L, L[1:]): s.strip(p0, p1, n0, n1, rd, True)
        s.face([V(x, y, sg * d / 2) for x, y, _, _ in Q], rd, (0, sg, 0))
        f = frame((-1, -d / 2), (1, -d / 2), 0, 1) if sg < 0 else frame((1, d / 2), (-1, d / 2), 0, 1); c = 1
        for x in (-1, 1): s.bar(f, c + x * (w + .028) - .020, c + x * (w + .028) + .020, .016, h - .012, 0, .0022, M['gantry2'], .001); s.bar(f, c + x * (w + .028) - .020, c + x * (w + .028) + .020, h + .004, h + .010, 0, .003, wh, .001)
        s.bar(f, c - w + .012, c + w - .012, h + .010, h + .013, 0, .003, wh, .001); s.bar(f, c - w + .012, c + w - .012, h + .058, h + .061, 0, .003, wh, .001); s.bar(f, c - .052, c + .052, h + .018, h + .052, -.004, .007, M['ink'], .002); s.bar(f, c - .046, c + .046, h + .023, h + .047, 0, .0085, M['clock'], .001)
        for x in (-1, 1): [s.bar(f, c + x * (.085 + .022 * i) - .0035, c + x * (.085 + .022 * i) + .0035, h + .022, h + .048, 0, .0025, wh, .001) for i in range(4)]
    s.strip([V(x, y, d / 2 - r) for x, y, _, _ in P], [V(x, y, -d / 2 + r) for x, y, _, _ in P], [(a, 0, b_) for _, _, a, b_ in P], [(a, 0, b_) for _, _, a, b_ in P], rd, True)
    for x in (-1, 1): s.box((.080, .078, .010), (x * (w + .028), 0, 0), M['ink'], .003); [s.rod((x * (w + .028 + .018 * k), 0, h + .070), (x * (w + .028 + .018 * k), 0, h + .125), .0014, M['steel'], 6) for k in (-1, 1)]
    for i, x in enumerate((-w - .046, -w - .010, w + .010, w + .046)):      # small plain pennants on the corners
        m = (M['gantry'], wh)[i % 2]; P = [[(x + .030 * u, .004 * math.sin(u * 5 + i), h + .120 - .020 * v) for u in [k / 6 for k in range(7)]] for v in (0, 1)]; s.strip(P[1], P[0], [(0, -1, 0)] * 7, [(0, -1, 0)] * 7, m)
    return s
def ground(M):
    s = Soup(18); q = s.q; ci = lambda r, n=160: Outline([(r * math.cos(i / n * TAU), r * math.sin(i / n * TAU)) for i in range(n)], .001, 1)
    s.prism(ci(1.505), 0, BZ - .018, M['stone'], .008); s.prism(ci(1.485), BZ - .03, BZ, M['pave'], .005)
    for r in (1.40, 1.45): P = [(r * math.cos(i / 160 * TAU), r * math.sin(i / 160 * TAU), BZ + .0004) for i in range(160)]; sweep(s, P, [(0, 0, 1)] * 160, .003, .0008, M['joint'], .0002, True)
    for i in range(90): a = i / 90 * TAU; s.beam((1.36 * math.cos(a), 1.36 * math.sin(a), BZ + .0004), (1.478 * math.cos(a), 1.478 * math.sin(a), BZ + .0004), .0022, .0008, M['joint'], .0002)
    for i in range(46):     # planting between the feet of the ribs
        a = math.radians(24) + (TAU - 2 * math.radians(24)) * (i + .5) / 46; x, y = 1.448 * math.sin(a), -1.448 * math.cos(a)
        tx, ty = math.cos(a), math.sin(a); L = .062; o = Outline([(x + tx * u + math.sin(a) * v, y + ty * u - math.cos(a) * v) for u, v in ((-L / 2, .013), (L / 2, .013), (L / 2, -.013), (-L / 2, -.013))], .008, 5); s.parapet(o, BZ, .007, .003, M['white'], M['soil'], .0014, -.004)
        for k in range(7): u = (k - 3) * .0082; v = q.uniform(-.004, .004); s.bush((x + tx * u + math.sin(a) * v, y + ty * u - math.cos(a) * v, BZ + .009), q.uniform(.0125, .0185) * (1 - .035 * abs(k - 3)), [q.choice(M['leaf']), M['leaf'][0]], 70, M['leaf'][1])
        if i % 2: s.fern((x + tx * q.uniform(-.015, .015), y + ty * q.uniform(-.015, .015), BZ + .012), .034, [M['leaf'][3], M['leaf'][0]], 10)
    for sx in (-1, 1):       # glowing floor tiles that lead to the mouth, lamps and plain red and white flags
        for j in range(5):
            for k in range(3): x, y = sx * (.225 + .040 * k), -1.40 + j * .060; s.box((.034, .052, .0025), (x, y, BZ), M['tile'], .0008)
        for k, (x, y) in enumerate(((.40, -1.415), (.52, -1.375), (.64, -1.32))):
            s.rod((sx * x, y, BZ), (sx * x, y, BZ + .21), .0026, M['steel'], 8); m = (M['red'], M['white'], M['red'])[k]; P = [[(sx * x + .062 * u, y + .008 * math.sin(u * 6 + k), BZ + .205 - .040 * v - .006 * u) for u in [i / 10 for i in range(11)]] for v in (0, 1)]; s.strip(P[1], P[0], [(0, -1, 0)] * 11, [(0, -1, 0)] * 11, m)
    return s
SCREEN = (0, .868, .428)       # clear of every truss and lamp behind it
def screen(M):
    """blank video wall in front of the closed end, tipped a little towards the pitch, hung from the lower chords of the trusses above it"""
    s = Soup(20); f = frame((-.17, 0), (.17, 0), 0, .10); tilt = math.radians(5); N0 = (0, -math.cos(tilt), -math.sin(tilt)); 
    class Tip:      # the frame of the wall, leaning
        w, h, u, n = .34, .12, (1, 0, 0), N0
        p = staticmethod(lambda u, v, d=0.: _a((-.17 + u, 0, 0), (v, (0, -math.sin(tilt), math.cos(tilt))), (d, N0)))
    t = Tip; bar = lambda u0, u1, v0, v1, d0, d1, m, ch: s.obox(t.p((u0 + u1) / 2, (v0 + v1) / 2, (d0 + d1) / 2), (t.u, (0, -math.sin(tilt), math.cos(tilt)), t.n), (abs(u1 - u0) / 2, abs(v1 - v0) / 2, abs(d1 - d0) / 2), m, ch)
    bar(0, .34, 0, .120, -.018, 0, M['ink'], .004); bar(.010, .330, .010, .110, 0, .002, M['screen'], .001)
    for u in (.04, .13, .21, .30): bar(u - .004, u + .004, .006, .114, -.026, -.016, M['truss'], .001)
    for v in (.02, .10): bar(.02, .32, v - .003, v + .003, -.030, -.024, M['truss'], .001)
    C = [_a(p, (-.079, up(p)), (-1, SCREEN)) for _, P in ribs() for p in [_a((0, 0, 0), (1 - k / 6, a), (k / 6, b)) for a, b in zip(P, P[1:]) for k in range(6)] if p[2] > .5 and p[1] > .5]
    for x in (-.135, -.05, .05, .135):
        a = t.p(.17 + x, .117, -.012); c = min(C, key=lambda c: (c[0] - a[0]) ** 2 * 3 + (c[1] - a[1]) ** 2 + (0 if c[2] > a[2] + .02 else 9)); s.rod(a, c, .0016, M['truss'], 8); s.rod(_a(c, (-.004, (1, 0, 0))), _a(c, (.004, (1, 0, 0))), .0044, M['truss'], 10); s.rod(_a(a, (-.004, (0, 0, 1))), _a(a, (.003, (0, 0, 1))), .0040, M['ink'], 10)
    return s
def floods(opened):
    """four soft warm-white floods at the height of the lamp strings, so that red stays red and white stays white under a shut roof. Their full power is kept in o['full']; open_roof dims them"""
    O = []
    for n, loc, to, w, sx, sy in (('left', (-.37, -.02, .73), (-1.0, .05, .26), 2.9, .10, 1.05), ('right', (.37, -.02, .73), (1.0, .05, .26), 2.9, .10, 1.05), ('end', (0, .46, .74), (0, 1.08, .28), 1.5, .55, .10), ('pitch', (0, -.10, .84), (0, -.02, 0), 1.2, .60, .95)):
        o = light('AREA', loc, to, k=w, size=sx, size_y=sy, color=(1, .93, .82)); o.name = o.data.name = f'stadium-light-{n}'; z = (Vector(to) - Vector(loc)).normalized()
        y = Vector((0, 1, 0)) if n in ('left', 'right', 'pitch') else Vector((0, 0, 1)); y = (y - z * y.dot(z)).normalized(); x = y.cross(-z); o.rotation_euler = Matrix((x, y, -z)).transposed().to_euler(); o['full'] = w; o.visible_camera = False; o.data.energy = w; O.append(o)
    return O

def build(opened=.55):
    M = dict(skin=mat('sg-dome', '#E8E4DB', rough=.34, metal=.12, coat=.4, coat_rough=.16, ao=.45, ao_dist=.12, panel=(110, 0, .0011)), under=mat('sg-under', '#94969A', rough=.6, ao=.3), white=mat('sg-white', '#F7F5F0', rough=.36, coat=.35, ao=.45, ao_dist=.06), truss=mat('sg-truss', '#E3E3E0', rough=.4, coat=.2, ao=.3, ao_dist=.05), stone=clay('stone'), pave=clay('#DCD3C5', bump=.04), joint=clay('#B8AD9C', bump=0),
             glass=office('#3A4A52', lit=.85), etfe=mat('sg-etfe', '#F4F9FB', rough=.24, alpha=.42, coat=1., coat_rough=.10, ao=0, glow='#FFF4E0', glow_k=.02, night_glow=.58), portal=mat('sg-portal', '#D3CEC5', rough=.6, ao=.5, ao_dist=.03), doorlamp=lamp('#FFE9BE', glow_k=3, night_glow=8), soil=clay('#6B5540'), con=mat('sg-concrete', '#C4C0B9', rough=.75, ao=.5, ao_dist=.05), condark=mat('sg-dark', '#6E6D6C', rough=.8), fascia=mat('sg-fascia', '#E9E6DF', rough=.5), step=mat('sg-step', '#DEDAD2', rough=.7), steel=metal('#C9CDD0', rough=.32), red=mat('seat-red', '#C6352F', rough=.42, coat=.3, var=.16, ao=.5, ao_dist=.025), seatwhite=mat('seat-white', '#F2EEE7', rough=.42, coat=.3, var=.05, ao=.5, ao_dist=.025),
             ribbon=mat('ribbon', '#E05A4A', rough=.4, glow='#FF8A70', glow_k=.5, night_glow=4), glow=mat('concourse', '#D9B27C', rough=.6, glow='window_warm', glow_k=.35, night_glow=3.2), lamp=lamp('#FFF6E4', glow_k=5, night_glow=14), floor=mat('arena', '#A7A39C', rough=.8, bump=.05), track=mat('track-blue', '#3B76B4', rough=.7, bump=.12, bump_scale=300, ao=.3), trackedge=mat('track-edge', '#2C5A8E', rough=.7), dzone=mat('track-d', '#4F8CC4', rough=.7, bump=.12, bump_scale=300), carpet=mat('carpet', '#2F7FD0', rough=.9, sheen=.3), line=mat('line', '#FBFAF6', rough=.6, ao=0), ink=mat('sg-ink', '#2B2F3A', rough=.45, coat=.2),
             grass=[mat('turf-a', '#8CC15E', rough=.85, sss=.15, bump=.35, bump_scale=220, ao=.3), mat('turf-b', '#76AD4F', rough=.85, sss=.15, bump=.35, bump_scale=220, ao=.3)], gantry=paint('#D23A30', ao=.4, ao_dist=.05), gantry2=paint('#B72C27', ao=.4, ao_dist=.05), clock=mat('clock', '#FFE9B8', rough=.4, glow='#FFE2A0', glow_k=1.1, night_glow=4), tile=mat('light-tile', '#E8E6C4', rough=.3, coat=.5, glow='#F0F0A0', glow_k=.08, night_glow=1.1), screen=mat('screen', '#7FB6D9', rough=.2, coat=.6, glow='#9CCBE8', glow_k=.7, night_glow=2.4), leaf=[leafy(c, var=.2) for c in ('leaf', 'leaf_dark', 'sage', 'leaf_lime')])
    O = [ground(M).done('stadium-ground'), louvres(M).done('stadium-louvres'), stands(M).done('stadium-stands'), seats(M).done('stadium-seats'), field(M).done('stadium-field'), arch(M).done('stadium-arch', (0, -.545, BZ + .008)), screen(M).done('stadium-screen', SCREEN), dome(M).done('roof-shell'), leaf(M, -1).done('roof-left', (0, 0, CZ)), leaf(M, 1).done('roof-right', (0, 0, CZ))] + floods(opened)
    open_roof(opened, O); return O
REVIEW = dict(views=((-22, 20), (30, 34), (150, 18), (0, 68)), close=[(0, 9, .36, (.5, .12, .36)), (-6, 44, .40, (.5, .42, .3)), (-64, 9, .32, (.10, .3, .25)), (-3, 5, .13, (.5, .30, .20)), (64, 14, .10, (.26, .52, .24)), (-30, 26, .30, (.34, .42, .92)), (-8, 7, .24, (.36, .16, .16))])
