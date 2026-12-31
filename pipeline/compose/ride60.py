"""The ride at 60 fps: puts the pictures of blender/out/film/<take>-60 (film.py with FPS60=1) and the 30 fps rest of a take into one 60 fps file.

    ride60.py join <start60.mp4> <take30.mp4> <out.mp4> <frame>     start60 up to that 30 fps frame of the take, from there on every picture of take30 twice
    ride60.py check <file.mp4> [frames of the take at 30 fps, handles included]
    ride60.py start         take I, everything that is not the 30 fps rest: blender/out/film/ride60/I-60.mp4 up to frame 70, with the glass of the dome (dome.py) and the water of the falls (wet.py)  ->  I-start.mp4 beside it. Needs OpenCV
    ride60.py I             I-start.mp4 + assets/v2/takes/I.mp4 (30 fps, with its photographs, events.py) from frame 70 on, every picture twice  ->  blender/out/film/ride60/I.mp4. The start is not encoded again

    ride60.py cards         carries the 60 fps on while the album comes up: blender/out/film/I-60-cards/ (frames 70 to 93.5 with mattes and cards.json) + the photographs, put in by events.py  ->  I-cards.mp4. Only on this Mac
                            drawn with   FPS60=1 CARDS60=1 TAG=-cards SPAN=70:93.5 ./takes-final 2 I I
    ride60.py I long        I-start.mp4 + I-cards.mp4 + the 30 fps take from frame 94 on  ->  I-80.mp4.      REST=file: where the 30 fps take is, when the film has the joined one already
    ride60.py end           the same for the end, where the album closes and the camera leaves: frames 478 to 537.5 from blender/out/film/I-60-cards2/ (TAG=-cards2 SPAN=478:537.5) put into I-80.mp4  ->  I-all.mp4
    ride60.py wet2          I-all.mp4 again with the clear water and the curtain clearing over eight pictures instead of one  ->  I-wet2.mp4
Both files begin at frame -4 of the take (the handle). The film reads a take from 0.141667 s: in a 60 fps file that is the middle of picture 8, frame 0 of the take."""
import subprocess, sys
HANDLE = 4
def count(p): return int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', p], capture_output=True, text=True, check=True).stdout.strip().strip(','))
OUT = ['-r', '60', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-g', '1', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart']
def join(a, b, out, f):
    k = f + HANDLE; have, rest = count(a), count(b) - k; assert have >= 2 * k, f'{a} has {have} pictures, {2 * k} are needed'; assert rest > 0
    g = f'[0:v]trim=end_frame={2 * k},settb=1/60,setpts=N,format=yuv420p,setsar=1[a];[1:v]trim=start_frame={k},settb=1/30,setpts=N,fps=60,settb=1/60,format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-i', b, '-filter_complex', g, '-map', '[v]', '-frames:v', str(2 * (k + rest)), *OUT, out], check=True); n = count(out); assert n == 2 * (k + rest), (n, 2 * (k + rest)); print('JOINED', out, n, 'pictures =', n / 60, 's')
RIDE, CUT = 'blender/out/film/ride60', 70
FINE = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '9', '-g', '1', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-video_track_timescale', '15360']
def start(src=f'{RIDE}/I-60.mp4', out=f'{RIDE}/I-start.mp4'):
    import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dome, wet      # dome goes to pipeline/ by itself
    k = 2 * (CUT + HANDLE); have = count(src); assert have >= k, f'{src}: {have} pictures, {k} are needed'; assert all(o + wet.lens.RANGES[n][1] < k for n, o, *_ in wet.JOIN['I']), 'the water runs on into the 30 fps rest'
    P = [f'{dome.PLATES}-{b}/f{dome.num(x):04d}.png' for b in ('bare1', 'bare3') for x in dome.N if x >= 48.5]; gone = [p for p in P if not os.path.exists(p)]; assert not gone, gone
    L = {c / 2 - HANDLE: x for c, x in enumerate(dome.read(src, 0, k))}; assert len(L) == k; L.update(dome.done(L))
    a = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '60', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,setsar=1', *FINE, out], stdin=subprocess.PIPE)
    for c in range(k): a.stdin.write(wet.wet('I', L[c / 2 - HANDLE], c).tobytes())
    a.stdin.close(); assert a.wait() == 0; assert count(out) == k; print('READY', out, k, 'pictures')
ON = 94      # the album stands and the camera with it
def cards(d='blender/out/film/I-60-cards', out=f'{RIDE}/I-cards.mp4', a_=CUT, b_=ON):
    import os, json, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import events
    N = [a_ + i / 2 for i in range(2 * (b_ - a_))]; t = json.load(open(f'{d}/cards.json')); t['frames'] = {str(round(2 * float(f))): row for f, row in t['frames'].items()}; t['fps'] *= 2; t['beat'] *= 2      # events.py wants whole numbers: it counts half frames here
    T = events.Take(t, 1080, 1920); T.load(); rgb = lambda p: cv2.cvtColor(cv2.imread(p, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    a = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '60', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,setsar=1', *FINE, out], stdin=subprocess.PIPE)
    for f in N: q = f'{d}/f{round(2 * (f + 100)):04d}'; a.stdin.write(T.put(rgb(q + '.png'), rgb(q + '-matte.png'), round(2 * f)).tobytes())
    a.stdin.close(); assert a.wait() == 0; assert not T.holes, T.holes; assert count(out) == len(N); print('READY', out, len(N), 'pictures')
def whole(first=(f'{RIDE}/I-start.mp4',), rest=__import__('os').environ.get('REST', 'assets/v2/takes/I.mp4'), out=f'{RIDE}/I.mp4', cut=CUT):
    import os; k = cut + HANDLE; n = count(rest); rate = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', rest], capture_output=True, text=True).stdout.strip().strip(',')
    assert rate == '30/1', f'{rest} has {rate}: the take at 30 fps is needed'; assert sum(map(count, first)) == 2 * k; assert n > k
    tail, L = f'{out}.rest.mp4', f'{out}.txt'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', rest, '-vf', f'trim=start_frame={k},settb=1/30,setpts=N,fps=60,setsar=1', '-r', '60', '-frames:v', str(2 * (n - k)), *FINE, tail], check=True)
    open(L, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in (*first, tail))); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', L, '-c', 'copy', '-bsf:v', 'setts=ts=N/(60*TB):duration=1/(60*TB)', '-movflags', '+faststart', out], check=True); os.remove(L); os.remove(tail)
    m = count(out); assert m == 2 * n, (m, 2 * n); print('READY', out, m, 'pictures =', round(m / 60, 3), 's')
SHUT = 478, 538      # the album closes, the camera leaves: calm before and after
def end(first=f'{RIDE}/I-80.mp4', out=f'{RIDE}/I-all.mp4'):
    import os; mid = f'{RIDE}/I-cards2.mp4'; cards('blender/out/film/I-60-cards2', mid, *SHUT); a, b = (2 * (f + HANDLE) for f in SHUT); n = count(first); P = [f'{out}.head.mp4', mid, f'{out}.tail.mp4']; L = f'{out}.txt'
    ff = lambda *q: subprocess.run(['ffmpeg', '-v', 'error', '-y', *q], check=True); ff('-i', first, '-frames:v', str(a), '-c', 'copy', P[0]); ff('-ss', f'{(b + .25) / 60:.6f}', '-i', first, '-c', 'copy', P[2])      # every picture is a key picture: cut without encoding, the time stamps are written new. The seek goes back to the picture before the time it is given
    assert [count(p) for p in P] == [a, b - a, n - b], [count(p) for p in P]; open(L, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in P)); ff('-f', 'concat', '-safe', '0', '-i', L, '-c', 'copy', '-bsf:v', 'setts=ts=N/(60*TB):duration=1/(60*TB)', '-movflags', '+faststart', out)
    [os.remove(p) for p in (P[0], P[2], L)]; assert count(out) == n; print('READY', out, n, 'pictures')
VEIL, GONE = 14, (.86, .70, .54, .40, .27, .16, .08, .03)      # picture 14 is the last one inside the curtain; what of its veil is left in the next eight
def veil(L):
    """the curtain of the falls clears over eight pictures instead of one: only its light and its streaks fly on outwards, drawn out along the flight so that nothing sharp is seen twice. L = pictures by number"""
    import cv2, numpy as np; H, W = L[VEIL].shape[:2]; x, y = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4')); cx, cy = .5 * W, .515 * H; dx, dy = x - cx, y - cy
    def zoom(a, s, by, K=22): return sum(cv2.remap(a, cx + dx * q, cy + dy * q, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) for q in (1 / s) * (1 + by * np.linspace(-1, 1, K).astype('f4'))) / K
    a, b = (L[k].astype('f4') for k in (VEIL, VEIL + 1)); soft = lambda p: cv2.GaussianBlur(cv2.resize(p, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 7)
    M = cv2.resize(np.clip(np.abs(soft(a) - soft(b)).mean(2) / 34 - .12, 0, 1), (W, H), interpolation=cv2.INTER_CUBIC); far = np.clip(np.hypot(dx / W, dy / H) / .30 - .25, 0, 1); M = np.clip(M, 0, 1) * far
    a = cv2.GaussianBlur(a, (0, 0), 5)
    for i, g in enumerate(GONE):
        k = VEIL + 1 + i; z = 1.10 ** (i + 1); V = zoom(a, z, .20); m = (zoom(M, z, .06, 8) * g)[..., None]; L[k] = np.clip(L[k] * (1 - m) + V * m + .5, 0, 255).astype('u1')
    return L
def wet2(out=f'{RIDE}/I-wet2.mp4', src=f'{RIDE}/I-60.mp4', whole_=f'{RIDE}/I-all.mp4', k=104):
    """I-all.mp4 with the veil above and the clear water of fx/glass.py: only the pictures before the glass of the dome are made new (from the dry ones), the rest is copied"""
    import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dome, wet
    L = veil(dict(enumerate(dome.read(src, 0, k)))); assert len(L) == k; n = count(whole_); P = [f'{out}.head.mp4', f'{out}.tail.mp4']; T = f'{out}.txt'
    a = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '60', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,setsar=1', *FINE, P[0]], stdin=subprocess.PIPE)
    for c in range(k): a.stdin.write(wet.wet('I', L[c], c).tobytes())
    a.stdin.close(); assert a.wait() == 0; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{(k + .25) / 60:.6f}', '-i', whole_, '-c', 'copy', P[1]], check=True); assert [count(p) for p in P] == [k, n - k], [count(p) for p in P]
    open(T, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in P)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', T, '-c', 'copy', '-bsf:v', 'setts=ts=N/(60*TB):duration=1/(60*TB)', '-movflags', '+faststart', out], check=True); [os.remove(p) for p in (*P, T)]; assert count(out) == n; print('READY', out, n, 'pictures')
if __name__ == '__main__':
    A = sys.argv[1:]
    if A[0] == 'start': start()
    elif A[0] == 'cards': cards()
    elif A[0] == 'end': end()
    elif A[0] == 'wet2': wet2()
    elif A[0] == 'I': whole((f'{RIDE}/I-start.mp4', f'{RIDE}/I-cards.mp4'), out=f'{RIDE}/I-80.mp4', cut=ON) if A[1:] == ['long'] else whole()
    elif A[0] == 'join': join(A[1], A[2], A[3], int(A[4]))
    else: n = count(A[1]); print(n, 'pictures', '' if len(A) < 3 else 'right' if n == 2 * int(A[2]) else f'WRONG, {2 * int(A[2])} wanted')
