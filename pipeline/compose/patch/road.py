# road.py: the two mended road ends of take F laid into the film: everything inside the outline of the place (a box in the world, projected) comes from the new render, cards stay
import cv2, numpy as np, os, json
from paths import FIX as T, F
ROI = json.load(open(T + 'roi.json')); H, W = 1920, 1080
# middle of the changed end of the path, found in the difference between the new pictures and the film (fix/D.npy, k = 262..305)
PATH = dict(zip(range(266, 296), [(1065,1908),(998,1850),(949,1795),(885,1726),(831,1669),(785,1620),(745,1574),(711,1535),(682,1500),(658,1469),(636,1440),(615,1413),(597,1390),(581,1367),(568,1348),(559,1332),(553,1318),(551,1308),(556,1301),(566,1297),(581,1297),(605,1300),(636,1305),(677,1315),(727,1329),(786,1347),(857,1369),(936,1395),(1017,1425),(1057,1457)]))
DIF = np.load(T + 'D.npy', mmap_mode='r')
def mask(k):
    m = np.zeros((H, W), np.float32)
    if k in PATH:
        x, y = PATH[k]; c, l, s, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx((np.array(DIF[k - 262], np.float32) > 12).astype('u1'), cv2.MORPH_CLOSE, np.ones((25, 25), 'u1')))
        i = 1 + int(np.argmin(np.hypot(ce[1:, 0] - x, ce[1:, 1] - y) + 1e4 * (s[1:, 4] < 250))); q = (l == i).astype('u1'); m = np.clip(1 - (cv2.distanceTransform(1 - q, cv2.DIST_L2, 5) - 8) / 14, 0, 1)
    P = ROI[str(k)]['road']
    if k >= 296 and any(P):
        h = cv2.convexHull(np.clip(np.array([p for p in P if p], np.float32), -8000, 8000)).astype(np.int32); q = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(q, h, 1)
        if q.any(): m = np.maximum(m, np.clip(1 - cv2.distanceTransform(1 - q, cv2.DIST_L2, 5) / 60, 0, 1))
    if not m.any(): return m
    a = cv2.imread(f'{T}Fnew/f{k + 100:04d}-matte.png', 0) if os.path.exists(f'{T}Fnew/f{k + 100:04d}-matte.png') else None; m = m * m * (3 - 2 * m)
    if a is not None and a.any(): m = m * (1 - cv2.GaussianBlur(cv2.dilate(a, np.ones((7, 7), np.uint8)), (0, 0), 2).astype(np.float32) / 255)
    return m
def mend(c, f):
    k = (f - 3472) // 2
    if not 262 <= k <= 372: return None
    m = mask(k)[..., None]; n = cv2.imread(f'{T}Fnew/f{k + 100:04d}.png')
    return c * (1 - m) + n[..., ::-1].astype(np.float32) / 255 * m if m.any() else None
if __name__ == '__main__':
    import sys, subprocess; row = []
    for f in map(int, sys.argv[1:]):
        o = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{f / 60 - .002:.6f}', '-i', F, '-frames:v', '1', '-pix_fmt', 'bgr24', '-f', 'rawvideo', '-'], capture_output=True).stdout, np.uint8).reshape(H, W, 3)
        k = (f - 3472) // 2; r = mend(o[..., ::-1].astype(np.float32) / 255, f); r = o if r is None else (r[..., ::-1] * 255).round().astype(np.uint8); n = cv2.imread(f'{T}Fnew/f{k + 100:04d}.png'); m = mask(k); d = cv2.GaussianBlur(cv2.absdiff(n, o).max(2).astype('f'), (0, 0), 2)
        v = np.dstack([np.clip(d * 6, 0, 255), np.clip(d * 6, 0, 255), 255 * m]).astype('u1'); row.append(np.vstack([cv2.resize(x, (360, 640), interpolation=cv2.INTER_AREA) for x in (o, r, v)])); edge = (m > .02) & (m < .98); print(f, 'on the seam', d[edge].mean().round(2) if edge.any() else '-')
    cv2.imwrite(T + 'mend.jpg', np.hstack(row), [1, 88])
