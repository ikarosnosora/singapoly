"""Singapore Botanic Gardens, 2.0 x 1.6. Bandstand on its green mound at the left, Swan Lake at the right, palm valley behind, orchids in front.

What makes it recognisable (refs/claude/botanic):
 1 the Bandstand: white octagon under a tall eight-sided roof of grey-brown shingles with a deep white fascia and a small spike
 2 its walls are white square trellis: two narrow lattice panels at every corner, open in the middle, low balustrade below, lattice frieze above
 3 it stands on a round grass mound ringed by clipped hedges in steps
 4 Swan Lake: still green water, one small island with a dense clump of slender palms leaning out over the water in all directions
 5 a bronze flight of swans rising from the lake, two white swans on the water
 6 palm valley: open lawn with royal palms and fan palms standing in groups
 7 orchid garden: golden arches of yellow orchids over a path, beds of orchid spikes
 8 a wide clear path runs all the way across the front (WALK) for the junglefowl and the monitor lizard; nothing is planted on it"""
from kit import *
import plants
from plants import Plant, ramped, spline, polar, unit, species, frond, UP
from gardens import sweep, turn, smoothloop, lantern, scatter_turf, bulb, edged, paving, wash, lawn as flock
G = .05                                                                                     # height of the lawn
WALK = [(-1.02, -.30), (-.70, -.33), (-.36, -.27), (-.06, -.33), (.18, -.52), (.48, -.62), (.76, -.60), (1.02, -.52)]      # centre line of the clear path, .15 wide, surface at z = G + .007
plants.STOPS.update(orchid=['#5E2C6B', '#8E4A9C', '#B277BE', '#D0A6D6', '#EBD6EC'], lemon=['#D9A21C', '#F0C62E', '#F8DC52', '#FBE98C', '#FEF5C4'], shingle=['#4E4640', '#6C6259', '#857A6F', '#9F9488', '#B8AEA2'], bronze=['#33291F', '#54412C', '#7B5F3E', '#A08156', '#C2A678'])
def patina():
    """old bronze: brown metal where it is touched by weather and light, blue-green verdigris in the hollows and in patches on top"""
    m = ramped('bronze', 'bark', rough=.40, metal=.80, bump=.12, bump_scale=70, ao=.3, ao_dist=.02)
    if m.get('patina'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; b = [q for q in n if q.type == 'BSDF_PRINCIPLED'][0]; src = b.inputs['Base Color'].links[0].from_socket; tc = n.new('ShaderNodeTexCoord'); a = n.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 34; a.inputs['Detail'].default_value = 5; l.new(tc.outputs['Object'], a.inputs['Vector']); g = n.new('ShaderNodeNewGeometry'); z = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'], z.inputs[0]); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = .10; l.new(z.outputs[2], q.inputs[0]); l.new(a.outputs[0], q.inputs[2])
    r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; [setattr(r.inputs[i + 1], 'default_value', v) for i, v in enumerate((.46, .68, 0., .82))]; l.new(q.outputs[0], r.inputs[0]); x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; s = [k for k in x.inputs if k.enabled]; l.new(r.outputs[0], s[0]); l.new(src, s[1]); s[2].default_value = rgba('#6FA392'); l.new([k for k in x.outputs if k.enabled][0], b.inputs['Base Color']); mt = n.new('ShaderNodeMapRange'); mt.inputs[3].default_value = .80; mt.inputs[4].default_value = .10; l.new(r.outputs[0], mt.inputs[0]); l.new(mt.outputs[0], b.inputs['Metallic']); m['patina'] = 1; return m

def white(): return wash(mat('garden-white', 'white', rough=.36, coat=.35, ao=.42, ao_dist=.06), '#FFD9A0', .17, .24, .02, .35, .5)      # after dark the whole pavilion is lit, brightest under the eave
def bandstand():
    """white trellis octagon, .46 tall, roof .47 across. Origin on the ground, an open side faces -y"""
    P = Plant(9); r = P.r; w = P.m(white()); stone = P.m(clay('stone')); sh = P.m(ramped('shingle', 'bark', rough=.78, bump=.25)); floor = P.m(clay('#D8C7A8')); R = .172; cor = lambda i, q=1., z=0: polar(TAU * (i + .5) / 8 - math.pi / 2, 0) * R * q + UP * z
    bar = lambda a, b, t, m=w, d=None: P.bar(a, b, t, m, d)
    def tier(prof, m):                  # octagonal lathe: flat sides, softened corners and edges
        pr = [Vector((q * R, z)) for q, z in prof]; eg = [Vector((b.y - a.y, a.x - b.x)) for a, b in zip(pr, pr[1:])]; eg = [eg[0]] + eg + [eg[-1]]; nm = [(a * a.length + b * b.length).normalized() for a, b in zip(eg, eg[1:])]; prev = None
        for (q, z), k in zip(prof, nm):
            row = []
            for i in range(8):
                a, b = cor(i - 1, q, z), cor(i, q, z); o = unit(Vector((*((a + b) / 2).xy, 0))); g = min(.06, .0022 / max(1e-6, (b - a).length)); row += [P.v(a.lerp(b, x), .5, o * k.x + UP * k.y) for x in (g, 1 - g)]
            if prev: [P.f(prev[i], prev[(i + 1) % 16], row[(i + 1) % 16], row[i], m=m) for i in range(16)]
            prev = row
        return [P.v(P.V[i], .5, UP) for i in prev]
    P.f(*tier([(1.20, 0), (1.20, .014), (1.19, .018), (1.10, .018), (1.10, .034), (1.09, .038)], stone), m=floor); f0 = .038; top = .222
    for k in range(3): bar(Vector((-.045, -R * .924 * 1.12 - .012 * k, f0 - .008 - .012 * k)), Vector((.045, -R * .924 * 1.12 - .012 * k, f0 - .008 - .012 * k)), .007, stone)
    for i in range(8):
        a, b = cor(i - 1), cor(i); d = (b - a); e = unit(d); n = unit(cor(i - 1) + cor(i)); L = d.length; bar(b + UP * f0, b + UP * top, .0062, d=n); bar(a + UP * (top - .004), b + UP * (top - .004), .0055)          # posts and head beam
        for z in (top - .030,): bar(a + UP * z, b + UP * z, .0030)
        for j in range(1, 15): bar(a + d * j / 15 + UP * (top - .030), a + d * j / 15 + UP * top, .0018, d=n)                                 # lattice frieze
        bar(a + UP * (top - .016), b + UP * (top - .016), .0018)
        for s in (0, 1):                # the two trellis panels of this side
            p0 = a if s == 0 else b; q = e if s == 0 else -e; wd = L * .245; [bar(p0 + q * wd * x + UP * f0, p0 + q * wd * x + UP * (top - .030), .0021 if x < 1 else .0036, d=n) for x in (.33, .66, 1)]; [bar(p0 + UP * z + n * .0008, p0 + q * wd + UP * z + n * .0008, .0021) for z in [f0 + .012 + (top - .046 - f0) * j / 10 for j in range(11)]]
        if i:                           # balustrade, open at the front side
            p0, p1 = a + d * .245, a + d * .755; bar(p0 + UP * (f0 + .042), p1 + UP * (f0 + .042), .0032); bar(p0 + UP * (f0 + .008), p1 + UP * (f0 + .008), .0024); [bar(p0.lerp(p1, j / 9) + UP * (f0 + .008), p0.lerp(p1, j / 9) + UP * (f0 + .042), .0017, d=n) for j in range(1, 9)]
    # eave: flat white soffit, deep fascia, then shingles laid one by one in overlapping courses
    ev = 1.40; ze = top + .010; tier([(.2, top + .004), (1.02, top + .004), (1.04, top + .001), (ev, ze - .004), (ev * 1.012, ze - .003), (ev * 1.012, ze + .017), (ev * .99, ze + .021), (ev * .9, ze + .024)], w); zr = ze + .020; H = .225; nc = 15; rq = lambda t: ev * 1.03 * (1 - t) ** 1.06 * (1 - .05 * math.sin(math.pi * t)); core = tier([(rq(t) * .965, zr + H * t) for t in [j / 10 for j in range(10)]] + [(.012, zr + H * .985)], sh)
    for i in range(8):
        for c in range(nc):
            t0, t1 = c / nc, min(.985, (c + 1.35) / nc); A0, B0, A1, B1 = cor(i - 1, rq(t0), zr + H * t0), cor(i, rq(t0), zr + H * t0), cor(i - 1, rq(t1), zr + H * t1), cor(i, rq(t1), zr + H * t1); n = unit((B0 - A0).cross(A1 - A0)); n = n if n.z > 0 else -n; k = max(1, round((B0 - A0).length / .0165)); o = (c % 2) * .5
            for j in range(-1, k + 1):
                x0, x1 = max(0, (j + o) / k + .012), min(1, (j + 1 + o) / k - .012)
                if x1 - x0 < .02: continue
                s = .46 + r.uniform(-.22, .24) - .10 * t0; lift = n * (.0042 + r.uniform(0, .0012)); q = [A0.lerp(B0, x0) + lift, A0.lerp(B0, x1) + lift, A1.lerp(B1, x1) + n * .0006, A1.lerp(B1, x0) + n * .0006]; v = [P.v(p, s) for p in q] + [P.v(p - lift * 1.2, s - .25) for p in q[:2]]; P.f(v[0], v[1], v[2], v[3], m=sh); P.f(v[4], v[5], v[1], v[0], m=sh); P.f(v[0], v[3], v[4], m=sh); P.f(v[5], v[2], v[1], m=sh)
        P.limb([cor(i, rq(t), zr + H * t + .003) for t in [j / 10 * .985 for j in range(11)]], [.0040] * 11, sh, 6, .62)
    a = zr + H; P.limb([UP * (a - .008), UP * (a + .004), UP * (a + .008), UP * (a + .030)], [.0085, .0070, .0032, .0010], sh, 12, .35); P.ball(UP * (a + .010), .0055, .4, sh, 10, 6)
    lp, le = P.m(bulb(48)), P.m(bulb(16)); P.ball(UP * (top - .012), .013, .5, lp, 18, 10); [P.ball(cor(i, .62, top - .006), .0058, .5, lp, 12, 8) for i in range(8)]; ring = lambda q, z: [cor(i, q, z) for i in range(9)]; [P.limb([a.lerp(b, .02), a.lerp(b, .98)], [.0022] * 2, le, 6, .5) for q, z in ((1.24, top + .0015),) for a, b in zip(ring(q, z), ring(q, z)[1:])]      # warm line under the eave
    for x in (-.075, .075): [bar(Vector((x, y, f0 + .030)), Vector((x, y + .10, f0 + .030)), .004) for y in (-.05,)]; bar(Vector((x, -.03, f0)), Vector((x, -.03, f0 + .03)), .003); bar(Vector((x, .03, f0)), Vector((x, .03, f0 + .03)), .003)
    return link(bpy.data.objects.new('bandstand', P.done('bandstand')))

@species
def nibung(v=0):
    """clump of slender water palms leaning outward, .62 tall: the island in Swan Lake"""
    P = Plant(400 + v); r = P.r; b = P.m(ramped('bark', 'bark', bump=.1)); lf = P.m(ramped('palm')); st = P.m(ramped('fresh', 'bark', bump=0, rough=.4)); n = 12
    for i in range(n):
        q = (i + .5) / n; a = i * 2.39996 + .4; far = .03 + .235 * q ** 1.35; H = .56 - .20 * q + r.uniform(-.03, .03); o = polar(a, 0) * (.018 + .045 * math.sqrt(q)); C = spline([o - UP * .01, o + polar(a, 0) * far * .30 + UP * H * .38, o + polar(a, 0) * far * .72 + UP * H * .78, o + polar(a, 0) * far * 1.05 + UP * H], 10); P.limb(C, [.0062 - .0002 * j + (.0006 if j % 2 else 0) for j in range(11)], b, 6, .58, cap=False); T, ax = C[-1], unit(C[-1] - C[-2]); P.limb([T - ax * .004, T + ax * .015, T + ax * .035], [.0070, .0078, .003], st, 7, .6)
        for k in range(8): z = (k + .5) / 8; frond(P, T + ax * .028, k * 2.39996 + i, 1.05 - 1.25 * z, .125 * r.uniform(.92, 1.08), 1.2 + .35 * z, lf, st, 15, .36, .056, .45, .62 - .20 * z, seg=4, bare=.16, keel=0)
    return P
def blossom(P, p, o, s, m, core, shade=.58):
    """one orchid flower looking along o: three sepals, two broad petals, a small dark lip with its own tongue"""
    r = P.r; o = unit(o); x = unit(o.cross(UP) if abs(o.z) < .95 else o.orthogonal()); y = x.cross(o); sh = shade + r.uniform(-.10, .10); D = lambda t, k=.22: x * math.cos(t) + y * math.sin(t) + o * k
    for t in (math.pi / 2, math.pi * 1.18, math.pi * 1.82): P.oval(p, D(t), o, s, s * .52, sh, m, cup=.15, bend=.18)
    for t in (.30, math.pi - .30): P.oval(p + o * s * .10, D(t), o, s * 1.02, s * .88, sh + .08, m, cup=.12, bend=.22)
    P.oval(p + o * s * .22, o * .7 - y * .8, y + o, s * .62, s * .48, .28, core, bend=.35); P.oval(p + o * s * .2, o + y * .25, y, s * .34, s * .26, .55, core)
@species
def orchid(c='orchid', v=0):
    """orchid plant, .10 tall: strap leaves and six arching spikes that lean every way, big open flowers low on the spike, buds at the end. c = 'orchid', 'magenta', 'frangi' (white), 'lemon'"""
    P = Plant(420 + v); r = P.r; lf = P.m(ramped('fresh')); m = P.m(ramped(c, 'petal')); core = P.m(ramped('magenta' if c != 'magenta' else 'lemon', 'petal'))
    for i in range(15): a = i * 2.39996; L = r.uniform(.044, .068); d = polar(a, 1.05 - .05 * i); P.blade([d * L * t - UP * L * .35 * t * t for t in (0, .25, .55, .82, 1)], [.004, .0068, .0070, .0046, 0], UP, .38 + .012 * i, lf, fold=.4)
    for k in range(6):
        a = k * 2.39996 + v * .9; lean = (.18, .55, .95, .35, .75, 1.10)[k]; H = r.uniform(.080, .104) * (1 - .16 * lean); o = polar(a, 0); C = spline([Vector((0, 0, 0)), o * .010 + UP * H * .50, o * (.012 + .020 * lean) + UP * H * .88, o * (.016 + .046 * lean) + UP * H * (1.04 - .22 * lean)], 9); P.limb(C, [.0014 - .00007 * i for i in range(10)], lf, 3, .6, cap=False); big = r.uniform(.88, 1.18)
        for i in range(8):
            u = 3 + i * 6 / 8; q = int(u); p = C[q].lerp(C[min(9, q + 1)], u - q); f = unit(polar(a + (-1) ** i * r.uniform(.5, 1.3), r.uniform(.05, .45) + (.75 if i % 3 == 2 else 0))); s = .0128 * big * (1.08 - .07 * i); w = p + f * .0045
            if i < 7: blossom(P, w, f, s, m, core)
            else: P.ball(p + UP * .002, .0026, .55, m, 6, 5, 1.3)
    return P
def swan(m_, beak):
    """swimming mute swan, .09 long, facing +x: body, breast and neck are one skin, the folded wings lie on the back in three rows of round feathers"""
    P = Plant(3); w, b, k = P.m(m_), P.m(beak), P.m(mat('swan-black', '#1D1C1F', rough=.35, ao=0)); body = [(-.0475, .0215, .0016), (-.040, .0190, .0050), (-.030, .0165, .0095), (-.014, .0145, .0132), (.004, .0140, .0140), (.018, .0158, .0118), (.027, .0200, .0078)]; B = spline([(x, 0, z) for x, z, _ in body], 26); rb = [max(.0012, q.x) for q in spline([(a, 0, 0) for _, _, a in body], 26)]
    N = spline([(.014, 0, .0165), (.0255, 0, .0235), (.0312, 0, .0345), (.0290, 0, .0465), (.0262, 0, .0565), (.0292, 0, .0655), (.0365, 0, .0675), (.0415, 0, .0655)], 28); rn = [q.x for q in spline([(a, 0, 0) for a in (.0105, .0074, .0053, .0043, .0039, .0045, .0050, .0036)], 28)]; v0 = len(P.V); P.fuse([(B, rb), (N, rn)], w, .00105, 10 ** 6, lambda p, n: .5, 7)
    wide = lambda z: 1 + .24 * max(0, min(1, (.036 - z) / .016)); P.V[v0:] = [(x, y * wide(z), z) for x, y, z in P.V[v0:]]          # broader than deep, the neck stays round
    P.limb(spline([(.0400, 0, .0660), (.0445, 0, .0647), (.0490, 0, .0628), (.0525, 0, .0612)], 8), [.0029, .0029, .0027, .0025, .0023, .0021, .0018, .0014, .0008], b, 14, .5); P.ball(Vector((.0422, 0, .0683)), .0021, .5, k, 14, 10); P.limb([Vector((.0385, 0, .0667)), Vector((.0412, 0, .0659)), Vector((.0428, 0, .0653))], [.0041, .0040, .0031], k, 16, .5); [P.ball(Vector((.0378, s * .0040, .0683)), .0008, .5, k, 8, 6) for s in (-1, 1)]
    def back(x):           # height of the spine and size of the body at x
        q = min(range(len(B)), key=lambda i: abs(B[i].x - x)); return B[q].z, rb[q]
    for s in (-1, 1):      # one full, rounded wing per side: it swells out of the body and closes behind, in front of the tail
        lo = lambda u: .01 + .16 * u ** 2; hi = lambda u: 1.72 - .95 * u ** 1.6; X = lambda u: .0185 - .0540 * u
        def skin(u, v, h=0.):  # u shoulder to tip, v top edge to lower edge
            z, R = back(X(u)); R = max(R, .0125 * (1 - u) ** .4 if u > .4 else 0); f = lo(u) + (hi(u) - lo(u)) * v; e = .0036 * (math.sin(math.pi * v) ** .45) * (math.sin(math.pi * min(1, .06 + .94 * (1 - (1 - u) ** 3))) ** .4 if u < .999 else 0) + h; return Vector((X(u), s * (R * 1.24 + e) * math.sin(f), z + .0004 + (R + e) * math.cos(f) + .0010 * u * u))
        G = [[P.v(skin(i / 26, j / 14), .5) for j in range(15)] for i in range(27)]; [P.f(G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1], m=w) for i in range(26) for j in range(14)]
        for u0, n, L, W, h in ((.26, 7, .0130, .0068, .0006), (.45, 6, .0155, .0070, .0009), (.63, 5, .0185, .0068, .0012)):
            for i in range(n): v = .13 + .80 * (i + .5) / n; p = skin(u0, v, h); q = skin(min(.98, u0 + .22), v * .94 + .03, h); a = skin(u0, min(1, v + .06), h) - skin(u0, v - .06, h); nn = a.cross(q - p); nn = nn if nn.y * s > 0 or nn.z > 0 else -nn; P.broad(p, q - p + unit(nn) * .0009, nn, L, W, .5, w, bend=.05, fold=.10, tip=0, fine=True)
    for i in range(5): P.broad(Vector((-.036, (i - 2) * .0030, .0215 - .0006 * abs(i - 2))), Vector((-1, (i - 2) * .16, .14)), UP, .0150 - .0012 * abs(i - 2), .0058, .5, w, bend=-.05, fold=.12, tip=0, fine=True)          # tail
    return link(bpy.data.objects.new('swan', P.done('swan')))
def flight():
    """bronze swans rising from a rock in one turning flight. Nothing holds them but each other: a raised wing tip carries the next bird"""
    P = Plant(12); m = P.m(patina()); r = P.r; B = Plant(13); B.m(patina()); sh = lambda p, n: .46 + .16 * n.z + .10 * noise.noise(p * 90)
    B.fuse([(spline([(-.040, 0, -.001), (-.028, 0, .000), (-.012, 0, .001), (.006, 0, .002), (.019, 0, .004), (.028, 0, .0075)], 16), [q.x for q in spline([(a, 0, 0) for a in (.0030, .0068, .0108, .0118, .0088, .0052)], 16)]), (spline([(.016, 0, .0035), (.030, 0, .0085), (.046, 0, .0165), (.062, 0, .0235), (.069, 0, .0245), (.075, 0, .0232)], 18), [q.x for q in spline([(a, 0, 0) for a in (.0078, .0048, .0037, .0036, .0049, .0034)], 18)])], 0, .0013, 5200, sh, 5)
    B.limb([Vector((.0740, 0, .0236)), Vector((.0800, 0, .0222)), Vector((.0860, 0, .0200))], [.0027, .0021, .0008], 0, 10, .62); [B.ball(Vector((.0715, s * .0044, .0262)), .0009, .2, 0, 8, 5) for s in (-1, 1)]
    for i in range(7): B.broad(Vector((-.030, (i - 3) * .0024, .001)), Vector((-1, (i - 3) * .17, .06)), UP, .026 - .0013 * abs(i - 3), .0078, .5 + .05 * (i % 2), 0, bend=.05, fold=.12, fine=True)          # spread tail
    for s in (-1, 1):
        [B.limb(spline([(-.010, s * .004, -.006), (-.026, s * .0045, -.0095), (-.040, s * .0045, -.0085)], 6), [.0021, .0019, .0017, .0015, .0013, .0015, .0010], 0, 7, .4)]      # legs trailing
        W = spline([(.012, s * .004, .0065), (.0165, s * .020, .0150), (.0175, s * .036, .0265), (.0080, s * .051, .0385), (-.0060, s * .062, .0490)], 24); prev = None      # leading edge: shoulder, elbow, wrist, tip
        for i, p in enumerate(W):
            u = i / 24; d = unit(W[min(24, i + 1)] - W[max(0, i - 1)]); bk = unit(Vector((-1, s * (.05 + .55 * u), .10 + .30 * u))); bk = unit(bk - d * bk.dot(d) * .7); up = d.cross(bk) * -s; up = up if up.z > 0 else -up; ch = .030 * (1 - .55 * u ** 2.2); th = .0030 * (1 - .72 * u); row = []
            for q in range(12): a = q / 12 * TAU; x = .5 - .5 * math.cos(a); row.append(B.v(p + bk * ch * x + up * (th * math.sin(a) * (1 - x) ** .55 - .10 * ch * x * x), .52 + .12 * math.sin(a)))
            if prev: [B.f(prev[q], prev[(q + 1) % 12], row[(q + 1) % 12], row[q], m=0) for q in range(12)]
            else: B.f(*row, m=0)
            prev = row
        B.f(*prev, m=0)
        for n, u0, u1, L0, L1, back, h in ((8, .06, .52, .026, .032, .62, .0004), (9, .52, .985, .034, .031, .50, .0002), (9, .08, .80, .017, .018, .22, .0022)):      # long feathers behind the arm, a hand of primaries, a row of coverts on top
            for i in range(n):
                q = i / (n - 1); u = u0 + (u1 - u0) * q; x = u * 24; e = int(min(23, x)); p = W[e].lerp(W[e + 1], x - e); d = unit(W[min(24, e + 1)] - W[max(0, e - 1)]); bk = unit(Vector((-1, s * (.05 + .55 * u), .10 + .30 * u))); bk = unit(bk - d * bk.dot(d) * .7); up = d.cross(bk) * -s; up = up if up.z > 0 else -up; ch = .030 * (1 - .55 * u ** 2.2); far = unit(bk + d * (.10 + 1.15 * max(0, u - .5) * 1.6)); B.broad(p + bk * ch * back + up * (h + .0003 * (i % 2)), far - UP * .10, up, (L0 + (L1 - L0) * q), .0088 - .0012 * q, .50 + r.uniform(-.06, .10), 0, bend=.16, fold=.14, fine=True)
    prop = Vector((-.013, 0, -.0112)); tip = lambda M, s: M @ Vector((.0040, s * .0555, .0425)); at_ = Vector((.004, -.002, .0315)); head = .35
    for i, (pitch, k, s) in enumerate(((-.30, 1., 1), (-.46, .94, 1), (-.62, .88, 1))):
        R3 = Matrix.Rotation(head, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'Y') @ Matrix.Scale(k, 4); M = Matrix.Translation(at_ - R3 @ prop) @ R3; o = len(P.V); P.V += [tuple(M @ Vector(p)) for p in B.V]; P.S += [x + r.uniform(-.0, .0) for x in B.S]; P.N += [(0, 0, 0)] * len(B.V); P.F += [tuple(o + q for q in f) for f in B.F]; P.M += [m] * len(B.F); at_ = tip(M, s); head += 2.05
    P.core(Vector((0, 0, .004)), (.052, .044, .020), .42, m, 5, .16); P.core(Vector((.006, -.003, .016)), (.030, .027, .016), .46, m, 5, .14)
    return link(bpy.data.objects.new('swan-flight', P.done('swan-flight')))
def bench():
    """wooden park bench, .12 wide, facing -y"""
    P = Plant(4); wd = P.m(paint('wood', rough=.5, var=.2)); ir = P.m(paint('ink', rough=.45))
    slab = lambda c, s, m: P.bar(c - Vector((s[0] / 2, 0, 0)), c + Vector((s[0] / 2, 0, 0)), s[1] / 2, m, u=s[2] / 2)
    for k in range(4): slab(Vector((0, -.018 + .0115 * k, .030)), (.120, .0095, .0040), wd)
    for k in range(3): slab(Vector((0, .0235 + .0022 * k, .040 + .0115 * k)), (.120, .0040, .0095), wd)
    for x in (-.050, .050): P.limb(spline([(x, -.020, 0), (x, -.021, .030), (x, -.020, .047), (x, .004, .049), (x, .022, .046)], 10), [.0024] * 11, ir, 7, .5); P.limb(spline([(x, .020, 0), (x, .018, .028), (x, .027, .068)], 8), [.0024] * 9, ir, 7, .5)
    return link(bpy.data.objects.new('bench', P.done('bench')))

LAKE = [(.13, -.16), (.31, -.345), (.61, -.42), (.86, -.29), (.91, -.02), (.79, .19), (.53, .245), (.32, .155), (.18, .04)]; MOUND = (-.46, .16); ISLE = (.55, -.06); HILL = .085
BANKS = [(-.085, .585, .235, .175, .040), (.66, .565, .315, .190, .045)]          # the two sides of palm valley: x, y, half length, half width, height. The lawn between them runs straight back
def ribbon(pts, w, z, name, inn, others=()): P = Plant(1); edged(P, [p + UP * z for p in spline([(x, y, 0) for x, y in pts], 160)], w, [(x * .998, y * .998) for x, y in inn], others); return link(bpy.data.objects.new(name, P.done(name)))
def swell(q): return .5 + .5 * math.cos(math.pi * max(0, min(1, (q - .30) / .70)))
def lawn_height(x, y): q = min(1, math.hypot(x - MOUND[0], y - MOUND[1]) / .43); return max([G + HILL * (.5 + .5 * math.cos(math.pi * max(0, (q - .42) / .58)))] + [G + h * swell(math.hypot((x - a) / c, (y - b) / d)) for a, b, c, d, h in BANKS])
def build():
    O = []; r = random.Random(8); edge = smoothloop([(-.98, -.50), (-.70, -.76), (-.20, -.78), (.30, -.79), (.80, -.77), (.99, -.45), (.99, .10), (.96, .58), (.66, .78), (.10, .79), (-.50, .79), (-.92, .68), (-1.0, .20)]); inn = [(x * .985, y * .982) for x, y in edge]; lake = smoothloop(LAKE, 120); grass = flock()
    O.append(prism(edge, .036, clay('stone'), r=.010, name='site')); O.append(prism(inn, G, grass, r=.008, name='lawn'))
    N = 40; O.append(lathe([(0, G - .01)] + [(.43 * (1 - j / N), lawn_height(MOUND[0], MOUND[1] - .43 * (1 - j / N))) for j in range(N + 1)], grass, 96, (*MOUND, 0), name='mound'))
    for a, b, c, d, h in BANKS: O.append(at(lathe([(0, -.01)] + [(1 - j / N, h * swell(1 - j / N) - .0006) for j in range(N + 1)], grass, 96, name='bank'), (a, b, G), scale=(c, d, 1)))
    # water, stone kerb, island
    pond = mat('swan-lake', '#4C8577', rough=.045, coat=1, coat_rough=.02, spec=.7, ao=0, bump=.05, bump_scale=14); O.append(prism(lake, .003, pond, (0, 0, G), r=0, name='water')); P = Plant(2); sweep(P, [Vector((x, y, G)) for x, y in lake], [(-.012, -.01), (.014, -.01), (.014, .007), (.010, .011), (-.008, .011), (-.012, .007)], P.m(clay('stone')), .5, True); O.append(link(bpy.data.objects.new('kerb', P.done('kerb'))))
    O.append(lathe([(0, 0), (.150, 0), (.150, .010), (.140, .018), (.09, .028), (0, .034)], grass, 72, (*ISLE, G), name='island')); O.append(at(nibung(0), (*ISLE, G + .026)))
    for i in range(9): a = i / 9 * TAU; O.append(at(plants.shrub(0 if i % 3 else 2), (ISLE[0] + .105 * math.cos(a), ISLE[1] + .105 * math.sin(a), G + .012), (0, 0, i * 1.3), .46 + .06 * (i % 2)))
    # bandstand on the mound: hedges in two steps, flowers between them, open toward the path
    bx, by = MOUND; top = G + HILL; O.append(at(bandstand(), (bx, by, top - .006)))
    for q, n, w, h in ((.262, 15, .040, .050), (.360, 21, .034, .036)):
        for i in range(n):
            a = -math.pi / 2 + (i + .5) / n * TAU
            if abs((a + math.pi / 2 + math.pi) % TAU - math.pi) < .20 + .045 / q: continue
            o = plants.hedge(round(TAU * q / n * 1.02, 3), w, h, .58); x, y = bx + q * math.cos(a), by + q * math.sin(a); O.append(at(o, (x, y, lawn_height(x, y) - .004), (0, 0, a + math.pi / 2)))
    for i in range(26):
        a = -math.pi / 2 + .42 + (TAU - .84) * i / 25; x, y = bx + .312 * math.cos(a), by + .312 * math.sin(a); O.append(at(plants.shrub(1) if i % 3 == 0 else plants.grass(0) if i % 3 == 1 else orchid('lemon', i % 2), (x, y, lawn_height(x, y) - .003), (0, 0, i * 1.7), (.34, .62, .55)[i % 3]))
    # paths: the clear one across the front, a short one up to the bandstand, one through the orchid arches that starts on a small round terrace
    arch = [(-.690, -.655), (-.678, -.58), (-.655, -.50), (-.625, -.42), (-.605, -.33)]; hx = lambda t: (bx + .02 * math.sin(t * 3), -.27 + (by - .195 + .27) * t); pts = [Vector((*hx(t), max(G, lawn_height(*hx(t))) - .0010)) for t in [j / 60 for j in range(61)]]; flat = [(x * 1.5, y * 1.5) for x, y in inn]
    WK, AR = [spline([(x, y, 0) for x, y in q], 160) for q in (WALK, arch)]; terrace = Vector((*arch[0], 0)); O.append(ribbon(WALK, .075, G, 'walk', inn, [(pts, .038), (AR, .036)])); P = Plant(1); edged(P, pts, .038, flat, [(WK, .075)]); O.append(link(bpy.data.objects.new('path-up', P.done('path-up')))); O.append(ribbon(arch, .036, G - .0012, 'path-orchid', inn, [(WK, .075), ([terrace], .054)])); O.append(lathe([(0, G - .01), (.054, G - .01), (.054, G + .0065), (0, G + .0065)], paving(), 64, (*arch[0], 0), name='terrace')); O.append(lathe([(.050, G), (.059, G), (.059, G + .0090), (.057, G + .0110), (.052, G + .0110), (.050, G + .0090)], clay('stone'), 64, (*arch[0], 0), name='terrace-edge'))
    C = spline([(x, y, 0) for x, y in arch], 60); P = Plant(31); q = P.r; gold = P.m(paint('#C08A2E', coat=.4, rough=.35)); lem = P.m(ramped('lemon', 'petal', tag='arch', ao=.10, ao_dist=.03)); lf = P.m(ramped('fresh')); lip = P.m(ramped('croton'))
    for j in (11, 25, 39):       # golden arches, seen face on from the front: clean feet, then leaves, then orchids hanging in chains outward and down
        c = C[j]; d = unit(C[j + 1] - C[j - 1]); a = unit(d.cross(UP)); g = lambda t, k=1.: c + a * .062 * k * math.cos(t) + UP * (G + .055 + .105 * k * math.sin(t)); A = [c + a * .062 + UP * G] + [g(math.pi * i / 20) for i in range(21)] + [c - a * .062 + UP * G]; [P.limb([p + d * s * .010 for p in A], [.0026] * 23, gold, 8, .5) for s in (-1, 1)]; [P.limb([p - d * .010, p + d * .010], [.0016] * 2, gold, 6, .5) for p in A[1:-1:2]]
        for s in (-1, 1): P.limb([g(math.pi * (.02 + .96 * i / 30), 1.02) + d * .012 * math.sin(i * .9 + s * 1.57) for i in range(31)], [.0012] * 31, lf, 4, .35)      # the vine, wound round the two hoops
        for i in range(170): t = math.pi * q.uniform(.02, .98); n = a * math.cos(t) + UP * math.sin(t); s = q.choice((-1, 1)); P.oval(g(t, q.uniform(1.02, 1.10)) + d * s * q.uniform(.002, .014), unit(n * q.uniform(.2, 1.) + d * s * q.uniform(.2, 1.) + a * q.uniform(-.7, .7) - UP * .25), n + d * s * .5, q.uniform(.022, .031), .0100, .50 + q.uniform(-.14, .16), lf, sharp=True, bend=.3)
        for i in range(20):        # chains of flowers
            t = math.pi * (.05 + .90 * ((i * .61803) % 1)); n = a * math.cos(t) + UP * math.sin(t); s = (-1) ** i; o = unit(n * q.uniform(.5, 1.) + d * s * q.uniform(.5, 1.1)); p = g(t, 1.03) + d * s * .010; L = q.uniform(.026, .040); V = spline([p, p + o * L * .45 + UP * .002, p + o * L * .72 - UP * L * .42, p + o * L * .80 - UP * L * .95], 8); P.limb(V, [.0008] * 9, lf, 3, .5, cap=False)
            for k in range(6): u = 1.4 + k * 1.25; e = min(7, int(u)); w = V[e].lerp(V[e + 1], u - e); f = unit(o + a * q.uniform(-.7, .7) + d * q.uniform(-.4, .4) + UP * q.uniform(-.25, .2)); blossom(P, w + f * .0025, f, .0112 * (1.06 - .07 * k), lem, lip, .60)
    O.append(link(bpy.data.objects.new('orchid-arches', P.done('orchid-arches'))))
    near = lambda x, y, L, d: any(math.hypot(x - p.x, y - p.y) < d for p in L); WK = spline([(x, y, 0) for x, y in WALK], 60); lk = [Vector((x, y, 0)) for x, y in lake]; cl = ('orchid', 'magenta', 'frangi', 'lemon'); placed = []; OR = []
    for i in range(6000):        # orchid beds on both sides of the arches, close enough for the colours to run together
        k = r.randint(0, 7); x = r.uniform(-.94, -.12); p = Vector((x, -.722 + .037 * k + .012 * math.sin(x * 14) + r.uniform(-.006, .006), 0))
        if near(p.x, p.y, WK, .128) or near(p.x, p.y, C, .066) or (p - terrace).length < .092 or near(p.x, p.y, placed, .0315) or not inside2(p.x / .97, p.y / .965, inn) or len(placed) > 112: continue
        placed.append(p); OR.append(at(orchid(cl[(k // 2 + (x > -.66) * 2 + (x > -.38)) % 4], i % 3), (p.x, p.y, G), (0, 0, r.uniform(0, TAU)), r.uniform(.46, .66)))
    for i in range(420):         # low leaves between them, so no bare lawn shows from above
        p = r.choice(OR).location; x, y = p.x + r.gauss(0, .020), p.y + r.gauss(0, .020)
        if i < 130 and not near(x, y, WK, .100) and not near(x, y, C, .055) and (Vector((x, y, 0)) - terrace).length > .075: OR.append(at(plants.grass(0), (x, y, G - .002), (0, 0, r.uniform(0, TAU)), r.uniform(.34, .46)))
    O.append(bake(OR, 'orchid-beds'))
    # trees. Palm valley: two groups on their banks, tall and short ones mixed, open lawn between them; one rain tree with its long side away from the bandstand
    for o, x, y, k, a in ((plants.royalpalm(0), -.105, .610, .72, 0), (plants.royalpalm(1), .020, .675, .62, 1), (plants.royalpalm(0), -.225, .665, .56, 2), (plants.royalpalm(1), -.020, .520, .42, 3), (plants.fanpalm(0), -.145, .490, .46, 0), (plants.fanpalm(1), .075, .560, .40, 2), (plants.royalpalm(0), -.170, .745, .40, 5),
        (plants.royalpalm(1), .520, .655, .70, 1.4), (plants.royalpalm(0), .655, .690, .60, 3.1), (plants.coconut(2), .800, .600, .60, 1), (plants.royalpalm(1), .430, .560, .44, .4), (plants.royalpalm(0), .610, .545, .40, 2.2), (plants.fanpalm(1), .500, .470, .42, 1), (plants.fanpalm(0), .735, .490, .46, 4), (plants.travellers(0), .885, .470, .46, .1), (plants.royalpalm(1), .760, .720, .44, 2),
        (plants.raintree_near(2), -.735, .600, .46, 1.75), (plants.frangipani(0), -.84, -.06, .52, 1), (plants.frangipani(0), .945, .300, .44, 3)): O.append(at(o, (x, y, lawn_height(x, y) - .002), (0, 0, a), k))
    for x, y, k, a, t in ((-.20, .555, .55, 0, 2), (-.055, .690, .6, 1, 0), (.050, .485, .42, 2, 1), (-.045, .590, .5, 1, 1), (.44, .665, .55, 1, 0), (.565, .610, .5, 2, 1), (.68, .600, .55, 2, 2), (.60, .455, .42, 1, 0), (.82, .690, .5, 1, 0), (.41, .480, .40, 1, 2), (.93, .190, .42, 1, 0), (.962, -.16, .32, 1, 2), (-.90, .30, .55, 0, 0), (-.92, .16, .5, 0, 2), (-.52, .735, .5, 1, 0), (-.36, .70, .5, 2, 2)): O.append(at(plants.shrub(t), (x, y, lawn_height(x, y) - .002), (0, 0, a), k))
    for x, y, a in ((.115, .075, .6), (.25, .225, .3), (.925, .105, -.6), (.70, -.465, .2), (.415, -.445, -.4), (.95, -.33, -1)): O.append(at(plants.grass(1), (x, y, G), (0, 0, a), .55))
    # swans, bronze flight, lily pads
    wh = mat('swan-white', 'white', rough=.5, sss=.2, ao=.4, ao_dist=.02); s = swan(wh, paint('#E08A2C')); O.append(at(s, (.365, -.195, G + .001), (0, 0, .5), 1.05)); O += copies(s, [((.275, -.095, G + .001), (0, 0, -.5), .95)]); O.append(at(flight(), (.752, .070, G), (0, 0, -.5), .92)); P = Plant(33); pd = [P.m(ramped(x)) for x in ('broad', 'fresh')]; pk = P.m(ramped('magenta', 'petal')); pads = []
    for i in range(60):
        x, y = .69 + r.gauss(0, .080), -.285 + r.gauss(0, .036); q = r.uniform(.010, .018); t = r.uniform(0, TAU)
        if near(x, y, lk, .034) or near(x, y, pads, .024) or not inside2(x, y, lake): continue
        pads.append(Vector((x, y, 0))); n = 20; v = [P.v((x, y, G + .0042), .5)] + [P.v((x + q * math.cos(t + .25 + j / n * (TAU - .5)), y + q * math.sin(t + .25 + j / n * (TAU - .5)), G + .0050), .62) for j in range(n + 1)]; [P.f(v[0], v[j], v[j + 1], m=pd[i % 2]) for j in range(1, n + 1)]
        if i % 5 == 0: [P.oval(Vector((x, y, G + .006)), polar(j * TAU / 7 + e, .5 + e * .5), UP, .012, .006, .55, pk, sharp=True) for e in (0, 1) for j in range(7)]
    O.append(link(bpy.data.objects.new('lilies', P.done('lilies'))))
    b = bench(); O.append(at(b, (-.14, -.188, G), (0, 0, -.18))); O += copies(b, [((.035, .005, G), (0, 0, -1.35), 1), ((-.62, -.200, G), (0, 0, .10), 1)]); l = lantern(); O.append(at(l, (-.27, -.165, G))); O += copies(l, [((-.90, -.205, G), 0, 1), ((.105, -.300, G), 0, 1), ((.505, -.500, G), 0, 1), ((-.39, -.165, G), 0, 1), ((.955, -.415, G), 0, 1)])
    P = Plant(35); up = P.m(mat('palm-light', '#4C5F38', rough=.6, ao=0, glow='#FFD08A', glow_k=0, night_glow=170)); dim = P.m(mat('isle-light', '#4C5F38', rough=.6, ao=0, glow='#FFD08A', glow_k=0, night_glow=50))       # small ground lights: palms and rain tree stay readable after dark, the bandstand stays the brightest
    for x, y in ((-.105, .570), (.020, .635), (-.225, .625), (.520, .612), (.655, .650), (.800, .555), (-.665, .510), (-.815, .520)): P.ball(Vector((x, y, lawn_height(x, y) + .008)), .0065, .5, up, 8, 5)
    for x, y in ((-.835, -.555), (-.50, -.690), (-.25, -.690)): P.ball(Vector((x, y, G + .006)), .0045, .5, dim, 8, 5)          # low lights in the orchid beds
    for a in (.35, 2.45, 4.55): P.ball(Vector((ISLE[0] + .064 * math.cos(a), ISLE[1] + .064 * math.sin(a), G + .034)), .0055, .5, dim, 8, 5)          # behind the bushes of the island, only the stems catch them
    O.append(link(bpy.data.objects.new('uplights', P.done('uplights')))); far = [Vector((x, y, 0)) for x, y in lake]
    def lawn(x, y): d = math.hypot(x - bx, y - by); return not (near(x, y, WK[::2], .094) or near(x, y, C[::3], .050) or math.hypot(x - terrace.x, y - terrace.y) < .070 or d < .215 or (abs(x - bx) < .056 and y < by) or not inside2(x, y, inn) or inside2(x, y, lake) or near(x, y, far, .034))
    P = Plant(34); scatter_turf(P, (-.98, -.77, .98, .77), lawn, lawn_height, 22000); O.append(link(bpy.data.objects.new('turf', P.done('turf')))); return O
def inside2(x, y, poly):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        (a, b), (d, e) = poly[i], poly[j]
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a: c = not c
        j = i
    return c
REVIEW = dict(views=((-16, 24), (35, 24), (160, 22), (0, 62)), close=[(-10, 10, .30, (.27, .5, .55)), (18, 16, .34, (.74, .42, .30)), (-6, 16, .30, (.24, .14, .12)), (5, 14, .13, (.65, .39, .12)), (5, 10, .17, (.83, .50, .20))])
