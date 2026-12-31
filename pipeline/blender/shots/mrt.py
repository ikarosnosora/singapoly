"""The station. Shots 68, 70, 72, 73, 82 and 88.
Loaded through shots/station.py (models/mrt.py has the same name). Station units: the model's own, U = 3 in the world. f = film frame (30 fps), 14 per beat."""
from film import *
from fx import impact
import mrt as M, durian as D, pieces as PC, numpy as np
U, FL = 3., M.P                                                                   # scale of the station, height of the platform in station units
W = lambda x, y, z=FL: (x * U, y * U, z * U)
PLAT = ((.375, -1.36, .48), (.375, 0., .52), 29)                                     # the platform camera of 70 and 72, upright: low, the hall opens over the doors
rad = math.radians
def proj(p, cam=PLAT):
    """station point -> (x, y) on screen, 0..1 from the top left; the picture is 9 : 16 and the lens measures its height"""
    a, b, lens = Vector(cam[0]), Vector(cam[1]), cam[2]; z = (b - a).normalized(); x = z.cross(Vector((0, 0, 1))).normalized(); y = x.cross(z); d = Vector(p) - a; k = lens / 36 / d.dot(z); return .5 + d.dot(x) * k * 16 / 9, .5 - d.dot(y) * k
def sign_place(cx=.664, cy=.535, dia=.300):
    """(x, y, diameter) of the sign for a red ring at exactly this centre and diameter (parts of the picture, dia of its height) while the plate stands on the platform. Shot 71 puts the ring of the real sign there"""
    q = [.50, -.44, .39]
    def err(v):
        x, y, d = v; r = .428 * d; c = (x, y - .058 * d, FL + d / 2); u, o = proj((c[0], c[1], c[2] + r)), proj((c[0], c[1], c[2] - r)); return np.array([(u[0] + o[0]) / 2 - cx, (u[1] + o[1]) / 2 - cy, o[1] - u[1] - dia])
    for _ in range(30):
        e = err(q); J = np.array([(err([v + (1e-5 if i == j else 0) for i, v in enumerate(q)]) - e) / 1e-5 for j in range(3)]).T; q = list(np.array(q) - np.linalg.solve(J, e))
    return q
SX, SY, SD = sign_place(); LINE = -.572                                             # the sign; the yellow line, right along the platform
# ---------- timing
def K(f, *keys):
    """keys = (frame, value[, ease of the way there]): s smooth, o out, i in, l linear, h hold"""
    a = keys[0]
    if f <= a[0]: return a[1]
    for b in keys[1:]:
        if f <= b[0]:
            u = (f - a[0]) / (b[0] - a[0]); e = b[2] if len(b) > 2 else 's'; u = {'l': u, 's': u * u * (3 - 2 * u), 'o': 1 - (1 - u) ** 3, 'o2': 1 - (1 - u) ** 2, 'i': u ** 3, 'i2': u * u, 'h': float(u >= 1)}[e]; return a[1] + (b[1] - a[1]) * u
        a = b
    return a[1]
def wob(f, f0, amp, per, decay): k = f - f0; return 0. if k <= 0 else amp * math.exp(-k / decay) * math.sin(TAU * k / per)
def hopz(f, a, b, h): u = (f - a) / (b - a); return 4 * h * u * (1 - u) if 0 < u < 1 else 0.
# ---------- acting
def parts(r): return {o['piece_part']: o for o in r.children_recursive if 'piece_part' in o}
def fruit(r, x, y, heading=0., tall=1., pitch=0., lean=0., twist=0., nod=0., flick=0., bank=0., jump=0., z=FL, scale=.86, shift=0.):
    """the durian with every joint open. lean + = to its own left hand side as seen from the front (screen right at heading 0); bank tips the brass foot on its rim; jump in station units"""
    p = parts(r); body, stem, foot, piv = p['body'], p['stem'], p['base'], p['action']; r.location = W(x, y, z); r.rotation_euler = (0, 0, rad(heading)); r.scale = (scale,) * 3
    wide = D._scale(body, p['thorns'], tall); body.rotation_euler = (rad(pitch), rad(lean), rad(twist)); body.location = (shift, 0, D._seat(body, wide, tall)); rot = Euler((0, rad(bank), 0)); foot.rotation_euler = piv.rotation_euler = rot
    foot.location = (0, 0, jump * U / scale + .31 * abs(math.sin(rad(bank)))); piv.location = foot.location + rot.to_matrix() @ Vector((0, 0, D.PLINTH)); stem.location = (D.NECK.x * wide, D.NECK.y * wide, D.NECK.z * tall); stem.rotation_euler = (rad(nod), rad(flick), 0)
def body(r, x, y, heading=0., stretch=1., fore=0., lean=0., turn=0., swing=0., jump=0., tip=0., bank=0., z=FL, scale=.86):
    """shoe or bag with every joint open: fore = bends toward its nose, tip / bank = the brass foot itself tilts"""
    p = parts(r); b, act = p['base'], p['action']; r.location = W(x, y, z); r.rotation_euler = (0, 0, rad(heading)); r.scale = (scale,) * 3
    b.rotation_euler = (rad(tip), rad(bank), 0); b.location = (0, 0, jump * U / scale + .31 * max(abs(math.sin(rad(tip))), abs(math.sin(rad(bank))))); act.rotation_euler = (rad(fore + tip), rad(lean + bank), rad(turn)); wide = stretch ** -.46; act.scale = (wide, wide, stretch); PC._seat(b, act, r['piece']); swings(p, swing, lean)
def swings(p, swing, lean=0.):
    if 'bow' in p: p['bow'].rotation_euler = (-swing * .5, swing * .25, -swing * .32); p['tongue'].rotation_euler.x = swing * .034
    if 'flap' in p:
        p['flap'].rotation_euler.x = -.054 * max(0, swing)
        for s in (-1, 1): p[f'strap{s}'].data.shape_keys.key_blocks['Swing'].value = max(-.65, min(1, swing * (.92 + .08 * s) + s * lean * .01))
def hull(r, skip=('bow', 'tongue', 'stem')):
    """extreme points of a whole token in its own space: what can touch the floor when it is knocked over"""
    bpy.context.view_layer.update(); inv = r.matrix_world.inverted(); P = []
    def soft(o):
        while o and o != r:
            if o.get('piece_part') in skip: return True
            o = o.parent
    for o in r.children_recursive:
        if o.type != 'MESH' or soft(o): continue
        c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c); m = np.array(inv @ o.matrix_world); P.append(c.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    P = np.concatenate(P); i = np.arange(900) + .5; ph = np.arccos(1 - 2 * i / 900); th = math.pi * (1 + 5 ** .5) * i; dirs = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); return P[np.unique(np.argmax(P @ dirs.T, 0))]
def lay(r, H, x, y, heading, pitch=0., roll=0., lift=0., z=FL, scale=.86):
    """a token lying or tumbling as one stiff thing: its lowest point always touches the floor (+ lift)"""
    e = Euler((rad(pitch), rad(roll), rad(heading))); low = float((H @ np.array(e.to_matrix()).T)[:, 2].min()); r.rotation_euler = e; r.scale = (scale,) * 3; r.location = Vector(W(x, y, z + lift)) - Vector((0, 0, low * scale))
# ---------- the set
HY, HZ, HC, HR = .262, .985, -1.25, 1.24                                           # the hall: where its vault starts (y, z), the y of the crown, the rise
HOOPS = [(i + .5) * .21667 for i in range(-8, 8)]
def arch(u, d=0.):
    """u = 0 over the rails .. pi behind the camera; d = how far below the lining -> (y, z), direction into the hall"""
    n = Vector((-math.cos(u) / (HY - HC), -math.sin(u) / HR)).normalized(); return (HC + (HY - HC) * math.cos(u) + n.x * d, HZ + HR * math.sin(u) + n.y * d), n
class Station:
    def __init__(s, S, sign=False, train=True, cars=1, hide=()):
        s.S = S; e = s.root = S.bring('mrt', scale=U); s.o = {}
        for n in e['parts']: s.o[n] = bpy.data.objects[n]
        for n in {'platform-extras', 'bench', 'faregates', 'lightbox', *hide}: s.o[n].hide_render = True
        s.car = link(bpy.data.objects.new('car', None)); s.car.parent = e; s.rolling = [o for n, o in s.o.items() if n.startswith(('train', 'door-train'))]; s.doors = [o for n, o in s.o.items() if n.startswith('door-')]
        for o in s.rolling: o.parent = s.car; o.hide_render = not train
        S.track(s.car, *s.doors); s.nopole(); s.tidy()
        for i in range(1, cars):      # tail to tail, then nose to nose: a car mirrored about its end
            c = link(bpy.data.objects.new(f'car{i}', None)); c.parent = s.car; c.scale.x = -1 if i % 2 else 1; c.location.x = 2 * 1.178 if i == 1 else 2 * 1.178 + 2 * 1.24
            for o in s.rolling: k = o.copy(); link(k); k.parent = c; k.location.x = o['x0'] if 'x0' in o else 0.; k.hide_render = not train
        s.strips(); s.line(); s.floor(); s.hall(); tint('tile-', (.70, .76, .80), .17); tint('hall-lining', (.80, .85, .90))
        if sign: s.sign = S.bring('mrt_sign', W(SX, SY), scale=SD * U) if os.path.isfile(os.path.join(OUT, 'mrt_sign.blend')) else link(bpy.data.objects.new('sign', None)); S.track(s.sign)      # the sign is not part of this project
        for m in bpy.data.materials:      # a printed black, like the real one: the glossy one mirrors the yellow table and turns brown
            if m.name.startswith('enamel-black'): b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs; [m.node_tree.links.remove(l) for l in list(b['Roughness'].links)]; b['Coat Weight'].default_value = .06; b['Roughness'].default_value = .55; b['Specular IOR Level'].default_value = .2
    def nopole(s):
        """takes the pole out of the open doorway, so that things can be pushed through"""
        me = s.o['train'].data; bm = bmesh.new(); bm.from_mesh(me); V = [v for v in bm.verts if abs(v.co.x - .60) < .031 and abs(v.co.y - .345) < .031 and .259 < v.co.z < .80 and not any(me.materials[f.material_index].name.startswith(('car-floor', 'train-w', 'train-i', 'cabin', 'under')) for f in v.link_faces)]; print('pole', len(V)); bmesh.ops.delete(bm, geom=V, context='VERTS'); bm.to_mesh(me); bm.free()
    def strip_(s, name, test):
        me = s.o[name].data; bm = bmesh.new(); bm.from_mesh(me); F = [f for f in bm.faces if test(me.materials[f.material_index].name, f.calc_center_median())]; bmesh.ops.delete(bm, geom=F, context='FACES'); bm.to_mesh(me); bm.free()
    def tidy(s):
        """one line on the floor means one thing: the queue marks, the arrow and the guide path go, and so do the white marks on the glass doors that would cross everybody's face"""
        s.strip_('platform', lambda m, c: m.startswith(('floor-red', 'floor-green')) or m.startswith('tactile') and c.y < -.20)
        me = s.o['platform'].data; k = [next(i for i, m in enumerate(me.materials) if m.name.startswith(f'tile-{t}')) for t in (3, 1)]      # the dark row goes too
        for p in me.polygons:
            if p.material_index == k[0]: p.material_index = k[1]
        for n in ('psd', *[n for n in s.o if n.startswith('door-psd')]): s.strip_(n, lambda m, c: m.startswith(('etch', 'fascia-soft')) or n != 'psd' and m.startswith('fascia-line'))
    def put(s, *O):
        for o in O: o.parent = s.root
        return O[-1]

    def panel(s, hall=None, name=None):
        """The station's name in the clear bay to the left of the door. The longer hall
        has a second copy beyond the first prohibition box."""
        if not name: return
        try: from models import station_names
        except ImportError: return      # the enamel station names are not part of this project
        parts = []
        for x in ((.217, -1.752) if hall else (.217,)):
            blade = station_names.station(name, kind='platform', hanging=False, lod=0)
            blade.parent = s.root
            blade.location = (x, .008, .712)
            # Recess the wall cassette in the fascia. Trim blank end
            # margins to fit the narrow bay, preserving the panel layout.
            scale, trim = .074 / .134, .63
            blade.scale = (scale * trim, scale, scale)
            for ob in blade.children_recursive:
                if ob.name.startswith('MRT opal acrylic'):
                    ob.data = ob.data.copy()
                    for loop in ob.data.uv_layers.active.data:
                        loop.uv.x = .5 + (loop.uv.x - .5) * trim
                parts.append(ob)

        def switch(t):
            # Outside these frames the lens has not reached the fascia or
            # the station has cleared the frame. No light or reflections either.
            f = round(t * BEAT)
            shown = f >= 11 if hall else 9 <= f < 159
            for ob in parts:
                ob.hide_render = not shown
            station_names.light((.25 * hall(t) if hall else .14) if shown else 0.)
        s.S.live(switch)

    def line(s):
        """the yellow line, straight across the picture; same paint, same thickness as the one along the edge"""
        m = next(m for m in s.o['platform'].data.materials if m.name.startswith('tactile')); s.put(box((2.6, .034, .0012), (0, LINE, FL), m, r=.0004, seg=1, name='line'))
    def floor(s):
        """the platform goes on toward us and under the camera: no cut edge, nothing below it"""
        t = .100; M_ = s.o['platform'].data.materials; tone = [next(m for m in M_ if m.name.startswith(f'tile-{i}')) for i in range(4)]; q = random.Random(8); F = -.70; n = 21; w = 2.6
        src = [box((t - .0025, t - .0025, .010), (0, 0, 0), m, r=.0018, seg=2, name='tile') for m in tone]; I = [(src[q.choice((0, 0, 1, 1, 2))], Matrix.Translation((-w / 2 + t * (i + .5), F - t * (j + .5), FL - .010))) for i in range(26) for j in range(n)]
        s.put(M.merge(I, 'floor-near'), box((w, n * t, .024), (0, F - n * t / 2, FL - .036), next(m for m in M_ if m.name.startswith('nosing')), r=0, name='deck-near')); [M.retire(b) for b in src]
    def hall(s, half=1.75):
        """the hall over the platform: one tall vault that starts on the edge of the vault over the rails, crosses above the camera and comes down behind it. Every hoop carries one long lamp"""
        lin_ = mat('hall-lining', '#EDE7DA', rough=.42, coat=.25, ao=.4, ao_dist=.10); rib = mat('hall-rib', '#F4F0E6', rough=.36, coat=.35, ao=.3, ao_dist=.05); jn = mat('hall-joint', '#CDC5B4', rough=.6, ao=0); V = np.linspace(0, math.pi, 81); O = []
        O.append(loft([[(x, *arch(u)[0]) for u in V] for x in (-half, half)], lin_, closed=False, name='hall'))
        for u in np.linspace(0, math.pi, 23)[1:-1]: y, z = arch(u, .0004)[0]; O.append(tube([(-half, y, z), (half, y, z)], .0022, jn, seg=6, smooth_path=False, name='hall-joint'))
        O.append(box((2 * half, .044, .056), (0, HY - .006, HZ - .050), rib, r=.010, seg=4, name='hall-sill')); s.hoops = []; src = s.sw[0]
        for k, x in enumerate(HOOPS):
            bar = lambda w, d0, d1, m, name, V=V: loft([[(x + dx, *arch(u, d)[0]) for dx, d in ((-w, d0), (w, d0), (w, d1), (-w, d1))] for u in V], m, name=name)
            O.append(rounded(bar(.027, -.004, .015, rib, 'hall-rib'), .005, 3, 50)); m = src.copy(); m.name = f'hoop-{k}'; O.append(rounded(bar(.0085, .010, .0205, m, 'hall-lamp', V[2:-2]), .003, 2, 50)); s.hoops.append(m)
        s.put(*O); s.shell = O
    def strips(s):
        """every light strip on the vault gets its own switch"""
        me = s.o['tunnel'].data; i = next(k for k, m in enumerate(me.materials) if m.name.startswith('lamp-#FFF4DE')); XS = np.linspace(-1.083, 1.083, 6); s.sw = []; g = {k: [] for k in range(6)}
        for k in range(6): m = me.materials[i].copy(); m.name = f'strip-{k}'; me.materials.append(m); s.sw.append(m)
        n = len(me.materials) - 6
        for p in me.polygons:
            if p.material_index == i: k = int(np.argmin(abs(XS - p.center.x))); p.material_index = n + k; g[k].append(p.center.copy())
        s.at = [sum(v, Vector()) / len(v) for v in g.values()]
    def fixed(s, name, k):
        """constant glow for every material whose name starts with that"""
        for m in bpy.data.materials:
            if m.name.startswith(name) and m.use_nodes: glow(m, k)
    def switch(s, fn, strength=9., frames=(-6, 90)):
        """fn(strip 0..5 from the left, f) -> 0..1, written as keys because film.py only bakes objects. The hoops lie between the strips, so they come as fractions"""
        for x, m in [*zip(range(6), s.sw), *zip([idx(x) for x in HOOPS], s.hoops)]:
            i = glow(m, 0.)
            for f in range(*frames): i.default_value = strength * fn(x, f); i.keyframe_insert('default_value', frame=f + 100)
    def open(s, k): M.open_doors(k, [o for o in s.doors if '-2' in o.name])
    def wings(s):
        """the wide pictures: the screens and the rails go on to both sides"""
        for n, o in list(s.o.items()):
            if o.hide_render or n.startswith(('train', 'door-train')): continue
            for dx in ((-2.085, 2.085) if 'psd' in n else (-2.6, 2.6)):
                k = o.copy(); link(k); k.parent = s.root; k.location.x = (o['x0'] if 'x0' in o else o.location.x) + dx
    def drop(s, h=0., tilt=0., roll=0.):
        """the sign: h above its place, roll in its own plane, tilt toward the camera; it always stands on its lowest point"""
        r = s.sign; R = SD / 2; r.rotation_euler = (rad(tilt), rad(roll), 0); r.location = W(SX + R * math.sin(rad(roll)) * 0, SY, FL + h)
def card(k=.9, color=(.075, .095, .135)):
    """a dark photographer's card behind the camera, seen only by reflections: without it the red and black of the train mirror the yellow table and turn orange and olive"""
    m = bpy.data.materials.new('card'); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = k; o = n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], o.inputs[0])
    c = mesh('card', [W(-5, -2.3, -1), W(5, -2.3, -1), W(5, -2.3, 2.2), W(-5, -2.3, 2.2)], [(0, 1, 2, 3)], m, 0); c.visible_camera = c.visible_diffuse = c.visible_shadow = c.visible_transmission = False; return c
def dim(names, k):
    """the same paint, k times as bright"""
    for m in bpy.data.materials:
        if m.name in names:
            t = m.node_tree; c = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']; v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs['Scale'].default_value = k; src = c.links[0].from_socket if c.links else None
            if src: t.links.new(src, v.inputs[0])
            else: v.inputs[0].default_value = c.default_value[:3]
            t.links.new(v.outputs[0], c)
def tint(name, rgb, rough=None):
    """the same paint through a coloured glass; rough = a new polish"""
    for m in bpy.data.materials:
        if m.name.startswith(name) and m.use_nodes:
            t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED').inputs; c = b['Base Color']; v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; v.inputs[1].default_value = rgb
            if c.links: t.links.new(c.links[0].from_socket, v.inputs[0])
            else: v.inputs[0].default_value = c.default_value[:3]
            t.links.new(v.outputs[0], c)
            if rough is not None: [t.links.remove(l) for l in list(b['Roughness'].links)]; b['Roughness'].default_value = rough
def glow(m, k):
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); i = b.inputs['Emission Strength']
    for l in list(i.links): m.node_tree.links.remove(l)
    i.default_value = k; return i


def platform_finish():
    """Finish the loaded station and its extensions together. Material slots
    are shared by the halves of the carriage and the full length of the floor."""
    for material in bpy.data.materials:
        name = material.name
        if not material.use_nodes or not name.startswith(('tile-', 'satin-steel', 'psd-glass', 'train-glass')):
            continue
        tree = material.node_tree
        add, wire = tree.nodes.new, tree.links.new
        if name.startswith(('psd-glass', 'train-glass')):
            # Thin panes. Keep both faces transparent to the door light.
            for node in tree.nodes:
                if node.type == 'MATH' and node.operation == 'MULTIPLY_ADD':
                    node.inputs[2].default_value = .041 if name.startswith('psd') else .032
                if node.bl_idname in ('ShaderNodeBsdfAnisotropic','ShaderNodeBsdfGlossy'):
                    node.inputs['Roughness'].default_value = .132
            continue
        bs = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED').inputs
        grain = add('ShaderNodeTexNoise')
        grain.inputs['Detail'].default_value = 1.1
        if name.startswith('satin-steel'):
            # Brushing follows the metal when a door opens or a car pulls out.
            stretch = add('ShaderNodeVectorMath')
            stretch.operation = 'MULTIPLY'
            stretch.inputs[1].default_value = (5., 5., 165.)
            wire(add('ShaderNodeTexCoord').outputs['Object'], stretch.inputs[0])
            wire(stretch.outputs[0], grain.inputs['Vector'])
            grain.inputs['Scale'].default_value = 4.
            gloss = add('ShaderNodeMapRange')
            r = bs['Roughness'].default_value * .87
            gloss.inputs[3].default_value = max(.09, r-.11)
            gloss.inputs[4].default_value = r+.11
            wire(grain.outputs[0], gloss.inputs[0])
            wire(gloss.outputs[0], bs['Roughness'])
            bs['Coat Roughness'].default_value = .19
            for socket in bs:
                if socket.name in ('Anisotropic', 'Anisotropic IOR Level'):
                    socket.default_value = .42
            continue
        # The coarse variation follows each individual square. The mineral
        # chips are fine enough to read mainly in the rake of the light.
        geo = add('ShaderNodeNewGeometry')
        gloss = add('ShaderNodeMapRange')
        gloss.inputs[3].default_value = .203
        gloss.inputs[4].default_value = .273
        wire(geo.outputs['Random Per Island'], gloss.inputs[0])
        wire(gloss.outputs[0], bs['Roughness'])
        bs['Coat Weight'].default_value = .68
        bs['Coat Roughness'].default_value = .146
        bs['Specular IOR Level'].default_value = .71
        wire(geo.outputs['Position'], grain.inputs['Vector'])
        grain.inputs['Scale'].default_value = 119.
        chips = add('ShaderNodeValToRGB')
        ramp = chips.color_ramp
        ramp.elements[0].color = (.68,.69,.71,1.)
        ramp.elements[0].position = .27
        ramp.elements[1].position = .385
        ramp.elements[1].color = (.99,.99,1.,1.)
        ramp.elements.new(.63).color = (1.,1.,1.,1.)
        ramp.elements.new(.71).color = (1.23,1.22,1.19,1.)
        wire(grain.outputs[0], chips.inputs[0])
        stone = add('ShaderNodeVectorMath')
        stone.operation = 'MULTIPLY'
        wire(bs['Base Color'].links[0].from_socket, stone.inputs[0])
        wire(chips.outputs[0], stone.inputs[1])
        wire(stone.outputs[0], bs['Base Color'])
        # Clear polish over the aggregate. The grazing reflection is a
        # trace of the actual platform, carriage and moving pieces.
        polish = add('ShaderNodeBsdfGlossy')
        polish.inputs['Roughness'].default_value = .157
        edge = add('ShaderNodeFresnel')
        edge.inputs['IOR'].default_value = 1.9
        mix = add('ShaderNodeMixShader')
        surface = next(node for node in tree.nodes if node.type == 'OUTPUT_MATERIAL').inputs['Surface']
        wire(edge.outputs[0], mix.inputs[0])
        wire(surface.links[0].from_socket, mix.inputs[1])
        wire(polish.outputs[0], mix.inputs[2])
        wire(mix.outputs[0], surface)
        # Darken just the narrow area sheltered by a touching plinth. The
        # occluder is the moving geometry, including the lifted edge of a rim.
        for node in tree.nodes:
            if node.type == 'AMBIENT_OCCLUSION':
                node.inputs['Distance'].default_value = .122
                for edge in node.outputs['AO'].links:
                    if edge.to_node.type == 'MAP_RANGE':
                        edge.to_node.inputs[3].default_value = .92
            if node.type == 'HUE_SAT' and not node.inputs['Value'].is_linked:
                node.inputs['Value'].default_value = .19


def camera_plat(S, dz=0., dx=0.): a, b, lens = PLAT; S.cam(W(a[0] + dx, a[1], a[2] + dz), W(b[0] + dx, b[1], b[2] + dz), lens, fstop=40, focus=W(.36, -.58, .36))
def quiet(r):
    """no second one of it in the glass of the doors; its foot still shines in the tiles"""
    for o in r.children_recursive:
        if o.get('piece_part') != 'base': o.visible_glossy = False
def stage(end, phi, *R, pivot=None):
    """turns a line of action that was written along x: its pivot comes to stand on `end` (x, y), and +x points phi degrees into the depth"""
    p = Vector(W(*(pivot or (HX, -.30)), 0.)); e = link(bpy.data.objects.new('stage', None)); e.rotation_euler = (0, 0, rad(phi)); e.location = Vector(W(*end, 0.)) - e.rotation_euler.to_matrix() @ p
    for r in R: r.parent = e
    return e
def white(S, st, key=215., fill=9., hoop=5.5, air=.14):
    """the lamps are on: long white light from every hoop, a big soft one from behind our left shoulder that gives the players their shape"""
    A.world(k=air, sky=(.84, .91, 1.), ground=(1., .94, .86)); A.table('#D9CFBD'); set_night(0); tint('lining', (.72, .78, .84))
    for x in HOOPS:
        if not -.75 < x < 1.35: continue
        for u in (.95, 1.75):
            (y, z), n = arch(u, .09); o = light('AREA', W(x, y, z), W(x, y + n.x, z + n.y), k=hoop, size=.10 * U, size_y=.8 * U, color=(1, .97, .92)); o.visible_camera = o.visible_glossy = False
    a = light('AREA', W(-.75, -1.95, 1.30), W(.38, -.50, .36), k=key, size=.42 * U, color=(1, .93, .82)); b = light('AREA', W(1.55, -1.40, .80), W(.40, -.45, .38), k=fill, size=.80 * U, color=(.84, .92, 1))
    keep = bpy.data.collections.new('not the vault'); [keep.objects.link(o) for o in st.shell]      # the vault is lit by its own lamps only, so that they stand out against it
    for c in keep.collection_objects: c.light_linking.link_state = 'EXCLUDE'
    for o in (a, b): o.visible_camera = o.visible_glossy = False; o.light_linking.receiver_collection = keep
    for m in [*st.sw, *st.hoops]: glow(m, 11.)
# ---------- 68: boarding
@shot(68, beats=3, light=None)
def boarding(S):
    card(); st = Station(S, cars=2); white(S, st); shoe, bag, dur = S.piece('shoe'), S.piece('backpack'), S.piece('durian'); PC.pose(shoe); H = hull(shoe); quiet(dur)
    def at(t):
        f = t * 14; st.open(1.)
        # two shoves from the left: the first swings the heel round to the door, the second sends the shoe in heel first, so that its yellow toe looks out at us; the bag stops at the edge, then hops in beside it
        a = K(f, (.5, 0.), (11, 1., 'o2')); b = K(f, (14, 0.), (24, 1., 'o2')); hand = K(f, (14, 0.), (20, 1., 'o2')); c = K(f, (26.5, 0.), (31, 1., 'o2')); jig = wob(f, 1, 2.2, 5, 5) + wob(f, 14, 3, 5, 4)
        body(shoe, 0, 0, swing=.9 * wob(f, 2, 1, 9, 6) + .9 * wob(f, 15, 1, 9, 7)); lay(shoe, H, .500 + .100 * a + .085 * b, -.235 + .105 * a + .430 * b + .010 * c, 113 - 71 * a - 32 * min(1., 1.8 * b) + 5 * c, 0, -97 + jig)
        push = K(f, (-4, .9), (0, 1.), (9, .75), (12.5, 0.), (14, 1., 'i2'), (20, .7), (22, 0.)); bx = .245 + .175 * a + .070 * hand; by = -.414 + .054 * a + .300 * hand; k = K(f, (21.8, 0.), (27, 1., 'l')); bx += (.562 - bx) * k; by += (.150 - by) * k
        body(bag, bx, by, heading=K(f, (0, 58), (11, 112), (18, 122), (25, 90), (34, 76)), fore=26 * push + K(f, (21, 0), (24, -8), (27, 6), (30, 0)), stretch=1 - .09 * push + K(f, (20.5, 0.), (21.8, -.12), (23.5, .10), (27, .06), (28.2, -.2), (31, .05), (34, 0)), swing=wob(f, 13, .8, 8, 5) + wob(f, 27, .9, 9, 6), jump=hopz(f, 21.8, 27, .062))
        # one step forward near the lens
        k = io((f - 33) / 6, 2); S.set(dur, W(.195 + .105 * k, -.790 + .092 * k), rad(45), act='tiptoe', beat=clamp((f - 28) / 14)); S.cam(W(.42, -1.27, .51), W(.42, 0, .53), 29, fstop=40, focus=mixv(W(.50, -.20, .36), W(.28, -.70, .36), K(f, (30, 0.), (39, 1.))))      # and the eye goes with it
    return at
# ---------- 70: timing of the fourth box
@shot(70, beats=3, light=None)
def slam(S):
    card(); st = Station(S, sign=True, cars=2); white(S, st); dur = S.piece('durian'); stage(HERE, TURN, dur); quiet(dur)
    def at(t):
        f = t * 14; st.open(1.); k = 14 - f
        if k > 0: st.drop(.14 * k + .02 * k * k if k < 6 else 6)
        else: st.drop(hopz(f, 14.4, 17.6, .022) + hopz(f, 17.6, 22, .007), tilt=wob(f, 14, 2.2, 7.3, 4.5), roll=wob(f, 14, 1.3, 4.6, 4))
        if round(f) == 14: st.sign.keyframe_insert('location', frame=113.7)      # down a third of a frame early, so that the frame of the clang is sharp
        hover(dur, f); q = f - 14
        if q >= 1: thrown(dur, f)
        s = [0, .013, -.004, .005, -.002, 0]; i = int(clamp(q, 0, 5)); camera_plat(S, dz=(s[i] if q >= 0 else 0.), dx=.4 * (s[i] if q >= 0 else 0.))
    return impact.station(S, at, st, dur, 70)
HX = .235                                                                          # where the foot hovers, on the line of action
HERE, TURN = (.325, -.635), 52                                                     # the same place in the station, and the way it is going: past the lens on the left, into the depth to the door
BACK_ = (HERE[0] - .085 * math.cos(rad(TURN)), HERE[1] - .085 * math.sin(rad(TURN)))
def hover(r, f, f0=0, stalk=-20):
    """raise the leading edge of the foot"""
    g = f - f0; k = K(g, (-7, 0), (1.5, 1.12, 'o'), (4, 1.)); fruit(r, HX - .02 * (1 - k), -.30, tall=1 + .05 * k, lean=5 * k, bank=-15 * k, flick=K(g, (-7, stalk), (0, 24), (4, 15)), nod=-4)
def thrown(r, f):
    q = f - 14; x = HX - K(q, (0, 0), (1, .0), (7, .085, 'o2')); fruit(r, x, -.30, heading=K(q, (0, 0), (7, -10 - TURN)), tall=1 + K(q, (0, .05), (1.4, -.30, 'o'), (3.4, .16), (6.4, .08), (7.8, -.22, 'o'), (10, .07), (12.5, -.02), (15, 0), (18, -.03), (22.5, .05), (24, .035)), lean=K(q, (0, 5), (3, -14, 'o'), (7, -9), (9, 6), (13, -2), (16, 0), (18, 2), (22.5, -17), (24, -15)), bank=K(q, (0, -15), (1, 0, 'o'), (3.5, -9), (7, -3), (12, 0)) + wob(q, 7, 9, 7.2, 5.5), flick=K(q, (0, 15), (2, 34, 'o'), (4.5, -30), (8, 28), (11, -14), (14, 5), (17, 4), (19, 8), (23, -16), (25, -10)), nod=K(q, (0, -4), (3, -22), (8, 16), (12, -6), (15, 0)), jump=hopz(q, 1.6, 7, .042))
# ---------- 72: the doors shut, the train takes the other two away
@shot(72, beats=2, light=None)
def leaving(S):
    card(); st = Station(S, sign=True, cars=2); white(S, st); shoe, bag, dur = S.piece('shoe'), S.piece('backpack'), S.piece('durian'); quiet(dur); X, Y = BACK_; st.fixed('cabin-light', 4.); dim(('train-inside', 'train-inside-2'), .30)      # the car behind the two at the window goes down, so that the white shoe stands out
    fill = light('AREA', W(.16, .125, .75), W(.03, .22, .50), k=5., size=.45, color=(1, .95, .86)); fill.visible_camera = fill.visible_glossy = False; S.track(fill); fx = fill.location.x
    def at(t):
        f = t * 14; st.drop(); st.open(K(f, (.5, 1), (7.5, 0, 'i2')) + hopz(f, 7.5, 10, .03)); u = max(0., f - 8) / 20; go = -4.4 * u ** 2.4; st.car.location.x = go; fill.location.x = fx + go * U; r = K(f, (3, 0), (16, 1))
        body(bag, .232 + go, .195, heading=-8 + 52 * r, lean=K(f, (0, 4), (8, -4), (12, 7)), fore=5, swing=.4 * wob(f, 8, 1, 10, 9), z=FL + .165); body(shoe, .022 + go, .215, heading=K(f, (4, -42), (14.5, 50)), fore=-6, lean=K(f, (8, 0), (12, 6)), z=FL + .182)
        q = f - 11; h = K(q, (2, 0), (9, 1, 'l')); fruit(dur, X - .035 * h, Y + .062 * h, heading=K(f, (-4, -10), (6, -26), (14, -40), (24, -44)), tall=1 + K(q, (-2, 0), (1, -.2), (3, .13), (8.4, .09), (10, -.24, 'o'), (12.5, .06), (15, 0)), lean=K(f, (-4, -15), (4, -9), (10, 4), (17, -8), (22, 5), (26, 0)), flick=K(f, (-4, -10), (6, -16), (11, 20), (16, -30), (21, 22), (25, -8), (27, -4)), nod=K(f, (0, 0), (12, 10), (16, -16), (21, 14), (25, 0)), jump=hopz(q, 2, 9, .075)); camera_plat(S)
    return impact.station(S, at, st, dur, 72)
GONE = (.190, BACK_[1] + .062)                                                     # where it stands when the train has left; a little more to the left than at the end of 72, clear of the sign
# ---------- night in the station
def dark(S, st, back='#0B1557', k=.10, moon=(.12, .18, .42)):
    A.world(k=k, sky=moon, ground=(.10, .08, .16)); A.table(back); set_night(0); st.fixed('cabin-light', 0.); st.fixed('lamp-#FFF3DA', .02); st.fixed('lamp-#E4574A', .02); st.fixed('lamp-#FFF4DE', 0.); st.fixed('lamp-#FFB347', .15); st.fixed('lamp-#FFC27A', 0.); st.fixed('lamp-#E8352B', 0.)
def lamps(S, st, k=15., rail=12., color=(1, .88, .68)):
    """every hoop has two long area lights under it, every strip over the rails one: L(fn) with the same fn(i) -> 0..1 as Station.switch"""
    A_ = []
    for x in HOOPS:
        for u in (.80, 1.55):
            (y, z), n = arch(u, .09); o = light('AREA', W(x, y, z), W(x, y + n.x, z + n.y), k=0., size=.10 * U, size_y=.8 * U, color=color); A_.append((S.track(o), idx(x), k))
    for i, p in enumerate(st.at): o = light('AREA', W(p.x, p.y - .02, p.z - .03), W(p.x, p.y - .55, .26), k=0., size=1.0, size_y=.12, color=color); A_.append((S.track(o), i, rail))
    for o, _, _ in A_: o.visible_camera = o.visible_glossy = False
    def L(fn):
        for o, i, e in A_: o.data.energy = e * fn(i)
    return L
idx = lambda x: (x + 1.083) / .43333                                                # a place along the platform, counted in strips
HALF = lambda i: float(i > idx(.43))                                                # the lamps that are left on in 73, and still on when 82 begins: the half over the sign, not the one over the durian
def empty(S, hide=()):
    """Lighting for shots 73 and 82. Half the lamps are off."""
    st = Station(S, sign=True, train=False, hide=('lightbox', *hide)); dur = S.piece('durian'); dark(S, st, back='#080F3C', k=.24, moon=(.08, .15, .46)); tint('hall-', (.52, .52, .56)); tint('lining', (.50, .50, .54)); tint('tile-', (.80, .84, .92)); moon = light('AREA', W(-1.6, -1.5, .75), W(.05, .10, 1.10), k=70, size=.9 * U, color=(.16, .30, 1)); moon.visible_camera = moon.visible_glossy = False; dim(('fascia-line',), .5); [st.fixed('lamp-#' + c, .15) for c in ('4FD39A', '7FD39A', '7FD8E8', 'FF6A4A', 'FFE2B0')]; return st, dur, lamps(S, st), GONE
@shot(73, beats=2, light=None)
def alone(S):
    st, dur, set_l, X = empty(S); st.switch(lambda i, f: HALF(i)); st.wings()
    def at(t):
        f = t * 14; st.drop(); set_l(HALF); topple(dur, X, f); S.cam(W(.325, -2.25, .43), W(.325, 0, .97), 26, fstop=32, focus=W(.25, -.6, .35))      # low, and the hall goes up and up
    return impact.station(S, at, st, dur, 73)
def topple(r, x, f):
    """slowly lets go, tips on to its cheek at 11.8 (the soft thud), the stalk droops, then nothing"""
    fruit(r, *x, heading=K(f, (0, -44), (9, -14)), tall=1 + K(f, (0, 0), (5, -.09), (11.8, .03, 'i2'), (13, -.10, 'o'), (16, .01)), lean=K(f, (0, 0), (4, -5), (11.8, -84, 'i2'), (13.4, -79, 'o'), (15.5, -83)), shift=K(f, (3, 0), (11.8, -.03, 'i2')), nod=K(f, (2, 0), (12, 12), (16, 8)), flick=K(f, (0, -4), (6, 14), (11.8, -8), (14, -44, 'o'), (17, -36)))
@shot(82, beats=2, light=None)
def bell(S):
    """Switch three lamps on in order from the left."""
    st, dur, set_l, X = empty(S); when = (6, 9, 12); fruit(dur, 0, 0); H = hull(dur)
    st.wings()
    def base(i, f): w = when[0 if i < idx(0) else 1 if i < idx(.21) else 2]; return 1. if HALF(i) else K(f, (w - 1, 0.), (w, 1., 'l'), (w + 1, .35, 'l'), (w + 2, 1., 'l'))
    st.switch(base)
    def at(t):
        f = t * 14; st.drop(); set_l(lambda i: base(i, f))
        if f <= 17: fruit(dur, *X, heading=-14 + K(f, (9, 0), (14, 14)), tall=1 + K(f, (8, .01), (10.4, -.13), (13.2, .15), (15.4, -.18, 'o'), (17, -.03)), lean=K(f, (3.4, -83), (6.4, -66, 'o'), (8.4, -68), (10.6, -88), (14, 5, 'i2'), (15.4, -7, 'o'), (17, -12)), shift=K(f, (9, -.03), (14, 0)), nod=K(f, (3, 8), (6, 0)), flick=K(f, (3, -36), (5.4, 44, 'o'), (7, 30), (8.4, 32), (10.6, 42), (14, -26), (16, 14), (17, 10)))
        else:
            q = f - 17; u = (q / 10) ** 1.5; th = 380 * u; k = math.exp(-q / 1.6); fruit(dur, 0, 0, tall=1 - .03 * k, lean=-12 * k, flick=10 * k - 22 * (1 - k)); c = X[0] + .66 * u; lay(dur, H, c - .1 * math.sin(rad(th)), X[1] - .10 * u, 0, 0, th)      # past the sign, and past the lens
        S.cam(W(.215, -1.26, .46), W(.215, 0, .50), 27, fstop=32, focus=W(X[0], X[1] - .08, .34))
    return impact.station(S, at, st, dur, 82)
# ---------- 88: camera and timing
@shot(88, beats=5, light=None)
def again(S):
    st = Station(S, sign=True); shoe, dur = S.piece('shoe'), S.piece('durian'); dark(S, st, back='#000000', k=.05); st.switch(lambda i, f: 0.); lamp_ = light('SPOT', W(.56, -.055, .98), W(.46, -.24, .26), k=420, size=1, color=(1, .84, .60)); fill = light('AREA', W(.75, -1.5, 1.1), W(.35, -.25, .45), k=8, size=1.2, color=(.80, .88, 1)); fill.visible_glossy = False; fill.data.specular_factor = 0; lamp_.data.spot_size = rad(74); lamp_.data.spot_blend = .55; lamp_.data.shadow_soft_size = .10
    def at(t):
        f = t * 14; k = max(0., 70 - f); st.open(.40); st.drop(.14 * k + .02 * k * k if k < 6 else 6); body(shoe, .60, .082, heading=0)
        n = 0 if f < 14 else 1 if f < 28 else 2 if f < 42 else 3; q = f - 14 * n; X0 = HX - .02 - .30
        if f < 42: S.set(dur, W(X0 + .10 * n + .068 * io((q - 6.5) / 5, 2), -.30), 0, act='tiptoe', beat=clamp(q / 14))
        elif f < 56: fruit(dur, HX - .02, -.30, tall=1 + K(f, (42, 0), (45, -.03), (49, .06), (54, .06), (56, 0)), pitch=K(f, (43, 0), (48, -9, 'o'), (53.5, -9), (56, 0)), lean=K(f, (42, 0), (44, 5), (48.5, -28), (50.5, -24), (54, -24), (56.5, 0)), nod=K(f, (43, 0), (48, -14), (53.5, -14), (56, -4)), flick=K(f, (42, 0), (44.5, 14), (49, -14), (51, -6), (54, -6), (56, 0)))
        else: hover(dur, f, 63, 0)
        camera_plat(S)
    return at
