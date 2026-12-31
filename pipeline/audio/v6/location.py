"""Keep only checked, non-verbal regions, even on the isolated album stem."""
import json
import subprocess
from pathlib import Path

from mixclock import (ALBUM, R, F, P, ROOT, at, sec, v, np, amp, level, rms,
                      fade, envelope, old, write)


def decode(path):
    args=['ffmpeg','-nostdin','-loglevel','error','-threads','1','-i',str(path),
          '-map','0:a:0','-vn','-sn','-ar',str(R),'-ac','2','-f','f32le','-']
    return np.frombuffer(subprocess.check_output(args),'<f4').reshape(-1,2).astype('d')


def diffuse(x):
    # Attenuate narrow sustained PA tones and keep the diffuse crowd,
    # friction, street clatter and applause. No pitch or time alteration.
    f,t,z=v.sig.stft(x.T,R,nperseg=2048,noverlap=1792)
    mag=abs(z).mean(axis=0)
    local=v.nd.median_filter(mag,size=(17,1))
    mask=np.minimum(1.,(1.13*local/(mag+1e-9))**1.6)
    z*=.16+.84*v.nd.gaussian_filter(mask,(.55,1.1))
    return v.sig.istft(z,R,nperseg=2048,noverlap=1792)[1].T[:len(x)]


def crop(x,a,b,band,gain,attack,release,room=False):
    z=x[sec(a):sec(b)]
    assert len(z)==sec(b)-sec(a)
    z=v.filt(z,band,order=3)
    if room:
        z=diffuse(z)
    # Catch close camera clicks without bringing the floor up between them.
    z=rms(z,-23)
    z=.32*np.tanh(z/.32)
    return rms(z,gain)*envelope(len(z),attack,release)


# File times, not offsets into the crossfades. Short windows on 02 and
# 06 exclude speech at BOTH ends before filtering or reverb.
SELECT=[
    (.09,2.115,(100,7400),-37,.19,.28,False,'远处的风和车流'),
    (1.095,1.423,(430,4600),-37,.078,.094,False,'街边短促的轻响'),
    (.10,1.442,(170,4900),-36,.14,.19,False,'街声和一声轻响'),
    (.22,1.98,(350,5400),-39,.24,.24,True,'人群散声，减弱扩音器'),
    (.06,2.035,(190,5800),-37.5,.24,.32,False,'水声'),
    (1.989,2.215,(280,5100),-32,.039,.055,False,'短促的一声'),
    (.10,2.747,(182,5960),-34,.33,.57,True,'rec-17 体育馆人群和回声'),
]


def album(m,work):
    files,own=ALBUM['pictures']()
    assert own and [Path(p).stem for p,_ in files]==[f'{j:02d}' for j in range(1,8)]
    each,total,spans=ALBUM['timing'](7)
    assert abs(each*7.5*R-28*P)<.01
    start=at('I',5.5)
    fade_s=ALBUM['FADE']
    rows=[]
    for j,((file,_),(left,right),params) in enumerate(zip(files,spans,SELECT)):
        path=Path(file) if j<6 else old.ORIGINALS/'rec-17.mov'
        x=decode(path)
        a,b,band,g,att,rel,room,label=params
        y=crop(x,a,b,band,g,att,rel,room)
        # As in album.Photo.at, match the source centre to the centre
        # of the whole span including dissolve handles. Do not reverse audio.
        if j<6:
            fps=ALBUM['FPS']
            duration=float(subprocess.check_output(['ffprobe','-v','error','-select_streams',
                      'v:0','-show_entries','stream=duration','-of','csv=p=0',str(path)]))
            centre=(round(duration*fps)-1)/(2*fps)
            origin=start+sec((left+right)/2-centre)
        else:
            # The hall is independent of the silent clip. Let it rise with
            # the final dissolve and finish while the picture still stands.
            origin=at('I',6.5)+sec(j*each-.145)-sec(a)
        i=origin+sec(a)
        u=(i-start+np.arange(len(y)))/R
        w=np.ones(len(y))
        if j: w=np.minimum(w,(u-left)/fade_s)
        if j<6: w=np.minimum(w,(right-u)/fade_s)
        w=np.clip(w,0,1)
        y*=np.sqrt(w*w*(3-2*w))[:,None]
        # Trim unused zero-weight handles so all events describe real audio.
        valid=np.flatnonzero(w>0)
        i+=valid[0]
        y=y[valid[0]:valid[-1]+1]
        m.add('album',i,y,f'相册 {j+1:02d}',label)
        rows.append([Path(file).name,path.name,round(start/R+left,6),round(start/R+right,6),
                     round((i-origin)/R,6),round((i+len(y)-origin)/R,6),round(i/R,6),
                     round((i+len(y))/R,6),round(level(y),2),label])
    write(work,'photos.csv','photo audio_file span_start_s span_end_s source_in_s source_out_s film_in_s film_out_s rms_dbfs note',rows)


def peacock(m):
    # The source follows the same 4/30 handle as the cut of the clips.
    meta=json.loads((ROOT/'cards.json').read_text())['sentosa/19']
    assert meta['speed']==1
    offset=meta['start']+.14-4/30
    x=decode(old.ORIGINALS/'rec-05.mov')
    i=at('C',26.7)
    y=m.y['field'][i:at('C',31.2)]
    # Only the proxy bird recording lies here. No changes to the
    # insect track which enters at beat 31.4.
    y[:]=0
    cuts=[(offset,1.153,-29.5,.11,.068,'羽声'),
          (2.062,offset+len(y)/R,-34,.087,.112,'室外风声')]
    for a,b,g,att,rel,label in cuts:
        z=crop(x,a,b,(190,8100),g,att,rel)
        m.add('field',i+sec(a)-sec(offset),z,'孔雀卡',f'rec-05 {a:.3f}–{b:.3f} s · '+label)
