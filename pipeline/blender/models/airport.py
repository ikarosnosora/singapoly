"""Changi Airport. What makes it recognisable (from the photos in refs/claude/airport):
1. Control tower: slim eight-sided shaft with one blue glass strip, a bowl that flares like a calyx with two rows of deep-set windows between slanting fins, a small cab above, a cream radome ball on top.
2. Jewel: a squashed glass doughnut whose widest point is above the ground; the triangle grid curls into a funnel in the middle.
3. Lower skin: solid silver triangles at the foot, thinning out upward into clear glass; big arched garden gates with white rims.
4. Rain Vortex: a white column of water leaves the whole rim of the funnel and breaks into mist on a pale dish in a round dark pool.
5. Forest valley: six terraces step down to the fall and down to every gate, white copings, planters and hanging vines; behind the glass the shop floors with rails and warm windows; the skytrain crosses behind.
6. Runway with piano keys, centre line and edge lights, and a plump airliner with no livery (plane(), its own group)."""
from transit_parts import *
W, D = 3.16, 2.10; TOP = .075; JX, JY = -.585, .045

# ---------- Jewel
CURVE = [(.800, .0), (.838, .09), (.853, .19), (.842, .29), (.800, .39), (.728, .475), (.630, .532), (.525, .545), (.425, .520), (.330, .465), (.250, .400), (.185, .345), (.140, .303), (.114, .272)]
_P = spline([(r, 0, z) for r, z in CURVE], 400)
def shell_at(th, z):      # point and outward normal on the outer wall, below the crest
    i = min(range(0, 230), key=lambda i: abs(_P[i].z - z)); a, b = _P[i], _P[i + 1]; r = a.x + (b.x - a.x) * max(0, min(1, (z - a.z) / max(1e-6, b.z - a.z))); t = (b - a).normalized(); n = Vector((t.z, 0, -t.x)); c, s = math.cos(th), math.sin(th); return Vector((r * c, r * s, z)), Vector((n.x * c, n.x * s, n.z))
GATES = [-math.pi / 2 + k * math.pi / 2 for k in range(4)]; GW, GH = .46, .37
def in_gate(p, k=1.):
    a = math.atan2(p.y, p.x); return any((abs((a - g + math.pi) % TAU - math.pi) / GW) ** 2.3 + (max(0, p.z) / GH) ** 2.3 < k for g in GATES) and math.hypot(p.x, p.y) > .6
def dome_glass():
    """thin see-through glass that mirrors only on its outer face: the far side of the dome no longer throws square pictures of the lamps through the forest"""
    m = pane('jewel-glass', (.90, .97, .945), base=.070, power=3.0, k=.80); n, l = m.node_tree.nodes, m.node_tree.links
    if 'pv_back' not in m: m['pv_back'] = 1; mx = next(q for q in n if q.type == 'MIX_SHADER'); src = mx.inputs[0].links[0].from_socket; g = n.new('ShaderNodeNewGeometry'); a = n.new('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[0].default_value = 1; l.new(g.outputs['Backfacing'], a.inputs[1]); b = n.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; l.new(src, b.inputs[0]); l.new(a.outputs[0], b.inputs[1]); l.new(b.outputs[0], mx.inputs[0])
    return m
WHITEWATER, WATERGLOW, SHADEWATER = (.95, .945, .965), (.96, .97, 1.), (.53, .585, .625)      # linear. Light bounces to and fro in the curtain, so a small step here is a big one in the picture: red one tenth up is pink, one tenth down is sky blue. The last one is the thin water between the bright strands
def water(name, share, streak=None, fade=None, night=2.2, day=.0, vary=False):
    """falling water as bright, half see-through white. share = how much of it covers; streak = (columns, rows) of vertical strands along the UV map; fade = power of a soft edge toward the outline (mist); vary = every separate piece gets its own brightness, so that a curtain of strands reads as strands"""
    def make():
        m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); out = n.new('ShaderNodeOutputMaterial'); mx = n.new('ShaderNodeMixShader'); tr = n.new('ShaderNodeBsdfTransparent'); d = n.new('ShaderNodeBsdfDiffuse'); t = n.new('ShaderNodeBsdfTranslucent'); m2 = n.new('ShaderNodeMixShader'); m2.inputs[0].default_value = .45; e = n.new('ShaderNodeEmission'); ad = n.new('ShaderNodeAddShader')
        for q in (d, t): q.inputs[0].default_value = (*WHITEWATER, 1)
        e.inputs[0].default_value = (*WATERGLOW, 1); g = n.new('ShaderNodeGroup'); g.node_tree = night_group(); k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = night; k.inputs[2].default_value = day; l.new(g.outputs[0], k.inputs[0]); l.new(k.outputs[0], e.inputs[1])
        l.new(d.outputs[0], m2.inputs[1]); l.new(t.outputs[0], m2.inputs[2]); l.new(m2.outputs[0], ad.inputs[0]); l.new(e.outputs[0], ad.inputs[1]); l.new(tr.outputs[0], mx.inputs[1]); l.new(ad.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0]); fac = None
        def M(op, a, b): q = n.new('ShaderNodeMath'); q.operation = op; q.use_clamp = True; [l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return q.outputs[0]
        if streak:
            uv = n.new('ShaderNodeUVMap'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (*streak, 1); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.; nz.inputs['Detail'].default_value = 3; l.new(uv.outputs[0], mp.inputs['Vector']); l.new(mp.outputs[0], nz.inputs['Vector']); r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = .34; r.inputs[2].default_value = .66; r.inputs[3].default_value = share * .25; r.inputs[4].default_value = min(1, share * 1.75); l.new(nz.outputs[0], r.inputs[0]); fac = r.outputs[0]
        if vary:
            ge = n.new('ShaderNodeNewGeometry'); rr = n.new('ShaderNodeMapRange'); rr.inputs[1].default_value = .12; rr.inputs[2].default_value = .72; l.new(ge.outputs['Random Per Island'], rr.inputs[0])
            for q, hi, lo in ((d, WHITEWATER, SHADEWATER), (t, WHITEWATER, SHADEWATER), (e, WATERGLOW, [v * .35 for v in WATERGLOW])):
                x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (*lo, 1); x.inputs[7].default_value = (*hi, 1); l.new(rr.outputs[0], x.inputs[0]); l.new(x.outputs[2], q.inputs[0])
        if fade: lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; f_ = M('MULTIPLY', M('POWER', M('SUBTRACT', 1., lw.outputs['Facing']), fade), share); fac = f_ if fac is None else M('MULTIPLY', fac, f_)
        if fac is None: mx.inputs[0].default_value = share
        else: l.new(fac, mx.inputs[0])
        m['pv_pane'] = 1 - share * (.75 if fade is None else .45); m['pv_color'] = WHITEWATER; m['pv_night'] = night; m['pv_glow'] = day; return m
    return cached(name, make)
def fall(rnd):
    """The Rain Vortex: every strand leaves the lower edge of the collar, close together like a curtain, and loosens on the way down; below it a pale dish of broken water, mist and ripples in a dark pool"""
    O = [lathe([(.185, .0), (.262, .0), (.268, .012), (.266, .036), (.256, .042), (.246, .036), (.243, .024), (.185, .022)], mat('pool-rim', '#4A5052', rough=.25, coat=.6), 128, name='pool'), cyl(.244, .030, (0, 0, .001), mat('pool', '#2A4F50', rough=.05, coat=1, coat_rough=.02, spec=.7, ao=0, bump=.10, bump_scale=60), r=.002, seg=128)]
    foam = mat('foam', '#F3F5F5', rough=.42, sss=.2, ao=.2, bump=.35, bump_scale=70, glow='#F6F8FC', glow_k=.10, night_glow=.55); O.append(lathe([(0, .030), (.158, .030), (.166, .0315), (.168, .0345), (.164, .0375), (.154, .0370), (.13, .0350), (.10, .0375), (.06, .0360), (0, .0350)], foam, 128, name='splash'))
    for r, w in ((.182, .0022), (.197, .0017), (.212, .0013), (.226, .0009)): O.append(lathe([(r - w * 2.2, .0305), (r - w, .0305 + w * .55), (r, .0305 + w * .85), (r + w, .0305 + w * .55), (r + w * 2.2, .0305)], mat('ripple', '#7FA6A4', rough=.12, coat=.8, ao=0), 128, name='splash'))
    q = spline([(r, 0, z) for r, z in ((.1055, .262), (.1030, .240), (.0965, .200), (.0905, .150), (.0870, .100), (.0865, .060), (.0890, .036))], 30); n = len(q); strand = cached('fall', lambda: water('fall', 1., night=1.1, day=.26, vary=True)); S = []; K = 460
    veil = loft([[(p.x * (.975 - .02 * i / n) * math.cos(a / 128 * TAU), p.x * (.975 - .02 * i / n) * math.sin(a / 128 * TAU), p.z) for a in range(128)] for i, p in enumerate(q)], water('veil', .50, (120, 2.4), night=.75, day=.12), caps=False, name='veil', uv=True); O.append(veil); q = q[::2] + q[-1:]; n = len(q)
    for i in range(K):
        a = (i + rnd.uniform(-.45, .45)) / K * TAU; turn = rnd.gauss(0, .035); wide = rnd.gauss(0, .055); wob = rnd.uniform(0, TAU); end = n - 1 if rnd.random() < .62 else int(n * rnd.uniform(.62, .98)); w = rnd.uniform(.00055, .00120); rings = []
        for k in range(0, end + 1):
            t = k / (n - 1); r = q[k].x * (1 + wide * t ** 1.7 + .006 * math.sin(wob + t * 7)); b = a + turn * t ** 1.5; ww = w * (.80 + .75 * t) * (1 if k < end - 1 or end == n - 1 else .45); c, s_ = math.cos(b), math.sin(b); rings.append([(r * c + ww * (u * c - v * s_), r * s_ + ww * (u * s_ + v * c), q[k].z) for u, v in ((.9, 0), (-.45, .8), (-.45, -.8))])
        S.append(loft(rings, strand, name='strand', sm=80))
    O.append(join(S, 'rain-vortex')); D = []; drop = blob(1, foam, rough=0, sub=1)
    for i in range(260): a = rnd.uniform(0, TAU); u = rnd.random(); r = .088 + .075 * u ** 1.4 * rnd.uniform(.3, 1); D.append((drop, TRS((r * math.cos(a), r * math.sin(a), .037 + .045 * (1 - u) * rnd.random()), (0, 0, 0), rnd.uniform(.0007, .0019))))
    O.append(merge(D, 'spray')); retire(drop); V = []; A = 96      # one soft ring of mist around the foot
    pr = [(.040, .034), (.050, .060), (.075, .082), (.100, .088), (.124, .074), (.146, .052), (.160, .036)]
    mist = loft([[((r + .010 * noise.noise(Vector((math.cos(k / A * TAU) * 2.4, math.sin(k / A * TAU) * 2.4, i * .5)))) * math.cos(k / A * TAU), (r + .010 * noise.noise(Vector((math.cos(k / A * TAU) * 2.4, math.sin(k / A * TAU) * 2.4, i * .5)))) * math.sin(k / A * TAU), z + (.014 * noise.noise(Vector((math.cos(k / A * TAU) * 3.1, math.sin(k / A * TAU) * 3.1, 9 + i * .4))) if 0 < i < 6 else 0)) for k in range(A)] for i, (r, z) in enumerate(pr)], water('mist', .62, fade=1.5, night=.5, day=.16), caps=False, name='mist', sm=180); subsurf(mist, 1); O.append(mist); return O
LV = [(.330, .110), (.410, .148), (.490, .186), (.565, .224), (.635, .262), (.700, .300)]; ST = .0425; RO = .755      # terrace edges: distance from the fall, distance from the middle of a gate path; step height; outer wall
def level(x, y, m=0.):      # how many terraces are under a point
    r = math.hypot(x, y); d = min(abs(x), abs(y)); return sum(r > a + m and d > b + m for a, b in LV)
def sweep(path, z, w, h, m, off=0., r=.003, name='coping'):
    """a flat bar with rounded edges that follows a plan path; off moves it to the left of the direction of travel"""
    P = [Vector((p[0], p[1])) for p in path]; A, B = [], []
    for i, p in enumerate(P):
        a = (p - P[i - 1]).normalized() if i else None; b = (P[i + 1] - p).normalized() if i < len(P) - 1 else None; a = a or b; b = b or a; t = (a + b).normalized(); n = Vector((-t.y, t.x)); k = 1 / max(.5, n.dot(Vector((-a.y, a.x)))); A.append(p + n * (off + w / 2) * k); B.append(p + n * (off - w / 2) * k)
    return prism([(p.x, p.y) for p in B] + [(p.x, p.y) for p in reversed(A)], h, m, (0, 0, z), r=r, seg=2, name=name)
def along(path, step, off=0., rnd=None):      # points along a path: (x, y, angle of the outward normal on the right hand side)
    P = [Vector((p[0], p[1])) for p in path]; out = []; s = step * .5
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        while s < L: t = (b - a) / L; p = a + t * s + Vector((-t.y, t.x)) * off; out.append((p.x, p.y, math.atan2(-t.x, t.y))); s += step * (rnd.uniform(.7, 1.3) if rnd else 1)
        s -= L
    return out
def leaf2(m, w=.42): return mesh('leafcard', [(0, 0, 0), (-w, .48, .12), (0, 1, -.06), (w, .48, .12)], [(0, 2, 1), (0, 3, 2)], m, 0)
def tuft(r, m, seed, n=44, squash=.8, leaf=.55):      # bush() with two faces a leaf: there are more than a thousand of them in here
    q = random.Random(seed); c = blob(r * .82, m, seed=seed, sub=1, rough=.10, squash=(1, 1, squash)); lf = leaf2(m); I = [(c, Matrix())]
    for i in range(n): z = q.uniform(-.30, 1); a = q.uniform(0, TAU); t = math.sqrt(1 - z * z); N = Vector((t * math.cos(a), t * math.sin(a), z)); I.append((lf, TRS((N.x * r * .78, N.y * r * .78, N.z * r * .78 * squash), (N * .7 + Vector((q.uniform(-.8, .8), q.uniform(-.8, .8), q.uniform(-.1, .7)))).to_track_quat('Y', 'Z').to_euler(), r * leaf * q.uniform(.8, 1.2))))
    o = merge(I, 'bush'); retire(c); retire(lf); return o
def small_tree(h, r, mleaf, mtrunk, seed, pads=4, n=46):
    q = random.Random(seed); t = tube([(0, 0, 0), (q.uniform(-.1, .1) * h, 0, h * .4), (0, q.uniform(-.1, .1) * h, h * .8)], h * .045, mtrunk, seg=4); B = [tuft(r * .62, mleaf, seed * 9 + i, n, .72, .60) for i in range(2)]; I = [(t, Matrix()), (B[0], TRS((0, 0, h * .92), (0, 0, 0), 1.05))]
    for i in range(pads): a = i / pads * TAU + q.random(); I.append((B[i % 2], TRS((r * .55 * math.cos(a), r * .55 * math.sin(a), h * q.uniform(.68, .86)), (0, 0, a * 3), q.uniform(.75, .95))))
    o = merge(I, 'tree'); [retire(x) for x in B + [t]]; return o
def vine(m, seed, n=26):      # hangs from the origin, about 0.05 long, seen from +x
    q = random.Random(seed); lf = leaf2(m, .50); I = []
    hang = Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))      # leaf tip down, face toward +x
    for i in range(n): t = (i / n) ** .85; w = .017 * (1 - .55 * t); I.append((lf, Matrix.Translation((.003 + .0055 * math.sin(math.pi * min(1, t * 1.2 + .1)) + q.uniform(-.001, .002), q.uniform(-w, w), .004 - .050 * t)) @ Euler((q.uniform(-.7, .7), q.uniform(-.5, .1), q.uniform(-.5, .5))).to_matrix().to_4x4() @ hang @ Matrix.Scale(q.uniform(.010, .0155) * (1 - .25 * t), 4)))
    o = merge(I, 'vine'); retire(lf); return o
def valley(rnd, white):
    """four planted hillsides between the gate paths. They step down to the fall and to both neighbouring gates, so every arch frames a green staircase; the outer face is the shopping street behind the glass"""
    O = []; wall = mat('garden-wall', '#A59B88', rough=.7, ao=.6, bump=.2, bump_scale=40); shop = mat('shopfront', '#C98F52', rough=.16, coat=.6, coat_rough=.05, var=.35, ao=.35, ao_dist=.03, glow='window_warm', glow_k=.30, night_glow=4.); lit = [shop, shop, glass('window', night_glow=1.2), mat('shop-cream', '#C9B79A', rough=.18, coat=.6, var=.2, ao=.35, ao_dist=.03, glow='window_warm', glow_k=.20, night_glow=2.6)]; frame = mat('shop-frame', '#5A5F60', rough=.4, metal=.4); T, I = [], []; bark = mat('bark', '#7A6552', rough=.8); L_ = [leafy(c, var=.22) for c in ('leaf', 'leaf_dark', 'leaf_lime', 'sage')]
    trees = [small_tree(.105, .058, L_[i % 4], bark, i + 1) for i in range(4)]; palms = [palm(.13, .070, L_[c], bark, c) for c in (0, 2)]; shr = [tuft(.036, L_[c], c + 3) for c in range(4)]; fl = [tuft(.028, leafy(c, var=.2), 9, 36) for c in ('magenta', 'coral')]; vines = [vine(L_[c], c + 1) for c in range(4)]; roof = lambda r: float(np.interp(r, [.30, .43, .53, .63, .73, .78], [.440, .505, .528, .512, .452, .400]))
    for g in GATES:
        rot = lambda P: [(x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g)) for x, y in P]; edge = lambda r, d: math.asin(min(.7, d / r)); arc = lambda r, a0, a1, n=26: [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        for k, (r0, d0) in enumerate(LV):
            z = .010 + k * ST; f0, fo = edge(r0, d0), edge(RO, d0); q = .022; c = lambda P: [tuple((1 - s) ** 2 * P[0][j] + 2 * s * (1 - s) * P[1][j] + s * s * P[2][j] for j in (0, 1)) for s in np.linspace(0, 1, 7)]
            inner = arc(r0, math.pi / 2 - f0 - q / r0, f0 + q / r0, 30); x0, x1 = r0 * math.cos(f0), RO * math.cos(fo); lo = c([inner[-1], (x0, d0), (x0 + q, d0)]); hi = c([(d0, x0 + q), (d0, x0), inner[0]]); rim = [(d0, x1)] + hi + inner[1:-1] + lo + [(x1, d0)]      # from the far gate, round the inside, to this gate; land on the left
            T.append(prism(rot(arc(RO, fo, math.pi / 2 - fo, 36) + rim[1:-1]), ST, wall, (0, 0, z), r=.003, seg=2, name='terrace')); zt = z + ST
            if k < 5: f1 = edge(RO, LV[k + 1][1]); path = arc(RO, math.pi / 2 - f1 - .01, math.pi / 2 - fo, 5)[:-1] + rim + arc(RO, fo, f1 + .01, 5)[1:]
            else: path = rim
            path = rot(path); T.append(sweep(path, zt - .001, .014, .0085, white)); T.append(sweep(path, zt - .001, .005, .0065, white, .034, .0015)); T.append(sweep(path, zt - .0065, .004, .0040, lamp(), -.0045, .001, 'step-light'))
            for x, y, a in along(path, .027, .019, rnd): I.append((rnd.choice(fl if rnd.random() < (.30 if k < 3 else .12) else shr), TRS((x, y, zt + .003), (0, 0, rnd.uniform(0, TAU)), rnd.uniform(.42, .72))))
            for x, y, a in along(path, .030, -.006, rnd):
                if rnd.random() < .80: I.append((rnd.choice(vines), TRS((x, y, zt + .006), (0, 0, a), (1, rnd.uniform(.8, 1.3), rnd.uniform(.45, .92) * ST / .050))))
        # hedge along the foot of the slope
        d0 = LV[0][1] - .012; x0 = math.sqrt(LV[0][0] ** 2 - d0 ** 2); foot = rot([(RO + .02, d0)] + [(x0 + .02, d0)]) , rot([(d0, x0 + .02), (d0, RO + .02)])
        for P_ in foot:
            for x, y, a in along(P_, .026, 0, rnd): I.append((rnd.choice(fl if rnd.random() < .45 else shr), TRS((x, y, .014), (0, 0, rnd.uniform(0, TAU)), rnd.uniform(.40, .62))))
        # the street side: three floors, each with slab, rail, posts and a row of warm shop windows; planting hangs over the slabs
        for k, (kz, lv) in enumerate(((0, 1), (2, 3), (4, 5))):
            a0 = edge(RO, LV[lv][1] + .004); a1 = math.pi / 2 - a0; z = .012 + kz * ST; top = .010 + (kz + 2) * ST; n = max(4, round((a1 - a0) * RO / .046))
            T.append(arc_block(RO - .004, .784, g + a0, g + a1, .0075, white, z=top - .0055, r=.0025, n=44, name='slab')); T.append(arc_block(RO + .001, RO + .006, g + a0, g + a1, .012, frame, z=top - .018, r=.001, n=44, name='header')); T.append(arc_block(RO + .001, RO + .007, g + a0, g + a1, .007, wall, z=z, r=.001, n=44, name='plinth'))
            for i in range(n):
                b0, b1 = a0 + (a1 - a0) * (i + .08) / n, a0 + (a1 - a0) * (i + .92) / n; T.append(arc_block(RO - .002, RO + .0025, g + b0, g + b1, top - .018 - z - .006, rnd.choice(lit), z=z + .006, r=0, n=3, name='shopfront')); bm_ = (b0 + b1) / 2
                T.append(box((.004, .0018, top - .018 - z - .006), ((RO + .0035) * math.cos(g + bm_), (RO + .0035) * math.sin(g + bm_), z + .006), frame, r=0, rot=(0, 0, g + bm_), name='bar'))
            for i in range(n + 1): b0 = a0 + (a1 - a0) * i / n; T.append(box((.008, .0050, top - z), ((RO + .003) * math.cos(g + b0), (RO + .003) * math.sin(g + b0), z - .002), white, r=.0012, seg=1, rot=(0, 0, g + b0), name='pier'))
            rail = arc(.780, a0 + .006, a1 - .006, 40); T.append(tube([(x, y, top + .021) for x, y in rot(rail)], .0014, white, seg=8, smooth_path=False, name='rail'))
            for i in range(2 * n + 1): b0 = a0 + .006 + (a1 - a0 - .012) * i / (2 * n); T.append(box((.0016, .0016, .021), (.780 * math.cos(g + b0), .780 * math.sin(g + b0), top + .001), white, r=0, rot=(0, 0, g + b0), name='post'))
            for x, y, a in along(rot(arc(.784, a1, a0, 40)), .034, 0, rnd):      # path runs clockwise, so its right hand side is the inside; turn the vines around
                if rnd.random() < .62: I.append((rnd.choice(vines), TRS((x, y, top + .002), (0, 0, a + math.pi), (1, rnd.uniform(.9, 1.5), rnd.uniform(.45, 1.05)))))
                if rnd.random() < .5: I.append((rnd.choice(shr), TRS((x * .985, y * .985, top + .004), (0, 0, a), rnd.uniform(.30, .46))))
        # trees wherever a terrace is wide enough; low ones where they would stand in front of the fall
        put = []
        for _ in range(900):
            a = rnd.uniform(.12, math.pi / 2 - .12); r = math.sqrt(rnd.uniform(.345 ** 2, .742 ** 2)); x, y = r * math.cos(a), r * math.sin(a); d = min(x, y); k = level(x, y)
            if not k or level(x, y, .030 if r < .70 else .016) != k or any(math.hypot(x - u, y - v) < (.050 if r < .6 else .046) for u, v in put) : continue
            put.append((x, y)); w = rot([(x, y)])[0]; z = .010 + k * ST; off = abs((math.atan2(w[1], w[0]) + math.pi / 2 + .20 + math.pi) % TAU - math.pi); room = roof(r + .035) * .985 - z
            if d < .24: room = min(room, .085)
            if off < .75 and r < .64: room = min(room, .065 + .30 * max(0, r - .34) - z * .25)
            if off < .34 and r >= .60: room = min(room, .062)      # the default camera looks through here at the water
            if room < .045: continue
            if rnd.random() < .70: I.append((rnd.choice(trees), TRS((*w, z), (0, 0, rnd.uniform(0, TAU)), min(rnd.uniform(.80, 1.30), room / .150))))
            else: I.append((rnd.choice(palms), TRS((*w, z), (0, 0, rnd.uniform(0, TAU)), min(rnd.uniform(.80, 1.20), room / .175))))
            if rnd.random() < .7: b = rnd.uniform(0, TAU); I.append((rnd.choice(shr), TRS((w[0] + .022 * math.cos(b), w[1] + .022 * math.sin(b), z + .003), (0, 0, b), rnd.uniform(.5, .85))))
    O.append(join(T, 'terraces')); f = merge(I, 'forest'); [retire(x) for x in trees + palms + shr + fl + vines]
    # nothing green may touch the glass: whatever still sticks out is pressed back to a skin 0.012 inside it
    co = np.empty(len(f.data.vertices) * 3, 'f'); f.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); rr_ = np.hypot(co[:, 0], co[:, 1]); PR = np.array([(p.x, p.z) for p in _P]); TG = np.gradient(PR, axis=0); TG /= np.linalg.norm(TG, axis=1, keepdims=True); NR = np.stack([TG[:, 1], -TG[:, 0]], 1); near = np.nonzero((rr_ > .66) | (co[:, 2] > .36))[0]; hit_ = 0
    for a in range(0, len(near), 4000):
        i = near[a:a + 4000]; q = np.stack([rr_[i], co[i, 2]], 1); j = np.argmin(((q[:, None] - PR[None]) ** 2).sum(2), 1); d = ((q - PR[j]) * NR[j]).sum(1); bad = d > -.012; hit_ += int((d > -.002).sum()); w = PR[j] - NR[j] * .012; k = i[bad]; s_ = w[bad, 0] / np.maximum(rr_[k], 1e-6); co[k, 0] *= s_; co[k, 1] *= s_; co[k, 2] = w[bad, 1]
    print('forest vertices pressed back from the glass', hit_); f.data.vertices.foreach_set('co', co.ravel()); f.data.update(); O.append(f); return O
def jewel():
    O = []; white = mat('jewel-steel', '#E3EAE6', rough=.32, coat=.5, ao=.35, ao_dist=.08, glow='#BFE6E0', night_glow=.16); stone = clay('stone'); alus = [mat(f'jewel-alu-{i}', c, rough=.46, metal=.30, coat=.12, coat_rough=.35, spec=.4, ao=.3) for i, c in enumerate(('#C4CACA', '#AFB7B8', '#D3D7D5'))]
    gl = dome_glass()
    # rings of the triangle grid: spacing follows the local edge length, so the seams curl into the funnel like the real one
    L = [0]
    for a, b in zip(_P, _P[1:]): L.append(L[-1] + (b - a).length)
    def pt(s):
        j = min(max(0, int(np.searchsorted(L, s)) - 1), len(_P) - 2); return _P[j].lerp(_P[j + 1], min(1, (s - L[j]) / (L[j + 1] - L[j])))
    NS = N = 56; s, off = 0., 0.; R = [(pt(0), N, 0.)]
    while True:
        p = pt(s); e = TAU * p.x / N * .80
        if L[-1] - s < e * 1.35: break
        s += e; p = pt(s); off += .5
        if p.x < .36 and N == NS and p.x > .2: off = off * .5 - .25 + .25; N = NS // 2; R.append((p, N, None)); off = 0.
        else: R.append((p, N, off))
    R.append((_P[-1], N, R[-1][2] + .5 if R[-1][2] is not None else .5)); V, F, ST = [], [], []; h = None
    for p, n, o in R:
        if o is None: o = (prev * 1. + .5) / 2      # halved ring sits between pairs
        elif h is not None and n == NS // 2: o = h + (o)
        if n == NS // 2 and h is None: h = o
        prev = o; ST.append(len(V)); V += [(p.x * math.cos((i + o) / n * TAU), p.x * math.sin((i + o) / n * TAU), p.z) for i in range(n)]
    for k in range(len(R) - 1):
        n, m, a, b = R[k][1], R[k + 1][1], ST[k], ST[k + 1]
        if n == m:
            sh = 0      # upper ring is turned by half a step each time
            for i in range(n): F += [(a + i, a + (i + 1) % n, b + i), (a + (i + 1) % n, b + (i + 1) % n, b + i)]
        else:
            for j in range(m): l0, l1, l2 = a + 2 * j, a + 2 * j + 1, a + (2 * j + 2) % n; F += [(l0, l1, b + j), (l1, b + (j + 1) % m, b + j), (l1, l2, b + (j + 1) % m)]
    g = mesh('jewel-glass', V, F, gl, 0); O.append(g); me = g.data; NV = [Vector(v.normal) for v in me.vertices]; P = [Vector(v) for v in V]
    ctr = Vector((.5, 0, .25))
    if sum((NV[i].z) for i in range(ST[len(R) // 2], ST[len(R) // 2] + 20)) < 0: NV = [-n for n in NV]
    VV, FF = [], []      # deep steel fins along every seam, chamfered so they catch light
    for e in me.edges:
        a, b = P[e.vertices[0]], P[e.vertices[1]]; n = (NV[e.vertices[0]] + NV[e.vertices[1]]).normalized(); t = (b - a).normalized(); sd = t.cross(n).normalized(); q = min(1, ((b - a).length / .075) ** .7); w = .0021 * max(q, .50); d = .0085 * max(q, .5); i = len(VV); c = w * .55
        for x in (a, b): VV += [x + sd * w - n * d, x + sd * w + n * .001, x + sd * (w - c) + n * (.001 + c), x - sd * (w - c) + n * (.001 + c), x - sd * w + n * .001, x - sd * w - n * d]
        FF += [(i + k, i + (k + 1) % 6, i + 6 + (k + 1) % 6, i + 6 + k) for k in range(6)]
    O.append(mesh('jewel-grid', VV, FF, white, 0)); rnd = random.Random(8); VV, FF, sill = [], [], []
    for f in F:            # aluminium triangles: a closed skin up to a quarter of the height, then rows with more and more windows, the last ones just below the shoulder
        T = [P[i] for i in f]; c = sum(T, Vector()) / 3; zc = c.z
        if c.x ** 2 + c.y ** 2 < .36 or zc > .45 or in_gate(c, 1.12): continue
        a_ = math.atan2(c.y, c.x); wave = .035 * noise.noise(Vector((math.cos(a_) * 3.1, math.sin(a_) * 3.1, 4.2))); u = max(0, min(1, (zc + wave - .195) / .225)); down = sum(p.z > zc for p in T) == 2      # triangles standing on their tip stay solid longest, that gives the lace edge of the real skin
        if rnd.random() < (0.012 if zc < .195 else (u ** .75 if down else min(1, u * 1.9) ** .75) * .97 + .012): continue
        n = (T[1] - T[0]).cross(T[2] - T[0]).normalized(); n = n if n.dot(Vector((c.x, c.y, 0))) > 0 else -n; i = len(VV); T = T if (T[1] - T[0]).cross(T[2] - T[0]).dot(n) > 0 else T[::-1]
        VV += [c + (x - c) * .90 - n * .002 for x in T] + [c + (x - c) * .90 + n * .0022 for x in T] + [c + (x - c) * .85 + n * .0040 for x in T]; FF += [(i + 6, i + 7, i + 8)] + [(i + a + k, i + a + (k + 1) % 3, i + a + 3 + (k + 1) % 3, i + a + 3 + k) for a in (0, 3) for k in range(3)]; sill += [rnd.choice((0, 0, 1, 2))] * 7
    pn = mesh('jewel-panels', VV, FF, alus[0], 0); [pn.data.materials.append(a) for a in alus[1:]]; pn.data.polygons.foreach_set('material_index', sill); O.append(pn)
    # funnel collar the water leaves from
    O.append(lathe([(.122, .249), (.126, .272), (.122, .287), (.110, .289), (.102, .279), (.102, .255), (.110, .245)], mat('collar', '#5E6664', rough=.35, metal=.6), 96, name='collar'))
    # base: rounded kerb the glass stands on, terrace steps outside
    O.append(lathe([(.765, 0), (.875, 0), (.885, .006), (.885, .014), (.875, .020), (.830, .020), (.826, .026), (.812, .030), (.780, .028), (.765, .02)], stone, 160, name='kerb'))
    # arched gates: white rim, glass doors, thin canopy, lit lobby
    for g in GATES:
        arc = []
        for k in range(61):
            t = math.pi * k / 60; u = GW * 1.03 * math.copysign(abs(math.cos(t)) ** (2 / 2.3), math.cos(t)); z = GH * 1.03 * math.sin(t) ** (2 / 2.3); p, n = shell_at(g + u, max(z, .004)); arc.append(p + n * .006)
        O.append(tube(arc, .0125, white, seg=12, smooth_path=False, name='gate-rim'))
        p, n = shell_at(g, .10); rot = g + math.pi / 2; c, s_ = math.cos(g), math.sin(g)
        M_ = Matrix.Rotation(rot, 4, 'Z'); vw, vh = .115, .118; ar = lambda k, y: [(x * k, y, z) for x, z in [(-vw, .0)] + [(-vw * math.cos(t), vh - .062 + .062 * math.sin(t) ** .9) if False else (-vw + .045 * (1 - math.cos(t)), vh - .045 + .045 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)] + [(vw - .045 * (1 - math.cos(t)), vh - .045 + .045 * math.sin(t)) for t in np.linspace(math.pi / 2, 0, 9)] + [(vw, .0)]]
        L_ = []; sh = loft([ar(1, y) for y in np.linspace(-.955, -.80, 6)], white, closed=False, name='vestibule', sm=50); so = sh.modifiers.new('s', 'SOLIDIFY'); so.thickness = .012; b_ = sh.modifiers.new('b', 'BEVEL'); b_.width = .0035; b_.segments = 3; b_.limit_method = 'ANGLE'; b_.angle_limit = math.radians(50); L_.append(weighted(sh))
        gp = ar(.97, -.925); L_.append(mesh('vest-glass', gp, [tuple(range(len(gp)))], glass('window'), 0)); L_ += [box((.005, .010, .104), (x, -.930, 0), white, r=.0015, seg=2) for x in (-.105, -.052, 0, .052, .105)]; L_.append(box((.21, .010, .005), (0, -.930, .080), white, r=.0015, seg=2)); L_ += [box((.003, .006, .030), (x, -.936, .028), metal('#C9CDCB', rough=.3), r=.001, seg=1) for x in (-.010, .010)]
        L_.append(box((.19, .012, .004), (0, -.945, .102), lamp(), r=.0015, seg=2)); L_.append(box((.25, .035, .006), (0, -.965, 0), stone, r=.002, seg=2))
        v = join(L_, 'gate-vestibule'); v.data.transform(M_); O.append(v)
    O.append(cyl(.80, .012, (0, 0, 0), clay('sand'), r=.002, seg=128)); O += fall(rnd) + valley(rnd, white)
    # raking steel columns from the valley rim to the roof
    C = []
    for i in range(12):
        a = i / 12 * TAU + .26
        for d in (-.055, .055): C.append(tube([(.625 * math.cos(a), .625 * math.sin(a), .012), (.565 * math.cos(a + d), .565 * math.sin(a + d), .534)], .0052, white, seg=8, smooth_path=False, name='column'))
    gl_ = mat('garden-light', '#FFE9C4', rough=.5, glow='#FFE9C4', glow_k=1.2, night_glow=34)      # hidden ring lights that make the whole dome glow after dark
    for r_, z_ in ((.60, .515), (.30, .425)): C.append(tube([(r_ * math.cos(t), r_ * math.sin(t), z_) for t in np.linspace(0, TAU, 73)[:-1]], .0035, gl_, cyclic=True, seg=8, name='ringlight'))
    # skytrain across the valley, behind the fall so the gate view stays clear
    y = .300; hw = math.sqrt(.72 ** 2 - y * y); C.append(box((2 * hw, .058, .020), (0, y, .150), white, r=.005, name='guideway')); C += [box((2 * hw, .005, .010), (0, y + s_ * .027, .168), white, r=.002, seg=2) for s_ in (-1, 1)]
    for s_ in (-1, 1):      # the line leaves through a white portal in the terraces
        C += [box((.026, .010, .080), (s_ * .492, y + q * .043, .128), white, r=.004, name='portal') for q in (-1, 1)] + [box((.026, .096, .012), (s_ * .492, y, .204), white, r=.004, name='portal'), box((.02, .080, .072), (s_ * .504, y, .132), mat('portal-dark', '#2B3134', rough=.7), r=.002, seg=2)]
    for x in (-.40, -.13, .13, .40): C.append(cyl(.010, .145, (x, y, .008), white, r=.002, seg=24))
    for x in (-.135, 0, .135):
        C.append(box((.122, .046, .046), (x, y, .172), mat('car', '#F6F5F0', rough=.25, coat=.6), r=.014, seg=4, name='car')); C.append(box((.104, .0475, .020), (x, y, .190), glass('window'), r=.006, name='carwin'))
    O.append(join(C, 'skytrain')); return O

# ---------- control tower
def tower(loc=(0, 0, 0)):
    O = []; con = mat('tower-white', '#EFEBE1', rough=.42, coat=.25, sss=.06, ao=.5, ao_dist=.06); gl = glass('#1F5A78', var=.12); gls = glass('#2C7FA6', var=.1); st = metal('#C9CDCB', rough=.3); Z = 1.075
    def octo(r, z, q=.013):      # eight sides, corners rounded over q
        P = []; ap = r * math.cos(math.pi / 8); half_ = r * math.sin(math.pi / 8)
        for k in range(8):
            a = (k + .5) / 8 * TAU; cr = q / math.sin(math.radians(67.5)) * math.cos(math.radians(67.5)) * 2.2; c = Vector((math.cos(a), math.sin(a))) * (r - cr / math.cos(math.pi / 8)); P += [(c.x + cr * math.cos(a + t), c.y + cr * math.sin(a + t), z) for t in np.linspace(-math.pi / 8, math.pi / 8, 7)]
        return P
    RG = [(0, 0.)]      # the joints between the cast sections are shallow grooves cut into the shaft
    for k in range(1, 9): zj = .05 + k * .118; RG += [(zj - .0030, 0.), (zj - .0014, .0024), (zj + .0014, .0024), (zj + .0030, 0.)]
    RG.append((Z + .02, 0.)); sh = loft([octo(.092 - e, z) for z, e in RG], con, name='shaft', sm=25); O.append(sh)
    for a in (-math.pi / 2, math.pi / 2):     # recessed glass strip front and back, with pale spandrels
        c, s = math.cos(a), math.sin(a); f = .085
        O.append(box((.034, .010, Z - .10), (c * (f - .001), s * (f - .001), .08), mat('strip-frame', '#D8D3C6', rough=.5), r=.003, rot=(0, 0, a + math.pi / 2), name='stripframe'))
        for k in range(11): z = .092 + k * .0885; O.append(box((.025, .010, .066), (c * (f + .0012), s * (f + .0012), z), gl, r=.002, seg=2, rot=(0, 0, a + math.pi / 2), name='strip')); O.append(box((.025, .010, .015), (c * (f + .0015), s * (f + .0015), z + .069), gls, r=.002, seg=2, rot=(0, 0, a + math.pi / 2), name='strip'))
    # calyx: smooth underside, then two storeys of windows set deep between slanting fins
    O.append(lathe([(.0, Z - .012), (.080, Z - .012), (.100, Z - .004), (.185, Z + .012), (.198, Z + .020), (.205, Z + .040), (.200, Z + .046), (0, Z + .046)], con, 128, name='calyx'))
    lo, hi = (.160, Z + .040), (.232, Z + .215); O.append(lathe([(0, lo[1]), lo, hi, (0, hi[1])], gl, 128, name='bowlglass'))
    ln = lambda z: .205 + (z - Z - .04) / .175 * .078
    for z, h in ((Z + .112, .020), (Z + .196, .026)): O.append(lathe([(.15, z), (ln(z) - .003, z), (ln(z) + .001, z + .004), (ln(z + h) + .001, z + h - .004), (ln(z + h) - .003, z + h), (.15, z + h)], con, 128, name='slab'))
    n = 24
    for i in range(n):
        a = (i + .5) / n * TAU
        for z0, z1 in ((Z + .040, Z + .116), (Z + .128, Z + .200)):
            pr = [(ln(z0) - .055, z0), (ln(z0) - .003, z0), (ln(z1) - .003, z1), (ln(z1) - .055, z1)]; f = mesh('fin', [(r, y, z) for y in (-.0048, .0048) for r, z in pr], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)], con, 0); rounded(f, .002, 2); O.append(at(f, rot=(0, 0, a)))
        m = (i) / n * TAU
        for z0 in (Z + .068, Z + .152): r = ln(z0) - .0445; O.append(box((.003, r * TAU / n * .90, .0035), (r * math.cos(m), r * math.sin(m), z0), con, r=.001, seg=1, rot=(0, .42, m), name='transom'))
    z = Z + .220; O.append(lathe([(0, z - .004), (.286, z - .004), (.291, z), (.291, z + .008), (.286, z + .013), (.270, z + .015), (.225, z + .034), (.218, z + .040), (.160, z + .042), (0, z + .042)], con, 128, name='deck'))
    rail = [];
    for rr, zz, h in ((.262, z + .014, .024), (.148, z + .152, .018)):
        for i in range(36): a = i / 36 * TAU; rail.append(cyl(.0014, h, (rr * math.cos(a), rr * math.sin(a), zz), st, r=.0004, seg=8))
        for q in (.5, 1.): rail.append(tube([(rr * math.cos(i / 48 * TAU), rr * math.sin(i / 48 * TAU), zz + h * q) for i in range(48)], .0016, st, cyclic=True, seg=6, name='rail'))
    # the cab: glass leaning outward, thin mullions, rounded roof
    c0 = z + .040; O.append(lathe([(0, c0), (.128, c0), (.131, c0 + .004), (.131, c0 + .014), (.127, c0 + .018), (0, c0 + .018)], con, 96, name='sill')); O.append(lathe([(0, c0 + .016), (.118, c0 + .016), (.140, c0 + .078), (0, c0 + .078)], gl, 96, name='cabglass'))
    for i in range(16): a = i / 16 * TAU; O.append(tube([(.1195 * math.cos(a), .1195 * math.sin(a), c0 + .016), (.1415 * math.cos(a), .1415 * math.sin(a), c0 + .079)], .0026, con, seg=8, smooth_path=False, name='mullion'))
    r0 = c0 + .076; O.append(lathe([(0, r0), (.145, r0), (.154, r0 + .004), (.157, r0 + .012), (.155, r0 + .022), (.147, r0 + .029), (.085, r0 + .038), (.074, r0 + .040), (.072, r0 + .060), (.066, r0 + .064), (0, r0 + .064)], con, 128, name='cabroof'))
    # radome: geodesic ball with soft triangle seams
    R = .078; ball = blob(R, mat('radome', '#EFD8A2', rough=.48, coat=.2, sss=.2), rough=0, sub=5, name='radome'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=R); VV, FF = [], []
    for e in bm.edges:      # panel seams stand a hair proud of the ball
        a, b = (v.co.copy() for v in e.verts); k0 = len(VV); t = (b - a).normalized()
        for q in range(4): p = a.lerp(b, q / 3).normalized() * R; n = p.normalized(); s_ = t.cross(n).normalized() * .00085; VV += [p - s_ - n * .001, p - s_ * .6 + n * .0009, p + s_ * .6 + n * .0009, p + s_ - n * .001]
        FF += [(k0 + 4 * q + i, k0 + 4 * q + i + 1, k0 + 4 * q + i + 5, k0 + 4 * q + i + 4) for q in range(3) for i in range(3)]
    bm.free(); seams = mesh('radome-seams', VV, FF, mat('radome-seam', '#CDAA62', rough=.5), 60); cz = r0 + .058 + R * .90; O += [at(ball, (0, 0, cz)), at(seams, (0, 0, cz), (.2, .3, 0))]
    O.append(cyl(.006, .02, (0, 0, r0 + .055 + R * 1.88), paint('red'), r=.002, seg=20)); O.append(cyl(.0045, .010, (0, 0, r0 + .070 + R * 1.88), lamp('#FF6A4A'), r=.002, seg=20))
    for i, (a, h) in enumerate(((.4, .11), (1.5, .07), (2.3, .12), (3.5, .08), (4.4, .10), (5.4, .07))): O.append(cyl(.0017, h, (.132 * math.cos(a), .132 * math.sin(a), r0 + .024), st, r=.0005, seg=8, top=.0009)); O.append(cyl(.0042, .012, (.132 * math.cos(a), .132 * math.sin(a), r0 + .022), st, r=.001, seg=12))
    for a in (.9, 2.0, 4.0, 5.1):       # little dish antennas on the deck
        d = lathe([(0, 0), (.008, .001), (.0145, .006), (.0135, .0068), (.0075, .0022), (0, .0012)], con, 24, name='dish'); O.append(at(d, (.215 * math.cos(a), .215 * math.sin(a), z + .058), (0, 1.1, a))); O.append(cyl(.0025, .022, (.212 * math.cos(a), .212 * math.sin(a), z + .036), st, r=.0006, seg=10))
    # entrance lodge at the foot
    O.append(lathe([(0, 0), (.180, 0), (.184, .004), (.184, .014), (.180, .018), (0, .018)], clay('stone'), 96, name='tstep')); O.append(lathe([(0, .016), (.138, .016), (.141, .020), (.141, .066), (0, .066)], glass('window'), 96, name='lodge'))
    for i in range(20): a = i / 20 * TAU; O.append(box((.010, .006, .056), (.1405 * math.cos(a), .1405 * math.sin(a), .014), con, r=.002, seg=2, rot=(0, 0, a), name='pier'))
    O.append(lathe([(0, .062), (.156, .062), (.162, .066), (.162, .078), (.156, .083), (.105, .088), (0, .088)], con, 96, name='lodgeroof'))
    o = join(O + rail, 'control-tower'); o.location = loc; return [o]

# ---------- airliner
PL, PR = 1.42, .150
def _hull(t):      # t 0 = nose tip, 1 = tail; returns centre z, radius
    if t < .24: k = 1 - t / .24; r = PR * (1 - k ** 2.25) ** .56; z = -.030 * k ** 1.8
    elif t < .56: r, z = PR, 0.
    else: k = (t - .56) / .44; r = PR * (1 - k ** 1.75 * .885); z = PR * .74 * k ** 1.75
    return z, max(r, .0004)
def hull(t, a, z0=0.):      # a = 0 on the right side (+x), pi/2 on top. nose points to -y
    def P(t, a): z, r = _hull(t); return Vector((r * math.cos(a), -PL / 2 + PL * t, z0 + z + r * math.sin(a) * 1.02))
    p = P(t, a); e = .004; dt = P(min(1, t + e), a) - P(max(0, t - e), a); da = P(t, a + .02) - P(t, a - .02); n = da.cross(dt); n = n.normalized() if n.length else Vector((0, -1, 0)); c = Vector((0, p.y, z0 + _hull(t)[0])); return p, n if n.dot(p - c) >= 0 or t < .004 else -n
def foil(chord, th, camber=.02, n=22):      # aerofoil outline: leading edge at 0, runs back to chord
    U = []; X = [(1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]; T = lambda x: 5 * th * (.2969 * math.sqrt(x) - .126 * x - .3516 * x * x + .2843 * x ** 3 - .1000 * x ** 4) + .0016 * x
    U = [(x * chord, (camber * 4 * x * (1 - x) + T(x)) * chord) for x in X]; return U + [(x * chord, (camber * 4 * x * (1 - x) - T(x)) * chord) for x in reversed(X[1:-1])]
def wing(stations, m, name):
    """stations = [(x, y_leading, z, chord, thickness, lean)]; lean tips the section over, for winglets"""
    R = []
    for x, y, z, c, th, lean in stations: R.append([(x - v * math.sin(lean), y + u, z + v * math.cos(lean)) for u, v in foil(c, th)])
    return loft(R, m, name=name, sm=60)
def plane(color='coral', accent='butter', name='plane'):
    """The airliner as one empty with parts: plane-body, plane-fan-L/R (spin about local y), plane-gear (hide or shrink after take-off).
    Origin = ground under the main wheels, so a nose-up tilt pivots where a real take-off does. Nose points to -y. Returns (empty, parts)"""
    O = []; white = mat('plane-white', '#F8F5EE', rough=.22, coat=.8, coat_rough=.05, sss=.05, ao=.35); belly = mat('plane-belly', '#D9DEDD', rough=.28, coat=.7, coat_rough=.07, ao=.35); tail = mat('plane-tail', color, rough=.26, coat=.8, coat_rough=.05, ao=.35); band = mat('plane-band', accent, rough=.3, coat=.7, ao=.2); alu = mat('plane-alu', '#C9CFCF', rough=.25, metal=.75, coat=.3, ao=.3); chrome = metal('#E4E6E4', rough=.14); line = mat('plane-line', '#B9B7AE', rough=.5); gl = glass('window', var=.08); dk = mat('plane-dark', '#2A2F36', rough=.45); H = .262
    S = lambda t, a: hull(t, a, H); nT, nA = 96, 96; TT = [0.0005, .002, .0045, .008, .0125, .018, .024, .031] + [.04 + .955 * i / (nT - 1) for i in range(nT)]
    f = loft([[S(t, a / nA * TAU)[0] for a in range(nA)] for t in TT], white, name='fuselage', sm=60); [f.data.materials.append(m) for m in (belly, tail, band)]; ZB = H - .0745
    # pale belly: a level cut through the hull. The cut makes real edges, and its points are put back on the true skin, so the line runs round the chin in one curve
    bm = bmesh.new(); bm.from_mesh(f.data); bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, ZB), plane_no=(0, 0, 1), dist=1e-6)
    for v in bm.verts:
        if abs(v.co.z - ZB) < 2e-6 and abs(v.co.x) > 1e-5: zc, r = _hull((v.co.y + PL / 2) / PL); q = r * r - ((ZB - H - zc) / 1.02) ** 2; v.co.x = math.copysign(math.sqrt(q), v.co.x) if q > 0 else v.co.x
    for p in bm.faces: p.material_index = (2 if p.calc_center_median().y > 0 else 0) if len(p.verts) > 8 else 1 if p.calc_center_median().z < ZB else 0; p.smooth = True
    bm.to_mesh(f.data); bm.free()
    O.append(f)
    # the tail colour wraps the fuselage as a slanting sleeve with a thin accent band
    def sleeve(u0, u1, m, lift):
        R = []
        for i in range(25): u = u0 + (u1 - u0) * i / 24; R.append([(lambda q: q[0] + q[1] * lift)(S(min(.9945, u + .075 * (1 - math.sin(a / nA * TAU)) * (1 - (u - .70) / .30)), a / nA * TAU)) for a in range(nA)])
        return loft(R, m, caps=False, name='sleeve', sm=60)
    O += [sleeve(.735, .994, tail, .0010), sleeve(.712, .728, band, .0012)]
    # cabin windows with pale frames, doors, cockpit glass, all lying on the skin
    for side in (1, -1):
        base = (lambda a: a) if side > 0 else (lambda a: math.pi - a); nw = 22
        for i in range(nw):
            t = .205 + i * .0205
            if i in (8, 9, 17): continue
            sf = lambda u, v, t=t: S(t + u / PL, base(.24 + v / PR)); O.append(patch(sf, rrect(.0185, .0275, .008, 4), alu, .0010, rings=2, edge=.0004)); O.append(patch(sf, rrect(.0140, .0230, .0065, 4), gl, .0018, rings=2, edge=.0004))
        for t in (.155, .690): sf = lambda u, v, t=t: S(t + u / PL, base(.20 + v / PR)); O.append(outline_tube(sf, rrect(.046, .090, .012, 5), .0013, line, .0004)); O.append(patch(lambda u, v, t=t: S(t + u / PL, base(.36 + v / PR)), rrect(.012, .016, .005, 4), gl, .0014, rings=2, edge=.0004)); O.append(patch(lambda u, v, t=t: S(t + u / PL, base(.10 + v / PR)), rrect(.013, .0035, .0015, 3), chrome, .0022, rings=2, edge=.0004))
        sf = lambda u, v: S(.385 + u / PL, base(.26 + v / PR)); O.append(outline_tube(sf, rrect(.034, .052, .008, 5), .0012, line, .0004))
        # cockpit: two panes a side, brows raked like a real windscreen
        for q in ([(.052, 1.50), (.088, 1.52), (.088, 1.02), (.050, .92)], [(.0525, .84), (.089, .94), (.109, .80), (.106, .56), (.066, .47)]):
            c = (sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)); pts = []; n = len(q)
            for i in range(n):       # soften the corners
                A, B, C = q[i - 1], q[i], q[(i + 1) % n]; k = .22; P0 = (B[0] + (A[0] - B[0]) * k, B[1] + (A[1] - B[1]) * k); P1 = (B[0] + (C[0] - B[0]) * k, B[1] + (C[1] - B[1]) * k); pts += [tuple((1 - s) ** 2 * P0[j] + 2 * s * (1 - s) * B[j] + s * s * P1[j] for j in (0, 1)) for s in (0, .25, .5, .75, 1)]; D = P1; E_ = q[(i + 1) % n]; F0 = (E_[0] + (B[0] - E_[0]) * k, E_[1] + (B[1] - E_[1]) * k); pts += [tuple(D[j] + (F0[j] - D[j]) * s for j in (0, 1)) for s in (.2, .4, .6, .8)]
            if side < 0: pts = pts[::-1]
            sf = lambda u, v: S(u, base(v)); O.append(patch(sf, pts, glass('#1E3E50', var=0, night_glow=.7), .0030, rings=16, edge=.0003, name='cockpit')); O.append(outline_tube(sf, pts, .0027, dk, .0016))
        # wing with raised tip, fairing, flap tracks
        rt = [(.02, -.150), (.12, -.105)]; st = [(.06, -.170, H - .092, .395, .135, 0), (.13, -.128, H - .088, .350, .125, 0), (.21, -.078, H - .080, .285, .118, 0), (.31, -.016, H - .068, .225, .110, 0), (.42, .053, H - .053, .180, .105, 0), (.52, .117, H - .038, .145, .100, 0), (.565, .147, H - .029, .125, .095, .10), (.592, .168, H - .017, .110, .09, .50), (.606, .186, H + .004, .096, .085, 1.0), (.613, .208, H + .032, .080, .08, 1.25), (.618, .232, H + .064, .060, .08, 1.35), (.621, .248, H + .080, .040, .08, 1.4)]
        # resample for a smooth skin
        ks = spline([(s[0], s[1], s[2]) for s in st], 48); L0 = [0]
        for a, b in zip(st, st[1:]): L0.append(L0[-1] + (Vector(b[:3]) - Vector(a[:3])).length)
        ds = [i / 47 * L0[-1] for i in range(48)]; ip = lambda k, d: float(np.interp(d, L0, [s[k] for s in st]))
        sm_ = [(p[0], p[1], p[2], ip(3, d), ip(4, d), ip(5, d)) for p, d in zip(ks, ds)]; O.append(wing([(side * x, y, z, c, th, side * l) for x, y, z, c, th, l in sm_], alu, 'wing'))
        tips = [s for s in sm_ if s[5] > .12]; O.append(wing([(side * x + side * .0, y - .0010, z, c * 1.012, th * 1.10, side * l) for x, y, z, c, th, l in tips], tail, 'winglet'))
        for x in (.16, .30, .41): y = float(np.interp(x, [s[0] for s in st], [s[1] + s[3] for s in st])); z = float(np.interp(x, [s[0] for s in st], [s[2] for s in st])); q = blob(1, white, rough=0, sub=3, squash=(.008, .042, .010)); O.append(at(q, (side * x, y - .012, z - .008)))
        for x0, x1 in ((.17, .33), (.35, .50)):       # hinge lines of flap and aileron
            O.append(tube([(side * (x0 + (x1 - x0) * k / 8), float(np.interp(x0 + (x1 - x0) * k / 8, [s[0] for s in st], [s[1] + s[3] * .76 for s in st])), float(np.interp(x0 + (x1 - x0) * k / 8, [s[0] for s in st], [s[2] + s[3] * s[4] * .345 + s[3] * .0145 for s in st]))) for k in range(9)], .0010, line, seg=6))
        O.append(at(blob(1, lamp('#FF5A48' if side < 0 else '#4FD39A'), rough=0, sub=2, squash=(.005, .010, .005)), (side * .592, .172, H - .012)))
        # stabiliser
        s2 = [(.02, .500, H + .060, .175, .10, 0), (.10, .545, H + .068, .140, .095, 0), (.18, .592, H + .077, .105, .09, 0), (.222, .622, H + .082, .075, .085, 0), (.234, .640, H + .0835, .045, .08, 0)]; O.append(wing([(side * a, b, c, d, e, 0) for a, b, c, d, e, _ in s2], alu, 'stab'))
        # engine: cowl with polished lip, core, pylon
        ex, ey, ez = side * .262, -.165, H - .134; cowl = [(.056, .000), (.0615, -.006), (.0680, .000), (.0735, .018), (.0765, .050), (.0755, .100), (.0690, .150), (.0610, .182), (.0585, .184), (.0580, .178), (.0560, .120), (.0560, .030)]
        e = lathe(cowl, tail, 72, name='cowl', sm=50); O.append(at(e, (ex, ey, ez), (-math.pi / 2, 0, 0))); e = lathe([(.0555, .004), (.0560, -.002), (.0615, -.0072), (.0672, -.002), (.0710, .009), (.0700, .0095), (.0615, -.002), (.0570, .006)], chrome, 72, name='lip', sm=60); O.append(at(e, (ex, ey, ez), (-math.pi / 2, 0, 0)))
        e = lathe([(0, .048), (.052, .048), (.053, .12), (.042, .185), (.028, .215), (.012, .238), (0, .240)], metal('#8E8A84', rough=.35), 64, name='core'); O.append(at(e, (ex, ey, ez), (-math.pi / 2, 0, 0)))
        O.append(wing([(ex * 1.0, ey + .050, ez + .062, .200, .10, 0), (ex * 1.0, ey + .085, ez + .095, .190, .10, 0)], white, 'pylon')) if False else None
        py = loft([[(ex + w * u, ey + y0 + (y1 - y0) * v, z) for u, v in ((0, 0), (.6, .06), (1, .25), (.9, .6), (0, 1), (-.9, .6), (-1, .25), (-.6, .06))] for w, y0, y1, z in ((.010, .035, .185, ez + .055), (.010, .055, .235, ez + .075), (.010, .090, .255, ez + .093))], white, name='pylon'); O.append(subsurf(py, 2))
    O = [o for o in O if o]
    # fin with an accent stripe, fairings
    fs = [(.0, .395, H + .118, .260, .085), (.0, .455, H + .170, .205, .085), (.0, .505, H + .230, .170, .085), (.0, .556, H + .300, .138, .085), (.0, .590, H + .345, .118, .080), (.0, .606, H + .360, .098, .07), (.0, .624, H + .368, .068, .06)]
    def fin(sts, m, k=1.): return loft([[(v * k, y + u, z) for u, v in foil(c, th, 0)] for _, y, z, c, th in sts], m, name='fin', sm=60)
    P3 = spline([(s[1], s[2], s[3]) for s in fs], 40); full = [(0, p[0], p[1], p[2], .085 if p[1] < H + .34 else .075) for p in P3]; O.append(fin(full, tail))
    O.append(fin([s for s in full if H + .262 < s[2] < H + .292], band, 1.06)); O.append(fin([s for s in full if H + .222 < s[2] < H + .240], white, 1.06))
    O.append(at(blob(1, belly, rough=0, sub=5, squash=(.118, .315, .062)), (0, .030, H - .105))); O.append(at(blob(1, dk, rough=0, sub=3, squash=(.011, .012, .011)), (0, PL / 2 - .004, H + _hull(1)[0]))); O.append(at(blob(1, white, rough=0, sub=3, squash=(.010, .050, .010)), (0, -.10, H + PR + .002))); O.append(at(blob(1, lamp('#FF6A4A'), rough=0, sub=2, squash=(.006, .009, .006)), (0, .06, H + PR + .003)))
    body = join(O, name + '-body'); fans = []
    for side, tag in ((1, 'R'), (-1, 'L')):
        B = []
        for i in range(18):
            a = i / 18 * TAU; R = []
            for k in range(6): r = .012 + .0415 * k / 5; tw = .35 + .75 * k / 5; w = .0055 + .0035 * k / 5; R.append([(r * math.cos(a) - u * math.cos(tw) * math.sin(a), u * math.sin(tw), r * math.sin(a) + u * math.cos(tw) * math.cos(a)) for u in (-w, 0, w)])
            b = loft(R, metal('#7E858C', rough=.3), closed=False, name='blade'); q = b.modifiers.new('s', 'SOLIDIFY'); q.thickness = .0012; B.append(b)
        c = lathe([(0, 0), (.015, .0), (.0155, .006), (.012, .017), (.006, .024), (0, .026)], dk, 48, name='spinner'); B.append(at(c, (0, .006, 0), (math.pi / 2, 0, 0))); sw = tube([((.0140 - .010 * k / 14) * math.cos(k * .42), -.002 - .0165 * k / 14, (.0140 - .010 * k / 14) * math.sin(k * .42)) for k in range(15)], .0014, white, seg=6); B.append(sw)
        fo = join(B, f'{name}-fan-{tag}'); fo.location = (side * .262, -.165 + .030, H - .134); fans.append(fo)
    # landing gear
    G = []; tyre = mat('tyre', '#33343A', rough=.7); 
    def wheel(x, y, r, w): t = lathe([(r * .55, -w / 2), (r * .85, -w / 2), (r * .97, -w * .32), (r, -w * .12), (r, w * .12), (r * .97, w * .32), (r * .85, w / 2), (r * .55, w / 2)], tyre, 48); h = lathe([(0, -w * .42), (r * .42, -w * .42), (r * .56, -w * .30), (r * .56, w * .30), (r * .42, w * .42), (0, w * .42)], chrome, 32); [G.append(at(q, (x, y, r), (0, math.pi / 2, 0))) for q in (t, h)]
    for s in (1, -1):
        for dx in (-.021, .021):
            for y in (-.029, .029): wheel(s * .098 + dx, y, .0275, .020)
        G.append(tube([(s * .098, -.029, .0275), (s * .098, .029, .0275)], .006, chrome, seg=10, smooth_path=False)); G += [tube([(s * .098 - .024, y, .0275), (s * .098 + .024, y, .0275)], .005, chrome, seg=10, smooth_path=False) for y in (-.029, .029)]; G.append(cyl(.0095, .125, (s * .098, 0, .030), chrome, r=.002, seg=24)); G.append(tube([(s * .098, .0, .08), (s * .045, .0, .145)], .006, chrome, seg=10, smooth_path=False)); G.append(box((.004, .085, .060), (s * .124, 0, .098), white, r=.0018, seg=2, rot=(0, -s * .12, 0)))
    ny = -.505
    for dx in (-.0165, .0165): wheel(dx, ny, .0225, .017)
    G.append(tube([(-.018, ny, .0225), (.018, ny, .0225)], .005, chrome, seg=10, smooth_path=False)); G.append(tube([(0, ny, .0225), (0, ny + .012, .13)], .0085, chrome, seg=14, smooth_path=False)); G += [box((.0035, .070, .034), (s * .022, ny + .012, .105), white, r=.0015, seg=2, rot=(0, -s * .25, 0)) for s in (-1, 1)]; G.append(cyl(.007, .006, (0, ny - .012, .075), lamp(), r=.002, seg=20)); G[-1].rotation_euler = (math.pi / 2, 0, 0)
    gear = join(G, name + '-gear'); parts = [body, gear] + fans; e = group(parts, name); return e, parts

# ---------- the plate
def ground():
    O = []; O.append(prism(rrect(W, D, .16, 14), TOP, clay('stone'), r=.018, seg=4, name='plinth')); tar = mat('tarmac', '#77787C', rough=.85, bump=.25, bump_scale=140, ao=.4); wh = mat('marking', '#F3EFE4', rough=.6, ao=0); ye = mat('marking-yellow', 'mustard', rough=.6, ao=0); grass = leafy('grass', bump=.7, bump_scale=150, var=.05)
    X0, X1 = .60, 1.50; xc = (X0 + X1) / 2; zt = TOP + .004
    O.append(prism(rrect(X1 - X0, D - .10, .11, 12), .008, tar, (xc, 0, TOP - .002), r=.003, seg=2, name='runway')); z = TOP + .0062
    def strip(w, l, x, y, m=wh, rz=0.): o = prism(rrect(w, l, min(w, l) * .18, 3), .0016, m, (x, y, z), r=0, name='mark'); o.rotation_euler = (0, 0, rz); O.append(o)
    for s in (-1, 1):
        strip(.012, D - .30, xc + s * .385, 0)
        for k in range(4):
            for q in (-1, 1): strip(.040, .16, xc + q * (.062 + k * .078), s * (D / 2 - .20))
        for q in (-1, 1): strip(.055, .13, xc + q * .20, s * .52)
    for y in (-.66, -.42, -.18, .06, .30, .54, .74): strip(.017, .125, xc, y - .02)
    lp = []
    for s in (-1, 1):
        for k in range(9): y = -.88 + k * .22; lp.append(cyl(.0095, .008, (xc + s * .418, y, z), metal('#C9CDCB'), r=.002, seg=20)); lp.append(at(blob(.0072, lamp(), rough=0, sub=2), (xc + s * .418, y, z + .009)))
    O.append(join(lp, 'runway-lights'))
    # lawns with a kerb, yellow taxi lead-in, paving joints
    def blobrect(x0, x1, y0, y1, r): return [(x + (x0 + x1) / 2, y + (y0 + y1) / 2) for x, y in rrect(x1 - x0, y1 - y0, r, 10)]
    for x0, x1, y0, y1, r in ((.415, .530, -.97, .42, .050),): O.append(prism(blobrect(x0, x1, y0, y1, r), .010, clay('sand'), (0, 0, TOP - .002), r=.003, seg=2, name='kerb')); O.append(prism(blobrect(x0 + .009, x1 - .009, y0 + .009, y1 - .009, r - .008), .014, grass, (0, 0, TOP - .002), r=.005, seg=3, name='lawn'))
    for sx, sy in ((-1, -1), (-1, 1)):      # corner beds that follow the dome
        def bed(w, R_=1.045, rc=.09, rt=.034):      # w = inset; both tips against the dome are full round
            ex, ey = sx * (W / 2 - .055 - w), sy * (D / 2 - .055 - w); R1 = R_ + w; rt -= w; rc -= w; J2 = Vector((JX, JY)); c1 = Vector((JX - math.sqrt((R1 + rt) ** 2 - (ey - sy * rt - JY) ** 2), ey - sy * rt)); c2 = Vector((ex - sx * rt, JY + sy * math.sqrt((R1 + rt) ** 2 - (ex - sx * rt - JX) ** 2)))
            def arc(c, r, a0, a1, n=14): da = (a1 - a0 + math.pi) % TAU - math.pi; return [(c.x + r * math.cos(a0 + da * t), c.y + r * math.sin(a0 + da * t)) for t in np.linspace(0, 1, n)]
            an = lambda v: math.atan2(v.y, v.x); up = Vector((0, sy)); out = Vector((sx, 0)); P_ = arc(c1, rt, an(J2 - c1), an(up)) + arc(Vector((ex - sx * rc, ey - sy * rc)), rc, an(up), an(out)) + arc(c2, rt, an(out), an(J2 - c2)) + arc(J2, R1, an(c2 - J2), an(c1 - J2), 24)[1:-1]
            return P_ if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(P_, P_[1:] + P_[:1])) > 0 else P_[::-1]
        O.append(prism(bed(0), .010, clay('sand'), (0, 0, TOP - .002), r=.003, seg=2, name='kerb')); O.append(prism(bed(.010), .014, grass, (0, 0, TOP - .002), r=.004, seg=3, name='lawn'))
    tl = [(xc, .62), (xc - .02, .70), (xc - .10, .78), (.72, .83), (.62, .84)]; t_ = tube([(x, y, 0) for x, y in tl], .0065, ye, seg=8); t_.scale = (1, 1, .22); t_.location.z = z + .0004; O.append(t_)
    O.append(prism(rrect(.26, .10, .02, 4), .006, clay('sand'), (JX, -.945, TOP - .002), r=.002, seg=2, name='path'))
    flat_ = [o for o in O if o.name.split('.')[0] in ('mark', 'tube', 'kerb', 'path')]; return [o for o in O if o not in flat_] + [join(flat_, 'markings')]
def build():
    O = ground(); J = jewel(); rims = [o for o in J if o.name.split('.')[0] in ('gate-rim', 'gate-vestibule', 'collar', 'kerb', 'lathe', 'cyl', 'pool', 'splash')]; J = [o for o in J if o not in rims] + [join(rims, 'jewel-base')]; e = group(J, 'jewel', (JX, JY, TOP)); T = tower((.30, .72, TOP)); O += J + [e] + T
    p, parts = plane(); at(p, (1.05, .18, TOP + .006)); O += parts + [p]
    q = random.Random(3); lv = [leafy(c, bump=0) for c in ('leaf', 'sage', 'leaf_dark', 'leaf_lime')]; B = [tuft(.050, m, i + 20, 230, .85, .34) for i, m in enumerate(lv)]; F_ = [tuft(.022, leafy(c, bump=0), i + 40, 70, .75, .5) for i, c in enumerate(('magenta', 'butter'))]; I = []
    def put(o, a, r, k):
        x, y = JX + r * math.cos(a), JY + r * math.sin(a); s_ = .050 * k
        if abs(x) < W / 2 - .03 - s_ and abs(y) < D / 2 - .03 - s_ and x < .56 - s_ and math.hypot(x - .30, y - .72) > .19 + s_: I.append((o, TRS((x, y, TOP + .60 * s_ - .004), (0, 0, q.uniform(0, 6)), (k, k, k * q.uniform(.9, 1.15)))))
    for g in GATES:      # loose groups: one tall shrub, two or three lower ones leaning on it, a few flowers at the foot, then a gap
        a = g + .285
        while a < g + math.pi / 2 - .27:
            c = q.randrange(4); big = q.uniform(1.0, 1.32); put(B[c], a, .948 + q.uniform(-.006, .010), big); put(B[(c + q.choice((1, 2, 3))) % 4], a + .062 * big * q.uniform(.85, 1.), .945 + q.uniform(-.02, .02), q.uniform(.55, .82))
            if q.random() < .75: put(B[(c + q.choice((0, 2))) % 4], a - .058 * big * q.uniform(.85, 1.), .950 + q.uniform(-.02, .02), q.uniform(.48, .72))
            if q.random() < .65: [put(F_[0 if c % 2 else 1], a + q.uniform(-.055, .075), .985 + q.uniform(-.004, .012), q.uniform(.32, .55) * 1.8) for _ in range(3)]
            a += q.uniform(.205, .30)
    B += F_
    O.append(merge(I, 'hedge')); [retire(b) for b in B]; return O
REVIEW = dict(views=((-24, 24), (35, 22), (160, 24), (0, 62)), close=[(-12, 13, .46, (.29, .30, .16)), (32, 16, .45, (.80, .40, .16)), (-10, 8, .34, (.60, .80, .84)), (-15, 48, .40, (.29, .5, .28))])
