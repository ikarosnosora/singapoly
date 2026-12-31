"""daily.py <shot>: the shot as a small moving picture, 480 x 854, with its handles, for looking at and for the cut until the film-size render exists. dailies.py calls it, nobody else has to.
out/daily/view/<n>.mp4 (480p, without handles), out/daily/cut/<n>.mp4 | .webm | .png (film size, with handles, same names as assets/v2/3d)"""
import os, sys, subprocess, shutil, glob
import film as M
n = sys.argv[1]; D = os.path.join(M.HERE_, 'out', 'daily'); d = f'{D}/{n}'; os.makedirs(D, exist_ok=True); import fcntl; hold = open(f'{D}/.{n}.lock', 'w')
try: fcntl.flock(hold, fcntl.LOCK_EX | fcntl.LOCK_NB)      # two at once on the same take (one of dailies.py, one by hand) cost me twenty minutes of work: the second takes a folder of its own
except OSError: d += f'-{os.getpid()}'
AGAIN = int(os.environ.get('AGAIN', 0))
def same():      # the same take, not changed since a run that was cut off (a long one needs more than the 25 minutes dailies.py gives): go on where it stopped
    import dailies; f = dailies.shots().get(n); h = dailies.sha([f]) if f else ''; q = f'{d}/stamp'; ok = bool(h) and os.path.exists(q) and open(q).read() == h and not os.path.exists(f'{d}/done'); return ok, q, h
KEEP, STAMP, HASH = same()
AGAIN or KEEP or shutil.rmtree(d, ignore_errors=True); [os.makedirs(x, exist_ok=True) for x in (d, f'{D}/view', f'{D}/cut')]
open(STAMP, 'w').write(HASH)
S, cfg, F = M.make(n); still = cfg['still']; res = tuple(cfg['res']) if still else (480, 854); spp = int(os.environ.get('SPP', 64 if still else 48))
M.setup(cfg, res, spp)
Q = int(os.environ.get('STEP', 2))      # every second frame, shown twice: quick to have, enough to judge. The film itself has all of them
for f in F:
    p = f'{d}/{f + 100:04d}.png'
    if f % Q and not os.path.exists(p): os.path.exists(old := f'{d}/{f + 99:04d}.png') and os.link(old, p); os.path.exists(m := old[:-4] + '-matte.png') and os.link(m, p[:-4] + '-matte.png')
    for k in range(0 if os.path.exists(p) else 1):      # the card is shared: when its memory is full for a moment, wait instead of losing ten minutes of work
        try: M.draw(S, f, p); break
        except RuntimeError as e:
            if 'memory' not in str(e) or AGAIN > 5: raise
            # after this the renderer gives nothing but black pictures and says nothing (take A2, 21:45): begin again as a new process, keep the pictures there are
            print('MEMORY FULL, again', flush=True); os.path.exists(p) and os.remove(p); __import__('time').sleep(20 + 10 * AGAIN); os.environ['AGAIN'] = str(AGAIN + 1); fcntl.flock(hold, fcntl.LOCK_UN); os.execv(sys.executable, [sys.executable, 'daily.py', n])
open(f'{d}/done', 'w').write('1')
import layers
if hasattr(layers, 'small'): layers.small(S, cfg, n, F, d, res)      # the sky, if it is laid behind the plate afterwards: writes over the same files
N = round(cfg['beats'] * M.BEAT); ff = ['ffmpeg', '-v', 'error', '-y']; back = f'color=0xF2C94C:s=480x854:r={M.FPS}'
def run(*a): subprocess.run([*ff, *a], check=True)
def put(tmp, to): os.replace(tmp, to); print('DAILY', to, flush=True)
H264 = ['-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']; TAG = 'scale=out_color_matrix=bt709:out_range=tv'
pic = ['-loop', '1', '-framerate', str(M.FPS), '-i', f'{d}/0100.png'] if still else ['-framerate', str(M.FPS), '-start_number', '100', '-i', f'{d}/%04d.png']
if still: shutil.copy(f'{d}/0100.png', f'{d}/cut.png'); put(f'{d}/cut.png', f'{D}/cut/{n}.png')
else:
    x = 'webm' if cfg['alpha'] else 'mp4'; e = ['-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-crf', '20', '-b:v', '0', '-g', '1', '-row-mt', '1', '-cpu-used', '4'] if cfg['alpha'] else ['-vf', f'scale=1080:1920:flags=lanczos,{TAG}', *H264, '-crf', '20', '-g', '1']
    if S.cards:      # the matte of the pictures on the cards and the way of their corners, for compose/events.py on the Mac. First, so that the plate never arrives without them
        import json; S.cards['step'] = Q
        for to, first, n_, z, x_ in (('view', 100, N, '480:854', 'mov'), ('cut', 100 - M.HANDLE, len(F), '1080:1920', 'mp4')): run('-framerate', str(M.FPS), '-start_number', str(first), '-i', f'{d}/%04d-matte.png', '-frames:v', str(n_), '-vf', f'scale={z}:flags=lanczos', *M.MATTE, f'{d}/{to}-m.mp4'); json.dump(S.cards, open(f'{d}/{to}.json', 'w'), separators=(',', ':')); put(f'{d}/{to}.json', f'{D}/{to}/{n}-cards.json'); put(f'{d}/{to}-m.mp4', f'{D}/{to}/{n}-matte.{x_}')      # .mov: so that nobody takes it for a film of its own
    run('-framerate', str(M.FPS), '-start_number', str(100 - M.HANDLE), '-i', f'{d}/%04d.png', '-frames:v', str(len(F)), *e, f'{d}/cut.{x}'); put(f'{d}/cut.{x}', f'{D}/cut/{n}.{x}')
run('-f', 'lavfi', '-i', back, *pic, '-filter_complex', f'[1:v]scale=480:854:flags=lanczos,format=rgba[p];[0:v][p]overlay=shortest=0,{TAG}', '-frames:v', str(N), *H264, '-crf', '18', '-video_track_timescale', '15360', f'{d}/view.mp4'); put(f'{d}/view.mp4', f'{D}/view/{n}.mp4')
