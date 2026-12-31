"""The sea comes up behind the falling durian: the last frames of 88-towel and the first of J.

python compose/sea.py look     sheet of the frames, writes nothing else
python compose/sea.py          writes assets/v2/takes/88-towel.mp4 and J.mp4 from the copies in blender/keep
python compose/sea.py 88-towel     only that take
The water is J's own, taken from its first clear frame, laid in only where the picture is blue."""
import cv2, numpy as np, subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..')
NEW = 'blender/keep/88-towel.mp4'      # hand.py 88-towel --out <this>: the arm throws from the right
SRC = {'88-towel': NEW, 'J': 'blender/keep/J.mp4'}; H = 4; END = 168      # handles, length of 88-towel. n = frame counted from the cut to J
for _p in SRC.values():
    if not os.path.isfile(_p): sys.exit(f'{_p} is missing: copy the take out of assets/v2/takes to this place first. This script reads the untouched copy and writes the new one to assets/v2/takes')
FIRST, FULL = -11, 7; W, HH = 1080, 1920; C = (540., 1040.)      # the point we fall towards: under the piece
F = {}
def read(p):      # OpenCV's own reader takes the wrong matrix, the colours would move
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+full_chroma_inp', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE, check=True).stdout, 'u1'); return a.reshape(-1, HH, W, 3)
for k, p in SRC.items(): F[k] = read(p)
def teal(f):      # how much of the pixel is the blue behind the piece
    g = f.astype('f4'); d = g[..., 0] - g[..., 2]; ref = max(20., np.percentile(d[1300:1900], 50)); return np.clip((d / ref - .12) / .78, 0, 1)[..., None]
p7 = F['J'][H + FULL].astype('f4'); m = teal(F['J'][H + FULL])[..., 0]; hole = cv2.GaussianBlur(cv2.dilate((m < .6).astype('f4'), np.ones((45, 45))), (0, 0), 9)[..., None]
w = 1 - hole[..., 0]; D = p7 - cv2.GaussianBlur(p7 * w[..., None], (0, 0), 70) / np.maximum(cv2.GaussianBlur(w, (0, 0), 70), 1e-3)[..., None]
D = D * (1 - hole) + np.roll(D, 520, 0) * hole      # water where the piece was
# a sheet of water wide enough for the start of the fall: the same piece laid around itself, never as a mirror image, the edges running into each other
O, PX, PY = 240, W, HH; sheet = np.zeros((HH + 2 * PY - 2 * O, W + 2 * PX - 2 * O, 3), 'f4'); ww = np.zeros(sheet.shape[:2], 'f4')
r = lambda L: np.clip(np.minimum(np.arange(L) + .5, L - np.arange(L) - .5) / O, 0, 1); wt = np.outer(r(HH), r(W)).astype('f4'); wt = wt * wt * (3 - 2 * wt)
R180 = D[::-1, ::-1]; KIND = {(0, 0): D, (-1, 0): R180, (1, 0): R180, (0, -1): R180, (0, 1): D[::-1], (-1, -1): D, (1, 1): D[:, ::-1], (-1, 1): D[:, ::-1], (1, -1): D}
for (a, b), t in KIND.items():
    y, x = PY - O + a * (HH - O), PX - O + b * (W - O); sheet[y:y + HH, x:x + W] += t * wt[..., None]; ww[y:y + HH, x:x + W] += wt ** 2
D9 = sheet / np.sqrt(np.maximum(ww, .05))[..., None]; OX, OY = PX - O, PY - O; D9[OY + O:OY + HH - O, OX + O:OX + W - O] = D[O:HH - O, O:W - O]
base = p7[1300:1900].mean((0, 1))
own = []      # what J shows of it already
for n in range(0, FULL + 1):
    f = F['J'][H + n].astype('f4'); t = teal(f)[..., 0] > .9; x = (f - cv2.GaussianBlur(f, (0, 0), 70))[t]; y = D[t]; own.append(float((x * y).sum() / (y * y).sum()))
own = np.clip((np.array(own) - own[0]) / (own[-1] - own[0]), 0, 1)
ease = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., (v - a) / (b - a))))
def scale(n): u = max(0., (FULL - n) / (FULL - FIRST)); return float(np.exp(-1.0 * u ** 1.7))
gx, gy = np.meshgrid(np.arange(W, dtype='f4'), np.arange(HH, dtype='f4'))
def sea(n):
    out = 0; K = 14
    for q in range(K):
        s = scale(n - .25 + .5 * q / (K - 1)); out = out + cv2.remap(D9, (gx - C[0]) / s + C[0] + OX, (gy - C[1]) / s + C[1] + OY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return out / K
def frame(n):
    f = F['88-towel'][H + END + n] if n < 0 else F['J'][H + n]; f = f.astype('f4')
    if not FIRST <= n < FULL: return f
    g = max(0., ease(FIRST - 1, FULL - 1, n) - (own[n] if n >= 0 else 0.)); t = teal(f); bright = f[1300:1900].mean((0, 1)) / base
    return np.clip(f + t * g * sea(n) * bright, 0, 255)
def write(k, path):
    a = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{HH}', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-preset', 'medium', '-crf', '9', '-g', '1', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', path], stdin=subprocess.PIPE)
    rng = np.random.default_rng(3)
    for i, f in enumerate(F[k]):
        n = i - H - (END if k != 'J' else 0)
        if FIRST <= n < FULL: f = np.clip(frame(n) + rng.random((HH, W, 1)) - .5, 0, 255).round().astype('u1')      # a grain of half a step against bands
        a.stdin.write(f.tobytes())
    a.stdin.close(); assert a.wait() == 0
if __name__ == '__main__':
    print('own', own.round(2))
    if sys.argv[1:] == ['look']:
        ns = list(range(-12, 8)); T = [cv2.resize(frame(n).astype('u1'), (270, 480), interpolation=cv2.INTER_AREA) for n in ns]; o = __import__('tempfile').gettempdir() + '/sea/'; os.makedirs(o, exist_ok=True)
        cv2.imwrite(o + 'b.jpg', np.vstack([np.hstack(T[:10]), np.hstack(T[10:])]), [1, 88]); cv2.imwrite(o + 'one.jpg', np.hstack([frame(n).astype('u1')[::2, ::2] for n in (-5, 0, 6)]))
    else:
        for k in sys.argv[1:] or F: write(k, f'blender/out/{k}-sea.mp4'); os.replace(f'blender/out/{k}-sea.mp4', f'assets/v2/takes/{k}.mp4'); print(k, len(F[k]))
