"""Tangs department store and the Marriott tower at Scotts Road corner. What makes it itself (refs/claude/tangs, refs/web/orchard/02):
1. a white octagonal tower: eight round columns that run the full height, floors drawn as double white beams, brown glass set back between them
2. a huge flared octagonal roof on top: oxblood underside with ribs, stone bracket sets below it, green tiles, a red ball at the tip
3. a wide low store with one long green tiled roof that floats over a dark open gallery, corners tipped up
4. granite wall, a band of square Chinese fret and a white balustrade with ball posts under that gallery
5. a porch with two more green roofs, one above the other, red beams and fat red columns, lanterns
6. a row of small white carved posts on the long ridge
Separate objects: tangs-store, tangs-tower (columns, floors), tangs-crown (the roof, can be dropped on last), tangs-lights (lanterns), tangs-panel (blank light panel). Front is -y."""
from orkit import *
RED = '#A5342A'; OX = '#6E2A27'
def rough_dir(a, b): d = Vector(b) - Vector(a); return d.normalized(), d.length
def china_roof(outer, inner, ze, zr, mt, closed=True, lift=.05, flare=.03, reach=.16, sp=.021, r=.0062, curve=1.5, thick=.016, soffit=.8, ribs=.045, hip=.010, joints=6, bulbs=None, wall_at=None):
    """tiled roof between an eave outline and a ridge outline (same number of corners, counter-clockwise). Rows of barrel tiles run straight down each slope and are cut by the hips; corners sweep out and up.
    mt = dict(tile, pan, ridge, soffit, rib). wall_at = (t, z): a red board from the soffit down to height z, so nobody can look in under the tiles. lift/flare/reach = how high, how far, from how far along the eave a corner turns up."""
    n = len(outer); E = range(n if closed else n - 1); rows, L, hips, rib = [], [], [], []; A3 = [Vector((*p, 0)) for p in outer]; B3 = [Vector((*p, 0)) for p in inner]
    bis = [(a - b).normalized() for a, b in zip(A3, B3)]; free = [closed or 0 < i < n - 1 for i in range(n)]
    for i in E:
        j = (i + 1) % n; A, B, a, b = A3[i], A3[j], B3[i], B3[j]; d = (B - A).normalized(); W = Vector((-d.y, d.x, 0)); w = (a - A).dot(W); hl = lambda t, A=A, a=a, d=d: (a - A).dot(d) * t; hr = lambda t, A=A, B=B, b=b, d=d: (B - A).dot(d) + (b - B).dot(d) * t
        def P(e, t, dz=0., A=A, d=d, W=W, w=w, hl=hl, hr=hr, i=i, j=j):
            p = A + d * e + W * (w * t); z = ze + (zr - ze) * (.42 * t + .58 * t ** curve) if curve != 1 else ze + (zr - ze) * t
            for q, k in ((e - hl(t), i), (hr(t) - e, j)):
                if free[k]: c = max(0, 1 - max(q, 0) / reach) ** 2.4 * (1 - t) ** 1.8; p = p + bis[k] * (flare * c); z += lift * c
            return Vector((p.x, p.y, z + dz))
        S = lambda s, t, P=P, hl=hl, hr=hr: P(lerp(hl(t), hr(t), s), t)
        nu = max(10, int((hr(0) - hl(0)) / .025)); L.append(skin(S, nu, 10, mt['pan'], 'pan')); L.append(skin(lambda s, t, S=S: S(s, t * soffit) - Vector((0, 0, thick)), nu, 8, mt['soffit'], 'soffit')); L.append(skin(lambda s, t, S=S: S(s, 0) - Vector((0, 0, thick * t)), nu, 1, mt['soffit'], 'fascia')); L.append(bars([([S(k / nu, 0) - Vector((0, 0, thick * .55)) for k in range(nu + 1)], r * 1.05)], mt['rib'], 6, 'eave'))
        if wall_at: L.append(skin(lambda s, v, S=S: (lambda a: Vector((a.x, a.y, lerp(a.z, wall_at[1], v))))(S(s, wall_at[0]) - Vector((0, 0, thick * .6))), nu, 1, mt['soffit'], 'frieze'))
        tot = hr(0) - hl(0); m = max(1, int(tot / sp)); g = tot / m
        if bulbs is not None: q = max(2, int(tot / .034)); bulbs += [(P(lerp(hl(0), hr(0), (x + .5) / q), 0, -thick - .0045), .0042) for x in range(q)]
        for k in range(m):
            e = hl(0) + (k + .5) * g; tm = 1.
            if hl(1) > hl(0) + 1e-6: tm = min(tm, (e - hl(0)) / (hl(1) - hl(0)))
            if hr(1) < hr(0) - 1e-6: tm = min(tm, (hr(0) - e) / (hr(0) - hr(1)))
            if tm < .06: continue
            q = max(1, round(joints * tm)); T, R = [], []
            for x in range(q): t0, t1 = x / q * tm, (x + 1) / q * tm; T += [t0 + .0005, t0 + (t1 - t0) * .5, t1 - .0005]; R += [r * 1.08, r * 1.0, r * .84]
            rows.append(([P(e, t, r * .25) for t in T], R)); p0 = P(e, 0, r * .25); rows.append(([p0 - (P(e, .04, r * .25) - p0).normalized() * .004, p0 + (P(e, .04, r * .25) - p0).normalized() * .004], r * 1.35))
        m = max(1, int(tot / ribs)) if ribs else 0
        for k in range(m):
            e = hl(0) + (k + .5) * tot / m; tm = min(1., (e - hl(0)) / max(hl(1) - hl(0), 1e-6), (hr(0) - e) / max(hr(0) - hr(1), 1e-6)) * soffit
            if tm > .08: rib.append(([P(e, lerp(.03, tm, x / 6), -thick - .003) for x in range(7)], .0055))
    for i in range(n):
        if not free[i]: continue
        A, B = A3[i], B3[i]; pt = lambda t: Vector((*(A + (B - A) * t + bis[i] * flare * (1 - t) ** 1.8).to_2d(), ze + (zr - ze) * ((.42 * t + .58 * t ** curve) if curve != 1 else t) + lift * (1 - t) ** 1.8 + hip * .45)); tip = pt(0) + bis[i] * hip * 1.6 + Vector((0, 0, hip * 1.5))
        Q = [pt(1 - x / 14) for x in range(15)] + [tip]; hips.append((Q, [hip * .9] * 12 + [hip * .85, hip * .8, hip * .72, hip * .45])); rib.append(([pt(x / 8 * soffit) - Vector((0, 0, thick + hip * .6)) for x in range(9)], .0085)); L.append(balls([(pt(t) + Vector((0, 0, hip * 1.0)), hip * .62) for t in (.10, .20, .30)], 0, mt['ridge'], 'beasts', 2))
    top = [(*p, zr + .004) for p in inner]; return L + [bars(rows, mt['tile'], 8, 'tiles', 70), bars(hips, mt['ridge'], 12, 'hips'), bars(rib, mt['rib'], 6, 'rafters'), bars([(top, hip * .95, closed)] + ([(( [(*p, zr + hip * 1.6) for p in inner]), hip * .55, closed)]), mt['ridge'], 10, 'ridge')]
def poly_path(P, closed=True): return along([(*p, 0) for p in (list(P) + [P[0]] if closed else P)])
def wall(P, z0, z1, closed=True):
    f = poly_path(P, closed); S = lambda u, v: Vector((*f(u)[:2], lerp(z0, z1, v))); S.length = f.length; return S
def shrink(P, d):
    """parallel inset of a convex outline"""
    n = len(P); Q = []
    for i in range(n):
        a, b, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % n]); u, v = (b - a).normalized(), (c - b).normalized(); m = (Vector((-u.y, u.x)) + Vector((-v.y, v.x))).normalized(); k = d / max(.2, m.dot(Vector((-v.y, v.x)))); Q.append(tuple(b + m * k))
    return Q
def granite(P, z0, z1, m, w=.075, h=.055, name='granite', closed=True, skip=None):
    """real slabs with open joints, corner by corner so no slab bends"""
    V, F = [], []; n = len(P)
    for i in range(n if closed else n - 1):
        a, b = Vector((*P[i], 0)), Vector((*P[(i + 1) % n], 0)); d = (b - a); nu, nv = max(1, round(d.length / w)), max(1, round((z1 - z0) / h)); o = Vector((d.y, -d.x, 0)).normalized() * .003
        for x in range(nu):
            for y in range(nv):
                g, k = .0016, len(V); q = [a + d * (x / nu) + d.normalized() * g, a + d * ((x + 1) / nu) - d.normalized() * g]; c = [q[0] + Vector((0, 0, lerp(z0, z1, y / nv) + g)), q[1] + Vector((0, 0, lerp(z0, z1, y / nv) + g)), q[1] + Vector((0, 0, lerp(z0, z1, (y + 1) / nv) - g)), q[0] + Vector((0, 0, lerp(z0, z1, (y + 1) / nv) - g))]
                if skip and skip(sum(c, Vector()) / 4): continue
                V += [p + o for p in c] + c; F += [(k, k + 1, k + 2, k + 3)] + [(k + 4 + s, k + 4 + (s + 1) % 4, k + (s + 1) % 4, k + s) for s in range(4)]
    return raw(name, V, F, m, 0)
def fret(P, z, h, m, r=.0021):
    """square Chinese meander along a wall"""
    U = [(.04, 0), (.04, 1), (.90, 1), (.90, .14), (.30, .14), (.30, .66), (.62, .66), (.62, .42)]; it = []; n = len(P)
    for i in range(n):
        a, b = Vector((*P[i], z)), Vector((*P[(i + 1) % n], z)); d = b - a; k = max(1, round(d.length / (h * 1.25))); o = Vector((d.y, -d.x, 0)).normalized() * .004
        for x in range(k): it.append(([a + d * ((x + u) / k) + Vector((0, 0, h * v)) + o for u, v in U], r))
        for v in (-.22, 1.22): it.append(([a + o + Vector((0, 0, h * v)), b + o + Vector((0, 0, h * v))], r * 1.3))
    return bars(it, m, 6, 'fret', 30)
def balustrade(P, z, m, h=.040, step=.055, closed=True):
    it, B = [], []; n = len(P)
    for i in range(n if closed else n - 1):
        a, b = Vector((*P[i], z)), Vector((*P[(i + 1) % n], z)); d = b - a; k = max(1, round(d.length / step)); it += [([a + Vector((0, 0, h * v)), b + Vector((0, 0, h * v))], q) for v, q in ((.12, .0030), (.55, .0024), (.86, .0036))]
        for x in range(k): p = a + d * (x / k); it.append(([p, p + Vector((0, 0, h * 1.02))], .0046)); B.append(p + Vector((0, 0, h * 1.16))); it += [([p + d * ((y + 1) / 4 / k) + Vector((0, 0, h * .12)), p + d * ((y + 1) / 4 / k) + Vector((0, 0, h * .86))], .0014) for y in range(3)]
    return [bars(it, m, 8, 'balustrade'), balls(B, .0068, m, 'posts', 2)]
def lantern(m, g, s=1.):
    return [lathe([(0, 0), (.010, .001), (.017, .008), (.020, .018), (.017, .028), (.010, .035), (0, .036)], m, 32), cyl(.0095, .005, (0, 0, -.003), g, r=.001, seg=24), cyl(.0095, .005, (0, 0, .034), g, r=.001, seg=24), bars([([(0, 0, -.003), (0, 0, -.020)], [.0030, .0016]), ([(0, 0, .036), (0, 0, .056)], .0010)] + [([( .0205 * math.sin(t) * math.cos(a), .0205 * math.sin(t) * math.sin(a), .018 - .018 * math.cos(t)) for t in [math.pi * k / 10 for k in range(11)]], .0007) for a in [k / 8 * TAU for k in range(8)]], g, 6)]
def build():
    white = mat('tg-white', 'white', rough=.36, coat=.35, sss=.08, ao=.55, ao_dist=.06); gr = mat('tg-granite', '#CFC2AE', rough=.55, coat=.1, var=.09, bump=.12, bump_scale=160, ao=.4); joint = clay('#8E8372'); cream = mat('tg-cream', '#E9DEC6', rough=.45, coat=.2); dark = mat('tg-timber', '#4A2A24', rough=.5, coat=.25); red = paint(RED, rough=.34, coat=.5); ox = paint(OX, rough=.45); brass = metal('gold', rough=.3)
    R = dict(tile=mat('tg-tile', '#2F7762', rough=.24, coat=.8, coat_rough=.10, var=.14, ao=.5, ao_dist=.05), pan=paint('#1E5A4B', rough=.35), ridge=mat('tg-ridge', '#256B59', rough=.24, coat=.8), soffit=ox, rib=mat('tg-rib', '#8E342C', rough=.4, coat=.3))
    win = lit(glass('#6F5648', var=.26, coat=.6, night_glow=1.7), .45); tint = duo(glass('#5B5552', rough=.09, var=.30, coat=.9), .40, 1.7); cur = [duo(mat(f'tg-curtain-{i}', c, rough=.5, coat=.9, coat_rough=.04, var=.08, ao=.3, glow='#FFD9A0', night_glow=1), .55, 1.1, seed=i * .37) for i, c in enumerate(('#B9B0A1', '#9C948A'))]; shop = glass('#5B4A3C', var=.3, glow='#FFC27A', glow_k=.05, night_glow=2.2); st = clay('stone'); O, T, C, LT = [], [], [], []; BU, BC = [], []
    # ------------------------------------------------- plinth and store. Outline: wide front, big chamfers toward the two streets
    X, Y, CH = .50, .45, .20; base = [(-X + CH, -Y), (X - CH, -Y), (X, -Y + CH), (X, Y), (-X, Y), (-X, -Y + CH)]
    O += [prism(fillet(shrink(base, -.05), .05, 8, 20), .018, st, r=.006), prism(fillet(shrink(base, -.032), .04, 8, 20), .018, clay('#C3B7A5'), (0, 0, .014), r=.005)]; Z0 = .032
    inn = shrink(base, .035); O.append(prism(inn, .15, mat('tg-inner', '#3A302A', rough=.5), (0, 0, Z0), r=0)); S = wall(shrink(inn, -.002), Z0 + .012, .158); nP = 74
    O.append(panes(S, [(i / nP, (i + 1) / nP, v0, v1) for i in range(nP) for v0, v1 in ((0, .74), (.76, 1))], shop, .045)); O.append(bars([([S(i / nP, 0), S(i / nP, 1)], .0026) for i in range(nP)] + [([S(i / 296, v) for i in range(296)], .0032, True) for v in (0, .75, 1)], brass, 6, 'mullions'))
    O.append(prism(base, .185, joint, (0, 0, .165), r=.004)); O.append(granite(base, .176, .318, gr)); O.append(prism(shrink(base, -.006), .034, cream, (0, 0, .318), r=.003)); O.append(fret(shrink(base, -.006), .3265, .017, mat('tg-fret', '#B9A98C', rough=.5))); O.append(prism(shrink(base, -.014), .010, white, (0, 0, .352), r=.003))
    aw = shrink(base, -.030); O.append(prism(aw, .012, white, (0, 0, .158), r=.004)); O.append(bars([([S2 for S2 in [(*p, .164) for p in shrink(aw, -.001)]], .003, True)], brass, 6, 'awning-trim'))
    for i in range(6):          # stout square columns under the wall, between the shop windows
        a, b = Vector(base[i]), Vector(base[(i + 1) % 6]); k = max(1, round((b - a).length / .16))
        for x in range(k + (0)):
            p = a.lerp(b, x / k)
            if i == 0 and x == k // 2: continue
            O.append(box((.022, .022, .13), (p.x * .985, p.y * .985, Z0), gr, r=.003, seg=2))
    O += balustrade(shrink(base, .004), .361, white)
    # ------------------------------------------------- dark gallery under the long roof
    gal = shrink(base, .075); O.append(prism(gal, .115, dark, (0, 0, .36), r=.002)); G = wall(shrink(gal, -.002), .372, .462); n = 84; O.append(panes(G, [(i / n, (i + 1) / n, .12, .86) for i in range(n) if i % 4 != 3], win, .10))
    lat = []
    for i in range(n):
        lat.append(([G(i / n, 0), G(i / n, 1)], .0034 if i % 4 in (0, 3) else .0016))
        if i % 4 != 3:           # a square inside a square, tied at the four sides
            g = lambda u, v, i=i: G((i + u) / n, v); q = [(.27, .30), (.73, .30), (.73, .70), (.27, .70)]; lat.append(([g(*p) for p in q], .0012, True)); lat += [([g(*a), g(*b)], .0011) for a, b in (((.5, .06), (.5, .30)), ((.5, .70), (.5, .92)), ((0, .5), (.27, .5)), ((.73, .5), (1, .5)), ((0, .18), (.5, .18)), ((.5, .18), (1, .18)), ((0, .82), (1, .82)), ((.5, .30), (.5, .70)))]
    O.append(bars(lat + [([G(i / 336, v) for i in range(336)], .0028, True) for v in (.06, .92)], ox, 6, 'lattice')); post = shrink(base, .030); PP = wall(post, .36, .475); O.append(bars([([PP((i + .5) / 34, 0), PP((i + .5) / 34, 1)], .0062) for i in range(34)], red, 14, 'gallery-posts')); O.append(prism(shrink(base, .018), .012, ox, (0, 0, .462), r=.003))
    O += china_roof(shrink(base, -.055), shrink(base, .108), .478, .580, R, lift=.034, flare=.030, reach=.15, sp=.0205, r=.0060, curve=1.35, soffit=.55, ribs=.032, hip=.0105, joints=7, bulbs=BU, wall_at=(.44, .468)); deck = shrink(base, .108); O.append(prism(deck, .10, joint, (0, 0, .485), r=.003))
    # little carved white posts on the ridge, plant room and a second low roof round the foot of the tower
    f = poly_path(deck); O += [o for i in range(12) for o in (cyl(.0105, .034, (*f((i + .5) / 12)[:2], .588), white, r=.003, seg=24), cyl(.0135, .007, (*f((i + .5) / 12)[:2], .600), white, r=.003, seg=24), cyl(.0135, .007, (*f((i + .5) / 12)[:2], .614), white, r=.003, seg=24))]
    cy = .02; oc = lambda r, k=0.: [(r * math.cos(a), cy + r * math.sin(a)) for a in [math.radians(22.5 + 45 * i + 180) for i in range(8)]]
    O.append(prism(oc(.325), .034, cream, (0, 0, .583), r=.004)); O += china_roof(oc(.362), oc(.292), .616, .662, R, lift=.012, flare=.010, reach=.08, sp=.019, r=.0052, curve=1.2, soffit=.6, ribs=.03, hip=.0075, joints=3, wall_at=(.50, .612))
    # ------------------------------------------------- the porch: two roofs, red beams, red columns
    px, y0 = .25, -Y; pr = lambda x, y: [(-x, y0 + .004), (-x, y0 - y), (x, y0 - y), (x, y0 + .004)]
    for z, x, y, b in ((.196, px + .050, .115, .046), (.300, px + .016, .088, .044)): O += china_roof(pr(x, y), [(-x + .062, y0 + .004), (-x + .062, y0 - .012), (x - .062, y0 - .012), (x - .062, y0 + .004)], z, z + .068, R, closed=False, lift=.026, flare=.020, reach=.12, sp=.0195, r=.0056, curve=1.4, soffit=.8, ribs=.024, hip=.0095, joints=5, bulbs=BU)
    for z, d, x in ((.166, .080, px + .012), (.268, .058, px - .010)):
        O.append(box((2 * x, d, .020), (0, y0 - d / 2, z), red, r=.004)); O.append(box((2 * x + .014, d + .008, .007), (0, y0 - d / 2, z + .020), ox, r=.002)); O.append(bars([([(-x + .01, y0 - d - .001, z + .010), (x - .01, y0 - d - .001, z + .010)], .0022)] + [([(lerp(-x, x, (i + .5) / 15) - .008, y0 - d - .001, z + .010), (lerp(-x, x, (i + .5) / 15) + .008, y0 - d - .001, z + .010)], .0042) for i in range(15)], brass, 6, 'beam-gold'))
    for i, x in enumerate((-px, -px / 3, px / 3, px)): O += [cyl(.0165, .136, (x, y0 - .064, Z0), red, r=.003, seg=40), cyl(.0225, .012, (x, y0 - .064, Z0 - .002), white, r=.004, seg=40), cyl(.0190, .010, (x, y0 - .064, .152), brass, r=.003, seg=40)]
    O += [prism(fillet([(-px - .06, y0 + .02), (-px - .06, y0 - .115 - .02 * k), (px + .06, y0 - .115 - .02 * k), (px + .06, y0 + .02)], .018), .012, (st, clay('#C3B7A5'))[k % 2], (0, 0, .022 - .010 * k), r=.003) for k in (2, 1, 0)]
    # the way in: two glass leaves in a gold frame, long pull handles, a bright hall behind, a mat in front
    hall = mat('tg-hall', '#E9C58A', rough=.35, coat=.6, ao=.3, glow='#FFD08A', glow_k=.35, night_glow=2.6); leaf = mat('tg-door', '#E6D9BE', rough=.06, alpha=.28, coat=.9, ao=0, var=0); yd = -Y + .030; dw, dh = .106, .118; fz = Z0 + .004
    O += [box((dw, .003, dh), (0, yd + .0025, fz), hall, r=0), box((dw + .030, .012, .010), (0, yd - .004, fz + dh), brass, r=.0025), box((dw + .046, .016, .006), (0, yd - .004, fz + dh + .010), red, r=.002)] + [box((.009, .012, dh + .004), (s * (dw / 2 + .0045), yd - .004, fz - .002), brass, r=.002) for s in (-1, 1)]
    for s in (-1, 1):
        a, b = s * .0015, s * (dw / 2 - .001); O.append(bars([([(x, yd - .006, fz + z) for x, z in ((a, .003), (b, .003), (b, dh - .003), (a, dh - .003))], .0024, True), ([(a + s * .010, yd - .013, fz + .030), (a + s * .010, yd - .013, fz + .086)], .0022)] + [([(a + s * .010, yd - .013, fz + z), (a + s * .010, yd - .005, fz + z)], .0014) for z in (.036, .080)] + [([(a, yd - .006, fz + .098), (b, yd - .006, fz + .098)], .0014)], brass, 8, 'door')); O.append(raw('leaf', [(a, yd - .006, fz + .003), (b, yd - .006, fz + .003), (b, yd - .006, fz + dh - .003), (a, yd - .006, fz + dh - .003)], [(0, 1, 2, 3)], leaf, 0))
        O.append(cyl(.0125, .022, (s * .083, yd - .030, fz - .002), cream, r=.003, seg=32, top=.0145)); O.append(at(scatter([cone(.014, .062, leafy('leaf_dark'), 3 + s, 90)], [(0, (0, 0, 0), 0, 1)]), (s * .083, yd - .030, fz + .016)))
    O += [box((.118, .046, .0035), (0, yd - .046, Z0 + .0015), mat('tg-mat', '#6E2A27', rough=.85, sheen=.4), r=.0015), box((.106, .034, .0040), (0, yd - .046, Z0 + .0017), mat('tg-mat-in', '#8E3B30', rough=.85, sheen=.4), r=.0015)]
    LT += [at(o, Vector((x, y0 - .072, .112)) + o.location) for x in (-.208, -.125, .125, .208) for o in lantern(lamp('#E0301C', glow_k=.18, night_glow=4), brass)]; LT += [at(o, Vector((x, y, .100)) + o.location) for x, y in ((-X + .035, -Y + CH - .10), (X - .035, -Y + CH - .10)) for o in ()]
    # blank glowing panels on the two chamfers, and one tall dark sign strip with nothing on it
    pan = []
    for s in (-1, 1):
        a, b = (Vector((*base[5], 0)), Vector((*base[0], 0))) if s < 0 else (Vector((*base[1], 0)), Vector((*base[2], 0))); SP = lambda u, v, a=a, b=b: a.lerp(b, u) + Vector((0, 0, v)); p, fr = media('tangs-panel', SP, .20, .80, .190, .305, 24, 12, 3.3 + s, grid=False, cols=('#E05A72', '#E8A33C', '#2F9C8C', '#8A4FA0', '#F2D3B0')); pan.append(p); O.append(fr)
    box_l = mat('tg-lightbox', '#F2DDB4', rough=.35, coat=.5, ao=.2, glow='#FFC77E', glow_k=.08, night_glow=.62); box_p = mat('tg-lightbox-pattern', '#C9573E', rough=.4, coat=.4, ao=.2, glow='#D8361C', glow_k=.05, night_glow=.75)
    for s in (-1, 1):                       # tall light boxes beside the porch: a gold frame and a column of lozenges, nothing to read
        a, d = Vector((s * (X - CH), -Y, 0)), Vector((s, 1, 0)).normalized(); o = Vector((d.y, -d.x, 0)) * s; m = a + d * .0275; L = [box((.036, .012, .124), (0, 0, 0), brass, r=.003), box((.029, .003, .117), (0, -.0062, .0035), box_l, r=.001)]
        L.append(bars([([(x * .0095 * k, -.0082, .0205 + .0215 * q + z * .0092 * k) for x, z in ((-1, 0), (0, -1), (1, 0), (0, 1))], .0011, True) for q in range(5) for k in (1, .45)], box_p, 6, 'lozenge', 30)); q = bake(L, 'lightbox'); at(q, m + o * .002 + Vector((0, 0, .187)), (0, 0, math.atan2(d.y * s, d.x * s))); O.append(q)
    # hedges and planters at the kerb
    sh = [shrub(.030, leafy(c), i, 60, .5) for i, c in enumerate(('leaf', 'leaf_dark', 'sage'))]; pl, rnd = [], random.Random(8)
    for a, b in ((base[5], base[0]), (base[1], base[2]), (base[2], base[3]), (base[4], base[5])):
        a, b = Vector(shrink(base, -.026)[base.index(a)]), Vector(shrink(base, -.026)[base.index(b)]); k = max(2, int((b - a).length / .034)); O.append(bars([], st)) if 0 else None
        for i in range(k): p = a.lerp(b, (i + .5) / k); pl.append((rnd.randrange(3), (p.x, p.y, .030), rnd.uniform(0, 6), rnd.uniform(.55, .85)))
    O.append(scatter(sh, pl)); O += [panes(lambda u, v: Vector((lerp(.30, -.30, u), Y + .002, lerp(.045, .15, v))), [(i / 8, (i + 1) / 8, 0, 1) for i in range(8)], shop, .1)]
    # ------------------------------------------------- tower
    rw = random.Random(21)
    def tilt(o, q):              # no two panes hang exactly alike, so each one catches another piece of sky
        for p in o.data.polygons:
            a, b = q.uniform(-.0009, .0009), q.uniform(-.0006, .0006); n = p.normal.copy()
            for k, i in enumerate(p.vertices): o.data.vertices[i].co += n * ((a if k in (0, 3) else -a) + (b if k < 2 else -b))
    def hang(T, c0, c1, o):      # curtains: some windows half drawn, a few closed
        for m in range(2):
            C2 = []
            for x in range(7):
                for j in range(N):
                    if rw.random() > .17: continue
                    u0, u1 = lerp(.06, .94, x / 7), lerp(.06, .94, (x + 1) / 7); w = rw.choice((.30, .42, .42, 1.)); s = rw.random() < .5; C2.append((u0 if s else u1 - (u1 - u0) * w, u0 + (u1 - u0) * w if s else u1, (j + .31) / N, (j + .92) / N))
            T.append(panes(lambda u, v: c0.lerp(c1, u) + o * (.0017 + .0004 * m) + Vector((0, 0, lerp(zb, zt, v))), C2, cur[m], .05))
    r0, zb, zt, N = .250, .640, 1.655, 17; fh = (zt - zb) / N; core = oc(r0 * .93); T.append(prism(core, zt - zb, mat('tg-core', '#33302D', rough=.45, coat=.3), (0, 0, zb), r=0)); V = oc(r0); wc, beams, br, mu = [], [], [], []
    for i in range(8):
        a, b = Vector((*V[i], 0)), Vector((*V[(i + 1) % 8], 0)); d = (b - a).normalized(); o = Vector((d.y, -d.x, 0)); L = (b - a).length; c0, c1 = Vector((*core[i], 0)) + o * .003, Vector((*core[(i + 1) % 8], 0)) + o * .003
        T.append(panes(lambda u, v, c0=c0, c1=c1: c0.lerp(c1, u) + Vector((0, 0, lerp(zb, zt, v))), [(lerp(.06, .94, x / 7), lerp(.06, .94, (x + 1) / 7), (j + .30) / N, (j + .92) / N) for x in range(7) for j in range(N)], tint, .035)); tilt(T[-1], rw); hang(T, c0, c1, o); mu += [([c0.lerp(c1, lerp(.06, .94, x / 7)) + Vector((0, 0, zb)), c0.lerp(c1, lerp(.06, .94, x / 7)) + Vector((0, 0, zt))], .0011) for x in range(8)]
        ang = math.atan2(d.y, d.x); m0 = (a + b) / 2
        for j in range(N + 1):
            z = zb + j * fh; beams.append(box((L, .017, fh * .20), (m0.x - o.x * .004, m0.y - o.y * .004, z), white, r=.0028, seg=2, rot=(0, 0, ang)))
            if j < N: beams.append(box((L * .97, .010, fh * .085), (m0.x - o.x * .001, m0.y - o.y * .001, z + fh * .30), white, r=.0018, seg=2, rot=(0, 0, ang)))
            if j < N:                    # small gussets at both ends of every window
                for s, e in ((1, a), (-1, b)): p = e + d * s * .014 - o * .006 + Vector((0, 0, z + fh)); br.append((p, d * s, o))
    vs, fs = [], []
    for p, d, o in br:
        k = len(vs); q = [p, p + d * .016, p + d * .003 - UP * fh * .42, p - UP * fh * .42]; vs += [x + o * .004 for x in q] + [x - o * .006 for x in q]; fs += [(k, k + 1, k + 2, k + 3), (k + 7, k + 6, k + 5, k + 4)] + [(k + i, k + 4 + i, k + 4 + (i + 1) % 4, k + (i + 1) % 4) for i in range(4)]
    T.append(prism(oc(.268), .046, cream, (0, 0, .600), r=.004)); T += [bake(beams, 'beams'), raw('gussets', vs, fs, white, 30), bars(mu, white, 6, 'mullions')]; T += [cyl(.0190, zt - zb + .075, (x, y, zb), white, r=.003, seg=40) for x, y in V]; T += [cyl(.0235, .016, (x, y, zb), white, r=.004, seg=40) for x, y in V]
    # stone bracket sets in the dark loft under the roof
    T.append(prism(oc(r0 * .90), .080, mat('tg-loft', '#2A2422', rough=.6), (0, 0, zt), r=0)); br = mat('tg-bracket', '#D8CDB6', rough=.5, coat=.15); unit = [box((.0085, .014, .062), (0, 0, 0), br, r=.0015, seg=2)] + [box((w, .012 + .004 * k, .0085), (0, 0, z), br, r=.002, seg=2) for k, (w, z) in enumerate(((.026, .010), (.040, .029), (.056, .049)))] + [box((.0085, .015, .012), (s * w / 2, 0, z + .004), br, r=.002, seg=2) for w, z in ((.026, .010), (.040, .029), (.056, .049)) for s in (-1, 1)]
    unit = [bake(unit, 'bracket')]; pl = []
    for i in range(8):
        a, b = Vector((*V[i], 0)), Vector((*V[(i + 1) % 8], 0)); d = b - a; o = Vector((d.y, -d.x, 0)).normalized()
        for t in (.23, .5, .77): p = a.lerp(b, t) - o * .008; pl.append((0, (p.x, p.y, zt + .012), math.atan2(d.y, d.x), 1.))
    T.append(scatter(unit, pl)); T.append(bars([([(*p, zt + .076) for p in oc(r0 + .004)], .0075, True)], br, 8, 'ring'))
    # ------------------------------------------------- the great hat
    C += china_roof(oc(.372), oc(.030), 1.716, 1.915, R, lift=.078, flare=.052, reach=.165, sp=.0205, r=.0064, curve=1.75, thick=.018, soffit=.44, ribs=.027, hip=.0125, joints=9, bulbs=BC, wall_at=(.362, zt + .070)); bulb = lamp('#FFDDA0', glow_k=.55, night_glow=10); C.append(balls(BC, 0, bulb, 'bulbs', 2)); LT.append(balls(BU, 0, bulb, 'bulbs', 2))
    C += [lathe([(0, 1.905), (.040, 1.905), (.042, 1.915), (.030, 1.925), (.020, 1.934), (.022, 1.940), (0, 1.942)], R['ridge'], 48, (0, cy, 0)), balls([((0, cy, 1.966), .032)], 0, mat('tg-ball', 'red', rough=.2, coat=.9, glow='#FF3B24', night_glow=1.6), 'ball', 4), lathe([(0, 1.990), (.009, 1.992), (.010, 1.998), (.004, 2.004), (0, 2.012)], brass, 32, (0, cy, 0))]
    # after dark: light nobody sees the source of, washing down the three green roofs and up under the eaves
    ring = poly_path(shrink(base, .015)); wash = [((x, y, .70), (.08, .08)) for x, y in [ring((i + .5) / 13)[:2] for i in range(13)]] + [((x, -.545, .43), (.07, .05)) for x in (-.15, 0, .15)] + [((.21 * math.cos(a), cy + .21 * math.sin(a), 2.010), (.12, .12)) for a in [TAU * (i + .5) / 5 for i in range(5)]]; eave = [((.305 * math.cos(a), cy + .305 * math.sin(a), 1.672), (.05, .05)) for a in [math.radians(45 * i) for i in range(8)]]
    GL = [pool('tangs-glow-roofs', wash, '#FFD9A6', 6.5), pool('tangs-glow-eaves', eave, '#FFC98A', 3.0)]
    store = bake([o for o in O if o], 'tangs-store'); P = [store, bake(T, 'tangs-tower'), bake(C, 'tangs-crown'), bake(LT, 'tangs-lights')]
    for i, p in enumerate(pan): p.name = f'tangs-panel-{i}'
    return P + pan + GL
REVIEW = tune(dict(views=((-24, 15), (34, 26), (150, 20), (0, 58)), res=(900, 1060), close=[(-14, 10, .40, (.5, .08, .20)), (-20, -14, .34, (.5, .4, .87)), (30, 20, .42, (.75, .2, .22)), (0, 5, .20, (.5, .02, .092))]))
