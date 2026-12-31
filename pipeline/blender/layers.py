"""Optional finishing passes after film.py has written f####.png.

The portrait sky, including its drifting cloud volumes, is already sampled
inside the plate. No masks, chroma keys or secondary clouds on these shots.
PUFF is reserved for legacy VDB passes. Use fx/skies.py to tune the film.
"""
import sys, os, json, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, 'fx'), os.path.join(HERE, 'models')) if p not in sys.path]
FILM = os.path.join(HERE, 'out', 'film'); FPS = 30; HALF = (540, 960)
from skies import SHOTS as SKY_SHOTS
AIR = {}    # The night lamps are lit in the plate as well.
PUFF = {}
DAY = {'1', '1-still', '37', '40', '41', '8', '10', '30'}   # graphic colour lift for the remaining studio shots
SHARE = {'heap': 2.23, 'bank': 3.4, 'puff': 1.35, 'loaf': 2.7, 'tower': 2.0}   # width of each shape at scale 1
D = lambda n: os.path.join(FILM, str(n))
def after(S, cfg, n, F, draw, setup):
    """same process, same baked scene, after the last plate: the matte, the path of the camera, the lit air"""
    import bpy; from kit import gpu; n = str(n); d = D(n); s = bpy.context.scene; todo = lambda c: [f for f in F if not os.path.exists(f'{d}/{c}{f + 100:04d}.png')]
    if n in PUFF:
        cams = {}
        for f in F: s.frame_set(f + 100); [fn(f / 14) for fn in S.lives]; c = s.camera; q = c.data; cams[f] = dict(m=[x for r in c.matrix_world for x in r], lens=q.lens, focus=q.dof.focus_distance if q.dof.use_dof else 0, fstop=q.dof.aperture_fstop)
        json.dump(cams, open(f'{d}/cams.json', 'w'))
        if todo('m'):
            import clouds as K; setup(cfg, HALF, 24)
            with gpu(), K.matte():
                for f in todo('m'): draw(S, f, f'{d}/tmp.png'); os.replace(f'{d}/tmp.png', f'{d}/m{f + 100:04d}.png')
    if n in AIR and todo('a'):
        import beams, assemble as A; kind, more = AIR[n]; q = {**A.air(None, kind), **more}; s.frame_set(100); setup(cfg, beams.HALF, beams.SAMPLES[kind], blur=False); s.render.film_transparent = False; undo = beams.layer(None, kind, 0, **q); T = todo('a')
        while T:
            with gpu():
                for f in T[:8]:
                    s.frame_set(f + 100); beams.tick(f / FPS); s.render.filepath = f'{d}/tmp.png'; bpy.ops.render.render(write_still=True); beams.fit(f'{d}/f{f + 100:04d}.png', f'{d}/tmp.png', **q.get('fit', {})); os.replace(f'{d}/tmp.png', f'{d}/a{f + 100:04d}.png'); print(f'AIR {f}', flush=True)
            T = T[8:]
        undo()
def clouds(n):
    """Only an explicitly requested legacy pass empties the scene."""
    if str(n) not in PUFF:
        print('Sky already in the plate', n, flush=True)
        return
    import bpy, assemble as A, clouds as K; from kit import gpu; from mathutils import Matrix, Vector; n = str(n); d = D(n); kind, sets = PUFF[n]; cams = {int(k): v for k, v in json.load(open(f'{d}/cams.json')).items()}; F = sorted(cams); mid = cams[F[len(F) // 2]]
    M = lambda q: Matrix([q['m'][i:i + 4] for i in (0, 4, 8, 12)]); m = M(mid); loc = m.translation; view = (tuple(loc), tuple(loc + m.to_3x3() @ Vector((0, 0, -10))), mid['lens'], None); L = []
    for id, u, v, w, turn in sets: s = .8 if id in ('heap', 'loaf', 'tower') else .7; L.append((id, u, v, s * SHARE[id] * mid['lens'] / (36 * min(1., HALF[0] / HALF[1])) / w, s, turn, 'front'))      # far enough away to look `w` wide
    K.RIG[kind].update(A.CLOUD.get(kind, {})); s = K.stage(kind); s.render.fps = FPS; r = s.render; r.use_persistent_data = True; r.resolution_x, r.resolution_y = getattr(K, 'SIZE', HALF); r.resolution_percentage = 100; s.cycles.samples = getattr(K, 'SAMPLES', 32); r.image_settings.file_format = 'PNG'
    A.camera(*view[:3]); T = [f for f in F if not os.path.exists(f'{d}/k{f + 100:04d}.png')]
    while T:
        with gpu():
            for f in T[:12]:
                K.layer(view, kind, f / FPS, sets=L, aim=False); q = cams[f]; c = s.camera; c.matrix_world = M(q); c.data.lens = q['lens']; c.data.dof.use_dof = bool(q['focus'])
                if q['focus']: c.data.dof.focus_distance = q['focus']; c.data.dof.aperture_fstop = q['fstop'] * 1.7
                r.filepath = f'{d}/tmpk.png'; bpy.ops.render.render(write_still=True); os.replace(f'{d}/tmpk.png', f'{d}/k{f + 100:04d}.png'); print(f'CLOUD {f}', flush=True)
        T = T[12:]
def ground(a, w):
    """the paper behind everything, smooth, guessed under the things in front of it"""
    import numpy as np; from PIL import Image; h, b = a.shape[:2]; s = (w > .995).astype('f4'); lo = lambda x: np.asarray(Image.fromarray(x.astype('f4')).resize((b // 12, h // 12), Image.BOX)); q = np.stack([lo(a[..., c] * s[..., 0]) for c in range(3)] + [lo(s[..., 0])], -1); out_, have = np.zeros_like(q[..., :3]), np.zeros_like(q[..., :1])
    for sg in (2., 6., 20., 70.):
        r = int(3 * sg); g = np.exp(-.5 * (np.arange(-r, r + 1) / sg) ** 2); g /= g.sum(); z = q
        for ax in (0, 1): z = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, 'edge'), g, 'valid'), ax, z)
        ok = (z[..., 3:] / .25).clip(0, 1) * (1 - have); out_ += ok * z[..., :3] / (z[..., 3:] + 1e-5); have += ok
    out_ += (1 - have) * (q[..., :3].sum((0, 1)) / (q[..., 3].sum() + 1e-5)); return np.stack([np.asarray(Image.fromarray(out_[..., c].astype('f4')).resize((b, h), Image.BICUBIC)) for c in range(3)], -1)
def compose(n):
    """f (plate) + a (air) + k (clouds) behind m (matte) -> c"""
    import numpy as np, glob; from PIL import Image; n = str(n); d = D(n)
    if n in SKY_SHOTS:
        # encode() prefers an existing c0100. Refresh an old composite if
        # present. New shots encode f directly, no PNG round trip or overlay.
        if not os.path.exists(f'{d}/c0100.png'): return 0
        import shutil
        frames = glob.glob(f'{d}/f[0-9]*.png')
        for f in frames: shutil.copyfile(f, os.path.join(d, 'c' + os.path.basename(f)[1:]))
        return len(frames)
    if n not in DAY and n not in AIR and n not in PUFF: return 0
    import comp, clouds as K; done = 0; pop = comp.MIX['day']['pop'] if n in DAY else 0.
    for f in sorted(glob.glob(f'{d}/f[0-9]*.png')):
        i = os.path.basename(f)[1:5]; im = Image.open(f); A = np.asarray(im, 'f4') / 255; al = A[..., 3:]; a = A[..., :3]
        if pop: m = a.max(2, keepdims=True); t = (((m - a.min(2, keepdims=True)) / (m + 1e-4) - .45) / .40).clip(0, 1); a = a * (1 + pop * t * t * (3 - 2 * t))
        if n in PUFF and os.path.exists(f'{d}/k{i}.png') and os.path.exists(f'{d}/m{i}.png'):
            g = np.asarray(Image.open(f'{d}/m{i}.png').convert('RGBA').resize(im.size, Image.BICUBIC), 'f4')[..., 3:] / 255
            for ax in (0, 1): g = K._slide(g, ax, (.06, .24, .40, .24, .06))
            k = K.clean(f'{d}/k{i}.png', im.size); w = 1 - ((g - .02) / .95).clip(0, 1); a = a + w * (k[..., :3] - ground(a, w) * k[..., 3:])       # only the paper gives way to the cloud, not the soft edge of what stands in front
        if n in AIR and os.path.exists(f'{d}/a{i}.png'): lit = np.asarray(Image.open(f'{d}/a{i}.png').convert('RGB').resize(im.size, Image.BICUBIC), 'f4') / 255; a = 1 - (1 - a) * (1 - lit)
        r = np.random.default_rng(int(i)).random(a.shape, 'f4') - .5; o = np.concatenate([a, al], -1) if al.size else a; o = o.clip(0, 1) * 255; o[..., :3] += r * .8; Image.fromarray((o + .5).clip(0, 255).astype('u1')).save(f'{d}/c{i}.png', compress_level=1); done += 1
    print(f'COMPOSED {done}', flush=True); return done
if __name__ == '__main__': {'clouds': clouds, 'put': compose}[sys.argv[2]](sys.argv[1])
