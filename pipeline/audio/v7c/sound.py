"""Selective gain, presence and inter-sample safety for the three stems-in-place."""
from layers import SRC, TEMP, CUTS, LABELS, R, sec, v, np, pcm, amp, db, level

# Nominal lift, maximum extra presence, and edges of the presence band.
EQ=[(6.0,3.6,1450,3490),(7.8,4.4,1630,4850),(4.0,4.1,2250,4620)]


def filt(x,lo,hi):
    sos=v.sig.butter(2,[lo,hi],btype='bandpass',fs=R,output='sos')
    return v.sig.sosfiltfilt(sos,x,axis=0)


def phone(x):
    # Identical fixed-gain monitoring path for both masters. Mono,
    # reduced bass, a broad upper middle peak, limited upper treble.
    z=x.mean(axis=1)
    hp=v.sig.butter(2,260,btype='high',fs=R,output='sos')
    lp=v.sig.butter(2,7600,btype='low',fs=R,output='sos')
    z=v.sig.sosfilt(hp,v.sig.sosfilt(hp,z))
    w=2*np.pi*2700/R
    p=np.sin(w)/2
    A=amp(2.5/2)
    b=[1+p*A,-2*np.cos(w),1-p*A]
    a=[1+p/A,-2*np.cos(w),1-p/A]
    return amp(-4)*v.sig.sosfilt(lp,v.sig.lfilter(b,a,z))


def lift(index,source):
    gain,extra,lo,hi=EQ[index]
    band=filt(source,lo,hi)
    enhanced=source+(amp(extra)-1)*band
    # Leave the toe in front. Lift the two feather tips at +65 and
    # +93 ms once the shoe's dominant first transient has passed.
    t=np.arange(len(source))/R
    if index==2:
        gain=gain+np.interp(t,[0,.018,.044,.054,.067,.083,.098,.112,.119],
                            [0,1,2,6.3,6.6,9,10.5,12.2,9.3])
    delta=enhanced*np.asarray(amp(gain)).reshape(-1,1)-source
    return delta*v.fade(t,.00045,.0016)[:,None]**2


def protect(delta,first,last):
    # Change only the incremental gain where an existing shoe, drum or
    # note would otherwise cause a true-peak over. Never compress v7b.
    def up(y):
        return v.sig.resample_poly(y,8,1,axis=0,window=('kaiser',9.2))[1024:-1024]
    ceiling=amp(-1.94)
    pad=np.pad(delta,((128,128),(0,0)))
    gain=[]
    for l in range(first,last,R//2):
        r=min(last,l+R//2)
        base=sum(pcm(k,l-128,r+128,SRC) for k in ('music','sfx','field','album'))
        d=up(pad[l-first:r-first+256])
        z=up(base)
        factors=(ceiling-np.sign(d)*z)/np.maximum(abs(d),1e-9)
        gain.append(factors.reshape(-1,16).min(axis=1).clip(0.,1.))
    g=v.nd.minimum_filter1d(np.concatenate(gain),139,mode='nearest')
    for _ in range(2):
        g=v.nd.uniform_filter1d(g,57,mode='nearest')
    return delta*g[:,None]


def measure(source,total):
    isolated=phone(source)
    rest=phone(total-source)
    return [level(isolated),level(filt(isolated,1500,5000)),
            level(filt(isolated,1500,5000))-level(filt(rest,1500,5000))]


def make():
    fx=pcm('sfx',folder=SRC)
    metrics=[]
    for idx,(a,b) in enumerate(CUTS):
        i,j=sec(a),sec(b)
        original=np.load(TEMP/(str(idx)+'.npy'))
        delta=protect(lift(idx,original),i,j)
        before=fx[i:j]+sum(pcm(k,i,j,SRC) for k in ('music','field','album'))
        fx[i:j]+=delta
        m=measure(original,before)
        n=measure(original+delta,before+delta)
        print(LABELS[idx], 'phone level, presence, presence vs other sounds',
              np.round(m,2),np.round(n,2), 'TP', db(v.peak(before+delta,8)),flush=True)
        metrics.append([*m,*n])
    return fx,metrics
