"""v6 picture clock. Leave v5's approved sound and editing tools read-only."""
import csv
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(1, str(HERE.parent/'v5'))
from session import R, P, F, v, np, sf, db, amp, seed, raw, textures, old

# The picture team can change takes.py while the mix is being worked on.
# This is the picture lock for this print, in the same order as v5.
LENGTHS = dict(A1=7, A2=22, P=10, A3=15, C=34, D=20, E=14, F=49, G=14,
               H=14, I=39, **{'88-towel':12}, J=8)
START = {}
N = 0
for section, length in LENGTHS.items():
    START[section] = N
    N += P*length
assert N == 7224*F == 5779200 and R == 48000 and P == 22400
SCALE = 8388608
BASE, OUT = (ROOT/'assets/audio'/k for k in ('v5','v6'))
SHIFT = 12*P
NAMES = ('music','sfx','field','album')
ALBUM = runpy.run_path(str(ROOT/'compose/album.py'))
assert ALBUM['SLOTS']==28 and ALBUM['LAST']==1.5 and ALBUM['BEAT']*R==P


def at(section,beat=0):
    return START[section]+round(beat*P)


def sec(seconds):
    return round(seconds*R)


def curve(t,*pairs):
    return np.interp(t,*zip(*pairs))


def fade(t,attack,release):
    return v.fade(t,attack,release)**2


def envelope(n,attack,release):
    return fade(np.arange(n)/R,attack,release)[:,None]


def level(x):
    return float(db(v.rms(x)))


def rms(x,target):
    return x*amp(target-level(x))


def stereo(x,pan=0.):
    return v.pan(x,pan)


def write(folder,filename,head,rows):
    with (folder/filename).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split())
        w.writerows(rows)


def read_pcm(folder,k):
    x,rate=sf.read(folder/(k+'.wav'),dtype='float32',always_2d=True)
    assert x.shape==(N-(SHIFT if folder==BASE else 0),2) and rate==R
    return x


class Session:
    def __init__(self):
        self.y={}
        self.events=[]
        for name in NAMES:
            x=read_pcm(BASE,name)
            y=v.bus(N)
            y[:at('H')]=x[:at('H')]
            end=at('I',35.22)
            y[end:]=x[end-SHIFT:]
            if name=='field': # keep last few milliseconds of the v5 water prelap
                y[at('H'):sec(86.4)]=x[at('H'):sec(86.4)]
            if name=='sfx':
                # Reuse the original first card contacts, garden and
                # room, then extend the leaf bed under the additional photographs.
                a,b=at('I',3.429),at('I',12)
                y[a:b]=x[a-4*P:b-4*P]
                a=at('I',29)
                y[a:end]=x[a-SHIFT:end-SHIFT]
            self.y[name]=y

    def mark(self,k,i,j,label,description):
        assert 0<=i<j<=N
        s=next(s for s in reversed(START) if START[s]<=i)
        self.events.append((i,j,s,round((i-START[s])/P,6),k,label,description))

    def add(self,k,i,x,label,description):
        assert x.ndim==2 and x.shape[1]==2
        self.mark(k,i,i+len(x),label,description)
        self.y[k][i:i+len(x)] += x
