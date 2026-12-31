"""Reconstruct just the three approved effects for the phone mix."""
import sys
from pathlib import Path

sys.dont_write_bytecode=True
sys.path.insert(1,str(Path(__file__).resolve().parent.parent/'v7'))
from clock7 import DEST,pcm,np,sf,v,R,F,N,P,sec,at,amp,db,level,stereo,write,SCALE,NAMES,print24
from session import read
from measure import printed_offset
import foley

SRC=DEST.parent/'v7b'
OUT=DEST.parent/'v7c'
TEMP=OUT/'.work'
CUTS=[(58.1,61.3),(65.8,66.55),(69.30,69.419)]
LABELS=['海湾','熟食中心','飞鸟']


def bird():
    # The feather and footstep share their first sample. Separate them
    # before the nonlinear room bus. No time-shift, no new source.
    a,b=at('F',24),at('F',27.5)
    lanes={key:v.bus(b-a) for key in ('room','dry','water')}
    for c in read():
        if not (c.section=='F' and a<=c.i<b):continue
        if c.lane=='run':x=foley.shoe(c)
        elif c.lane=='card':x=foley.card(c)
        elif c.key=='feather':
            wing=c
            x=foley.custom(c)
            probe=stereo(x,c.pan)
        else:continue
        v.sumat(lanes['dry' if c.key=='feather' else 'room'],c.i-a,x,amp(c.gain),c.pan)
    def render(wet):
        d={k:z.copy() for k,z in lanes.items()}
        if not wet:d['dry'].fill(0)
        return foley.finish(d)
    full,bare=render(True),render(False)
    i,j=wing.i,wing.i+len(probe)
    print('Wing samples',i,j, i/R,j/R,flush=True)
    assert (i,j)==tuple(map(sec,CUTS[2]))
    ref=pcm('sfx',a,b,SRC)
    w=slice(i-a,j-a)
    def avg(x):
        return v.nd.uniform_filter1d(x.astype('d').sum(axis=1),91)
    gain=(avg(ref*full)/np.maximum(avg(full**2),1e-10))[:,None]
    residual=level((ref-full*gain)[w])
    print('Reconstruction error',residual,'gain',db(gain[w].min()),db(gain[w].max()),flush=True)
    lag,corr=printed_offset(ref,i-a,probe)
    print('Match offset, r',lag,corr,flush=True)
    assert residual<-76 and abs(lag)<=1
    # Fade only the inaudible high-pass filter tail at the crop point.
    actual=((full-bare)*gain)[w]
    actual[-96:]*=np.cos(np.linspace(0,np.pi/2,96))[:,None]**2
    return actual


def effects():
    for index,(a,b) in enumerate(CUTS):
        i,j=sec(a),sec(b)
        source=pcm('sfx',i,j,SRC)-pcm('sfx',i,j) if index<2 else bird()
        np.save(TEMP/(str(index)+'.npy'),source)
        print(LABELS[index],level(source),flush=True)


if __name__=='__main__':
    TEMP.mkdir(parents=True,exist_ok=True)
    effects()
