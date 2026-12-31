"""Inside the gel: the ten blue frames between the opened gel (end of E) and the night island (start of F) get light and bubbles.

python compose/gel.py look     a sheet, writes nothing else
python compose/gel.py E|F      writes that take into assets/v2/takes from the copy in blender/keep
n = frame counted from the cut; everything here depends on n alone, so both takes show the same through the dissolve."""
import cv2, numpy as np, subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); cv2.setNumThreads(4)
W, H = 1080, 1920; C = np.array([540., 1010.]); A, B = -6, 12; HANDLE = 4
OFF = {'E': HANDLE + 196, 'F': HANDLE}; SRC = {'E': 'blender/keep/E.mp4', 'F': 'blender/keep/F.mp4'}
for _p in SRC.values():
    if not os.path.isfile(_p): sys.exit(f'{_p} is missing: copy the take out of assets/v2/takes to this place first. This script reads the untouched copy and writes the new one to assets/v2/takes')
rng = np.random.default_rng(42); ease = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1))
gx, gy = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4')); rr = np.hypot((gx - C[0]) / 760, (gy - C[1]) / 1150)
def noise(s, seed): r = np.random.default_rng(seed); a = cv2.GaussianBlur(r.normal(size=(2400, 2400)).astype('f4'), (0, 0), s); return a / a.std()
n1, n2, n3 = noise(46, 1), noise(110, 2), noise(75, 3)
# broad soft light in the gel, and finer lobes of it that smear outwards as we go through
fold = np.clip(n1 * .75 + .5 * n2 - .35, 0, 2.0) ** 1.25; glow = np.clip(n2 * .8 + .1, 0, 2.2)
def zoom(img, s): return cv2.remap(img, ((gx - C[0]) / s + 1200).astype('f4'), ((gy - C[1]) / s + 1200).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def light(n):
    k = lambda v: float(1.05 * np.exp(.105 * (v + 4))); f = sum(zoom(fold, k(n) * (1 + .5 * (q / 15 - .5))) for q in range(16)) / 16; g = zoom(glow, k(n) * .8)
    return f, g
N = 40; P = np.stack([rng.uniform(-1.05, 1.05, N) * 620, rng.uniform(-1.05, 1.05, N) * 1080, rng.uniform(1.3, 5.6, N)], 1); R = rng.uniform(12, 34, N) * rng.choice([1, 1, 1.9], N)
def bubbles(n):
    ring, spark, inside = (np.zeros((H, W), 'f4') for _ in range(3)); S = .3
    for i in range(N):
        zc = P[i, 2] - .2 * (n + 6)
        if zc < .3: continue
        way = float(np.hypot(*P[i, :2])) * 1.25 * .2 * S / zc ** 2; Q = int(np.clip(way / (R[i] * 1.25 / zc * .16), 3, 40))      # as many steps as the smear needs to be smooth
        for q in range(Q):
            t = n + S * (q / (Q - 1) - .5); z = P[i, 2] - .2 * (t + 6)
            if z < .28 or z > 5: continue
            x, y = C + P[i, :2] * 1.25 / z; r = R[i] * 1.25 / z; blur = 1.2 + 15 * abs(1 / z - .62) * (1 if z > 1.6 else 1.5); m = int(r + 3 * blur + 3); x0, x1, y0, y1 = int(x) - m, int(x) + m, int(y) - m, int(y) + m
            a0, a1, b0, b1 = max(0, x0), min(W, x1), max(0, y0), min(H, y1)
            if a1 <= a0 or b1 <= b0: continue
            X, Y = gx[b0:b1, a0:a1] - x, gy[b0:b1, a0:a1] - y; d = np.hypot(X, Y); w = r * .13 + blur * .7; op = float(np.clip((5 - z) / 1.5, 0, 1) * np.clip((z - .28) / .4, 0, 1) * min(1., (r / (r + 1.3 * blur)) ** 1.2 * 1.5)) / Q
            side = .55 - .45 * (X + Y * 1.3) / (d + 1e-3) / 1.64      # lit from above left
            ring[b0:b1, a0:a1] += op * np.exp(-((d - r * .88) / w) ** 2) * (.45 + .75 * side); inside[b0:b1, a0:a1] += op * np.clip((r + blur - d) / (2 * blur), 0, 1) * (.35 + .65 * (1 - side))
            hx, hy = X + r * .42, Y + r * .48; spark[b0:b1, a0:a1] += op * np.exp(-(hx * hx + hy * hy) / (2 * (r * .13 + blur * .45) ** 2)) * min(1., 1.4 * r / (r + 2 * blur))
    return ring, spark, inside
BASE = np.array([153., 48., 1.], 'f4')
def frame(f, n):
    f = f.astype('f4')
    if not A < n < B: return f
    blue = np.clip((f[..., 0] - f[..., 2] - 95) / 45, 0, 1) if n < -1 else np.ones((H, W), 'f4'); blue = cv2.GaussianBlur(blue, (0, 0), 7)
    g = ease(A, -2.2, n) * (1 - ease(4.5, B, n)); lum = (f[..., 0].mean() / 153 if n > 0 else 1.) ** .7
    F_, G_ = light(n); r, s, i = bubbles(n); shade = 1 + (.22 - .52 * rr ** 1.7) * .9
    add = (F_[..., None] * np.array([78, 47, 18], 'f4') + G_[..., None] * np.array([52, 26, 34], 'f4') * (1.15 - .5 * rr[..., None]) + r[..., None] * np.array([110, 104, 66], 'f4') + s[..., None] * np.array([150, 200, 190], 'f4') + i[..., None] * np.array([20, 16, 3], 'f4'))
    k = (blue * g)[..., None]; o = f * (1 + k * (shade[..., None] - 1)) + add * k * lum
    return 255 - np.where(o > 200, 55 * np.exp(-(o - 200) / 55), 255 - o)      # soft shoulder
def reader(p, a=0, n=None): return subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a / 30), '-i', p, *(['-frames:v', str(n)] if n else []), '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+full_chroma_inp', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
def frames(p, a=0, n=None):
    q = reader(p, a, n)
    while len(b := q.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(b, 'u1').reshape(H, W, 3)
    q.wait()
if __name__ == '__main__':
    T = __import__('tempfile').gettempdir() + '/gel/'; os.makedirs(T, exist_ok=True)
    if sys.argv[1:] == ['look']:
        E = list(frames(SRC['E'], OFF['E'] - 8, 8)); F = list(frames(SRC['F'], OFF['F'], 14)); S = [frame(f, n) for f, n in zip(E + F, range(-8, 14))]
        t = [cv2.resize(x, (246, 437), interpolation=cv2.INTER_AREA) for x in S]; cv2.imwrite(T + 'b.jpg', np.vstack([np.hstack(t[:11]), np.hstack(t[11:])]), [1, 90]); cv2.imwrite(T + 'one.jpg', np.hstack([S[k + 8][::2, ::2] for k in (-3, 0, 4)]).astype('u1'), [1, 92])
    else:
        k = sys.argv[1]; out = f'blender/out/{k}-gel.mp4'; g = np.random.default_rng(3); c = 0
        a = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-preset', 'medium', '-crf', '9', '-g', '1', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', out], stdin=subprocess.PIPE)
        for f in frames(SRC[k]):
            n = c - OFF[k]; c += 1
            if A < n < B: f = np.clip(frame(f, n) + g.random((H, W, 1)) - .5, 0, 255).round().astype('u1')
            a.stdin.write(f.tobytes())
        a.stdin.close(); assert a.wait() == 0; os.replace(out, f'assets/v2/takes/{k}.mp4'); print(k, c)
