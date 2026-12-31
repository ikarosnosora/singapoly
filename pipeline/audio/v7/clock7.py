"""Use the project's existing instruments and 48 kHz picture clock, read-only."""
from pathlib import Path
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(1,str(HERE.parent/'v6'))
from mixclock import (at,sec,curve,envelope,fade,level,rms,stereo,write,v,np,sf,
                      seed,amp,db,R,P,F,N,START,NAMES,SCALE,OUT as SOURCE)
DEST=SOURCE.parent/'v7'
WORK=DEST/'.print'


def pcm(k,a=0,b=N,folder=SOURCE):
    x,r=sf.read(folder/(k+'.wav'),start=a,stop=b,dtype='float32')
    assert r==R and x.shape==(b-a,2)
    return x


def print24(path,x):
    assert np.isfinite(x).all() and abs(x).max()<1
    sf.write(path,np.rint(x*SCALE).astype('i')<<8,R,subtype='PCM_24')


class Layers:
    def __init__(self):
        self.track=pcm('sfx')
        self.events=[]

    def add(self,i,y,title,note):
        assert y.ndim==2 and y.shape[1]==2
        self.track[i:i+len(y)]+=y
        self.record(i,len(y),title,note,y)

    def record(self,i,n,title,note,y):
        assert 0<=i<i+n<=N
        envelope=abs(y).max(axis=1)
        start=int(np.flatnonzero(envelope>envelope.max()*.01)[0])
        self.events.append([i,i+n,title,note,i+start,i+int(envelope.argmax()),round(level(y),3)])
