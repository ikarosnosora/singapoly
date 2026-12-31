"""Score, location recordings and sparse post-room automation."""
from session import v, dry, seed, raw, trim, recording, np, amp, env, R, P, PRINT, fold
from score import Band
from photos import Album

def source(c):
    if c.key=='breakfast':
        # The Live Photo paired with the toast, eggs and kopi. Keep one
        # unbroken strip, including the small clink under the lid contact.
        # Trim to a quiet, low-slope join so lossy encoders have very
        # little discontinuity to approximate at the ends of their blocks.
        i=1400
        x=v.filt(raw(2)[0][i:i+c.n],[105,4800],order=2)
        assert len(x)==c.n
        return x*v.fade(np.arange(c.n)/R,.25,.11)[:,None]/v.rms(x)
    if c.key=='pb':
        # Two real strokes. Let just the bell's ringing pass under the medal.
        # Keep only the resonant band in the hall.
        start=round(.13*R)
        x=raw(16)[0][start:round(1.92*R)].copy()
        x=v.filt(x,177,'high',order=3)
        # Cross the room tone in the draw. The first bell at +226 ms
        # is fully open and the runner gets the end of the sentence.
        x*=v.fade(np.arange(len(x))/R,.202,.16)[:,None]**2
        y=v.bus(c.n)
        v.sumat(y,0,x)
        ring=v.filt(y,[1555,1600])
        tail=ring.copy()
        seed('pb/stadium')
        v.space(tail,2.37,.49,860,3520)
        y+=tail*env(y,[(.6,.035),(1.95,.13),(3.56,.46)])
        return y*v.fade(np.arange(c.n)/R,.002,.31)[:,None]/v.rms(x)
    if c.key in ('stand','stadium'):
        # The crowd opens on the silk. A second, diffuse layer continues
        # through the paper fall to the locked live voice.
        seed(c.key)
        from session import textures
        close=c.key=='stand'
        if close:
            # The actual swell is clear in the first half of rec-17.
            # Keep its vowels contiguous. Scatter the distant voices only.
            start=round(.12*R)
            y=v.filt(raw(17)[0][start:start+c.n],[211,6460],order=3)
            assert len(y)==c.n
        else:
            y=textures.grains(17,.45,1.85,c.n/R,(.054,.16),104,(.84,1.13),(260,2600))
        v.space(y,.65,.26 if close else .59,320,4700)
        y/=v.rms(y)
        if close:
            y*=amp(env(y,[(0,-6),(.16,1),(.72,0),(.96,-4),(1.16,-4),(1.47,0),
                          (2.36,-3),(2.55,-6),(3.22,-3),(4.4,-7),(5.6,-11)]))
        return y*v.fade(np.arange(c.n)/R,.009,.048)[:,None]
    if c.key=='cabin':
        x=raw(1)[0][round(.38*R):round(.38*R)+c.n].copy()
        x=v.filt(x,[44,2200],order=3)
        x=.73*x.mean(axis=1,keepdims=True)+.27*x
        x*=env(x,[(0,.18),(.23,.22),(.34,1),(3,1),(3.23,.32),(3.62,0)])
    elif c.key=='rain':
        from board import rain_shape
        start=round(2*R)
        x=raw(6)[0][start:start+c.n].copy()
        x=v.filt(x,[79,15000],order=2)
        x*=rain_shape(c.beat+np.arange(c.n)/P)[:,None]
    else:
        return trim(dry(c.key),c.n,.115)
    assert len(x)==c.n
    return x*v.fade(np.arange(len(x))/R,.008 if c.key=='cabin' else .025,.088)[:,None]/v.rms(x)

def quiet(x,i,n,fade=.023):
    k=min(i,round(fade*R))
    if k: x[i-k:i]*=np.cos(np.linspace(0,np.pi/2,k))[:,None]**2
    x[i:i+n]=0
    k=min(len(x)-i-n,round(.006*R))
    if k>0: x[i+n:i+n+k]*=np.sin(np.linspace(0,np.pi/2,k))[:,None]**2

def draw(cues):
    """End of the exclusive spoken passage. The voice continues under paper."""
    c,=[c for c in cues if c.section=='F' and c.key=='flick.won']
    return c.i

def automate(cues,tracks):
    for stem,x in tracks.items():
        points=[(c.i,c.gain) for c in cues if c.lane=='ride' and c.key==stem]
        if points:
            assert points[0][1]==points[-1][1], f'{stem} gain changes across loop'
            for a,b in zip(points,points[1:]):
                i,g=a; j,h=b
                assert j>i
                x[i:j]*=amp(np.linspace(g,h,j-i,endpoint=False))[:,None]
            x[:points[0][0]]*=amp(points[0][1])
            x[points[-1][0]:]*=amp(points[-1][1])
        for c in cues:
            if c.lane=='lock':
                quiet(x,c.i,draw(cues)-c.i)
            if c.lane=='rest' and c.key in ('all',stem):
                quiet(x,c.i,c.n)

def render(cues,album=None):
    if album is None:album=Album(cues)
    print('Album',album.count,'photos' if album.files else 'stand-ins',flush=True)
    band=Band(album.count)
    y=band.render(cues)
    album.thumbs=band.thumbs
    del band
    field=v.bus(PRINT)
    for c in cues:
        if c.lane=='field':
            v.sumat(field,c.i,source(c),amp(c.gain)*1.1,c.pan)
    result=dict(music=y,field=fold(field))
    automate(cues,result)
    album.mix(result)
    return result

def lock(cues,parts):
    c,=[c for c in cues if c.lane=='lock']
    assert c.key=='66' and c.n==round(1.76*R) and c.gain==c.pan==0
    end=draw(cues)
    assert c.i<end<c.i+c.n
    for x in parts.values():assert not np.any(x[c.i:end])
    parts['field'][c.i:c.i+c.n]+=recording(c)
    return c.i,end
