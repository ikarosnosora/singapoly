"""Samanea saman, five Singapore portraits. All coordinates measured from the root collar.

From the Fort Canning steps, Connaught Drive and NParks HT 2007-161 / 2008-169:
  * a buttressed foot, a slim waist, then a few disproportionally long scaffold limbs
  * a low fork in the old trees, an open high arch over a road
  * whole elbows dip before rising again, the fine wood changes course at each fork
  * the umbrella has a level skirt and a broken, shallow vault with daylight between tiers
  * moss runs along the backs of boughs, with rosettes of nest ferns and hanging staghorns
  * pinnate fans with paired leaflets, folded into hanging combs in the last portrait
  * small, scattered pink-and-cream brushes, on twin and avenue only.

Bark, twigs, epiphytes and the foliage tools adapted from a local snapshot of rainhero.
FRAME describes the permanent wood. Each route starts on an earlier route and hands
a section of the canopy to the recursive forks. Both mesh resolutions share that graph.
Avenue overhang and prevailing wind point along +X. The road is parallel to Y.
"""
import sys
import numpy as np
import kit
from kit import *
from plants import Plant, ramped, spline, unit, polar, UP, STOPS

TREES = dict(
    elder=dict(seed=453, high=1.45, wide=3.9, depth=3.35, trunk=.078, fork=.202, pads=57,
               low=15, rim=.84, sprays=959, size=(.329,.226), ferns=18, stag=8, moss=1.44,
               green=1.92, skin=24000, out=(.02, .02), leaf=1.24,
               colors=['#225033','#387538','#5C903E','#90AF50','#CDCE71']),
    twin=dict(seed=670, high=1.5, wide=3.1, depth=2.5, trunk=.074, fork=.069, pads=44,
              low=11, rim=.92, sprays=980, size=(.249,.165), ferns=10, stag=5, moss=1.15,
              green=1., out=(.0, .0), leaf=1., puffs=28,
              colors=['#2C512D','#487739','#719B40','#A5C05B','#D2D979']),
    avenue=dict(seed=131, high=1.7, wide=2.97, depth=2.58, trunk=.057, fork=.572, pads=46,
                low=12, rim=1.12, sprays=988, size=(.265,.192), ferns=6, stag=3, moss=.90,
                green=.74, out=(.50,.0), leaf=1., puffs=44,
                colors=['#335B28','#528138','#80A83E','#B0C54E','#D8DB78']),
    wind=dict(seed=382, high=1.15, wide=2.84, depth=1.82, trunk=.049, fork=.374, pads=36,
              low=9, rim=.78, sprays=910, size=(.208,.139), ferns=4, stag=2, moss=.78,
              green=.45, out=(1.,.01), leaf=.95,
              colors=['#235840','#417B50','#689E62','#98BB73','#C9D582']),
    dusk=dict(seed=957, high=1.35, wide=3., depth=2.66, trunk=.057, fork=.274, pads=45,
              low=9, rim=.81, sprays=477, size=(.266,.174), ferns=6, stag=4, moss=1.08,
              green=.77, out=(-.10,.04), leaf=.92,
              colors=['#214637','#3A713D','#639345','#8EB458','#BDD47D']))
nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
V3 = lambda v: Vector([float(x) for x in v])

# Each entry is (parent route, attach fraction, points after the fork).
# Route zero is the trunk. Unfinished routes support only their own daughter branches.
FRAME = {
    'elder': [
        (-1,0, [(0,0,0),(.016,.004,.066),(.011,-.006,.142),(-.003,-.008,.202)]),
        (0,.86,[(-.094,-.027,.258),(-.31,-.072,.387),(-.56,-.084,.404),
                (-.811,-.102,.366),(-1.04,-.137,.443),(-1.175,-.212,.55)]),
        (0,.97,[(.17,.024,.325),(.32,.052,.376),(.54,.021,.386),(.71,-.047,.459),
                (.93,-.068,.433),(1.11,-.036,.482)]),
        (0,1,  [(-.043,.11,.336),(-.021,.246,.417),(-.141,.47,.515),(-.15,.68,.529)]),
        (0,1,  [(-.01,-.087,.322),(-.095,-.215,.40),(-.19,-.432,.408),(-.236,-.633,.491)]),
        (0,1,  [(.063,-.052,.32),(.144,-.155,.475),(.234,-.323,.483),(.464,-.461,.548)]),
        (1,.39,[(-.523,.083,.52),(-.686,.193,.545),(-.789,.27,.666)]),
        (2,.35,[(.505,.184,.474),(.64,.361,.48),(.713,.552,.583)]),
        (3,.41,[(.054,.188,.569),(.045,.213,.754)]),
        (4,.40,[(-.238,-.249,.55),(-.295,-.187,.667)]),
        (1,.63,[(-.818,-.189,.447),(-.906,-.296,.489),(-.944,-.445,.623)]),
        (2,.60,[(.793,.083,.512),(.946,.216,.55),(1.03,.337,.633)])],
    'twin': [
        (-1,0, [(0,0,0),(-.003,0,.024),(-.006,.002,.05),(-.008,.004,.069)]),
        (0,.64,[(-.058,.016,.116),(-.124,.028,.232),(-.166,.015,.316),(-.302,.034,.481)]),
        (0,1,  [(.073,-.028,.133),(.147,-.054,.262),(.24,-.06,.331),(.367,-.064,.456),(.411,-.060,.583)]),
        (1,.66,[(-.275,-.114,.385),(-.46,-.256,.463),(-.53,-.455,.573)]),
        (1,.84,[(-.373,.115,.483),(-.571,.229,.533),(-.83,.25,.592)]),
        (1,1,  [(-.322,.157,.6),(-.423,.307,.708)]),
        (2,.55,[(.36,.058,.353),(.527,.175,.45),(.617,.38,.541)]),
        (2,.84,[(.525,-.109,.495),(.753,-.157,.506),(.89,-.278,.617)])],
    'avenue': [
        (-1,0, [(0,0,0),(.015,.011,.153),(.008,.005,.276),(.026,-.011,.435),(.024,.004,.572)]),
        (0,.92,[(.124,-.046,.638),(.32,-.114,.732),(.534,-.114,.765),(.746,-.18,.864),
                (1.016,-.19,.917),(1.222,-.151,.937)]),
        (0,1,  [(-.045,.03,.689),(-.051,.023,.813),(-.099,.045,.961)]),
        (0,1,  [(.104,.114,.744),(.263,.26,.816),(.493,.358,.85),(.66,.422,.952)]),
        (1,.37,[(.46,-.31,.831),(.54,-.531,.87),(.713,-.621,.937)]),
        (2,.24,[(-.127,-.058,.695),(-.34,-.1,.759),(-.446,-.123,.885)]),
        (3,.43,[(.303,.143,.944),(.407,.11,1.073)])],
    'wind': [
        (-1,0, [(0,0,0),(.083,.003,.14),(.207,.022,.25),(.39,.007,.374)]),
        (0,1,  [(.587,-.021,.483),(.827,-.077,.514),(1.06,-.073,.555),(1.28,-.119,.538),(1.465,-.133,.603)]),
        (0,.79,[(.303,.018,.46),(.361,.089,.584),(.434,.103,.654)]),
        (0,.92,[(.493,.162,.439),(.75,.27,.486),(.925,.389,.571)]),
        (1,.48,[(.894,-.263,.539),(1.128,-.392,.614)]),
        (1,.21,[(.63,-.106,.575),(.78,-.121,.719)])],
    'dusk': [
        (-1,0, [(0,0,0),(-.005,.01,.074),(-.027,-.002,.175),(-.067,.012,.274)]),
        (0,1,  [(-.155,.047,.389),(-.254,.062,.519),(-.226,.019,.649)]),
        (0,.77,[(.077,-.062,.317),(.196,-.119,.444),(.367,-.119,.497),(.52,-.128,.606)]),
        (1,.31,[(-.32,-.038,.431),(-.519,-.079,.48),(-.661,-.151,.471),(-.877,-.238,.53)]),
        (0,.94,[(-.035,.145,.349),(.061,.266,.453),(.163,.408,.484),(.228,.509,.583)]),
        (1,.53,[(-.258,.209,.52),(-.434,.386,.598)]),
        (2,.53,[(.092,-.207,.524),(.051,-.308,.68)])]
}

def crown(name, t, r):
    """Best-candidate spacing on five different plans. The skirt is a separate tier."""
    points, pads = [], []
    n, low = t['pads'], t['low']
    for i in range(n + low):
        skirt = i >= n
        a = r.uniform(-math.pi, math.pi, 240)
        q = r.uniform(.52,.94,240) if skirt else np.sqrt(r.uniform(size=240))
        x, y = q*np.cos(a), q*np.sin(a)
        if name == 'elder':  # three missing pieces at the rim
            for az, width in ((-.93,.22),(2.35,.23),(-2.81,.17)):
                q = np.minimum(q, 1 - .53*np.exp(-(1-np.cos(a-az))/width**2))
            x, y = q*np.cos(a), q*np.sin(a)
        if name == 'twin':
            # Two hoods with cut-away inner faces. Allow an irregular shaft of light.
            x = np.where(x < 0, -.265+.735*x, .275+.725*x) + .032*np.sin(5*y)
        xy = np.stack([x, y], 1)
        origins = points[n:] if skirt else points
        if origins:
            nearest = np.linalg.norm(xy[:,None] - np.asarray(origins)[None], axis=2).min(axis=1)
            j = np.argmax(nearest + .04*q)
        else:
            j = np.argmin(q)
        points.append(xy[j])
        x, y = xy[j]
        q, a = q[j], a[j]
        big, small = t['size']
        s = (small*.87 if skirt else big+(small-big)*q**1.7)*r.uniform(.87,1.15)
        edge = 1+.054*math.sin(3*a+.75)+.031*math.sin(5*a-1.2)
        cx, cy = t['out']
        u = cx + x*(t['wide']/2 - small*.90)*edge
        v = cy + y*(t['depth']/2 - small*.86)*edge
        h = (1 - q**2.2)**.86
        rim = t['rim']
        if name == 'twin':
            h = max(0., 1 - ((abs(x)-.43)/.58)**2 - .74*y*y)**.79
            if x > 0: h *= .87
            v += .13 if x < 0 else -.10
        if name == 'avenue':
            h = max(0.,1-((x+.12)/(1.12 if x>-.12 else .89))**2 - .87*y*y)**.85
            rim += .12*x
        if name == 'wind':
            h = max(0,1-((x+.32)/(1.32 if x>-.32 else .72))**2 - .73*y*y)**.92
            rim -= .064*x
            u += .06*y
        if name == 'dusk': h *= .93-.14*x
        z = rim + ((t['high'] - .06 - rim)*h if not skirt else -.083+.11*(.85-q))
        z += r.uniform(-.032,.032) - (.059 if i%4 == 2 and not skirt else 0)
        pads.append([u,v,z,s,q,a,float(skirt)])
    P = np.asarray(pads)
    P[:,2] += t['high'] - P[:,2].max() - (.024 if name=='dusk' else (.041 if name in ('wind','elder') else .064))
    # Keep the offset relative to the foot, even when the leading edge is scalloped.
    for j, extent in enumerate((t['wide'],t['depth'])):
        spread = P[:,3] * ((1.44,.74)[j] if name=='wind' else 1) + .08*t['leaf']
        lim = (P[:,j]-spread).min(), (P[:,j]+spread).max()
        P[:,j] = (P[:,j] - sum(lim)*.5)*extent/(lim[1]-lim[0]) + t['out'][j]
    return P
def tips(t, P, r):
    """the ends of the twigs in every cloud: a shallow cap with a frayed outline"""
    n = np.maximum(6, np.round(t['sprays'] * P[:, 3] ** 2 / (P[:, 3] ** 2).sum())).astype(int); out = []
    for (x, y, z, s, q, a, lo), m in zip(P, n):
        u = np.sqrt((np.arange(m) + .5) / m) * r.uniform(.93, 1.07, m); b = np.arange(m) * 2.39996 + r.uniform(-.25, .25, m) + a; f = r.uniform(0, 6.28, 2); w = 1 + .16 * np.sin(2 * b + f[0]) + .11 * np.sin(3 * b + f[1])
        h = s * (.36 if not lo else .24); X = np.stack([x + s * u * w * np.cos(b), y + s * u * w * np.sin(b), z + h * (.30 - 1.05 * u ** 2.2) + r.uniform(-.11, .11, m) * s * .8], 1); out.append(X)
    return out

# ---------- the wood
def wood(name, t, P, T, r):
    """returns points, parents, weights. Grown from the foot up; every branch knows which clouds it has to reach"""
    H = t['high']; k = H / 1.5; N, par = [], []
    def add(p, i): N.append(np.array(p, float)); par.append(i); return len(N) - 1
    routes = []
    for parent, at_, control in FRAME[name]:
        if parent == -1:
            route = []
            j = -1
            C = spline(control,9)
        else:
            base = routes[parent]
            j = base[round(at_*(len(base)-1))]
            route = [j]
            C = spline([V3(N[j]), *control], 4*len(control))[1:]
        for p in C:
            j = add(p, j)
            route.append(j)
        routes.append(route)
    i = routes[0][-1]
    def cut(p, Q, W):
        """two halves of a set as seen from p: along its longest side, at the widest gap somewhere near the middle"""
        D = nrm(Q - p); D = np.where((np.linalg.norm(Q - p, axis=1) < .02)[:, None], Q - p, D); X = (D - D.mean(0)) if np.ptp(D, axis=0).max() > .1 else Q - Q.mean(0); ax = np.linalg.svd(X, full_matrices=False)[2][0]; o = np.argsort(X @ ax); s = (X @ ax)[o]; w = np.cumsum(W[o]) / W.sum(); g = s[1:] - s[:-1]; ok = (w[:-1] > .24) & (w[:-1] < .76)
        if not ok.any(): ok = np.abs(w[:-1] - .5) == np.abs(w[:-1] - .5).min()
        j = int(np.argmax(np.where(ok, g + 1e-6, -1))) + 1; return o[:j], o[j:]
    def walk(i, d, Q, W, way, twig, leafs):
        """i = node to start from, d = direction, Q, W = targets and what each weighs, way = length walked since the trunk"""
        p0 = N[i]; w = W.sum(); one = len(Q) == 1; big = min(1, (w / t['sprays']) ** .5); st = (.012 + .030 * big ** .7) * (1 if not twig else .9) * k; lam = (.035 + .075 * big) * k; ph = r.uniform(0, 6.28, 4); amp = (.42 + .18 * big) if not twig else .30; wl = (.050 + .055 * big) * k; run = 0.; e1 = nrm(np.cross(d, [.3, .2, 1.])); e2 = np.cross(d, e1)
        if not one: A, B = cut(p0, Q, W); ca, cb = np.average(Q[A], 0, W[A]), np.average(Q[B], 0, W[B])
        c = np.average(Q, 0, W); reach = np.linalg.norm(c - p0) + 1e-6; wide = math.radians(62 if twig else 42 + 16 * (1 - big)); least = (.05 + .13 * big) * min(1, .12 + way / (.42 * k)) * k if not twig else .014
        for _ in range(400):
            p = N[i]; left = np.linalg.norm(c - p)
            if one and left < st * 1.35: return leafs(add(c, i), d)
            if not one:
                a, b = nrm(ca - p), nrm(cb - p)
                if (run > least and math.acos(np.clip(a @ b, -1, 1)) > wide) or left < max(st * 1.2, reach * .12): break
            want = nrm(c - p); fade = min(1, left / (reach * .35)); want = want + (e1 * math.sin(run / wl + ph[0]) + e2 * math.sin(run / wl * .8 + ph[1])) * amp * fade * min(1, run / .03) + np.array([0, 0, 1.]) * (.75 * math.exp(-way / (.30 * k)) if not twig else 0) * fade
            q = 1 - math.exp(-st / lam); q = max(q, .55 * (1 - fade)) if one else q; q = max(q, .55) if d @ nrm(want) < .25 else q; d = nrm(d * (1 - q) + nrm(want) * q); s_ = min(st, left); i = add(p + d * s_, i); run += s_; way += s_
        a, b = nrm(ca - N[i]), nrm(cb - N[i])
        for S, e in ((A, a), (B, b)): sh = W[S].sum() / w; m = .30 + .55 * (1 - sh); walk(i, nrm(d * (1 - m) + e * m), Q[S], W[S], way, twig, leafs)
    ends = []; hub = P[:, :3].copy(); foot = N[i]; back = nrm((foot + [0, 0, .25]) - hub); hub[:, 2] -= P[:, 3] * np.where(P[:, 6] > 0, .20, .42); hub[:, :2] += back[:, :2] * P[:, 3:4] * .30; ws = np.array([len(x) for x in T], float)
    def arrive(j, d): m = int(np.argmin(np.linalg.norm(hub - N[j], axis=1))); walk(j, d, T[m], np.ones(len(T[m])), 9., True, lambda e, d2: ends.append((e, m, d2)))
    # Assign each cloud to the closest scaffold already headed its way. The penalty
    # for turning back keeps terminal branches from crossing the heart of the tree.
    anchors = [route[-1] for route in routes[1:]]
    heading = nrm(np.array([N[q[-1]]-N[q[-4]] for q in routes[1:]]))
    delta = hub[:,None,:] - np.array([N[j] for j in anchors])
    score = np.linalg.norm(delta,axis=2) - .23*(nrm(delta)*heading).sum(2)
    if name == 'twin':
        score += 4*(np.sign(P[:,0,None]) != np.sign(np.array([N[j][0] for j in anchors])))
    assigned = score.argmin(1)
    # Even a lateral facing the gap has a living tip.
    for slot, j in enumerate(anchors):
        if not np.any(assigned == slot):
            spare = np.bincount(assigned,minlength=len(anchors))[assigned]>1
            assigned[np.argmin(np.where(spare,score[:,slot],np.inf))] = slot
    for slot, j in enumerate(anchors):
        keep = assigned==slot
        walk(j, heading[slot], hub[keep], ws[keep], .45, False, arrive)
    N, par = np.array(N), np.array(par); W = np.zeros(len(N)); W[[e[0] for e in ends]] = 1
    for j in range(len(N) - 1, 0, -1): W[par[j]] += W[j]
    return N, par, W, ends
def radii(t, par, W):
    e = 1.98; tip = t['trunk'] * .92 / t['sprays'] ** (1 / e); return np.maximum(tip * W ** (1 / e), .0016)
def paths(N, par, R, W):
    """the wood as a few long strands: at every fork the thicker branch goes on, the thinner one begins there"""
    kids = [[] for _ in N]
    for j, p in enumerate(par):
        if p >= 0: kids[p].append(j)
    out, todo = [], [(0, -1)]
    while todo:
        j, src = todo.pop(); S = [j]
        while kids[j]:
            K = sorted(kids[j], key=lambda q: -W[q]); todo += [(q, j) for q in K[1:]]; j = K[0]; S.append(j)
        pre = [] if src < 0 else [src]; out.append((pre, S))
    return out

# ---------- bark: plates with long cracks that follow every limb, moss where the weather comes from
STOPS['bark-old'] = ['#2A231E', '#443A33', '#62564B', '#80736A', '#A0958A']
WEATHER = Vector((.80, -.42, .10)).normalized()
def bark():
    """like plants.ramped('bark'), plus: the point attribute 'grain' (place across and along the limb, so the cracks run along it) and v of the UV map = moss"""
    m = mat('plant-bark', '#62564Bold', rough=.88, spec=.20, ao=.62, ao_dist=.10, var=.05)
    if m.get('ramped'): return m
    n, l = m.node_tree.nodes, m.node_tree.links; to = [q.to_socket for q in next(q for q in n if q.type == 'RGB').outputs[0].links]; b = next(q for q in n if q.type == 'BSDF_PRINCIPLED')
    def N(t, **k):
        q = n.new('ShaderNode' + t)
        for a, v in k.items(): setattr(q, a, v)
        return q
    def M(op, *v, clamp=False):
        q = N('Math', operation=op, use_clamp=clamp)
        for i, x in enumerate(v): l.new(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', x)
        return q.outputs[0]
    def tex(kind, scale, vec, detail=2, **k):
        q = N('Tex' + kind, **k); q.inputs['Scale'].default_value = scale; l.new(vec, q.inputs['Vector'])
        if kind == 'Noise': q.inputs['Detail'].default_value = detail
        return q
    def step(x, lo, hi): q = N('MapRange', interpolation_type='SMOOTHSTEP'); q.inputs[1].default_value = lo; q.inputs[2].default_value = hi; l.new(x, q.inputs[0]); return q.outputs[0]
    def ramp(x, stops):
        q = N('ValToRGB'); e = q.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (at_, _) in enumerate(stops): e[i].position = at_
        for i, (_, c) in enumerate(stops): e[i].color = rgba(c)
        l.new(x, q.inputs[0]); return q.outputs[0]
    uv = N('UVMap'); sp = N('SeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0]); g = N('Attribute', attribute_name='grain').outputs['Vector']; here = N('TexCoord').outputs['Object']
    sc = N('VectorMath', operation='SCALE'); sc.inputs['Scale'].default_value = .020; l.new(tex('Noise', 26, g).outputs['Color'], sc.inputs[0]); wob = N('VectorMath', operation='ADD'); l.new(g, wob.inputs[0]); l.new(sc.outputs[0], wob.inputs[1]); wob = wob.outputs[0]
    crack = step(tex('Voronoi', 92, wob, feature='DISTANCE_TO_EDGE').outputs['Distance'], 0, .15); fine = tex('Noise', 190, wob, 4).outputs[0]
    wood_ = ramp(M('ADD', sp.outputs[0], M('ADD', M('MULTIPLY_ADD', crack, .19, -.14), M('MULTIPLY_ADD', fine, .46, -.23)), clamp=True), [(i / 4, c) for i, c in enumerate(STOPS['bark-old'])])
    moss = M('MULTIPLY', step(M('ADD', sp.outputs[1], M('MULTIPLY_ADD', tex('Noise', 46, here, 5).outputs[0], 1.5, -.75)), .40, .78), .84); tuft = tex('Noise', 260, here).outputs[0]
    x = N('Mix', data_type='RGBA'); s = [q for q in x.inputs if q.enabled]; l.new(moss, s[0]); l.new(wood_, s[1]); l.new(ramp(tuft, [(.30, '#2F401E'), (.72, '#7C9647')]), s[2]); out = next(q for q in x.outputs if q.enabled); [l.new(out, q) for q in to]
    h = M('ADD', M('MULTIPLY', crack, M('MULTIPLY_ADD', moss, -.55, 1.)), M('ADD', M('MULTIPLY', fine, .28), M('MULTIPLY', M('MULTIPLY', tuft, moss), 1.1))); bu = N('Bump'); bu.inputs['Strength'].default_value = .85; bu.inputs['Distance'].default_value = .0042; l.new(h, bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal']); m['ramped'] = 1; return m

class Tree(Plant):
    """a Plant that also remembers moss and grain for every point of the bark"""
    def __init__(s, seed): super().__init__(seed); s.moss, s.grain = [], []
    def v(s, p, shade, n=None): s.moss.append(0.); s.grain.append((0., 0., 0.)); return super().v(p, shade, n)
    def branch(s, P, R, m, seg, shade, along=0., mossy=0.):
        """a tapered round branch; the frame is carried along without twisting, and every point knows where on the limb it sits"""
        ref = prev = None; N = len(P); L = along
        for j, (p, r) in enumerate(zip(P, R)):
            d = unit(P[min(j + 1, N - 1)] - P[max(j - 1, 0)]); ref = unit(d.orthogonal() if ref is None else ref - d * ref.dot(d)); b = d.cross(ref); L += (p - P[j - 1]).length if j else 0; row = []
            for i in range(seg): a = i / seg * TAU; o = ref * math.cos(a) + b * math.sin(a); k = s.v(p + o * r, shade + .10 * o.z + .10 * noise.noise(p * 17 + o)); s.grain[k] = (r * math.cos(a) + along * 3, r * math.sin(a), L * .11); s.moss[k] = mossy * max(0., .25 + .75 * o.z); row.append(k)
            if prev: [s.f(prev[i], prev[(i + 1) % seg], row[(i + 1) % seg], row[i], m=m) for i in range(seg)]
            prev = row
    def done(s, name):
        me = super().done(name); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li); me.uv_layers[0].data.foreach_set('uv', np.stack([np.array(s.S)[li], np.array(s.moss)[li]], 1).ravel()); me.attributes.new('grain', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(s.grain, float).ravel()); return me

def soften(R, k):
    R = np.array(R, float)
    for _ in range(k): q = R.copy(); q[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4; R = q
    return R
def timber(P, t, N, par, R, W, far=False):
    """everything thicker than `thr` is melted into one skin with the trunk and the roots, the rest are clean tubes that slide out of it. Returns the thick limbs, as places to sit on"""
    r = P.r; m = P.m(bark()); T0 = t['trunk']; thr = T0 * .20; seat = []
    for k, (pre, idx) in enumerate(paths(N, par, R, W)):
        I = pre + idx; X = N[I]; q = R[I].copy()
        if pre: q[0] = q[1] * 1.02
        if k == 0: z = X[:, 2]; q = soften(np.maximum(q, np.where(np.arange(len(q)) < 10, T0 * (1 - .10 * z / t['fork']), 0)), 6); q[:10] *= 1 + .16 * np.exp(-z[:10] / (T0 * .7))
        else: q = soften(q, 3)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(X[1:] - X[:-1], axis=1))]); big = int((q > thr).sum()); fat = q[0] > thr and big > 3
        if fat: e = min(len(I), big + 1); seat.append((X[:e], q[:e], L[:e], k))
        a = max(0, big - 2) if fat and not far else 0
        if a >= len(I) - 1 or (far and q[a] < .0040): continue
        side = (lambda w: 6 if w > .02 else 4 if w > .009 else 3) if far else (lambda w: 8 if w > .0085 else 6 if w > .0052 else 4 if w > .0031 else 3); step = (lambda w: .085 if w > .008 else .11) if far else (lambda w: .028 if w > .0052 else .042 if w > .0031 else .064); keep = [a]
        for j in range(a + 1, len(I)):
            if L[j] - L[keep[-1]] >= step(q[j]) or j == len(I) - 1: keep.append(j)
        if len(keep) > 2 and L[keep[-1]] - L[keep[-2]] < step(0) * .4: keep.pop(-2)
        rr = q[keep].copy(); rr[-1] *= .62; sd = [side(w) for w in rr[:-1]]; i = 0
        if a: rr[0] *= .6; rr[1] *= .9; sd[0] = sd[min(1, len(sd) - 1)]
        while i < len(sd):       # fewer sides as it gets thinner
            e = i
            while e < len(sd) and sd[e] == sd[i]: e += 1
            K = keep[i:e + 1]; P.branch([V3(p) for p in X[K]], rr[i:e + 1], m, sd[i], .33 + .03 * math.sin(k), L[K[0]], .5 if rr[i] > .007 and not far else 0); i = e
    skin = [(X, q) for X, q, _, _ in seat]; n = 8 if T0 > .05 else 6; foot = N[0]; up = V3(N[4] - N[0]).normalized()
    wander = []
    for i in range(n):       # roots: they leave the trunk as folds, wander over the ground half sunk, fork and dive under. No two alike, or it is a starfish
        a = i / n * TAU + r.uniform(-.34, .34); d = polar(a, 0); s = d.cross(UP) * r.uniform(-1.3, 1.3); out = T0 * r.choice((1.2, 2.0, 2.8, 3.6, 5.0)) * r.uniform(.85, 1.15); w = T0 * r.uniform(.24, .42); g = -w * .34; Q = spline([up * T0 * r.uniform(1.5, 2.8) + d * T0 * .60, d * T0 * 1.00 + UP * T0 * .66, d * T0 * 1.45 + UP * T0 * .16, d * (T0 * 1.45 + out * .40) + UP * g * .4 + s * T0 * .5, d * (T0 * 1.45 + out * .74) + UP * g + s * T0 * 1.3, d * (T0 * 1.4 + out) - UP * w * 1.1 + s * T0 * 1.7], 18); wander.append((np.array([tuple(p) for p in Q]), w * np.array([.50, .75, .95, 1.08, 1.14, 1.12, 1.06, 1., .94, .88, .82, .76, .70, .64, .58, .52, .46, .40, .34])))
        if out > T0 * 2.4: u = Q[10]; e = unit(Q[13] - Q[9]); e = unit(e + e.cross(UP) * r.choice((-1, 1)) * r.uniform(.6, 1.1)); h = out * r.uniform(.35, .6); Z = spline([Q[8], u, u + e * h * .5 - UP * w * .15, u + e * h - UP * w * .8], 8); wander.append((np.array([tuple(p) for p in Z]), np.linspace(w * .72, w * .30, 9)))
    if far:
        # Same root buttresses and dives. Four-sided ridges disappear under the lawn.
        for X,q in wander:
            step = max(1, len(X)//4)
            P.branch([V3(p) for p in X[::step]], q[::step], m, 4, .42)
        return seat
    skin += wander; X0, q0 = skin[0]; skin[0] = (np.vstack([[foot[0], foot[1], -.03], X0]), np.concatenate([[q0[0] * 1.04], q0])); vox = t.get('voxel', .0056); k0 = len(P.V); LB = []
    for X, q in skin: n_ = max(4, 2 * (len(X) - 1)); u = np.linspace(0, len(X) - 1, n_ + 1); LB.append((spline([V3(p) for p in X], n_), [float(x) + vox * .28 for x in np.interp(u, np.arange(len(X)), q)]))
    low = t['fork'] + T0 * 1.2; P.fuse(LB, m, vox, t.get('skin', 20000), lambda p, n: .45 + .16 * noise.noise(p * 13) + .10 * n.z - .10 * min(1, max(0, p.z - low) * 2.2), 5, None, floor=-.014, polish=1)
    F = []                   # where on which limb does every point of the skin sit? From that: grain and moss
    for X, q, L, k in seat + [(X[2:], q[2:] * .9, np.linspace(0, float(np.linalg.norm(X[-1] - X[2])), len(X) - 2), 700 + i) for i, (X, q) in enumerate(wander)]:
        e = None
        for j in range(len(X)): d = nrm(X[min(j + 1, len(X) - 1)] - X[max(j - 1, 0)]); e = nrm(np.cross(d, [.2, 1., .1])) if e is None else nrm(e - d * (e @ d)); F.append((*X[j], q[j], *d, *e, L[j], k))
    F = np.array(F); Vs = np.array(P.V[k0:]); f = F[np.concatenate([np.argmin(np.linalg.norm(c[:, None] - F[None, :, :3], axis=2) - F[None, :, 3], axis=1) for c in np.array_split(Vs, max(1, len(Vs) // 3000))])]; o = Vs - f[:, :3]; d, e = f[:, 4:7], f[:, 7:10]; al = (o * d).sum(1); P.grain[k0:] = [tuple(g) for g in np.stack([(o * e).sum(1) + f[:, 11] * .37, (o * np.cross(d, e)).sum(1), (f[:, 10] + al) * .11], 1)]
    for i, (p, u, q) in enumerate(zip(Vs, nrm(o - al[:, None] * d), f[:, 3])): z = p[2]; side = max(0., V3(u).dot(WEATHER) + .10) * max(0., 1 - max(0., z - .16) / (t['high'] * .30)); lie = max(0., u[2]) * min(1, max(0, z - low * .8) * 9) * (.95 if q > thr * 1.3 else .7); P.moss[k0 + i] = min(1., .74 * t.get('moss', 1.) * max(side, lie * .92, .62 * max(0., 1 - z / .05)) + .34 * noise.noise(V3(p) * 9) + .16 * noise.noise(V3(p) * 23))
    return seat

# ---------- leaves: a rain tree leaf is a feather of feathers; here every twig ends in a fan of feather leaves with round-ended leaflets

def folded(P, p, towards, soft, shade, m, scale):
    """A bowed rachis bearing pairs of pinnae. The leaflets hinge down toward
    one another on opposite sides of each rib (wm-Samanea_saman__2396644076_)."""
    r = P.r
    for yaw in ((-1.04,.0,1.04) if r.random()<.48 else (-.80,.86)):
        a = yaw + r.uniform(-.26,.26)
        e = towards*math.cos(a) + towards.cross(UP)*math.sin(a)
        side = e.cross(UP)
        length = scale*r.uniform(.049,.078)
        slope = r.uniform(-.34,.17)
        def rib(t):
            return p+e*(length*t)+UP*(length*t*(slope-.42*t))
        P.blade([rib(t) for t in (0,.44,1)], [.00084,.00063,.0003], UP, shade+.04, m)
        for x, sign in ((.31,-1),(.36,1),(.67,-1),(.76,1)):
            # A tilted green comb, with two distinct rows and narrow slots between teeth.
            u = rib(x)
            d = unit(e*.60 + side*sign*.52 - UP*r.uniform(.50,1.4))
            along = unit(d.cross(UP))
            fall = along.cross(d)*-1
            L = scale*r.uniform(.036,.051)
            P.f(P.v(u-along*.00067,shade+.05),P.v(u+along*.00067,shade+.04),
                P.v(u+d*L,shade+.18),m=m)
            fold = r.uniform(.11,.31)
            for pair in range(5):
                z = .12 + .18*pair
                base = u + d*(L*z)
                span = L*(.235+.086*math.sin(z*math.pi))
                for s in (-1,1):
                    direction = unit(fall*.77 + d*.57 + along*(s*fold))
                    normal = unit(along*s + soft*.47 - fall*.24)
                    q = base + along*(.00048*s)
                    tip = q + direction*span
                    width = d*(.104*L)
                    tone = shade + .055*z + r.uniform(-.032,.032)
                    P.f(P.v(q-width*.35,tone-.06,normal),P.v(q+width*.4,tone-.01,normal),
                        P.v(q.lerp(tip,.45)+width*1.04,tone+.008,normal),
                        P.v(q.lerp(tip,.90)+width*.71,tone+.068,normal),
                        P.v(tip-width*.43,tone+.095,normal),
                        P.v(q.lerp(tip,.54)-width*.95,tone+.019,normal),m=m)

def leaves(P, name, t, N, ends, pads, far, flowers):
    r = P.r
    base = STOPS['rain']
    try:
        STOPS['rain'] = t['colors']
        lf = P.m(ramped('rain', tag=name, var=.10, ao=.55, ao_dist=.07))
    finally:
        STOPS['rain'] = base
    top, rim = pads[:,2].max(), pads[:,2].min()
    tone = [r.uniform(-.053,.053) for _ in pads]
    mid = t['out']
    for j, m, d in ends:
        x, y, z, s, q, a, low = pads[m]; p = V3(N[j]); o = (p - Vector((x, y, z))) / s; rim_ = min(1, math.hypot(o.x, o.y)); flat = unit(Vector((o.x, o.y, 0)) * 1.1 + Vector((d[0], d[1], 0)) * .8 + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), 0))); side = unit(flat.cross(UP)); soft = unit(Vector((o.x, o.y, .85 + o.z * .4)) + Vector((x - mid[0], y - mid[1], 0)) * .22)
        up = max(-1., min(1., o.z * 2.4)); sh = .40 + .16 * up + .10 * (z - rim) / (top - rim) - .06 * low + tone[m] + r.uniform(-.05, .05) + (.17 if r.random() < .12 else 0); big = r.uniform(.86, 1.12)*t['leaf']      # one spray in eight is new growth, lighter
        if name=='dusk':
            folded(P,p,flat,soft,sh+.025,lf,big)
            continue
        if name=='wind':
            flat = unit(flat + Vector((.75,0,0)))
            side = flat.cross(UP)
        for w, L, T in ((r.uniform(-.2, .2), .076, ((.26, -1), (.34, 1), (.62, -1), (.70, 1), (1., 0))), (1.28 + r.uniform(-.2, .2), .058, ((.42, -1), (.50, 1), (.86, 1), (1., 0))), (-1.28 + r.uniform(-.2, .2), .058, ((.42, 1), (.50, -1), (.86, -1), (1., 0)))):       # three leaves, every one a stalk with feathers left and right
            e = flat * math.cos(w) + side * math.sin(w); e = unit(e + UP * (r.uniform(-.06, .30) - .24 * rim_ * max(0, math.cos(w)))); a_ = unit(e.cross(UP)); fc = unit(a_.cross(e) + a_ * r.uniform(-.30, .30) + Vector((o.x, o.y, 0)) * .25 * rim_); a_ = unit(e.cross(fc)); L *= big; dr = r.uniform(.10, .34); at_ = lambda x: p + e * (L * x) - UP * (dr * L * x * x); lone = r.uniform(-.045, .045)
            if not far: P.f(P.v(p - a_ * .0011, .10), P.v(p + a_ * .0011, .10), P.v(at_(.93), .22), m=lf)
            for x, u in T:
                d_ = e * (.62 if u else 1.) + a_ * u * .86 + fc * r.uniform(-.16, .16) - UP * dr * x * .7; n_ = fc + a_ * r.uniform(-.34, .34) + e * r.uniform(-.2, .2); h = sh + lone + .05 * x + r.uniform(-.04, .04); l_ = .043 * big * r.uniform(.88, 1.12)
                if far: d_ = unit(d_); c = unit(d_.cross(n_)); q_ = at_(x); P.f(P.v(q_ - c * .0125 * big + d_ * .006, h - .05, soft), P.v(q_ + c * .0125 * big + d_ * .012, h - .02, soft), P.v(q_ + d_ * l_ * 1.12, h + .06, soft), m=lf)
                elif j in flowers:
                    P.pinnate(at_(x),d_,n_,l_,l_*.33,l_*.185,h,lf,pairs=4,soft=soft,droop=.16,k=.36)
                else: feather(P, at_(x), d_, n_, l_, h, lf, soft, not (w < .3 and w > -.3 and x > .5))
def feather(P, p, d, n, L, shade, m, soft, plain=False, pairs=4, k=.46):
    """one feather: four pairs of leaflets sitting right on a drooping rib, and one at the end. The outer ones have blunt, oblique leaflets of two triangles; plain = pointed ones of a single triangle"""
    r = P.r; d = unit(d); a = unit(d.cross(n)); n = a.cross(d); dr = r.uniform(.08, .32); q = lambda x: p + d * (L * x) - UP * (dr * L * x * x); W = L * .215; nn = unit(n * (1 - k) + soft * k)
    # A hairline rib so that the little opposing blades genuinely meet.
    mid = q(.42)
    P.f(P.v(p-a*.00051,shade-.03,nn),P.v(p+a*.00051,shade-.03,nn),
        P.v(mid+a*.00034,shade+.07,nn),P.v(q(.88),shade+.12,nn),m=m)
    for i in range(pairs):
        x = .12 + .62 * i / (pairs - 1); l = L * (.225 + .115 * math.sin(math.pi * (.12 + .80 * x))); c = q(x); f = d * W
        for s in (-1, 1):
            z = r.uniform(-.10, .20); e = unit(d * (.30 + .50 * x) + a * s + n * z - UP * dr * x) * (l * r.uniform(.90, 1.10)); h = shade + .06 * x + r.uniform(-.035, .035); v = unit(nn - a * s * (z + .16) * .55); b = n * (l * .10)
            if plain: P.f(P.v(c - f * .44, h - .06, v), P.v(c + f * .48, h - .04, v), P.v(c + e * 1.06 + f * .10 - b, h + .05, v), m=m)
            else: P.f(P.v(c - f * .34, h - .07, v), P.v(c + f * .40, h - .05, v), P.v(c + e * .90 + f * .50 - b * .7, h + .04, v), P.v(c + e - f * .22 - b, h + .06, v), m=m)
    c = q(.80); e = (d - UP * dr * 1.4) * (L * .29); b = a * W
    if plain: P.f(P.v(c - b * .42, shade, nn), P.v(c + b * .42, shade, nn), P.v(c + e, shade + .11, nn), m=m)
    else: P.f(P.v(c - b * .22, shade, nn), P.v(c + e * .9 - b * .52, shade + .09, nn), P.v(c + e + b * .34, shade + .11, nn), P.v(c + b * .30, shade, nn), m=m)

# ---------- what lives on the tree
STOPS['husk'] = ['#34231E', '#533229', '#794D38', '#9D7052', '#B09B70']
fern_ = lambda P: P.m(ramped('fresh', tag='fern', rough=.38, spec=.5))
def nestfern(P, p, n, L):
    """Straps unfurling in a rosette. Old tissue folds over the branch,
    turns russet and breaks off at different lengths below the root ball."""
    r = P.r
    g = fern_(P)
    b = P.m(ramped('husk',tag='skirt',rough=.9))
    n = unit(n)
    P.ball(p-n*L*.03,L*.14,.22,b,8,5,.8)
    for i in range(11):
        a = i*2.39996+r.uniform(-.28,.28)
        d = polar(a,0)
        side = d.cross(UP)
        length = L*r.uniform(.27,.69)
        reach = r.uniform(.22,.43)
        yaw = r.uniform(-.26,.26)
        o = p+d*L*.07-UP*L*.02
        knots = (0,.16,.39,.63,.88,1.)
        pts = [o+length*(d*reach*math.sin(2.48*u)+side*(yaw*u+r.uniform(-.037,.037))-UP*u**1.34)
               for u in knots]
        w = r.uniform(.038,.081)*L
        P.blade(pts,[w*q for q in (.62,.92,1,.85,.46,r.uniform(0,.24))],
                d+UP*.3,r.uniform(.29,.65),b,fold=r.uniform(-.54,.56),tip=-.14)
    k = r.randint(16,21)
    for i in range(k):
        q = (i+r.random())/k
        d = unit(polar(i*2.39996+r.uniform(-.19,.19),1.26-1.27*q+r.uniform(-.13,.13))+n*.33)
        side = d.cross(UP)*r.uniform(-.21,.21)
        length = L*r.uniform(.74,1.16)*(1-.13*q)
        fall = .18 + .55*q + r.uniform(-.085,.08)
        w = L*.075*r.uniform(.78,1.13)
        ph = r.uniform(0,6)
        knots = (0,.14,.30,.49,.65,.80,.93,1.)
        pts = [p+(d*u+side*math.sin(u*3.6+ph)*u-UP*fall*u*u)*length for u in knots]
        widths = [w*v*(1+.18*math.sin(j*2.62+ph))
                  for j,v in enumerate((.20,.53,.8,1.,.93,.83,.38,0))]
        P.blade(pts,widths, UP-d*.3+side*math.sin(ph),.60-.19*q+r.uniform(-.13,.11),
                g,fold=.26,tip=.10)
def staghorn(P, p, out, L):
    """staghorn fern: shields pressed against the limb, long grey-green antlers hanging from them, forked twice"""
    r = P.r; g = P.m(ramped('broad', tag='stag', rough=.6)); out = unit(Vector((out.x, out.y, .15))); side = unit(out.cross(UP)); face = out + UP * .4
    for i in range(3): P.broad(p + out * .004 * i - UP * L * .10 + side * L * (.10 * (i - 1)), UP + side * .5 * (i - 1), out, L * .42, L * .36, .36 + .08 * i, g, -.30, .10, .2)
    for i in range(7):
        a = (i - 3) * .36 + r.uniform(-.12, .12); d = unit(out * .9 + side * math.sin(a) * 1.3 + UP * .35); l = L * r.uniform(.7, 1.); X = [p + d * l * .5 * x - UP * l * .50 * x ** 2.2 for x in (0, .35, .7, 1)]; P.blade(X, [L * .020, L * .034, L * .046, L * .060], face, .34, g, tip=.06); dn = unit(X[-1] - X[-2])
        for s in (-1, 1):
            e = unit(dn + side * s * .42); Y = [X[-1] - dn * L * .01, X[-1] + e * l * .20 - UP * l * .05, X[-1] + e * l * .32 - UP * l * .16]; P.blade(Y, [L * .030, L * .028, L * .030], face, .40, g, tip=.05)
            for u in (-1, 1): h = unit(Y[-1] - Y[-2] + side * u * .5); P.blade([Y[-1], Y[-1] + h * l * .10 - UP * l * .02, Y[-1] + h * l * .20 - UP * l * .07], [L * .018, L * .013, 0], face, .46, g, tip=.08)
def guests(P, t, seat, N, pads, far=False):
    """nests in the forks and on the backs of the big limbs, staghorns on their sides, small ferns and creepers along the upper side, a few hanging strands"""
    r = random.Random(t['seed']+421); C = [(V3(X[j]), float(q[j]), V3(nrm(X[j + 1] - X[j - 1]))) for X, q, _, _ in seat for j in range(1, len(X) - 1)]; T0 = t['trunk']; sm = fern_(P); H = t['high']; have = []; K = [c for c in C if c[1] > T0 * .24 and c[0].z > t['fork'] * .9]; r.shuffle(K); gap = H * .17; all_ = t['ferns'] + t['stag']
    while len(have) < all_ and gap > .02:
        for p, q, d in K:
            if len(have) >= all_: break
            if any((p - h).length < gap for h in have) or p.z > pads[:, 2].min() + H * .22: continue
            if len(have) >= t['ferns'] and p.z < t['fork'] + .10: continue
            have.append(p); s = unit(d.cross(UP)) * r.choice((-1, 1))
            if len(have) <= t['ferns']:
                n = unit(UP*.9 + s*.45 - d*.2) if abs(d.z)<.8 else unit(Vector((p.x-N[8][0],p.y-N[8][1],0)).normalized()+UP*.4)
                length = H*r.uniform(.060,.122)
                base = p+n*q*.75
                if far:
                    for i in range(12):
                        u = polar(i*2.39996,.45+.4*math.sin(i*8))
                        P.kite(base,u,UP,length*.85,length*.28,.38+.12*math.cos(i),sm)
                else:
                    nestfern(P,base,n,length)
            else:
                base = p+s*q*.95
                length = H*r.uniform(.046,.062)
                if far:
                    for i in range(5):
                        P.kite(base,unit(s*.6+d*(i-2)*.28-UP),s,length,length*.30,.42,sm)
                else:
                    staghorn(P,base,s,length)
        gap *= .8
    if far:
        return
    F = [c for c in C if c[1] > T0 * .20 and c[0].z > t['fork'] * .7]
    def seat_(d): s = unit(d.orthogonal()) if abs(d.z) > .95 else unit(d.cross(UP)); u = unit(s.cross(d)); return s, (u if u.z > 0 else -u)
    for i in range(int(300 * t.get('green', 1.) * T0 / .064)):       # tufts of small ferns along the backs of the limbs; after rain they stand up like hair
        p, q, d = r.choice(F); s, u = seat_(d); b = r.gauss(0, .55); o = u * math.cos(b) + s * math.sin(b); g = p + d * r.uniform(-.02, .02) + o * q * .96; l = H * r.uniform(.009, .021)
        for j in range(r.randint(4, 7)): e = unit(o * .9 + d * r.uniform(-.9, .9) + s * r.uniform(-.9, .9)); P.kite(g, e, unit(e.cross(s) + o * .4), l * r.uniform(.7, 1.15), l * .27, .34 + r.uniform(-.12, .22), sm)
    for X, q, _, _ in r.sample(seat, min(len(seat), int(4 * t.get('green', 1.)) + 1)) + [seat[0]]:       # creepers: they climb along a limb, leaf by leaf, flat on the bark
        a = r.uniform(-.6, .6); L = 0.
        for j in range(3 if X is seat[0][0] else 1, len(X) - 1):
            p, p2 = V3(X[j]), V3(X[j + 1]); d = unit(p2 - p); s, u = seat_(d); W_ = unit(WEATHER - d * WEATHER.dot(d)) if abs(d.z) > .6 else u
            for h in range(max(1, int((p2 - p).length / .0085))): b = a + .5 * math.sin(L * 9) + r.uniform(-.35, .35); L += .0085; o = unit(W_ * math.cos(b) + d.cross(W_) * math.sin(b)); P.oval(p.lerp(p2, r.random()) + o * (float(q[j]) * 1.02 + .002), d * r.uniform(-.3, 1.) + d.cross(o) * r.choice((-1, 1)) - UP * .25, o + d * r.uniform(-.25, .25), H * r.uniform(.0085, .0130), H * .0085, .36 + r.uniform(-.14, .18), sm, sharp=2)
    for i in range(int(8 * t.get('green', 1.))):       # a few hanging strands
        p, q, d = r.choice(K); L = H * r.uniform(.07, .20); x = p - UP * q * .8; a = r.uniform(0, 6); at_ = lambda u: x + Vector((math.cos(a) * .010 * math.sin(u * 5), math.sin(a) * .012 * math.sin(u * 4), -L * u))
        if p.z - L < .1: continue
        P.branch([at_(u) for u in (0, .25, .5, .75, 1)], [.0016, .0014, .0012, .001, .0006], P.m(bark()), 3, .4)
        for j in range(int(L / .0085)): P.oval(at_(r.random()), polar(r.uniform(0, 6.28), -.7), polar(r.uniform(0, 6.28), .5), .011, .0068, .38 + r.uniform(-.14, .16), sm, sharp=2)
def flower_sites(t,N,ends,pads):
    """Small groups of pink brushes on projecting green peduncles (Starr 9351)."""
    r = random.Random(t['seed']+920)
    patches = set(r.sample(range(len(pads)), max(3, len(pads)//3)))
    candidates = [(j,m) for j,m,d in ends if m in patches and not pads[m][6]
                  and N[j][2] > pads[m][2]-pads[m][3]*.08]
    r.shuffle(candidates)
    if t is TREES['avenue']:
        # A small flowering raceme on the sunny side, clear of the canopy.
        light = np.array([.08,-1.,.56])
        front = max(((j,m) for j,m,d in ends if not pads[m][6]),key=lambda v: N[v[0]] @ light)
        candidates = [front] + [site for site in candidates if site != front]
    return candidates[:t['puffs']]


def powder(P, t, N, flowers, far):
    r = random.Random(t['seed']+319)
    fl = P.m(ramped('magenta','petal',tag='rain-brush'))
    ramp = next(q for q in P.mats[fl].node_tree.nodes if q.type=='VALTORGB')
    for element, col in zip(ramp.color_ramp.elements, ('#A92F69','#D83D81','#F869A1','#FFB1CC','#FFF5DF')):
        element.color = rgba(col)
    green = fern_(P)
    for slot,(j,m) in enumerate(flowers):
        origin = V3(N[j])
        close = slot==0 and t is TREES['avenue']
        for index in range(3 if close else r.choice((1,2,2,3))):
            c = origin + Vector((r.uniform(-.029,.029),r.uniform(-.029,.029),r.uniform(.021,.035)))
            if close:
                c = origin+Vector(((-.036,-.019,.038),(-.002,-.012,.058),(.029,-.027,.043))[index])
            ax = unit(c-origin+UP*.037)
            radius = r.uniform(.012,.016)
            x = unit(ax.orthogonal())
            y = ax.cross(x)
            if far:
                P.kite(c-x*.012, x, ax, .024, .023, .68, fl, UP, .8)
                continue
            P.branch([origin,c],[.0011,.00082],green,4,.54)
            P.ball(c,.0039,.61,green,6,3,.75)
            count = 68 if close else 32
            for i in range(count):
                q = (i+.5)/count
                a = i*2.39996
                ray = x*math.cos(a) + y*math.sin(a)
                e = unit(ax*(1.09-.83*q) + ray*math.sqrt(q))
                w = unit(ray.cross(ax))*radius*(.032 if close else .057)
                L = radius*r.uniform(.86,1.12)
                b = c + unit(e+ax*.56)*(.62*L)
                tip = c + e*L
                h = r.uniform(.35,.66)
                P.f(P.v(c,.95,e), P.v(b+w,.99,e), P.v(tip+w*.5,h,e),
                    P.v(tip-w*.42,h,e), P.v(b-w,.98,e), m=fl)


def skeleton(name):
    t = TREES[name]
    r = np.random.default_rng(t['seed'])
    pads = crown(name, t, r)
    twigs = tips(t, pads, r)
    if name == 'wind':
        for cloud, pad in zip(twigs, pads):
            cloud[:] = pad[:3]+(cloud-pad[:3])*[1.48,.74,.78]
            cloud[:,2] -= (cloud[:,0]-pad[0])*.063
    N, par, W, ends = wood(name, t, pads, twigs, r)
    # Long seasoned limbs have grown around one another. Give them small
    # changes of direction between the big elbows. Keep the stem, root collar
    # and the tips seated exactly where they were in the crown plan.
    x, y, z = N.T
    s = np.clip((z-t['fork']-.04)/.22, 0., 1.)
    s *= np.clip((pads[:,2].min()+.045-z)/.17, 0., 1.)
    s *= np.clip((W-5)/25, 0., 1.)
    w = {'elder':.021,'twin':.013,'avenue':.012,'wind':.009,'dusk':.017}[name]
    drift = np.column_stack([np.sin(14*z-10*y+3*x),np.sin(12*x+8*z+4*y),
                             np.sin(15*x-6*z+4*y+.4)+.50*np.sin(21*y+11*x)])
    N += drift*(w*s[:,None])
    return pads, N, par, W, ends


def detail_shots(name,N,ends,pads,flowers):
    """Aim at real tips on the near perimeter, looking in along an unobstructed
    tangent. The focal plane goes through the stamens or the folded pinnae."""
    if name=='dusk':
        # Near side of a low cloud with nothing in front of it.
        candidates = [V3(N[j]) for j,m,_ in ends if N[j,2]<1.02]
        direction = unit(Vector((-.21,-1,.045)))
        target = max(candidates,key=lambda p:p.dot(direction))-UP*.033
        SHOTS['closed'] = ([(name,0,0)],tuple(target+direction*.71),tuple(target),72)
    elif name=='avenue':
        j = flowers[0][0]
        target = V3(N[j]) + UP*.044
        direction = unit(Vector((.08,-1,.56)))
        SHOTS['flower'] = ([(name,0,0)],tuple(target+direction*.60),tuple(target),73)


def grow(name, graph, far=False):
    t = TREES[name]
    pads, N, par, W, ends = graph
    P = Tree(t['seed'])
    counts = []
    def mark():
        counts.append(sum(len(f)-2 for f in P.F)-sum(counts))
    seat = timber(P, t, N, par, radii(t, par, W), W, far)
    mark()
    # Round off the leaflets immediately around the flower clusters.
    # Pick the same sites for the distant version and the studio macro lens.
    flowers = []
    if t.get('puffs'):
        flowers = flower_sites(t,N,ends,pads)
    if not far:
        detail_shots(name,N,ends,pads,flowers)
    round_tips = {j for j,m in flowers}
    if flowers and name=='avenue':
        # The neighbours right below the brushes are seen in the same focal plane.
        centre = N[flowers[0][0]]
        nearest = sorted((j for j,m,d in ends),key=lambda j: np.linalg.norm(N[j]-centre))
        round_tips = {j for j,m in flowers[:-10]} | set(nearest[:10])
    leaves(P, name, t, N, ends, pads, far, round_tips)
    mark()
    guests(P, t, seat, N, pads, far)
    mark()
    if t.get('puffs'):
        powder(P, t, N, flowers, far)
    mark()
    nm = 'raintree-' + name + '-far'*far
    assert sum(counts) <= (25000 if far else 260000), (nm,counts)
    me = P.done(nm)
    verts = np.zeros(len(me.vertices)*3, np.float32)
    me.vertices.foreach_get('co', verts)
    X = verts.reshape(-1,3)
    # Measure the actual triangles Blender will send to Cycles, including n-gons.
    tri_count = len(me.loop_triangles)
    assert tri_count == sum(counts)
    lo, hi = X.min(0), X.max(0)
    assert np.isfinite(X).all() and lo[2] < 0 < hi[2]
    assert abs(hi[2]-t['high']) < .05 and abs((hi[0]-lo[0])-t['wide']) < .115
    print(nm, tri_count, counts, 'bounds', lo.round(4), hi.round(4),
          'extent', np.ptp(X,axis=0).round(4),flush=True)
    o = link(bpy.data.objects.new(nm, me))
    o['triangles'] = tri_count
    o['height_above_ground'] = float(hi[2])
    o['seed'] = t['seed']
    return o

# Everything below this line except the eight meshes is made after libraries.write.
# One row of the sheet is reserved for the very wide, common-scale portrait.
ROW = [('elder',-6.77,0),('twin',-2.97,0),('avenue',-.13,0),('wind',2.55,0),('dusk',6.99,0)]
SHOTS = {
    'elder': ([('elder',0,0)], (.02,-8.4,.40), (.02,0,.72), 65),
    'twin': ([('twin',0,0)], (0,-6.62,.47), (0,0,.74), 66),
    'avenue': ([('avenue',0,0)], (.50,-6.8,.39), (.50,0,.85), 66),
    'wind': ([('wind',0,0)], (1,-6.46,.32), (1,0,.56), 67),
    'dusk': ([('dusk',0,0)], (-.1,-6.64,.34), (-.1,0,.68), 67),
    'under': ([('elder',0,0)], (1.26,1.21,.101), (.0,-.21,1.04), 24),
    'road': ([('avenue',-1.88,0),('second',1.88,.18)], (-.25,-6.96,.28), (.05,0,.886), 40),
    'above': ([('elder',-1.84,0),('twin',1.94,.14)], (0,-2.83,12.43), (0,0,.62), 53),
    'bark': ([('elder',0,0)], (-.29,-1.28,.563), (.0,0,.273), 50),
    'far': ([(n+s,x-TREES[n]['out'][0],y) for s,y in (('',1.86),('-far',-1.86))
             for n,x in (('elder',-3.56),('twin',.29),('avenue',3.64))], (0,-4.3,17.4), (0,0,.7), 52),
    'closed': ([('dusk',0,0)], (-.81,-2.115,.806), (-.54,-1.03,.973), 89),
    'flower': ([('avenue',0,0)], (.90,-2.43,1.93), (.77,-.78,1.47), 78),
    'line': (ROW, (0,-39,.48), (0,0,.83), 77),
}
QUICK = len(sys.argv)>2 and bool(sys.argv[2])
VIEWS = ['elder','line'] if QUICK else list(SHOTS)
REVIEW = dict(views=((0,0),), close=[(0,0,1,(.5,.5,.5))]*(len(VIEWS)-1),
              night=False, res=(1240,764), samples=40)


def rig(cast):
    studio0, shot0 = kit.studio, kit.shot
    names = VIEWS.copy()
    def studio(*args, **kwargs):
        kit.studio = studio0
        studio0(3.)
        cast['second'] = link(cast['avenue'].copy())
        cast['second'].rotation_euler.z = math.pi
        lawn = lathe([(0,-.03),(2.41,-.03),(2.41,.002),(0,.002)],
                     ramped('turf', tag='lawn'), 144, name='lawn')
        uv = lawn.data.uv_layers.new(name='UVMap').data
        uv.foreach_set('uv',[.34,0.]*len(uv))
        cast['lawn'] = lawn
        cast['road'] = box((2.94,17,.031),(0,0,-.025),clay('road'),.012)
        for i in (-1,1):
            cast[f'curb{i}'] = box((.085,17,.048),(1.499*i,0,-.026),clay('stone'),.008)
            cast[f'edge{i}'] = box((.018,17,.008),(1.377*i,0,0),paint('ivory'),.003)
        sys.path.insert(0,os.path.join(kit.HERE,'fx'))
        import skin
        skin.enrich()
    def shot(path, loc=None, target=None, lens=None, res=None, samples=48, **kwargs):
        scene = names.pop(0)
        who, loc, target, lens = SHOTS[scene]
        for o in cast.values():
            o.hide_render = True
        for name, x, y in who:
            cast[name].hide_render = False
            cast[name].location = (x,y,0)
        lawn = cast['lawn']
        lawn.hide_render = False
        lawn.scale = {'line':(4.6,1.2,1), 'above':(2.58,1.89,1),
                      'far':(4.2,2.93,1), 'road':(2.9,2.85,1)}.get(scene,(1.10,1.10,1))
        if scene in ('above','far'):
            lawn.hide_render = True
        if scene=='road':
            for key in ('road','curb1','curb-1','edge1','edge-1'):
                cast[key].hide_render = False
        if scene=='line':
            res = (res[0]*3,res[1])
        bpy.context.scene.view_settings.exposure = .52 if scene in ('bark','under') else 0.
        depth = {'fstop':8.0} if scene in ('flower','closed') else {}
        shot0(path,loc,target,lens,res,samples,**depth)
        if not names:
            kit.shot = shot0
    kit.studio, kit.shot = studio, shot


def build():
    cast = {}
    for name,x,y in ROW:
        graph = skeleton(name)
        cast[name] = at(grow(name,graph),(x,y,0))
        if name in ('elder','twin','avenue'):
            cast[name+'-far'] = at(grow(name,graph,True),(x,4,0))
    if len(sys.argv)>1 and sys.argv[1]=='raintrees':
        rig(cast)
    return list(cast.values())

