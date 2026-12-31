#!/usr/bin/env python3
"""Build from pipeline/ with python -B audio/build.py"""
from library import (R, F, N, START, STEM, STEMS, LANES, OUT, ROOT, rows, sample, score_sample as beat,
                     performances, amp, db, v)
import subprocess
import tempfile
import time
from pathlib import Path
import numpy as np
import scipy.ndimage as nd
import soundfile as sf
import textures

def pos(shot,frame=0):
    return int(START[shot]*F)+round(frame*F)

MUSIC_HOLES=[(beat(a),beat(b)) for a,b in v.music_out]+[(pos(6,62),pos(6,112))]
FX_HOLES=[(beat(a),beat(b if a!=77 else 83)) for a,b in v.sfx_out if a!=197]+[(pos(41,54),pos(42))]
VOIDS=[(beat(a),beat(b)) for a,b in v.voids if a!=197]+[
       (pos(6,68),pos(6,84)),(pos(88,94),pos(88,112))]
LIVE=[(pos(a),pos(b)) for a,b in [(16,17),(25,26),(27,28),(34,35),(66,67),(83,84)]]

def mute(x,i,j,ms=6):
    # End-exclusive. Bring the last sample before a mute down to zero.
    k=min(i,round(ms*R/1000))
    if k: x[i-k:i]*=np.cos(np.linspace(0,np.pi/2,k))[:,None]**2
    x[i:j]=0

def shape(y,pairs):
    return y*np.interp(np.arange(len(y))/F,*zip(*pairs)).reshape((-1,)+(1,)*(y.ndim-1))

def play():
    bank=performances()
    buses={k:v.bus(N) for k in LANES}
    kicks=[]
    events=[]
    # The return uses the actual outgoing wood and air, before reverb.
    # Sequence it last so moving a row within the CSV cannot change it.
    island=v.bus(60*F)
    for row in sorted(rows(),key=lambda r:r['take']=='submerge'):
        i=sample(row)
        assert 0<=i<N,row
        shot=int(row['shot'])
        lane=row['lane']
        key=row['take']
        g=amp(float(row['level_db']))
        pan=float(row['pan'])
        assert -1<=pan<=1
        if key.startswith('v'):
            x,name,orig,*_=bank[key]
            assert STEM[orig]==STEM[lane],row
            if key=='v0712':
                x=shape(x,[(0,1),(24,1),(34,.61),(42,.19),(55,0)])
            if key=='v0722': # keep continuity with the real rain under the model
                x=x+.21*v.filt(x,[4500,11800])*np.linspace(0,1,len(x))[:,None]
            if key=='v0938':
                # Damped contact on the rim of the plinth, thumb-muted pluck.
                x=shape(x,[(0,1),(3,1),(7.7,0)])
            if key=='v0786':
                # The corner still spins after the third contact.
                x=shape(x,[(0,.35),(8,.52),(22,.46),(34,.94),(81,.89),(84,0)])
        elif key=='submerge':
            x=textures.submerge(island)
        else:
            x=textures.make(key)
            if shot==6 and key.split('.')[0] in ('rise','rimrun','leafrush','pop'):
                v.sumat(island,i-pos(6,100),x,g,pan)
        if lane=='dr' and bank[key][1]=='kick':kicks.append((i,g/.74))
        assert len(x)>1 and np.isfinite(x).all()
        v.sumat(buses[lane],i,x,g,pan)
        # Keep a short reference for checking the revised foley against
        # the printed composite, even where several transients coincide.
        mag=abs(x) if x.ndim==1 else abs(x).max(axis=1)
        probe=None
        if STEM[lane]=='sfx' or (shot==6 and row['sound']=='lead'):
            # Use more of a quiet layer to distinguish it from louder
            # simultaneous sources such as the final enamel sign.
            window={'rise':60,'flex':42,'chips':24,'gel':26,'confetti':28,
                    'wake':30,'v0890':48,'v0768':44,'v0923':36,'underfoot':12}.get(key,6)
            if key.startswith('float.'): window=12
            probe=v.pan(x[:window*F],pan)
        events.append((row,i,len(x),int(np.argmax(mag>.1*mag.max())),int(np.argmax(mag)),probe))
    return buses,kicks,events

def dip(x,i,db_cut,hold,release,lead=.009):
    n,m=round(R*lead),round(R*(hold+release))
    t=np.arange(-n,m)/R
    weight=np.interp(t,[-lead,0,hold,hold+release],[0,1,1,0])
    x[i-n:i+m]*=amp(-db_cut*np.sin(np.pi/2*weight)**2)[:,None]

def scene_room(x,decay,gain,lo,hi,seed):
    """Short early reflections and filtered diffuse decay, from synthesized
    impulse responses. Convolve occupied regions only, with room for the tail."""
    v.create_rng(seed)
    for a,b in [(1,7),(22,23),(35,36),(41,43),(60,66),(75,81),(85,86)]:
        v.space(x[pos(a):pos(b)],decay,gain,lo,hi)

def combine(buses,kicks,events):
    dr,ba,co,so,fx,field,dry,water,close=[buses[k] for k in ('dr','bass','comp','solo','sfx','field','dry','water','close')]
    v.create_rng(24315)
    v.space(dr,.38,.134,195,7100)
    v.space(co,.69,.212,243,7000)
    v.space(so,.74,.214,310,7960)
    reflected=v.filt(so,[450,4400])
    # Keep the duck phrase solo, and the ending free of repeated notes.
    mute(reflected,pos(5),pos(6,112),31)
    mute(reflected,pos(85),N,18)
    for q,g in [(.75,.089),(1.5,.043)]:
        v.sumat(so,v.grid(q),reflected[:,::-1],g)
    del reflected
    # Only the pitched players spread as the last letter lands. The bass,
    # the kit and the position of the duck in the O stay anchored.
    for track in (co,so):
        chord=track[pos(6,244):pos(7)]
        sides=chord-chord.mean(axis=1,keepdims=True)
        chord+=shape(sides,[(0,0),(8,.48),(103,.48),(137,.14),(148,0)])
    for a,b in [(124,127),(131,131.5)]:mute(dr,beat(a),beat(b),10)
    side=np.ones(N,'f')
    t=v.time(.246)
    for i,g in kicks:
        curve=1-.68*min(1,g)*np.exp(-(t/.103)**1.67)*np.minimum(1,t/.0021)
        n=min(len(t),N-i)
        side[i:i+n]=np.minimum(side[i:i+n],curve[:n])
    y=dr*.958+ba*side[:,None]*.98+co*(.73+.27*side[:,None])*1.08+so*1.18
    y[beat(112):beat(120)]*=np.linspace(.9,1,v.grid(8))[:,None]
    y[beat(127):beat(140)]*=np.linspace(1,1.1,v.grid(13))[:,None]
    y[beat(138):beat(140)]*=np.interp(np.arange(2*v.P),[0,720],[1,1.095])[:,None]
    section=y[beat(139):beat(140)]
    section-=.275*v.filt(section,[540,3080])*v.fade(v.time(v.B),.021,.099)[:,None]
    y=v.filt(np.tanh(v.filt(y,[29,15800])*1.26),14,'high').astype('f')*.921
    # Thin the turn under the nine notes in the water. Give the held E-flat
    # its full release, then leave room for the edge of the photograph.
    title=y[pos(6):pos(7,14)]
    title[:]=shape(title,[(110,1),(112,.89),(134,.89),(140,.72),(156,.72),(160,.57),
                         (166,.73),(182,.83),(199,.64),(244,.64),(252,1),
                         (341,1),(361,.82),(373,.86),(384,.79),(391,.35),
                         (393,.35),(401,.94),(406,1)])
    lid=y[pos(85,78):pos(86)]
    lid*=np.linspace(1,.23,len(lid))[:,None]
    # Take-driven emphasis follows picture changes made in the table.
    dips={'v0735':(2.6,.041,.11),'near.1':(1.1,.052,.110),'plop':(3.3,.075,.114),
          'ring':(2.7,.065,.115),'face.0':(1.55,.036,.093),'face.1':(1.75,.031,.11),'bite':(1.5,.026,.09)}
    for row,i,*_ in events:
        if row['take'] in dips:dip(y,i,*dips[row['take']])
        if row['take']=='wing.12':
            # Take a little presence out of the band while the three birds
            # pass. Leave the bass player's low notes and the kick untouched.
            z=y[i-768:i+21600]
            filt=v.sig.butter(2,[1250,6700],fs=R,btype='band',output='sos')
            z-=.28*v.sig.sosfiltfilt(filt,z,axis=0)*v.fade(np.arange(len(z))/R,.016,.085)[:,None]
    # Preserve the little dry MRT, the towel and the look down. Crossfades
    # occur on the silent sides of the changes of acoustic.
    station=fx[pos(68):pos(75)].copy()
    v.space(fx,.319,.105,221,7850)
    fx[pos(68):pos(75)]=station
    scene_room(water,.46,.134,220,6840,6075)
    scene_room(close,.174,.085,330,9410,2260)
    # Separate the city stop from the turn. The sea under the title has
    # its own perspective and closes on the photo, just as it does on the box.
    for wet in (water,close):
        mute(wet,pos(6,160),pos(6,164),38)
        mute(wet,pos(7),pos(8),38)
        mute(wet,pos(85,56),pos(86),12)
    # Water and hall are already stereo; keep low end stable.
    fx+=dry+water+close
    fx[:]=v.filt(np.tanh(v.filt(fx,[31,16600])*1.19),14,'high')*.93
    field*=1.1
    audience=fx[beat(110):beat(112)]
    audience[:]=.77*audience+.23*audience.mean(1,keepdims=True)
    for a,b in MUSIC_HOLES:mute(y,a,b,1.75 if a==pos(66) else 12)
    for a,b in FX_HOLES:mute(fx,a,b,1.75 if a==pos(66) else 6)
    # Nothing bleeds into the real close-up. Non-linear paths and room
    # returns have already been printed at this point.
    for a,b in VOIDS:
        for x in (y,fx,field):mute(x,a,b,3)
    for x in (y,fx,field):
        x[-1080:]*=np.linspace(1,0,1080)[:,None]
    return [y,fx,field]

def master(parts):
    # 4× true peak lookahead on the stereo sum. A single gain envelope rides
    # all three tracks. Freeze the approved 66 capture at its exact PCM gain.
    x=sum(parts)
    peaks=v.intersample(x)
    for z in parts: np.maximum(peaks,abs(z).max(axis=1),out=peaks)
    ahead=nd.maximum_filter1d(peaks,2113,origin=650)
    a,b=pos(66),pos(67)
    gain=amp(-14-v.loud(x))
    for _ in range(5):
        lim=np.minimum(1,amp(-2.55)/(ahead*gain+1e-10)).astype('f')
        lim=nd.uniform_filter1d(nd.uniform_filter1d(lim,369),369)
        env=np.float32(gain)*lim
        env[a:b]=np.float32(.6994491)
        lu=v.loud(x*env[:,None])
        if abs(lu+14)<.005:break
        gain*=amp(-14-lu)
    assert abs(lu+14)<.04
    for z in parts:z*=env[:,None]
    return {'trim':float(db(gain)),'reduction':-float(db(lim.min())),
            'limited':float(np.mean(lim<.997)*100),'predicted':lu}

def export(parts,work):
    total=np.zeros((N,2),'i')
    for name,z in zip(STEMS,parts):
        assert abs(z).max()<1
        q=np.rint(z*8388608).astype('i')
        sf.write(work/(name+'.wav'),q<<8,R,subtype='PCM_24')
        total+=q
    assert abs(total).max()<8388608
    sf.write(work/'mix.wav',total<<8,R,subtype='PCM_24')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-y','-i',str(work/'mix.wav'),
                    '-c:a','aac','-b:a','288k','-movflags','+faststart','-movie_timescale','48000',
                    str(work/'声音.m4a')],check=True)

def build():
    import measure
    started=time.monotonic()
    OUT.mkdir(exist_ok=True,parents=True)
    print('Sequencing',flush=True)
    buses,kicks,events=play()
    print(len(events),'takes, mixing',flush=True)
    parts=combine(buses,kicks,events)
    buses.clear()
    stats=master(parts)
    print(stats,flush=True)
    # Stage the complete print before replacing any published asset.
    with tempfile.TemporaryDirectory(prefix='.print-',dir=OUT) as tmp:
        work=Path(tmp)
        export(parts,work)
        del parts
        measure.check(work,events,stats)
        dest=ROOT/'drafts'
        dest.mkdir(exist_ok=True)
        for path in work.iterdir():
            if path.name=='mix.wav': continue # mix is the exact integer sum
            path.replace((dest if path.suffix=='.m4a' else OUT)/path.name)
    print(f'Verified and printed in {time.monotonic()-started:.1f} s',flush=True)
if __name__=='__main__':build()
