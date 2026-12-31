"""python assemble.py <view> <light> [w h samples] [options] : puts every finished model on the island and renders one frame, in the finished light of fx/

    out/city-<view>-<light>.png           the plate: real sky in everything shiny, light inside porcelain and leaves, soft cloud shade on sea and beach
    out/city-<view>-<light>-beams.png     light in the air, black where there is none (screen)       half size
    out/city-<view>-<light>-clouds.png    volume clouds on transparent film (over)                    half size; not for views without a free piece of sky
    out/city-<view>-<light>-full.jpg      the three together, by fx/comp.py

sky           the camera sees a clear blue sky instead of the flat paper; file names get -sky
plain         none of all that: sun() and table() only; out/city-<view>-<light>-plain.png
pair          renders the plain picture of the very same city first, and puts both side by side in out/fx-final-<view>-<light>.jpg
at=shoe,13.9,0,.86,0,32   a player on the ring (see token), as often as you like        mask=merlion,mbs   one matte per landmark        only   the mattes without the picture
all           nothing is moved out of the way (see STEP)

A shot of the film does the same with dress(), air_layer() and cloud_layer()."""
import sys, os, math; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models')]
import kit
from kit import *
import layout as L, island, fabric
def bring(id):
    f = os.path.join(OUT, f'{id}.blend')
    if not os.path.exists(f): return None
    with bpy.data.libraries.load(f) as (a, b): b.objects = list(a.objects)
    objs = [o for o in b.objects if o and not o.get('retired')]; c = bpy.data.collections.new(id)
    for o in objs: c.objects.link(o)
    return c
def city(skip=()):
    C = {}; O = island.build() + fabric.build(); miss = []
    for k, (x, y, h, s) in L.PLACE.items():
        id = k.split('.')[0]
        if id in skip: continue
        if id not in C: C[id] = bring(id)
        if C[id] is None: miss.append(id); continue
        e = link(bpy.data.objects.new(k, None)); e.instance_type = 'COLLECTION'; e.instance_collection = C[id]; at(e, (x, y, L.BASE.get(k, L.GROUND + .01)), (0, 0, math.radians(h)), s); O.append(e)
    print('missing', sorted(set(miss)), flush=True); return O
def ring(t):
    """position and travel direction at a fractional tile number"""
    T, _ = L.tiles(); n = len(T); i = math.floor(t); f = t - i; p = [T[(i + k) % n][:2] for k in (-1, 0, 1, 2)]
    c = lambda u: [.5 * (2 * b + (d - a) * u + (2 * a - 5 * b + 4 * d - e) * u * u + (3 * b - a - 3 * d + e) * u ** 3) for a, b, d, e in zip(*p)]; q, r = c(f), c(f + .01); return q[0], q[1], math.atan2(r[1] - q[1], r[0] - q[0])
def token(kind, t, side=0., s=.86, lift=0., turn=0., pitch=0., act='stand', beat=0.):
    """one of the three players on the ring: shoe, backpack or durian. side = across the tile, lift = height of a hop, pitch = nose up (degrees); act + beat = the acting that ships with the piece (hop, run, tilt, surprised, ... at 0..1)"""
    f = os.path.join(OUT, 'durian.blend' if kind == 'durian' else 'pieces.blend')
    with bpy.data.libraries.load(f) as (a, b): b.objects = list(a.objects)
    O = [o for o in b.objects if o and not o.get('retired')]; root = next(o for o in O if o.name.startswith(f'Piece • {kind}'))
    def under(o):
        while o: 
            if o == root: return True
            o = o.parent
    for o in O:
        if under(o):
            if kit.FINE and o.get('piece_part') == 'base':
                # The film uses prebuilt libraries. Keep the animated object, including its pivot.
                import turning
                o.data = turning.foot()
            link(o)
    x, y, h = ring(t); root.location = (x - math.sin(h) * side, y + math.cos(h) * side, L.GROUND + .130 + lift); root.rotation_euler = (math.radians(-pitch), 0, h + math.pi / 2 + math.radians(turn)); root.scale = (s,) * 3; import pieces, durian; (durian if kind == 'durian' else pieces).pose(root, act, beat); return root
def follow(t, k=1.):
    """a small lamp pair that travels with a piece at night, so the player is always the brightest thing after the track"""
    x, y, h = ring(t); light('AREA', (x - .9, y - 1.5, 1.7), (x, y, .75), k=10 * k, size=.7, color=(1, .90, .74)); light('AREA', (x + 1.3, y + .9, 1.5), (x, y, .8), k=20 * k, size=.4, color=(1, .62, .22))
def sun(kind):
    """day: a big soft late-afternoon key (a small sun looks too hard, like a flash), open blue shade, strong colours"""
    if kind == 'day': world(k=.86, sky=(.55, .76, 1.), ground=(1., .86, .66)); light('SUN', (-11, -8, 7.0), k=3.2, size=12, color=(1, .87, .68)); light('AREA', (-14, -16, 17), (0, 0, 0), k=1900, size=22, color=(1, .92, .80)); light('AREA', (20, -12, 14), (0, 0, 0), k=900, size=20, color=(1, .80, .72)); light('AREA', (0, 26, 18), (0, 0, 0), k=1500, size=24, color=(.70, .85, 1)); set_night(0)
    if kind == 'dawn': world(k=.55, sky=(.42, .52, .88), ground=(1., .66, .46)); light('SUN', (13, -5, 4.2), k=3.0, size=5, color=(1, .62, .38)); light('AREA', (-20, -14, 14), (0, 0, 0), k=1300, size=18, color=(.62, .72, 1)); set_night(.45)
    if kind == 'night': world(k=.20, sky=(.10, .20, .62), ground=(.16, .10, .34)); light('SUN', (-8, 6, 10), k=.55, size=6, color=(.42, .60, 1)); set_night(1)
BACK = {'day': '#FFC21A', 'dawn': '#FF7E5A', 'night': '#0B1557'}
def table(kind='day'):
    """the paper behind the city: one flat strong colour to the camera (never washed out), a dim soft surface to the light"""
    c = BACK.get(kind, kind); m = bpy.data.materials.new('table'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); out = n.new('ShaderNodeOutputMaterial'); mix = n.new('ShaderNodeMixShader'); lp = n.new('ShaderNodeLightPath'); em = n.new('ShaderNodeEmission'); df = n.new('ShaderNodeBsdfDiffuse'); rgb = (*lin(c), 1) if 'lin' in globals() else (*[((int(c[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)], 1)
    em.inputs[0].default_value = rgb; df.inputs[0].default_value = rgb; l.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); l.new(df.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    o = box((400, 400, .1), (0, 0, -1.75), m, r=0); w = bpy.context.scene.world; n, l = w.node_tree.nodes, w.node_tree.links; bg = n['Background']; b2 = n.new('ShaderNodeBackground'); b2.inputs[0].default_value = rgb; b2.inputs[1].default_value = 1; mx = n.new('ShaderNodeMixShader'); lp = n.new('ShaderNodeLightPath'); l.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); l.new(bg.outputs[0], mx.inputs[1]); l.new(b2.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n['World Output'].inputs[0]); return o
def masks(targets, name, res):
    """one clean matte per landmark (alpha, with occlusion and focus blur) for the graphic layer"""
    s = bpy.context.scene; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; s.cycles.use_denoising = False; b = s.cycles.max_bounces; s.cycles.max_bounces = 0; inner = {}
    for e in bpy.data.objects:
        if e.instance_type == 'COLLECTION' and e.instance_collection: inner[e.name] = e.instance_collection
    for t in targets:
        for o in bpy.data.objects: o.is_holdout = True
        piece = next((o for o in bpy.data.objects if o.name.startswith(f'Piece • {t}')), None)
        for o in ([*inner[t].all_objects, bpy.data.objects[t]] if t in inner else [piece, *piece.children_recursive] if piece else [o for o in bpy.data.objects if o.name.startswith(t)]): o.is_holdout = False
        shot(f'{name}-m-{t}.png', res=res, samples=12)
    s.render.film_transparent = False; s.cycles.use_denoising = True; s.cycles.max_bounces = b
VIEW = {'hero': ((-1.5, -25, 14.5), (.3, -.6, .3), 48, 11), 'bay': ((-1.2, -12.2, 4.6), (2.6, -1.6, .9), 50, 5.6), 'top': ((0, -6, 42), (0, -.4, 0), 42, None), 'west': ((-9.5, -13.5, 5.2), (-4.6, -1.4, .7), 50, 5.6), 'lion': ((4.3, -9.2, 2.5), (.55, -2.75, 1.05), 50, 15), 'run': ((-7.4, -9.6, 2.6), (1.0, -3.9, .75), 40, 12), 'coast': ((-3, -13.5, 3.6), (-4.3, -5.6, .3), 55, 5.6), 'orchard': ((-3.2, -5.2, 4.6), (-3.8, 1.7, .8), 50, 5.6), 'trio': ((3.3, -8.6, 1.05), (1.0, -4.2, 1.02), 40, 16), 'dash': ((-3.6, -7.0, .95), (-.35, -4.15, .92), 34, 16), 'east': ((13.5, -9.5, 5.6), (7.6, .4, .7), 50, 5.6)}
# ---------- the finished light: fx/skin (light gets into porcelain, leaves, silk), fx/sky (what shiny things see), and two layers of their own that fx/comp.py lays over the plate: fx/beams (lit air) and fx/clouds
sys.path.append(os.path.join(HERE, 'fx'))
# how far each of them goes when all four work together. Everything that is not here stays as its own file has it
SKIN = {'bone': dict(glow=.34),                                            # family or (family, kind) in skin.RULES: settings on top. The rim of a tile stays clearly dimmer than its lit face, so every tile keeps its edge under the halo
        ('blade', 'dawn'): dict(through=.18)}                              # orange light through a yellow-green leaf is brown: at dawn less of it goes through
# SKY   kind or (view, kind): settings of sky.apply()
#       night: less blue in the sea and on concrete, so the lit ring stays the brightest and warmest thing      dawn: cooler shade against the warm sun, and blue lower down in the reflections (with peach up to 15 degrees the shallows went khaki)
#       hero: from high up the open sea mirrors the clouds half way up the sky, as pale stains. Here only the domes and the merlion get them
SKY = {'night': dict(mirror=.20),
       'dawn': dict(key=1., fill=.8, light=.45, cast=(.76, .95, 1.22), hues=[(0, '#FFC79A'), (6, '#EDB6C4'), (14, '#A6B6F0'), (36, '#7FA8F2'), (90, '#6F9BE8')]),
       ('hero', 'day'): dict(open=(40, 54, 64, 78))}
AIR = {'day': dict(strength=.5),                                           # kind or (view, kind): settings of beams.pools() and beams.layer(); fit = those of beams.fit(). Day: with a real sky the far hills need only half the haze, or they go pale
       'night': dict(tile=7., fit=dict(glow=.18)),                         # the tiles already glow from inside (fx/skin); a wide halo on top would melt their rims into one band
       ('coast', 'dawn'): dict(shafts=[((.24, .34), .40, .7), ((.46, .42), .90, 1.), ((.60, .38), .30, .6), ((.80, .30), .65, .8)], land=((1., .66, .42), .12))}      # thin ones: this camera looks down on the beach, a broad shaft lies on it like fog
PUFFS = {}                                                                 # view: clouds for a view that fx/clouds.py has none for. A cloud hangs whole in free sky, above every roof; a view without room for that, such as dash, has none
CLOUD = {'dawn': dict(sky=(.50, .36, .58), fill=(1., .56, .58), f=.13)}     # kind: light on the clouds, over clouds.RIG. Dawn: their shaded side peach and lilac instead of violet, which turned to mud on the orange paper
tune = lambda T, view, kind: {**T.get(kind, {}), **T.get((view, kind), {})}
air = lambda view, kind: tune(AIR, view, kind)
# stands right in front of the lens or of the merlion in these views; the shots of the film clear it too
STEP = {'run': ('skyhelix', 'block'), 'dash': ('skyhelix', 'block'), 'lion': ('block',), 'trio': ('block',)}
def make_way(view):
    """takes what is listed in STEP out of the picture. 'block' = the filler building on the lawn between the ring and the merlion"""
    for o in bpy.context.scene.objects:
        x, y, _ = o.matrix_basis.translation
        if o.name in STEP.get(view, ()) or 'block' in STEP.get(view, ()) and o.name.startswith('fab.') and -1.3 < x < 1.4 and -4.3 < y < -2.9: o.hide_render = True; print('out of the way', o.name, flush=True)
def gilt():
    """gold keeps its colour under a blue sky. A pure mirror of gold turns every bit of blue it sees green (the buckles of the backpack, the rings under the players); half of it is lit like paint here, so the warm sun decides the colour and the sky only the highlights"""
    for m in bpy.data.materials:
        b = next((q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None) if m.node_tree and not m.get('gilt') else None
        if not b or b.inputs['Metallic'].links or b.inputs['Metallic'].default_value < .7: continue
        c = next((q.outputs[0].default_value for q in m.node_tree.nodes if q.type == 'RGB'), b.inputs['Base Color'].default_value)
        if c[0] > 1.9 * c[2] and c[0] > .3: b.inputs['Metallic'].default_value = .5; m['gilt'] = 1
def dress(kind, view=None, backdrop='paper', t=0.):
    """the finished light, instead of sun() + table(). Call it when everything stands and the camera is in place: the horizon of backdrop='sky' and the shafts of dawn are laid out through the lens. view = a name in VIEW, or None for any other camera. backdrop = 'paper', 'sky', or None for a cut-out on transparent film.
    One light per process: the materials are tuned once. Returns undo() for the shafts that lie on the ground at dawn; call it after the last plate, before air_layer(). A moving shot also calls clouds.shadows(t, kind) for every frame"""
    import skin, sky, clouds, beams; [k.update({**SKIN.get(f, {}), **SKIN.get((f, kind), {})}) for _, f, k in skin.RULES]; skin.enrich(); gilt(); sun(kind); backdrop and table(kind)
    sky.SCREEN['clear'] = {**sky.SCREEN['day'], 'open': (89, 90)}; look = {'paint': 'clear'} if (kind, backdrop) == ('day', 'sky') else {}      # behind the volume clouds an empty blue: painted clouds next to them make them look grey, and white towers get lost in front of white
    sky.apply(kind, backdrop or 'paper', **{**look, **tune(SKY, view, kind)}); clouds.shadows(t, kind); return beams.pools(view, kind, t, **air(view, kind))
_half = lambda res: (res[0] // 2, res[1] // 2)
def air_layer(path, plate, kind, res, view=None, t=0.):
    """lit air for one still, fitted to its plate. Same scene, same camera, after the plate"""
    import beams; q = air(view, kind); undo = beams.layer(view, kind, t, **q); shot(path, res=_half(res), samples=beams.SAMPLES[kind]); beams.fit(os.path.join(OUT, plate), os.path.join(OUT, path), **q.get('fit', {})); undo(); return path
def cloud_layer(path, kind, res, view, t=0.):
    """the clouds for one still. LAST of all: it empties the scene. None = this view has no free sky"""
    import clouds; sets = PUFFS.get(view) or clouds.SETS.get(view)
    if not sets: return None
    clouds.RIG[kind].update(CLOUD.get(kind, {})); clouds.stage(kind); clouds.layer(view, kind, t, only='front', sets=sets); shot(path, res=_half(res), samples=32); return path
if __name__ == '__main__':
    A = sys.argv[1:]; W = [a for a in A if '=' not in a]; v, l = W[:2]; num = [int(a) for a in W[2:] if a.isdigit()]; w, h, n = num + [1280, 720, 64][len(num):]; T = [a[5:].split(',') for a in A if a.startswith('mask=')]; TK = [a[3:].split(',') for a in A if a.startswith('at=')]; only, plain, pair = ('only' in W, 'plain' in W, 'pair' in W); back = 'sky' if 'sky' in W else 'paper'
    s = reset(); s.cycles.max_bounces = 12; city(); [token(q[0], *[float(x) for x in q[1:] if ':' not in x], **{k: x for w_ in q[1:] if ':' in w_ for k, x in (('act', w_.split(':')[0]), ('beat', float(w_.split(':')[1])))}) for q in TK]; 'all' in W or make_way(v)
    loc, tgt, lens, fs = VIEW[v]; G = gpu(); G.__enter__(); camera(loc, tgt, lens, fs and fs / 40); name = f'city-{v}-{l}'; full = name + '-sky' * (back == 'sky'); lamps = lambda: [follow(float(q[1])) for q in TK if l == 'night']
    if only or plain or pair: sun(l); table(l); lamps(); only or shot(f'{name}-plain.png', res=(w, h), samples=n)
    if not (only or plain):
        if pair: [retire(o) for o in bpy.context.scene.objects if o.type == 'LIGHT' or o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('table')]
        for e in ('-beams.png', '-clouds.png'): f = os.path.join(OUT, full + e); os.path.exists(f) and os.remove(f)      # never a layer from an older city over a new plate
        undo = dress(l, v, back); lamps(); shot(f'{full}.png', res=(w, h), samples=n); undo(); air_layer(f'{full}-beams.png', f'{full}.png', l, (w, h), v)
    if T: masks(T[0], name, (w, h))
    if not (only or plain): s.render.image_settings.color_mode = 'RGB'; cloud_layer(f'{full}-clouds.png', l, (w, h), v)
    G.__exit__()
    if not (only or plain): import comp; comp.still(v, l, back, pair)
