"""Raffles Place, the heart of the financial district, seen from the south-west (Chulia Street side), laid out as in life.
What makes it recognisable, taken from the photographs:
1. OCBC Centre is the "calculator": a pale concrete slab with two half-round ends, and three blocks of ribbon windows that overhang it, with a shadow gap between them.
2. UOB Plaza One and Two: square towers turned 45 degrees on top of each other, so eight-cornered, star-shaped terraces step in; pale granite with single square windows; the crown is notched by a bowed glass drum.
3. One Raffles Place: two right-angled triangular prisms back to back with a slit between, one much taller, knife-sharp corners, windows in four fields; beside it the glass wedge of Tower Two with its folded, slanting tip and diagonal braces.
4. CapitaSpring: hundreds of thin aluminium lines that are pulled apart like a curtain around the Green Oasis half way up, and again at the roof garden and the base.
5. Singapore Land Tower: white with black ribbons right up to a narrow white band, flush corner piers, and two double ribs a side that run past the roof, each on its own and cut on the slant.
6. On the ground: the little gabled white station entrance of Raffles Place, and the reclining bronze outside OCBC."""
from kit import *
from facade_soup import *
from facade_soup import _n, _x, _a

def ocbc():
    s = Soup(2); body = joints(mat('ocbc-concrete', '#CBC1B2', rough=.62, spec=.35, bump=.05, bump_scale=90, ao=.5), .046, .038, .0010, .86); lt = mat('ocbc-band', '#E9E3D6', rough=.42, coat=.25, ao=.5); gl = office('#33434C', lit=.55); dk = mat('ocbc-shadow', '#4A4741', rough=.7)
    W, D, H = .74, .32, 2.30; R = D / 2 - .004
    out = Outline(rect(W, D), R, 20); core = Outline(rect(W - .05, D - .05), R - .025, 16); base = .20
    s.prism(core, .03, base + .02, gl, r=.004)                       # glazed banking hall under the slab
    s.ring(out, [(base, 0, 1, 0), (H - .012, 0, 1, 0), (H - .004, .003, .7, .7), (H, .012, 0, 1), (H, .035, 0, 1), (H - .006, .042, -.7, .7), (H - .05, .044, -1, 0)], body)
    s.poly([(x, y, H - .05) for x, y, _, _ in out.at(.044)], dk, (0, 0, 1)); s.poly([(x, y, base) for x, y, _, _ in out.at(0)][::-1], body, (0, 0, -1))
    for sx in (-1, 1):       # the two lift cores come down to the ground
        s.lathe([(R + .002, 0), (R + .002, base + .01)], body, (sx * (W / 2 - D / 2), 0, .03), 40, -math.pi / 2 if sx > 0 else math.pi / 2, math.pi / 2 if sx > 0 else math.pi * 1.5)
        for f in (-1, 1): s.box((.055, .012, base), (sx * (W / 2 - D / 2 - .028), f * (D / 2 - .005), .03), body, .003)
    # cladding joints: fine horizontal shadow lines right around the slab
    bw = .455; blocks = [(.30, .60), (.965, .60), (1.63, .575)]; nf = 10
    for f in (-1, 1):
        a, b = ((-bw / 2, -D / 2), (bw / 2, -D / 2)) if f < 0 else ((bw / 2, D / 2), (-bw / 2, D / 2))
        for z0, h in blocks:
            fr = frame(a, b, z0, z0 + h); d = .052; fh = (h - .035) / nf
            # sloping soffit and dark recess under every overhang
            s.poly([fr.p(0, .0, d), fr.p(0, -.026, .002), fr.p(fr.w, -.026, .002), fr.p(fr.w, .0, d)], body)
            s.poly([fr.p(0, 0, d), fr.p(0, 0, 0), fr.p(0, -.026, 0)], body, tuple(-c for c in fr.u)); s.poly([fr.p(fr.w, 0, d), fr.p(fr.w, -.026, 0), fr.p(fr.w, 0, 0)], body, fr.u)
            s.bar(fr, .004, fr.w - .004, 0, h - .004, 0, d - .020, dk, .001)
            for i in range(nf + 1):
                z = i * fh; hh = .024 if i < nf else .035; s.bar(fr, 0, fr.w, z, z + hh, 0, d, lt, .0035)      # precast spandrels
                if i < nf:
                    n = 14
                    for k in range(n): u = .006 + (fr.w - .012) * k / n; w = (fr.w - .012) / n; s.poly([fr.p(u + .001, z + hh, d - .016), fr.p(u + w - .001, z + hh, d - .016), fr.p(u + w - .001, z + fh, d - .016), fr.p(u + .001, z + fh, d - .016)], gl, fr.n, wob=.015)
                    for k in range(n // 2 + 1): u = .006 + (fr.w - .012) * k / (n // 2); s.bar(fr, u - .0035, u + .0035, z + hh - .002, z + fh + .002, 0, d - .005, lt, .0012)
                    for sd in (0, 1): s.poly([fr.p(0 if sd == 0 else fr.w, z + hh, 0), fr.p(0 if sd == 0 else fr.w, z + hh, d - .016), fr.p(0 if sd == 0 else fr.w, z + fh, d - .016), fr.p(0 if sd == 0 else fr.w, z + fh, 0)][::1 if sd else -1], gl, fr.u if sd else tuple(-c for c in fr.u))
    # roof plant, rails, steps
    for x, w, h in ((-.20, .10, .035), (-.04, .16, .05), (.16, .12, .03)): s.box((w, .12, h), (x, 0, H - .05), lt, .004)
    for x in (-.24, .02, .22): s.rod((x, .05, H - .03), (x, .05, H + .10), .0022, dk, 6)
    for i, g in enumerate((.10, .065, .03)): s.prism(Outline(rect(W + g * 1.3, D + g * 2), .05, 6), 0 if i == 0 else .012 * i, .012 * (i + 1), body, .003)
    s.box((.30, .10, .012), (0, -D / 2 - .035, .125), lt, .004)
    for x in (-.13, .13): s.rod((x, -D / 2 - .07, .03), (x, -D / 2 - .07, .126), .005, lt, 10)
    return s, H

def octagon(a, T): return [(T - a, -a), (a, -(T - a)), (a, T - a), (T - a, a), (-(T - a), a), (-a, T - a), (-a, -(T - a)), (-(T - a), -a)]     # square cut by the turned square
def star(a, T):                                                                                                                                      # square joined with the turned square
    q = [(T, 0), (a, T - a), (a, a), (T - a, a)]; P = []
    for k in range(4): c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]; P += [(x * c - y * s, x * s + y * c) for x, y in q]
    return P
def uob(H, tiers, seed, crown):
    """tiers = [(z top, outline points, windows per metre)]"""
    s = Soup(seed); g = joints(mat('uob-granite', '#C6C5C0', rough=.5, coat=.12, spec=.4, ao=.5, bump=.04, bump_scale=110), .026, .03125, .0009, .84); lt = mat('uob-coping', '#DEDDD8', rough=.4, coat=.3, ao=.45); gl = office('#4F6E78', lit=.45); dk = office('#22313B', lit=.7); roof = clay('concrete', ao=.4); fl = .0625; z = .0
    s.shell(Outline(tiers[0][1], .008, 3), 0, .20, g, lambda fr, i: s.punched(fr, spans(.012, fr.w - .012, max(1, round(fr.w / .085)), .74), [(.035, .165)], .022, g, dk, .003, split=2, bar=lt)); z = .20
    for k, (top, pts) in enumerate(tiers):
        out = Outline(pts, .006, 3); n = round((top - z - .03) / fl); fh = (top - z - .03) / n; last = k == len(tiers) - 1
        def pat(fr, i):
            c = round((fr.w - .006) / .052); c = max(1, c)
            if fr.w < .03: return s.plain(fr, g)
            U = spans(.005, fr.w - .005, c, .56); tall = k == 0 and n > 8; V = [(j * fh + fh * .30, j * fh + fh * .80) for j in range(n - (3 if tall else 0))]
            if tall: V += [((n - 3) * fh + fh * .30, (n - 1) * fh + fh * .10), ((n - 1) * fh + fh * .38, (n - 1) * fh + fh * .85)]     # the double-height sky lobby under the first terrace
            s.punched(fr, U, V, .011, g, gl, .0025)
        s.shell(out, z, top, g, pat); s.parapet(out, top, .012, .012, lt, roof, .004, .006); z = top
    # crown: four corner piers, a bowed drum of glass between them
    a = crown; o = Outline(rect(2 * a, 2 * a), .006, 3); h0 = H - z; z1 = z + h0 * .36
    s.shell(o, z, z1, g, lambda fr, i: s.punched(fr, spans(.02, fr.w - .02, 7, .5), [(h0 * .10, h0 * .10 + .03)], .010, g, gl, .0025)); s.poly([(x, y, z1) for x, y, _, _ in o.at()], roof, (0, 0, 1))
    pw = a * .56
    for x in (-1, 1):
        for y in (-1, 1): s.prism(Outline(rect(pw, pw, x * (a - pw / 2), y * (a - pw / 2)), .006, 3), z1, H, g, .005)
    [s.poly([(a * .74 * math.cos(A + e * TAU / 28), a * .74 * math.sin(A + e * TAU / 28), z1 + h0 * .28 * v) for e, v in ((0, 0), (.94, 0), (.94, 1), (0, 1))], dk, (math.cos(A + .11), math.sin(A + .11), 0)) for A in [k / 28 * TAU for k in range(28)]]; dr = a * 1.10; e = z1 + h0 * .24
    s.lathe([(.001, 0), (dr - .004, 0), (dr, .004), (dr, .020), (dr - .004, .024), (dr - .012, .024)], lt, (0, 0, e), 64)
    m = 40
    for i in range(m): A, B = i / m * TAU, (i + 1) / m * TAU; r = dr - .012; s.poly([(r * math.cos(A), r * math.sin(A), e + .022), (r * math.cos(B), r * math.sin(B), e + .022), (r * math.cos(B), r * math.sin(B), e + .070), (r * math.cos(A), r * math.sin(A), e + .070)], dk, (math.cos((A + B) / 2), math.sin((A + B) / 2), 0)); s.box((.003, .010, .05), (dr * math.sin(A) * .965, dr * math.cos(A) * .965, e + .022), lt, .001, -A)
    top = H - .006 - e; s.lathe([(dr - .012, .066), (dr - .004, .066), (dr, .070), (dr, top - .012), (dr - .01, top), (.001, top)], lt, (0, 0, e), 64); s.box((.12, .09, .03), (.02, 0, H - .01), roof, .004)
    for x, y in ((-.05, .03), (.07, -.02)): s.rod((x, y, H), (x, y, H + .12), .002, lt, 6)
    return s, H
def uob_hall(x0, x1, y, d):
    """the low wing between the towers with the great portal to the river"""
    s = Soup(5); g = joints(mat('uob-granite', '#C6C5C0', rough=.5, coat=.12, spec=.4, ao=.5, bump=.04, bump_scale=110), .026, .03125, .0009, .84); lt = mat('uob-coping', '#DEDDD8', rough=.4, coat=.3, ao=.45); dk = office('#22313B', lit=.7); w = x1 - x0; out = Outline(rect(w, d, (x0 + x1) / 2, y), .008, 3)
    def pat(fr, i):
        if abs(fr.n[1]) > .5: s.punched(fr, [(fr.w * .13, fr.w * .87)], [(.012, .205)], .05, g, dk, .004, split=4, bar=lt, rows=4); [s.box((.012, .012, .205), (*fr.p(fr.w * k, 0, .008)[:2], 0), lt, .002) for k in (.10, .90)]; s.box((fr.w * .96, .030, .010), (*fr.p(fr.w / 2, 0, .012)[:2], .205), lt, .002)
        else: s.plain(fr, g)
    s.shell(out, 0, .29, g, pat); s.parapet(out, .29, .02, .014, lt, clay('concrete', ao=.4), .004)
    for f in (-1, 1): fr = frame((x0, y - d / 2), (x1, y - d / 2), .215, .285) if f < 0 else frame((x1, y + d / 2), (x0, y + d / 2), .215, .285); [s.bar(fr, a, b, .015, .048, -.004, .003, dk, .001) for a, b in spans(.02, fr.w - .02, 9, .5)]
    return s

def raffles_one():
    s = Soup(7); wh = joints(mat('orp-panel', '#D5D0C6', rough=.42, coat=.25, coat_rough=.18, ao=.5), .036, .031, .0008, .84); gl = office('#36505E', lit=.5); dk = mat('orp-slot', '#2A3540', rough=.25, coat=.6, ao=.3); roof = clay('concrete', ao=.4); deck = mat('orp-deck', 'wood', rough=.6)
    a = .265; gap = .016; HA, HB = 3.30, 2.62; q = gap / math.sqrt(2); t, sl = .012, .032      # t = the knife edge is blunted by a hair; sl = the prisms are slid along their long faces, so each knife stands proud
    A = [(-a + 2 * q + t, -a), (a, -a), (a, a - 2 * q - t), (a - t * .5, a - 2 * q - t * .5), (-a + 2 * q + t * .5, -a + t * .5)]; A = [(x - sl, y - sl) for x, y in A]
    B = [(-x, -y) for x, y in A]
    for P, H, fields in ((A, HA, 4), (B, HB, 3)):
        out = Outline(P, .005, 3); z0 = .16; fh = (H - z0 - .20) / fields; nr = 10
        def pat(fr, i):
            if fr.w < .2: return s.plain(fr, wh)
            hyp = fr.w > .55
            if hyp: return s.punched(fr, [(.035, .047), (.056, .068), (fr.w - .068, fr.w - .056), (fr.w - .047, fr.w - .035)], [(z0 + .02 + k * fh, z0 + k * fh + fh - .06) for k in range(fields)], .012, wh, dk, .003)
            m0, m1 = (.115, .035) if abs(fr.n[1]) > .5 else (.035, .115); U = spans(m0, fr.w - m1, 6, .74); rh = (fh - .085) / nr; V = []
            for k in range(fields):
                for j in range(nr): v = z0 + .025 + k * fh + j * rh; V.append((v + rh * .17, v + rh * .80))
            s.punched(fr, U, V, .016, wh, gl, .003)
            for k in range(fields):      # the row of small ports in the blank belt between two fields
                for u0, u1 in U: c = (u0 + u1) / 2; s.bar(fr, c - .0045, c + .0045, z0 + (k + 1) * fh - .042, z0 + (k + 1) * fh - .033, -.004, .0006, dk, .0004)
        s.shell(out, 0, H, wh, pat); s.parapet(out, H, .035, .012, wh, deck if fields == 4 else roof, .004, .0)
        for i, (p, e, n) in enumerate(out.walls()):          # panel joints as thin shadow lines above and below every field, lobby glass at the foot
            fr = frame(p, e, 0, H)
            if fr.w < .2: continue
            s.bar(fr, .03, fr.w - .03, .02, .12, -.002, .003, gl, .001); [s.bar(fr, u - .005, u + .005, 0, .13, 0, .016, wh, .002) for u, _ in spans(.02, fr.w - .02, 6, .0)]; s.bar(fr, .0, fr.w, .13, .142, -.002, .022, wh, .003)
    # the bar on the roof: parasols, planters, glass balustrade
    lf, tr = leafy('leaf_dark'), mat('trunk', 'wood_dark', rough=.8); cl = mat('parasol', '#F3EBDD', rough=.7, sheen=.3)
    for x, y, r in ((.18, -.20, .035), (.22, .02, .04), (.10, -.10, .03)): s.tree((x, y, HA), .035, r, lf, tr, 60)
    for x, y in ((.05, -.215), (.205, -.10), (.13, -.02)): s.rod((x, y, HA), (x, y, HA + .055), .002, tr, 6); s.lathe([(.033, 0), (.030, .003), (.001, .016)], cl, (x, y, HA + .048), 8, soft=10)
    for x, y, w, d, h in ((-.14, .06, .10, .07, .05), (-.06, .20, .12, .05, .035)): s.box((w, d, h), (x, y, HB), wh, .004)
    return s, HA

def clip(P, za, zb, w):
    """keep the part of a wall polygon below the line from (0, za) to (w, zb)"""
    f = lambda p: za + (zb - za) * p[0] / w - p[1]; Q = []
    for i, p in enumerate(P):
        o = P[i - 1]; a, b = f(o), f(p)
        if (a < 0) != (b < 0): t = a / (a - b); Q.append((o[0] + (p[0] - o[0]) * t, o[1] + (p[1] - o[1]) * t))
        if b >= 0: Q.append(p)
    return Q if len(Q) > 2 else None
def raffles_two():
    s = Soup(9); gl = office('#5E7F92', lit=.45); g2 = office('#3E596B', lit=.45); fr_m = mat('orp2-line', '#E4E8EA', rough=.3, coat=.4, metal=.3, ao=.3); tip = mat('orp2-tip', '#4E7083', rough=.08, coat=.8, coat_rough=.03, ao=0, glow='window_warm', night_glow=.16); dk = mat('orp2-core', '#25313A', rough=.5)
    P = [(-.23, -.07), (-.06, -.20), (.21, -.10), (.23, .14), (-.10, .20)]; Z = [1.98, 2.12, 2.36, 2.30, 2.62]; n = len(P); fl = .058
    for i in range(n):
        a, b, za, zb = P[i], P[(i + 1) % n], Z[i], Z[(i + 1) % n]; fr = frame(a, b, 0, 1); w = fr.w; dark = i in (0, 3); cols = max(3, round(w / .042)); top = max(za, zb); f = 0; z = .14
        s.poly([fr.p(0, 0, -.012), fr.p(w, 0, -.012), fr.p(w, zb - .01, -.012), fr.p(0, za - .01, -.012)], dk, fr.n)
        while z < top:
            for c in range(cols):
                u0, u1 = w * c / cols + .001, w * (c + 1) / cols - .001; q = clip([(u0, z + .001), (u1, z + .001), (u1, z + fl - .001), (u0, z + fl - .001)], za - .004, zb - .004, w)
                if q: s.poly([fr.p(*p, 0) for p in q], g2 if dark else gl, fr.n, wob=.014)
            if not dark or f % 2 == 0:
                u0, u1 = 0, w; g = lambda u: za + (zb - za) * u / w - .02 - z
                if g(0) < 0 or g(w) < 0:
                    if g(0) < 0 and g(w) < 0: break
                    t = w * (za - .02 - z) / (za - zb); u0, u1 = (t, w) if g(0) < 0 else (0, t)
                if u1 - u0 > .01: s.bar(fr, u0, u1, z - (.009 if not dark else .003), z + (.009 if not dark else .003), -.004, .009 if not dark else .005, fr_m, .002)
            z += fl; f += 1
        s.bar(fr, .015, w - .015, .012, .125, -.006, .002, g2, .001); [s.bar(fr, u - .005, u + .005, 0, .13, 0, .014, fr_m, .002) for u, _ in spans(.01, w - .01, 5, 0)]; s.bar(fr, 0, w, .125, .142, -.004, .018, fr_m, .003)
        s.beam((*a, 0), (*a, za), .010, .010, fr_m, .003); s.beam((*a, za), (*b, zb), .012, .012, fr_m, .003)
        if i in (1, 2):      # the big diagonal braces behind the light bands
            zz = [.30, .82, 1.34, 1.86]
            for k in range(3): u = (0, w) if k % 2 == (i == 1) else (w, 0); s.beam(fr.p(u[0], zz[k], .012), fr.p(u[1], zz[k + 1], .012), .009, .006, fr_m, .002)
    top = [(x, y, z - .004) for (x, y), z in zip(P, Z)]; apex = top[4]
    for i in (0, 1, 2):
        A, B = top[i], top[i + 1]; s.poly([apex, A, B], tip)
        for k in range(1, 9): t = k / 9; s.beam(tuple(apex[j] + (A[j] - apex[j]) * t for j in range(3)), tuple(apex[j] + (B[j] - apex[j]) * t for j in range(3)), .003, .005, fr_m, .001)
        s.beam(apex, A, .010, .010, fr_m, .003)
    return s, 2.62

def loop_path(out, inset):
    """arc-length walk round an outline"""
    P = out.at(inset); P.append(P[0]); L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    def at(t):
        t = (t % 1) * L[-1]; lo, hi = 0, len(L) - 1
        while hi - lo > 1: mid = (lo + hi) // 2; lo, hi = (mid, hi) if L[mid] <= t else (lo, mid)
        a, b = P[lo], P[hi]; k = (t - L[lo]) / max(1e-9, L[hi] - L[lo]); nx, ny = a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k; q = math.hypot(nx, ny) or 1; return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, nx / q, ny / q
    return at, L[-1]
def fin_places(out, n, dense):
    """where the fins stand (0..1 round the outline): n would be the count at an even step; in the rounded corners they stand `dense` times closer, so they still cover each other when a corner points at you"""
    P = out.at(0); P.append(P[0]); L, M = [0], [0]
    for a, b in zip(P, P[1:]): l = math.hypot(b[0] - a[0], b[1] - a[1]); L.append(L[-1] + l); M.append(M[-1] + l * (dense if a[2] * b[2] + a[3] * b[3] < .99999 else 1))
    k = round(n * M[-1] / L[-1]); T, j = [], 0
    for i in range(k):
        t = M[-1] * i / k
        while M[j + 1] < t: j += 1
        T.append((L[j] + (L[j + 1] - L[j]) * (t - M[j]) / max(1e-9, M[j + 1] - M[j])) / L[-1])
    return T
def curtain(s, out, z0, z1, n, eyes, fin, panel, line, fl=.052, bay=.30, deep=.030, void=(), dense=3.1):
    """vertical fins round an outline (n at an even step, more in the corners), pushed aside round `eyes` = [(place in n-ths, z centre, half width, half height)], glass panels between them"""
    at, per = loop_path(out, 0); T = fin_places(out, n, dense); n0, n = n, len(T); T.append(T[0] + 1); step = per / n0; mids = [(T[i] + T[i + 1]) / 2 for i in range(n)]; ey = [(min(mids, key=lambda m: abs((m - (k + .5) / n0 + .5) % 1 - .5)), zc, hw, hh) for k, zc, hw, hh in eyes]
    prof = lambda z, zc, hh: math.cos(math.pi / 2 * min(1, abs(z - zc) / hh)) ** 1.7
    def shift(i, z):
        t = T[i]; d = 0
        for sc, zc, hw, hh in ey:
            if abs(z - zc) < hh:
                q = (t - sc + .5) % 1 - .5; g = abs(q) * per
                if g < bay: d += math.copysign(hw * prof(z, zc, hh) * (1 - g / bay) ** 1.35, q)
        return t + d / per
    zs = sorted({round(z0 + (z1 - z0) * k / 14, 4) for k in range(15)} | {round(max(z0, min(z1, zc + hh * j / 11)), 4) for _, zc, _, hh in ey for j in range(-11, 12)}); w, ch = .0040, .0018
    near = lambda i: any(abs((T[i] - e[0] + .5) % 1 - .5) * per < bay for e in ey)
    for i in range(n):
        Z = zs if near(i) else [z0, (z0 + z1) / 2, z1]; R, N = [], []
        for z in Z:
            x, y, nx, ny = at(shift(i, z)); tx, ty = -ny, nx; D = deep + (.0009, -.0009, 0)[i % 3]; w = .0048 if (T[i + 1] - T[i]) * per < step * .7 else .0040; q = lambda a, d: (x + tx * a + nx * d, y + ty * a + ny * d, z); R.append([q(-w, -.012), q(-w, D - ch), q(-w + ch, D), q(w - ch, D), q(w, D - ch), q(w, -.012)]); N.append([(-tx, -ty, 0), (-tx, -ty, 0), (nx, ny, 0), (nx, ny, 0), (tx, ty, 0), (tx, ty, 0)])
        for a, b, na, nb in zip(R, R[1:], N, N[1:]): s.strip(a, b, na, nb, fin)
        for r, nz in ((R[0], -1), (R[-1], 1)): s.poly(r if nz > 0 else r[::-1], fin, (0, 0, nz))
    nf = round((z1 - z0) / fl); fh = (z1 - z0) / nf
    for i in range(n):
        mine = [e for e in ey if abs((mids[i] - e[0] + .5) % 1 - .5) * per < (T[i + 1] - T[i]) * per * .6]
        for f in range(nf):
            a, b = z0 + f * fh, z0 + (f + 1) * fh; m = (a + b) / 2
            if any(lo < m < hi for lo, hi in void): continue
            if any(abs(m - e[1]) < e[3] and e[2] * prof(m, e[1], e[3]) > .008 for e in mine): continue
            for lo, hi, mt, d in ((a, a + fh * .30, line, -.002), (a + fh * .30, b, panel, -.002)):
                p0, p1, p2, p3 = at(shift(i, lo)), at(shift(i + 1, lo)), at(shift(i + 1, hi)), at(shift(i, hi)); no = ((p0[2] + p1[2]) / 2, (p0[3] + p1[3]) / 2, 0); s.poly([(p[0] + p[2] * d, p[1] + p[3] * d, z) for p, z in ((p0, lo), (p1, lo), (p2, hi), (p3, hi))], mt, _n(no), wob=.010 if mt is panel else 0)
    return per
def capitaspring():
    s = Soup(11); fin = mat('cs-fin', '#EDEFF0', rough=.28, metal=.25, coat=.5, coat_rough=.1, ao=.35, ao_dist=.06); pan = office('#2C3A45', lit=.35); lin_m = mat('cs-spandrel', '#1C252D', rough=.35, coat=.4); slab = mat('cs-slab', '#EFEAE0', rough=.5, ao=.5); core = mat('cs-core', '#CFC6B8', rough=.6); terra = mat('cs-terrazzo', '#D08367', rough=.6, sss=.1, ao=.5); warm = office('#8A6A44', lit=.8); G = [leafy(c, var=.2) for c in ('leaf_dark', 'leaf', 'leaf_lime')]; deepg = leafy('#23482C', var=.1); W4 = [G[0], G[0], G[1], G[1], G[2]]; tr = mat('trunk', 'wood_dark', rough=.8); lm = lamp(); sky = lamp('#FFF3D8', glow_k=3.2, night_glow=9)
    W, D, R = .51, .485, .055; H = 3.34; out = Outline(rect(W, D), R, 8); n = 72; q = s.q
    o0, o1, rf = 1.38, 2.10, 2.98
    def side(k, u): return round((k * 0 + u) * n)       # position on the perimeter, 0..1 from the front left corner
    P = 2 * (W + D); f0, r0, b0, l0 = (.0, W / P, (W + D) / P, (2 * W + D) / P); w_, d_ = W / P, D / P; g = lambda s0, L, u: int((s0 + L * u) * n)
    eyes = [(g(f0, w_, .24), 1.7, 0.069, 0.355), (g(f0, w_, .56), 1.77, 0.076, 0.345), (g(f0, w_, .86), 1.69, 0.060, 0.325), (g(r0, d_, .30), 1.76, 0.069, 0.345), (g(r0, d_, .68), 1.7, 0.074, 0.355), (g(b0, w_, .25), 1.7, 0.069, 0.355), (g(b0, w_, .62), 1.76, 0.076, 0.345), (g(l0, d_, .32), 1.74, 0.071, 0.345), (g(l0, d_, .72), 1.69, 0.069, 0.345),
            (g(f0, w_, .36), .74, .060, .36), (g(f0, w_, .70), .60, .055, .33), (g(r0, d_, .45), .70, .060, .36), (g(b0, w_, .40), .66, .058, .34), (g(l0, d_, .5), .68, .058, .34),
            (g(f0, w_, .38), 3.14, .064, .17), (g(f0, w_, .76), 3.12, .048, .16), (g(r0, d_, .50), 3.14, .064, .17), (g(b0, w_, .45), 3.14, .064, .17), (g(l0, d_, .5), 3.14, .060, .17)]
    curtain(s, out, .17, H, n, eyes, fin, pan, lin_m, void=((3.0, 9),))
    # solid floors behind the glass, set back where the curtain opens
    lob = mat('cs-lobby', '#3A342E', rough=.3, coat=.5); tim = mat('cs-timber', '#A9713F', rough=.55); s.prism(Outline(rect(W - .11, D - .11), .02, 4), -.012, .30, lob, .003)
    def lobby(w, d, x, y):      # glazed lobby behind warm timber slats
        for a, b, no in Outline(rect(w, d, x, y), .002, 1).walls():
            fr = frame(a, b, -.012, .185); n_ = max(3, round(fr.w / .026)); s.bar(fr, 0, fr.w, 0, .010, -.004, .010, slab, .002); s.bar(fr, 0, fr.w, .160, .172, -.004, .008, tim, .001)
            for k in range(n_):
                u0, u1 = fr.w * k / n_, fr.w * (k + 1) / n_; s.poly([fr.p(u0 + .001, .010, .001), fr.p(u1 - .001, .010, .001), fr.p(u1 - .001, .160, .001), fr.p(u0 + .001, .160, .001)], warm, fr.n, wob=.01); s.bar(fr, u0 - .0022, u0 + .0022, .008, .162, 0, .009, tim, .001)
    lobby(W - .108, D - .108, 0, 0); s.prism(Outline(rect(W - .024, D - .024), .045, 6), .17, .215, slab, .004, floor=True)
    s.prism(Outline(rect(W - .17, D - .17), .03, 4), .21, 1.0, warm, .003); s.prism(Outline(rect(W - .03, D - .03), .043, 6), 1.0, o0, lin_m, .003, floor=True); s.prism(Outline(rect(W - .03, D - .03), .043, 6), o1, rf, lin_m, .003, floor=True)
    s.prism(Outline(rect(W - .022, D - .022), .046, 6), o0 - .012, o0 + .012, slab, .004, terra, True); s.prism(Outline(rect(W - .022, D - .022), .046, 6), o1 - .016, o1 + .01, slab, .004, floor=True); s.prism(Outline(rect(W - .022, D - .022), .046, 6), rf - .01, rf + .012, slab, .004, terra)
    for z in (.36, .52, .68, .84): s.prism(Outline(rect(W - .03, D - .03), .043, 6), z, z + .014, slab, .003, floor=True); s.prism(Outline(rect(W - .034, D - .034), .043, 6), z + .012, z + .028, terra, .003)
    cols = [(x * .5 * (W - .09), y * .5 * (D - .09)) for x in (-1, -.33, .33, 1) for y in (-1, 1)] + [(x * .5 * (W - .09), y * .5 * (D - .09)) for x in (-1, 1) for y in (-.33, .33)]
    for x, y in cols: s.rod((x, y, -.002), (x, y, .19), .010, slab, 14); s.rod((x, y, .21), (x, y, 1.0), .008, slab, 12); s.rod((x, y, o0), (x, y, o1), .009, slab, 14)
    s.prism(Outline(rect(W - .16, D - .16), .03, 4), o1 - .022, o1 - .014, sky, .002, floor=True); s.prism(Outline(rect(W - .30, D - .28), .03, 4), .98, .992, lm, .002, floor=True)
    # Green Oasis: a wavy terracotta ramp climbs round the core, thick planting on every turn
    s.prism(Outline(rect(.20, .17), .03, 6), o0, o1, core, .003); N = 120; turns = 1.9; ra = lambda a, k: (k * (W / 2 - .045) * math.copysign(abs(math.cos(a)) ** .62, math.cos(a)), k * (D / 2 - .045) * math.copysign(abs(math.sin(a)) ** .62, math.sin(a)))
    pts = [(a, o0 + .02 + (o1 - o0 - .16) * i / N) for i, a in ((i, i / N * turns * TAU - 1.2) for i in range(N + 1))]; A, B, C, E = [], [], [], []
    for a, z in pts: k = .97 + .035 * math.sin(a * 5); x, y = ra(a, k); i, j = ra(a, .50); A.append((x, y, z - .012)); B.append((x, y, z + .024)); C.append((x * .95, y * .95, z + .024)); E.append((i, j, z + .012))
    nn = [_n((x, y, 0)) for x, y, _ in A]; up = [(0, 0, 1)] * len(A); s.strip(A, B, nn, nn, terra); s.strip(B, C, up, up, terra); s.strip([(x, y, z - .012) for x, y, z in C], E, up, up, G[1]); s.strip(E[::-1], A[::-1], [(0, 0, -1)] * len(A), [(0, 0, -1)] * len(A), slab)
    # a thin rail on the outer edge of the ramp
    rail = mat('cs-rail', '#D9DCDD', rough=.3, metal=.7); RP = [(B[i][0] * .985, B[i][1] * .985, B[i][2] + .034) for i in range(0, N + 1, 2)]
    for i, (p, r) in enumerate(zip(RP, RP[1:])):
        s.rod(p, r, .0017, rail, 5, caps=False); s.rod((p[0], p[1], p[2] - .017), (r[0], r[1], r[2] - .017), .0010, rail, 4, caps=False)
        if i % 2 == 0: s.rod((p[0], p[1], p[2] - .036), p, .0014, rail, 5, caps=False)
    # the core is a hanging garden: lumpy green, then leaves like shingles
    for k, (a, b, _) in enumerate(Outline(rect(.206, .176), .004, 2).walls()): s.carpet(frame(a, b, o0 + .012, o1 - .024), G, deepg, .0165, 2.9, .024, seed=k * 1.7 + .4)
    for i in range(4): x, y = [(-1, -1), (1, -1), (1, 1), (-1, 1)][i]; [s.bush((x * .106, y * .091, o0 + .03 + j * .047), q.uniform(.017, .025), W4, 64, deepg) for j in range(15)]
    # planting along both sides of the ramp, and stems that trail over its edge
    for k, (a, z) in enumerate(pts[1::3]):
        x, y = ra(a + q.uniform(-.05, .05), q.uniform(.70, .84)); g = q.random()
        if g < .62: s.bush((x, y, z + .022), q.uniform(.022, .038), [q.choice(G), G[1]], 80, deepg)
        else: s.fern((x, y, z + .018), q.uniform(.045, .070), [G[1], G[2]], 12)
        x, y = ra(a, .57); s.bush((x, y, z + .020), q.uniform(.020, .030), W4, 70, deepg)
    for i in range(4, N - 2, 2):
        x, y, z = B[i]; o = nn[i]
        if q.random() < .72: s.vine((x, y, z - .002), q.uniform(.05, .17), [q.choice(G), G[1]], o, q.uniform(.0085, .012))
    for e in eyes[:9]:       # trees in every opening, so the garden reads from the street
        ed = lambda v, ins, z: (*loop_path(out, ins)[0]((e[0] + .5 + v) / n)[:2], z); no = (*loop_path(out, 0)[0]((e[0] + .5) / n)[2:], 0)
        s.tree(ed(q.uniform(-.7, .7), .052, o0 + .01), q.uniform(.15, .30), .066, [q.choice(G), G[1]], tr, 170, deepg)
        for v in (-2.2, -1.3, -.4, .5, 1.4, 2.3): s.bush(ed(v, .016, o0 + .016 + abs(v) * .006), q.uniform(.020, .028), [q.choice(G), G[1]], 76, deepg)
        s.fern(ed(.9, .040, o0 + .02), .075, [G[2], G[1]], 13, out=no); s.fern(ed(-1.2, .040, o0 + .02), .060, [G[1]], 11, out=no)
        for v in (-1.7, -1., -.3, .4, 1.1, 1.8): s.vine(ed(v, .010, o0 + .020), q.uniform(.03, .07), [G[1], G[2]], no, .0095)
        for v in (-1.8, -.9, 0, .9, 1.8): s.bush(ed(v, .034, o1 - .034), .020, W4, 64, deepg); s.vine(ed(v + .3, .028, o1 - .030), q.uniform(.05, .15), [q.choice(G), G[1]], no, .010)
        x, y, _ = ed(0, .040, 0); s.rod((x * .82, y * .82, o1 - .05), (x * .82, y * .82, o1 - .02), .008, lm, 10)
    for e in eyes[9:14]:
        for z in (.38, .54, .70, .86):
            at, per = loop_path(out, .034); x, y, _, _ = at((e[0] + .5) / n + q.uniform(-.012, .012))
            if abs(z - e[1]) < e[3] * .8: s.bush((x, y, z + .012), q.uniform(.026, .036), [q.choice(G), G[1]], 70, deepg); s.vine((*at((e[0] + .8) / n)[:2], z + .012), .05, [G[1], G[2]], (*at((e[0] + .8) / n)[2:], 0), .010)
    # sky garden inside the crown
    s.prism(Outline(rect(.17, .15, .11, .10), .012, 4), rf, H - .05, core, .005)
    for k in range(4): s.prism(Outline([(.21 * math.cos(a) * (1 - .17 * k) * (1 + .10 * math.sin(3 * a + k)) - .045 + .01 * k, .175 * math.sin(a) * (1 - .17 * k) * (1 + .10 * math.sin(3 * a + k)) - .015) for a in [i / 40 * TAU for i in range(40)]], .002, 2), rf + .024 * k, rf + .024 * (k + 1) + .012, terra, .004, G[0])
    for k in range(4):       # low planting on every terrace of the sky garden
        n_ = 26 - 5 * k
        for i in range(n_): a = (i + q.uniform(-.25, .25)) / n_ * TAU; f = (1 - .17 * k) * (1 + .10 * math.sin(3 * a + k)); s.bush(((.21 * f - .017) * math.cos(a) - .045 + .01 * k, (.175 * f - .017) * math.sin(a) - .015, rf + .024 * (k + 1) + .013), q.uniform(.013, .018), [q.choice(G), G[1]], 64, deepg)
    for _ in range(46): a, r = q.uniform(0, TAU), q.uniform(.35, 1); x, y = .23 * math.cos(a) * r - .02, .20 * math.sin(a) * r; s.bush((x, y, rf + .105 * (1 - r) + .022), q.uniform(.020, .034), [q.choice(G), G[1]], 70, deepg)
    for x, y, h, r in ((-.18, -.16, .13, .055), (.02, -.17, .16, .062), (.19, -.14, .12, .055), (-.19, .08, .15, .060), (-.05, .17, .17, .055), (.0, .0, .16, .05)): s.tree((x, y, rf + .02), h, r, [q.choice(G), G[1]], tr, 130, deepg)
    # the lower shoulder of the podium, the same curtain at a quarter of the height, planted on top
    sw, sd, sh, sx, sy = .20, .34, .86, W / 2 + .070, -.064; so = Outline(rect(sw, sd, sx, sy), .05, 8); m = 41; g2 = lambda u: int(u * m); per = 2 * (sw + sd); ye = [(g2((sw + sd * .28) / per), .50, .055, .26), (g2((sw + sd * .72) / per), .60, .058, .27), (g2(sw * .62 / per), .56, .046, .26), (g2((sw + sd + sw * .4) / per), .55, .046, .26)]
    curtain(s, so, .17, sh, m, ye, fin, pan, lin_m, void=((sh - .06, 9),), bay=.2)
    s.prism(Outline(rect(sw - .08, sd - .10, sx, sy), .02, 4), -.012, .30, lob, .003); lobby(sw - .078, sd - .098, sx, sy); s.prism(Outline(rect(sw - .10, sd - .12, sx, sy), .02, 4), .2, sh - .07, warm, .003)
    for z in (.17, .36, .52, .68, sh - .075): s.prism(Outline(rect(sw - .026, sd - .026, sx, sy), .038, 6), z, z + .016, slab, .003, terra, True)
    for x, y in [(sx + .07, sy + v * .14) for v in (-1, -.33, .33, 1)]: s.rod((x, y, -.002), (x, y, sh - .08), .009, slab, 12)
    for e in ye:
        at, _ = loop_path(so, .030)
        for z in (.38, .54, .70):
            for v in (0, 1.4): x, y, _, _ = at((e[0] + v) / m); s.bush((x, y, z), q.uniform(.026, .034), [q.choice(G), G[1]], 70, deepg)
    for k in range(16): s.bush((sx + q.uniform(-.06, .07), sy + q.uniform(-.14, .14), sh - .05), q.uniform(.026, .040), [q.choice(G), G[1]], 80, deepg)
    for y in (-.105, .02, .115): s.tree((sx + .02, sy + y, sh - .06), .08, .05, [q.choice(G), G[1]], tr, 110, deepg)
    return s, H

def land_tower():
    s = Soup(13); wh = joints(mat('slt-white', '#F0EEE8', rough=.36, coat=.35, ao=.5), .038, 0, .0008, .86); gl = office('#26323B', lit=.55); roof = clay('concrete', ao=.4); W, D, H = .43, .40, 2.36; out = Outline(rect(W, D), .008, 3); z0 = .17; nf = 34; fh = (H - .100 - z0) / nf; zt = z0 + nf * fh; pier = .030      # blank white band under the roof: a storey and a half
    s.prism(Outline(rect(W - .05, D - .05), .006, 3), 0, z0, gl, .003); s.prism(Outline(rect(W - .036, D - .036), .006, 3), z0 - .02, H - .06, gl, .003, floor=True)
    def pat(fr, i):
        plant = 19; top = zt - z0; edge = fr.w - pier
        for f in range(nf):
            v = f * fh
            if f == plant: s.bar(fr, pier, edge, v - fh * .45, v + fh, -.03, -.013, gl, .001); [s.bar(fr, u - .0012, u + .0012, v, v + fh, -.02, -.010, wh, .0004) for u, _ in spans(pier, edge, 26, 0)]; continue      # the tall dark plant floor
            s.bar(fr, pier - .002, edge + .002, v, v + fh * .52, -.03, .004, wh, .003); n = 15
            for k in range(n): u0, u1 = pier + (edge - pier) * k / n, pier + (edge - pier) * (k + 1) / n; s.poly([fr.p(u0 + .0007, v + fh * .5, -.013), fr.p(u1 - .0007, v + fh * .5, -.013), fr.p(u1 - .0007, v + fh, -.013), fr.p(u0 + .0007, v + fh, -.013)], gl, fr.n, wob=.012)
        s.bar(fr, .004, fr.w - .004, top, top + .040, -.020, .0032, wh, .003)      # soffit under the blank white band
        for u in (1 / 3, 2 / 3):      # double ribs, each on its own from the pavement to above the roof, where they are cut on the slant, high at the front
            for e in (-.0115, .0115):
                c = pier + (edge - pier) * u + e; w, ch = .0070, .0018; R_ = H - z0; o = Outline([(.022, -z0), (.022, R_ + .076), (.012, R_ + .076), (-.034, R_ + .004), (-.034, R_ - .050), (-.012, R_ - .050), (-.012, -z0)], .0022, 3); P0, P1 = o.at(0), o.at(ch); V_ = lambda q, k: [fr.p(c + k, v, d) for d, v, _, _ in q]; N_ = lambda k: [_n(_a((0, 0, 0), (nx, fr.n), (ny, (0, 0, 1)), (k, fr.u))) for _, _, nx, ny in P0]
                s.strip(V_(P0, -w + ch), V_(P0, w - ch), N_(0), N_(0), wh, True)
                for g in (-1, 1): s.strip(V_(P0, g * (w - ch)), V_(P1, g * w), N_(0), [tuple(g * k for k in fr.u)] * len(P0), wh, True); s.face(V_(P1, g * w), wh, tuple(g * k for k in fr.u))
    s.shell(out, z0, H - .02, wh, pat); s.parapet(Outline(rect(W + .008, D + .008), .007, 5), zt, H - zt, .026, wh, roof, .0035, -(H - .054 - zt))
    for x in (-1, 1):
        for y in (-1, 1): s.prism(Outline(rect(.034, .034, x * (W / 2 + .0036 - .017), y * (D / 2 + .0036 - .017)), .0066, 5), 0, zt + .02, wh, .002)      # flush corner piers
    dk = mat('slt-louvre', '#8E9291', rough=.5, metal=.3); wt = mat('slt-plant', '#D9D8D2', rough=.55)
    s.box((.20, .13, .052), (-.02, .02, H - .054), wt, .005); s.box((.10, .09, .030), (-.05, .02, H - .003), wt, .005)
    for x in (.10, .145): s.box((.036, .15, .030), (x, 0, H - .054), dk, .003); [s.rod((x, y, H - .026), (x, y, H - .018), .013, wt, 18) for y in (-.05, 0, .05)]
    for k in range(6): s.box((.0016, .125, .0022), (-.112 + k * .034, .02, H - .002), dk, .0004)
    s.rod((-.16, -.12, H - .05), (-.16, -.12, H + .10), .0022, dk, 6)
    for f in (-1, 1): s.box((W + .012, .08, .012), (0, f * (D / 2 + .012), z0 - .02), wh, .004)
    return s, H

def station():
    """Raffles Place station entrance: the white shaped gable, arches and pilasters of the old department store, in miniature"""
    s = Soup(15); iv = mat('mrt-ivory', 'ivory', rough=.45, coat=.2, ao=.6, ao_dist=.05); dk = office('#3A4A4E', lit=.9); rf = mat('mrt-roof', '#7FA08E', rough=.5, ao=.5); W, D, H = .30, .13, .115
    for f in (-1, 1):
        fr = frame((-W / 2, -D / 2), (W / 2, -D / 2), 0, H) if f < 0 else frame((W / 2, D / 2), (-W / 2, D / 2), 0, H); s.punched(fr, [(.018, .058), (.072, .098), (.115, .185), (.202, .228), (.242, .282)], [(.012, .078)], .012, iv, dk, .002, split=2, bar=iv)
        for u in (.008, .065, .106, .194, .235, .292): s.bar(fr, u - .005, u + .005, 0, H - .012, 0, .008, iv, .002); s.bar(fr, u - .007, u + .007, H - .022, H - .015, 0, .011, iv, .0015)
        s.bar(fr, -.004, W + .004, H - .014, H, -.01, .014, iv, .003)
        G = [(.095, 0), (.205, 0), (.205, .012), (.190, .016), (.186, .034), (.172, .042), (.166, .058), (.150, .066), (.134, .058), (.128, .042), (.114, .034), (.110, .016), (.095, .012)]
        for _ in range(3): G = G[:3] + [((a[0] * (1 - t) + b[0] * t), (a[1] * (1 - t) + b[1] * t)) for a, b in zip(G[2:-1], G[3:]) for t in (.25, .75)] + G[-1:]
        F = [fr.p(u, H + v, .009) for u, v in G]; B = [fr.p(u, H + v, -.016) for u, v in G]; s.face(F, iv, fr.n); s.face(B, iv, tuple(-c for c in fr.n)); m = len(G); T = []      # the gable is a real wall, .025 thick
        for i in range(m): a, b = G[i - 1], G[(i + 1) % m]; T.append(_n((b[1] - a[1], a[0] - b[0], 0))[:2])
        # a moulded coping runs along its edge, front and back: two straight feet and one unbroken curve, mitred where they meet
        c0, c1 = G[2], G[-1]; mid = [(*G[i], *T[i], *T[i]) for i in range(3, m - 1) if math.dist(G[i], c0) > .004 and math.dist(G[i], c1) > .004]; k0, k1 = mid[0][2:4], mid[-1][2:4]
        for run in ([(c0[0], -.004, 1, 0, 1, 0), (*c0, 1, 1, 1, 0)], [(*c0, 1, 1, *k0)] + mid + [(*c1, -1, 1, *k1)], [(*c1, -1, 1, -1, 0), (c1[0], -.004, -1, 0, -1, 0)]):
            O_ = lambda e, d: [fr.p(u + e * ou, H + v + e * ov, d) for u, v, ou, ov, _, _ in run]; nu = [_a((0, 0, 0), (nx, fr.u), (ny, (0, 0, 1))) for *_, nx, ny in run]; nf_, nb = [fr.n] * len(run), [tuple(-c for c in fr.n)] * len(run); inn = [tuple(-c for c in v) for v in nu]
            for p0, p1, q0, q1 in ((O_(-.004, .009), O_(-.004, .0125), inn, inn), (O_(-.004, .0125), O_(.0025, .0125), nf_, nf_), (O_(.0025, .0125), O_(.0025, -.0195), nu, nu), (O_(.0025, -.0195), O_(-.004, -.0195), nb, nb), (O_(-.004, -.0195), O_(-.004, -.016), inn, inn)): s.strip(p0, p1, q0, q1, iv)
        s.lathe([(.0001, 0), (.011, 0), (.012, .002), (.012, .004)], dk, (0, 0, 0), 4) if 0 else None
        s.rod(fr.p(.15, H + .034, .004), fr.p(.15, H + .034, .011), .012, iv, 20); s.rod(fr.p(.15, H + .034, .010), fr.p(.15, H + .034, .0125), .008, dk, 20)
    for x in (-1, 1): fr = frame((W / 2, -D / 2), (W / 2, D / 2), 0, H) if x > 0 else frame((-W / 2, D / 2), (-W / 2, -D / 2), 0, H); s.punched(fr, spans(.012, D - .012, 2, .55), [(.02, .08)], .010, iv, dk, .002)
    # one hipped roof over the whole hall, and a taller cross roof that runs from gable to gable
    e = D / 2 - .002; z = H - .001; r = .034; wx = W / 2 + .002; hx = wx - .030; cw, cr = .064, .047; ye = D / 2 - .012; seam = mat('mrt-seam', '#6C8D7B', rough=.5, ao=.5); U = (0, 0, 1)
    for f in (-1, 1): s.poly([(-wx, f * e, z), (wx, f * e, z), (hx, 0, z + r), (-hx, 0, z + r)], rf, _n((0, f * r, e)))
    for x in (-1, 1): s.poly([(x * wx, -e, z), (x * wx, e, z), (x * hx, 0, z + r)], rf, _n((x * r, 0, .030)))
    for x in (-1, 1): s.poly([(x * cw, -ye, z + .001), (x * cw, ye, z + .001), (0, ye, z + cr), (0, -ye, z + cr)], rf, _n((x * cr, 0, cw)))
    for x in [i * .0135 for i in range(-10, 11)]:      # standing seams
        if abs(x) > cw * .45 and abs(x) < hx: [s.beam((x, f * e, z + .0008), (x, 0, z + r + .0008), .0014, .0022, seam, .0004) for f in (-1, 1)]
    for y in [i * .0135 for i in range(-3, 4)]: [s.beam((x * cw, y, z + .002), (0, y, z + cr + .0008), .0014, .0022, seam, .0004) for x in (-1, 1)]
    s.rod((-hx, 0, z + r), (hx, 0, z + r), .0032, seam, 10); s.rod((0, -ye, z + cr), (0, ye, z + cr), .0036, seam, 10)
    for x in (-1, 1): [s.rod((x * wx, f * e, z), (x * hx, 0, z + r), .0026, seam, 8) for f in (-1, 1)]
    s.prism(Outline(rect(W + .05, D + .05), .012, 4), -.012, .004, iv, .003); return s
def limb(s, P, m, seg=18, sub=8):
    """soft organic limb: points (x, y, z, radius) joined by a smooth curve, rounded ends"""
    Q = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for k in range(sub): t = k / sub; Q.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(4)))
    Q.append(P[-1]); D = [_n(_a(Q[min(i + 1, len(Q) - 1)][:3], (-1, Q[max(0, i - 1)][:3]))) for i in range(len(Q))]; e0, e1 = Q[0], Q[-1]; H = [math.pi / 2 * k / 4 for k in range(4)]
    Q = [(*_a(e0[:3], (-e0[3] * math.cos(h), D[0])), e0[3] * math.sin(h) + 1e-5) for h in H] + Q + [(*_a(e1[:3], (e1[3] * math.sin(h), D[-1])), e1[3] * math.cos(h) + 1e-5) for h in H[1:] + [math.pi / 2]]; D = [D[0]] * 4 + D + [D[-1]] * 4; R, N = [], []; u = (0, 1, 0)
    for i, (x, y, z, r) in enumerate(Q):
        d = D[i]; w = _n(_x(d, u)); u = _n(_x(w, d)); g = (Q[min(i + 1, len(Q) - 1)][3] - Q[max(0, i - 1)][3]) / max(1e-6, math.dist(Q[min(i + 1, len(Q) - 1)][:3], Q[max(0, i - 1)][:3])); n = [_a((0, 0, 0), (math.cos(k / seg * TAU), w), (math.sin(k / seg * TAU), u)) for k in range(seg)]; R.append([_a((x, y, z), (r, v)) for v in n]); N.append([_n(_a(v, (-max(-6, min(6, g)), d))) for v in n])
    for k in range(len(R) - 1): s.strip(R[k], R[k + 1], N[k], N[k + 1], m, True)
def bronze():
    """the reclining figure outside OCBC: raised knees with a hollow under them, an arched torso, a tiny head"""
    s = Soup(27); m = mat('bronze', '#7F5C33', rough=.34, metal=.85, coat=.3, ao=.4)
    limb(s, [(-.098, -.004, .010, .010), (-.086, -.004, .030, .0105), (-.066, -.003, .048, .0135), (-.046, 0, .034, .0120), (-.026, .002, .016, .0125), (-.004, .002, .017, .0145), (.016, .001, .020, .0130)], m)
    limb(s, [(-.090, .014, .008, .0080), (-.066, .015, .010, .0085), (-.040, .012, .012, .0100), (-.014, .006, .014, .0110)], m)
    limb(s, [(.006, .001, .015, .0135), (.022, .001, .026, .0125), (.033, .001, .046, .0125), (.040, 0, .062, .0140), (.045, 0, .074, .0085), (.048, 0, .084, .0048), (.051, 0, .094, .0072), (.054, 0, .101, .0060)], m)
    limb(s, [(.036, -.008, .064, .0070), (.052, -.013, .052, .0066), (.062, -.014, .030, .0062), (.066, -.012, .007, .0068)], m)
    limb(s, [(.038, .009, .062, .0070), (.050, .014, .046, .0062), (.050, .015, .022, .0058), (.046, .014, .006, .0066)], m); s.prism(Outline(rect(.215, .062, -.016, 0), .012, 5), -.012, .002, mat('bronze-base', '#8C857A', rough=.6), .002); return s

def build():
    stone = clay('stone', bump=.05); pave = clay('#D8CEBF', bump=.04); line = clay('#B9AC98', bump=.0); O = []; g = Soup(21); BZ = .05
    g.prism(Outline(rect(2.66, 2.02), .16, 14), 0, BZ - .012, stone, .010); g.prism(Outline(rect(2.60, 1.96), .14, 14), BZ - .02, BZ, pave, .006)
    for i in range(1, 32): x = -1.28 + i * .08; e = .975 if abs(x) < 1.14 else .91; g.box((.0022, 2 * e, .0006), (x, 0, BZ), line, .0001)
    for i in range(1, 24): y = -.98 + i * .08; e = 1.29 if abs(y) < .84 else 1.22; g.box((2 * e, .0022, .0006), (0, y, BZ), line, .0001)
    O.append(g.done('cbd-ground'))
    def put(name, s, x, y, rot=0): o = s[0].done('cbd-' + name, (x, y, BZ)) if isinstance(s, tuple) else s.done('cbd-' + name, (x, y, BZ)); o.rotation_euler.z = rot; O.append(o); return o
    put('ocbc', ocbc(), -.86, -.52)
    put('uob1', uob(3.40, [(2.04, octagon(.315, .50)), (2.52, star(.262, .400)), (2.92, star(.225, .366))], 3, .218), -.46, .44)
    put('uob2', uob(1.96, [(1.12, octagon(.235, .375)), (1.40, star(.196, .300)), (1.62, star(.168, .272))], 4, .165), -1.02, .70)
    put('uob-hall', uob_hall(-.86, -.70, .62, .24), 0, 0)
    put('raffles1', raffles_one(), .195, .62)
    put('raffles2', raffles_two(), -.08, -.13)
    put('capitaspring', capitaspring(), .500, -.45)
    put('landtower', land_tower(), 1.068, -.04)
    put('station', station(), -.05, -.66).scale = (1.22,) * 3
    b = put('bronze', bronze(), -.66, -.85); b.location.z = BZ + .012; b.scale = (1.35,) * 3; b.rotation_euler.z = -.12
    # planting beds and lamps on the square
    p = Soup(23); G = [leafy(c, var=.2) for c in ('leaf', 'leaf_dark', 'sage', 'leaf_lime')]; pl = clay('ivory'); lm = lamp(); po = mat('lamp-post', 'ink', rough=.4, metal=.6)
    lawn = mat('lawn', 'grass', rough=.8, sss=.2, bump=.4, bump_scale=160, ao=.4)
    for x, y, w, d in ((.10, -.86, .16, .10), (-.30, -.86, .12, .10), (-.45, -.18, .22, .14), (.62, .13, .16, .12), (.98, .62, .34, .16), (-.62, .065, .20, .09)):
        o = Outline(rect(w, d, x, y), .03, 6); p.parapet(o, BZ, .024, .010, pl, lawn, .004, -.014)
        for k in range(int(w * d * 900)): p.bush((x + p.q.uniform(-.5, .5) * (w - .05), y + p.q.uniform(-.5, .5) * (d - .05), BZ + .024), p.q.uniform(.014, .026), [p.q.choice(G), G[0]], 64, G[1])
    for x, y in ((.02, -.47), (-.32, -.64), (-.46, -.80), (.225, -.81), (.36, -.88), (1.18, -.80), (.70, -.88), (1.16, .52), (.76, .52)): p.rod((x, y, BZ), (x, y, BZ + .11), .0028, po, 8); p.lathe([(max(.0002, .0125 * math.cos(t)), .0135 + .0145 * math.sin(t)) for t in [-math.pi / 2 + math.pi * k / 12 for k in range(13)]], lm, (x, y, BZ + .108), 24, soft=80); p.lathe([(.008, 0), (.006, .006), (.003, .010)], po, (x, y, BZ), 12)
    O.append(p.done('cbd-planting')); return O
REVIEW = dict(res=(900, 900), views=((-14, 13), (38, 20), (165, 16), (-60, 34)), close=[(20, 6, .30, (.70, .22, .54)), (-24, 14, .30, (.22, .2, .35)), (-6, 14, .22, (.42, .10, .05)), (-30, 22, .36, (.62, .3, .86)), (-20, 40, .13, (.48, .17, .04)), (50, 24, .26, (.88, .55, .68))])
