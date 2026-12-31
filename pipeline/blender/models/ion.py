"""ION Orchard, seen from the junction. Points that make it ION and nothing else (from refs/claude/ion and refs/web/orchard/04):
1. the canopy: one sheet of steel mesh and glass that climbs from the plaza on the left, crests in front of the entrance and settles on the right wing, like a cloth in the wind
2. fat tubular tree columns that fork twice before they touch it
3. three swollen glass bodies: a drum with a diamond net in the middle, a long rounded wing with a square net of light points on the right, a mesh shell on the left
4. the curved media screen wrapped round the nose of the right wing, above a glowing gold shopfront
5. the egg shaped glass mouth of the MRT entrance on stepped, striped paving
6. behind it one slim tower on an oval plan, ringed by a rail at every floor, a column of balconies down the front, an arched crown, trees at its foot
Separate objects: ion-plaza, ion-podium, ion-canopy (steel), ion-canopy-glass, ion-tower, ion-screen. The crowd-side front is -y."""
from orkit import *
G = .05                      # plaza level
HUB = (0., .60)              # centre of the curved steps
def body(fn, focus, prof, z0, H):
    """swollen glass body: fn = plan outline, prof = [(scale, height 0..1)], H(y) = roof height, focus = where the top closes toward"""
    def S(u, v): k, z = crom(prof, v); x, y = fn(u % 1.); return (focus[0] + (x - focus[0]) * k, focus[1] + (y - focus[1]) * k, z0 + (H(y) - z0) * z)
    return S
def cap(S, H, focus, k, h, rise):
    """closed roof over the rim of a body, drawn along a ridge and not to a point: it leaves the wall in the wall's own direction and comes to rest level on the ridge"""
    L = [S(i / 200, 1)[1] for i in range(200)]; mid, half = (max(L) + min(L)) / 2, (max(L) - min(L)) / 2
    def R(u, w):
        a = Vector(S(u, 1)); d = (a - Vector(S(u, .97))).normalized(); y = mid + (a.y - mid) * h / half; q = Vector((focus[0], y, H(focus[1] + (y - focus[1]) / k) + rise)); e = q - a; n = e.length; e.z = 0; e.normalize(); w2, w3 = w * w, w * w * w
        return a * (2 * w3 - 3 * w2 + 1) + d * n * (w3 - 2 * w2 + w) + q * (3 * w2 - 2 * w3) + e * n * .9 * (w3 - w2)
    return R
def ulines(S, us, v0, v1, n, r, d=0): T = off(S, d); return [([T(u, lerp(v0, v1, i / n)) for i in range(n + 1)], r) for u in us]
def vrings(S, vs, n, r, d=0): T = off(S, d); return [([T(i / n, v) for i in range(n)], r, True) for v in vs]
# ---- the three glass bodies
FR, FL, FC = outline(.305, .555, 2.5, .605, .105), outline(.215, .43, 2.4, -.715, .245), outline(.47, .37, 2.2, -.17, .20)
HR = lambda y: .93 - .075 * sstep((y + .36) / .95)
HF = lambda y: .88 - .06 * sstep((y - .1) / .5)
SR = body(FR, (.60, .36), [(.885, 0), (.945, .10), (.99, .28), (1.0, .48), (.985, .67), (.925, .83), (.80, .945), (.60, 1.0)], .245, HR)
SF = body(FL, (-.66, .34), [(.93, 0), (.98, .12), (1.0, .36), (.985, .60), (.93, .79), (.80, .93), (.55, 1.0)], .06, HF)
SC = body(FC, (-.17, .22), [(.90, 0), (.96, .12), (1.0, .36), (1.0, .62), (.965, .84), (.90, 1.0)], .215, lambda y: .73)
# ---- the canopy: one sheet between two edges, u left -> right, v back -> front. The back edge starts on the plaza, runs up the glass of the left shell, along the roof edge of the drum and over to the right wing, so every steel bar ends on a beam that lies on a building
SIT = .0085                  # the edge beams lie on the glass
def dense(K, n=16): return along([crom(K, i / (n * (len(K) - 1))) for i in range(n * (len(K) - 1) + 1)])
ON = [tuple(off(SF, SIT)(*crom([(.640, .0), (.645, .16), (.655, .34), (.675, .52), (.715, .67), (.775, .745), (.835, .745)], i / 9))) for i in range(10)]
BACK = dense(ON + [(-.425, -.098, .752), (-.33, -.121, .7485), (-.24, -.131, .7485), (-.14, -.131, .7485), (-.04, -.122, .7485), (.055, -.106, .752), (.15, -.095, .770), (.235, -.100, .800)] + [tuple(off(SR, SIT)(.585, .80))])
RE = lambda v: off(SR, SIT)(lerp(.585, .705, v), lerp(.80, .735, sstep(v)))      # where the right edge lies on the wing
FRONT = dense([(-.752, -.266, G + .004), (-.802, -.338, .22), (-.805, -.405, .44), (-.735, -.465, .66), (-.60, -.52, .835), (-.42, -.572, .965), (-.21, -.61, 1.052), (.01, -.622, 1.078), (.20, -.597, 1.040), (.35, -.545, .960)] + [tuple(RE(1.))])
_solid = []
def clear_of(p, d=SIT):
    """lift a point out of the glass bodies"""
    if not _solid:
        for S in (SF, SR):
            m, n = 160, 48; V = [Vector(S(i / m, j / n)) for j in range(n + 1) for i in range(m)]; c = sum(V, Vector()) / len(V); _solid.append((__import__('mathutils.bvhtree', fromlist=['BVHTree']).BVHTree.FromPolygons(V, [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(n) for i in range(m)]), c))
    for T, c in _solid:
        q, n, _, _ = T.find_nearest(p)
        if n.dot(q - c) < 0: n = -n
        s = (p - q).dot(n)
        if s < d: p = p + n * (d - s)
    return p
def canopy(u, v):
    b, f = Vector(BACK(u)), Vector(FRONT(u)); s = 4 * v * (1 - v); p = b.lerp(f, v); k = sstep(u * 3.2); p.z += s * .055 * k * sstep((1 - u) * 4); p.y -= s * .035 * (1 - sstep(u * 2.6)) * sstep(u * 9); p.x -= s * .030 * (1 - sstep(u * 2.6)) * sstep(u * 9)
    e = sstep((u - .82) / .18); p += (RE(v) - BACK_FRONT(v)) * e if e else Vector(); return clear_of(p)
BACK_FRONT = lambda v: Vector(BACK(1)).lerp(Vector(FRONT(1)), v)
def under(x, y):
    """the crossing of the net nearest to a spot on the plan"""
    return min(((i / NU, j / NV) for i in range(NU + 1) for j in range(1, NV + 1)), key=lambda q: math.dist(canopy(*q)[:2], (x, y)))
NU, NV = 46, 13
def tree(base, r, top, forks, m):
    """tapered trunk, then arms that split again; forks = [(fork point, [(x, y), ...])], the arms reach for the net above that spot and stop under it"""
    b = Vector(base); t = Vector(top); L = [([b, b.lerp(t, .5), t], [r, r * .98, r * .86])]; J = [(t, r * .92)]; C = []
    for f, ends in forks:
        f = Vector(f); L.append(([t, t.lerp(f, .5), f], [r * .80, r * .70, r * .60])); J.append((f, r * .60))
        for x, y in ends: q = under(x, y); n = normal(canopy, *q); n = n if n.z > 0 else -n; k = r * .40; e = canopy(*q) - n * (k + .003); L.append(([f, f.lerp(e, .5), e], [r * .56, r * .44, r * .30])); C.append((e, k))
    col = [cyl(r * 1.22, .022, (b.x, b.y, G), m, r=.006, seg=40), cyl(r * 1.10, .016, (t.x, t.y, t.z - .05), m, r=.005, seg=40)]
    return [bars(L, m, 24, 'trunk', 50), balls(J + C, 0, m, 'joint', 3)] + col
def build():
    _solid.clear()
    steel = mat('ion-steel', '#D9DAD8', rough=.30, metal=.55, coat=.35, ao=.4); white = mat('ion-white', 'white', rough=.34, coat=.4, ao=.45); dark = mat('ion-dark', '#39424C', rough=.4, coat=.3); net = mat('ion-net', '#C6CCCE', rough=.32, metal=.45, coat=.3, ao=.3)
    g1 = duo(glass('#6C8C9A', var=.30), .32, 1.6); g2 = duo(glass('#46606E', var=.34), .20, 1.3, seed=.3); g3 = duo(glass('#8FA9B2', var=.22), .40, 1.6, seed=.6); g4 = glass('#8FA9B3', var=0, glow='#8FA6F0', night_glow=.15); goldg = glass('#B8935F', var=.20, glow='#FFB95E', glow_k=.06, night_glow=2.0, ao=.4); gold2 = glass('#D9C08F', var=.14, glow='#FFCB80', glow_k=.06, night_glow=2.2, ao=.4); shopd = glass('#2F3A40', var=.3, glow='#FFC98A', night_glow=.7); GS = [goldg, gold2, shopd]; door = lambda c, n, k: 2 if round(c[0] * n) % k in (k - 2, k - 1) and c[2] < .6 else int(rnd.random() < .42); top = mat('ion-panel-silver', '#9AA6AB', rough=.45, metal=.30, coat=.25, coat_rough=.25, var=.14, ao=.3)
    w1 = duo(glass('#6C8C9B', var=.30), .11, 1.5, seed=.1); w2 = duo(glass('#46606F', var=.34), .08, 1.5, seed=.3); dis = [lit(glass(c, var=.30, glow=k, night_glow=2.8), .8, seed=i * .17) for i, (c, k) in enumerate((('#6C93A4', '#5B6CFF'), ('#4C7288', '#B45CFF'), ('#3D6276', '#35C4E8'), ('#9DB8C1', '#FF6FB5')))]; gold = mat('ion-brass', '#B99763', rough=.32, metal=.8, coat=.3, ao=.4)
    tr = mat('ion-tree', '#E4E4E0', rough=.30, metal=.30, coat=.45, ao=.45); rf = mat('ion-roof', '#B7BDBD', rough=.34, metal=.3, coat=.4, ao=.3); led = mat('ion-led', '#DDE4FF', rough=.4, glow='#A9B4FF', glow_k=.55, night_glow=16, ao=0); ridge = mat('ion-ridge', '#5E7380', rough=.16, coat=.6, ao=.2, glow='#9FB4FF', night_glow=.5); stone = clay('stone'); P, C, T, Z = [], [], [], []
    # ---------------------------------------------------------------- plaza: curved steps, striped paving
    def plate(R, x, back, z0, z1, r=.006):
        a = math.acos(min(1, x / R)); pts = [(HUB[0] + R * math.cos(t), HUB[1] - R * math.sin(t)) for t in [lerp(math.pi - a, a, i / 64) for i in range(65)]]; q = .10; pts += [(x, back - q)] + [(x - q + q * math.cos(t), back - q + q * math.sin(t)) for t in [i / 8 * math.pi / 2 for i in range(1, 9)]] + [(-x + q - q * math.sin(t), back - q + q * math.cos(t)) for t in [i / 8 * math.pi / 2 for i in range(0, 9)]]
        pts = [p for i, p in enumerate(pts) if math.dist(p, pts[i - 1]) > .012]; k = min(range(len(pts)), key=lambda i: math.dist(pts[i], (-x, HUB[1] - math.sqrt(R * R - x * x)))); k2 = min(range(len(pts)), key=lambda i: math.dist(pts[i], (x, HUB[1] - math.sqrt(R * R - x * x))))
        pts = [p for i, p in enumerate(pts) if i in (k, k2) or min(math.dist(p, pts[k]), math.dist(p, pts[k2])) > .10]; return prism(fillet(pts, .09, 10, 30), z1 - z0, stone, (0, 0, z0), r=r)
    Z += [plate(1.300, .95, .70, 0, .020), plate(1.245, .935, .688, .018, .035), plate(1.190, .92, .676, .032, G - .003)]
    ms = [clay('#CFC4B4', var=.08), clay('#8E8A86', var=.08), clay('#B4ACA1', var=.08)]; L = []; rnd = random.Random(3)
    for lo, hi, z in ((.60, 1.186, G - .003), (1.194, 1.241, .035), (1.249, 1.296, .020)):
        n = max(1, round((hi - lo) / .058))
        for i in range(n):
            r0, r1 = lerp(lo, hi, i / n), lerp(lo, hi, (i + 1) / n)
            for k in range(66):
                a0, a1 = math.pi + math.pi * k / 66 + .0016, math.pi + math.pi * (k + 1) / 66 - .0016; q = [(HUB[0] + r * math.cos(a), HUB[1] + r * math.sin(a)) for r, a in ((r0 + .0015, a0), (r1 - .0015, a0), (r1 - .0015, a1), (r0 + .0015, a1))]
                if all(abs(x) < .915 and y < .55 and (y > -.14 or abs(x) < .915 - max(0, -.14 - y) * .42) for x, y in q): L.append((q, z, z + .004, 1 if (k // 2) % 3 == 0 and rnd.random() < .85 else 2 if rnd.random() < .22 else 0))
    Z.append(tiles(L, ms))
    def roof_on(S, H, focus, k, h, rise, nu):
        """the wall's own grid runs on over the top and ends at a slim ridge light"""
        R = cap(S, H, focus, k, h, rise); W = (0, .20, .41, .62, .83); lift = off(R, .0025); up = lambda d: (lambda u, w: Vector(R(u % 1., w)) + abs_n(R, u % 1., w) * d)
        P.append(skin(R, 132, 16, dark, closed=True, name='roof')); P.append(panes(up(.0025), [(i / nu, (i + 1) / nu, a, b) for i in range(nu) for a, b in zip(W, W[1:])], top, .05)); T = up(.003)
        P.append(bars([([T(i / nu, W[2 if i % 2 else 4] * t / 10) for t in range(11)], .0021) for i in range(nu)] + [([T(i / 132, w) for i in range(132)], .0021, True) for w in W[:4]], net, 5, 'net')); P.append(bars([([T(i / 96, W[4]) for i in range(96)], .0055, True)], steel, 8, 'ridge-frame'))
        P.append(skin(up(.0035), 96, 4, ridge, closed=True, name='ridge', v=(W[4], 1)))
    abs_n = lambda R, u, w: (lambda n: n if n.z > 0 else -n)(normal(R, u, min(w, .985)))
    # ---------------------------------------------------------------- right wing: long rounded body, square net, light points, gold shopfront
    nu = 66; nv = 17; V = [i / nv for i in range(nv + 1)]
    P.append(skin(SR, 132, 28, dark, closed=True, name='body')); cells = [(i / nu, (i + 1) / nu, V[j], V[j + 1]) for i in range(nu) for j in range(nv)]
    P.append(panes(off(SR, .0025), cells, [w2, w1, top], pick=lambda c: 2 if round(c[2] * nv) > 9 + (rnd.random() < .3) else 1 if rnd.random() < .34 else 0)); P.append(bars(ulines(SR, [i / nu for i in range(nu)], 0, 1, 16, .0021, .003) + vrings(SR, V[1:-1], 132, .0021, .003), net, 5, 'net')); P.append(bars(vrings(SR, [0], 132, .0085, .001) , steel, 8, 'rim'))
    Tn = off(SR, .0045); P.append(balls([Tn(i / nu, V[j]) for i in range(nu) for j in range(2, nv)], .0033, led, 'led', 1))
    roof_on(SR, HR, (.60, .36), .60, .20, .028, nu)
    P.append(prism([SR(i / 96, 0)[:2] for i in range(96)], .02, white, (0, 0, .232), r=.006))
    lo = outline(.245, .485, 2.6, .605, .115); SL = lambda u, v: (*lo(u % 1.), lerp(G, .236, v)); P.append(skin(SL, 128, 1, dark, closed=True, name='shop'))
    P.append(panes(off(SL, .003), [(i / 52, (i + 1) / 52, j / 3, (j + 1) / 3) for i in range(52) for j in range(3)], GS, .05, pick=lambda c: door(c, 52, 9))); P.append(bars(ulines(SL, [i / 26 for i in range(26)], 0, 1, 1, .0045, .005) + vrings(SL, [.02, .98], 128, .0055, .005), gold, 6, 'gold'))
    for i in range(14):                     # slender columns under the overhang, toward the road
        x, y = outline(.256, .490, 2.5, .605, .110)(i / 14 + .02); P.append(cyl(.0095, .212, (x, y, .030), steel, r=.003, seg=20))
    # ---------------------------------------------------------------- centre drum: diamond net, two dark slits like closed eyes
    nu = 44; nv = 9
    P.append(skin(SC, 132, 24, dark, closed=True, name='drum')); T3 = off(SC, .003); Vt, Ft, Xt = [], [], []
    for i in range(nu):
        for j in range(nv):
            s = .5 * (j % 2); a, b, c, d = [T3((i + s + q) / nu, w) for q, w in ((0, j / nv), (1, j / nv), (.5, (j + 1) / nv), (-.5, (j + 1) / nv))]
            for tri in ((a, b, c), (a, c, d)): m0 = sum(tri, Vector()) / 3; k = len(Vt); Vt += [p + (m0 - p) * .07 for p in tri]; Ft.append((k, k + 1, k + 2)); q = rnd.random(); Xt.append(int(noise.noise(m0 * 5.5) * 4 + 6 + q * 1.4) % 4)
    P.append(raw('diamonds', Vt, Ft, dis, 0, Xt)); dg = []
    for i in range(nu):
        for s in (-1, 1): dg.append(([T3((i + s * .5 * nv * t / 18) / nu, t / 18) for t in range(19)], .0023))
    P.append(bars(dg + vrings(SC, [j / nv for j in range(1, nv)], 132, .0020, .003), net, 5, 'net')); P.append(bars(vrings(SC, [0, 1], 132, .009, .001), steel, 8, 'rim'))
    for u0, u1, v, w in ((.60, .80, .745, .045), (.665, .90, .50, .055)):          # the slits
        K = 28; T4 = off(SC, .012); sh = lambda t: math.sin(math.pi * min(1, max(0, t))) ** .6; wav = lambda t: v + .05 * math.sin(t * 5.2); R = []
        for i in range(K + 1): t = i / K; u = lerp(u0, u1, t); h = w * sh(t) + .004; R.append([T3(u, wav(t) - h), T4(u, wav(t) - h * .8), T4(u, wav(t) + h * .8), T3(u, wav(t) + h)])
        P.append(loft(R, mat('ion-slit', '#20262E', rough=.35, coat=.3), caps=True, name='slit', sm=50)); P.append(bars([([r[2] for r in R], .003)], steel, 6, 'lip'))
    P.append(cyl(1, .02, (0, 0, 0), stone, r=.004, seg=96)); at(P[-1], (-.17, .22, .715), (0, 0, 0), (.425, .333, 1))
    ls = outline(.40, .30, 2.2, -.17, .20); SS = lambda u, v: (*ls(u % 1.), lerp(G, .222, v)); P.append(skin(SS, 96, 1, dark, closed=True, name='shop')); P.append(panes(off(SS, .003), [(i / 40, (i + 1) / 40, j / 3, (j + 1) / 3) for i in range(40) for j in range(3)], GS, .06, pick=lambda c: door(c, 40, 7))); P.append(bars(ulines(SS, [i / 20 for i in range(20)], 0, 1, 1, .0042, .005) + vrings(SS, [.03, .97], 96, .005, .005), gold, 6, 'gold'))
    # ---------------------------------------------------------------- left shell and the quiet block behind
    nu = 40; nv = 17
    P.append(skin(SF, 120, 26, dark, closed=True, name='shell')); P.append(panes(off(SF, .0025), [(i / nu, (i + 1) / nu, j / nv, (j + 1) / nv) for i in range(nu) for j in range(nv)], [w2, w1, top], .05, pick=lambda c: 2 if round(c[2] * nv) > 10 else int(rnd.random() < .5))); P.append(bars(ulines(SF, [i / nu for i in range(nu)], 0, 1, 16, .0022, .003) + vrings(SF, [j / nv for j in range(1, nv)], 120, .0022, .003), net, 5, 'net')); P.append(bars(vrings(SF, [0], 120, .0085, .001), steel, 8, 'rim')); roof_on(SF, HF, (-.66, .34), .55, .13, .016, nu)
    Tf = off(SF, .0045); P.append(balls([Tf(i / nu, j / nv) for i in range(nu) for j in range(5, nv)], .0032, led, 'led', 1))
    P.append(box((1.36, .33, .735), (-.08, .515, G), mat('ion-panel', '#B9B4AB', rough=.45, coat=.25), r=.05, seg=5)); fin = []
    for i in range(46): x = lerp(-.68, .36, i / 45); fin.append(([(x, .684, .24), (x, .684, .74)], .0048))
    # back wall: stone slabs with open joints, a service door, two lit slots, so the rear is not one blank sheet
    slab_ = clay('#C4BDB1', var=.10); q = [(lerp(-.70, .54, i / 16), lerp(-.70, .54, (i + 1) / 16), z0, z1) for i in range(16) for z0, z1 in ((.075, .235), (.245, .405), (.415, .575), (.585, .745)) if not (-.70 < lerp(-.70, .54, (i + .5) / 16) < .37)]; P.append(bake([box((x1 - x0 - .005, .008, z1 - z0 - .003), ((x0 + x1) / 2, .682, z0), slab_, r=.0022, seg=2) for x0, x1, z0, z1 in q], 'slabs')); P += [box((.070, .010, .110), (.455, .686, G), mat('ion-door', '#5B6670', rough=.4, metal=.3), r=.004), box((.090, .020, .010), (.455, .692, .168), white, r=.003)] + [box((.012, .006, .30), (.395, .687, .30), goldg, r=.002)]
    P.append(bars(fin, white, 6, 'fins')); P.append(panes(lambda u, v: (lerp(.36, -.68, u), .683, lerp(.08, .215, v)), [(i / 20, (i + 1) / 20, 0, 1) for i in range(20)], goldg, .08)); P.append(box((1.10, .055, .014), (-.16, .665, .222), white, r=.005))
    # ---------------------------------------------------------------- canopy
    uu = lambda i: i / NU; N3 = 160; edge = [canopy(i / N3, 1) for i in range(N3 + 1)]; it = []
    for i in range(1, NU): it.append(([canopy(uu(i), j / 26) for j in range(27)], .0031))
    for j in range(1, NV): it.append(([canopy(i / 138, j / NV) for i in range(139)], .0031))
    for i in range(-NV + 1, NU):               # one family of diagonals turns the squares into triangles; each one starts and ends on the edge beam
        a, b = max(0, -i / NV), min(1, (NU - i) / NV); it.append(([canopy(uu(i + NV * t), t) for t in [lerp(a, b, k / 26) for k in range(27)]], .0024))
    C.append(bars(it, steel, 6, 'mesh')); left = [canopy(0, j / 24) for j in range(25)]; right = [canopy(1, j / 24) for j in range(25)]
    C.append(bars([([canopy(i / N3, 0) for i in range(N3 + 1)], .0095), (left, .0095), (right, .0095), (edge, .0105)], steel, 12, 'rim'))
    # the front edge is a truss: a second tube above it with a zigzag between; both tubes run into one casting at either end
    rise = lambda i: sstep(i / 34) * sstep((N3 - i) / 26); up = [e + Vector((0, -.036, .040)) * rise(i) for i, e in enumerate(edge)]; C.append(bars([(up, .0075)] + [([edge[i], up[i + 2]], .0032) for i in range(8, N3 - 8, 4)] + [([up[i + 2], edge[i + 4]], .0032) for i in range(8, N3 - 8, 4)], steel, 8, 'truss'))
    C.append(balls([(edge[0], .019), (edge[-1], .0165), (left[0], .015), (right[0], .015)], 0, steel, 'casting', 4))
    for p, S, r in ((edge[-1], SR, .025), (right[0], SR, .021)):            # a round plate on the glass under each casting
        n = normal(S, .705 if p is edge[-1] else .585, .735 if p is edge[-1] else .80); n = n if n.dot(p - Vector((.6, .1, .5))) > 0 else -n; q = lathe([(0, -.006), (r, -.006), (r, .004), (r * .9, .007), (0, .007)], steel, 40, name='plate'); at(q, p - n * SIT, n.to_track_quat('Z', 'Y').to_euler()); C.append(q)
    C += [cyl(.032, .016, (edge[0].x, edge[0].y, G - .002), steel, r=.005, seg=40), cyl(.024, .014, (left[0].x, left[0].y, G - .002), steel, r=.004, seg=40)]
    ns = [canopy(uu(i), j / NV) + Vector((0, 0, .004)) for i in range(2, NU, 2) for j in range(1, NV, 3)]; C.append(balls(ns, .0042, led, 'led', 1))
    sheet = mat('ion-canopy-glass', '#CFE0E4', rough=.14, alpha=.56, coat=.8, coat_rough=.04, ao=0, var=.10, glow='#8F86FF', night_glow=.55); foil = skin(canopy, 138, 39, sheet, 'ion-canopy-glass')
    for b, tp, fk in (((-.50, -.33, G), (-.50, -.335, .47), [((-.62, -.365, .64), [(-.70, -.39), (-.66, -.27)]), ((-.375, -.40, .73), [(-.42, -.50), (-.25, -.47), (-.31, -.30)])]), ((.10, -.39, G), (.10, -.395, .56), [((-.045, -.415, .82), [(-.13, -.52), (-.10, -.34), (.045, -.53)]), ((.255, -.395, .78), [(.33, -.46), (.33, -.30), (.215, -.52)])])): C += tree(b, .034, tp, fk, tr)
    # ---------------------------------------------------------------- glass mouth of the station
    c0 = Vector((-.205, -.385, G)); ax, az, dp = .178, .178, .255; tilt = .035
    def egg(u, v): a = math.pi * u; t = v; k = math.sqrt(max(0, 1 - (t * .97) ** 2.2)); return c0 + Vector((ax * k * math.cos(a), -.06 - tilt * math.sin(a) * (1 - t) + dp * t, az * math.sin(a) * (k * .92 + .08 * (1 - t))))
    Z.append(skin(egg, 48, 20, mat('ion-mouth', '#CFE3E6', rough=.08, alpha=.30, coat=.9, ao=0, var=0, glow='#FFE2B0', night_glow=.8), 'mouth', v=(0, .985))); ri = [([egg(i / 40, 0) for i in range(41)], .0115)] + [([egg(i / 40, j / 6) for i in range(41)], .0036) for j in range(1, 6)] + [([egg(i / 10, t / 20 * .985) for t in range(21)], .0036) for i in range(11)]; Z.append(bars(ri, white, 10, 'ribs')); Z.append(prism([(c0.x + ax * .8 * math.cos(a), c0.y - .05 + dp * .8 * math.sin(a)) for a in [math.pi * i / 24 for i in range(25)]], .006, goldg, (0, 0, G), r=0)); Z += [box((.012, .16, .035), (c0.x + x, c0.y + .02, G), steel, r=.004) for x in (-.05, 0, .05)]
    # ---------------------------------------------------------------- roof garden, planters, the big nut on the plaza, a globe lamp
    sh = [shrub(.045, leafy(c), i, 60) for i, c in enumerate(('leaf', 'leaf_dark', 'sage'))]; pl = []
    sh += [cone(.030, .13, leafy(c), i) for i, c in enumerate(('leaf_dark', 'leaf'))]
    for t in range(40):                    # a dense bed along the front edge of the drum roof and round the foot of the tower
        a = lerp(math.pi * 1.02, math.pi * 1.98, t / 39); k = rnd.uniform(.80, .90); pl.append((rnd.randrange(3), (-.17 + .425 * k * math.cos(a), .22 + .333 * k * math.sin(a), .735), rnd.uniform(0, 6), rnd.uniform(.62, 1.0)))
    for t in range(17):
        a = lerp(math.pi * 1.0, math.pi * 1.93, t / 16); pl.append((3 + t % 2, (.0 + .40 * math.cos(a), .40 + .27 * math.sin(a) * .93, .735), rnd.uniform(0, 6), rnd.uniform(.8, 1.35)))
    pl += [(rnd.randrange(3) if i % 3 else 3, (lerp(-.60, .44, i / 25), .625 + rnd.uniform(-.02, .02), .785), rnd.uniform(0, 6), rnd.uniform(.8, 1.3)) for i in range(26)]; pots = [(-.615, -.36, G), (-.02, -.545, G), (.275, -.495, G), (.80, -.389, .0235), (.85, -.333, .0235)]; pl += [(rnd.randrange(3), (x, y, z + .055), rnd.uniform(0, 6), .85) for x, y, z in pots]; P.append(scatter(sh, pl)); Z += [lathe([(0, 0), (.022, 0), (.036, .040), (.037, .050), (.030, .050), (0, .046)], white, 40, (x, y, z)) for x, y, z in pots]
    br = mat('ion-bronze', '#8A5B3C', rough=.4, metal=.5, coat=.4); hx, hy = .455, -.462; Z += [lathe([(0, .0), (.03, .004), (.058, .030), (.066, .056), (.060, .058), (.050, .036), (0, .020)], br, 64, (hx, hy, G)), balls([((hx, hy, G + .052), .036)], 0, mat('ion-nut', '#B4503A', rough=.35, coat=.6), 'nut', 4)]
    Z += [cyl(.0045, .10, (.36, -.45, G), steel, r=.001, seg=16), balls([((.36, -.45, G + .118), .026)], 0, lamp('#FFF3D6', glow_k=.9, night_glow=6), 'globe', 4)]
    # ---------------------------------------------------------------- tower: two slipped ovals, a rail at every floor, arched crown
    N = 34; z0 = .74; fh = (2.42 - z0) / N; slab = mat('ion-slab', '#EDEBE4', rough=.36, coat=.35, ao=.45)
    def oval(cx, cy, a, b, top, floors, bay):
        f = outline(a, b, 2.25, cx, cy); S = lambda u, v: (*f(u % 1.), lerp(z0, z0 + fh * floors, v)); T.append(skin(S, 128, 1, dark, closed=True, name='core')); nu = 56; ce, cb = [], []
        for i in range(nu):
            for j in range(floors): (cb if bay and bay[0] <= (i + .5) / nu <= bay[1] else ce).append((i / nu, (i + 1) / nu, j / floors + .02 / floors, (j + 1) / floors))
        T.append(panes(off(S, .004), ce, [g3, g1], .05, pick=lambda c: int(rnd.random() < .28))); R = []
        if cb: T.append(panes(off(S, .002), cb, g2, .10))
        W = off(S, .0075); T.append(bars([([W(i / 128, j / floors) for i in range(128)], .0052, True) for j in range(floors + 1)], slab, 6, 'slabs')); O = off(S, .0056); T.append(bars([([O(i / 128, (j + .40) / floors) for i in range(128)], .0019, True) for j in range(floors)], steel, 5, 'rails'))
        T.append(bars([([off(S, .006)(i / nu, 0), off(S, .006)(i / nu, 1)], .0016) for i in range(nu)], net, 5, 'mullions'))
        if bay:                             # balconies, one column with fins either side; every second floor is shifted
            for j in range(floors):
                q = [lerp(*bay, t) for t in ((0, .46) if j % 2 else (.54, 1))]; A = [off(S, .030)(lerp(*q, i / 10), (j + .06) / floors) for i in range(11)]; B = [off(S, .0)(lerp(*q, i / 10), (j + .06) / floors) for i in range(11)]; up = Vector((0, 0, fh * .5)); w = Vector((0, 0, .004)); R.append(([a, a2] for a, a2 in ((A, B),)))
                T.append(loft([[a, b, b + w, a + w] for a, b in zip(A, B)], slab, name='balcony', sm=40)); T.append(skin(lambda u, v, A=A: A[min(10, int(round(u * 10)))] + up * v, 10, 1, mat('ion-balustrade', '#C9DADC', rough=.1, coat=.8, alpha=.55, ao=0), 'rail'))
            T.append(bars([([off(S, .018)(u, 0), off(S, .018)(u, 1)], .0060) for u in (bay[0], sum(bay) / 2, bay[1])], slab, 8, 'fins'))
        zt = z0 + fh * floors; arch = lambda x: zt + (top - zt) * math.sqrt(max(0, 1 - ((x - cx) / (a * 1.12)) ** 2)); CR = lambda u, v: (f(u % 1.)[0], f(u % 1.)[1], lerp(zt, arch(f(u % 1.)[0]), v))
        T.append(skin(CR, 128, 4, g4, closed=True, name='crown', sm=60)); T.append(bars(ulines(CR, [i / nu for i in range(nu)], 0, 1, 1, .0018, .002) + vrings(CR, [.5], 128, .0024, .002) + vrings(CR, [1], 128, .0085, .001), slab, 8, 'crown-rim')); roof = lambda u, v: (cx + (f(u % 1.)[0] - cx) * v, cy + (f(u % 1.)[1] - cy) * v, arch(cx + (f(u % 1.)[0] - cx) * v) - .012 + .035 * (1 - v * v)); T.append(skin(roof, 128, 10, slab, closed=True, name='vault', sm=60))
    oval(-.09, .475, .235, .125, 2.46, N - 3, None); oval(.05, .335, .285, .145, 2.60, N, (.665, .80))
    T.append(prism([outline(.33, .19, 2.4, .04, .36)(i / 72) for i in range(72)], .03, stone, (0, 0, .735), r=.008))
    s1, f1 = media('ion-screen', SR, .625, .765, .26, .60, 56, 24, 1.7); C.append(f1); scr = s1; scr.name = 'ion-screen'
    return [bake(Z, 'ion-plaza'), bake(P, 'ion-podium'), bake(C, 'ion-canopy'), foil, bake(T, 'ion-tower'), scr]
REVIEW = tune(dict(views=((-14, 13), (32, 24), (150, 20), (-10, 58)), res=(900, 1000), close=[(-12, 8, .42, (.46, .22, .22)), (24, 14, .40, (.74, .25, .2)), (-20, 16, .34, (.55, .4, .86)), (52, 38, .40, (.78, .52, .32))]))
