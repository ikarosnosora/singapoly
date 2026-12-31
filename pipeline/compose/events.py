#!/usr/bin/env python3
"""Puts the real moments onto the cards of a take. Only on this Mac: the pictures never leave it.

    python compose/events.py C --daily          blender/out/daily/view/C.mp4 + C-matte.mov + C-cards.json  ->  drafts/C.mp4       dailies-pull does this by itself
    python compose/events.py C                  assets/v2/3d/C.mp4 + ...                                   ->  assets/v2/takes/C.mp4 (the film)
    python compose/events.py C --test           blender/out/film/C/test-*.png + -matte.png (after film.py C test ...) -> C-test-real.jpg and test-*-real.png beside them
    python compose/events.py C --strip          the same for strip-*.png -> blender/out/film/C-strip-real.mp4 and .jpg
      --out file.mp4   --size 1080 (width; the plate is enlarged, the clip stays sharp)   --beats 0,14
    python compose/events.py means              fills cards.json: every clip and photograph of assets/v2/{open,sentosa,city,race,home}, with its mean colour (linear). Never touches src, start, speed, focus, close, end that are already there

cards.json: name -> src (from pipeline/), start (seconds in the file), speed, focus [x, y] (0-1 of the picture: the middle of the crop, as far as the edges allow), close (1 = just fills the card, 1.1 = a tenth nearer),
end ('hold' the last frame, 'back' = plays backwards again, 'loop'), mean (linear, what the card shines with in 3D).
holo (only the peacock, sentosa/19): folder with the two sheets of a layered foil card, see holo.py. Without the key, or with HOLO=0 in front of the command, the card is flat. No other card is touched by it.

How: fx/event.py renders the face black (only the reflections of its coat) and writes for every pixel how much of the picture it sees, with motion blur, focus and everything that stands in front; and the four corners of the picture five times per frame.
Here the clip is laid into these corners, averaged over the open shutter, softened like the lens does at that distance, weighted with the matte and added to the plate as light."""
import json, math, os, re, subprocess, sys, glob, functools
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BOOK = f'{R}/cards.json'; B = f'{R}/blender/out'; cv2.setNumThreads(2)
LIN = np.array([(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in np.arange(256) / 255], 'f4')
def enc(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * np.power(np.maximum(a, 1e-7), 1 / 2.4) - .055)
def book(): return json.load(open(BOOK))
def probe(p): r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,avg_frame_rate,nb_frames', '-of', 'json', p], capture_output=True, text=True, check=True); s = json.loads(r.stdout)['streams'][0]; a, b = s['avg_frame_rate'].split('/'); return s['width'], s['height'], float(a) / float(b)
def raw(cmd, w, h):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=w * h * 3)
    while len(b := p.stdout.read(w * h * 3)) == w * h * 3: yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()
def film(p, w, h, rgb=False, skip=0, n=None): return raw(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'select=gte(n\\,{skip}),setpts=PTS-STARTPTS,scale={w}:{h}:flags=lanczos+accurate_rnd+full_chroma_int' + ('' if rgb else ':in_color_matrix=bt709'), *(['-frames:v', str(n)] if n else []), '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], w, h)
class Clip:
    """the frames of one clip, cropped to the picture on the card, in the size they are seen in"""
    def __init__(s, name, ratio, width):
        e = {**dict(start=0., speed=1., focus=[.5, .5], close=1., end='hold'), **book().get(name, {})}; s.e = e; p = os.path.join(R, e.get('src', '')); s.still = not p.endswith(('.mp4', '.mov', '.webm'))
        if not os.path.isfile(p): print('NO PICTURE', name, p, flush=True); s.F = [np.full((round(width / ratio), width, 3), 60, 'u1')]; s.fps = 30; s.still = True; return s.pad(width)
        w, h, s.fps = (*cv2.imread(p, cv2.IMREAD_COLOR).shape[1::-1], 30) if s.still else probe(p); cw = min(w, h * ratio) / e['close']; ch = cw / ratio; x, y = min(max(e['focus'][0] * w - cw / 2, 0), w - cw), min(max(e['focus'][1] * h - ch / 2, 0), h - ch); width = min(width, round(cw)); H = round(width / ratio)
        cut = lambda f: cv2.resize(f[round(y):round(y + ch), round(x):round(x + cw)], (width, H), interpolation=cv2.INTER_AREA if cw > width else cv2.INTER_CUBIC)
        s.F = [cut(cv2.cvtColor(cv2.imread(p, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB))] if s.still else [cut(f) for f in raw(['ffmpeg', '-v', 'error', '-i', p, '-vf', 'scale=in_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], w, h)]; s.pad(width)
    def pad(s, w): s.m = max(2, round(w * .03)); s.F = [cv2.copyMakeBorder(f, s.m, s.m, s.m, s.m, cv2.BORDER_REPLICATE) for f in s.F]
    def no(s, t):
        n = len(s.F); i = 0 if s.still else int((s.e['start'] + t * s.e['speed']) * s.fps + 1e-4)
        if s.e['end'] == 'back' and n > 1: i %= 2 * n - 2; i = i if i < n else 2 * n - 2 - i
        elif s.e['end'] == 'loop': i %= n
        return min(max(i, 0), n - 1)
    def at(s, t): return s.F[s.no(t)]
def disc(d):
    r = d / 2; n = int(math.ceil(r)) * 2 + 1; c = n // 2; y, x = np.mgrid[:n * 5, :n * 5]; k = (((x + .5) / 5 - .5 - c) ** 2 + ((y + .5) / 5 - .5 - c) ** 2 <= r * r).astype('f4').reshape(n, 5, n, 5).mean((1, 3)); return k / k.sum()
def refract_print(image, margin, drops, ior):
    """Sample just the area under each bead. Normalized radii are measured
    on the unpadded print, before the lens, shutter and coverage pass."""
    h, w = image.shape[:2]
    H, W = h - margin * 2, w - margin * 2
    out = image.copy()
    for u, v, a, b in drops:
        x, y = u * W + margin - .5, v * H + margin - .5
        rx, ry = a * W, b * H
        if max(rx, ry) < .8: continue
        i0, i1 = max(0, int(x - rx)), min(w, int(x + rx) + 2)
        j0, j1 = max(0, int(y - ry)), min(h, int(y + ry) + 2)
        px, py = np.meshgrid(np.arange(i0, i1, dtype='f4'), np.arange(j0, j1, dtype='f4'))
        d = np.sqrt(((px - x) / rx) ** 2 + ((py - y) / ry) ** 2)
        r = np.minimum(d, .999)
        # Snell at a spherical cap. Reproject the bent ray through the
        # water to the print. Leave the rim reflection to the plate.
        theta = np.arcsin(r) - np.arcsin(r / ior)
        scale = 1 - .95 * np.tan(theta) * (np.sqrt(1 - r*r) + .20) / np.maximum(.001, r)
        bent = cv2.remap(image, x + (px - x) * scale, y + (py - y) * scale, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        region = out[j0:j1, i0:i1]
        cover = np.clip((1 - d) * min(rx, ry) + .38, 0., 1.)[..., None]
        region[:] = (region * (1 - cover) + bent * cover + .5).astype('u1')
    return out

class Take:
    def __init__(s, table, W, H, dt=0.):
        s.t, s.W, s.H = table, W, H; s.wide = {}; s.clips = {}; s.holes = {}
        s.water = None
        if any(q.get('drops') for row in table['frames'].values() for q in row):
            config = os.path.join(R, 'blender', 'fx', 'drops', os.path.basename(str(table.get('take', ''))) + '.json')
            if os.path.isfile(config):
                with open(config) as file: s.water = json.load(file)
        for f in table['frames'].values():
            for q in f:
                P = np.array(next(x for x in q['quads'] if x)) * (W, H); s.wide[(q['card'], q['clip'])] = max(s.wide.get((q['card'], q['clip']), 0), min(1.2 * W, max(np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[2] - P[3]))))
    def clip(s, i, name):
        k = (i, name)
        if k not in s.clips: a, b = s.t['ratio'][i]; s.clips[k] = c = Clip(name, a / b, max(32, round(s.wide[k] * 1.12))); c.holo = s.layered(c, i, a / b)
        return s.clips[k]
    def layered(s, c, i, ratio):
        d = c.e.get('holo') if os.environ.get('HOLO', '1') != '0' else None
        if not d: return None
        if not all(os.path.isfile(f'{R}/{d}/{k}-{j:03d}.webp') for k in ('bird', 'back') for j in range(len(c.F))): print('NO SHEETS, the card stays flat:', d, flush=True); return None
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import holo; return holo.Holo(f'{R}/{d}', c.e, ratio, (c.F[0].shape[1] - 2 * c.m) * 1.4, s.t, i)
    def load(s): [s.clip(*k) for k in sorted(s.wide)]
    def put(s, plate, matte, f, ahead=0.):
        """plate, matte: u8 RGB at the film's size. f = the 3D frame it is; ahead = seconds the clip is further than the plate (held frames of a daily)"""
        row = s.t['frames'].get(str(f)); bare = matte[::4, ::4].astype('f4') / 255      # what of the matte no card has covered yet: a hole in the picture
        if not row: s.check(bare, f); return plate
        out = None
        for q in row:
            M = matte[..., q['channel']]
            if M.max() < 2: continue
            c = s.clip(q['card'], q['clip']); im = c.at(q['time'] + ahead)
            if s.water and q.get('drops') and s.water['clip'] == q['clip']:
                im = refract_print(im, c.m, q['drops'], s.water['ior'])
            sheets = c.holo.draw(c.no(q['time'] + ahead), q) if c.holo else None
            h, w = (sheets[0] if sheets else im).shape[:2]; m = c.holo.m if sheets else c.m; src = np.float32([[m, m], [w - m, m], [w - m, h - m], [m, h - m]]) - .5; Q = [np.array(x, 'f8') * (s.W, s.H) for x in q['quads'] if x]
            go = max(np.abs(a - b).max() for a in Q for b in Q); n = 1 if go < .4 else int(min(40, max(5, go / 2.5)))
            if n > 1 and len(Q) > 1: u = np.linspace(0, len(Q) - 1, n); Q = [Q[int(v)] + (Q[min(int(v) + 1, len(Q) - 1)] - Q[int(v)]) * (v - int(v)) for v in u]
            else: Q = [Q[len(Q) // 2]]
            A = np.concatenate(Q); d = q['blur'] * s.H; e = 6 + int(d) + int(.05 * np.ptp(A[:, 0])); x0, y0 = (int(max(0, v)) for v in np.floor(A.min(0) - e)); x1, y1 = (int(v) for v in np.minimum(np.ceil(A.max(0) + e), (s.W, s.H)))
            if x1 - x0 < 2 or y1 - y0 < 2: continue
            z = 2 if n == 1 or n < 12 else 1; size = ((x1 - x0) * z, (y1 - y0) * z); S_ = np.zeros((size[1], size[0], 4), 'f4'); light = sheets[0] if sheets else np.dstack([LIN[im], np.ones((h, w), 'f4')]); more = [np.zeros_like(S_) for _ in sheets[1:]] if sheets else []
            for P in Q:
                G = cv2.getPerspectiveTransform(src, np.float32((P - (x0, y0)) * z - .5)); S_ += cv2.warpPerspective(light, G, size, flags=cv2.INTER_CUBIC if n < 12 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                for a, b in zip(more, sheets[1:] if sheets else ()): a += cv2.warpPerspective(b, G, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            S_ /= len(Q); S_ = cv2.resize(S_, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) if z > 1 else S_
            if d > 1.2: S_ = cv2.filter2D(S_, -1, disc(d), borderType=cv2.BORDER_REPLICATE) if d < 24 else cv2.GaussianBlur(S_, (0, 0), d / 4)
            k = S_[..., 3:]; col = np.maximum(S_[..., :3], 0) / np.maximum(k, 1e-3); w_ = M[y0:y1, x0:x1, None].astype('f4') / 255 * np.minimum(1, k * 6)
            a, b = -y0 % 4, -x0 % 4; z_ = bare[(y0 + a) // 4:, (x0 + b) // 4:, q['channel']]; g = 1 - np.minimum(1, k[a::4, b::4, 0] * 6); z_[:g.shape[0], :g.shape[1]] *= g
            if out is None: out = plate.copy()
            x = LIN[out[y0:y1, x0:x1]] + col * w_
            if sheets:
                more = [cv2.resize(a / len(Q), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) for a in more]
                if d > 1.2: more = [cv2.filter2D(a, -1, disc(d), borderType=cv2.BORDER_REPLICATE) if d < 24 else cv2.GaussianBlur(a, (0, 0), d / 4) for a in more]
                x = c.holo.lay(x, plate[y0:y1, x0:x1], M[y0:y1, x0:x1], *more)
            out[y0:y1, x0:x1] = (enc(x) * 255 + np.random.default_rng(f).random(col.shape, 'f4') * .9 + .05).astype('u1')
        s.check(bare, f); return plate if out is None else out
    def check(s, bare, f):
        """plate, matte and table must come out of ONE run of the same scene. If they do not, black holes stand in the film where pictures should be"""
        x = float((bare.max(-1) > .3).mean()) * 100
        if x > BARE: s.holes[f] = round(x, 2)
    def verdict(s, stop):
        if not s.holes: return
        k = sorted(s.holes); print(f'HOLES: {len(k)} pictures have matte that no card covers (more than {BARE} % of the picture), 3D frames {k[0]}-{k[-1]}, beats {k[0] / s.t["beat"]:.2f}-{k[-1] / s.t["beat"]:.2f}, worst {max(s.holes.values())} %. Plate, matte and cards.json are not from the same run: render the take again.', flush=True)
        if stop: raise SystemExit(1)
BARE = .4
def writer(path, w, h, fps, crf): os.makedirs(os.path.dirname(path), exist_ok=True); return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
def movie(plate, matte, table, out, crf, first, hold=1, size=None, beats=None):
    """first = the 3D frame of the first picture of the file; hold = the plate shows every frame this often"""
    w, h, fps = probe(plate); t = json.load(open(table)); W = size or w; H = round(W * h / w / 2) * 2; T = Take(t, W, H); T.load(); a, b = (round(v * t['beat']) for v in beats) if beats else (None, None); skip = max(0, a - first) if beats else 0; n = b - a if beats else None; tmp = f"{out[:-4]}.part{os.getpid()}.mp4"; o = writer(tmp, W, H, fps, crf)
    def one(q): i, (p, m) = q; f = first + skip + i; g = f - f % hold; return T.put(p, m, g, (f - g) / t['fps'])
    with ThreadPoolExecutor(4) as X:
        batch = []; k = 0
        for q in enumerate(zip(film(plate, W, H, skip=skip, n=n), film(matte, W, H, True, skip=skip, n=n))):
            batch.append(q)
            if len(batch) == 16: [o.stdin.write(f.tobytes()) for f in X.map(one, batch)]; k += 16; batch = []
        [o.stdin.write(f.tobytes()) for f in X.map(one, batch)]
    o.stdin.close(); assert o.wait() == 0
    if T.holes and '/takes/' in out: os.remove(tmp); T.verdict(True)      # the film stops here; a small clip is only told
    os.replace(tmp, out); print('REAL', out, flush=True); T.verdict(False)
def stills(n, kind):
    from PIL import Image, ImageOps
    d = f'{B}/film/{n}'; t = json.load(open(f'{d}/cards.json')); P = sorted((p for p in glob.glob(f'{d}/{kind}-*.png') if re.fullmatch(kind + r'-[\d.]+\.png', os.path.basename(p)) and os.path.exists(p[:-4] + '-matte.png')), key=lambda p: float(os.path.basename(p)[len(kind) + 1:-4])); new = max(map(os.path.getmtime, P)); P = [p for p in P if new - os.path.getmtime(p) < (260 if kind == 'test' else 3600)]      # a strip takes its time, a test sheet is made at once
    T = {}; I = []; O = []
    for p in P:
        a = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB); m = cv2.cvtColor(cv2.imread(p[:-4] + '-matte.png'), cv2.COLOR_BGR2RGB); h, w = a.shape[:2]; T.setdefault((w, h), Take(t, w, h)); v = float(os.path.basename(p)[len(kind) + 1:-4]); f = round(v * t['beat']) if kind == 'test' else round(v); r = T[(w, h)].put(a, m, f); O.append(r)
        if kind == 'test': cv2.imwrite(p[:-4] + '-real.png', cv2.cvtColor(r, cv2.COLOR_RGB2BGR))
    [v.verdict(False) for v in T.values()]
    if kind == 'strip': o = writer(f'{B}/film/{n}-strip-real.mp4', O[0].shape[1], O[0].shape[0], 15, 18); [o.stdin.write(x.tobytes()) for x in O]; o.stdin.close(); o.wait()
    k = 400 if len(O) > 3 and kind == 'test' else 540 if kind == 'test' else 216; c = min(5 if kind == 'test' else 10, len(O)); I = [Image.fromarray(x).resize((k, round(k * x.shape[0] / x.shape[1])), Image.LANCZOS) for x in O]; h = I[0].height; s = Image.new('RGB', (c * k, -(-len(I) // c) * h)); [s.paste(x, (i % c * k, i // c * h)) for i, x in enumerate(I)]; s.save(f'{B}/film/{n}-{kind}-real.jpg', quality=91); print('SHEET', f'{B}/film/{n}-{kind}-real.jpg')
def means():
    b = book(); N = {}
    for d in ('open', 'sentosa', 'city', 'race', 'home'):
        for p in sorted(glob.glob(f'{R}/assets/v2/{d}/*.*')) + sorted(glob.glob(f'{R}/assets/v2/cards/{d}-*.mp4')):
            x = os.path.splitext(p)[1]; k = f"{d}/{os.path.basename(p)[:-len(x)].removeprefix(d + '-')}"
            if x not in ('.jpg', '.png', '.mp4') or (k in N and not (x == '.mp4' and '/cards/' in p or x == '.mp4')): continue
            N[k] = p
    for k, p in N.items():
        if p.endswith('.mp4'): w, h, _ = probe(p); F = list(raw(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'fps=4,scale=96:{round(96 * h / w)}:in_color_matrix=bt709:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], 96, round(96 * h / w)))
        else: F = [cv2.cvtColor(cv2.resize(cv2.imread(p, cv2.IMREAD_COLOR), (96, 128), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)]
        N[k] = (p, [round(float(v), 4) for v in np.mean([LIN[f].mean((0, 1)) for f in F], 0)])
    b = book()      # again: others write too
    for k, (p, m) in N.items(): e = b.setdefault(k, {}); e.setdefault('src', os.path.relpath(p, R)); e.setdefault('start', 0.); e.setdefault('speed', 1.); e.setdefault('focus', [.5, .5]); e['mean'] = m
    write(b); print(len(b), 'clips')
def write(b): open(BOOK + '.tmp', 'w').write('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(b[k], ensure_ascii=False)}' for k in sorted(b)) + '\n}\n'); os.replace(BOOK + '.tmp', BOOK)
if __name__ == '__main__':
    A = sys.argv[1:]; opt = lambda k: A[A.index(k) + 1] if k in A else None
    if A[0] == 'means': means(); sys.exit()
    n = A[0]; size = int(opt('--size')) if opt('--size') else None; beats = tuple(float(v) for v in opt('--beats').split(',')) if opt('--beats') else None
    if '--test' in A: stills(n, 'test')
    elif '--strip' in A: stills(n, 'strip')
    elif '--daily' in A: d = f'{B}/daily/view/{n}'; t = json.load(open(f'{d}-cards.json')); movie(f'{d}.mp4', f'{d}-matte.mov', f'{d}-cards.json', opt('--out') or f'{R}/drafts/{n}.mp4', 20, 0, t.get('step', 1), size, beats)
    else: d = f'{R}/assets/v2/3d/{n}'; movie(f'{d}.mp4', f'{d}-matte.mp4', f'{d}-cards.json', opt('--out') or f'{R}/assets/v2/takes/{n}.mp4', 12, -4, json.load(open(f'{d}-cards.json')).get('step', 1), size, beats)
