"""Water on the glass: joins the lens water (assets/v2/lens, blender/fx/lens.py) to the long takes.
    compose/wet.py A2 look        stills -> the temporary folder: wet/
    compose/wet.py A2             assets/v2/3d/A2.mp4 (dry) -> assets/v2/takes/A2.mp4, 60 fps
    compose/wet.py H | I          the ride, whose files have 60 pictures per second already: ride60.py, dome.py
OFF: 60 Hz frame of the take where frame 0 of the water lies. After a new pull of the take run it again."""
import os, subprocess, sys
import cv2, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R); sys.path.insert(0, f'{R}/blender')
from fx import lens
from pathlib import Path
W, H = 1080, 1920; BASE = Path(R) / 'assets/v2/lens'
JOIN = {'A2': [('duck', 184)],    # first glass contact 4 ticks after the island lifts
        'H': [('mouth', 8 + 36, .9)], 'I': [('falls', 8 + 7, .8)]}      # pictures of the 60 fps file, 8 of them handle: the lens leaves the mouth at beat 1.30, goes through the curtain at .26. Third value = strength
SRC = {'H': 'blender/out/film/ride60/H-60.mp4', 'I': 'blender/out/film/ride60/I-dome.mp4'}      # the ride at 60 fps; I with its photographs, after the glass of the dome. All others: the dry take in 3d/
def reader(p, a=0, n=None): return subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a), '-i', p, '-vf', 'fps=60,scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+full_chroma_inp', *(['-frames:v', str(n)] if n else []), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
def frames(p, a=0, n=None):
    q = reader(p, a, n)
    while len(b := q.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(b, 'u1').reshape(H, W, 3)
    q.wait()
def wet(T, f, k):
    for name, off, *k_ in JOIN[T]:
        if lens.RANGES[name][0] <= k - off <= lens.RANGES[name][1]: f = lens.apply(f, k - off, name, base=BASE, strength=k_[0] if k_ else 1.)
    return f
if __name__ == '__main__':
    T = sys.argv[1]; src = SRC.get(T, f'assets/v2/3d/{T}.mp4')
    if sys.argv[2:3] == ['look']:
        D = __import__('tempfile').gettempdir() + '/wet/'; os.makedirs(D, exist_ok=True); a = int(sys.argv[3]); n, step = int(sys.argv[4]), int(sys.argv[5])
        S = [wet(T, f, a + i) for i, f in enumerate(frames(src, a / 60, n * step)) if i % step == 0]
        t = [cv2.resize(x, (360, 640), interpolation=cv2.INTER_AREA) for x in S]; C = 6; t += [np.zeros_like(t[0])] * (-len(t) % C)
        cv2.imwrite(f'{D}{T}.jpg', np.vstack([np.hstack(t[i:i + C]) for i in range(0, len(t), C)]), [1, 90]); print(f'{D}{T}.jpg')
    else:
        out = f'blender/out/{T}-wet.mp4'; c = 0
        a = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-preset', 'medium', '-crf', '9', '-g', '1', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', out], stdin=subprocess.PIPE)
        for f in frames(src): a.stdin.write(wet(T, f, c).tobytes()); c += 1
        a.stdin.close(); assert a.wait() == 0; to = os.environ.get('TO', f'assets/v2/takes/{T}.mp4'); os.replace(out, to); print(T, c, to)      # TO=file: somewhere else than into the film
