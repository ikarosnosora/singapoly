"""The island itself: Singapore's outline in a tray of clear sea. Terrain and sea bed are one height field; the water is real absorbing water, so shallows turn turquoise by themselves."""
import kit
from kit import *
import numpy as np, sys
sys.path.insert(0, HERE); import layout as L
def sdf(P, X, Y):
    """signed distance to a polygon, negative inside"""
    P = np.array(P); D = np.full(X.shape, 1e9); S = np.zeros(X.shape, bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b - a; w = (X - a[0], Y - a[1]); t = np.clip((w[0] * e[0] + w[1] * e[1]) / (e @ e), 0, 1); D = np.minimum(D, (w[0] - e[0] * t) ** 2 + (w[1] - e[1] * t) ** 2); c = (a[1] > Y) != (b[1] > Y); S ^= c & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return np.sqrt(D) * np.where(S, -1, 1)
def wave(X, Y, seed, k=6, f=1.): 
    r = np.random.RandomState(seed); Z = 0
    for i in range(k): a, p = r.uniform(0, 6.28, 2); q = f * r.uniform(.6, 1.8); Z = Z + np.sin((X * np.cos(a) + Y * np.sin(a)) * q + p) / k
    return Z
BED = [(.03, (1.20, 1.30, 1.10), 1.), (.07, (1.08, 1.42, 1.28), 1.), (.25, (1.00, 1.38, 1.30), 1.), (.45, (.90, 1.20, 1.18), .9), (.65, (.85, 1.02, 1.04), .45), (.82, (.80, .95, .95), 0.)]
def shallows(z, d, bay):
    """colour and weight of the sea bed by its depth: light sand at the beach, pale turquoise, then nothing: the deep bed keeps the colour of ground(). Values over 1 give back the light that a shadow ray loses at the surface"""
    q = [b[0] for b in BED]; c = [np.interp(-z, q, [b[1][k] for b in BED]) for k in range(3)] + [np.interp(-z, q, [b[2] for b in BED]) * ss(.03, -.03, d) * ss(.0, .06, bay)]; return np.stack(c, -1)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def fields(X, Y):
    """beach coast distance, quay distance (both negative on land / positive in water)"""
    land = sdf(L.spline(L.COAST, 10), X, Y) + .10 * wave(X, Y, 3, f=2.4)      # Sentosa stands in the sea with its own ground
    for (cx, cy), a, b in L.ISLETS: land = np.minimum(land, (np.hypot((X - cx) / a, (Y - cy) / b) - 1) * b + .05 * wave(X, Y, 8, f=5))
    R = np.array(L.spline(L.RIVER, 10, closed=False)); riv = np.full(X.shape, 9.)
    for i, (x, y) in enumerate(R): riv = np.minimum(riv, np.hypot(X - x, Y - y) - (.21 - .09 * i / len(R)))
    bay = np.minimum(sdf(L.spline(L.BAY, 12), X, Y), riv); return land, bay
def soften(A, r):
    """separable box blur, three passes: rounds off the creases a distance field has half way between two shores"""
    for _ in range(3):
        for ax in (0, 1):
            P = np.pad(A, [(r, r) if k == ax else (0, 0) for k in (0, 1)], mode='edge'); C = np.cumsum(P, ax); C = np.insert(C, 0, 0, ax); n = 2 * r + 1; A = (np.take(C, range(n, C.shape[ax]), ax) - np.take(C, range(0, C.shape[ax] - n), ax)) / n
    return A
# Sentosa's model is a thin shell that ends just under the sea. A sand bank carries it, or it hangs over a deep bed and throws a black shadow on it. Its two outlines are those of models/sentosa.py
SHELL = [[(-1.70, .30), (-1.10, .17), (-.45, .15), (-.12, .06), (.18, -.13), (.45, -.38), (.80, -.52), (1.15, -.54), (1.48, -.45), (1.70, -.16), (1.76, .25), (1.70, .66), (1.42, .89), (.95, .95), (-.60, .93), (-1.48, .88), (-1.72, .62)], [(-1.70, -.62), (-1.50, -.79), (-1.10, -.86), (-.72, -.84), (-.40, -.74), (-.26, -.60), (-.42, -.50), (-1.05, -.47), (-1.44, -.49)]]
def bank(X, Y):
    """height of that bank: flat just under the edge of the shell, then a long slope"""
    x, y, _, k = L.PLACE['sentosa']; d = np.minimum(*[sdf(L.spline([(x + a * k, y + b * k) for a, b in P], 6), X, Y) for P in SHELL]); return -.034 - 1.3 * soften(ss(.40, 2.3, d), 9)
def height(X, Y):
    land, bay = fields(X, Y); d = -land; w = ss(.5, 1.5, land); land = land * (1 - w) + soften(np.minimum(land, 2.6), 14) * w
    bed = -.05 - .95 * ss(0, 2.6, land) ** .9 - .05 * wave(X, Y, 11, f=2.2) * ss(.3, 1.5, land); beach = L.GROUND * ss(-.02, .42, d) ** .8
    lift = soften(np.maximum(bank(X, Y) - bed, 0), 12); room = -.026 - bed; k = np.clip(room, .001, .06); bed = bed + np.minimum(lift, room) - np.maximum(k - abs(lift - room), 0) ** 2 / (4 * k)      # the lift is blurred, not the bed: the bank runs into its neighbours without a crease (the low sun of dawn shows every one), and the open sea stays as it is. It ends .026 under the sea, so no trough of the swell lays it bare
    hill = .55 * np.exp(-(((X + 3.4) / 2.6) ** 2 + ((Y - 5.4) / .95) ** 2)) + .34 * np.exp(-(((X + 8.7) / 1.3) ** 2 + ((Y - 3.9) / .8) ** 2)) * 0 + .22 * np.exp(-(((X - 8.2) / 1.6) ** 2 + ((Y - 5.3) / .5) ** 2)); grass = ss(.42, .9, d) * (.028 + .012 * wave(X, Y, 21, f=3.))
    z = np.where(d > 0, beach + grass + hill * ss(.2, 1.2, d), bed)
    # A continuous slope through the waterline. A step from the first
    # dry vertex to the bed makes the foam trace the grid in raking views.
    wash = ss(-.125, -.045, d) * (1 - ss(.035, .095, d))
    z += wash * (.32*d - z)
    # Drop the bed behind the quay. At water level a ramp which crosses
    # the masonry at the water's edge shows a row of blue triangles.
    # Allow a full grid diagonal between the cut and the exposed face.
    basin = -.45; k = ss(-.046, -.016, -bay); return z * (1 - k) + basin * k, d, bay
def ground():
    nx, ny = 1120, 680; w, h = L.TRAY; x = np.linspace(-w / 2, w / 2, nx); y = np.linspace(-h / 2, h / 2, ny); X, Y = np.meshgrid(x, y); Z, d, bay = height(X, Y)
    if kit.FINE:
        import turning
        turning.seat(X, Y, Z)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(nx * ny).reshape(ny, nx); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new('ground'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    for n, v in (('shore', d), ('quay', bay)): a = me.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.ravel().astype('f4'))
    o = link(bpy.data.objects.new('ground', me)); m = mat('ground', 'grass', rough=.85, spec=.15, ao=0, bump=.18, bump_scale=26); N, K = m.node_tree.nodes, m.node_tree.links; I = N['Principled BSDF'].inputs
    at_ = N.new('ShaderNodeAttribute'); at_.attribute_name = 'shore'; ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.6; ns.inputs['Detail'].default_value = 6; tc = N.new('ShaderNodeTexCoord'); K.new(tc.outputs['Object'], ns.inputs['Vector']); add = N.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = .30; K.new(ns.outputs[0], add.inputs[0]); K.new(at_.outputs['Fac'], add.inputs[2]); r = N.new('ShaderNodeValToRGB'); E = r.color_ramp.elements
    E[0].position = .0; E[0].color = rgba('#EEF4EC'); E[1].position = 1; E[1].color = rgba('#6E9850')
    for p, c in ((.13, '#F0E8D2'), (.24, 'sand'), (.60, '#E9D3A6'), (.66, '#A3B46C'), (.80, '#7BA357')): e = E.new(p); e.color = rgba(c)
    K.new(add.outputs[0], r.inputs[0]); n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .55; n2.inputs['Detail'].default_value = 4; K.new(tc.outputs['Object'], n2.inputs['Vector']); hs = N.new('ShaderNodeHueSaturation'); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = .74; mr.inputs[4].default_value = 1.14; K.new(n2.outputs[0], mr.inputs[0]); K.new(mr.outputs[0], hs.inputs['Value']); K.new(r.outputs[0], hs.inputs['Color'])
    rgb = next(n for n in N if n.type == 'RGB').outputs[0]
    for lk in list(rgb.links): t = lk.to_socket; K.remove(lk); K.new(hs.outputs[0], t)
    pv = N.new('ShaderNodeAttribute'); pv.attribute_name = 'paved'; mp = N.new('ShaderNodeMix'); mp.data_type = 'RGBA'; q = [x for x in mp.inputs if x.enabled]; K.new(pv.outputs['Fac'], q[0]); K.new(hs.outputs[0], q[1]); q[2].default_value = rgba('#DCD3C2')
    for lk in list(hs.outputs[0].links):
        if lk.to_node != mp: t = lk.to_socket; K.remove(lk); K.new([x for x in mp.outputs if x.enabled][0], t)
    a = me.attributes.new('shallows', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', shallows(Z, d, bay).ravel().astype('f4')); sh = N.new('ShaderNodeAttribute'); sh.attribute_name = 'shallows'; ms = N.new('ShaderNodeMix'); ms.data_type = 'RGBA'; ms.clamp_result = False; q = [x for x in ms.inputs if x.enabled]; po = [x for x in mp.outputs if x.enabled][0]
    for lk in list(po.links): t = lk.to_socket; K.remove(lk); K.new([x for x in ms.outputs if x.enabled][0], t)
    K.new(sh.outputs['Alpha'], q[0]); K.new(po, q[1]); K.new(sh.outputs['Color'], q[2]); mp = ms
    # daylight scattered in the shallows: a breath of turquoise, or every shadow on them is a black hole. It goes out at night and where a shot sinks the bed (6), and it is never sampled as a lamp, so it costs nothing
    xyz = N.new('ShaderNodeSeparateXYZ'); K.new(tc.outputs['Object'], xyz.inputs[0]); up = N.new('ShaderNodeMapRange'); up.inputs[1].default_value = -1.6; up.inputs[2].default_value = -.9; up.inputs[4].default_value = .075; K.new(xyz.outputs[2], up.inputs[0]); ng = N.new('ShaderNodeGroup'); ng.node_tree = night_group(); dy = N.new('ShaderNodeMath'); dy.operation = 'SUBTRACT'; dy.inputs[0].default_value = 1; K.new(ng.outputs[0], dy.inputs[1]); e = up.outputs[0]
    for v in (dy.outputs[0], sh.outputs['Alpha']): x = N.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; K.new(e, x.inputs[0]); K.new(v, x.inputs[1]); e = x.outputs[0]
    K.new(e, I['Emission Strength']); I['Emission Color'].default_value = (.05, .85, 1, 1); m.cycles.emission_sampling = 'NONE'
    # the bed and the cut banks of the bay and the river: pale blue tile, so the city water reads as blue as the sea
    ql = N.new('ShaderNodeAttribute'); ql.attribute_name = 'quay'; qs = N.new('ShaderNodeMapRange'); qs.inputs[1].default_value = .035; qs.inputs[2].default_value = .055; qs.inputs[3].default_value = 1; qs.inputs[4].default_value = 0; K.new(ql.outputs['Fac'], qs.inputs[0]); mq = N.new('ShaderNodeMix'); mq.data_type = 'RGBA'; q = [x for x in mq.inputs if x.enabled]; po = [x for x in mp.outputs if x.enabled][0]
    for lk in list(po.links): t = lk.to_socket; K.remove(lk); K.new([x for x in mq.outputs if x.enabled][0], t)
    K.new(qs.outputs[0], q[0]); K.new(po, q[1]); dry = N.new('ShaderNodeMapRange'); dry.inputs[1].default_value = -.03; dry.inputs[2].default_value = 0; K.new(xyz.outputs[2], dry.inputs[0]); mw = N.new('ShaderNodeMix'); mw.data_type = 'RGBA'; w_ = [x for x in mw.inputs if x.enabled]; K.new(dry.outputs[0], w_[0]); w_[1].default_value = rgba('#A9E4F2'); w_[2].default_value = rgba('stone'); K.new([x for x in mw.outputs if x.enabled][0], q[2])      # above the water the bank is stone like the wall in front of it
    import fabric; a = me.attributes.new('paved', 'FLOAT', 'POINT'); a.data.foreach_set('value', fabric.paved(X, Y, d, bay).ravel().astype('f4')); me.materials.append(m); return o
def water():
    """surface with small swell, foam where it meets sand, and a body that absorbs red"""
    nx, ny = 700, 425; w, h = L.TRAY[0] - .02, L.TRAY[1] - .02; x = np.linspace(-w / 2, w / 2, nx); y = np.linspace(-h / 2, h / 2, ny); X, Y = np.meshgrid(x, y); land, bay = fields(X, Y); k = ss(0, 1.2, land); Z = (.022 * wave(X, Y, 31, 9, 4.5) + .010 * wave(X, Y, 37, 9, 11)) * k + .004 * wave(X, Y, 33, 8, 12) * (1 - k); D = np.maximum(-np.minimum(bay, 0) * 0, land); D = np.where(bay < 0, 9., D)
    top = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(nx * ny).reshape(ny, nx); F = [tuple(q) for q in np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)]; ring = list(i[0, :]) + list(i[1:, -1]) + list(i[-1, -2::-1]) + list(i[-2:0:-1, 0]); n0 = len(top); low = top[ring].copy(); low[:, 2] = -1.30; V = np.vstack([top, low]); m = len(ring)
    F += [(ring[j], n0 + j, n0 + (j + 1) % m, ring[(j + 1) % m]) for j in range(m)] + [tuple(n0 + j for j in reversed(range(m)))]; o = mesh('water', V, F, None, 0); a = o.data.attributes.new('foam', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate([D.ravel(), np.full(m, 9.)]).astype('f4'))
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4 and abs(p.normal.z) > .5
    M = bpy.data.materials.new('sea'); M.use_nodes = True; N, K = M.node_tree.nodes, M.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfPrincipled'); g.inputs['Transmission Weight'].default_value = 1; g.inputs['IOR'].default_value = 1.33; g.inputs['Roughness'].default_value = .035; g.inputs['Base Color'].default_value = (.93, .99, 1, 1)
    t = N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.93, .98, .99, 1); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader'); K.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); K.new(g.outputs[0], mx.inputs[1]); K.new(t.outputs[0], mx.inputs[2])
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 3.2; wv.inputs['Detail'].default_value = 3; K.new(tc.outputs['Object'], wv.inputs['Vector']); b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .22; b.inputs['Distance'].default_value = .05; K.new(wv.outputs[0], b.inputs['Height']); K.new(b.outputs[0], g.inputs['Normal'])
    fa = N.new('ShaderNodeAttribute'); fa.attribute_name = 'foam'; nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.6; nz.inputs['Detail'].default_value = 5; K.new(tc.outputs['Object'], nz.inputs['Vector'])
    def M2(op, a, c=None, d=None):
        q = N.new('ShaderNodeMath'); q.operation = op; q.use_clamp = False
        for i, v in enumerate((a, c, d)):
            if v is not None: (K.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v))
        return q.outputs[0]
    def band(c, w_, k_): e = M2('ABSOLUTE', M2('SUBTRACT', M2('ADD', fa.outputs['Fac'], M2('MULTIPLY', M2('SUBTRACT', nz.outputs[0], .5), k_)), c)); q = N.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs[1].default_value = 0; q.inputs[2].default_value = w_; q.inputs[3].default_value = 1; q.inputs[4].default_value = 0; K.new(e, q.inputs[0]); return q.outputs[0]
    br = N.new('ShaderNodeTexNoise'); br.inputs['Scale'].default_value = 9; br.inputs['Detail'].default_value = 4; K.new(tc.outputs['Object'], br.inputs['Vector']); bk = N.new('ShaderNodeMapRange'); bk.inputs[1].default_value = .40; bk.inputs[2].default_value = .56; K.new(br.outputs[0], bk.inputs[0])
    f = M2('MAXIMUM', band(.0, .085, .10), M2('MULTIPLY', M2('MAXIMUM', M2('MULTIPLY', band(.36, .050, .34), .75), M2('MULTIPLY', band(.80, .035, .55), .38)), bk.outputs[0])); fo = N.new('ShaderNodeBsdfPrincipled'); fo.inputs['Base Color'].default_value = (.95, .98, .98, 1); fo.inputs['Roughness'].default_value = .7; mf = N.new('ShaderNodeMixShader'); K.new(M2('MULTIPLY', f, .92), mf.inputs[0]); K.new(mx.outputs[0], mf.inputs[1]); K.new(fo.outputs[0], mf.inputs[2]); K.new(mf.outputs[0], out.inputs['Surface'])
    v = N.new('ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value = (.10, .80, .90, 1); v.inputs['Density'].default_value = 1.25; K.new(v.outputs[0], out.inputs['Volume']); o.data.materials.append(M); return o
def quay():
    """granite coping with bollards around the bay and along the river"""
    st = clay('stone'); co = ceramic('ivory'); R = L.spline(L.BAY, 12); P = []; O = []; riv = L.spline(L.RIVER, 10, closed=False)
    keep = [p for p in R if min(math.dist(p, q) for q in riv) > .225]; i0 = max(range(len(keep)), key=lambda i: math.dist(keep[i], keep[i - 1])); path = keep[i0:] + keep[:i0]
    def wall(path, side, w=.13):
        rings = []
        for i, p in enumerate(path):
            a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]; d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; n = ((b[1] - a[1]) / d * side, -(b[0] - a[0]) / d * side); q = lambda k, z: (p[0] + n[0] * k, p[1] + n[1] * k, z); rings.append([q(-.02, -.5), q(-.02, L.GROUND + .012), q(-.035, L.GROUND + .02), q(-.035, L.GROUND + .045), q(-.022, L.GROUND + .056), q(w - .01, L.GROUND + .056), q(w, L.GROUND + .046), q(w, L.GROUND - .05)])
        o = loft(rings, st, caps=True, name='quay', sm=50); return o
    def meet(a, b):
        """the point where the river bank a-b runs into the edge of the bay: both walls end there, past() by a hair, so the corner is closed"""
        for p, q in zip(R, R[1:] + R[:1]):
            r, s = (b[0] - a[0], b[1] - a[1]), (q[0] - p[0], q[1] - p[1]); k = r[0] * s[1] - r[1] * s[0]; t, u = [((p[0] - a[0]) * v[1] - (p[1] - a[1]) * v[0]) / (k or 1e-12) for v in (s, r)]
            if 0 <= t <= 1 and 0 <= u <= 1: return a[0] + r[0] * t, a[1] + r[1] * t
    past = lambda c, p, k=.02: (lambda d: (c[0] + (c[0] - p[0]) / d * k, c[1] + (c[1] - p[1]) / d * k))(math.dist(c, p)); ends = []
    for s in (-1, 1):
        W = [.21 - .09 * i / len(riv) + .0 for i in range(len(riv))]; q = []
        for i, p in enumerate(riv): a, b = riv[max(i - 1, 0)], riv[min(i + 1, len(riv) - 1)]; d = math.hypot(b[0] - a[0], b[1] - a[1]); q.append((p[0] + (b[1] - a[1]) / d * W[i] * s, p[1] - (b[0] - a[0]) / d * W[i] * s))
        i = next(i for i, p in enumerate(q) if not inside(p, R)); c = meet(q[i - 1], q[i]); ends.append(c); O.append(wall([past(c, q[i])] + [p for p in q if not inside(p, R)], s, .08))
    # The city shots look straight down the last part of the river.
    # Join the two banks with a half round head, tangent at both ends.
    u, v = riv[-1]
    a = math.atan2(v-riv[-2][1], u-riv[-2][0])
    head = [(u+W[-1]*math.cos(t), v+W[-1]*math.sin(t))
            for t in np.linspace(a-math.pi/2, a+math.pi/2, 23)]
    O.append(wall(head, 1., .08))
    A, B = sorted(ends, key=lambda c: math.dist(c, path[0])); O.append(wall([past(A, path[0])] + path + [past(B, path[-1])], 1 if sum((b[0] - a[0]) * (b[1] + a[1]) for a, b in zip(R, R[1:])) < 0 else -1))
    bol = lathe([(0, 0), (.022, 0), (.022, .008), (.013, .012), (.013, .038), (.020, .044), (.020, .052), (.012, .060), (0, .062)], metal('gold'), 20, name='bollard'); step = .34; acc = 0
    for a, b in zip(path, path[1:]):
        acc += math.dist(a, b)
        if acc > step: acc = 0; c = bol.copy(); link(c); m = (sum(p[0] for p in R) / len(R), sum(p[1] for p in R) / len(R)); d = math.dist(b, m); c.location = (b[0] + (b[0] - m[0]) / d * .05, b[1] + (b[1] - m[1]) / d * .05, L.GROUND + .056); P.append(c)
    retire(bol); O.append(bake(P, 'bollards')); return O
def inside(p, R): 
    c = False
    for a, b in zip(R, R[1:] + R[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c
ENAMEL = ['#CF5F4B', '#2F7F6F', '#E3AE48', '#5B97B8', '#8E5C8A']
def tile_set():
    """one tile per enamel colour: porcelain body, brass line, poured enamel face. Returned as masters (hidden)"""
    if kit.FINE:
        import turning
        return turning.tile_set(L.tiles()[1], ENAMEL + ['#F3EBDD'])
    T, step = L.tiles(); w, d = step * .90, .74; r = .09; body = ceramic('ivory'); out = []
    def rr(w, d, r, n=8): return [(sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in [(a0 + k / n) * math.pi / 2 for k in range(n + 1)]]
    for i, c in enumerate(ENAMEL + ['#F3EBDD']):
        # an ivory tile; only a strip along the city side carries colour, divided by a brass line
        a = prism(rr(w, d, r), .085, body, r=.018, seg=3, name='tile'); b = prism(rr(w - .09, d - .09, r * .7), .012, metal('gold'), (0, 0, .081), r=.004, seg=2); face = mat('enamel-ivory', '#FBF6EA', rough=.16, coat=.8, coat_rough=.04, ao=.35, ao_dist=.08, glow='#FFD9A0', night_glow=1.5); W_, D_ = w - .115, d - .115; k = .24
        low = prism(rr(W_, D_ * (1 - k) - .012, r * .5), .016, face, (0, D_ * k / 2 + .006, .081), r=.006, seg=3); up = prism(rr(W_, D_ * k - .012, r * .5), .016, mat(f'enamel-{i}', c, rough=.16, coat=.8, coat_rough=.04, ao=.35, ao_dist=.08), (0, -D_ * (1 - k) / 2 - .006, .081), r=.006, seg=3); out.append(bake([a, b, low, up], f'tile{i}'))
    return out
def tiles():
    M = tile_set(); T, step = L.tiles(); O = []
    for i, (x, y, a) in enumerate(T): c = M[i % 5].copy(); link(c); c.name = f'tile.{i:02d}'; at(c, (x, y, L.GROUND + .035), (0, 0, a)); O.append(c)
    [retire(m) for m in M]
    if kit.FINE:
        import turning
        turning.fit_turns(O, T, step)
    # the bed the tiles are set in: one smooth ribbon following the ring
    P = L.spline(L.TRACK, 14); n = len(P); rings = []
    for i, p in enumerate(P): a, b = P[i - 1], P[(i + 1) % n]; d = math.dist(a, b); q = ((b[1] - a[1]) / d, -(b[0] - a[0]) / d); rings.append([(p[0] + q[0] * k, p[1] + q[1] * k, z) for k, z in ((-.46, .02), (-.46, L.GROUND + .035), (-.445, L.GROUND + .05), (.445, L.GROUND + .05), (.46, L.GROUND + .035), (.46, .02))])
    bed = mat('Track • rebated stone', '#9D9184', rough=.65, ao=.87, ao_dist=.105) if kit.FINE else clay('concrete')
    O.append(loft(rings + [rings[0]], bed, caps=False, name='track', sm=50)); return O
def build(): return [ground(), water()] + quay() + tiles()


def extend_sea(cams):
    """Ease the last .62 units of the tray out past the cameras. Keep the
    absorbing volume closed, its wall behind the lens and its bed continuous.
    The coast, bay and the mouths of the waves keep their original spacing.
    Shots which already brought their own wide sea keep it."""
    sea, bed = bpy.data.objects.get('water'), bpy.data.objects.get('ground')
    if not sea or sea.hide_render or not bed or sea.dimensions.x > L.TRAY[0] + .1: return
    eye = np.array([tuple(M.translation) for M, _ in cams])
    reach = max(155., max(M.translation.length for M, _ in cams) + 40.)
    # Extend the near rim when looking back in from the sea. The far rim
    # should stay below the skyline of the little town in the reverse view.
    near = np.max(abs(eye[:,:2]) - np.array(L.TRAY)*.5, axis=1) > -1.2
    if near.any():
        sides = [(ax, sign) for ax in (0,1) for sign in (-1,1)
                 if np.max(eye[:,ax]*sign) > L.TRAY[ax]/2-1.2]
    else:
        sides = [(ax, sign) for ax in (0,1) for sign in (-1,1)
                 if any(-M.col[2][ax]*sign > .25 and -M.col[2].z > -.39 for M,_ in cams)]
    if not sides: return
    for o in (sea, bed):
        me = o.data
        points = np.empty((len(me.vertices), 3), 'f4')
        me.vertices.foreach_get('co', points.ravel())
        rim = np.zeros(len(points), 'f4')
        for axis, sign in sides:
            span = L.TRAY[axis]
            a = points[:, axis]
            t = np.clip((a * sign - (span / 2 - .63)) / .62, 0., 1.)
            a += np.sign(a) * reach * t**4
            rim = np.maximum(rim, t)
        j = rim > 0
        x, y, z = points[j].T
        if o == sea:
            # Interpolate to a level far sea. The surface shader carries the
            # small ripples beyond the last geometric swell.
            points[j, 2] = np.where(z < -.5, z, z * (1 - ss(0., .38, rim[j])))
        else:
            w = ss(0., .39, rim[j])
            depth = -.61 - .055 * wave(x, y, 43, f=1.1) - .37 * ss(.40, 1., rim[j])
            points[j, 2] = (1 - w) * z + w * depth
            colors = np.empty((len(points), 4), 'f4')
            attr = me.attributes['shallows'].data
            attr.foreach_get('color', colors.ravel())
            colors[j] = shallows(points[j, 2], -np.ones_like(x), np.ones_like(x))
            attr.foreach_set('color', colors.ravel())
        me.vertices.foreach_set('co', points.ravel())
        me.update()
