"""Two public-housing blocks: the pink-and-white high-rise with lotus murals, and a classic long slab block.
What makes them recognisable:
1. Pink tower: stepped window columns on the left with pink panels scattered under the windows, a deep pink parapet; grey lift shafts standing in front with the lift car visible in the open slot;
   the tall white stair tower with a column of big openings and lotus mandalas; open access corridors only on every third floor, with pale pink balconies.
2. Slab block: open corridors along the whole front, one coloured parapet per floor in rainbow bands that step along the block, front doors and grilles behind them.
3. Bamboo poles with washing sticking straight out of the kitchen windows, front and back: T-shirts threaded through the sleeves, towels and sheets folded over the pole, trousers; the same over the corridor rails, always inside one bay. Air-conditioner boxes, coloured panels on the back.
4. Everything stands on an open void deck: columns, stone tables and stools, letter boxes.
5. A stair and lift core that stands proud of the block and rises above it; zigzag open stairs at the other end; water tanks, ladders and solar panels on the roof.
6. A vaulted covered linkway runs from one void deck to the other."""
from kit import *
import hdb_detail as detail
from facade_soup import *
from facade_soup import _n, _x, _a

BOW = ('#C2695E', '#D89C74', '#E4CB8C', '#A3BB8F', '#82AFA7', '#7F9DBC', '#A093B4'); PINKS = ('#EDBFD3', '#E4A3C2', '#CC5F8C')
def mats():
    M = dict(wall=mat('hdb-wall', '#F2EFE9', rough=.76, spec=.26, bump=.033, bump_scale=230, var=.052, ao=.55, ao_dist=.06), trim=mat('hdb-trim', '#FAF7F1', rough=.55, ao=.5, ao_dist=.05), grey=mat('hdb-grey', '#9C9DA0', rough=.55, ao=.5, ao_dist=.06), dark=mat('hdb-dark', '#3C3A3C', rough=.7), slab=mat('hdb-floor', '#B9B3AA', rough=.8), roof=mat('hdb-roof', '#B7AFA5', rough=.85, bump=.08),
             gl=office('#33434A', lit=.42, var=.35), al=mat('hdb-alu', '#D5D8DA', rough=.35, metal=.5, coat=.3), bam=mat('bamboo', '#D3A868', rough=.5), pipe=mat('hdb-pipe', '#DAD6CE', rough=.5), car=mat('lift-car', '#F4F1EA', rough=.4), lm=lamp(), ink=mat('hdb-ink', '#4A4E55', rough=.5), solar=mat('solar', '#22324C', rough=.15, coat=1, coat_rough=.05), terra=mat('hdb-tile', '#B9694F', rough=.6))
    M['pink'] = [mat(f'hdb-pink{i}', c, rough=.6, ao=.5, ao_dist=.05) for i, c in enumerate(('#F3E3E1', '#EDBFD3', '#E4A3C2', '#CC5F8C'))]
    M['bow'] = [mat(f'hdb-bow{i}', c, rough=.58, ao=.5, ao_dist=.05) for i, c in enumerate(BOW)]
    import colorsys
    def mute(h, k): r, g_, b = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; h_, v_, s_ = colorsys.rgb_to_hsv(r, g_, b)[0], colorsys.rgb_to_hsv(r, g_, b)[2], colorsys.rgb_to_hsv(r, g_, b)[1]; return '#' + ''.join(f'{round(x * 255):02X}' for x in colorsys.hsv_to_rgb(h_, s_ * k, v_ * .99))
    M['tow'] = [mat(f'hdb-tow{i}', mute(c, .82), rough=.6, ao=.5, ao_dist=.05) for i, c in enumerate(BOW)]        # the lift tower is one big face, so its bands are a sixth less saturated than the parapets
    M['door'] = [paint(c) for c in ('teal', 'wood', 'brick', 'jade', 'slate', 'wood_dark')]
    M['cloth'] = [mat(f'cloth{i}', c, rough=.85, sheen=.4, spec=.2, sss=.15, ao=.3) for i, c in enumerate(('#F6F3EC', '#D9584C', '#4E7FB0', '#F0C15C', '#F2B9C6', '#6FA58B', '#FBF8F0', '#3F5478', '#E98F5B', '#BBD3E0'))]
    for m, c in zip(M['cloth'], ('#F6F3EC', '#D9584C', '#4E7FB0', '#F0C15C', '#F2B9C6', '#6FA58B', '#FBF8F0', '#3F5478', '#E98F5B', '#BBD3E0')): m['hex'] = c
    M['cool'] = [M['cloth'][i] for i in (0, 2, 3, 3, 6, 7, 9, 5)]
    M['leaf'] = [leafy(c, var=.2) for c in ('leaf', 'leaf_dark', 'leaf_lime')]; return M

def sheet(s, f, C, R, m):
    """soft surface from a function f(a, b) -> point, a and b in 0..1, with smooth normals"""
    G = [[f(i / C, j / R) for i in range(C + 1)] for j in range(R + 1)]; N = []
    for j in range(R + 1):
        r = []
        for i in range(C + 1): u = _a(G[j][min(C, i + 1)], (-1, G[j][max(0, i - 1)])); v = _a(G[min(R, j + 1)][i], (-1, G[max(0, j - 1)][i])); r.append(_n(_x(v, u)))
        N.append(r)
    for j in range(R): s.strip(G[j], G[j + 1], N[j], N[j + 1], m)
def along_path(Q, b):
    """walk a polyline [(share, z, off)]"""
    for (s0, z0, o0), (s1, z1, o1) in zip(Q, Q[1:]):
        if b <= s1: k = (b - s0) / (s1 - s0); return z0 + (z1 - z0) * k, o0 + (o1 - o0) * k
    return Q[-1][1:]
GARB = dict(shirt=.032, kid=.024, trousers=.0165, towel=.015, bedsheet=.044, sarong=.026)      # width taken on the pole
def cloth(s, M, p, along, m, kind, h=None, rail=False, m2=None):
    """one piece of washing. On a pole the cloth is folded over it (shirts are threaded through the sleeves), on the corridor rail (rail=True) it hangs over the outside of the parapet: the bar is always inside the fold"""
    q = s.q; side = _n(_x(along, (0, 0, 1))); ph = q.uniform(0, 6); w = GARB[kind]; Z = (0, 0, 1); h = h or {'shirt': .031, 'kid': .023, 'trousers': .040, 'towel': q.uniform(.022, .030), 'bedsheet': q.uniform(.036, .046), 'sarong': .036}[kind]; amp = {'bedsheet': .0020, 'sarong': .0016}.get(kind, .0009); kw = {'bedsheet': 260, 'sarong': 330}.get(kind, 260)
    wav = lambda u, z: amp * min(1, max(0, -z / h)) * math.sin(u * kw + ph + z * 45); P = lambda u, z, o: _a(p, (u, along), (z, Z), (o, side))
    def fold(back): return [(0, -back, -.0040), (.24, -.001, -.0034), (.32, .0026, -.0012), (.38, .0029, .0012), (.46, -.0022, .0074), (.54, -.0070, .0090), (1, -h, .0094)] if rail else [(0, -back, -.0028), (.30, -.001, -.0025), (.38, .0021, -.0016), (.44, .0026, 0), (.50, .0021, .0016), (.58, -.001, .0025), (1, -h, .0030)]
    if kind in ('towel', 'bedsheet', 'sarong'):
        Q = fold(h * (.55 if not rail else .30)); C = 14 if kind == 'bedsheet' else 8; lean = q.uniform(-.0012, .0012)
        def f(a, b): z, o = along_path(Q, b); u = (a - .5) * w * (1 + .03 * math.sin(b * 5 + ph)); return P(u + lean * b, z - (.0010 * math.sin(a * 5 + ph) if b == 1 else 0), o + wav(u, z))
        sheet(s, f, C, 18, m)
        if m2:       # woven stripes near the hem, on the visible side
            for z0, z1 in ((-h * .90, -h * .80), (-h * .76, -h * .72)) if kind != 'sarong' else ((-h * .97, -h * .78),): sheet(s, lambda a, b: (lambda u, z: P(u + lean * .9, z, along_path(Q, .58 + .42 * (z + .001) / (.001 - h) if not rail else .54 + .46 * (z + .007) / (.007 - h))[1] + wav(u, z) + .0004))((a - .5) * w * 1.004, z0 + (z1 - z0) * (1 - b)), C, 2, m2)
    elif kind == 'trousers':
        Q = fold(.007); c = .38; zc = -h * c
        sheet(s, lambda a, b: (lambda zo, u: P(u, zo[0], zo[1] + wav(u, zo[0])))(along_path(Q, b * (.58 + .42 * c)), (a - .5) * w), 8, 14, m)
        z0, o0 = along_path(Q, .58 + .42 * c)
        for sg in (-1, 1):       # two straight legs, a narrow gap between them
            def f(a, b): z = z0 + (-h - z0) * b; i, o = .0005 + .0011 * b, w / 2 * (1 - .06 * b); u = sg * (i + (o - i) * a); return P(u + .0006 * b * sg * math.sin(ph), z, o0 + (.0006 * b) + wav(u, z) + .0006 * math.sin(a * math.pi))
            sheet(s, f, 4, 7, m)
        if m2: sheet(s, lambda a, b: P((a - .5) * w * 1.01, -.0014 - .0022 * b, (.0025 if not rail else along_path(Q, .47)[1]) + .0005), 6, 1, m2)
    else:                    # T-shirt: straight body, two sleeves, round neck. On the rail it hangs from a wire hanger, outside the parapet
        k = 1 if kind == 'shirt' else .74; bw, sl, nd = .0205 * k, .0068 * k, .0052 * k; y0 = -.0075 if rail else 0.; o0 = .0098 if rail else 0.
        top = lambda a, dip: (.0026 if not rail else 0) - .0040 * k * abs(a - .5) - (dip * math.cos(math.pi / 2 * min(1, abs(a - .5) / .23)) ** .6 if abs(a - .5) < .23 else 0)
        for e in (1, -1):
            off = lambda z: e * (.0024 - .0010 * min(1, -z / h) if not rail else .0011)
            def body(a, b): t = top(a, nd if e > 0 else nd * .35); z = t + (-h - t) * b; u = (a - .5) * bw * (1 + .05 * b); return P(u, y0 + z, o0 + off(z) + wav(u, z))
            sheet(s, body, 12, 8, m)
            for sg in (-1, 1): sheet(s, lambda a, b: (lambda z: P(sg * (bw / 2 - .0002 + sl * a), y0 + z, o0 + off(z) * (1 - .15 * a) + wav(sg * bw / 2, z)))((top(1, 0) - (.0008 if not rail else .0042) * k * a) + (-.0112 * k + .0012 * a) * b), 4, 4, m)
            if m2 and e > 0: sheet(s, lambda a, b: (lambda a_: P((a_ - .5) * bw, y0 + top(a_, nd) - .0014 * b, o0 + off(0) + .0004))(.27 + .46 * a), 10, 1, m2); sheet(s, lambda a, b: (lambda z, u: P(u, y0 + z, o0 + off(z) + wav(u, z) + .0004))(-h * (.50 + .16 * b), (a - .5) * bw * 1.03), 8, 2, m2)
        if rail:             # hanger hook over the bar
            s.rod(P(0, y0 - .001, o0), P(0, .0016, o0 - .002), .0005, M['al'], 5); s.rod(P(0, .0016, o0 - .002), P(0, .0020, -.0008), .0005, M['al'], 5)
def pick(s, M, avoid=(), pal=None):
    """a cloth colour that stands off its background"""
    dist = lambda m: min([sum((x - y) ** 2 for x, y in zip(lin(m['hex']), lin(v))) for v in avoid] or [1]); c = [m for m in pal or M['cloth'] if dist(m) > .10]; return s.q.choice(c or M['cloth'][:1])
def washing(s, M, p, d, x0, x1, rail=False, avoid=(), kinds=('shirt', 'towel', 'trousers', 'shirt', 'bedsheet', 'kid', 'towel', 'sarong'), gap=.0035, pal=None):
    """fill the stretch x0..x1 along d with different pieces; nothing ever leaves that stretch"""
    q = s.q; x = x0; last = mm = None
    while True:
        k = q.choice([k for k in kinds if k != last]); w = GARB[k]
        if x + w > x1:
            k = 'towel'; w = GARB[k]
            if x + w > x1 or last == 'towel': break
        m = pick(s, M, avoid, [c for c in pal or M['cloth'] if c != mm]); mm = m; m2 = q.choice([c for c in M['cloth'] if c != m]) if q.random() < .55 else None; cloth(s, M, _a(p, (x + w / 2, d)), d, m, k, None, rail, m2); x += w + gap * q.uniform(.7, 1.8); last = k
def pole(s, M, fr, u, v, L=.085, items=4, tilt=.10, splay=0., avoid=(), pal=None):
    """bamboo pole pushed out of its socket under a window, loaded with washing"""
    d = _n(_a(fr.n, (tilt, (0, 0, 1)), (splay, fr.u))); a, b = fr.p(u, v, -.004), _a(fr.p(u, v, 0), (L, d)); s.rod(a, b, .0019, M['bam'], 8); s.bar(fr, u - .004, u + .004, v - .004, v + .004, -.002, .005, M['al'], .001); washing(s, M, fr.p(u, v, 0), d, .012, L - .006, avoid=avoid, pal=pal)
def aircon(s, M, fr, u, v):
    s.bar(fr, u - .012, u + .012, v, v + .018, .001, .014, M['trim'], .002); s.bar(fr, u - .013, u + .013, v - .003, v, -.001, .016, M['al'], .001); s.rod(fr.p(u - .003, v + .009, .013), fr.p(u - .003, v + .009, .0148), .0068, M['ink'], 12)
    for j in range(5):
        dy=(j-2)*.0024
        dx=math.sqrt(.0064**2-dy**2)
        s.plain(fr,M['al'],u-.003-dx,u-.003+dx,v+.0086+dy,v+.0094+dy,.0151)
    s.rod(fr.p(u-.003,v+.009,.0149),fr.p(u-.003,v+.009,.0155),.0017,M['edge'],7)
    s.rod(fr.p(u+.011,v+.014,.007),fr.p(u+.016,v+.014,.007),.0013,M['pipe'],5)
    s.rod(fr.p(u+.016,v+.014,.007),fr.p(u+.016,v+.004,.0),.0013,M['pipe'],5)
def plants(s, M, p, n=3, w=.03, r=.008):
    for _ in range(n): s.bush((p[0] + s.q.uniform(-w, w) / 2, p[1], p[2]), s.q.uniform(.7, 1.2) * r, s.q.choice(M['leaf']), 14)
def tank(s, M, x, y, z, w, d, h):
    for i in (-1, 1):
        for j in (-1, 1): s.box((.010, .010, .022), (x + i * (w / 2 - .012), y + j * (d / 2 - .012), z), M['wall'], .001)
    o = Outline(rect(w, d, x, y), .010, 4); s.prism(o, z + .02, z + .02 + h, M['trim'], .005, floor=True); s.prism(Outline(rect(w + .012, d + .012, x, y), .012, 4), z + .016 + h, z + .026 + h, M['wall'], .003, floor=True)
    for k in range(6): s.box((.012, .0015, .0015), (x - w / 4, y - d / 2 - .004, z + .012 + k * h / 5), M['ink'], .0004)
    for e in (-1, 1): s.rod((x - w / 4 + e * .006, y - d / 2 - .004, z), (x - w / 4 + e * .006, y - d / 2 - .004, z + h + .03), .0009, M['ink'], 5)
    s.rod((x + w / 2 + .006, y, z), (x + w / 2 + .006, y, z + h), .003, M['pipe'], 8); s.rod((x + w * .2, y, z + h + .02), (x + w * .2, y, z + h + .034), .006, M['al'], 10)
def void_deck(s, M, xs, ys, h, back):
    for x0,x1 in zip(sorted(xs),sorted(xs)[1:]):
        if x1-x0>.09:
            for y in (ys[0]+.012,ys[-1]-.013):
                s.box((.047,.008,.004),((x0+x1)*.5,y,h-.006),M['lm'],.001)
    for x in xs:
        for y in ys: s.prism(Outline(rect(.022, .022, x, y), .006, 4), 0, h, M['trim'], .001); s.box((.0235, .0235, .016), (x, y, 0), back, .001)
def table(s, M, x, y):
    s.rod((x, y, 0), (x, y, .020), .005, M['slab'], 10); s.lathe([(.0001, .020), (.015, .020), (.016, .022), (.016, .024), (.015, .025), (.0001, .025)], M['trim'], (x, y, 0), 20)
    for a in range(4): s.lathe([(.005, 0), (.0055, .012), (.0045, .013), (.0001, .013)], M['terra'], (x + .024 * math.cos(a * TAU / 4 + .4), y + .024 * math.sin(a * TAU / 4 + .4), 0), 12)

def lotus(s, fr, u, v, r, M, d=.0008, pale=False, turn=0.):
    """mandala of pointed petals, painted on the wall: stacked paper-thin layers"""
    C = [M['lot'][k] for k in (('pink', 'pale', 'white', 'pink') if pale else ('wine', 'pink', 'pale', 'wine'))]
    def petal(a, r0, r1, w, m, lift):
        P = [(r0, 0), (r0 + (r1 - r0) * .28, w * .78), (r0 + (r1 - r0) * .52, w), (r0 + (r1 - r0) * .74, w * .66), (r1, 0), (r0 + (r1 - r0) * .74, -w * .66), (r0 + (r1 - r0) * .52, -w), (r0 + (r1 - r0) * .28, -w * .78)]; c, q = math.cos(a), math.sin(a); s.poly([fr.p(u + x * c - y * q, v + x * q + y * c, d + lift) for x, y in P], m, fr.n)
    def disc(R, m, lift, n=28): s.poly([fr.p(u + R * math.cos(i / n * TAU), v + R * math.sin(i / n * TAU), d + lift) for i in range(n)], m, fr.n)
    e = .00022; N = 10; w = r * .235; k = 0
    for i in range(N): a = turn + i / N * TAU; petal(a, r * .30, r, w, C[0], 0); petal(a, r * .36, r * .90, w * .74, C[1], e); petal(a, r * .42, r * .76, w * .42, C[2], 2 * e)
    disc(r * .60, C[0], 3 * e)
    for i in range(N): a = turn + (i + .5) / N * TAU; petal(a, r * .18, r * .72, w * .82, C[0], 4 * e); petal(a, r * .24, r * .64, w * .56, C[2], 5 * e); petal(a, r * .30, r * .54, w * .28, C[1], 6 * e)
    disc(r * .36, C[2], 7 * e); disc(r * .31, C[0], 8 * e)
    for i in range(12): a = i / 12 * TAU; x, y = u + r * .24 * math.cos(a), v + r * .24 * math.sin(a); s.poly([fr.p(x + r * .045 * math.cos(b * TAU / 8), y + r * .045 * math.sin(b * TAU / 8), d + 9 * e) for b in range(8)], C[2], fr.n)
    disc(r * .15, C[1], 9 * e); disc(r * .08, C[0], 10 * e)

FRONT = {(17, 1), (15, 0), (14, 2), (12, 1), (10, 0), (9, 2), (7, 1), (4, 0)}        # poles on the front of the left wing (floor, window column)
RIGHT = {17: .30, 15: .74, 12: .30, 11: .74, 8: .30, 6: .74, 3: .30}                 # and of the right wing (floor: place along the bay)
def pink_tower(M):
    s = detail.Housing(31, M); q = s.q; W = .74; VD = .115; nf = 19; fh = .0752; top = VD + nf * fh; P = M['pink']; wall = M['wall']; yb = .165
    pw = [0, 0, 0, 1, 1, 1, 0, 0, 0, 2, 3, 3, 0, 0, 2, 3, 2, 1, 0]        # a few panels of pink, then plain floors
    # ---- left wing: three window columns, each one stepping forward
    xs = [-.37, -.308, -.246, -.186]; ys = [-.075, -.100, -.125]
    for c in range(3):
        fr = frame((xs[c], ys[c]), (xs[c + 1], ys[c]), VD, top); w = fr.w; V = [(f * fh + .026, f * fh + .061) for f in range(nf)]; s.punched(fr, [(.013, w - .015)], V, .009, wall, M['gl'], .0015, split=2, bar=M['al'], sill=M['trim'])
        for f in range(nf):
            k = pw[(f + c * 4) % len(pw)]
            if k: s.bar(fr, .012, w - .014, f * fh - .008, f * fh + .024, -.003, .0012, P[k], .0006)
            s.bar(fr, .009, w - .011, f * fh + .0225, f * fh + .026, 0, .005, M['trim'], .001)
            if (f, c) in FRONT: pole(s, M, fr, w * .30, f * fh + .021, .112 + .014 * q.random(), tilt=.24, splay=q.uniform(.36, .52), avoid=PINKS, pal=M['cool'])
            elif q.random() < .40 and (f, c - 1) not in FRONT: aircon(s, M, fr, w * .5, f * fh + .001)
        s.poly([(xs[c], ys[c], VD), (xs[c], ys[c], top), (xs[c], (ys[c - 1] if c else yb), top), (xs[c], (ys[c - 1] if c else yb), VD)], wall, (-1, 0, 0)) if c else None
        s.box((w + .004, .02, .012), ((xs[c] + xs[c + 1]) / 2, ys[c] + .010, VD - .012), M['trim'], .002)
        s.prism(Outline([(xs[c], ys[c] - .004), (xs[c + 1], ys[c] - .004), (xs[c + 1], yb), (xs[c], yb)], .003, 2), top, top + .092 + .012 * c, P[2], .004, M['roof']); s.box((w + .008, .006, .005), ((xs[c] + xs[c + 1]) / 2, ys[c] - .004, top + .090 + .012 * c), P[1], .001); fr2 = frame((xs[c], ys[c] - .004), (xs[c + 1], ys[c] - .004), top, top + .1); s.bar(fr2, .010, w - .010, .016, .020, 0, .002, P[1], .0005)
    # left end wall with small bathroom windows
    fr = frame((-.37, yb), (-.37, -.075), VD, top); s.punched(fr, [(.035, .062), (.115, .160), (.182, .198)], [(f * fh + .030, f * fh + .058) for f in range(nf)], .008, wall, M['gl'], .0015, split=2, bar=M['al'])
    for f in range(0, nf, 1):
        if f % 4 == 1: pole(s, M, fr, .138, f * fh + .022, .096, tilt=.16, avoid=PINKS, pal=M['cool'])
    for u in (.018,.089,.214): detail.stack(s,fr,u,fh,nf)
    for f in range(nf): s.plain(fr,M['edge'],0,fr.w,f*fh,f*fh+.002,.0004)
    # ---- grey lift shafts in front, open slot, car and landings
    for x0, car, yf in ((-.186, 11, -.185), (.194, 6, -.170)):
        x1 = x0 + .076; pl = .019; H = top + .085
        for a, b in ((x0, x0 + pl), (x1 - pl, x1)): s.prism(Outline([(a, yf), (b, yf), (b, .0), (a, .0)], .004, 3), 0, H, M['grey'], .003)
        s.prism(Outline([(x0 - .003, yf - .006), (x1 + .003, yf - .006), (x1 + .003, .0), (x0 - .003, .0)], .006, 3), H - .085, H + .055, M['grey'], .004, floor=True); s.box((.088, .19, .006), ((x0 + x1) / 2, yf + .092, H + .054), M['slab'], .002); s.bar(frame((x0, yf - .006), (x1, yf - .006), H - .06, H + .05), .008, .068, .004, .052, 0, .002, M['slab'], .001)
        s.box((x1 - x0 - 2 * pl, .004, H - .1), ((x0 + x1) / 2, yf + .055, .02), M['dark'], .0005); m = (x0 + x1) / 2
        for e in (-1, 1): s.box((.0022, .0022, H - .1), (m + e * .0135, yf + .012, .01), M['ink'], .0004)
        detail.lift_return(s,x1,yf,VD,top,fh,nf)
        face=frame((x0,yf),(x1,yf),VD,top)
        for j in range(nf):
            v=j*fh
            s.plain(face,M['pane'],pl,face.w-pl,v,v+fh,-.003)
            s.bar(face,pl,face.w-pl,v,v+.004,-.006,.0006,M['ink'],.0004)
            for a,b in ((.003,pl),(face.w-pl,face.w-.003)):
                s.plain(face,M['joint'],a,b,v,v+.0013,.0005)
        for f in range(nf + 1):
            z = VD + f * fh; s.box((x1 - x0 - 2 * pl, .008, .006), (m, yf + .030, z - .004), M['ink'], .001); s.box((.021, .003, .046), (m, yf + .050, z + .006), M['al'], .0008); s.box((.0095, .002, .034), (m - .005, yf + .0485, z + .010), M['lift'], .0004); s.box((.0095, .002, .034), (m + .005, yf + .0485, z + .010), M['lift'], .0004)
            s.beam((m - .0135, yf + .012, z), (m + .0135, yf + .012, z + fh * .5), .0014, .0014, M['ink'], .0003)
        zc = VD + car * fh; s.prism(Outline(rect(.030, .030, m, yf + .021), .004, 3), zc, zc + .056, M['car'], .003, floor=True); s.box((.014, .002, .024), (m, yf + .0052, zc + .022), M['lift'], .0006); s.box((.026, .003, .004), (m, yf + .005, zc + .003), M['ink'], .0006); s.rod((m, yf + .021, zc + .05), (m, yf + .021, H - .05), .0008, M['ink'], 5)
    # ---- recessed bays between the shafts: windows with pink panels, an open corridor on every third floor
    def bay(x0, x1, y, yf, seed, cols, out=0., poles={}):
        fr = frame((x0, y), (x1, y + out), VD, top); w = fr.w; s.plain(fr, M['dark'], d=-.03)
        for f in range(nf):
            z = f * fh; acc = f % 3 == 1; s.bar(fr, 0, w, z - .005, z + .004, -.03, .006, M['trim'], .001)
            if acc:      # access corridor: slab, parapet band, dark recess with doors and a tube light
                s.plain(fr, wall, 0, w, z, z + fh, -.022); par = frame((x0, yf), (x1, yf + out), VD, top); s.poly([fr.p(0, z, -.022), par.p(0, z, 0), par.p(w, z, 0), fr.p(w, z, -.022)][::-1], M['slab'], (0, 0, 1)); s.bar(par, 0, par.w, z - .010, z + .030, -.008, 0, P[(1, 0, 2, 1, 2, 3)[(f // 3 + seed) % 6]], .002); s.bar(par, 0, par.w, z + .030, z + .033, -.010, .002, M['trim'], .0008); s.poly([par.p(0, z - .008, -.004), par.p(par.w, z - .008, -.004), fr.p(w, z - .008, -.02), fr.p(0, z - .008, -.02)], M['trim'], (0, 0, -1))
                for k in range(cols):
                    u = w * (k + .30) / cols
                    s.bar(fr, u-.007, u+.007,z+.002,z+.048,-.022,-.019,q.choice(M['door']),.0008)
                    for j in range(4):
                        x=u-.006+.0037*j
                        s.plain(fr,M['al'],x,x+.001,z+.004,z+.047,-.017)
                    if w/cols>.038:
                        u=w*(k+.72)/cols
                        s.room(fr,u-.011,u+.011,z+.020,z+.050,-.005,2)
                detail.landing(s,fr,w*.5,z+fh-.006,-.022,.047,w*.5)
                s.bar(par,.002,par.w-.002,z+fh-.008,z+fh-.003,-.030,.002,M['trim'],.0006)
                plants(s, M, par.p(w * q.uniform(.2, .8), z + .033, -.004), 3)
            else:
                k = (1, 3, 0, 2, 1, 0, 3, 2)[(f + seed) % 8]; s.plain(fr, wall, 0, w, z, z + fh, 0); s.bar(fr, 0, w, z + .004, z + .030, -.004, .0012, P[k], .0005) if k else None
                for c in range(cols):
                    a,b=w*(c+.12)/cols,w*(c+.88)/cols
                    s.bar(fr,a-.002,b+.002,z+.030,z+.034,-.004,.007,M['al'],.0008)
                    s.room(fr,a,b,z+.034,z+.063,.015,3)
                if f in poles: pole(s, M, fr, w * poles[f], z + .026, .118 + .010 * q.random(), tilt=.20, splay=q.uniform(.10, .22), avoid=PINKS, pal=M['cool'])
                elif q.random() < .3: aircon(s, M, fr, w * .5, z + .006)
        for c in range(1, cols): s.bar(fr, w * c / cols - .004, w * c / cols + .004, 0, nf * fh, -.02, .007, M['grey'], .001)
        s.prism(Outline([(x0, yf - .004), (x1, yf - .004 + out), (x1, yb), (x0, yb)], .002, 2), top, top + .125, P[2], .004, M['roof'], floor=True); s.bar(frame((x0, yf - .004), (x1, yf - .004 + out), top, top + .12), .006, w - .006, .028, .032, 0, .002, P[1], .0005)
    bay(-.110, .010, -.045, -.120, 0, 2); bay(.166, .194, -.030, -.085, 2, 1); bay(.270, .375, -.045, -.105, 4, 2, .045, RIGHT)
    # ---- the white stair tower with its lotus murals
    x0, x1, yf = .010, .166, -.205; H = top + .165; fo = .030; O = Outline([(x0, yf), (x1 - fo, yf), (x1, yf + .040), (x1, -.02), (x0, -.02)], .002, 2); tr = M['trim']
    def pat(fr, i):
        if i == 0:
            V, z = [], VD + .012
            while z < top - .06: V += [(z, z + .056), (z + .064, z + .120), (z + .128, z + .152)]; z += .1745
            s.punched(fr, [(.008, .036)], V, .030, tr, M['dark'], .0015); 
            for a, b in V: s.bar(fr, .009, .035, a, a + .013, -.012, -.008, tr, .0008); s.bar(fr, .009, .035, b - .0035, b - .001, -.026, -.022, M['lm'], .0004)
            for z, r, pale in ((1.232, .034, 1), (1.088, .034, 1), (1.16, .047, 0), (.585, .036, 1), (.435, .036, 1), (.51, .049, 0)): lotus(s, fr, .0805, z, r, M, .0008 if pale else .0032, bool(pale), .16)
        else: s.plain(fr, tr)
        for f in range(1,nf):
            if i<3:
                s.plain(fr,M['joint' if i else 'edge'],0 if i else .046,fr.w,VD+f*fh,VD+f*fh+(.0023 if i else .0014),.00055)
        if i==2:
            for a in (.024,.085):
                s.plain(fr,M['joint'],a,a+.0024,VD,top,.0008)
                s.bar(fr,a+.0025,a+.005,VD,top,-.001,.0025,M['trim'],.0006)
    s.shell(O, 0, H, tr, pat); s.prism(Outline([(x0 - .004, yf - .005), (x1 - fo + .002, yf - .005), (x1 + .004, yf + .038), (x1 + .004, -.016), (x0 - .004, -.016)], .003, 2), H - .002, H + .006, tr, .002)
    # ---- back: kitchens, washing on bamboo poles, pipes
    xb = [.37, .285, .20, .115, .03, -.055, -.14, -.225, -.37]
    for c in range(8):
        dy = .0 if c % 3 else .016; fr = frame((xb[c], yb + dy), (xb[c + 1], yb + dy), VD, top); w = fr.w; s.punched(fr, [(.012, w * .5 - .003), (w * .5 + .006, w - .012)] if w < .1 else [(.014, .05), (.062, .098), (.112, .134)], [(f * fh + .028, f * fh + .061) for f in range(nf)], .009, wall, M['gl'], .0015, split=2, bar=M['al'], sill=tr)
        for f in range(nf):
            k = pw[(f * 2 + c * 5) % len(pw)]
            if k: s.bar(fr, .008, w - .008, f * fh - .008, f * fh + .024, -.003, .0012, P[k], .0006)
            r = q.random()
            if r < .34: pole(s, M, fr, w * q.choice((.3, .7)), f * fh + .024, .092, tilt=.12, avoid=PINKS, pal=M['cool'])
            elif r < .62: aircon(s, M, fr, w * .72, f * fh + .002)
        for d in (0, 1):
            if dy: x = xb[c + d]; n = (1, 0, 0) if d == 0 else (-1, 0, 0); s.poly([(x, yb, VD), (x, yb + dy, VD), (x, yb + dy, top), (x, yb, top)], wall, n)
        s.rod((xb[c], yb + dy + .005, .01), (xb[c], yb + dy + .005, top + .05), .0032, M['pipe'], 8); s.prism(Outline([(xb[c + 1], yb - .03), (xb[c], yb - .03), (xb[c], yb + dy + .003), (xb[c + 1], yb + dy + .003)], .002, 2), top, top + .092, P[2], .004, M['roof'])
    fr = frame((.37, -.0), (.37, yb), VD, top); s.punched(fr, [(.019, .065), (.095, .122)], [(f * fh + .030, f * fh + .058) for f in range(nf)], .008, wall, M['gl'], .0015, split=2, bar=M['al'])
    detail.side_wing(s,fr,fh,nf)
    for f in range(nf):
        if f%3!=1: aircon(s,M,fr,.107,f*fh+.003)
    for f in range(2, nf, 5): pole(s, M, fr, .046, f * fh + .022, .080 if f * fh > 1.15 else .056, tilt=.14, avoid=PINKS, pal=M['cool'])       # short ones where the slab block stands next door
    for x in (.285,.030,-.14):
        shaft=frame((x+.03,yb+.016),(x-.03,yb+.016),VD,top)
        detail.chute(s,shaft,.03,fh,nf)
    # ---- roof
    s.poly([(-.36, -.06, top + .02), (.36, -.03, top + .02), (.36, .16, top + .02), (-.36, .16, top + .02)], M['roof'], (0, 0, 1))
    tank(s, M, -.20, .06, top + .10, .13, .10, .055); tank(s, M, .27, .06, top + .10, .11, .09, .05); tank(s, M, .04, .08, top + .10, .10, .09, .045)
    for x in (-.33, -.02, .34): s.rod((x, .12, top + .08), (x, .12, top + .19), .0012, M['ink'], 5)
    # ---- void deck
    s.prism(Outline([(-.36, -.07), (.36, -.03), (.36, .155), (-.36, .155)], .004, 2), VD - .014, VD, tr, .002, floor=True); void_deck(s, M, (-.35, -.25, -.06, .0, .16, .27, .355), (-.055, .05, .150), VD - .01, M['pink'][3]); s.box((.13, .07, VD - .014), (-.18, .09, 0), M['pink'][1], .003); s.box((.10, .06, VD - .014), (.21, .09, 0), wall, .003)
    table(s, M, -.30, -.0); table(s, M, .08, .10); table(s, M, .315, .03); fr = frame((-.245, .055), (-.115, .055), 0, .1); [s.bar(fr, .012 + i * .0135, .023 + i * .0135, .040 + j * .012, .050 + j * .012, 0, .003, M['al'], .0006) for i in range(8) for j in range(3)]; s.bar(fr, 0, .13, VD - .026, VD - .022, .01, .014, M['lm'], .0008)
    return s

WASH = {(10, 2): (0, .62), (9, 0): (0, 1), (8, 3): (.30, 1), (8, 1): (.45, 1), (7, 4): (0, .8), (6, 2): (0, 1), (5, 0): (0, .55), (5, 3): (.2, 1), (4, 1): (0, 1), (3, 4): (.35, 1), (3, 2): (0, .5), (2, 0): (.4, 1), (1, 3): (0, .8), (1, 1): (.5, 1)}        # (floor, bay): the stretch of the bay it fills
def slab_block(M):
    s = detail.Housing(37, M); q = s.q; W, D = .90, .20; VD = .115; nf = 11; fh = .0775; top = VD + nf * fh; wall = M['wall']; tr = M['trim']; B = M['bow']; x0, x1 = -W / 2, W / 2; yf, yb = -D / 2, D / 2; yw = yf + .050; st = .085; core = .135; xc = x1 - core; NS = 5; seg = (xc - x0 - st) / NS
    col = lambda f, k: B[max(0, min(6, int((nf - 1 - f + k * .9) / (nf + 2.6) * 7)))]
    # ---- open corridors
    a0 = x0 + st; back = frame((a0, yw), (xc, yw), VD, top); nu = 8; uw = back.w / nu; s.plain(back, wall)
    for f in range(nf):
        z = VD + f * fh; s.box((W - core, D + .004, .008), ((x0 + xc) / 2, 0, z - .006), tr, .0015)
        for k in range(NS):
            m = col(f, k); xa = a0 + k * seg; s.box((seg, .009, .040), (xa + seg / 2, yf + .003, z - .010), m, .002); s.box((seg, .012, .0035), (xa + seg / 2, yf + .003, z + .0295), tr, .001)
            s.rod((xa + .004, yf + .003, z + .037), (xa + seg - .004, yf + .003, z + .037), .0011, M['al'], 5)
        for k in range(NS):      # washing over the corridor rail, always inside one bay: a clear hand's breadth from the columns on both sides
            if (f, k) in WASH: lo, hi = a0 + k * seg + .0085 + .011, min(a0 + (k + 1) * seg, xc - .006) - .0085 - .011; e = WASH[(f, k)]; washing(s, M, (0, yf + .003, z + .037), (1, 0, 0), lo + (hi - lo) * e[0], lo + (hi - lo) * e[1], True, (BOW[B.index(col(f, k))],))
        fz = f * fh
        for u in range(nu):
            a = u * uw; dr = q.choice(M['door']); flip = u % 2; p = (lambda t: a + t) if not flip else (lambda t: a + uw - t); L = lambda t0, t1: sorted((p(t0), p(t1)))
            u0, u1 = L(.010, .026); s.bar(back, u0 - .002, u1 + .002, fz + .001, fz + .050, 0, .002, tr, .0006); s.bar(back, u0, u1, fz + .002, fz + .048, 0, .0032, dr, .0008); [s.bar(back, u0 + (u1 - u0) * (.15 + .175 * i), u0 + (u1 - u0) * (.15 + .175 * i) + .0008, fz + .004, fz + .046, .004, .0048, M['al'], .0002) for i in range(5)]     # door and its folding gate
            u0,u1 = L(.036,uw-.006)
            s.bar(back,u0-.002,u1+.002,fz+.017,fz+.020,0,.014,M['al'],.0007)
            s.room(back,u0,u1,fz+.020,fz+.051,.015,3)
            for i in range(4): s.plain(back,M['al'],u0,u1,fz+.025+i*.006,fz+.0257+i*.006,.016)
            r = q.random()
            if r < .30: plants(s, M, back.p(a + uw / 2, fz + .004, .010), 3, uw * .7, .010)
            elif r < .45: s.bar(back, a + uw * .55, a + uw * .85, fz + .001, fz + .012, .003, .012, M['door'][1], .001)
            elif r < .60 and not any((f, k) in WASH for k in {int((a + uw * t) / seg) for t in (.1, .9)}): kb = int((a + uw / 2) / seg); xm = min(max(a0 + a + uw / 2, a0 + kb * seg + .044), min(a0 + (kb + 1) * seg, xc - .006) - .044); plants(s, M, (xm, yf + .003, z + .034), 3, .044, .0085)      # on the parapet, clear of the columns
            if u%2==0:
                detail.landing(s,back,a+uw,fz+fh-.008,0,.023,uw,.95)
    for k in range(NS + 1): x = a0 + k * seg; s.box((.013, .050, nf * fh), (min(x, xc - .004), yf + .032, VD), tr, .002); s.box((.017, .014, nf * fh + .004), (min(x, xc - .006), yf + .004, VD - .004), tr, .002)
    # ---- zigzag stair at the left end, open to the front
    xs0, xs1 = x0, a0; s.box((.010, D, nf * fh + .012), (x0 + .005, 0, VD - .006), wall, .002); s.poly([(x0, yf + .075, VD), (a0, yf + .075, VD), (a0, yf + .075, top), (x0, yf + .075, top)], wall, (0, -1, 0))
    for f in range(nf):
        z = VD + f * fh
        for (xa, za), (xb, zb), y in (((xs0 + .012, z), (xs1 - .006, z + fh / 2), yf + .010), ((xs1 - .006, z + fh / 2), (xs0 + .012, z + fh), yf + .046)):
            m = tr if y < yf + .02 else wall; e, k0, k1 = .0045, -.006, .026; Q = [(xa, za + k0), (xb, zb + k0), (xb, zb + k1), (xa, za + k1)]        # solid balustrade cut square at the landings
            for sg in (-1, 1): s.poly([(x, y + sg * e, z_) for x, z_ in Q], m, (0, sg, 0))
            for (p0, p1), nn in ((Q[2:4], (-(zb - za) / (xb - xa), 0, 1)), (Q[0:2], ((zb - za) / (xb - xa), 0, -1))): s.poly([(p0[0], y - e, p0[1]), (p1[0], y - e, p1[1]), (p1[0], y + e, p1[1]), (p0[0], y + e, p0[1])], m, _n(nn))
            s.box((.012, .009, .034), (xb + (.004 if xb > xa else -.004), y, zb - .006), m, .001)
            for t in range(8): k = (t + .5) / 8; s.box((.0085, .030, .004), (xa + (xb - xa) * k, y + .018, za + (zb - za) * k), M['slab'], .0005)
        s.box((.012, .06, .004), (xs1 - .008, yf + .035, z + fh / 2 - .002), M['slab'], .0008)
        s.bar(back,-st+.015,-.016,f*fh+.064,f*fh+.068,-.010,.003,M['tube'],.0006)
    # ---- lift and stair core, proud of the block and taller, painted in broad stepped bands
    H = top + .135; cy0, cy1 = yf - .055, yb + .012; O = Outline([(xc, cy0), (x1, cy0), (x1, cy1), (xc, cy1)], .004, 3)
    def pat(fr, i):
        n = 13; bh = (H - .0) / n; mid = (.052, .083) if i == 0 else None
        if i==1:
            detail.stack(s,fr,.028,fh,13)
            for f in range(nf):
                z=VD+f*fh
                for u in (.072,fr.w-.066):
                    s.bar(fr,u-.018,u+.018,z+.024,z+.029,-.002,.009,tr,.0008)
                    s.bar(fr,u-.018,u+.018,z+.060,z+.063,-.002,.006,tr,.0006)
            s.plain(fr,tr,.053,fr.w-.042,H-.117,H-.026,.0021)
            for a in (.046,fr.w-.041):
                s.plain(fr,M['joint'],a,a+.002,VD,H-.117,.0018)
        if i == 0: s.punched(fr, [(.055, .080)], [(VD + f * fh + .030, VD + f * fh + .056) for f in range(nf)], .010, tr, M['gl'], .0015, split=2, bar=M['al'], sill=tr)
        elif i == 1: s.punched(fr, [(.060, .084), (fr.w - .080, fr.w - .052)], [(VD + f * fh + .032, VD + f * fh + .056) for f in range(nf)], .010, tr, M['gl'], .0015, split=2, bar=M['al'], sill=tr)
        elif i == 2: s.punched(fr, [(fr.w * .5 - .014, fr.w * .5 + .014)], [(VD + f * fh + .034, VD + f * fh + .052) for f in range(nf)], .008, tr, M['gl'], .0015, split=2, bar=M['al'], sill=tr)
        else: s.plain(fr, tr)
        for k in range(n):       # colour blocks wrap round the corners and shift half a step on the next face
            m = M['tow'][max(0, min(6, int((n - 1 - k + .2) / n * 7)))]; z0, z1 = k * bh, (k + 1) * bh
            for a, b in {0: ((0, .044), (.091, fr.w)), 1: ((0, .050), (.094, fr.w - .090), (fr.w - .042, fr.w)), 2: ((.0, fr.w * .5 - .022), (fr.w * .5 + .022, fr.w)), 3: ((0, fr.w),)}[i]: s.bar(fr, a, b, z0 + .0016, z1 - .0016, -.002, .0011, m, .0008)
    s.shell(O, 0, H, tr, pat); s.prism(Outline([(xc - .016, cy0 - .016), (x1 + .016, cy0 - .016), (x1 + .016, cy1 + .012), (xc - .016, cy1 + .012)], .006, 3), H, H + .014, tr, .004, M['roof'], floor=True); s.prism(Outline(rect(.085, .13, (xc + x1) / 2, .0), .006, 3), H + .012, H + .075, wall, .003, floor=True); s.prism(Outline(rect(.105, .15, (xc + x1) / 2, .0), .006, 3), H + .073, H + .084, M['tow'][0], .003, floor=True)
    fr = frame((xc, cy0), (x1, cy0), 0, .11); s.bar(fr, .030, .105, 0, .070, -.02, .0012, M['dark'], .001); s.bar(fr, .024, .111, .072, .080, 0, .030, tr, .002); [s.bar(fr, u, u + .026, .003, .060, .0012, .0024, M['al'], .0008) for u in (.038, .070)]
    # ---- back: kitchens, poles, air conditioners, coloured panels
    fr = frame((xc, yb), (x0, yb), VD, top); n = 12; bw = fr.w / n; U = []
    for c in range(n): U += [(c * bw + .007, c * bw + bw * .60), (c * bw + bw * .70, c * bw + bw - .006)]
    s.punched(fr, U, [(f * fh + .028, f * fh + .062) for f in range(nf)], .009, wall, M['gl'], .0015, split=2, bar=M['al'], sill=tr)
    for f in range(nf):
        s.bar(fr, 0, fr.w, f * fh - .003, f * fh + .003, -.002, .005, tr, .001)
        for c in range(n):
            if (c * 3 + f * 5) % 7 == 0: s.bar(fr, c * bw + .005, c * bw + bw * .62, f * fh + .004, f * fh + .025, -.002, .0014, B[(c + f) % 7], .0005)
            r = q.random()
            if r < .40: pole(s, M, fr, c * bw + bw * q.uniform(.25, .45), f * fh + .024, .094, tilt=.12)
            if .3 < r < .62: aircon(s, M, fr, c * bw + bw * .82, f * fh + .006)
    for c in range(0, n + 1, 2): s.bar(fr, max(0, c * bw - .004), min(fr.w, c * bw + .004), 0, nf * fh, 0, .010, tr, .001); s.rod((xc - min(fr.w - .01, c * bw + .010), yb + .005, .01), (xc - min(fr.w - .01, c * bw + .010), yb + .005, top), .0028, M['pipe'], 7)
    fl = frame((x0, yb), (x0, yf), VD, top)
    for f in range(nf):
        s.bar(fl,.0,.044,f*fh,f*fh+fh,0,.0008,col(f,0),.0003)
        s.plain(fl,M['edge'],.045,fl.w,f*fh,f*fh+.002,.0004)
    detail.stack(s,fl,.055,fh,nf)
    s.plain(fl,tr,.065,.193,.61,.709,.001)
    for x in (-.32,.19):
        s.rod((x,.079,top+.01),(x,.079,top+.157),.0013,M['ink'],6,.0006)
        s.rod((x,.079,top+.01),(x,.079,top+.044),.003,M['pipe'],7)
    # ---- roof
    s.prism(Outline([(x0 - .014, yf - .016), (xc + .002, yf - .016), (xc + .002, yb + .016), (x0 - .014, yb + .016)], .006, 3), top - .002, top + .012, tr, .004, M['roof'], floor=True); s.parapet(Outline([(x0 + .004, yf + .010), (xc, yf + .010), (xc, yb - .006), (x0 + .004, yb - .006)], .004, 3), top + .010, .022, .007, wall, M['roof'], .002, -.004)
    tank(s, M, -.32, .02, top + .016, .13, .10, .055); tank(s, M, .12, .02, top + .016, .13, .10, .055)
    for i in range(4):
        for j in range(2): c = (-.195 + i * .062, -.03 + j * .075, top + .034); a = math.radians(14); s.obox(c, ((1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))), (.028, .030, .0016), M['solar'], .0006); [s.obox(_a(c, (.0018, (0, -math.sin(a), math.cos(a))), (o, (1, 0, 0))), ((1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))), (.0006, .030, .0004), M['al'], .0001) for o in (-.014, 0, .014)]; s.rod((c[0], c[1] + .02, top + .014), (c[0], c[1] + .02, c[2] + .004), .0015, M['al'], 5); s.rod((c[0], c[1] - .02, top + .014), (c[0], c[1] - .02, c[2] - .004), .0015, M['al'], 5)
    # ---- void deck
    s.box((W - core, D - .004, .012), ((x0 + xc) / 2, 0, VD - .018), tr, .002); void_deck(s, M, [a0 + k * seg * .5 - .004 for k in range(NS * 2 + 1)][:-1] + [x0 + .014], (yf + .012, .0, yb - .014), VD - .012, B[5])
    for x, w, m in ((-.20, .16, B[2]), (.10, .10, wall)): s.box((w, .07, VD - .014), (x, .045, 0), m, .003); fr2 = frame((x - w / 2, .010), (x + w / 2, .010), 0, .1); s.bar(fr2, w * .1, w * .32, 0, .055, 0, .002, M['door'][3], .001); s.bar(fr2, w * .42, w * .9, .030, .060, 0, .002, M['gl'], .001); s.bar(fr2, w * .2, w * .8, VD - .028, VD - .024, .02, .024, M['lm'], .0008)
    for x, y in ((-.36, -.045), (-.03, -.045), (.22, -.03), (.0, .05)): table(s, M, x, y)
    return s

def build():
    M = mats(); detail.materials(M); M['lot'] = {'wine': mat('lotus-wine', '#7D3352', rough=.6, ao=0), 'pink': mat('lotus-rose', '#D7679A', rough=.6, ao=0), 'pale': mat('lotus-blush', '#F2BDD2', rough=.6, ao=0), 'white': mat('lotus-milk', '#FBF1F2', rough=.6, ao=0)}; O = []; BZ = .034
    g = Soup(41); st = clay('stone', bump=.05); pv = clay('#D5C9B8', bump=.04); ln = clay('#BBAE9A', bump=0); gr = mat('lawn', 'grass', rough=.8, sss=.2, bump=.4, bump_scale=160, ao=.4); kerb = clay('ivory')
    g.prism(Outline(rect(1.80, .60), .07, 10), 0, BZ - .010, st, .008); g.prism(Outline(rect(1.76, .56), .055, 10), BZ - .02, BZ, pv, .004)
    for i in range(1, 30): g.box((.0018, .54, .0005), (-.87 + i * .06, 0, BZ), ln, .0001)
    for i in range(1, 9): g.box((1.74, .0018, .0005), (0, -.27 + i * .06, BZ), ln, .0001)
    for x, y, w, d in ((-.56, -.245, .20, .05), (.10, -.245, .16, .05), (.44, -.245, .26, .05), (-.30, .245, .40, .04), (.40, .245, .50, .04)):
        o = Outline(rect(w, d, x, y), .014, 5); g.parapet(o, BZ, .012, .006, kerb, gr, .002, -.007)
        for k in range(int(w * 90)): g.bush((x + g.q.uniform(-.5, .5) * (w - .02), y + g.q.uniform(-.5, .5) * (d - .02), BZ + .012), g.q.uniform(.009, .017), g.q.choice(M['leaf']), 26)
    # covered linkway: out of the pink block's void deck, along the front, into the slab block's void deck, one swept vault with mitred corners
    WP = [(-.165, -.056), (-.165, -.172), (.0705, -.172), (.0705, -.0645)]; hw, th = .040, 1.15; m = M['bow'][5]; arc = [-th + 2 * th * i / 24 for i in range(25)]; X = [math.sin(a) / math.sin(th) for a in arc]; Zv = [.016 * (math.cos(a) - math.cos(th)) / (1 - math.cos(th)) for a in arc]; DR = [_n((b[0] - a[0], b[1] - a[1], 0)) for a, b in zip(WP, WP[1:])]; RT = lambda d: (d[1], -d[0])
    MIT = []
    for i in range(4):
        a, b = RT(DR[max(0, i - 1)]), RT(DR[min(2, i)]); k = 1 + a[0] * b[0] + a[1] * b[1]; MIT.append(((a[0] + b[0]) / k, (a[1] + b[1]) / k))
    ptw = lambda i, o, z, along=0.: (WP[i][0] + MIT[i][0] * o + DR[min(2, i)][0] * along, WP[i][1] + MIT[i][1] * o + DR[min(2, i)][1] * along, BZ + .080 + z)
    for i in range(3):
        r = RT(DR[i]); up = [_n((r[0] * math.sin(a) * .9, r[1] * math.sin(a) * .9, math.cos(a) + .4)) for a in arc]; dn = [tuple(-c for c in n) for n in up]
        g.strip([ptw(i, hw * x, z) for x, z in zip(X, Zv)], [ptw(i + 1, hw * x, z) for x, z in zip(X, Zv)], up, up, m); g.strip([ptw(i, hw * x, z - .0045) for x, z in zip(X, Zv)], [ptw(i + 1, hw * x, z - .0045) for x, z in zip(X, Zv)], dn, dn, M['trim'])
        for sg in (-1, 1): g.beam(ptw(i, sg * hw, -.0015), ptw(i + 1, sg * hw, -.0015), .0060, .0085, M['trim'], .0018)       # gutters
        L = math.dist(WP[i], WP[i + 1]); n = round(L / .0145)
        for k in range(1, n):       # standing seams over the vault, cut at the mitre
            o = range(25); q_ = [_a(tuple(u + (v - u) * k / n for u, v in zip(ptw(i, 0, 0), ptw(i + 1, 0, 0))), (hw * X[t], (r[0], r[1], 0)), (Zv[t], (0, 0, 1))) for t in o]; keep = []
            for t, c in zip(o, q_):      # position along this run compared with the mitre at that offset
                s_ = L * k / n; e0 = (MIT[i][0] * hw * X[t] * DR[i][0] + MIT[i][1] * hw * X[t] * DR[i][1]); e1 = L + (MIT[i + 1][0] * hw * X[t] * DR[i][0] + MIT[i + 1][1] * hw * X[t] * DR[i][1])
                keep.append(c if e0 + .002 < s_ < e1 - .002 else None)
            run = [(c, up[t]) for t, c in zip(o, keep) if c]; g.sweep([_a(c, (.0004, u)) for c, u in run], [u for _, u in run], .0014, .0018, m, .0004) if len(run) > 1 else None
    for i, sg in ((0, -1), (3, 1)):      # closed ends: a white rim round the arch
        d = DR[0 if i == 0 else 2]; r = RT(d); rim = [_a((WP[i][0], WP[i][1], BZ + .080), (hw * x, (r[0], r[1], 0)), (z - .0022, (0, 0, 1))) for x, z in zip(X, Zv)]; g.sweep(rim, [_n((r[0] * math.sin(a) * .9, r[1] * math.sin(a) * .9, math.cos(a) + .4)) for a in arc], .005, .0062, M['trim'], .0012)
    for i in (1, 2):                     # and a cap along the groin of each corner
        rim = [ptw(i, hw * x, z + .0004) for x, z in zip(X, Zv)]; g.sweep(rim, [(0, 0, 1)] * 25, .0030, .0024, m, .0006)
    e = .029; POST = [(x + sx * e, y) for x in (-.165, .0705) for sx in (-1, 1) for y in (-.076, -.1095 if (sx < 0) == (x < 0) else -.1095)] + [(-.165 - e, -.143), (.0705 + e, -.143), (-.165 - e, -.172 - e), (.0705 + e, -.172 - e)] + [(-.136 + k * .0589, y) for k in range(4) if k < 4 for y in (-.172 - e, -.172 + e)]
    for x, y in POST: x = min(x, .0705 - e) if y > -.15 and 0 < x < .05 else x; g.rod((x, y, BZ), (x, y, BZ + .081), .0032, M['al'], 12); g.lathe([(.0058, 0), (.0052, .0022), (.0032, .0026)], M['trim'], (x, y, BZ + .002), 12)
    pv2 = clay('#E4DBCB', bump=.03); W2 = .034; FP = [(-.165 - W2, -.172 - W2), (.0705 + W2, -.172 - W2), (.0705 + W2, -.045), (.0705 - W2, -.045), (.0705 - W2, -.172 + W2), (-.165 + W2, -.172 + W2), (-.165 + W2, -.045), (-.165 - W2, -.045)]; o = Outline(FP, .006, 4); g.ring(o, [(BZ - .002, 0, 1, 0), (BZ + .0016, 0, 1, .2), (BZ + .0026, .001, .3, 1)], pv2); g.face([(x, y, BZ + .0026) for x, y, _, _ in o.at(.001)], pv2, (0, 0, 1))
    for (x, y), l in (((-.165, -.11), 0), ((-.107, -.172), 1), ((-.048, -.172), 1), ((.011, -.172), 1), ((.0705, -.11), 0)): g.box((.026, .004, .003) if l else (.004, .026, .003), (x, y, BZ + .0865), M['lm'], .0008)
    for x, y in ((-.80, -.24), (.225, -.245), (.82, -.235), (.70, .24)): g.rod((x, y, BZ), (x, y, BZ + .16), .003, M['ink'], 8, .002); g.beam((x, y, BZ + .158), (x + .026, y, BZ + .163), .003, .003, M['ink'], .0008); g.box((.016, .006, .003), (x + .026, y, BZ + .159), M['lm'], .0008)
    O.append(g.done('hdb-ground')); O.append(pink_tower(M).done('hdb-pink', (-.485, .02, BZ))); O.append(slab_block(M).done('hdb-slab', (.405, .035, BZ))); return O
REVIEW = dict(res=(960, 840), views=((-16, 12), (32, 20), (160, 18), (-40, 40)), close=[(-10, 6, .32, (.34, .15, .62)), (22, 10, .30, (.72, .15, .36)), (196, 10, .26, (.70, .9, .34)), (-14, 16, .30, (.50, .2, .09)), (-30, 9, .22, (.15, .15, .70)), (-6, 6, .20, (.66, .3, .54))])
