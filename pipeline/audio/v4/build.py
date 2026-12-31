"""From pipeline/: python -B audio/v4/build.py"""
from session import read, v, np, sf, R, P, amp, db, OUT, pos, START, END
import beds
import sys, tempfile, time
from pathlib import Path
import scipy.ndimage as nd

def master(cues,parts):
    speech,draw=beds.lock(cues,parts)
    x=sum(parts.values())
    peaks=v.intersample(np.concatenate([x[-128:],x,x[:128]]))[128:-128]
    for z in parts.values(): np.maximum(peaks,abs(z).max(axis=1),out=peaks)
    ahead=nd.maximum_filter1d(peaks,2113,origin=650,mode='wrap')
    release=np.cos(np.linspace(0,np.pi/2,round(.045*R)))**2
    gain=amp(-14-v.loud(x))
    for _ in range(7):
        lim=np.minimum(1,amp(-2.45)/(gain*ahead+1e-10)).astype('f')
        lim=nd.uniform_filter1d(nd.uniform_filter1d(lim,369,mode='wrap'),369,mode='wrap')
        env=np.float32(gain)*lim
        env[speech:draw]=1
        tail=env[draw:draw+len(release)]
        tail+=(1-tail)*release
        y=x*env[:,None]
        measured=v.loud(y)
        if abs(measured+14)<.004: break
        gain*=amp(-14-measured)
    assert abs(measured+14)<.04
    for z in parts.values(): z*=env[:,None]
    return float(db(gain)),-float(db(lim.min())),float(100*np.mean(lim<.997))

def write(work,parts):
    for name,z in parts.items():
        assert np.isfinite(z).all() and abs(z).max()<1
        q=np.rint(z*8388608).astype('i')
        sf.write(work/(name+'.wav'),q<<8,R,subtype='PCM_24')

def build(beds_only=False,album_folder=None):
    start=time.monotonic()
    OUT.mkdir(parents=True,exist_ok=True)
    cues=read()
    print('Music & location',flush=True)
    album=beds.Album(cues,album_folder)
    tracks=beds.render(cues,album)
    if not beds_only:
        import foley
        tracks['sfx'],marks=foley.render(cues,tracks)
    stats=master(cues,tracks)
    print('Gain, max reduction, limited %',stats,flush=True)
    with tempfile.TemporaryDirectory(prefix='.printing-',dir=OUT) as tmp:
        work=Path(tmp)
        write(work,tracks)
        del tracks
        if beds_only:
            for name in ('music','field','album'):
                if not (work/(name+'.wav')).exists():continue
                z=sf.read(work/(name+'.wav'),dtype='float32')[0]
                if not np.any(z):
                    print(name,'silent')
                    continue
                print(name,v.loud(z),db(v.peak(z)),flush=True)
                for sec in START:
                    y=z[pos(sec):END[sec]*P]
                    if np.any(y): print(sec,round(v.loud(y),1),end=' ')
                print()
            print('Level check only. The full print is unchanged.')
            return
        else:
            import verify
            verify.check(work,cues,marks,stats,album)
        for p in work.iterdir():
            if p.name!='mix.wav': p.replace(OUT/p.name)
    print(f'{time.monotonic()-start:.1f} seconds',flush=True)
if __name__=='__main__':build('--beds' in sys.argv)
