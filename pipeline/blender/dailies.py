"""On the rented machine, all the time: keeps a 480p moving picture of every 3D shot up to date, so that the card is never idle and one can look at any time.
First what was never rendered, then what its own file changed, then what the shared files (sky, grass, models) changed, the oldest first. The artists' tests go first: it takes only the room they leave.
nohup python dailies.py > out/daily.log 2>&1 &      stop: touch out/daily/halt"""
import os, sys, re, glob, json, time, fcntl, hashlib, subprocess, threading
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.environ.update(OMP_NUM_THREADS='4', OPENBLAS_NUM_THREADS='4', OMP_WAIT_POLICY='PASSIVE', OPTIX_CACHE_PATH=os.environ.get('OPTIX_CACHE_PATH', '.optix'), NVIDIA_DRIVER_CAPABILITIES='all', DRESS='1', CYCLES_CONCURRENT_STATES_FACTOR='.15'); D = 'out/daily'; os.makedirs(D, exist_ok=True); L = threading.Lock(); BUSY = set(); START = [0]; LOG = f'{D}/state.json'
STATE = json.load(open(LOG)) if os.path.exists(LOG) else {}; SKIP = {'88', '1-still'}; FIRST = 'A2 A3 D F G H E I sink J A1 C P 88-towel'.split()
sha = lambda fs: hashlib.sha1(b''.join(open(f, 'rb').read() for f in fs)).hexdigest()
def shots():
    o = {}
    for f in glob.glob('shots/*.py'):
        if not os.path.basename(f).startswith('take_') and os.path.basename(f) != 'towel.py': continue      # the film; pieces in work make their own strips
        for m in re.finditer(r"^(?:@|)shot\('?([\w-]+)'?,([^\n]*)", open(f).read(), re.M):
            k = re.search(r"name='([^']+)'", m[2]); o[k[1] if k else m[1]] = f
    return {n: f for n, f in o.items() if n not in SKIP}
def shared(): return hashlib.sha1((sha(sorted(['film.py', 'layers.py', 'kit.py', 'layout.py', *glob.glob('fx/*.py'), *glob.glob('models/*.py')])) + str([(f, os.path.getsize(f)) for f in sorted(glob.glob('out/*.blend'))])).encode()).hexdigest()
def taken():
    k = 0
    for f in glob.glob('.lanes/[0-9]'):
        with open(f) as h:
            try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(h, fcntl.LOCK_UN)
            except OSError: k += 1
    return k
def room(i):
    free = int(subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout or 0); return free > 5200 and time.time() - START[0] > 14 and i < 3 and len(glob.glob('.lanes/wait-*')) < 3 and taken() + len(BUSY) < 8      # artists who wait go first; eight scenes at once are all the card holds
         # artists who wait go first
def latest(d):
    t = []
    for x in [d, *glob.glob(d + '/*.png')]:
        try: t.append(os.path.getmtime(x))
        except OSError: pass      # somebody has just tidied up
    return max(t, default=0)
def pick():
    now = time.time(); com = shared(); c = []
    for n, f in shots().items():
        if n in BUSY or (os.path.isdir(f'{D}/{n}') and now - latest(f'{D}/{n}') < 45 and n not in STATE): continue
        s = STATE.get(n); own = sha([f]); age = now - (s or {}).get('t', 0)
        if not s: k = 0
        elif own != s['own'] and (age < 60 or now - os.path.getmtime(f) < 240): continue      # somebody is still working on it
        elif own != s['own']: k = 1
        elif com != s['shared'] and age > (5400 if s['ok'] else 120): k = 2
        elif not s['ok'] and age > 90: k = 1
        else: continue
        c.append((k, FIRST.index(n) if k == 0 and n in FIRST else 99, -age, n, own, com))
    return min(c) if c else None
def films():
    o = sorted((n for n in shots() if os.path.exists(f'{D}/view/{n}.mp4') and 'mask' not in n and 'piece' not in n), key=lambda n: (int((re.search(r'\d+', n) or ['999'])[0]), n))
    open(f'{D}/all.txt', 'w').writelines(f"file 'view/{n}.mp4'\n" for n in o); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-c', 'copy', '-movflags', '+faststart', f'{D}/all-tmp.mp4']) ; os.path.exists(f'{D}/all-tmp.mp4') and os.replace(f'{D}/all-tmp.mp4', f'{D}/view/all.mp4')
def work(i):
    time.sleep(3 * i)
    while not os.path.exists(f'{D}/halt'):
        p = None
        if room(i):
            with L:
                p = pick()
                if p: BUSY.add(p[3]); START[0] = time.time()      # a scene needs a while until its memory shows
        if not p: time.sleep(4); continue
        _, _, _, n, own, com = p; t = time.time()
        try: r = subprocess.run(['nice', '-n', '10', 'taskset', '-c', f'{66 + i * 5}-{70 + i * 5}', sys.executable, 'daily.py', n], capture_output=True, text=True, timeout=1500); out = r.stdout + r.stderr; ok = r.returncode == 0
        except subprocess.TimeoutExpired: out, ok = 'too long', False
        with L:
            STATE[n] = dict(own=own, shared=com, t=time.time(), ok=ok); json.dump(STATE, open(LOG, 'w')); BUSY.discard(n)
            if ok: films()
        why = '' if ok else [x for x in out.splitlines() if x.strip()][-1:]
        print(time.strftime('%H:%M:%S'), n, 'ok' if ok else 'FAILED', f'{time.time() - t:.0f}s', why, flush=True)
if __name__ == '__main__':
    T = [threading.Thread(target=work, args=(i,)) for i in range(6)]; [t.start() for t in T]; [t.join() for t in T]
