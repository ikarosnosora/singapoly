"""The board-game box. Bottom tray (inside 28 x 17, 1.6 high, wall .35) and a lid of the same outer size, both wrapped in linen book cloth.
What makes it a well-made box:
1. Shoulder construction: the tray wall steps in to an ivory neck, the lid drops over it, both parts share one outline.
2. Real linen weave with slubs, running continuously round the sides; folded cloth laps at every corner; the turned-in edge is visible inside.
3. Darker leather corners cut on the diagonal like a bound book's: they wrap over top and both sides, and one foil line follows their edge; every other line stops against it.
4. Pale flocked lining with a brushed nap on floor and walls, a quiet wave pattern pressed into the lid, satin pull tab.
5. Lid art: a debossed cream panel with a layered paper relief of the Singapore skyline (HDB, CBD, wheel, Esplanade, MBS, lotus, supertrees, control tower, Merlion) and gold foil lines. No words."""
from transit_parts import *
IW, ID, H, T = 28., 17., 1.6, .35; OW, OD = IW + 2 * T, ID + 2 * T; SHOULDER = 1.14; LID_H = 1.66; WELL = .24; RC = .42; NECK = .15; LINEN, CAPS = '#86403C', '#4C2129'      # RC corner radius of the outside; NECK thickness inside the wall
RN = .45; RE = .13; RIM = .07      # corner radius of the ivory neck, measured at the outer face; top edge; edge at the seam
def cloth(name, color, pitch=.050, depth=.42, sheen=.12, slub=.14):
    """plain-weave linen along the UV map (UVs are in world units)"""
    def make():
        m = mat(name, color, rough=.78, ao=.5, ao_dist=.5, sheen=sheen, spec=.3); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
        def M(op, *a):
            q = n.new('ShaderNodeMath'); q.operation = op
            for i, v in enumerate(a): (l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v))
            return q.outputs[0]
        uv = n.new('ShaderNodeUVMap'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0]); u, v = (M('MULTIPLY', sp.outputs[i], 1 / pitch) for i in (0, 1))
        def yarn(a, b_, ph): return M('MULTIPLY', M('ABSOLUTE', M('SINE', M('MULTIPLY', a, math.pi))), M('MULTIPLY_ADD', M('SINE', M('MULTIPLY', M('ADD', b_, M('ADD', M('FLOOR', a), ph)), math.pi)), .5, .55))
        h = M('MAXIMUM', yarn(u, v, 0.), yarn(v, u, 1.))
        def slubs(a, b_, sd):
            c = n.new('ShaderNodeCombineXYZ'); l.new(M('MULTIPLY', a, .035), c.inputs[0]); l.new(M('MULTIPLY', M('FLOOR', b_), 7.31), c.inputs[1]); c.inputs[2].default_value = sd; t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 1.; t.inputs['Detail'].default_value = 1; l.new(c.outputs[0], t.inputs['Vector']); return t.outputs[0]
        s = M('MULTIPLY', M('ADD', slubs(u, v, 1.3), slubs(v, u, 8.1)), .5); k = M('ADD', M('MULTIPLY_ADD', M('SUBTRACT', s, .5), slub * 4, 1.), M('MULTIPLY', M('SUBTRACT', h, .6), .28)); src = b.inputs['Base Color'].links[0].from_socket; hs = n.new('ShaderNodeHueSaturation'); l.new(k, hs.inputs['Value']); l.new(src, hs.inputs['Color']); l.new(hs.outputs[0], b.inputs['Base Color'])
        bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = depth; bp.inputs['Distance'].default_value = .02; l.new(M('ADD', h, M('MULTIPLY', s, .6)), bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal']); return m
    return cached('cloth-' + name + color, make)
def leather(): return mat('corner-leather', CAPS, rough=.48, coat=.18, coat_rough=.25, bump=.30, bump_scale=17, ao=.5, ao_dist=.5, spec=.4)
def velvet():
    """flocked lining: very fine pile, a nap that drifts softly with and against the light (no edges, two per cent, more than that looks like camouflage), and the pale bloom velvet shows at grazing angles"""
    def make():
        m = mat('flock', '#D9C6A4', rough=.95, sheen=1., spec=.08, ao=.5, ao_dist=.9); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; b.inputs['Sheen Roughness'].default_value = .28; tc = n.new('ShaderNodeTexCoord')
        def noise_(sc, det, stretch=(1, 1, 1), rot=0., warp=0.): mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; mp.inputs['Rotation'].default_value = (0, 0, rot); l.new(tc.outputs['Object'], mp.inputs['Vector']); t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det; t.inputs['Distortion'].default_value = warp; l.new(mp.outputs[0], t.inputs['Vector']); return t.outputs[0]
        def ramp(x, a, c, lo, hi): r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = a; r.inputs[2].default_value = c; r.inputs[3].default_value = lo; r.inputs[4].default_value = hi; l.new(x, r.inputs[0]); return r.outputs[0]
        def M(op, a, c): q = n.new('ShaderNodeMath'); q.operation = op; [l.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, c))]; return q.outputs[0]
        pile, stroke, drift = noise_(42, 3), noise_(.22, 0, (1, 2.2, 1), .32), noise_(.09, 0)
        lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; bloom = M('POWER', lw.outputs['Facing'], 2.2)
        k = M('MULTIPLY', M('MULTIPLY', ramp(stroke, .2, .8, .98, 1.02), ramp(drift, .2, .8, .985, 1.015)), M('MULTIPLY', ramp(pile, .3, .7, .955, 1.03), M('ADD', .96, M('MULTIPLY', bloom, .30))))
        src = b.inputs['Base Color'].links[0].from_socket; h = n.new('ShaderNodeHueSaturation'); l.new(k, h.inputs['Value']); l.new(src, h.inputs['Color']); l.new(h.outputs[0], b.inputs['Base Color']); bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .20; bp.inputs['Distance'].default_value = .018; l.new(pile, bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal']); return m
    return cached('velvet', make)
def cord(off, z, m, rad=.055):
    """twisted piping along the foot of the lining"""
    P = [(x, y) for x, y, _ in ring(off, 0, r=RC + .5, seg=2)]; L = sum(math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]) for i in range(len(P))); Q = dense(P, int(L / .045)); O = []
    for ph in (0, math.pi):
        pts = []; s_ = 0.
        for i, (x, y) in enumerate(Q): a, b = Q[i - 1], Q[(i + 1) % len(Q)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); s_ += math.hypot(x - a[0], y - a[1]); w = s_ / L * round(L / .36) * TAU + ph; pts.append((x - t.y * rad * .55 * math.cos(w), y + t.x * rad * .55 * math.cos(w), z + rad * .55 * math.sin(w)))
        O.append(tube(pts, rad * .62, m, cyclic=True, seg=8, smooth_path=False, name='cord'))
    return O
def foil(): return mat('gold-foil', '#F0C265', rough=.34, metal=.58, spec=.6, bump=.05, bump_scale=9)      # part pigment, so it is still gold when it looks straight at a dull ceiling
def strip(pts, w, m, nrm=(0, 0, 1), cyc=False, ends='round', h=.011, shift=0., name='foil'):
    """hot foil: a flat strip lying on a surface, wide and low with softened shoulders. pts 3D, nrm = one normal or one per point; ends round | point | butt; shift moves it to its own left (seen from above)"""
    P = [Vector(p) for p in pts]; NN = [Vector(n) for n in nrm] if hasattr(nrm[0], '__len__') else [Vector(nrm)] * len(P)
    keep = [0] + [i for i in range(1, len(P)) if (P[i] - P[i - 1]).length > 1e-5]; P = [P[i] for i in keep]; NN = [NN[i] for i in keep]
    if cyc: P.append(P[0]); NN.append(NN[0])
    D = [0.]
    for a, b in zip(P, P[1:]): D.append(D[-1] + (b - a).length)
    L = D[-1]; hw = w / 2; S = {round(d, 6): 1. for d in D}; tip = min(hw, L * .3) if ends == 'round' else min(w * 5, L * .42)
    if not cyc and ends != 'butt':
        U = (0, .06, .2, .45, .75, 1.) if ends == 'round' else (0, .04, .15, .35, .65, 1.); width = (lambda u: math.sqrt(max(0, 1 - (1 - u) ** 2))) if ends == 'round' else (lambda u: math.sin(u * math.pi / 2) ** .8)
        for u in U: S[round(u * tip, 6)] = 1; S[round(L - u * tip, 6)] = 1
    S = sorted(S); R_ = []; j = 0
    for s_ in S:
        while j < len(D) - 2 and D[j + 1] < s_: j += 1
        t = min(1, max(0, (s_ - D[j]) / max(1e-9, D[j + 1] - D[j]))); p = P[j].lerp(P[j + 1], t); n = NN[j].lerp(NN[j + 1], t).normalized(); d0 = (P[j + 1] - P[j]).normalized(); miter = 1.
        k = j if t < 1e-6 else j + 1 if t > 1 - 1e-6 else None      # on a corner: turn the section halfway
        if k is not None:
            A = P[k - 1] if k else (P[-2] if cyc else None); B = P[k + 1] if k < len(P) - 1 else (P[1] if cyc else None)
            if A is not None and B is not None: d1, d2 = (P[k] - A).normalized(), (B - P[k]).normalized(); q = d1 + d2; miter = 1 / max(.45, (q.length / 2)); d0 = q.normalized() if q.length > 1e-6 else d1
        sd = n.cross(d0).normalized(); f = 1.
        if not cyc and ends != 'butt': f = width(max(0, min(1, min(s_, L - s_) / tip)))
        f = max(f, .02); R_.append([tuple(p + sd * (shift + u * hw * f) * miter + n * v * h * (f ** .5)) for u, v in ((-1, -.3), (-.93, .55), (-.62, .93), (0, 1), (.62, .93), (.93, .55), (1, -.3))])
    return loft(R_[:-1] + [R_[0]] if cyc else R_, m, closed=False, name=name, sm=70)
def chips(rects, z, m, h=.012):      # many small foil panes: (x, y, w, h) from the lower left corner
    V, F = [], []
    for x, y, a, b in rects:
        r = min(a, b) * .16; i = len(V); O_ = lambda q: [(x + a / 2 + u, y + b / 2 + v) for u, v in rrect(a - 2 * q, b - 2 * q, max(r - q, .002), 2)]; n = 12
        for q, zz in ((0, z - .004), (0, z + h * .6), (.009, z + h)): V += [(*p, zz) for p in O_(q)]
        F += [(i + k * n + j, i + k * n + (j + 1) % n, i + (k + 1) * n + (j + 1) % n, i + (k + 1) * n + j) for k in (0, 1) for j in range(n)] + [tuple(i + 2 * n + j for j in range(n))]
    return mesh('panes', V, F, m, 40)
def ring(off, z, r=RC, n=12, seg=14):
    """rounded rectangle outline inset by off, with extra points along the straight sides so UVs stay even"""
    P = rrect(OW - 2 * off, OD - 2 * off, max(r - off, .004), n); Q = []
    for i, p in enumerate(P):
        q = P[(i + 1) % len(P)]; Q.append((p[0], p[1], z))
        if math.hypot(q[0] - p[0], q[1] - p[1]) > 2: Q += [(p[0] + (q[0] - p[0]) * k / seg, p[1] + (q[1] - p[1]) * k / seg, z) for k in range(1, seg)]
    return Q
def wrap(profile, m, name, r=RC, sm=35):
    """profile = [(inset from the outer face, z)]; lofted round the box, UV in world units"""
    R = [ring(o, z, r) for o, z in profile]; o = loft(R, m, caps=False, name=name, sm=sm); n = len(R[0]); base = ring(0, 0, r); per = [0]
    for i in range(n): per.append(per[-1] + (Vector(base[(i + 1) % n]) - Vector(base[i])).length)
    d = [0]
    for a, b in zip(profile, profile[1:]): d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    L = o.data.uv_layers.new(name='UVMap')
    for p in o.data.polygons:
        ks = [o.data.loops[i].vertex_index % n for i in p.loop_indices]; w = max(ks) - min(ks) > n // 2
        for i, k in zip(p.loop_indices, ks): L.data[i].uv = (per[n if w and k == 0 else k], d[o.data.loops[i].vertex_index // n])
    return o
def flat(poly, m, z, name='sheet'):      # flat panel with world-unit UVs
    o = mesh(name, [(x, y, z) for x, y in poly], [tuple(range(len(poly)))], m, 0); L = o.data.uv_layers.new(name='UVMap')
    for i, q in enumerate(o.data.loops): v = o.data.vertices[q.vertex_index].co; L.data[i].uv = (v.x, v.y)
    return o
def quarter(o0, z0, o1, z1, n=6, turn=1):      # rounded profile corner from (o0, z0) to (o1, z1)
    return [(o0 + (o1 - o0) * (1 - math.cos(t) if turn > 0 else math.sin(t)), z0 + (z1 - z0) * (math.sin(t) if turn > 0 else 1 - math.cos(t))) for t in [k / n * math.pi / 2 for k in range(n + 1)]]
def cap_reach(z, ztop, reach, leg): return reach + (leg - reach) * max(0, min(1, (z - RIM) / (ztop - RE - RIM)))      # how far the leather runs along a side at height z
CAP_LID, CAP_TRAY = (LID_H, 1.62, 2.86), (SHOULDER, 1.58, .98); LINE_W, LINE_S = .072, .046      # (height, reach at the seam, reach at the fold); foil line on the edge of the leather and its distance from it
def corner_cap(cap, m, gold, up=1, lift=.024):
    """bookbinder's corner. Follows both sides, rolls over the edge and ends on a straight diagonal on top (up = 1) or underneath (up = -1). Its edges dive into the cloth, and one foil strip runs round the whole of it. Returns all four corners"""
    ztop, reach, leg = cap; rows = [(RIM * (1 - math.cos(t)), RIM * (1 - math.sin(t)), math.cos(t), -math.sin(t), k) for t, k in ((1.40, -.15), (1.05, .25), (.62, .65), (.25, .92))]
    rows += [(0., RIM + (ztop - RE - RIM) * k / 12, 1., 0., 1.) for k in range(13)] + [(RE * (1 - math.cos(t)), ztop - RE + RE * math.sin(t), math.cos(t), math.sin(t), 1.) for t in [k / 7 * math.pi / 2 for k in range(1, 8)]] + [(RE + (leg / 2 - .004 - RE) * k / 12, ztop, 0., 1., 1.) for k in range(1, 13)]
    INS = (0, .005, .014, .030, .055); LF = (-.18, .50, .82, .97, 1.); G, E1, E2 = [], [], []; W2, D2 = OW / 2, OD / 2
    for off, z, nr, nz, kl in rows:
        a = cap_reach(z, ztop, reach, leg) - (off if nz > 0 else 0); r = max(RC - off, .003); x, y = W2 - off, D2 - off; e = max(a - off - r, .0004); q = []
        for i, l_ in zip(INS, LF): i = min(i, e * .9 * (LF.index(l_) / 4)); q.append((i, l_ if e > .06 else l_ * e / .06))
        st = [(e - i, l_) for i, l_ in q] + [(e * (1 - k / 5) - q[-1][0] * (1 - k / 5), q[-1][1]) for k in range(1, 5)]; row = [((x, y - r - d), (1, 0), l_) for d, l_ in st] + [((x - r + r * math.cos(t), y - r + r * math.sin(t)), (math.cos(t), math.sin(t)), q[-1][1]) for t in [k / 14 * math.pi / 2 for k in range(15)]] + [((x - r - d, y), (0, 1), l_) for d, l_ in reversed(st)]
        G.append([Vector((*p, z)) + Vector((n[0] * nr, n[1] * nr, nz)) * lift * (l_ * kl if kl > 0 else kl) for p, n, l_ in row]); N1, N2 = Vector((nr, 0, nz)).normalized(), Vector((0, nr, nz)).normalized()
        if kl > .6: E1.append((Vector((x, y - r - e, z)), N1)); E2.append((Vector((x - r - e, y, z)), N2))
    c = loft(G, m, closed=False, name='cap', sm=75); L = c.data.uv_layers.new(name='UVMap')
    for q, l in zip(c.data.loops, L.data): v = c.data.vertices[q.vertex_index].co; l.uv = ((v.x + v.y) * .7, (v.x - v.y) * .7 + v.z)
    E = E1 + E2[::-1]; line = strip([p for p, _ in E], LINE_W, gold, [n for _, n in E], ends='butt', shift=LINE_S, h=.013, name='capline'); I = []; bpy.context.view_layer.update()
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)): I += [(o, (Matrix.Translation((0, 0, ztop)) @ Matrix.Diagonal((sx, sy, -1, 1))) if up < 0 else Matrix.Diagonal((sx, sy, 1, 1))) for o in (c, line)]
    o = merge(I, 'corner-caps'); retire(c); retire(line)
    if up < 0: co = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', co); co[2::3] = np.maximum(co[2::3], 0); o.data.vertices.foreach_set('co', co); o.data.update()      # the box still stands flat on the table
    return o
def laps(z0, z1, m):
    """the cloth of the long sides comes round the corner and is glued down on the short ones: one thickness of linen, with a soft edge just outside the leather"""
    L = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            Y = lambda a: sy * (OD / 2 - a); R_ = [[(sx * (OW / 2 + t), Y(a), z) for a, t in ((1.2, .0055), (3.02, .0055), (3.045, .0045), (3.056, .002), (3.060, -.002))] for z in np.linspace(z0, z1, 6)]; o = loft(R_, m, closed=False, name='lap', sm=60); u = o.data.uv_layers.new(name='UVMap')
            for i, q in enumerate(o.data.loops): v = o.data.vertices[q.vertex_index].co; u.data[i].uv = (v.y + .013, v.z + .021)
            L.append(o)
    return L
def side_line(z, m, cap, w=.050, up=1):
    """foil line round the box at height z, on each side from leather to leather"""
    a = cap_reach(z if up > 0 else cap[0] - z, *cap) + LINE_S; O = []
    for k, (L, d) in enumerate(((OW, OD), (OD, OW), (OW, OD), (OD, OW))): M = Matrix.Rotation(k * math.pi / 2, 4, 'Z'); O.append(strip([M @ Vector((x, -d / 2 - .001, z)) for x in np.linspace(-L / 2 + a, L / 2 - a, 9)], w, m, M @ Vector((0, -1, 0)), ends='butt', name='sideline'))
    return O
def wave_band(z, m, cap, pitch=.72, w=.036):
    """foil scallops round the box, like the sea on old charts"""
    arc = lambda r: strip([(r * math.cos(t), 0, r * .74 * math.sin(t)) for t in np.linspace(.0, math.pi, 21)], w, m, (0, -1, 0), ends='round', name='wave'); src = [arc(pitch * .46), arc(pitch * .30), arc(pitch * .14)]; I = []
    for side, L in ((0, OW), (1, OD), (2, OW), (3, OD)):
        n = int((L - 2 * cap_reach(z + pitch * .36, *cap) - .55) / pitch); h = (OD if side % 2 == 0 else OW) / 2 + .001
        for i in range(n): x = (i - (n - 1) / 2) * pitch; M = Matrix.Rotation(side * math.pi / 2, 4, 'Z') @ Matrix.Translation((x, -h, z)); I += [(s, M) for s in src]
    o = merge(I, 'waves'); [retire(s) for s in src]; return o
def neck_laps(prof, m):
    """the ivory paper overlaps once at each corner of the neck: it comes round from the short side and ends on the long one"""
    O = []; W2, D2 = OW / 2, OD / 2
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        G = []; S_ = [0]
        for (o0, z0), (o1, z1) in zip(prof, prof[1:]): S_.append(S_[-1] + math.hypot(o1 - o0, z1 - z0))
        for i, (off, z) in enumerate(prof):
            a, b = prof[max(0, i - 1)], prof[min(len(prof) - 1, i + 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); no, nz = -t.y, t.x; r = max(RN - off, .012); x, y = W2 - off, D2 - off; row = []
            for k in range(9): u = math.pi / 4 * (1 + k / 8); row.append((Vector((x - r + r * math.cos(u), y - r + r * math.sin(u))), Vector((math.cos(u), math.sin(u))), min(1, k / 2)))
            for d in (.10, .30, .50, .585, .600, .608, .612): row.append((Vector((W2 - RN - d, y)), Vector((0, 1)), 1. if d < .59 else {.600: .75, .608: .35, .612: -.3}[d]))
            G.append([((p.x - n.x * no * .009 * l_) * sx, (p.y - n.y * no * .009 * l_) * sy, z + nz * .009 * l_) for p, n, l_ in row])
        o = loft(G, m, closed=False, name='necklap', sm=60); u = o.data.uv_layers.new(name='UVMap'); w = len(G[0])
        for i, q in enumerate(o.data.loops): v = o.data.vertices[q.vertex_index].co; u.data[i].uv = (v.x + .017, S_[q.vertex_index // w] + .4)
        O.append(o)
    return O
def base():
    O = []; red = cloth('linen', LINEN); dk = leather(); gold = foil(); vel = velvet(); neck = cloth('neck-paper', '#EFE3CB', pitch=.045, depth=.25, sheen=.1, slub=.05); w = T - NECK
    pr = [(.55, .012), (.14, .0)] + [(o, z) for o, z in quarter(.13, .0, .0, .13, turn=-1)] + [(0, .4), (0, .8)] + quarter(0, SHOULDER - RIM, RIM, SHOULDER) + [(w + .03, SHOULDER)]; O.append(wrap(pr, red, 'tray-wrap')); O.append(flat(rrect(OW - 1.0, OD - 1.0, .1), mat('tray-under', '#7E3F38', rough=.8), .012))
    # the ivory neck: round at the corners outside and inside, one soft edge all the way, a paper lap at each corner
    np_ = [(w, SHOULDER - .04), (w, SHOULDER + .10), (w, H - .10)] + quarter(w, H - .10, w + .075, H, n=8)[1:] + quarter(w + .075, H, T, H - .10, n=8, turn=-1)[1:] + [(T, H - .30)]; O.append(wrap(np_, neck, 'neck', r=RN)); O += neck_laps([(w, SHOULDER + .012)] + np_[1:-1] + [(T, H - .262)], neck); O.append(wrap([(w - .024, SHOULDER + .001), (w - .004, SHOULDER + .012), (w - .001, SHOULDER + .05)], gold, 'neck-foil', r=RN))
    # lining: starts just under the paper turn-in, soft cove into the floor
    O.append(wrap([(T + .0, H - .26), (T + .018, H - .285), (T + .020, .34)] + quarter(T + .020, .34, T + .20, .16, turn=1)[1:] + [(T + .6, .16)], vel, 'lining', r=RN + .10)); O.append(flat([p[:2] for p in ring(T + .6, 0)], vel, .16)); O += cord(T + .16, .235, mat('cord', '#C9A45C', rough=.4, sheen=.4, coat=.15)); O.append(wrap([(T - .002, H - .262), (T + .012, H - .270), (T + .012, H - .282), (T, H - .29)], mat('paper-edge', '#D8C7A6', rough=.8), 'turn-in', r=RN))
    O += laps(.14, SHOULDER - RIM, red); O.append(corner_cap(CAP_TRAY, dk, gold, up=-1)); O += side_line(.20, gold, CAP_TRAY, .046, up=-1) + side_line(.275, gold, CAP_TRAY, .024, up=-1); return join([o for o in O if o], 'box-base')
# ---------- lid art. Panel coordinates: x -12.4..12.4, y -6.9..6.9, waterline at y = -3.6
# the Merlion in profile, traced from a side view of the statue (x right, y down, 866 units tall); locks end in hooked tips
M_BODY = [(66, 560), (50, 640), (45, 705), (50, 765), (62, 832), (84, 905), (120, 936), (340, 936), (374, 902), (392, 840), (387, 772), (374, 705), (369, 640), (376, 575), (388, 500), (388, 430), (300, 420), (120, 420)]
M_FIN = [(372, 690), (366, 632), (372, 588), (384, 545), (384, 490), (386, 458), (404, 443), (428, 435), (450, 441), (456, 458), (447, 482), (430, 508), (412, 540), (399, 580), (390, 630), (384, 680)]
M_FACE = [(286, 70), (316, 80), (337, 97), (350, 119), (372, 118), (385, 134), (380, 150), (403, 154), (434, 166), (453, 187), (456, 212), (445, 240), (424, 257), (400, 250), (378, 253), (363, 267), (361, 285), (375, 299), (399, 298), (411, 313), (409, 335), (393, 354), (382, 364), (387, 400), (390, 440), (382, 480), (330, 480), (300, 300)]
M_MOUTH = [(352, 262), (380, 244), (424, 248), (418, 276), (404, 306), (372, 306), (352, 292)]
M_NOSE = [(424, 163), (440, 168), (456, 186), (459, 206), (446, 211), (430, 200), (420, 182)]
M_LOCKS = [      # (height, outline, strands), back to front; each lower tier disappears under the one above
    (.215, [(78, 410), (64, 465), (50, 515), (30, 556), (8, 576), (22, 594), (52, 592), (84, 578), (104, 590), (132, 584), (150, 568), (170, 578), (202, 574), (228, 556), (246, 480), (236, 410)], [[(104, 432), (92, 495), (66, 548), (30, 580)], [(150, 440), (140, 505), (118, 560), (100, 578)], [(196, 440), (194, 505), (180, 548), (166, 566)]]),
    (.250, [(76, 260), (62, 325), (46, 385), (26, 420), (4, 432), (20, 450), (50, 448), (80, 430), (100, 442), (128, 438), (148, 422), (170, 436), (198, 434), (220, 414), (232, 300), (180, 250)], [[(108, 280), (94, 345), (66, 400), (26, 437)], [(150, 280), (140, 345), (116, 400), (98, 428)], [(192, 280), (190, 345), (178, 395), (166, 420)]]),
    (.285, [(296, 70), (222, 74), (190, 180), (188, 300), (196, 380), (206, 428), (226, 458), (248, 462), (268, 444), (290, 462), (318, 468), (338, 448), (330, 360), (312, 270), (302, 170)], [[(248, 96), (218, 180), (216, 280), (222, 370), (240, 446)], [(276, 96), (250, 180), (250, 280), (258, 370), (268, 430)], [(296, 120), (278, 200), (282, 290), (296, 375), (314, 448)]]),
    (.320, [(262, 62), (200, 68), (138, 88), (92, 124), (64, 178), (48, 232), (30, 270), (6, 288), (22, 306), (54, 302), (82, 284), (104, 296), (134, 290), (160, 274), (186, 262), (206, 210), (228, 150), (270, 96)], [[(236, 78), (166, 110), (114, 172), (86, 236), (24, 295)], [(248, 84), (190, 128), (150, 190), (126, 246), (104, 282)], [(200, 80), (134, 114), (88, 176), (66, 232)]]),
    (.345, [(246, 60), (292, 66), (316, 96), (327, 150), (340, 225), (354, 290), (372, 352), (386, 420), (390, 500), (386, 560), (394, 590), (380, 606), (356, 596), (330, 562), (312, 528), (324, 470), (316, 400), (298, 310), (282, 210), (262, 130)], [[(290, 90), (300, 170), (314, 250), (336, 330), (356, 410), (362, 500), (376, 590)], [(268, 84), (286, 180), (302, 270), (324, 360), (340, 440), (340, 520), (356, 582)]]) ]
def merlion(up, ln, tone, ivo, near, sea, zp):
    """profile looking right: scaled body with the curled tail in front, open mouth, five layers of mane, water arching into the bay"""
    k = 4.75 / 866; X = lambda x, y: ((x - 230) * k - 7.10, WL + .22 + (936 - y) * k); soft = lambda P, n=3: [(p.x, p.y) for p in spline([(a, b, 0) for a, b in P + P[:1]], len(P) * n + 1)[:-1]]; dark = tone('ink', '#4A3B36', ao=0)
    # water first, behind the head: a paper arc with foil edges, falling clear of the towers
    x0, y0 = X(392, 280); arc = lambda a, b, d: [(p.x, p.y) for p in spline([(x0, y0 + d, 0), (x0 + .42 * a, y0 + .17 * b, 0), (x0 + .82 * a, y0 - .20 * b, 0), (x0 + 1.12 * a, y0 - 1.25, 0), (x0 + 1.27 * a, y0 - 2.5, 0), (x0 + 1.34 * a, WL - .1, 0)], 40)]; hi, lo = arc(1.12, 1.15, .045), arc(.80, .55, -.045)
    up(hi + lo[::-1], .075, tone('spray', '#C3D9D2'), 0, .02); ln(hi, .076, .018, ends='point'); ln(lo, .076, .018, ends='point'); [ln([((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(hi, lo)], .076, .010, ends='point') for t in (.34, .67)]
    up([X(*p) for p in soft(M_BODY)], .195, ivo, 0, .04); up([X(*p) for p in soft(M_FIN)], .245, ivo, 0, .035); up([X(*p) for p in M_MOUTH], .13, tone('mouth', '#B4533F'), 0, .02); up([X(*p) for p in soft(M_FACE)], .255, ivo, 0, .045); up([X(*p) for p in soft(M_NOSE)], .285, ivo, 0, .03)
    # scales: every arc is cut to the part that lies well inside the body and clear of the eyelet in the tail
    B = [Vector(p) for p in soft(M_BODY, 4)]; hole = Vector((292, 782))
    def deep(p):
        q = Vector(p); ins = False
        for a, b in zip(B, B[1:] + B[:1]):
            if (a.y > q.y) != (b.y > q.y) and q.x < (b.x - a.x) * (q.y - a.y) / (b.y - a.y) + a.x: ins = not ins
        return ins and min((q - (a + (b - a) * max(0, min(1, (q - a).dot(b - a) / max(1e-9, (b - a).length_squared))))).length for a, b in zip(B, B[1:] + B[:1])) > 13 and (q - hole).length > 44 and not (q.x > 318 and q.y < 800)
    for r in range(11):
        for c in range(-1, 9):
            x, y = 40 + c * 46 + (r % 2) * 23, 560 + r * 33; run = []
            for t in np.linspace(0, math.pi, 17):
                p = (x - 21.5 * math.cos(t), y + 25 * math.sin(t) ** .8)
                if deep(p): run.append(p)
                elif len(run) > 4: ln([X(*q) for q in run], .196, .0125, ends='point'); run = []
                else: run = []
            if len(run) > 4: ln([X(*q) for q in run], .196, .0125, ends='point')
    cx, cy = X(292, 782); ln([(cx + 24 * k * math.cos(t), cy + 29 * k * math.sin(t)) for t in np.linspace(0, TAU, 40)[:-1]], .196, .019, True); up([(cx + 19 * k * math.cos(t), cy + 24 * k * math.sin(t)) for t in np.linspace(0, TAU, 32)[:-1]], .197, sea, 0, .004)
    ln([X(*p) for p in ((330, 905), (358, 850), (356, 780), (342, 715), (326, 672), (330, 640), (346, 622))], .196, .015, sm=True, ends='point'); ln([X(*p) for p in ((436, 454), (418, 478), (400, 515), (388, 560), (380, 610))], .246, .013, sm=True, ends='point')
    for h, P, L in M_LOCKS:
        up([X(*p) for p in soft(P)], h, ivo, 0, .035); [ln([X(*p) for p in l], h + .001, .0150, sm=True, ends='point') for l in L]
    # face: brow, small eye, flared nose with one foil line, whisker folds, lips and chin
    zf = .256; ln([X(*p) for p in ((341, 138), (356, 131), (371, 133), (382, 143))], zf, .0165, sm=True, ends='point'); up([X(361 + 8.5 * math.cos(t), 152 + 5.5 * math.sin(t)) for t in np.linspace(0, TAU, 24)[:-1]], zf + .012, dark, 0, .008)
    ln([X(*p) for p in ((418, 178), (424, 200), (438, 212), (455, 212))], .286, .0150, sm=True, ends='point'); [ln([X(*p) for p in q], zf, .0085, sm=True, ends='point') for q in (((412, 222), (401, 228), (389, 228)), ((416, 233), (404, 239), (391, 239)), ((408, 211), (398, 217), (388, 217)))]
    ln([X(*p) for p in ((378, 160), (366, 180), (354, 210), (350, 240), (352, 268))], zf, .0130, sm=True, ends='point'); ln([X(*p) for p in ((374, 316), (390, 324), (404, 318))], zf, .0110, sm=True, ends='point'); ln([X(*p) for p in ((436, 247), (420, 249), (400, 242), (376, 245), (360, 258))], zf, .0120, sm=True, ends='point')
ZK = .72      # overall flatness of the relief
WL = -3.6
def art(zp):
    O = []; gold = foil(); tone = lambda n, c, **k: mat('paper-' + n, c, **{**dict(rough=.62, bump=.12, bump_scale=30, spec=.35, ao=.55, ao_dist=.35, sheen=.1), **k}); far, mid, near, ivo, sea, sea2, grn = tone('far', '#E8D0AE'), tone('mid', '#E2A67E'), tone('near', '#C9674A'), tone('ivory', '#F8F1E2'), tone('sea', '#8DB4AE'), tone('sea2', '#4F8A86'), tone('green', '#6F9A78')
    def up(poly, h, m, z=0., r=.035, name='relief'):
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])); o = prism(poly if a > 0 else poly[::-1], h, m, (0, 0, zp + z * ZK), r=r, seg=3, name=name); o.scale.z = ZK; O.append(o); return o
    def ln(pts, z, w=.030, cyc=False, sm=False, ends='round'):
        if sm: pts = [(p.x, p.y) for p in spline([(p[0], p[1], 0) for p in pts], max(14, 7 * len(pts)))]
        O.append(strip([(p[0], p[1], zp + z * ZK) for p in pts], w * 2.6, gold, cyc=cyc, ends=ends, h=.012))
    def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    def circ(x, y, r, n=64, a0=0., a1=TAU): return [(x + r * math.cos(a0 + (a1 - a0) * k / n), y + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + (a1 - a0 < TAU - .01))]
    def blockt(x0, x1, top, m, h, z=0., cap=None): up(rect(x0, WL - .4, x1, top) if cap is None else cap, h, m, z)
    def windows(kind, x0, x1, y0, y1, z, nx, ny, top=None):
        """windows inside an inset foil frame. Every line ends on the frame. top(x) = upper edge of the frame, for slanted and round roofs"""
        top = top or (lambda x: y1); w = .020; X_ = np.linspace(x0, x1, 41); ln([(x0, y0), (x1, y0)] + [(x, top(x)) for x in reversed(X_ if abs(top((x0 + x1) / 2) - (top(x0) + top(x1)) / 2) > 1e-6 else (x0, x1))], z, .017, True)
        def span(y): ok = [x for x in np.linspace(x0, x1, 401) if top(x) >= y]; return (ok[0], ok[-1]) if ok else None
        if kind in ('fins', 'grid'):
            for i in range(1, nx): x = x0 + (x1 - x0) * i / nx; ln([(x, y0), (x, top(x))], z, w * .62, ends='butt')
        if kind in ('bands', 'grid', 'corridor'):
            for j in range(1, ny):
                y = y0 + (y1 - y0) * j / ny; q = span(y)
                if q: ln([(q[0], y), (q[1], y)], z, w * .62, ends='butt')
        if kind == 'corridor': O.append(chips([(x0 + (x1 - x0) * (i + .5) / nx - .045, y0 + (y1 - y0) * (j + .34) / ny, .09, (y1 - y0) / ny * .40) for i in range(nx) for j in range(ny) if (i * 3 + j) % 5], zp + z * ZK, gold))
        if kind == 'panes': dx, dy = (x1 - x0) / nx, (y1 - y0) / ny; O.append(chips([(x0 + dx * (i + .20), y0 + dy * (j + .22), dx * .60, dy * .56) for i in range(nx) for j in range(ny) if top(x0 + dx * (i + .5)) > y0 + dy * (j + 1) - .02], zp + z * ZK, gold))
    # sun with rays, two banks of cloud
    sx, sy = 4.15, 3.72; up(circ(sx, sy, 1.55, 96), .045, tone('sun', '#E7806A'), 0, .03); ln(circ(sx, sy, 1.76, 96), .010, .034, True)
    for i in range(32):
        a = i / 32 * TAU; r1 = 2.35 if i % 2 else 2.08; ln([(sx + 1.94 * math.cos(a), sy + 1.94 * math.sin(a)), (sx + r1 * math.cos(a), sy + r1 * math.sin(a))], .008, .024)
    def cloud(x, y, k, m):
        P_ = []
        for cx, cy, r, a0, a1 in ((1.45, .0, .42, -1.57, .9), (.62, .34, .62, .35, 2.2), (-.45, .22, .50, .9, 2.7), (-1.35, .0, .42, 1.3, 4.71)): P_ += circ(x + cx * k, y + cy * k, r * k, 14, a0, a1)
        up(P_, .060, m, 0, .03); ln([(x - 1.25 * k, y - .20 * k), (x + .35 * k, y - .20 * k)], .064, .02); ln([(x - .1 * k, y - .02 * k), (x + 1.25 * k, y - .02 * k)], .064, .02)
    cloud(-8.9, 4.75, 1.0, ivo); cloud(9.75, 5.05, .85, ivo); cloud(.05, 5.25, .70, ivo)
    # far layer: housing blocks and downtown behind everything
    q = random.Random(12); x = -12.70; prof = [(x, WL - .3)]
    while x < 12.5: w = q.uniform(.62, 1.15); t = WL + 1.7 + 1.5 * math.exp(-((x + 3.6) / 3.4) ** 2) + q.uniform(0, 1.25); w = min(w, 12.70 - x); prof += [(x, t), (x + w - .10, t), (x + w - .10, t - .28), (x + w, t - .28)] if w > .3 else []; x += w
    prof += [(12.70, prof[-1][1]), (12.70, WL - .3)]; up(prof, .050, far, 0, .02)
    # flyer: foil wheel with capsules
    fx, fy, fr = 7.55, WL + 3.05, 2.45; ln(circ(fx, fy, fr, 128), .062, .050, True); ln(circ(fx, fy, fr - .20, 128), .062, .026, True)
    for i in range(28): a = i / 28 * TAU; ln([(fx + .22 * math.cos(a), fy + .22 * math.sin(a)), (fx + (fr - .2) * math.cos(a), fy + (fr - .2) * math.sin(a))], .058, .014); O.append(at(cyl(.115, .075, (0, 0, 0), ivo, r=.03, seg=24), (fx + (fr + .19) * math.cos(a), fy + (fr + .19) * math.sin(a), zp + .02)))
    up(circ(fx, fy, .24, 40), .11, ivo, 0, .03); [ln([(fx + s * .12, fy), (fx + s * 1.35, WL - .1)], .068, .055) for s in (-1, 1)]
    # downtown: four towers, each with its own facade
    arc_top = lambda c, r, y: (lambda x: y + math.sqrt(max(0, r * r - (x - c) ** 2)))
    x0, x1, t = -4.45, -3.45, WL + 5.0; blockt(x0, x1, t, mid, .085, 0, [(x0, WL - .3), (x1, WL - .3), (x1, t), (x0, t - .75)]); windows('fins', x0 + .15, x1 - .15, WL + .30, t, .086, 5, 1, lambda x: t - .75 + .75 * (x - x0) / (x1 - x0) - .19)
    x0, x1, t = -3.30, -2.10, WL + 6.35; blockt(x0, x1, t, near, .110, 0, [(x0, WL - .3), (x1, WL - .3), (x1, t - .9), (x1 - .22, t - .9), (x1 - .22, t - .3), (x1 - .42, t - .3), (x1 - .42, t), (x0 + .42, t), (x0 + .42, t - .3), (x0 + .22, t - .3), (x0 + .22, t - .9), (x0, t - .9)]); windows('panes', x0 + .15, x1 - .15, WL + .30, t - 1.05, .111, 4, 13); windows('fins', x0 + .36, x1 - .36, t - .84, t - .42, .111, 4, 1)
    x0, x1, t = -1.98, -1.08, WL + 5.35; cx, r = (x0 + x1) / 2, (x1 - x0) / 2; blockt(x0, x1, t, mid, .085, 0, [(x0, WL - .3), (x1, WL - .3), (x1, t - r)] + circ(cx, t - r, r, 24, 0, math.pi)[1:-1] + [(x0, t - r)]); windows('bands', x0 + .15, x1 - .15, WL + .30, t, .086, 1, 17, arc_top(cx, r - .15, t - r))
    x0, x1, t = -.98, .02, WL + 4.25; blockt(x0, x1, t, near, .105, 0); windows('grid', x0 + .15, x1 - .15, WL + .30, t - .16, .106, 3, 7)
    # esplanade: two spiky shells
    for cx, r, m in ((2.15, 1.02, near), (.92, 1.18, mid)):
        up([(cx - r, WL - .3)] + [(cx + r * math.cos(t), WL + .05 + r * .92 * math.sin(t)) for t in np.linspace(math.pi, 0, 40)] + [(cx + r, WL - .3)], .15 if m is near else .17, m, 0, .04); zt = (.15 if m is near else .17) + .002
        for k in range(1, 6): rr_ = r * (k / 6); ln([(cx + rr_ * math.cos(t), WL + .05 + r * .92 * math.sin(t)) for t in np.linspace(.12, math.pi - .12, 24)], zt, .015)
        for y in (.25, .5, .75): c = math.sqrt(1 - y * y) * r * .97; ln([(cx - c, WL + .05 + r * .92 * y), (cx + c, WL + .05 + r * .92 * y)], zt, .015)
    # Marina Bay Sands: three splayed towers under the long boat
    for i in range(3):
        bx = 3.62 + i * 1.16; t = WL + 3.55; up([(bx - .10, WL - .3), (bx + .34, WL - .3), (bx + .52, WL + 1.7), (bx + .66, WL - .3), (bx + .98, WL - .3), (bx + .80, WL + 1.7), (bx + .80, t), (bx + .20, t), (bx + .10, WL + 1.7)], .17, ivo, 0, .03)
        for k in range(14):      # floors, kept a little inside both edges of the leg they are on
            y = WL + .05 + k * .255; v = (y - WL + .3) / 2.0; u = (y - WL - 1.7) / 1.85
            for a, b in ([(bx - .10 + .20 * v, bx + .34 + .18 * v), (bx + .66 - .14 * v, bx + .98 - .18 * v)] if v < .97 else [(bx + .10 + .10 * u, bx + .80)] if v > 1.03 else []): ln([(a + .085, y), (b - .085, y)], .171, .0115)
    up([(3.20, WL + 3.62), (3.55, WL + 3.50), (7.05, WL + 3.50), (7.72, WL + 3.72), (7.80, WL + 3.86), (3.12, WL + 3.86)], .24, ivo, 0, .04); ln([(3.25, WL + 3.84), (7.70, WL + 3.84)], .242, .022)
    for k in range(9): O.append(at(blob(.085, grn, k, sub=2), (3.55 + k * .42, WL + 3.98, zp + .13)))
    # lotus museum in front of the towers
    lx, ly = 4.55, WL + .02
    for i, (a, L) in enumerate([(-1.25, 1.25), (-.80, 1.45), (-.38, 1.55), (0, 1.55), (.38, 1.55), (.80, 1.45), (1.25, 1.25)]):
        w = .30; tip = Vector((math.sin(a), math.cos(a))); s = Vector((tip.y, -tip.x)); P_ = [Vector((lx, ly)) + tip * (L * t) + s * (w * math.sin(math.pi * (.12 + .74 * t)) * sg) for sg, T_ in ((1, np.linspace(0, 1, 12)), (-1, np.linspace(1, 0, 12))) for t in T_]; up([(p.x, p.y) for p in P_], .20 + .02 * (3 - abs(i - 3)), tone('petal', '#F7E6D8'), .06, .04); ln([(lx + tip.x * L * .30, ly + tip.y * L * .30), (lx + tip.x * L * .82, ly + tip.y * L * .82)], .27 + .02 * (3 - abs(i - 3)), .015)
    # supertrees
    for cx, t, k in ((9.25, 2.7, 1.), (10.45, 3.45, 1.15), (11.45, 2.35, .85)):
        up([(cx - .16 * k, WL - .3), (cx + .16 * k, WL - .3), (cx + .10 * k, WL + t * .72), (cx + .78 * k, WL + t), (cx - .78 * k, WL + t), (cx - .10 * k, WL + t * .72)], .17, grn, 0, .03)
        for i in range(9): u = -1 + i / 4; ln([(cx + u * .09 * k, WL + t * .62), (cx + u * .20 * k, WL + t * .80), (cx + u * .82 * k, WL + t + .10)], .172, .016, sm=True)
        ln([(cx + math.cos(a) * .84 * k, WL + t + .10 + math.sin(a) * .16 * k) for a in np.linspace(0, math.pi, 20)], .172, .022)
        for i in range(5): y = WL + .25 + i * t * .10; ln([(cx - .13 * k, y), (cx + .13 * k, y + .10)], .172, .014)
    # control tower and a small aircraft with its trail, far left
    tx = -10.75; up([(tx - .16, WL - .3), (tx + .16, WL - .3), (tx + .16, WL + 3.6), (tx - .16, WL + 3.6)], .13, ivo, 0, .03); up([(tx - .34, WL + 3.5), (tx + .34, WL + 3.5), (tx + .72, WL + 4.25), (tx - .72, WL + 4.25)], .17, ivo, 0, .04); up([(tx - .32, WL + 4.33), (tx + .32, WL + 4.33), (tx + .40, WL + 4.68), (tx - .40, WL + 4.68)], .16, near, 0, .03); up(circ(tx, WL + 4.98, .27, 40), .17, tone('sun', '#E7806A'), 0, .05); ln([(tx, WL + .2), (tx, WL + 3.3)], .132, .03); [ln([(tx - .36 - .17 * j, WL + 3.72 + j * .27), (tx + .36 + .17 * j, WL + 3.72 + j * .27)], .172, .020) for j in (0, 1)]
    A = Vector((-5.75, 4.75)); d = Vector((.94, .34)); s = Vector((-.34, .94)); L_ = lambda q: [tuple(A + d * a + s * b) for a, b in q]
    up(L_([(1.0, 0), (.86, .11), (.45, .15), (.18, .15), (-.38, .98), (-.60, .98), (-.28, .15), (-.72, .10), (-.96, .42), (-1.12, .42), (-.98, 0), (-1.12, -.42), (-.96, -.42), (-.72, -.10), (-.28, -.15), (-.60, -.98), (-.38, -.98), (.18, -.15), (.45, -.15), (.86, -.11)]), .16, ivo, .02, .04); ln([tuple(A - d * 1.35), tuple(A - d * 2.6 + s * .10), tuple(A - d * 4.3 + s * .75)], .010, .030, sm=True); ln([tuple(A - d * 1.45 + s * .25), tuple(A - d * 2.5 + s * .36), tuple(A - d * 3.5 + s * .78)], .010, .018, sm=True)
    # housing blocks and shophouses on the left bank
    for x0, x1, t in ((-9.98, -8.66, 2.75),):
        up(rect(x0, WL - .3, x1, WL + t), .10, mid, 0, .03); windows('corridor', x0 + .13, x1 - .13, WL + .27, WL + t - .14, .101, 5, 6)
    merlion(up, ln, tone, ivo, near, sea, zp)
    up([(p[0], p[1]) for p in [(-8.45, WL - .3), (-5.80, WL - .3), (-5.85, WL + .10), (-6.35, WL + .38), (-7.0, WL + .30), (-7.7, WL + .42), (-8.3, WL + .20)]], .30, sea2, 0, .05)
    # sea: three overlapping bands with crests, foil ripples
    def band(y, amp, wl, ph, h, m, yb): pts = [(x, y + amp * (math.sin(x / wl * TAU + ph) + .35 * math.sin(2 * x / wl * TAU + ph * 2 + .6))) for x in np.linspace(12.70, -12.70, 150)]; up([(-12.70, yb), (12.70, yb)] + pts, h, m, 0, .035); return pts[::-1]
    for y, amp, wl, ph, h, m in ((WL + .02, .10, 3.1, .4, .20, sea), (WL - 1.05, .13, 3.9, 2.0, .25, sea2), (WL - 2.25, .13, 4.6, 4.0, .30, tone('sea3', '#33606A'))):
        p = band(y, amp, wl, ph, h, m, -7.20); ln([(a, b - .13) for a, b in p], h + .003, .026)
        for j in range(9): x = -11.2 + j * 2.8 + (ph % 1.4); [ln([(x + e * .16, y - .48 - e * .15), (x + .55, y - .56 - e * .15), (x + 1.1 - e * .16, y - .48 - e * .15)], h + .003, .018, sm=True) for e in (0, 1)] if x < 10.7 else None
    return O
def lid():
    """lid with its origin on the lower rim plane, centred. Put it at z = SHOULDER to close the box"""
    O = []; red = cloth('linen', LINEN); dk = leather(); gold = foil(); vel = velvet(); cream = cloth('art-paper', '#F3E7CF', pitch=.042, depth=.18, sheen=.05, slub=.03); h = LID_H; w = T - NECK - .02; fx, fy = OW / 2 - 1.62, OD / 2 - 1.62
    pr = [(w, .10), (w, .03), (w - .03, 0.), (.07, 0.)] + quarter(.07, 0, 0, .07, turn=-1)[1:] + [(0, .5), (0, 1.0), (0, h - .13)] + quarter(0, h - .13, .13, h)[1:] + [(.6, h), (1.1, h), (1.545, h)] + quarter(1.545, h, 1.62, h - .085, turn=-1)[1:] + [(1.62, h - WELL)]; O.append(wrap(pr, red, 'lid-wrap'))
    # the frame corners are nearly square inside; art paper lies in the well
    O.append(flat(rrect(2 * fx + .02, 2 * fy + .02, .01), cream, h - WELL)); O += art(h - WELL)
    for off, lw in ((1.38, .078), (1.22, .034)):      # double foil line on the frame, each side ends at the foil edge of the leather
        for L, d, a in ((OW, OD, 0), (OD, OW, 1), (OW, OD, 2), (OD, OW, 3)): M = Matrix.Rotation(a * math.pi / 2, 4, 'Z'); b = CAP_LID[2] - off + LINE_S * 1.41; O.append(strip([M @ Vector((x, -d / 2 + off, h)) for x in np.linspace(-L / 2 + b, L / 2 - b, 7)], lw, gold, ends='butt', name='frameline'))
    O.append(corner_cap(CAP_LID, dk, gold)); O += laps(RIM, h - .13, red); O.append(wave_band(.215, gold, CAP_LID)); O += side_line(.150, gold, CAP_LID, .046)
    # inside: turned-in cloth, then flocked lining
    O.append(wrap([(w - .012, .0), (w, .02), (w + .012, .50), (w, .505)], red, 'lid-turnin')); O.append(wrap([(w + .002, .46), (w + .004, h - .52)] + quarter(w + .004, h - .52, w + .16, h - .36)[1:] + [(w + .5, h - .36)], vel, 'lid-lining')); O.append(flat([p[:2] for p in ring(w + .5, 0)], vel, h - .36)); O[-1].data.flip_normals(); O += cord(w + .15, h - .44, mat('cord', '#C9A45C', rough=.4, sheen=.4, coat=.15))
    zi = h - .361; down = (0, 0, -1)
    for off, lw in ((1.35, .066), (1.55, .028)): O.append(strip([(x, y, zi) for x, y in rrect(OW - 2 * off, OD - 2 * off, .5, 12)], lw, gold, down, cyc=True, name='innerline'))
    # blind-stamped sea pattern: the same velvet, pressed up by a hair, no foil
    pw, rh = 2.16, .57; far_ = lambda p: all(math.hypot(p[0] - a, p[1] - b) > pw / 2 + .045 for a, b in ((-pw / 2, -rh), (pw / 2, -rh), (0, -2 * rh)))      # each scale lies behind the ones in front of it
    src = [strip([(r * math.cos(t), r * math.sin(t), 0) for t in np.linspace(0, math.pi, 121) if far_((r * math.cos(t), r * math.sin(t)))][::3], .080, vel, down, ends='round', h=.020, name='emboss') for r in (1.03, .76, .49)]; I = []; hx, hy = OW / 2 - 2.6, OD / 2 - 2.5; rows = int((2 * hy - 1.03) / rh) + 1
    for j in range(rows):
        n = int(2 * hx / pw) - (j % 2); I += [(o, TRS(((i - (n - 1) / 2) * pw, -((rows - 1) * rh + 1.03) / 2 + j * rh, zi))) for i in range(n) for o in src]
    O.append(merge(I, 'emboss')); [retire(o) for o in src]
    # satin pull tab at the front
    sat = mat('satin', 'butter', rough=.32, sheen=.6, coat=.2, ao=.4); R = []
    for y, z in [(-OD / 2 + .30, .20), (-OD / 2 + .20, .02), (-OD / 2 + .02, -.035), (-OD / 2 - .20, -.05), (-OD / 2 - .48, -.02), (-OD / 2 - .60, .06), (-OD / 2 - .52, .13), (-OD / 2 - .24, .10), (-OD / 2 - .02, .085)]: R.append((y, z))
    sp = spline([(0, y, z) for y, z in R], 40); t = loft([[(x, p.y, p.z) for x in np.linspace(-.52, .52, 9)] for p in sp], sat, closed=False, name='tab', sm=80); s = t.modifiers.new('s', 'SOLIDIFY'); s.thickness = .022; O.append(t)
    return join(O, 'box-lid')
def close_lid(o, k=0.):
    """k = 0 closed ... 1 swung open: rises off the neck, then tips back over the rear edge"""
    a = max(0, min(1, k)); up = min(1, a / .3); e = max(0, (a - .25) / .75); e = e * e * (3 - 2 * e); th = -math.radians(108) * e; py, pz = OD / 2, 0.; dy, dz = -py, 0.; o.rotation_euler = (th, 0, 0); o.location = (0, py + dy * math.cos(th) - dz * math.sin(th) + 1.5 * e, SHOULDER + .55 * up + dy * math.sin(th) + dz * math.cos(th))
def build(opened=0.):
    b = base(); l = lid(); close_lid(l, opened); return [b, l]
REVIEW = dict(views=((-24, 30), (35, 22), (150, 22), (0, 82)), close=[(-22, 34, .30, (.24, .30, .95)), (30, 40, .28, (.62, .36, 1.)), (-38, 26, .20, (.02, .02, .7)), (28, 20, .20, (.96, .02, .6)), (0, 66, .19, (.06, .93, 1.)), (0, 66, .19, (.94, .07, 1.)), (-6, 52, .13, (.255, .47, 1.))])
