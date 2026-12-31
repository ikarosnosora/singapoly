"""Fast facade geometry for cbd / hdb / stadium: thousands of chamfered bars, recessed windows and swept fins in one mesh.
Every vertex carries its own exact normal (flat faces stay flat, chamfers and arcs shade round), so no bevel modifiers are needed."""
from kit import *

def _n(v): l = math.sqrt(sum(c * c for c in v)) or 1; return tuple(c / l for c in v)
def _x(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _a(p, *k):   # p + sum(scale * vector)
    x, y, z = p
    for s, v in k: x += s * v[0]; y += s * v[1]; z += s * v[2]
    return (x, y, z)

class Outline:
    """closed 2D polygon (counter-clockwise) with rounded convex corners; at(inset) always returns the same number of points"""
    def __init__(s, poly, R=.012, seg=5):
        s.poly, s.R, n = poly, R, len(poly); s.C = []
        for i in range(n):
            a, p, b = poly[i - 1], poly[i], poly[(i + 1) % n]; d0, d1 = _n((p[0] - a[0], p[1] - a[1], 0)), _n((b[0] - p[0], b[1] - p[1], 0)); n0, n1 = (d0[1], -d0[0]), (d1[1], -d1[0])
            cr = d0[0] * d1[1] - d0[1] * d1[0]; th = math.atan2(cr, d0[0] * d1[0] + d0[1] * d1[1]); k = 1 / (1 + math.cos(th)); mit = ((n0[0] + n1[0]) * k, (n0[1] + n1[1]) * k); a0 = math.atan2(n0[1], n0[0])
            s.C.append((p, mit, [a0, a0 + th] if cr <= 1e-6 else [a0 + th * j / seg for j in range(seg + 1)], cr > 1e-6))
        s.last = [];  k = 0
        for c in s.C: k += len(c[2]); s.last.append(k - 1)     # index of the last arc point of each corner
    def at(s, t=0.):
        L = []
        for p, m, A, cv in s.C:
            for a in A:
                nx, ny = math.cos(a), math.sin(a)
                if cv: r = max(s.R - t, 0); o = max(t, s.R); L.append((p[0] - m[0] * o + nx * r, p[1] - m[1] * o + ny * r, nx, ny))
                else: L.append((p[0] - m[0] * t, p[1] - m[1] * t, nx, ny))
        return L
    def walls(s):
        """[(start xy, end xy, normal)] of the straight pieces between the rounded corners"""
        P = s.at(); n = len(P); return [(P[k][:2], P[(k + 1) % n][:2], P[k][2:]) for k in s.last]

class Frame:
    """a wall: origin at its lower left seen from outside, u to the right, v up, d outward"""
    def __init__(s, o, u, n, w, h): s.o, s.u, s.n, s.w, s.h = o, u, n, w, h
    def p(s, u, v, d=0.): return _a(s.o, (u, s.u), (d, s.n), (v, (0, 0, 1)))
def frame(a, b, z0, z1):
    u = _n((b[0] - a[0], b[1] - a[1], 0)); return Frame((a[0], a[1], z0), u, (u[1], -u[0], 0), math.hypot(b[0] - a[0], b[1] - a[1]), z1 - z0)

class Soup:
    def __init__(s, seed=1): s.V, s.N, s.F, s.I, s.UV, s.M, s.q = [], [], [], [], {}, [], random.Random(seed)
    def m(s, m):
        if m not in s.M: s.M.append(m)
        return s.M.index(m)
    def v(s, p, n): s.V.append(p); s.N.append(n); return len(s.V) - 1
    def f(s, ids, m): s.F.append(ids); s.I.append(s.m(m))
    def poly(s, P, m, n=None, uv=None, wob=0.):
        n = n or _n(_x(_a(P[1], (-1, P[0])), _a(P[2], (-1, P[0]))))
        if wob: n = _n(_a(n, (1, (s.q.uniform(-wob, wob), s.q.uniform(-wob, wob), s.q.uniform(-wob, wob)))))
        ids = [s.v(p, n) for p in P]; s.f(ids, m)
        if uv: s.UV.update(zip(ids, uv))
    def face(s, P, m, n):
        """flat polygon of any shape, cut into triangles (ear clipping)"""
        P = [p for i, p in enumerate(P) if math.dist(p, P[i - 1]) > 1e-6]; ax = _n(_x(n, (0, 0, 1)) if abs(n[2]) < .9 else (1, 0, 0)); ay = _x(n, ax); Q = [(sum(p[k] * ax[k] for k in range(3)), sum(p[k] * ay[k] for k in range(3))) for p in P]; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); I = list(range(len(P)))
        if sum(Q[i - 1][0] * Q[i][1] - Q[i][0] * Q[i - 1][1] for i in I) < 0: I = I[::-1]
        V = [s.v(p, n) for p in P]; guard = 0
        while len(I) > 3 and guard < 9999:
            for k in range(len(I)):
                guard += 1; a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]
                if cr(Q[a], Q[b], Q[c]) <= 1e-13: continue
                if any(cr(Q[a], Q[b], Q[j]) > -1e-13 and cr(Q[b], Q[c], Q[j]) > -1e-13 and cr(Q[c], Q[a], Q[j]) > -1e-13 for j in I if j not in (a, b, c)): continue
                s.f((V[a], V[b], V[c]), m); I.pop(k); break
            else: break
        s.f(tuple(V[i] for i in I), m)
    def strip(s, A, B, nA, nB, m, loop=False):
        """quads between two equally long point rows"""
        a = [s.v(p, n) for p, n in zip(A, nA)]; b = [s.v(p, n) for p, n in zip(B, nB)]; k = len(a)
        for i in range(k if loop else k - 1): j = (i + 1) % k; s.f((a[i], a[j], b[j], b[i]), m)
    def obox(s, c, A, half, m, ch=.003):
        """box from its centre, three unit axes and three half sizes, with chamfered edges"""
        ch = min(ch, min(half) * .7); id = {}
        for ax in range(3):
            for sg in (-1, 1):
                n = tuple(sg * k for k in A[ax]); o = [i for i in range(3) if i != ax]
                for i in (-1, 1):
                    for j in (-1, 1): id[(ax, sg, i, j)] = s.v(_a(c, (sg * half[ax], A[ax]), (i * (half[o[0]] - ch), A[o[0]]), (j * (half[o[1]] - ch), A[o[1]])), n)
        def K(ax, S): o = [i for i in range(3) if i != ax]; return id[(ax, S[ax], S[o[0]], S[o[1]])]
        rh = _x(A[0], A[1]); hand = 1 if sum(rh[i] * A[2][i] for i in range(3)) > 0 else -1
        def put(ids, sg):
            s.f(ids if sg * hand > 0 else ids[::-1], m)
        for ax in range(3):
            o = [i for i in range(3) if i != ax]; e = 1 if ax != 1 else -1
            for sg in (-1, 1): put([id[(ax, sg, -1, -1)], id[(ax, sg, 1, -1)], id[(ax, sg, 1, 1)], id[(ax, sg, -1, 1)]], sg * e)
            for i in (-1, 1):       # edge running along ax
                for j in (-1, 1):
                    S0 = [0] * 3; S0[o[0]] = i; S0[o[1]] = j; S0[ax] = -1; S1 = list(S0); S1[ax] = 1
                    put([K(o[0], S0), K(o[1], S0), K(o[1], S1), K(o[0], S1)], i * j * e)
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1): S = (x, y, z); put([K(0, S), K(1, S), K(2, S)], x * y * z)
    def box(s, size, loc, m, ch=.003, rot=0.):
        """loc = centre of the bottom face, rot about z"""
        c, q = math.cos(rot), math.sin(rot); s.obox((loc[0], loc[1], loc[2] + size[2] / 2), ((c, q, 0), (-q, c, 0), (0, 0, 1)), (size[0] / 2, size[1] / 2, size[2] / 2), m, ch)
    def bar(s, fr, u0, u1, v0, v1, d0, d1, m, ch=.002):
        """box on a wall"""
        s.obox(fr.p((u0 + u1) / 2, (v0 + v1) / 2, (d0 + d1) / 2), (fr.u, (0, 0, 1), fr.n), (abs(u1 - u0) / 2, abs(v1 - v0) / 2, abs(d1 - d0) / 2), m, ch)
    def beam(s, a, b, w, h, m, ch=.002, up=(0, 0, 1)):
        d = _n(_a(b, (-1, a))); x = _x(d, up); x = _n(x) if sum(k * k for k in x) > 1e-9 else (1, 0, 0); y = _x(x, d); s.obox(tuple((i + j) / 2 for i, j in zip(a, b)), (d, x, y), (math.dist(a, b) / 2, w / 2, h / 2), m, ch)
    def rod(s, a, b, r, m, seg=8, r2=None, caps=True):
        r2 = r if r2 is None else r2; d = _n(_a(b, (-1, a))); x = _x(d, (0, 0, 1)) if abs(d[2]) < .95 else _x(d, (1, 0, 0)); x = _n(x); y = _x(d, x); R = [_a((0, 0, 0), (math.cos(i / seg * TAU), x), (math.sin(i / seg * TAU), y)) for i in range(seg)]
        s.strip([_a(a, (r, n)) for n in R], [_a(b, (r2, n)) for n in R], R, R, m, True)
        if caps: s.poly([_a(a, (r, n)) for n in R][::-1], m, tuple(-k for k in d)); s.poly([_a(b, (r2, n)) for n in R], m, d)
    def lathe(s, prof, m, loc=(0, 0, 0), seg=32, a0=0., a1=TAU, soft=38):
        """profile [(r, z)] with creases where it turns sharply"""
        full = abs(a1 - a0 - TAU) < 1e-6; k = len(prof); D = [_n((prof[i + 1][1] - prof[i][1], 0, -(prof[i + 1][0] - prof[i][0]))) for i in range(k - 1)]; A = [a0 + (a1 - a0) * i / seg for i in range(seg if full else seg + 1)]
        def nm(i, seg_i):
            o = seg_i - 1 if i == seg_i else seg_i + 1
            if 0 <= o < k - 1 and D[seg_i][0] * D[o][0] + D[seg_i][2] * D[o][2] > math.cos(math.radians(soft)): return _n((D[seg_i][0] + D[o][0], 0, D[seg_i][2] + D[o][2]))
            return D[seg_i]
        for i in range(k - 1):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]; n0, n1 = nm(i, i), nm(i + 1, i); q = lambda r, z: [(loc[0] + r * math.cos(a), loc[1] + r * math.sin(a), loc[2] + z) for a in A]; w = lambda n: [(n[0] * math.cos(a), n[0] * math.sin(a), n[2]) for a in A]
            s.strip(q(r0, z0), q(r1, z1), w(n0), w(n1), m, full)
    def sweep(s, P, U, w, h, m, ch=.001):
        """one unbroken chamfered bar along a bent path; U = the direction of its thickness h at every point"""
        n = len(P); A, B = [], []
        for i in range(n):
            t = _n(_a(P[min(n - 1, i + 1)], (-1, P[max(0, i - 1)]))); x = _n(_x(t, U[i])); u = _n(_x(x, t)); a, b = w / 2, h / 2; g = lambda v: tuple(-c for c in v); A.append([_a(P[i], (j, x), (k, u)) for j, k in ((-a + ch, b), (a - ch, b), (a, b - ch), (a, -b + ch), (a - ch, -b), (-a + ch, -b), (-a, -b + ch), (-a, b - ch))]); B.append([u, u, x, x, g(u), g(u), g(x), g(x)])
        for i in range(n - 1): s.strip(A[i], A[i + 1], B[i], B[i + 1], m, True)
        s.poly(A[0], m, _n(_a(P[0], (-1, P[1])))); s.poly(A[-1], m, _n(_a(P[-1], (-1, P[-2]))))
    # ---- outlines
    def ring(s, out, levels, m):
        """stack of (z, inset, outward share of the normal 0..1, up share) around an outline"""
        R = [([(x, y, z) for x, y, _, _ in out.at(t)], [_n((nx * a, ny * a, b)) for _, _, nx, ny in out.at(t)]) for z, t, a, b in levels]
        for (p0, n0), (p1, n1) in zip(R, R[1:]): s.strip(p0, p1, n0, n1, m, True)
    def prism(s, out, z0, z1, m, r=.006, top=None, floor=False):
        """solid with rounded upright corners and a rounded top edge"""
        A = [i / 3 * math.pi / 2 for i in range(4)]; s.ring(out, [(z0, 0, 1, 0)] + [(z1 - r + r * math.sin(a), r - r * math.cos(a), math.cos(a), math.sin(a)) for a in A], m); s.poly([(x, y, z1) for x, y, _, _ in out.at(r)], top or m, (0, 0, 1))
        if floor: s.poly([(x, y, z0) for x, y, _, _ in out.at(0)][::-1], m, (0, 0, -1))
    def parapet(s, out, z, h, t, m, roof, r=.004, drop=.0):
        """upstand around a flat roof: outer face from z to z+h, rounded coping of thickness t, roof surface inside"""
        A = [i / 3 * math.pi / 2 for i in range(4)]; L = [(z, 0, 1, 0)] + [(z + h - r + r * math.sin(a), r - r * math.cos(a), math.cos(a), math.sin(a)) for a in A] + [(z + h - r + r * math.cos(a), t - r + r * math.sin(a), -math.sin(a), math.cos(a)) for a in A] + [(z - drop, t, -1, 0)]
        s.ring(out, L, m); s.poly([(x, y, z - drop) for x, y, _, _ in out.at(t)], roof, (0, 0, 1))
    def shell(s, out, z0, z1, m, pattern):
        """rounded corners as solid strips; pattern(frame, index) fills each straight wall"""
        P = out.at(); n = len(P); st = 0
        for c, e in zip(out.C, out.last):
            q = P[st:e + 1]; st = e + 1
            if c[3]: s.strip([(x, y, z0) for x, y, _, _ in q], [(x, y, z1) for x, y, _, _ in q], [(a, b, 0) for _, _, a, b in q], [(a, b, 0) for _, _, a, b in q], m)
        for i, (a, b, _) in enumerate(out.walls()): pattern(frame(a, b, z0, z1), i)
    # ---- walls
    def plain(s, fr, m, u0=0, u1=None, v0=0, v1=None, d=0.): u1 = fr.w if u1 is None else u1; v1 = fr.h if v1 is None else v1; s.poly([fr.p(u0, v0, d), fr.p(u1, v0, d), fr.p(u1, v1, d), fr.p(u0, v1, d)], m, fr.n)
    def window(s, fr, u0, u1, v0, v1, dep, wall, glass, ch=.003, split=1, bar=None, d=0., sill=None, wob=.012, rows=1):
        """a real hole: chamfered arris, reveals, panes set back, optional mullions"""
        U, n = fr.u, fr.n; Z = (0, 0, 1); O = [(u0 - ch, v0 - ch), (u1 + ch, v0 - ch), (u1 + ch, v1 + ch), (u0 - ch, v1 + ch)]; I = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; R = [Z, tuple(-k for k in U), (0, 0, -1), U]
        for i in range(4):
            j = (i + 1) % 4; r = R[i]; a, b = s.v(fr.p(*O[i], d), n), s.v(fr.p(*O[j], d), n); c, e = s.v(fr.p(*I[j], d - ch), r), s.v(fr.p(*I[i], d - ch), r); s.f((a, b, c, e), wall); f, g = s.v(fr.p(*I[j], d - dep), r), s.v(fr.p(*I[i], d - dep), r); s.f((e, c, f, g), sill if sill and i == 0 else wall)
        for k in range(split):
            for q in range(rows): a, b = u0 + (u1 - u0) * k / split, u0 + (u1 - u0) * (k + 1) / split; e, f = v0 + (v1 - v0) * q / rows, v0 + (v1 - v0) * (q + 1) / rows; s.poly([fr.p(a, e, d - dep), fr.p(b, e, d - dep), fr.p(b, f, d - dep), fr.p(a, f, d - dep)], glass, n, wob=wob)
        if bar:
            w = .0022
            for k in range(1, split): a = u0 + (u1 - u0) * k / split; s.bar(fr, a - w, a + w, v0, v1, d - dep, d - dep + .006, bar, .001)
            for q in range(1, rows): e = v0 + (v1 - v0) * q / rows; s.bar(fr, u0, u1, e - w, e + w, d - dep, d - dep + .006, bar, .001)
    def punched(s, fr, US, VS, dep, wall, glass, ch=.003, d=0., skip=None, **k):
        """wall with a grid of recessed windows; US, VS = lists of (from, to)"""
        if not US or not VS: return s.plain(fr, wall, d=d)
        z = 0
        for j, (v0, v1) in enumerate(VS):
            s.plain(fr, wall, 0, fr.w, z, v0 - ch, d); x = 0
            for i, (u0, u1) in enumerate(US):
                if skip and skip(i, j): continue
                s.plain(fr, wall, x, u0 - ch, v0 - ch, v1 + ch, d); s.window(fr, u0, u1, v0, v1, dep, wall, glass, ch, d=d, **k); x = u1 + ch
            s.plain(fr, wall, x, fr.w, v0 - ch, v1 + ch, d); z = v1 + ch
        s.plain(fr, wall, 0, fr.w, z, fr.h, d)
    # ---- greenery. Real leaves, folded along the rib, dense enough that the soft dark core never shows as a ball
    LEAF = dict(oval=(.30, .50, .70, .42), broad=(.20, .52, .62, .48), lance=(.28, .50, .66, .36))      # (where, half width) twice, as shares of length and width
    def leaf(s, p, t, n, L, W, m, kind='oval', curl=.12, fold=.22):
        """one leaf from its stalk p along t, facing n; curl = how far the tip bends away from n"""
        w = _x(t, n); w = _n(w) if sum(k * k for k in w) > 1e-9 else _n(_x(t, (.3, .5, .8))); n = _n(_x(w, t)); a, x, b, y = s.LEAF[kind]; tip = _a(p, (L, t), (-L * curl, n)); I = [s.v(p, n), s.v(tip, _n(_a(n, (.3, t))))]; Q = []
        for sg in (1, -1): nn = _n(_a(n, (-.38 * sg, w))); Q.append((s.v(_a(p, (L * a, t), (sg * W * x, w), (W * fold, n)), nn), s.v(_a(p, (L * b, t), (sg * W * y, w), (W * fold - L * curl * .45, n)), nn)))
        s.f((I[0], Q[0][0], Q[0][1], I[1]), m); s.f((I[0], I[1], Q[1][1], Q[1][0]), m)
    def pick(s, m): return m if not isinstance(m, (list, tuple)) else s.q.choice(m)
    def bush(s, c, r, m, n=90, core=None, squash=.85, size=1., low=-.75):
        """leafy lump: overlapping leaves in two layers round a small dark core; m may be a list of greens. Normals lean outward so it shades like a soft volume"""
        q = s.q; k = r * .50; ball = core or (m[0] if isinstance(m, (list, tuple)) else m); s.lathe([(max(.0001, k * math.cos(a)), k * squash * math.sin(a)) for a in [-math.pi / 2 + math.pi * i / 5 for i in range(6)]], ball, c, 8, soft=80); n = int(max(64, n) * 1.25); ga = math.pi * (3 - math.sqrt(5)); a0 = q.uniform(0, TAU)
        for i in range(n):      # an even spiral, so there is never a bald patch
            z = low + (1 - low) * (i + .5) / n; a = a0 + i * ga + q.uniform(-.25, .25); h = math.sqrt(max(0, 1 - z * z)); o = (h * math.cos(a), h * math.sin(a), z); ou = i % 3; p = _a(c, (r * (.46 + .13 * ou + q.uniform(0, .10)), (o[0], o[1], o[2] * squash))); t = _n(_a(o, (1, (q.uniform(-1.2, 1.2), q.uniform(-1.2, 1.2), q.uniform(-.9, 1.0)))))
            L = r * q.uniform(.40, .60) * size; s.leaf(p, t, _n(_a(o, (.55, (0, 0, 1)))), L, L * q.uniform(.55, .75), s.pick(m) if q.random() < .86 or not core else core, 'oval' if q.random() < .7 else 'lance', q.uniform(.05, .3))
    def tree(s, c, h, r, m, trunk, n=80, core=None):
        s.rod(c, _a(c, (h, (0, 0, 1))), r * .10, trunk, 8, r * .07, False)
        for i in range(4): a = i * 2.1 + s.q.random(); e = i == 3; o = _a(c, (h + r * (.62 if e else .16 + .12 * (i == 1)), (0, 0, 1)), (0 if e else r * .52, (math.cos(a), math.sin(a), 0))); s.rod(_a(c, (h * .9, (0, 0, 1))), o, r * .06, trunk, 6, r * .03, False); s.bush(o, r * (.66 if e else .62), m, n // 2, core)
    def fern(s, c, r, m, n=11, w=.16, rise=.9, out=None):
        """arching strap leaves from one point (dracaena, bird's-nest fern, spider lily); out = lean this way"""
        q = s.q
        for i in range(n):
            a = i * 2.4 + q.uniform(-.3, .3); d = [math.cos(a), math.sin(a), 0]; k = q.uniform(.55, 1.); L = r * q.uniform(.75, 1.1)
            if out: d = list(_n(_a(d, (.9, out))))
            sd = (-d[1], d[0], 0); g = s.pick(m); A, B, C, N = [], [], [], []
            for j in range(5): t = j / 4; x, z = L * (t * .95), L * rise * k * (1.5 * t - 1.35 * t * t); e = L * w * (.35 + 1.5 * t) * (1 - t) ** .8 if t < 1 else .0002; o = _a(c, (x, d), (z, (0, 0, 1))); A.append(_a(o, (e, sd), (e * .35, (0, 0, 1)))); B.append(o); C.append(_a(o, (-e, sd), (e * .35, (0, 0, 1)))); N.append(_n(_a((0, 0, 1), (-(1.5 - 2.7 * t) * rise * k * .8, d))))
            s.strip(A, B, [_n(_a(v, (-.35, sd))) for v in N], N, g); s.strip(B, C, N, [_n(_a(v, (.35, sd))) for v in N], g)
    def vine(s, p, L, m, out=(0, -1, 0), r=.010, step=.0062):
        """a trailing stem that hangs over an edge, leaves left and right, smaller towards the tip"""
        q = s.q; sd = _n(_x(out, (0, 0, 1))); n = max(4, int(L / step)); ph = q.uniform(0, 6); am = q.uniform(.06, .16) * L; P = [_a(p, (.010 * math.sin(min(1, i / n * 5) * math.pi / 2), out), (am * math.sin(ph + i / n * 3.5) - am * math.sin(ph), sd), (-L * i / n, (0, 0, 1))) for i in range(n + 1)]
        for i in range(n):
            for e in (-1, 1): k = r * (1 - .55 * i / n) * q.uniform(.8, 1.25); t = _n(_a((0, 0, -.75), (e * q.uniform(.5, 1.1), sd), (q.uniform(.1, .5), out))); s.leaf(P[i], t, _n(_a(out, (.45, (0, 0, 1)), (e * .2, sd))), k, k * .74, s.pick(m), 'broad' if q.random() < .6 else 'oval', .15)
    def carpet(s, fr, m, back, L=.0165, cover=2.6, deep=.020, f=22., seed=0., keep=None, big=.16, u0=0., u1=None, v0=0., v1=None):
        """a wall grown over: lumpy dark backing, then overlapping leaves that hang like shingles. keep(u, v) = 0..1 how dense"""
        u1 = fr.w if u1 is None else u1; v1 = fr.h if v1 is None else v1; q = s.q; no = lambda u, v, k=1.: noise.noise(Vector((u * f * k + seed * 3.1, v * f * k * .8, seed))); h = lambda u, v: deep * max(.12, .5 + .75 * no(u, v)) * min(1, .35 + 40 * min(u - u0, u1 - u, v - v0 + .02, v1 - v + .02)); g = lambda u, v: _n(_a(fr.n, (-(h(u + .002, v) - h(u - .002, v)) / .004, fr.u), (-(h(u, v + .002) - h(u, v - .002)) / .004, (0, 0, 1)))); a, b = max(2, round((u1 - u0) / .011)), max(2, round((v1 - v0) / .011)); R = []
        for j in range(b + 1): v = v0 + (v1 - v0) * j / b; U = [u0 + (u1 - u0) * i / a for i in range(a + 1)]; R.append(([fr.p(u, v, h(u, v) * .55) for u in U], [g(u, v) for u in U]))
        if back: [s.strip(p, p2, n1, n2, back) for (p, n1), (p2, n2) in zip(R, R[1:])]
        for _ in range(int((u1 - u0) * (v1 - v0) * cover / (L * L * .42))):
            u, v = q.uniform(u0, u1), q.uniform(v0, v1)
            if keep and q.random() > keep(u, v): continue
            c = no(u, v, .55) + q.uniform(-.22, .22); mt = m[min(len(m) - 1, max(0, int((c * .9 + .5) * len(m))))]; B = q.random() < big; k = L * q.uniform(.7, 1.2) * (1.55 if B else 1); t = _n(_a((0, 0, -.8), (q.uniform(-1, 1), fr.u), (q.uniform(.0, .55), fr.n))); s.leaf(fr.p(u, v, h(u, v) * q.uniform(.55, 1.05)), t, _n(_a(g(u, v), (.5, (0, 0, 1)), (q.uniform(-.3, .3), fr.u))), k, k * (.80 if B else .60), mt, 'broad' if B else ('oval' if q.random() < .75 else 'lance'), q.uniform(.0, .25))
    def turn(s):
        """wind every face the way its stored normals look"""
        V, N = s.V, s.N
        for i, f in enumerate(s.F):
            a, b, c = V[f[0]], V[f[1]], V[f[2]]; d = V[f[3]] if len(f) > 3 else a; u, w = (c[0] - a[0], c[1] - a[1], c[2] - a[2]), (d[0] - b[0], d[1] - b[1], d[2] - b[2])
            if len(f) == 3: w = u; u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            elif len(f) > 4: u = w = None
            if u is None:
                g = [0, 0, 0]
                for k in range(len(f)): p, q = V[f[k]], V[f[(k + 1) % len(f)]]; g[0] += (p[1] - q[1]) * (p[2] + q[2]); g[1] += (p[2] - q[2]) * (p[0] + q[0]); g[2] += (p[0] - q[0]) * (p[1] + q[1])
            else: g = _x(u, w)
            n0, n1, n2 = N[f[0]], N[f[1]], N[f[2]]
            if sum(g[k] * (n0[k] + n1[k] + n2[k]) for k in range(3)) < 0: s.F[i] = tuple(f)[::-1]
    def done(s, name, loc=(0, 0, 0)):
        s.turn()
        me = bpy.data.meshes.new(name); me.from_pydata(s.V, [], s.F)
        for m in s.M: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.I); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if s.UV:
            L = me.uv_layers.new(name='UVMap'); vi = [0] * len(me.loops); me.loops.foreach_get('vertex_index', vi); L.data.foreach_set('uv', [c for i in vi for c in s.UV.get(i, (0., 0.))])
        me.normals_split_custom_set_from_vertices(s.N); me.update(); o = link(bpy.data.objects.new(name, me)); o.location = loc; return o

def rect(w, d, x=0., y=0.): return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
def spans(a, b, n, fill=.6):
    """n equal windows between a and b, each taking `fill` of its bay"""
    w = (b - a) / n; return [(a + w * (i + .5 - fill / 2), a + w * (i + .5 + fill / 2)) for i in range(n)]
def office(c, lit=.5, **k):
    """kit glass, but at night only some rooms are lit and none equally bright"""
    m = glass(c, **k); n, l = m.node_tree.nodes, m.node_tree.links
    if 'rooms' in n: return m
    b = n['Principled BSDF']; e = b.inputs['Emission Strength']; src = e.links[0].from_socket; g = n.new('ShaderNodeNewGeometry'); w = n.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '1D'; r = n.new('ShaderNodeMapRange'); r.name = 'rooms'; r.inputs[1].default_value = 1 - lit; r.inputs[2].default_value = 1; r.inputs[3].default_value = .03; r.inputs[4].default_value = 1.15
    x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; l.new(g.outputs['Random Per Island'], w.inputs['W']); l.new(w.outputs['Value'], r.inputs[0]); l.new(src, x.inputs[0]); l.new(r.outputs[0], x.inputs[1]); l.new(x.outputs[0], e); return m
def joints(m, du=.03, dv=.03, width=.0009, k=.80, shift=(0, 0)):
    """fine cladding joints on every upright face, whatever its direction: v = height, u = distance along the wall"""
    n, l = m.node_tree.nodes, m.node_tree.links
    if 'joints' in n: return m
    def M(op, a, b=None):
        q = n.new('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a, b)):
            if v is not None: (l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v))
        return q.outputs[0]
    t = n.new('ShaderNodeTexCoord'); p, q = n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeSeparateXYZ'); l.new(t.outputs['Object'], p.inputs[0]); l.new(t.outputs['Normal'], q.inputs[0]); u = M('SUBTRACT', M('MULTIPLY', p.outputs[1], q.outputs[0]), M('MULTIPLY', p.outputs[0], q.outputs[1])); L = None
    for x, d, o in ((u, du, shift[0]), (p.outputs[2], dv, shift[1])):
        if d: f = M('PINGPONG', M('ADD', x, o), d / 2); e = M('LESS_THAN', f, width / 2); L = e if L is None else M('MAXIMUM', L, e)
    L = M('MULTIPLY', L, M('LESS_THAN', M('ABSOLUTE', q.outputs[2]), .5)); b = n['Principled BSDF'].inputs['Base Color']; src = b.links[0].from_socket; h = n.new('ShaderNodeHueSaturation'); h.name = 'joints'; l.new(src, h.inputs['Color']); l.new(M('SUBTRACT', 1., M('MULTIPLY', L, 1 - k)), h.inputs['Value']); l.new(h.outputs[0], b); return m
