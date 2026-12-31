"""MRT station, cut open like a display case, with an enamel sign.
What makes it recognisable (from the photos in refs/claude/mrt):
1. White train with a black window band and a red stripe right under it; white rounded cab with a dark one-piece windscreen and low oval headlights.
2. Double doors with tall rounded windows in black rubber; through the glass: moulded seats in one bright colour along the walls with a wavy see-through screen at each end, chrome poles, white triangle hand grips, a route map above every door.
3. Full-height platform screen doors with steel posts and a dark blank fascia with a line diagram, lit from below.
4. Platform edge: studded tactile strip, yellow line, red and green queueing marks in front of the doors.
5. Steel perforated bench, fare gates with red fan flaps, a hanging light box sign (blank).
6. sign(): thick enamel plate, steel rim, four screws."""
from transit_parts import *
P = .260; YC, X0, X1 = .345, -1.215, 1.10; DOORS = (-.36, .60); DW, DZ = .130, (.264, .676)      # platform height; train centre line, nose, tail; door centres, leaf width, door height
SEC = [(.216, .150), (.238, .225), (.249, .335), (.251, .44), (.2475, .55), (.238, .645), (.222, .700), (.196, .752), (.150, .798), (.085, .827), (0, .837)]
_S = spline([(y, z, 0) for y, z in SEC], 200); _SY, _SZ = [p.x for p in _S], [p.y for p in _S]
def steel(c='#D5DAD9', rough=.30): return mat('satin-steel', c, rough=rough, metal=1, coat=.25, coat_rough=.15)      # brushed smooth, no galvanised speckle
def half(z): return float(np.interp(z, _SZ, _SY))
def side(sgn, inset=0.):      # the curved body side as a surface: u = x, v = z
    def f(u, v):
        d = (half(v + .004) - half(v - .004)) / .008; n = Vector((0, sgn, -d)).normalized(); return Vector((u, YC + sgn * half(v), v)) - n * inset, n
    return f
def cutout(outline, holes, surf, thick, mats, which, cuts=(), bevel=.0025, seg=2, name='panel'):
    """a sheet with holes, bent over surf(u, v); which(v) picks the outer colour, the last material lines the inside"""
    bm = bmesh.new()
    for L in [outline] + holes: vs = [bm.verts.new((u, v, 0)) for u, v in L]; [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=list(bm.edges))
    for v in cuts: bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, v, 0), plane_no=(0, 1, 0), dist=1e-6)
    bm.verts.index_update(); V = [v.co.copy() for v in bm.verts]; F = [[v.index for v in f.verts] for f in bm.faces]; B = [tuple(v.index for v in e.verts) for e in bm.edges if e.is_boundary]; bm.free(); n = len(V); Q = [surf(v.x, v.y) for v in V]; near = {}
    VV = [p for p, _ in Q] + [p - q * thick for p, q in Q]; FF = [tuple(f) for f in F] + [tuple(i + n for i in reversed(f)) for f in F] + [(a, b, b + n, a + n) for a, b in B]; o = mesh(name, VV, FF, None, 0)
    for m in mats: o.data.materials.append(m)
    cz = lambda f: sum(V[i % n].y for i in f) / len(f)
    for p in o.data.polygons:
        vs = list(p.vertices); inner = all(i >= n for i in vs); p.material_index = len(mats) - 1 if inner else which(cz(vs))
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50)
    for p in o.data.polygons: p.use_smooth = True
    return weighted(o)
def rr(x0, x1, z0, z1, r, n=6): return [(x + (x0 + x1) / 2, z + (z0 + z1) / 2) for x, z in rrect(x1 - x0, z1 - z0, r, n)]
BAND = (.318, .410, .690)      # red from, black from, white from
def livery(z): return 0 if z < BAND[0] or z > BAND[2] else 2 if z < BAND[1] else 1
def nose(y, z):      # the cab front: flat in the middle, rounding into the body, leaning back toward the roof
    zc = .47; dy, dz = y, z - zc; r = math.hypot(dy, dz)
    if r < 1e-6: s = 0.
    else:
        ay, az = abs(dy) / r, dz / r; lo, hi = .0, .6      # ray to the section outline
        for _ in range(26):
            m = (lo + hi) / 2; zz = zc + az * m; inside = .150 < zz < .837 and ay * m < half(zz); lo, hi = (m, hi) if inside else (lo, m)
        s = min(1., r / max(lo, 1e-6))
    return X0 + .235 - .235 * (1 - s ** 4.2) ** (1 / 2.3) * (1 - .20 * max(0, (z - .30) / .53) ** 1.6) , s
def nose_surf(y, z):
    e = .003; x = nose(y, z)[0]; a = nose(y + e, z)[0] - nose(y - e, z)[0]; b = nose(y, z + e)[0] - nose(y, z - e)[0]; return Vector((x, YC + y, z)), Vector((-1, a / (2 * e), b / (2 * e))).normalized()
def seat(m):
    """one moulded shell seat, facing -y, 0.066 wide"""
    pr = [(-.052, .052), (-.056, .060), (-.050, .064), (-.030, .061), (-.008, .058), (.006, .064), (.014, .085), (.020, .115), (.024, .142), (.030, .146), (.034, .140)]; R = []
    for y, z in pr: k = .9 if z > .13 else 1.; R.append([(x * k, y + .010 * (1 - (x / .033) ** 2) * (1 if z > .07 else 0), z - .007 * (1 - (x / .033) ** 2) * (1 if z < .07 else 0)) for x in (-.0325, -.029, -.020, -.010, 0, .010, .020, .029, .0325)])
    o = loft(R, m, closed=False, name='seat', sm=70); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .005; subsurf(o, 1); return o
def upright(poly, thick, m, x, name='screen'):      # a flat outline in (y, z), standing across the car at x
    return at(prism(poly if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])) > 0 else poly[::-1], thick, m, r=0, name=name), (x - thick / 2, 0, 0), (math.pi / 2, 0, math.pi / 2))
def gangway(sc, white, rub, chrome, stl, under):
    """the coupled end: a ring of rubber folds with real thickness, and inside it a recessed end door in its frame, with window, grab bars and tread plate; tail lamps on the body shell"""
    O = []; bel = mat('bellows', '#4C5058', rough=.55, coat=.15); pan = mat('end-panel', '#C9CCC8', rough=.4, coat=.3, ao=.5, ao_dist=.05); door = mat('end-door', '#EFEBE0', rough=.32, coat=.4, ao=.45, ao_dist=.04); red = lamp('#E8352B', glow_k=.9, night_glow=6); R_ = []; n = 5; L = .066 / n
    for i in range(n): x = X1 - .002 + i * L; R_ += [sc(.815, x), sc(.860, x + L * .22), sc(.878, x + L * .40), sc(.878, x + L * .60), sc(.860, x + L * .78)]
    e = X1 - .002 + n * L; R_ += [sc(.815, e), sc(.865, e + .003), sc(.872, e + .006), sc(.872, e + .012), sc(.866, e + .014), sc(.752, e + .014), sc(.746, e + .012), sc(.746, e + .004)]      # flat rubber face plate at the very end
    for i in range(n): x = e - i * L; R_ += [sc(.772, x), sc(.752, x - L * .5)]
    R_.append(sc(.772, X1 - .002)); O.append(loft(R_, bel, caps=False, name='bellows', sm=50)); O.append(loft([sc(.80, X1 + .001), sc(.80, X1 + .004)], pan, name='endpanel'))
    def leaf(y0, y1, z0, z1, r, x0, x1, m, name, b=.003): o = upright([(YC + p[0], p[1]) for p in rr(y0, y1, z0, z1, r, 8)], x1 - x0, m, (x0 + x1) / 2, name); return rounded(o, b, 3)
    x = X1 + .004; fr = cutout([(YC + a, b) for a, b in rr(-.128, .128, .256, .716, .030, 8)], [[(YC + a, b) for a, b in rr(-.102, .102, .272, .694, .020, 8)]], lambda a, b: (Vector((x + .016, a, b)), Vector((1, 0, 0))), .018, [stl, stl], lambda v: 0, (), .0025, 2, 'endframe'); O.append(fr)
    O.append(leaf(-.100, .100, .274, .692, .018, x - .002, x + .006, door, 'enddoor')); O.append(leaf(-.056, .056, .470, .650, .018, x + .004, x + .0085, rub, 'endgasket', .0015)); O.append(leaf(-.049, .049, .477, .643, .013, x + .005, x + .0098, glass('window', night_glow=1.6), 'endglass', .0012)); O.append(leaf(-.088, .088, .284, .330, .004, x + .004, x + .0078, stl, 'endkick', .001)); O.append(outline_tube(lambda a, b: (Vector((x + .006, YC + a, b)), Vector((1, 0, 0))), rr(-.098, .098, .276, .690, .017), .0022, rub))
    O.append(tube([(x + .006, YC + .078, .435), (x + .018, YC + .078, .435), (x + .020, YC + .060, .435), (x + .020, YC + .042, .435)], .0042, chrome, seg=10, smooth_path=False)); O.append(at(cyl(.009, .004, (0, 0, 0), chrome, r=.0012, seg=24), (x + .006, YC + .078, .435), (0, math.pi / 2, 0)))
    for s in (-1, 1):
        O.append(tube([(x, YC + s * .148, .400), (x + .018, YC + s * .148, .408), (x + .020, YC + s * .148, .500), (x + .018, YC + s * .148, .592), (x, YC + s * .148, .600)], .0045, chrome, seg=10)); O += [box((.004, .020, .010), (x + .008, YC + s * .100, z), chrome, r=.001, seg=1) for z in (.34, .62)]
        o = at(lathe([(0, 0), (.0190, 0), (.0205, .0015), (.0205, .006), (.0180, .0085), (.0165, .0085), (.0160, .006), (0, .006)], stl, 40), (X1 - .001, YC + s * .196, .232), (0, math.pi / 2, 0)); O.append(o); O.append(at(blob(1, red, rough=0, sub=3, squash=(.006, .0155, .0155)), (X1 + .005, YC + s * .196, .232)))
        O.append(tube([(X1 - .004, YC + s * .075, .195), (X1 + .034, YC + s * .078, .172), (X1 + .050, YC + s * .070, .140), (X1 + .066, YC + s * .058, .128)], .0070, rub, seg=10))
    O.append(box((.060, .200, .008), (x + .036, YC, .2555), stl, r=.002, seg=2, name='tread')); O += [box((.0034, .184, .0022), (x + .014 + k * .0092, YC, .2632), rub, r=.0008, seg=1, name='tread') for k in range(6)]
    O.append(box((.070, .052, .034), (X1 + .034, YC, .112), stl, r=.007, seg=3)); O.append(box((.05, .24, .030), (X1 - .006, YC, .120), under, r=.008)); return O
def cabin(rub, chrome, stl, cream, runs):
    """what you see through an open door: the opposite doors in black rubber with a yellow strip and steel kick plate, route map and lamps above, grab bars, steel skirting, seat screens, sill plates"""
    O = []; f = lambda i: (lambda g: lambda u, v: (g(u, v)[0], -g(u, v)[1]))(side(1, i)); ye = mat('door-strip', 'mustard', rough=.45, ao=0); scr = pane('seat-screen', (.90, .955, .95), base=.05, k=.6, body=.20); arcm = mat('seat-arc', '#F7F6F1', rough=.45, ao=0); mp = mat('map-screen', '#E9F0EE', rough=.25, coat=.6, ao=0, glow='#EAF4F2', glow_k=.55, night_glow=1.3); dk = mat('map-dark', '#16233A', rough=.2, coat=.8, ao=0); gn = mat('map-green', '#2F9E68', rough=.4, ao=0); rd = mat('map-red', '#D2342C', rough=.4, ao=0); wh = mat('fascia-line', '#F6F3EA', rough=.4, ao=0); amb = lamp('#FFB347', glow_k=1.6); blue = mat('notice-blue', '#2E5AA8', rough=.4, coat=.3, ao=0); cr2 = mat('train-inside-2', '#E2DCCD', rough=.4, coat=.3, ao=.4, ao_dist=.1)
    for c in DOORS:
        O.append(outline_tube(f(.0185), rr(c - DW - .002, c + DW + .002, .2605, DZ[1] + .003, .018), .0068, rub, name='gasket'))
        for s in (-1, 1):
            a, b = (c - DW, c - .001) if s < 0 else (c + .001, c + DW); O.append(outline_tube(f(.0275), rr(a + .025, b - .025, .435, .643, .021), .0042, rub, name='gasket')); O.append(patch(f(.0265), rr(a + .008, b - .008, .2665, .293, .003, 2), stl, .0016, 0, 2, .0004, 'kick')); O.append(patch(f(.0265), rr(a + .008, b - .008, .6545, .6665, .002, 2), ye, .0014, 0, 2, .0004, 'strip')); x = c + s * .0042; O.append(tube([f(.0290)(x, z)[0] for z in np.linspace(DZ[0] + .004, DZ[1] - .004, 12)], .0036, rub, seg=6, name='gasket'))
            h = c + s * (DW + .030); O.append(tube([f(.018)(h, .372)[0], f(.036)(h, .384)[0], f(.040)(h, .47)[0], f(.036)(h, .556)[0], f(.018)(h, .568)[0]], .0046, chrome, seg=10, name='grab')); O += [at(blob(1, chrome, rough=0, sub=2, squash=(.008, .004, .008)), f(.019)(h, z)[0]) for z in (.372, .568)]
        # header panel: map with two lines and stops, dark screen, two amber lamps
        O.append(patch(f(.0160), rr(c - .150, c + .150, .690, .776, .010), cr2, .012, 0, 4, .0016, 'header')); O.append(patch(f(.0278), rr(c - .128, c + .030, .701, .757, .005), mp, .0020, 0, 4, .0006, 'map')); O.append(patch(f(.0278), rr(c + .038, c + .100, .701, .757, .005), dk, .0020, 0, 4, .0006, 'map'))
        ln = lambda P, m, w: O.append(tube([f(.0300)(c + x, z)[0] for x, z in P], w, m, seg=6, smooth_path=False, name='mapline')); ln([(-.118, .716), (-.080, .716), (-.066, .728), (-.030, .728), (-.018, .716), (.020, .716)], rd, .0019); ln([(-.118, .745), (-.052, .745), (-.036, .728), (-.036, .708), (.004, .708)], gn, .0019); ln([(.046, .722), (.062, .722), (.074, .738), (.092, .738)], mat('map-blue', '#5E8FD8', rough=.4, glow='#5E8FD8', glow_k=.6), .0016)
        for x, z in ((-.104, .716), (-.086, .716), (-.050, .728), (-.004, .716), (.012, .716), (-.100, .745), (-.076, .745), (-.036, .712)): O.append(patch(f(.0312), [(c + x + .0033 * math.cos(t), z + .0033 * math.sin(t)) for t in np.linspace(0, TAU, 13)[:-1]], wh, .0012, 0, 2, .0003, 'stop'))
        for z in (.718, .741): O.append(patch(f(.0278), rr(c + .108, c + .126, z - .007, z + .007, .002, 2), amb, .0022, 0, 2, .0005, 'amber'))
        for sg in (-1, 1):      # sill plates with ridges and a yellow nosing
            y = YC + sg * .214; O.append(box((2 * DW - .010, .040, .0024), (c, y, .2618), stl, r=.0008, seg=1, name='sill')); O += [box((2 * DW - .020, .0026, .0014), (c, y + (k - 1.5) * .0080, .2640), rub, r=.0005, seg=1, name='sill') for k in range(4)]; O.append(box((2 * DW - .010, .0065, .0030), (c, y - sg * .0235, .2618), ye, r=.0008, seg=1, name='sill'))
    for a, b in ((-.94, DOORS[0] - DW - .010), (DOORS[0] + DW + .010, DOORS[1] - DW - .010), (DOORS[1] + DW + .010, X1 - .02)): O.append(patch(f(.0158), rr(a, b, .2625, .289, .002, 2), stl, .0020, 0, 2, .0005, 'skirting'))
    # see-through screens at the seat ends, with white arcs like ripples from the wall
    for a, b in runs:
        for x, s in ((a - .016, 1), (b + .016, -1)):
            for sg in (-1, 1):
                Y = lambda d: YC + sg * d; O.append(upright([(Y(.112), .300), (Y(.232), .300), (Y(.234), .548), (Y(.150), .548)] + [(Y(.150 - .038 * math.sin(t)), .510 + .038 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 9)][1:], .0045, scr, x))
                for r0 in (.050, .092, .134, .176):
                    P_ = [(Y(.232 - r * math.sin(t)), .306 + r * math.cos(t)) for r, T_ in ((r0, np.linspace(0, math.pi / 2, 19)), (r0 + .021, np.linspace(math.pi / 2, 0, 19))) for t in T_]; P_ = [(Y(min(.231, max(.1145, sg * (p[0] - YC)))), p[1]) for p in P_]; O.append(upright(P_, .0062, arcm, x, 'arc'))
                O.append(tube([(x, Y(.112), .262), (x, Y(.112), .500), (x, Y(.118), .555), (x, Y(.150), .610), (x, Y(.158), .660), (x, Y(.158), .790)], .0052, chrome, seg=12, name='bar')); O.append(box((.012, .010, .016), (x, Y(.112), .455), chrome, r=.002, seg=2, name='clamp'))
    # plain blue notice with a seated figure beside the priority seats
    for x in (-.590, .395):
        O.append(patch(f(.0158), [(x - .021, .515), (x, .500), (x + .021, .515), (x + .021, .575), (x - .021, .575)], blue, .0016, 0, 2, .0004, 'notice'))
        O.append(patch(f(.0172), [(x - .005 + .0056 * math.cos(t), .5625 + .0056 * math.sin(t)) for t in np.linspace(0, TAU, 21)[:-1]], wh, .0010, 0, 2, .0002, 'notice')); O.append(tube([f(.0178)(x + a, b)[0] for a, b in ((-.0065, .5510), (-.0045, .5360), (.0065, .5345), (.0080, .5200))], .0030, wh, seg=8, smooth_path=False, name='notice'))      # one seated figure
    for x in (-.64, .12, .90): O.append(box((.20, .050, .006), (x, YC, .806), mat('cabin-grille', '#4A4E55', rough=.6), r=.002, seg=2, name='grille')); O += [box((.196, .0030, .004), (x, YC + y, .8035), cream, r=.001, seg=1, name='grille') for y in np.linspace(-.018, .018, 5)]
    return [o for o in O if o]
def train(pole=True):
    O = []; white = mat('train-white', '#F4F2EC', rough=.24, coat=.7, coat_rough=.06, ao=.4, ao_dist=.08); black = mat('train-black', '#24272D', rough=.20, coat=.8, coat_rough=.05, ao=0); red = mat('train-red', 'red', rough=.25, coat=.8, coat_rough=.05, ao=.35, ao_dist=.06); cream = mat('train-inside', '#EFEBE0', rough=.4, coat=.3, ao=.4, ao_dist=.1); rub = mat('rubber', '#1E2024', rough=.6); chrome = steel('#E2E5E4', .16); stl = steel('#BFC4C4', .32); gl = pane('train-glass', (.92, .955, .95), base=.045, k=.75); under = mat('underframe', '#4A4E55', rough=.6)
    cuts = [z for z in np.linspace(.17, .69, 14)] + list(BAND); body = [white, black, red, cream]; WIN = [(-.755, -.655), (-.070, .115), (.135, .320), (.905, 1.030)]; wz = (.436, .642); small = []
    for sgn in (-1, 1):
        holes = [rr(c - DW, c + DW, DZ[0], DZ[1], .016) for c in DOORS] + [rr(a, b, *wz, .022) for a, b in WIN]; O.append(cutout(rr(-.9795, X1, .150, .712, .001, 1), holes, side(sgn), .016, body, livery, cuts, .0028, name='carside'))
        for a, b in WIN:
            small.append(patch(side(sgn, .009), rr(a - .004, b + .004, wz[0] - .004, wz[1] + .004, .024), gl, .0005, 0, 3, .0002, 'pane')); small.append(outline_tube(side(sgn, .002), rr(a, b, *wz, .022), .0032, rub))
        for c in DOORS:
            small.append(outline_tube(side(sgn, .004), rr(c - DW, c + DW, DZ[0], DZ[1], .016), .0042, rub)); s = side(sgn); p, n = s(c, .690); small.append(at(blob(1, lamp('#FFB347'), rough=0, sub=2, squash=(.010, .004, .005)), p + n * .001)); p, n = s(c, .262); small.append(box((2 * DW, .030, .006), (c, p.y - sgn * .010, .2555), stl, r=.002, seg=2))
        # driver's door outline and window, handrail, louvres on the skirt
        small.append(outline_tube(side(sgn), rr(-.915, -.815, .264, .668, .014), .0014, rub)); small.append(patch(side(sgn), rr(-.897, -.833, .446, .636, .016), glass('window'), .002, 0, 4, .0006, 'cabwin'))
        for x in (-.930, -.800): a, n = side(sgn)(x, .30); b, m2 = side(sgn)(x, .47); small.append(tube([a, a + n * .012, b + m2 * .012, b], .0028, chrome, seg=8, smooth_path=False))
        for x in (-.60, -.18, .02, .20, .38, .80, .98):
            for k in range(4): small.append(patch(side(sgn), rr(x - .034, x + .034, .176 + k * .012, .181 + k * .012, .002, 3), under, .0012, 0, 2, .0004, 'louvre'))
        for z in (.158, .252): a = side(sgn); small.append(tube([a(-.98, z)[0], a(X1 - .004, z)[0]], .0022, stl, seg=8, smooth_path=False))
        # door leaves: separate objects, slide along x
        for i, c in enumerate(DOORS):
            for s, tag in ((-1, 'L'), (1, 'R')):
                a, b = (c - DW, c - .001) if s < 0 else (c + .001, c + DW); sf = side(sgn, .0175); L = [cutout(rr(a, b, DZ[0] + .002, DZ[1] - .002, .008, 3), [rr(a + .026, b - .026, .436, .642, .020)], sf, .009, body, livery, cuts, .0018, name='leaf')]
                L.append(patch(side(sgn, .021), rr(a + .023, b - .023, .433, .645, .022), gl, .0004, 0, 3, .0002, 'pane')); L.append(outline_tube(side(sgn, .019), rr(a + .026, b - .026, .436, .642, .020), .0026, rub)); x = c + s * .0025; L.append(tube([sf(x, z)[0] for z in np.linspace(DZ[0] + .006, DZ[1] - .006, 12)], .0026, rub, seg=6)); h = c + s * .018; p, n = side(sgn, .016)(h, .425); L.append(box((.006, .006, .05), (h, p.y, .405), chrome, r=.002, seg=2))
                O.append(join(L, f'door-train-{i + 1}{tag}' if sgn < 0 else f'far-door-{i + 1}{tag}')); O[-1]['x0'] = 0.
    # roof: smooth white shell, long ribs, two air-conditioning units with grilles
    th = [p for p in _S if p.y >= .700]; prof = [(YC - p.x, p.y) for p in th] + [(YC + p.x, p.y) for p in reversed(th[:-1])]; r = loft([[(x, y, z) for y, z in prof] for x in np.linspace(-.9795, X1, 24)], white, closed=False, name='roof', sm=60); so = r.modifiers.new('s', 'SOLIDIFY'); so.thickness = .012; so.offset = -1; O.append(r)
    def top(y): return float(np.interp(abs(y), [p.x for p in reversed(th)], [p.y for p in reversed(th)]))
    for y in (-.170, -.145, .145, .170): small.append(tube([(-.97, YC + y, top(y) + .001), (X1 - .01, YC + y, top(y) + .001)], .0036, white, seg=10, smooth_path=False))
    for x in (-.52, .12, .78):
        small.append(box((.34, .200, .036), (x, YC, .820), white, r=.014, seg=4, name='aircon')); small.append(box((.300, .150, .004), (x, YC, .854), under, r=.002, seg=2))
        small += [box((.300, .006, .006), (x, YC + y, .855), white, r=.002, seg=2) for y in np.linspace(-.066, .066, 9)]
    # cab front
    R = []; nA = 96; ang = [k / nA * TAU for k in range(nA)]; zc = .47
    def edge(a):
        lo, hi = 0., .6
        for _ in range(30): m = (lo + hi) / 2; y, z = m * math.cos(a), zc + m * math.sin(a); lo, hi = (m, hi) if .150 < z < .837 and abs(y) < half(z) else (lo, m)
        return lo
    ed = [edge(a) for a in ang]
    R.append([(X0 + .2355, YC + e * math.cos(a), zc + e * math.sin(a)) for a, e in zip(ang, ed)])
    for s in [1.] + [1 - (k / 26) ** 2 * .985 for k in range(1, 27)]: R.append([(nose(s * e * math.cos(a) * .9999, zc + s * e * math.sin(a) * .9999)[0], YC + s * e * math.cos(a), zc + s * e * math.sin(a)) for a, e in zip(ang, ed)])
    O.append(loft(R, white, caps=True, name='cab', sm=70))
    mask = [(-.176, .452), (-.100, .440), (.100, .440), (.176, .452), (.190, .475), (.186, .600), (.168, .676), (.140, .712), (.080, .730), (-.080, .730), (-.140, .712), (-.168, .676), (-.186, .600), (-.190, .475)]; mk = [(p.x, p.y) for p in spline([(a, b, 0) for a, b in mask + mask[:1]], 97)[:-1]]
    scr = mat('windscreen', '#141A20', rough=.10, coat=.6, coat_rough=.03, spec=.4, ao=0); small.append(patch(nose_surf, mk, scr, .004, 0, 10, .0012, 'windscreen')); small.append(outline_tube(nose_surf, mk, .0032, rub, .002))
    for y in (-.062, .062): small.append(tube([(lambda q: q[0] + q[1] * .0048)(nose_surf(y, z)) for z in np.linspace(.443, .728, 16)], .0016, rub, seg=6))
    small.append(patch(nose_surf, rr(-.046, .046, .672, .706, .006), lamp('#FFC27A'), .0055, 0, 3, .0008, 'headboard'))
    for sg in (-1, 1):
        small.append(tube([(lambda q: q[0] + q[1] * .010)(nose_surf(sg * a, b)) for a, b in ((.150, .455), (.128, .520), (.112, .600))], .0022, rub, seg=6)); small.append(patch(nose_surf, rr(min(sg * .100, sg * .192), max(sg * .100, sg * .192), .318, .368, .024), black, .004, 0, 4, .001, 'lightpod'))
        for y, c, rad in ((.123, '#FFF1CF', .0165), (.164, '#FFB08A', .0135)):
            p, n = nose_surf(sg * y, .343); q = n.to_track_quat('Z', 'Y').to_euler(); e = lathe([(rad + .001, 0), (rad + .0045, .001), (rad + .0045, .005), (rad + .001, .006)], chrome, 40); small.append(at(e, p + n * .003, q)); small.append(at(blob(1, lamp(c, glow_k=1.6), rough=0, sub=3, squash=(rad, rad, .005)), p + n * .005, q))
    small.append(patch(nose_surf, rr(-.060, .060, .285, .300, .006), red, .003, 0, 3, .001)); small.append(outline_tube(nose_surf, rr(-.062, .062, .250, .436, .010), .0012, rub))
    # skirt, coupler
    small.append(box((.12, .30, .055), (X0 + .10, YC, .108), under, r=.02, seg=4)); small.append(box((.07, .040, .032), (X0 + .008, YC, .118), stl, r=.008)); small.append(cyl(.018, .05, (X0 - .028, YC, .134), stl, r=.004, seg=32)); small[-1].rotation_euler = (0, math.pi / 2, 0)
    # tail: end wall and gangway bellows
    ends = [(YC + e * math.cos(a), zc + e * math.sin(a)) for a, e in zip(ang, ed)]; small.append(tube([(-.9797, y, z) for y, z in ends], .0020, rub, cyclic=True, seg=6, smooth_path=False)); sc = lambda k, x: [(x, YC + (y - YC) * k, zc + (z - zc) * k) for y, z in ends]; small.append(loft([sc(.998, X1 - .012), sc(.998, X1 - .002), sc(.985, X1)], white, name='endwall'))
    small += gangway(sc, white, rub, chrome, stl, under)
    # floor, underframe, bogies
    O.append(box((2.05, .465, .012), ((X1 - .97) / 2, YC, .250), mat('car-floor', '#A9B2B2', rough=.5, bump=.1, bump_scale=200), r=.002, name='carfloor')); small.append(box((1.98, .36, .070), ((X1 - .97) / 2, YC, .165), under, r=.012))
    for x in (-.70, .84):
        small.append(box((.34, .055, .040), (x, YC - .135, .095), under, r=.012)); small.append(box((.34, .055, .040), (x, YC + .135, .095), under, r=.012))
        for dx in (-.105, .105):
            small.append(tube([(x + dx, YC - .13, .112), (x + dx, YC + .13, .112)], .010, stl, seg=12, smooth_path=False))
            for s in (-1, 1): w = lathe([(0, -.012), (.018, -.012), (.022, -.006), (.044, -.006), (.048, -.010), (.056, -.010), (.057, -.004), (.050, .002), (.049, .010), (.024, .010), (.018, .013), (0, .013)], stl, 48); small.append(at(w, (x + dx, YC + s * .118, .112), (math.pi / 2 * s, 0, 0)))
    # inside: seats, poles, rails with grips, light strips, priority panel
    teal = mat('seat-teal', '#2FA79B', rough=.35, coat=.5, sss=.1); teal2 = mat('seat-blue', '#3F62B8', rough=.35, coat=.5, sss=.1); se = [seat(teal), seat(teal2)]; I = []; runs = [(-.10, .345, 0), (.755, 1.04, 0)]
    for a, b, _ in runs + [(-.80, -.62, 1)]:
        n = int((b - a) / .0665); x = (a + b) / 2 - (n - 1) * .0665 / 2
        for i in range(n):
            m = se[1 if _ or i in (0, n - 1) else 0]
            for sg in (-1, 1): I.append((m, TRS((x + i * .0665, YC + sg * .190, .262), (0, 0, 0 if sg > 0 else math.pi), (1, 1, 1.12))))
        for sg in (-1, 1): small.append(box((b - a - .02, .050, .040), ((a + b) / 2, YC + sg * .195, .264), stl, r=.004))
    O.append(merge(I, 'seats')); [retire(s) for s in se]
    small += cabin(rub, chrome, stl, cream, [r[:2] for r in runs] + [(-.80, -.62)])
    for c in ([d + .185 for d in DOORS] if pole else []) + [.12]:      # beside the doors, so the way in stays free
        small.append(cyl(.0055, .10, (c, YC, .262), chrome, r=.001, seg=20)); small.append(cyl(.0055, .10, (c, YC, .700), chrome, r=.001, seg=20)); small += [tube([(c, YC, .355), (c + .020 * math.cos(a), YC + .020 * math.sin(a), .43), (c + .020 * math.cos(a), YC + .020 * math.sin(a), .63), (c, YC, .708)], .0040, chrome, seg=10) for a in (.5, .5 + TAU / 3, .5 + 2 * TAU / 3)]
    grip = [tube([(-.0165, 0, -.092), (.0165, 0, -.092), (.0185, 0, -.086), (.0050, 0, -.058), (0, 0, -.0555), (-.0050, 0, -.058), (-.0185, 0, -.086)], .0034, white, cyclic=True, seg=8, smooth_path=False), tube([(0, 0, 0), (0, 0, -.057)], .0030, cream, seg=6, smooth_path=False), box((.007, .0066, .013), (0, 0, -.060), white, r=.002, seg=2)]; I = []
    for sg in (-1, 1):
        small.append(tube([(-.80, YC + sg * .105, .706), (X1 - .05, YC + sg * .105, .706)], .0042, chrome, seg=10, smooth_path=False)); small.append(box((1.80, .040, .008), (.14, YC + sg * .062, .800), mat('cabin-light', '#FFF6E6', rough=.5, glow='#FFF6E6', glow_k=11, night_glow=6), r=.003, seg=2))
        small += [tube([(x, YC + sg * .105, .706), (x, YC + sg * .105, .806)], .0030, chrome, seg=8, smooth_path=False) for x in (-.79, -.17, .13, .42, .76, 1.04)]
        for i in range(27):
            x = -.78 + i * .068
            if sg < 0 and any(abs(x - c) < DW for c in DOORS): continue
            I += [(g, TRS((x, YC + sg * .105, .706), (.10 * math.sin(i * 2.1), 0, .16 * math.sin(i * 1.3)))) for g in grip]
    O.append(merge(I, 'grips')); [retire(g) for g in grip]; small.append(loft([[(x, YC + (y - YC) * .955, zc + (z - zc) * .955) for y, z in ends] for x in (-.968, -.945)], cream, name='bulkhead')); O.append(join(small, 'train-details'))
    f = [o for o in O if not o.name.startswith('door-train')]; return [join(f, 'train')] + [o for o in O if o.name.startswith('door-train')]
def screens():
    """platform screen doors: fixed bays, header, sliding leaves (door-psd-1L ...)"""
    O = []; st = steel('#DCE0DF', .30); gl = pane('psd-glass', (.965, .985, .98), base=.045, k=.75); navy = mat('fascia', '#22384F', rough=.28, coat=.6, ao=.3); wh = mat('fascia-line', '#F6F3EA', rough=.4, ao=0); y = .040; z0, z1 = P + .006, .700; XA, XB = -.80, 1.285; rub = mat('rubber', '#1E2024', rough=.6)
    O.append(box((XB - XA, .058, .006), ((XA + XB) / 2, y, P), st, r=.002, seg=2, name='sill')); posts = [XA + .012]
    for c in DOORS: posts += [c - DW - .016, c + DW + .016]
    posts.append(XB - .012); O += [box((.024, .034, z1 - z0), (x, y, z0), st, r=.004, name='post') for x in posts]
    for a, b in ((posts[0], posts[1]), (posts[2], posts[3]), (posts[4], posts[5])):
        a += .012; b -= .012; w = b - a; k = 2 if w > .4 else 1
        for i in range(k): u = a + w * (i + .5) / k; O.append(box((w / k - .004, .004, z1 - z0 - .024), (u, y + .004, z0 + .012), gl, r=0, name='bay')); O += [box((w / k - .002, .012, .014), (u, y + .004, q), st, r=.003, seg=2) for q in (z0, z1 - .014)]; O.append(box((w / k - .03, .0016, .012), (u, y + .001, P + .245), mat('etch', '#EAF1EF', rough=.7, ao=0), r=.0005, seg=1))
        if k > 1: O.append(box((.008, .014, z1 - z0), (a + w / 2, y + .004, z0), st, r=.002, seg=2))
    O.append(box((XB - XA, .072, .098), ((XA + XB) / 2, y - .004, .700), navy, r=.010, seg=4, name='fascia')); O.append(box((XB - XA + .006, .082, .008), ((XA + XB) / 2, y - .004, .796), st, r=.003, name='fascialid')); O.append(box((XB - XA - .02, .010, .005), ((XA + XB) / 2, y - .030, .6965), lamp('#FFF4DE', glow_k=3), r=.002, seg=2))
    f = y - .0405
    for c in DOORS:      # a line diagram without words above every door: red line, white stops, one ring
        O.append(box((.250, .0012, .046), (c, f, .727), wh, r=.0005, seg=1)); O.append(box((.215, .0014, .006), (c, f - .001, .747), mat('train-red', 'red', rough=.25), r=.0005, seg=1))
        for i in range(8): d = cyl(.0042 if i != 3 else .0085, .0016, (c - .098 + i * .028, f - .0008, .750), mat('train-red', 'red') if i != 3 else mat('train-black', '#24272D'), r=.0004, seg=24); d.rotation_euler = (math.pi / 2, 0, 0); O.append(d); e = cyl(.0024 if i != 3 else .0052, .0018, (c - .098 + i * .028, f - .0014, .750), wh, r=.0004, seg=24); e.rotation_euler = (math.pi / 2, 0, 0); O.append(e)
        O.append(box((.030, .010, .009), (c, y - .040, .701), lamp('#FFB347', glow_k=1.5), r=.003, seg=2))
    for x in (.12, 1.08): O.append(box((.17, .0014, .010), (x, f, .744), mat('fascia-soft', '#5C7896', rough=.4), r=.0005, seg=1))
    out = [join(O, 'psd')]
    for i, c in enumerate(DOORS):
        for s, tag in ((-1, 'L'), (1, 'R')):
            u = c + s * DW / 2; w = DW - .003; h = z1 - z0 - .003; fr = cutout(rr(-w / 2, w / 2, 0, h, .003, 2), [rr(-w / 2 + .011, w / 2 - .011, .020, h - .014, .006)], lambda a, b: (Vector((a, 0, b)), Vector((0, -1, 0))), .010, [st, st], lambda v: 0, (), .0016, name='psdleaf'); g = box((w - .018, .003, h - .03), (0, .005, .016), gl, r=0); L = [fr, g, box((.005, .010, .10), (-s * (w / 2 - .018), -.002, .15), rub, r=.0015, seg=2), box((w - .03, .0012, .010), (0, .003, P - P + .239), mat('etch', '#EAF1EF', rough=.7, ao=0), r=.0004, seg=1)]
            tri = prism([(-.012, -.008), (.012, -.008), (0, .012)], .0012, mat('fascia-line', '#F6F3EA', rough=.4, ao=0), r=0); L.append(at(tri, (0, .003, .33), (math.pi / 2, 0, -0.)))
            o = join(L, f'door-psd-{i + 1}{tag}'); o.location = (u, y - .012, z0 + .001); o['x0'] = u; out.append(o)
    return out
def section(): return mat('section', '#B3A596', rough=.68, sss=.04, bump=.12, bump_scale=55, spec=.35)      # cut concrete, warm grey
def platform():
    O = []; W, F = 2.60, -.70; con = clay('concrete'); q = random.Random(5); tone = [mat(f'tile-{i}', c, rough=.28, coat=.35, var=.06, ao=.45, ao_dist=.03) for i, c in enumerate(('#D8D2C6', '#CFC8BA', '#BFC4BC', '#5F7A70'))]
    O.append(box((W, 1.40, .040), (0, 0, 0), clay('stone'), r=.012, seg=4, name='base')); O.append(box((W - .02, .615, P - .062), (0, F + .3925, .030), con, r=.006, name='slab')); O.append(box((W, .765, .024), (0, F + .3825, P - .036), mat('nosing', '#E9E4D8', rough=.5), r=.006, name='deck'))
    # cut face at the front: three rounded niches with pipes and cable trays, so the section reads as a real station
    fa = cutout(rr(-W / 2 + .004, W / 2 - .004, .038, P - .034, .008, 3), [rr(a, b, .078, .186, .030) for a, b in ((-1.20, -.46), (-.37, .37), (.46, 1.20))], lambda u, v: (Vector((u, F + .001, v)), Vector((0, -1, 0))), .030, [section(), mat('section-in', '#8B7F73', rough=.75)], lambda v: 0, (), .004, 3, name='section'); O.append(fa); dk = mat('niche', '#4B4F57', rough=.8)
    # inside each niche, from back to front: brickwork, steel uprights, two pipes and conduits, a cable tray on brackets; a valve and a junction box as the odd ones out
    bk = [mat(f'niche-brick-{k}', c, rough=.8, var=.10, ao=.5, ao_dist=.02) for k, c in enumerate(('#A58A7A', '#B19686', '#97796A'))]; Bk = [box((.0440, .012, .0150), (0, 0, 0), m, r=.0014, seg=1, name='brick') for m in bk]; I = []; grey = steel('#A9AEAE', .38); p1, p2, p3 = paint('#8DA5A1'), paint('#D2BC90'), paint('#E6E0D4')
    for g, (a, b) in enumerate(((-1.20, -.46), (-.37, .37), (.46, 1.20))):
        O.append(box((b - a + .06, .008, .19), ((a + b) / 2, F + .088, .040), mat('niche-joint', '#5F564E', rough=.9), r=0))
        for r_ in range(8):
            for k in range(int((b - a + .05) / .0465) + 1): I.append((q.choice(Bk), TRS((a - .03 + (k + .5 * (r_ % 2)) * .0465, F + .080, .068 + r_ * .0168))))
        for x in np.linspace(a + .06, b - .06, 5):
            O.append(box((.012, .010, .124), (x, F + .066, .070), grey, r=.0015, seg=1, name='upright')); O.append(box((.008, .046, .005), (x, F + .044, .0905), grey, r=.001, seg=1, name='bracket')); O += [box((.004, .003, .003), (x, F + .0600, z), dk, r=.0006, seg=1) for z in (.106, .180)]
        O.append(box((b - a + .05, .036, .0022), ((a + b) / 2, F + .040, .0955), grey, r=0, name='tray')); O += [box((b - a + .05, .0022, .011), ((a + b) / 2, F + y, .0955), grey, r=.0006, seg=1, name='tray') for y in (.0225, .0575)]; O += [tube([(a - .03, F + y, .1005 + dz), (a + .25, F + y + .002, .1008 + dz), ((a + b) / 2, F + y - .002, .1005 + dz), (b - .2, F + y + .002, .1010 + dz), (b + .03, F + y, .1005 + dz)], .0036, m, seg=8) for y, dz, m in ((.029, 0, dk), (.0365, 0, mat('cable-red', '#8E4B42', rough=.6)), (.044, 0, dk), (.0515, 0, p3), (.0325, .0062, p3), (.0400, .0062, dk))]
        for r_, z, y, c in ((.0115, .1335, .046, p1), (.0080, .1585, .048, p2), (.0038, .1735, .050, p3), (.0038, .1820, .050, grey)):
            O.append(tube([(a - .03, F + y, z), (b + .03, F + y, z)], r_, c, seg=20, smooth_path=False))
            for x in np.linspace(a + .06, b - .06, 5): O.append(at(lathe([(r_ + .0004, -.0045), (r_ + .0026, -.0040), (r_ + .0026, .0040), (r_ + .0004, .0045)], grey, 28), (x, F + y, z), (0, math.pi / 2, 0)))
        for x in ((a + b) / 2 + .0775 - .046, (a + b) / 2 + .0775 + .046): O.append(at(lathe([(.0118, -.009), (.0165, -.008), (.0165, -.001), (.0150, 0), (.0165, .001), (.0165, .008), (.0118, .009)], p1, 32), (x, F + .046, .1335), (0, math.pi / 2, 0)))      # flanged joints
        if g == 1:
            xv = (a + b) / 2 + .0775; O.append(at(cyl(.0038, .026, (0, 0, 0), grey, r=.0008, seg=16), (xv, F + .040, .1335), (math.pi / 2, 0, 0))); O.append(at(lathe([(.0120, -.0016), (.0142, -.0010), (.0142, .0010), (.0120, .0016)], paint('red'), 40), (xv, F + .016, .1335), (math.pi / 2, 0, 0))); O += [box((.0245, .0024, .0024), (xv, F + .016, .1323), paint('red'), r=.0006, seg=1, rot=(0, t, 0)) for t in (0, math.pi / 2)]; O.append(blob(.0130, p1, rough=0, sub=3, squash=(1.1, 1, 1), loc=(xv, F + .046, .1335)))
        else:
            xb = a + .235 if g == 0 else b - .235; O.append(box((.052, .024, .044), (xb, F + .040, .134), mat('junction', '#C9C5BB', rough=.4, coat=.3), r=.004, seg=3)); O.append(box((.042, .002, .034), (xb, F + .0270, .139), mat('junction-lid', '#DAD6CC', rough=.4, coat=.3), r=.001, seg=1)); O.append(at(blob(.0030, lamp('#7FD39A', glow_k=1.2), rough=0, sub=2), (xb + .014, F + .0260, .164)))
    O.append(merge(I, 'bricks')); [retire(x) for x in Bk]
    cut = section()
    for sx in (-1, 1):      # the two ends are cut faces as well, with a core of round ducts
        O.append(box((.012, .700, P - .074), (sx * 1.2945, F + .358, .038), cut, r=.005, seg=3))
        for y in (-.53, -.35, -.17): O.append(at(lathe([(.0, .0014), (.030, .0014), (.030, .004), (.040, .006), (.043, .003), (.043, 0)], dk, 40), (sx * 1.3003, y, .132), (0, sx * math.pi / 2, 0))); O.append(at(lathe([(.030, .001), (.033, .0055), (.040, .0055), (.043, .001)], steel('#BFC4C4', .32), 40), (sx * 1.3003, y, .132), (0, sx * math.pi / 2, 0)))
    # granite floor
    t = .100; src = []
    for m in tone: b = box((t - .0025, t - .0025, .010), (0, 0, 0), m, r=.0018, seg=2, name='tile'); src.append(b)
    I = []
    for i in range(26):
        for j in range(5): k = 3 if j == 1 and True else q.choice((0, 0, 1, 1, 2)); I.append((src[k], TRS((-W / 2 + t * (i + .5), F + t * (j + .5), P - .010))))
    O.append(merge(I, 'floor')); z = P
    for b in src: retire(b)
    ye = mat('tactile', 'mustard', rough=.45, coat=.2, ao=.4, ao_dist=.02); st = steel('#DCE0DF', .30); warm = mat('edge-stone', '#E4DED1', rough=.4, coat=.2)
    O.append(box((W, .088, .010), (0, -.156, P - .010), mat('tact-base', '#CDC6B8', rough=.45), r=.002, seg=2)); O.append(box((W, .028, .0105), (0, -.097, P - .010), ye, r=.002, seg=2, name='yellowline')); O.append(box((W, .145, .010), (0, -.0095, P - .010), warm, r=.002, seg=2)); O.append(box((W, .012, .012), (0, .069, P - .012), ye, r=.003, seg=2))
    dot = lathe([(0, 0), (.0046, 0), (.0043, .0016), (.0028, .0030), (0, .0032)], st, 12, name='dot'); I = [(dot, TRS((-W / 2 + .0085 + .0139 * i, -.156 + (j - 2.5) * .0139, z))) for i in range(187) for j in range(6)]; bar = box((.034, .0062, .0034), (0, 0, 0), ye, r=.0015, seg=2)
    for c in DOORS:      # yellow guiding path from the gates to each door, with a stud field at the turn
        pass
    path = [(x, -.352) for x in np.arange(-.86, .60 - .04, .040)] + [(DOORS[0], y) for y in (-.300, -.260, -.220)] + [(DOORS[1], y) for y in (-.300, -.260, -.220)]; base = box((.0385, .0385, .0025), (0, 0, 0), ye, r=.001, seg=1)
    for x, y in path:
        turn = y > -.31 ; I.append((base, TRS((x, y, z - .0005)))); I += [(bar, TRS((x + (0 if not turn else (k - 1) * .0115), y + (0 if turn else (k - 1) * .0115), z + .001), (0, 0, math.pi / 2 if turn else 0))) for k in range(3)]
    O.append(merge(I, 'tactile')); [retire(x) for x in (dot, bar, base)]
    # queueing marks: red wings to the sides, green arrow in the middle
    rd = mat('floor-red', 'red', rough=.5, ao=0); gr = mat('floor-green', '#3E9B6B', rough=.5, ao=0)
    for c in DOORS:
        ar = prism([(-.010, -.045), (.010, -.045), (.010, .005), (.024, .005), (0, .036), (-.024, .005), (-.010, .005)][::1], .0012, gr, (c + .045, -.262, z), r=0); ar.rotation_euler = (0, 0, math.pi); O.append(ar)
        for s in (-1, 1): O.append(prism([(c + s * x, y) for x, y in ((.150, -.205), (.165, -.205), (.250, -.290), (.250, -.310), (.235, -.310), (.150, -.225))][::s], .0012, rd, (0, 0, z), r=0)); O.append(prism([(c + s * x, y) for x, y in ((.118, -.205), (.133, -.205), (.133, -.330), (.118, -.330))][::s], .0012, rd, (0, 0, z), r=0))
    # trackbed: ballast-free slab, sleepers, rails, third rail with a cover
    O.append(box((W, .62, .022), (0, .385, .034), clay('slate', bump=.2), r=.004)); I = []; sl = box((.040, .34, .016), (0, 0, 0), clay('concrete'), r=.004, seg=2); I = [(sl, TRS((-W / 2 + .05 + i * .0862, YC, .052))) for i in range(30)]; O.append(merge(I, 'sleepers')); retire(sl)
    for s in (-1, 1): O.append(box((W, .013, .020), (0, YC + s * .118, .066), steel('#A9AFB0', .22), r=.004)); O.append(box((W, .030, .004), (0, YC + s * .118, .065), steel('#8A8F92', .4), r=.001, seg=1))
    O.append(box((W, .026, .020), (0, .615, .085), ye, r=.006)); O += [cyl(.006, .035, (x, .615, .054), con, r=.001, seg=16) for x in np.linspace(-1.2, 1.2, 9)]
    return [join(O, 'platform')]
def shell():
    """quarter vault behind the train: pale lined inside, ribbed concrete outside, terracotta where it is cut"""
    O = []; a = [k / 28 * math.pi / 2 for k in range(29)]; ry, rz = .40, .45; yo, zs = .665, .53
    inn = [(yo - .0, .034), (yo, .25)] + [(yo - ry + ry * math.cos(t) , zs + rz * math.sin(t) * .93) for t in a]; inn = [(p.x, p.y) for p in spline([(y, z, 0) for y, z in inn], 60)]; out = []
    for i, (y, z) in enumerate(inn): p, n = inn[max(0, i - 1)], inn[min(len(inn) - 1, i + 1)]; d = Vector((n[0] - p[0], n[1] - p[1])).normalized(); out.append((y + d.y * .036, z - d.x * .036))
    def sheet(P_, Q, m, x0, x1, name, **k): return loft([[(x, y, z) for y, z in P_ + Q[::-1]] for x in np.linspace(x0, x1, 3)], m, name=name, uv=True, **k)
    mid = [((a_[0] * 2 + b[0]) / 3, (a_[1] * 2 + b[1]) / 3) for a_, b in zip(inn, out)]; cut = section(); lin_ = mat('lining', '#EDE7DA', rough=.35, coat=.35, ao=.45, ao_dist=.12); con = clay('concrete')
    O.append(rounded(sheet(inn, mid, lin_, -1.300, 1.300, 'lining'), .003, 2, 50)); O.append(rounded(sheet(mid, out, con, -1.300, 1.300, 'vault'), .004, 3, 50))
    for s in (-1, 1): O.append(rounded(loft([[(x, y, z) for y, z in inn + out[::-1]] for x in (s * 1.294, s * 1.303)], cut, name='cut'), .002, 2, 50))
    e0, e1 = inn[-1], out[-1]; O.append(box((2.606, abs(e1[1] - e0[1]) and .010, .042), (0, e0[0] - .002, min(e0[1], e1[1]) - .003), cut, r=.004)); rib = [(y + (y2 - y) * 1.0, z + (z2 - z) * 1.0) for (y, z), (y2, z2) in zip(out, out)]
    rb = []
    for i, (y, z) in enumerate(out): p, n = out[max(0, i - 1)], out[min(len(out) - 1, i + 1)]; d = Vector((n[0] - p[0], n[1] - p[1])).normalized(); rb.append((y + d.y * .018, z - d.x * .018))
    for x in np.linspace(-1.27, 1.27, 9): O.append(rounded(loft([[(x_, y, z) for y, z in out + rb[::-1]] for x_ in (x - .020, x + .020)], con, name='rib'), .004, 3, 50))
    # inside: panel joints, cable tray, light strips, wall lamps
    for x in np.linspace(-1.083, 1.083, 6): O.append(tube([(x, y - .0008, z) for y, z in inn], .0020, mat('lining-joint', '#CBC3B2', rough=.6), seg=6, smooth_path=False))
    for z in (.300, .322, .344): O.append(tube([(-1.29, .650, z), (1.29, .650, z)], .007, mat('cable', '#3C4048', rough=.5), seg=10, smooth_path=False))
    O += [box((.012, .035, .075), (x, .648, .282), steel('#BFC4C4', .32), r=.003, seg=2) for x in np.linspace(-1.2, 1.2, 13)]
    y, z = inn[46]; d = Vector((inn[47][0] - inn[45][0], inn[47][1] - inn[45][1])).normalized(); ang = math.atan2(d.y, d.x)
    for x in np.linspace(-1.083, 1.083, 6) + 0.: O.append(box((.36, .030, .010), (x, y - .006, z - .010), lamp('#FFF4DE', glow_k=5, night_glow=9), r=.004, rot=(math.pi + math.atan2(d.y, d.x), 0, 0), name='striplight'))
    # back of the shell: vent grilles between the ribs and a conduit run
    st = steel('#BFC4C4', .32); dg = mat('grille', '#6E6F70', rough=.6)
    for i in (0, 2, 5, 7):
        x = -1.27 + (i + .5) * 2.54 / 8; O.append(box((.200, .012, .130), (x, yo + .038, .230), con, r=.005, seg=3)); O.append(box((.172, .012, .102), (x, yo + .0405, .244), dg, r=.003, seg=2)); O += [box((.168, .010, .006), (x, yo + .044, .254 + k * .0155), con, r=.002, seg=2, rot=(.5, 0, 0)) for k in range(6)]
    pt = lambda u, lift: (lambda i, d: (out[i][0] + d.y * lift, out[i][1] - d.x * lift))(int(u * (len(out) - 1)), Vector((out[min(len(out) - 1, int(u * (len(out) - 1)) + 1)][0] - out[max(0, int(u * (len(out) - 1)) - 1)][0], out[min(len(out) - 1, int(u * (len(out) - 1)) + 1)][1] - out[max(0, int(u * (len(out) - 1)) - 1)][1])).normalized()); jn = mat('vault-joint', '#A79F91', rough=.8)
    for u in (.36, .62, .84): O.append(tube([(-1.27, *pt(u, .0005)), (1.27, *pt(u, .0005))], .0026, jn, seg=6, smooth_path=False))      # segment joints
    for x in np.linspace(-1.27, 1.27, 9):
        for u in (.30, .42, .56, .68, .79, .90): p = pt(u, .0185); O.append(at(blob(1, st, rough=0, sub=2, squash=(.0058, .0058, .0058)), (x, *p)))
    xd = -1.27 + 3.5 * 2.54 / 8; O.append(box((.150, .012, .290), (xd, yo + .038, .150), con, r=.005, seg=3)); O.append(box((.126, .010, .266), (xd, yo + .0445, .160), mat('hatch', '#7F9391', rough=.45, coat=.3), r=.004, seg=3)); O.append(box((.010, .010, .030), (xd + .046, yo + .052, .285), st, r=.003, seg=2)); O += [box((.012, .008, .024), (xd - .060, yo + .050, z), st, r=.002, seg=2) for z in (.20, .36)]; O += [box((.080, .008, .004), (xd, yo + .0495, .360 + k * .011), jn, r=.001, seg=1) for k in range(4)]
    for z in (.420, .432, .444): O.append(tube([(x, yo + .040 + (.020 if abs((x + 1.27) / .3175 - round((x + 1.27) / .3175)) < .08 else .004), z - .004 * math.sin(math.pi * ((x + 1.27) / .3175 % 1))) for x in np.linspace(-1.285, 1.285, 74)], .0042, mat('cable', '#3C4048', rough=.5), seg=8))
    for z in (.105, .135): O.append(tube([(-1.29, yo + .058, z), (1.29, yo + .058, z)], .009, paint('teal') if z > .12 else st, seg=16, smooth_path=False))
    O += [box((.030, .034, .062), (x, yo + .050, .090), con, r=.005, seg=2) for x in np.linspace(-1.27, 1.27, 9)]
    return [join(O, 'tunnel')]
def bench(n=4):
    O = []; st = steel('#C9CECD', .24); w = .095; dk = mat('bench-dark', '#3B4048', rough=.45, coat=.3)
    for i in range(n):
        x = (i - (n - 1) / 2) * (w + .006); pr = [(-.050, .078), (-.047, .086), (-.040, .088), (0, .084), (.030, .084), (.040, .092), (.050, .125), (.060, .165), (.066, .168)]; o = loft([[(x + u, y, z) for u in np.linspace(-w / 2, w / 2, 5)] for y, z in pr], st, closed=False, name='benchseat', sm=70); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .0045; subsurf(o, 2); O.append(o)
        for a in range(7):
            for b in range(4): O.append(cyl(.0028, .0012, (x - .036 + a * .012, -.032 + b * .0145, .0862 - .0002 * b), dk, r=.0003, seg=10))
    L = n * (w + .006); O.append(tube([(-L / 2, .0, .066), (L / 2, .0, .066)], .009, dk, seg=16, smooth_path=False))
    for s in (-1, 1): x = s * (L / 2 - .07); O.append(cyl(.010, .062, (x, 0, .004), dk, r=.002, seg=24)); O.append(box((.030, .100, .008), (x, 0, 0), dk, r=.003))
    for x in [(i - n / 2) * (w + .006) for i in range(n + 1)]: O.append(tube([(x, -.040, .085), (x, -.040, .118), (x, .010, .124), (x, .046, .120)], .0042, st, seg=10))
    return join(O, 'bench')
def gates(lanes=2):
    """fare gates; people walk along +x between the cabinets"""
    O = []; st = steel('#C9CECD', .28); wh = mat('gate-white', '#F1EEE6', rough=.3, coat=.5, ao=.4, ao_dist=.05); dk = mat('gate-dark', '#2B2F3A', rough=.25, coat=.6); red = pane('flap', (.95, .25, .20), base=.05, k=.6, body=.45, body_color='red'); pitch = .150; L, H = .300, .172
    for i in range(lanes + 1):
        y = (i - lanes / 2) * pitch; b = prism(rrect(L, .046, .022, 8), H - .012, wh, (0, y, 0), r=.004, seg=3); O.append(b); O.append(prism(rrect(L + .006, .052, .025, 8), .012, st, (0, y, H - .014), r=.005, seg=3)); O.append(prism(rrect(L + .004, .050, .024, 8), .014, dk, (0, y, 0), r=.003, seg=2)); O.append(prism(rrect(L - .10, .0475, .010, 4), .070, dk, (0, y, .052), r=.003, seg=2))
        for sx, on in ((-1, lamp('#4FD39A', glow_k=1.4)), (1, lamp('#FF6A4A', glow_k=1.2))): c = cyl(.0115, .003, (sx * (L / 2 + .0005), y, .125), on, r=.001, seg=32); c.rotation_euler = (0, sx * math.pi / 2, 0); O.append(c)
        r_ = box((.052, .036, .008), (-L / 2 + .055, y, H - .003), dk, r=.004, rot=(0, -.16, 0)); O.append(r_); O.append(box((.034, .026, .002), (-L / 2 + .055, y, H + .0052), lamp('#7FD8E8', glow_k=1.2), r=.001, seg=1, rot=(0, -.16, 0))); O.append(box((.040, .030, .003), (L / 2 - .06, y, H - .002), lamp('#FFE2B0', glow_k=.8), r=.001, seg=1))
        for s in (-1, 1):
            if abs(y + s * pitch / 2) > lanes * pitch / 2: continue
            fl = [(0, 0)] + [(.056 * math.cos(t), .100 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 12)]; f = prism(fl, .006, red, r=0); f.rotation_euler = (math.pi / 2, 0, math.pi / 2 if s > 0 else -math.pi / 2); f.location = (0 if s > 0 else .006, y + s * .020, .054); O.append(f)
    return join(O, 'faregates')
def lightbox():
    """hanging direction sign, blank: glowing face in a dark case, hung from two arms off the vault"""
    O = []; dk = mat('case', '#262B33', rough=.3, coat=.6); st = steel('#DCE0DF', .3); w, h, y, z = .66, .098, -.115, .832
    O.append(box((w, .036, h), (.12, y, z), dk, r=.008, seg=4)); O.append(box((w - .018, .040, h - .018), (.12, y, z + .009), lamp('#FFF3DA', glow_k=1.15, night_glow=4), r=.004, seg=3)); 
    for s in (-1, 1): O.append(box((.070, .0424, h - .018), (.12 - .27, y, z + .009), lamp('#E4574A', glow_k=.55, night_glow=3), r=.004, seg=2)) if s < 0 else None
    for x in (-.10, .34): O.append(cyl(.0055, .040, (x, y, z + h - .002), st, r=.001, seg=20)); O.append(box((.022, .420, .016), (x, .075, z + h + .034), dk, r=.005, seg=3)); O.append(cyl(.011, .006, (x, y, z + h - .001), st, r=.002, seg=24))
    return join([o for o in O if o], 'lightbox')
def extras():
    O = []; st = steel('#DCE0DF', .3); gl = pane('psd-glass', (.965, .985, .98), base=.045, k=.75)
    for x, y, r_ in ((-1.262, -.42, 0),): O.append(box((.010, .50, .11), (x, y, P + .03), gl, r=0)); O += [cyl(.007, .15, (x, y + d, P), st, r=.002, seg=20) for d in (-.25, 0, .25)]; O.append(tube([(x, y - .25, P + .15), (x, y + .25, P + .15)], .007, st, seg=12, smooth_path=False))
    # bin with two mouths, extinguisher post, emergency button
    b = lathe([(0, 0), (.036, 0), (.040, .004), (.040, .118), (.036, .124), (0, .128)], st, 64); O.append(at(b, (.40, -.56, P))); O.append(at(lathe([(.0402, .092), (.0415, .093), (.0415, .102), (.0402, .103)], paint('teal'), 64), (.40, -.56, P))); O.append(at(blob(1, mat('bin-mouth', '#22252B', rough=.8), rough=0, sub=3, squash=(.018, .008, .010)), (.40, -.5985, P + .078)))
    O.append(box((.058, .040, .17), (1.245, -.02, P), mat('box-red', 'red', rough=.3, coat=.6), r=.008, seg=4)); O.append(box((.044, .004, .085), (1.245, -.041, P + .065), glass('window', night_glow=.4), r=.003, seg=2)); O.append(cyl(.010, .070, (1.245, -.0385, P + .070), paint('red'), r=.004, seg=24)); c = cyl(.011, .006, (1.245, -.040, P + .036), paint('butter'), r=.002, seg=28); c.rotation_euler = (math.pi / 2, 0, 0); O.append(c)
    return join(O, 'platform-extras')
def open_doors(k, objs=None):
    """k = 0 closed ... 1 open; moves the train doors and the platform screen doors together along x"""
    for o in objs or bpy.data.objects:
        if o.name.startswith('door-'): o.location.x = o['x0'] + k * (-1 if 'L' in o.name.split('.')[0][-1] else 1) * (DW - .012)
def build(opened=0.):
    T = train(); S = screens(); O = platform() + shell() + T + S; b = at(bench(), (.86, -.52, P), (0, 0, 0)); g = at(gates(), (-1.02, -.40, P)); O += [b, g, lightbox(), extras()]
    if opened: open_doors(opened, O)
    return O

# ---------- the sign
DURIAN = [(-0.003, 0.547), (-0.016, 0.521), (-0.030, 0.512), (-0.046, 0.520), (-0.079, 0.560), (-0.085, 0.563), (-0.092, 0.561), (-0.098, 0.554), (-0.133, 0.477), (-0.144, 0.467), (-0.162, 0.474), (-0.207, 0.511), (-0.218, 0.511), (-0.226, 0.492), (-0.239, 0.432), (-0.256, 0.404), (-0.267, 0.396), (-0.412, 0.338), (-0.423, 0.324), (-0.419, 0.284), (-0.428, 0.271), (-0.454, 0.266), (-0.495, 0.267), (-0.506, 0.264), (-0.509, 0.254), (-0.474, 0.198), (-0.471, 0.188), (-0.473, 0.180), (-0.489, 0.168), (-0.570, 0.142), (-0.573, 0.136), (-0.571, 0.129), (-0.540, 0.093), (-0.535, 0.084), (-0.536, 0.077), (-0.549, 0.066), (-0.619, 0.047), (-0.625, 0.041), (-0.623, 0.035), (-0.611, 0.025), (-0.562, -0.008), (-0.555, -0.020), (-0.558, -0.027), (-0.567, -0.035), (-0.620, -0.063), (-0.626, -0.072), (-0.612, -0.082), (-0.565, -0.097), (-0.555, -0.105), (-0.554, -0.113), (-0.559, -0.123), (-0.620, -0.169), (-0.625, -0.178), (-0.620, -0.183), (-0.601, -0.190), (-0.555, -0.201), (-0.546, -0.211), (-0.548, -0.224), (-0.589, -0.274), (-0.590, -0.280), (-0.578, -0.284), (-0.531, -0.277), (-0.515, -0.284), (-0.514, -0.297), (-0.546, -0.363), (-0.542, -0.369), (-0.537, -0.369), (-0.487, -0.360), (-0.469, -0.368), (-0.468, -0.380), (-0.486, -0.427), (-0.485, -0.441), (-0.477, -0.443), (-0.420, -0.425), (-0.396, -0.423), (-0.388, -0.435), (-0.393, -0.493), (-0.391, -0.503), (-0.381, -0.504), (-0.339, -0.481), (-0.316, -0.476), (-0.306, -0.487), (-0.302, -0.523), (-0.295, -0.532), (-0.285, -0.528), (-0.246, -0.490), (-0.228, -0.483), (-0.217, -0.493), (-0.199, -0.542), (-0.193, -0.547), (-0.181, -0.541), (-0.146, -0.497), (-0.136, -0.493), (-0.124, -0.503), (-0.095, -0.547), (-0.087, -0.550), (-0.078, -0.544), (-0.063, -0.516), (-0.040, -0.487), (-0.025, -0.477), (-0.011, -0.487), (0.015, -0.524), (0.028, -0.528), (0.035, -0.520), (0.061, -0.453), (0.074, -0.440), (0.089, -0.443), (0.136, -0.474), (0.147, -0.475), (0.152, -0.466), (0.161, -0.398), (0.167, -0.388), (0.173, -0.384), (0.189, -0.385), (0.246, -0.410), (0.259, -0.412), (0.267, -0.407), (0.272, -0.385), (0.264, -0.360), (0.266, -0.352), (0.279, -0.342), (0.372, -0.221), (0.389, -0.220), (0.412, -0.214), (0.426, -0.204), (0.426, -0.194), (0.414, -0.162), (0.418, -0.147), (0.433, -0.136), (0.487, -0.116), (0.494, -0.108), (0.489, -0.092), (0.469, -0.069), (0.465, -0.051), (0.471, -0.043), (0.518, -0.009), (0.523, 0.004), (0.518, 0.013), (0.489, 0.033), (0.486, 0.045), (0.495, 0.056), (0.546, 0.086), (0.553, 0.095), (0.551, 0.102), (0.542, 0.108), (0.493, 0.121), (0.483, 0.129), (0.480, 0.136), (0.493, 0.154), (0.552, 0.201), (0.552, 0.214), (0.529, 0.233), (0.527, 0.245), (0.539, 0.253), (0.651, 0.287), (0.661, 0.297), (0.666, 0.313), (0.667, 0.342), (0.659, 0.365), (0.643, 0.388), (0.617, 0.403), (0.601, 0.406), (0.585, 0.403), (0.559, 0.394), (0.534, 0.381), (0.507, 0.372), (0.495, 0.376), (0.480, 0.393), (0.469, 0.398), (0.407, 0.386), (0.394, 0.390), (0.389, 0.398), (0.388, 0.407), (0.399, 0.450), (0.397, 0.456), (0.388, 0.461), (0.354, 0.449), (0.336, 0.450), (0.325, 0.464), (0.329, 0.502), (0.326, 0.511), (0.315, 0.514), (0.279, 0.497), (0.269, 0.500), (0.260, 0.516), (0.256, 0.552), (0.251, 0.562), (0.243, 0.563), (0.233, 0.559), (0.185, 0.517), (0.168, 0.512), (0.156, 0.521), (0.140, 0.560), (0.131, 0.571), (0.120, 0.569), (0.079, 0.530), (0.063, 0.525), (0.050, 0.537), (0.031, 0.581), (0.022, 0.584)]      # traced from assets/cut/sign_nodurian.png, 1 = outer radius of the red ring
def prohibition(ro, ri, w, m, z0=.042, h=.0305, rf=.017, rb=.0125, tilt=-math.pi / 4):
    """ring and slash as one body. The two openings are circle segments with rounded corners; every outline is repeated at growing distances from the edge, so the enamel rolls over evenly everywhere, also where slash and ring meet"""
    ca, sa = math.cos(tilt), math.sin(tilt); half_w = (ro - ri) / 2; D_ = [0, .0004, .0015, .0032, .0056, .0088, rb, .0165, .0205, .0245, .0280, .0302]
    def height(d): k = max(0, 1 - d / rb); return z0 + (h - .0022) * math.sqrt(max(0, 1 - k * k)) + .0022 * math.sin(math.pi / 2 * min(1, max(0, d - rb * .4) / (half_w - rb * .4)))
    def hole(d, sg):      # opening grown by d: chord, corner, arc, corner
        vc = w + rf; R_ = ri - rf; uc = math.sqrt(R_ * R_ - vc * vc); th = math.atan2(vc, uc); r = rf + d; P = [(u, w - d) for u in np.linspace(-uc, uc, 60)] + [(uc + r * math.cos(t), vc + r * math.sin(t)) for t in np.linspace(-math.pi / 2, th, 17)[1:]] + [((ri + d) * math.cos(t), (ri + d) * math.sin(t)) for t in np.linspace(th, math.pi - th, 110)[1:]] + [(-uc + r * math.cos(t), vc + r * math.sin(t)) for t in np.linspace(math.pi - th, 1.5 * math.pi, 17)[1:-1]]
        return [((u * ca - v * sa) * 1, (u * sa + v * ca) * 1) if sg > 0 else (-(u * ca - v * sa), -(u * sa + v * ca)) for u, v in P]
    outer = lambda d: [((ro - d) * math.cos(t), (ro - d) * math.sin(t)) for t in np.linspace(0, TAU, 241)[:-1]]
    V, F, last = [], [], []
    for loop in (outer, lambda d: hole(d, 1), lambda d: hole(d, -1)):
        n = len(loop(0)); b = len(V); V += [(x, y, z0 - .004) for x, y in loop(0)]
        for d in D_: V += [(x, y, height(d)) for x, y in loop(d)]
        F += [(b + i * n + k, b + i * n + (k + 1) % n, b + (i + 1) * n + (k + 1) % n, b + (i + 1) * n + k) for i in range(len(D_)) for k in range(n)]; last.append([b + len(D_) * n + k for k in range(n)])
    from mathutils.geometry import delaunay_2d_cdt
    ix = [i for l in last for i in l]; ed = []; o_ = 0
    for l in last: ed += [(o_ + k, o_ + (k + 1) % len(l)) for k in range(len(l))]; o_ += len(l)
    pv, _, pf, ov, _, _ = delaunay_2d_cdt([Vector(V[i][:2]) for i in ix], ed, [], 0, 1e-7); mp = {k: ix[v[0]] for k, v in enumerate(ov) if v}
    for f in pf:      # keep only the strip between the outlines
        c = sum((pv[k] for k in f), Vector((0, 0))) / 3; v = abs(-c.x * sa + c.y * ca); r = c.length
        if all(k in mp for k in f) and ((r > ri + D_[-1] - .0006 and r < ro) or v < w - D_[-1] + .0006 or (r > ri - rf and v < w + rf and not in_opening(c, ri, w, rf, D_[-1], ca, sa))): F.append(tuple(mp[k] for k in f))
    return mesh('prohibition', V, F, m, 62)
def in_opening(c, ri, w, rf, d, ca, sa):
    u, v = abs(c.x * ca + c.y * sa), abs(-c.x * sa + c.y * ca); vc = w + rf; R_ = ri - rf; uc = math.sqrt(R_ * R_ - vc * vc)
    if u > uc and v < vc: return math.hypot(u - uc, v - vc) < rf + d - 1e-4
    if v < vc: return v > w - d + 1e-4
    a = math.atan2(v, u); return math.hypot(u - uc, v - vc) < rf + d - 1e-4 if a < math.atan2(vc, uc) and u > uc else math.hypot(u, v) < ri + d - 1e-4
def durian_outline():
    """the traced silhouette with a true round stem head, then smoothed by corner cutting, so thorns and valleys keep a small radius"""
    P = [Vector(p) for p in DURIAN]; a = min(range(len(P)), key=lambda i: (P[i] - Vector((.651, .287))).length); b = min(range(len(P)), key=lambda i: (P[i] - Vector((.585, .403))).length); c = Vector((.602, .343)); r = .0655
    P = P[:a] + [c + r * Vector((math.cos(t), math.sin(t))) for t in np.linspace(math.radians(-73), math.radians(111), 34)] + P[b + 1:]
    for _ in range(3): P = [q for i in range(len(P)) for q in (P[i] * .82 + P[(i + 1) % len(P)] * .18, P[i] * .18 + P[(i + 1) % len(P)] * .82)]
    out = [P[0]]      # drop points that are closer than the eye can see
    for p in P[1:]:
        if (p - out[-1]).length > .0032: out.append(p)
    return [tuple(p) for p in out]
def silhouette(P, m, z0=.050, top=.0610, r=.0050, crown=.0052):
    """a poured black shape: rounded all along the edge (radius r) and slightly domed in the middle"""
    from mathutils.geometry import delaunay_2d_cdt; from mathutils.kdtree import KDTree
    A = np.array(P); n = len(A); area = np.sum(A[:, 0] * np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1) * A[:, 1]); A = A if area > 0 else A[::-1]; B = np.roll(A, -1, 0); t = np.roll(A, -1, 0) - np.roll(A, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); N = np.stack([-t[:, 1], t[:, 0]], 1)      # inward
    def ray(p, d):      # distance across the shape, straight in
        e = B - A; w = A - p; den = d[0] * e[:, 1] - d[1] * e[:, 0]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); s_ = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / den; u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / den; ok = (u >= -1e-6) & (u <= 1 + 1e-6) & (s_ > 1e-4); return s_[ok].min() if ok.any() else .02
    L = np.array([ray(A[i], N[i]) for i in range(n)]); L = np.minimum(np.minimum(L, np.roll(L, 1)), np.roll(L, -1)); reach = np.minimum(L * .40, r * 1.25)
    e = B - A; ee = (e * e).sum(1)
    def dist(Q): o = []; [o.append(np.sqrt((((A + e * np.clip(((q - A) * e).sum(1) / ee, 0, 1)[:, None]) - q) ** 2).sum(1).min())) for q in Q]; return np.array(o)
    H = lambda d: z0 + (top - z0) * .25 + (top - z0) * .75 * np.sqrt(np.clip(1 - np.clip(1 - d / r, 0, 1) ** 2, 0, 1)) + crown * (1 - np.exp(-np.maximum(0, d - r * .5) / .055)); V = [(x, y, z0) for x, y in A]; F = []; K = [0, .03, .11, .24, .42, .66, 1.]
    for k in K: Q = A + N * (reach * k)[:, None]; h = H(dist(Q) if k else np.zeros(n)); V += [(x, y, z) for (x, y), z in zip(Q, h)]
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(K)) for k in range(n)]; rim = A + N * reach[:, None]; g = .0068; X, Y = np.meshgrid(np.arange(A[:, 0].min(), A[:, 0].max(), g), np.arange(A[:, 1].min(), A[:, 1].max(), g * .866)); X[1::2] += g / 2; G = np.stack([X.ravel(), Y.ravel()], 1)
    x, y = G[:, 0:1], G[:, 1:2]; cr = ((A[:, 1] > y) != (B[:, 1] > y)) & (x < (B[:, 0] - A[:, 0]) * (y - A[:, 1]) / np.where(B[:, 1] == A[:, 1], 1e-12, B[:, 1] - A[:, 1]) + A[:, 0]); G = G[cr.sum(1) % 2 == 1]; dg_ = dist(G); kd = KDTree(n); [kd.insert((*p, 0), i) for i, p in enumerate(rim)]; kd.balance(); keep = np.array([d > r * 1.25 and kd.find((*p, 0))[2] > g * .55 for p, d in zip(G, dg_)]); G, dg_ = G[keep], dg_[keep]
    pts = [Vector(p) for p in rim] + [Vector(p) for p in G]; b = len(V) - n; V += [(x, y, z) for (x, y), z in zip(G, H(dg_))]; pv, _, pf, ov, _, _ = delaunay_2d_cdt(pts, [(k, (k + 1) % n) for k in range(n)], [], 1, 1e-8); F += [tuple(b + ov[k][0] for k in f) for f in pf if all(ov[k] for k in f)]
    return mesh('durian', V, F, m, 70)
def sign(d=1.0, name='sign-enamel'):
    """Enamel sign, diameter d, facing -y, standing on its lowest point (origin there). One mesh"""
    R = d / 2; k = R / .5; O = []; wh = mat('enamel-white', '#F8F5EC', rough=.14, coat=1, coat_rough=.03, sss=.12, ao=.45, ao_dist=.05, bump=.035, bump_scale=14); red = mat('enamel-red', '#C61F26', rough=.13, coat=1, coat_rough=.03, sss=.08, ao=.4, ao_dist=.05, bump=.035, bump_scale=14); blk = mat('enamel-black', '#08080A', rough=.16, coat=.55, coat_rough=.04, spec=.25, ao=0, bump=.03, bump_scale=14); st = steel('#D4D8D7', .20); dk = steel('#8F9596', .36)
    O.append(lathe([(0, .006), (.455, .006), (.476, .010), (.480, .020), (.480, .036), (.474, .044), (.460, .0475), (.40, .0500), (.25, .0520), (.10, .0528), (0, .053)], wh, 192, name='plate', sm=50))
    O.append(lathe([(.462, .000), (.486, .000), (.496, .004), (.500, .012), (.5, .042), (.4965, .052), (.489, .0575), (.480, .0575), (.4735, .053), (.4710, .046), (.4710, .040), (.476, .036), (.476, .008), (.462, .006)], st, 192, name='rim', sm=50))
    ro, ri = .428, .366; O.append(prohibition(ro, ri, .0325, red)); O.append(silhouette([(x * ro + .010, y * ro - .004) for x, y in durian_outline()], blk))
    for i in range(4):      # dome-head screws with a cross recess on polished washers
        a = i * math.pi / 2; c = Vector((.4485 * math.cos(a), .4485 * math.sin(a), .0475)); O.append(at(lathe([(0, 0), (.0185, 0), (.0192, .0012), (.0186, .0024), (0, .0026)], dk, 48, name='washer'), c)); O.append(at(lathe([(0, .002), (.0135, .002), (.0140, .0032), (.0125, .0066), (.0085, .0090), (.004, .0099), (0, .010)], st, 48, name='screw'), c)); O += [box((.0150, .0030, .003), c + Vector((0, 0, .0080)), mat('slot', '#33373B', rough=.6), r=.0008, seg=2, rot=(0, 0, a * 1.7 + .5 + e)) for e in (0, math.pi / 2)]
    # back: folded steel tray, two rails and a hanging lug, so it also holds up when it spins
    O.append(lathe([(0, -.002), (.440, -.002), (.446, .0), (.446, .008), (0, .008)], dk, 128, name='back')); O += [box((.62, .050, .018), (0, y, -.020), st, r=.005, seg=3) for y in (-.16, .16)]; O += [cyl(.012, .010, (x, y, -.028), dk, r=.003, seg=6) for x in (-.24, 0, .24) for y in (-.16, .16)]
    o = join(O, name); M = Matrix.Translation((0, 0, R)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Scale(k, 4); o.data.transform(M); return [o]
REVIEW = dict(views=((-20, 15), (30, 20), (165, 22), (0, 58)), close=[(-14, 9, .40, (.46, .20, .42)), (-52, 12, .42, (.12, .45, .45)), (24, 16, .36, (.80, .20, .40)), (6, 30, .34, (.30, .16, .32)), (48, 14, .32, (.92, .55, .45))])
