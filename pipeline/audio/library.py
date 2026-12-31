"""Local dry takes. The previous artist's generator is a read-only instrument library.
No v2 playback, master, file writes, cue positions or gain automation are used.
"""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'

import csv
import functools
import hashlib
import importlib.util
import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
AUDIO = ROOT/'assets/audio'
OUT = AUDIO/'v3'
SRC = AUDIO/'src'
ORIGINALS = Path(os.getenv('SINGAPOLY_SRC',ROOT/'recordings'))      # rec-01.mov ...: private field recordings, see recordings.csv
V2 = HERE/'v2/build.py'
# The identifiers in cues.csv select takes in this particular seeded performance.
assert hashlib.sha256(V2.read_bytes()).hexdigest() == 'f33c520cc697b02cd217edb5f6523253b6a7b194351800c1cd0578ebcf9661c0'
spec = importlib.util.spec_from_file_location('instruments_v2', V2)
v = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(v)
R, F, BEAT = 48000, 800, 28
# Picture keeps the original bar numbers. Only absolute score positions
# (never durations, delays, or the v2 instrument bank) cross the title splice.
plan = runpy.run_path(str(HERE/'shots.py'))
shots = plan['shots']()
assert [s['n'] for s in shots]==list(range(1,90))
START = np.array([0]+[s['start'] for s in shots]+[plan['shown'](shots[-1])])
assert list(START[2:])==[plan['shown'](s) for s in shots]
def score_sample(b):
    return v.grid(b)+(plan['TITLE']*F if b*BEAT>=plan['TITLE_AT'] else 0)

assert list(START[1:]*F)==[score_sample(b) for b in v.cuts]
N = int(START[-1])*F
assert N==4704000 and START[7]==728 and START[85]==5488 and START[89]==5796
STEMS = ('music','sfx','field')
LANES = ('solo','comp','bass','dr','sfx','field','dry','water','close')
STEM = dict(zip(LANES,('music',)*4+('sfx','field','sfx','sfx','sfx')))
TABLE = HERE/'cues.csv'
amp, db = v.amp, v.db

@functools.lru_cache(3)
def raw(num):
    """Decode each named phone recording only once, audio only, on this machine."""
    ext = 'MOV' if num in (6,7,8,14,15) else 'mov'
    name = f'rec-{num:02d}.{ext}'
    SRC.mkdir(parents=True,exist_ok=True)
    wave = SRC/f'rec-{num:02d}.wav'
    if not wave.exists():
        if not (ORIGINALS/name).is_file(): raise FileNotFoundError(f'{ORIGINALS/name}: a private field recording, not part of this project. audio/recordings.csv says what each one is, cues.csv which seconds are used; put one of your own there')
        temp = wave.with_suffix('.partial.wav')
        subprocess.run(['ffmpeg','-loglevel','error','-nostdin','-y','-threads','1','-i',
                        str(ORIGINALS/name),'-map','0:a:0','-vn','-map_metadata','-1',
                        '-ac','2','-ar',str(R),'-c:a','pcm_f32le',str(temp)],check=True)
        temp.replace(wave)
    x,sr = sf.read(wave,always_2d=True)
    assert sr==R and x.shape[1]==2
    return x,name

@functools.cache
def performances():
    """Capture the unmastered takes, before the old sequencer places them.
    V2's first cabin extension and seed-dependent note releases survive intact.
    Motion within a take (e.g. a flyby) is embedded, pan in CSV is a trim.
    """
    bank = {}
    def collect(track,b,name,y,g=1,p=0,n=None,**meta):
        key = f'v{len(bank)+1:04d}'
        if np.ndim(p):
            y,p = v.pan(y,p),0.
        bank[key] = (np.asarray(y,'f'),name,track,n,b,g,p,meta)
    v.raw, v.hit, v.log = raw, collect, lambda *a,**kw: None
    # One scratch buffer for V2's unused board rain processing, no writes to disk.
    v.tracks = {'field':v.bus()}
    v.kicks = []
    v.score()
    v.location()
    v.foley()
    v.tracks.clear()
    assert len(bank)==944
    return bank

def rows():
    with TABLE.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))

def sample(row):
    return int(START[int(row['shot'])])*F + round(float(row['frame'])*F)
