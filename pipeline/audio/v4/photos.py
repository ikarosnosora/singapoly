"""Optional audio for the live photographs. The frame editor owns the clock."""
import json
import runpy
import subprocess
import scipy.ndimage as nd
from session import HERE, R, P, N, v, np, amp, db

film=runpy.run_path(str(HERE.parents[1]/'compose'/'album.py'))

def clip(path,seconds):
    """Centre real time on the middle frame like Photo.at(). If the camera
    runs backwards in a short handle, leave that part silent on the soundtrack."""
    data=json.loads(subprocess.check_output([
        'ffprobe','-v','error','-show_entries','stream=codec_type,duration:format=duration',
        '-of','json',path]))
    if not any(s['codec_type']=='audio' for s in data['streams']):return
    video=next(s for s in data['streams'] if s['codec_type']=='video')
    fps=film['FPS']
    duration=float(video.get('duration') or data['format']['duration'])
    frames=max(1,round(duration*fps))
    centre=(frames-1)/(2*fps)
    begin=round((centre-seconds/2)*R)
    size=round(seconds*R)
    stop=min(begin+size,round(frames*R/fps))
    start=max(0,begin)
    # Seek over long pre-rolls. Preserve stream offsets and pad delayed audio.
    wav=subprocess.check_output([
        'ffmpeg','-v','error','-nostdin','-threads','1','-ss',str(start/R),'-i',path,
        '-map','0:a:0','-vn','-sn','-t',str((stop-start)/R),
        '-af','aresample=48000:async=1:first_pts=0','-ac','2','-f','f32le','-'])
    x=np.frombuffer(wav,dtype='<f4').reshape(-1,2)
    if len(x)<R//40 or v.rms(x)<amp(-64):return
    x=v.filt(x,[116,10300],order=2)
    x=.58*x+.42*x.mean(axis=1,keepdims=True)
    x+=.25*v.filt(x,[500,3400])
    # Retain the dynamic shape , and don't turn a quiet floor up
    # to conversation level. Short recordings need padding for the LU meter.
    level=v.loud(np.pad(x,((0,max(0,R//2-len(x))),(0,0))))
    x*=min(amp(-25.5-level),amp(14),amp(-9)/max(v.peak(x),1e-8))
    x*=v.fade(np.arange(len(x))/R,.037,.055)[:,None]
    y=v.bus(size)
    v.sumat(y,max(0,-begin),x)
    return y

def duck(music,y):
    """Follow voice-band energy with a short look-ahead and a long release."""
    mid=v.filt(y,[330,3950])
    power=nd.uniform_filter1d(np.mean(mid**2,axis=1),round(.064*R))
    level=db(np.sqrt(np.maximum(power,0)))
    depth=3.8*np.clip((level+42)/17,0,1)
    hold=nd.maximum_filter1d(depth,round(.28*R),origin=round(.068*R))
    reduction=nd.uniform_filter1d(hold,round(.15*R))
    music*=amp(-reduction[:,None])

class Album:
    def __init__(self,cues,folder=None):
        self.cue,=[c for c in cues if c.lane=='music' and c.key=='album']
        self.start=self.cue.i-round(film['LEAD']*P)
        assert self.cue.length==film['SLOTS'] and round(film['BEAT']*R)==P
        self.files,own=film['pictures'](folder)
        if not own:self.files=[]
        self.count=len(self.files) or len(film['STAND_IN'])

    def mix(self,buses):
        # A silent fourth stem keeps the routing stable until photos arrive.
        buses['album']=v.bus(N)
        if not self.files:return
        _,total,spans=film['timing'](self.count)
        y=v.bus(round(total*R/film['FPS']))
        for i,((path,_),(a,b)) in enumerate(zip(self.files,spans)):
            if not path.lower().endswith(film['VIDEO']):continue
            x=clip(path,b-a)
            if x is None:continue
            t=np.arange(len(x))/R
            u=np.ones(len(x))
            if i:u=np.minimum(u,t/film['FADE'])
            if i<self.count-1:u=np.minimum(u,(b-a-t)/film['FADE'])
            v.sumat(y,round(a*R),x*np.sqrt(u*u*(3-2*u))[:,None])
        if np.max(abs(y))<amp(-65):return
        # Keep speech clear of the turning edges of the album.
        y*=v.fade(np.arange(len(y))/R,.35,.51)[:,None]
        # Give the follower enough pre-roll and release to start and end
        # at unity even when there is speech on the very last frame.
        pad=R//2
        duck(buses['music'][self.start-pad:self.start+len(y)+pad],
             np.pad(y,((pad,pad),(0,0))))
        v.sumat(buses['album'],self.start,y)
