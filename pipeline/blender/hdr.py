"""The film again in 2160 x 3840 and with all its light: scene-linear half floats instead of 8-bit pictures.   hdr.py <take> test 19.36,20 | hdr.py <take> [from:to]
Pictures: $HDR/<take>/<number + 100>.exr, cards as -matte.png. Same scene, camera, light and samples as film.py final; only size, textures (full) and the file format differ. FPS60=1 as in film.py."""
import os, sys, time, glob
os.environ.setdefault('DRESS', '1'); sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import film as M, bpy
n, what = sys.argv[1], sys.argv[2:]; S, cfg, F = M.make(n); W = int(os.environ.get('WIDE', 2160)); d = os.environ.get('HDR', os.path.join(M.HERE_, 'out', 'hdr')) + f'/{n}' + ('-60' if M.SIXTY else ''); os.makedirs(d, exist_ok=True)
M.setup(cfg, (W, W * 16 // 9), int(os.environ.get('SPP', cfg['samples']))); s = bpy.context.scene; s.cycles.texture_limit_render = os.environ.get('TEX', 'OFF')
def exr(): i = s.render.image_settings; i.file_format = 'OPEN_EXR'; i.color_depth = '16'; i.exr_codec = 'DWAA'; i.quality = 97; i.color_mode = 'RGB'
def one(f, to):
    q = f'{d}/tmp{os.getpid()}'; exr(); M.draw(S, f, q + '.png'); got = [p for p in glob.glob(q + '*.exr')]; assert len(got) == 1, glob.glob(q + '*')
    if os.path.exists(q + '-matte.png'): os.replace(q + '-matte.png', to + '-matte.png')
    os.replace(got[0], to + '.exr'); open(f'{d}/view.txt', 'a').write(f'{os.path.basename(to)} {s.view_settings.exposure:.5f} {s.view_settings.gamma:.4f}\n')      # the light of the scene knows nothing of the exposure of the view: it changes from picture to picture (dusk, tunnel, night)
if what[:1] == ['test']:
    for t in what[1].split(','): one(M.tick(float(t)), f'{d}/test-{t}'); print('DONE', t, flush=True)
    sys.exit()
a, b = (float(x) for x in what[0].split(':')) if what else (F[0], F[-1]); num = getattr(M, 'num', lambda f: int(f) + 100)
for f in F:
    to = f'{d}/f{num(f):04d}'
    if a <= f <= b and not os.path.exists(to + '.exr') and M.claim(f'{d}/.c{num(f):04d}'): one(f, to)
print('ALL', n, len(glob.glob(f'{d}/f*.exr')), 'of', len(F), flush=True)
