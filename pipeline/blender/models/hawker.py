"""The neighbourhood hawker centre at the foot of the flats: where everybody eats. Not a landmark, a plain good hall (refs/claude/hawker: Maxwell, Hong Lim, Kovan, Chomp Chomp, Empress Road).
What makes them recognisable:
1. Open on all sides. One big calm roof in two layers: the upper one floats over a louvred gap, so the warm air gets out and daylight falls in. Deep eaves with a gutter, painted steel trusses.
2. Two rows of small stalls back to back. Above every counter an arched light box in its own colour with one painted dish, under it a lit strip of dish pictures. No words.
3. Counters: roast ducks in a glass case, white chickens, bamboo steamers, woks, stock pots, satay over charcoal, coconuts, sugar cane, a row of plain cans, a drinks fridge.
4. Round tables with fixed round stools, red in the outer rows, yellow in the inner ones, a few loose plastic stools; big slow ceiling fans, fluorescent tubes.
5. On the tables whatever people left standing. One table in the front row is empty but for a packet of tissues: it is taken.
6. Tray return, wash trough, a drain under the eaves, potted plants, a bicycle, a covered way that starts towards the flats.
Below z = 0 there is a retaining wall with hanging plants: on a slope the hall stands on a terrace, on flat ground nobody sees it.
Everything is one Soup per object; the back half is the front half turned round (half()), with other stalls and other plates."""
from kit import *
from facade_soup import *
from facade_soup import _n, _x, _a
from orkit import pool, tune
Z = (0, 0, 1); F = .045                        # floor
P = .19; NX = 6                               # width of a stall, stalls in a row
CX = [-.76, -.38, 0., .38, .76]; CY = .46       # columns
RX, EY, SL, GY, UY = .845, .565, .38, .15, .215  # half length of the roof, eaves, slope, where the lower roof stops, eaves of the upper one
zu = lambda y: .370 + (EY - abs(y)) * SL         # underside of the lower roof
zt = lambda y: .604 + (UY - abs(y)) * SL         # and of the upper one
SHIFT = (-.07, .04)
OFF = [False]      # True while the sign of the closed stall is drawn
def lit(c, k=.50, n=.50):
    """a printed sheet with tubes behind it. By night its own light carries the colour and the sheet itself goes dark: lamp light falling on it from outside made every sign pale"""
    if OFF[0]: return mat(f'hawker-unlit-{c}', c, rough=.5, ao=0)
    m = mat(f'hawker-lit-{c}', c, rough=.40, coat=.20, coat_rough=.15, spec=.35, ao=0, glow={'#FFF4DC': '#FFE0A4'}.get(c, c), glow_k=k, night_glow=.18 if c in ('#FFF4DC', '#FBF2DF') else n)
    if not m.get('sheet'):
        n, l = m.node_tree.nodes, m.node_tree.links; I = n['Principled BSDF'].inputs; g = n.new('ShaderNodeGroup'); g.node_tree = bpy.data.node_groups['Night']; m['sheet'] = 1
        for sock, day, night in ((None, 1., .10), ('Coat Weight', .20, .0), ('Specular IOR Level', .35, .08)):
            q = n.new('ShaderNodeMapRange'); q.inputs[3].default_value = day; q.inputs[4].default_value = night; l.new(g.outputs[0], q.inputs[0])
            if sock: l.new(q.outputs[0], I[sock])
            else: h = n.new('ShaderNodeHueSaturation'); src = I['Base Color'].links[0].from_socket; l.new(q.outputs[0], h.inputs['Value']); l.new(src, h.inputs['Color']); l.new(h.outputs[0], I['Base Color'])
    return m
def enamel(c, **k): return mat(f'hawker-{c}', c, **{**dict(rough=.38, coat=.35, coat_rough=.15, ao=.5, ao_dist=.03), **k})
STEEL = '#D4502C'; ROOF = '#84BD8A'      # warmer than it looks here: at dawn, under a blue sky, a jade green turned into one more piece of sea
def mats():
    M = dict(steel=enamel(STEEL), boot=enamel('#8E3320'), roof=mat('hawker-roof', ROOF, rough=.62, metal=.14, spec=.29, ao=.4, ao_dist=.03, var=.07), rib=mat('hawker-roofrib', '#B0D8AC', rough=.70, spec=.25, ao=.35, ao_dist=.02), sheet=mat('hawker-skylight', '#E3F1EC', rough=.25, trans=.36, ior=1.48, coat=.22, ao=0, glow='#FFE3B0', glow_k=.12, night_glow=.22), soffit=mat('hawker-soffit', '#F1E8D6', rough=.6, ao=.35, ao_dist=.04), cream=enamel('#F4EBDA', rough=.5, coat=.15),
        grout=clay('#A89A84', bump=.03), plinth=clay('#D2C8B6', bump=.05), cope=clay('ivory', bump=.03), wall=mat('hawker-terrace', '#C9BCA6', rough=.85, bump=.25, bump_scale=190, ao=.5, ao_dist=.05), dark=enamel('#3B3936', rough=.55, coat=.1), inox=mat('hawker-inox', '#DADDDC', rough=.30, metal=.55, ao=0), inox2=mat('hawker-zinc', '#C3C8C9', rough=.40, metal=.40, ao=0),
        iron=enamel('#33363A', rough=.45), post=enamel('#5B6167', rough=.42), white=enamel('#F8F5EE', rough=.28, coat=.5), tile=mat('hawker-walltile', '#F3EEE2', rough=.22, coat=.6, ao=.45, ao_dist=.03, var=.06), top=mat('hawker-top', '#93D6CC', rough=.25, coat=.6, coat_rough=.06, ao=.4, ao_dist=.02), red=mat('hawker-stoolred', '#D5352A', rough=.24, coat=.7, coat_rough=.06, ao=.4, ao_dist=.015), yellow=mat('hawker-stoolyellow', '#F2B32B', rough=.24, coat=.7, coat_rough=.06, ao=.4, ao_dist=.015),
        plastic=mat('hawker-plastic', '#D92E26', rough=.36, sss=.2, ao=.4, ao_dist=.02), glas=mat('hawker-case', '#E6F2F0', rough=.03, alpha=.13, ao=0, spec=.6), wood=mat('hawker-wood', '#C08A4E', rough=.55, ao=.45, ao_dist=.02, var=.12), bamboo=mat('hawker-bamboo', '#DDB372', rough=.55, ao=.5, ao_dist=.015, var=.10), black=enamel('#26272A', rough=.5, coat=.2), tube=mat('hawker-tube', '#FFF6E4', rough=.4, ao=0, glow='#FFEFD2', glow_k=1.6, night_glow=1.0), galv=mat('hawker-galvanised', '#EEF3F6', rough=.33, metal=.44, ao=0, var=.13, spec=.55, glow='#D6E4F2', glow_k=.075, night_glow=-.065), wtile=mat('hawker-glazed', '#FBF8F0', rough=.20, coat=.6, ao=.12, ao_dist=.01, var=.04), warm=mat('hawker-warm', '#FFD9A0', rough=.4, ao=0, glow='#FFB35A', glow_k=9., night_glow=0.), counter=mat('hawker-countertube', '#FFFBF2', rough=.4, ao=0, glow='#FFF7E8', glow_k=4.5, night_glow=0.), coal=mat('hawker-coal', '#E2501E', rough=.7, ao=0, glow='#FF5A1C', glow_k=1.2, night_glow=2.2),
        vault=mat('hawker-link', '#7F9DBC', rough=.5, ao=.4, ao_dist=.04), mint=enamel('#3FA79C'), rubber=enamel('#2A2B2E', rough=.7, coat=0))
    M['floor'] = [mat(f'hawker-floor{i}', c, rough=.42, coat=.3, coat_rough=.2, ao=.35, ao_dist=.03, var=.07) for i, c in enumerate(('#E3C79B', '#D9A982', '#C98A6A', '#A9B9A0', '#B4634A'))]
    M['leaf'] = [leafy(c, var=.2) for c in ('leaf', 'leaf_dark', 'leaf_lime')]; M['bloom'] = [mat(f'hawker-bloom{i}', c, rough=.6, sss=.3, ao=.3) for i, c in enumerate(('#D8468F', '#EC7FB4'))]; M['pot'] = [enamel(c, rough=.6, coat=.1) for c in ('#B9603F', '#E9DFCB', '#3E7F93')]
    M['ware'] = [mat(f'hawker-ware{i}', c, rough=.22, coat=.5, ao=.4, ao_dist=.01) for i, c in enumerate(('#FBF8F0', '#D8402F', '#3F9E74', '#F08BA5', '#3C78B8', '#F2B441'))]
    f = lambda n, c, **k: mat(f'hawker-food-{n}', c, **{**dict(rough=.45, coat=.25, sss=.15, ao=.45, ao_dist=.008), **k})
    M.update(rice=f('rice', '#FBF7EA', coat=0), chick=f('chicken', '#F1D29A', coat=.5), duck=f('duck', '#B4541C', rough=.22, coat=.8, var=.12), char=f('charsiu', '#C42A1C', rough=.25, coat=.7, var=.12), pork=f('pork', '#D9A05C', rough=.5), noodle=f('noodle', '#F3C957'), soup=f('soup', '#E27A34', rough=.12, coat=.8), soup2=f('broth', '#E9C98A', rough=.12, coat=.8), green=f('greens', '#5DA046'), cuc=f('cucumber', '#B9D88A'), egg=f('egg', '#FDF9EF'), yolk=f('yolk', '#F5A524'), prawn=f('prawn', '#F0875A'), satay=f('satay', '#A4551F', var=.2), kopi=f('kopi', '#5A3015', rough=.1, coat=.9), teh=f('teh', '#C98447', rough=.1, coat=.9), lime=f('lime', '#C7D94B', rough=.1, coat=.9), melon=f('melon', '#E2504B'), papaya=f('papaya', '#F2923C'), coco=f('coconut', '#62A844', rough=.5, var=.12), husk=f('husk', '#EFE4C8'), cane=f('cane', '#B9B65A', var=.16), bun=f('bun', '#FFFDF7', coat=0, sss=.3), chilli=f('chilli', '#C92A1B'), bread=f('bread', '#E9B45C', rough=.5), crust=f('crust', '#9A5A22', rough=.6))
    return M

# ---------- small shapes the soup does not have
UX, UYv = (1, 0, 0), (0, 1, 0)
class Tilt:
    """a flat board anywhere: u to the right, v up the board, n towards the viewer"""
    def __init__(s, o, u, v): s.o, s.u, s.v, s.n = o, u, v, _n(_x(u, v))
    def p(s, a, b, d=0.): return _a(s.o, (a, s.u), (b, s.v), (d, s.n))
def ell(s, c, r, m, A=(UX, UYv, Z), nu=12, nv=7, z0=-1., f=None):
    """ellipsoid with half axes r along the directions A; z0 cuts it off below; f(v) = swelling along the third axis"""
    a0 = math.asin(z0); R = []
    for j in range(nv + 1):
        t = a0 + (math.pi / 2 - a0) * j / nv; k = max(math.cos(t), .0004) * (f(math.sin(t)) if f else 1); z = math.sin(t); Q = [(k * math.cos(i / nu * TAU), k * math.sin(i / nu * TAU)) for i in range(nu)]
        R.append(([_a(c, (r[0] * x, A[0]), (r[1] * y, A[1]), (r[2] * z, A[2])) for x, y in Q], [_n(_a((0, 0, 0), (x / r[0], A[0]), (y / r[1], A[1]), (z / r[2], A[2]))) for x, y in Q]))
    for (p, n), (q, k) in zip(R, R[1:]): s.strip(p, q, n, k, m, True)
def hoop(s, c, R, r, m, A=(UX, UYv, Z), n=22, k=6, a0=0., a1=TAU):
    """round bar bent to a ring (or a piece of one) in the plane A[0], A[1]"""
    full = abs(a1 - a0 - TAU) < 1e-6; W = [a0 + (a1 - a0) * i / n for i in range(n if full else n + 1)]; rows = []
    for j in range(k):
        b = j / k * TAU; o, h = math.cos(b), math.sin(b); rows.append(([_a(c, ((R + r * o) * math.cos(w), A[0]), ((R + r * o) * math.sin(w), A[1]), (r * h, A[2])) for w in W], [_a((0, 0, 0), (o * math.cos(w), A[0]), (o * math.sin(w), A[1]), (h, A[2])) for w in W]))
    for j in range(k): (p, u), (q, v) = rows[j], rows[(j + 1) % k]; s.strip(p, q, u, v, m, full)
def path(s, P, r, m, seg=6):
    for a, b in zip(P, P[1:]): s.rod(a, b, r, m, seg)
def half(s, fn):
    """fn builds something that looks towards -y; this turns it round to look towards +y"""
    i = len(s.V); fn(); s.V[i:] = [(-x, -y, z) for x, y, z in s.V[i:]]; s.N[i:] = [(-x, -y, z) for x, y, z in s.N[i:]]
def slab(s, x0, x1, y0, y1, z, m, c=.0011, dep=.0022):
    """one floor tile: face and four small bevels"""
    a = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; b = [(x0 + c, y0 + c), (x1 - c, y0 + c), (x1 - c, y1 - c), (x0 + c, y1 - c)]; s.poly([(x, y, z) for x, y in b], m, Z)
    for i, n in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): j = (i + 1) % 4; s.poly([(*a[i], z - dep), (*a[j], z - dep), (*b[j], z), (*b[i], z)], m, _n((n[0], n[1], .7)))

def chip(s, fr, u0, u1, v0, v1, m, d=.0013, c=.0007):
    """one wall tile: face and four small bevels"""
    a = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; b = [(u0 + c, v0 + c), (u1 - c, v0 + c), (u1 - c, v1 - c), (u0 + c, v1 - c)]; s.poly([fr.p(u, v, d) for u, v in b], m, fr.n)
    for i, (p, q) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): j = (i + 1) % 4; s.poly([fr.p(*a[i], d - c), fr.p(*a[j], d - c), fr.p(*b[j], d), fr.p(*b[i], d)], m, _n(_a((0, 0, 0), (p, fr.u), (q, Z), (.8, fr.n))))
def tiled(s, fr, nx, ny, pick, u0=0., u1=None, v0=0., v1=None, gap=.0005, bond=False):
    """a tiled piece of wall; pick(i, j) = which tile"""
    u1 = fr.w if u1 is None else u1; v1 = fr.h if v1 is None else v1; w, h = (u1 - u0) / nx, (v1 - v0) / ny
    for j in range(ny):
        for i in range(-1 if bond and j % 2 else 0, nx): a = u0 + (i + (.5 if bond and j % 2 else 0)) * w; p, q = max(u0, a), min(u1, a + w); chip(s, fr, p + gap, q - gap, v0 + j * h + gap, v0 + (j + 1) * h - gap, pick(i, j))

# ---------- crockery and food, all standing on a table at height z
def plate(s, c, r, m, seg=18): s.lathe([(.0001, .0002), (r * .56, .0002), (r, r * .20), (r * .96, r * .25), (r * .60, r * .09), (.0001, r * .08)], m, c, seg)
def bowl(s, c, r, m, seg=18, fill=None):
    s.lathe([(r * .46, 0), (r * .50, r * .10), (r * .84, r * .42), (r, r * .84), (r * .94, r * .86), (r * .80, r * .55)] + ([(.0001, r * .50)] if not fill else []), m, c, seg)
    if fill: s.lathe([(r * .89, r * .70), (.0001, r * .72)], fill, c, seg)
def cup(s, M, c, fill, a=0.):
    x, y, z = c; plate(s, c, .0078, M['ware'][0], 16); s.lathe([(.0022, .0010), (.0030, .0016), (.0046, .0078), (.0042, .0078), (.0040, .0066)], M['ware'][0], c, 14); s.lathe([(.0040, .0068), (.0001, .0068)], fill, c, 14); d = (math.cos(a), math.sin(a), 0); hoop(s, _a(c, (.0050, d), (.0046, Z)), .0021, .0006, M['ware'][0], (d, Z, (-d[1], d[0], 0)), 8, 5, -1.9, 1.9)
    for k in range(5): w = a + .9 + k * .95; e = (math.cos(w), math.sin(w), 0); s.obox(_a(c, (.0040, e), (.0050, Z)), (e, (-e[1], e[0], 0), Z), (.0004, .0008, .0011), M['ware'][2], .0002)
    s.beam(_a(c, (.0046, (-d[1], d[0], 0)), (.0022, Z)), _a(c, (.0095, (-d[1], d[0], .0)), (.0022, Z)), .0012, .0006, M['inox'], .0002)
def glass_(s, M, c, fill):
    s.lathe([(.0032, 0), (.0041, .0105), (.0001, .0105)], fill, c, 14); s.lathe([(.0035, 0), (.0044, .0128), (.0041, .0128)], M['glas'], c, 14); s.rod(_a(c, (.004, Z)), _a(c, (.0030, UX), (.0185, Z)), .0006, s.q.choice([M['ware'][1], M['ware'][3], M['ware'][4]]), 6)
    for k in range(3): s.box((.0024, .0022, .0020), _a(c, (.0018 * math.cos(k * 2.1), UX), (.0018 * math.sin(k * 2.1), UYv), (.0098, Z)), M['ware'][0], .0004, k)
def sticks(s, M, c, a, L=.021):
    d = (math.cos(a), math.sin(a), 0); w = (-d[1], d[0], 0)
    for e in (-1, 1): s.rod(_a(c, (e * .0011, w), (.0016 + .0072, Z), (-L * .45, d)), _a(c, (e * .0006, w), (.0094, Z), (L * .55, d)), .00055, M['wood'], 5)
def dish(s, M, kind, c, a):
    """one portion"""
    q = s.q; W = M['ware']; at_ = lambda r, t, h=0.: _a(c, (r * math.cos(a + t), UX), (r * math.sin(a + t), UYv), (h, Z)); d = (math.cos(a), math.sin(a), 0); w = (-d[1], d[0], 0)
    if kind in ('chicken', 'duck', 'char'):
        plate(s, c, .0135, W[2] if kind == 'chicken' else W[3] if kind == 'char' else W[0]); ell(s, at_(.0045, 0, .0010), (.0058, .0058, .0048), M['rice'], z0=0., nv=4); m = {'chicken': M['chick'], 'duck': M['duck'], 'char': M['char']}[kind]
        for k in range(5): s.obox(_a(c, (-.0046, d), ((k - 2) * .0030, w), (.0028, Z)), (_n(_a(w, (.8, Z))), d, _n(_a(Z, (-.8, w)))), (.0019, .0042, .0007), m, .0003)
        for k in range(3): s.rod(at_(.0070, 1.7 + k * .45, .0020), at_(.0070, 1.7 + k * .45, .0028), .0017, M['cuc'], 10)
    elif kind in ('laksa', 'noodle', 'fish'):
        bowl(s, c, .0118, {'laksa': W[4], 'noodle': W[1], 'fish': W[0]}[kind], fill={'laksa': M['soup'], 'noodle': M['soup2'], 'fish': M['soup2']}[kind]); h = .0088
        for k in range(4): hoop(s, at_(.0030, k * 1.6, h - .0002 + k * .0003), .0030 + .0006 * (k % 2), .00075, M['noodle'] if kind != 'fish' else M['rice'], (d, w, Z), 12, 5)
        if kind == 'laksa': ell(s, at_(.0060, 2.4, h - .001), (.0026, .0021, .0018), M['egg'], z0=0., nv=3); ell(s, at_(.0060, 2.4, h + .0002), (.0012, .0012, .0010), M['yolk'], z0=0., nv=3, nu=8)
        for k in range(2): hoop(s, at_(.0060, -.4 + k * .8, h + .0004), .0018, .0008, M['prawn'], (d, w, Z), 7, 5, .2, 3.9)
        for k in range(3): s.leaf(at_(.0052, 1.2 + k * 1.1, h + .0008), (math.cos(k * 2.), math.sin(k * 2.), .1), Z, .0042, .0022, M['green'])
        sticks(s, M, _a(c, (.0008, Z)), a + .7) if q.random() < .6 else s.beam(at_(.002, 2.9, h), at_(.017, 2.9, .0125), .0016, .0007, W[0], .0002)
    elif kind == 'satay':
        s.obox(_a(c, (.0008, Z)), (d, w, Z), (.0150, .0085, .0008), W[5], .0005)
        for k in range(7): o = _a(c, ((k - 3) * .0019, w), (.0026 + .0005 * (k % 2), Z)); s.rod(_a(o, (-.0145, d)), _a(o, (.0125, d)), .0004, M['bamboo'], 5); s.rod(_a(o, (-.0010, d)), _a(o, (.0110, d)), .00125, M['satay'], 7)
        b = _a(c, (-.0095, d), (.0110, w)); bowl(s, b, .0046, W[0], 12, M['chilli'])
    elif kind == 'dimsum':
        steamer(s, M, c, .0118, .0050, 3 if q.random() < .6 else 4)
    elif kind == 'kachang':
        s.lathe([(.0030, 0), (.0034, .0010), (.0012, .0022), (.0062, .0060), (.0086, .0075), (.0080, .0078)], M['glas'], c, 16); ell(s, _a(c, (.0060, Z)), (.0072, .0072, .0088), M['rice'], z0=0., nv=5)
        for k, m in enumerate((M['ware'][3], M['green'], M['yolk'])): ell(s, _a(c, (.0070, Z), (.0022, (math.cos(a + k * 2.1), math.sin(a + k * 2.1), 0))), (.0052, .0052, .0070), m, z0=0., nv=4, nu=10)
def steamer(s, M, c, r, h, buns=0, m='bun'):
    s.lathe([(r * .92, 0), (r, .0004), (r, h * .72), (r * .97, h), (r * .90, h), (r * .90, h * .45), (.0001, h * .45)] if buns else [(r * .92, 0), (r, .0004), (r, h * .72), (r * .97, h), (r * .60, h * 1.12), (.0001, h * 1.18)], M['bamboo'], c, 20); hoop(s, _a(c, (h * .5, Z)), r * 1.005, .0005, M['wood'], n=20, k=4)
    for k in range(buns): t = k / buns * TAU + .4; ell(s, _a(c, (r * .47 * math.cos(t), UX), (r * .47 * math.sin(t), UYv), (h * .5, Z)), (r * .34, r * .34, r * .33), M[m], z0=0., nv=5, f=lambda v: 1 - .25 * max(0, v) ** 3)
def tissues(s, M, x, y, z, a):
    """the smallest reservation in the world"""
    s.box((.0168, .0102, .0030), (x, y, z), M['ware'][0], .0010, a); c, q = math.cos(a), math.sin(a); s.box((.0070, .0103, .0004), (x, y, z + .0029), mat('hawker-tissue', '#7FB7DE', rough=.4, coat=.3), .0001, a); s.obox((x + c * .0052, y + q * .0052, z + .0035), ((c, q, 0), (-q, c, 0), Z), (.0018, .0034, .0005), M['ware'][0], .0002)

# ---------- tables
RT_, RS, RR, TK = .0580, .0200, .0885, 1.10       # table top, seat, seats from the middle of the table; and how much taller than life they are. Few and big: at the size of the film a table must still be a table
def stool(s, M, x, y, m):
    k = TK; s.lathe([(.0084, .0001), (.0078, .0017), (.0036, .0026)], M['post'], (x, y, F), 14); s.rod((x, y, F), (x, y, F + .024 * k), .0034, M['post'], 10, caps=False); s.lathe([(r * RS, z * k) for r, z in ((.005, .0226), (.86, .0226), (.98, .0242), (1., .0260), (1., .0304), (.96, .0326), (.84, .0334), (.70, .0330), (.52, .0325), (.005, .0322))], m, (x, y, F), 26)
def loose(s, M, x, y, a, z=None, legs=True):
    """the red plastic stool that is always one too few"""
    z = F if z is None else z; c, q = math.cos(a), math.sin(a); R = lambda u, v: (x + c * u - q * v, y + q * u + c * v); s.prism(Outline([R(-.0112, -.0112), R(.0112, -.0112), R(.0112, .0112), R(-.0112, .0112)], .004, 4), z + .0268, z + .0302, M['plastic'], .0014, floor=True); s.lathe([(.0001, .0303), (.0026, .0303)], M['boot'], (x, y, z), 10)
    for i in (-1, 1):
        for j in (-1, 1): s.beam((*R(i * .0118, j * .0118), z), (*R(i * .0088, j * .0088), z + .028), .0040, .0022, M['plastic'], .0006)
        s.beam((*R(i * .0103, -.0103), z + .0145), (*R(i * .0103, .0103), z + .0145), .0012, .0030, M['plastic'], .0004); s.beam((*R(-.0103, i * .0103), z + .0145), (*R(.0103, i * .0103), z + .0145), .0012, .0030, M['plastic'], .0004)
T_ = F + .0535 * TK
def table(s, M, x, y, m, n, a, food=()):
    q = TK; s.lathe([(.0140, .0001), (.0128, .0022), (.0052, .0034)], M['iron'], (x, y, F), 18); s.rod((x, y, F), (x, y, F + .046 * q), .0048, M['iron'], 12, caps=False); s.lathe([(.0001, .0454 * q), (RT_ - .0030, .0454 * q), (RT_ - .0003, .0466 * q)], M['iron'], (x, y, F), 40); s.lathe([(RT_ - .0003, .0458 * q), (RT_, .0470 * q), (RT_, .0518 * q), (RT_ - .0016, .0532 * q), (.0001, .0535 * q)], M['top'], (x, y, F), 40)
    for k in range(4): t = a + k * TAU / 4; d = (math.cos(t), math.sin(t), 0); s.beam((x, y, F + .028), (x + d[0] * .030, y + d[1] * .030, F + .047 * q), .0032, .0032, M['iron'], .0007)
    for k in range(n): t = a + k * TAU / n; stool(s, M, x + RR * math.cos(t), y + RR * math.sin(t), m)
    for k, what in food:      # k = which seat, what stands there; '' = middle of the table
        t = a + k * TAU / n; c = (x + .0365 * math.cos(t), y + .0365 * math.sin(t), T_); e = _a(c, (.0125, (-math.sin(t), math.cos(t), 0)), (-.012, (math.cos(t), math.sin(t), 0)))
        if what == 'tissue': tissues(s, M, x + .006, y - .010, T_, .5)
        elif what == 'holder': holder(s, M, (x, y, T_))
        elif what in ('kopi', 'teh'): cup(s, M, c, M[what], t + 1.1)
        elif what in ('limejuice', 'icedteh'): glass_(s, M, e, M['lime' if what == 'limejuice' else 'teh'])
        else:
            if what[0] == '+':
                what = what[1:]; tray(s, M, c, t); c = _a(c, (.0012, Z))
                if s.q.random() < .4:
                    along = (-math.sin(t), math.cos(t), 0)
                    cup(s, M, _a(c, (.0145, along)), M['kopi'], t)
                    c = _a(c, (-.008, along))
            dish(s, M, what, c, t)
def tray(s, M, c, a, m=None): x, y, z = c; k, q = math.cos(a), math.sin(a); R = lambda u, v: (x + k * u - q * v, y + q * u + k * v); s.parapet(Outline([R(-.0165, -.0235), R(.0165, -.0235), R(.0165, .0235), R(-.0165, .0235)], .004, 3), z, .0021, .0011, m or M['wood'], m or M['wood'], .0004, -.0010)
def holder(s, M, c):
    s.lathe([(.0048, 0), (.0054, .0115), (.0048, .0115), (.0046, .0080), (.0001, .0080)], s.q.choice([M['ware'][1], M['ware'][2]]), c, 14)
    for k in range(9): t = k * 2.4; d = (math.cos(t), math.sin(t), 0); s.rod(_a(c, (.0018, d), (.007, Z)), _a(c, (.0030 + .0011 * (k % 3), d), (.0215 + .0012 * (k % 2), Z)), .00055, M['wood'], 5)
    b = _a(c, (.0105, UX), (.003, UYv)); s.lathe([(.0036, 0), (.0040, .0040), (.0034, .0040), (.0001, .0034)], M['ware'][0], b, 12); s.lathe([(.0033, .0036), (.0001, .0036)], M['chilli'], b, 12)
FRONT = [      # the front half, seat numbers count anticlockwise. (place in the row, seats, turn, its food). One red table between two columns, one yellow one behind every column: seen from the front each of them stands free
    (0, 6, -.08, [(0, 'laksa'), (1, 'icedteh'), (3, '+chicken'), (4, 'satay'), (0, 'holder')]), (2, 6, -.08, [(0, '+duck'), (2, 'noodle'), (3, 'kopi'), (4, 'limejuice'), (5, 'satay'), (0, 'holder')]), (4, 5, 1.30, [(0, 'tissue')]), (6, 6, -.08, [(0, 'dimsum'), (1, 'dimsum'), (2, 'kopi'), (3, 'teh'), (4, 'kachang'), (0, 'holder')])]
INNER = [(-.93, 5, .20, [(1, '+noodle'), (3, 'kopi'), (4, 'dimsum'), (0, 'holder')]), (1, 6, .30, [(0, 'chicken'), (2, 'icedteh'), (3, 'char'), (0, 'holder')]), (3, 5, .30, [(2, '+laksa'), (3, 'teh')]), (5, 6, .30, [(0, 'duck'), (1, 'limejuice'), (3, 'dimsum'), (4, 'fish'), (0, 'holder')]), (6.93, 5, .10, [(0, 'kopi'), (3, 'char'), (0, 'holder')])]
OUTER, IN_ = (-.57, -.430), (-.57, -.296)     # first table of the outer and of the inner row
LOOSE = [(-.470, -.372, .25), (.284, -.370, .62), (.572, -.290, -.38), (-.190, .290, .9)]      # the plastic ones stand where somebody left them: pulled up to a gap at a table, or on their own in the aisle
def seats(turn=0):
    """where the fixed stools of the front half stand"""
    return [(x0 + .19 * i + RR * math.cos(a + turn * tw + k * TAU / n), y0 + RR * math.sin(a + turn * tw + k * TAU / n)) for (x0, y0), R, tw in ((OUTER, FRONT, 1.3), (IN_, INNER, .7)) for i, n, a, _ in R for k in range(n)]
def room():
    """nothing stands in anything else: how close the nearest neighbours come"""
    A, B = seats(0), [(-x, -y) for x, y in seats(1)]; T = [(sg * (x0 + .19 * i), sg * y0) for (x0, y0), R in ((OUTER, FRONT), (IN_, INNER)) for i, *_ in R for sg in (1, -1)]; C = [(x, sg * CY) for x in CX for sg in (1, -1)]; d = lambda P, Q: min(math.dist(p, q) for p in P for q in Q if p is not q)
    L_ = [p[:2] for p in LOOSE]; r = dict(seat_seat=d(A + B, A + B) - 2 * RS, seat_post=d(A + B, C) - RS - .014, loose_seat=d(L_, A + B), loose_table=d(L_, T) - RT_ - .015, loose_post=d(L_, C) - .031); print('ROOM', {k: round(v, 4) for k, v in r.items()}, flush=True); assert r['loose_seat'] > .038 and all(v > .0005 for v in r.values()), r
def tables(M):
    s = Soup(7); room()
    def side(turn):
        for i, n, a, food in FRONT: table(s, M, OUTER[0] + .19 * i, OUTER[1], M['red'], n, a + turn * 1.3, [(k + turn, w) for k, w in food if not (turn and w == 'tissue')])
        for i, n, a, food in INNER: table(s, M, IN_[0] + .19 * i, IN_[1], M['yellow'], n, a + turn * .7, [(k + 2 * turn, w) for k, w in food])
    side(0); half(s, lambda: side(1))
    for x, y, a in LOOSE: loose(s, M, x, y, a)
    for k in range(5): loose(s, M, -.795, -.155, .1 + .03 * k, F + k * .0052)
    return s

# ---------- pictures on the light boxes: flat shapes a hair apart, each one glowing in its own colour
def disc(s, b, u, v, r, c, d, sq=1., n=26, a0=0., a1=TAU): s.poly([b.p(u + r * math.cos(a0 + (a1 - a0) * i / n), v + r * sq * math.sin(a0 + (a1 - a0) * i / n), d) for i in range(n if abs(a1 - a0 - TAU) < 1e-6 else n + 1)], lit(c), b.n)
def oval(s, b, u, v, p, q, rot, c, d, n=16):
    """ellipse with half axes p, q, the first one turned by rot"""
    x, y = math.cos(rot), math.sin(rot); s.poly([b.p(u + p * math.cos(w) * x - q * math.sin(w) * y, v + p * math.cos(w) * y + q * math.sin(w) * x, d) for w in [i * TAU / n for i in range(n)]], lit(c), b.n)
def bow(s, b, u, v, r0, r1, a0, a1, c, d, n=8):
    """a fat bent stroke that gets thinner towards its end: prawns, handles, banana leaves"""
    A = [(a0 + (a1 - a0) * i / n, 1 - .55 * (i / n) ** 2) for i in range(n + 1)]; m = (r0 + r1) / 2; h = (r1 - r0) / 2
    for (a, k), (e, l) in zip(A, A[1:]): s.poly([b.p(u + r * math.cos(w), v + r * math.sin(w), d) for r, w in ((m - h * k, a), (m + h * k, a), (m + h * l, e), (m - h * l, e))], lit(c), b.n)
def quad(s, b, P_, c, d): s.poly([b.p(u, v, d) for u, v in P_], lit(c), b.n)
def bar_(s, b, u0, v0, u1, v1, w, c, d): L = math.hypot(u1 - u0, v1 - v0); x, y = (u1 - u0) / L, (v1 - v0) / L; quad(s, b, [(u0 - y * w, v0 + x * w), (u0 + y * w, v0 - x * w), (u1 + y * w, v1 - x * w), (u1 - y * w, v1 + x * w)], c, d)
def picture(s, b, kind, u, v, r):
    e = .000038; D = lambda x, y, k, c, l, sq=1., **o: disc(s, b, u + x * r, v + y * r, k * r, c, l * e, sq, **o); B = lambda x0, y0, x1, y1, w, c, l: bar_(s, b, u + x0 * r, v + y0 * r, u + x1 * r, v + y1 * r, w * r, c, l * e); O = lambda x, y, p, q, w, c, l, n=20: oval(s, b, u + x * r, v + y * r, p * r, q * r, w, c, l * e, n)
    if kind == 'steamer':
        D(0, 0, 1.0, '#A8692E', 1); D(0, 0, .90, '#E8BE78', 2); D(0, 0, .74, '#C98F4B', 3); D(0, 0, .69, '#F4DCA9', 4)
        for k in range(4):      # four pleated buns; three with a dot each looked back at you
            x, y = .345 * math.cos(k * 1.571 + .5), .345 * math.sin(k * 1.571 + .5); D(x, y - .02, .26, '#CDBD9F', 5); D(x, y, .245, '#FFFFFF', 6); [B(x + .04 * math.cos(w), y + .04 * math.sin(w), x + .15 * math.cos(w + .5), y + .15 * math.sin(w + .5), .014, '#CDBD9F', 7) for w in [i * TAU / 6 + k for i in range(6)]]
    elif kind == 'satay':      # four sticks on a banana leaf, peanut sauce by the handles
        O(.05, .10, 1.98, .80, 0, '#E9D3A2', 1, n=30); O(.05, .11, 1.86, .73, 0, '#FFF6DF', 2, n=30); O(-.02, .11, 1.62, .60, .03, '#3F8A45', 3, n=24); B(-1.45, .07, 1.45, .15, .012, '#6DB05E', 4); a = .10
        for k in range(4):
            y = .50 - k * .265; X = lambda q_, w_=0.: (.06 * k - .10 + q_ * math.cos(a) - w_ * math.sin(a), y - .02 + q_ * math.sin(a) + w_ * math.cos(a)); B(*X(-1.30), *X(1.02), .022, '#F6DFA6', 5 + 3 * k)
            for j in range(4): O(*X(-.28 + j * .355, .010 * (-1) ** j), .232, .122, a + .16 * (-1) ** j, '#5A2309', 6 + 3 * k, n=14)
            for j in range(4): O(*X(-.28 + j * .355, .010 * (-1) ** j + .008), .202, .092, a + .16 * (-1) ** j, '#9A4718', 7 + 3 * k, n=14); O(*X(-.36 + j * .355, .044), .060, .016, a + .2, '#DE9A55', 8 + 3 * k, n=8)
        D(-1.35, .12, .32, '#D1B882', 18, .89); D(-1.35, .15, .30, '#FFFFFF', 19, .89)
        D(-1.35, .15, .235, '#A74A16', 20, .89); O(-1.42, .21, .08, .02, .35, '#F8BD5E', 21)
    elif kind == 'chicken':      # white slices fanned over a mound of rice, cucumber along the front, chilli beside it
        O(0, -.02, 1.62, .84, 0, '#D9E3E0', 1, n=30); O(0, .0, 1.54, .78, 0, '#FFFFFF', 2, n=30); D(-.08, -.20, .84, '#DCCB9C', 3, .88, a0=0, a1=math.pi); D(-.08, -.22, .80, '#FFF3CF', 4, .88, a0=0, a1=math.pi); [O(-.66 + .29 * (k % 5), -.06 + .13 * (k % 2) + .05 * (k > 4), .045, .018, k * 1.1, '#E3D09A', 5, n=7) for k in range(8)]
        for k in range(6): w = 2.42 - k * .335; q_ = (-.08 + .50 * math.cos(w), -.02 + .47 * math.sin(w)); O(*q_, .34, .150, w - .25, '#C98C34', 6 + 3 * k, n=14); O(q_[0] + .030 * math.sin(w), q_[1] - .030 * math.cos(w), .315, .118, w - .25, '#FFE9C4', 7 + 3 * k, n=14); O(q_[0] + .05 * math.sin(w), q_[1] - .05 * math.cos(w), .20, .016, w - .25, '#EBC68E', 8 + 3 * k, n=8)
        for k in range(5): D(-.66 + .27 * k, -.36 - .05 * (k % 2), .165, '#3F9145', 25); D(-.66 + .27 * k, -.36 - .05 * (k % 2), .120, '#DDF0B6', 26)
        D(1.02, -.10, .27, '#FFFFFF', 27); D(1.02, -.10, .27, '#C8B78F', 26, 1.12); D(1.02, -.10, .20, '#D9332B', 28); O(.96, -.04, .05, .03, .4, '#FFB08A', 29, n=8)
    elif kind == 'prata':      # one folded, one torn, a bowl of curry
        O(0, 0, 1.62, .82, 0, '#D9332B', 1, n=30); O(0, .0, 1.52, .75, 0, '#FFFFFF', 2, n=30)
        for x, y, w, l in ((-.52, .20, .20, 3), (-.22, -.14, -.16, 9)):      # a round one folded twice: the straight edges are the folds, the layers show along the bow
            c_, z_ = math.cos(w), math.sin(w); T = lambda p, q: (x + p * c_ - q * z_, y + p * z_ + q * c_); fan = lambda k, c, n_: quad(s, b, [(u + a * r, v + d * r) for a, d in [T(-.52, -.30)] + [T(-.52 + 1.12 * k * math.cos(g), -.30 + .84 * k * math.sin(g)) for g in [h_ * math.pi / 2 / 9 for h_ in range(10)]]], c, (l + n_) * e)
            fan(1.04, '#A8621C', 0); fan(1., '#F3BE5E', 1); fan(.88, '#C98434', 2); fan(.85, '#F8CF7C', 3); [O(*T(-.52 + p, -.30 + q), .115, .040, w + g, '#D08C3A', 4, n=9) for p, q, g in ((.22, .16, .5), (.52, .12, -.2), (.20, .44, 1.1), (.50, .38, .7))]
        D(.96, .06, .45, '#C8B78F', 15); D(.96, .10, .43, '#FFFFFF', 16); D(.96, .10, .34, '#E0701E', 17); O(.90, .17, .13, .07, .5, '#FFC04A', 18, n=10); O(1.06, .02, .06, .03, 1.2, '#3F9145', 18, n=8)
    elif kind == 'duck':
        D(0, 0, 1.0, '#FFFFFF', 1); D(0, 0, .84, '#EFE6D2', 2); D(-.36, .10, .36, '#FFFFFF', 3); c0, c1 = '#7A2A10', '#D9772F'
        for k in range(5): x = .02 + k * .135; B(x, -.42 + .03 * k, x + .16, .38 - .04 * k, .085, c0, 4 + 2 * k); B(x + .035, -.36 + .03 * k, x + .18, .30 - .04 * k, .040, c1, 5 + 2 * k)
        for k in range(3): D(-.52 + .24 * k, -.46 - .07 * k, .15, '#4F9A45', 15); D(-.52 + .24 * k, -.46 - .07 * k, .105, '#D6EDAE', 16)
    elif kind == 'noodles':
        for k in range(7): D(-.54 + .18 * k, .12 + .16 * math.sin(k * 1.9) ** 2, .24, '#F0A92E', 1 + (k % 2)); D(-.54 + .18 * k, .12 + .16 * math.sin(k * 1.9) ** 2, .15, '#FFE08A', 3 + (k % 2))
        D(-.30, .34, .16, '#58A84B', 5); D(.26, .38, .15, '#58A84B', 5); D(.02, .36, .17, '#EE7748', 6); D(0, .08, .92, '#FFFFFF', 7, a0=math.pi, a1=TAU); D(0, .05, .86, '#C5281F', 8, a0=math.pi, a1=TAU); B(-.92, .10, .92, .10, .045, '#FFFFFF', 9); B(-.30, -.86, .30, -.86, .06, '#C5281F', 9); B(.10, .20, .72, 1.08, .030, '#3B2417', 10); B(.24, .16, .90, 1.02, .030, '#3B2417', 10)
    elif kind == 'laksa':
        D(0, 0, 1.0, '#FFFFFF', 1); D(0, 0, .90, '#1F5FA8', 2); D(0, 0, .80, '#FFFFFF', 3); D(0, 0, .74, '#EE7A2B', 4); [D(.24 * math.cos(k * 1.26), -.10 + .22 * math.sin(k * 1.26), .19, '#FFD98C', 5) for k in range(5)]; D(-.34, .26, .25, '#FFFFFF', 6, .8); D(-.34, .26, .13, '#F6A51E', 7, .9)
        for k in range(2): D(.30, .26 - .40 * k, .22, '#D94A2A', 6); D(.27, .24 - .40 * k, .13, '#FFC9A5', 7)
        D(-.10, -.40, .13, '#3F9145', 8, .6); D(.02, .46, .13, '#3F9145', 8, .6)
    elif kind == 'coconut':
        D(-.08, -.12, .82, '#2F7D3C', 1, .95); D(-.12, -.10, .72, '#6DBB4D', 2, .95); D(-.10, .52, .46, '#F6EFD8', 3, .42); D(-.10, .52, .32, '#FFFFFF', 4, .40); B(.02, .50, .30, 1.16, .05, '#D9332B', 5); B(.30, 1.14, .70, 1.24, .05, '#D9332B', 5); D(.74, -.52, .34, '#D94A8C', 6); D(.74, -.52, .13, '#FFD34F', 7)
    elif kind == 'kopi':
        D(0, -.62, 1.0, '#D8CBB2', 1, .30); D(0, -.58, .94, '#FFFFFF', 2, .28); D(.66, .02, .34, '#D8CBB2', 3); D(.66, .02, .20, '#8E4A20', 4); P_ = [(-.66, .52), (-.44, -.56), (.44, -.56), (.66, .52)]; quad(s, b, [(u + x * r, v + y * r) for x, y in P_], '#FFFFFF', 5 * e); D(0, .52, .66, '#FFFFFF', 6, .24); D(0, .52, .56, '#5A2C12', 7, .19)
        for k in range(3): D(-.30 + .30 * k, -.06, .13, '#2F8F57', 8, .8); D(-.30 + .30 * k, -.06, .05, '#D9332B', 9)
    elif kind == 'kachang':
        for x, c, a0, a1 in ((0, '#F2558B', 0, math.pi), (0, '#5DB85A', 0, 2.05), (0, '#7A4022', 0, 1.02)): D(x, -.12, .80, c, 1 + (a1 < 3) + (a1 < 2), 1.25, a0=a0, a1=a1)
        D(.0, .62, .17, '#FFE08A', 5); D(0, -.14, .96, '#FFFFFF', 6, .7, a0=math.pi, a1=TAU); D(0, -.14, .82, '#BFE3EE', 7, .7, a0=math.pi, a1=TAU); B(-.40, -.88, .40, -.88, .06, '#FFFFFF', 8)
    elif kind == 'wok':
        [D(-.45 + .3 * k, -.62, .20, '#F6A51E', 1, 1.5, n=12) for k in range(4)]; [D(-.45 + .3 * k, -.68, .11, '#FFF0A8', 2, 1.4, n=10) for k in range(4)]; [D(-.42 + .21 * k, .16 + .10 * (k % 2), .23, '#E9973A', 3 + k % 2) for k in range(5)]; [D(-.32 + .32 * k, .24, .12, c, 6) for k, c in enumerate(('#5DB85A', '#F26B4A', '#5DB85A'))]; D(0, .10, .84, '#2B2422', 7, .78, a0=math.pi, a1=TAU); B(-.90, .10, .90, .10, .05, '#6B5F58', 8); B(.84, .10, 1.42, .38, .075, '#8A5428', 8)
def mini(s, b, what, u, v, r):
    """the small pictures in the strip: one dish each, drawn so that it is still a dish from two tables away"""
    e = .000035; O = lambda x, y, p, q, w, c, l, n=12: oval(s, b, u + x * r, v + y * r, p * r, q * r, w, c, l * e, n); D = lambda x, y, k, c, l, sq=1., **o: disc(s, b, u + x * r, v + y * r, k * r, c, l * e, sq, **{'n': 12, **o}); B = lambda x0, y0, x1, y1, w, c, l: bar_(s, b, u + x0 * r, v + y0 * r, u + x1 * r, v + y1 * r, w * r, c, l * e); W = lambda x, y, r0, r1, a0, a1, c, l: bow(s, b, u + x * r, v + y * r, r0 * r, r1 * r, a0, a1, c, l * e, 6)
    dish_ = lambda c0, c1='#FFFFFF': (O(0, 0, 1.55, 1.0, 0, c0, 1, 20), O(0, .03, 1.36, .84, 0, c1, 2, 20))
    if what == 'egg':      # fried egg on noodles
        dish_('#C5281F', '#FFF6DF'); [O(-.70 + .35 * k, .02 + .12 * (-1) ** k, .40, .30, .5 * (-1) ** k, '#E08E1C', 3) for k in range(5)]; [W(-.62 + .42 * k, -.05, .13, .25, .4 + k, 4.6 + k, '#FFD25A', 4) for k in range(4)]; O(.10, .16, .66, .46, .2, '#FFFFFF', 5, 14); O(.52, .02, .30, .26, 0, '#FFFFFF', 5); D(.14, .20, .25, '#F59A14', 6)
    elif what == 'prawn':
        dish_('#2B6CB8')
        for x, y, w in ((-.52, -.02, .2), (.62, -.06, .0)): W(x, y, .20, .62, w, w + 4.1, '#E5512A', 3); [B(x + .24 * math.cos(w + q), y + .24 * math.sin(w + q), x + .56 * math.cos(w + q), y + .56 * math.sin(w + q), .035, '#FFC7A0', 4) for q in (.7, 1.4, 2.1, 2.8)]; quad(s, b, [(u + (x + p * math.cos(w + 4.1) - q * math.sin(w + 4.1)) * r, v + (y + p * math.sin(w + 4.1) + q * math.cos(w + 4.1)) * r) for p, q in ((.40, -.06), (.62, .30), (.22, .34))], '#C5281F', 5 * e)
        D(.06, .52, .16, '#4F9A45', 6, .7)
    elif what == 'fish':      # steamed, ginger and spring onion on top; no eye
        dish_('#D9CBB0'); O(-.18, 0, .92, .40, .06, '#5E7F8E', 3, 16); O(-.18, .06, .84, .27, .06, '#A9C6CC', 4, 16); quad(s, b, [(u + x * r, v + y * r) for x, y in ((.58, .04), (1.18, .46), (1.02, .04), (1.18, -.34))], '#5E7F8E', 3 * e); [B(-.62 + .26 * k, -.16, -.48 + .26 * k, .24, .045, ('#F6E3A0', '#4F9A45', '#D9332B')[k % 3], 5) for k in range(5)]; B(-.86, -.20, -.80, .22, .035, '#5E7F8E', 5)
    elif what == 'rice':
        O(0, -.10, 1.50, .82, .04, '#3F8A45', 1, 16); D(-.30, -.36, .78, '#D8C9A4', 2, 1.08, a0=0, a1=math.pi); D(-.30, -.34, .70, '#FFFFFF', 3, 1.08, a0=0, a1=math.pi); [B(.36 + .24 * k, -.40, .50 + .24 * k, .22, .10, '#8E2313', 4) for k in range(3)]; [B(.39 + .24 * k, -.32, .52 + .24 * k, .18, .045, '#E8622F', 5) for k in range(3)]; O(-.30, .36, .20, .09, .1, '#D9332B', 4)
    elif what == 'soup':
        [W(-.42 + .28 * k, .10, .14, .27, 0, math.pi, '#FFD25A', 2) for k in range(4)]; D(-.55, .24, .22, '#4F9A45', 1); D(.10, .30, .24, '#F6A51E', 1); D(.58, .24, .22, '#E5512A', 1); D(0, .14, 1.08, '#2B6CB8', 3, .98, a0=math.pi, a1=TAU); B(-1.12, .14, 1.12, .14, .075, '#FFFFFF', 4); B(-.70, -.32, .70, -.32, .045, '#FFFFFF', 4); B(-.42, -.90, .42, -.90, .08, '#1D4C86', 4)
    elif what == 'skewers':
        O(0, 0, 1.55, .98, 0, '#FFF2D2', 1, 20)
        for k in range(3): y = .46 - .44 * k; B(-1.22, y - .12, .92, y + .12, .045, '#C99A4E', 2 + k); [(O(-.34 + .37 * j, y - .02 + .042 * j, .235, .175, .4 * (-1) ** j, '#6B2C0E', 6), O(-.38 + .37 * j, y + .04 + .042 * j, .12, .06, .3, '#C8742E', 7, 8)) for j in range(4)]
    elif what == 'buns':
        D(0, -.05, 1.02, '#A8692E', 1, .92, n=18); D(0, .02, .88, '#F0CE93', 2, .88, n=18); [(D(.42 * math.cos(w), .42 * math.sin(w) - .02, .37, '#CDBD9F', 3), D(.42 * math.cos(w), .42 * math.sin(w) + .02, .34, '#FFFFFF', 4), [B(.42 * math.cos(w) + .05 * math.cos(q), .42 * math.sin(w) + .02 + .05 * math.sin(q), .42 * math.cos(w) + .20 * math.cos(q + .4), .42 * math.sin(w) + .02 + .20 * math.sin(q + .4), .022, '#CDBD9F', 5) for q in (0, 1.57, 3.14, 4.71)]) for w in (1.571, 3.665, 5.76)]
    elif what == 'prata':
        dish_('#D9CBB0'); [quad(s, b, [(u + (-1.05 + a * k) * r, v + (-.50 + d * k) * r) for a, d in [(0, 0)] + [(1.42 * math.cos(g * .262), 1.12 * math.sin(g * .262)) for g in range(7)]], c, l * e) for k, c, l in ((1.05, '#A8621C', 3), (.96, '#F3BE5E', 4), (.74, '#C98434', 5), (.68, '#F8CF7C', 6))]; D(.82, .10, .40, '#FFFFFF', 6); D(.82, .10, .40, '#C8B78F', 5, 1.12); D(.82, .10, .31, '#E0701E', 7)
    elif what.startswith('glass'):      # a drink, colour after the colon
        c = '#' + what[6:]; P_ = lambda k, h, h0=-.92: [(u + x * r, v + y * r) for x, y in ((-.50 * k - .10 * h, h), (-.42 * k, h0), (.42 * k, h0), (.50 * k + .10 * h, h))]; quad(s, b, P_(1.18, .74, -1.0), '#B9DCE2', 1 * e); quad(s, b, P_(1.0, .42), c, 2 * e); [quad(s, b, [(u + (x + p) * r, v + (y + q) * r) for p, q in ((-.17, -.06), (.02, -.19), (.17, .06), (-.02, .19))], '#FFFFFF', 3 * e) for x, y in ((-.18, .26), (.20, .34))]; B(.02, .30, .40, 1.16, .055, '#D9332B', 4)
    elif what.startswith('cup'):
        c = '#' + what[4:]; O(0, -.72, 1.15, .24, 0, '#C8B78F', 1); W(.72, .06, .20, .40, -1.6, 1.9, '#C8B78F', 1); quad(s, b, [(u + x * r, v + y * r) for x, y in ((-.78, .52), (-.50, -.66), (.50, -.66), (.78, .52))], '#FFFFFF', 2 * e); O(0, .52, .78, .27, 0, '#D9CBB0', 3); O(0, .52, .66, .20, 0, c, 4); [O(-.30 + .30 * k, -.10, .11, .15, 0, '#2F8F57', 3, 8) for k in range(3)]
    elif what == 'ice':
        [D(0, .02, .74, c, 1 + k, 1.25, a0=0, a1=q, n=10) for k, (c, q) in enumerate((('#F2558B', math.pi), ('#5DB85A', 2.05), ('#8A4B26', 1.02)))]; D(0, 0, .92, '#6FAFC4', 5, .82, a0=math.pi, a1=TAU); D(0, -.04, .74, '#CDEBF2', 6, .76, a0=math.pi, a1=TAU); B(-.40, -.86, .40, -.86, .07, '#6FAFC4', 5)
    elif what == 'coco': D(0, -.10, .92, '#2F7D3C', 1, .92, n=16); D(-.05, -.08, .80, '#6DBB4D', 2, .92, n=16); O(0, .56, .52, .22, 0, '#FFFFFF', 3); B(.08, .56, .34, 1.14, .06, '#D9332B', 4)
MENU = dict(steamer=('buns', 'prawn', 'soup', 'buns', 'fish', 'buns', 'cup:8E4A20'), duck=('rice', 'egg', 'rice', 'soup', 'rice', 'prawn', 'rice'), noodles=('egg', 'soup', 'prawn', 'egg', 'fish', 'soup', 'egg'), satay=('skewers', 'rice', 'skewers', 'prawn', 'skewers', 'glass:C9D83E', 'skewers'), laksa=('soup', 'prawn', 'soup', 'fish', 'egg', 'soup', 'prawn'), coconut=('glass:C9D83E', 'coco', 'glass:F2902E', 'glass:D9332B', 'coco', 'glass:F2C94C', 'glass:7FBF5A'),
    kopi=('cup:5A2C12', 'cup:C27A3E', 'prata', 'cup:8E4A20', 'egg', 'cup:2B1509', 'cup:C27A3E'), chicken=('rice', 'soup', 'rice', 'egg', 'fish', 'rice', 'soup'), wok=('egg', 'prawn', 'fish', 'egg', 'rice', 'prawn', 'soup'), kachang=('ice', 'glass:F2902E', 'ice', 'coco', 'ice', 'glass:D9332B', 'ice'), shut=('buns', 'soup', 'prawn', 'buns', 'fish', 'egg', 'buns'), prata=('prata', 'cup:C27A3E', 'prata', 'egg', 'rice', 'prata', 'cup:C27A3E'))
def sign(s, M, x, c, kind, rim):
    """arched light box over the counter, and the lit strip of dish pictures under it"""
    W, h, rise, th = P - .009, .0600, .0180, math.radians(9); b = Tilt((x - W / 2, -.1430, F + .1390), UX, (0, -math.sin(th), math.cos(th))); n = 14; C = [(0, 0), (W, 0)] + [(W - W * i / n, h + rise * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)]; m = lit(c)
    s.poly([b.p(u, v) for u, v in C], m, b.n); s.poly([b.p(u, v, -.013) for u, v in C][::-1], rim, tuple(-k for k in b.n)); N = len(C); ring = [(b.p(u, v), b.p(u, v, -.013)) for u, v in C]
    for i in range(N):
        j = (i + 1) % N; (a0, a1), (b0, b1) = ring[i], ring[j]
        if math.dist(a0, b0) > 1e-6: s.poly([a0, b0, b1, a1], rim, _n(_x(_a(b0, (-1, a0)), b.n)))
    e = [b.p(u, v, .0004) for u, v in C]; [s.beam(p, k, .0030, .0030, rim, .0008, b.n) for p, k in zip(e, e[1:] + e[:1]) if math.dist(p, k) > 1e-6]
    k = .0052; E_ = [(k, k), (W - k, k)] + [(W - k - (W - 2 * k) * i / n, h - k + (rise - .0012) * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)]
    for (u0, v0), (u1, v1) in zip(E_, E_[1:] + E_[:1]):
        if math.hypot(u1 - u0, v1 - v0) > 1e-6: bar_(s, b, u0, v0, u1, v1, .0007, '#FFF9EA' if c != '#FFF4DC' else '#D93A2B', .0002)
    # Keep every silhouette inside the arch, even the straw and chopsticks.
    radius = {'satay': .0335, 'chicken': .031, 'prata': .031, 'coconut': .025, 'noodles': .0265}.get(kind, .0275)
    picture(s, b, 'steamer' if kind == 'shut' else kind, W / 2, .0365, radius)
    f = Tilt((x - W / 2, -.1350, F + .1200), UX, Z); s.obox(f.p(W / 2, .0085, -.004), (UX, Z, (0, -1, 0)), (W / 2, .0096, .0036), rim, .0008); k = 7; w = W / k
    for i in range(k):
        u = w * (i + .5); s.poly([f.p(u + a, .0085 + d, 0) for a, d in ((-w * .46, -.0081), (w * .46, -.0081), (w * .46, .0081), (-w * .46, .0081))], lit('#FBF2DF', .46), f.n); mini(s, f, MENU[kind][i], u, .0085, .0068)
    if not OFF[0]: y, z = -.1130, F + .1176; s.box((W - .020, .0075, .0030), (x, y, z + .0018), M['white'], .0008); s.rod((x - W / 2 + .014, y, z), (x + W / 2 - .014, y, z), .0021, M['counter'], 8); s.rod((x - W / 2 + .010, -.018, F + .1890), (x + W / 2 - .010, -.018, F + .1890), .0022, M['counter'], 6)

# ---------- stalls
CT = F + .0575                                  # counter top
def case(s, M, x, w, h=.058, y0=-.1330, y1=-.0960):
    """glass display on the counter, warm lamp under its roof"""
    for a in (-1, 1):
        for y in (y0, y1): s.box((.0024, .0024, h), (x + a * w / 2, y, CT), M['inox'], .0005)
    s.box((w + .004, y1 - y0 + .004, .0030), (x, (y0 + y1) / 2, CT + h), M['inox'], .0008); s.box((w + .003, y1 - y0 + .003, .0026), (x, (y0 + y1) / 2, CT), M['inox'], .0008); s.rod((x - w / 2 + .006, y0 + .007, CT + h - .0030), (x + w / 2 - .006, y0 + .007, CT + h - .0030), .0018, M['warm'], 6)
    for a, b in (((x - w / 2, y0), (x + w / 2, y0)), ((x + w / 2, y0), (x + w / 2, y1)), ((x - w / 2, y1), (x - w / 2, y0))): f = frame(a, b, CT + .003, CT + h); s.poly([f.p(0, 0), f.p(f.w, 0), f.p(f.w, f.h), f.p(0, f.h)], M['glas'], f.n)
def bird(s, x, y, z, m, k=1., M=None):
    """hangs by the neck"""
    s.lathe([(.0004, -.0350 * k), (.0040 * k, -.0335 * k), (.0072 * k, -.0280 * k), (.0076 * k, -.0220 * k), (.0060 * k, -.0150 * k), (.0030 * k, -.0095 * k), (.0020 * k, -.0040 * k), (.0024 * k, -.0010 * k), (.0004, 0)], m, (x, y, z), 12, soft=80)
    for e in (-1, 1): ell(s, (x + e * .0070 * k, y - .001, z - .0205 * k), (.0018 * k, .0030 * k, .0065 * k), m, nu=8, nv=5); ell(s, (x + e * .0040 * k, y - .002, z - .0350 * k), (.0020 * k, .0020 * k, .0058 * k), m, nu=8, nv=5)
    s.rod((x, y, z - .001), (x, y, z + .005), .0005, M['inox'], 5)
def stack(s, M, x, y, z, r, n, m, kind='bowl'):
    d = r * (.30 if kind == 'bowl' else .16)
    for k in range(n - 1): s.lathe(([(r * .46, 0), (r * .50, r * .10)] if not k else []) + [(r * .84, r * .42), (r, r * .84), (r * .94, r * .86)] if kind == 'bowl' else [(r * (.56 if not k else .72), r * (.0 if not k else .08)), (r, r * .20), (r * .95, r * .25)], m, (x, y, z + k * d), 14)
    (bowl if kind == 'bowl' else plate)(s, (x, y, z + (n - 1) * d), r, m, 14)
def jar(s, M, x, y, z, m, r=.0048, h=.011): s.lathe([(r, 0), (r, h * .8), (r * .8, h * .9)], m, (x, y, z), 12); s.lathe([(r * .86, h * .88), (r * .86, h * 1.08), (.0001, h * 1.1)], s.q.choice([M['ware'][1], M['ware'][2], M['ware'][5]]), (x, y, z), 12)
def potty(s, M, x, y, z, r, h, fill=None, lid=False):
    s.lathe([(r * .96, 0), (r, .001), (r, h), (r * 1.05, h + .0006), (r * 1.05, h + .0016), (r * .95, h + .0016), (r * .95, h * .80)], M['inox'], (x, y, z), 20); [ell(s, (x + e * (r + .002), y, z + h * .72), (.0028, .0016, .0012), M['black'], nu=8, nv=4) for e in (-1, 1)]
    if lid: s.lathe([(r * 1.03, h + .0016), (r * .5, h + .0048), (.0001, h + .0055)], M['inox'], (x, y, z), 20); ell(s, (x, y, z + h + .0065), (.0022, .0022, .0018), M['black'], nu=8, nv=4)
    elif fill: s.lathe([(r * .95, h * .82), (.0001, h * .83)], fill, (x, y, z), 20); s.rod((x + r * .2, y, z + h * .8), (x + r * .9, y - r * .5, z + h + .016), .0008, M['inox'], 5)
def wok(s, M, x, y, z, r, fill):
    A = [i / 6 * 1.25 for i in range(7)]; s.lathe([(max(.0001, r * math.sin(a) / math.sin(1.25)), r * .42 * (1 - math.cos(a)) / (1 - math.cos(1.25))) for a in A] + [(r * .94, r * .40)], M['black'], (x, y, z + .006), 22, soft=60); s.lathe([(r * .55, 0), (r * .50, .007)], M['inox2'], (x, y, z), 16)
    for k in range(10): t = k / 10 * TAU; ell(s, (x + r * .44 * math.cos(t), y + r * .44 * math.sin(t), z + .0035), (.0011, .0011, .0032), M['coal'], nu=5, nv=4)
    for k in range(6): hoop(s, (x + r * .25 * math.cos(k * 2.4), y + r * .25 * math.sin(k * 2.4), z + .006 + r * .20 + .0006 * (k % 3)), r * .36, .0010, fill, n=12, k=5)
    [s.leaf((x + r * .4 * math.cos(k * 1.7), y + r * .4 * math.sin(k * 1.7), z + .0085 + r * .20), (math.cos(k * 2.6), math.sin(k * 2.6), .2), Z, .006, .003, M['green']) for k in range(5)]
    s.rod((x + r * .85, y + r * .3, z + r * .42 + .004), (x + r * 1.55, y + r * .62, z + r * .62), .0014, M['wood'], 7)
def fill_stall(s, M, kind, x):
    q = s.q; W = M['ware']; yc = -.114
    if kind in ('duck', 'chicken'):
        case(s, M, x - .022, .118); s.rod((x - .078, -.112, CT + .0520), (x + .034, -.112, CT + .0520), .0009, M['inox'], 6)
        if kind == 'duck':
            for k in range(4): bird(s, x - .070 + k * .0175, -.112, CT + .0480, M['duck'], .98, M)
            for k in range(3): s.obox((x + .003 + k * .0088, -.112, CT + .0330), (UX, UYv, Z), (.0030, .0034, .0135), M['char'], .0016); s.rod((x + .003 + k * .0088, -.112, CT + .046), (x + .003 + k * .0088, -.112, CT + .0525), .0005, M['inox'], 5)
            s.box((.022, .018, .010), (x + .020, -.117, CT + .0026), M['pork'], .0015)
            for k in range(5): s.box((.0032, .0185, .0110), (x + .0125 + k * .0038, -.117, CT + .0026), M['pork' if k % 2 else 'duck'], .0006)
        else:
            for k in range(6): bird(s, x - .070 + k * .0185, -.112, CT + .0480, M['chick'], .98, M)
        s.box((.026, .022, .0040), (x + .066, yc, CT), M['wood'], .001); [s.obox((x + .058 + k * .0036, yc, CT + .0052), (_n((1, 0, .5)), UYv, _n((-.5, 0, 1))), (.0022, .0060, .0007), M['duck' if kind == 'duck' else 'chick'], .0003) for k in range(5)]; potty(s, M, x + .062, -.060, F + .052, .015, .022, M['rice'])
    elif kind == 'steamer':
        for k, (dx, n) in enumerate(((-.070, 5), (-.040, 7), (-.009, 4), (.022, 6))): [steamer(s, M, (x + dx, yc + .001 * (i % 2), CT + i * .0075), .0138, .0075, 0) for i in range(n - 1)]; steamer(s, M, (x + dx, yc, CT + (n - 1) * .0075), .0138, .0072, 0 if n > 6 else 3)
        stack(s, M, x + .054, yc, CT, .0088, 5, W[0], 'plate'); stack(s, M, x + .076, yc, CT, .0072, 4, W[3]); potty(s, M, x - .05, -.060, F + .052, .021, .020, M['soup2']); potty(s, M, x + .02, -.060, F + .052, .021, .020, lid=True)
    elif kind == 'satay':
        s.box((.118, .026, .012), (x - .020, yc - .002, CT), M['black'], .0018); s.box((.110, .018, .0010), (x - .020, yc - .002, CT + .0116), M['coal'], .0003)
        for k in range(17): X = x - .070 + k * .0062; s.rod((X, yc - .023, CT + .0140), (X, yc + .010, CT + .0140), .0005, M['bamboo'], 5); s.rod((X, yc - .008, CT + .0142), (X, yc + .009, CT + .0142), .0017, M['satay'], 7)
        for i in range(3): [s.rod((x + .052 + j * .0032, yc - .018, CT + .0045 + i * .0030), (x + .052 + j * .0032, yc + .012, CT + .0045 + i * .0030), .0013, M['satay'], 6) for j in range(8 - i)]
        s.box((.032, .034, .0022), (x + .063, yc - .002, CT), W[5], .0008)
        for k in range(6): c = (x - .062 + k * .0215, -.1035, F + .0985 - .003 * (k % 2)); s.obox(c, (_n((1, 0, 1)), UYv, _n((-1, 0, 1))), (.0046, .0036, .0046), M['cuc'], .0012); s.rod(_a(c, (.006, Z)), _a(c, (.016, Z)), .0004, M['bamboo'], 4)
        potty(s, M, x + .05, -.060, F + .052, .017, .020, M['chilli'])
    elif kind in ('noodles', 'wok'):
        wok(s, M, x - .056, yc + .002, CT, .021, M['noodle'] if kind == 'noodles' else M['prawn']); wok(s, M, x - .004, yc + .002, CT, .021, M['noodle']); case(s, M, x + .062, .052, .040)
        for i in range(3):
            for j in range(3): ell(s, (x + .046 + i * .0155, -.124 + j * .0092, CT + .0075 + .0016 * (j == 1)), (.0070, .0046, .0050), M['noodle' if j < 2 else 'green'], nu=9, nv=5)
        [jar(s, M, x + .046 + k * .012, -.112, CT + .0430, q.choice([M['chilli'], M['kopi'], M['lime']]), .0042, .010) for k in range(4)]
    elif kind == 'laksa':
        for dx, r, h, f in ((-.066, .020, .026, 'soup'), (-.020, .020, .026, 'soup2'), (.022, .016, .020, 'soup')): potty(s, M, x + dx, yc + .003, CT, r, h, M[f])
        for k, m in enumerate((W[4], W[1], W[4], W[0])): stack(s, M, x + .050 + .021 * (k % 2), yc - .008 + .018 * (k // 2), CT, .0092, 5 + k % 3, m)
        for k in range(4): X = x - .07 + k * .022; s.rod((X, -.092, F + .112), (X, -.092, F + .094), .0005, M['inox'], 5); hoop(s, (X, -.092, F + .092), .0055, .0006, M['inox'], n=12, k=4); ell(s, (X, -.092, F + .092), (.0055, .0055, -.0075), M['bamboo'], z0=0., nu=10, nv=4)
    elif kind == 'coconut':
        L_ = [(-.074 + i * .0205, -.122 + .003 * (i % 2), 0) for i in range(4)] + [(-.064 + i * .0205, -.112, .0130) for i in range(3)] + [(-.054 + i * .0205, -.116, .0262) for i in range(2)]
        for dx, y, z in L_: nut(s, M, (x + dx, y, CT + z), .0098, q.uniform(0, 6))
        for k, m in enumerate(('ware1', 'ware4', 'ware2', 'ware5', 'ware3', 'ware0', 'ware1', 'ware4')): c = (x + .014 + k * .0092, -.1275, CT); can(s, M, c, W[int(m[4])])
        for k, f in enumerate(('lime', 'chilli', 'teh')): c = (x + .026 + k * .023, -.104, CT); s.lathe([(.0092, 0), (.0092, .021), (.0001, .021)], M[f], c, 16); s.lathe([(.0098, 0), (.0098, .0290), (.0104, .0300), (.0104, .0325), (.0001, .0335)], M['glas'], c, 16); s.box((.0035, .004, .003), (c[0], c[1] - .0105, c[2] + .003), W[1], .0006)
        fridge(s, M, x + .058, -.070, F); cane(s, M, x - .083, -.152)
        s.lathe([(.020, 0), (.024, .016), (.022, .016), (.020, .004)], M['bamboo'], (x - .046, -.158, F), 18); [nut(s, M, (x - .046 + .0110 * math.cos(k * 2.1), -.158 + .0110 * math.sin(k * 2.1), F + .008 + .010 * (k > 2)), .0098, k) for k in range(5)]
    elif kind == 'kopi':
        for k in range(3): c = (x - .066 + k * .026, yc, CT); s.lathe([(.0090, 0), (.0072, .020), (.0080, .0225), (.0066, .0230), (.0001, .0250)], M['inox'], c, 16); s.rod(_a(c, (.0075, Z), (-.006, UYv)), _a(c, (.0225, Z), (-.0175, UYv)), .0016, M['inox'], 7); hoop(s, _a(c, (.0125, Z), (.0085, UYv)), .0062, .0010, M['black'], (UYv, Z, UX), 8, 5, -1.5, 1.5)
        for i in range(5): [cup(s, M, (x + .020 + i * .0170, -.126 + j * .017, CT), M['kopi' if (i + j) % 2 else 'teh'], .6) for j in range(2)]
        for k in range(6): can(s, M, (x - .07 + k * .0125, -.034, F + .1060), W[(k * 2 + 4) % 6], 1.1)
    elif kind == 'prata':      # flat iron griddle, breads puffing on it, a pile under a cloth, balls of dough waiting in oil
        s.box((.112, .036, .012), (x - .024, yc, CT), M['inox2'], .0015); s.box((.110, .034, .0030), (x - .024, yc, CT + .012), M['black'], .001)
        for k, (dx, dy, r) in enumerate(((-.060, .003, .0125), (-.028, -.004, .0118), (.006, .003, .0125))): bread(s, M, (x + dx, yc + dy, CT + .0152), r, k * 1.3)
        s.beam((x - .012, yc - .010, CT + .0165), (x + .020, yc - .026, CT + .022), .0060, .0010, M['inox'], .0003); s.box((.030, .032, .0020), (x + .056, yc, CT), W[4], .0008); [bread(s, M, (x + .056 + .001 * (-1) ** k, yc, CT + .002 + k * .0024), .0122, k) for k in range(5)]
        for i in range(5): [ell(s, (x - .070 + i * .0135, -.062 + j * .0125, F + .0565), (.0060, .0056, .0048), M['bun'], z0=-.3, nu=10, nv=4) for j in range(2)]
        s.box((.076, .030, .0030), (x - .043, -.056, F + .0510), M['inox'], .0008); potty(s, M, x + .022, -.058, F + .052, .015, .017, M['soup']); potty(s, M, x + .058, -.058, F + .052, .015, .017, M['chilli'])
    elif kind == 'shut':      # gone home: everything washed and stacked upside down, one cloth over the edge
        for dx, r, n in ((-.066, .0150, 3), (-.030, .0165, 2), (.010, .0135, 3)):
            for k in range(n): s.lathe([(r * 1.04, 0), (r * 1.04, .0014), (r * .97, .0016), (r * .90, .0110), (.0001, .0118)], M['inox' if (k + n) % 2 else 'inox2'], (x + dx, yc + .004, CT + k * .0044), 20)
        stack(s, M, x + .046, yc + .002, CT, .0095, 4, W[1]); s.box((.020, .0140, .0014), (x + .072, -.1300, CT), W[4], .0005); s.box((.020, .0014, .0170), (x + .072, -.1374, CT - .0165), W[4], .0005); s.box((.0204, .0016, .0020), (x + .072, -.1374, CT - .0135), W[0], .0004)
    elif kind == 'kachang':
        case(s, M, x - .030, .100, .046); [ell(s, (x - .070 + k * .0170, -.121, CT + .0030), (.0072, .0060, .0062), M[m], z0=0., nv=4, nu=10) for k, m in enumerate(('melon', 'papaya', 'green', 'yolk', 'chilli', 'husk'))]; [ell(s, (x - .070 + k * .0170, -.106, CT + .0030), (.0072, .0060, .0072), M[m], z0=0., nv=4, nu=10) for k, m in enumerate(('kopi', 'melon', 'husk', 'papaya', 'lime', 'melon'))]
        s.box((.026, .024, .008), (x + .056, yc, CT), M['mint'], .002); s.box((.010, .010, .034), (x + .056, yc + .008, CT + .007), M['mint'], .002); s.box((.022, .022, .007), (x + .056, yc, CT + .036), M['mint'], .002); s.rod((x + .056, yc - .003, CT + .024), (x + .056, yc - .003, CT + .036), .0052, W[0], 12); hoop(s, (x + .070, yc, CT + .038), .0075, .0011, M['inox'], (UYv, Z, UX), 14, 5); dish(s, M, 'kachang', (x + .056, yc - .003, CT + .008), .3)
def bread(s, M, c, r, a):
    """prata: puffed, crisp and brown in patches"""
    s.lathe([(r * .92, 0), (r, .0008), (r * .92, .0019), (r * .5, .0026), (.0001, .0024)], M['bread'], c, 16, soft=70); [s.lathe([(r * k, .0002), (.0001, .0004)], M['crust'], _a(c, (r * .52 * math.cos(a + w), UX), (r * .52 * math.sin(a + w), UYv), (.0024, Z)), 8) for w, k in ((0, .24), (1.7, .16), (2.9, .22), (4.4, .18))]
def nut(s, M, c, r, a):
    """young coconut, top cut flat"""
    s.lathe([(r * .30, 0), (r * .78, r * .28), (r, r * .85), (r * .92, r * 1.25), (r * .52, r * 1.52)], M['coco'], c, 11, soft=80); s.lathe([(r * .52, r * 1.52), (r * .44, r * 1.62), (.0001, r * 1.62)], M['husk'], c, 11)
def can(s, M, c, m, k=1.): s.lathe([(.0034 * k, 0), (.0040 * k, .0007 * k), (.0040 * k, .0104 * k), (.0033 * k, .0118 * k)], m, c, 12); s.lathe([(.0033 * k, .0118 * k), (.0033 * k, .0121 * k), (.0030 * k, .0117 * k), (.0001, .0117 * k)], M['inox'], c, 12); s.lathe([(.00415 * k, .0048 * k), (.00415 * k, .0060 * k)], M['ware'][0], c, 12)
def cane(s, M, x, y):
    """a sheaf of sugar cane leaning on the counter"""
    for k in range(9):
        a, b = (x + (k % 3) * .0052, y - .006 * (k // 3) + .004, F + .001), (x - .004 + (k % 3) * .0062 + .003 * (k // 3), y + .020 - .0035 * (k // 3), F + .118 + .010 * math.sin(k * 2.2))
        for j in range(6): p, q_ = [_a(a, (t, _a(b, (-1, a)))) for t in (j / 6, (j + 1) / 6 - .012)]; s.rod(p, q_, .0021, M['cane'], 7); s.rod(q_, _a(a, ((j + 1) / 6, _a(b, (-1, a)))), .0025, M['husk'], 7)
def fridge(s, M, x, y, z):
    """tall drinks chiller with a lit glass door: rows of plain bottles in every colour"""
    w, d, h = .056, .040, .112; s.box((w, d, h), (x, y + .004, z), M['white'], .0025); f = Tilt((x - w / 2, y - d / 2 + .0035, z), UX, Z); s.poly([f.p(u, v, .0006) for u, v in ((.004, .016), (w - .004, .016), (w - .004, h - .006), (.004, h - .006))], lit('#EAF6FF', 1.0, 1.4), f.n)
    for k in range(4):
        v = .0170 + k * .0220; s.obox(f.p(w / 2, v - .0008, .0040), (UX, UYv, Z), (w / 2 - .004, .0036, .0006), M['inox'], .0002)
        for i in range(7): c = f.p(.0085 + i * .0065, v, .0042); m = M['ware'][(i // 2 + k * 2) % 6] if k % 2 else M[('lime', 'chilli', 'teh', 'yolk')[(i // 2 + k) % 4]]; s.lathe([(.0025, 0), (.0025, .0100), (.0011, .0138), (.0011, .0160), (.0001, .0160)], m, c, 9)
    [s.obox(f.p(u, h * .53, .0085), (UX, UYv, Z), (.0016, .0012, h * .42), M['ware'][4], .0004) for u in (.0028, w - .0028)]; [s.obox(f.p(w / 2, v, .0085), (UX, UYv, Z), (w / 2 - .001, .0012, .0018), M['ware'][4], .0004) for v in (.0125, h - .0045)]; s.box((.0016, .0030, .030), f.p(w - .0085, h * .45, .0100), M['inox'], .0005)
def hood(s, M, x, tools=5, w=.156):
    """steel canopy over the fire, ladles and pans on its rail"""
    y0, y1, z = -.1010, -.0150, F + .1070; s.box((w, .0030, .0085), (x, y0, z), M['inox'], .0008); s.poly([(x - w / 2, y0 + .001, z + .0084), (x + w / 2, y0 + .001, z + .0084), (x + w / 2 - .02, y0 + .040, z + .036), (x - w / 2 + .02, y0 + .040, z + .036)], M['inox'], _n((0, -.0276, .039)))
    for e in (-1, 1): s.box((.0030, y1 - y0, .0085), (x + e * (w / 2 - .0015), (y0 + y1) / 2, z), M['inox'], .0008); s.poly([(x + e * w / 2, y0 + .001, z + .0084), (x + e * w / 2, y1, z + .0084), (x + e * (w / 2 - .02), y1, z + .036), (x + e * (w / 2 - .02), y0 + .040, z + .036)], M['inox'], _n((e * .0276, 0, .02)))
    for k in range(9): s.obox((x - w / 2 + .010 + k * (w - .02) / 8, (y0 + y1) / 2, z + .0040), (UYv, _n((1, 0, .7)), _n((-.7, 0, 1))), ((y1 - y0) / 2 - .002, .0072, .0005), M['inox2'], .0002)
    y, zr = y0 - .0030, z - .0015; s.rod((x - w / 2 + .008, y, zr), (x + w / 2 - .008, y, zr), .0008, M['inox'], 6)
    for k in range(tools):
        X = x - w / 2 + .024 + k * (w - .048) / max(1, tools - 1); h = .0165 + .003 * ((k * 2) % 3); s.rod((X, y, zr), (X, y, zr - h), .00055, M['inox'], 5); hoop(s, (X, y, zr - .0002), .0014, .0004, M['inox'], (UYv, Z, UX), 7, 4); q = (X, y, zr - h - .002)
        if k % 4 == 0: s.lathe([(.0001, -.0040), (.0036, -.0030), (.0052, 0), (.0048, 0), (.0030, -.0024), (.0001, -.0032)], M['inox'], q, 12)
        elif k % 4 == 1: s.obox(_a(q, (-.0040, Z)), (UX, UYv, Z), (.0042, .0004, .0056), M['inox'], .0003)
        elif k % 4 == 2: hoop(s, _a(q, (-.0035, Z)), .0058, .0006, M['bamboo'], (UX, Z, UYv), 12, 4); [s.rod(_a(q, (-.0035, Z), (g * .0024 - .0024, UX), (-.0050, Z)), _a(q, (-.0035, Z), (g * .0024 - .0024, UX), (.0050, Z)), .0002, M['inox'], 4, caps=False) for g in range(3)]
        else: s.rod(_a(q, (-.0045, Z), (.0006, UYv)), _a(q, (-.0045, Z), (-.0014, UYv)), .0068, M['black'], 14)
def front_(s, M, kind, x, acc, soft):
    """what the counter is faced with: every tenant had it done by somebody else. All of them light, with the colour in small things: the tables are seen against it"""
    W, T = P, F + .0525; fr = frame((x - W / 2 + .005, -.1330), (x + W / 2 - .005, -.1330), F + .005, T)
    if kind == 'tiles': tiled(s, fr, 9, 3, lambda i, j: acc if j == 2 else M['wtile'])
    elif kind == 'chequer': tiled(s, fr, 14, 4, lambda i, j: soft if (i + j) % 2 else M['wtile'], gap=.0004)
    elif kind == 'bricks': tiled(s, fr, 7, 5, lambda i, j: soft if j < 4 else acc, bond=True)
    elif kind == 'steel':
        for k in range(3): w = fr.w / 3; s.bar(fr, k * w + .0010, (k + 1) * w - .0010, .001, fr.h - .001, -.001, .0016, M['galv'], .0007); s.bar(fr, k * w + .012, (k + 1) * w - .012, fr.h - .0110, fr.h - .0085, .0014, .0036, M['inox2'], .0007)
        s.bar(fr, .002, fr.w - .002, fr.h * .30, fr.h * .30 + .0040, .0012, .0022, acc, .0004)
    elif kind == 'boards':
        n = 15
        for k in range(n): w = fr.w / n; s.bar(fr, k * w + .0003, (k + 1) * w - .0003, .0045, fr.h - .0045, -.001, .0014, soft, .0008)
        for v in (0, fr.h - .0050): s.bar(fr, 0, fr.w, v, v + .0050, -.001, .0026, acc, .0008)
def goods(s, M, what, x, y, z, w):
    """one shelf, filled the way one person keeps it"""
    q = s.q; W = M['ware']; X = x - w / 2 + .010; end = x + w / 2 - .008
    while X < end:
        if what == 'bowls': stack(s, M, X, y, z, .0088, q.randint(3, 6), q.choice([W[1], W[4]]) if q.random() < .8 else W[0]); X += .0205
        elif what == 'plates': stack(s, M, X, y, z, .0086, q.randint(4, 9), q.choice([W[0], W[3], W[2]]), 'plate'); X += .0200
        elif what == 'jars': jar(s, M, X, y, z, q.choice([M['chilli'], M['lime'], M['kopi'], M['teh'], M['noodle']]), .0062, .013); X += .0158
        elif what == 'tins': r = q.uniform(.0062, .0075); h = q.uniform(.010, .015); s.lathe([(r, 0), (r, h), (r * .92, h + .0004), (.0001, h + .0004)], q.choice([W[1], W[5], W[2], M['inox']]), (X, y, z), 14); s.lathe([(r * 1.01, h * .30), (r * 1.01, h * .62)], W[0], (X, y, z), 14); X += .0172
        elif what == 'glasses':
            for k in range(2): s.lathe([(.0034, 0), (.0044, .0120), (.0040, .0120), (.0030, .0010)], M['glas'], (X, y - .006 + .011 * k, z), 10)
            X += .0098
        elif what == 'cups': [s.lathe([(.0046, 0), (.0040, .0050), (.0025, .0066), (.0001, .0068)], W[0], (X, y - .005 + .010 * k, z), 10) for k in range(2)]; X += .0112
        elif what == 'mix':
            if q.random() < .5: stack(s, M, X, y, z, q.uniform(.0070, .0088), q.randint(3, 6), q.choice(W), q.choice(['bowl', 'plate'])); X += .0215
            else: jar(s, M, X, y, z, q.choice([M['chilli'], M['lime'], M['kopi'], M['teh']]), .0062, .014); X += .0185
#        faced with, shelves (height above the floor, what stands there, from where to where), hood, back wall
SHELL = dict(steamer=('boards', [(.0980, 'plates', -.5, .5)], 0, 'band'), duck=('tiles', [(.0860, 'mix', .22, .5), (.1040, 'jars', .22, .5)], 0, 'plain'), noodles=('steel', [], 5, 'green'), satay=('bricks', [(.0800, 'tins', .08, .5)], 1, 'plain'), laksa=('chequer', [(.0900, 'bowls', -.5, .5)], 0, 'band'), coconut=('boards', [(.0830, 'glasses', -.5, .12), (.1035, 'tins', -.5, .12)], 0, 'tint'),
    kopi=('chequer', [(.0800, 'cups', -.5, .5), (.1035, None, -.5, .5)], 0, 'tint'), chicken=('tiles', [(.1000, 'bowls', .22, .5)], 0, 'band'), wok=('steel', [], 5, 'plain'), kachang=('boards', [(.0920, 'glasses', .25, .5)], 0, 'tint'), shut=('bricks', [(.0880, 'plates', -.5, .1)], 0, 'plain'), prata=('tiles', [(.0940, 'tins', -.5, .5)], 0, 'band'))
def stall(s, L, M, kind, col, x):
    W = P; T = F + .0525; acc = enamel(col, rough=.25, coat=.6) if col != '#FFF4DC' else enamel('#C98F4B', rough=.35, coat=.4); face, shelves, tools, wall = SHELL[kind]
    soft = enamel('#' + ''.join(f'{round(int(c, 16) + (255 - int(c, 16)) * .62):02X}' for c in ((col if col != '#FFF4DC' else '#D9A765')[i:i + 2] for i in (1, 3, 5))), rough=.30, coat=.5, ao=.25, ao_dist=.015); s.box((W - .006, .040, .0525), (x, -.113, F), M['grout'], .001); front_(s, M, face, x, acc, soft)
    s.box((W - .004, .048, .0050), (x, -.1130, T), M['inox'], .0014); s.box((W - .004, .006, .005), (x, -.1360, F), M['dark'], .001); s.box((W - .012, .030, .0500), (x, -.047, F), M['inox2'], .0015)
    fr = frame((x - W / 2 + .004, -.0042), (x + W / 2 - .004, -.0042), F + .050, F + .137); pale = enamel({'tint': '#F3D9C9', 'green': '#CFE6D2'}.get(wall, '#FBF8F0'), rough=.20, coat=.6, ao=.12, ao_dist=.01); tiled(s, fr, 13, 6, lambda i, j: acc if wall == 'band' and j == 2 else pale if (wall == 'tint' and (i + j) % 2) or wall == 'green' else M['wtile'], bond=wall in ('plain', 'green'))
    for z, what, a, b in shelves:
        u0, u1 = x + a * (W - .014), x + b * (W - .014); s.box((u1 - u0, .030, .0022), ((u0 + u1) / 2, -.0215, F + z), M['inox'], .0006); [s.beam((u, -.034, F + z - .0002), (u, -.008, F + z - .0090), .0016, .0016, M['inox'], .0004) for u in (u0 + .012, u1 - .012)]
        if what: goods(s, M, what, (u0 + u1) / 2, -.0225, F + z + .0022, u1 - u0)
    if tools: hood(s, M, x, tools if tools > 1 else 0)
    fill_stall(s, M, kind, x); OFF[0] = kind == 'shut'; sign(L, M, x, col, kind, M['white'] if col != '#FFF4DC' else enamel('#C98F4B')); OFF[0] = False
    if kind == 'shut':      # the roller shutter, half way down
        z0, z1, y = F + .0865, F + .1215, -.1372; n = 9; h = (z1 - z0) / n
        for k in range(n): s.rod((x - W / 2 + .006, y + .0010, z0 + (k + .5) * h), (x + W / 2 - .006, y + .0010, z0 + (k + .5) * h), h * .56, M['galv'], 8)
        s.box((W - .010, .0050, .0052), (x, y, z0 - .0050), M['inox2'], .0010); [s.box((.0160, .0030, .0022), (x + e * .035, y - .0034, z0 - .0034), M['black'], .0008) for e in (-1, 1)]; [s.box((.0060, .0072, .066), (x + e * (W / 2 - .0055), y + .0005, F + .0560), M['inox'], .0008) for e in (-1, 1)]
KINDS = [('steamer', '#FFF4DC'), ('duck', '#D7352A'), ('noodles', '#2A9A62'), ('satay', '#F07F2C'), ('laksa', '#2B7CC6'), ('coconut', '#F2809A')]      # no yellow panel: the paper behind the film is yellow, it would be a hole
BACK = [('kopi', '#FFF4DC'), ('chicken', '#A9CB3C'), ('wok', '#F07A2A'), ('kachang', '#F27FA8'), ('shut', '#D7352A'), ('prata', '#2B7CC6')]      # one of them is closed today
def stalls(M, L):
    s = Soup(17); x0 = -NX * P / 2
    for turn, K in ((0, KINDS), (1, BACK)):
        def row():
            for i, (k, c) in enumerate(K): stall(s, L, M, k, c, x0 + (i + .5) * P)
            for i in range(NX + 1):      # tiled party walls with a steel jamb
                x = x0 + i * P; s.box((.0065, .125, .198), (x, -.066, F), M['tile'], .001); s.box((.0085, .0050, .200), (x, -.1310, F), M['inox'], .001)
        if turn:
            i, j = len(L.V), len(s.V); row()
            for S_, k in ((L, i), (s, j)): S_.V[k:] = [(-x, -y, z) for x, y, z in S_.V[k:]]; S_.N[k:] = [(-x, -y, z) for x, y, z in S_.N[k:]]
        else: row()
    w = NX * P; s.box((w, .006, .198), (0, 0, F), M['wtile'], .001); s.box((w + .012, .250, .008), (0, 0, F + .196), M['cream'], .002); s.box((w + .020, .258, .004), (0, 0, F + .204), M['inox2'], .001)
    # the extract duct on top of the stalls: galvanised sections bolted together, a fan box in the middle, hung from the trusses
    z, R = F + .234, .0132; g = M['galv']; xs = w / 2 - .035; n = 8
    for e in (-1, 1):
        for i in range(n):
            a, b = e * (.036 + (xs - .036) * i / n), e * (.036 + (xs - .036) * (i + 1) / n); s.rod((a, 0, z), (b, 0, z), R, g, 24, caps=False); d = s.q.uniform(.2, 1.4); s.beam((a, -R * math.cos(d), z + R * math.sin(d)), (b, -R * math.cos(d), z + R * math.sin(d)), .0022, .0012, g, .0003, (0, -math.cos(d), math.sin(d)))
            for q in (-.0011, .0011): s.rod((b + q - .0008, 0, z), (b + q + .0008, 0, z), R + .0026, M['inox2'] if q < 0 else g, 24)
        for y, h, l in ((0, .036, .036),): s.box((.040, .046, h), (e * (w / 2 - .022), 0, F + .2085), g, .0025); [s.box((.003, .040, .0032), (e * (w / 2 - .0015), 0, F + .2125 + k * .0066), M['dark'], .0006) for k in range(5)]
        s.rod((e * (w / 2 - .046), 0, z), (e * (w / 2 - .038), 0, z), R + .0030, g, 24)
    s.box((.056, .044, .044), (0, 0, z - .022), g, .0022); [s.box((.0036, .050, .050), (e * .0285, 0, z - .025), M['inox2'], .0010) for e in (-1, 1)]; s.rod((0, -.022, z), (0, -.030, z), .0150, M['inox2'], 24); [s.obox((.0075 * math.cos(k * TAU / 6), -.0304, z + .0075 * math.sin(k * TAU / 6)), ((math.cos(k * TAU / 6), 0, math.sin(k * TAU / 6)), UYv, (-math.sin(k * TAU / 6), 0, math.cos(k * TAU / 6))), (.0055, .0005, .0014), M['dark'], .0003) for k in range(6)]; s.rod((0, 0, z + .022), (0, 0, z + .032), .0085, M['ware'][4], 18)
    for i in range(NX):
        x = x0 + (i + .5) * P
        for e in (-1, 1): s.box((.026, .026, .0100), (x, e * .058, F + .2075), g, .0016); s.rod((x, e * .057, F + .2165), (x, e * .040, F + .2290), .0072, g, 14); s.rod((x, e * .041, F + .2282), (x, e * .008, z), .0072, g, 14); s.rod((x, e * .050, F + .2215), (x, e * .0485, F + .2226), .0090, M['inox2'], 14)
    for x in (-.38, .38): hoop(s, (x + .010, 0, z), R + .0010, .0011, M['iron'], (UYv, Z, UX), 20, 5); [s.rod((x + .010, e * (R + .001), z), (x + .010, e * (R + .001), .3935), .0009, M['iron'], 6) for e in (-1, 1)]
    for x, y in ((-.022, -.018), (.022, -.018), (-.022, .018), (.022, .018)): s.rod((x, y, z + .020), (x * .15, y, .3935), .0009, M['iron'], 6)
    for e in (-1, 1):      # the two end walls are tiled to above the shoulder
        fr = frame((e * (w / 2 + .0035), e * -.123), (e * (w / 2 + .0035), e * .123), F + .004, F + .13); n = 12
        for i in range(n):
            for j in range(6): k = fr.w / n; s.bar(fr, i * k + .0006, (i + 1) * k - .0006, j * .0205 + .0006, (j + 1) * .0205 - .0006, -.001, .0013, M['mint'] if j == 5 or (j == 4 and i % 2 == 0) else M['tile'], .0004)
        s.bar(fr, 0, fr.w, .1232, .1262, -.001, .0035, M['cream'], .0008)
    # tray return at the right end, wash trough at the left end
    x, y = .668, -.108; c = [(-.050, -.020), (.050, -.020), (.050, .020), (-.050, .020)]; [s.box((.0042, .0042, .128), (x + a, y + b, F), M['inox'], .0008) for a, b in c]
    for k, z in enumerate((.016, .046, .076, .106)):
        s.box((.104, .044, .0030), (x, y, F + z), M['inox'], .0008); s.rod((x - .05, y - .0215, F + z + .008), (x + .05, y - .0215, F + z + .008), .0009, M['inox'], 5)
        for j, dx in enumerate((-.027, .025)):
            t = (x + dx, y, F + z + .003); m = M['wood'] if (k + j) % 3 else M['mint']; tray(s, M, t, math.pi / 2, m)
            if k + j != 3: stack(s, M, x + dx - .008, y - .002, t[2] + .0014, .0082, 1 + (k + 2 * j) % 3, M['ware'][(k * 2 + j) % 6]); stack(s, M, x + dx + .011, y + .002, t[2] + .0014, .0092, 1 + k % 2, M['ware'][(k + 3 * j + 1) % 6], 'plate')
            else: [tray(s, M, _a(t, (.0022 * i, Z)), math.pi / 2, m) for i in range(1, 5)]
    s.box((.110, .050, .0060), (x, y, F + .128), M['steel'], .002)
    for k in range(6): stack(s, M, x - .040 + k * .016, y, F + .134, .0072, 3 + (k * 5) % 4, M['ware'][(k * 5 + 1) % 6]) if k % 3 != 1 else None
    x, y = -.668, -.095; s.box((.120, .012, .112), (x, y + .020, F), M['tile'], .0015); fr = frame((x - .058, y + .0138), (x + .058, y + .0138), F + .060, F + .110)
    for i in range(8):
        for j in range(3): s.bar(fr, i * .0145 + .0006, (i + 1) * .0145 - .0006, j * .0160 + .0006, (j + 1) * .0160 - .0006, 0, .0014, M['mint'] if (i + j) % 2 == 0 else M['white'], .0004)
    s.box((.122, .015, .0050), (x, y + .020, F + .112), M['cream'], .0015); s.parapet(Outline(rect(.116, .036, x, y - .004), .006, 4), F + .030, .022, .003, M['inox'], M['inox2'], .001, -.004); [s.box((.012, .026, .032), (x + e * .045, y, F), M['tile'], .001) for e in (-1, 1)]
    for k in (-1, 0, 1): X = x + k * .036; path(s, [(X, y + .014, F + .070), (X, y - .004, F + .073), (X, y - .007, F + .066)], .0014, M['inox'], 7); s.box((.0075, .0022, .0018), (X, y + .009, F + .0745), M['inox'], .0005)
    s.box((.012, .010, .020), (x + .046, y + .010, F + .076), M['ware'][3], .002)
    return s

# ---------- the hall
def hall(M):
    s = Soup(5); q = s.q; X0, X1, Y0, Y1 = -.865, .865, -.640, .585; FY = -.545      # plinth; the raised floor starts at FY
    o = Outline([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], .012, 5)
    s.ring(o, [(-.42, .004, 1, 0), (.020, .004, 1, 0)], M['wall']); s.prism(o, .016, .030, M['plinth'], .004, M['plinth'], floor=True)
    stone = [mat(f'hawker-stone{i}', c, rough=.85, bump=.3, bump_scale=150, ao=.5, ao_dist=.03, var=.08) for i, c in enumerate(('#CDBFA7', '#BFB097', '#D6CAB5', '#C4AE90'))]
    for a, b in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, -.080)), ((X1, .080), (X1, Y1)), ((X0, Y1), (X0, Y0))):
        fr = frame(a, b, -.138, .012)
        for j in range(3):
            u = -.03 - .05 * (j % 2)
            while u < fr.w - .008:
                w = q.uniform(.075, .135); u0, u1 = max(.006, u), min(fr.w - .006, u + w); u += w
                if u1 - u0 > .012: s.bar(fr, u0 + .0010, u1 - .0010, j * .05 + .0010, (j + 1) * .05 - .0010, -.006, .0015 + q.uniform(0, .0016), q.choice(stone), .0016)
    s.prism(Outline([(X0 + .012, FY), (X1 - .012, FY), (X1 - .012, Y1 - .012), (X0 + .012, Y1 - .012)], .004, 3), .028, F - .0018, M['grout'], .001); s.box((X1 - X0 - .024, .010, .0170), (0, FY + .004, .0285), M['cope'], .002)
    nx, ny = 44, 28; xa, ya = X0 + .016, FY + .012; tw, td = (X1 - X0 - .032) / nx, (Y1 - .016 - ya) / ny; fl = M['floor']
    for i in range(nx):
        for j in range(ny): e = min(i, j, nx - 1 - i, ny - 1 - j); k = q.random(); slab(s, xa + i * tw + .0006, xa + (i + 1) * tw - .0006, ya + j * td + .0006, ya + (j + 1) * td - .0006, F, fl[4] if e == 0 else fl[0] if k < .60 else fl[1] if k < .82 else fl[2] if k < .94 else fl[3])
    # apron: paving joints, the drain under the drip line of the eaves, one step
    s.box((X1 - X0 - .05, .0210, .0030), (0, -.566, .0292), M['dark'], .0005)
    for i in range(150): s.box((.0040, .0215, .0032), (-.830 + i * 1.660 / 149, -.566, .0292), M['inox2'], .0008)
    for e in (-1, 1): s.box((X1 - X0 - .05, .0026, .0040), (0, -.566 + e * .0120, .0290), M['inox2'], .0008)
    for i in range(15): s.box((.0016, .055, .0004), (-.80 + i * .1143, -.608, .0299), M['grout'], .0001); s.box((.0014, .0010, .0100), (-.80 + i * .1143, -.6398, .0185), M['grout'], .0002)
    [(s.box((.24, .034, .10), (.05, -.650 - .0300 * k, .0168 - .0150 * k - .10), M['wall'], .002), s.box((.246, .036, .0036), (.05, -.651 - .0300 * k, .0164 - .0150 * k), M['cope'], .0014)) for k in range(10)]
    for e in (-1, 1): s.beam((.05 + e * .128, -.638, .0165), (.05 + e * .128, -.955, -.142), .0100, .0190, M['cope'], .0020)
    # planters along the edge; what grows there hangs over the terrace wall
    for a, b in ((-.850, -.655), (.655, .850)):
        o = Outline(rect(b - a, .036, (a + b) / 2, -.6200), .008, 4); s.parapet(o, .028, .016, .0045, M['wall'], mat('hawker-soil', '#4A3A2C', rough=.95), .0010, -.010); s.parapet(Outline(rect(b - a + .003, .039, (a + b) / 2, -.6200), .009, 4), .0425, .0052, .0068, M['cope'], mat('hawker-soil', '#4A3A2C', rough=.95), .0016, -.002); n = int((b - a) / .017)
        for k in range(n):
            x = a + .012 + (b - a - .024) * k / (n - 1); r = q.uniform(.0110, .0150); s.bush((x, -.620 + q.uniform(-.005, .005), .042 + r * .40), r, M['leaf'], 40)
            for _ in range(3 if (k // 4) % 2 == 0 else 0): d = _n((q.uniform(-1, 1), q.uniform(-1, .3), q.uniform(.1, 1))); s.leaf(_a((x, -.620, .044 + r * .5), (r * .95, d)), _n((q.uniform(-1, 1), q.uniform(-1, 1), .4)), d, .0075, .0060, q.choice(M['bloom']), 'broad')
            for _ in range(3 if noise.noise(Vector((x * 9, 3.1, 0))) > -.12 else 0): s.vine((x + q.uniform(-.009, .009), -.6385, .048), q.uniform(.018, .046), M['leaf'], r=.0072, step=.0050)
    # columns, eaves beams, knee braces, trusses
    m = M['steel']
    for x in CX:
        for e in (-1, 1):
            y = e * CY; s.prism(Outline(rect(.0165, .0165, x, y), .0042, 4), F, zu(y) - .004, m, .001); s.prism(Outline(rect(.0225, .0225, x, y), .005, 4), F, F + .026, M['boot'], .003); s.box((.028, .028, .005), (x, y, F), M['cope'], .002); s.beam((x, y, .335), (x, e * .540, zu(.540) - .006), .008, .008, m, .0015)
            s.beam((x, e * (EY - .006), zu(EY - .006) - .0065), (x, e * GY, zu(GY) - .0065), .0090, .0125, m, .0018); s.beam((x, e * (UY - .004), zt(UY - .004) - .0055), (x, 0, zt(0) - .0055), .0080, .0105, m, .0016); s.beam((x, e * GY, .398), (x, e * GY, zt(GY) - .004), .0090, .0090, m, .0016)
            for a, b, z0 in ((.46, .355, 0), (.255, .355, 0), (.255, GY, 0)): s.beam((x, e * a, .400), (x, e * b, zu(b) - .012), .0060, .0060, m, .0012)
            for b in (.355, .255): s.beam((x, e * b, .400), (x, e * b, zu(b) - .012), .0056, .0056, m, .0012)
        s.beam((x, -CY, .398), (x, CY, .398), .0090, .0110, m, .0018); s.beam((x, 0, .398), (x, 0, zt(0) - .006), .0070, .0070, m, .0014)
        for e in (-1, 1): s.beam((x, 0, .402), (x, e * GY, zu(GY) - .010), .0060, .0060, m, .0012)
    for e in (-1, 1):
        s.beam((CX[0] - .06, e * CY, zu(CY) - .020), (CX[-1] + .06, e * CY, zu(CY) - .020), .0100, .0140, m, .002); s.beam((CX[0] - .05, e * GY, .600), (CX[-1] + .05, e * GY, .600), .0080, .0090, m, .0015); s.beam((CX[0] - .05, e * GY, .532), (CX[-1] + .05, e * GY, .532), .0080, .0100, m, .0015)
        for i, x in enumerate(CX):
            for d in (-1, 1):
                if 0 <= i + d < len(CX): s.beam((x, e * CY, .345), (x + d * .046, e * CY, zu(CY) - .026), .0065, .0065, m, .0013)
        for x in (-.57, -.19, .19, .57): s.beam((x, e * GY, .532), (x, e * GY, .604), .0060, .0060, m, .0012)
        for b in (.525, .405, .305, .205): s.beam((-RX + .01, e * b, zu(b) - .0035), (RX - .01, e * b, zu(b) - .0035), .0060, .0070, M['soffit'], .0012)
        for b in (.170, .075): s.beam((-RX + .01, e * b, zt(b) - .0030), (RX - .01, e * b, zt(b) - .0030), .0055, .0060, M['soffit'], .0012)
        # louvres of the airing gap
        a = math.radians(38)
        for k in range(3): s.obox((0, e * (GY + .004), .551 + k * .0165), (UX, (0, math.cos(a), -e * math.sin(a)), (0, e * math.sin(a), math.cos(a))), (CX[-1] + .045, .0095, .0009), M['cream'], .0004)
    # gables: upright slats with air between them
    for e in (-1, 1):
        for k in range(-20, 21):
            y = k * .0225; top = (zu(y) if abs(y) > GY else .532 if abs(y) > .14 else zt(y)) - .004
            if abs(y) < CY - .012: s.box((.0040, .0085, top - .402), (e * .7685, y, .402), M['cream'], .0010)
    # down pipes
    for x in (CX[0], CX[-1]):
        for e in (-1, 1): X = x + (.017 if x < 0 else -.017); path(s, [(X, e * .558, .362), (X, e * .545, .350), (X, e * .474, .338), (X, e * .474, F)], .0040, M['cream'], 9)
    # covered way: starts under the eaves and goes on to the flats, a bay at a time, on its own strip of paving
    hw, zv, XB = .056, F + .150, 1.400; arc = [-1.1 + 2.2 * i / 16 for i in range(17)]; X = [math.sin(a) / math.sin(1.1) for a in arc]; H = [.021 * (math.cos(a) - math.cos(1.1)) / (1 - math.cos(1.1)) for a in arc]; up = [_n((0, math.sin(a), math.cos(a) + .3)) for a in arc]; dn = [tuple(-c for c in n) for n in up]; xa, xb = .800, XB
    s.strip([(xa, hw * a, zv + b) for a, b in zip(X, H)], [(xb, hw * a, zv + b) for a, b in zip(X, H)], up, up, M['vault']); s.strip([(xa, hw * a, zv + b - .0045) for a, b in zip(X, H)], [(xb, hw * a, zv + b - .0045) for a, b in zip(X, H)], dn, dn, M['soffit'])
    for k in range(1, 36): x = xa + (xb - xa) * k / 36; s.sweep([(x, hw * a, zv + b + .0004) for a, b in zip(X, H)], up, .0018, .0024, M['vault'], .0005)
    for x in (xa, xb): s.sweep([(x, hw * a, zv + b - .0022) for a, b in zip(X, H)], up, .0050, .0070, M['cream'], .0014)
    for e in (-1, 1): s.beam((xa, e * hw, zv - .001), (xb, e * hw, zv - .001), .0065, .0090, M['cream'], .002)
    PX = [.905 + .118 * k for k in range(5)]
    for x in PX:
        s.beam((x, -hw + .008, zv + .001), (x, hw - .008, zv + .001), .0050, .0060, m, .0012)
        for e in (-1, 1): s.rod((x, e * (hw - .008), .020), (x, e * (hw - .008), zv), .0042, m, 12); s.lathe([(.0085, 0), (.0078, .0030), (.0045, .0036)], M['cope'], (x, e * (hw - .008), .0315), 14)
    o = Outline([(.850, -.075), (XB + .035, -.075), (XB + .035, .075), (.850, .075)], .010, 4); s.prism(o, -.30, .0296, M['cope'], .003, M['grout']); nt = 12
    for i in range(nt): w = (XB + .030 - .869) / nt; [slab(s, .869 + i * w, .869 + (i + 1) * w - .0012, -.070 + j * .0468, -.070 + (j + 1) * .0468 - .0012, .0318, fl[1 if (i + j) % 2 else 0]) for j in range(3)]
    # pots, bicycle
    for x, y, r, m_, k in ((-.800, -.505, .020, 0, 0), (.800, -.505, .020, 0, 1), (-.735, -.510, .014, 1, 2), (.742, -.512, .015, 2, 0), (-.812, .530, .020, 0, 1), (.812, .525, .020, 1, 0), (.905, -.110, .016, 0, 2)): potted(s, M, x, y, F if y > FY and abs(x) < .85 else .002, r, M['pot'][m_], k)
    bicycle(s, M, (.380, -.602, .030), 1.12); return s
def potted(s, M, x, y, z, r, m, k):
    s.lathe([(r * .66, 0), (r * .92, r * 1.25), (r, r * 1.28), (r, r * 1.55), (r * .88, r * 1.55), (r * .84, r * 1.30), (.0001, r * 1.28)], m, (x, y, z), 20); c = (x, y, z + r * 1.4)
    if k == 0: s.fern(c, r * 3.0, M['leaf'], 15, .15, 1.2)
    elif k == 1: s.bush(_a(c, (r * 1.0, Z)), r * 1.45, M['leaf'], 110); [s.leaf(_a(c, (r * 1.0, Z), (r * 1.3, d)), d, _n((d[0], d[1], d[2] + .6)), .0085, .0070, s.q.choice(M['bloom']), 'broad') for d in [_n((s.q.uniform(-1, 1), s.q.uniform(-1, 1), s.q.uniform(-.1, 1))) for _ in range(22)]]
    else: [s.fern(_a(c, (r * h, Z)), r * w, M['leaf'], 9, .20, .9) for h, w in ((.1, 2.4), (1.0, 2.0), (1.9, 1.5))]; s.rod(c, _a(c, (r * 1.9, Z)), r * .10, M['wood'], 6)
def bicycle(s, M, c, k=1.):
    """an uncle's bicycle on its stand, basket in front, looking to the left"""
    x0, y0, z0 = c; m = M['mint']; p = lambda x, z, y=0.: (x0 + x * k, y0 + y * k, z0 + z * k); R = .0225; A = (UX, Z, UYv); rr, fr_ = p(.034, R + .001), p(-.034, R + .001)
    for w in (rr, fr_):
        hoop(s, w, R * k, .0017 * k, M['rubber'], A, 30, 7); hoop(s, w, (R - .0022) * k, .0009 * k, M['inox'], A, 30, 5); s.rod(_a(w, (-.004 * k, UYv)), _a(w, (.004 * k, UYv)), .0022 * k, M['inox'], 8); [s.rod(_a(w, (.002 * k * (-1) ** i, UYv)), _a(w, ((R - .002) * k * math.cos(i / 14 * TAU), UX), ((R - .002) * k * math.sin(i / 14 * TAU), Z)), .00026 * k, M['inox'], 4, caps=False) for i in range(14)]; hoop(s, w, (R + .0042) * k, .0011 * k, m, A, 14, 6, .35 if w == rr else .75, 2.6 if w == rr else 2.9)
    bb, st, hd, hb = p(.006, .021), p(.0145, .0470), p(-.0235, .0510), p(-.0262, .0440)
    for a, b, r in ((bb, st, .0014), (st, hd, .0014), (bb, hb, .0016), (bb, rr, .0010), (st, rr, .0009), (hd, hb, .0018), (hb, fr_, .0012)): s.rod(a, b, r * k, m, 8)
    s.rod(st, p(.0170, .0545), .0010 * k, M['inox'], 7); ell(s, p(.0180, .0560), (.0088 * k, .0045 * k, .0022 * k), M['rubber'], nu=12, nv=5); s.rod(hd, p(-.0215, .0580), .0011 * k, M['inox'], 7); path(s, [p(-.0130, .0590, -.0150), p(-.0200, .0605, -.0100), p(-.0215, .0580, 0), p(-.0200, .0605, .0100), p(-.0130, .0590, .0150)], .0010 * k, M['inox'], 7); [s.rod(p(-.0130, .0590, e * .0150), p(-.0070, .0580, e * .0158), .0017 * k, M['rubber'], 7) for e in (-1, 1)]
    hoop(s, bb, .0065 * k, .0008 * k, M['inox'], A, 18, 5); [s.rod(bb, p(.006 + e * .0085, .021 - e * .0050, e * .004), .0008 * k, M['inox'], 6) for e in (-1, 1)]; [s.box((.0070 * k, .0050 * k, .0018 * k), p(.006 + e * .0085, .0200 - e * .0050, e * .006), M['rubber'], .0005) for e in (-1, 1)]
    for e in (-1, 1): s.rod(p(.034, .0235, e * .003), p(.040, .0010, e * .009), .0008 * k, M['inox'], 6); s.rod(p(.0220, .0480, e * .004), p(.0520, .0480, e * .004), .0008 * k, M['inox'], 6); s.rod(p(.0480, .0480, e * .004), _a(rr, (e * .004 * k, UYv)), .0007 * k, M['inox'], 6)
    for z in (.0400, .0450, .0500, .0545):      # wire basket
        e = .0002 * (z * 1e3 - 38); B = [p(-.0290, z, -.0095 - e), p(-.0440 - e, z, -.0095 - e), p(-.0440 - e, z, .0095 + e), p(-.0290, z, .0095 + e)]; [s.rod(a, b, .0006 * k, M['inox'], 5) for a, b in zip(B, B[1:] + B[:1])]
    for i in range(5): u = -.0290 - i * .0036; [s.rod(p(u, .0400, e * .0096), p(u - .0004, .0545, e * .0124), .0004 * k, M['inox'], 4) for e in (-1, 1)]
    for i in range(5): v = -.0095 + i * .0047; s.rod(p(-.0442, .0400, v), p(-.0470, .0545, v * 1.25), .0004 * k, M['inox'], 4); s.rod(p(-.0290, .0400, v), p(-.0442, .0400, v), .0004 * k, M['inox'], 4)
    ell(s, p(-.0370, .0470), (.0050 * k, .0060 * k, .0062 * k), M['ware'][1], nu=10, nv=6)
SKY_ = (7, 8, 18, 19, 28, 29, 39, 40)          # the pans of the lower roof that are translucent, one pair over every bay
def turbine(s, M, x, y):
    """the round vent that turns when warm air goes through it"""
    z = zt(y) + .009; s.lathe([(.0165, -.007), (.0130, .0030), (.0110, .0065), (.0110, .0085)], M['inox'], (x, y, z), 20); c = (x, y, z + .0165); H, R = .0088, .0150; s.lathe([(.0060, -.008), (.0070, .008)], M['dark'], c, 10); s.lathe([(.0112, -.0088), (.0118, -.0074), (.0112, -.0066)], M['inox'], c, 20); s.lathe([(.0100, .0070), (.0095, .0088), (.0060, .0104), (.0001, .0110)], M['inox'], c, 20)
    for k in range(18):
        A, B, N = [], [], []
        for i in range(6): p = i / 5; h = -H + 2 * H * p; r = R * math.sqrt(max(.35, 1 - (h / (H * 1.35)) ** 2)); w = k * TAU / 18 + .55 * p; o = (math.cos(w), math.sin(w), 0); q = (-o[1], o[0], 0); A.append(_a(c, (r, o), (h * .92, Z))); B.append(_a(c, (r * .80, o), (r * .20, q), (h * .92, Z))); N.append(_n(_a((0, 0, 0), (.8, o), (.45, q), (h / H * .4, Z))))
        s.strip(A, B, N, N, M['galv'])
def roof(M):
    s = Soup(9)
    def plane(e, y0, y1, zf, n, clear=()):
        a, b = (0, e * y0, zf(y0)), (0, e * y1, zf(y1)); d = _n(_a(b, (-1, a))); L = math.dist(a, b); nn = _n((0, e * SL, 1)); c = tuple((p + q) / 2 for p, q in zip(a, b)); w = 2 * RX / n
        # Lining stops at the frosted glass. Leave the daylight openings clear.
        for i in range(n):
            if i not in clear:
                soffit = _a(c, (-RX + (i + .5) * w, UX), (.0014, nn))
                s.obox(soffit, (UX, d, nn), (w / 2, L / 2 - .001, .0014), M['soffit'], .0005)
        for i in range(n):
            x = -RX + (i + .5) * w; s.obox(_a((x, c[1], c[2]), (.0062, nn)), (UX, d, nn), (w / 2 - .0002, L / 2, .0034), M['sheet' if i in clear else 'roof'], .0010)
            if i in clear: [s.obox(_a((x, c[1], c[2]), (.0100, nn), (g * w * .25, UX)), (UX, d, nn), (.0012, L / 2, .0012), M['sheet'], .0006) for g in (-1, 0, 1)]
            s.obox(_a((x - w / 2, c[1], c[2]), (.0112, nn)), (UX, d, nn), (.0020, L / 2 + .0006, .0034), M['rib'], .0010) if i else None
        # flashings, broad enough to be seen from the air: eaves, head, verges
        for (p, k) in ((a, 1), (b, -1)): s.obox(_a(p, (k * .0105, d), (.0118, nn)), (UX, d, nn), (RX + .003, .0115, .0042), M['cream'], .0014)
        for q in (-1, 1): s.obox(_a((q * (RX - .008), c[1], c[2]), (.0122, nn)), (UX, d, nn), (.0125, L / 2, .0044), M['cream'], .0014)
    for e in (-1, 1): plane(e, EY, GY - .006, zu, 48, SKY_); plane(e, UY, .002, zt, 48)
    # ridge cap, gutters on brackets, barge boards
    top = zt(0) + .0128; s.rod((-RX - .004, 0, top - .0005), (RX + .004, 0, top - .0005), .0078, M['cream'], 16); nr = lambda e: _n((0, e * SL, 1))
    for e in (-1, 1): d = _n((0, e, -SL)); s.obox(_a((0, 0, top + .0012), (.017, d)), (UX, d, nr(e)), (RX + .004, .0170, .0026), M['cream'], .0010)
    for k in range(5): turbine(s, M, -.60 + .30 * k, -.082)
    for e in (-1, 1):
        y, z = e * (EY + .0065), zu(EY) - .0005; g = [(math.cos(a), math.sin(a)) for a in [math.pi + math.pi * i / 8 for i in range(9)]]
        for r, sg in ((.0092, 1), (.0074, -1)): s.strip([(-RX, y + r * c, z + .004 + r * q) for c, q in g], [(RX, y + r * c, z + .004 + r * q) for c, q in g], [(0, sg * c, sg * q) for c, q in g], [(0, sg * c, sg * q) for c, q in g], M['cream'])
        for k in (-1, 1): s.beam((-RX, y + k * .0083, z + .004), (RX, y + k * .0083, z + .004), .0024, .0030, M['cream'], .0008)
        for x in (-RX, RX): s.poly([(x, y + .0092 * c, z + .004 + .0092 * q) for c, q in g], M['cream'], (math.copysign(1, x), 0, 0)); s.beam((x, e * (EY + .002), zu(EY + .002) + .004), (x, e * (GY - .006), zu(GY - .006) + .004), .0080, .0230, M['cream'], .0018); s.beam((x, e * (UY + .002), zt(UY + .002) + .004), (x, 0, zt(0) + .004), .0080, .0220, M['cream'], .0018)
        s.beam((-RX, e * (UY + .0015), zt(UY) + .003), (RX, e * (UY + .0015), zt(UY) + .003), .0040, .0150, M['cream'], .0012)
    return s
def wall_fan(s, M, side):
    """The two end posts carry caged fans, angled down the row as at Chomp Chomp."""
    axis = _n((-side * .66, .62, -.40))
    across = _n(_x(Z, axis)); up = _x(axis, across)
    c = (side * .714, -.426, .294)
    pt = lambda t, r, h: _a(c, (r * math.cos(t), across), (r * math.sin(t), up), (h, axis))
    s.beam((side * .76, -.46, .292), pt(0, 0, -.014), .007, .007, M['iron'], .001)
    s.rod(pt(0, 0, -.020), pt(0, 0, .010), .009, M['post'], 16)
    for k in range(3):
        t = k * TAU / 3 + side
        along = _a((0, 0, 0), (math.cos(t), across), (math.sin(t), up))
        edge = _n(_a(_x(axis, along), (.23, axis)))
        ell(s, pt(t, .018, 0), (.015, .0075, .0007), M['mint'], (along, edge, _x(along, edge)))
    for h, r in ((-.008, .035), (.006, .035), (.009, .027), (.011, .018)):
        hoop(s, pt(0, 0, h), r, .0007, M['inox'], (across, up, axis), 28, 5)
    for i in range(16):
        t = i * TAU / 16
        path(s, [pt(t, .009, -.010), pt(t, .035, -.008), pt(t, .035, .006), pt(t, .008, .013)], .00042, M['inox'], 4)
    s.rod(pt(0, 0, .009), pt(0, 0, .014), .008, M['cream'], 16)

def lamps(M, s):
    """fluorescent tubes, ceiling fans; the light they throw at night comes from sheets no camera sees"""
    def side():
        for i, x in enumerate((-.57, -.19, .19, .57)):
            for y in (-.350, -.205): s.box((.170, .0130, .0055), (x, y, .3830), M['white'], .0015); [s.rod((x - .080, y + e * .0036, .3805), (x + .080, y + e * .0036, .3805), .0021, M['tube'], 7) for e in (-1, 1)]; [s.rod((x + e * .07, y, .388), (x + e * .07, y, zu(y) - .002), .0008, M['iron'], 5) for e in (-1, 1)]
            y, z = -.278, .327; s.rod((x, y, z), (x, y, zu(y) - .002), .0016, M['white'], 7); s.lathe([(.0001, -.0070), (.0070, -.0055), (.0095, 0), (.0075, .0060), (.0001, .0090)], M['white'], (x, y, z), 16, soft=60)
            for k in range(4): t = k * TAU / 4 + i * .55 + .3; d = (math.cos(t), math.sin(t), 0); w = _n((-d[1], d[0], .20)); s.obox((x + d[0] * .059, y + d[1] * .059, z - .001), (d, w, _x(d, w)), (.052, .0115, .0012), M['white'], .0004); s.obox((x + d[0] * .012, y + d[1] * .012, z - .001), (d, w, _x(d, w)), (.0085, .0030, .0010), M['iron'], .0003)
    side(); half(s, side)
    for end in (-1, 1): wall_fan(s, M, end)
    for x, y in ((-.668, -.09), (.668, -.09)): s.box((.10, .012, .0050), (x, y, .3700), M['white'], .0015); s.rod((x - .046, y, .3685), (x + .046, y, .3685), .0022, M['tube'], 7); [s.rod((x + e * .04, y, .375), (x + e * .04, y, zu(GY) + .05), .0008, M['iron'], 5) for e in (-1, 1)]
    for x in (.95, 1.19): s.box((.05, .010, .0040), (x, 0, F + .162), M['tube'], .001)
    return s
def inside():
    """white light in the stalls, day and night: what the thin tube under the sign would give a camera that waits longer. The closed one has none"""
    x0 = -NX * P / 2; o = pool('hawker-inside', [((turn * (x0 + (i + .5) * P), turn * (-.062 if SHELL[k][2] else -.082), F + (.1056 if SHELL[k][2] else .1290)), (.146, .064)) for turn, K in ((1, KINDS), (-1, BACK)) for i, (k, _) in enumerate(K) if k != 'shut'], '#FFF6E6', 1.)
    q = next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'MATH'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = -1.0; q.inputs[2].default_value = 2.6; return o
def skylight():
    """by day the translucent sheets lay a strip of light on the tables below"""
    w = 2 * RX / 48; o = pool('hawker-day', [((e * (-RX + (i + 1) * w), e * -.42, .378), (.070, .24)) for i in SKY_[::2] for e in (-1, 1)], '#FFF8EC', 1.); q = next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'MATH'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = -4.2; q.inputs[2].default_value = 4.2; return o
def glow(M):
    """by night the signs colour the counter and the floor before them: sheets no camera sees, one per sign, in the colour of the sign"""
    O = []; x0 = -NX * P / 2; by = {}
    for turn, K in ((1, KINDS), (-1, BACK)):
        for i, (k, c) in enumerate(K):
            if k != 'shut': by.setdefault({'#FFF4DC': '#FFDCA0'}.get(c, c), []).append(((turn * (x0 + (i + .5) * P), turn * -.176, F + .150), (.150, .034)))
    for c, S in by.items(): O.append(pool(f'hawker-glow{c}', S, c, 5.5))
    q = O[0]; me = q.data; V, Fc, I = [], [], []
    for k, o in enumerate(O):
        n = len(V); V += [tuple(v.co) for v in o.data.vertices]; Fc += [tuple(n + i for i in p.vertices) for p in o.data.polygons]; I += [k] * len(o.data.polygons)
    g = bpy.data.meshes.new('hawker-glow'); g.from_pydata(V, [], Fc); [g.materials.append(o.data.materials[0]) for o in O]; g.polygons.foreach_set('material_index', I); g.update(); o = link(bpy.data.objects.new('hawker-glow', g)); o.visible_camera = o.visible_glossy = o.visible_shadow = o.visible_transmission = False
    for k in O: bpy.data.objects.remove(k)
    return o
def build():
    M = mats(); L = Soup(29); S_ = stalls(M, L); lamps(M, L); O = [hall(M).done('hawker-hall'), roof(M).done('hawker-roof'), S_.done('hawker-stalls'), tables(M).done('hawker-tables'), L.done('hawker-lights')]
    O.append(glow(M)); O.append(inside()); O.append(skylight()); O.append(pool('hawker-pool', [((x, e * .37, .366), (.30, .20)) for x in (-.57, -.19, .19, .57) for e in (-1, 1)], '#FFDFAE', 1.05)); O.append(pool('hawker-grass', [((x, e * .60, .352), (.40, .07)) for x in (-.6, -.2, .2, .6) for e in (-1, 1)] + [((e * .88, 0, .352), (.07, .8)) for e in (-1, 1)], '#FFCF8E', 3.4))
    for o in O: o.location = (*SHIFT, 0)
    c = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); c.data.shift_y = .045; retire(c)      # only for the review: the terrace reaches far below the table and would push the hall out of the middle
    return O
LO, HI = (-.94, -.94, -.42), (1.37, .63, .72)      # the bounds review() finds; the close views are given as places in the hall
at_ = lambda x, y, z: tuple((v - a) / (b - a) for v, a, b in zip((x, y, z), LO, HI))
REVIEW = tune(dict(res=(1040, 720), samples=56, views=((-20, 11), (32, 20), (160, 16), (0, 58)), close=[(6, 3, .30, at_(-.05, -.48, .24)), (-30, 7, .18, at_(-.62, -.58, .135)), (16, 8, .155, at_(.52, -.48, .135)), (-14, 9, .155, at_(-.16, -.48, .135)), (168, 9, .27, at_(.03, .40, .22)), (-8, 13, .105, at_(.10, -.60, .10)), (40, 12, .155, at_(.22, -.62, .10)), (190, 8, .14, at_(-.42, .45, .14))]))
