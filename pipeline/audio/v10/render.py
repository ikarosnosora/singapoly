"""Paired renders. Use only the difference, preserving every existing fader."""
from players import *
from types import SimpleNamespace
from scipy.io import wavfile
def sec(t):return round(t*R)
def read(name,folder='v9'):
    rate,a=wavfile.read(here.parent/folder/(name+'.wav'))
    assert rate==R and a.shape==(5824000,2) and a.dtype==np.int32 and not (a&255).any()
    return (a>>8)/8388608
def ease(t,a,b):return .5-.5*np.cos(np.pi*np.clip((t-a)/(b-a),0,1))
def env(t,a,b,c,d):return ease(t,a,b)*(1-ease(t,c,d))
def filt(x,f,kind='band',order=2):
    return sig.sosfiltfilt(sig.butter(order,f,btype=kind,fs=R,output='sos'),x,axis=0)
def level(x):return db(np.sqrt(np.mean(x.astype(float)**2)))
def album(new):
    start=mc.at('I',6.5)
    end=mc.at('I',35.36)
    y=v.bus(end-start)
    m=SimpleNamespace(y={'music':{slice(start,end):y}},mark=lambda *a:None)
    fn=alter(score.nylon,('midi,d):','midi,d,attack,dec):'),('.043,1.006','dec,1.006'),('.005 if thumb else .0035','attack'))
    j=0
    def voice(p,d):
        nonlocal j
        j+=1
        if not new or j<=24 or j>44:return score.nylon(p,d)
        k=j-25
        state=v.gen.bit_generator.state
        # Restore normal random consumption even on the extended D.
        x=fn(p,2.04*v.B if k==4 else d,[.006,.004,.008,.005,.0095,.0038,.007,.0045,.0085,.0055][k%10],
             [.088,.102,.081,.095,.105,.093,.085][k%7])
        if k==4:
            v.gen.bit_generator.state=state
            score.nylon(p,d)
            x*=amp(-1.5)
        return x
    phrases.nylon=voice
    phrases.album(m)
    return start+2*P,y*amp(.709266406093446)
def pop(new):
    z=[]
    f=contacts.shoe
    if new:f=alter(f,('t/.032','t/.038'),('.49*skin+.19*felt','.41*skin+.24*felt'),(',-25)',',-24.1)'))
    f(SimpleNamespace(add=lambda k,i,x,*a:z.append((i,x))))
    return z[0]
def rubber(x,j):
    t=np.arange(len(x))/R
    # A short compressed sole excited by the original tread.
    body=filt(x,[392,755])
    u=np.maximum(0,t-.003)
    w=v.bend(u,[481,546,518,458][j%4],1.23,.012)
    mode=(np.sin(w)+.46*np.sin(1.29*w))*np.exp(-u/.035)
    return x+((.47*body+.19*mode[:,None])*env(t,.002,.009,.041,.082)[:,None])
def sound(c,new):
    if c.lane=='card':return fx.card(c)
    if c.lane=='run':
        x=fx.shoe(c)
        if new and c.i in runs[-13:]:
            j=runs.index(c.i)
            if j not in (33,37,41):x=rubber(x,j)
        return x
    if c.key=='die_rest':
        s.seed('fortytwo')
        if not new:return fx.board_hit()
        return alter(fx.board_hit,('.186,.041','.186,.071'),('.154,.032','.154,.056'))()
    x=fx.custom(c)
    if new and c.key=='v0741':return rubber(x,1)
    if new and c.key in ('v0765','v0767'):
        j=round(2*(c.beat-1))
        t=np.arange(len(x))/R
        s.seed('canvas/'+str(j))
        y=x* np.exp(-t[:,None]*[3,-5,6,-3,-4,5,1][j])
        y-=.33*filt(y,1650,'high')
        cloth=v.filt(v.rustle(len(t)/R),[305,2010])
        y+=.32*v.norm(cloth)*env(t,.001,.009,.028,.094)[:,None]
        if j%2==0:
            z=v.plate(1210+j*23,.067,.012,'brass',1.009)
            v.sumat(y,sec([.022,.026,.019,.024][j//2]),z,.155)
        return y
    return x
def fxprint(a,b,events,new):
    y={k:v.bus(b-a) for k in ('room','dry','water')}
    for c in events:
        if c.lane=='music':continue
        x=sound(c,new)
        v.sumat(y['room' if c.lane in ('card','run') else c.lane],c.i-a,x,amp(c.gain),c.pan)
    return fx.finish(y)
def music(a,b,events,new,snares):
    length=b-a
    score.PRINT=length
    score.fold=lambda y:y
    class Band(score.Band):
        def hit(self,track,beat,name,y,g=1,p=0,n=None,**kw):
            i=self.start+round(beat*P)
            if new:
                if name=='sn' and min(abs(i+a-z) for z in (940800,1232000,1276800))<400:
                    key=min(('v0054','v0107','v0108'),key=lambda k:np.max(abs(y-s.dry(k))))
                    assert np.array_equal(y,s.dry(key))
                    y=snares[key]
                if name=='reed' and i+a>=sec(68.5):
                    t=(i+a+np.arange(len(y)))/R
                    duck=sum(env(t,z/R-.008,z/R+.001,z/R+.061,z/R+.11) for z in runs[-13:])
                    y=y*amp(-2.8*duck).reshape((-1,)+(1,)*(y.ndim-1))
                if track=='bass' or name=='kick':
                    t=(i+a+np.arange(len(y)))/R
                    w=env(t,60.19,60.211,63.94,67.67).reshape((-1,)+(1,)*(y.ndim-1))
                    if np.any(w):
                        lo=filt(y,110,'low')
                        harm=0
                        if track=='bass':
                            mid=filt(y,[180,450])
                            h=filt(np.tanh(3*y)-y,[180,450])
                            h=h*np.sqrt(np.mean(mid**2)/(np.mean(h*h)+1e-15))
                            harm=.235*mid+.165*h
                            if i+a<sec(63.94):print('bass 180–450 delta',round(level(filt(y+harm,[180,450]))-level(mid),2))
                        y=y+w*((amp(-2)-1)*lo+harm)
            super().hit(track,beat,name,y,g,p,n,**kw)
    selected=[SimpleNamespace(i=c.i-a,key=c.key,lane=c.lane,gain=c.gain) for c in events if c.lane=='music']
    y=Band().render(selected)
    points=[(c.i,c.gain) for c in s.read() if c.lane=='ride' and c.key=='music']
    y*=amp(np.interp(a+np.arange(length),*zip(*points)))[:,None]
    for c in events:
        i=c.i-a
        if c.key=='v0741':fx.focus(y,i,1.75)
        if c.lane=='run':
            x=fx.shoe(c)
            fx.reveal(y,i,v.pan(x[:2880],c.pan)*amp(c.gain),8)
        if c.lane=='card':
            x=fx.card(c)
            action=c.key.split('.')[0]
            targets=[0,c.n or P] if action=='up' else [0,c.n or round(.75*P)]
            for q in targets:
                fx.focus(y,i+q,(1.75 if action=='up' else 1.35)*(.45 if c.section=='F' else 1))
                if action=='up':fx.reveal(y,i+q,v.pan(x[q:q+2880],c.pan)*amp(c.gain),3 if c.section=='F' else 9)
    return y
def jobs():
    snares=init()
    for name,start,end,which in [('intro',18,43,('A3','C')),('race',57.6,75,('F',)),('die',53,55,('E',))]:
        a,b=sec(start),sec(end)
        ev=[c for c in cues if c.section in which and a<=c.i<min(b-2*P,sec(72.31)) and c.lane in ('music','run','dry','room','card') and (name!='intro' or c.i<sec(27.4)) and (name!='die' or c.key in ('die_rest','tipover','corner.1'))]
        if name!='die':
            yield name,'music',a,*(music(a,b,ev,n,snares) for n in (False,True))
        if name=='intro':ev=[c for c in ev if c.i>=sec(18.7)]
        yield name,'sfx',a,*(fxprint(a,b,ev,n) for n in (False,True))
    for name,k,f in [('pop','sfx',pop),('album','music',album)]:
        a,x=f(False)
        yield name,k,a,x,f(True)[1]
def cache():
    for name,k,a,x,y in jobs():
        np.savez(here/(name+'-'+k+'.npz'),a=a,x=x,y=y)
        print(name,k,level(y-x))
