# film.py <window ...> : windows of the finished film with the mended pictures in them, encoded like the film -> PATCH_DIR/<window>.h264      film.py look <picture ...> : film | mended, side by side
import subprocess, numpy as np, os, sys, cv2
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from paths import D, FIX, F
cv2.setNumThreads(2)
COMPOSE = Path(__file__).resolve().parents[1]
W, H = 1080, 1920
Y = W * H
Z = Y * 3 // 2
def rd(a,n): return subprocess.Popen(['ffmpeg','-nostdin','-v','error','-ss',f'{a/60-.002:.6f}','-i',F,'-frames:v',str(n),'-pix_fmt','yuv420p','-fps_mode','passthrough','-f','rawvideo','-'],stdout=subprocess.PIPE)
def rgb(raw):
    o=np.frombuffer(raw,np.uint8).astype(np.float32); y=(o[:Y].reshape(H,W)-16)/219; u=cv2.resize((o[Y:Y*5//4].reshape(H//2,W//2)-128)/224,(W,H),interpolation=cv2.INTER_LINEAR); v=cv2.resize((o[Y*5//4:].reshape(H//2,W//2)-128)/224,(W,H),interpolation=cv2.INTER_LINEAR); return np.stack([y+1.5748*v,y-.1873*u-.4681*v,y+1.8556*u],2)
def yuv(c):
    c=np.clip(c,0,1); y=c@np.array([.2126,.7152,.0722],np.float32); h=lambda q:q.reshape(H//2,2,W//2,2).mean((1,3)); return np.clip(np.round(np.concatenate([(16+219*y).ravel(),(128+224*h((c[...,2]-y)/1.8556)).ravel(),(128+224*h((c[...,0]-y)/1.5748)).ravel()])),0,255).astype(np.uint8).tobytes()
WIN = dict(duck=(364, 614), gel=(3374, 3602), road=(3960, 4234), water=(7026, 7090), table=(7218, 7280))
png = lambda p: cv2.imread(p)[..., ::-1].astype(np.float32) / 255
_duck = None; import threading; LOCK = threading.Lock()
def duck(c, f):
    global _duck
    with LOCK:
        if _duck is None: import drops as q; _duck = q
    p = f // 2 * 2
    with LOCK: n, o = _duck.both(p)
    return c + (n.astype(np.float32) - o)[..., ::-1] / 255
def road(c, f):      # only the ground that was built again: the mask follows the difference between new and old picture of the take
    import road as q; return q.mend(c, f)
def gel(c, f):       # the first two pictures of the open mouth go from the dark foil to the clear gel in steps, not at once
    n = png(f'{COMPOSE}/gel_clear/final-1080/{176 + (f - 3432) // 2}.png')
    if f >= 3436: return n
    m = np.zeros((H, W), np.float32); m[960:1330, 180:1010] = np.clip((np.abs(n - c)[960:1330, 180:1010].max(-1) - .06) / .14, 0, 1)
    m = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25))), (0, 0), 3)[..., None]
    return n * (1 - .58 * m) + c * .58 * m if f < 3434 else n * (1 - .3 * m)
WORK = dict(duck=(372, 440, duck), gel=(3432, 3514, gel), road=(3996, 4218, road),
            water=(7034, 7074, lambda c, f: c + np.load(f'{FIX}waterD/{f // 2 * 2}.npy').astype(np.float32)[..., ::-1] / 255), table=(7222, 7280, lambda c, f: png(f'{COMPOSE}/eaten/final/{f // 2 * 2}.png')))
def one(w, raw, f):
    a, b, fn = WORK[w]
    if not a <= f < b: return raw
    q = fn(rgb(raw), f); return raw if q is None else yuv(q)
if __name__ == '__main__':
    if sys.argv[1] == 'look':
        for f in map(int, sys.argv[2:]):
            w = next(k for k, (a, b) in WIN.items() if a <= f < b); raw = rd(f, 1).stdout.read(Z); n = one(w, raw, f); h = lambda r: (np.clip(rgb(r), 0, 1)[..., ::-1] * 255).astype(np.uint8)
            cv2.imwrite(f'{D}{f}.jpg', np.hstack([h(raw), h(n)]), [1, 93]); print(f, w, round(float(np.abs(h(raw).astype(int) - h(n)).mean()), 3))
        sys.exit()
    for w in sys.argv[1:]:
        A, B = WIN[w]; e = subprocess.Popen(['nice', 'ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', '60', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-i', '-', '-c:v', 'libx264', '-preset', 'faster', '-crf', '14', '-bf', '0', '-profile:v', 'high', '-level', '4.2', '-x264-params', 'aq-mode=3:aq-strength=0.8:deblock=1,1:keyint=250:threads=8:lookahead-threads=2', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', '-bsf:v', 'h264_metadata=sample_aspect_ratio=1/1:chroma_sample_loc_type=1', '-f', 'h264', f'{D}{w}.h264'], stdin=subprocess.PIPE)
        p = rd(A, B - A)
        with ThreadPoolExecutor(3) as x:
            for a in range(A, B, 6):
                for b in x.map(lambda q: one(w, *q), [(p.stdout.read(Z), i) for i in range(a, min(B, a + 6))]): e.stdin.write(b)
        e.stdin.close()
        if p.wait() or e.wait(): raise RuntimeError(f'Failed to encode {w}')
        print(w, 'encoded')
