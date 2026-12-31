"""Out through the glass of the Jewel: take I at 60 fps, frames 48 to 52.5 of the take in half steps (local beat 3.43 to 3.75).

    python compose/dome.py look     a sheet, writes nothing else      (LOOK=folder, SRC=folder with f####.png instead of the film)
    python compose/dome.py put      blender/out/film/ride60/I-join.mp4 (compose/ride60.py) -> I-dome.mp4 beside it, which compose/wet.py reads

The shell stands so close to the lens that its veil and its rim cut the picture. Here the same frames exist without it:
bare = garden and town, no shell at all (BARE=3); open = with the steel net, no panes (BARE=1). Both are pictures of the take itself,
    FPS60=1 SPAN=48.5:52.5 TAG=-bare1 BARE=1 ./takes-final 1 I      FPS60=1 SPAN=48.5:52.5 TAG=-bare3 BARE=3 ./takes-final 1 I
fetched to blender/out/film/I-60-bare1 and I-60-bare3, f0297.png to f0305.png: number = 2 * (frame + 100). The switch BARE is in models/jewel_exterior.py.
The shell comes in with its distance from the lens, out of focus at first, and the low sun runs over the pane we just left."""
import cv2, numpy as np, subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); cv2.setNumThreads(4)
W, H, HANDLE = 1080, 1920, 4; C = (540., 1060.)      # the point the flight leads away from
RIDE = 'blender/out/film/ride60'; SRC, OUT = os.environ.get('SRC', f'{RIDE}/I-join.mp4'), f'{RIDE}/I-dome.mp4'; PLATES = os.environ.get('PLATES', 'blender/out/film/I-60'); A, B = 48, 52.5; N = [A + i / 2 for i in range(10)]; num = lambda n: round(2 * (n + 100))
gx, gy = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4')); dx, dy = gx - C[0], gy - C[1]
lin = lambda a: (a.astype('f4') / 255) ** 2.2
smooth = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - a) / (b - a), 0, 1))
def read(p, a=0, n=None):      # OpenCV's own reader takes the wrong matrix, the colours would move
    q = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a / 60), '-i', p, *(['-frames:v', str(n)] if n else []), '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+full_chroma_inp', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    while len(b := q.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(b, 'u1').reshape(H, W, 3)
    q.wait()
def zoom(img, amount, K=24):
    """smear along the flight: every point over +-amount of its distance from C"""
    if amount <= 0: return img
    out = 0
    for q in range(K):
        s = 1 + amount * (2 * q / (K - 1) - 1); out = out + cv2.remap(img, C[0] + dx * s, C[1] + dy * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return out / K
#        smear of the whole picture, light, size of the pane
KEY = {48: (0., .07, 1.5), 48.5: (.012, .30, 1.5), 49: (.030, 1., 1.5), 50: (.016, .38, 1.), 51: (0., .12, .65), 52: (0., .035, .43), 53: (0., .010, .30)}
def key(n):      # between two of them: smear evenly, light and size by factors
    if n in KEY: return KEY[n]
    a, b = KEY[int(n)], KEY[int(n) + 1]; return (a[0] + b[0]) / 2, (a[1] * b[1]) ** .5, (a[2] * b[2]) ** .5
GOLD, ROSE = np.array([.34, .64, 1.], 'f4'), np.array([.24, .33, 1.], 'f4')      # b g r, linear: the sun on the horizon and the air around it
def shell(n, F, bare, open_):
    if n == 48.5: return (.7 - .66 * smooth(1350, 1620, gy))[..., None] * (open_ - bare) + (.34 - .32 * smooth(1300, 1600, gy))[..., None] * (F - open_)      # the pane right at the lens: a breath of its veil, none of the shapes it mirrors below
    if n != int(n): return .5 * (shell(int(n), F, bare, open_) + shell(int(n) + 1, F, bare, open_))
    if n > 52: return F - bare
    """how much of the shell is there. What is nearest to the lens has no shape yet: at 50 the rim, which lies level with the eye, and the arch of the entrance under us"""
    if n == 49: return (.46 - .34 * smooth(1000, 1400, gy))[..., None] * (open_ - bare)
    if n == 50:
        rim = 590 + 95 * (dx / 540) ** 2; up = smooth(rim, rim + 380, gy); low = smooth(1080, 1330, gy)
        return (up * (1 - low) * .44)[..., None] * (F - bare) + (up * low * .40)[..., None] * (open_ - bare)
    a, arch = {51: (.70, .42), 52: (.93, .84)}[n]; w = a + (arch - a) * smooth(1090, 1230, gy)
    return a * (open_ - bare) + w[..., None] * (F - open_)
def glint(img, size, k):
    """the low sun in the pane: one bright place over the horizon, a sheen that slides with the pane, and rays along the flight. The garden below stays dark"""
    spot = lambda x, y, sx, sy: np.exp(-((gx - x) / sx) ** 2 / 2 - ((gy - y) / sy) ** 2 / 2)[..., None]
    X, Y = C[0] - 120 * size, 1060 - 330 * size; core = .95 * spot(X, Y, 200 * size, 105 * size); halo = .34 * spot(X, Y, 430 * size, 250 * size)
    x, y = (gx - X) / (540 * size), (gy - Y) / (540 * size); u, v = x * .90 - y * .44, x * .44 + y * .90
    sheen = zoom((np.exp(-((v + .22 * u * u) / .13) ** 2 - (u / .85) ** 2) + .45 * np.exp(-((v - .40 + .2 * u * u) / .07) ** 2 - (u / .7) ** 2)).astype('f4'), .10)[..., None]
    hot = np.clip(img - .34, 0, None); small = cv2.resize(hot, (W // 2, H // 2), interpolation=cv2.INTER_AREA); small = cv2.GaussianBlur(small, (0, 0), 5); full = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    rays = 0
    for q in range(40):
        s = 1 / (1 + .75 * q / 39); rays = rays + (1 - q / 39) ** 1.5 * cv2.remap(full, C[0] + dx * s, C[1] + dy * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    bloom = cv2.resize(cv2.GaussianBlur(small, (0, 0), 40), (W, H), interpolation=cv2.INTER_CUBIC)
    return k * (core * GOLD + halo * ROSE + .13 * sheen * ROSE + .55 * rays / 16 + .8 * bloom)
def frame(n, f):
    amount, light, size = key(n); base = lin(f)
    if n >= 48.5:      # until then we are still inside
        bare, open_ = (lin(cv2.resize(cv2.imread(f'{PLATES}-{k}/f{num(n):04d}.png'), (W, H), interpolation=cv2.INTER_CUBIC)) for k in ('bare3', 'bare1')); base = np.clip(bare + shell(n, base, bare, open_), 0, None).astype('f4')
        k = (.25 + .75 * smooth(420, 760, gy))[..., None]; base = base * (1 - k) + zoom(base, amount) * k      # the sky is far away and hardly smears
    return 255 * np.clip(1 - (1 - np.clip(base, 0, 1)) * np.exp(-glint(base, size, light)), 0, 1) ** (1 / 2.2)      # light over light, it never clips
def source():
    T = [44 + i / 2 for i in range(24)]
    if os.path.isdir(SRC): return {n: cv2.imread(f'{SRC}/f{num(n):04d}.png') for n in T if os.path.exists(f'{SRC}/f{num(n):04d}.png')}
    return dict(zip(T, read(SRC, 2 * (HANDLE + 44), 24)))
def done(S):
    r = np.random.default_rng(3); return {n: np.clip(frame(n, S[n]) + r.random((H, W, 1)) - .5, 0, 255).round().astype('u1') for n in N}      # a grain of half a step against bands
def write(src, out, D):
    a = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-preset', 'medium', '-crf', '9', '-g', '1', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', out], stdin=subprocess.PIPE); c = 0
    for f in read(src): a.stdin.write(D.get(c / 2 - HANDLE, f).tobytes()); c += 1
    a.stdin.close(); assert a.wait() == 0; return c
if __name__ == '__main__':
    S = source(); D = done(S); mode = (sys.argv[1:] + ['look'])[0]
    if mode == 'put': print('put', OUT, write(SRC, OUT, D), 'pictures')
    else:
        o = os.environ.get('LOOK', 'blender/out/film/ride60'); os.makedirs(o, exist_ok=True); T = [cv2.resize(D.get(n, S[n]), (360, 640), interpolation=cv2.INTER_AREA) for n in sorted(S) if 47 <= n <= 53.5]
        T += [np.zeros_like(T[0])] * (-len(T) % 7); cv2.imwrite(o + '/dome-look.jpg', np.vstack([np.hstack(T[i:i + 7]) for i in range(0, len(T), 7)]), [1, 91]); [cv2.imwrite(f'{o}/dome-{num(n):04d}.png', x) for n, x in D.items() if os.environ.get('LOOK')]; print(o + '/dome-look.jpg')
