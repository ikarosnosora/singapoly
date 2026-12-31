"""The hen crosses the road of take D: the flat cut-out of the real one, with her shadow, standing on the board. On this Mac only.
    cd blender; python shots/take_city.py hen          after every change of the camera of take D: where she walks (blender/out/take_city/hen.json)
    python compose/hen.py in.mp4 out.mp4 [first]                  puts her into a film of the take (any size, 30 fps); first = number of its first picture, -4 if the handles are in it (default: from the length)
    python compose/hen.py --test | --strip                        into blender/out/film/D/test-*-real.png (or test-*.png) -> D-test-hen.jpg; the strip -> D-strip-hen.mp4
She walks 28 pictures; from picture 23 on the walk goes on at 6 (the same step). When and how slowly, and where she stops: HEN, REST, PACE in blender/shots/take_city.py. A planted foot stays where it is because the way per picture is measured in the clip."""
import sys, json, glob, re, os, subprocess, cv2, numpy as np; from pathlib import Path
R = Path(__file__).resolve().parents[1]; WAY = R / 'blender/out/take_city/hen.json'; WALK = R / 'assets/v2/sentosa/26'
for p, w in ((WAY, 'run  cd blender; python shots/take_city.py hen  first'), (WALK, 'the walk as cut-out pictures 0000.webp ... 0022.webp, 760 x 700 with alpha, feet at line 660. Those of the film come from a private clip')):
    if not p.exists(): raise SystemExit(f'{p} is missing: {w}')
J = json.load(open(WAY)); FR = {int(k): v for k, v in J['frames'].items()}; CELL = np.float32([[0, 0], [760, 0], [760, 700], [0, 700]])
_pics = {}
def pic(step):
    """the picture of the walk; in the clip her feet are on average 20 lines above the line of the ground, and 46 in the one on which she stands still (REST in take_city.py): she is let down by that"""
    i = max(0, int(step + 1e-6)); i = i if i < 23 else 6 + (i - 6) % 17; d = round(20 + 26 * np.exp(-((step - 31.4) / 1.2) ** 2))
    if (i, d) not in _pics: a = cv2.imread(str(R / f'assets/v2/sentosa/26/{i:04d}.webp'), cv2.IMREAD_UNCHANGED).astype('f4') / 255; a[..., :3] *= a[..., 3:]; a = np.roll(a, d, 0); a[:d] = 0; _pics[i, d] = a
    return _pics[i, d]
def put(img, f):
    """img = BGR picture of the take, f = its number (0 = first picture of the film cut)"""
    q = FR.get(f)
    if not q or max(x for c in q['sub'] for x, _ in c['card']) < 0 or min(x for c in q['sub'] for x, _ in c['card']) > 1: return img
    H, W = img.shape[:2]; h = pic(q['step']); a = img.astype('f4') / 255; S = q['sub']; gap = max(np.abs((np.float32(a_['card']) - np.float32(b_['card'])) * W).max() for a_, b_ in zip(S, S[1:])); S = S if gap < 1.5 else [{n: [[x0 + (x1 - x0) * v, y0 + (y1 - y0) * v] for (x0, y0), (x1, y1) in zip(a_[n], b_[n])] for n in ('card', 'shade')} for a_, b_ in zip(S, S[1:]) for v in np.arange(0, 1, 1 / min(12, gap / 1.2))]; corners = lambda c: (np.float32(c) * np.float32([W, H])).astype('f4'); k = W / 1080
    size = float(np.linalg.norm(corners(S[len(S) // 2]['card'])[0] - corners(S[len(S) // 2]['card'])[3])); small = cv2.resize(h, None, fx=min(1, 1.6 * size / 700), fy=min(1, 1.6 * size / 700), interpolation=cv2.INTER_AREA); cell = CELL * np.float32([small.shape[1] / 760, small.shape[0] / 700])
    lay = np.zeros((H, W, 4), 'f4'); sh = np.zeros((H, W), 'f4'); far = np.zeros((H, W), 'f4'); ramp = np.repeat(np.clip((np.arange(700, dtype='f4')[::-1] - 40) / 620, 0, 1)[:, None], 760, 1)
    for s in S:
        lay += cv2.warpPerspective(small, cv2.getPerspectiveTransform(cell, corners(s['card'])), (W, H), flags=cv2.INTER_LINEAR) / len(S); M = cv2.getPerspectiveTransform(CELL, corners(s['shade'])); sh += cv2.warpPerspective(h[..., 3], M, (W, H)) / len(S); far += cv2.warpPerspective(ramp, M, (W, H)) / len(S)
    # the shadow: sharp at the feet, softer the farther it falls (the sun of this film is 13 degrees wide)
    near, mid, wide = (cv2.GaussianBlur(sh, (0, 0), max(.4, r * k)) for r in (3, 13, 30)); far = np.clip(far, 0, 1); w1 = np.clip(1 - far / .18, 0, 1); w3 = np.clip((far - .25) / .6, 0, 1); dark = (near * w1 + mid * (1 - w1) * (1 - w3) + wide * w3 * (1 - w1)) * (.46 - .20 * far); a *= 1 - dark[..., None] * np.float32([.72, .88, 1.])
    feet = cv2.GaussianBlur(lay[..., 3], (0, 0), max(.5, 5 * k)); c = lay[..., :3]; c = c * np.float32([.98, 1.03, 1.08]) * 1.06; al = lay[..., 3:]; a = a * (1 - al) + np.minimum(c, al); return (np.clip(a, 0, 1) * 255 + .5).astype('u1')
def film(src, dst, first=None):
    v = cv2.VideoCapture(str(src)); n = int(v.get(7)); W, H, fps = int(v.get(3)), int(v.get(4)), v.get(5); first = (-J['handle'] if n > 284 else 0) if first is None else first; tmp = str(dst) + '.tmp.mp4'
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '13' if W > 700 else '17', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE); i = 0
    while True:
        ok, im = v.read()
        if not ok: break
        e.stdin.write(put(im, round(first + i * 30 / fps)).tobytes()); i += 1
    e.stdin.close(); e.wait(); os.replace(tmp, dst); print('HEN', dst, i, 'pictures')
if __name__ == '__main__':
    A = sys.argv[1:]; d = R / 'blender/out/film'
    if A[0] in ('--test', '--strip'):
        if A[0] == '--test': N = sorted({float(m.group(1)) for p in glob.glob(str(d / 'D/test-*.png')) if (m := re.match(r'.*test-([\d.]+)\.png$', p))}); N = [t for t in N if round(t * 14) in FR]; F = [(round(t * 14), str(d / f'D/test-{t:.2f}.png')) for t in N]
        else: F = [(int(p[-8:-4]), p) for p in sorted(glob.glob(str(d / 'D/strip-[0-9][0-9][0-9][0-9].png')))]
        O = [put(cv2.imread(r if os.path.exists(r := p[:-4] + '-real.png') else p), f) for f, p in F]
        if A[0] == '--test': n = min(6, len(O)); O += [O[-1] * 0] * (-len(O) % n); cv2.imwrite(str(d / 'D-test-hen.jpg'), np.vstack([np.hstack([cv2.resize(o, (400, 712), interpolation=cv2.INTER_AREA) for o in O[i:i + n]]) for i in range(0, len(O), n)])); print(d / 'D-test-hen.jpg')
        else:
            W, H = O[0].shape[1::-1]; e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '15', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', str(d / 'D-strip-hen.mp4')], stdin=subprocess.PIPE); [e.stdin.write(o.tobytes()) for o in O]; e.stdin.close(); e.wait(); print(d / 'D-strip-hen.mp4')
    else: film(A[0], A[1], int(A[2]) if len(A) > 2 else None)
