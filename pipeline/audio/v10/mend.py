"""Run with nice -n 15 python3 -B mend.py. Only local WAVs are read."""
from render import *
from scipy.ndimage import median_filter
import csv,wave
names=['music','sfx','field','album']
def write(p,x):
    q=np.rint(x*8388608).astype('<i4')
    assert np.max(abs(q))<8388608
    with wave.open(str(p),'wb') as w:
        w.setparams((2,3,R,0,'NONE',''))
        w.writeframes(q.view('u1').reshape(-1,4)[:,:3].tobytes())
def get(name,k):
    with np.load(here/(name+'-'+k+'.npz')) as f:return int(f['a']),f['x'],f['y']
def historical(x,ref):
    # Recover the old linked fader from the unchanged instrument print.
    power=(x.astype(float)**2).sum(axis=1)
    g=(x*ref).sum(axis=1)/np.maximum(1e-14,power)
    g[power<1e-8]=1.0405488
    return median_filter(g.clip(.3,1.041),5)[:,None]
def nulls():
    # The historical music fader also applies to the independent SFX print.
    log=[]
    for name,spans in [('intro',[(19.53,19.83),(19.83,19.99),(20.4,20.68),(25.6,27.32)]),
                      ('race',[(60.19,67.68),(69.26,70.23333),(70.35234,72.23)]),
                      ('die',[(53.20,53.383)]),('album',[(96.84,109.88)])]:
        for k in (['sfx'] if name=='die' else ['music'] if name=='album' else ['music','sfx']):
            a,x,_=get(name,k)
            ref=read(k)[a:a+len(x)]
            if name=='album':g=1
            elif k=='music' or name=='die':g=historical(x,ref)
            predicted=x*g
            if k=='sfx' and name=='intro':
                i,p,_=get('pop',k)
                predicted[i-a:i-a+len(p)]+=p
            for start,end in spans:
                if name=='race' and k=='sfx' and start<69:continue
                sl=slice(sec(start)-a,sec(end)-a)
                residual=level(predicted[sl]-ref[sl])
                log.append([name,k,sec(start),sec(end),residual])
                assert residual<-70,(name,k,start,residual)
    with (here/'nulls.csv').open('w') as out:
        csv.writer(out).writerows([['player','stem','first','end_exclusive','RMS_residual_dBFS'],*log])
def bell(x,f,q,g):
    A=10**(g/40)
    w=2*np.pi*f/R
    c=-2*np.cos(w)
    a=np.sin(w)/(2*q)
    return sig.lfilter([1+a*A,c,1-a*A],[1+a/A,c,1-a/A],x,axis=0)
def make():
    m,f,r,l=[read(k) for k in names]
    windows=[]
    def patch(track,label,start,end,fn):
        i,j=sec(start),sec(end)
        x=track[i:j]
        t=np.arange(i,j)/R
        windows.append((label,names[next(k for k,u in enumerate((m,f,r,l)) if u is track)],i,j))
        x[:]=fn(x,t)
    def add(track,label,a,d,left,right,attack=.004,release=.032,scale=1):
        def change(x,t):
            i=sec(left)-a
            return x+scale*env(t,left,left+attack,right-release,right)[:,None]*d[i:i+len(t)]
        patch(track,label,left,right,change)
    for name in ('intro','race'):
        a,x,y=get(name,'music')
        gain=historical(x,m[a:a+len(x)])
        d=(y-x)*gain
        _,u,z=get(name,'sfx')
        h=(z-u)*gain
        if name=='intro':
            for hit in (940957,1232157,1276957):
                t=hit/R
                add(m,'A1 snare',a,d,t-.007,t+.268,.006,.079)
            add(f,'A1 sole',a,h,982400/R+.001,20.65,.003)
            for j in range(7):
                t=(1232000+11200*j)/R
                add(f,'A1 canvas',a,h,t+.0009,t+.204,.0022,.048)
        else:
            add(m,'B1 low end',a,d,60.192,67.68,.01,.1)
            for i in runs[-13:]:
                t=i/R
                add(m,'B1 reed',a,d,t-.01,t+.119,.004,.014)
                if runs.index(i) not in (33,37,41):
                    add(f,'B1 sole',a,h,t+.001,t+.139,.003,.042)
    a,x,y=get('pop','sfx')
    add(f,'A1 pop',a,y-x,a/R+.001,(a+len(x))/R,.003,.016)
    a,x,y=get('album','music')
    add(m,'B3 melody',a,y-x,96.84,106.87,.036,.16)
    add(m,'B3 answer',a,y-x,107.29,109.88,.14,.19)
    a,x,y=get('die','sfx')
    gain=historical(x,f[a:a+len(x)])
    add(f,'B2 modes',a,(y-x)*gain,53.208,53.383,.016,.028)
    def board(x,t):
        z=bell(bell(x,74,.88,-4),340,.95,3.5)
        return x+(z-x)*env(t,53.208,53.25,53.44,53.56)[:,None]
    patch(f,'B2 weight',53.20,53.56,board)
    def shore(x,t):
        w=env(t,24.88,24.905,25.135,25.16)[:,None]*np.pi/2
        return x*np.cos(w)+r[sec(24.36):sec(24.64)]*np.sin(w)
    patch(r,'B5 shore',24.88,25.16,shore)
    def rain(x,t):
        w=env(t,48.70,49,49.9,50.38)[:,None]
        return (x+w*(bell(x,2680,.72,-3.5)-x))*amp(-1.3*w)
    patch(r,'B4 rain',48.70,50.38,rain)
    def strikes(x,t):
        w=env(t,76.57,76.596,76.71,76.83)[:,None]
        q=env(t,76.895,76.92,77.12,77.26)[:,None]
        z=bell(bell(x,2795,7,-3.6),3510,5,-3.8)
        return (x+(w+q)*(z-x))*amp(-.6*w-1.3*q)
    patch(r,'A2 bell',76.57,77.26,strikes)
    def falls(x,t):
        w=env(t,94.04,94.41,95.29,95.4)[:,None]
        return (x+w*(bell(x,2130,.67,-3.2)-x))*amp(-2.9*w)
    patch(f,'A3 spray',94.04,95.4,falls)
    def answer(x,t):
        w=env(t,94.04,94.41,95.29,95.4)[:,None]
        z=v.filt(x,[230,3400],order=3)
        wet=np.zeros_like(z)
        for delay,g in [(.141,.157),(.219,.122),(.297,.097),(.351,.067)]:
            n=sec(delay)
            wet[n:]+=z[:-n,::-1]*g
        return x*amp(1.7*w)+wet*env(t,95.18,95.36,95.49,95.75)[:,None]
    patch(m,'A3 answer',94.04,95.75,answer)
    mix=np.zeros_like(m)
    for k,x in zip(names,(m,f,r,l)):
        write(here/(k+'.wav'),x)
        mix+=read(k,'v10')
    write(here/'mix.wav',mix)
    with (here/'windows.csv').open('w') as out:
        w=csv.writer(out)
        w.writerow(['edit','stem','first','end_exclusive'])
        w.writerows(sorted(windows,key=lambda row:row[2]))
if __name__=='__main__' and 'check' not in sys.argv:
    if 'cached' not in sys.argv:cache()
    nulls()
    make()
    if 'cached' not in sys.argv:
        for key in ('race-music','race-sfx','intro-music','intro-sfx','die-sfx','pop-sfx','album-music'):
            (here/(key+'.npz')).unlink()
