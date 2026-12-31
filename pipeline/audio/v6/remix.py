"""python -B audio/v6/build.py"""
import json
from mixclock import Session, at, N, OUT, NAMES, v, R, sf, np, amp, db, SCALE, envelope
import contacts
import location
import phrases
import flight_sound
import extras


STAGE=OUT/'.mix'


def save(m,phase):
    for name,y in m.y.items():
        np.save(STAGE/(phase+'-'+name),y)
    events=[[int(i),int(j),*row] for i,j,*row in m.events]
    (STAGE/(phase+'.json')).write_text(json.dumps(events))


def restore(phase):
    m=Session.__new__(Session)
    m.y={k:np.load(STAGE/(phase+'-'+k+'.npy')) for k in NAMES}
    m.events=json.loads((STAGE/(phase+'.json')).read_text())
    return m


def run(phase):
    STAGE.mkdir(parents=True,exist_ok=True)
    if phase=='sources':
        m=Session()
        contacts.shoe(m)
        contacts.tuck(m)
        contacts.gel(m)
        location.peacock(m)
        location.album(m,STAGE)
        save(m,phase)
    elif phase=='ride':
        m=restore('sources')
        flight_sound.pass_by(m)
        flight_sound.water(m)
        phrases.ride(m)
        phrases.album(m)
        save(m,phase)
    elif phase=='print':
        m=restore('ride')
        flight_sound.wind_pressure(m)
        for key in contacts.GLASS:
            contacts.glass(m,key)
        extras.apply(m)
        trim=master(m)
        for k,y in m.y.items():
            assert np.isfinite(y).all() and abs(y).max()<1
            sf.write(STAGE/(k+'.wav'),np.rint(y*SCALE).astype('i')<<8,R,subtype='PCM_24')
        (STAGE/'edit.json').write_text(json.dumps([m.events,float(trim)]))
    elif phase=='verify':
        import verify6
        events,trim=json.loads((STAGE/'edit.json').read_text())
        verify6.check(STAGE,events,trim)
        for p in STAGE.iterdir():
            if p.suffix in ('.csv','.md','.wav') and p.name!='mix.wav':
                p.replace(OUT/p.name)
        for phase in ('sources','ride'):
            for name in NAMES:
                (STAGE/(phase+'-'+name+'.npy')).unlink()
            (STAGE/(phase+'.json')).unlink()
        (STAGE/'mix.wav').unlink()
        (STAGE/'edit.json').unlink()
        STAGE.rmdir()


def master(m):
    # Preserve the approved v6 fader automation through the seven photos.
    # Any new loudness correction must be local to the ride. The check
    # below the master verifies this against all four archived prints.
    x=sum(m.y.values())
    a,b=at('H'),at('I',35.22)
    end=at('I',flight_sound.EXIT)
    weight=envelope(end-a,.130,.175)
    # A short lookahead and a slower recovery for all four tracks.
    peak=v.intersample(x,4)
    for y in m.y.values():
        np.maximum(peak,abs(y).max(axis=1),out=peak)
    ahead=v.nd.maximum_filter1d(peak,2131,origin=640,mode='wrap')
    change=np.ones((N,1),'f')
    # This was the accepted gain envelope from the previous loudness pass.
    change[a:b]=amp(.709266406093446*envelope(b-a,.130,.225))
    approved=change[a:end].copy()
    offset=0.
    for _ in range(5):
        change[a:end]=approved*amp(offset*weight)
        limit=np.minimum(1.,amp(-2.00)/(change[:,0]*ahead+1e-10))
        for _ in range(2):
            limit=v.nd.uniform_filter1d(limit,373,mode='wrap')
        gain=change*limit[:,None]
        lu=v.loud(x*gain)
        print('Ride delta, LUFS, limiter max dB:',offset,lu,-db(limit.min()),flush=True)
        if abs(lu+14)<.022:break
        candidate=np.clip(offset-(lu+14)*10,-2.6,2.6)
        if abs(candidate-offset)<.001:break
        offset=candidate
    for y in m.y.values():
        y*=gain
    return offset
