"""Boats of the river and the harbour. Origin = middle of the WATERLINE (z = 0 is the water surface, the hull goes below it); every boat points toward +x.
Bumboat (refs/web/bumboat/01, 06): 1 low wide hull whose sheer climbs to an overhanging bow  2 dark green (or red) hull, red strake, black rub rail
 3 white-lined coloured cheek at the bow with a round painted eye and a white brow  4 dark red timber deckhouse, slatted vents, a red lantern in every bay, pale cambered roof
 5 black tyres hung along the side and a big one on the stem, orange lifebuoy, balustrades fore and aft
Container ship (refs/web/port/03, 05): 1 bulbous bow and flared, raised forecastle  2 blue hull, red bottom, thin white draught line  3 corrugated boxes stacked tight in bays with lashing bridges between
 4 white bridge block aft with full-width wings, orange lifeboats  5 funnel with a colour band, foremast, winches, anchor in its pocket
Tug: thick rubber bow, tall round wheelhouse with leaning windows, twin funnels, towing winch. Sloop: fin keel, cambered main and jib, teak cockpit."""
from south_parts import *

# ---------- hull lofting
def spow(v, e): return math.copysign(abs(v) ** e, v)
class Hull:
    """a hull from curves: half beam at deck hb(t), sheer zs(t), keel line zk(t), section fullness n(t) (1.2 = sharp V, 5 = boxy with a round bilge), stem rake. t = 0 stern .. 1 bow; q = 0 keel .. 1 gunwale"""
    def __init__(s, L, hb, zs, zk, n, rake=lambda t, q: 0., N=72, K=22): s.L, s.hb, s.zs, s.zk, s.n, s.rake, s.N, s.K = L, hb, zs, zk, n, rake, N, K
    def p(s, t, q, side=1, out=0.):
        a = q * math.pi / 2; n = s.n(t); y = s.hb(t) * math.sin(a) ** (2 / n) if q else 0.; zs, zk = s.zs(t), s.zk(t); z = zs - (zs - zk) * max(0, math.cos(a)) ** (2 / n); x = (t - .5) * s.L + s.rake(t, max(0., (z - zk) / max(1e-6, zs - zk))); v = Vector((x, side * y, z))
        if out:
            e = .004; t1 = min(1, t + e); t0 = max(0, t - e); q1 = min(1, q + e); q0 = max(0.0, q - e); d = (s.p(t1, q, side) - s.p(t0, q, side)).cross(s.p(t, q1, side) - s.p(t, q0, side)); v += d.normalized() * out * -side if d.length > 1e-12 else Vector()
        return v
    def zq(s, t, z):
        """girth position whose height is z"""
        zs, zk, n = s.zs(t), s.zk(t), s.n(t); k = max(0., min(1., (zs - z) / (zs - zk))); return math.acos(k ** (n / 2)) / (math.pi / 2)
    def shell(s, m, name='hull', deck=None, deck_m=None, deck_drop=.0, thick=0.):
        """whole hull as one skin, stern closed; deck = q of the deck line inside the bulwark"""
        R = []
        for i in range(s.N + 1):
            t = i / s.N; h = [s.p(t, k / s.K, 1) for k in range(s.K + 1)]; R.append([Vector((v.x, -v.y, v.z)) for v in reversed(h[1:])] + h)
        o = loft(R, m, False, False, name, 60); n = len(R[0]); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.faces.new([bm.verts[k] for k in range(n)]); bm.faces.new([bm.verts[len(R) * n - 1 - k] for k in range(n)]); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); smooth(o, 50); return o
    def deck(s, m, dz=0., inset=.0, crown=.006, t0=0., t1=1., name='deck'):
        """cambered deck dz below the sheer"""
        R = []
        for i in range(61):
            t = lerp(t0, t1, i / 60); z = s.zs(t) - dz; q = s.zq(t, z); e = s.p(t, q); w = max(1e-4, e.y - inset); R.append([(e.x, w * (2 * k / 12 - 1), z + crown * (1 - (2 * k / 12 - 1) ** 2)) for k in range(13)])
        return loft(R, m, False, False, name)
    def line(s, f, t0=0., t1=1., side=1, n=70, out=0.): return [s.p(lerp(t0, t1, i / n), f(lerp(t0, t1, i / n)), side, out) for i in range(n + 1)]
    def around(s, f, t0=0., out=0., n=70, t1=1.): a = s.line(f, t0, t1, 1, n, out); b = s.line(f, t0, t1, -1, n, out); return a + b[::-1][1 if (a[-1] - b[-1]).length < 1e-4 else 0:]
    def decal(s, t0, t1, q0, q1, m, out, thick=.003, side=1, ns=24, nq=10, name='decal'):
        """raised paint patch lying on the hull; q0/q1/t0/t1 may be functions: t at (u, w)"""
        f = lambda v: v if callable(v) else (lambda *_: v); T0, T1, Q0, Q1 = map(f, (t0, t1, q0, q1)); G = lambda k: [[s.p(lerp(T0(w / nq), T1(w / nq), u / ns), lerp(Q0(u / ns), Q1(u / ns), w / nq), side, k) for u in range(ns + 1)] for w in range(nq + 1)]
        a, b = G(out), G(out + thick); return loft([p + q[::-1] for p, q in zip(a, b)], m, True, True, name, 50)
def twotone(name, c1, c2, z, line=None, lw=.004, **k):
    """hull paint that changes colour at height z (object space), with an optional thin stripe above"""
    m = paint(c1, **k); m = m.copy(); m.name = name; n, l = m.node_tree.nodes, m.node_tree.links; I = n['Principled BSDF'].inputs['Base Color']; src = I.links[0].from_socket; tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sp.inputs[0])
    def step(a, col, src, b=None):
        g = n.new('ShaderNodeMath'); g.operation = 'LESS_THAN'; g.inputs[1].default_value = a; l.new(sp.outputs[2], g.inputs[0]); x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; q = [i for i in x.inputs if i.enabled]; l.new(g.outputs[0], q[0]); l.new(src, q[1]); q[2].default_value = rgba(col); return [o for o in x.outputs if o.enabled][0]
    s = step(z + lw, line, src) if line else src; l.new(step(z, c2, s), I); return m
def tyre(r=.026, w=.014, m=None): return lathe([(r * .56, -w * .32), (r * .62, -w * .5), (r * .88, -w * .5), (r * .98, -w * .34), (r, 0), (r * .98, w * .34), (r * .88, w * .5), (r * .62, w * .5), (r * .56, w * .32)], m or rubber(), 48, name='tyre')
def hang_tyres(h, ts, qf, L, r=.026, w=.014, side=(1, -1), out=.010, top=.05, rail=.92):
    """tyres lying flat on the hull side, each on two short ropes"""
    rp = cloth('#C9B08A')
    for sd in side:
        for t in ts:
            q = qf(t); p = h.p(t, q, sd, out); nn = (h.p(t, q, sd, .1) - h.p(t, q, sd)).normalized(); o = tyre(r, w); o.rotation_euler = nn.to_track_quat('Z', 'Y').to_euler(); o.location = p; L.append(o)
            for d in (-.0035, .0035): a = h.p(t + d, min(1, rail), sd, .006); L.append(rod(p + Vector((0, 0, r * .72)) + nn * .004, a, .0022, rp, seg=8))
def lifebuoy(r=.026, m=None):
    o = lathe([(r + .30 * r * math.cos(a), .24 * r * math.sin(a)) for a in [i / 16 * TAU for i in range(16)]], paint('#E8743B', rough=.4), 48, name='buoy'); L = [o]; w = paint('white')
    for i in range(4): a = i / 4 * TAU + math.pi / 4; L.append(lathe([(r * 1.0 + .325 * r * math.cos(b), .265 * r * math.sin(b)) for b in [k / 14 * TAU for k in range(14)]], w, 48)); bm = bmesh.new(); bm.from_mesh(L[-1].data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if abs(((math.atan2(v.co.y, v.co.x) - a + math.pi) % TAU) - math.pi) > .24], context='VERTS'); bm.to_mesh(L[-1].data); bm.free()
    return L
def put(objs, loc, rot=(0, 0, 0), scale=1.):
    M = Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Scale(scale, 4); bpy.context.view_layer.update()
    for o in objs: o.matrix_world = M @ o.matrix_world
    return objs
def bollard(x, y, z, L, m, s=1.): L += [cyl(.0055 * s, .020 * s, (x, y, z), m, r=.0015, seg=24), rod((x - .010 * s, y, z + .014 * s), (x + .010 * s, y, z + .014 * s), .0032 * s, m, seg=14)]

# ---------- Singapore River bumboat, .92 long
def bumboat(color='green'):
    C = dict(green=('#1F4B3C', '#2E7F68', 'red', '#C8372D'), red=('#A93227', '#C8412F', '#2E7F68', '#24594A'))[color]; Lh = .92; L = []; W = .118
    def hb(t): return W * (.80 + .20 * ss(0, .22, t)) * (1 - max(0, (t - .62) / .38) ** 2.3 * .80)
    zs = lambda t: .062 + .012 * (1 - t) ** 3 + .076 * max(0, (t - .30) / .70) ** 2.1
    zk = lambda t: -.045 + .012 * (1 - ss(0, .2, t)) + .100 * max(0, (t - .72) / .28) ** 1.7
    H = Hull(Lh, hb, zs, zk, lambda t: lerp(3.6, 1.9, ss(.45, 1., t)), lambda t, q: .060 * ss(.72, 1, t) * q ** 1.2 - .020 * ss(.12, 0, t) * (1 - q), 84, 22)
    hull = paint(C[0], rough=.40, coat=.4); strake = paint(C[1], rough=.38, coat=.4); red = paint(C[2], rough=.38, coat=.4); wh = paint('white'); wood = timber('#7A3B28', rough=.5, var=.12); wood2 = timber('#5E2C20', rough=.5, var=.12); teak = timber('#B98B5A', var=.22); rb = rubber(); st = steel()
    L.append(H.shell(hull)); QF = lambda t: H.zq(t, zs(t) - .034)
    for sd in (1, -1):
        L.append(H.decal(.0, .985, lambda u: H.zq(.985 * u, zs(.985 * u) - .034), .985, strake, .0002, .0022, sd, 70, 4)); L.append(sweep(H.line(lambda t: H.zq(t, zs(t) - .0045), 0, .985, sd, 80, .002), rrect(.007, .009, .003), red, name='gunstripe'))
        L.append(sweep(H.line(QF, .0, .985, sd, 80, .002), rrect(.011, .010, .004), rb, name='rubrail'))
    L.append(sweep([H.p(0, q, s, .004) for s, q in [(1, QF(0) * k / 1) for k in (1,)]] + [H.p(0, QF(0), -1, .004)], rrect(.012, .010, .004), rb)) if False else None
    tr = H.line(lambda t: 1., 0, 1, 1, 2)[0]; L.append(box((.012, 2 * hb(0) + .014, .014), (tr.x - .004, 0, zs(0) - .040), rb, r=.005)); L.append(sweep(H.around(lambda t: 1., 0., .0), rrect(.013, .009, .003), red, name='gunwale')); L.append(box((.013, 2 * hb(0), .009), (tr.x + .004, 0, zs(0) - .0045), red, r=.003))
    # painted cheek: coloured panel, white outline, eye and brow
    t0, t1 = .800, .985; Q0 = lambda t: H.zq(t, max(.012 + .016 * ss(t0, t1, t), lerp(zk(t), zs(t), .10))); Q1 = lambda t: H.zq(t, zs(t) - .044); ta = lambda w: lerp(t0, t0 + .050, w); cheek = paint(C[3] if color == 'red' else '#2E7F68', rough=.36, coat=.45)
    for sd in (1, -1):
        L.append(H.decal(ta, t1, lambda u: Q0(lerp(t0 + .02, t1, u)), lambda u: Q1(lerp(t0 + .02, t1, u)), cheek, .0002, .0020, sd, 30, 10)); L.append(H.decal(lambda w: ta(.66 + .34 * w) + .004, t1, lambda u: lerp(Q0(lerp(t0 + .02, t1, u)), Q1(lerp(t0 + .02, t1, u)), .66), lambda u: Q1(lerp(t0 + .02, t1, u)), paint('red', rough=.36, coat=.4) if color == 'green' else paint('mustard'), .0018, .0014, sd, 30, 4))
        lo = [H.p(lerp(t0 + .004, t1, k / 24), Q0(lerp(t0 + .02, t1, k / 24)), sd, .0022) for k in range(25)]; bk = [H.p(ta(k / 10) + .0, lerp(Q0(ta(k / 10)), Q1(ta(k / 10)), k / 10), sd, .0022) for k in range(11)]
        L += [sweep(lo, rrect(.0055, .0036, .0015, 2), wh, name='line'), sweep(bk, rrect(.0055, .0036, .0015, 2), wh, name='line')]
        te = .888; qe = lerp(Q0(te), Q1(te), .53); e = H.p(te, qe, sd, .002); N = (H.p(te, qe, sd, .1) - H.p(te, qe, sd)).normalized(); rot = N.to_track_quat('Z', 'Y').to_euler()
        for r, h, m in ((.0205, .0035, wh), (.0120, .0052, rb), (.0042, .0062, wh)): o = cyl(r, h, (0, 0, 0), m, r=.0012, seg=48); o.location = e + (Vector((.0045, 0, .0045)) if r < .005 else Vector()); o.rotation_euler = rot; L.append(o)
        br = [H.p(te + d, lerp(Q0(te), Q1(te), k), sd, .0035) for d, k in ((.026, .40), (.036, .50), (.050, .80))]; L.append(sweep(resample([H.p(te + .078, lerp(Q0(te + .076), Q1(te + .076), .52), sd, .0035), H.p(te + .034, lerp(Q0(te + .036), Q1(te + .036), .46), sd, .0035), H.p(te + .062, lerp(Q0(te + .060), Q1(te + .060), .93), sd, .0035)], .004), rrect(.0066, .0036, .0015, 2), wh, name='brow'))
    # stem post and the big tyre on the nose
    tip = H.p(1, 1); L.append(sweep([H.p(1, k / 14, 1) * 1. + Vector((.002, -H.p(1, k / 14, 1).y, 0)) for k in range(15)], rrect(2 * hb(1) * .9, .012, .004), rb, up=(1, 0, 0), scale=lambda t: (max(.25, math.sin(t * math.pi / 2) ** .8), 1), name='stem'))
    o = tyre(.032, .018); L.append(at(o, (tip.x + .012, 0, tip.z - .012), (0, math.pi / 2 - .15, 0))); L += [rod((tip.x + .010, y, tip.z + .012), (tip.x - .02, y * 1.6, tip.z + .004), .0024, cloth('#C9B08A'), seg=10) for y in (-.008, .008)]
    hang_tyres(H, (.045, .19, .34, .50, .65, .77), lambda t: H.zq(t, zs(t) - .050), L, .0205, .013, out=.007, rail=.96)
    # decks: planked, sunk a little below the gunwale
    L.append(H.deck(teak, .010, .003, .004, .004, .985)); dz = lambda t: zs(t) - .010
    for i in range(-9, 10):
        y = i * .0118; ts = [t for t in [k / 60 for k in range(1, 60)] if hb(t) > abs(y) + .010]
        if ts: L.append(tube([((t - .5) * Lh + .06 * ss(.72, 1, t), y, dz(t) + .0045 * (1 - (y / hb(t)) ** 2)) for t in ts], .0007, wood2, smooth_path=False, seg=4))
    # deckhouse
    X = lambda t: (t - .5) * Lh; xa, xb = X(.13), X(.70); hw = .096; zf = zs(.35) - .008; hh = .112; nb = 7; xs = [lerp(xa, xb, i / nb) for i in range(nb + 1)]; zt = zf + hh
    for sd in (1, -1):
        y = sd * hw; L.append(box((xb - xa, .007, .026), ((xa + xb) / 2, y, zf - .004), wood, r=.002)); L.append(box((xb - xa + .008, .011, .005), ((xa + xb) / 2, y, zf + .021), wood2, r=.0015)); L.append(box((xb - xa + .006, .009, .009), ((xa + xb) / 2, y, zt - .008), wood, r=.002)); L.append(box((xb - xa, .007, .006), ((xa + xb) / 2, y, zt - .032), wood, r=.002))
        for x in xs: L.append(box((.0085, .010, hh), (x, y, zf - .002), wood2, r=.002))
        for i in range(nb):
            a, b = xs[i], xs[i + 1]; L += [box((b - a - .008, .0055, .0025), ((a + b) / 2, y, zt - .027 + .0052 * k), wood, r=.0006, seg=1, rot=(sd * .5, 0, 0)) for k in range(4)]; L.append(box((b - a - .010, .003, .0025), ((a + b) / 2, y, zf + .048), wood, r=.0006, seg=1))
            # a red lantern in every bay
            c = Vector(((a + b) / 2, sd * (hw + .008), zt - .042)); rd = mat('lantern-red', 'red', rough=.45, sss=.2, glow='#FF5A32', glow_k=.12, night_glow=7); r = .0092; L += [rod(c + Vector((0, 0, r * .8)), c + Vector((0, -sd * .004, .020)), .0007, rb, seg=6), at(lathe([(0, -r * .84)] + [(r * math.sin(q) * (1 - .06 * (k % 2)), -r * .86 * math.cos(q)) for k, q in enumerate([.25 + (math.pi - .5) * j / 16 for j in range(17)])] + [(0, r * .84)], rd, 32, name='lantern'), c), cyl(.0040, .0026, c + Vector((0, 0, r * .72)), metal('gold'), r=.0008, seg=20), cyl(.0040, .0026, c - Vector((0, 0, r * .72 + .0026)), metal('gold'), r=.0008, seg=20), rod(c - Vector((0, 0, r * .8)), c - Vector((0, 0, r * .8 + .009)), .0011, metal('gold'), seg=8)]
    for x in (xa, xb): L += [box((.007, 2 * hw, .009), (x, 0, zt - .008), wood, r=.002), box((.006, 2 * hw, .006), (x, 0, zt - .032), wood, r=.002)]
    # benches in rows, warm bulbs under the roof
    for i in range(nb):
        x = (xs[i] + xs[i + 1]) / 2
        for sd in (1, -1): L += [box((.022, .068, .004), (x, sd * .050, zf + .020), teak, r=.001), box((.0035, .068, .018), (x - .012, sd * .050, zf + .024), teak, r=.001, rot=(0, -.18, 0)), box((.016, .004, .020), (x, sd * .024, zf), wood2, r=.001), box((.016, .004, .020), (x, sd * .078, zf), wood2, r=.001)]
        if i % 2: L.append(blob(.0052, lamp('window_warm', night_glow=12), sub=3, rough=0, loc=(x, 0, zt - .012)))
    # roof: pale, cambered, with a rolled rim, battens, hatch and rails
    zr = zt + .001; roof = paint('#E9E3D5', rough=.5, coat=.15); x0, x1 = xa - .020, xb + .030; R = [[(lerp(x0, x1, i / 30), y * (hw + .016), zr + .017 * (1 - y * y) + .003 * math.sin(i / 30 * math.pi)) for y in [k / 12 - 1 for k in range(25)]] for i in range(31)]; o = loft(R, roof, False, False, 'roof'); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .009; so.offset = 1; rounded(o, .0035, 3, 40); L.append(o)
    for i in range(1, 8): x = lerp(x0, x1, i / 8); L.append(sweep([(x, y * (hw + .015), zr + .0095 + .017 * (1 - y * y) + .003 * math.sin(i / 8 * math.pi)) for y in [k / 10 - 1 for k in range(21)]], rrect(.004, .004, .0012, 2), roof))
    for sd in (1, -1): L.append(sweep([(lerp(x0 + .02, x1 - .02, k / 20), sd * hw * .82, zr + .026 + .003 * math.sin(k / 20 * math.pi)) for k in range(21)], rrect(.004, .004, .0015, 2), wood)); L += [box((.004, .004, .012), (x, sd * hw * .82, zr + .014), wood, r=.001) for x in [lerp(x0 + .03, x1 - .03, k / 5) for k in range(6)]]
    L += [box((.075, .060, .008), (xa + .10, 0, zr + .026), wh, r=.003), rod((xb - .06, .02, zr + .024), (xb - .06, .02, zr + .078), .0016, st, seg=10), blob(.0040, lamp('window_warm', night_glow=14), sub=3, rough=0, loc=(xb - .06, .02, zr + .080)), cyl(.006, .009, (xb - .012, -.05, zr + .014), rb, r=.002, seg=20)]
    # steering shelter in front, with a small tilted window
    xc = X(.775); zfc = zs(.74) - .010
    for sd in (1, -1): L += [box((.0085, .009, zt - .006 - zfc), (xc, sd * .070, zfc), wood2, r=.002), box((xc - xb, .008, .008), ((xc + xb) / 2, sd * .083, zt - .012), wood, r=.002)]
    L.append(box((.075, .175, .008), (xc - .012, 0, zt + .001), wood, r=.003)); L += [box((.004, .132, .003), (xc + .002, 0, zt - .034), wood, r=.001), at(mesh('visor', [(0, -.062, 0), (0, .062, 0), (.022, .062, -.016), (.022, -.062, -.016)], [(0, 1, 2, 3)], pane()), (xc + .004, 0, zt - .010))]
    L += [box((.030, .110, .034), (xc - .012, 0, zfc), wood, r=.003)]; w = put([tube([(.012 * math.cos(a), .012 * math.sin(a), 0) for a in [k / 24 * TAU for k in range(24)]], .0014, wood2, cyclic=True, seg=10)] + [rod((0, 0, 0), (.0155 * math.cos(a), .0155 * math.sin(a), 0), .0009, wood2, seg=8) for a in [k / 6 * TAU for k in range(6)]], (xc - .034, 0, zfc + .044), (0, math.pi / 2 - .3, 0)); L += w
    # balustrades fore (raked) and aft
    def balus(P0, P1, h0, h1, n):
        P0, P1 = V3(P0), V3(P1); A, B = P0 + Vector((0, 0, h0)), P1 + Vector((0, 0, h1)); L.append(bar(A, B, .006, .0055, wood, r=.0015))
        for k in range(n + 1): t = k / n; big = k in (0, n); p = P0.lerp(P1, t); q = A.lerp(B, t); L.append(rod(p, q, .0026 if big else .0014, wood2, seg=12))
    za = zs(.05) - .010
    for sd in (1, -1): balus((X(.012), sd * .084, za), (xa - .004, sd * .093, za), .040, .040, 9); tb = .845; balus((xc + .006, sd * .080, zs(.79) - .010), (X(tb), sd * .066, zs(tb) - .010), .045, .012, 7); L.append(blob(.0042, wood2, sub=2, rough=0, loc=(X(.012), sd * .084, za + .046)))
    balus((X(.012), -.084, za), (X(.012), .084, za), .040, .040, 14)
    # deck gear: lifebuoys, red bucket, bollards, hoop at the bow, rope coil
    for sd in (1, -1): L += put(lifebuoy(.0195), (xb + .020, sd * (hw + .008), zf + .036), (math.pi / 2, 0, 0))
    tf = .875; zd = zs(tf) - .006; L += [lathe([(0, 0), (.0085, 0), (.0115, .020), (.0122, .021), (.0122, .023), (.0102, .023), (.0085, .004), (0, .004)], paint('red'), 40, (X(.80), -.030, zs(.80) - .006), 'bucket')]; bollard(X(.88), .030, zd, L, rb); bollard(X(.88), -.030, zd, L, rb); L.append(tube([(X(.935) + .02, y, z) for y, z in ((-.030, zs(.94) - .008), (-.030, zs(.94) + .040), (-.026, zs(.94) + .046), (.026, zs(.94) + .046), (.030, zs(.94) + .040), (.030, zs(.94) - .008))], .0020, st, smooth_path=False)); L.append(tube([(X(.905) + (.014 - .0014 * k / 14) * math.cos(k / 14 * TAU), (.014 - .0025 * k / 14) * math.sin(k / 14 * TAU), zs(.905) - .003 + .0030 * k / 14) for k in range(14 * 3)], .0018, cloth('#C9B08A'), smooth_path=False, seg=8))
    return bake([o for o in L if o], f'bumboat-{color}')

# ---------- containers: one connected skin with real corrugation
BOX = (.200, .050, .054); BOXC = ['#99594A', '#506A7E', '#BC9566', '#8E9892', '#5F817B', '#DCD5C7', '#80504A', '#71869A', '#C3C3BC', '#C2A975']; BOXW = [4, 4, 2, 2, 2, 6, 2, 2, 5, 1]
def faded(c, k=.40):
    """box paint after ten years at sea: chalky blooms and rain streaks"""
    m = paint(c, rough=.50, coat=.10, var=.10, ao=.6, ao_dist=.03).copy(); m.name = f'faded-{c}'; n, l = m.node_tree.nodes, m.node_tree.links; I = n['Principled BSDF'].inputs['Base Color']; src = I.links[0].from_socket; tc = n.new('ShaderNodeTexCoord'); f = None
    for sc, dim in (((22, 22, 9), 5), ((150, 150, 10), 2)):
        mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sc; l.new(tc.outputs['Object'], mp.inputs[0]); t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 1; t.inputs['Detail'].default_value = dim; l.new(mp.outputs[0], t.inputs['Vector']); r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = .52; r.inputs[2].default_value = .80; r.inputs[4].default_value = k; l.new(t.outputs[0], r.inputs[0])
        if f: a = n.new('ShaderNodeMath'); a.operation = 'MAXIMUM'; l.new(f, a.inputs[0]); l.new(r.outputs[0], a.inputs[1]); f = a.outputs[0]
        else: f = r.outputs[0]
    x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; q = [i for i in x.inputs if i.enabled]; l.new(f, q[0]); l.new(src, q[1]); q[2].default_value = rgba('#D6CDBF'); l.new([o for o in x.outputs if o.enabled][0], I); return m
def pale(c, k): a, b = lin(c), lin('#E4DDD0'); q = [lerp(u, v, k) for u, v in zip(a, b)]; return '#' + ''.join(f'{round(255 * (12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055)):02X}' for v in q)
_F = {}
def container(c, L_=BOX[0], worn=False):
    x, y, z = L_ / 2, BOX[1] / 2, BOX[2]; m = paint(c, rough=.50, coat=.10, var=.10, ao=.6, ao_dist=.03); d = .0016; me = paint(pale(c, .34), rough=.58, coat=.05, var=.10, ao=.6, ao_dist=.03) if worn else m
    if worn:
        try: _F[c].name
        except (KeyError, ReferenceError): _F[c] = faded(c)
        m = _F[c]
    def zig(a, b, n, f):      # trapezoid waves between two corners
        P = []
        for i in range(n):
            for k, h in ((.0, 0), (.25, 0), (.5, 1), (.75, 1)): P.append(f(lerp(a, b, (i + k) / n), h * d))
        return P
    e = .0036; O = zig(-x + e, x - e, round(L_ / .0105), lambda t, h: (t, -y + h + .0006)) + zig(-y + e, y - e, 4, lambda t, h: (x - h - .0006, t)) + zig(x - e, -x + e, round(L_ / .0105), lambda t, h: (t, y - h - .0006)) + zig(y - e, -y + e, 1, lambda t, h: (-x + .0008, t)); n = len(O); V = [(px, py, .0022) for px, py in O] + [(px, py, z - .0022) for px, py in O]
    L = [mesh('skin', V, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2 * n))], m, 25)]
    for sx in (-1, 1):
        for sy in (-1, 1): L.append(box((e, e, z), (sx * (x - e / 2), sy * (y - e / 2), 0), me, r=.0008, seg=1))
    for zz in (0, z - e): L += [box((L_ - e, e * .8, e), (0, sy * (y - e / 2), zz), me, r=.0008, seg=1) for sy in (-1, 1)] + [box((e * .8, 2 * y - e, e), (sx * (x - e / 2), 0, zz), me, r=.0008, seg=1) for sx in (-1, 1)]
    L += [box((.0014, .0014, z - .008), (-x - .0004, q, .004), steel('#C9CCCE'), r=.0004, seg=1) for q in (-.016, -.006, .006, .016)] + [box((.0010, .0010, z - .008), (-x + .0004, 0, .004), rubber(), r=0)]; return bake(L, 'container')
def stack(cells, name, seed=1, L_=BOX[0]):
    """cells = [(x, y, z)] bottoms; returns linked containers in rotating colours, never two alike side by side. Boxes buried inside a stack are plain blocks"""
    rnd = random.Random(seed); src = [container(c, L_) for c in BOXC]; old = [container(c, L_, True) for c in BOXC]; plain = [box((L_ - .002, BOX[1] - .002, BOX[2] - .001), m=paint(c, rough=.50, coat=.10, var=.10, ao=.6, ao_dist=.03), r=.0012, seg=1, name='plainbox') for c in BOXC]; out = []; last = {}; has = {(round(x, 2), round(y, 3), round(z, 2)) for x, y, z in cells}; near = lambda x, y, z: any((round(x, 2), round(y + e, 3), round(z + f, 2)) in has for e in (-.001, 0, .001) for f in (-.01, 0, .01))
    for x, y, z in cells:
        k = rnd.choices(range(len(src)), BOXW)[0]
        while last.get((round(x, 3), round(y - BOX[1], 2))) == k or last.get((round(x, 3), round(y, 2))) == k: k = rnd.choices(range(len(src)), BOXW)[0]
        last[(round(x, 3), round(y, 2))] = k; pitch = min([abs(b - y) for a, b, _ in cells if abs(a - x) < .01 and abs(b - y) > .01] or [1]); deep = pitch < .06 and near(x, y - pitch, z) and near(x, y + pitch, z) and near(x, y, z + BOX[2] + .001) and all(any(near(x + d, y, z) for d in dd) for dd in ((.21, .22, .23, .24), (-.21, -.22, -.23, -.24))); o = (plain if deep else old if rnd.random() < .22 else src)[k].copy(); link(o); o.location = (x + rnd.uniform(-.0006, .0006), y, z); o.rotation_euler.z = math.pi if rnd.random() < .5 else 0; out.append(o)
    for o in src + old + plain: retire(o)
    return out

# ---------- container ship, 2.7 long
def container_ship():
    Lh = 2.70; W = .232; L = []
    hb = lambda t: W * (1 - .16 * ss(.12, 0, t)) * (1 - max(0, (t - .74) / .26) ** 2.4 * .985); fc = lambda t: ss(.885, .905, t)
    zs = lambda t: .150 + .014 * ss(.2, 0, t) + .012 * ss(.6, .9, t) + .052 * fc(t) + .020 * ss(.90, 1, t); zk = lambda t: -.085 + .110 * ss(.17, 0, t) ** 1.6
    H = Hull(Lh, hb, zs, zk, lambda t: lerp(lerp(3.0, 6.5, ss(0, .25, t)), 1.55, ss(.62, .97, t)), lambda t, q: .150 * ss(.80, 1, t) * (q ** 1.6 - .25) + .02 * ss(.10, 0, t) * (q - 1), 140, 30)
    blue = twotone('ship-blue', '#445D73', '#934F42', .034, 'white', .0045, rough=.42, coat=.35); wh = paint('white', rough=.40); dk = paint('#8C4A3C', rough=.6, coat=0); st = steel('#8E969D', rough=.45); green = paint('#5D7F74', rough=.6, coat=0); rb = rubber(); buff = paint('#EFE6D2', rough=.42); red = paint('red'); gl = glass()
    L.append(H.shell(blue)); L.append(H.deck(green, .016, .002, .003, .002, .992))
    rim = lambda t: 1.; L.append(sweep(H.around(rim, .0), rrect(.010, .007, .0025), paint('#3A5166', rough=.42, coat=.35), name='bulwark'))
    # stern: raised edge all round, two rows of mooring ports, a belt, rail and stern light
    ed = paint('#3A5166', rough=.42, coat=.35); T0 = H.p(0, 1); bk = -.0016; tz = lambda y, z: Vector((H.p(0, H.zq(0, z)).x + bk, y, z)); hw = lambda z: H.p(0, H.zq(0, z)).y; rim0 = [H.p(0, q, 1) + Vector((-.0015, 0, 0)) for q in [lerp(.30, 1, k / 16) for k in range(17)]]
    L.append(sweep([Vector((v.x, -v.y, v.z)) for v in rim0[::-1]] + rim0, rrect(.0075, .0060, .0022), ed, up=(1, 0, 0), name='sternedge')); L += [bar(tz(-hw(z) + .002, z), tz(hw(z) - .002, z), .0055, h_, m_, r=.0016) for z, h_, m_ in ((zs(0) - .002, .010, ed), (.083, .0050, ed), (.0385, .0042, wh))]
    for z, n_, a_, b_ in ((.1340, 6, .0135, .0080), (.1020, 5, .0066, .0066)):
        for i in range(n_): p = tz((i - (n_ - 1) / 2) * (2 * hw(z) - .070) / (n_ - 1), z); ov = [(a_ * math.cos(t), b_ * math.sin(t)) for t in [k / 32 * TAU for k in range(32)]]; L += [loft([[p + Vector((-dx, u * k_, v * k_)) for u, v in ov] for dx, k_ in ((-.002, 1.26), (.0016, 1.26), (.0034, 1.15), (.0034, .98), (.0006, .90))], ed if z > .11 else wh, True, False, 'chock', 40), loft([[p + Vector((-.0008, u * k_, v * k_)) for u, v in ov] for k_ in (.96, .02)], rubber('#1B1E23'), True, False, 'chockhole')]
    P = [p + Vector((0, -.006, .002)) for p in H.line(rim, .05, .004, 1, 6)] + [Vector((T0.x + .006, y, zs(0) + .002)) for y in (.10, 0, -.10)] + [p + Vector((0, .006, .002)) for p in H.line(rim, .004, .05, -1, 6)]; L += railing(P, .024, st, .050, .0010, 1); L += [rod((T0.x + .006, 0, zs(0)), (T0.x + .006, 0, zs(0) + .046), .0022, wh, seg=16), cyl(.0040, .0035, (T0.x + .006, 0, zs(0) + .045), wh, r=.001, seg=20), blob(.0044, lamp('window_warm', night_glow=16), sub=2, rough=0, loc=(T0.x + .006, 0, zs(0) + .0515))]
    # bulb: an egg growing out of the forefoot, half above the water
    b = blob(1, twotone('bulb-red', '#934F42', '#934F42', -.2, rough=.42, coat=.35), sub=5, rough=0, name='bulb'); xb = H.p(1, .1).x; L.append(at(b, (xb - .022, 0, -.006), (0, -.06, 0), (.172, .049, .050)))
    # anchors in pockets, draught marks (plain ticks), thruster sign as a plain ring
    for sd in (1, -1):
        t = .945; q = .80; p = H.p(t, q, sd, .001); N = (H.p(t, q, sd, .1) - H.p(t, q, sd)).normalized(); R = N.to_track_quat('Z', 'Y').to_euler(); L += [at(cyl(.021, .004, m=rb, r=.0015, seg=40), p, R)]; an = [rod((0, .016, .006), (0, -.014, .006), .0028, st, seg=12), tube([(-.014, -.004, .007), (-.009, -.014, .007), (0, -.017, .007), (.009, -.014, .007), (.014, -.004, .007)], .0030, st, seg=10)]; L += put(an, p, R)
        for i in range(5):
            for tt in (.10, .52, .885): z = .030 + i * .014; p = H.p(tt, H.zq(tt, z), sd, .0004); N = (H.p(tt, H.zq(tt, z), sd, .1) - H.p(tt, H.zq(tt, z), sd)).normalized(); L.append(at(box((.010 if i % 2 else .006, .0026, .0012), m=wh, r=0), p, (math.pi / 2 * -sd if False else N.to_track_quat('Z', 'Y').to_euler()))) if False else None
        t = .87; q = H.zq(t, .062); p = H.p(t, q, sd, .0008); N = (H.p(t, q, sd, .1) - H.p(t, q, sd)).normalized(); L += put([lathe([(.010, 0), (.0125, 0), (.0125, .0012), (.010, .0012)], wh, 40), box((.021, .0022, .0012), m=wh, r=0), box((.0022, .021, .0012), m=wh, r=0)], p, N.to_track_quat('Z', 'Y').to_euler())
        L.append(sweep(H.line(lambda t: H.zq(t, zs(t) - .030), .02, .885, sd, 90, .0012), rrect(.004, .003, .001, 2), wh, name='line'))
    # rudder and propeller behind the stern
    xs = -Lh / 2; L += [prism([(-.028, 0), (.018, 0), (.024, .122), (-.012, .122)], .010, dk, r=.003)]; L[-1].matrix_world = Matrix(((1, 0, 0, xs + .015), (0, 0, -1, .005), (0, 1, 0, -.085), (0, 0, 0, 1)))
    # cargo: seven bays forward of the house and one aft, each on its hatch with lashing bridges between
    zd = .150; cx, cy, cz = BOX; gap = .030; bays = []; x = -.30
    while x < .90: bays.append(x); x += cx + gap
    aft = [-.300 - 2 * (cx + gap) - .24, -.300 - 3 * (cx + gap) - .24]; cells = []; rnd = random.Random(8); hgt = [4, 5, 5, 4, 5, 4, 3][:len(bays)]
    for bx, hh in list(zip(bays, hgt)) + [(aft[0], 4), (aft[1], 4)]:
        t = bx / Lh + .5; half = 4 if min(hb(t + cx / 2 / Lh + .012), hb(max(0, t - cx / 2 / Lh))) > .212 else 3; L.append(box((cx + .006, half * 2 * (cy + .0012) + .004, .022), (bx, 0, zd - .012), green, r=.004))
        for j in range(-half, half):
            top = hh - (1 if rnd.random() < .16 else 0) - (1 if hh > 3 and j in (-half, half - 1) and rnd.random() < .35 else 0)
            for k in range(top): cells.append((bx, (j + .5) * (cy + .0012), zd + .0105 + k * (cz + .0010)))
        for ex in (bx + cx / 2 + gap / 2,):      # lashing bridge
            if bx in (bays[-1],): continue
            hh2 = 2 * cz; wy = half * (cy + .0012)
            for yy in [-wy + 2 * wy * q / 4 for q in range(5)]: L.append(box((.009, .006, hh2), (ex, yy, zd - .005), st, r=.0015, seg=1))
            L += [box((.012, 2 * wy + .008, .005), (ex, 0, zd - .005 + hh2 * f), st, r=.0015, seg=1) for f in (.5, 1.)] + [rod((ex, -wy, zd - .005 + hh2 + d), (ex, wy, zd - .005 + hh2 + d), .0012, st, seg=6) for d in (.013, .026)]
    boxes = stack(cells, 'cargo', 5)
    # rail stanchions along the side deck
    for sd in (1, -1):
        P = [p + Vector((0, -sd * .006, .002)) for p in H.line(rim, .05, .885, sd, 80)]; L += railing(P, .024, st, .050, .0010, 1)
    # bridge house: tiers of decks, bridge with wings, monkey island, mast
    hx = -.300 - 1 * (cx + gap) - .115 + .03; hx = (bays[0] - cx / 2 + aft[0] + cx / 2) / 2; wd = .150; z = zd - .004; tiers = 7; th_ = .046
    for k in range(tiers):
        w = .36 if k < 2 else .30; L.append(box((wd, w, th_ - .004), (hx, 0, z + k * th_), buff if False else wh, r=.006, seg=3)); L.append(box((wd + .020, w + .024, .0045), (hx, 0, z + (k + 1) * th_ - .0045), wh, r=.002, seg=2))
        for i in range(8): L.append(box((.002, .014, .013), (hx + wd / 2 + .0002, (i - 3.5) * w / 8.6, z + k * th_ + .017), gl, r=.0008, seg=1)); L.append(box((.002, .014, .013), (hx - wd / 2 - .0002, (i - 3.5) * w / 8.6, z + k * th_ + .017), gl, r=.0008, seg=1))
        for i in range(4): L += [box((.014, .002, .013), (hx + (i - 1.5) * wd / 4.6, sd * (w / 2 + .0002), z + k * th_ + .017), gl, r=.0008, seg=1) for sd in (1, -1)]
        if k: q = w / 2 + .010; e = wd / 2 + .008; L += railing([(hx + e, -q, z + k * th_), (hx + e, q, z + k * th_), (hx - e, q, z + k * th_), (hx - e, -q, z + k * th_)], .016, wh, .05, .0009, 1, closed=True)
    zb = z + tiers * th_; L += [box((wd * .80, .46, .046), (hx + .010, 0, zb), wh, r=.010, seg=4), box((wd * .80 + .003, .452, .020), (hx + .010, 0, zb + .018), gl, r=.006, seg=3), box((wd * .80 + .018, .485, .006), (hx + .010, 0, zb + .045), wh, r=.0025)] + [box((.004, .0035, .021), (hx + .010 + wd * .40 + .0008, (i - 5) * .042, zb + .0175), wh, r=.0008, seg=1) for i in range(11)]
    L += railing([(hx + .06, -.13, zb + .051), (hx + .06, .13, zb + .051), (hx - .05, .13, zb + .051), (hx - .05, -.13, zb + .051)], .018, wh, .045, .0009, 1, closed=True); zm = zb + .051; L += [rod((hx, 0, zm), (hx, 0, zm + .115), .0062, wh, seg=24, top=.0035), bar((hx, -.050, zm + .070), (hx, .050, zm + .070), .005, .005, wh), box((.010, .070, .008), (hx + .012, 0, zm + .046), wh, r=.003), box((.008, .046, .006), (hx + .010, 0, zm + .092), wh, r=.002), blob(.016, wh, sub=4, rough=0, loc=(hx - .02, .060, zm + .020)), blob(.012, wh, sub=4, rough=0, loc=(hx - .02, -.065, zm + .016)), blob(.0045, lamp('window_warm', night_glow=16), sub=2, rough=0, loc=(hx, 0, zm + .119)), cyl(.0052, .0050, (hx, 0, zm + .1115), rb, r=.0010, seg=24)]
    for sg, c in ((1, 'red'), (-1, 'leaf')):      # side lights in black screens bolted to the ends of the bridge wings
        x, y = hx + .052, sg * .2295; L += [box((.026, .0030, .0170), (x, y + sg * .0012, zb + .0085), rb, r=.0010), box((.0030, .0120, .0170), (x - .0115, y + sg * .0065, zb + .0085), rb, r=.0010), box((.026, .0125, .0025), (x, y + sg * .0065, zb + .0085), rb, r=.0009), blob(.0046, lamp(c, night_glow=16), sub=3, rough=0, loc=(x + .001, y + sg * .0072, zb + .0152))]
    # funnel behind the house, with a plain colour band, pipes and lifeboats
    fx = hx - wd / 2 - .055; R = [[(fx + .046 * k * math.cos(a) - .10 * (zz - .15) * .12, .040 * k * math.sin(a), zz) for a in [i / 48 * TAU for i in range(48)]] for zz, k in ((zd, 1.05), (.36, 1.03), (.400, 1.02), (.402, 1.0), (.545, .96), (.553, .93))]; L.append(loft(R, paint('#445D73', rough=.4), name='funnel', sm=40)); R2 = [[(fx + .0475 * k * math.cos(a) - .012 * (zz - .15), .0415 * k * math.sin(a), zz) for a in [i / 48 * TAU for i in range(48)]] for zz, k in ((.440, .985), (.445, 1.0), (.500, .985), (.505, .97))]; L.append(loft(R2, paint('butter'), name='band', sm=40)); L += [rod((fx + d, e, .55), (fx + d - .006, e, .585), .0075, st, seg=24, r=.0015) for d, e in ((-.016, -.012), (.014, .010), (-.012, .016))]; L += [box((.10, .20, .150), (fx, 0, zd - .005), wh, r=.005), box((.112, .214, .005), (fx, 0, zd + .143), wh, r=.002)]
    for sd in (1, -1):
        L += [box((.030, .003, .040), (fx + .024, sd * .1005, zd + .006), paint('butter'), r=.002), box((.003, .003, .004), (fx + .013, sd * .1025, zd + .024), st, r=0)] + [box((.034, .0030, .0022), (fx - .024, sd * .1010, zd + .062 + .0056 * k), wh, r=.0005, seg=1, rot=(sd * .5, 0, 0)) for k in range(9)] + [box((.038, .0016, .056), (fx - .024, sd * .1000, zd + .058), rubber(), r=0)] + [at(cyl(.0085, .003, m=gl, r=.001, seg=32), (fx + x, sd * .1000, zd + .092), (-sd * math.pi / 2, 0, 0)) for x in (.010, .034)]; L += railing([(fx - .054, sd * .105, zd + .148), (fx + .054, sd * .105, zd + .148)], .018, wh, .036, .0009, 1); L += [at(lathe([(.0050, 0), (.0080, 0), (.0085, .010), (.0110, .020), (.0110, .024), (.0050, .024)], wh, 32), (fx - .034, sd * .075, zd + .147))]
    L += railing([(fx - .054, -.105, zd + .148), (fx - .054, .105, zd + .148)], .018, wh, .040, .0009, 1)
    for sd in (1, -1):
        c = Vector((hx - .005, sd * .205, z + 2 * th_ + .030)); L.append(at(blob(1, paint('#E8743B', rough=.4), sub=4, rough=0, name='lifeboat'), c, (0, 0, 0), (.046, .017, .017))); L.append(at(blob(1, paint('#F2EFE6'), sub=3, rough=0), c - Vector((0, 0, .003)), (0, 0, 0), (.0465, .0174, .008)))
        for d in (-.028, .028): L.append(tube([c + Vector((d, -sd * .045, -.030)), c + Vector((d, -sd * .038, .020)), c + Vector((d, -sd * .010, .034)), c + Vector((d, 0, .026)), c + Vector((d, 0, .012))], .0030, wh, seg=10))
    # forecastle: foremast, winches, bollards, breakwater
    zf = zs(.94) - .014; fxm = H.p(.945, 1).x - .07; L += [rod((fxm, 0, zf), (fxm, 0, zf + .150), .0055, wh, seg=24, top=.0032), bar((fxm, -.026, zf + .105), (fxm, .026, zf + .105), .004, .004, wh), blob(.0045, lamp('window_warm', night_glow=16), sub=2, rough=0, loc=(fxm, 0, zf + .153))]
    for sd in (1, -1): x = H.p(.925, 1).x - .04; L += [rod((x, sd * .030, zf + .015), (x, sd * .062, zf + .015), .011, green, seg=32, r=.002), rod((x, sd * .028, zf + .015), (x, sd * .032, zf + .015), .015, st, seg=32, r=.001), rod((x, sd * .060, zf + .015), (x, sd * .064, zf + .015), .015, st, seg=32, r=.001), box((.018, .012, .020), (x, sd * .072, zf), st, r=.002)]; bollard(H.p(.96, 1).x - .06, sd * .045, zs(.96) - .014, L, rb, 1.2); bollard(x - .055, sd * .100, zf, L, rb, 1.2)
    xbw = H.p(.90, 1).x - .02; L.append(prism([(xbw, -.150), (xbw + .040, 0), (xbw, .150), (xbw - .006, .150), (xbw + .032, 0), (xbw - .006, -.150)], .034, wh, (0, 0, zf - .004), r=.0015))
    cargo = bake(boxes, 'ship-cargo'); return [bake([o for o in L if o], 'container-ship'), cargo]

# ---------- small sloop, .62 long, 1.0 high
def sailboat(stripe='coral'):
    Lh = .62; L = []; hb = lambda t: .092 * (.72 + .28 * ss(0, .35, t)) * (1 - max(0, (t - .42) / .58) ** 2.1 * .985); zs = lambda t: .054 + .010 * (1 - t) + .022 * max(0, t - .3) ** 1.6 * 1.6; zk = lambda t: -.030 + .040 * ss(.30, 0, t) + .060 * max(0, (t - .72) / .28) ** 1.8
    H = Hull(Lh, hb, zs, zk, lambda t: lerp(2.3, 1.7, t), lambda t, q: .045 * ss(.75, 1, t) * q - .018 * ss(.1, 0, t) * (1 - q) * -1, 72, 22); hu = twotone(f'sloop-{stripe}', 'white', '#2A3F66', .004, stripe, .006, rough=.24, coat=.7, coat_rough=.05); wh = paint('white', rough=.3); teak = timber('#B98B5A', var=.18); al = steel('#D5D8DA', rough=.28); st = steel(); rb = rubber(); gl = glass()
    L.append(H.shell(hu)); L.append(H.deck(wh, .003, .001, .006, .003, .995)); L.append(sweep(H.around(lambda t: 1., 0.), rrect(.006, .005, .002), teak, name='toerail')); L += [bar(H.p(0, 1, 1) + Vector((-.001, 0, -.004)), H.p(0, 1, -1) + Vector((-.001, 0, -.004)), .009, .015, teak, r=.002)]; L.append(sweep(H.around(lambda t: H.zq(t, zs(t) - .012), 0., .001), rrect(.004, .003, .001, 2), paint(stripe), name='cove'))
    X = lambda t: (t - .5) * Lh
    # coachroof with long windows, sliding hatch, cockpit with teak benches
    R = []
    for i in range(25):
        u = i / 24; t = lerp(.40, .74, u); w = hb(t) * .62 * (1 - .15 * u); hgt = .034 * ss(1.02, .55, u) + .004; z = zs(t) - .004; R.append([(X(t), w * a, z + hgt * b) for a, b in ((-1.0, -.1), (-.98, .35), (-.90, .75), (-.70, .97), (-.35, 1.06), (0, 1.09), (.35, 1.06), (.70, .97), (.90, .75), (.98, .35), (1.0, -.1))])
    o = loft(R, wh, True, True, 'coachroof', 60); L.append(o)
    for sd in (1, -1):
        for a, b in ((.43, .52), (.545, .61)): L.append(loft([[(X(t), sd * (hb(t) * .62 * (1 - .15 * (t - .40) / .34) * k + .0010), zs(t) - .004 + (.034 * ss(1.02, .55, (t - .40) / .34) + .004) * h) for k, h in ((.985, .30), (.915, .72))] for t in [lerp(a, b, j / 10) for j in range(11)]], gl, False, False, 'port'))
    L += [box((.060, .046, .007), (X(.47), 0, zs(.47) + .033), wh, r=.003), box((.004, .040, .030), (X(.402), 0, zs(.4) + .002), teak, r=.001), box((.15, .070, .004), (X(.265), 0, zs(.27) - .004), rubber('#3B4148'), r=.001)]
    for sd in (1, -1): L.append(box((.17, .022, .014), (X(.265), sd * .046, zs(.27) - .001), wh, r=.004)); L += [box((.165, .0040, .002), (X(.265), sd * (.038 + k * .0052), zs(.27) + .0125), teak, r=.0006, seg=1) for k in range(4)]
    L += [rod((X(.10), 0, zs(.1)), (X(.10), 0, zs(.1) + .034), .003, st, seg=12), tube([(X(.10) + .004, .024 * math.cos(a), zs(.1) + .036 + .024 * math.sin(a)) for a in [k / 32 * TAU for k in range(32)]], .0014, st, cyclic=True, seg=8)] + [rod((X(.10) + .004, 0, zs(.1) + .036), (X(.10) + .004, .024 * math.cos(a), zs(.1) + .036 + .024 * math.sin(a)), .0009, st, seg=8) for a in [k / 5 * TAU for k in range(5)]]
    # rig
    mx = X(.585); mz = zs(.58) + .028; MH = .86; top = Vector((mx - .014, 0, mz + MH)); foot = Vector((mx, 0, mz)); L.append(sweep([foot.lerp(top, k / 20) for k in range(21)], [(x * 1., y) for x, y in rrect(.0095, .0125, .0040)], al, up=(1, 0, 0), scale=lambda t: 1 - .35 * t ** 3, name='mast')); bz = mz + .050; be = Vector((X(.12), .052, bz - .002)); L.append(bar((mx, 0, bz), be, .0075, .010, al, r=.003))
    for f in (.42, .72): p = foot.lerp(top, f); L += [bar(p, p + Vector((-.012, sd * .046, .004)), .003, .005, al, r=.001) for sd in (1, -1)]
    bow = H.p(.992, 1) + Vector((0, 0, .004)); bow.y = 0; head = foot.lerp(top, .93); wire = lambda a, b: L.append(rod(a, b, .0009, st, seg=6)); wire(bow, head); wire(top, (X(.008), 0, zs(0)))
    for sd in (1, -1): c = Vector((mx - .02, sd * hb(.55) * .97, zs(.55))); s1 = foot.lerp(top, .42) + Vector((-.012, sd * .046, .004)); s2 = foot.lerp(top, .72) + Vector((-.012, sd * .046, .004)); wire(c, s1); wire(s1, s2); wire(s2, foot.lerp(top, .92)); wire(c, foot.lerp(top, .42))
    # sails: cambered surfaces with seams, battens and a coloured head; both sheeted to the same side
    cloth_ = cloth('#F7F1E2', rough=.7, sss=.30, sheen=.2, bump=.03); acc = cloth(stripe, sss=.25)
    def sail(tack, clew, headp, camber, roach, lee, nm, bands):
        def S(u, v): a = tack.lerp(headp, v); b = clew.lerp(headp, v); c = a.lerp(b, u); d = (b - a); w = d.length; d = d.normalized() if w > 1e-6 else Vector((-1, 0, 0)); c = c + d * roach * math.sin(math.pi * v ** .85) * u ** 1.6; n = Vector((-d.y, d.x, 0)) * lee; f = u * (1 - u) * 4; wr_ = .0011 * math.sin(v * 46 + 5 * u) * (1 - u) ** 2 * u * 4 + .0016 * math.sin((u - v * .9) * 26) * math.exp(-((1 - u) ** 2 + v * v) / .07) + .0013 * math.sin((u + v * .9) * 30) * math.exp(-(u * u + v * v) / .05) * f ** .5; return c + n * (camber * (w + .02) * (math.sin(math.pi * u ** .72)) * (1 - .25 * v) + wr_)
        G_ = [[S(i / 26, j / 60 * .985) for i in range(27)] for j in range(61)]; o = loft(G_, cloth_, False, False, nm, 80); o.data.materials.append(acc)
        for p in o.data.polygons: j = p.vertices[0] // 27; p.material_index = 1 if any(a <= j < b for a, b in bands) else 0
        so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0016; so.offset = 0; L.append(o); L.append(sweep([S(1, j / 60 * .985) for j in range(61)], rrect(.003, .003, .001, 2), cloth_)); L.append(sweep([S(i / 26, 0) for i in range(27)], rrect(.003, .003, .001, 2), cloth_))
        tape = cloth('#E3D7BF', rough=.75); thread = cloth('#B9A987', rough=.8)
        for v in (.16, .32, .48, .64, .80):       # lapped panels: a flat seam with a row of stitches on either side
            q = loft([[S(i / 26, v + dv) for i in range(27)] for dv in (-.0045, .0045)], tape, False, False, 'lap'); so = q.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0028; so.offset = 0; L.append(q)
            for dv in (-.0030, .0030): L.extend([tube([S(u, v + dv) + V3((0, sg * .0015, 0)) for u in (a, a + .010)], .00045, thread, smooth_path=False, seg=4, name='stitch') for sg in (-1, 1) for a in [(k + .25) / 32 for k in range(32)]])
        for u0, v0, su, a, b in ((0, 0, 1, .30, .13), (1, 0, -1, .34, .15), (.0, .985, 1, 1., -.085)):       # triangular patches, three layers deep, at tack, clew and head
            for k, th in ((1., .0030), (.70, .0040), (.42, .0050)):
                n_ = 8; G2 = [[S(min(1, max(0, u0 + su * a * k * (i / n_) * (1 - j / n_ if v0 < .5 else 1))), v0 + b * k * j / n_) for i in range(n_ + 1)] for j in range(n_ + 1)]; q = loft(G2, tape, False, False, 'patch'); weld(q); so = q.modifiers.new('s', 'SOLIDIFY'); so.thickness = th; so.offset = 0; L.append(q)
        for P_ in ([S(0, j / 60 * .985) for j in range(61)], [S(i / 26, 0) for i in range(27)], [S(1, j / 60 * .985) for j in range(61)]): L.append(tube(P_, .0017, thread, smooth_path=False, seg=8, name='boltrope'))
        for u0, v0 in ((.045, .018), (.955, .018)): p_ = S(u0, v0); nn = (S(u0 + .02, v0) - S(u0 - .02, v0)).cross(S(u0, v0 + .01) - p_); L.append(at(lathe([(.0022, -.0040), (.0046, -.0040), (.0046, .0040), (.0022, .0040)], metal('#C9B27A'), 24), p_, nn.to_track_quat('Z', 'Y').to_euler()))
        return S
    lee = 1; S = sail(foot + Vector((-.009, 0, .062)), be + Vector((.004, 0, .010)), top + Vector((-.006, 0, -.012)), .10, .036, lee, 'mainsail', ((46, 52),)); L += [tube([S(u, v) + Vector((0, .0018, 0)) for u in [.45 + .55 * k / 10 for k in range(11)]], .0016, al, smooth_path=False, seg=6) for v in (.24, .40, .56, .72)]
    sail(bow + Vector((-.010, 0, .016)), Vector((mx + .008, .058, mz + .030)), head + Vector((.006, 0, -.03)), .12, -.004, lee, 'jib', ((0, 3),)); L += [rod(Vector((mx + .008, .058, mz + .030)), (X(.34), .062, zs(.34) + .004), .0010, cloth('coral'), seg=6), rod(be + Vector((.03, -.004, -.002)), (X(.20), 0, zs(.2) + .006), .0010, cloth('coral'), seg=6)]
    for sd in (1, -1): L += [cyl(.0050, .009, (X(.34), sd * .064, zs(.34) + .002), st, r=.0012, seg=24)]
    P = [p + Vector((0, 0, .002)) for p in H.line(lambda t: 1., .02, .97, 1, 30)]; L += railing(P, .034, st, .09, .0011, 1); P = [p + Vector((0, 0, .002)) for p in H.line(lambda t: 1., .02, .97, -1, 30)]; L += railing(P, .034, st, .09, .0011, 1)
    fin = lambda x0, x1, x2, x3, z0, z1, th: [[(lerp(lerp(x0, x1, v), lerp(x2, x3, v), .5 + .5 * math.cos(a)), th * math.sin(a) * (.35 + .65 * (.5 + .5 * math.cos(a)) ** .5), lerp(z0, z1, v)) for a in [i / 24 * TAU for i in range(24)]] for v in (0, .5, .97, 1)]; L.append(loft(fin(X(.36), X(.38), X(.58), X(.52), -.02, -.135, .012), paint('#2A3F66'), name='fin')); L.append(loft(fin(X(.06), X(.065), X(.13), X(.115), .0, -.085, .007), paint('#2A3F66'), name='rudder'))
    fl = [[(top.x - .001 - .034 * u, .006 * math.sin(u * 5), top.z + .004 + .018 * (v - .5) * (1 - u)) for v in (0, .5, 1)] for u in [k / 12 for k in range(13)]]; L.append(rod(top, top + Vector((0, 0, .018)), .0011, st, seg=8)); L.append(loft(fl, acc, False, False, 'pennant')); return bake(L, 'sailboat')

# ---------- harbour tug, .86 long: short, fat, all bow
def tug():
    Lh = .86; L = []; W = .150; hb = lambda t: W * (.90 + .10 * ss(0, .2, t)) * (1 - max(0, (t - .60) / .40) ** 2.6 * .72); zs = lambda t: .064 + .010 * (1 - t) ** 2 + .070 * ss(.40, 1.0, t) ** 1.3; zk = lambda t: -.075 + .045 * ss(.25, 0, t) + .080 * max(0, (t - .74) / .26) ** 2
    H = Hull(Lh, hb, zs, zk, lambda t: lerp(3.4, 2.1, ss(.4, 1, t)), lambda t, q: .050 * ss(.72, 1, t) * q, 84, 24); navy = twotone('tug-hull', '#23405F', '#A8483A', .006, 'white', .004, rough=.38, coat=.45); wh = paint('white', rough=.34, coat=.4); org = paint('#D8683F', rough=.38, coat=.4); dk = paint('#A4553F', rough=.62, coat=0); st = steel(); rb = rubber(); gl = glass(); X = lambda t: (t - .5) * Lh
    L.append(H.shell(navy)); L.append(H.deck(dk, .022, .003, .004, .002, .985)); L.append(sweep(H.around(lambda t: 1., 0.), rrect(.012, .008, .003), org, name='bulwark')); L.append(sweep([(X(0) + .001, y, zs(0) - .004) for y in (-hb(0), hb(0))], rrect(.012, .008, .003), org))
    # fenders: a rubber belt all round, a ribbed rubber nose
    L.append(sweep(H.around(lambda t: H.zq(t, zs(t) - .020), 0., .006), rrect(.018, .018, .007), rb, name='belt')); L.append(box((.018, 2 * hb(0) + .01, .018), (X(0) - .006, 0, zs(0) - .030), rb, r=.007))
    nose = H.around(lambda t: H.zq(t, zs(t) - .040), .86, .016, 14); L.append(sweep(resample(nose, .006), rrect(.036, .066, .014), rb, scale=lambda t: (lerp(.45, 1, ss(0, .10, min(t, 1 - t))), lerp(.32, 1, ss(0, .10, min(t, 1 - t)))), name='nose'))
    for p, s, u in frames(resample(nose, .021))[2:-2]: L.append(at(box((.007, .006, .058), m=rubber('#34373D'), r=.002), p + s * .019 - Vector((0, 0, .029)), (0, 0, math.atan2(s.y, s.x) + math.pi / 2)))
    hang_tyres(H, (.10, .24, .38, .52, .66), lambda t: H.zq(t, zs(t) - .050), L, .030, .019, out=.012, rail=.97)
    # deckhouse with rounded front, upper deck, wheelhouse with leaning windows
    def house(x0, x1, w, z0, h, m, n=5., lean=0., top=1.): f = lambda k, zz, l: [((x0 + x1) / 2 + l + (x1 - x0) / 2 * k * spow(math.cos(a), 2 / n), w / 2 * k * spow(math.sin(a), 2 / n), zz) for a in [i / 96 * TAU for i in range(96)]]; r = .006; return loft([f(lerp(1, top, 0), z0, 0), f(lerp(1, top, .9), z0 + h - r, lean * .9), f(lerp(1, top, .95) - .010, z0 + h - r * .3, lean * .95), f(top - .035, z0 + h, lean), f(.02, z0 + h, lean)], m, name='house', sm=50)
    z0 = zs(.45) - .026; L.append(house(X(.30), X(.78), .205, z0, .074, wh)); L.append(house(X(.285), X(.80), .225, z0 + .072, .007, org)); z1 = z0 + .078; L.append(house(X(.40), X(.75), .165, z1, .052, wh)); L.append(house(X(.385), X(.765), .185, z1 + .050, .006, org)); z2 = z1 + .055
    wx0, wx1, ww = X(.46), X(.72), .150; L.append(house(wx0, wx1, ww, z2, .028, wh)); L.append(house(wx0 + .001, wx1 - .001, ww - .002, z2 + .026, .050, gl, 5., .0, 1.07)); L.append(house(wx0 - .012, wx1 + .014, ww + .032, z2 + .074, .012, org)); L.append(house(wx0 + .004, wx1 - .004, ww + .004, z2 + .085, .005, wh))
    for i in range(18): a = i / 18 * TAU + .17; ca, sa = spow(math.cos(a), 2 / 5), spow(math.sin(a), 2 / 5); b = Vector(((wx0 + wx1) / 2 + (wx1 - wx0) / 2 * ca * 1.004, ww / 2 * sa * 1.004, z2 + .026)); t = Vector(((wx0 + wx1) / 2 + (wx1 - wx0) / 2 * ca * 1.068, ww / 2 * sa * 1.068, z2 + .075)); L.append(bar(b, t, .0055, .004, wh, r=.001, up=(math.cos(a), math.sin(a), 0)))
    for sd in (1, -1):
        for x in (X(.355), X(.530), X(.612), X(.694)): L += [at(cyl(.0095, .003, m=gl, r=.001, seg=32), (x, sd * .1015, z0 + .043), (-sd * math.pi / 2, 0, 0)), at(lathe([(.009, 0), (.0125, 0), (.0125, .0045), (.009, .0045)], org, 32), (x, sd * .1015, z0 + .043), (-sd * math.pi / 2, 0, 0))]
        L += [box((.030, .003, .055), (X(.44), sd * .1022, z0 + .007), wh, r=.003), box((.024, .004, .048), (X(.44), sd * .1025, z0 + .010), org, r=.003), box((.002, .004, .006), (X(.44) + .0088, sd * .1055, z0 + .026), st, r=.0006, seg=1), at(cyl(.0052, .0030, m=gl, r=.001, seg=28), (X(.44), sd * .1035, z0 + .045), (-sd * math.pi / 2, 0, 0)), at(lathe([(.0050, 0), (.0070, 0), (.0070, .0040), (.0050, .0040)], wh, 28), (X(.44), sd * .1035, z0 + .045), (-sd * math.pi / 2, 0, 0))]; L += [box((.026, .003, .020), (x, sd * .0825, z1 + .019), gl, r=.004) for x in (X(.48), X(.56), X(.64))]
        # twin funnels
        fx = X(.345); R = [[(fx + .026 * k * math.cos(a) - (zz - z1) * .16, sd * .060 + .019 * k * math.sin(a), zz) for a in [i / 40 * TAU for i in range(40)]] for zz, k in ((z1 - .004, 1.08), (z1 + .072, 1.), (z1 + .100, .97), (z1 + .102, .92))]; L.append(loft(R, org, name='funnel', sm=40)); R = [[(fx + .0268 * k * math.cos(a) - (zz - z1) * .16, sd * .060 + .0198 * k * math.sin(a), zz) for a in [i / 40 * TAU for i in range(40)]] for zz, k in ((z1 + .058, 1.0), (z1 + .061, 1.02), (z1 + .080, 1.0), (z1 + .083, .97))]; L.append(loft(R, wh, name='band', sm=40)); L.append(rod((fx - .015, sd * .060, z1 + .098), (fx - .022, sd * .060, z1 + .122), .0068, st, seg=24, r=.001))
        L += put(lifebuoy(.0165), (X(.60), sd * .1075, z0 + .052), (math.pi / 2, 0, 0)) if False else put(lifebuoy(.0150), (X(.515), sd * .1165, z1 + .022), (math.pi / 2, 0, 0))
    q = .108; L += railing([(X(.62), -q, z1), (X(.36), -q, z1), (X(.292), -q * .90, z1), (X(.292), q * .90, z1), (X(.36), q, z1), (X(.62), q, z1)], .032, st, .045, .0013, 2)
    # mast with lights, radar, monitors
    m0 = Vector(((wx0 + wx1) / 2 - .02, 0, z2 + .088)); L += [rod(m0, m0 + Vector((-.012, 0, .150)), .0065, wh, seg=24, top=.0035), rod(m0 + Vector((-.055, 0, 0)), m0 + Vector((-.008, 0, .095)), .0035, wh, seg=16), bar(m0 + Vector((-.006, -.045, .085)), m0 + Vector((-.006, .045, .085)), .0045, .005, wh), box((.010, .062, .007), m0 + Vector((.012, 0, .052)), wh, r=.003), bar(m0 + Vector((-.006, 0, .046)), m0 + Vector((.015, 0, .046)), .0080, .0045, wh, r=.0012), cyl(.0045, .0060, m0 + Vector((.012, 0, .0470)), rb, r=.001, seg=24)] + [blob(.0046, lamp(c, night_glow=16), sub=2, rough=0, loc=m0 + Vector(p)) for c, p in (('window_warm', (-.012, 0, .1545)), ('window_warm', (.0045, 0, .1185)), ('red', (-.006, .043, .0945)), ('leaf', (-.006, -.043, .0945)))] + [cyl(.0040, .0062, m0 + Vector((-.006, sy * .043, .0855)), rb, r=.001, seg=20) for sy in (1, -1)] + [bar(m0 + Vector((-.0095, 0, .1115)), m0 + Vector((.0085, 0, .1115)), .0050, .0034, wh, r=.001), bar(m0 + Vector((-.0090, 0, .1030)), m0 + Vector((.0040, 0, .1110)), .0030, .0030, wh, r=.0008), cyl(.0040, .0048, m0 + Vector((.0045, 0, .1115)), rb, r=.001, seg=20), cyl(.0042, .004, m0 + Vector((-.012, 0, .1475)), rb, r=.001, seg=20)]; L += [at(cyl(.008, .014, m=st, r=.003, seg=24), (wx1 - .012, y, z2 + .095), (0, math.pi / 2, 0)) for y in (-.045, .045)]
    # after deck: winch, tow hook, bitts, rope coil, hatch
    zd = zs(.15) - .019; wx = X(.235); L += [rod((wx, -.034, zd + .024), (wx, .034, zd + .024), .017, cloth('#B9C3A9'), seg=40, r=.003), tube([(wx + .0178 * math.cos(k * TAU / 16), -.032 + .064 * k / (16 * 14), zd + .024 + .0178 * math.sin(k * TAU / 16)) for k in range(16 * 14)], .0022, cloth('#D8C8A0'), smooth_path=False, seg=6)] + [at(cyl(.026, .005, m=org, r=.002, seg=48), (wx, y, zd + .024), (math.pi / 2, 0, 0)) for y in (-.034, .039)] + [box((.040, .010, .026), (wx, y, zd), st, r=.003) for y in (-.048, .048)]
    L += [tube([(X(.12), -.060, zd), (X(.12), -.060, zd + .044), (X(.12), .060, zd + .044), (X(.12), .060, zd)], .0055, st, smooth_path=False, seg=16)]; [bollard(X(t), sd * .095, zd, L, st, 1.5) for t in (.06, .20) for sd in (1, -1)]; bollard(X(.885), .028, zs(.885) - .020, L, st, 1.5); bollard(X(.885), -.028, zs(.885) - .020, L, st, 1.5)
    L.append(tube([(X(.055) + (.022 - .003 * (k // 16)) * math.cos(k / 16 * TAU), (.022 - .003 * (k // 16)) * math.sin(k / 16 * TAU), zd + .002 + .0010 * (k / 16)) for k in range(16 * 4)], .0024, cloth('#D8C8A0'), smooth_path=False, seg=8)); return bake([o for o in L if o], 'tug')

PART = os.environ.get('PART', '')
def build():
    if PART in ('bumboat', 'tug', 'sailboat', 'ship'): O = dict(bumboat=lambda: [bumboat('green'), at(bumboat('red'), (0, .42, 0))], tug=lambda: [tug()], sailboat=lambda: [sailboat()], ship=container_ship)[PART](); return O
    g = bumboat('green'); r = bumboat('red'); s = container_ship(); b = sailboat(); t = tug(); at(g, (-.85, -.75, 0)); at(r, (.25, -.78, 0)); at(t, (1.72, -.42, 0), (0, 0, .30)); at(b, (1.15, -1.02, 0), (0, 0, .15)); return [g, r, b, t] + s
REVIEW = dict(views=((-24, 20), (32, 22), (150, 20), (0, 62)), close=[(26, 9, .19, (.255, .25, .20)), (48, 9, .22, (.72, .72, .26)), (-30, 16, .24, (.20, .72, .45)), (24, 12, .25, (.86, .60, .30)), (-30, 14, .28, (.745, .12, .33))])
if PART == 'draft': REVIEW = dict(REVIEW, views=((-24, 20), (32, 22)), res=(800, 600), samples=20, night=False)
if PART == 'bumboat': REVIEW = dict(views=((28, 14), (-30, 26)), close=[(38, 8, .42, (.88, .1, .42)), (-20, 10, .4, (.4, .1, .5))])
if PART == 'ship': REVIEW = dict(views=((38, 14), (-40, 22)), close=[(48, 6, .26, (.94, .4, .18)), (-35, 16, .3, (.22, .5, .6))])
if PART in ('tug', 'sailboat'): REVIEW = dict(views=((36, 14), (-40, 22)), close=[(30, 10, .5, (.7, .3, .45))])
