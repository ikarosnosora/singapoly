"""The photo album in the Jewel, the last card of the film (take I).
    python compose/album.py        photos/*  ->  assets/v2/live/home/album.mp4, and its line in cards.json
Then  python compose/events.py I   puts it on the card. Nothing has to be rendered in 3D again when the photos change.

photos/: photos in the order of their names (01.heic, 02.mov ...). A live photo = its .mov (a .heic with the same name beside it is only used when there is no .mov). Empty folder: stand-ins.
photos/crop.json, only when a picture is cut badly: {"02": [x, y, nearer]} = middle of what one wants to see (0-1), 1 = as much as fits, 1.3 = nearer.
SLOTS beats in all; every photo has the same time, the last one LAST times as long: 7 photos = 6 x 3.7 beats and 5.6."""
import glob, json, os, re, subprocess, sys
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BEAT = 28 / 60; FPS = 30; W, H = 1080, 1440
SLOTS = 28; LAST = 1.5; LEAD = 1.; TAIL = 1.6; FADE = .42      # beats, beats while the card turns up, beats after, seconds
OUT = f'{R}/assets/v2/live/home/album.mp4'
STAND_IN = ['home/83', 'sentosa/16', 'open/mirror', 'city/32', 'home/80']
LIN = np.array([(v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4 for v in range(256)], 'f4')
def enc(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * np.power(np.maximum(a, 1e-7), 1 / 2.4) - .055)
VIDEO = ('.mov', '.mp4', '.m4v')
def pictures(folder=None):
    folder = folder or os.path.join(R, 'photos')
    by = {}
    for p in sorted(glob.glob(f'{folder}/*')):
        s, x = os.path.splitext(os.path.basename(p)); x = x.lower()
        if x in VIDEO + ('.heic', '.jpg', '.jpeg', '.png'): by.setdefault(s, {})[x] = p
    cut = json.load(open(f'{folder}/crop.json')) if os.path.exists(f'{folder}/crop.json') else {}
    got = [(next((f[x] for x in VIDEO if x in f), None) or next(iter(f.values())), cut.get(s)) for s, f in sorted(by.items(), key=lambda q: [int(v) if v.isdigit() else v for v in re.split(r'(\d+)', q[0])])]
    if got: return got, True
    b = json.load(open(f'{R}/cards.json')); return [(f"{R}/{b[n]['src']}", [*b[n]['focus'], b[n].get('close', 1.)]) for n in STAND_IN if n in b and os.path.exists(f"{R}/{b[n]['src']}")], False
def timing(n):
    """Seconds from the card starting to rise, including both dissolve handles.
    Shared by the frame encoder and the v4 sound mix (no OpenCV needed there)."""
    each = SLOTS * BEAT / (n - 1 + LAST)
    total = round((LEAD + SLOTS + TAIL) * BEAT * FPS)
    cuts = [LEAD * BEAT + each * i for i in range(1, n)]
    span = [(0 if i == 0 else cuts[i - 1] - FADE / 2, total / FPS if i == n - 1 else cuts[i] + FADE / 2) for i in range(n)]
    return each, total, span
def read(p):
    """-> frames RGB u8, upright, long side at most 2400"""
    import cv2
    if p.lower().endswith(VIDEO):
        q = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,color_transfer:stream_side_data=rotation', '-of', 'json', p], capture_output=True, text=True).stdout)['streams'][0]
        w, h = q['width'], q['height']; turn = next((abs(int(float(d['rotation']))) for d in q.get('side_data_list', []) if 'rotation' in d), 0)
        if turn % 180: w, h = h, w
        k = min(1, 2400 / max(w, h)); w, h = round(w * k / 2) * 2, round(h * k / 2) * 2
        hdr = 'zscale=t=linear:npl=203,tonemap=hable:desat=0,zscale=p=bt709:t=bt709:m=bt709:r=tv,' if q.get('color_transfer') in ('arib-std-b67', 'smpte2084') else ''
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-an', '-vf', f'{hdr}fps={FPS},scale={w}:{h}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
        return list(np.frombuffer(raw, 'u1').reshape(-1, h, w, 3))
    if p.lower().endswith('.heic'):
        t = f'{R}/blender/out/album-still.jpg'; os.makedirs(os.path.dirname(t), exist_ok=True); subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '95', '-Z', '2400', '-m', '/System/Library/ColorSync/Profiles/sRGB Profile.icc', p, '--out', t], check=True, capture_output=True); p = t
    im = cv2.cvtColor(cv2.imread(p, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB); k = min(1, 2400 / max(im.shape[:2])); return [cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im]
def middle(im):
    """where the faces are, else the middle, a little above"""
    import cv2
    g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY); k = 900 / max(g.shape); g = cv2.resize(g, None, fx=k, fy=k)
    try: f = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml').detectMultiScale(g, 1.08, 7, minSize=(48, 48))
    except Exception: f = []
    if not len(f): return .5, .46, 1.
    f = np.array(f, 'f4'); x0, y0, x1, y1 = f[:, 0].min(), f[:, 1].min(), (f[:, 0] + f[:, 2]).max(), (f[:, 1] + f[:, 3]).max(); return (x0 + x1) / 2 / g.shape[1], ((y0 + y1) / 2 + (y1 - y0) * .5) / g.shape[0], 1.
class Photo:
    def __init__(s, p, cut):
        s.F = read(p); h, w = s.F[0].shape[:2]; x, y, near = (*cut, 1.)[:3] if cut else middle(s.F[len(s.F) // 2]); s.cw = min(w, h * W / H) / near; s.ch = s.cw * H / W
        s.x, s.y = (min(max(v * n - c / 2, 0), n - c) for v, n, c in ((x, w, s.cw), (y, h, s.ch))); s.still = len(s.F) == 1; s.name = os.path.basename(p)
    def at(s, t, whole):
        """t = seconds since it began to show, whole = seconds it shows. The middle of the clip stands in the middle of its time; a short clip runs back"""
        import cv2
        n = len(s.F); i = 0
        if not s.still: i = int(round((n - 1) / 2 + (t - whole / 2) * FPS)); i = abs(i) if i < 0 else i; i = max(0, 2 * (n - 1) - i) if i > n - 1 else i
        z = 1 + (.03 * t / whole if s.still else 0); cw, ch = s.cw / z, s.ch / z; x, y = s.x + (s.cw - cw) / 2, s.y + (s.ch - ch) / 2
        return cv2.warpAffine(s.F[i], np.float32([[W / cw, 0, -x * W / cw], [0, H / ch, -y * H / ch]]), (W, H), flags=cv2.INTER_AREA if cw > W * 1.4 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def main():
    P, own = pictures(); P = [Photo(*q) for q in P]; n = len(P); each, total, span = timing(n)
    os.makedirs(os.path.dirname(OUT), exist_ok=True); tmp = OUT.replace('.mp4', '-new.mp4')
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    m = []
    for f in range(total):
        t = f / FPS; a = np.zeros((H, W, 3), 'f4')
        for i, p in enumerate(P):
            t0, t1 = span[i]
            if t0 <= t < t1:
                u = min(1 if i == 0 else (t - t0) / FADE, 1 if i == n - 1 else (t1 - t) / FADE, 1); u = u * u * (3 - 2 * u); a += LIN[p.at(t - t0, t1 - t0)] * u
        m.append(a[::8, ::8].mean((0, 1))); e.stdin.write((enc(a) * 255 + .5).astype('u1').tobytes())
    e.stdin.close(); assert e.wait() == 0; os.replace(tmp, OUT)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import events
    b = events.book(); b['home/album'] = dict(src=os.path.relpath(OUT, R), start=0., speed=1., focus=[.5, .5], mean=[round(float(v), 4) for v in np.mean(m, 0)], end='hold', close=1.); events.write(b)
    print('ALBUM', 'own photos' if own else 'stand-ins', n, 'photos', round(each / BEAT, 2), 'beats each', [p.name for p in P])
if __name__ == '__main__': main()
