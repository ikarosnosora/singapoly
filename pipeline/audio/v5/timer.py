"""Measure the reference movie before a v5 picture or sound re-export."""
import re
import subprocess
from session import HERE, OUT, F, R, v, np, read
from measure import write
import foley

MOVIE = HERE.parents[1]/'renders'/'SINGAPOLY.mp4'


def find_bell(x, origin, probe):
    """Independent 0.8 s search, no scheduled audio time as a starting guess."""
    ref = v.filt(v.filt(probe, [31,16600]),14,'high')
    a,b = [np.diff(y.astype('d'),axis=0) for y in (x,ref)]
    dot = sum(v.sig.correlate(y,p,'valid',method='fft') for y,p in zip(a.T,b.T))
    energy = np.r_[0,np.cumsum(np.sum(a*a,axis=1))]
    r = dot/np.sqrt(np.maximum(energy[len(b):]-energy[:-len(b)],1e-15)*np.sum(b*b))
    lead = np.flatnonzero(np.max(abs(probe),axis=1)>=.1*abs(probe).max())[0]
    assert r.max()>.95
    return int(origin+r.argmax()+lead),float(r.max())


def measure():
    cmd = ['ffmpeg','-nostdin','-threads','1','-ss','77.5','-copyts','-i',str(MOVIE),'-an',
           '-filter_threads','1','-vf','crop=654:178:212:1092,showinfo,format=gray',
           '-frames:v','60','-threads','1','-f','rawvideo','-']
    proc = subprocess.run(cmd,capture_output=True,check=True)
    log = proc.stderr.decode()
    base = int(re.search(r'config in time_base: 1/(\d+)',log)[1])
    pts = np.array([int(x) for x in re.findall(r'\bn:\s*\d+ pts:\s*(\d+)',log)])[:60]
    frames = pts*60//base
    assert np.all(frames*base==pts*60) and np.array_equal(frames,np.arange(4650,4710))
    z = np.frombuffer(proc.stdout,'u1').reshape(60,178,654)>158
    # The last digit changes. The whole card is moving, so image differences
    # alone do not measure a clock stop. Use strokes inside the last digit.
    def counts(y,x):
        return z[:,slice(*y),slice(*x)].sum(axis=(1,2))
    left = counts((28,64),(538,587))
    upper = counts((0,46),(585,622))
    middle = counts((68,114),(585,622))
    lower = counts((130,176),(585,622))
    stopped = (left>400)&(middle>400)&(upper<50)&(lower<50)
    stop = np.flatnonzero(~stopped)[-1]+1
    assert stop<50 and lower[stop-1]>400 and left[stop-1]<50
    frame = int(frames[stop])
    print('stop',frame,frame/60,'s')
    write(OUT,'clock.csv','frame pts timescale seconds left_px top_px mid_px bottom_px stopped',
          zip(frames,pts,[base]*60,np.round(frames/60,7),left,upper,middle,lower,stopped.astype(int)))
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-threads','1','-ss','77.5',
                    '-i',str(MOVIE),'-an','-filter_threads','1','-vf',
                    'crop=720:240:180:1060,scale=246:82,tile=6x10:padding=2',
                    '-frames:v','1','-threads','1',str(OUT/'timer.png')],check=True)
    pcm = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-ss','77.75',
                                  '-i',str(MOVIE),'-vn','-t','0.88','-ar',str(R),'-ac','2','-f','f32le','-'])
    c = next(c for c in read() if c.key=='gold')
    p = v.pan(foley.custom(c)[:5*F],c.pan)
    onset,r = find_bell(np.frombuffer(pcm,'<f4').reshape(-1,2),round(77.75*R),p)
    print('AAC',onset,onset/R,r)
    write(OUT,'movie.csv','stop_frame picture_sample attack_sample corr',[[frame,frame*F,onset,round(r,6)]])


if __name__=='__main__':
    measure()
