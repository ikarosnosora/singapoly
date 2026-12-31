#!/usr/bin/env python3
"""Takes a clip apart into the two sheets of a layered card (compose/holo.py lays them on top of each other). Everything stays on this Mac.

    python compose/holo_cut.py sentosa/19              all steps; every step keeps what is done and goes on from there
    python compose/holo_cut.py sentosa/19 matte 0,2    one step, every second picture from 0 (two processes share the work)
      steps: masks (Vision, one subject) -> matte (steadied over time, closed-form in a thin band) -> sheets (edge colours, and the ground with the real leaves from other pictures where the bird stood)

-> assets/v2/cards/holo/<clip>/bird-000.webp (RGBA) and back-000.webp, one per picture of the clip"""
import glob, json, os, subprocess, sys
import cv2, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f'{R}/scripts'); cv2.setNumThreads(2)
W, H = 960, 1280
ell = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
class Pic:      # what cutouts.matte wants to know of a picture
    def __init__(s, rgb): s.rgb = rgb; s.h, s.w = rgb.shape[:2]
    def disc(s, boxes):
        m = np.zeros((s.h, s.w), bool)
        for a, b, c, d in boxes: m[max(0, int(b)):max(0, int(d)), max(0, int(a)):max(0, int(c))] = True
        return m
def small(a): return cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
class Job:
    def __init__(s, name):
        s.src = f"{R}/{json.load(open(f'{R}/cards.json'))[name]['src']}"; s.out = f"{R}/assets/v2/cards/holo/{name.replace('/', '-')}"; s.tmp = f"{R}/blender/out/film/holo/work/{name.replace('/', '-')}"; os.makedirs(s.out, exist_ok=True); os.makedirs(s.tmp, exist_ok=True)
        if not glob.glob(f'{s.tmp}/p-*.png'): subprocess.run(['nice', '-n', '10', 'ffmpeg', '-v', 'error', '-i', s.src, '-vf', 'scale=in_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp', '-pix_fmt', 'rgb24', '-start_number', '0', f'{s.tmp}/p-%03d.png'], check=True)
        s.seen = {}; s.n = len(glob.glob(f'{s.tmp}/p-???.png'))
    def rgb(s, i): return small(cv2.cvtColor(cv2.imread(f'{s.tmp}/p-{i:03d}.png'), cv2.COLOR_BGR2RGB))
    def gray(s, i): return cv2.cvtColor(s.rgb(i), cv2.COLOR_RGB2GRAY)
    def mask(s, i, k='mask'): return small(cv2.imread(f'{s.tmp}/{k}-{i:03d}.png', 0)).astype('f4') / 255
    def masks(s, part):
        exe = f'{s.tmp}/vismask'
        if not os.path.exists(exe): subprocess.run(['swiftc', '-O', f'{R}/scripts/vismask.swift', '-o', exe], check=True)
        for i in part:
            if os.path.exists(f'{s.tmp}/mask-{i:03d}.png'): continue
            subprocess.run(['nice', '-n', '10', exe, f'{s.tmp}/p-{i:03d}.png', f'{s.tmp}/v{i:03d}'], check=True, capture_output=True); F = sorted(glob.glob(f'{s.tmp}/v{i:03d}.fg*.png')); m = max((cv2.imread(f, 0) for f in F), key=lambda a: a.sum()); cv2.imwrite(f'{s.tmp}/mask-{i:03d}.png', m); [os.remove(f) for f in glob.glob(f'{s.tmp}/v{i:03d}.*')]
    def steady(s, i, k, reach=2, soft=1.):
        """the mask of picture i, agreed with its neighbours: theirs are carried over along the optical flow; what only one picture believes does not count"""
        D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g = s.gray(i); a = s.mask(i, k); S = [a, a]; y, x = np.mgrid[:H, :W].astype('f4')
        for j in range(max(0, i - reach), min(s.n, i + reach + 1)):
            if j != i: f = D.calc(cv2.resize(g, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.resize(s.gray(j), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), None); f = cv2.resize(f, (W, H)) * 2; S.append(cv2.remap(s.mask(j, k), x + f[..., 0], y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        S = np.sort(np.stack(S), 0); n = len(S); q = max(1, n // 4); return S[q:n - q].mean(0)
    def matte(s, part):
        import cutouts as C
        for i in part:
            if os.path.exists(f'{s.tmp}/raw-{i:03d}.png'): continue
            m = s.steady(i, 'mask'); p = Pic(s.rgb(i).astype('f4') / 255); ys, xs = np.where(m > .5); top = ys.min(); head = xs[ys < top + .05 * H]; crest = (head.min() - 26, top - 26, head.max() + 26, top + .062 * H)
            a, _ = C.matte(p, m, band=(3, 4), hair=[crest], hairband=(6, 11), pull=(.01, .05)); a = C.pinholes(C.islands(a), m)
            loose = np.zeros((H, W), 'f4'); x0, y0, x1, y1 = (int(max(0, v)) for v in crest); loose[y0:y1, x0:x1] = 1; loose = cv2.GaussianBlur(loose, (0, 0), 6)
            cv2.imwrite(f'{s.tmp}/raw-{i:03d}.png', (np.clip(C.tidy(a, loose, 1.6, 1.7), 0, 1) * 255 + .5).astype('u1')); print('matte', i, flush=True)
    def ground(s, i, A):
        """the picture without the bird: leaves that other pictures saw there (the hand and the bird both moved; always the same pictures are asked, so the ground does not change its mind), and a soft fill where nobody ever saw anything"""
        block = lambda a, r: cv2.dilate((a > .02).astype('u1'), ell(r)); I = s.rgb(i)
        def marks(k):
            if k not in s.seen: q, d = cv2.SIFT_create(2000).detectAndCompute(s.gray(k), (1 - block(A[k], 12)) * 255); s.seen[k] = np.float32([v.pt for v in q]), d
            return s.seen[k]
        kp, d = marks(i); S, N = np.zeros((H, W, 3), 'f4'), np.zeros((H, W), 'f4')
        for j in sorted(range(0, s.n, 3), key=lambda j: abs(j - i)):
            if j == i: continue
            k2, d2 = marks(j); M = [a for a, b in cv2.BFMatcher().knnMatch(d2, d, k=2) if a.distance < .7 * b.distance]
            if len(M) < 40: continue
            T, _ = cv2.findHomography(k2[[q.queryIdx for q in M]], kp[[q.trainIdx for q in M]], cv2.RANSAC, 2.)
            if T is None: continue
            w = cv2.warpPerspective((1 - block(A[j], 11)).astype('f4'), T, (W, H), flags=cv2.INTER_LINEAR); J = cv2.warpPerspective(s.rgb(j), T, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype('f4'); w = (w > .99) * np.exp(-abs(i - j) / 8.); S += J * w[..., None]; N += w
        hole = cv2.GaussianBlur(block(A[i], 8).astype('f4'), (0, 0), 1.2); real = N > 1e-3; fill = np.where(real[..., None], S / np.maximum(N, 1e-6)[..., None], I); lost = (hole > .02) & ~real; x = fill.copy(); w = (~lost).astype('f4')      # push-pull: colours flow in from the edge
        P = [(x * w[..., None], w)]
        while min(P[-1][1].shape) > 4: a, b = P[-1]; P.append((cv2.resize(a, (max(1, b.shape[1] // 2), max(1, b.shape[0] // 2)), interpolation=cv2.INTER_AREA), cv2.resize(b, (max(1, b.shape[1] // 2), max(1, b.shape[0] // 2)), interpolation=cv2.INTER_AREA)))
        y = P[-1][0] / np.maximum(P[-1][1], 1e-6)[..., None]
        for a, b in P[-2::-1]: y = cv2.resize(y, b.shape[::-1], interpolation=cv2.INTER_LINEAR); k = np.minimum(1, b)[..., None]; y = a + y * (1 - k)
        # beside the edge the leaves go on, mirrored: a soft fill there would stand round the bird like a halo when the sheets part
        far, near = cv2.distanceTransformWithLabels(lost.astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.where(~lost); P_ = np.zeros((near.max() + 1, 2), 'f4'); P_[near[ys, xs]] = np.stack([xs, ys], -1); gy, gx = np.mgrid[:H, :W].astype('f4'); b = cv2.GaussianBlur(P_[near] - np.dstack([gx, gy]), (0, 0), 3.5) + np.dstack([gx, gy]); mir = cv2.remap(np.where(lost[..., None], y, fill).astype('f4'), 2 * b[..., 0] - gx, 2 * b[..., 1] - gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101); k = np.clip((46 - far) / 26, 0, 1)[..., None]; y = mir * k + y * (1 - k)
        soft = cv2.GaussianBlur(lost.astype('f4'), (0, 0), .8)[..., None]; fill = fill * (1 - soft) + y * soft; k = hole[..., None]; return np.clip(I * (1 - k) + fill * k, 0, 255), float(lost.mean())
    def sheets(s, part):
        import cutouts as C
        A = {}
        for i in range(s.n): A[i] = s.mask(i, 'raw')
        for i in part:
            if os.path.exists(f'{s.out}/back-{i:03d}.webp'): continue
            a = np.clip((s.steady(i, 'raw', 1) - .03) / .94, 0, 1); I = s.rgb(i).astype('f4') / 255; F, _ = C.colours(I, a); b, lost = s.ground(i, A)
            x = np.dstack([F, a]); x = (np.clip(x, 0, 1) * 255 + .5).astype('u1'); from PIL import Image; Image.fromarray(x, 'RGBA').save(f'{s.out}/bird-{i:03d}.webp', quality=95, alpha_quality=100, method=4, exact=True); Image.fromarray((b + .5).astype('u1')).save(f'{s.out}/back-{i:03d}.webp', quality=94, method=4); print('sheets', i, round(lost, 4), flush=True)
if __name__ == '__main__':
    A = sys.argv[1:]; J = Job(A[0]); a, b = (int(v) for v in A[2].split(',')) if len(A) > 2 else (0, 1)
    for step in A[1:2] or ('masks', 'matte', 'sheets'): getattr(J, step)(range(a, J.n, b))
