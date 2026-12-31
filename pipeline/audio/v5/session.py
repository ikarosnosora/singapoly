"""Shared sample clock. Read the v3 performance as an instrument bank only."""
import sys, csv, zlib, runpy
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from library import v, R, F, AUDIO, STEMS, performances, raw, amp, db
import library as old
import textures
import numpy as np
import soundfile as sf

OUT = AUDIO / 'v5'
P = 28 * F

def timetable(folder=HERE):
    with (folder/'cues.csv').open(encoding='utf8',newline='') as file:
        rows = [row for row in list(csv.reader(file))[1:] if row]
    film=runpy.run_path(str(HERE.parents[1]/'compose'/'takes.py'))
    assert round(film['BEAT']*R)==P==v.P and R==48000
    start,end={},{}
    for section,at,length in film['table']():
        assert section not in start and length>0
        start[section]=at
        end[section]=at+length
    assert [r[0] for r in rows if r[2]=='section']==list(start)
    assert all(not r[6] for r in rows if r[2]=='section'), 'set take lengths in takes.py only'
    return start,end,[r for r in rows if r[2]!='section']

START,END,ROWS = timetable()
N = max(END.values()) * P
PRINT = N + 4*P  # additional space for room returns and the breakfast recording

def fold(x):
    """The same recording / filter state continues past the cut into A1."""
    assert len(x)==PRINT and np.max(abs(x[-F:]))<1e-7, 'increase the tail handle'
    x[:PRINT-N]+=x[N:]
    return x[:N]

def pos(section, beat=0):
    return START[section]*P + round(beat*P)

def seed(key):
    v.create_rng(zlib.crc32(key.encode('utf8')))

@dataclass(frozen=True)
class Cue:
    section: str
    beat: float
    lane: str
    key: str
    gain: float
    pan: float
    length: float
    detail: str
    @property
    def i(self):
        return pos(self.section,self.beat)
    @property
    def n(self):
        return round(self.length*P)

def read(rows=ROWS):
    cues = [Cue(a,float(b),c,d,float(e or 0),float(f or 0),float(g or 0),h)
            for a,b,c,d,e,f,g,h in rows]
    for c in cues:
        assert 0<=c.i<END[c.section]*P and -1<=c.pan<=1 and c.n>=0, c
        assert c.lane in ('music','field','lock','room','dry','water','card','run','ride','rest'),c
        if c.lane=='ride': assert c.key in STEMS,c
        if c.lane=='rest': assert c.key in (*STEMS,'all') and 0<c.n<=N-c.i,c
    return sorted(cues,key=lambda c:c.i)

def env(x,points,unit=P):
    return np.interp(np.arange(len(x))/unit,*zip(*points)).reshape((-1,)+(1,)*(x.ndim-1))

def trim(x,n,fade=.05):
    if not n or len(x)<=n: return x
    y=x[:n].copy()
    k=min(round(fade*R),n)
    y[-k:]*=np.cos(np.linspace(0,np.pi/2,k)).reshape((-1,)+(1,)*(x.ndim-1))**2
    return y

def dry(key):
    return performances()[key][0] if key.startswith('v0') else textures.make(key)

def recording(c):
    """One uninterrupted sentence. Keep the runner centred above the stadium PA."""
    start=round(9.30*R)
    src=raw(15)[0][start:start+c.n]
    assert len(src)==c.n
    x=.24*src+.76*src.mean(axis=1,keepdims=True)
    x=v.filt(x,164,'high',order=3)
    x+=.34*v.filt(x,[440,3400])
    # Keep the final vowel through the card draw, taper only the room
    # as the first bell strikes in the next phone recording.
    x*=v.fade(np.arange(c.n)/R,.027,.174)[:,None]
    x*=amp(-15.2-v.loud(x))
    x*=min(1,amp(-2.5)/v.peak(x,8))
    return (np.rint(x*8388608)/8388608).astype('f')
