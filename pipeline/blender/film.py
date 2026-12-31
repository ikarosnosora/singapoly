"""The 3D shots of the film.   ./shot <number> test [t,t,t] | strip | final | encode        (see ../README.md)

A shot is one function in shots/*.py:

    from film import *
    @shot(11, beats=6, light='day')
    def changi(S):
        S.city(skip=('sentosa',)); S.clear(11, 13.6, .3, 3)            # what stands there
        shoe, bag = S.piece('shoe'), S.piece('backpack')
        def at(t):                                                      # t in beats, 0 = first film frame; also called a little before 0 and after the end
            S.put(shoe, 1.2, turn=.., act='hop', beat=clamp(t))         # sits on the ring of tiles
            S.cam((13.9, .2, 1.15), (10.4, 2.35, .75), 35, fstop=8)
        return at

at(t) is a pure function of t. Everything it moves is baked to keyframes on every frame, so motion blur, stills and any single frame agree.
Meshes that are rebuilt per frame (fountain, tearing pouch) go into S.live(fn): called before each frame is rendered, no motion blur on those."""
import sys, os, math, time, importlib, glob, subprocess
HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE_, os.path.join(HERE_, 'models'), os.path.join(HERE_, 'shots'), os.path.join(HERE_, 'fx')]
from assemble import *
import assemble as A
def missing_(kind, e, tb, old=sys.excepthook):
    old(kind, e, tb)
    if isinstance(e, OSError): print('MISSING?  a water cache is baked first: ../README.md, part 3.  The sky of the long takes is drawn by fx/cumulus.cu and needs an NVIDIA card with nvcc (NVCC=its path).  A library out/<id>.blend is built first: python ../build_model.py film --out out --formats blend.  Photographs and clips are your own', file=sys.stderr)
sys.excepthook = missing_
FPS, BEAT, HANDLE = 30, 14, 4; REG = {}; FILM = os.path.join(OUT, 'film'); os.makedirs(FILM, exist_ok=True)
# FPS60=1: every picture of the 60 fps film is its own. The scene still counts 30 fps frames; the pictures between lie on f + .5 (at(t), keys, live meshes,
# shutter: everything at that moment). They go to out/film/<n>-60/f####.png, number = 2 * (f + 100): f 0 = 0200, f .5 = 0201. The 30 fps frames in out/film/<n>/ stay as they are
SIXTY = os.environ.get('FPS60') == '1'; STEP = .5 if SIXTY else 1
tick = lambda t: round(t * BEAT * 2) / 2 if SIXTY else round(t * BEAT)      # beats -> the frame a cache is asked for: 31 or 31.5
num = lambda f: round(2 * (f + 100)) if SIXTY else f + 100
place = lambda n: os.path.join(FILM, f"{n}-60{os.environ.get('TAG', '')}" if SIXTY else str(n))      # TAG=-bare1: a second set of the same pictures beside the first, for the plates of compose/dome.py
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
mixv = lambda a, b, k: tuple(p + (q - p) * k for p, q in zip(a, b))
def io(x, p=3): x = clamp(x); return .5 * (2 * x) ** p if x < .5 else 1 - .5 * (2 - 2 * x) ** p
def out(x, p=4): return 1 - (1 - clamp(x)) ** p
def inn(x, p=3): return clamp(x) ** p
def spring(x, f=2.2, d=.55):      # 0 -> 1 with overshoot, x in seconds
    if x <= 0: return 0.
    w = 2 * math.pi * f; e = math.sqrt(max(1e-6, 1 - d * d)); return 1 - math.exp(-d * w * x) * (math.cos(w * e * x) + d / e * math.sin(w * e * x))
RES = (1080, 1920)      # the film stands upright
def shot(n, beats, light='day', res=RES, alpha=False, blur=.5, samples=None, still=False, name=None, sky=None, longer=None):
    """register a shot. alpha = transparent background (cut-outs over photographs); still = one frame at t = 0; light = None if the shot sets its own. sky = 'day' or [(beat, hour), ...]: a sky all round, for the long takes, see fx/panorama"""
    def deco(fn): REG[str(name or n)] = dict(n=str(name or n), beats=beats, light=light, res=res, alpha=alpha, blur=blur, samples=samples or (72 if alpha or still else 26), still=still, sky=sky, longer=longer, fn=fn); return fn
    return deco
class Stage:
    def __init__(s, cfg): s.cfg = cfg; s.tracked = []; s.lives = []; s.C = None; s.now = None
    # ---- what stands there
    def city(s, skip=()): s.objs = A.city(skip); return s.objs
    def hide(s, *names):
        for o in bpy.data.objects:
            if any(o.name == n or o.name.startswith(n + '.') for n in names): o.hide_render = True
    def clear(s, x0, x1, y0, y1, what=('coconut', 'palm', 'tree', 'rain', 'shrub', 'bush', 'house', 'shop', 'block', 'office', 'bung')):
        """hides loose trees and small filler buildings in a rectangle; landmarks, ground, tiles stay. what=None hides every loose thing except tiles"""
        n = 0
        for o in s.objs:
            nm = o.name.lower(); x, y = o.matrix_world.translation[:2] if o.parent else o.location[:2]
            if o.name.split('.')[0] in {k.split('.')[0] for k in L.PLACE} or nm.startswith(('tile', 'land', 'sea', 'island', 'road', 'street')) or not (x0 <= x <= x1 and y0 <= y <= y1): continue
            if what is None or any(w in nm for w in what): o.hide_render = True; n += 1
        print('cleared', n, flush=True); return n
    def bring(s, id, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.):
        """a finished model from out/<id>.blend as real, movable objects under one empty (use it when parts must move; otherwise S.city already has it)"""
        with bpy.data.libraries.load(os.path.join(OUT, f'{id}.blend')) as (a, b): b.objects = list(a.objects)
        O = [o for o in b.objects if o and not o.get('retired')]; e = link(bpy.data.objects.new(f'{id} • root', None)); at(e, loc, rot, scale)
        for o in O:
            link(o)
            if not o.parent: o.parent = e
        e['parts'] = [o.name for o in O]; return e
    def piece(s, kind, base=True):
        """shoe | backpack | durian, scale .86, tracked. base=False hides its foot (for cut-outs)"""
        r = A.token(kind, 0.); s.track(r, *r.children_recursive)
        if not base:
            for o in r.children_recursive:
                if o.get('piece_part') == 'base': o.hide_render = True
        return r
    # ---- moving things
    def track(s, *O):
        for o in O:
            if o not in s.tracked: s.tracked.append(o)
        return O[0]
    def live(s, fn): s.lives.append(fn)
    def put(s, r, tile, side=0., lift=0., turn=0., pitch=0., roll=0., scale=.86, act='stand', beat=0.):
        """on the ring. tile may be fractional; travel direction = growing numbers; side + = towards the WATER (outside of the ring); lift in units; angles in degrees; act/beat = the piece's own acting"""
        x, y, h = ring(tile); return s.set(r, (x - math.sin(h) * side, y + math.cos(h) * side, L.GROUND + .130 + lift), h + math.pi / 2 + math.radians(turn), pitch, roll, scale, act, beat)
    def set(s, r, loc, heading=0., pitch=0., roll=0., scale=.86, act='stand', beat=0.):
        """anywhere. heading in radians: 0 = nose toward -y"""
        r.location = loc; r.rotation_euler = (math.radians(-pitch), math.radians(roll), heading); r.scale = (scale,) * 3 if not hasattr(scale, '__len__') else scale
        import pieces, durian; (durian if 'durian' in r.name else pieces).pose(r, act, beat); return r
    def cam(s, loc, target, lens=50, fstop=None, focus=None, roll=0., shake=0., t=0.):
        """units of the board are about 2.5 cm: fstop is divided by 40 here, 5.6 = shallow, 16 = nearly all sharp. shake = amplitude in units, decaying is up to you"""
        if shake: loc = tuple(v + shake * math.sin(t * k + k) for v, k in zip(loc, (31., 37., 43.)))
        c = camera(loc, target, lens, fstop and fstop / 40, focus if not hasattr(focus, '__len__') else math.dist(loc, focus)); c.rotation_euler.rotate_axis('Z', math.radians(roll)); s.C = c; return c
def frames(cfg):
    F = [0] if cfg['still'] else list(range(-HANDLE, round(cfg['beats'] * BEAT) + HANDLE))
    if SIXTY and not cfg['still']: a, b = span() or (F[0], F[-1] + .5); return [a + i * .5 for i in range(round((b - a) * 2) + 1)]
    return F
def span(): q = os.environ.get('SPAN'); return tuple(map(float if SIXTY else int, q.split(':'))) if q else None      # SPAN=-4:120 draws only these frames and stops there. With FPS60 also only these are baked
# ---------- the finished light (assemble.dress without the shafts on the ground)
DRESS = os.environ.get('DRESS', '0') == '1'
from skies import SHOTS as SKY_SHOTS
PLAIN = {'68', '70', '72', '73', '82', '43-on', '43-off', '43-mask'}
# The hour controls the sky. The three existing lighting rigs supply the lamps.
GLOW = {n: ({'dawn':'dawn', 'dusk':'dawn', 'night':'night', 'late':'night'}.get(q['hour'], 'day'),)
        for n, q in SKY_SHOTS.items()}
MIRROR = {'day': dict(mirror=1.1)}
def finish(kind, reflect=True, stage=None):
    import skin, sky
    if stage and stage.cfg['light']: sun(stage.cfg['light']); table(stage.cfg['light'])
    if stage and stage.cfg['n'] in PLAIN:
        sky.portrait(stage)
        return
    for _, f, k in skin.RULES: k.update({**A.SKIN.get(f, {}), **A.SKIN.get((f, kind), {})})
    skin.enrich(); A.gilt()
    settings = {**MIRROR.get(kind, {}), **A.tune(A.SKY, None, kind)}
    if stage and stage.cfg['n'] in SKY_SHOTS: sky.daylight(stage, kind, settings)
    elif reflect: sky.apply(kind, 'paper', **settings)
def make(n):
    for f in sorted(glob.glob(os.path.join(HERE_, 'shots', '*.py'))):
        if str(n)[:1].isdigit() and f'({n},' in open(f).read() or f"name='{n}'" in open(f).read(): importlib.import_module(os.path.basename(f)[:-3])
    cfg = REG[str(n)]
    whole = cfg['beats']; cfg['beats'] = cfg['longer'][0] if cfg['longer'] else whole      # longer=(beats it was laid out with, clock): a take that was drawn out later. Everything is planted for the old way, so that the finished pictures stay true; then the whole town goes by clock(t), and S.now is the film's own beat for whoever needs it (the sky's hours are in the film's beats)
    sc = reset(); sc.cycles.max_bounces = 8; S = Stage(cfg); fn = cfg['fn'](S)
    if DRESS:      # cars, trains, ships, cranes: fx/life. LIFE=life_ride takes another file of fx: the final pictures of the ride began before the new traffic was in fx/life
        alive = importlib.import_module('fx.' + os.environ.get('LIFE', 'life'))
        if getattr(S, 'clock', None):      # a take in slow motion: the town goes by the clock of the take, the camera and the actors by the film's
            act0, built = fn, []; town = alive.add(S, lambda t: None if built else act0(t), n); built.append(1); fn = lambda t: (act0(t), town(S.clock(t)))
        else: fn = alive.add(S, fn, n)
    if DRESS and cfg['sky']:      # a long take: the camera turns, so the sky goes all the way round (fx/panorama), and the hour may change on the way
        import skin, panorama; fn(0.); bpy.context.view_layer.update(); H = [(0., cfg['sky'])] if isinstance(cfg['sky'], str) else cfg['sky']; kind = cfg['light'] or 'day'; sun(kind); table(kind)
        for _, f, k in skin.RULES: k.update({**A.SKIN.get(f, {}), **A.SKIN.get((f, kind), {})})
        skin.enrich(); A.gilt(); act_ = fn; was_ = names_(); over = panorama.add(S, H); S.sky = names_() - was_; fn = (lambda t, a=act_, b=over: (a(t), b(S.now if S.now is not None else t) if S.now is not None or not cfg['longer'] else None)) if over else fn
    elif DRESS and n in GLOW: fn(0.); bpy.context.view_layer.update(); finish(*GLOW[n], stage=S)
    elif DRESS and cfg['light'] and n not in PLAIN: fn(0.); bpy.context.view_layer.update(); sun(cfg['light']); cfg['alpha'] or table(cfg['light']); finish(cfg['light'])
    elif cfg['light']: sun(cfg['light']); cfg['alpha'] or table(cfg['light'])
    if DRESS and bpy.data.objects.get('ground'):      # the grass: fx/lawn (turf) and fx/meadow (what grows on it), laid out for the path of this camera; fx/birds: the pigeons
        B = cfg['beats']; T = [0.] if cfg['still'] else [B * i / m for m in (max(6, round(B / 1.5)),) for i in range(m + 1)]; W = []; old = set(bpy.data.objects); cut = any(o.is_holdout for o in old)
        for t in T + [0.]: fn(t); bpy.context.view_layer.update(); W.append((S.C.matrix_world.copy(), S.C.data.lens))
        import lawn, meadow, birds; meadow.plant(W[:-1], n, S); lawn.lay(W[:-1], n, S); fly = birds.flock(W[:-1], n, S)
        if fly: act = fn; fn = lambda t: (act(t), fly(t))
        if cut:      # a matte: what came later hides, like everything else, but never shows
            for o in set(bpy.data.objects) - old: o.is_holdout = True
    if bpy.data.objects.get('water'):
        if cfg['sky'] or n in ('A2', 'sink'): from fx import strait; strait.add(S, n, strait.START.get(n, 0))
        from fx import lagoon
        if tide := lagoon.apply(S, cfg['sky'] or cfg['light']): S.live(tide)
    for m in bpy.data.materials:      # one crevice ray per sample is enough once 20 samples are averaged, and a third faster
        for q in (m.node_tree.nodes if m.node_tree else ()):
            if q.type == 'AMBIENT_OCCLUSION': q.samples = 1
    if cfg['longer']:
        cfg['beats'] = whole; clock = cfg['longer'][1]; near_ = fn; now = lambda t: setattr(S, 'now', t); fn = lambda t: (now(t), near_(clock(t))); S.lives = [lambda t, q=q: (now(t), q(clock(t))) for q in S.lives]; retime(clock, whole, getattr(S, 'sky', ()))
    sc.render.fps = FPS; F = frames(cfg); sc.frame_start, sc.frame_end = math.floor(F[0]) + 100, math.ceil(F[-1]) + 100; bpy.context.view_layer.update()
    turned = {}
    def steady(o):
        """a heading that passes 180 degrees goes on to 181, it does not jump to -179: else the lens swings once round the whole horizon inside one exposure (a veil of sky and sea over the picture)"""
        if o.rotation_mode != 'XYZ': return
        e = o.rotation_euler.copy(); q = turned.get(o.name)
        if q and max(abs(a - b) for a, b in zip(e, q)) > math.pi: e.make_compatible(q); o.rotation_euler = e
        turned[o.name] = e
    def key(o, f):
        for p in ('location', 'rotation_euler', 'scale', 'hide_render'): o.keyframe_insert(p, frame=f)
        if o.type == 'LIGHT': o.data.keyframe_insert('energy', frame=f)
        if o.get('tint'): o.keyframe_insert('color', frame=f)      # fx/event: the picture on a card, the light in a tile
        k = o.type == 'MESH' and o.data.shape_keys
        if k: [b.keyframe_insert('value', frame=f) for b in k.key_blocks[1:]]
    T0 = time.time(); ev = sys.modules.get('event') or sys.modules.get('fx.event'); way = ev.Path(S, cfg, F) if ev and ev.ALL and not cfg['still'] and (not SIXTY or os.environ.get('CARDS60') == '1') else None      # cards with moving pictures: where they are, for compose/events.py. CARDS60=1: at 60 fps too, for compose/ride60.py cards
    for f in ([0] if cfg['still'] else [F[0] - 1 + i * STEP for i in range(round((F[-1] - F[0] + 2) / STEP) + 1)]):
        fn(f / BEAT); [steady(o) for o in (*S.tracked, S.C)]; [key(o, f + 100) for o in S.tracked]; c = S.C; [c.keyframe_insert(p, frame=f + 100) for p in ('location', 'rotation_euler')]; c.data.keyframe_insert('lens', frame=f + 100)
        if c.data.dof.use_dof: c.data.dof.keyframe_insert('focus_distance', frame=f + 100); c.data.dof.keyframe_insert('aperture_fstop', frame=f + 100)
        if way: way.note(f)
    S.cards = None
    if way: import json; S.cards = way.book(); ev.passes(S); d = place(n); os.makedirs(d, exist_ok=True); json.dump(S.cards, open(f'{d}/cards.json', 'w'), separators=(',', ':')); print('CARDS', len(ev.ALL), 'in', len(S.cards['frames']), 'frames', flush=True)
    for a in bpy.data.actions:
        for cv in curves(a):
            for q in cv.keyframe_points: q.interpolation = 'LINEAR'
    print(f'BAKED {len(S.tracked)} objects in {time.time() - T0:.1f}s', flush=True); return S, cfg, F
def names_(): return {(a.name, c.data_path, c.array_index) for a in bpy.data.actions for c in curves(a)}
def retime(clock, beats, leave):
    """everything that was keyed while the take was built (ships, birds, blades, leaves) goes by the clock too"""
    G = range(-6, round(beats * BEAT) + 7); n = 0; X = [100 + clock(f / BEAT) * BEAT for f in G]
    for a in bpy.data.actions:
        for c in curves(a):
            K_ = c.keyframe_points
            if (a.name, c.data_path, c.array_index) in leave or len(K_) < 2: continue
            for q in K_: q.interpolation = 'LINEAR'
            v = [c.evaluate(x) for x in X]; co = [y for f, q in zip(G, v) for y in (100. + f, q)]
            while len(c.modifiers): c.modifiers.remove(c.modifiers[0])
            K_.clear(); K_.add(len(v)); K_.foreach_set('co', co); c.update(); n += 1
    print('RETIMED', n, 'curves', flush=True)
def curves(a):
    if hasattr(a, 'fcurves') and len(getattr(a, 'fcurves', [])): return list(a.fcurves)
    return [c for l in getattr(a, 'layers', []) for st in l.strips for b in st.channelbags for c in b.fcurves]
def setup(cfg, res, samples, blur=True):
    s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.use_persistent_data = True; r.use_simplify = max(res) < 1000; s.cycles.texture_limit_render = '1024' if max(res) < 900 else '2048'; s.cycles.samples = samples; s.cycles.use_light_tree = os.environ.get('TREE', '0') == '1'; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .02 if samples > 40 else .05 if samples > 22 else .06; s.cycles.use_denoising = True
    r.use_motion_blur = bool(cfg['blur']) and blur and not cfg['still']; r.motion_blur_shutter = cfg['blur'] or .5; r.film_transparent = cfg['alpha']; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA' if cfg['alpha'] else 'RGB'; r.image_settings.color_depth = '8'; r.dither_intensity = 1
def fast(res, samples=12, res_big=700):
    """Eevee for a quick look at staging, action and timing. Light, soft shadow, translucency and gold differ from the film: judge those with `test` (Cycles)"""
    bad = lambda x: not x.isascii() or '\ufffd' in x; seen = []      # Metal refuses a shader whose source is not clean UTF-8, and the names go into the source
    for box in (bpy.data.materials, bpy.data.node_groups, bpy.data.images, bpy.data.meshes, bpy.data.objects, bpy.data.worlds, bpy.data.textures):
        for i, x in enumerate(box):
            if bad(x.name) and not x.library: seen.append(x.name); x.name = f'x{i}'
    trees = [m.node_tree for m in (*bpy.data.materials, *bpy.data.worlds, *bpy.data.lights) if m.node_tree] + list(bpy.data.node_groups)
    for t in trees:
        for i, q in enumerate(t.nodes):
            if bad(q.name) or bad(q.label): seen.append(q.name); q.name = f'n{i}'; q.label = ''
            at = getattr(q, 'attribute_name', None)
            if at and bad(at): seen.append('ATTRIBUTE ' + at)
    print('NAMES', len(seen), seen[:12], flush=True)
    s = bpy.context.scene; r = s.render; r.engine = 'BLENDER_EEVEE'; e = s.eevee; r.resolution_x, r.resolution_y = res; r.use_persistent_data = True; e.taa_render_samples = samples
    e.use_raytracing = big = max(res) > res_big; e.ray_tracing_method = 'SCREEN'; e.ray_tracing_options.resolution_scale = '4'; e.use_fast_gi = big; e.fast_gi_method = 'GLOBAL_ILLUMINATION'; e.use_shadows = True; e.shadow_ray_count = 1; e.shadow_step_count = 4 if big else 2; e.shadow_resolution_scale = .5 if big else .2; e.light_threshold = .01 if big else .04; e.motion_blur_steps = 1; e.use_bokeh_jittered = False; e.shadow_pool_size = '512'; e.gi_irradiance_pool_size = '16'      # measured on shot 24: the shadows are half of the time, ray tracing and bounce light a third of the rest
READY = False      # some live things read where others stand (the sea reads the sun, the sky the camera), and Blender only knows that after the next frame_set. So every picture is set twice, the first of a process three times. fx/first_test.py
def draw(S, f, path):
    """one frame. In a take with cards also <path>-matte.png: how much of each picture every pixel sees (fx/event)"""
    global READY; s = bpy.context.scene; k = math.floor(f)
    for _ in range(2 if READY else 3): s.frame_set(k + 100, subframe=f - k); [fn(f / BEAT) for fn in S.lives]
    READY = True; s.render.motion_blur_shutter = S.cfg['shutter'](f / BEAT) if S.cfg.get('shutter') else s.render.motion_blur_shutter; s.render.filepath = path; t = time.time(); ev = getattr(S, 'cards', None) and sys.modules.get('event', sys.modules.get('fx.event')); two = ev and ev.aim_file(path); bpy.ops.render.render(write_still=True)
    if two: os.replace(*two)
    print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
def sheet(files, path, cols, w):
    from PIL import Image, ImageDraw
    I = [Image.open(f).convert('RGBA') for f in files]; h = round(w * I[0].height / I[0].width); o = Image.new('RGB', (cols * w, -(-len(I) // cols) * h), '#FFC21A')
    for i, im in enumerate(I): im = im.resize((w, h), Image.LANCZOS); o.paste(im, (i % cols * w, i // cols * h), im)
    o.save(path, quality=90); print('SHEET', path, flush=True)
MATTE = ['-c:v', 'libx264rgb', '-preset', 'medium', '-crf', '10', '-g', '15']      # three channels that must not run into each other
def encode(n, cfg):
    """out/film/<n>/ -> assets/v2/3d/<n>.mp4 | .webm (alpha) | .png (still), with the 4 frames of handle at both ends that the cut expects (data-media-start 0.133333)"""
    d = os.path.join(FILM, str(n)); to = os.path.join(HERE_, '..', 'assets', 'v2', '3d'); os.makedirs(to, exist_ok=True)
    x = 'c' if os.path.exists(f'{d}/c0100.png') else 'f'      # c = with everything from layers.py
    if cfg['still']: import shutil; shutil.copy(f'{d}/{x}{100:04d}.png', f'{to}/{n}.png'); return print('PUT', f'{to}/{n}.png')
    e = ['-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-crf', '14', '-b:v', '0', '-g', '1'] if cfg['alpha'] else ['-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', '-g', '1', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv']
    p = f"{to}/{n}.{'webm' if cfg['alpha'] else 'mp4'}"; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', str(100 - HANDLE), '-i', f'{d}/{x}%04d.png', '-frames:v', str(round(cfg['beats'] * BEAT) + 2 * HANDLE), *e, p], check=True); print('PUT', p)
    if os.path.exists(f'{d}/f0100-matte.png'):      # a take with cards: compose/events.py puts the pictures in
        import shutil; q = f'{to}/{n}-matte.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', str(100 - HANDLE), '-i', f'{d}/f%04d-matte.png', '-frames:v', str(round(cfg['beats'] * BEAT) + 2 * HANDLE), *MATTE, q], check=True); shutil.copy(f'{d}/cards.json', f'{to}/{n}-cards.json'); print('PUT', q)
def claim(c):
    """a file with my number in it: True when it is mine. One left behind by a dead process counts as free"""
    for _ in 0, 1:
        try: h = os.open(c, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(h, str(os.getpid()).encode()); os.close(h); return True
        except FileExistsError:
            try: p = open(c).read().strip()
            except FileNotFoundError: continue
            if p == str(os.getpid()): return True
            if not p or os.path.exists(f'/proc/{p}'): return False
            try: os.remove(c)
            except FileNotFoundError: pass
    return False
if __name__ == '__main__':
    import film as M; n, mode = sys.argv[1], (sys.argv[2:] + ['test'])[0]
    if mode == 'encode': [importlib.import_module(os.path.basename(f)[:-3]) for f in glob.glob(os.path.join(HERE_, 'shots', '*.py'))]; M.encode(n, M.REG[n]); sys.exit()
    S, cfg, F = M.make(n); B = cfg['beats']; d = place(n); os.makedirs(d, exist_ok=True); R = cfg['res']; k = lambda w: (w, round(w * R[1] / R[0] / 2) * 2) if R[0] >= R[1] else (round(w * R[0] / R[1] / 2) * 2, w)
    if mode == 'test':
        T = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [0] if cfg['still'] else [0, B / 2, B - 1 / BEAT]; M.setup(cfg, k(int(os.environ.get('WIDE', 960 if cfg['still'] or len(T) < 3 else 640))), int(os.environ.get('SPP', 20))); P = []
        with gpu():
            for t in T: P.append(f'{d}/test-{t:.2f}.png'); M.draw(S, tick(t), P[-1])
        M.sheet(P, f'{d}-test.jpg', min(3 if R[0] > R[1] else 5, len(P)), (960 if len(P) < 3 else 640) if R[0] > R[1] else 540 if len(P) < 4 else 400)
    if mode == 'strip':      # the whole action, small: every second frame, plus a little film to judge timing
        M.setup(cfg, k(640), 12, blur=False); P = []
        if sys.platform == 'darwin' and os.environ.get('CYCLES') != '1': M.fast(k(640), 6); print('PREVIEW in Eevee: judge action, staging and timing here. Light, colour and reflections differ from the film (tiles look yellow, shadows are coarse): for those use `test`. The old way: CYCLES=1', flush=True)
        with gpu():
            for f in range(0, round(B * BEAT), 2): P.append(f'{d}/strip-{f:04d}.png'); M.draw(S, f, P[-1])
        M.sheet(P, f'{FILM}/{n}-strip.jpg', 6 if R[0] > R[1] else 10, 320 if R[0] > R[1] else 216); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '15', '-pattern_type', 'glob', '-i', f'{d}/strip-[0-9][0-9][0-9][0-9].png', '-pix_fmt', 'yuv420p', '-crf', '20', f'{FILM}/{n}-strip.mp4']); print('FILM', f'{FILM}/{n}-strip.mp4')
    if mode == 'look':      # Eevee: look = the whole action, every second frame, with a little film; look 0,1.5,3 = stills
        T = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None; L = [round(t * BEAT) for t in T] if T else [0] if cfg['still'] else list(range(0, round(B * BEAT), 2)); big = len(L) < 7; M.setup(cfg, k(960 if big else 640), 10, blur=big); M.fast(k(960 if big else 640), 24 if big else 6); P = []
        with gpu():
            for f in L: P.append(f'{d}/look-{f:04d}.png'); M.draw(S, f, P[-1])
        M.sheet(P, f'{FILM}/{n}-look.jpg', min(3, len(P)) if big else 6, 640 if big else 320)
        if not big: open(f'{d}/look.txt', 'w').writelines(f"file '{p}'\nduration {2 / FPS}\n" for p in P); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{d}/look.txt', '-r', '15', '-pix_fmt', 'yuv420p', '-crf', '18', f'{FILM}/{n}-look.mp4']); print('FILM', f'{FILM}/{n}-look.mp4')
    if mode == 'clip':      # every picture, small, in the film's own light, with a little film; WIDE = width in pixels, SPP = samples. SPAN and FPS60 as below
        w = int(os.environ.get('WIDE', 360)); M.setup(cfg, (w, round(w * R[1] / R[0] / 2) * 2), int(os.environ.get('SPP', 8))); P = [f for f in F if not os.path.exists(f'{d}/clip-{num(f):04d}.png')]
        with gpu():
            for f in P: M.draw(S, f, f'{d}/tmpclip.png'); os.replace(f'{d}/tmpclip.png', f'{d}/clip-{num(f):04d}.png')
    if mode == 'final':      # resumable: finished frames are kept. Delete out/film/<n>/f*.png after changing the shot
        M.setup(cfg, R, cfg['samples']); part = M.span(); lo, hi = part or (F[0], F[-1])      # SPAN: for a take whose other part still changes
        left = lambda: [f for f in F if lo <= f <= hi and not os.path.exists(f'{d}/f{num(f):04d}.png')]; todo = left()
        while todo:      # any number of processes may share a take: each one claims a frame before it draws it
            did = 0
            with gpu():
                for f in todo:
                    if os.path.exists(f'{d}/f{num(f):04d}.png') or not claim(f'{d}/.c{num(f):04d}'): continue
                    q = f'{d}/tmp{os.getpid()}'; M.draw(S, f, q + '.png')
                    if S.cards: os.replace(q + '-matte.png', f'{d}/f{num(f):04d}-matte.png')
                    os.replace(q + '.png', f'{d}/f{num(f):04d}.png'); did += 1
                    if did == 5: break
            todo = left()
            if todo and not did: time.sleep(4)
        if part or SIXTY: print(f'{n} {lo}:{hi} done'); sys.exit()      # 60 fps pictures are joined on the Mac: compose/ride60.py
        if not claim(f'{d}/.encode'):      # another process finishes the take
            while os.path.exists(f'{d}/.encode') and not claim(f'{d}/.encode'): time.sleep(4)
            sys.exit()
        if DRESS:      # lit air, clouds behind the city, the film's yellow: layers.py
            import layers; layers.after(S, cfg, n, F, M.draw, M.setup)
            for w in (['clouds'] if str(n) in layers.PUFF else []) + ['put']: subprocess.run([sys.executable, os.path.join(HERE_, 'layers.py'), str(n), w], check=True)
        M.encode(n, cfg); os.path.exists(f'{d}/.encode') and os.remove(f'{d}/.encode')
